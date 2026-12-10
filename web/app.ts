import { Chess } from "chess.ts";
import { Chessground } from "@lichess-org/chessground";
import "@lichess-org/chessground/assets/chessground.base.css";
import "@lichess-org/chessground/assets/chessground.brown.css";
import "@lichess-org/chessground/assets/chessground.cburnett.css";
import "./style.css";
import { computeFeatures } from "./features";
import { GMM, NN } from "./models";

import gmmJson from "../models/gmm.json";
import nnJson from "../models/nn.json";

const gmm = new GMM(gmmJson);
const nn = new NN(nnJson);

const engines = { gmm, nn };
let currentEngine: "gmm" | "nn" = "nn";

const chess = new Chess();

function dests(): Map<string, string[]> {
   const d = new Map<string, string[]>();
   for (const m of chess.moves({ verbose: true }) as any[]) {
      const list = d.get(m.from) ?? [];
      list.push(m.to);
      d.set(m.from, list);
   }
   return d;
}

// plain minimax with alpha-beta; leaf eval = the selected model's opinion
function minimax(game: Chess, depth: number, alpha: number, beta: number, maximizing: boolean): number {
   if (depth === 0 || game.gameOver()) {
      return engines[currentEngine].predictScore(computeFeatures(game));
   }
   const moves = game.moves({ verbose: true }) as any[];
   if (maximizing) {
      let best = -Infinity;
      for (const m of moves) {
         game.move(m);
         best = Math.max(best, minimax(game, depth - 1, alpha, beta, false));
         game.undo();
         alpha = Math.max(alpha, best);
         if (beta <= alpha) break;
      }
      return best;
   }
   let best = Infinity;
   for (const m of moves) {
      game.move(m);
      best = Math.min(best, minimax(game, depth - 1, alpha, beta, true));
      game.undo();
      beta = Math.min(beta, best);
      if (beta <= alpha) break;
   }
   return best;
}

function engineMove() {
   const moves = chess.moves({ verbose: true }) as any[];
   if (moves.length === 0) return;
   let bestMove = moves[0];
   let bestScore = Infinity; // engine plays black: minimize white's eval
   for (const m of moves) {
      chess.move(m);
      const score = minimax(chess, 1, -Infinity, Infinity, true);
      chess.undo();
      if (score < bestScore) {
         bestScore = score;
         bestMove = m;
      }
   }
   chess.move(bestMove);
   render();
}

function render() {
   ground.set({
      fen: chess.fen(),
      turnColor: chess.turn() === "w" ? "white" : "black",
      movable: {
         color: chess.turn() === "w" ? "white" : "black",
         dests: dests(),
      },
   });
   const features = computeFeatures(chess);
   const score = engines[currentEngine].predictScore(features);
   (document.getElementById("features") as HTMLElement).textContent = `${currentEngine}: ${score.toFixed(2)}  |  ${chess.turn() === "w" ? "white" : "black"} to move`;
}

import { Config } from "@lichess-org/chessground/config";
function onPlayerMove(from: string, to: string) {
   chess.move({ from, to, promotion: "q" }); // barebones: auto-queen
   render();
}

const ground = Chessground(document.getElementById("chessground") as HTMLElement, {
   fen: chess.fen(),
   movable: {
      free: false,
      color: "white",
      events: { after: onPlayerMove },
   },
} as Config);

ground.viewOnly = false;
(document.getElementById("newgame") as HTMLElement).addEventListener("click", () => {
   chess.reset();
   render();
});
// the minimax blocks the main thread, so the button paints its disabled state
// first and the engine thinks after the next frame
(document.getElementById("engine-go") as HTMLElement).addEventListener("click", () => {
   const button = document.getElementById("engine-go") as HTMLButtonElement;
   button.disabled = true;
   button.textContent = "thinking...";
   setTimeout(() => {
      engineMove();
      button.disabled = false;
      button.textContent = "engine move";
   }, 50);
});
(document.getElementById("engine-toggle") as HTMLElement).addEventListener("click", () => {
   currentEngine = currentEngine === "nn" ? "gmm" : "nn";
   (document.getElementById("engine-name") as HTMLElement).textContent = `current engine: ${currentEngine}`;
});
render();
