from collections import Counter
from pathlib import Path

import matplotlib
from matplotlib.figure import Figure

from analysis.charts import GRID, MUTED, SERIES, STYLE, TEXT
from analysis.extras_summary import NAMES
from analysis.summary import load_rows, share, wilson_interval
from analysis.tournament_charts import SLIDE_SIZE
from analysis.tournament_summary import Record, Row, record
from sim.detective import SUSPECTS
from sim.roster import VARIANT_NAMES

RESULTS_DIR = Path(__file__).parent / "results"
STRATEGIES_CSV = RESULTS_DIR / "strategies" / "games.csv"
EXTRAS_CSV = RESULTS_DIR / "extras" / "games.csv"
OPPONENTS = (*SUSPECTS, *VARIANT_NAMES)
ORACLE = "#f47230"
GARDENER = "#b4b4b4"
BAR_WIDTH = 0.27


def games_against(rows: list[Row], agent: str, against: str) -> list[Row]:
    """`agent`'s games against `against`."""
    return [row for row in rows if {row["p1_agent"], row["p2_agent"]} == {agent, against}]


def guesses(rows: list[Row], against: str) -> Counter[str]:
    """How often the detective guessed each suspect against `against`."""
    return Counter(row["guess"] for row in games_against(rows, "detective", against))


def gardener_record(seeds: int, against: str) -> Record:
    """The plain gardener against `against`, on the detective's seeds."""
    path = STRATEGIES_CSV if against in SUSPECTS else EXTRAS_CSV
    rows = [row for row in load_rows(path) if int(row["seed"]) < seeds]
    if against != "gardener":
        return record(rows, "gardener", against)
    # Self-play: both seats replay the one game, so each decisive game is one win, one loss.
    games = [row for row in rows if row["p1_agent"] == row["p2_agent"] == "gardener"]
    draws = sum(row["winner"] == "0" for row in games)
    decisive = len(games) - draws
    return Record(wins=decisive, draws=2 * draws, losses=decisive)


def same_as_gardener(rows: list[Row], seeds: int, against: str) -> int:
    """Detective games with exactly the same final scores as the plain gardener's game."""
    path = STRATEGIES_CSV if against in SUSPECTS else EXTRAS_CSV
    plain = {
        (row["seed"], row["p1_agent"], row["p1_score"], row["p2_score"])
        for row in load_rows(path)
        if {row["p1_agent"], row["p2_agent"]} == {"gardener", against} and int(row["seed"]) < seeds
    }
    return sum(
        (
            row["seed"],
            "gardener" if row["p1_agent"] == "detective" else row["p1_agent"],
            row["p1_score"],
            row["p2_score"],
        )
        in plain
        for row in games_against(rows, "detective", against)
    )


def write_detective_summary(
    csv_path: Path, out_dir: Path, responses: dict[str, str], seconds: float
) -> None:
    """Write detective.md: best responses, identification at round 5, win rates."""
    rows = load_rows(csv_path)
    seeds = len({row["seed"] for row in rows})
    lines = [
        "# The detective",
        "",
        (
            f"{len(rows):,} games on seeds 0 to {seeds - 1}, both seats, which took "
            f"{seconds / 60:.1f} minutes."
        ),
        "",
        "Best response per suspect, from the tournament grid (Monte Carlo left out): "
        + ", ".join(f"{NAMES[s]} → {NAMES[r]}" for s, r in responses.items())
        + ".",
        "",
        "## Who it thought it was playing, at the end of round 5",
        "",
        "| True opponent | Games | "
        + " | ".join(f"Guessed {NAMES[s]}" for s in SUSPECTS)
        + " | Correct |",
        "| --- | ---: |" + " ---: |" * len(SUSPECTS) + " --- |",
    ]
    for against in OPPONENTS:
        counts = guesses(rows, against)
        games = sum(counts.values())
        correct = share(counts[against], games) if against in SUSPECTS else "unseen type"
        cells = " | ".join(str(counts[s]) for s in SUSPECTS)
        lines.append(f"| {NAMES[against]} | {games} | {cells} | {correct} |")
    lines += [
        "",
        "## Win rate per opponent",
        "",
        (
            "| Opponent | Detective | Oracle | Plain gardener | Detective games identical to"
            " the gardener's |"
        ),
        "| --- | --- | --- | --- | ---: |",
    ]
    for against in OPPONENTS:
        detective = record(rows, "detective", against)
        oracle = record(rows, "oracle", against) if against in SUSPECTS else None
        plain = gardener_record(seeds, against)
        lines.append(
            f"| {NAMES[against]} | {share(detective.wins, detective.games)} "
            f"| {share(oracle.wins, oracle.games) if oracle else 'n/a'} "
            f"| {share(plain.wins, plain.games)} "
            f"| {same_as_gardener(rows, seeds, against)} of {detective.games} |"
        )
    lines += ["", "![The detective](detective.png)", ""]
    (out_dir / "detective.md").write_text("\n".join(lines))


