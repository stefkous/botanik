# Strategy tournament

2,500 games on the full rules (rules-v2). Every agent plays every agent, itself included, on the same seeds, with the seats swapped. Monte Carlo uses 4 rollouts per move. The games took 43.3 minutes.

## Findings

**1. The gardener wins every matchup.**

- **The finding:** it beats random 99.5% (95% CI 97.2% to 99.9%), rule-based 95%, greedy 93% and
  Monte Carlo 93% (86% to 97%), and averages 13.2 points per machine.
- **The likely cause:** it keeps the most tiles connected to the Source (10.8 per machine), and
  its rules aim at colour groups and flowers, the two ways to score.
- **What it means:** the best agent does not depend on the opponent: the gardener wins against
  all four. The order below it does: Monte Carlo beats greedy 83%, greedy beats rule-based 64%,
  but rule-based and Monte Carlo are level (46%, CI 37% to 56%).

**2. Skill beats luck almost every time.**

- **The finding:** every smart agent beats random in at least 88% of games, and three of the four
  win 99–100%.
- **The likely cause:** random play keeps 1.2 tiles per machine connected and scores 0.4 points
  on average.
- **What it means:** Botanik is a game of skill. A smart player beats a random one 99.5% of the
  time.

**3. Looking one move ahead isn't enough.**

- **The finding:** greedy scores the least of the smart agents (2.6 points) and loses to Monte
  Carlo 83% of the time. Monte Carlo scores 5.8.
- **The likely cause:** most moves score nothing straight away, so greedy often has to break ties
  at random. Its machines end with 2.5 of their 5.7 tiles cut off from the Source.
- **What it means:** planning ahead pays. Still, the hand-written rules beat a look-ahead that
  plays out 4 random games per move.

**4. Smarter play makes the removal rule matter.**

- **The finding:** 54 tiles removed in 2,500 games, against 1 in 1,000 random games on rules-v2.
- **The likely cause:** not yet verified. Bigger, tighter machines leave fewer legal spots, as the
  rules-v2 findings predicted. Removals aren't tracked per player (decision 7).
- **What it means:** the removal rule only shows up once the play is smart.

**5. No clear first-player edge in self-play.**

- **The finding:** the first player wins 42–49% of the smart agents' self-play games.
- **Caveat:** random self-play shows 30%, but those are the same 200 games as rules-v2 seeds
  0–199. Over all 1,000 seeds, rules-v2 found 48.9%, so 30% looks like chance in that subset
  rather than an effect.

## Matchups

Each cell: the row agent's win rate against the column agent, with its 95% Wilson
interval, and the draw rate. Self-play cells (the diagonal) show the first player's
win rate instead.

| Row wins vs → | Random | Rule-based | Greedy | Monte Carlo | The gardener |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random | 30% (25%–37%), draws 18%, n=200 | 1% (0%–4%), draws 0%, n=200 | 8% (5%–12%), draws 4%, n=200 | 0% (0%–4%), draws 0%, n=100 | 0% (0%–3%), draws 0%, n=200 |
| Rule-based | 99% (96%–100%), draws 0%, n=200 | 46% (39%–52%), draws 0%, n=200 | 36% (29%–42%), draws 0%, n=200 | 46% (37%–56%), draws 0%, n=100 | 5% (3%–9%), draws 0%, n=200 |
| Greedy | 88% (83%–92%), draws 4%, n=200 | 64% (57%–70%), draws 0%, n=200 | 42% (35%–48%), draws 4%, n=200 | 16% (10%–24%), draws 1%, n=100 | 7% (4%–11%), draws 0%, n=200 |
| Monte Carlo | 100% (96%–100%), draws 0%, n=100 | 54% (44%–63%), draws 0%, n=100 | 83% (74%–89%), draws 1%, n=100 | 49% (39%–59%), draws 0%, n=100 | 7% (3%–14%), draws 0%, n=100 |
| The gardener | 100% (97%–100%), draws 0%, n=200 | 95% (91%–97%), draws 0%, n=200 | 93% (89%–96%), draws 0%, n=200 | 93% (86%–97%), draws 0%, n=100 | 48% (41%–55%), draws 2%, n=200 |

![Matchup grid](matchups.png)

## Luck or skill?

The best agent overall is **The gardener** (highest average win rate against the other four). Against random it wins 99.5% (95% CI 97.2% to 99.9%).

![Luck or skill](luck_or_skill.png)

## Mean score per agent

Over all of each agent's games. For scale: random vs random scores 0.4 on average (rules-v2); the rulebook example scores 14.

| Agent | Machines | Mean | Std dev |
| --- | ---: | ---: | ---: |
| Random | 1,100 | 0.4 | 0.7 |
| Rule-based | 1,100 | 3.4 | 2.9 |
| Greedy | 1,100 | 2.6 | 2.3 |
| Monte Carlo | 600 | 5.8 | 3.5 |
| The gardener | 1,100 | 13.2 | 6.7 |

![Mean scores](mean_scores.png)
