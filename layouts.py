"""The three museum layouts and a check that each one is playable.

A layout is written as text:
    .  floor        #  wall
    S  thief start  P  guard post (the guard starts at one of these, picked at random)
    G  gem          X  exit
The thief must steal ONE of the two gems, then leave by EITHER exit.
"""

from collections import deque

import numpy as np

import config

LAYOUTS = {
    "Gallery": [
        "....S....",
        ".##.#.##.",
        ".#G.P.G#.",
        ".##.#.##.",
        "P.......P",
        ".#.###.#.",
        ".#.....#.",
        ".##.#.##.",
        "X...#...X",
    ],
    "Wings": [
        "S...#....",
        ".##.#.##.",
        ".#G.#.P#.",
        ".#..#..#.",
        ".P...P...",
        ".#..#..#.",
        ".#..#.G#.",
        ".##.#.##.",
        "X...#...X",
    ],
    "Vault": [
        "X...S...X",
        ".##.#.##.",
        ".#.....#.",
        ".#.#.#.#.",
        "P..#P#..P",
        ".#.#.#.#.",
        ".#.....#.",
        ".##.#.##.",
        "G...#...G",
    ],
}


class Layout:
    """One museum: the wall grid plus where everything starts."""

    def __init__(self, name):
        """Read the text layout called `name`."""
        self.name = name
        rows = LAYOUTS[name]
        self.grid = np.array([[1 if ch == "#" else 0 for ch in row] for row in rows])
        self.gems, self.exits, self.guard_posts = [], [], []
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == "S":
                    self.thief_start = (r, c)
                elif ch == "P":
                    self.guard_posts.append((r, c))
                elif ch == "G":
                    self.gems.append((r, c))
                elif ch == "X":
                    self.exits.append((r, c))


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
    """Check for 2 gems, 2 exits, at least 1 guard post, and that every floor tile is reachable."""
    if len(layout.gems) != 2 or len(layout.exits) != 2:
        return False, "needs exactly 2 gems and 2 exits"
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
        print(f"{name}: {message}")
        print("\n".join(" ".join(row) for row in LAYOUTS[name]), "\n")
