import pytest

from botanik.game_state import GameState
from botanik.rules import legal_moves
from sim.detective import DetectiveAgent, move_likelihood
from sim.roster import make_agent
from sim.runner import play_game

SEED = 0
ALL_GARDENER = dict.fromkeys(["random", "rule-based", "greedy", "gardener"], "gardener")


def detective_after_game(opponent: str, true_type: str | None = None) -> DetectiveAgent:
    detective = DetectiveAgent(seed=SEED, player_id=1, responses=ALL_GARDENER, true_type=true_type)
    play_game(SEED, {1: detective, 2: make_agent(opponent, SEED, 2, rollouts=1)})
    return detective


def opening_moves() -> list:
    return legal_moves(GameState.initiate_game(seed=SEED).start_new_round())


@pytest.mark.parametrize(
    ("in_candidates", "expected"),
    [(True, 0.9 / 2 + 0.1 / 4), (False, 0.1 / 4)],
    ids=["expected-move", "surprise-move"],
)
def test_likelihood_is_smoothed_so_a_surprise_never_scores_zero(in_candidates, expected):
    moves = opening_moves()[:4]
    candidates = moves[:2]
    move = moves[0] if in_candidates else moves[3]

    assert move_likelihood(candidates, moves, move) == pytest.approx(expected)


@pytest.mark.parametrize("opponent", ["rule-based", "gardener"])
def test_detective_names_the_opponent_after_round_5(opponent):
    assert detective_after_game(opponent).guess == opponent


def test_oracle_never_guesses():
    assert detective_after_game("greedy", true_type="greedy").guess is None
