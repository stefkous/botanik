from collections import Counter
from dataclasses import dataclass, field
from functools import partial
from random import Random

from botanik.config import Colours, PlayerID
from botanik.game_state import GameState
from botanik.machine import Machine
from botanik.rules import Action, MecaSwap, Placement
from sim.board_view import (
    is_final_rounds,
    machine_tiles,
    opponent,
    released_by,
    side_tiles,
)
from sim.gardener.agent import GardenerAgent
from sim.gardener.arrival import choose_arrival, is_central
from sim.gardener.machine import choose_placement, connects
from sim.gardener.swap import choose_swap
from sim.machine_view import legal_machines
from sim.preferences import prefer

SPECIALIST_ROUNDS = 2
SPECIALIST_COLOURS = 2


@dataclass
class TidyGardenerAgent(GardenerAgent):
    """The tidy gardener plays like the gardener, with one change: a tile only goes
    into the machine cut off from the Source when it has no connected spot.
    Then the gardener's machine rules decide among the connected spots.
    """

    def placement(self, machine: Machine, placements: list[Placement]) -> list[Placement]:
        """Connected to the Source first, then rules B1 to B4."""
        return choose_placement(machine, prefer(placements, partial(connects, machine)))


@dataclass
class SpecialistAgent(GardenerAgent):
    """The specialist plays like the gardener, but commits early: at the end of round 2
    it picks its 2 most common colours (side and machine) and sticks to them for the
    rest of the game, instead of following whichever colours it has most of.
    """

    targets: set[Colours] | None = field(default=None, init=False)

    def fixed_colours(self, state: GameState) -> set[Colours] | None:
        """The fixed targets, chosen once at the first decision after round 2."""
        if self.targets is None and state.round > SPECIALIST_ROUNDS:
            self.targets = top_colours_at_random(state, self.player_id, self.rng)
        return self.targets

    def arrival(self, state: GameState, actions: list[Action]) -> list[Action]:
        """Rules A1 to A6, with my fixed colours once chosen."""
        return choose_arrival(state, self.player_id, actions, self.fixed_colours(state))

    def swap(self, state: GameState, swaps: list[MecaSwap]) -> list[MecaSwap]:
        """Rules C1 to C3, with my fixed colours once chosen."""
        machine = state.machines[self.player_id - 1]
        return choose_swap(state, machine, swaps, self.fixed_colours(state))


def top_colours_at_random(state: GameState, player: PlayerID, rng: Random) -> set[Colours]:
    """The 2 most common colours over `player`'s side and machine, ties broken at random."""
    counts = Counter(
        tile.color for tile in machine_tiles(state, player) + side_tiles(state, player)
    )
    colours = list(Colours)
    rng.shuffle(colours)
    colours.sort(key=counts.__getitem__, reverse=True)
    return set(colours[:SPECIALIST_COLOURS])


def strands_their_tile(state: GameState, me: PlayerID, action: Action) -> bool:
    """A central play that releases an opponent's tile with no legal spot in their machine."""
    if not is_central(action):
        return False
    theirs = opponent(me)
    released = released_by(state, action.column_id, action.tile)
    if theirs not in released:
        return False
    return not legal_machines(state.machines[theirs - 1], released[theirs])


@dataclass
class SpoilerAgent(GardenerAgent):
    """The spoiler plays like the gardener, except in the last 3 rounds: if a central play
    would release an opponent's tile that has nowhere to go in their machine, it makes
    that play, so the tile is removed from the game.
    """

    def arrival(self, state: GameState, actions: list[Action]) -> list[Action]:
        """In rounds 18 to 20, stranding plays first; then rules A1 to A6."""
        if is_final_rounds(state):
            actions = prefer(actions, partial(strands_their_tile, state, self.player_id))
        return choose_arrival(state, self.player_id, actions)
