"""The report's figures, from train_test_data/nn_artifacts.npz."""

import matplotlib.pyplot as plt
import numpy as np

art = np.load("train_test_data/nn_artifacts.npz")
curves = art["curves"]  # (seeds, epochs, [epoch, train, val])

fig, ax = plt.subplots(figsize=(7, 4))
for seed_idx, curve in enumerate(curves):
   epochs = curve[:, 0]
   ax.plot(epochs, curve[:, 1], label=f"train (seed {seed_idx})", alpha=0.8)
   ax.plot(epochs, curve[:, 2], "--", label=f"val (seed {seed_idx})", alpha=0.8)
ax.set_xlabel("epoch")
ax.set_ylabel("mse (standardized eval)")
ax.set_title("Training curves: 3 seeds, 300k plies")
ax.legend(fontsize=7)
fig.savefig("train_test_data/fig-loss.png", dpi=150, bbox_inches="tight")

spearmans = art["test_spearmans"]
fig, ax = plt.subplots(figsize=(5, 4))
ax.bar(range(len(spearmans)), spearmans, color="#1a6dcc", alpha=0.8)
ax.axhline(
   spearmans.mean(), color="black", linestyle="--", label=f"mean {spearmans.mean():.3f}"
)
ax.axhline(0.058, color="red", linestyle=":", label="GMM baseline 0.058")
ax.set_xlabel("seed")
ax.set_ylabel("test spearman vs stockfish")
ax.set_title(f"NN test spearman: {spearmans.mean():.3f} ± {spearmans.std():.3f}")
ax.legend(fontsize=8)
fig.savefig("train_test_data/fig-spearman.png", dpi=150, bbox_inches="tight")
print("figures written")
