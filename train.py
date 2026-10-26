"""Train the guard with Q-learning, with no window (headless).

Examples:
    python train.py                                   one run: S2 + R2, seed 0
    python train.py --state S1 --reward R1 --seed 3   one run of another configuration
    python train.py --all                             all 4 configurations x 5 seeds
    python train.py --make-default                    also copy the result to models/guard_q_table.npy

Each run writes results/train_<config>_seed<n>.csv (one row per game) and
models/q_<config>_seed<n>.npy (plus snapshots for the policy maps).
"""

import argparse
import csv
import multiprocessing
import shutil
import time
from pathlib import Path

import numpy as np

import config
from env import HeistGame
from layouts import LAYOUTS
from q_agent import QAgent
from state import N_STATES, encode_state
from thieves import make_thief

TRAIN_THIEVES = ["novice", "average", "expert"]
CSV_FIELDS = ["episode", "layout", "thief", "vision", "hearing", "return",
              "caught", "escaped", "turns", "wall_hits", "epsilon"]


def guard_reward(hit_wall, status, scheme):
    """Reward for one guard action: step or wall cost, plus catch / escape outcome."""
    reward = config.REWARD_WALL if hit_wall else config.REWARD_STEP
    if status == "caught":
        reward += config.REWARD_CATCH
    elif status == "escaped":
        reward += config.ESCAPE_PENALTY[scheme]
    return reward


def epsilon_at(episode, episodes):
    """Linear fall from EPSILON_START to EPSILON_END over the first 70% of training."""
    decay_episodes = config.EPSILON_DECAY_FRACTION * episodes
    fraction = min(1.0, episode / decay_episodes)
    return config.EPSILON_START + fraction * (config.EPSILON_END - config.EPSILON_START)


def run_episode(game, agent, thief, rng, epsilon, use_memory, scheme):
    """Play one training game, updating the Q-table after every guard action."""
    game.move_thief(thief.choose_move(game, rng))
    total = 0
    if game.status == "running":
        game.update_senses()
        state = encode_state(game, use_memory)
    while game.status == "running":
        action = agent.choose_action(state, epsilon)
        hit_wall = game.move_guard(action)
        if game.status == "running":
            game.end_turn()                      # dawn here is a cut-off, not a real ending
            if game.status == "running":
                game.move_thief(thief.choose_move(game, rng))
        reward = guard_reward(hit_wall, game.status, scheme)
        done = game.status in ("caught", "escaped")
        game.update_senses()
        next_state = encode_state(game, use_memory)
        agent.update(state, action, reward, next_state, done)
        total += reward
        state = next_state
    return total


def file_stem(state_variant, scheme, seed, alpha=config.ALPHA, gamma=config.GAMMA):
    """Name for this run's files, e.g. 'S2R2_seed0' (plus _a0.3 / _g0.99 when tuning)."""
    stem = f"{state_variant}{scheme}_seed{seed}"
    if alpha != config.ALPHA:
        stem += f"_a{alpha}"
    if gamma != config.GAMMA:
        stem += f"_g{gamma}"
    return stem


