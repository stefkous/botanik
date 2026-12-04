"""Tests for setting up a game and starting a round (what scratch.py walks through)."""

from dataclasses import replace

import pytest

from botanik.game_state import GameState
from botanik.machine import SOURCE_POSITION
from botanik.tile import SourceTile


def all_tile_ids(state: GameState) -> list[int]:
    """Every tile id in the game, wherever it is right now."""
    ids = [tile.id for tile in state.draw_stack]
    ids += [tile.id for tile in state.arrival_area]
    ids += [pending.tile.id for pending in state.pending_tiles]
    ids += [tile.id for tile in state.removed_tiles]
    for column in state.board.columns:
        ids += [tile.id for tile in column.central_tiles]
        ids += [tile.id for tile in column.players_tiles if tile is not None]
    for machine in state.machines:
        ids += [tile.id for tile in machine.tiles.values() if not isinstance(tile, SourceTile)]
    return ids


# --- Setup ---------------------------------------------------------------


def test_setup_deals_one_central_tile_per_column():
    game = GameState.initiate_game(seed=42)

    assert len(game.board.columns) == 5
    assert [column.id for column in game.board.columns] == ["A", "B", "C", "D", "E"]
    for column in game.board.columns:
        assert len(column.central_tiles) == 1
        assert column.players_tiles == (None, None)


def test_setup_leaves_60_tiles_in_the_draw_stack():
    game = GameState.initiate_game(seed=42)

    assert len(game.draw_stack) == 60


def test_setup_starts_empty_everywhere_else():
    game = GameState.initiate_game(seed=42)

    assert game.round == 0
    assert game.arrival_area == ()
    assert game.pending_tiles == ()
    assert game.removed_tiles == ()


def test_setup_gives_each_player_a_machine_with_their_source():
    game = GameState.initiate_game(seed=42)

    assert [machine.player_id for machine in game.machines] == [1, 2]
    for machine in game.machines:
        assert isinstance(machine.tiles[SOURCE_POSITION], SourceTile)


def test_setup_keeps_every_tile_exactly_once():
    game = GameState.initiate_game(seed=42)

    ids = all_tile_ids(game)
    assert sorted(ids) == list(range(65))


def test_setup_stores_the_seed():
    game = GameState.initiate_game(seed=7)

    assert game.seed == 7


# --- Same seed, same game -------------------------------------------------


def test_same_seed_gives_the_same_game():
    first = GameState.initiate_game(seed=42)
    second = GameState.initiate_game(seed=42)

    assert first.draw_stack == second.draw_stack
    assert first.board == second.board
    assert first.player_turn == second.player_turn


def test_different_seeds_give_different_games():
    first = GameState.initiate_game(seed=1)
    second = GameState.initiate_game(seed=2)

    assert first.draw_stack != second.draw_stack


# --- Starting a round -----------------------------------------------------


def test_new_round_moves_three_tiles_to_the_arrival_area():
    game = GameState.initiate_game(seed=42)

    after = game.start_new_round()

    assert len(after.arrival_area) == 3
    assert len(after.draw_stack) == 57
    assert after.arrival_area == game.draw_stack[:3]
    assert after.round == 1


def test_new_round_leaves_the_old_state_unchanged():
    game = GameState.initiate_game(seed=42)
    stack_before = game.draw_stack

    game.start_new_round()

    assert game.draw_stack == stack_before
    assert game.arrival_area == ()
    assert game.round == 0


def test_new_round_keeps_every_tile_exactly_once():
    after = GameState.initiate_game(seed=42).start_new_round()

    ids = all_tile_ids(after)
    assert sorted(ids) == list(range(65))


def test_new_round_switches_the_round_starters():

    game = GameState.initiate_game(seed=42)
    first_round = game.start_new_round()
    second_round = first_round.start_new_round()
    third_round = second_round.start_new_round()

    assert game.round_starter == first_round.round_starter
    assert second_round.round_starter != first_round.round_starter
    assert third_round.round_starter == first_round.round_starter


def test_new_round_refuses_when_fewer_than_three_tiles_are_left():
    game = GameState.initiate_game(seed=42)
    almost_empty = replace(game, draw_stack=game.draw_stack[:2])

    with pytest.raises(ValueError):
        almost_empty.start_new_round()
