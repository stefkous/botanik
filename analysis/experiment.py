import argparse
import csv
import logging
import time
from pathlib import Path

from analysis.charts import draw_charts
from analysis.summary import write_summary
from sim.agents import random_agents
from sim.runner import GameResult, play_game

logger = logging.getLogger(__name__)

RESULTS_DIR = Path(__file__).parent / "results"
PLAYER_FIELDS = ("score", "machine_tiles", "connected_tiles", "disconnected")
COLUMNS = [
    "seed", "first_player", "winner", "removed",
    *[f"p{player_id}_{name}" for player_id in (1, 2) for name in PLAYER_FIELDS],
]


def to_row(result: GameResult) -> dict[str, int]:
    """Flatten one game into a CSV row. A `winner` of 0 means a draw."""
    row: dict[str, int] = {
        "seed": result.seed,
        "first_player": result.first_player,
        "winner": result.winner or 0,
        "removed": result.removed,
    }
    for player_id, player in enumerate(result.players, start=1):
        for name in PLAYER_FIELDS:
            row[f"p{player_id}_{name}"] = getattr(player, name)
    return row


def run_games(games: int) -> list[GameResult]:
    """Play random-vs-random games on seeds 0 to games - 1."""
    results = []
    for seed in range(games):
        results.append(play_game(seed, random_agents(seed)))
        if (seed + 1) % 100 == 0:
            logger.info("%d/%d games played", seed + 1, games)
    return results


def write_csv(results: list[GameResult], path: Path) -> None:
    """Write one row per game."""
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(to_row(result) for result in results)


def main() -> None:
    """Run the experiment and write the CSV, summary and charts for one label."""
    parser = argparse.ArgumentParser(description="Random-vs-random Botanik games")
    parser.add_argument("label", help="results folder name, e.g. rules-v1")
    parser.add_argument("--games", type=int, default=1000)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    logging.getLogger("botanik").setLevel(logging.WARNING)

    out_dir = RESULTS_DIR / args.label
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "games.csv"

    start = time.perf_counter()
    write_csv(run_games(args.games), csv_path)
    played = time.perf_counter() - start
    write_summary(csv_path, out_dir / "summary.md", args.label)
    draw_charts(csv_path, out_dir, args.label)
    total = time.perf_counter() - start

    logger.info("Games took %.1f s, everything %.1f s. Results in %s", played, total, out_dir)


if __name__ == "__main__":
    main()
