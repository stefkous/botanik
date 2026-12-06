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
