import math
import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol

from botanik.config import PlayerID
from botanik.game_state import GameState
from sim.agents import Agent, Move, RandomAgent
from sim.board_view import opponent
from sim.gardener.agent import GardenerAgent
from sim.greedy import GreedyAgent
from sim.roster import make_agent
from sim.rule_based import RuleBasedAgent

OPENING = "gardener"
IDENTIFY_ROUNDS = 5
SMOOTHING = 0.1
NO_ROLLOUTS = 0


class Suspect(Protocol):
    """A model of one opponent type: the moves it would pick between."""

    def candidates(self, state: GameState, moves: list[Move]) -> list[Move]: ...


SUSPECTS: dict[str, Callable[[int, PlayerID], Suspect]] = {
    "random": RandomAgent,
    "rule-based": RuleBasedAgent,
    "greedy": GreedyAgent,
    "gardener": GardenerAgent,
}


def move_likelihood(candidates: list[Move], moves: list[Move], move: Move) -> float:
    """How probable `move` was for a type that picks at random among `candidates`.

    Mixed with 10% of "any move at all", so one surprise never rules a type out.
    """
    fits = 1 / len(candidates) if move in candidates else 0.0
    return (1 - SMOOTHING) * fits + SMOOTHING / len(moves)


@dataclass
class DetectiveAgent:
    """The detective works out who it is playing, then plays the counter-strategy.

    For the first 5 rounds it plays like the gardener and watches every opponent move,
    asking "how likely was that move if they were random? rule-based? greedy? the
    gardener?". From round 6 it bets on the most likely type and plays whichever
    agent beat that type most often in the tournament (`responses`).

    With `true_type` set it is the oracle instead: it knows the opponent from the start
    and plays the best response from round 1.
    """

    seed: int
    player_id: PlayerID
    responses: Mapping[str, str]
    true_type: str | None = None
    guess: str | None = field(default=None, init=False)
    log_belief: dict[str, float] = field(init=False)
    suspects: dict[str, Suspect] = field(init=False)
    players: dict[str, Agent] = field(init=False)
    tie_rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        them = opponent(self.player_id)
        self.log_belief = dict.fromkeys(SUSPECTS, 0.0)
        self.suspects = {name: model(self.seed, them) for name, model in SUSPECTS.items()}
        self.players = {
            name: make_agent(name, self.seed, self.player_id, NO_ROLLOUTS)
            for name in {OPENING, *self.responses.values()}
        }
        self.tie_rng = random.Random(f"{self.seed}:{self.player_id}:detective")

    def observe(self, state: GameState, moves: list[Move], move: Move) -> None:
        """Update the belief over the opponent's type after one of their moves."""
        if self.true_type is not None or state.round > IDENTIFY_ROUNDS:
            return
        for name, suspect in self.suspects.items():
            likelihood = move_likelihood(suspect.candidates(state, moves), moves, move)
            self.log_belief[name] += math.log(likelihood)

    def most_likely(self) -> str:
        """The suspect with the highest belief, ties broken at random."""
        best = max(self.log_belief.values())
        tied = [name for name, value in self.log_belief.items() if value == best]
        return self.tie_rng.choice(tied)

    def player(self, state: GameState) -> Agent:
        """Who plays this move: the oracle's response, the opening, or the response to the guess."""
        if self.true_type is not None:
            return self.players[self.responses[self.true_type]]
        if state.round <= IDENTIFY_ROUNDS:
            return self.players[OPENING]
        if self.guess is None:
            self.guess = self.most_likely()
        return self.players[self.responses[self.guess]]

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """Play the move the current strategy would play."""
        return self.player(state).choose(state, moves)
