create table ply(
   -- GLM:
   -- positions within one game are highly correlated (same opening, same plan,
   -- same players), so train/test splitting must happen BY GAME, never by ply --
   -- otherwise the test set leaks into train and the score lies. game_id is also
   -- the unit of crash-resume (skip lichess ids already extracted) and of the
   -- Part 4 per-game error analysis.
   game_id text not null,
   -- 1-based ply within the game
   ply integer not null,

   -- see board_blob.py
   -- includes castling rights :: side → {0,1} × {0,1}
   board blob not null,

   eval real not null,

   -- side to move :: side
   -- 0 = white, 1 = black
   stm integer not null,

   -- piece development :: side × piece → ℕ
   dev_w_q  integer not null,
   dev_w_r1 integer not null,
   dev_w_r2 integer not null,
   dev_w_bl integer not null,
   dev_w_bd integer not null,
   dev_w_n1 integer not null,
   dev_w_n2 integer not null,
   dev_b_q  integer not null,
   dev_b_r1 integer not null,
   dev_b_r2 integer not null,
   dev_b_bl integer not null,
   dev_b_bd integer not null,
   dev_b_n1 integer not null,
   dev_b_n2 integer not null,

   -- pawn isolation :: side × file → {0,1,2}
   iso_w_a integer not null, iso_w_b integer not null, iso_w_c integer not null, iso_w_d integer not null,
   iso_w_e integer not null, iso_w_f integer not null, iso_w_g integer not null, iso_w_h integer not null,
   iso_b_a integer not null, iso_b_b integer not null, iso_b_c integer not null, iso_b_d integer not null,
   iso_b_e integer not null, iso_b_f integer not null, iso_b_g integer not null, iso_b_h integer not null,

   -- pawn guard :: side × file → ℕ
   grd_w_a integer not null, grd_w_b integer not null, grd_w_c integer not null, grd_w_d integer not null,
   grd_w_e integer not null, grd_w_f integer not null, grd_w_g integer not null, grd_w_h integer not null,
   grd_b_a integer not null, grd_b_b integer not null, grd_b_c integer not null, grd_b_d integer not null,
   grd_b_e integer not null, grd_b_f integer not null, grd_b_g integer not null, grd_b_h integer not null,

   -- pawn advancement :: side × file → ℕ
   adv_w_a integer not null, adv_w_b integer not null, adv_w_c integer not null, adv_w_d integer not null,
   adv_w_e integer not null, adv_w_f integer not null, adv_w_g integer not null, adv_w_h integer not null,
   adv_b_a integer not null, adv_b_b integer not null, adv_b_c integer not null, adv_b_d integer not null,
   adv_b_e integer not null, adv_b_f integer not null, adv_b_g integer not null, adv_b_h integer not null,

   -- en prise :: side × piece → {0,1}
   ep_w_q  integer not null,
   ep_w_r1 integer not null,
   ep_w_r2 integer not null,
   ep_w_bl integer not null,
   ep_w_bd integer not null,
   ep_w_n1 integer not null,
   ep_w_n2 integer not null,
   ep_b_q  integer not null,
   ep_b_r1 integer not null,
   ep_b_r2 integer not null,
   ep_b_bl integer not null,
   ep_b_bd integer not null,
   ep_b_n1 integer not null,
   ep_b_n2 integer not null,

   -- material :: side → ℕ
   mat_w integer not null,
   mat_b integer not null,

   -- king visibility :: side → ℕ
   kvis_w integer not null,
   kvis_b integer not null,

   -- king in check :: side → {0,1}
   chk_w integer not null,
   chk_b integer not null,

   primary key (game_id, ply)
) strict;
