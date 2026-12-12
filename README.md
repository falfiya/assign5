# assign5: A first go at a Chess Engine

*By GLM 5.3-flash and falfia*

This repository is multi-lingual! It uses `uv` for Python and `pnpm` for the TypeScript

## Data Extraction (Python, uv)

Dataset: https://huggingface.co/datasets/Lichess/standard-chess-games
put parquet files into the `py/parquet` folder.

```bash
cd py
uv run python create_train_test_data.py
```

Extracts features and stockfish labels from the parquet dumps into
`py/train_test_data/plies.sqlite3.zstd`

The extracted data can be downloaded and placed into `py/train_test_data`.

## Training (Python, uv)

```bash
cd py
uv run python train_gmm.py
uv run python train_nn.py
```

The trained models can be downloaded and placed into `models/gmm.json` and `models/nn.json` respectively.
