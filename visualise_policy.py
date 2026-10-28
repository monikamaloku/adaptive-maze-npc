"""Pictures of what the guard learned (interpretability).

    python visualise_policy.py

Fig D  Policy arrow maps: for one fixed situation, the guard's best action on
       every floor tile, after 1,000 / 5,000 / 40,000 training games.
       Situation: a vase has just been stolen (alarm), the guard last heard the
       thief next to it and has lost track of it.
Fig E  Heat maps: where the guard spends its time during 300 games against
       the expert thief bot, early (5,000 games) vs fully trained.

Uses the final configuration S2R2, seed 4 (the default guard).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt       # noqa: E402
import numpy as np                    # noqa: E402

import config                         # noqa: E402
from env import HeistGame             # noqa: E402
from evaluate import play_one_game    # noqa: E402
from guards import QGuard             # noqa: E402
from state import encode_state        # noqa: E402
from thieves import make_thief        # noqa: E402

STEM = "q_S2R2_seed4"
SNAPSHOTS = [("after 1,000 games", f"models/{STEM}_ep1000.npy"),
             ("after 5,000 games", f"models/{STEM}_ep5000.npy"),
             ("after 40,000 games (final)", f"models/{STEM}.npy")]
LAYOUT = "Wings"
ARROWS = {0: (0, 0.32), 1: (0, -0.32), 2: (-0.32, 0), 3: (0.32, 0)}   # (dx, dy) in plot units, y up


def draw_museum(ax, game, values=None, cmap="Blues", label=None):
    """Walls, an optional colour per floor tile, treasures and exits."""
    n = config.GRID_SIZE
    image = np.full((n, n), np.nan)
    if values is not None:
        image = np.where(game.grid == 0, values, np.nan)
    mesh = ax.imshow(image, cmap=cmap, origin="upper", extent=(-0.5, n - 0.5, n - 0.5, -0.5))
    walls = np.ma.masked_where(game.grid == 0, game.grid)
    ax.imshow(walls, cmap="Greys", vmin=0, vmax=1.4, origin="upper", extent=(-0.5, n - 0.5, n - 0.5, -0.5))
    for r, c in game.treasures:                # treasures still on display
        ax.plot(c, r, marker="D", ms=7, color="#1baf7a", mec="white", mew=1)
    for r, c in game.exits:
        ax.plot(c, r, marker="s", ms=11, mfc="none", mec="#1baf7a", mew=2)
    ax.set_xticks([])
    ax.set_yticks([])
    if label:
        ax.set_title(label, fontsize=8)
    return mesh


def policy_map(ax, q_table, game, title):
    """Best action (arrow, or dot for Wait) and best Q-value (colour) on every floor tile."""
    n = config.GRID_SIZE
    best_value = np.full((n, n), np.nan)
    actions = {}
    for r in range(n):
        for c in range(n):
            if game.grid[r, c]:
                continue
            game.guard_pos = (r, c)
            row = q_table[encode_state(game)]
            best_value[r, c] = row.max()
            actions[(r, c)] = int(np.argmax(row))
    mesh = draw_museum(ax, game, best_value, label=title)
    for (r, c), action in actions.items():
        if action == config.WAIT:
            ax.plot(c, r, "o", ms=4, color="#2b2b2b")
        else:
            dx, dy = ARROWS[action]
            ax.arrow(c - dx / 2, r + dy / 2, dx, -dy, head_width=0.18, head_length=0.15,
                     length_includes_head=True, color="#2b2b2b", lw=1)
    lr, lc = game.last_known
    ax.plot(lc, lr, "x", ms=9, mew=2.5, color="#eb6834")
    return mesh


def fig_policy_maps():
    """Fig D: three snapshots of the guard's policy in the same situation."""
    game = HeistGame(LAYOUT)
    game.loot = ["V"]                          # alarm: the vase at (2, 2) was stolen
    game.treasures = [t for t in game.treasures if t != (2, 2)]
    game.guard_senses = "none"
    game.last_known = (2, 3)                   # last heard next to the stolen vase
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    for ax, (title, path) in zip(axes, SNAPSHOTS):
        if not Path(path).exists():
            print(f"Missing {path} - run: python train.py --seed 4 --make-default")
            plt.close(fig)
            return
        mesh = policy_map(ax, np.load(path), game, title)
    bar = fig.colorbar(mesh, ax=axes, fraction=0.02, pad=0.02)
    bar.set_label("best Q-value", fontsize=7)
    fig.suptitle(f"{LAYOUT}: vase stolen, thief last heard at the orange x, guard has lost track. "
                 "Arrow = best action, dot = wait, diamond = treasure, green squares = exits", fontsize=8)
    save(fig, "fig_d_policy_maps")


def visit_counts(q_path, games=300, seed=100):
    """How often the guard stands on each tile during games against the expert bot."""
    rng = np.random.default_rng(seed)
    guard = QGuard(q_path)
    game = HeistGame(LAYOUT)
    counts = np.zeros((config.GRID_SIZE, config.GRID_SIZE))
    original = guard.choose_move

    def counting_choose(g, r):
        counts[g.guard_pos] += 1
        return original(g, r)

    guard.choose_move = counting_choose
    for _ in range(games):
        play_one_game(game, make_thief("expert"), guard, rng, LAYOUT)
    return counts / counts.sum(), game


def fig_heat_maps():
    """Fig E: where the guard spends its time, early vs fully trained."""
    fig, axes = plt.subplots(1, 2, figsize=(5.4, 2.9))
    for ax, (title, path) in zip(axes, SNAPSHOTS[1:]):
        share, game = visit_counts(path)
        mesh = draw_museum(ax, game, share * 100, cmap="Oranges", label=title)
    bar = fig.colorbar(mesh, ax=axes, fraction=0.03, pad=0.03)
    bar.set_label("% of guard turns on tile", fontsize=7)
    fig.suptitle(f"{LAYOUT}: where the guard spends its time (300 games vs expert thief bot)", fontsize=8)
    save(fig, "fig_e_heat_maps")


def save(fig, name):
    """Save as PDF (for LaTeX) and PNG."""
    Path("figures").mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(Path("figures") / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figures/{name}.pdf and .png")


if __name__ == "__main__":
    fig_policy_maps()
    fig_heat_maps()
