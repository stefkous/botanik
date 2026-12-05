"""Tests for the Meca-Botanist swap: legal_swaps and apply_swap."""

from dataclasses import replace

from botanik.board import Board
from botanik.config import TileTypes
from botanik.game_state import GameState, PendingTile
from botanik.rules import MecaSwap, apply_swap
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


def with_pending_meca(player: int = 1) -> GameState:
    """A new game where a Meca-Botanist from the draw stack is waiting for `player` to swap it."""
    state = GameState.initiate_game(seed=42)
    meca = next(t for t in state.draw_stack if t.type == TileTypes.meca_botanist)
    state = replace(state, draw_stack=tuple(t for t in state.draw_stack if t != meca))
    return state.update_pending_tiles(released_tile=meca, player_id=player)


def test_swap_puts_the_meca_on_the_pile_and_gives_the_top_tile_to_its_owner():
    state = with_pending_meca(player=2)
    meca = state.pending_tiles[0]
    old_top = state.board.columns[2].top_central_tile

    after = apply_swap(state, MecaSwap(meca_tile=meca, column_id="C"))

    column = after.board.columns[2]
    assert column.top_central_tile == meca.tile
    assert len(column.central_tiles) == 1
    assert after.pending_tiles == (PendingTile(tile=old_top, player_id=2),)
    assert sorted(all_tile_ids(after)) == list(range(65))


def test_swap_releases_a_player_tile_with_no_link_to_the_meca():
    state = with_pending_meca(player=1)
    meca = state.pending_tiles[0]
    # Give player 2 a tile in column C that shares neither colour nor type with the Meca.
    unlinked = next(
        t for t in state.draw_stack if t.color != meca.tile.color and t.type != TileTypes.meca_botanist
    )
    columns = list(state.board.columns)
    columns[2] = columns[2].update_player_tile(2, unlinked)
    state = replace(
        state,
        board=Board(columns=tuple(columns)),
        draw_stack=tuple(t for t in state.draw_stack if t != unlinked),
    )
    old_top = state.board.columns[2].top_central_tile

    after = apply_swap(state, MecaSwap(meca_tile=meca, column_id="C"))

    assert after.board.columns[2].players_tiles == (None, None)
    assert set(after.pending_tiles) == {
        PendingTile(tile=unlinked, player_id=2),
        PendingTile(tile=old_top, player_id=1),
    }
    assert sorted(all_tile_ids(after)) == list(range(65))
