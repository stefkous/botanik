from botanik.config import NEIGHBOUR_OFFSETS, Colours, RotationDegrees, TileTypes
from botanik.machine import Machine, PlacedTile, TilePosition
from botanik.rules import (
    connected_positions,
    legal_positions,
    network_is_open,
    tile_fits,
)
from botanik.tile import Tile


def neighbours(position: TilePosition) -> list[TilePosition]:
    """The four positions next to `position`."""
    return [
        TilePosition(position.x + dx, position.y + dy)
        for dx, dy in NEIGHBOUR_OFFSETS.values()
    ]


def colour_at(machine: Machine, position: TilePosition) -> Colours | None:
    """The colour of the tile at `position`, or None for an empty spot or the Source."""
    placed = machine.tiles.get(position)
    return placed.tile.color if isinstance(placed, PlacedTile) else None


def same_colour_neighbours(
    machine: Machine, position: TilePosition, colour: Colours
) -> int:
    """How many tiles next to `position` have `colour`."""
    return sum(colour_at(machine, spot) == colour for spot in neighbours(position))


def reconnects(before: Machine, after: Machine) -> bool:
    """True if one new tile brought cut-off tiles back to the Source: it filled a gap."""
    return len(connected_positions(after)) > len(connected_positions(before)) + 1


def flower_pipe_meets_colour(machine: Machine, position: TilePosition) -> bool:
    """For a plant or vegetable: its single pipe leads to a tile of its own colour."""
    placed = machine.tiles[position]
    if not isinstance(placed, PlacedTile):
        return False
    (side,) = placed.rotated_open_sides
    dx, dy = NEIGHBOUR_OFFSETS[side]
    return (
        colour_at(machine, TilePosition(position.x + dx, position.y + dy))
        == placed.tile.color
    )


def has_flower_pipe(tile: Tile) -> bool:
    """Plants and vegetables only score their flowers through their pipe."""
    return tile.type in (TileTypes.plant, TileTypes.vegetable)


def open_pipe_ends(machine: Machine) -> int:
    """Pipes of the Source's network that point at an empty spot: room to grow."""
    ends = 0
    for position in connected_positions(machine):
        placed = machine.tiles[position]
        pipes = (
            placed.rotated_open_sides
            if isinstance(placed, PlacedTile)
            else frozenset({placed.open_side})
        )
        for side in pipes:
            dx, dy = NEIGHBOUR_OFFSETS[side]
            ends += TilePosition(position.x + dx, position.y + dy) not in machine.tiles
    return ends


def legal_machines(machine: Machine, tile: Tile) -> list[Machine]:
    """Every machine that placing `tile` legally could give."""
    machines = []
    for position in legal_positions(machine):
        for rotation in RotationDegrees:
            if not tile_fits(
                machine, position, PlacedTile(tile=tile, rotation=rotation)
            ):
                continue
            after = machine.with_tile(position=position, tile=tile, rotation=rotation)
            if network_is_open(after):
                machines.append(after)
    return machines


def can_fill_gap(machine: Machine, tile: Tile) -> bool:
    """True if `tile` has a legal spot that reconnects cut-off tiles."""
    return any(reconnects(machine, after) for after in legal_machines(machine, tile))


def colour_group_sizes(machine: Machine) -> dict[Colours, int]:
    """The size of the biggest group of touching same-colour tiles, per colour."""
    sizes: dict[Colours, int] = {}
    seen: set[TilePosition] = set()
    for start in machine.tiles:
        colour = colour_at(machine, start)
        if colour is None or start in seen:
            continue
        group = {start}
        to_visit = [start]
        while to_visit:
            for spot in neighbours(to_visit.pop()):
                if spot not in group and colour_at(machine, spot) == colour:
                    group.add(spot)
                    to_visit.append(spot)
        seen |= group
        sizes[colour] = max(sizes.get(colour, 0), len(group))
    return sizes
