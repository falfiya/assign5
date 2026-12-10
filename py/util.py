import numpy as np


def clamp(x: float, lo: float, hi: float) -> float:
   return max(lo, min(hi, x))


def lichess_game_id(url: str) -> str:
   """'https://lichess.org/game/PHuNIiWHajKh' -> 'PHuNIiWHajKh'."""
   return url.rsplit("/", 1)[-1]


class Standardizer:
   """Per-feature z-scaling. Both models fit on standardized features, and the
   mean/std travel to the ts side inside model.json, so the spaces stay identical."""

   def __init__(self, mean: np.ndarray, std: np.ndarray) -> None:
      self.mean = mean
      self.std = std

   @classmethod
   def fit(cls, x: np.ndarray) -> "Standardizer":
      # constant features (std 0) would poison the divide; they carry no
      # information anyway, so their std is floored and they just become 0
      std = np.maximum(x.std(axis=0), 1e-8)
      return cls(x.mean(axis=0), std)

   def apply(self, x: np.ndarray) -> np.ndarray:
      # near-constant features (std floored) would produce 1e8-scale z-scores;
      # winsorize so one rare outlier cannot explode a forward pass
      import config

      return np.clip(
         (x - self.mean) / self.std, -config.WINSORIZE_CLIP, config.WINSORIZE_CLIP
      )

   def undo(self, z: np.ndarray) -> np.ndarray:
      return z * self.std + self.mean
