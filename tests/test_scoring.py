"""Tests for connected_positions, calculate_score and ScoreBoard.

Machines are built by hand. Positions: x grows to the right, y grows downwards,
the Source is at (0, 0) with its pipe at the bottom.
Pipes per type (no rotation): straight = top+bottom, corner = right+bottom,
tee = right+bottom+left, cross = all four, plant/vegetable = bottom only.
Each rotation turns the pipes one quarter clockwise.
"""

import pytest

from botanik.config import Colours, RotationDegrees, TileTypes
from botanik.machine import SOURCE_POSITION, Machine, PlacedTile, TilePosition
from botanik.rules import ScoreBoard, calculate_score, connected_positions
from botanik.tile import AllTiles, SourceTile

TILES = AllTiles.create_tiles().tiles
R0, R90, R180, R270 = RotationDegrees.deg_0, RotationDegrees.deg_90, RotationDegrees.deg_180, RotationDegrees.deg_270


def tile(colour, tile_type, flowers=0):
    """A real tile from the game with this colour, type and number of flowers."""
    return next(t for t in TILES if t.color == colour and t.type == tile_type and t.flowers == flowers)


def machine(*placed):
    """Player 1's machine with the Source plus (x, y, tile, rotation) entries."""
    tiles = {SOURCE_POSITION: SourceTile(belongs_to_player=1)}
    for x, y, t, rotation in placed:
        tiles[TilePosition(x, y)] = PlacedTile(tile=t, rotation=rotation)
    return Machine(tiles=tiles)


def positions(*xy):
    return {TilePosition(x, y) for x, y in xy}


GREEN_STRAIGHT = tile(Colours.green, TileTypes.straight)
RED_STRAIGHT = tile(Colours.red, TileTypes.straight)
GREEN_CORNER = tile(Colours.green, TileTypes.corner)
RED_CROSS = tile(Colours.red, TileTypes.cross)


# --- connected_positions --------------------------------------------------------


def test_a_machine_with_only_the_source_is_just_the_source():
    assert connected_positions(machine()) == {SOURCE_POSITION}


def test_a_tile_whose_pipe_meets_the_source_is_connected():
    m = machine((0, 1, GREEN_STRAIGHT, R0))  # straight: top+bottom, top meets the Source

    assert connected_positions(m) == positions((0, 0), (0, 1))


def test_a_tile_below_the_source_without_a_top_pipe_is_not_connected():
    m = machine((0, 1, GREEN_CORNER, R0))  # corner: right+bottom, no top

    assert connected_positions(m) == {SOURCE_POSITION}


def test_rotation_decides_whether_a_tile_connects():
    m = machine((0, 1, GREEN_CORNER, R270))  # corner turned 3 times: top+right

    assert connected_positions(m) == positions((0, 0), (0, 1))


def test_a_tile_beside_the_source_is_not_connected():
    # The Source only has a pipe at the bottom, even if the neighbour has a pipe facing it.
    m = machine((1, 0, GREEN_STRAIGHT, R90))  # straight turned once: right+left

    assert connected_positions(m) == {SOURCE_POSITION}


def test_connection_follows_a_chain_of_pipes():
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0),   # top+bottom
        (0, 2, GREEN_CORNER, R270),   # top+right
        (1, 2, RED_STRAIGHT, R90),    # right+left
    )

    assert connected_positions(m) == positions((0, 0), (0, 1), (0, 2), (1, 2))


def test_a_broken_pipe_cuts_off_the_rest_of_the_chain():
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0),   # top+bottom
        (0, 2, GREEN_CORNER, R270),   # top+right
        (1, 2, RED_STRAIGHT, R0),     # top+bottom: no left pipe, so the chain breaks here
        (1, 3, RED_STRAIGHT, R0),     # touches (1, 2) by pipe, but (1, 2) is not connected
    )

    assert connected_positions(m) == positions((0, 0), (0, 1), (0, 2))


def test_both_tiles_need_a_pipe_on_the_shared_side():
    m = machine(
        (0, 1, RED_CROSS, R0),        # all four pipes
        (1, 1, GREEN_STRAIGHT, R0),   # top+bottom: no left pipe facing the cross
    )

    assert connected_positions(m) == positions((0, 0), (0, 1))


# --- calculate_score: connected tiles only --------------------------------------------------


def test_an_empty_machine_scores_nothing():
    assert calculate_score(machine()) == 0


def test_flowers_on_a_connected_tile_score():
    m = machine((0, 1, tile(Colours.yellow, TileTypes.straight, flowers=1), R0))

    assert calculate_score(m) == 1


def test_flowers_on_a_disconnected_tile_do_not_score():
    m = machine((0, 1, tile(Colours.yellow, TileTypes.corner, flowers=1), R0))  # no top pipe

    assert calculate_score(m) == 0


