from types import MappingProxyType

from botanik.tile import Tile, SourceTile
from botanik.config import PlayerID, RotationDegrees, Side
from dataclasses import dataclass
import typing
from typing import Mapping

@dataclass(frozen=True)
class PlacedTile:
    tile: Tile
    rotation:RotationDegrees

    @property
    def rotated_open_sides(self)->frozenset[Side]:
        current_open_sides = set()
        for side in self.tile.open_sides:
            open_side = (side + self.rotation) % 4
            current_open_sides.add(open_side)

        return frozenset(current_open_sides)


    
@dataclass(frozen=True)
class TilePosition:
    x: int
    y: int

SOURCE_POSITION = TilePosition(x=0, y=0)

@dataclass(frozen=True)
class Machine:
    tiles: Mapping[TilePosition, PlacedTile | SourceTile, ]

    def __post_init__(self):
        if not isinstance(self.tiles.get(SOURCE_POSITION), SourceTile):
            raise ValueError(f"Machine must have a SourceTile at position {SOURCE_POSITION}, got {self.tiles.get(SOURCE_POSITION)}")
        # initialise machine
        object.__setattr__(self, 'tiles', MappingProxyType(dict(self.tiles)))
        
    @classmethod
    def new(cls, player_id: PlayerID)-> "Machine":
        if player_id not in typing.get_args(PlayerID):
            raise ValueError(f"player_id must be one of {typing.get_args(PlayerID)}, got {player_id}")
        return cls(tiles = {SOURCE_POSITION: SourceTile(belongs_to_player=player_id)}
            )

    @property
    def source(self) -> SourceTile:
        return self.tiles[SOURCE_POSITION]

    @property
    def player_id(self) -> PlayerID:
        return self.source.belongs_to_player

    def with_tile(self, position: TilePosition, tile: Tile, rotation:RotationDegrees) -> "Machine":
        if position in self.tiles:
            raise ValueError(f"position {position} already occupied by {self.tiles[position]}")
        return Machine(tiles={**self.tiles, position: PlacedTile(tile=tile, rotation=rotation)})

    