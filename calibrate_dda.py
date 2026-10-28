"""Check the difficulty ladder: thief escape rate at every fixed level (Task 3.1).

    python calibrate_dda.py

Good calibration means every thief type has at least one level inside the
40-60% target band, so DDA can always find a fair level. Saves the table to
results/dda_calibration.csv for the report appendix.
"""

import csv
from pathlib import Path

import numpy as np

import config
from dda import apply_level
from env import HeistGame
from evaluate import BOT_NAMES, play_one_game
from guards import QGuard
from layouts import LAYOUTS
from thieves import make_thief

GAMES = 300


def escape_rate_at(params, thief_name, rng):
    """Escape rate (%) of one thief bot against the learning guard at one level."""
    guard = QGuard(config.Q_TABLE_PATH)
    game = HeistGame(list(LAYOUTS)[0])
    apply_level(game, guard, params)
    names = list(LAYOUTS)
    results = [play_one_game(game, make_thief(thief_name), guard, rng, names[i % 3], params["speed"])
               for i in range(GAMES)]
    return 100 * results.count("escaped") / GAMES


def main():
    """Print and save the level x thief table of escape rates."""
    rng = np.random.default_rng(config.EVAL_SEEDS[0])
    print(f"Escape % against the learning guard, {GAMES} games per cell (bot thieves)\n")
    print(f"{'level':<14}" + "".join(f"{b:>10}" for b in BOT_NAMES))
    rows = []
    for number, params in enumerate(config.DDA_LEVELS, start=1):
        rates = [escape_rate_at(params, bot, rng) for bot in BOT_NAMES]
        print(f"{number} {params['name']:<12}" + "".join(f"{r:>9.0f}%" for r in rates))
        rows.append([number, params["name"], params["vision"], params["hearing"],
                     params["mistake_rate"], params["speed"]] + [round(r, 1) for r in rates])
    Path("results").mkdir(exist_ok=True)
    with open(Path("results") / "dda_calibration.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["level", "name", "vision", "hearing", "mistake_rate", "speed"] +
                        [f"escape_{b}" for b in BOT_NAMES])
        writer.writerows(rows)
    print("\nSaved results/dda_calibration.csv")
    print("Check: each column should have a level between 40% and 60%.")


if __name__ == "__main__":
    main()
