"""Report figures, generated from the CSV logs in results/.

    python plots.py           make every figure that has data available

Fig A  learning curves (from train.py --all)
Fig B  learned guard vs baseline guards (from evaluate.py --report)
Fig C  difficulty adjustment over 200 games (from simulate_dda.py)
Fig F  your own play session with DDA on (from the newest play log with a human player)
Figs A-C come from bot opponents and Fig F from a human; each title says which.
"""

import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # draw to files only, never open a window
import matplotlib.pyplot as plt       # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np                    # noqa: E402

import config                         # noqa: E402

FIGURES = Path("figures")
RESULTS = Path("results")
CONFIGS = {"S1R1": "no memory, no escape penalty",
           "S1R2": "no memory, escape penalty",
           "S2R1": "memory, no escape penalty",
           "S2R2": "memory + escape penalty (final)"}
# Fixed categorical order (colour-blind checked): blue, orange, aqua, yellow.
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
COLOURS = dict(zip(CONFIGS, PALETTE))
GUARD_COLOURS = dict(zip(["random", "greedy", "chase", "q"], PALETTE))
GUARD_LABELS = {"random": "Random", "greedy": "Greedy", "chase": "Chase", "q": "Q-learning (ours)"}
INK, MUTED, GRID = "#2b2b2b", "#6b6b6b", "#e4e4e0"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})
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


def read_rows(path):
    """All rows of a CSV file as dictionaries."""
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def baseline_bars():
    """Fig B: thief escape rate per guard and thief type, mean ± std (lower = better guard)."""
    path = RESULTS / "summary_baselines.csv"
    if not path.exists():
        print("No results/summary_baselines.csv yet - run: python evaluate.py --report")
        return
    rows = read_rows(path)
    thieves = ["novice", "average", "expert"]
    guards = [g for g in GUARD_COLOURS if any(r["guard"] == g for r in rows)]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    width = 0.8 / len(guards)
    for i, guard in enumerate(guards):
        values = {r["thief"]: r for r in rows if r["guard"] == guard}
        means = [float(values[t]["escape_mean"]) for t in thieves]
        stds = [float(values[t]["escape_std"]) for t in thieves]
        x = np.arange(len(thieves)) + (i - (len(guards) - 1) / 2) * width
        ax.bar(x, means, width * 0.92, yerr=stds, color=GUARD_COLOURS[guard], label=GUARD_LABELS[guard],
               error_kw={"elinewidth": 1, "capsize": 2, "ecolor": INK}, edgecolor="white", linewidth=1)
        for xi, m, sd in zip(x, means, stds):
            ax.text(xi, m + sd + 1.5, f"{m:.0f}", ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(np.arange(len(thieves)), [f"{t.capitalize()} thief" for t in thieves])
    ax.set_ylabel("Thief escape rate (%)  ·  lower = stronger guard")
    ax.set_ylim(0, 112)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7, ncol=4, loc="upper left", frameon=False)
    ax.set_title("Learned guard vs hand-written guards (bot thieves, Normal senses, mean ± std)", fontsize=9)
    save(fig, "fig_b_baselines")


