"""From-scratch feed-forward network for chess eval regression.

One hidden layer, ReLU, MSE loss, mini-batch SGD. Everything by hand: the
forward pass, the chain rule, the optimizer. 83 standardized features in,
stockfish-eval-in-pawns out.
"""

import numpy as np

import config
from ply_db import PlyDB
from util import Standardizer


class SimpleNeuralNetwork:
   def __init__(
      self,
      input_dim: int,
      hidden_dim: int,
      output_dim: int = 1,
      random_state: int | None = None,
   ) -> None:
      rng = np.random.default_rng(random_state)
      # symmetric-amplitude init: small, scaled by fan-in so relu doesn't
      # saturate or vanish at birth
      self.W1 = rng.normal(0.0, np.sqrt(2.0 / input_dim), size=(input_dim, hidden_dim))
      self.b1 = np.zeros(hidden_dim)
      self.W2 = rng.normal(
         0.0, np.sqrt(2.0 / hidden_dim), size=(hidden_dim, output_dim)
      )
      self.b2 = np.zeros(output_dim)

   def forward(self, X: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
      """Predictions plus the activations backprop needs."""
      Z1 = X @ self.W1 + self.b1  # (n, hidden)
      A1 = np.maximum(Z1, 0.0)  # relu
      Y_hat = A1 @ self.W2 + self.b2  # (n, out)
      return Y_hat, {"X": X, "Z1": Z1, "A1": A1}

   def loss(self, y_pred: np.ndarray, y_true: np.ndarray) -> float:
      """MSE over every output dim."""
      return float(np.mean((y_pred - y_true) ** 2))

   def backward(
      self, y_pred: np.ndarray, y_true: np.ndarray, cache: dict[str, np.ndarray]
   ) -> dict[str, np.ndarray]:
      """dL/dW and dL/db for every parameter, by chain rule. MSE loss."""
      n = len(y_true)
      dY = 2.0 * (y_pred - y_true) / n  # (n, out)  dMSE/dy_hat
      dW2 = cache["A1"].T @ dY  # (hidden, out)
      db2 = dY.sum(axis=0)
      dA1 = dY @ self.W2.T  # (n, hidden)
      dZ1 = dA1 * (cache["Z1"] > 0.0)  # relu gate
      dW1 = cache["X"].T @ dZ1  # (in, hidden)
      db1 = dZ1.sum(axis=0)
      return {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}

   def step(self, gradients: dict[str, np.ndarray], learning_rate: float) -> None:
      """Vanilla gradient descent, in place."""
      for name, grad in gradients.items():
         setattr(self, name, getattr(self, name) - learning_rate * grad)

   def predict(self, X: np.ndarray) -> np.ndarray:
      return self.forward(X)[0].ravel()

   def fit(
      self,
      X_train: np.ndarray,
      y_train: np.ndarray,
      X_val: np.ndarray | None = None,
      y_val: np.ndarray | None = None,
      epochs: int = 100,
      learning_rate: float = 0.01,
      batch_size: int = 1024,
      seed: int = 0,
      loss_sample: slice = slice(None),
   ) -> list[tuple[int, float, float]]:
      """Mini-batch SGD; returns the (epoch, train loss, val loss) curve."""
      rng = np.random.default_rng(seed)
      y_train = y_train.reshape(-1, 1)
      # ravel: predict() is (n,), and (n,) - (n, 1) broadcasts to (n, n) -
      # a 70 GB val matrix that gets the process jetsamed
      if y_val is not None:
         y_val = y_val.reshape(-1)
      curve: list[tuple[int, float, float]] = []

      for epoch in range(1, epochs + 1):
         order = rng.permutation(len(X_train))
         for start in range(0, len(order), batch_size):
            idx = order[start : start + batch_size]
            y_hat, cache = self.forward(X_train[idx])
            self.step(self.backward(y_hat, y_train[idx], cache), learning_rate)

         train_loss = self.loss(
            self.predict(X_train[loss_sample]), y_train.ravel()[loss_sample]
         )  # loss_sample: callers pass a fixed slice to keep the epoch-end loss cheap
         if X_val is not None and y_val is not None:
            val_loss = self.loss(self.predict(X_val), y_val)
         else:
            val_loss = float("nan")
         curve.append((epoch, train_loss, val_loss))
         if epoch % 10 == 0 or epoch == 1:
            print(
               f"epoch {epoch:>4}: train {train_loss:.4f}  val {val_loss:.4f}",
               flush=True,
            )
      return curve


def spearman(a: np.ndarray, b: np.ndarray) -> float:
   ra = np.argsort(np.argsort(a)).astype(np.float64)
   rb = np.argsort(np.argsort(b)).astype(np.float64)
   return float(np.corrcoef(ra, rb)[0, 1])


if __name__ == "__main__":
   db = PlyDB("train_test_data/plies.sqlite3.zstd")
   # copies, not views: the box is memory-tight and jetsam kills the biggest
   # python process; peak stays ~500 MB this way
   x_train, y_train = db.load_split("train")
   x_train, y_train = (
      x_train[: config.NN_TRAIN_CAP].copy(),
      y_train[: config.NN_TRAIN_CAP].copy(),
   )

   scaler_x = Standardizer.fit(x_train)
   scaler_y = Standardizer.fit(y_train.reshape(-1, 1))
   x_train_z = scaler_x.apply(x_train)
   y_train_z = scaler_y.apply(y_train.reshape(-1, 1))
   del x_train, y_train

   x_val, y_val = db.load_split("val")
   x_val_z, y_val_z = scaler_x.apply(x_val), scaler_y.apply(y_val.reshape(-1, 1))
   del x_val

   x_test, y_test = db.load_split("test")
   x_test_z = scaler_x.apply(x_test)
   del x_test
   print(f"train {x_train_z.shape}  val {x_val_z.shape}  test {x_test_z.shape}")

   loss_sample = slice(None, 50_000)  # epoch-end train loss on a fixed sample
   curves: list[list[tuple[int, float, float]]] = []
   test_spearmans: list[float] = []
   for seed in range(config.NN_SEEDS):
      net = SimpleNeuralNetwork(
         x_train_z.shape[1], hidden_dim=config.HIDDEN_DIM, random_state=seed
      )
      curve = net.fit(
         x_train_z,
         y_train_z,
         x_val_z,
         y_val_z,
         epochs=config.EPOCHS,
         learning_rate=config.LEARNING_RATE,
         seed=seed,
      )
      preds = scaler_y.undo(net.predict(x_test_z))
      rho = spearman(preds, y_test)
      test_spearmans.append(rho)
      curves.append(curve)
      print(f"seed {seed}: test spearman {rho:.3f}", flush=True)

   print(
      f"spearman over 3 seeds: {np.mean(test_spearmans):.3f} +/- {np.std(test_spearmans):.3f}"
   )
   np.savez(
      "train_test_data/nn_artifacts.npz",
      curves=np.array(curves),
      test_spearmans=test_spearmans,
   )
   print("artifacts saved: train_test_data/nn_artifacts.npz")
