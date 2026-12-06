# Extra experiments

2,480 games on the full rules (rules-v2), which took 7.6 minutes.

## Findings

**1. Smarter rollouts match Monte Carlo, in half the time.**

- **The finding:** smart Monte Carlo beats the tournament's Monte Carlo 52.5% (95% CI 37.5% to
  67.1%), but beats the gardener only 15.0% (7.1% to 29.1%) (40 games each, so wide intervals).
- **The likely cause:** shorter, rule-based rollouts on only 5 moves cost about 20 s per game,
  against about 34 s, without losing strength. They still don't see far enough to compete with
  the gardener's long-term plan.
- **What it means:** a smarter simulation isn't automatically a smarter player. The hand-written
  strategy still wins.

**2. The tidy gardener scores more: connecting first saves about 5 tiles a game.**

- **The finding:** 14.8 points against the gardener's 13.1. Its machines have 16.0 connected tiles
  against 10.8, and 1.8 disconnected against 6.6. It beats rule-based 98% and greedy 98% (the
  gardener: 95% and 93%). Against the gardener it wins 55.0% (48.1% to 61.7%).
- **The likely cause:** tiles placed next to their colour but cut off from the Source are dropped
  at scoring.
- **What it means:** putting colour before connection (decision 28) costs points. The head-to-head
  edge is just short of clear, since the interval includes 50%.

**3. Fixing colours early, or spoiling, changes nothing.**

- **The finding:** the specialist scores 13.1 and wins 48.0% against the gardener. The spoiler wins
  49.5%. 595 of its 600 games against the other opponents are identical to the gardener's, though
  it causes more removals (27 against 17 in 800 games).
- **The likely cause:** the gardener's target colours rarely drift after round 2. A tile with no
  legal spot left in the opponent's machine is rare before the last rounds.
- **What it means:** neither idea is worth adding.

**4. The detective recognises most opponents within 5 rounds.**

- **The finding:** correct after round 5 for rule-based 100%, the gardener 100%, greedy 94% (87.5%
  to 97.2%), and random only 67% (57.3% to 75.4%). It took random for greedy 31% of the time. All
  three unseen variants were guessed as the gardener in 100% of games.
- **The likely cause:** not yet verified. When no move scores straight away, greedy breaks ties at
  random, so the two look alike.
- **What it means:** play style is readable from a few rounds of moves.

**5. Knowing your opponent doesn't help when one strategy beats everyone.**

- **The finding:** the best response to all four suspects is the gardener. So the detective, the
  oracle and the plain gardener play the same games (700 of 700 identical) and have the same win
  rates.
- **What it means:** the best agent doesn't depend on the opponent, which confirms the tournament.
  Opponent modelling would only pay off in a game with no dominant strategy. The detective's
  suspects didn't include the tidy gardener, which scores more. With it in the grid, the best
  response could differ.

## Smart Monte Carlo

10 rule-based rollouts per move, only the 5 best moves by greedy, each rollout
stopped after the current round plus 3 more.

| Against | Games | Wins | Draws | Win rate |
| --- | ---: | ---: | ---: | --- |
| Monte Carlo | 40 | 21 | 0 | 52.5% (95% CI 37.5% to 67.1%) |
| The gardener | 40 | 6 | 0 | 15.0% (95% CI 7.1% to 29.1%) |

![Smart Monte Carlo](smart_monte_carlo.png)

## Gardener variants

Win rate per opponent (95% Wilson interval). The plain gardener's numbers are its
tournament games on the same seeds; its row against itself is the first player's rate.

| Agent | vs Random | vs Rule-based | vs Greedy | vs The gardener |
| --- | --- | --- | --- | --- |
| The gardener | 99.5% (95% CI 97.2% to 99.9%) | 95.0% (95% CI 91.0% to 97.3%) | 93.0% (95% CI 88.6% to 95.8%) | 48.0% (95% CI 41.2% to 54.9%) |
| The tidy gardener | 99.5% (95% CI 97.2% to 99.9%) | 98.0% (95% CI 95.0% to 99.2%) | 98.0% (95% CI 95.0% to 99.2%) | 55.0% (95% CI 48.1% to 61.7%) |
| The specialist | 99.5% (95% CI 97.2% to 99.9%) | 93.5% (95% CI 89.2% to 96.2%) | 94.5% (95% CI 90.4% to 96.9%) | 48.0% (95% CI 41.2% to 54.9%) |
| The spoiler | 99.5% (95% CI 97.2% to 99.9%) | 95.0% (95% CI 91.0% to 97.3%) | 93.0% (95% CI 88.6% to 95.8%) | 49.5% (95% CI 42.6% to 56.4%) |

![Gardener variants](gardener_variants.png)

## Machines (against random, rule-based, greedy and the gardener)

| Agent | Mean score | Connected tiles | Disconnected tiles | Removed tiles (games) |
| --- | ---: | ---: | ---: | ---: |
| The gardener | 13.1 | 10.8 | 6.6 | 17 (800) |
| The tidy gardener | 14.8 | 16.0 | 1.8 | 27 (800) |
| The specialist | 13.1 | 10.7 | 7.0 | 16 (800) |
| The spoiler | 13.3 | 10.8 | 6.9 | 27 (800) |

The detective (opponent modelling) has its own report: [detective.md](detective.md).
