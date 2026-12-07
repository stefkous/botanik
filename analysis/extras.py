import argparse
import logging
import os
import time

from analysis.experiment import RESULTS_DIR
from analysis.extras_charts import draw_extras_charts
from analysis.extras_summary import write_extras_summary
from analysis.tournament import Job, pairing_jobs, quiet_engine, run_jobs, write_rows
from sim.roster import VARIANT_NAMES

logger = logging.getLogger(__name__)

OUT_DIR = RESULTS_DIR / "extras"
STRATEGIES_CSV = RESULTS_DIR / "strategies" / "games.csv"
VARIANT_OPPONENTS = ("random", "rule-based", "greedy", "gardener")
SMART_OPPONENTS = ("monte-carlo", "gardener")
TOURNAMENT_ROLLOUTS = 4


def has_monte_carlo(job: Job) -> bool:
    """True for a game with either Monte Carlo agent in it."""
    return "monte-carlo" in job.p1_agent or "monte-carlo" in job.p2_agent


def extras_jobs(variant_seeds: int, smart_seeds: int) -> list[Job]:
    """The gardener variants against 4 opponents, and smart Monte Carlo against 2.

    Monte Carlo games come first so the slow ones start early.
    """
    jobs = [
        job
        for variant in VARIANT_NAMES
        for opponent in VARIANT_OPPONENTS
        for job in pairing_jobs(variant, opponent, variant_seeds, TOURNAMENT_ROLLOUTS)
    ] + [
        job
        for opponent in SMART_OPPONENTS
        for job in pairing_jobs("smart-monte-carlo", opponent, smart_seeds, TOURNAMENT_ROLLOUTS)
    ]
    return sorted(jobs, key=has_monte_carlo, reverse=True)


def main() -> None:
    """Play the extra experiments and write the CSV, summary and charts."""
    parser = argparse.ArgumentParser(description="Gardener variants and smart Monte Carlo")
    parser.add_argument("--seeds", type=int, default=100, help="seeds per variant pairing")
    parser.add_argument("--smart-seeds", type=int, default=20, help="seeds per smart MC pairing")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    quiet_engine()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "games.csv"

    jobs = extras_jobs(args.seeds, args.smart_seeds)
    logger.info("%d games", len(jobs))
    start = time.perf_counter()
    write_rows(run_jobs(jobs, args.workers), csv_path)
    played = time.perf_counter() - start

    write_extras_summary(csv_path, STRATEGIES_CSV, OUT_DIR / "summary.md", played)
    draw_extras_charts(csv_path, STRATEGIES_CSV, OUT_DIR)
    logger.info("Games took %.1f min. Results in %s", played / 60, OUT_DIR)


if __name__ == "__main__":
    main()