def train(state_variant="S2", scheme="R2", seed=0, episodes=config.EPISODES, quiet=False,
          alpha=config.ALPHA, gamma=config.GAMMA):
    """One full training run. Returns the path of the saved Q-table."""
    rng = np.random.default_rng(seed)
    agent = QAgent(N_STATES, len(config.MOVES), alpha, gamma, rng)
    use_memory = state_variant == "S2"
    thieves = {name: make_thief(name) for name in TRAIN_THIEVES}
    layout_names = list(LAYOUTS)
    game = HeistGame(layout_names[0])
    stem = file_stem(state_variant, scheme, seed, alpha, gamma)
    Path("results").mkdir(exist_ok=True)
    started, recent = time.time(), []
    with open(Path("results") / f"train_{stem}.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_FIELDS)
        for episode in range(1, episodes + 1):
            layout = layout_names[rng.integers(len(layout_names))]
            thief_name = TRAIN_THIEVES[rng.integers(len(TRAIN_THIEVES))]
            game.vision, game.hearing = config.TRAIN_SENSES[rng.integers(len(config.TRAIN_SENSES))]
            game.reset(layout, rng)
            epsilon = epsilon_at(episode, episodes)
            total = run_episode(game, agent, thieves[thief_name], rng, epsilon, use_memory, scheme)
            caught = int(game.status == "caught")
            writer.writerow([episode, layout, thief_name, game.vision, game.hearing, total,
                             caught, int(game.status == "escaped"), game.turn,
                             game.guard_wall_hits, round(epsilon, 4)])
            recent.append(caught)
            if episode in config.SNAPSHOT_EPISODES:
                agent.save(Path("models") / f"q_{stem}_ep{episode}.npy")
            if not quiet and episode % 5000 == 0:
                rate = np.mean(recent[-1000:])
                print(f"  {stem}: episode {episode:>6}  catch rate (last 1000) {rate:.0%}"
                      f"  epsilon {epsilon:.2f}  {time.time() - started:.0f}s")
    path = Path("models") / f"q_{stem}.npy"
    agent.save(path)
    return path


def train_job(job):
    """Helper so several runs can go in parallel: (state, reward, seed, episodes, alpha, gamma)."""
    state_variant, scheme, seed, episodes, alpha, gamma = job
    path = train(state_variant, scheme, seed, episodes, True, alpha, gamma)
    print(f"  finished {path}")
    return path


def parse_args():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="Train the guard with Q-learning.")
    parser.add_argument("--state", choices=["S1", "S2"], default=config.STATE_VARIANT)
    parser.add_argument("--reward", choices=["R1", "R2"], default=config.REWARD_SCHEME)
    parser.add_argument("--seed", type=int, default=config.TRAIN_SEEDS[0])
    parser.add_argument("--episodes", type=int, default=config.EPISODES)
    parser.add_argument("--alpha", type=float, default=config.ALPHA)
    parser.add_argument("--gamma", type=float, default=config.GAMMA)
    parser.add_argument("--all", action="store_true",
                        help="run all 4 configurations x 5 seeds (the ablation)")
    parser.add_argument("--tune", action="store_true",
                        help="hyperparameter sweep: alpha 0.05/0.3 and gamma 0.9/0.99 (S2R2, seed 0)")
    parser.add_argument("--jobs", type=int, default=max(1, min(4, multiprocessing.cpu_count() - 1)),
                        help="runs in parallel with --all")
    parser.add_argument("--make-default", action="store_true",
                        help="copy the trained table to " + config.Q_TABLE_PATH)
    return parser.parse_args()


def main():
    """Run one training run, or the whole ablation with --all."""
    args = parse_args()
    started = time.time()
    a, g = config.ALPHA, config.GAMMA
    if args.all or args.tune:
        if args.all:
            jobs = [(s, r, seed, args.episodes, a, g) for s in ("S1", "S2") for r in ("R1", "R2")
                    for seed in config.TRAIN_SEEDS]
        else:
            jobs = [("S2", "R2", 0, args.episodes, alpha, g) for alpha in (0.05, 0.3)]
            jobs += [("S2", "R2", 0, args.episodes, a, gamma) for gamma in (0.9, 0.99)]
        print(f"Training {len(jobs)} runs, {args.jobs} at a time. This takes a while...")
        with multiprocessing.Pool(args.jobs) as pool:
            pool.map(train_job, jobs)
    else:
        print(f"Training {args.state}{args.reward}, seed {args.seed}, {args.episodes} episodes")
        path = train(args.state, args.reward, args.seed, args.episodes, False,
                     args.alpha, args.gamma)
        print(f"Saved {path}")
        if args.make_default:
            shutil.copy(path, config.Q_TABLE_PATH)
            print(f"Copied to {config.Q_TABLE_PATH} (used by play.py and evaluate.py)")
    print(f"Done in {(time.time() - started) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
