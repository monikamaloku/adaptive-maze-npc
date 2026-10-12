"""Scripted thief bots. They play the game so the guard has opponents to
learn from, and so we can test difficulty against different skill levels.

All thieves can see the whole screen, like a human player.
- RandomThief: a random legal move every turn (sanity checks only).
- novice:  heads for the nearest gem, then the nearest exit; 30% random moves;
           ignores the guard.
- average: same route choice, but steps around the guard; 10% random moves.
- expert:  steps around the guard AND picks the gem/exit it can reach well
           before the guard can; 5% random slips.
"""

import config
from env import manhattan
from layouts import bfs_distances


def bfs_next_step(game, start, goal, blocked=None):
    """First action on a shortest path from start to goal, or None if no path.

    blocked is an optional set of extra tiles to treat as walls. Works by
    measuring every tile's distance to the goal, then stepping onto the
    neighbour that is closest to it.
    """
    if start == goal:
        return config.WAIT
    if blocked:
        distances = bfs_distances(game.grid, goal, blocked)
    else:
        distances = game.distances_to(goal)
    best_action, best_distance = None, None
    for action, (d_row, d_col) in enumerate(config.MOVES[:4]):
        neighbour = (start[0] + d_row, start[1] + d_col)
        if neighbour in distances:
            if best_distance is None or distances[neighbour] < best_distance:
                best_action, best_distance = action, distances[neighbour]
    return best_action


def random_legal_action(game, rng):
    """A random action that does not walk the thief into a wall."""
    return int(rng.choice(game.legal_actions(game.thief_pos)))


class RandomThief:
    """Picks any legal move at random."""

    name = "random"

    def choose_move(self, game, rng):
        """Random legal move."""
        return random_legal_action(game, rng)


class PlanningThief:
    """Plans a route to a gem (then an exit). Settings decide how skilled it is."""

    def __init__(self, name, noise, avoids_guard, picks_safe_target):
        """noise = chance of a random move; the two flags switch on the skills."""
        self.name = name
        self.noise = noise
        self.avoids_guard = avoids_guard
        self.picks_safe_target = picks_safe_target

    def choose_move(self, game, rng):
        """Random slip with probability noise, otherwise a planned step."""
        if rng.random() < self.noise:
            return random_legal_action(game, rng)
        target = self.choose_target(game)
        if not self.avoids_guard:
            action = bfs_next_step(game, game.thief_pos, target)
            return config.WAIT if action is None else action
        return self.careful_step(game, target)

    def choose_target(self, game):
        """Nearest gem (or exit, once carrying); the expert picks the safest one."""
        targets = game.exits if game.carrying else game.gems

        def my_steps(t):
            return game.distances_to(t).get(game.thief_pos, 99)

        def margin(t):   # how many steps ahead of the guard I would arrive
            return game.distances_to(t).get(game.guard_pos, 99) - my_steps(t)

        if self.picks_safe_target:
            return max(targets, key=lambda t: (margin(t), -my_steps(t)))
        return min(targets, key=my_steps)

    def careful_step(self, game, target):
        """Shortest path that treats the guard and its neighbours as walls."""
        g_row, g_col = game.guard_pos
        danger = {game.guard_pos} | {(g_row + dr, g_col + dc) for dr, dc in config.MOVES[:4]}
        danger.discard(target)
        action = bfs_next_step(game, game.thief_pos, target, danger)
        if action is not None:
            return action
        if manhattan(game.thief_pos, game.guard_pos) > 2:
            return config.WAIT                     # path blocked: wait quietly
        options = game.legal_actions(game.thief_pos)  # guard is close: get away
        return max(options, key=lambda a: manhattan(game.move(game.thief_pos, a)[0], game.guard_pos))


def make_thief(name):
    """Build a thief bot from its name: random, novice, average or expert."""
    if name == "random":
        return RandomThief()
    settings = {
        "novice": (config.NOVICE_NOISE, False, False),
        "average": (config.AVERAGE_NOISE, True, False),
        "expert": (config.EXPERT_NOISE, True, True),
    }
    return PlanningThief(name, *settings[name])


THIEF_NAMES = ["random", "novice", "average", "expert"]
