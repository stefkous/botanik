from botanik.config import PlayerID
from sim.agents import Agent, RandomAgent
from sim.gardener.agent import GardenerAgent
from sim.gardener.variants import SpecialistAgent, SpoilerAgent, TidyGardenerAgent
from sim.greedy import GreedyAgent
from sim.monte_carlo import MonteCarloAgent
from sim.rule_based import RuleBasedAgent

AGENT_NAMES = ("random", "rule-based", "greedy", "monte-carlo", "gardener")
VARIANT_NAMES = ("tidy-gardener", "specialist", "spoiler")
SMART_ROLLOUTS = 10
SMART_TOP_MOVES = 5
SMART_EXTRA_ROUNDS = 3


def make_agent(name: str, seed: int, player_id: PlayerID, rollouts: int) -> Agent:
    """A new seeded agent by name. `rollouts` only matters for Monte Carlo."""
    match name:
        case "random":
            return RandomAgent(seed=seed, player_id=player_id)
        case "rule-based":
            return RuleBasedAgent(seed=seed, player_id=player_id)
        case "greedy":
            return GreedyAgent(seed=seed, player_id=player_id)
        case "monte-carlo":
            if rollouts < 1:
                raise ValueError(f"Monte Carlo needs at least 1 rollout, got {rollouts}")
            return MonteCarloAgent(seed=seed, player_id=player_id, rollouts=rollouts)
        case "gardener":
            return GardenerAgent(seed=seed, player_id=player_id)
        case "tidy-gardener":
            return TidyGardenerAgent(seed=seed, player_id=player_id)
        case "specialist":
            return SpecialistAgent(seed=seed, player_id=player_id)
        case "spoiler":
            return SpoilerAgent(seed=seed, player_id=player_id)
        case "smart-monte-carlo":
            return MonteCarloAgent(
                seed=seed,
                player_id=player_id,
                rollouts=SMART_ROLLOUTS,
                rollout_agent=RuleBasedAgent,
                top_moves=SMART_TOP_MOVES,
                extra_rounds=SMART_EXTRA_ROUNDS,
            )
        case _:
            raise ValueError(f"unknown agent {name!r}")
