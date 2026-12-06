import random
from dataclasses import dataclass, field

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.rules import apply_move
from sim.agents import Agent, Move, RandomAgent
from sim.board_view import PLAYERS, score_difference
from sim.preferences import pick_best
from sim.runner import play_out

SEED_RANGE = 2**32


@dataclass
class MonteCarloAgent:
    """The Monte Carlo player imagines how each move could play out.

    For every legal move, it finishes the game `rollouts` times with two random
    players, and keeps the move with the best average final score difference
    (my score minus my opponent's). Ties are broken at random.
    """

    seed: int
    player_id: PlayerID
    rollouts: int = 10
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")

    def rollout(self, state: GameState) -> int:
        """Finish one game from `state` with two seeded random players."""
        rollout_seed = self.rng.randrange(SEED_RANGE)
        agents: dict[PlayerID, Agent] = {
            player: RandomAgent(seed=rollout_seed, player_id=player)
            for player in PLAYERS
        }
        return score_difference(play_out(state, agents), self.player_id)

    def value(self, state: GameState, move: Move) -> int:
        """Total score difference over all rollouts after `move` (same count for each move)."""
        after = apply_move(state, move)
        return sum(self.rollout(after) for _ in range(self.rollouts))

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """The move with the best average score difference over the rollouts."""
        if len(moves) == 1:
            return moves[0]
        values = [self.value(state, move) for move in moves]
        return pick_best(moves, values, self.rng)
