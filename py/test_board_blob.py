import shutil
import subprocess
import tempfile
from pathlib import Path

import chess
import pytest

import board_blob

ZIG_SPEC = Path(__file__).parent / "board_blob.zig"
HAS_ZIG = shutil.which("zig") is not None

_FENS = (
   "2kr2nr/1pp5/p2bq3/3p1b2/1n5p/N2NP3/PPP2PBP/R1BQ1RK1 w - - 3 18",  # writeup example
   chess.STARTING_FEN,
   "rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3",  # ep possible
   "r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1",  # full castling rights
   "r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R b kq - 5 20",  # partial rights, black to move
)


@pytest.mark.parametrize("fen", _FENS)
def test_roundtrip(fen: str) -> None:
   board = chess.Board(fen)
   back = board_blob.decode(board_blob.encode(board))
   # clocks are not stored; compare the four position fields
   assert back.fen().split()[:4] == board.fen().split()[:4]
   assert back.turn == board.turn
   assert back.castling_rights == board.castling_rights
   assert back.ep_square == board.ep_square


def test_blob_len_34() -> None:
   # packed Board is 34 bytes, per board_blob.zig
   assert len(board_blob.encode(chess.Board())) == 34


if HAS_ZIG:

   def test_zig_spec_compiles() -> None:
      # the comptime asserts in board_blob.zig ARE the layout spec;
      # if zig rejects it, the spec is internally inconsistent
      with tempfile.TemporaryDirectory() as tmp:
         result = subprocess.run(
            ["zig", "build-obj", f"-femit-bin={tmp}/layout.o", str(ZIG_SPEC)],
            capture_output=True,
            text=True,
         )
      assert result.returncode == 0, result.stderr
