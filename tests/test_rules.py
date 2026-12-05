"""Tests for legal_actions, apply_action and is_over: playing a tile on your side or on a central pile."""

from dataclasses import replace

import pytest

from botanik.board import Board
from botanik.config import DestinationTypes
from botanik.game_state import GameState
from botanik.rules import Action, apply_action, is_over, legal_actions
from botanik.tile import SourceTile, Tile


# --- Helpers ----------------------------------------------------------------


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


def links(a: Tile, b: Tile) -> bool:
    return a.color == b.color or a.type == b.type


def fresh_round(seed: int = 42) -> GameState:
    """A new game with the first round started: 3 tiles in the arrival area."""
    return GameState.initiate_game(seed=seed).start_new_round()


def with_player_tile(state: GameState, column_index: int, player: int, tile: Tile) -> GameState:
    """Put a tile from the draw stack into a player's space, keeping every tile accounted for."""
    columns = list(state.board.columns)
    columns[column_index] = columns[column_index].update_player_tile(player, tile)
    return replace(
        state,
        board=Board(columns=tuple(columns)),
        draw_stack=tuple(t for t in state.draw_stack if t != tile),
    )


def find_unlinked(state: GameState, to: Tile) -> Tile:
    """A tile from the draw stack that shares neither colour nor type with `to`."""
    return next(t for t in state.draw_stack if not links(t, to))


def find_linked(state: GameState, to: Tile) -> Tile:
    """A tile from the draw stack that shares a colour or a type with `to`."""
    return next(t for t in state.draw_stack if links(t, to))


# --- legal_actions ------------------------------------------------------------


def test_every_arrival_tile_can_go_on_every_central_pile():
    state = fresh_round()

    central = [a for a in legal_actions(state) if a.kind == DestinationTypes.central_pile]

    assert len(central) == 3 * 5
    assert {(a.tile, a.column_id) for a in central} == {
        (tile, column.id) for tile in state.arrival_area for column in state.board.columns
    }


def test_side_actions_need_a_free_space_and_a_link_to_the_top_tile():
    state = fresh_round()
    columns = {column.id: column for column in state.board.columns}

    side = [a for a in legal_actions(state) if a.kind == DestinationTypes.player_side]

    for action in side:
        column = columns[action.column_id]
        assert column.get_player_tile(state.player_turn) is None
        assert links(action.tile, column.top_central_tile)


def test_every_linking_tile_gets_a_side_action():
    state = fresh_round()

    side = {(a.tile, a.column_id) for a in legal_actions(state) if a.kind == DestinationTypes.player_side}

    expected = {
        (tile, column.id)
        for column in state.board.columns
        for tile in state.arrival_area
        if links(tile, column.top_central_tile)
    }
    assert side == expected


def test_no_side_action_where_the_players_space_is_taken():
    state = fresh_round()
    column = state.board.columns[0]
    state = with_player_tile(state, 0, state.player_turn, find_linked(state, column.top_central_tile))

    side = [a for a in legal_actions(state) if a.kind == DestinationTypes.player_side]

    assert all(a.column_id != column.id for a in side)


def test_an_unlinked_tile_only_gets_central_actions():
    state = fresh_round()
    tops = [column.top_central_tile for column in state.board.columns]
    unlinked = next(
        (t for t in state.draw_stack if not any(links(t, top) for top in tops)),
        None,
    )
    if unlinked is None:
        pytest.skip("this seed has no tile unlinked to all five top tiles")
    state = replace(state, arrival_area=(unlinked,))

    actions = legal_actions(state)

    assert len(actions) == 5
    assert all(a.kind == DestinationTypes.central_pile for a in actions)


def test_on_player_twos_turn_player_twos_spaces_are_checked():
    state = fresh_round()
    # Two tiles left in the arrival area: it's the non-starter's turn.
    state = replace(state, arrival_area=state.arrival_area[:2])
    player = state.player_turn
    other = 2 if player == 1 else 1
    column = state.board.columns[0]
    # The other player's space is taken, the current player's is free.
    state = with_player_tile(state, 0, other, find_linked(state, column.top_central_tile))

    side = [a for a in legal_actions(state) if a.kind == DestinationTypes.player_side]
    linking_here = [t for t in state.arrival_area if links(t, column.top_central_tile)]

    assert len([a for a in side if a.column_id == column.id]) == len(linking_here)


