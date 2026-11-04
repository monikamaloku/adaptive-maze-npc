"""The game rules: moves, stealing treasures, escaping, catching, and what the guard senses.

This file never imports PyGame. Keeping the rules separate from the drawing
means bots can play thousands of games with no window (headless training),
and the rules are easy to test.

Run `python env.py` to play a game in the terminal with w/a/s/d.
"""

import math

import numpy as np

import config
from layouts import Layout, bfs_distances


def manhattan(a, b):
    """Steps between two tiles if there were no walls."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def guard_moves_this_turn(turn, speed):
    """How many moves the guard gets this turn: speed 0.5 -> 1,0,1,0...; 1.5 -> 1,2,1,2..."""
    if speed < 1:
        return 1 if turn % 2 == 0 else 0
    if speed > 1:
        return 2 if turn % 2 == 1 else 1
    return 1


def line_of_sight(grid, a, b):
    """True if no wall tile lies on the straight line between tiles a and b."""
    (r0, c0), (r1, c1) = a, b
    steps = max(abs(r1 - r0), abs(c1 - c0))
    for i in range(1, steps):
        t = i / steps
        row = math.floor(r0 + (r1 - r0) * t + 0.5)
        col = math.floor(c0 + (c1 - c0) * t + 0.5)
        if grid[row, col] == 1:
            return False
    return True


class HeistGame:
    """One night at the museum: positions, the treasures, the turn count, and the result."""

    def __init__(self, layout_name="Gallery", vision=config.VISION_RADIUS,
                 hearing=config.HEARING_RADIUS):
        """Create a game on the named layout with the given guard senses."""
        self.layout = None
        self.vision = vision
        self.hearing = hearing
        self.reset(layout_name)

    def reset(self, layout_name=None, rng=None):
        """Start a new game. Keeps the current layout if no name is given.

        With an rng the guard starts at a random post; without one, at the first post.
        """
        if layout_name is not None and (self.layout is None or layout_name != self.layout.name):
            self.layout = Layout(layout_name)
            self.grid = self.layout.grid
            self._distance_cache = {}
        self.thief_pos = self.layout.thief_start
        posts = self.layout.guard_posts
        self.guard_post = posts[int(rng.integers(len(posts)))] if rng is not None else posts[0]
        self.guard_pos = self.guard_post
        self.treasures = list(self.layout.treasures)   # tiles of treasures still on display
        self.exits = self.layout.exits
        self.loot = []                           # letters of the treasures stolen so far
        self.turn = 0
        self.status = "running"   # "running", "caught", "escaped" or "timeout"
        self.thief_moved = False                 # moving makes noise; waiting is silent
        self.guard_senses = "none"               # "sees", "hears" or "none"
        self.last_known = None                   # guard's memory of the thief's position
        self.guard_wall_hits = 0

    # ----- movement -----
    def is_wall(self, pos):
        """True if pos is a wall tile or outside the grid."""
        row, col = pos
        inside = 0 <= row < config.GRID_SIZE and 0 <= col < config.GRID_SIZE
        return (not inside) or self.grid[row, col] == 1

    def move(self, pos, action):
        """Return (new_pos, hit_wall). Walking into a wall leaves you in place."""
        d_row, d_col = config.MOVES[action]
        target = (pos[0] + d_row, pos[1] + d_col)
        if self.is_wall(target):
            return pos, True
        return target, False

    def legal_actions(self, pos):
        """Actions from pos that do not walk into a wall (Wait is always legal)."""
        return [a for a in range(len(config.MOVES)) if not self.move(pos, a)[1]]

    def move_thief(self, action):
        """Move the thief, then check for a catch, a treasure pick-up and an escape."""
        if self.status != "running":
            return
        old_pos = self.thief_pos
        self.thief_pos, _ = self.move(self.thief_pos, action)
        self.thief_moved = self.thief_pos != old_pos
        if self.thief_pos == self.guard_pos:
            self.status = "caught"
        elif self.thief_pos in self.treasures:
            self.treasures.remove(self.thief_pos)
            self.loot.append(self.layout.treasures[self.thief_pos])   # silent alarm: the guard is told
        elif self.carrying and self.thief_pos in self.exits:
            self.status = "escaped"

    def move_guard(self, action):
        """Move the guard, then check for a catch. Returns True if it hit a wall."""
        if self.status != "running":
            return False
        self.guard_pos, hit_wall = self.move(self.guard_pos, action)
        if hit_wall:
            self.guard_wall_hits += 1
        if self.thief_pos == self.guard_pos:
            self.status = "caught"
        return hit_wall

    def end_turn(self):
        """Count one finished turn; at MAX_TURNS it is dawn and the heist has failed."""
        self.turn += 1
        if self.status == "running" and self.turn >= config.MAX_TURNS:
            self.status = "timeout"

    # ----- loot and score -----
    @property
    def carrying(self):
        """True once the thief holds at least one treasure (this trips the silent alarm)."""
        return bool(self.loot)

    @property
    def loot_value(self):
        """Points of everything in the thief's bag right now."""
        return sum(config.TREASURES[k][1] for k in self.loot)

    @property
    def score(self):
        """Points the thief banks: the bag's value if it escaped, otherwise 0."""
        return self.loot_value if self.status == "escaped" else 0

    # ----- what the guard senses -----
    def guard_can_see(self):
        """Thief within vision radius AND no wall on the line between them."""
        close = manhattan(self.guard_pos, self.thief_pos) <= self.vision
        return close and line_of_sight(self.grid, self.guard_pos, self.thief_pos)

    def guard_can_hear(self):
        """Thief moved this turn (footsteps) within hearing radius, walls or not."""
        return self.thief_moved and manhattan(self.guard_pos, self.thief_pos) <= self.hearing

    def update_senses(self):
        """Call after the thief moves: set guard_senses and the guard's memory."""
        if self.guard_can_see():
            self.guard_senses = "sees"
            self.last_known = self.thief_pos
        elif self.guard_can_hear():
            self.guard_senses = "hears"
            self.last_known = self.thief_pos
        else:
            self.guard_senses = "none"
            if self.last_known == self.guard_pos:   # searched there, nobody: forget it
                self.last_known = None

    def visible_tiles(self):
        """All floor tiles the guard can currently see (for drawing its view)."""
        tiles = []
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                tile = (row, col)
                if self.grid[tile] == 0 and manhattan(self.guard_pos, tile) <= self.vision \
                        and line_of_sight(self.grid, self.guard_pos, tile):
                    tiles.append(tile)
        return tiles

    # ----- helpers -----
    def distances_to(self, goal):
        """{tile: steps to goal}, cached because the walls never change."""
        if goal not in self._distance_cache:
            self._distance_cache[goal] = bfs_distances(self.grid, goal)
        return self._distance_cache[goal]

    def as_text(self):
        """The board as text: T thief, P guard, J/A/V treasures, X exit, # wall, . floor."""
        rows = []
        for r in range(config.GRID_SIZE):
            symbols = []
            for c in range(config.GRID_SIZE):
                tile = (r, c)
                if tile == self.guard_pos:
                    symbols.append("P")
                elif tile == self.thief_pos:
                    symbols.append("T")
                elif tile in self.treasures:
                    symbols.append(self.layout.treasures[tile])
                elif tile in self.exits:
                    symbols.append("X")
                else:
                    symbols.append("#" if self.grid[tile] == 1 else ".")
            rows.append(" ".join(symbols))
        return "\n".join(rows)


