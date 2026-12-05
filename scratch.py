from botanik.game_state import GameState
from botanik.rules import Action, apply
from botanik.tile import Tile, AllTiles, SourceTile
from botanik.board import Column, Board
from botanik.config import Colours, DestinationTypes, TileTypes, Side

# tile_one = Tile(id=1, color=Colours.green, type=TileTypes.plant, flowers=3)
# a = Column(
#     id="A",
#     central_tiles=[tile_one],
#     players_tiles={1: tile_one, 2: None}
# )
# b = Column(
#     id="B",
#     central_tiles=[tile_one],
#     players_tiles={1: None, 2: tile_one}
# )
# c = Column(
#     id="C",
#     central_tiles=[tile_one],
#     players_tiles={1: tile_one, 2: tile_one}
# )
# d = Column(
#     id="D",
#     central_tiles=[tile_one],
#     players_tiles={1: None, 2: None}
# )
# e = Column(
#     id="E",
#     central_tiles=[tile_one],
#     players_tiles={1: tile_one, 2: None}
# )
# board = Board(columns=[a, b, c, d, e])

# new_column = Column.new(id="F")


# print("done")

# create one game:
# get all tiles, (the deck)
# all_tiles = AllTiles.create_tiles()
# print(all_tiles)
# # 
# # shuffle them, 
# shuffled_tiles = all_tiles.shuffled_draw_stack(seed=42)
# # draw 1 central tile for each column, 
# columns = []
# for i in range(5):
#     central_tile = shuffled_tiles.pop(0)
#     column = Column.new(id=chr(65+i), starting_tile=central_tile)
#     columns.append(column)
#     print(f"Column {column.id} created with central tile {central_tile}")

# board = Board(columns=columns)
# print(board)
# # and place them in the columns. 
# # 
# # Then draw the firt 3 tiles for the arrival area.
# arrival_area_tiles = [shuffled_tiles.pop(0) for _ in range(3)]

# print(len(shuffled_tiles))

game = GameState.initiate_game()

print("Game setup complete. Initial game state:")
print("Round:", game.round)
print("Player turn:", game.player_turn)

# player x draws three tiles 
new_state = game.start_new_round()
print("New round started. Updated game state:")

action = Action(tile=new_state.arrival_area[0], kind=DestinationTypes.central_pile, column_id="B")
apply(new_state, action)

# then the actions for the player


# check where these tiles can be placed:
# free_player_side_spaces = 

# player x gets a tile and places it in a column:
# logic: 


# Legal Actoins are:

# # posisble positions to place: 
# player_tile 
# central_tile

# player side
# 1. the space must be free (not occupied by another tile) 
# 2. the tile must have a link to the central tile of the column (same color and/or same type)
# 3. if it is not placeable in any places on your side (no link or no free space) you can only place it in central tile



# central tile
# 1. any central tile, no restrictions
# 2. check if the tile will still have a link to the newly placed tile. ANy tile with no link, is immediately released 