def test_no_actions_when_the_arrival_area_is_empty():
    state = GameState.initiate_game(seed=42)

    assert legal_actions(state) == []


# --- apply_action: playing on your own side ----------------------------------------


def test_playing_on_your_side_puts_the_tile_in_your_space():
    state = fresh_round()
    action = next(a for a in legal_actions(state) if a.kind == DestinationTypes.player_side)
    player = state.player_turn

    after = apply_action(state, action)

    column = next(c for c in after.board.columns if c.id == action.column_id)
    assert column.get_player_tile(player) == action.tile
    assert action.tile not in after.arrival_area
    assert len(after.arrival_area) == 2
    assert sorted(all_tile_ids(after)) == list(range(65))


def test_apply_leaves_the_old_state_unchanged():
    state = fresh_round()
    action = legal_actions(state)[0]
    before = (state.board, state.arrival_area, state.pending_tiles)

    apply_action(state, action)

    assert (state.board, state.arrival_area, state.pending_tiles) == before


def test_apply_refuses_an_illegal_action():
    state = fresh_round()
    not_in_arrival = state.draw_stack[0]

    with pytest.raises(ValueError):
        apply_action(state, Action.central_pile_move(tile=not_in_arrival, column_id="A"))


# --- apply_action: playing on a central pile ---------------------------------------


def test_playing_on_a_pile_puts_the_tile_on_top():
    state = fresh_round()
    tile = state.arrival_area[0]

    after = apply_action(state, Action.central_pile_move(tile=tile, column_id="C"))

    column = after.board.columns[2]
    assert column.top_central_tile == tile
    assert len(column.central_tiles) == 2
    assert sorted(all_tile_ids(after)) == list(range(65))


def test_a_tile_that_still_links_is_not_released():
    state = fresh_round()
    played = state.arrival_area[0]
    state = with_player_tile(state, 2, 2, find_linked(state, played))

    after = apply_action(state, Action.central_pile_move(tile=played, column_id="C"))

    assert after.board.columns[2].get_player_tile(2) is not None
    assert after.pending_tiles == ()


def test_a_tile_with_no_link_is_released_to_its_owner():
    state = fresh_round()
    played = state.arrival_area[0]
    released = find_unlinked(state, played)
    state = with_player_tile(state, 2, 2, released)

    after = apply_action(state, Action.central_pile_move(tile=played, column_id="C"))

    assert after.board.columns[2].get_player_tile(2) is None
    assert len(after.pending_tiles) == 1
    assert after.pending_tiles[0].tile == released
    assert after.pending_tiles[0].player_id == 2
    assert sorted(all_tile_ids(after)) == list(range(65))


def test_both_players_tiles_can_be_released_at_once():
    state = fresh_round()
    played = state.arrival_area[0]
    first = find_unlinked(state, played)
    state = with_player_tile(state, 2, 1, first)
    second = find_unlinked(state, played)
    state = with_player_tile(state, 2, 2, second)

    after = apply_action(state, Action.central_pile_move(tile=played, column_id="C"))

    column = after.board.columns[2]
    assert column.players_tiles == (None, None)
    assert {(p.tile, p.player_id) for p in after.pending_tiles} == {(first, 1), (second, 2)}
    assert sorted(all_tile_ids(after)) == list(range(65))


# --- is_over ------------------------------------------------------------------


def test_a_new_game_is_not_over():
    assert not is_over(GameState.initiate_game(seed=42))


def test_game_is_over_when_the_stack_and_the_arrival_area_are_empty():
    state = replace(GameState.initiate_game(seed=42), draw_stack=(), arrival_area=())

    assert is_over(state)


def test_game_is_not_over_while_tiles_are_in_the_arrival_area():
    state = fresh_round()
    state = replace(state, draw_stack=())

    assert not is_over(state)


def test_game_is_not_over_while_tiles_are_in_the_draw_stack():
    state = replace(fresh_round(), arrival_area=())

    assert not is_over(state)
