import argparse
import csv
import logging
import os
import time
from dataclasses import dataclass
from functools import partial
from multiprocessing import Pool

from analysis.detective_report import draw_detective_chart, write_detective_summary
from analysis.experiment import RESULTS_DIR, to_row
from analysis.summary import load_rows
from analysis.tournament import TOURNAMENT_COLUMNS, quiet_engine
from analysis.tournament_summary import Row, record
from botanik.config import PlayerID
from sim.agents import Agent
from sim.board_view import opponent
from sim.detective import SUSPECTS, DetectiveAgent
from sim.roster import AGENT_NAMES, VARIANT_NAMES, make_agent
from sim.runner import play_game

logger = logging.getLogger(__name__)

OUT_DIR = RESULTS_DIR / "extras"
STRATEGIES_CSV = RESULTS_DIR / "strategies" / "games.csv"
DETECTIVE_COLUMNS = [*TOURNAMENT_COLUMNS, "guess"]
LEFT_OUT = "monte-carlo"
NO_ROLLOUTS = 0
SEATS: tuple[PlayerID, PlayerID] = (1, 2)


def response_rate(rows: list[Row], suspect: str, agent: str) -> float:
    """How well `agent` does against `suspect`; self-play counts as (1 − draws) / 2."""
    result = record(rows, agent, suspect)
    if agent == suspect:
        return (1 - result.draws / result.games) / 2
    return result.win_rate


def best_responses(rows: list[Row]) -> dict[str, str]:
    """For each suspect, the tournament agent that beat it most often (Monte Carlo left out)."""
    candidates = [agent for agent in AGENT_NAMES if agent != LEFT_OUT]
    return {
        suspect: max(candidates, key=partial(response_rate, rows, suspect)) for suspect in SUSPECTS
    }


@dataclass(frozen=True)
class DetectiveJob:
    """One game: the detective (or the oracle) in `seat` against `opponent`."""

    opponent: str
    seed: int
    seat: PlayerID
    oracle: bool
    responses: tuple[tuple[str, str], ...]


def play_detective(job: DetectiveJob) -> dict[str, int | str]:
    """Play one game and return its CSV row, with the detective's round-5 guess."""
    name = "oracle" if job.oracle else "detective"
    detective = DetectiveAgent(
        seed=job.seed,
        player_id=job.seat,
        responses=dict(job.responses),
        true_type=job.opponent if job.oracle else None,
    )
    them = opponent(job.seat)
    agents: dict[PlayerID, Agent] = {
        job.seat: detective,
        them: make_agent(job.opponent, job.seed, them, NO_ROLLOUTS),
    }
    result = play_game(job.seed, agents)
    names = {job.seat: name, them: job.opponent}
    return {
        "p1_agent": names[1],
        "p2_agent": names[2],
        **to_row(result),
        "guess": detective.guess or "",
    }


def detective_jobs(seeds: int, responses: dict[str, str]) -> list[DetectiveJob]:
    """The detective against all 7 opponents, and the oracle against the 4 suspects."""
    pairs = tuple(sorted(responses.items()))
    opponents = [*SUSPECTS, *VARIANT_NAMES]
    return [
        DetectiveJob(opponent=name, seed=seed, seat=seat, oracle=oracle, responses=pairs)
        for oracle, names in ((False, opponents), (True, list(SUSPECTS)))
        for name in names
        for seed in range(seeds)
        for seat in SEATS
    ]


def row_order(row: dict[str, int | str]) -> tuple[str, str, int]:
    """Sort key for CSV rows: pairing, then seed."""
    return str(row["p1_agent"]), str(row["p2_agent"]), int(row["seed"])


def main() -> None:
    """Play the detective and oracle games, then write the CSV, summary and chart."""
    parser = argparse.ArgumentParser(description="The detective: opponent modelling")
    parser.add_argument("--seeds", type=int, default=50)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    quiet_engine()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "detective.csv"

    responses = best_responses(load_rows(STRATEGIES_CSV))
    logger.info("Best responses from the tournament grid: %s", responses)
    jobs = detective_jobs(args.seeds, responses)
    start = time.perf_counter()
    with Pool(args.workers, initializer=quiet_engine) as pool:
        rows = sorted(pool.imap_unordered(play_detective, jobs), key=row_order)
    played = time.perf_counter() - start
    with csv_path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=DETECTIVE_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    write_detective_summary(csv_path, OUT_DIR, responses, played)
    draw_detective_chart(csv_path, OUT_DIR)
    logger.info("%d games took %.1f min. Results in %s", len(rows), played / 60, OUT_DIR)


if __name__ == "__main__":
    main()
