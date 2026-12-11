# LLM GENERATED CODE, NOT REVIEWED BY A HUMAN

import sqlite3
from collections.abc import Iterable
from dataclasses import astuple, fields
from pathlib import Path
from types import TracebackType
from typing import Literal

import numpy as np
from compression import zstd

from ply import Ply

Split = Literal["train", "val", "test"]

SCHEMA = (Path(__file__).parent / "ply_format.sql").read_text()
COLUMNS: tuple[str, ...] = tuple(f.name for f in fields(Ply))
# model inputs: the count features; board is the unvectorized position, eval is
# the label, game_id/ply are identity
FEATURE_COLUMNS: tuple[str, ...] = tuple(
   c for c in COLUMNS if c not in ("game_id", "ply", "board", "eval")
)


# split by game, never by ply: positions within one game are correlated
def split_of(game_id: str) -> Split:
   # base36 of the lichess id is a stable hash sqlite cannot express, so the
   # band assignment happens here, not in sql
   band = int(game_id, 36) % 10
   return "train" if band < 8 else "val" if band == 8 else "test"


_INSERT_STMT = (
   f"insert into ply ({', '.join(COLUMNS)}) values ({', '.join(['?'] * len(COLUMNS))})"
)


class PlyDB:
   """
   sqlite-backed ply store. ".sqlite3" paths are plain files; ".sqlite3.zstd" paths are
   zstd-compressed databases held in memory and written back on flush
   or context-manager exit.
   """

   def __init__(self, path: str | Path) -> None:
      self._path = Path(path)
      self._zstd = self._path.suffix == ".zstd"
      # gotcha: sqlite3 creates file so check beforehand
      new = not self._path.exists()
      if self._zstd:
         self._conn = sqlite3.connect(":memory:")
         if not new:
            self._conn.deserialize(zstd.decompress(self._path.read_bytes()))
         else:
            self._conn.executescript(SCHEMA)
      else:
         self._conn = sqlite3.connect(self._path)
         if new:
            self._conn.executescript(SCHEMA)
      self._validate()

   def _validate(self) -> None:
      actual = tuple(
         row[1] for row in self._conn.execute("select * from pragma_table_info('ply')")
      )
      if actual != COLUMNS:
         raise ValueError(
            f"schema drift between ply_format.sql and Ply:\n"
            f"  sql    = {actual}\n  python = {COLUMNS}"
         )

   def insert_many(self, plies: Iterable[Ply]) -> None:
      self._conn.executemany(_INSERT_STMT, (astuple(p) for p in plies))

   def game_ids(self) -> set[str]:
      return {row[0] for row in self._conn.execute("select distinct game_id from ply")}

   def load_split(self, split: Split) -> np.ndarray:
      """Feature matrix for a split: rows = plies, columns = FEATURE_COLUMNS."""
      columns = ", ".join(FEATURE_COLUMNS)
      rows = self._conn.execute(f"select game_id, {columns} from ply").fetchall()
      wanted = [row[1:] for row in rows if split_of(row[0]) == split]
      return np.asarray(wanted, dtype=np.float32)

   def commit(self) -> None:
      self._conn.commit()

   def rollback(self) -> None:
      self._conn.rollback()

   def flush(self) -> None:
      """Write the in-memory database back to the .zstd file."""
      assert self._zstd, "flush() is only for .sqlite3.zstd databases"
      self._path.write_bytes(zstd.compress(self._conn.serialize()))

   def __enter__(self) -> PlyDB:
      return self

   def __exit__(
      self,
      exc_type: type[BaseException] | None,
      exc: BaseException | None,
      tb: TracebackType | None,
   ) -> None:
      if exc_type is None:
         self._conn.commit()
         if self._zstd:
            self.flush()
      self._conn.close()


def pack(source: str | Path, target: str | Path) -> None:
   """Compress a plain .sqlite3 into a .sqlite3.zstd."""
   conn = sqlite3.connect(source)
   try:
      Path(target).write_bytes(zstd.compress(conn.serialize()))
   finally:
      conn.close()
