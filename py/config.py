import tomllib
from pathlib import Path

with open(Path(__file__).parent.parent / "assign5-config.toml", "rb") as file:
   config = tomllib.load(file)

CENTIPAWN_CAP = float(config["scoring"]["centipawn_cap"])
assert CENTIPAWN_CAP > 0

M0 = float(config["scoring"]["m0"])
assert M0 > CENTIPAWN_CAP

STOCKFISH_LIMIT = int(config["scoring"]["stockfish_limit"])
assert STOCKFISH_LIMIT > 1

PARQUET_BATCH_SIZE = int(config["train_test_data"]["parquet_batch_size"])
assert PARQUET_BATCH_SIZE > 10
