import random
from dataclasses import dataclass, field

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.machine import Machine
from botanik.rules import Action, MecaSwap, Placement
from botanik.tile import PendingTile
from sim.agents import Move
from sim.gardener.arrival import choose_arrival
from sim.gardener.machine import choose_placement
from sim.gardener.swap import choose_swap

type PendingMove = Placement | MecaSwap


def pending_of(move: PendingMove) -> PendingTile:
    """The pending tile a placement, swap or removal is about."""
    if isinstance(move, MecaSwap):
        return move.meca_tile
    return move.pending_tile


def oldest_pending_moves(state: GameState, moves: list[PendingMove]) -> list[PendingMove]:
    """The moves for the first of my pending tiles, in the order they were released."""
    tiles = {pending_of(move) for move in moves}
    oldest = next(pending for pending in state.pending_tiles if pending in tiles)
    return [move for move in moves if pending_of(move) == oldest]


@dataclass
class GardenerAgent:
    """The gardener plays the way Steph does.

    Playing a tile: never hand tiles only to the opponent. Flower tiles go on my side
    first, then the tile that best matches my colours. Keep a Meca-Botanist on my side.
    On a central pile, release my tiles and not theirs. In the last 3 rounds, empty my
    side into my machine. Ties: make the opponent's colours harder to get.

    Building the machine: fill gaps in a matching colour, point plant and vegetable
    pipes at their own colour, grow same-colour groups, then connect to the Source.
    Early on, keep the network open.

    Meca swap: take flowers, else a tile that fills a gap, else my biggest colour.
    """

    seed: int
    player_id: PlayerID
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")

    def arrival(self, state: GameState, actions: list[Action]) -> list[Action]:
        """Rules A1 to A6."""
        return choose_arrival(state, self.player_id, actions)

    def placement(self, machine: Machine, placements: list[Placement]) -> list[Placement]:
        """Rules B1 to B4."""
        return choose_placement(machine, placements)

    def swap(self, state: GameState, swaps: list[MecaSwap]) -> list[MecaSwap]:
        """Rules C1 to C3."""
        return choose_swap(state, state.machines[self.player_id - 1], swaps)

    def candidates(self, state: GameState, moves: list[Move]) -> list[Move]:
        """The moves left after the rule group that applies to this decision."""
        actions = [move for move in moves if isinstance(move, Action)]
        if actions:
            return self.arrival(state, actions)
        pending = [move for move in moves if not isinstance(move, Action)]
        own = oldest_pending_moves(state, pending)
        swaps = [move for move in own if isinstance(move, MecaSwap)]
        if swaps:
            return self.swap(state, swaps)
        placements = [move for move in own if isinstance(move, Placement)]
        if placements:
            return self.placement(state.machines[self.player_id - 1], placements)
        return own

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """Narrow `moves` by the gardener's rules, then pick one of what's left at random."""
        return self.rng.choice(self.candidates(state, moves))
