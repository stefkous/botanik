import random
from dataclasses import dataclass, field
from functools import partial

from botanik.config import DestinationTypes, PlayerID
from botanik.game_state import GameState
from botanik.rules import Action, Placement, connected_positions
from sim.agents import Move
from sim.board_view import released_by
from sim.preferences import prefer


def on_my_side(move: Move) -> bool:
    """An arrival-area play onto my own side of a column."""
    return isinstance(move, Action) and move.kind == DestinationTypes.player_side


def keeps_my_tile(state: GameState, player: PlayerID, move: Move) -> bool:
    """A central play that leaves my side tile in that column where it is."""
    return (
        isinstance(move, Action)
        and move.kind == DestinationTypes.central_pile
        and player not in released_by(state, move.column_id, move.tile)
    )


def connects_to_source(state: GameState, move: Move) -> bool:
    """A placement whose tile ends up pipe-connected to my Source."""
    if not isinstance(move, Placement):
        return False
    machine = state.machines[move.pending_tile.player_id - 1]
    after = machine.with_tile(move.tile_position, move.pending_tile.tile, move.rotation)
    return move.tile_position in connected_positions(after)


@dataclass
class RuleBasedAgent:
    """The rule-based player follows three simple habits:

    1. Play on my own side of the board whenever I can.
    2. If I have to play on a central pile, pick one that doesn't push my own tile off my side.
    3. Put tiles into my machine where they connect to the Source.

    Anything else (which pile to swap a Meca-Botanist with, ties) is chosen at random.
    """

    seed: int
    player_id: PlayerID
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")

    def candidates(self, state: GameState, moves: list[Move]) -> list[Move]:
        """The moves left after the three habits, in order."""
        candidates = prefer(moves, on_my_side)
        candidates = prefer(candidates, partial(keeps_my_tile, state, self.player_id))
        return prefer(candidates, partial(connects_to_source, state))

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """Narrow `moves` by the three habits, then pick one at random."""
        return self.rng.choice(self.candidates(state, moves))
