# Model fidelity: rules-v1 vs rules-v2

1,000 random-vs-random games per engine version, on the same seeds (0 to 999).
Percentages change in percentage points.

| Metric | rules-v1 | rules-v2 | Change |
| --- | ---: | ---: | ---: |
| Mean score per machine | 0.116 | 0.4 | +0.284 |
| Machines scoring 0 (%) | 89.8 | 70.9 | -19.0 |
| Draw rate (%) | 51.7 | 21.1 | -30.6 |
| Disconnected tiles per machine | 4.87 | 4.04 | -0.822 |
| Removed tiles (total in 1,000 games) | 0 | 1 | +1 |
| First-player win rate, decisive games (%) | 51.3 | 48.9 | -2.4 |

![Model fidelity changes the answer](fidelity.png)
