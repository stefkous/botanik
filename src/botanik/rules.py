from typing import Any

from botanik.board import Board, Column
from botanik.config import DestinationTypes, PlayerID, ColumnIDs, RotationDegrees, TileTypes
from botanik.game_state import GameState
from dataclasses import dataclass, replace

from botanik.machine import Machine, TilePosition
from botanik.tile import Tile
from botanik.game_state import PendingTile

@dataclass(frozen=True)
class Action:
    tile: Tile
    kind: DestinationTypes
    column_id: ColumnIDs

    @classmethod
    def player_side_move(cls, tile: Tile, column_id: ColumnIDs) -> "Action":
        return cls(tile=tile, kind=DestinationTypes.player_side, column_id=column_id)

    @classmethod
    def central_pile_move(cls, tile: Tile, column_id: ColumnIDs) -> "Action":
        return cls(tile=tile, kind=DestinationTypes.central_pile, column_id=column_id)

@dataclass(frozen=True)
class Placement:
    pending_tile:PendingTile
    tile_position: TilePosition
    rotation:int

    def __post_init__(self):
        if self.rotation not in RotationDegrees:
            raise ValueError("")
            

def is_over(game_state: GameState) -> bool:
    """Check if the game is over based on the current game state."""
    # The game is over if there are no tiles left in the draw stack and the arrival area is empty
    return len(game_state.draw_stack) == 0 and len(game_state.arrival_area) == 0

def legal_actions(state: GameState) -> list[Action]:
    """Return the legal actions 
    for the given game state."""
    actions = []

    # move a tile to central pile
    # get the central piles 
    for column in state.board.columns:
        for tile in state.arrival_area:
            actions.append(Action.central_pile_move(tile=tile, column_id=column.id))

    # move a tile to player_side
    # get the current player id 
    player_id = state.player_turn

    for column in state.board.columns:
        # get player tile
        player_tile = column.get_player_tile(player_id)
        if player_tile is None:
            central_tile = column.top_central_tile
            # check if there is a tile in the arrival area that can be placed here
            for tile in state.arrival_area:
                # check if the tile has a link to the central tile of the column (same color and/or same type)
                if central_tile is not None:
                    if tile.color == central_tile.color or tile.type == central_tile.type:
                        actions.append(Action.player_side_move(tile=tile, column_id=column.id))

    return actions

def apply(state: GameState, action: Action) -> GameState:
    """Apply the given action to the game state and return the new game state."""

    # get the constants for this action
    new_state = state
    whose_turn = state.player_turn
    column = next(col for col in state.board.columns if col.id == action.column_id)

    # check the actions
    allowed_actions = legal_actions(state=state)
    if action not in allowed_actions:
        raise ValueError("This is not a legal action for this point of the game")

    # recretae the arrival area, after removing the new tile
    new_arrival_area = tuple(tile for tile in state.arrival_area if tile != action.tile)

    # check the action
    if action.kind ==DestinationTypes.player_side:
        new_column = column.update_player_tile(whose_turn, action.tile)
    
    elif action.kind == DestinationTypes.central_pile:
        # check the player's tiles to check if somethign gets released
        new_column = column.update_central_tile(action.tile)
        for player, existing_tile in enumerate(new_column.players_tiles):
            if existing_tile is None:
                continue
            if existing_tile.type != action.tile.type and existing_tile.color != action.tile.color:
                # something gets released
                new_state = new_state.update_pending_tiles(released_tile=existing_tile, player_id=(player+1))
                new_column = new_column.update_player_tile(player_id=(player+1), new_player_tile=None)

    new_board = Board(columns=tuple(new_column if col.id == new_column.id else col for col in state.board.columns))
    return replace(new_state, 
                   board=new_board,
                   arrival_area = new_arrival_area)

