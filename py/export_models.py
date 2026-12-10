"""Fit both models on the extracted corpus and dump them to ../models as json.

The jsons are self-contained: each carries the feature column contract and the
standardizer, because the ts side must reproduce the exact feature space.
"""

import json
from pathlib import Path


from ply_db import PlyDB, FEATURE_COLUMNS
from train_gmm import GaussianMixtureEM
from train_nn import SimpleNeuralNetwork
from util import Standardizer

MODELS = Path(__file__).parent.parent / "models"


def export() -> None:
   db = PlyDB("train_test_data/plies.sqlite3.zstd")
   x_train, y_train = db.load_split("train")
   x_train, y_train = x_train[:300_000].copy(), y_train[:300_000].copy()

   scaler_x = Standardizer.fit(x_train)
   standardizer = {"mean": scaler_x.mean.tolist(), "std": scaler_x.std.tolist()}
   x_z = scaler_x.apply(x_train)

   # gmm: k=20, single restart for the demo model
   gmm = GaussianMixtureEM(20, random_state=0).fit(x_z)
   component_evals = gmm.fit_eval_means(x_z, y_train)
   gmm_json = {
      "feature_columns": list(FEATURE_COLUMNS),
      "standardizer": standardizer,
      "weights": gmm.weights_.tolist(),
      "means": gmm.means_.tolist(),
      "vars": gmm.vars_.tolist(),
      "component_evals": component_evals.tolist(),
   }
   (MODELS / "gmm.json").write_text(json.dumps(gmm_json))

   # nn: hidden 64, the same standardizer, y standardized too
   scaler_y = Standardizer.fit(y_train.reshape(-1, 1))
   y_z = scaler_y.apply(y_train.reshape(-1, 1))
   net = SimpleNeuralNetwork(x_z.shape[1], hidden_dim=64, random_state=0)
   net.fit(x_z, y_z, epochs=30, learning_rate=0.01)
   nn_json = {
      "feature_columns": list(FEATURE_COLUMNS),
      "standardizer": standardizer,
      "y_mean": scaler_y.mean.tolist(),
      "y_std": scaler_y.std.tolist(),
      "w1": net.W1.tolist(),
      "b1": net.b1.tolist(),
      "w2": net.W2.tolist(),
      "b2": net.b2.tolist(),
   }
   (MODELS / "nn.json").write_text(json.dumps(nn_json))
   print(f"wrote {MODELS}/gmm.json and {MODELS}/nn.json")


if __name__ == "__main__":
   export()
