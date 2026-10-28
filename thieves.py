"""Scripted thief bots. They play the game so the guard has opponents to
learn from, and so we can test difficulty against different skill levels.

All thieves can see the whole screen, like a human player.
- RandomThief: a random legal move every turn (sanity checks only).
- novice:  steals the nearest treasure, then runs for the nearest exit;
           30% random moves; ignores the guard.
- average: steals up to 2 treasures (the nearest ones), stepping around the
           guard, and runs early if the guard gets close; 10% random moves.
- expert:  steals up to 3, always choosing treasures and exits it can reach
           well before the guard can, preferring the most valuable; stops
           stealing as soon as the next one is not safe; 5% random slips.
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
    """Plans a route to treasures (then an exit). Settings decide how skilled it is."""

    def __init__(self, name, noise, avoids_guard, picks_safe_target, greed):
        """noise = chance of a random move; the two flags switch on the skills;
        greed = the most treasures it will try to steal."""
        self.name = name
        self.noise = noise
        self.avoids_guard = avoids_guard
        self.picks_safe_target = picks_safe_target
        self.greed = greed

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
        """The next treasure to steal, or an exit once the bag is full enough."""

        def my_steps(t):
            return game.distances_to(t).get(game.thief_pos, 99)

        def margin(t):   # how many steps ahead of the guard I would arrive
            return game.distances_to(t).get(game.guard_pos, 99) - my_steps(t)

        def value(t):
            return config.TREASURES[game.layout.treasures[t]][1]

        wants_more = game.treasures and len(game.loot) < self.greed
        if wants_more and not game.carrying:            # must steal something first
            if self.picks_safe_target:
                safe = [t for t in game.treasures if margin(t) >= config.EXPERT_SAFETY_MARGIN]
                if safe:
                    return max(safe, key=lambda t: (value(t), -my_steps(t)))
                return max(game.treasures, key=lambda t: (margin(t), -my_steps(t)))
            return min(game.treasures, key=my_steps)
        if wants_more and self.picks_safe_target:       # expert: one more, only if safe
            safe = [t for t in game.treasures if margin(t) >= config.EXPERT_SAFETY_MARGIN]
            if safe:
                return max(safe, key=lambda t: (value(t), -my_steps(t)))
        elif wants_more and self.avoids_guard:          # average: one more unless the guard is close
            if game.distances_to(game.guard_pos).get(game.thief_pos, 99) > 3:
                return min(game.treasures, key=my_steps)
        if self.picks_safe_target:
            return max(game.exits, key=lambda t: (margin(t), -my_steps(t)))
        return min(game.exits, key=my_steps)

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
        "novice": (config.NOVICE_NOISE, False, False, config.NOVICE_GREED),
        "average": (config.AVERAGE_NOISE, True, False, config.AVERAGE_GREED),
        "expert": (config.EXPERT_NOISE, True, True, config.EXPERT_GREED),
    }
    return PlanningThief(name, *settings[name])


THIEF_NAMES = ["random", "novice", "average", "expert"]
