"""
Structure layout is in board_blob.zig
"""

import chess

_CASTLE_BITS = (
   (chess.BB_H1, 257),  # white kingside
   (chess.BB_A1, 258),  # white queenside
   (chess.BB_H8, 259),  # black kingside
   (chess.BB_A8, 260),  # black queenside
)

_BLACK_OFFSET = 6
"""
See board_blob.zig!Square.
Black pieces start at 7, and chess.PieceType has pawn = 1.
"""

_BLOB_LEN = 34


def encode(board: chess.Board) -> bytes:
   value = 0
   for sq, piece in board.piece_map().items():
      code = piece.piece_type
      if piece.color == chess.BLACK:
         code += _BLACK_OFFSET
      value |= code << (4 * sq)

   if board.turn == chess.BLACK:
      value |= 1 << 256
   for bb, bit in _CASTLE_BITS:
      if board.castling_rights & bb:
         value |= 1 << bit
   if board.ep_square is not None:
      value |= (chess.square_file(board.ep_square) + 1) << 261
   return value.to_bytes(_BLOB_LEN, "little")


def decode(blob: bytes) -> chess.Board:
   if len(blob) != _BLOB_LEN:
      raise ValueError(f"board blob must be {_BLOB_LEN} bytes, got {len(blob)}")

   value = int.from_bytes(blob, "little")

   board = chess.Board(None)  # empty board
   for sq in chess.SQUARES:
      code = (value >> (4 * sq)) & 0xF
      if code:
         if code > _BLACK_OFFSET:
            piece = chess.Piece(code - _BLACK_OFFSET, chess.BLACK)
         else:
            piece = chess.Piece(code, chess.WHITE)
         board.set_piece_at(sq, piece)

   board.turn = chess.BLACK if (value >> 256) & 1 else chess.WHITE

   rights = 0
   for bb, bit in _CASTLE_BITS:
      if value >> bit & 1:
         rights |= bb
   board.castling_rights = rights

   ep = (value >> 261) & 0xF
   if ep:
      ep_rank = (
         5 if board.turn == chess.WHITE else 2
      )  # rank behind the double-pushed pawn
      board.ep_square = chess.square(ep - 1, ep_rank)

   return board
