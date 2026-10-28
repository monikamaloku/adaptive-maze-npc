"""Write one CSV row per finished game (used by play.py and simulate_dda.py).

Columns: session, game, player, guard, layout, dda, level, result, escaped,
turns, items (treasures stolen), points (banked only on escape),
escape_rate (over the DDA window, after this game), level_after.
"""

import csv
from datetime import datetime
from pathlib import Path

FIELDS = ["session", "game", "player", "guard", "layout", "dda", "level", "result",
          "escaped", "turns", "items", "points", "escape_rate", "level_after"]


class GameLog:
    """Appends game results to a CSV file in results/."""

    def __init__(self, path=None):
        """Create results/<path>, or a time-stamped file name if none is given."""
        Path("results").mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = Path("results") / (path or f"play_log_{stamp}.csv")
        self.session = stamp
        with open(self.path, "w", newline="") as f:
            csv.writer(f).writerow(FIELDS)

    def write(self, **row):
        """Add one row; missing columns are left empty."""
        with open(self.path, "a", newline="") as f:
            csv.writer(f).writerow([row.get(name, "") for name in FIELDS])
