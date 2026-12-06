import argparse
import logging
import statistics

import matplotlib
from matplotlib.figure import Figure

from analysis.charts import MUTED, SERIES, STYLE, TEXT
from analysis.experiment import RESULTS_DIR
from analysis.summary import load_rows, machine_values, outcome_counts

logger = logging.getLogger(__name__)

OLD_VERSION = "#b4b4b4"


def metrics(rows: list[dict[str, str]]) -> dict[str, float]:
    """The headline numbers for one experiment, in slide order."""
    scores = machine_values(rows, "score")
    counts = outcome_counts(rows)
    games = len(rows)
    decisive = counts["first"] + counts["second"]
    return {
        "Mean score per machine": statistics.mean(scores),
        "Machines scoring 0 (%)": scores.count(0) / len(scores) * 100,
        "Draw rate (%)": counts["draw"] / games * 100,
        "Disconnected tiles per machine": statistics.mean(machine_values(rows, "disconnected")),
        f"Removed tiles (total in {games:,} games)": sum(int(row["removed"]) for row in rows),
        "First-player win rate, decisive games (%)": counts["first"] / decisive * 100,
    }


def is_percentage(name: str) -> bool:
    """Whether a metric is a share, shown out of 100."""
    return name.endswith("(%)")


def number(name: str, value: float) -> str:
    """A metric value as text: one decimal for shares, three significant figures otherwise."""
    return f"{value:.1f}" if is_percentage(name) else f"{value:.3g}"


def y_limit(name: str, pair: list[float], games: int) -> float:
    """Top of a panel's axis: 100 for shares, all games for a total, else a little headroom."""
    if is_percentage(name):
        return 100
    if "total in" in name:
        return games
    return max(pair) * 1.25 or 1


def comparison_table(
    old: str, new: str, old_values: dict[str, float], new_values: dict[str, float]
) -> list[str]:
    """A markdown table: one row per metric, old and new side by side."""
    lines = [f"| Metric | {old} | {new} | Change |", "| --- | ---: | ---: | ---: |"]
    for name, old_value in old_values.items():
        new_value = new_values[name]
        lines.append(
            f"| {name} | {number(name, old_value)} | {number(name, new_value)} "
            f"| {'+' if new_value >= old_value else ''}{number(name, new_value - old_value)} |"
        )
    return lines


def fidelity_chart(
    old: str, new: str, old_values: dict[str, float], new_values: dict[str, float], games: int
) -> Figure:
    """Small multiples: one panel per metric, old version beside new."""
    figure = Figure(figsize=(12, 6.5), dpi=150, layout="constrained")
    figure.suptitle("Model fidelity changes the answer", x=0.01, ha="left", fontsize=18)
    panels = figure.subplots(2, 3)
    for axes, (name, old_value) in zip(panels.flat, old_values.items()):
        pair = [old_value, new_values[name]]
        axes.bar([old, new], pair, width=0.6, color=[OLD_VERSION, SERIES])
        for x, value in enumerate(pair):
            axes.annotate(
                number(name, value),
                (x, value),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                color=TEXT,
                fontsize=12,
            )
        axes.set_title(name, loc="left", fontsize=12)
        # Shares sit on 0-100 and totals on all games, so bar heights are honest
        axes.set_ylim(0, y_limit(name, pair, games))
        axes.set_yticks([])
        axes.spines[["top", "right", "left"]].set_visible(False)
        axes.spines["bottom"].set_color(MUTED)
    return figure


def main() -> None:
    """Compare two experiments and write fidelity.md and fidelity.png."""
    parser = argparse.ArgumentParser(description="Compare two experiment labels")
    parser.add_argument("old", help="e.g. rules-v1")
    parser.add_argument("new", help="e.g. rules-v2")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

    old_rows = load_rows(RESULTS_DIR / args.old / "games.csv")
    old_values = metrics(old_rows)
    new_values = metrics(load_rows(RESULTS_DIR / args.new / "games.csv"))

    lines = [
        f"# Model fidelity: {args.old} vs {args.new}",
        "",
        "1,000 random-vs-random games per engine version, on the same seeds (0 to 999).",
        "Percentages change in percentage points.",
        "",
        *comparison_table(args.old, args.new, old_values, new_values),
        "",
        "![Model fidelity changes the answer](fidelity.png)",
        "",
    ]
    (RESULTS_DIR / "fidelity.md").write_text("\n".join(lines))
    with matplotlib.rc_context(STYLE):
        chart = fidelity_chart(args.old, args.new, old_values, new_values, len(old_rows))
        chart.savefig(RESULTS_DIR / "fidelity.png")
    logger.info("Wrote fidelity.md and fidelity.png in %s", RESULTS_DIR)


if __name__ == "__main__":
    main()
