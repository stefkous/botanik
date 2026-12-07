from dataclasses import dataclass, field

import pytest

from botanik.game_state import GameState
from botanik.machine import PlacedTile
from sim.agents import Move, RandomAgent, random_agents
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


@dataclass
class WatchingAgent(RandomAgent):
    """A random player that records its own moves and every opponent move it is shown."""

    own: list[Move] = field(default_factory=list, init=False)
    seen: list[tuple[list[Move], Move]] = field(default_factory=list, init=False)

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        move = super().choose(state, moves)
        self.own.append(move)
        return move

    def observe(self, state: GameState, moves: list[Move], move: Move) -> None:
        self.seen.append((moves, move))


def test_play_out_stops_when_last_round_is_finished():
    end = play_out(GameState.initiate_game(seed=0), random_agents(0), last_round=3)

    assert (end.round, end.arrival_area, end.pending_tiles) == (3, (), ())


def test_observer_is_shown_only_opponent_moves_with_their_options():
    watcher = WatchingAgent(seed=0, player_id=1)
    play_game(0, {1: watcher, 2: RandomAgent(seed=0, player_id=2)})

    assert watcher.seen
    assert all(move in moves and move not in watcher.own for moves, move in watcher.seen)
