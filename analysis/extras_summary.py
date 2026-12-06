import statistics
from pathlib import Path

from analysis.summary import findings, load_rows, share
from analysis.tournament_summary import Record, Row, agent_scores, record

LABEL = "extras"
VARIANTS = ("gardener", "tidy-gardener", "specialist", "spoiler")
VARIANT_OPPONENTS = ("random", "rule-based", "greedy", "gardener")
SMART_OPPONENTS = ("monte-carlo", "gardener")
NAMES = {
    "random": "Random",
    "rule-based": "Rule-based",
    "greedy": "Greedy",
    "monte-carlo": "Monte Carlo",
    "smart-monte-carlo": "Smart Monte Carlo",
    "gardener": "The gardener",
    "tidy-gardener": "The tidy gardener",
    "specialist": "The specialist",
    "spoiler": "The spoiler",
}


def variant_record(extras: list[Row], tournament: list[Row], agent: str, against: str) -> Record:
    """A variant's record from the extras run; the plain gardener's from the tournament."""
    rows = tournament if agent == "gardener" else extras
    return record(rows, agent, against)


def agent_rows(rows: list[Row], agent: str, against: tuple[str, ...]) -> list[Row]:
    """`agent`'s games against any of `against`."""
    return [
        row
        for row in rows
        if (row["p1_agent"] == agent and row["p2_agent"] in against)
        or (row["p2_agent"] == agent and row["p1_agent"] in against)
    ]


def machine_mean(rows: list[Row], agent: str, column: str) -> float:
    """Mean of a per-player column (e.g. connected_tiles) over `agent`'s machines."""
    return statistics.mean(
        int(row[f"p{seat}_{column}"])
        for row in rows
        for seat in ("1", "2")
        if row[f"p{seat}_agent"] == agent
    )


def smart_section(extras: list[Row]) -> list[str]:
    """Smart Monte Carlo's win rates."""
    lines = [
        "## Smart Monte Carlo",
        "",
        "10 rule-based rollouts per move, only the 5 best moves by greedy, each rollout",
        "stopped after the current round plus 3 more.",
        "",
        "| Against | Games | Wins | Draws | Win rate |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for against in SMART_OPPONENTS:
        result = record(extras, "smart-monte-carlo", against)
        lines.append(
            f"| {NAMES[against]} | {result.games} | {result.wins} | {result.draws} "
            f"| {share(result.wins, result.games)} |"
        )
    return [*lines, "", "![Smart Monte Carlo](smart_monte_carlo.png)", ""]


def variants_section(extras: list[Row], tournament: list[Row]) -> list[str]:
    """Each gardener variant's win rate per opponent, next to the plain gardener's."""
    header = "| Agent | " + " | ".join(f"vs {NAMES[o]}" for o in VARIANT_OPPONENTS) + " |"
    lines = [
        "## Gardener variants",
        "",
        "Win rate per opponent (95% Wilson interval). The plain gardener's numbers are its",
        "tournament games on the same seeds; its row against itself is the first player's rate.",
        "",
        header,
        "| --- |" + " --- |" * len(VARIANT_OPPONENTS),
    ]
    for agent in VARIANTS:
        cells = [
            share(result.wins, result.games)
            for result in (
                variant_record(extras, tournament, agent, against) for against in VARIANT_OPPONENTS
            )
        ]
        lines.append(f"| {NAMES[agent]} | " + " | ".join(cells) + " |")
    return [*lines, "", "![Gardener variants](gardener_variants.png)", ""]


def tiles_section(extras: list[Row], tournament: list[Row]) -> list[str]:
    """Mean score, connected and disconnected tiles, and removals, per variant."""
    lines = [
        "## Machines (against random, rule-based, greedy and the gardener)",
        "",
        "| Agent | Mean score | Connected tiles | Disconnected tiles | Removed tiles (games) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for agent in VARIANTS:
        rows = agent_rows(tournament if agent == "gardener" else extras, agent, VARIANT_OPPONENTS)
        scores = agent_scores(rows, agent)
        removed = sum(int(row["removed"]) for row in rows)
        lines.append(
            f"| {NAMES[agent]} | {statistics.mean(scores):.1f} "
            f"| {machine_mean(rows, agent, 'connected_tiles'):.1f} "
            f"| {machine_mean(rows, agent, 'disconnected'):.1f} | {removed} ({len(rows)}) |"
        )
    return [*lines, ""]


def write_extras_summary(
    extras_csv: Path, tournament_csv: Path, md_path: Path, seconds: float
) -> None:
    """Write summary.md for the extra experiments."""
    extras = load_rows(extras_csv)
    tournament = load_rows(tournament_csv)
    header = [
        "# Extra experiments",
        "",
        (
            f"{len(extras):,} games on the full rules (rules-v2), which took {seconds / 60:.1f} "
            "minutes."
        ),
        "",
        "## Findings",
        "",
        findings(LABEL),
        "",
    ]
    lines = (
        header
        + smart_section(extras)
        + variants_section(extras, tournament)
        + tiles_section(extras, tournament)
    )
    md_path.write_text("\n".join(lines))
