"""assign5-config.toml at the repo root, as module-level constants."""

import tomllib
from pathlib import Path

with open(Path(__file__).parent.parent / "assign5-config.toml", "rb") as file:
   _TOML = tomllib.load(file)

_SCORING = _TOML["scoring"]
CENTIPAWN_CAP = float(_SCORING["centipawn_cap"])
M0 = float(_SCORING["m0"])
assert CENTIPAWN_CAP > 0
assert M0 > CENTIPAWN_CAP

STOCKFISH_LIMIT = int(_SCORING["stockfish_limit"])
assert STOCKFISH_LIMIT > 1

_DATA = _TOML["data"]
TRAIN_SPLIT_PERCENT = int(_DATA["train_split_percent"])
VAL_SPLIT_PERCENT = int(_DATA["val_split_percent"])
assert TRAIN_SPLIT_PERCENT > 0
assert VAL_SPLIT_PERCENT >= 0
assert TRAIN_SPLIT_PERCENT + VAL_SPLIT_PERCENT <= 100
WINSORIZE_CLIP = float(_DATA["winsorize_clip"])
assert WINSORIZE_CLIP > 1

_TRAINING = _TOML["training"]
HIDDEN_DIM = int(_TRAINING["hidden_dim"])
EPOCHS = int(_TRAINING["epochs"])
LEARNING_RATE = float(_TRAINING["learning_rate"])
BATCH_SIZE = int(_TRAINING["batch_size"])
NN_TRAIN_CAP = int(_TRAINING["nn_train_cap"])
NN_SEEDS = int(_TRAINING["nn_seeds"])
GMM_COMPONENTS = tuple(int(k) for k in _TRAINING["gmm_components"])
GMM_RESTARTS = int(_TRAINING["gmm_restarts"])
assert HIDDEN_DIM > 0
assert EPOCHS > 0
assert 0 < LEARNING_RATE < 1
assert BATCH_SIZE > 0
assert NN_TRAIN_CAP > 0
assert NN_SEEDS > 0
assert len(GMM_COMPONENTS) >= 3, "the assignment wants at least 3 values of k"
assert GMM_RESTARTS > 0

_EXTRACTION = _TOML["extraction"]
GAME_LIMIT = int(_EXTRACTION["game_limit"])
FLUSH_EVERY = int(_EXTRACTION["flush_every"])
VACUUM_EVERY = int(_EXTRACTION["vacuum_every"])
PARQUET_BATCH_SIZE = int(_EXTRACTION["parquet_batch_size"])
assert GAME_LIMIT > 0
assert FLUSH_EVERY > 0
assert VACUUM_EVERY > 0
assert PARQUET_BATCH_SIZE > 0
