// parity check: ts features vs python's, on real fixtures
import { Chess } from "chess.ts";
import { computeFeatures } from "./features";
import fixtures from "./parity_fixtures.json";

let failures = 0;
for (const fixture of fixtures as { fen: string; features: Record<string, number> }[]) {
   const board = new Chess(fixture.fen);
   const computed = computeFeatures(board);
   for (const [name, expected] of Object.entries(fixture.features)) {
      const got = computed[name];
      if (got !== expected) {
         console.log(`MISMATCH ${name}: ts=${got} py=${expected} @ ${fixture.fen}`);
         failures++;
      }
   }
}
console.log(failures === 0 ? `PARITY OK on ${fixtures.length} positions` : `${failures} mismatches`);
process.exit(failures === 0 ? 0 : 1);
