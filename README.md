# Botanik

A digital version of the board game **Botanik**: a rules engine in Python, plus simulations that
play thousands of games to find out what wins.

Built to get better at coding, and for a tech talk on 9 December 2026.

## Try it (2 minutes)

1. `poetry install --with analysis`
2. `poetry run pytest -q` (all tests should pass)
3. `poetry run python -m analysis.experiment rules-v2` (plays 1,000 games in about 10 seconds)

Results land in `analysis/results/rules-v2/`. Open `summary.md` there.

## What's inside

| Folder | What it is |
| --- | --- |
| `src/botanik/` | The rules engine: tiles, board, machines, legal moves, scoring |
| `tests/` | Tests for the rules, including illegal moves being refused |
| `sim/` | Plays a full game between two agents for a seed. So far: a random agent |
| `analysis/` | Runs experiments and writes a CSV, a summary, charts and findings. [How to run](analysis/README.md) |
| `docs/` | [Roadmap](docs/roadmap.md) and [decision log](docs/decisions.md) |

## What we've found so far

1,000 random-vs-random games per engine version, on the same seeds:

| | Adjacent only (`rules-v1`) | Full pipe rules (`rules-v2`) |
| --- | ---: | ---: |
| Machines scoring 0 | 89.8% | 70.9% |
| Draws | 51.7% | 21.1% |
| Mean score per machine | 0.12 | 0.40 |

- **The rules you model change the answer.** Simplified rules made most games 0–0 draws.
- **No evidence of a first-player advantage** with random play (48.9% of decisive games).
- Details: [rules-v2 summary](analysis/results/rules-v2/summary.md) and
  [v1 vs v2 comparison](analysis/results/fidelity.md).

## How it's built

- **Same seed, same game.** Every game is reproducible.
- **States never change.** A move returns a new state; the old one is untouched.
- **Rules live in functions**, not in the data classes.
- **Python 3.12, standard library only** for the engine. matplotlib is used for the charts only.

## Next

Smarter agents (greedy, then heuristic), and a strategy comparison.
