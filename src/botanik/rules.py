from botanik.game_state import GameState

def is_over(game_state: GameState) -> bool:
    """Check if the game is over based on the current game state."""
    # The game is over if there are no tiles left in the draw stack and the arrival area is empty
    return len(game_state.draw_stack) == 0 and len(game_state.arrival_area) == 0

def legal_actions(game_state: GameState):
    """Return the legal actions 
    for the given game state."""

    #  player side 
    




# Legal Actoins are:

# posisble positions to place: 
player_tile 
central_tile

player side
1. the space must be free (not occupied by another tile) 
2. the tile must have a link to the central tile of the column (same color and/or same type)
3. if it is not placeable in any places on your side (no link or no free space) you can only place it in central tile



central tile
1. any central tile, no restrictions
2. check if the tile will still have a link to the newly placed tile. ANy tile with no link, is immediately released 

