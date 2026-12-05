"""Tests for setting up a game and starting a round (what scratch.py walks through)."""

from dataclasses import replace

import pytest

from botanik.game_state import GameState, PendingTile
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
        ids += [placed.tile.id for placed in machine.tiles.values() if not isinstance(placed, SourceTile)]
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
    assert first.round_starter == second.round_starter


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
    # The arrival area must be empty before the next round, so clear it as if the tiles were played.
    second_round = replace(first_round, arrival_area=()).start_new_round()
    third_round = replace(second_round, arrival_area=()).start_new_round()

    assert game.round_starter == first_round.round_starter
    assert second_round.round_starter != first_round.round_starter
    assert third_round.round_starter == first_round.round_starter


def test_new_round_refuses_while_tiles_are_still_in_the_arrival_area():
    game = GameState.initiate_game(seed=42).start_new_round()

    with pytest.raises(ValueError):
        game.start_new_round()


def test_new_round_refuses_when_fewer_than_three_tiles_are_left():
    game = GameState.initiate_game(seed=42)
    almost_empty = replace(game, draw_stack=game.draw_stack[:2])

    with pytest.raises(ValueError):
        almost_empty.start_new_round()


# --- Whose turn it is -----------------------------------------------------------


@pytest.mark.parametrize("tiles_left, starter_plays", [(3, True), (2, False), (1, True)])
def test_player_turn_follows_the_tiles_left_in_the_arrival_area(tiles_left, starter_plays):
    state = GameState.initiate_game(seed=42).start_new_round()
    state = replace(state, arrival_area=state.arrival_area[:tiles_left])
    other = 2 if state.round_starter == 1 else 1

    assert state.player_turn == (state.round_starter if starter_plays else other)


# --- Pending tiles --------------------------------------------------------------


def test_update_pending_tiles_adds_the_tile_for_that_player():
    game = GameState.initiate_game(seed=42)
    tile = game.draw_stack[0]

    after = game.update_pending_tiles(released_tile=tile, player_id=2)

    assert len(after.pending_tiles) == 1
    assert after.pending_tiles[0] == PendingTile(tile=tile, player_id=2)


def test_update_pending_tiles_keeps_earlier_pending_tiles_in_order():
    game = GameState.initiate_game(seed=42)
    first, second = game.draw_stack[0], game.draw_stack[1]

    after = game.update_pending_tiles(first, 1).update_pending_tiles(second, 2)

    assert [(p.tile, p.player_id) for p in after.pending_tiles] == [(first, 1), (second, 2)]


def test_update_pending_tiles_leaves_the_old_state_unchanged():
    game = GameState.initiate_game(seed=42)

    game.update_pending_tiles(released_tile=game.draw_stack[0], player_id=1)

    assert game.pending_tiles == ()


def test_pending_tile_refuses_an_unknown_player():
    game = GameState.initiate_game(seed=42)

    with pytest.raises(ValueError):
        PendingTile(tile=game.draw_stack[0], player_id=3)


# --- GameState validation -------------------------------------------------------


def test_game_state_refuses_an_unknown_round_starter():
    with pytest.raises(ValueError):
        replace(GameState.initiate_game(seed=42), round_starter=3)


def test_game_state_refuses_a_negative_round():
    with pytest.raises(ValueError):
        replace(GameState.initiate_game(seed=42), round=-1)


def test_game_state_refuses_a_negative_seed():
    with pytest.raises(ValueError):
        replace(GameState.initiate_game(seed=42), seed=-1)


def test_game_state_refuses_machines_in_the_wrong_order():
    game = GameState.initiate_game(seed=42)

    with pytest.raises(ValueError):
        replace(game, machines=(game.machines[1], game.machines[0]))


def test_game_state_refuses_a_missing_machine():
    game = GameState.initiate_game(seed=42)

    with pytest.raises(ValueError):
        replace(game, machines=(game.machines[0],))
