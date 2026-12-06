# Random vs random: rules-v2

1,000 games on seeds 0 to 999. Both players pick uniformly from their legal moves.

## Findings

**1. The pipe rules make random games more decisive.**

- **The finding:** draws fall from 51.7% to 21.1%, and machines scoring 0 from 89.8% to 70.9%.
- **The likely cause:** rules 2 and 3 refuse placements that cut off a pipe, so more tiles stay
  connected to the Source (1.3 per machine, up from 0.4).
- **What it means:** the engine version changes the headline numbers. Only results on the full
  rules say anything about the real game.

**2. Still no evidence of a first-player advantage.**

- **The finding:** among decisive games, the first player wins 48.9% (95% CI 45.4% to 52.4%),
  against 51.3% on rules-v1. Both intervals include 50%.
- **The likely cause:** the round starter alternates every round, so over 20 rounds neither
  player gets more turns as the starter.
- **What it means:** any first-player edge would have to come from strategy, which the greedy and
  heuristic agents will test.

**3. Removing tiles almost never happens with random play.**

- **The finding:** 1 removal in 1,000 games (seed 355).
- **The likely cause:** a tile only has nowhere to go when every free spot blocks a pipe or would
  close the network. Random machines stay small and open.
- **What it means:** the removal rule barely affects these results. Smarter agents that build
  bigger, tighter machines may hit it more often.

## Scores (2,000 machines)

| Mean | Std dev | Min | Q1 | Median | Q3 | Max |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.40 | 0.77 | 0 | 0 | 0 | 1 | 6 |

Machines scoring 0: 70.9% (1,417 of 2,000).

![Score distribution](scores.png)

## Outcomes

Shares are out of all games, draws included. Intervals are 95% Wilson score intervals.

| Outcome | Games | Share |
| --- | ---: | --- |
| First player wins | 386 | 38.6% (95% CI 35.6% to 41.7%) |
| Second player wins | 403 | 40.3% (95% CI 37.3% to 43.4%) |
| Draw | 211 | 21.1% (95% CI 18.7% to 23.7%) |

First-player win rate among decisive games only: 48.9% (95% CI 45.4% to 52.4%) (386 of 789).

![Outcomes](outcomes.png)

## Tiles (mean per machine)

| In machine | Connected to Source | Disconnected |
| ---: | ---: | ---: |
| 5.3 | 1.3 | 4.0 |

Removed tiles: 1 in 1,000 games.
