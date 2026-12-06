"""Tests for the machine-building rules 2 and 3, and for removing tiles that can't be placed.

Positions: x grows to the right, y grows downwards. The Source is at (0, 0) with one pipe, at the bottom.
Pipes per type (no rotation): straight = top+bottom, corner = right+bottom, tee = right+bottom+left,
cross = all four, plant/vegetable = bottom only. Each rotation turns the pipes a quarter clockwise.
"""

import random
from dataclasses import replace

import pytest

from botanik.config import Colours, RotationDegrees, TileTypes
from botanik.game_state import GameState, PendingTile
from botanik.machine import SOURCE_POSITION, Machine, PlacedTile, TilePosition
from botanik.rules import (
    Removal,
    apply_move,
    apply_removal,
    legal_moves,
    legal_placements,
    legal_removals,
    network_is_open,
    tile_fits,
)
from botanik.tile import AllTiles, SourceTile

TILES = AllTiles.create_tiles().tiles
R0, R90, R180, R270 = RotationDegrees.deg_0, RotationDegrees.deg_90, RotationDegrees.deg_180, RotationDegrees.deg_270


def tile(colour, tile_type, flowers=0):
    return next(t for t in TILES if t.color == colour and t.type == tile_type and t.flowers == flowers)


STRAIGHT = tile(Colours.green, TileTypes.straight)
CORNER = tile(Colours.green, TileTypes.corner)
CROSS = tile(Colours.red, TileTypes.cross)
PLANT = tile(Colours.blue, TileTypes.plant, flowers=3)


def machine(*placed, player=1):
    """A machine with the Source plus (x, y, tile, rotation) entries, built by hand."""
    tiles = {SOURCE_POSITION: SourceTile(belongs_to_player=player)}
    for x, y, t, rotation in placed:
        tiles[TilePosition(x, y)] = PlacedTile(tile=t, rotation=rotation)
    return Machine(tiles=tiles)


def all_tile_ids(state: GameState) -> list[int]:
    ids = [t.id for t in state.draw_stack]
    ids += [t.id for t in state.arrival_area]
    ids += [p.tile.id for p in state.pending_tiles]
    ids += [t.id for t in state.removed_tiles]
    for column in state.board.columns:
        ids += [t.id for t in column.central_tiles]
        ids += [t.id for t in column.players_tiles if t is not None]
    for m in state.machines:
        ids += [p.tile.id for p in m.tiles.values() if not isinstance(p, SourceTile)]
    return ids


# --- Rule 2: tile_fits ----------------------------------------------------------------


def test_a_pipe_that_meets_the_source_pipe_fits():
    assert tile_fits(machine(), TilePosition(0, 1), PlacedTile(tile=STRAIGHT, rotation=R0))  # top meets Source


def test_a_solid_side_against_the_source_pipe_does_not_fit():
    assert not tile_fits(machine(), TilePosition(0, 1), PlacedTile(tile=CORNER, rotation=R0))  # no top pipe


def test_solid_against_solid_fits():
    # Right of the Source: the Source has no pipe there, the vertical straight has none on its left.
    assert tile_fits(machine(), TilePosition(1, 0), PlacedTile(tile=STRAIGHT, rotation=R0))


def test_a_pipe_into_a_solid_side_does_not_fit():
    # A horizontal straight right of the Source would push its left pipe into the Source's solid side.
    assert not tile_fits(machine(), TilePosition(1, 0), PlacedTile(tile=STRAIGHT, rotation=R90))


def test_a_pipe_pointing_at_an_empty_space_is_fine():
    # The cross points up into the Source's pipe (good) and its other three pipes point at empty spaces.
    assert tile_fits(machine(), TilePosition(0, 1), PlacedTile(tile=CROSS, rotation=R0))


def test_filling_a_gap_must_match_every_neighbour():
    # Cross at (0, 1) has pipes on all sides. The gap at (1, 1) touches the cross on its left
    # and a vertical straight at (1, 2) below it (whose top pipe points up into the gap).
    m = machine((0, 1, CROSS, R0), (1, 2, STRAIGHT, R0))
    gap = TilePosition(1, 1)

    # Needs a left pipe (the cross) and a bottom pipe (the straight) and a solid top (empty is fine).
    assert tile_fits(m, gap, PlacedTile(tile=CORNER, rotation=R90))       # bottom+left: matches both
    assert not tile_fits(m, gap, PlacedTile(tile=STRAIGHT, rotation=R90))  # no bottom pipe for the straight
    assert not tile_fits(m, gap, PlacedTile(tile=STRAIGHT, rotation=R0))   # no left pipe for the cross


