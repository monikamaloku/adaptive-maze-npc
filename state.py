"""Turn what the guard senses into one state number (a row of the Q-table).

The state uses ONLY the guard's senses, its memory, the silent alarm and the
floor plan. It never uses the thief's true position unless the guard can see
or hear it right now. Every feature is relative ("path goes Left, 2-3 steps"),
so one Q-table works in all three museums.

    state = (thief_cue * 2 + loot_taken) * 20 + likely_target      -> 0 ... 999

thief_cue (25 values)
    0-15   SEES the thief: first step toward it (4) x distance bucket (4)
    16-19  HEARS footsteps: rough direction (Up, Down, Left, Right)
    20-23  REMEMBERS where it last sensed the thief: first step toward that spot
    24     NO CLUE
loot_taken (2 values): the silent alarm, 0 = nothing stolen yet, 1 = at least one treasure gone
likely_target (20 values): first step toward the place the thief is most likely
    heading (4 moves, or 4 = "already here") x distance bucket (4)
"""

import config
from thieves import bfs_next_step

N_CUES = 25
N_TARGET = 20
N_STATES = N_CUES * 2 * N_TARGET          # 1,000
CUE_HEARS, CUE_REMEMBERS, CUE_NO_CLUE = 16, 20, 24


def distance_bucket(steps):
    """0-1 steps -> 0, 2-3 -> 1, 4-6 -> 2, 7 or more -> 3."""
    for bucket, limit in enumerate(config.DISTANCE_BUCKETS):
        if steps <= limit:
            return bucket
    return len(config.DISTANCE_BUCKETS)


def rough_direction(d_row, d_col):
    """Up/Down/Left/Right (0-3), whichever axis has the bigger gap."""
    if abs(d_row) >= abs(d_col):
        return 0 if d_row < 0 else 1
    return 2 if d_col < 0 else 3


def first_step(game, goal):
    """First move (0-3) on the shortest path from the guard to goal; 4 if already there."""
    action = bfs_next_step(game, game.guard_pos, goal)
    return config.WAIT if action is None else action


def likely_target(game, use_memory=True):
    """The treasure (or exit, once anything is stolen) closest to where the thief was last sensed.

    Without memory (S1) only a thief sensed right now counts. With no clue at
    all, the guard assumes the thief is still near the entrance.
    """
    if use_memory and game.last_known is not None:
        reference = game.last_known
    elif game.guard_senses != "none":
        reference = game.thief_pos
    else:
        reference = game.layout.thief_start
    targets = game.exits if game.carrying else game.treasures
    return min(targets, key=lambda t: game.distances_to(t).get(reference, 99))


def thief_cue(game, use_memory):
    """The 25-value summary of what the guard knows about the thief right now."""
    if game.guard_senses == "sees":
        step = first_step(game, game.thief_pos) % 4      # 0-3 (never "here" while running)
        steps = game.distances_to(game.thief_pos).get(game.guard_pos, 99)
        return step * 4 + distance_bucket(steps)
    if game.guard_senses == "hears":
        d_row = game.thief_pos[0] - game.guard_pos[0]
        d_col = game.thief_pos[1] - game.guard_pos[1]
        return CUE_HEARS + rough_direction(d_row, d_col)
    if use_memory and game.last_known is not None and game.last_known != game.guard_pos:
        return CUE_REMEMBERS + first_step(game, game.last_known) % 4
    return CUE_NO_CLUE


def encode_state(game, use_memory=True):
    """The state number 0-999 for the guard's current situation."""
    target = likely_target(game, use_memory)
    steps = game.distances_to(target).get(game.guard_pos, 99)
    target_part = first_step(game, target) * 4 + distance_bucket(steps)
    return (thief_cue(game, use_memory) * 2 + int(game.carrying)) * N_TARGET + target_part


def describe_state(index):
    """Plain-English description of a state number (for debugging and the overlay)."""
    names = config.ACTION_NAMES
    ranges = ["0-1", "2-3", "4-6", "7+"]
    target_part = index % N_TARGET
    cue, stolen = divmod(index // N_TARGET, 2)
    if cue < CUE_HEARS:
        thief = f"sees thief {ranges[cue % 4]} steps away, path {names[cue // 4]}"
    elif cue < CUE_REMEMBERS:
        thief = f"heard footsteps to the {names[cue - CUE_HEARS]}"
    elif cue < CUE_NO_CLUE:
        thief = f"remembers thief, path {names[cue - CUE_REMEMBERS]}"
    else:
        thief = "no clue where the thief is"
    step, bucket = divmod(target_part, 4)
    target = "at the likely target" if step == config.WAIT else \
        f"likely target {ranges[bucket]} steps, path {names[step]}"
    return f"{thief} | loot taken: {'yes' if stolen else 'no'} | {target}"
