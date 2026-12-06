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
- Rerun a label only on its own engine version: rules-v1 results came from the tag `sim-rules-v1`.

To compare two runs (writes `results/fidelity.md`, the six-panel `results/fidelity.png`, and a
three-panel `results/fidelity_slide.png` for the talk):

```sh
poetry run python -m analysis.fidelity rules-v1 rules-v2
```

Output:

| File | What it is |
| --- | --- |
| `games.csv` | One row per game: seed, first player, winner (0 = draw), removed tiles, and per player the score, machine tiles, tiles connected to the Source, and disconnected tiles |
| `summary.md` | Findings (from `analysis/findings/<label>.md`, or a note that none are written yet), score distribution, share of machines scoring 0, outcome rates with 95% intervals, mean tile counts |
| `scores.png`, `outcomes.png` | The two charts |

To interpret a run, write `analysis/findings/<label>.md` and rerun: it becomes the Findings section.

## Strategy tournament

Five agents (random, rule-based, greedy, Monte Carlo, the gardener) each play every agent,
themselves included, on the same seeds with the seats swapped. Each agent's strategy is
described in plain English in its docstring under `sim/`.

```sh
poetry run python -m analysis.tournament                 # about 27 minutes on 10 cores
poetry run python -m analysis.tournament --seeds 2 --slow-seeds 1 --rollouts 1   # quick check
```

- `--seeds`: seeds per pairing (default 100, so 200 games). `--slow-seeds`: the same for
  Monte Carlo pairings (default 50). `--rollouts`: Monte Carlo rollouts per move (default 4).
- Results go to `analysis/results/strategies/`: `games.csv` (the schema above with `p1_agent`
  and `p2_agent` in front), `summary.md`, the matchup grid `matchups.png`, three
  `head_to_head_*.png` slide charts, `luck_or_skill.png` and `mean_scores.png`.
- Findings come from `analysis/findings/strategies.md`.

## Extras

Smart Monte Carlo, three gardener variants (tidy, specialist, spoiler) and the detective.
Decisions 35 to 44 in [decisions.md](decisions.md); results in `analysis/results/extras/`.

```sh
poetry run python -m analysis.extras      # smart Monte Carlo and the variants, about 8 minutes
poetry run python -m analysis.detective   # the detective and the oracle, about 1 minute
```

The detective's best responses come from `results/strategies/games.csv`, so run the tournament
first. Findings come from `analysis/findings/extras.md`.

Tests for the runner and the agents: `poetry run pytest sim/tests`.
