"""Baseline guards: simple, non-learning guards to compare the RL guard against.

Fairness rule: a guard may only use what it SENSES (game.guard_senses and
game.last_known), never the thief's true position. It knows the museum's
floor plan, like a real guard would.

- RandomGuard: a random action every turn. The lower bound.
- GreedyGuard: walks in a straight line toward where it last saw/heard the
  thief, without planning around walls, so it gets stuck. Waits otherwise.
- ChaseGuard: takes the shortest path to where it last saw/heard the thief,
  and goes back to its post when it has no clue. A strong hand-written guard.
The learning guard (QGuard) is added in Week 2.
"""

import config
from thieves import bfs_next_step


class RandomGuard:
    """Moves (or waits) at random."""

    name = "random"

    def choose_move(self, game, rng):
        """Random action 0-4."""
        return int(rng.integers(len(config.MOVES)))


class GreedyGuard:
    """Straight-line chase toward the last known thief position."""

    name = "greedy"

    def choose_move(self, game, rng):
        """Close the bigger row/column gap first; try the other axis if blocked."""
        if game.last_known is None:
            return config.WAIT
        d_row = game.last_known[0] - game.guard_pos[0]
        d_col = game.last_known[1] - game.guard_pos[1]
        vertical = None if d_row == 0 else (1 if d_row > 0 else 0)      # Down / Up
        horizontal = None if d_col == 0 else (3 if d_col > 0 else 2)    # Right / Left
        tie = abs(d_col) == abs(d_row)
        if abs(d_col) > abs(d_row) or (tie and rng.random() < 0.5):
            order = [horizontal, vertical]
        else:
            order = [vertical, horizontal]
        order = [a for a in order if a is not None]
        for action in order:
            if not game.move(game.guard_pos, action)[1]:
                return action
        return order[0] if order else config.WAIT    # stuck: walks into the wall


class ChaseGuard:
    """Shortest-path chase to the last known position; returns to its post otherwise."""

    name = "chase"

    def choose_move(self, game, rng):
        """Head for the clue if there is one, else go back to the post."""
        target = game.last_known if game.last_known is not None else game.guard_post
        action = bfs_next_step(game, game.guard_pos, target)
        return config.WAIT if action is None else action


def make_guard(name):
    """Build a guard from its name: random, greedy or chase."""
    return {"random": RandomGuard, "greedy": GreedyGuard, "chase": ChaseGuard}[name]()


GUARD_NAMES = ["random", "greedy", "chase"]
