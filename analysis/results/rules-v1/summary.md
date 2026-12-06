# Random vs random: rules-v1

1,000 games on seeds 0 to 999. Both players pick uniformly from their legal moves.

## Findings

- **The finding:** 90% of machines score 0, which is also why 51.7% of games are draws.
- **The likely cause:** rule 1 alone doesn't force pipes to line up.
- **What it means:** random play on this engine version tells us very little about the real game.
  The rules-v2 rerun will show how much the full pipe rules change this.

## Scores (2,000 machines)

| Mean | Std dev | Min | Q1 | Median | Q3 | Max |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.12 | 0.38 | 0 | 0 | 0 | 0 | 5 |

Machines scoring 0: 89.8% (1,797 of 2,000).

![Score distribution](scores.png)

## Outcomes

Shares are out of all games, draws included. Intervals are 95% Wilson score intervals.

| Outcome | Games | Share |
| --- | ---: | --- |
| First player wins | 248 | 24.8% (95% CI 22.2% to 27.6%) |
| Second player wins | 235 | 23.5% (95% CI 21.0% to 26.2%) |
| Draw | 517 | 51.7% (95% CI 48.6% to 54.8%) |

First-player win rate among decisive games only: 51.3% (95% CI 46.9% to 55.8%) (248 of 483).

![Outcomes](outcomes.png)

## Tiles (mean per machine)

| In machine | Connected to Source | Disconnected | Removed (per game) |
| ---: | ---: | ---: | ---: |
| 5.3 | 0.4 | 4.9 | 0.00 |
