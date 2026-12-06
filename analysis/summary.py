import csv
import math
import statistics
from pathlib import Path

from analysis.columns import PLAYER_IDS, player_column

Z_95 = 1.96
FINDINGS_DIR = Path(__file__).parent / "findings"
OUTCOME_LABELS = {"first": "First player wins", "second": "Second player wins", "draw": "Draw"}


def load_rows(csv_path: Path) -> list[dict[str, str]]:
    """Read the games CSV."""
    with csv_path.open(newline="") as file:
        return list(csv.DictReader(file))


def machine_values(rows: list[dict[str, str]], name: str) -> list[int]:
    """One value per machine (two per game), e.g. name="score"."""
    return [int(row[player_column(player_id, name)]) for row in rows for player_id in PLAYER_IDS]


def outcome(row: dict[str, str]) -> str:
    """'first', 'second' or 'draw', from the first player's point of view."""
    if row["winner"] == "0":
        return "draw"
    return "first" if row["winner"] == row["first_player"] else "second"


def outcome_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    """How many games each outcome happened."""
    outcomes = [outcome(row) for row in rows]
    return {name: outcomes.count(name) for name in OUTCOME_LABELS}


def wilson_interval(successes: int, trials: int, z: float = Z_95) -> tuple[float, float]:
    """Confidence interval for a proportion (Wilson score interval)."""
    if trials <= 0:
        raise ValueError(f"need at least 1 trial, got {trials}")

    p = successes / trials
    denominator = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denominator
    half_width = z * math.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / denominator
    return centre - half_width, centre + half_width


def share(count: int, total: int) -> str:
    """A count as a percentage with its 95% interval."""
    if total == 0:
        return "n/a (no games)"
    low, high = wilson_interval(count, total)
    return f"{count / total:.1%} (95% CI {low:.1%} to {high:.1%})"


def findings(label: str) -> str:
    """The hand-written findings for `label`, or a note that there are none yet."""
    path = FINDINGS_DIR / f"{label}.md"
    if not path.exists():
        return f"No findings written yet. Add them to `analysis/findings/{label}.md`."
    return path.read_text().strip()


def header_section(label: str, games: int) -> list[str]:
    """Title, what was run, and the hand-written findings."""
    return [
        f"# Random vs random: {label}",
        "",
        (
            f"{games:,} games on seeds 0 to {games - 1}. "
            "Both players pick uniformly from their legal moves."
        ),
        "",
        "## Findings",
        "",
        findings(label),
        "",
    ]


def scores_section(rows: list[dict[str, str]]) -> list[str]:
    """Score statistics per machine, and how many machines scored 0."""
    scores = machine_values(rows, "score")
    q1, median, q3 = statistics.quantiles(scores, n=4)
    zeros = scores.count(0)
    return [
        f"## Scores ({len(scores):,} machines)",
        "",
        "| Mean | Std dev | Min | Q1 | Median | Q3 | Max |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        (
            f"| {statistics.mean(scores):.2f} | {statistics.stdev(scores):.2f} | {min(scores)} "
            f"| {q1:g} | {median:g} | {q3:g} | {max(scores)} |"
        ),
        "",
        f"Machines scoring 0: {zeros / len(scores):.1%} ({zeros:,} of {len(scores):,}).",
        "",
        "![Score distribution](scores.png)",
        "",
    ]


def outcomes_section(rows: list[dict[str, str]]) -> list[str]:
    """Who won: first player, second player or draw."""
    games = len(rows)
    counts = outcome_counts(rows)
    decisive = counts["first"] + counts["second"]
    return [
        "## Outcomes",
        "",
        "Shares are out of all games, draws included. Intervals are 95% Wilson score intervals.",
        "",
        "| Outcome | Games | Share |",
        "| --- | ---: | --- |",
        f"| First player wins | {counts['first']} | {share(counts['first'], games)} |",
        f"| Second player wins | {counts['second']} | {share(counts['second'], games)} |",
        f"| Draw | {counts['draw']} | {share(counts['draw'], games)} |",
        "",
        (
            f"First-player win rate among decisive games only: {share(counts['first'], decisive)} "
            f"({counts['first']} of {decisive})."
        ),
        "",
        "![Outcomes](outcomes.png)",
        "",
    ]


def tiles_section(rows: list[dict[str, str]]) -> list[str]:
    """Average tiles per machine (placed, connected, disconnected), and total removals."""
    removed = sum(int(row["removed"]) for row in rows)
    return [
        "## Tiles (mean per machine)",
        "",
        "| In machine | Connected to Source | Disconnected |",
        "| ---: | ---: | ---: |",
        (
            f"| {statistics.mean(machine_values(rows, 'machine_tiles')):.1f} "
            f"| {statistics.mean(machine_values(rows, 'connected_tiles')):.1f} "
            f"| {statistics.mean(machine_values(rows, 'disconnected')):.1f} |"
        ),
        "",
        f"Removed tiles: {removed:,} in {len(rows):,} games.",
        "",
    ]


def write_summary(csv_path: Path, md_path: Path, label: str) -> None:
    """Write summary.md for one experiment."""
    rows = load_rows(csv_path)
    lines = (
        header_section(label, len(rows))
        + scores_section(rows)
        + outcomes_section(rows)
        + tiles_section(rows)
    )
    md_path.write_text("\n".join(lines))
