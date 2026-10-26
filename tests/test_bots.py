"""Checks for the BFS helper, the thief bots and the baseline guards."""

import numpy as np

import config
from env import HeistGame
from guards import GUARD_NAMES, make_guard
from thieves import THIEF_NAMES, bfs_next_step, make_thief


def test_bfs_next_step_moves_closer_to_the_goal():
    """From (4, 0) to the exit at (8, 0), the first step is Down."""
    game = HeistGame("Gallery")
    assert config.ACTION_NAMES[bfs_next_step(game, (4, 0), (8, 0))] == "Down"


def test_bfs_next_step_returns_none_when_boxed_in():
    """If every neighbour is blocked there is no path."""
    game = HeistGame("Gallery")
    blocked = {(0, 0), (0, 2), (1, 1)}
    assert bfs_next_step(game, (0, 1), (8, 8), blocked) is None


def test_every_thief_returns_a_valid_action():
    """Each thief gives an action number 0-4 from the start."""
    rng = np.random.default_rng(0)
    game = HeistGame("Wings")
    for name in THIEF_NAMES:
        assert make_thief(name).choose_move(game, rng) in range(5)


def test_guards_without_a_clue_do_not_chase():
    """With no memory, the greedy guard waits instead of using the true position."""
    rng = np.random.default_rng(0)
    game = HeistGame("Gallery")
    assert game.last_known is None
    assert make_guard("greedy").choose_move(game, rng) == config.WAIT


def test_every_baseline_guard_returns_a_valid_action():
    """Each baseline guard gives an action number 0-4."""
    rng = np.random.default_rng(0)
    game = HeistGame("Vault")
    game.last_known = (0, 4)
    for name in GUARD_NAMES:
        if name != "q":
            assert make_guard(name).choose_move(game, rng) in range(5)


def test_q_guard_follows_its_table(tmp_path):
    """A Q-table that strongly prefers Wait makes the guard wait in every state."""
    table = np.zeros((1000, 5))
    table[:, config.WAIT] = 1.0
    np.save(tmp_path / "q.npy", table)
    game = HeistGame("Gallery")
    guard = make_guard("q", tmp_path / "q.npy")
    assert guard.choose_move(game, np.random.default_rng(0)) == config.WAIT
