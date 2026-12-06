import pytest

from botanik.game_state import GameState
from botanik.machine import PlacedTile
from sim.agents import random_agents
from sim.runner import play_game, play_out


def all_tile_ids(state: GameState) -> list[int]:
    board = [
        tile
        for column in state.board.columns
        for tile in (*column.central_tiles, *column.players_tiles)
        if tile is not None
    ]
    machines = [
        placed.tile
        for machine in state.machines
        for placed in machine.tiles.values()
        if isinstance(placed, PlacedTile)
    ]
    pending = [pending_tile.tile for pending_tile in state.pending_tiles]
    tiles = [
        *state.draw_stack,
        *state.arrival_area,
        *pending,
        *board,
        *machines,
        *state.removed_tiles,
    ]
    return [tile.id for tile in tiles]


def test_same_seed_gives_same_result():
    assert play_game(7, random_agents(7)) == play_game(7, random_agents(7))


@pytest.mark.parametrize("seed", [0, 42])  # 42 releases tiles to both players at once
def test_every_tile_is_in_exactly_one_place_at_the_end(seed):
    end = play_out(GameState.initiate_game(seed=seed), random_agents(seed))

    assert sorted(all_tile_ids(end)) == list(range(65))
