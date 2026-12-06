import random
import logging

from botanik.game_state import GameState
from botanik.rules import apply_move, connected_positions, legal_moves

state = GameState.initiate_game(seed=263)
rng = random.Random(263)

logger = logging.getLogger(__name__)

while True:
    moves = legal_moves(state)
    if not moves:
        if state.draw_stack:
            state = state.start_new_round()
            continue
        break
    state = apply_move(state, rng.choice(moves))

logger.info("Game over after", state.round, "rounds")

for machine in state.machines:
    logger.info("\nPlayer", machine.player_id)
    for position, placed in machine.tiles.items():
        logger.info(position, placed)

machine_1, machine_2 = state.machines

connected_positions(machine_1)
