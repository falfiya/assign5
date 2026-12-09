const std = @import("std");
const assert = std.debug.assert;

const Square = enum(u4) {
   empty,
   w_pawn,
   w_knight,
   w_bishop,
   w_rook,
   w_queen,
   w_king,
   b_pawn,
   b_knight,
   b_bishop,
   b_rook,
   b_queen,
   b_king,
};

const CastlingRights = packed struct {
   w_short: bool,
   w_long: bool,
   b_short: bool,
   b_long: bool,
};

const EnPassantFile = enum(u4) {
   // GLM:
   // a file is sufficient because the rank is a function of the side to move:
   // the ep target can only be rank 6 (white to move) or rank 3 (black to
   // move). relative encoding -- the same trick FEN uses, in 4 bits.
   none,
   a, b, c, d, e, f, g, h,
};

const Board = packed struct {
   squares: u256, // packed Square[64]
   black_to_move: bool,
   rights: CastlingRights,
   en_passant: EnPassantFile,
};

comptime {
   const byteSizeOfBoard = (@bitSizeOf(Board) + 8 - 1) / 8;
   assert(byteSizeOfBoard == 34);
}
