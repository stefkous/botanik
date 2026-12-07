import pytest

from sim.agents import RandomAgent
from sim.detective import DetectiveAgent
from sim.roster import make_agent
from sim.runner import GameResult, play_game

SEED = 3


def game_against_random(name: str) -> GameResult:
    agents = {1: make_agent(name, SEED, 1, rollouts=1), 2: RandomAgent(seed=SEED, player_id=2)}
    return play_game(SEED, agents)


@pytest.mark.parametrize(
    "name",
    [
        "rule-based",
        "greedy",
        "monte-carlo",
        "gardener",
        "tidy-gardener",
        "specialist",
        "spoiler",
        "smart-monte-carlo",
    ],
)
def test_same_seed_gives_same_game(name):
    assert game_against_random(name) == game_against_random(name)


def detective_against_greedy() -> tuple[GameResult, str | None]:
    responses = dict.fromkeys(["random", "rule-based", "greedy", "gardener"], "gardener")
    detective = DetectiveAgent(seed=SEED, player_id=1, responses=responses)
    agents = {1: detective, 2: make_agent("greedy", SEED, 2, rollouts=1)}
    return play_game(SEED, agents), detective.guess


def test_detective_same_seed_gives_same_game_and_guess():
    assert detective_against_greedy() == detective_against_greedy()
