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
