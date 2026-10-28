"""Dynamic difficulty adjustment (DDA): keep the thief's escape rate in a target band.

Type: parameter-level adaptation driven by a performance measurement.
- Difficulty indicator: thief escape rate over the last 10 games (escaped = 1,
  caught or dawn = 0).
- Target band: 40%-60%.
- Mechanism: a 5-level ladder (config.DDA_LEVELS). Each level changes the
  guard's vision, hearing, mistake rate and speed. The Q-table never changes:
  reinforcement learning gives the guard its skill, DDA decides how much of it
  the player faces.
- Rules: no change until 10 games have been played; at least 5 games between
  changes (so the level doesn't flip back and forth); changes happen only
  between games, never in the middle of one.

This file has no PyGame and no reinforcement learning in it, so it is easy to test.
"""

from collections import deque

import config


class DDAController:
    """Watches results and moves the guard up or down the difficulty ladder."""

    def __init__(self, levels=config.DDA_LEVELS, start_level=config.DDA_START_LEVEL,
                 window=config.DDA_WINDOW, low=config.DDA_TARGET_LOW,
                 high=config.DDA_TARGET_HIGH, cooldown=config.DDA_COOLDOWN):
        """Start at start_level (1 = easiest) with an empty results window."""
        self.levels = levels
        self.level = start_level
        self.window = window
        self.low, self.high = low, high
        self.cooldown = cooldown
        self.results = deque(maxlen=window)   # 1 = thief escaped, 0 = not
        self.games_since_change = 0

    @property
    def params(self):
        """The settings of the current level (vision, hearing, mistake_rate, speed, name)."""
        return self.levels[self.level - 1]

    def escape_rate(self):
        """Share of the remembered games the thief escaped, or None before any game."""
        if not self.results:
            return None
        return sum(self.results) / len(self.results)

    def record(self, escaped):
        """Add one finished game. Returns True if the level changed."""
        self.results.append(1 if escaped else 0)
        self.games_since_change += 1
        return self.update()

    def update(self):
        """Apply the ladder rules. Returns True if the level changed."""
        if len(self.results) < self.window or self.games_since_change < self.cooldown:
            return False
        rate = self.escape_rate()
        if rate > self.high and self.level < len(self.levels):
            self.level += 1                    # thief winning too often: harder
        elif rate < self.low and self.level > 1:
            self.level -= 1                    # thief losing too often: easier
        else:
            return False
        self.games_since_change = 0
        return True


def apply_level(game, guard, params):
    """Give the game and the guard the settings of one difficulty level."""
    game.vision = params["vision"]
    game.hearing = params["hearing"]
    if hasattr(guard, "mistake_rate"):
        guard.mistake_rate = params["mistake_rate"]
