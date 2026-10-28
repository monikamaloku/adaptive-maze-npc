"""Plain-English explanations of the learning guard's decisions (for the on-screen panel).

Given the state number, the Q-values and the chosen action, explain_decision()
builds the "WHY" sentence, e.g.
  "Loot was taken, so it moves Down to cut the thief off at the likely exit."
"""

import config
from state import CUE_HEARS, CUE_NO_CLUE, CUE_REMEMBERS, N_TARGET, describe_state


def decode_state(index):
    """Split a state number back into its parts."""
    target_step, target_bucket = divmod(index % N_TARGET, 4)
    cue, stolen = divmod(index // N_TARGET, 2)
    if cue < CUE_HEARS:
        kind, thief_step = "sees", cue // 4
    elif cue < CUE_REMEMBERS:
        kind, thief_step = "hears", cue - CUE_HEARS
    elif cue < CUE_NO_CLUE:
        kind, thief_step = "remembers", cue - CUE_REMEMBERS
    else:
        kind, thief_step = "none", None
    return {"kind": kind, "thief_step": thief_step, "stolen": bool(stolen),
            "target_step": target_step, "target_bucket": target_bucket}


def explain_decision(index, q_row, action, was_mistake):
    """One or two sentences saying why the guard chose `action`."""
    if was_mistake:
        return "A deliberate slip: at this difficulty level the guard sometimes moves at random."
    d = decode_state(index)
    move = config.ACTION_NAMES[action]
    target = "exit" if d["stolen"] else "treasure"
    toward_thief = d["thief_step"] is not None and action == d["thief_step"]
    toward_target = action == d["target_step"]
    if toward_thief and d["kind"] == "sees":
        reason = f"It sees the thief, so it moves {move} to close in"
        reason += f" (which also guards the likely {target})." if toward_target else "."
    elif toward_thief and d["kind"] == "hears":
        reason = f"It heard footsteps that way, so it moves {move} to investigate."
    elif toward_thief:
        reason = f"It lost track of the thief, so it heads {move} to where it last sensed them."
    elif toward_target and d["stolen"]:
        reason = f"Loot was taken, so instead of chasing it moves {move} to cut the thief off at the likely exit."
    elif toward_target:
        reason = f"It moves {move} toward the treasure the thief is most likely after, to get there first."
    elif action == config.WAIT:
        spot = f" at the likely {target}" if d["target_step"] == config.WAIT else ""
        reason = f"It holds its position{spot}: waiting has the best learned value here."
    else:
        reason = f"Moving {move} has the highest learned value in this situation."
    ranked = [0.0 if abs(v) < 0.05 else v for v in sorted(q_row, reverse=True)]
    return f"{reason} (value {ranked[0]:+.1f} vs next best {ranked[1]:+.1f})"


def describe_lines(index):
    """The state description split into short lines for the panel."""
    return [part.strip() for part in describe_state(index).split("|")]
