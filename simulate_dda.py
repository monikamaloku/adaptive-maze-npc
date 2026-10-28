"""The adaptation experiment (E4): does DDA keep each thief type in the 40-60% band?

    python simulate_dda.py

3 thief bots x DDA on / off x 5 seeds x 200 games, no window.
DDA off means the guard stays at a fixed Normal level.
Writes one row per game to results/dda_games.csv and a summary to
results/dda_summary.csv, and prints the summary.
"""

import csv
from pathlib import Path

import numpy as np

import config
from dda import DDAController, apply_level
from env import HeistGame
from evaluate import BOT_NAMES, play_one_game
from game_log import FIELDS
from guards import QGuard
from layouts import LAYOUTS
from thieves import make_thief

GAMES = 200
WARM_UP = 50          # summary statistics use games 51-200, after DDA has had time to settle


def run_session(thief_name, use_dda, seed, writer):
    """One 200-game session for one thief bot. Returns per-game (escaped, rolling rate, level)."""
    rng = np.random.default_rng(seed)
    guard = QGuard(config.Q_TABLE_PATH)
    dda = DDAController()
    names = list(LAYOUTS)
    game = HeistGame(names[0])
    history = []
    for number in range(1, GAMES + 1):
        level = dda.level
        apply_level(game, guard, dda.params)
        layout = names[rng.integers(len(names))]
        result = play_one_game(game, make_thief(thief_name), guard, rng, layout, dda.params["speed"])
        escaped = result == "escaped"
        if use_dda:
            dda.record(escaped)
        else:
            dda.results.append(int(escaped))          # still measure the rate, never change level
        rate = dda.escape_rate()
        history.append((escaped, rate, level))
        writer.writerow([f"{thief_name}_{'on' if use_dda else 'off'}_s{seed}", number, thief_name,
                         "q", layout, "on" if use_dda else "off", level, result, int(escaped),
                         game.turn, len(game.loot), game.score, round(rate, 3), dda.level])
    return history


def summarise(histories):
    """Mean escape rate and share of games inside the band, over games 51-200."""
    escape, in_band, final_level = [], [], []
    for history in histories:
        later = history[WARM_UP:]
        escape.append(np.mean([e for e, _, _ in later]))
        in_band.append(np.mean([config.DDA_TARGET_LOW <= r <= config.DDA_TARGET_HIGH for _, r, _ in later]))
        final_level.append(history[-1][2])
    return np.mean(escape), np.std(escape), np.mean(in_band), np.mean(final_level)


def main():
    """Run every thief x DDA setting x seed and print the summary table."""
    Path("results").mkdir(exist_ok=True)
    rows = []
    with open(Path("results") / "dda_games.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        print(f"{'thief':<9}{'DDA':<5}{'escape % (games 51-200)':<26}{'games in band':<16}final level")
        for thief_name in BOT_NAMES:
            for use_dda in (False, True):
                histories = [run_session(thief_name, use_dda, seed, writer) for seed in config.EVAL_SEEDS]
                mean, std, band, level = summarise(histories)
                label = "on" if use_dda else "off"
                print(f"{thief_name:<9}{label:<5}{f'{100 * mean:.0f}% ± {100 * std:.0f}':<26}"
                      f"{f'{100 * band:.0f}%':<16}{level:.1f}")
                rows.append([thief_name, label, round(100 * mean, 1), round(100 * std, 1),
                             round(100 * band, 1), round(level, 1)])
    with open(Path("results") / "dda_summary.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["thief", "dda", "escape_mean", "escape_std", "games_in_band_pct", "final_level"])
        writer.writerows(rows)
    print("\nSaved results/dda_games.csv and results/dda_summary.csv")


if __name__ == "__main__":
    main()
