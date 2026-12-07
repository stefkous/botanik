from pathlib import Path

import matplotlib
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

from analysis.charts import GRID, MUTED, SERIES, STYLE, TEXT, new_chart
from analysis.summary import load_rows, wilson_interval
from analysis.tournament_summary import (
    DISPLAY_NAMES,
    RANDOM_MEAN_SCORE,
    RULEBOOK_SCORE,
    Record,
    Row,
    agent_scores,
    best_agent,
    record,
)
from sim.roster import AGENT_NAMES

SECOND_SERIES = "#f47230"
DRAW = "#b4b4b4"
SLIDE_SIZE = (13.33, 7.5)
WIN_RATE_RAMP = LinearSegmentedColormap.from_list(
    "win_rate", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0f4a96", "#0e3d7e"]
)
DARK_CELL = 0.55
HEAD_TO_HEADS = (("greedy", "random"), ("monte-carlo", "greedy"), ("gardener", "monte-carlo"))


def cell_text(result: Record, self_play: bool) -> str:
    """Win rate, interval and draw rate for one grid cell."""
    low, high = result.interval
    who = "1st player " if self_play else ""
    draws = result.draws / result.games
    return f"{who}{result.win_rate:.0%}\n{low:.0%}–{high:.0%}\ndraws {draws:.0%}"


def matchup_chart(rows: list[Row]) -> Figure:
    """Each row agent's win rate against each column agent, as a shaded grid."""
    names = [DISPLAY_NAMES[agent] for agent in AGENT_NAMES]
    records = [[record(rows, agent, against) for against in AGENT_NAMES] for agent in AGENT_NAMES]
    rates = [[result.win_rate for result in line] for line in records]

    figure, axes = new_chart("How often the row agent beats the column agent (95% intervals)")
    figure.set_size_inches(*SLIDE_SIZE)
    axes.set_title(axes.get_title(loc="left"), loc="left", fontsize=20)
    axes.imshow(rates, cmap=WIN_RATE_RAMP, vmin=0, vmax=1)
    for y, line in enumerate(records):
        for x, result in enumerate(line):
            colour = "white" if result.win_rate > DARK_CELL else TEXT
            axes.text(
                x, y, cell_text(result, x == y), ha="center", va="center", color=colour, fontsize=13
            )
    axes.set_xticks(range(len(names)), names)
    axes.set_yticks(range(len(names)), names)
    axes.xaxis.tick_top()
    axes.tick_params(length=0, labelsize=15)
    axes.spines[:].set_visible(False)
    axes.set_xlabel("Opponent")
    axes.xaxis.set_label_position("top")
    axes.set_ylabel("Agent")
    return figure


def head_to_head_chart(rows: list[Row], agent: str, against: str) -> Figure:
    """One pairing for a slide: who won, who lost, how many draws, in big type."""
    result = record(rows, agent, against)
    labels = [f"{DISPLAY_NAMES[agent]} wins", f"{DISPLAY_NAMES[against]} wins", "Draw"]
    counts = [result.wins, result.losses, result.draws]
    shares = [count / result.games * 100 for count in counts]

    figure, axes = new_chart(
        f"{DISPLAY_NAMES[agent]} vs {DISPLAY_NAMES[against]}: {result.games} games"
    )
    figure.set_size_inches(*SLIDE_SIZE)
    axes.set_title(axes.get_title(loc="left"), loc="left", fontsize=32)
    axes.barh(labels, shares, height=0.6, color=[SERIES, SECOND_SERIES, DRAW])
    for y, (count, value) in enumerate(zip(counts, shares)):
        low, high = (bound * 100 for bound in wilson_interval(count, result.games))
        axes.errorbar(value, y, xerr=[[value - low], [high - value]], color=MUTED, capsize=6)
        axes.annotate(
            f"{value:.0f}%",
            (high, y),
            xytext=(12, 0),
            textcoords="offset points",
            va="center",
            fontsize=32,
            color=TEXT,
        )
    axes.invert_yaxis()
    axes.set_xlim(0, 115)
    axes.set_xticks(range(0, 101, 20))
    axes.tick_params(axis="y", labelsize=26, length=0)
    axes.tick_params(axis="x", labelsize=18)
    axes.grid(axis="x", color=GRID)
    axes.set_xlabel("Share of games (%), with 95% intervals", fontsize=18)
    return figure


def luck_or_skill_chart(rows: list[Row]) -> Figure:
    """The best agent's win rate against random, as one big number."""
    best = best_agent(rows)
    result = record(rows, best, "random")
    low, high = result.interval
    figure = Figure(figsize=SLIDE_SIZE, dpi=150)
    figure.text(
        0.5,
        0.82,
        "How often does a smart player beat a random one?",
        ha="center",
        fontsize=34,
        color=TEXT,
    )
    figure.text(
        0.5,
        0.48,
        f"{result.win_rate:.1%}",
        ha="center",
        va="center",
        fontsize=180,
        color=SERIES,
        fontweight="bold",
    )
    figure.text(
        0.5,
        0.2,
        f"{DISPLAY_NAMES[best]} vs Random, {result.games} games",
        ha="center",
        fontsize=28,
        color=TEXT,
    )
    figure.text(
        0.5, 0.11, f"95% interval {low:.0%} to {high:.0%}", ha="center", fontsize=24, color=MUTED
    )
    return figure


def mean_scores_chart(rows: list[Row]) -> Figure:
    """Mean score per agent, with random's 0.4 and the rulebook example's 14 for scale."""
    names = [DISPLAY_NAMES[agent] for agent in AGENT_NAMES]
    means = [sum(scores) / len(scores) for scores in (agent_scores(rows, a) for a in AGENT_NAMES)]

    figure, axes = new_chart("Mean score per machine, over all of each agent's games")
    figure.set_size_inches(*SLIDE_SIZE)
    axes.set_title(axes.get_title(loc="left"), loc="left", fontsize=24)
    axes.barh(names, means, height=0.6, color=SERIES)
    for y, mean in enumerate(means):
        axes.annotate(
            f"{mean:.1f}",
            (mean, y),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            fontsize=20,
            color=TEXT,
        )
    for value, label in (
        (RANDOM_MEAN_SCORE, "random vs random"),
        (RULEBOOK_SCORE, "rulebook example"),
    ):
        axes.axvline(value, color=MUTED, linestyle="--", linewidth=1)
        axes.annotate(
            f"{label}: {value}",
            (value, 1),
            xycoords=("data", "axes fraction"),
            xytext=(4, -16),
            textcoords="offset points",
            color=MUTED,
            fontsize=16,
        )
    axes.invert_yaxis()
    axes.tick_params(axis="y", labelsize=20, length=0)
    axes.tick_params(axis="x", labelsize=16)
    axes.grid(axis="x", color=GRID)
    axes.set_xlabel("Points", fontsize=18)
    return figure


def draw_tournament_charts(csv_path: Path, out_dir: Path) -> None:
    """Write the matchup grid, three head-to-heads, luck-or-skill and mean scores charts."""
    rows = load_rows(csv_path)
    with matplotlib.rc_context(STYLE):
        matchup_chart(rows).savefig(out_dir / "matchups.png")
        for agent, against in HEAD_TO_HEADS:
            head_to_head_chart(rows, agent, against).savefig(
                out_dir / f"head_to_head_{agent}_vs_{against}.png"
            )
        luck_or_skill_chart(rows).savefig(out_dir / "luck_or_skill.png")
        mean_scores_chart(rows).savefig(out_dir / "mean_scores.png")