def dda_traces():
    """Fig C: rolling escape rate over 200 games, DDA off vs on, per thief; level below (no dual axis)."""
    path = RESULTS / "dda_games.csv"
    if not path.exists():
        print("No results/dda_games.csv yet - run: python simulate_dda.py")
        return
    rows = read_rows(path)
    thieves = ["novice", "average", "expert"]
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 3.8), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1]})
    for col, thief in enumerate(thieves):
        top, bottom = axes[0, col], axes[1, col]
        top.axhspan(100 * config.DDA_TARGET_LOW, 100 * config.DDA_TARGET_HIGH, color="#1baf7a", alpha=0.15, lw=0)
        for dda, colour, label in (("off", "#8a8a8a", "DDA off (fixed Normal)"), ("on", PALETTE[0], "DDA on")):
            sessions = {}
            for r in rows:
                if r["player"] == thief and r["dda"] == dda:
                    sessions.setdefault(r["session"], []).append(r)
            rates = np.array([[100 * float(r["escape_rate"]) for r in s] for s in sessions.values()])
            levels = np.array([[int(r["level"]) for r in s] for s in sessions.values()])
            games = np.arange(1, rates.shape[1] + 1)
            top.plot(games, rates.mean(0), color=colour, lw=1.6, label=label)
            top.fill_between(games, rates.mean(0) - rates.std(0), rates.mean(0) + rates.std(0),
                             color=colour, alpha=0.15, lw=0)
            if dda == "on":
                bottom.step(games, levels.mean(0), where="post", color=colour, lw=1.6)
        top.set_title(f"{thief.capitalize()} thief bot", fontsize=9)
        top.set_ylim(0, 100)
        bottom.set_ylim(0.5, 5.5)
        bottom.set_yticks([1, 3, 5])
        bottom.set_xlabel("Game")
        for ax in (top, bottom):
            ax.grid(color=GRID)
            ax.set_axisbelow(True)
    axes[0, 0].set_ylabel("Escape rate,\nlast 10 games (%)")
    axes[1, 0].set_ylabel("DDA level\n(mean)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles.append(Patch(color="#1baf7a", alpha=0.25))
    labels.append("target band 40-60%")
    axes[0, 0].legend(handles, labels, fontsize=7, loc="upper right", frameon=False)
    fig.suptitle("Difficulty adjustment keeps every thief type near the 40-60% band (5 seeds, mean ± std)",
                 fontsize=9)
    save(fig, "fig_c_dda")


def human_session():
    """Fig F: the newest human play log: each game's result and the DDA level (anecdotal, n=1)."""
    logs = sorted(RESULTS.glob("play_log_*.csv"))
    rows = []
    for path in reversed(logs):
        rows = [r for r in read_rows(path) if r["player"] == "human"]
        if len(rows) >= 5:
            break
    if len(rows) < 5:
        print("No human play log with 5+ games yet - play: python play.py")
        return
    games = np.arange(1, len(rows) + 1)
    escaped = np.array([int(r["escaped"]) for r in rows])
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(6.4, 3.0), sharex=True,
                                      gridspec_kw={"height_ratios": [1.6, 1]})
    top.axhspan(100 * config.DDA_TARGET_LOW, 100 * config.DDA_TARGET_HIGH, color="#1baf7a", alpha=0.15, lw=0)
    top.plot(games, [100 * float(r["escape_rate"]) for r in rows], color=PALETTE[0], lw=1.6,
             label="escape rate, last 10 games")
    top.scatter(games, np.where(escaped == 1, 96, 4), s=14, color=np.where(escaped == 1, PALETTE[2], PALETTE[1]),
                zorder=3, label="each game (top = escaped, bottom = not)")
    top.set_ylim(0, 100)
    top.set_ylabel("Escape %")
    top.legend(fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
    bottom.step(games, [int(r["level"]) for r in rows], where="mid", color=PALETTE[0], lw=1.6)
    bottom.set_ylim(0.5, 5.5)
    bottom.set_yticks([1, 3, 5])
    bottom.set_ylabel("DDA level")
    bottom.set_xlabel("Game")
    bottom.set_xticks(range(5, len(rows) + 1, 5))
    for ax in (top, bottom):
        ax.grid(color=GRID)
        ax.set_axisbelow(True)
    fig.suptitle(f"Human play session with DDA on ({len(rows)} games, one player: anecdotal)", fontsize=9, y=1.02)
    save(fig, "fig_f_human_session")


def save(fig, name):
    """Save as PDF (for LaTeX) and PNG (for the README)."""
    FIGURES.mkdir(exist_ok=True)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figures/{name}.pdf and .png")


if __name__ == "__main__":
    assert config.EPISODES > SMOOTHING
    learning_curves()
    training_summary()
    baseline_bars()
    dda_traces()
    human_session()
