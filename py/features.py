from dataclasses import dataclass

import chess as ch
import chess.engine as engi
import config
import util as u


def king_vision(board: ch.Board, king_sq: ch.Square) -> int:
   """
   Count of squares on the board which could check the king.
   Does not include squares which ARE checking the king!
   """
   count = 0
   for delta_file in (0, 1, -1):
      for delta_rank in (0, 1, -1):
         if delta_file == 0 and delta_rank == 0:
            continue

         f = ch.square_file(king_sq)
         r = ch.square_rank(king_sq)
         while True:
            f += delta_file
            r += delta_rank
            if not (0 <= f <= 7 and 0 <= r <= 7):
               break
            sq = ch.square(f, r)
            if board.occupied & ch.BB_SQUARES[sq]:
               break
            count += 1

   # suffre:
   count += (ch.BB_KNIGHT_ATTACKS[king_sq] & ~board.occupied).bit_count()

   return count


@dataclass(slots=True)
class PieceDevelopment:
   sq: ch.Square
   seen: int


class BoardDevelopment:
   """
   Development a la writeup computed for every piece on each side.
   """

   develop: dict[tuple[ch.Color, ch.PieceType], list[PieceDevelopment]]

   def __init__(self, board: ch.Board) -> None:
      self.develop = {}
      for sq, piece in board.piece_map().items():
         seen = len(board.attacks(sq)) + 1  # itself included
         self.develop.setdefault((piece.color, piece.piece_type), []).append(
            PieceDevelopment(sq, seen)
         )
      for ty in self.develop:
         self.develop[ty] = sorted(self.develop[ty], key=lambda pd: -pd.seen)

   def get_development(self, piece_id: str) -> PieceDevelopment | None:
      tag, colorless = piece_id.split("_", 1)
      color = ch.WHITE if tag == "w" else ch.BLACK
      if colorless in _BISHOP_MASKS:
         mask = _BISHOP_MASKS[colorless]
         records = [
            pd
            for pd in self.develop.get((color, ch.BISHOP), [])
            if ch.BB_SQUARES[pd.sq] & mask
         ]
         index = 0
      else:
         piece_type, index = _PIECE_IDS[colorless]
         records = self.develop.get((color, piece_type), [])
      if index >= len(records):
         return None
      return records[index]


VALUES = {
   ch.PAWN: 1,
   ch.KNIGHT: 3,
   ch.BISHOP: 3,
   ch.ROOK: 5,
   ch.QUEEN: 9,
}


def en_prise(board: ch.Board, sq: ch.Square) -> bool:
   piece = board.piece_at(sq)
   assert piece is not None
   for attacker in board.attackers(not piece.color, sq):
      attacker_type = board.piece_type_at(attacker)
      assert attacker_type is not None
      # Our notion of en prise doesn't consider defense and so en prise is
      # strictly if a less piece can take a greater one. Even if it can be
      # captured back, we don't care. That's en prise.
      # So anyways, kings don't count for this calculus.
      if attacker_type != ch.KING and VALUES[attacker_type] < VALUES[piece.piece_type]:
         return True
   return False


_PIECE_IDS: dict[str, tuple[ch.PieceType, int]] = {
   "q": (ch.QUEEN, 0),
   "r1": (ch.ROOK, 0),
   "r2": (ch.ROOK, 1),
   "n1": (ch.KNIGHT, 0),
   "n2": (ch.KNIGHT, 1),
}
_BISHOP_MASKS = {"bl": ch.BB_LIGHT_SQUARES, "bd": ch.BB_DARK_SQUARES}


class Scorer:
   """
   We make one of these per game and so technically we could hang onto the board
   object since we mutate. It just feels wrong to me and so we won't.
   Pass in `board` explicitly to score.
   """

   PAWN_CAP = config.CENTIPAWN_CAP
   M0 = config.M0
   # pawn advantage capped at +/-cap; forced mate in n -> cap + (m0 - cap)/|n|,
   # smooth and asymptotic to the cap
   LIMIT = engi.Limit(depth=config.STOCKFISH_LIMIT)

   def __init__(self, engine: engi.SimpleEngine) -> None:
      # GLM says:
      # identity token: same object across plies keeps stockfish's transposition
      # table warm within the game; a fresh token per game is what sends
      # ucinewgame at the boundary, resetting the history dependence
      self.engine = engine
      self.token = object()

   def score(self, board: ch.Board) -> float:
      info = self.engine.analyse(board, Scorer.LIMIT, game=self.token)
      white_relative = info["score"].white()
      mate = white_relative.mate()
      centipawn_score = white_relative.score()
      if mate is not None:
         magnitude = Scorer.PAWN_CAP + (
            (Scorer.M0 - Scorer.PAWN_CAP) / max(1, abs(mate))
         )  # mate in 0 = already mated: clamp to mate in 1
         return magnitude if mate > 0 else -magnitude
      if centipawn_score is not None:
         return u.clamp(centipawn_score / 100, -Scorer.PAWN_CAP, Scorer.PAWN_CAP)
      raise ValueError("SANITY: No mate and no centipawn score!")


