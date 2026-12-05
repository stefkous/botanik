"""Tests for Tile, AllTiles and SourceTile."""

from collections import Counter

import pytest

from botanik.config import TOTAL_TILES, Colours, Side, TileTypes, type_mapping
from botanik.tile import AllTiles, SourceTile, Tile

test_tile = Tile(id=1, color=Colours.green, type=TileTypes.plant, flowers=3)
ALL = AllTiles.create_tiles()


# --- Tile -----------------------------------------------------------------------


def test_tile_properties():
    assert test_tile.id == 1
    assert test_tile.color == Colours.green
    assert test_tile.type == TileTypes.plant
    assert test_tile.flowers == 3
    assert test_tile.open_sides == frozenset({2})


@pytest.mark.parametrize("tile_id", [-1, 65, 100])
def test_tile_refuses_an_id_out_of_range(tile_id):
    with pytest.raises(ValueError):
        Tile(id=tile_id, color=Colours.green, type=TileTypes.plant, flowers=3)


@pytest.mark.parametrize("tile_id", [0, 64])
def test_tile_accepts_the_first_and_last_id(tile_id):
    assert Tile(id=tile_id, color=Colours.green, type=TileTypes.plant, flowers=3).id == tile_id


def test_tile_refuses_an_unknown_type():
    with pytest.raises(ValueError):
        Tile(id=2, color=Colours.red, type="invalid_type", flowers=1)


def test_tile_refuses_an_unknown_colour():
    with pytest.raises(ValueError):
        Tile(id=2, color="purple", type=TileTypes.cross, flowers=0)


def test_tile_refuses_an_unknown_flower_count():
    with pytest.raises(ValueError):
        Tile(id=2, color=Colours.red, type=TileTypes.cross, flowers=2)


@pytest.mark.parametrize("tile_type", list(TileTypes))
def test_open_sides_come_from_the_type_table(tile_type):
    tile = Tile(id=0, color=Colours.red, type=tile_type, flowers=type_mapping[tile_type].flowers[0])

    assert tile.open_sides == type_mapping[tile_type].sides


# --- AllTiles -------------------------------------------------------------------


def test_create_tiles_makes_65_tiles_with_ids_0_to_64():
    assert len(ALL.tiles) == TOTAL_TILES == 65
    assert sorted(tile.id for tile in ALL.tiles) == list(range(65))


def test_create_tiles_makes_13_tiles_per_colour():
    assert Counter(tile.color for tile in ALL.tiles) == {colour: 13 for colour in Colours}


@pytest.mark.parametrize("colour", list(Colours))
def test_each_colour_has_the_flowers_from_the_type_table(colour):
    for tile_type, features in type_mapping.items():
        flowers = sorted(t.flowers for t in ALL.tiles if t.color == colour and t.type == tile_type)
        assert flowers == sorted(features.flowers)


def test_all_tiles_refuses_the_wrong_number_of_tiles():
    with pytest.raises(ValueError):
        AllTiles(tiles=[test_tile, test_tile])


def test_all_tiles_refuses_duplicate_tiles():
    tiles = list(ALL.tiles)
    tiles[1] = tiles[0]

    with pytest.raises(ValueError):
        AllTiles(tiles=tiles)


# --- shuffled_draw_stack --------------------------------------------------------


def test_shuffled_draw_stack_holds_every_tile_once():
    stack = ALL.shuffled_draw_stack(seed=42)

    assert isinstance(stack, tuple)
    assert sorted(tile.id for tile in stack) == list(range(65))


def test_same_seed_gives_the_same_order():
    assert ALL.shuffled_draw_stack(seed=7) == ALL.shuffled_draw_stack(seed=7)


def test_different_seeds_give_different_orders():
    assert ALL.shuffled_draw_stack(seed=1) != ALL.shuffled_draw_stack(seed=2)


def test_shuffling_does_not_change_the_original_tiles():
    before = list(ALL.tiles)

    ALL.shuffled_draw_stack(seed=3)

    assert ALL.tiles == before


# --- SourceTile -----------------------------------------------------------------


def test_source_tile_opens_at_the_bottom_by_default():
    assert SourceTile(belongs_to_player=1).open_side == Side.bottom
