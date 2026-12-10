import io
import math
import os
import shutil
import signal
import time
from collections.abc import Generator, Iterable
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import board_blob
import chess as ch
from concurrent.futures import ProcessPoolExecutor, as_completed
import chess.engine as engi
import config
import pyarrow
import pyarrow.parquet as pq
import util as u
from chess.pgn import read_game
from features import Scorer, compute_features
from ply import Ply
from multiprocessing import cpu_count
from ply_db import PlyDB, split_of


_PY_DIR = Path(__file__).parent
_PARQUET_DIR = _PY_DIR / "parquet"
_DB_PATH = _PY_DIR / "train_test_data/plies.sqlite3.zstd"


@dataclass(slots=True)
class GameText:
   lichess_id: str
   pgn: str


def movetexts() -> Generator[GameText, None, None]:
   """Lazy GameTexts from the parquet dumps in file order"""
   shards = sorted(_PARQUET_DIR.glob("*.parquet"))
   if not shards:
      raise FileNotFoundError(f"no parquet files in {_PARQUET_DIR}")
   for path in shards:
      parquet = pq.ParquetFile(path)
      for batch in parquet.iter_batches(
         batch_size=config.PARQUET_BATCH_SIZE,
         columns=["Site", "movetext"],
      ):
         assert isinstance(batch, pyarrow.RecordBatch)
         for site, movetext in zip(batch.column("Site"), batch.column("movetext")):
            yield GameText(u.lichess_game_id(site.as_py()), movetext.as_py())


def pending_games(db: PlyDB) -> Generator[GameText, None, None]:
   done = db.game_ids()
   fresh = (g for g in movetexts() if g.lichess_id not in done)
   yield from islice(fresh, config.GAME_LIMIT)


def find_stockfish_path() -> str:
   path = shutil.which("stockfish")
   if path is None:
      raise FileNotFoundError("stockfish not found on PATH")
   return path


def mk_ply(game_id: str, ply: int, board: ch.Board, scorer: Scorer) -> Ply:
   return Ply(
      game_id=game_id,
      ply=ply,
      board=board_blob.encode(board),
      eval=scorer.score(board),
      **compute_features(board),
   )


def extract_game(game_id: str, pgn: str, engine: engi.SimpleEngine) -> list[Ply]:
   game = read_game(io.StringIO(pgn))
   if game is None or game.errors:
      raise ValueError(f"game {game_id}: unparseable movetext")

   scorer = Scorer(engine)
   board = game.board()
   plies: list[Ply] = []

   for ply, move in enumerate(game.mainline_moves(), start=1):
      board.push(move)
      plies.append(mk_ply(game_id, ply, board, scorer))

   return plies


def extract_all(
   engine: engi.SimpleEngine, games: Iterable[GameText]
) -> Generator[tuple[str, list[Ply]], None, None]:
   # Ember says to GLM:
   # the multiprocessing seam: swap this for a pool consuming pending_games
   # and streaming back pickled (game_id, plies) pairs, order irrelevant
   for g in games:
      yield g.lichess_id, extract_game(g.lichess_id, g.pgn, engine)


@dataclass(slots=True)
class RunStats:
   games: int = 0
   plies: int = 0
   eval_min: float = math.inf
   eval_max: float = -math.inf
   eval_sum: float = 0.0

   def add(self, plies: Iterable[Ply]) -> None:
      self.games += 1
      for p in plies:
         self.plies += 1
         self.eval_min = min(self.eval_min, p.eval)
         self.eval_max = max(self.eval_max, p.eval)
         self.eval_sum += p.eval

   def print(self, db: PlyDB, elapsed: float) -> None:
      print(f"games extracted this run: {self.games}")
      print(f"plies extracted this run: {self.plies}")
      print(f"rate: {self.plies / max(elapsed, 1e-9):.0f} plies/s over {elapsed:.0f}s")
      if self.plies:
         print(
            f"evals: min {self.eval_min:.2f}  max {self.eval_max:.2f}  "
            f"mean {self.eval_sum / self.plies:.2f}"
         )
      bands = {"train": 0, "val": 0, "test": 0}
      for game_id in db.game_ids():
         bands[split_of(game_id)] += 1
      print(f"split sizes: {bands}")


def ingest(db: PlyDB, results: Iterable[tuple[str, list[Ply]]]) -> RunStats:
   # Ember Says:
   # Commits per whole game, so an interrupted run never leaves a half-inserted
   # game: rollback drops the in-flight one and the resume set re-extracts it
   # next run.
   stats = RunStats()
   flushes = 0
   stream = iter(results)
   try:
      while batch := list(islice(stream, config.FLUSH_EVERY)):
         # sorted inserts keep neighboring games on the same b-tree pages,
         # which is most of our zstd compression ratio
         for game_id, plies in sorted(batch):
            db.insert_many(plies)
            db.commit()
            stats.add(plies)
         db.flush()
         flushes += 1
         print(
            f"game {batch[-1][0]}: {stats.games} this run, {stats.plies} plies, flushed",
            flush=True,
         )
         if config.VACUUM_EVERY and flushes % config.VACUUM_EVERY == 0:
            db.vacuum()
   except KeyboardInterrupt:
      # You look at this try-catch and wonder
      # "why is it in here and not in the main function?"
      # At the very least, we need to have logic here so that we can rollback,
      # but the beauty is that pulling on `results` (read: iterating through) is
      # what actually causes any of the machinery to move. We will spend most of
      # our life in the ingest loop because everything is lazy.
      db.rollback()
      print("\ninterrupted: discarded in-flight games", flush=True)
   return stats


_ENGINE: engi.SimpleEngine | None = None


def _engine_for_worker() -> engi.SimpleEngine:
   global _ENGINE
   if _ENGINE is None:
      _ENGINE = engi.SimpleEngine.popen_uci(find_stockfish_path())
      _ENGINE.configure({"Threads": 1, "Hash": 128})
   return _ENGINE


def extract_chunk(gt: GameText) -> tuple[str, list[Ply]]:
   return gt.lichess_id, extract_game(gt.lichess_id, gt.pgn, _engine_for_worker())


def extract_parallel(
   games: Iterable[GameText], workers: int | None = None
) -> Generator[tuple[str, list[Ply]], None, None]:
   if workers is None:
      workers = cpu_count()
   with ProcessPoolExecutor(max_workers=workers) as pool:
      futures = [pool.submit(extract_chunk, gt) for gt in games]
      for future in as_completed(futures):
         yield future.result()


def main() -> None:
   _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
   engine = engi.SimpleEngine.popen_uci(find_stockfish_path())
   engine.configure({"Threads": 1, "Hash": 128})
   try:
      with PlyDB(_DB_PATH) as db:
         started = time.time()
         stats = ingest(db, extract_parallel(pending_games(db)))
         stats.print(db, time.time() - started)
   finally:
      engine.quit()


def _raise_keyboard_interrupt(signum: int, frame: object) -> None:
   raise KeyboardInterrupt


if __name__ == "__main__":
   # a nohup-backgrounded child inherits SIGINT=SIG_IGN from the shell and
   # CPython leaves SIG_IGN in place: kill -INT would never raise
   # KeyboardInterrupt. Reinstall; route SIGTERM through the same graceful path.
   signal.signal(signal.SIGINT, signal.default_int_handler)
   signal.signal(signal.SIGTERM, _raise_keyboard_interrupt)
   try:
      os.setpgrp()  # own process group: kill -TERM -- -PGID takes the whole tree
   except PermissionError:
      pass  # already a group leader (foreground shell job)
   main()