def pawn_isolation(board: ch.Board, color: ch.Color, file: int) -> int:
   pawns = [sq for sq in board.pieces(ch.PAWN, color) if ch.square_file(sq) == file]
   if not pawns:
      return 0
   adjacent = [f for f in (file - 1, file + 1) if 0 <= f <= 7]
   friendly = {ch.square_file(sq) for sq in board.pieces(ch.PAWN, color)}
   return 1 if not any(f in friendly for f in adjacent) else 2


def pawn_guard(board: ch.Board, color: ch.Color, file: int) -> int:
   pawns = [sq for sq in board.pieces(ch.PAWN, color) if ch.square_file(sq) == file]
   guarded = 0
   for sq in pawns:
      for attacker in board.attackers(color, sq):
         if board.piece_type_at(attacker) == ch.PAWN:
            guarded += 1
   return guarded


def pawn_advancement(board: ch.Board, color: ch.Color, file: int) -> int:
   pawns = [sq for sq in board.pieces(ch.PAWN, color) if ch.square_file(sq) == file]
   if not pawns:
      return 0
   if color == ch.WHITE:
      return max(ch.square_rank(sq) for sq in pawns) + 1
   return max(8 - ch.square_rank(sq) for sq in pawns)


def compute_features(board: ch.Board) -> dict[str, int]:
   features: dict[str, int] = {"stm": int(board.turn == ch.BLACK)}
   dev = BoardDevelopment(board)

   for my_color in (ch.WHITE, ch.BLACK):
      my_opponent = not my_color
      tag = "w" if my_color else "b"

      my_king = board.king(my_color)
      # ⠀⠀⠀⢸⣧⣤⣤⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠈⢹⣿⠉⠿⠿⠶⠶⢶⣤⣄⣀⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
      # ⠀⣴⣄⣀⣾⣿⣇⠀⠀⠀⠀⠀⠈⠉⠹⣿⣷⣄⠀⠀⠀⠀⠀⠀⠀⠀
      # ⠀⣿⡟⢻⣶⣤⣽⣦⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⣷⡄⠀⠀⠀⠀⠀⠀
      # ⠀⣿⣿⠁⠀⠀⠀⠀⠀⠀⠀⢀⣀⣠⣾⠀⠀⠀⢸⡇⠀⠀⠀⠀⠀⠀
      # ⠀⠉⢹⣧⣀⠀⠀⣴⠶⠶⠶⠿⠿⠿⠈⣷⠀⠀⠺⢿⣦⠀⠀⠀⠀⠀
      # ⠀⠀⠘⢻⣿⢷⣾⡟⣤⣤⣄⢠⣤⣤⣀⣼⣷⣄⢀⣸⣿⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠀⢸⣿⣿⠀⣤⣤⣤⣤⣤⣴⠋⠀⣾⡿⣿⣽⣿⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠀⢠⣿⣿⠟⠉⢉⣉⠉⠉⠉⠷⠆⣿⡟⠋⢹⣿⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠀⢸⣿⣿⠀⠀⢿⠏⠀⠀⠀⠀⠀⣿⣇⣴⣾⠋⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠀⢸⣿⣿⡀⠀⠀⠀⠀⣠⣤⠄⢠⣿⣿⡟⠁⠀⠀⠀⠀⠀⠀
      # ⠀⠀⠀⠀⠀⠈⠙⣿⣀⠾⠿⠿⠟⠁⢀⣿⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀
      # ⠀⠀⠀⣠⣾⢿⣷⣿⠿⣷⣦⣀⣀⣴⠿⠟⠉⠹⢷⣶⣀⠶⣄⠀⠀⠀
      # ⠀⠀⢰⡟⠃⠀⠛⣿⣷⣿⡟⢻⣿⡋⣠⣤⣤⣤⣼⣿⣿⣦⡙⡇⠀⠀
      assert my_king is not None, "No, no, no"

      features[f"kvis_{tag}"] = king_vision(board, my_king)
      features[f"chk_{tag}"] = int(board.is_attacked_by(my_opponent, my_king))

      for colorless_feature_piece_id in ("q", "r1", "r2", "bl", "bd", "n1", "n2"):
         feature_piece_id = f"{tag}_{colorless_feature_piece_id}"
         pd = dev.get_development(feature_piece_id)
         features[f"dev_{feature_piece_id}"] = 0 if pd is None else pd.seen
         features[f"ep_{feature_piece_id}"] = (
            0 if pd is None else int(en_prise(board, pd.sq))
         )

      for colorless_file in range(8):
         file_name = "abcdefgh"[colorless_file]
         features[f"iso_{tag}_{file_name}"] = pawn_isolation(
            board, my_color, colorless_file
         )
         features[f"grd_{tag}_{file_name}"] = pawn_guard(
            board, my_color, colorless_file
         )
         features[f"adv_{tag}_{file_name}"] = pawn_advancement(
            board, my_color, colorless_file
         )

      features[f"mat_{tag}"] = sum(
         VALUES[p.piece_type]
         for p in board.piece_map().values()
         if p.color == my_color and p.piece_type != ch.KING
      )

   return features
