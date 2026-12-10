from dataclasses import dataclass


@dataclass(slots=True)
class Ply:
   """One half-move's worth of extracted data. Mirrors table `ply` exactly."""

   game_id: str  # lichess game id
   ply: int
   board: bytes  # board_blob.encode output
   eval: float

   # side to move :: side
   # (0 = white, 1 = black)
   stm: int

   # piece development :: side × piece → ℕ
   dev_w_q: int
   dev_w_r1: int
   dev_w_r2: int
   dev_w_bl: int
   dev_w_bd: int
   dev_w_n1: int
   dev_w_n2: int
   dev_b_q: int
   dev_b_r1: int
   dev_b_r2: int
   dev_b_bl: int
   dev_b_bd: int
   dev_b_n1: int
   dev_b_n2: int

   # pawn isolation :: side × file → {0,1,2}
   # (0 = no pawn, 1 = isolated, 2 = sound)
   iso_w_a: int
   iso_w_b: int
   iso_w_c: int
   iso_w_d: int
   iso_w_e: int
   iso_w_f: int
   iso_w_g: int
   iso_w_h: int
   iso_b_a: int
   iso_b_b: int
   iso_b_c: int
   iso_b_d: int
   iso_b_e: int
   iso_b_f: int
   iso_b_g: int
   iso_b_h: int

   # pawn guard :: side × file → ℕ
   # (count of pawns guarding pawns on the file; 0 = no pawn or no guards)
   grd_w_a: int
   grd_w_b: int
   grd_w_c: int
   grd_w_d: int
   grd_w_e: int
   grd_w_f: int
   grd_w_g: int
   grd_w_h: int
   grd_b_a: int
   grd_b_b: int
   grd_b_c: int
   grd_b_d: int
   grd_b_e: int
   grd_b_f: int
   grd_b_g: int
   grd_b_h: int

   # pawn advancement :: side × file → ℕ
   # (rank of most advanced pawn from its own back rank, 2..7; 0 = no pawn)
   adv_w_a: int
   adv_w_b: int
   adv_w_c: int
   adv_w_d: int
   adv_w_e: int
   adv_w_f: int
   adv_w_g: int
   adv_w_h: int
   adv_b_a: int
   adv_b_b: int
   adv_b_c: int
   adv_b_d: int
   adv_b_e: int
   adv_b_f: int
   adv_b_g: int
   adv_b_h: int

   # en prise :: side × piece → {0,1}
   ep_w_q: int
   ep_w_r1: int
   ep_w_r2: int
   ep_w_bl: int
   ep_w_bd: int
   ep_w_n1: int
   ep_w_n2: int
   ep_b_q: int
   ep_b_r1: int
   ep_b_r2: int
   ep_b_bl: int
   ep_b_bd: int
   ep_b_n1: int
   ep_b_n2: int

   # material :: side → ℕ
   # (standard values: P1 N3 B3 R5 Q9)
   mat_w: int
   mat_b: int

   # king visibility :: side → ℕ
   # (empty squares king sees as queen + knight)
   kvis_w: int
   kvis_b: int

   # king in check :: side → {0,1}
   chk_w: int
   chk_b: int
