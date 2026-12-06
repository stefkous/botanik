from functools import partial

from botanik.machine import Machine
from botanik.rules import Placement, connected_positions
from sim.machine_view import (
    flower_pipe_meets_colour,
    has_flower_pipe,
    open_pipe_ends,
    reconnects,
    same_colour_neighbours,
)
from sim.preferences import best_by, prefer

EARLY_MACHINE_TILES = 5


def after(machine: Machine, placement: Placement) -> Machine:
    """My machine once `placement` is made."""
    return machine.with_tile(
        placement.tile_position, placement.pending_tile.tile, placement.rotation
    )


def colour_neighbours(machine: Machine, placement: Placement) -> int:
    """B3: how many neighbours share the placed tile's colour."""
    colour = placement.pending_tile.tile.color
    return same_colour_neighbours(machine, placement.tile_position, colour)


def fills_gap_in_colour(machine: Machine, placement: Placement) -> bool:
    """B1: the tile fills a gap (reconnects cut-off tiles) next to a tile of its colour."""
    return (
        reconnects(machine, after(machine, placement))
        and colour_neighbours(machine, placement) > 0
    )


def flowers_reach_colour(machine: Machine, placement: Placement) -> bool:
    """B2: a plant or vegetable whose pipe meets a tile of its own colour."""
    return flower_pipe_meets_colour(after(machine, placement), placement.tile_position)


def connects(machine: Machine, placement: Placement) -> bool:
    """Tie-break: the tile ends up pipe-connected to the Source."""
    return placement.tile_position in connected_positions(after(machine, placement))


def pipe_ends_after(machine: Machine, placement: Placement) -> int:
    """B4: open pipe ends of my network once the tile is placed."""
    return open_pipe_ends(after(machine, placement))


def choose_placement(machine: Machine, placements: list[Placement]) -> list[Placement]:
    """Narrow one tile's placements by rules B1 to B4, in order. Ties are left to the caller."""
    candidates = prefer(placements, partial(fills_gap_in_colour, machine))
    if has_flower_pipe(placements[0].pending_tile.tile):
        candidates = prefer(candidates, partial(flowers_reach_colour, machine))
    candidates = best_by(candidates, partial(colour_neighbours, machine))
    candidates = prefer(candidates, partial(connects, machine))
    if len(machine.tiles) - 1 < EARLY_MACHINE_TILES:
        candidates = best_by(candidates, partial(pipe_ends_after, machine))
    return candidates
