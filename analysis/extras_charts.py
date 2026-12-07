from pathlib import Path

import matplotlib
from matplotlib.figure import Figure

from analysis.charts import GRID, MUTED, SERIES, STYLE, TEXT, new_chart
from analysis.extras_summary import (
    NAMES,
    SMART_OPPONENTS,
    VARIANT_OPPONENTS,
    VARIANTS,
    variant_record,
)
from analysis.summary import load_rows
from analysis.tournament_charts import SLIDE_SIZE
from analysis.tournament_summary import Record, Row, record

VARIANT_COLOURS = {
    "gardener": "#b4b4b4",
    "tidy-gardener": SERIES,
    "specialist": "#f47230",
    "spoiler": "#00b894",
}
BAR_WIDTH = 0.2


def percent_errors(results: list[Record]) -> tuple[list[float], list[list[float]]]:
    """Win rates in % and their interval half-widths, as matplotlib wants them."""
    rates = [result.win_rate * 100 for result in results]
    lows = [rate - result.interval[0] * 100 for rate, result in zip(rates, results)]
    highs = [result.interval[1] * 100 - rate for rate, result in zip(rates, results)]
    return rates, [lows, highs]


def smart_chart(extras: list[Row]) -> Figure:
    """Smart Monte Carlo's win rate against each opponent, with intervals."""
    results = [record(extras, "smart-monte-carlo", against) for against in SMART_OPPONENTS]
    rates, errors = percent_errors(results)
    labels = [f"vs {NAMES[against]}" for against in SMART_OPPONENTS]

    figure, axes = new_chart(f"Smart Monte Carlo: win rate, {results[0].games} games each")
    figure.set_size_inches(*SLIDE_SIZE)
    axes.set_title(axes.get_title(loc="left"), loc="left", fontsize=30)
    axes.barh(labels, rates, height=0.5, color=SERIES, xerr=errors, ecolor=MUTED, capsize=6)
    for y, (rate, result) in enumerate(zip(rates, results)):
        axes.annotate(
            f"{rate:.0f}%  (draws {result.draws / result.games:.0%})",
            (result.interval[1] * 100, y),
            xytext=(12, 0),
            textcoords="offset points",
            va="center",
            fontsize=26,
            color=TEXT,
        )
    axes.axvline(50, color=MUTED, linestyle="--", linewidth=1)
    axes.invert_yaxis()
    axes.set_xlim(0, 130)
    axes.set_xticks(range(0, 101, 20))
    axes.tick_params(axis="y", labelsize=26, length=0)
    axes.tick_params(axis="x", labelsize=18)
    axes.grid(axis="x", color=GRID)
    axes.set_xlabel("Games won (%), with 95% intervals", fontsize=18)
    return figure


def variants_chart(extras: list[Row], tournament: list[Row]) -> Figure:
    """Win rate per opponent for the gardener and its three variants, side by side."""
    figure, axes = new_chart("The gardener and three variants: win rate per opponent")
    figure.set_size_inches(*SLIDE_SIZE)
    axes.set_title(axes.get_title(loc="left"), loc="left", fontsize=28)
    for index, agent in enumerate(VARIANTS):
        results = [
            variant_record(extras, tournament, agent, against) for against in VARIANT_OPPONENTS
        ]
        rates, errors = percent_errors(results)
        xs = [x + (index - 1.5) * BAR_WIDTH for x in range(len(VARIANT_OPPONENTS))]
        axes.bar(
            xs,
            rates,
            width=BAR_WIDTH * 0.9,
            color=VARIANT_COLOURS[agent],
            yerr=errors,
            ecolor=MUTED,
            capsize=3,
            label=NAMES[agent],
        )
        for x, rate, result in zip(xs, rates, results):
            axes.annotate(
                f"{rate:.3g}",
                (x, result.interval[1] * 100 + 1),
                ha="center",
                va="bottom",
                fontsize=13,
                color=TEXT,
            )
    axes.set_xticks(
        range(len(VARIANT_OPPONENTS)), [f"vs {NAMES[o]}" for o in VARIANT_OPPONENTS], fontsize=20
    )
    axes.tick_params(axis="x", length=0)
    axes.tick_params(axis="y", labelsize=16)
    axes.set_ylim(0, 105)
    axes.grid(axis="y", color=GRID)
    axes.set_ylabel("Games won (%), with 95% intervals", fontsize=16)
    figure.text(
        0.99,
        0.01,
        "The gardener against itself: the first player's win rate",
        ha="right",
        fontsize=12,
        color=MUTED,
    )
    axes.legend(frameon=False, fontsize=16, ncols=4, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    return figure


def draw_extras_charts(extras_csv: Path, tournament_csv: Path, out_dir: Path) -> None:
    """Write smart_monte_carlo.png and gardener_variants.png into `out_dir`."""
    extras = load_rows(extras_csv)
    tournament = load_rows(tournament_csv)
    with matplotlib.rc_context(STYLE):
        smart_chart(extras).savefig(out_dir / "smart_monte_carlo.png")
        variants_chart(extras, tournament).savefig(out_dir / "gardener_variants.png")
