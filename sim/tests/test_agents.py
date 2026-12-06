import pytest

from sim.agents import RandomAgent
from sim.roster import make_agent
from sim.runner import GameResult, play_game

SEED = 3


def game_against_random(name: str) -> GameResult:
    agents = {1: make_agent(name, SEED, 1, rollouts=1), 2: RandomAgent(seed=SEED, player_id=2)}
    return play_game(SEED, agents)


@pytest.mark.parametrize("name", ["rule-based", "greedy", "monte-carlo", "gardener"])
def test_same_seed_gives_same_game(name):
    assert game_against_random(name) == game_against_random(name)
