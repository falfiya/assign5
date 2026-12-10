// static import of the model jsons so esbuild inlines them into the bundle

import gmmJson from "../models/gmm.json";
import nnJson from "../models/nn.json";

export interface ModelContract {
   feature_columns: string[];
   standardizer: { mean: number[]; std: number[] };
}

export function vectorize(contract: ModelContract, features: Record<string, number>): number[] {
   // the contract: same order, same standardization, winsorized like python
   return contract.feature_columns.map((name, i) => {
      const z = (features[name] - contract.standardizer.mean[i]) / contract.standardizer.std[i];
      return Math.max(-10, Math.min(10, z));
   });
}

export class GMM {
   private weights: number[];
   private means: number[][]; // (k, d)
   private vars: number[][]; // (k, d)
   private componentEvals: number[];

   constructor(private json: any) {
      this.weights = json.weights;
      this.means = json.means;
      this.vars = json.vars;
      this.componentEvals = json.component_evals;
   }

   // responsibilities r_k(x), in log space for stability
   private responsibilities(x: number[]): number[] {
      const logW = this.weights.map(Math.log);
      const logN = x.map((xi, d) => {
         const zi = x[d];
         return this.means.map((mu, k) => {
            const v = this.vars[k][d];
            return logW[k] - 0.5 * (Math.log(2 * Math.PI * v) + ((zi - mu[k]) ** 2) / v);
         });
      });
      // sum over d: log_joint[k] = logW[k] + sum_d logN
      const k = this.weights.length;
      const logJoint = new Array(k).fill(0);
      for (const row of logN) row.forEach((v, kk) => (logJoint[kk] += v));
      const m = Math.max(...logJoint);
      const exps = logJoint.map((v) => Math.exp(v - m));
      const norm = exps.reduce((a, b) => a + b, 0);
      return exps.map((e) => e / norm);
   }

   predictScore(features: Record<string, number>): number {
      const x = vectorize(this.json, features);
      const r = this.responsibilities(x);
      return r.reduce((acc, rk, k) => acc + rk * this.componentEvals[k], 0);
   }
}

export class NN {
   private w1: number[][]; // (in, hidden)
   private b1: number[];
   private w2: number[][]; // (hidden, out)
   private b2: number[];
   private yMean: number;
   private yStd: number;

   constructor(private json: any) {
      this.w1 = json.w1;
      this.b1 = json.b1;
      this.w2 = json.w2;
      this.b2 = json.b2;
      this.yMean = json.y_mean[0];
      this.yStd = json.y_std[0];
   }

   predictScore(features: Record<string, number>): number {
      const x = vectorize(this.json, features);
      const hidden = this.w1[0].map((_, h) => {
         const z = x.reduce((acc, xi, d) => acc + xi * this.w1[d][h], this.b1[h]);
         return Math.max(0, z); // relu
      });
      const zOut = hidden.reduce(
         (acc, _, h) => acc + hidden[h] * this.w2[h][0],
         this.b2[0]
      );
      return zOut * this.yStd + this.yMean; // un-standardize the label
   }
}
