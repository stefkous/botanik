"""Tests for Machine and PlacedTile: the grid each player builds."""

import pytest

from botanik.config import RotationDegrees, Side, TileTypes
from botanik.machine import SOURCE_POSITION, Machine, PlacedTile, TilePosition
from botanik.tile import AllTiles, SourceTile

TILES = AllTiles.create_tiles().tiles


# --- Machine.new ----------------------------------------------------------------


@pytest.mark.parametrize("player", [1, 2])
def test_new_machine_has_only_the_source_at_the_origin(player):
    machine = Machine.new(player_id=player)

    assert list(machine.tiles.keys()) == [SOURCE_POSITION]
    assert isinstance(machine.source, SourceTile)
    assert machine.player_id == player


def test_new_machine_refuses_an_unknown_player():
    with pytest.raises(ValueError):
        Machine.new(player_id=3)


def test_machine_without_a_source_is_refused():
    with pytest.raises(ValueError):
        Machine(tiles={})


def test_machine_with_something_else_at_the_origin_is_refused():
    with pytest.raises(ValueError):
        Machine(tiles={SOURCE_POSITION: PlacedTile(tile=TILES[0], rotation=RotationDegrees.deg_0)})


def test_machine_tiles_cannot_be_changed_in_place():
    machine = Machine.new(player_id=1)

    with pytest.raises(TypeError):
        machine.tiles[TilePosition(0, 1)] = PlacedTile(tile=TILES[0], rotation=RotationDegrees.deg_0)


def test_machine_does_not_follow_changes_to_the_dict_it_was_built_from():
    source_dict = {SOURCE_POSITION: SourceTile(belongs_to_player=1)}
    machine = Machine(tiles=source_dict)

    source_dict[TilePosition(0, 1)] = PlacedTile(tile=TILES[0], rotation=RotationDegrees.deg_0)

    assert TilePosition(0, 1) not in machine.tiles


# --- Machine.with_tile ----------------------------------------------------------


def test_with_tile_stores_a_placed_tile_with_its_rotation():
    machine = Machine.new(player_id=1)
    position = TilePosition(0, 1)

    after = machine.with_tile(position=position, tile=TILES[5], rotation=RotationDegrees.deg_90)

    assert after.tiles[position] == PlacedTile(tile=TILES[5], rotation=RotationDegrees.deg_90)
    assert after.player_id == 1
    assert after.tiles[SOURCE_POSITION] == machine.tiles[SOURCE_POSITION]


def test_with_tile_leaves_the_old_machine_unchanged():
    machine = Machine.new(player_id=1)

    machine.with_tile(position=TilePosition(0, 1), tile=TILES[5], rotation=RotationDegrees.deg_0)

    assert list(machine.tiles.keys()) == [SOURCE_POSITION]


def test_with_tile_refuses_the_source_position():
    machine = Machine.new(player_id=1)

    with pytest.raises(ValueError):
        machine.with_tile(position=SOURCE_POSITION, tile=TILES[5], rotation=RotationDegrees.deg_0)


def test_with_tile_refuses_a_position_that_is_already_taken():
    position = TilePosition(0, 1)
    machine = Machine.new(player_id=1).with_tile(position=position, tile=TILES[5], rotation=RotationDegrees.deg_0)

    with pytest.raises(ValueError):
        machine.with_tile(position=position, tile=TILES[6], rotation=RotationDegrees.deg_0)


def test_with_tile_can_be_chained():
    machine = (
        Machine.new(player_id=2)
        .with_tile(position=TilePosition(0, 1), tile=TILES[5], rotation=RotationDegrees.deg_0)
        .with_tile(position=TilePosition(0, 2), tile=TILES[6], rotation=RotationDegrees.deg_180)
    )

    assert len(machine.tiles) == 3
    assert machine.tiles[TilePosition(0, 2)].rotation == RotationDegrees.deg_180


# --- TilePosition ---------------------------------------------------------------


def test_tile_positions_with_the_same_coordinates_are_equal():
    assert TilePosition(1, 2) == TilePosition(x=1, y=2)
    assert len({TilePosition(1, 2), TilePosition(1, 2)}) == 1


# --- PlacedTile.rotated_open_sides ----------------------------------------------


def tile_of(tile_type):
    return next(t for t in TILES if t.type == tile_type)


@pytest.mark.parametrize(
    "rotation, expected",
    [
        (RotationDegrees.deg_0, {Side.right, Side.bottom}),
        (RotationDegrees.deg_90, {Side.bottom, Side.left}),
        (RotationDegrees.deg_180, {Side.left, Side.top}),
        (RotationDegrees.deg_270, {Side.top, Side.right}),
    ],
)
def test_corner_pipes_turn_clockwise_with_the_rotation(rotation, expected):
    placed = PlacedTile(tile=tile_of(TileTypes.corner), rotation=rotation)

    assert placed.rotated_open_sides == frozenset(expected)


def test_straight_turned_once_runs_left_to_right():
    placed = PlacedTile(tile=tile_of(TileTypes.straight), rotation=RotationDegrees.deg_90)

    assert placed.rotated_open_sides == frozenset({Side.right, Side.left})


@pytest.mark.parametrize("rotation", list(RotationDegrees))
def test_cross_has_all_four_pipes_in_every_rotation(rotation):
    placed = PlacedTile(tile=tile_of(TileTypes.cross), rotation=rotation)

    assert placed.rotated_open_sides == frozenset(Side)


@pytest.mark.parametrize("rotation", list(RotationDegrees))
def test_meca_botanist_has_no_pipes_in_any_rotation(rotation):
    placed = PlacedTile(tile=tile_of(TileTypes.meca_botanist), rotation=rotation)

    assert placed.rotated_open_sides == frozenset()


@pytest.mark.parametrize("tile_type", list(TileTypes))
def test_no_rotation_keeps_the_printed_pipes(tile_type):
    tile = tile_of(tile_type)

    assert PlacedTile(tile=tile, rotation=RotationDegrees.deg_0).rotated_open_sides == tile.open_sides
