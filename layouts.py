"""The three museum layouts and a check that each one is playable.

A layout is written as text:
    .  floor        #  wall
    T  statue       B  bench          (decorations: they block movement like walls)
    S  thief start  P  guard post (the guard starts at one of these, picked at random)
    J  crown jewels (500 points)  A  painting (300)  V  vase (100)
    X  exit
The thief steals as many treasures as it dares, then leaves by EITHER exit.
It needs at least one treasure to escape, and scores their points only if it gets out.
"""

from collections import deque

import numpy as np

import config

LAYOUTS = {
    "Gallery": [
        "V...S...V",
        ".##.#.##.",
        ".#A.P.A#.",
        ".##.T.##.",
        "P...J...P",
        ".#B###B#.",
        ".#.....#.",
        ".##.#.##.",
        "X...#...X",
    ],
    "Wings": [
        "S...#...A",
        ".##.#.##.",
        ".#V.#.P#.",
        ".#..T..#.",
        ".P...P..V",
        ".#..#..#.",
        ".#A.#.J#.",
        ".##.#.##.",
        "X...#..BX",
    ],
    "Vault": [
        "....S....",
        ".##.#.##.",
        ".#VT.TV#.",
        ".#.#.#.#.",
        "X..#P#..X",
        ".#.#.#.#.",
        ".#A...A#.",
        ".##.#.##.",
        "P...J...P",
    ],
}

# Names shown on screen (the short names above are used on the command line).
DISPLAY_NAMES = {"Gallery": "Grand Gallery", "Wings": "Twin Wings", "Vault": "The Vault"}
DECOR = {"T": "statue", "B": "bench"}
WALL_CHARS = "#" + "".join(DECOR)


class Layout:
    """One museum: the wall grid plus where everything starts."""

    def __init__(self, name):
        """Read the text layout called `name`."""
        self.name = name
        self.display_name = DISPLAY_NAMES.get(name, name)
        rows = LAYOUTS[name]
        self.grid = np.array([[1 if ch in WALL_CHARS else 0 for ch in row] for row in rows])
        self.treasures = {}                 # tile -> letter (J, A or V)
        self.decor = {}                     # tile -> "statue" or "bench"
        self.exits, self.guard_posts = [], []
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == "S":
                    self.thief_start = (r, c)
                elif ch == "P":
                    self.guard_posts.append((r, c))
                elif ch in config.TREASURES:
                    self.treasures[(r, c)] = ch
                elif ch in DECOR:
                    self.decor[(r, c)] = DECOR[ch]
                elif ch == "X":
                    self.exits.append((r, c))

    @property
    def total_value(self):
        """Points for stealing everything in this museum."""
        return sum(config.TREASURES[k][1] for k in self.treasures.values())


def bfs_distances(grid, start, blocked=None):
    """Return {tile: steps from start} for every floor tile reachable from start.

    blocked is an optional set of extra tiles to treat as walls.
    """
    blocked = blocked or set()
    distances = {start: 0}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for d_row, d_col in config.MOVES[:4]:          # the 4 real moves, not Wait
            nxt = (row + d_row, col + d_col)
            inside = 0 <= nxt[0] < grid.shape[0] and 0 <= nxt[1] < grid.shape[1]
            if inside and grid[nxt] == 0 and nxt not in distances and nxt not in blocked:
                distances[nxt] = distances[(row, col)] + 1
                queue.append(nxt)
    return distances


def validate_layout(layout):
    """Check for 5 treasures, 2 exits, at least 1 guard post, and that every floor tile is reachable."""
    if len(layout.treasures) != 5 or len(layout.exits) != 2:
        return False, "needs exactly 5 treasures and 2 exits"
    if not layout.guard_posts:
        return False, "needs at least 1 guard post"
    reachable = bfs_distances(layout.grid, layout.thief_start)
    n_floor = int((layout.grid == 0).sum())
    if len(reachable) != n_floor:
        return False, f"only {len(reachable)} of {n_floor} floor tiles reachable"
    return True, "all connected"


if __name__ == "__main__":
    for name in LAYOUTS:
        layout = Layout(name)
        ok, message = validate_layout(layout)
        print(f"{layout.display_name} ({name}): {message}, {layout.total_value} points on display")
        print("\n".join(" ".join(row) for row in LAYOUTS[name]), "\n")