# --- Rule 3: network_is_open ----------------------------------------------------------


def test_a_new_machine_is_open():
    assert network_is_open(machine())


def test_a_plant_on_the_source_closes_the_network():
    assert not network_is_open(machine((0, 1, PLANT, R180)))  # its only pipe points up into the Source


def test_a_pipe_leading_away_keeps_the_network_open():
    assert network_is_open(machine((0, 1, STRAIGHT, R0)))  # bottom pipe points at an empty space


def test_disconnected_open_pipes_do_not_count():
    # The Source is closed off by the plant; the corner beside it has open pipes but isn't connected.
    assert not network_is_open(machine((0, 1, PLANT, R180), (1, 0, CORNER, R0)))


# --- legal_placements uses both rules -------------------------------------------------


def pending_state(m: Machine, t, player=1) -> GameState:
    """A new game where player `player` has machine `m` and tile `t` is pending for them."""
    state = GameState.initiate_game(seed=42)
    machines = (m, state.machines[1]) if player == 1 else (state.machines[0], m)
    return replace(state, machines=machines, pending_tiles=(PendingTile(tile=t, player_id=player),))


def test_every_legal_placement_fits_and_keeps_the_network_open():
    state = pending_state(machine((0, 1, CROSS, R0)), STRAIGHT)

    placements = legal_placements(state)

    assert placements
    m = state.machines[0]
    for p in placements:
        placed = PlacedTile(tile=p.pending_tile.tile, rotation=p.rotation)
        assert tile_fits(m, p.tile_position, placed)
        assert network_is_open(m.with_tile(position=p.tile_position, tile=placed.tile, rotation=placed.rotation))


def test_a_plant_is_never_placed_so_it_closes_the_network():
    state = pending_state(machine(), PLANT)

    placements = legal_placements(state)

    assert placements  # it can still go beside the Source
    assert all(p.tile_position != TilePosition(0, 1) for p in placements)


# --- Removal --------------------------------------------------------------------------


def test_no_removal_while_the_tile_can_be_placed():
    state = pending_state(machine(), STRAIGHT)

    assert legal_removals(state) == []


def test_apply_removal_refuses_a_tile_that_can_be_placed():
    state = pending_state(machine(), STRAIGHT)

    with pytest.raises(ValueError):
        apply_removal(state, Removal(pending_tile=state.pending_tiles[0]))


def test_a_tile_with_nowhere_to_go_can_only_be_removed():
    # The network is already closed (plant on the Source), so no placement can keep it open.
    state = pending_state(machine((0, 1, PLANT, R180)), STRAIGHT)

    moves = legal_moves(state)

    assert moves == [Removal(pending_tile=state.pending_tiles[0])]


def test_removal_moves_the_tile_out_of_the_game():
    state = pending_state(machine((0, 1, PLANT, R180)), STRAIGHT)

    after = apply_move(state, Removal(pending_tile=state.pending_tiles[0]))

    assert after.pending_tiles == ()
    assert after.removed_tiles == (STRAIGHT,)


def test_meca_botanists_are_never_removed():
    meca = tile(Colours.red, TileTypes.meca_botanist)
    state = pending_state(machine((0, 1, PLANT, R180)), meca)

    assert legal_removals(state) == []


# --- Whole games ---------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(20))
def test_random_games_finish_with_every_tile_accounted_for(seed):
    state = GameState.initiate_game(seed=seed)
    rng = random.Random(seed)
    while True:
        moves = legal_moves(state)
        if not moves:
            assert state.pending_tiles == ()
            if state.draw_stack:
                state = state.start_new_round()
                continue
            break
        state = apply_move(state, rng.choice(moves))
        for m in state.machines:
            assert network_is_open(m)

    assert sorted(all_tile_ids(state)) == list(range(65))
