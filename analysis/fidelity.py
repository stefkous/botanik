import argparse
import logging
import statistics
from dataclasses import dataclass, field

import matplotlib
from matplotlib.figure import Figure
from matplotlib.layout_engine import ConstrainedLayoutEngine

from analysis.charts import MUTED, SERIES, STYLE, TEXT
from analysis.experiment import RESULTS_DIR
from analysis.summary import load_rows, machine_values, outcome_counts

logger = logging.getLogger(__name__)

OLD_VERSION = "#b4b4b4"
SLIDE_METRICS = ("Machines scoring 0 (%)", "Draw rate (%)", "Mean score per machine")


@dataclass(frozen=True)
class Layout:
    """How a fidelity chart is drawn: panel grid, figure size in inches, fonts, panel spacing.

    `bar_labels` replaces the two version labels; `value_formats` overrides how a metric's
    values are written, e.g. "{:.2f} points".
    """

    rows: int
    columns: int
    size: tuple[float, float]
    font: int
    gap: float = 0.02  # matplotlib's default space between panels, as a fraction of the figure
    bar_labels: tuple[str, str] | None = None
    value_formats: dict[str, str] = field(default_factory=dict)


REPORT = Layout(rows=2, columns=3, size=(12, 6.5), font=12)
SLIDE = Layout(
    rows=1,
    columns=3,
    size=(16, 9),
    font=26,
    gap=0.08,
    bar_labels=("adjacent only", "full pipe rules"),
    value_formats={"Mean score per machine": "{:.2f} points"},
)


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


def value_text(name: str, value: float, layout: Layout) -> str:
    """A bar's value label, using the layout's own format for this metric if it has one."""
    value_format = layout.value_formats.get(name)
    return value_format.format(value) if value_format else number(name, value)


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
    old: str,
    new: str,
    old_values: dict[str, float],
    new_values: dict[str, float],
    games: int,
    layout: Layout,
) -> Figure:
    """Small multiples: one panel per metric in `old_values`, old version beside new."""
    engine = ConstrainedLayoutEngine(wspace=layout.gap)
    figure = Figure(figsize=layout.size, dpi=150, layout=engine)
    figure.suptitle(
        "Model fidelity changes the answer", x=0.01, ha="left", fontsize=layout.font * 1.5
    )
    panels = figure.subplots(layout.rows, layout.columns, squeeze=False)
    for axes, (name, old_value) in zip(panels.flat, old_values.items()):
        pair = [old_value, new_values[name]]
        axes.bar(
            list(layout.bar_labels or (old, new)), pair, width=0.6, color=[OLD_VERSION, SERIES]
        )
        for x, value in enumerate(pair):
            axes.annotate(
                value_text(name, value, layout),
                (x, value),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                color=TEXT,
                fontsize=layout.font,
            )
        axes.set_title(name, loc="left", fontsize=layout.font)
        axes.tick_params(axis="x", labelsize=layout.font - 2)
        # Shares sit on 0-100 and totals on all games, so bar heights are honest
        axes.set_ylim(0, y_limit(name, pair, games))
        axes.set_yticks([])
        axes.spines[["top", "right", "left"]].set_visible(False)
        axes.spines["bottom"].set_color(MUTED)
    return figure


def main() -> None:
    """Compare two experiments: write fidelity.md, fidelity.png and fidelity_slide.png."""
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
        games = len(old_rows)
        report = fidelity_chart(args.old, args.new, old_values, new_values, games, REPORT)
        report.savefig(RESULTS_DIR / "fidelity.png")
        slide_old = {name: old_values[name] for name in SLIDE_METRICS}
        slide = fidelity_chart(args.old, args.new, slide_old, new_values, games, SLIDE)
        slide.savefig(RESULTS_DIR / "fidelity_slide.png")
    logger.info("Wrote fidelity.md, fidelity.png and fidelity_slide.png in %s", RESULTS_DIR)


if __name__ == "__main__":
    main()
