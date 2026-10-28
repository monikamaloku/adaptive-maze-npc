"""Headless games (no window) and the baseline comparison table.

Examples:
    python evaluate.py                      all guards vs all thieves (Q included once trained)
    python evaluate.py --by-museum          the same, split by museum
    python evaluate.py --q-table models/q_S1R1_seed0.npy   evaluate a specific Q-table
    python evaluate.py --ablation           all 20 trained tables: mean ± std per config
    python evaluate.py --tuning             the alpha/gamma sweep tables
    python evaluate.py --report             baseline comparison with error bars, for the report figure

Evaluation uses seed 100 by default: a seed never used in training.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

import config
from env import HeistGame, play_turn
from guards import GUARD_NAMES, QGuard, make_guard
from layouts import LAYOUTS
from thieves import make_thief

BOT_NAMES = ["novice", "average", "expert"]


def play_one_game(game, thief, guard, rng, layout_name, speed=1.0):
    """Play one full game with no window and return how it ended."""
    game.reset(layout_name, rng)
    while game.status == "running":
        play_turn(game, thief.choose_move(game, rng), guard, rng, speed)
    return game.status


def run_games(n, thief, guard, rng, layout_names=None):
    """Play n games, cycling through the layouts. Return the rate of each result,
    plus "points": the thief's average banked points per game (0 unless it escapes)."""
    counts = {"caught": 0, "escaped": 0, "timeout": 0}
    points = 0
    layout_names = layout_names or list(LAYOUTS)
    game = HeistGame(layout_names[0])
    for i in range(n):
        layout = layout_names[i % len(layout_names)]
        counts[play_one_game(game, thief, guard, rng, layout)] += 1
        points += game.score
    rates = {result: count / n for result, count in counts.items()}
    rates["points"] = points / n
    return rates


def available_guards(q_table_path):
    """All guard names, leaving out 'q' if no Q-table has been trained yet."""
    if Path(q_table_path).exists():
        return GUARD_NAMES
    print(f"(No Q-table at {q_table_path} yet, so the learning guard is left out.)\n")
    return [g for g in GUARD_NAMES if g != "q"]


def print_table(n_games, seed, q_table_path, layout_names=None):
    """Print catch, escape and timeout rates for every (guard, thief) pair."""
    rng = np.random.default_rng(seed)
    print(f"{'guard':<10}" + "".join(f"{bot:>22}" for bot in BOT_NAMES))
    for guard_name in available_guards(q_table_path):
        row = f"{guard_name:<10}"
        for bot_name in BOT_NAMES:
            guard = make_guard(guard_name, q_table_path)
            rates = run_games(n_games, make_thief(bot_name), guard, rng, layout_names)
            cell = f"{rates['caught']:.0%} / {rates['escaped']:.0%} / {rates['timeout']:.0%}"
            row += f"{cell:>22}"
        print(row)


def score_table(path, use_memory, n_games, seed):
    """Catch rate, escape rate (in %) and thief points per game of one Q-table against each thief bot."""
    guard = QGuard(path, use_memory=use_memory)
    rng = np.random.default_rng(seed)
    rates = [run_games(n_games, make_thief(bot), guard, rng) for bot in BOT_NAMES]
    return ([100 * r["caught"] for r in rates], [100 * r["escaped"] for r in rates],
            [r["points"] for r in rates])


def print_ablation(n_games, seed):
    """Evaluate every config x seed table; print and save mean ± std per config."""
    out_rows = []
    print("Mean ± std over 5 seeds. Lower escape % = stronger guard.\n")
    print(f"{'config':<8}{'catch % (novice / average / expert)':<40}escape % (novice / average / expert)")
    for config_name in ("S1R1", "S1R2", "S2R1", "S2R2"):
        paths = [Path("models") / f"q_{config_name}_seed{s}.npy" for s in config.TRAIN_SEEDS]
        paths = [p for p in paths if p.exists()]
        if not paths:
            continue
        scores = [score_table(p, config_name.startswith("S2"), n_games, seed) for p in paths]
        catch = np.array([c for c, _, _ in scores])
        escape = np.array([e for _, e, _ in scores])
        fmt = lambda a: " / ".join(f"{m:.0f}±{s:.0f}" for m, s in zip(a.mean(0), a.std(0)))
        print(f"{config_name:<8}{fmt(catch):<40}{fmt(escape)}")
        out_rows.append([config_name, len(paths)] + list(catch.mean(0).round(1)) +
                        list(escape.mean(0).round(1)) + list(escape.std(0).round(1)))
    Path("results").mkdir(exist_ok=True)
    with open(Path("results") / "summary_ablation.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["config", "seeds"] + [f"catch_{b}" for b in BOT_NAMES] +
                        [f"escape_{b}" for b in BOT_NAMES] + [f"escape_std_{b}" for b in BOT_NAMES])
        writer.writerows(out_rows)
    print("\nSaved results/summary_ablation.csv")


