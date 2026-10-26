"""Report figures, generated from the CSV logs in results/.

    python plots.py           make every figure that has data available

Day 1 adds the learning curves (Fig A). Later days add the baseline chart
and the DDA traces.
"""

import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # draw to files only, never open a window
import matplotlib.pyplot as plt       # noqa: E402
import numpy as np                    # noqa: E402

import config                         # noqa: E402

FIGURES = Path("figures")
RESULTS = Path("results")
CONFIGS = {"S1R1": "no memory, no escape penalty",
           "S1R2": "no memory, escape penalty",
           "S2R1": "memory, no escape penalty",
           "S2R2": "memory + escape penalty (final)"}
COLOURS = {"S1R1": "#9aa0b0", "S1R2": "#d9a441", "S2R1": "#6f9fd8", "S2R2": "#c0392b"}
SMOOTHING = 1000                      # rolling window, in episodes


def seed_files(name):
    """Training CSVs for one config, e.g. train_S2R2_seed0.csv ... (not the tuning runs)."""
    pattern = re.compile(rf"train_{name}_seed\d+\.csv")
    return sorted(p for p in RESULTS.glob("train_*.csv") if pattern.fullmatch(p.name))


def read_caught(path):
    """The 'caught' column (0/1 per episode) of one training CSV."""
    with open(path, newline="") as f:
        return np.array([int(row["caught"]) for row in csv.DictReader(f)], dtype=float)


def rolling_mean(values, window):
    """Average of each window of `window` consecutive values."""
    kernel = np.ones(window) / window
    return np.convolve(values, kernel, mode="valid")


def learning_curves():
    """Fig A: catch rate during training, mean +/- std over seeds, one line per config."""
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    plotted = False
    for name, label in CONFIGS.items():
        files = seed_files(name)
        if not files:
            continue
        curves = np.array([rolling_mean(read_caught(f), SMOOTHING) for f in files])
        x = np.arange(curves.shape[1]) + SMOOTHING
        mean, std = curves.mean(axis=0), curves.std(axis=0)
        ax.plot(x, mean, color=COLOURS[name], lw=1.8, label=f"{name}: {label} (n={len(files)})")
        ax.fill_between(x, mean - std, mean + std, color=COLOURS[name], alpha=0.2, lw=0)
        plotted = True
    if not plotted:
        print("No training CSVs in results/ yet - run train.py first.")
        plt.close(fig)
        return
    ax.set_xlabel("Training episode (games against thief bots)")
    ax.set_ylabel(f"Catch rate (rolling {SMOOTHING})")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="lower right")
    ax.set_title("Learning curves, mean ± std over seeds (bot opponents)", fontsize=9)
    save(fig, "fig_a_learning_curves")


def training_summary(last=2000):
    """Print (and save) the final training catch rate per config: mean +/- std over seeds."""
    rows = []
    for name in CONFIGS:
        files = seed_files(name)
        if files:
            finals = [read_caught(f)[-last:].mean() for f in files]
            rows.append((name, len(files), np.mean(finals), np.std(finals)))
    if not rows:
        return
    print(f"\nCatch rate over the last {last} training episodes (mean ± std over seeds)")
    with open(RESULTS / "summary_training.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["config", "seeds", "mean_catch", "std_catch"])
        for name, n, mean, std in rows:
            print(f"  {name}  {mean:.1%} ± {std:.1%}  ({n} seeds)  {CONFIGS[name]}")
            writer.writerow([name, n, round(mean, 4), round(std, 4)])


def save(fig, name):
    """Save as PDF (for LaTeX) and PNG (for the README)."""
    FIGURES.mkdir(exist_ok=True)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=200)
    plt.close(fig)
    print(f"Saved figures/{name}.pdf and .png")


if __name__ == "__main__":
    assert config.EPISODES > SMOOTHING
    learning_curves()
    training_summary()
