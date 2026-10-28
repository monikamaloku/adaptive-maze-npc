"""Checks for the difficulty controller, the speed rule and the decision explanations."""

import numpy as np

import config
from dda import DDAController, apply_level
from env import HeistGame, guard_moves_this_turn
from explain import decode_state, explain_decision
from guards import RandomGuard
from state import encode_state


def test_ten_escapes_make_it_harder():
    """A thief who escapes every game pushes the level up."""
    dda = DDAController()
    changes = [dda.record(True) for _ in range(10)]
    assert dda.level == config.DDA_START_LEVEL + 1
    assert changes[-1] is True and not any(changes[:-1])


def test_ten_catches_make_it_easier():
    """A thief who never escapes pulls the level down."""
    dda = DDAController()
    for _ in range(10):
        dda.record(False)
    assert dda.level == config.DDA_START_LEVEL - 1


def test_no_change_before_the_window_is_full():
    """Nine escapes are not enough evidence yet."""
    dda = DDAController()
    for _ in range(9):
        dda.record(True)
    assert dda.level == config.DDA_START_LEVEL


def test_cooldown_blocks_a_second_change():
    """After a change, the next 4 games cannot change the level again."""
    dda = DDAController()
    for _ in range(10):
        dda.record(True)
    level = dda.level
    for _ in range(4):
        assert dda.record(True) is False
    assert dda.level == level
    assert dda.record(True) is True             # the 5th game may change it


def test_inside_the_band_nothing_changes():
    """Alternating results (50%) are on target."""
    dda = DDAController()
    for i in range(30):
        dda.record(i % 2 == 0)
    assert dda.level == config.DDA_START_LEVEL


def test_level_never_leaves_1_to_5():
    """Long streaks stop at the ends of the ladder."""
    dda = DDAController()
    for _ in range(200):
        dda.record(True)
    assert dda.level == len(config.DDA_LEVELS)
    for _ in range(200):
        dda.record(False)
    assert dda.level == 1


def test_apply_level_sets_senses_and_mistakes():
    """Level settings reach the game and the guard."""
    game, guard = HeistGame("Gallery"), RandomGuard()
    guard.mistake_rate = 0.0
    apply_level(game, guard, config.DDA_LEVELS[0])
    assert (game.vision, game.hearing, guard.mistake_rate) == (2, 1, 0.5)


def test_speed_rule():
    """0.5 = every other turn; 1.5 = an extra move every 2nd turn."""
    assert [guard_moves_this_turn(t, 0.5) for t in range(4)] == [1, 0, 1, 0]
    assert [guard_moves_this_turn(t, 1.0) for t in range(4)] == [1, 1, 1, 1]
    assert [guard_moves_this_turn(t, 1.5) for t in range(4)] == [1, 2, 1, 2]


def test_decode_matches_encode():
    """Decoding a state gives back what the guard sensed."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos, game.loot = (4, 4), (4, 1), ["A"]
    game.update_senses()
    parts = decode_state(encode_state(game))
    assert parts["kind"] == "sees" and parts["stolen"] is True
    assert config.ACTION_NAMES[parts["thief_step"]] == "Left"


def test_explanations_mention_the_reason():
    """Chasing a seen thief and slips are explained in words."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (4, 1)
    game.update_senses()
    state = encode_state(game)
    q_row = np.array([0.0, 0.0, 5.0, 0.0, 0.0])
    assert "sees the thief" in explain_decision(state, q_row, 2, False)
    assert "slip" in explain_decision(state, q_row, 0, True)
