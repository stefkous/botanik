from typing import Any

from botanik.board import Board, Column
from botanik.config import DestinationTypes, PlayerID, ColumnIDs
from botanik.game_state import GameState
from dataclasses import dataclass

from botanik.machine import Machine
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

    player_id = state.player_turn
    column = next(col for col in state.board.columns if col.id == action.column_id)

    allowed_actions = legal_actions(state=state)
    if action not in allowed_actions:
        raise ValueError("This is not a legal action for this point of the game")
    new_arrival_area = tuple(tile for tile in state.arrival_area if tile != action.tile)
    if action.kind ==DestinationTypes.player_side:
        new_column = column.update_player_tile(player_id, action.tile)
    elif action.kind == DestinationTypes.central_pile:
        # check the player's tiles
        player_tiles = column.players_tiles
        for existing_tile in enumerate(player_tiles):
            if existing_tile.type == action.tile.type or existing_tile.color == action.tile.color:
                continue
            else:
                new_pending_tile = PendingTile(existing_tile, id )

        new_column = column.update_central_tile(action.tile)
    
    new_board = Board(columns=tuple(new_column if col.id == new_column.id else col for col in state.board.columns))
    return GameState(
        draw_stack=state.draw_stack,
        board=new_board,
        machines=state.machines,
        round_starter=state.round_starter,
        round=state.round,
        seed=state.seed,
        arrival_area=new_arrival_area,
        pending_tiles=state.pending_tiles,
        removed_tiles=state.removed_tiles)

#    todo: what happens id  a tile gets released 


    




# # Legal Actoins are:

# player side
# 1. the space must be free (not occupied by another tile) 
# 2. the tile must have a link to the central tile of the column (same color and/or same type)
# 3. if it is not placeable in any places on your side (no link or no free space) you can only place it in central tile



# central tile
# 1. any central tile, no restrictions
# 2. check if the tile will still have a link to the newly placed tile. ANy tile with no link, is immediately released 

