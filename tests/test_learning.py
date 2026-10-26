"""Checks for the state encoding, the rewards and the Q-learning update."""

import numpy as np
import pytest

import config
from env import HeistGame
from q_agent import QAgent
from state import N_STATES, describe_state, distance_bucket, encode_state
from train import epsilon_at, guard_reward


# ----- state -----
def test_every_situation_maps_to_a_valid_state():
    """Random positions in every museum give indices between 0 and 999."""
    rng = np.random.default_rng(0)
    for name in ["Gallery", "Wings", "Vault"]:
        game = HeistGame(name)
        floor = list(zip(*np.nonzero(game.grid == 0)))
        for _ in range(200):
            game.guard_pos = tuple(int(x) for x in floor[rng.integers(len(floor))])
            game.thief_pos = tuple(int(x) for x in floor[rng.integers(len(floor))])
            game.thief_moved = bool(rng.integers(2))
            game.update_senses()
            assert 0 <= encode_state(game) < N_STATES


def test_distance_buckets():
    """0-1 -> 0, 2-3 -> 1, 4-6 -> 2, 7+ -> 3."""
    assert [distance_bucket(d) for d in (0, 1, 2, 3, 4, 6, 7, 20)] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_seeing_and_not_seeing_give_different_states():
    """A thief behind a wall (and silent) is a different state from a visible one."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (4, 1)       # clear line
    game.update_senses()
    seen = encode_state(game)
    game.reset("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (2, 4)       # wall in between, not moving
    game.update_senses()
    assert encode_state(game) != seen
    assert "no clue" in describe_state(encode_state(game))


def test_memory_only_matters_in_S2():
    """With a remembered spot, S2 says 'remembers' while S1 says 'no clue'."""
    game = HeistGame("Gallery")
    game.guard_pos, game.last_known = (4, 4), (4, 0)
    assert "remembers" in describe_state(encode_state(game, use_memory=True))
    assert "no clue" in describe_state(encode_state(game, use_memory=False))


def test_gem_stolen_changes_the_state():
    """The silent alarm is part of the state."""
    game = HeistGame("Gallery")
    before = encode_state(game)
    game.carrying = True
    assert encode_state(game) != before


# ----- rewards -----
def test_rewards_for_each_case():
    """Step -1, wall -10, catch +19, escape -21 under R2 and -1 under R1."""
    assert guard_reward(False, "running", "R2") == -1
    assert guard_reward(True, "running", "R2") == -10
    assert guard_reward(False, "caught", "R2") == 19
    assert guard_reward(False, "escaped", "R2") == -21
    assert guard_reward(False, "escaped", "R1") == -1


def test_epsilon_schedule():
    """Starts at 1.0, reaches 0.05 at 70% of training, then stays there."""
    assert epsilon_at(0, 1000) == pytest.approx(1.0)
    assert epsilon_at(700, 1000) == pytest.approx(0.05)
    assert epsilon_at(1000, 1000) == pytest.approx(0.05)


# ----- Q-learning -----
def test_q_update_matches_the_hand_calculation():
    """Q=2, r=-1, best next Q=5, alpha=0.1, gamma=0.95 -> 2 + 0.1*(-1 + 0.95*5 - 2) = 2.175."""
    agent = QAgent(3, 5, alpha=0.1, gamma=0.95, rng=np.random.default_rng(0))
    agent.q[0, 1] = 2.0
    agent.q[2] = [0, 5, 1, 0, 0]
    agent.update(0, 1, -1, 2, done=False)
    assert agent.q[0, 1] == pytest.approx(2.175)


def test_q_update_ignores_the_future_when_the_game_ends():
    """Catch: Q=2, r=+19 -> 2 + 0.1*(19 - 2) = 3.7, whatever the next state says."""
    agent = QAgent(3, 5, alpha=0.1, gamma=0.95, rng=np.random.default_rng(0))
    agent.q[0, 1] = 2.0
    agent.q[2] = [100, 100, 100, 100, 100]
    agent.update(0, 1, 19, 2, done=True)
    assert agent.q[0, 1] == pytest.approx(3.7)


def test_ties_are_broken_at_random():
    """With all Q-values equal, every action gets chosen sometimes."""
    agent = QAgent(1, 5, 0.1, 0.95, np.random.default_rng(0))
    picks = {agent.greedy_action(0) for _ in range(200)}
    assert picks == set(range(5))


def test_save_and_load(tmp_path):
    """A saved table loads back identically."""
    agent = QAgent(4, 5, 0.1, 0.95, np.random.default_rng(0))
    agent.q[1, 2] = 7.5
    agent.save(tmp_path / "q.npy")
    other = QAgent(4, 5, 0.1, 0.95, np.random.default_rng(0))
    other.load(tmp_path / "q.npy")
    assert np.array_equal(agent.q, other.q)
    assert config.MOVES  # config is importable alongside
