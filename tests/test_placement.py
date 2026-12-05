"""Tests for legal_positions, Placement and apply_placement: putting a released tile into a machine."""

from dataclasses import replace

import pytest

from botanik.config import RotationDegrees
from botanik.game_state import GameState, PendingTile
from botanik.machine import SOURCE_POSITION, Machine, PlacedTile, TilePosition
from botanik.rules import Placement, apply_placement, legal_positions
from botanik.tile import AllTiles, SourceTile

TILES = AllTiles.create_tiles().tiles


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


def with_pending(state: GameState, player: int, count: int = 1) -> GameState:
    """Move tiles from the draw stack into pending for a player, keeping every tile accounted for."""
    for tile in state.draw_stack[:count]:
        state = state.update_pending_tiles(released_tile=tile, player_id=player)
    return replace(state, draw_stack=state.draw_stack[count:])


# --- legal_positions ------------------------------------------------------------


def test_fresh_machine_has_the_four_spaces_around_the_source():
    machine = Machine.new(player_id=1)

    assert legal_positions(machine) == {
        TilePosition(0, -1),
        TilePosition(1, 0),
        TilePosition(0, 1),
        TilePosition(-1, 0),
    }


def test_placing_a_tile_grows_the_frontier():
    machine = Machine.new(player_id=1).with_tile(
        position=TilePosition(0, 1), tile=TILES[0], rotation=RotationDegrees.deg_0
    )

    assert legal_positions(machine) == {
        TilePosition(0, -1),
        TilePosition(1, 0),
        TilePosition(-1, 0),
        TilePosition(1, 1),
        TilePosition(-1, 1),
        TilePosition(0, 2),
    }


def test_legal_positions_never_include_a_taken_space():
    machine = (
        Machine.new(player_id=1)
        .with_tile(position=TilePosition(0, 1), tile=TILES[0], rotation=RotationDegrees.deg_0)
        .with_tile(position=TilePosition(1, 1), tile=TILES[1], rotation=RotationDegrees.deg_0)
    )

    assert legal_positions(machine).isdisjoint(machine.tiles.keys())


def test_legal_positions_are_all_next_to_a_tile():
    machine = (
        Machine.new(player_id=1)
        .with_tile(position=TilePosition(0, 1), tile=TILES[0], rotation=RotationDegrees.deg_0)
        .with_tile(position=TilePosition(0, 2), tile=TILES[1], rotation=RotationDegrees.deg_0)
    )

    for p in legal_positions(machine):
        neighbours = {TilePosition(p.x + dx, p.y + dy) for dx, dy in [(0, -1), (1, 0), (0, 1), (-1, 0)]}
        assert neighbours & set(machine.tiles.keys())


def test_legal_positions_do_not_change_the_machine():
    machine = Machine.new(player_id=1)

    legal_positions(machine)

    assert list(machine.tiles.keys()) == [SOURCE_POSITION]


# --- Placement ------------------------------------------------------------------


@pytest.mark.parametrize("rotation", [0, 1, 2, 3])
def test_placement_accepts_the_four_rotations(rotation):
    placement = Placement(
        pending_tile=PendingTile(tile=TILES[0], player_id=1),
        tile_position=TilePosition(0, 1),
        rotation=rotation,
    )

    assert placement.rotation == rotation


@pytest.mark.parametrize("rotation", [-1, 4, 90])
def test_placement_refuses_any_other_rotation(rotation):
    with pytest.raises(ValueError):
        Placement(
            pending_tile=PendingTile(tile=TILES[0], player_id=1),
            tile_position=TilePosition(0, 1),
            rotation=rotation,
        )


# --- apply_placement ------------------------------------------------------------


def test_placement_puts_the_tile_in_its_owners_machine_with_its_rotation():
    state = with_pending(GameState.initiate_game(seed=42), player=2)
    pending = state.pending_tiles[0]
    position = TilePosition(0, 1)

    after = apply_placement(state, Placement(pending_tile=pending, tile_position=position, rotation=RotationDegrees.deg_90))

    assert after.machines[1].tiles[position] == PlacedTile(tile=pending.tile, rotation=RotationDegrees.deg_90)
    assert after.machines[0] == state.machines[0]


def test_placed_tile_is_no_longer_pending():
    state = with_pending(GameState.initiate_game(seed=42), player=1)
    pending = state.pending_tiles[0]

    after = apply_placement(state, Placement(pending_tile=pending, tile_position=TilePosition(0, 1), rotation=0))

    assert after.pending_tiles == ()


def test_placing_one_tile_leaves_the_other_pending_tiles():
    state = with_pending(GameState.initiate_game(seed=42), player=1, count=2)
    first, second = state.pending_tiles

    after = apply_placement(state, Placement(pending_tile=first, tile_position=TilePosition(0, 1), rotation=0))

    assert after.pending_tiles == (second,)


def test_placement_keeps_every_tile_exactly_once():
    state = with_pending(GameState.initiate_game(seed=42), player=1)

    after = apply_placement(
        state, Placement(pending_tile=state.pending_tiles[0], tile_position=TilePosition(0, 1), rotation=0)
    )

    assert sorted(all_tile_ids(after)) == list(range(65))


def test_placement_leaves_the_old_state_unchanged():
    state = with_pending(GameState.initiate_game(seed=42), player=1)
    before = (state.machines, state.pending_tiles)

    apply_placement(state, Placement(pending_tile=state.pending_tiles[0], tile_position=TilePosition(0, 1), rotation=0))

    assert (state.machines, state.pending_tiles) == before


def test_placement_refuses_a_tile_that_is_not_pending():
    state = GameState.initiate_game(seed=42)
    not_pending = PendingTile(tile=state.draw_stack[0], player_id=1)

    with pytest.raises(ValueError):
        apply_placement(state, Placement(pending_tile=not_pending, tile_position=TilePosition(0, 1), rotation=0))


@pytest.mark.parametrize("position", [SOURCE_POSITION, TilePosition(5, 5), TilePosition(1, 1)])
def test_placement_refuses_a_position_that_is_not_legal(position):
    state = with_pending(GameState.initiate_game(seed=42), player=1)

    with pytest.raises(ValueError):
        apply_placement(state, Placement(pending_tile=state.pending_tiles[0], tile_position=position, rotation=0))
