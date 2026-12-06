import random
from dataclasses import dataclass, field

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.machine import Machine
from botanik.rules import Placement, apply_move, calculate_score, legal_moves
from sim.agents import Move
from sim.board_view import opponent, score_difference
from sim.preferences import pick_best
from sim.runner import deciding_player, stuck


def placed_machines(state: GameState, placement: Placement) -> tuple[Machine, ...]:
    """Both machines after `placement`, without the engine's full legality re-check."""
    owner = placement.pending_tile.player_id
    machine = state.machines[owner - 1]
    after = machine.with_tile(
        placement.tile_position, placement.pending_tile.tile, placement.rotation
    )
    return tuple(
        after if index == owner - 1 else other for index, other in enumerate(state.machines)
    )


def placement_value(state: GameState, placement: Placement, player: PlayerID) -> int:
    """`player`'s score difference straight after `placement`."""
    machines = placed_machines(state, placement)
    return calculate_score(machines[player - 1]) - calculate_score(machines[opponent(player) - 1])


def settle(state: GameState, rng: random.Random) -> GameState:
    """Resolve every pending tile, each owner taking the move that scores best right away."""
    while state.pending_tiles:
        player, own_moves = deciding_player(state, legal_moves(state))
        if not own_moves:
            raise stuck(state, f"player {player} has a pending tile but no legal move for it")
        values = [
            placement_value(state, move, player)
            if isinstance(move, Placement)
            else score_difference(apply_move(state, move), player)
            for move in own_moves
        ]
        state = apply_move(state, pick_best(own_moves, values, rng))
    return state


@dataclass
class GreedyAgent:
    """The greedy player only looks one move ahead.

    It tries every legal move and keeps the one that leaves it furthest ahead
    (my score minus my opponent's) straight after it. If a move releases tiles,
    both players first place their released tiles the same greedy way, then it counts.
    Ties are broken at random.
    """

    seed: int
    player_id: PlayerID
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")

    def value(self, state: GameState, move: Move) -> int:
        """My score difference straight after `move`, released tiles placed."""
        if isinstance(move, Placement):
            return placement_value(state, move, self.player_id)
        return score_difference(settle(apply_move(state, move), self.rng), self.player_id)

    def candidates(self, state: GameState, moves: list[Move]) -> list[Move]:
        """The moves tied for the best score difference straight after them."""
        values = [self.value(state, move) for move in moves]
        return [move for move, value in zip(moves, values) if value == max(values)]

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """One of the moves with the best score difference, ties broken at random."""
        return self.rng.choice(self.candidates(state, moves))
