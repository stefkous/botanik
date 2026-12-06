import random
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.rules import Action, MecaSwap, Placement

type Move = Action | Placement | MecaSwap


class Agent(Protocol):
    """Anything that can pick a move."""

    def choose(self, state: GameState, moves: list[Move]) -> Move: ...


@runtime_checkable
class Observer(Protocol):
    """An agent that wants to see each of its opponent's moves."""

    def observe(self, state: GameState, moves: list[Move], move: Move) -> None: ...


@dataclass
class RandomAgent:
    """Picks uniformly from the moves it is offered, using its own seeded RNG."""

    seed: int
    player_id: PlayerID
    rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.rng = random.Random(f"{self.seed}:{self.player_id}")

    def candidates(self, state: GameState, moves: list[Move]) -> list[Move]:
        """Every move is equally likely."""
        return moves

    def choose(self, state: GameState, moves: list[Move]) -> Move:
        """Return one of `moves`, chosen uniformly at random."""
        return self.rng.choice(moves)


def random_agents(seed: int) -> dict[PlayerID, Agent]:
    """One RandomAgent per player for the game on `seed`."""
    return {1: RandomAgent(seed=seed, player_id=1), 2: RandomAgent(seed=seed, player_id=2)}
