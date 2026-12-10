import { Chess } from "chess.ts";
import { computeFeatures } from "/Users/nicola/Documents/assign5/web/features";
import { GMM, NN } from "/Users/nicola/Documents/assign5/web/models";
import gmmJson from "/Users/nicola/Documents/assign5/models/gmm.json";
import nnJson from "/Users/nicola/Documents/assign5/models/nn.json";

const gmm = new GMM(gmmJson);
const nn = new NN(nnJson);
const chess = new Chess();

console.log("startpos features sample:", JSON.stringify(computeFeatures(chess)).slice(0, 120));

for (let ply = 1; ply <= 6; ply++) {
   const moves = chess.moves({ verbose: true }) as any[];
   let best = moves[0];
   let bestScore = ply % 2 === 1 ? -Infinity : Infinity;
   for (const m of moves) {
      chess.move(m);
      const score = (ply % 2 === 1 ? gmm : nn).predictScore(computeFeatures(chess));
      chess.undo();
      if (ply % 2 === 1 ? score > bestScore : score < bestScore) {
         bestScore = score;
         best = m;
      }
   }
   chess.move(best);
   console.log(`ply ${ply}: ${best.san ?? "?"} score ${bestScore.toFixed(3)}`);
}
console.log("engine loop completed");