# --- calculate_score: plants and vegetables ---------------------------------------------------


@pytest.mark.parametrize("tile_type", [TileTypes.plant, TileTypes.vegetable])
def test_plant_flowers_score_when_piped_to_the_same_colour(tile_type):
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0),
        (0, 2, tile(Colours.green, tile_type, flowers=3), R180),  # pipe turned to the top
    )

    assert calculate_score(m) == 3


@pytest.mark.parametrize("tile_type", [TileTypes.plant, TileTypes.vegetable])
def test_plant_flowers_do_not_score_when_piped_to_another_colour(tile_type):
    m = machine(
        (0, 1, RED_STRAIGHT, R0),
        (0, 2, tile(Colours.green, tile_type, flowers=3), R180),
    )

    assert calculate_score(m) == 0


def test_plant_plugged_into_the_source_does_not_score():
    m = machine((0, 1, tile(Colours.green, TileTypes.plant, flowers=3), R180))

    assert calculate_score(m) == 0


def test_a_same_colour_tile_that_only_touches_the_plant_does_not_count():
    # The green straight beside the plant touches it, but the plant's only pipe goes to the red tile.
    m = machine(
        (0, 1, RED_CROSS, R0),
        (0, 2, tile(Colours.green, TileTypes.plant, flowers=3), R180),
        (1, 1, tile(Colours.green, TileTypes.straight), R90),
    )

    assert calculate_score(m) == 0


# --- calculate_score: colour groups -----------------------------------------------------------


def test_a_line_of_three_same_colour_tiles_scores_three():
    m = machine((0, 1, GREEN_STRAIGHT, R0), (0, 2, GREEN_STRAIGHT, R0), (0, 3, GREEN_STRAIGHT, R0))

    assert calculate_score(m) == 3


def test_a_group_of_two_scores_nothing():
    m = machine((0, 1, GREEN_STRAIGHT, R0), (0, 2, GREEN_STRAIGHT, R0))

    assert calculate_score(m) == 0


def test_a_longer_group_scores_one_per_tile():
    m = machine(*[(0, y, GREEN_STRAIGHT, R0) for y in range(1, 6)])

    assert calculate_score(m) == 5


def test_two_separate_groups_of_the_same_colour_both_score():
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0), (0, 2, GREEN_STRAIGHT, R0), (0, 3, GREEN_STRAIGHT, R0),
        (0, 4, RED_STRAIGHT, R0),
        (0, 5, GREEN_STRAIGHT, R0), (0, 6, GREEN_STRAIGHT, R0), (0, 7, GREEN_STRAIGHT, R0),
    )

    assert calculate_score(m) == 6


def test_groups_count_tiles_that_touch_even_without_a_pipe_between_them():
    m = machine(
        (0, 1, RED_CROSS, R0),        # all four pipes
        (1, 1, GREEN_STRAIGHT, R90),  # right+left: connected through the cross
        (0, 2, GREEN_CORNER, R270),   # top+right: connected through the cross
        (1, 2, GREEN_STRAIGHT, R90),  # right+left: connected through the corner
    )
    # (1, 1) and (1, 2) touch but share no pipe; all three greens still form one group.

    assert calculate_score(m) == 3


def test_a_disconnected_tile_does_not_complete_a_group():
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0),
        (0, 2, GREEN_STRAIGHT, R0),
        (1, 2, GREEN_STRAIGHT, R0),   # touches the green line, but has no left pipe: not connected
    )

    assert calculate_score(m) == 0


def test_groups_and_flowers_add_up():
    m = machine(
        (0, 1, GREEN_STRAIGHT, R0),
        (0, 2, GREEN_STRAIGHT, R0),
        (0, 3, tile(Colours.green, TileTypes.straight, flowers=1), R0),
        (0, 4, tile(Colours.green, TileTypes.plant, flowers=3), R180),
    )
    # one green group of 4 = 4, the straight's flower = 1, the plant is piped to green = 3

    assert calculate_score(m) == 8


# --- ScoreBoard ---------------------------------------------------------------------


def test_score_board_keeps_its_numbers():
    board = ScoreBoard(player_1_score=12, player_2_score=9, player_1_tile_count=7, player_2_tile_count=5)

    assert (board.player_1_score, board.player_2_score) == (12, 9)
    assert (board.player_1_tile_count, board.player_2_tile_count) == (7, 5)


@pytest.mark.parametrize("p1, p2", [(-1, 0), (0, -1)])
def test_score_board_refuses_a_negative_score(p1, p2):
    with pytest.raises(ValueError):
        ScoreBoard(player_1_score=p1, player_2_score=p2, player_1_tile_count=0, player_2_tile_count=0)
