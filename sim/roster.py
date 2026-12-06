from botanik.config import PlayerID
from sim.agents import Agent, RandomAgent
from sim.gardener.agent import GardenerAgent
from sim.greedy import GreedyAgent
from sim.monte_carlo import MonteCarloAgent
from sim.rule_based import RuleBasedAgent

AGENT_NAMES = ("random", "rule-based", "greedy", "monte-carlo", "gardener")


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
            return MonteCarloAgent(seed=seed, player_id=player_id, rollouts=rollouts)
        case "gardener":
            return GardenerAgent(seed=seed, player_id=player_id)
        case _:
            raise ValueError(f"unknown agent {name!r}, expected one of {AGENT_NAMES}")