def play_turn(game, thief_action, guard, rng, speed=1.0):
    """One full turn: the thief moves, the guard senses, then the guard moves
    (0, 1 or 2 times depending on speed), then the turn ends."""
    game.move_thief(thief_action)
    if game.status != "running":
        return
    game.update_senses()
    for move in range(guard_moves_this_turn(game.turn, speed)):
        if move > 0:
            game.update_senses()            # a second move starts from a new spot
        game.move_guard(guard.choose_move(game, rng))
        if game.status != "running":
            return
    game.end_turn()


def play_in_terminal():
    """Play one game by typing w/a/s/d (or x to wait). The guard moves at random
    (a quick check of the rules; play.py is the real game)."""
    keys = {"w": 0, "s": 1, "a": 2, "d": 3, "x": 4}
    rng = np.random.default_rng()
    game = HeistGame("Gallery")
    while game.status == "running":
        bag = f"bag worth {game.loot_value} points" if game.carrying else "nothing stolen yet"
        print(f"\n{game.as_text()}\nTurn {game.turn}/{config.MAX_TURNS}, {bag}")
        key = input("Move with w/a/s/d, x to wait, q to quit, then Enter: ").strip().lower()
        if key == "q":
            return
        if key not in keys:
            print("Please type w, a, s, d or x.")
            continue
        game.move_thief(keys[key])
        game.update_senses()
        game.move_guard(int(rng.integers(5)))
        game.end_turn()
    print(f"\n{game.as_text()}\nGame over: {game.status}, score {game.score}")


if __name__ == "__main__":
    play_in_terminal()
