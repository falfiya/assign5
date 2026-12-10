// Mirrors py/features.py — the parity between this file and python is what
// makes the models trustworthy in the browser; the parity test is the contract.
import { Chess } from "chess.ts";

// piece values in pawns, per the writeup's table
export const VALUES: Record<string, number> = { p: 1, n: 3, b: 3, r: 5, q: 9, k: Infinity };

const KNIGHT_DELTAS = [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]];
const RAY_DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

// pseudo-attacks: squares a piece on `sq` attacks, blocked by any piece,
// exactly python-chess's board.attacks semantics
export function attacksFrom(board: Chess, sq: string): Set<string> {
   const piece = board.get(sq);
   const out = new Set<string>();
   if (!piece) return out;
   const f = sq.charCodeAt(0) - 97;
   const r = parseInt(sq[1]) - 1;

   const walk = (df: number, dr: number, sliding: boolean) => {
      let cf = f + df, cr = r + dr;
      while (cf >= 0 && cf < 8 && cr >= 0 && cr < 8) {
         const to = String.fromCharCode(97 + cf) + (cr + 1);
         out.add(to); // attacks include occupied squares: you attack the piece there
         if (board.get(to)) break;
         if (!sliding) break;
         cf += df; cr += dr;
      }
   };

   const pawnDir = piece.color === "w" ? 1 : -1;
   switch (piece.type) {
      case "p":
         walk(0, pawnDir, false);
         walk(1, pawnDir, false);
         walk(-1, pawnDir, false);
         break;
      case "n":
         KNIGHT_DELTAS.forEach(([df, dr]) => walk(df, dr, false));
         break;
      case "b":
         RAY_DIRS.filter(([df, dr]) => df !== 0 && dr !== 0).forEach(([df, dr]) => walk(df, dr, true));
         break;
      case "r":
         RAY_DIRS.filter(([df, dr]) => df === 0 || dr === 0).forEach(([df, dr]) => walk(df, dr, true));
         break;
      case "q":
         RAY_DIRS.forEach(([df, dr]) => walk(df, dr, true));
         break;
      case "k":
         RAY_DIRS.forEach(([df, dr]) => walk(df, dr, false));
         break;
   }
   return out;
}

// squares of `byColor` pieces attacking `sq` (no king-capture nuance here;
// en prise filters by value anyway)
export function attackersOf(board: Chess, sq: string, byColor: "w" | "b"): string[] {
   const out: string[] = [];
   for (const move of board.moves({ verbose: true }) as any[]) {
      // legal moves are the wrong notion; use attacksFrom per enemy piece
   }
   for (let f = 0; f < 8; f++) {
      for (let r = 1; r <= 8; r++) {
         const from = String.fromCharCode(97 + f) + r;
         const piece = board.get(from);
         if (piece && piece.color === byColor && attacksFrom(board, from).has(sq)) {
            out.push(from);
         }
      }
   }
   return out;
}

export function kingSquare(board: Chess, color: "w" | "b"): string {
   for (let f = 0; f < 8; f++) {
      for (let r = 1; r <= 8; r++) {
         const sq = String.fromCharCode(97 + f) + r;
         const piece = board.get(sq);
         if (piece && piece.type === "k" && piece.color === color) return sq;
      }
   }
   throw new Error("no king on the board");
}

export function kingVision(board: Chess, kingSq: string): number {
   const rayCount = (df: number, dr: number) => {
      const f = kingSq.charCodeAt(0) - 97;
      const r = parseInt(kingSq[1]) - 1;
      let n = 0;
      let cf = f + df, cr = r + dr;
      while (cf >= 0 && cf < 8 && cr >= 0 && cr < 8) {
         const to = String.fromCharCode(97 + cf) + (cr + 1);
         if (board.get(to)) break;
         n++;
         cf += df; cr += dr;
      }
      return n;
   };
   let count = 0;
   for (const [df, dr] of RAY_DIRS) count += rayCount(df, dr);
   for (const [df, dr] of KNIGHT_DELTAS) {
      const cf = kingSq.charCodeAt(0) - 97 + df;
      const cr = parseInt(kingSq[1]) - 1 + dr;
      if (cf >= 0 && cf < 8 && cr >= 0 && cr < 8) {
         const to = String.fromCharCode(97 + cf) + (cr + 1);
         if (!board.get(to)) count++;
      }
   }
   return count;
}

// mirrors BoardDevelopment: (color, pieceType) -> pieces sorted by seen desc
interface PieceDev { sq: string; seen: number }

