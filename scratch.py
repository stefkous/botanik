import random

from botanik.game_state import GameState
from botanik.rules import apply_action, legal_actions
from botanik.tile import Tile, AllTiles, SourceTile
from botanik.board import Column, Board
from botanik.config import Colours, DestinationTypes, TileTypes, Side


game = GameState.initiate_game()
print("Game setup complete. Initial game state:")

rng = random.Random(0)
state = game
while not state.pending_tiles:
    if not state.arrival_area:
        state = state.start_new_round()
        print(f"\n--- Round {state.round} | starter: player {state.round_starter}")
    player = state.player_turn
    action = rng.choice(legal_actions(state))
    state = apply_action(state, action)
    print(f"player {player}: {action.tile.color} {action.tile.type} -> {action.kind} {action.column_id}")

    
print("A tile was released")
for p in state.pending_tiles:
    print(f"  pending for player {p.player_id}: {p.tile.color} {p.tile.type}")
print("tiles still in arrival area:", len(state.arrival_area))
