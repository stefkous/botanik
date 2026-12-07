import statistics
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from analysis.summary import findings, load_rows, share, wilson_interval
from sim.roster import AGENT_NAMES

LABEL = "strategies"
RANDOM_MEAN_SCORE = 0.4  # random vs random on rules-v2, analysis/results/rules-v2
RULEBOOK_SCORE = 14  # the worked scoring example in the rulebook
DISPLAY_NAMES = {
    "random": "Random",
    "rule-based": "Rule-based",
    "greedy": "Greedy",
    "monte-carlo": "Monte Carlo",
    "gardener": "The gardener",
}
Row = dict[str, str]


@dataclass(frozen=True)
class Record:
    """How one agent did against another: wins, draws and losses out of `games`."""

    wins: int
    draws: int
    losses: int

    @property
    def games(self) -> int:
        """All games in the pairing."""
        return self.wins + self.draws + self.losses

    @property
    def win_rate(self) -> float:
        """Wins out of all games, draws included in the total."""
        return self.wins / self.games

    @property
    def interval(self) -> tuple[float, float]:
        """95% Wilson interval for the win rate."""
        return wilson_interval(self.wins, self.games)


def seat_of(row: Row, agent: str) -> str:
    """The winner value ("1" or "2") that means `agent` won this game."""
    return "1" if row["p1_agent"] == agent else "2"


def record(rows: list[Row], agent: str, against: str) -> Record:
    """`agent`'s record against `against`.

    In self-play both seats are the same agent, so a "win" is a first-player win:
    the diagonal shows whether going first helps when both play the same way.
    """
    games = [row for row in rows if {row["p1_agent"], row["p2_agent"]} == {agent, against}]
    draws = sum(row["winner"] == "0" for row in games)
    if agent == against:
        wins = sum(row["winner"] == row["first_player"] for row in games)
    else:
        wins = sum(row["winner"] == seat_of(row, agent) for row in games)
    return Record(wins=wins, draws=draws, losses=len(games) - wins - draws)


def average_win_rate(rows: list[Row], agent: str) -> float:
    """`agent`'s win rate averaged over the other agents, self-play left out."""
    return statistics.mean(
        record(rows, agent, other).win_rate for other in AGENT_NAMES if other != agent
    )


def best_agent(rows: list[Row]) -> str:
    """The agent with the highest average win rate against the other agents."""
    return max(AGENT_NAMES, key=partial(average_win_rate, rows))


def agent_scores(rows: list[Row], agent: str) -> list[int]:
    """Every final score `agent`'s machine got, over all its games."""
    return [
        int(row[f"p{seat}_score"])
        for row in rows
        for seat in ("1", "2")
        if row[f"p{seat}_agent"] == agent
    ]


def grid_section(rows: list[Row]) -> list[str]:
    """The matchup grid as a table: each row agent's win rate against each column agent."""
    header = "| Row wins vs → | " + " | ".join(DISPLAY_NAMES[name] for name in AGENT_NAMES) + " |"
    lines = [
        "## Matchups",
        "",
        "Each cell: the row agent's win rate against the column agent, with its 95% Wilson",
        "interval, and the draw rate. Self-play cells (the diagonal) show the first player's",
        "win rate instead.",
        "",
        header,
        "| --- |" + " ---: |" * len(AGENT_NAMES),
    ]
    for agent in AGENT_NAMES:
        cells = []
        for against in AGENT_NAMES:
            result = record(rows, agent, against)
            low, high = result.interval
            cells.append(
                f"{result.win_rate:.0%} ({low:.0%}–{high:.0%}), "
                f"draws {result.draws / result.games:.0%}, n={result.games}"
            )
        lines.append(f"| {DISPLAY_NAMES[agent]} | " + " | ".join(cells) + " |")
    return [*lines, "", "![Matchup grid](matchups.png)", ""]


def luck_section(rows: list[Row]) -> list[str]:
    """How often the best agent beats a random one."""
    best = best_agent(rows)
    result = record(rows, best, "random")
    return [
        "## Luck or skill?",
        "",
        (
            f"The best agent overall is **{DISPLAY_NAMES[best]}** (highest average win rate "
            f"against the other four). Against random it wins {share(result.wins, result.games)}."
        ),
        "",
        "![Luck or skill](luck_or_skill.png)",
        "",
    ]


def scores_section(rows: list[Row]) -> list[str]:
    """Mean score per agent, against random's mean and the rulebook example."""
    lines = [
        "## Mean score per agent",
        "",
        (
            f"Over all of each agent's games. For scale: random vs random scores "
            f"{RANDOM_MEAN_SCORE} on average (rules-v2); "
            f"the rulebook example scores {RULEBOOK_SCORE}."
        ),
        "",
        "| Agent | Machines | Mean | Std dev |",
        "| --- | ---: | ---: | ---: |",
    ]
    for agent in AGENT_NAMES:
        scores = agent_scores(rows, agent)
        lines.append(
            f"| {DISPLAY_NAMES[agent]} | {len(scores):,} | {statistics.mean(scores):.1f} "
            f"| {statistics.stdev(scores):.1f} |"
        )
    return [*lines, "", "![Mean scores](mean_scores.png)", ""]


def write_tournament_summary(csv_path: Path, md_path: Path, rollouts: int, seconds: float) -> None:
    """Write summary.md for the tournament."""
    rows = load_rows(csv_path)
    header = [
        "# Strategy tournament",
        "",
        (
            f"{len(rows):,} games on the full rules (rules-v2). Every agent plays every agent, "
            f"itself included, on the same seeds, with the seats swapped. Monte Carlo uses "
            f"{rollouts} rollouts per move. The games took {seconds / 60:.1f} minutes."
        ),
        "",
        "## Findings",
        "",
        findings(LABEL),
        "",
    ]
    lines = header + grid_section(rows) + luck_section(rows) + scores_section(rows)
    md_path.write_text("\n".join(lines))
