"""Tests for Column and Board."""

import pytest

from botanik.board import Board, Column
from botanik.tile import AllTiles

TILES = AllTiles.create_tiles().tiles


def five_columns() -> list[Column]:
    return [Column.new(id=column_id, starting_tile=TILES[i]) for i, column_id in enumerate("ABCDE")]


# --- Column ---------------------------------------------------------------------


def test_new_column_has_one_central_tile_and_empty_player_spaces():
    column = Column.new(id="A", starting_tile=TILES[0])

    assert column.id == "A"
    assert column.central_tiles == (TILES[0],)
    assert column.players_tiles == (None, None)
    assert column.top_central_tile == TILES[0]


def test_column_turns_lists_into_tuples():
    column = Column(id="A", central_tiles=[TILES[0]], players_tiles=[None, None])

    assert isinstance(column.central_tiles, tuple)
    assert isinstance(column.players_tiles, tuple)


def test_column_refuses_an_empty_central_pile():
    with pytest.raises(ValueError):
        Column(id="A", central_tiles=(), players_tiles=(None, None))


@pytest.mark.parametrize("players_tiles", [(None,), (None, None, None)])
def test_column_refuses_anything_but_two_player_spaces(players_tiles):
    with pytest.raises(ValueError):
        Column(id="A", central_tiles=(TILES[0],), players_tiles=players_tiles)


def test_update_central_tile_puts_the_tile_on_top():
    column = Column.new(id="A", starting_tile=TILES[0])

    after = column.update_central_tile(TILES[1])

    assert after.central_tiles == (TILES[0], TILES[1])
    assert after.top_central_tile == TILES[1]
    assert column.central_tiles == (TILES[0],)


@pytest.mark.parametrize("player, expected", [(1, (TILES[1], None)), (2, (None, TILES[1]))])
def test_update_player_tile_fills_only_that_players_space(player, expected):
    column = Column.new(id="A", starting_tile=TILES[0])

    after = column.update_player_tile(player, TILES[1])

    assert after.players_tiles == expected
    assert after.get_player_tile(player) == TILES[1]
    assert column.players_tiles == (None, None)


def test_update_player_tile_with_none_empties_the_space():
    column = Column.new(id="A", starting_tile=TILES[0]).update_player_tile(2, TILES[1])

    after = column.update_player_tile(2, None)

    assert after.players_tiles == (None, None)


def test_updating_a_column_keeps_its_id_and_other_tiles():
    column = Column.new(id="C", starting_tile=TILES[0]).update_player_tile(1, TILES[1])

    after = column.update_central_tile(TILES[2]).update_player_tile(2, TILES[3])

    assert after.id == "C"
    assert after.players_tiles == (TILES[1], TILES[3])
    assert after.central_tiles == (TILES[0], TILES[2])


# --- Board ----------------------------------------------------------------------


def test_board_holds_five_columns_in_order():
    board = Board(columns=tuple(five_columns()))

    assert [column.id for column in board.columns] == ["A", "B", "C", "D", "E"]


@pytest.mark.parametrize("count", [0, 4, 6])
def test_board_refuses_anything_but_five_columns(count):
    columns = (five_columns() * 2)[:count]

    with pytest.raises(ValueError):
        Board(columns=tuple(columns))


def test_board_refuses_an_unknown_column_id():
    columns = five_columns()
    columns[4] = Column.new(id="F", starting_tile=TILES[4])

    with pytest.raises(ValueError):
        Board(columns=tuple(columns))
