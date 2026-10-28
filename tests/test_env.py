"""Small checks that the game rules in env.py behave as intended.

Run all tests with:  python -m pytest
"""

import numpy as np

import config
from env import HeistGame

UP, DOWN, LEFT, RIGHT, WAIT = 0, 1, 2, 3, 4


def test_walking_into_a_wall_keeps_you_in_place():
    """Gallery has a wall at (1, 1), so moving Down from (0, 1) is blocked."""
    game = HeistGame("Gallery")
    game.thief_pos = (0, 1)
    game.move_thief(DOWN)
    assert game.thief_pos == (0, 1)


def test_edge_of_grid_acts_as_a_wall():
    """The guard can't leave the grid; it counts as a wall hit."""
    game = HeistGame("Gallery")
    game.guard_pos = (0, 0)
    assert game.move_guard(UP) is True
    assert game.guard_pos == (0, 0)
    assert game.guard_wall_hits == 1


def test_stepping_on_a_treasure_picks_it_up():
    """Gallery has a painting at (2, 2); stepping on it puts it in the bag."""
    game = HeistGame("Gallery")
    game.thief_pos = (2, 3)
    game.move_thief(LEFT)
    assert game.carrying
    assert game.loot == ["A"]
    assert (2, 2) not in game.treasures


def test_thief_can_steal_several_treasures():
    """Each treasure adds its points to the bag; points only count after escaping."""
    game = HeistGame("Gallery")
    game.thief_pos = (2, 3)
    game.move_thief(LEFT)                  # painting, 300
    game.thief_pos = (4, 3)
    game.move_thief(RIGHT)                 # crown jewels, 500
    assert game.loot_value == 800
    assert game.score == 0                 # not out yet
    game.thief_pos = (7, 0)
    game.move_thief(DOWN)
    assert game.status == "escaped" and game.score == 800


def test_caught_thief_scores_nothing():
    """Getting caught loses the whole bag."""
    game = HeistGame("Gallery")
    game.loot = ["J", "A"]
    game.thief_pos, game.guard_pos = (4, 2), (4, 3)
    game.move_guard(LEFT)
    assert game.status == "caught" and game.score == 0


def test_every_museum_has_five_treasures_and_decorations():
    """All three museums pass the layout check and contain statues or benches."""
    from layouts import LAYOUTS, Layout, validate_layout
    for name in LAYOUTS:
        layout = Layout(name)
        assert validate_layout(layout)[0]
        assert layout.decor
        assert all(layout.grid[tile] == 1 for tile in layout.decor)   # decor blocks movement


def test_exit_without_loot_does_not_count():
    """Reaching an exit empty-handed is not an escape."""
    game = HeistGame("Gallery")
    game.thief_pos = (7, 0)
    game.move_thief(DOWN)
    assert game.status == "running"


def test_exit_with_loot_means_escaped():
    """Reaching an exit with at least one treasure wins the game for the thief."""
    game = HeistGame("Gallery")
    game.thief_pos, game.loot = (7, 0), ["A"]
    game.move_thief(DOWN)
    assert game.status == "escaped"


def test_guard_starts_at_one_of_its_posts():
    """Gallery has three guard posts; with an rng the guard starts at one of them."""
    game = HeistGame("Gallery")
    game.reset("Gallery", np.random.default_rng(0))
    assert game.guard_pos in [(2, 4), (4, 0), (4, 8)]


def test_guard_on_thief_tile_means_caught():
    """The guard steps onto the thief's tile."""
    game = HeistGame("Gallery")
    game.thief_pos, game.guard_pos = (4, 2), (4, 3)
    game.move_guard(LEFT)
    assert game.status == "caught"


def test_thief_walking_into_guard_means_caught():
    """The thief steps onto the guard's tile."""
    game = HeistGame("Gallery")
    game.thief_pos, game.guard_pos = (4, 2), (4, 3)
    game.move_thief(RIGHT)
    assert game.status == "caught"


def test_dawn_means_timeout():
    """After MAX_TURNS turns without a result the heist has failed."""
    game = HeistGame("Gallery")
    for _ in range(config.MAX_TURNS):
        game.end_turn()
    assert game.status == "timeout"


def test_guard_sees_along_a_clear_line():
    """(4, 4) and (4, 1) are on an open row, 3 steps apart."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (4, 1)
    assert game.guard_can_see()


def test_walls_block_sight():
    """(2, 4) is 2 steps above (4, 4), but the wall at (3, 4) is in the way."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (2, 4)
    assert not game.guard_can_see()


def test_moving_is_heard_but_waiting_is_silent():
    """Footsteps behind a wall are heard; standing still is not."""
    game = HeistGame("Gallery")
    game.guard_pos, game.thief_pos = (4, 4), (2, 3)
    game.move_thief(RIGHT)                 # to (2, 4), behind the wall
    game.update_senses()
    assert game.guard_senses == "hears"
    game.move_thief(WAIT)
    game.update_senses()
    assert game.guard_senses == "none"


def test_memory_is_forgotten_after_searching_the_spot():
    """If the guard reaches the remembered tile and senses nothing, it forgets."""
    game = HeistGame("Gallery")
    game.last_known = game.guard_pos
    game.thief_pos = (8, 8)                # far away and silent
    game.update_senses()
    assert game.last_known is None