function boardDevelopment(board: Chess): Map<string, PieceDev[]> {
   const dev = new Map<string, PieceDev[]>();
   for (let f = 0; f < 8; f++) {
      for (let r = 1; r <= 8; r++) {
         const sq = String.fromCharCode(97 + f) + r;
         const piece = board.get(sq);
         if (!piece) continue;
         const key = piece.color + piece.type; // colors are "w"/"b" strings: never truthiness
         const seen = attacksFrom(board, sq).size + 1; // itself included
         const list = dev.get(key) ?? [];
         list.push({ sq, seen });
         dev.set(key, list);
      }
   }
   for (const key of dev.keys()) {
      dev.get(key)!.sort((a, b) => b.seen - a.seen);
   }
   return dev;
}

const PIECE_IDS: Record<string, [string, number]> = {
   q: ["q", 0], r1: ["r", 0], r2: ["r", 1], n1: ["n", 0], n2: ["n", 1],
};
const BISHOP_MASKS: Record<string, (f: number, r: number) => boolean> = {
   bl: (f, r) => (f + r) % 2 === 1, // light squares: a1 is dark
   bd: (f, r) => (f + r) % 2 === 0,
};

// the 87-feature mirror of features.py's feature_dict
export function computeFeatures(board: Chess): Record<string, number> {
   const features: Record<string, number> = { stm: board.turn() === "b" ? 1 : 0 };
   const dev = boardDevelopment(board);

   const getDev = (color: string, colorless: string): PieceDev | null => {
      const records =
         dev.get((color === "w" ? "w" : "b") + (colorless[0] === "b" ? "b" : colorless[0])) ??
         dev.get(color + (PIECE_IDS[colorless]?.[0] ?? ""));
      return null;
   };
   void getDev;

   for (const color of ["w", "b"] as const) {
      const pick = (colorless: string): PieceDev | null => {
         if (colorless in BISHOP_MASKS) {
            const mask = BISHOP_MASKS[colorless];
            const records = (dev.get(color + "b") ?? []).filter((pd) =>
               mask(pd.sq.charCodeAt(0) - 97, parseInt(pd.sq[1]) - 1)
            );
            return records[0] ?? null;
         }
         const [type, index] = PIECE_IDS[colorless];
         return (dev.get(color + type) ?? [])[index] ?? null;
      };

      for (const colorless of ["q", "r1", "r2", "bl", "bd", "n1", "n2"]) {
         const piece_id = `${color}_${colorless}`;
         const pd = pick(colorless);
         features[`dev_${piece_id}`] = pd ? pd.seen : 0;
         if (!pd) {
            features[`ep_${piece_id}`] = 0;
         } else {
            const value = VALUES[board.get(pd.sq)!.type];
            const hot = attackersOf(board, pd.sq, color === "w" ? "b" : "w").some(
               (a) => {
                  const t = board.get(a)!.type;
                  return t !== "k" && VALUES[t] < value;
               }
            );
            features[`ep_${piece_id}`] = hot ? 1 : 0;
         }
      }

      const king = kingSquare(board, color);
      features[`kvis_${color}`] = kingVision(board, king);
      features[`chk_${color}`] = attackersOf(board, king, color === "w" ? "b" : "w").length > 0 ? 1 : 0;

      for (let file = 0; file < 8; file++) {
         const fname = "abcdefgh"[file];
         const pawns: string[] = [];
         for (let r = 1; r <= 8; r++) {
            const sq = String.fromCharCode(97 + file) + r;
            const p = board.get(sq);
            if (p && p.type === "p" && p.color === color) pawns.push(sq);
         }
         if (pawns.length === 0) {
            features[`iso_${color}_${fname}`] = 0;
            features[`grd_${color}_${fname}`] = 0;
            features[`adv_${color}_${fname}`] = 0;
            continue;
         }
         const adjacent = [file - 1, file + 1].filter((f) => 0 <= f && f <= 7);
         // isolated = no friendly pawn on adjacent files, at ANY rank
         const isolated = !adjacent.some((f) => {
            for (let r = 1; r <= 8; r++) {
               const p = board.get(String.fromCharCode(97 + f) + r);
               if (p && p.type === "p" && p.color === color) return true;
            }
            return false;
         });
         features[`iso_${color}_${fname}`] = isolated ? 1 : 2;
         features[`grd_${color}_${fname}`] = pawns.reduce((acc, sq) => {
            const attackers = attackersOf(board, sq, color).filter((a) => board.get(a)!.type === "p");
            return acc + attackers.length;
         }, 0);
         const ranks = pawns.map((sq) => parseInt(sq[1]));
         features[`adv_${color}_${fname}`] = color === "w" ? Math.max(...ranks) : 9 - Math.min(...ranks);
      }

      let mat = 0;
      for (let f = 0; f < 8; f++) {
         for (let r = 1; r <= 8; r++) {
            const sq = String.fromCharCode(97 + f) + r;
            const p = board.get(sq);
            if (p && p.color === color && p.type !== "k") mat += VALUES[p.type];
         }
      }
      features[`mat_${color}`] = mat;
   }
   return features;
}
