# Analysis

Random-vs-random simulations of Botanik. Decisions behind them: [decisions.md](decisions.md).

## How to run

From the project root:

```sh
poetry install --with analysis              # once: adds matplotlib
poetry run python -m analysis.experiment rules-v1
```

- The first argument is the label. Results go to `analysis/results/<label>/`.
- `--games N` plays seeds 0 to N−1 (default 1,000).
- Same label + same engine = same results: every game is seeded.

Output:

| File | What it is |
| --- | --- |
| `games.csv` | One row per game: seed, first player, winner (0 = draw), removed tiles, and per player the score, machine tiles, tiles connected to the Source, and disconnected tiles |
| `summary.md` | Findings (from `analysis/findings/<label>.md`, or a note that none are written yet), score distribution, share of machines scoring 0, outcome rates with 95% intervals, mean tile counts |
| `scores.png`, `outcomes.png` | The two charts |

To interpret a run, write `analysis/findings/<label>.md` and rerun: it becomes the Findings section.

Tests for the runner: `poetry run pytest sim/tests`.