def print_tuning(n_games, seed):
    """Evaluate the alpha/gamma sweep tables next to the default (S2R2, seed 0)."""
    runs = [("default (alpha 0.1, gamma 0.95)", "q_S2R2_seed0.npy")]
    runs += [(f"alpha {a}", f"q_S2R2_seed0_a{a}.npy") for a in (0.05, 0.3)]
    runs += [(f"gamma {g}", f"q_S2R2_seed0_g{g}.npy") for g in (0.9, 0.99)]
    print(f"{'run':<34}{'catch % (nov / ave / exp)':<28}escape % (nov / ave / exp)")
    for label, name in runs:
        path = Path("models") / name
        if path.exists():
            catch, escape, _ = score_table(path, True, n_games, seed)
            print(f"{label:<34}{' / '.join(f'{c:.0f}' for c in catch):<28}"
                  f"{' / '.join(f'{e:.0f}' for e in escape)}")


def report_baselines(n_games=300):
    """Escape and catch rates with spread, for Fig B: baselines over 5 evaluation seeds,
    the learning guard over its 5 training seeds (S2R2). Saves results/summary_baselines.csv."""
    rows = []
    for guard_name in ("random", "greedy", "chase", "q"):
        scores = []
        if guard_name == "q":
            for seed in config.TRAIN_SEEDS:
                path = Path("models") / f"q_S2R2_seed{seed}.npy"
                if path.exists():
                    scores.append(score_table(path, True, n_games, config.EVAL_SEEDS[0]))
        else:
            for seed in config.EVAL_SEEDS:
                rng = np.random.default_rng(seed)
                rates = [run_games(n_games, make_thief(b), make_guard(guard_name), rng) for b in BOT_NAMES]
                scores.append(([100 * r["caught"] for r in rates], [100 * r["escaped"] for r in rates],
                               [r["points"] for r in rates]))
        if not scores:
            continue
        catch = np.array([c for c, _, _ in scores])
        escape = np.array([e for _, e, _ in scores])
        points = np.array([p for _, _, p in scores])
        for i, bot in enumerate(BOT_NAMES):
            rows.append([guard_name, bot, len(scores), round(escape[:, i].mean(), 1), round(escape[:, i].std(), 1),
                         round(catch[:, i].mean(), 1), round(catch[:, i].std(), 1),
                         round(points[:, i].mean(), 1), round(points[:, i].std(), 1)])
            print(f"{guard_name:<8}{bot:<9} escape {escape[:, i].mean():5.1f} ± {escape[:, i].std():4.1f}"
                  f"   catch {catch[:, i].mean():5.1f} ± {catch[:, i].std():4.1f}"
                  f"   thief points/game {points[:, i].mean():5.0f} ± {points[:, i].std():3.0f}   (n={len(scores)})")
    Path("results").mkdir(exist_ok=True)
    with open(Path("results") / "summary_baselines.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["guard", "thief", "runs", "escape_mean", "escape_std", "catch_mean", "catch_std",
                         "points_mean", "points_std"])
        writer.writerows(rows)
    print("\nSaved results/summary_baselines.csv")


def parse_args():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="Compare guards against thief bots.")
    parser.add_argument("--games", type=int, default=config.BASELINE_GAMES)
    parser.add_argument("--seed", type=int, default=config.EVAL_SEEDS[0])
    parser.add_argument("--q-table", default=config.Q_TABLE_PATH)
    parser.add_argument("--by-museum", action="store_true")
    parser.add_argument("--ablation", action="store_true")
    parser.add_argument("--tuning", action="store_true")
    parser.add_argument("--report", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    header = f"{args.games} games per cell, seed {args.seed}. Cells: catch % / escape % / timeout %\n"
    if args.ablation:
        print_ablation(300, args.seed)
    elif args.tuning:
        print_tuning(300, args.seed)
    elif args.report:
        report_baselines()
    elif args.by_museum:
        print(header)
        for name in LAYOUTS:
            print(f"--- {name} ---")
            print_table(args.games, args.seed, args.q_table, [name])
            print()
    else:
        print(header)
        print_table(args.games, args.seed, args.q_table)
