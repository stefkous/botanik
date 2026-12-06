from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.typing import RcKeyType

from analysis.summary import (
    OUTCOME_LABELS,
    load_rows,
    machine_values,
    outcome_counts,
    wilson_interval,
)

SERIES = "#257de0"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e5e5e5"
STYLE: dict[RcKeyType, Any] = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "text.color": TEXT,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
}


def new_chart(title: str) -> tuple[Figure, Axes]:
    """A figure with one quiet set of axes."""
    figure = Figure(figsize=(8, 4.5), dpi=150, layout="constrained")
    axes = figure.add_subplot()
    axes.set_title(title, loc="left", fontsize=13)
    axes.spines[["top", "right"]].set_visible(False)
    axes.spines[["left", "bottom"]].set_color(MUTED)
    axes.set_axisbelow(True)
    return figure, axes


def score_chart(scores: list[int], label: str) -> Figure:
    """How many machines got each score."""
    counts = Counter(scores)
    figure, axes = new_chart(f"Score per machine, random vs random ({label})")
    axes.bar(list(counts), list(counts.values()), width=0.8, color=SERIES)
    mean = sum(scores) / len(scores)
    axes.axvline(mean, color=MUTED, linestyle="--", linewidth=1)
    axes.annotate(
        f"mean {mean:.1f}",
        (mean, 1),
        xycoords=("data", "axes fraction"),
        xytext=(4, -12),
        textcoords="offset points",
        color=MUTED,
    )
    axes.grid(axis="y", color=GRID)
    axes.set_xlabel("Score")
    axes.set_ylabel("Machines")
    return figure


def outcome_chart(counts: dict[str, int], label: str) -> Figure:
    """Share of games won by the first player, the second player, or drawn."""
    games = sum(counts.values())
    shares = [counts[key] / games * 100 for key in OUTCOME_LABELS]
    intervals = [wilson_interval(counts[key], games) for key in OUTCOME_LABELS]
    lows = [low * 100 for low, _ in intervals]
    highs = [high * 100 for _, high in intervals]
    errors = [
        [share - low for share, low in zip(shares, lows)],
        [high - share for share, high in zip(shares, highs)],
    ]

    figure, axes = new_chart(f"Outcomes of {games:,} games, with 95% intervals ({label})")
    axes.barh(
        list(OUTCOME_LABELS.values()),
        shares,
        height=0.6,
        color=SERIES,
        xerr=errors,
        ecolor=MUTED,
        capsize=4,
    )
    for y, (share, high) in enumerate(zip(shares, highs)):
        axes.annotate(
            f"{share:.1f}%",
            (high, y),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=TEXT,
        )
    axes.invert_yaxis()
    axes.grid(axis="x", color=GRID)
    axes.set_xlim(0, 100)
    axes.set_xlabel("Share of games (%)")
    return figure


def draw_charts(csv_path: Path, out_dir: Path, label: str) -> None:
    """Write scores.png and outcomes.png into `out_dir`."""
    rows = load_rows(csv_path)
    with matplotlib.rc_context(STYLE):
        score_chart(machine_values(rows, "score"), label).savefig(out_dir / "scores.png")
        outcome_chart(outcome_counts(rows), label).savefig(out_dir / "outcomes.png")
