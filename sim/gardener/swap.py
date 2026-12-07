from functools import partial

from botanik.config import Colours
from botanik.game_state import GameState
from botanik.machine import Machine
from botanik.rules import MecaSwap
from botanik.tile import Tile
from sim.board_view import column
from sim.machine_view import can_fill_gap, colour_group_sizes
from sim.preferences import best_by, prefer


def taken_tile(state: GameState, swap: MecaSwap) -> Tile:
    """The pile top this swap would take."""
    top = column(state, swap.column_id).top_central_tile
    if top is None:
        raise ValueError(f"column {swap.column_id} has no central tile to swap")
    return top


def taken_flowers(state: GameState, swap: MecaSwap) -> int:
    """C1: the flowers on the tile this swap would take."""
    return taken_tile(state, swap).flowers


def fills_gap(state: GameState, machine: Machine, swap: MecaSwap) -> bool:
    """C2: the taken tile could fill a gap in my machine."""
    return can_fill_gap(machine, taken_tile(state, swap))


def grows_group(state: GameState, colours: set[Colours], swap: MecaSwap) -> bool:
    """C3: the taken tile is the colour of my biggest colour group."""
    return taken_tile(state, swap).color in colours


def choose_swap(
    state: GameState,
    machine: Machine,
    swaps: list[MecaSwap],
    fixed_colours: set[Colours] | None = None,
) -> list[MecaSwap]:
    """Narrow the Meca swaps by rules C1 to C3, in order. Ties are left to the caller.

    `fixed_colours`, if given, replaces my biggest group's colour (the specialist's targets).
    """
    if fixed_colours is None:
        sizes = colour_group_sizes(machine)
        biggest = {colour for colour, size in sizes.items() if size == max(sizes.values())}
    else:
        biggest = fixed_colours

    candidates = best_by(swaps, partial(taken_flowers, state))
    candidates = prefer(candidates, partial(fills_gap, state, machine))
    return prefer(candidates, partial(grows_group, state, biggest))
