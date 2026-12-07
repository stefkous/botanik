# The detective

1,100 games on seeds 0 to 49, both seats, which took 1.1 minutes.

Best response per suspect, from the tournament grid (Monte Carlo left out): Random → The gardener, Rule-based → The gardener, Greedy → The gardener, The gardener → The gardener.

## Who it thought it was playing, at the end of round 5

| True opponent | Games | Guessed Random | Guessed Rule-based | Guessed Greedy | Guessed The gardener | Correct |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Random | 100 | 67 | 2 | 31 | 0 | 67.0% (95% CI 57.3% to 75.4%) |
| Rule-based | 100 | 0 | 100 | 0 | 0 | 100.0% (95% CI 96.3% to 100.0%) |
| Greedy | 100 | 6 | 0 | 94 | 0 | 94.0% (95% CI 87.5% to 97.2%) |
| The gardener | 100 | 0 | 0 | 0 | 100 | 100.0% (95% CI 96.3% to 100.0%) |
| The tidy gardener | 100 | 0 | 0 | 0 | 100 | unseen type |
| The specialist | 100 | 0 | 0 | 0 | 100 | unseen type |
| The spoiler | 100 | 0 | 0 | 0 | 100 | unseen type |

## Win rate per opponent

| Opponent | Detective | Oracle | Plain gardener | Detective games identical to the gardener's |
| --- | --- | --- | --- | ---: |
| Random | 99.0% (95% CI 94.6% to 99.8%) | 99.0% (95% CI 94.6% to 99.8%) | 99.0% (95% CI 94.6% to 99.8%) | 100 of 100 |
| Rule-based | 95.0% (95% CI 88.8% to 97.8%) | 95.0% (95% CI 88.8% to 97.8%) | 95.0% (95% CI 88.8% to 97.8%) | 100 of 100 |
| Greedy | 91.0% (95% CI 83.8% to 95.2%) | 91.0% (95% CI 83.8% to 95.2%) | 91.0% (95% CI 83.8% to 95.2%) | 100 of 100 |
| The gardener | 49.0% (95% CI 39.4% to 58.7%) | 49.0% (95% CI 39.4% to 58.7%) | 49.0% (95% CI 39.4% to 58.7%) | 100 of 100 |
| The tidy gardener | 45.0% (95% CI 35.6% to 54.8%) | n/a | 45.0% (95% CI 35.6% to 54.8%) | 100 of 100 |
| The specialist | 50.0% (95% CI 40.4% to 59.6%) | n/a | 50.0% (95% CI 40.4% to 59.6%) | 100 of 100 |
| The spoiler | 49.0% (95% CI 39.4% to 58.7%) | n/a | 49.0% (95% CI 39.4% to 58.7%) | 100 of 100 |

![The detective](detective.png)