def draw_detective_chart(csv_path: Path, out_dir: Path) -> None:
    """Write detective.png: identification accuracy (left) and win rates (right)."""
    rows = load_rows(csv_path)
    seeds = len({row["seed"] for row in rows})
    with matplotlib.rc_context(STYLE):
        detective_chart(rows, seeds).savefig(out_dir / "detective.png")


def detective_chart(rows: list[Row], seeds: int) -> Figure:
    """Two panels: how often it guessed right by round 5, and how often it won."""
    figure = Figure(figsize=SLIDE_SIZE, dpi=150, layout="constrained")
    guess_axes, win_axes = figure.subplots(1, 2, width_ratios=(1, 1.6))
    figure.suptitle(
        "The detective: who is my opponent, and does knowing help?",
        fontsize=26,
        x=0.01,
        ha="left",
        color=TEXT,
    )
    identification_panel(guess_axes, rows)
    win_panel(win_axes, rows, seeds)
    return figure


def identification_panel(axes, rows: list[Row]) -> None:
    """Share of games where the round-5 guess was the true type."""
    names = [NAMES[s] for s in SUSPECTS]
    counts = [guesses(rows, s) for s in SUSPECTS]
    totals = [sum(c.values()) for c in counts]
    rates = [c[s] / t * 100 for c, s, t in zip(counts, SUSPECTS, totals)]
    intervals = [wilson_interval(c[s], t) for c, s, t in zip(counts, SUSPECTS, totals)]
    errors = [
        [max(0.0, rate - low * 100) for rate, (low, _) in zip(rates, intervals)],
        [max(0.0, high * 100 - rate) for rate, (_, high) in zip(rates, intervals)],
    ]
    axes.barh(names, rates, height=0.6, color=SERIES, xerr=errors, ecolor=MUTED, capsize=4)
    for y, (rate, (_, high)) in enumerate(zip(rates, intervals)):
        axes.annotate(
            f"{rate:.3g}%",
            (high * 100, y),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=16,
            color=TEXT,
        )
    axes.set_title("Guessed right after round 5", loc="left", fontsize=18)
    axes.invert_yaxis()
    axes.set_xlim(0, 125)
    axes.set_xticks(range(0, 101, 25))
    axes.tick_params(axis="y", labelsize=15, length=0)
    axes.spines[["top", "right"]].set_visible(False)
    axes.grid(axis="x", color=GRID)
    axes.set_xlabel("Games (%)", fontsize=14)


def win_panel(axes, rows: list[Row], seeds: int) -> None:
    """Win rate per opponent: plain gardener, detective, oracle."""
    xs = range(len(OPPONENTS))
    series = (
        ("Plain gardener", GARDENER, [gardener_record(seeds, o) for o in OPPONENTS]),
        ("Detective", SERIES, [record(rows, "detective", o) for o in OPPONENTS]),
        (
            "Oracle",
            ORACLE,
            [record(rows, "oracle", o) if o in SUSPECTS else None for o in OPPONENTS],
        ),
    )
    for index, (label, colour, results) in enumerate(series):
        positions = [x + (index - 1) * BAR_WIDTH for x in xs]
        kept = [(x, r) for x, r in zip(positions, results) if r is not None]
        rates = [r.win_rate * 100 for _, r in kept]
        errors = [
            [max(0.0, rate - r.interval[0] * 100) for rate, (_, r) in zip(rates, kept)],
            [max(0.0, r.interval[1] * 100 - rate) for rate, (_, r) in zip(rates, kept)],
        ]
        axes.bar(
            [x for x, _ in kept],
            rates,
            width=BAR_WIDTH * 0.9,
            color=colour,
            label=label,
            yerr=errors,
            ecolor=MUTED,
            capsize=2,
        )
    axes.set_title("Games won (%), with 95% intervals", loc="left", fontsize=18)
    axes.set_xticks(
        list(xs),
        [NAMES[o].removeprefix("The ").capitalize() for o in OPPONENTS],
        fontsize=13,
        rotation=20,
    )
    axes.set_ylim(0, 105)
    axes.tick_params(axis="x", length=0)
    axes.spines[["top", "right"]].set_visible(False)
    axes.grid(axis="y", color=GRID)
    axes.legend(frameon=False, fontsize=13, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
