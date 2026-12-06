import random
from collections.abc import Callable
from dataclasses import dataclass, field

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.rules import apply_move
from sim.agents import Agent, Move, RandomAgent
from sim.board_view import PLAYERS, score_difference
from sim.greedy import GreedyAgent
from sim.preferences import pick_best
from sim.runner import play_out

SEED_RANGE = 2**32

type RolloutAgent = Callable[[int, PlayerID], Agent]


@dataclass
class MonteCarloAgent:
    """The Monte Carlo player imagines how each move could play out.

    For every legal move, it finishes the game `rollouts` times with two random
    players, and keeps the move with the best average final score difference
    (my score minus my opponent's). Ties are broken at random.

    The smarter version changes three things: the imagined players follow
    `rollout_agent`'s habits instead of playing at random; only the `top_moves`
    best moves by the greedy player's count are tried; and each imagined game stops
    `extra_rounds` rounds after the current one, scoring the machines as they stand.
    """

    seed: int
    player_id: PlayerID
    rollouts: int = 10
    rollout_agent: RolloutAgent = RandomAgent
    top_moves: int | None = None
    extra_rounds: int | None = None
    rng: random.Random = field(init=False)
    ranker: GreedyAgent = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")
        self.ranker = GreedyAgent(seed=self.seed, player_id=self.player_id)

    def rollout(self, state: GameState) -> int:
        """Play one imagined game on from `state` with two seeded rollout players."""
        rollout_seed = self.rng.randrange(SEED_RANGE)
        agents = {player: self.rollout_agent(rollout_seed, player) for player in PLAYERS}
        last_round = None if self.extra_rounds is None else state.round + self.extra_rounds
        return score_difference(play_out(state, agents, last_round), self.player_id)

    def value(self, state: GameState, move: Move) -> int:
        """Total score difference over all rollouts after `move` (same count for each move)."""
        after = apply_move(state, move)
        return sum(self.rollout(after) for _ in range(self.rollouts))

    def shortlist(self, state: GameState, moves: list[Move]) -> list[Move]:
        """The `top_moves` best moves by greedy's count, ties at the cut broken at random."""
        if self.top_moves is None or len(moves) <= self.top_moves:
            return moves
        scored = [(self.ranker.value(state, move), move) for move in moves]
        self.rng.shuffle(scored)
        scored.sort(key=greedy_value, reverse=True)
        return [move for _, move in scored[: self.top_moves]]

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """The move with the best average score difference over the rollouts."""
        if len(moves) == 1:
            return moves[0]
        moves = self.shortlist(state, moves)
        values = [self.value(state, move) for move in moves]
        return pick_best(moves, values, self.rng)


def greedy_value(scored: tuple[int, Move]) -> int:
    """Sort key: the greedy value of a (value, move) pair."""
    return scored[0]
