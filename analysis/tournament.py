import argparse
import csv
import logging
import os
import time
from dataclasses import dataclass
from itertools import combinations_with_replacement
from multiprocessing import Pool
from pathlib import Path

from analysis.columns import COLUMNS
from analysis.experiment import RESULTS_DIR, to_row
from analysis.tournament_charts import draw_tournament_charts
from analysis.tournament_summary import write_tournament_summary
from sim.roster import AGENT_NAMES, make_agent
from sim.runner import play_game

logger = logging.getLogger(__name__)

TOURNAMENT_COLUMNS = ["p1_agent", "p2_agent", *COLUMNS]
OUT_DIR = RESULTS_DIR / "strategies"
SLOW_AGENT = "monte-carlo"
PROGRESS_EVERY = 100


@dataclass(frozen=True)
class Job:
    """One game to play: who sits in each seat, on which seed."""

    p1_agent: str
    p2_agent: str
    seed: int
    rollouts: int


def pairing_jobs(first: str, second: str, seeds: int, rollouts: int) -> list[Job]:
    """Each seed twice with the seats swapped, so each agent goes first once per seed.

    Self-play with swapped seats would replay the identical game, so it uses
    twice as many seeds instead, one game each.
    """
    if first == second:
        return [Job(first, first, seed, rollouts) for seed in range(2 * seeds)]
    return [
        job
        for seed in range(seeds)
        for job in (Job(first, second, seed, rollouts), Job(second, first, seed, rollouts))
    ]


def all_jobs(seeds: int, slow_seeds: int, rollouts: int) -> list[Job]:
    """Every pairing, self-play included. Monte Carlo games come first so they start early."""
    jobs = [
        job
        for first, second in combinations_with_replacement(AGENT_NAMES, 2)
        for job in pairing_jobs(
            first,
            second,
            slow_seeds if SLOW_AGENT in (first, second) else seeds,
            rollouts,
        )
    ]
    return sorted(jobs, key=is_fast)


def is_fast(job: Job) -> bool:
    """False for a game with Monte Carlo in it, so sorting puts those first."""
    return SLOW_AGENT not in (job.p1_agent, job.p2_agent)


def row_order(row: dict[str, int | str]) -> tuple[str, str, int]:
    """Sort key for CSV rows: pairing, then seed."""
    return str(row["p1_agent"]), str(row["p2_agent"]), int(row["seed"])


def quiet_engine() -> None:
    """Keep the engine's per-game INFO logs out of the worker processes."""
    logging.getLogger("botanik").setLevel(logging.WARNING)


def play_job(job: Job) -> dict[str, int | str]:
    """Play one game and return its CSV row."""
    agents = {
        1: make_agent(job.p1_agent, job.seed, 1, job.rollouts),
        2: make_agent(job.p2_agent, job.seed, 2, job.rollouts),
    }
    result = play_game(job.seed, agents)
    return {"p1_agent": job.p1_agent, "p2_agent": job.p2_agent, **to_row(result)}


def run_jobs(jobs: list[Job], workers: int) -> list[dict[str, int | str]]:
    """Play every job in parallel. Rows come back sorted, so the order never depends on timing."""
    rows = []
    with Pool(workers, initializer=quiet_engine) as pool:
        for done, row in enumerate(pool.imap_unordered(play_job, jobs), start=1):
            rows.append(row)
            if done % PROGRESS_EVERY == 0:
                logger.info("%d/%d games played", done, len(jobs))
    return sorted(rows, key=row_order)


def write_rows(rows: list[dict[str, int | str]], path: Path) -> None:
    """Write one row per game."""
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=TOURNAMENT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """Play the tournament and write the CSV, summary and charts."""
    parser = argparse.ArgumentParser(description="Every Botanik agent against every agent")
    parser.add_argument("--seeds", type=int, default=100, help="seeds per pairing")
    parser.add_argument("--slow-seeds", type=int, default=50, help="seeds per Monte Carlo pairing")
    parser.add_argument("--rollouts", type=int, default=4, help="Monte Carlo rollouts per move")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    quiet_engine()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "games.csv"

    jobs = all_jobs(args.seeds, args.slow_seeds, args.rollouts)
    logger.info("%d games, %d rollouts per Monte Carlo move", len(jobs), args.rollouts)
    start = time.perf_counter()
    write_rows(run_jobs(jobs, args.workers), csv_path)
    played = time.perf_counter() - start

    write_tournament_summary(csv_path, OUT_DIR / "summary.md", args.rollouts, played)
    draw_tournament_charts(csv_path, OUT_DIR)
    logger.info("Games took %.1f min. Results in %s", played / 60, OUT_DIR)


if __name__ == "__main__":
    main()
