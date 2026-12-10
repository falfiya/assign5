# LLM GENERATED CODE, NOT REVIEWED BY A HUMAN
"""Diagonal-covariance GMM trained by EM, from scratch.

Covariance choice: diagonal. The features are bounded counts in comparable
ranges (0..39), a full covariance would cost d*(d+1)/2 = 3486 parameters per
component against 31k plies, and the per-dimension variances are the
interpretable part (how wide each principle's spread is within a component).
No standardization: per-dimension variances absorb the scale differences.
"""

import numpy as np

import config
from util import Standardizer


def logsumexp(a: np.ndarray, axis: int) -> np.ndarray:
   m = np.max(a, axis=axis, keepdims=True)
   out = m + np.log(np.exp(a - m).sum(axis=axis, keepdims=True))
   return np.squeeze(out, axis=axis)


class GaussianMixtureEM:
   def __init__(
      self,
      n_components: int,
      max_iter: int = 500,
      tol: float = 1e-6,
      random_state: int | None = None,
      min_var: float = 1e-6,
   ) -> None:
      self.n_components = n_components
      self.max_iter = max_iter
      self.tol = tol
      self.random_state = random_state
      self.min_var = min_var
      self.weights_: np.ndarray
      self.means_: np.ndarray
      self.vars_: np.ndarray
      self.n_iter_: int

   def _initialize(self, x: np.ndarray) -> None:
      # k-means++ seeding: spreads the means over the data instead of
      # collapsing on one cluster
      self._rng = np.random.default_rng(self.random_state)
      rng = self._rng
      n = len(x)
      means = [x[rng.integers(n)]]
      for _ in range(1, self.n_components):
         d2 = np.min(
            ((x[:, None, :] - np.stack(means)[None]) ** 2).sum(axis=-1), axis=1
         )
         total = d2.sum()
         if total == 0.0:
            means.append(x[rng.integers(n)])
         else:
            means.append(x[rng.choice(n, p=d2 / total)])
      self.means_ = np.stack(means)
      self.vars_ = np.maximum(
         np.broadcast_to(x.var(axis=0), (self.n_components, x.shape[1])).copy(),
         self.min_var,
      )
      self.weights_ = np.full(self.n_components, 1.0 / self.n_components)

   def _log_gaussian(self, x: np.ndarray) -> np.ndarray:
      """Log N(x_i | mean_k, diag(var_k)) for every i, k. Shape (n, k).

      Quadratic expansion, no (n, k, d) temporary: at a million plies that
      array would be hundreds of GB.
      """
      inv_var = 1.0 / self.vars_  # (k, d)
      quad = (
         (x * x) @ inv_var.T
         - 2.0 * (x @ (self.means_ * inv_var).T)
         + ((self.means_ * self.means_) * inv_var).sum(axis=1)[None]
      )
      return -0.5 * (np.log(2 * np.pi * self.vars_).sum(axis=1)[None] + quad)

   def e_step(self, x: np.ndarray) -> np.ndarray:
      """Posterior responsibilities, shape (n, k)."""
      log_joint = np.log(self.weights_)[None] + self._log_gaussian(x)
      log_norm = logsumexp(log_joint, axis=1)
      return np.exp(log_joint - log_norm[:, None])

   def m_step(self, x: np.ndarray, resp: np.ndarray) -> None:
      counts = resp.sum(axis=0)  # (k,)
      alive = counts > 1e-8
      # divide by 1 for dead slots: 0/0 is nan, and nan does not survive the
      # var floor; the dead slots are overwritten below
      denom = np.where(alive, counts, 1.0)[:, None]
      self.weights_ = counts / len(x)
      self.means_ = resp.T @ x / denom
      # E[x^2] - E[x]^2 per component: same trick, no (n, k, d) temporary
      self.vars_ = np.maximum(
         (resp.T @ (x * x)) / denom - self.means_ * self.means_,
         self.min_var,
      )
      # a dead component has no mass and log(0) weight would keep its
      # responsibility at exactly 0 forever: reseed it on a real point and
      # give it a small positive weight so it can compete again
      empty = ~alive
      if empty.any():
         for k in np.flatnonzero(empty):
            self.means_[k] = x[self._rng.integers(len(x))]
            self.vars_[k] = np.maximum(x.var(axis=0), self.min_var)
            self.weights_[k] = 1.0 / (10 * len(x))
         self.weights_ /= self.weights_.sum()

   def fit(self, x: np.ndarray) -> "GaussianMixtureEM":
      self._initialize(x)
      prev_ll = -np.inf
      for self.n_iter_ in range(self.max_iter):
         resp = self.e_step(x)
         self.m_step(x, resp)
         ll = self.score(x)
         # no abs(): a DECREASE in ll is a bug signal (EM is non-decreasing
         # up to our variance floor), so falling through on it would hide it
         if ll - prev_ll < self.tol:
            break
         prev_ll = ll
      self.n_iter_ += 1
      return self

   def score(self, x: np.ndarray) -> float:
      """Mean log-likelihood per example."""
      return float(
         logsumexp(np.log(self.weights_)[None] + self._log_gaussian(x), axis=1).mean()
      )

   def predict_proba(self, x: np.ndarray) -> np.ndarray:
      return self.e_step(x)

   def predict(self, x: np.ndarray) -> np.ndarray:
      return self.predict_proba(x).argmax(axis=1)

   def bic(self, x: np.ndarray) -> float:
      """BIC = -2 LL + p ln(n); lower is better."""
      n, d = x.shape
      p = 2 * self.n_components * d + (self.n_components - 1)
      return -2 * self.score(x) * n + p * np.log(n)

   def fit_eval_means(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
      """Per-component mean eval: each bell's verdict on the positions inside it."""
      resp = self.e_step(x)
      counts = resp.sum(axis=0)
      self.component_evals_ = (resp.T @ y) / np.maximum(counts, 1e-8)
      return self.component_evals_

   def predict_eval(self, x: np.ndarray) -> np.ndarray:
      """Eval guess: mix every bell's verdict, weighted by responsibility."""
      return self.e_step(x) @ self.component_evals_


def best_of(
   x: np.ndarray, n_components: int, n_init: int, seed: int = 0
) -> GaussianMixtureEM:
   """Fit n_init times, return the model with the best log-likelihood."""
   models = [
      GaussianMixtureEM(n_components, random_state=seed + i).fit(x)
      for i in range(n_init)
   ]
   return max(models, key=lambda m: m.score(x))


if __name__ == "__main__":
   from ply_db import PlyDB

   x_train, y_train = PlyDB("train_test_data/plies.sqlite3.zstd").load_split("train")
   x_val, y_val = PlyDB("train_test_data/plies.sqlite3.zstd").load_split("val")
   print(f"train {x_train.shape}  val {x_val.shape}")

   scaler = Standardizer.fit(x_train)
   x_train_z, x_val_z = scaler.apply(x_train), scaler.apply(x_val)
   for k in config.GMM_COMPONENTS:
      model = best_of(x_train_z, k, n_init=config.GMM_RESTARTS)
      component_evals = model.fit_eval_means(x_train_z, y_train)
      preds = model.predict_eval(x_val_z)
      ra = np.argsort(np.argsort(preds)).astype(np.float64)
      rb = np.argsort(np.argsort(y_val)).astype(np.float64)
      rho = float(np.corrcoef(ra, rb)[0, 1])
      print(
         f"k={k:>3}: ll={model.score(x_train_z):9.3f}  bic={model.bic(x_train_z):14.0f}  "
         f"eval-means [{component_evals.min():+.2f}, {component_evals.max():+.2f}]  "
         f"val spearman {rho:+.3f}"
      )
