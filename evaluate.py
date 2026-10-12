"""Headless games (no window) and the baseline results table.

Run `python evaluate.py` to print how often each baseline guard catches
each thief bot. Week 2 adds the learning guard to this table.
"""

import argparse

import numpy as np

import config
from env import HeistGame
from guards import GUARD_NAMES, make_guard
from layouts import LAYOUTS
from thieves import make_thief

BOT_NAMES = ["novice", "average", "expert"]


def play_one_game(game, thief, guard, rng, layout_name):
    """Play one full game with no window and return how it ended."""
    game.reset(layout_name, rng)
    while game.status == "running":
        game.move_thief(thief.choose_move(game, rng))
        if game.status != "running":
            break
        game.update_senses()
        game.move_guard(guard.choose_move(game, rng))
        game.end_turn()
    return game.status


def run_games(n, thief, guard, rng):
    """Play n games, cycling through the 3 layouts. Return the rate of each result."""
    counts = {"caught": 0, "escaped": 0, "timeout": 0}
    layout_names = list(LAYOUTS)
    game = HeistGame(layout_names[0])
    for i in range(n):
        layout = layout_names[i % len(layout_names)]
        counts[play_one_game(game, thief, guard, rng, layout)] += 1
    return {result: count / n for result, count in counts.items()}


def print_baseline_table(n_games, seed):
    """Print catch, escape and timeout rates for every (guard, thief) pair."""
    rng = np.random.default_rng(seed)
    print(f"{n_games} games per cell, seed {seed}. Cells: catch % / escape % / timeout %\n")
    print(f"{'guard':<10}" + "".join(f"{bot:>22}" for bot in BOT_NAMES))
    for guard_name in GUARD_NAMES:
        row = f"{guard_name:<10}"
        for bot_name in BOT_NAMES:
            rates = run_games(n_games, make_thief(bot_name), make_guard(guard_name), rng)
            cell = f"{rates['caught']:.0%} / {rates['escaped']:.0%} / {rates['timeout']:.0%}"
            row += f"{cell:>22}"
        print(row)


def parse_args():
    """Read --games and --seed from the command line."""
    parser = argparse.ArgumentParser(description="Baseline guards vs thief bots.")
    parser.add_argument("--games", type=int, default=config.BASELINE_GAMES)
    parser.add_argument("--seed", type=int, default=config.BASELINE_SEED)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    print_baseline_table(args.games, args.seed)
