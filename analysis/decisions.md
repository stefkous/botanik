# Simulation decisions

Deliberate choices behind the random-play experiment, signed off before the code was written.

| # | Decision | Why |
| --- | --- | --- |
| 1 | Each agent uses `random.Random(f"{seed}:{player_id}")` | The two agents make independent choices, and neither reuses the engine's own `Random(seed)` (deck shuffle and round-1 starter). The same seed still gives the same game. |
| 2 | `removed` = `len(state.removed_tiles)`, recorded separately from `disconnected` | Different things: removed tiles never reached a machine (0 in rules-v1, real from rules-v2). Disconnected tiles reached a machine but are dropped at scoring. |
| 3 | `disconnected` = `machine_tiles − connected_tiles` | The tiles not pipe-connected to the Source. |
| 4 | One `connected_tiles` column, not a separate "tile count" | `ScoreBoard`'s tile count is `len(connected_positions) - 1`, the same number. Nothing recorded twice. |
| 5 | Two runner tests: same seed gives the same result, and all 65 tiles are accounted for at the end | Covers checklist rules 6 and 7. |
| 6 | With pending tiles, the owner of `state.pending_tiles[0]` decides, choosing only from their own moves (`pending_tile.player_id` for Placement and Removal, `meca_tile.player_id` for MecaSwap). Otherwise `state.player_turn` decides | Both players can have pending tiles at once: a central play can release tiles for both (seed 42, round 3). Removal only exists from rules-v2, so the runner does not import it. |
| 7 | `removed` is one game-level column; `disconnected` stays per player | `removed_tiles` does not record whose tile it was. Removals are rare (1 in 1,000 random games on rules-v2), so per-player tracking isn't worth an engine change now. |
| 8 | matplotlib lives in a separate `analysis` Poetry group | The engine stays standard library only. |
| 9 | "Every tile accounted for" = draw stack, arrival area, pending tiles, central piles, player spaces, machines (without the Sources) and `removed_tiles`, with no id twice | Checklist rule 6. |
| 10 | Main win figure: shares of all games, draws included (first + second + draw = 100%). Also report the first-player win rate among decisive games only | The draw rate matters on its own: most rules-v1 games end 0–0 with equal tile counts. |
| 11 | The runner raises `EngineStuckError` when the deciding player has a pending tile but no legal move for it | A clear error instead of a crash on `random.choice([])`. |
| 12 | `winner` is 0 for a draw in the CSV | The column stays numeric, and a draw is explicit rather than looking like missing data. |
| 13 | Two charts: a score histogram over all machines, and an outcome bar chart with 95% Wilson intervals | |
| 14 | Findings are hand-written in `analysis/findings/<label>.md` and added to `summary.md`. With no file, `summary.md` says "No findings written yet" | `summary.md` is regenerated on every run, and an interpretation for one rules version would be wrong for the next. A missing interpretation stays visible. |
| 15 | Removed tiles are reported as a total ("1 in 1,000 games"), not a mean per game | 1 removal in 1,000 games rounded to "0.00 per game", which hid it. |
| 16 | The fidelity comparison uses the first-player win rate among decisive games | The all-games share rose from 24.8% to 38.6% only because draws fell; the second player rose too. Decisive games answer the first-player question. |
| 17 | In the fidelity charts, every % panel uses a 0–100 axis, and the removed-tiles panel is scaled to all games | Equal heights mean equal shares, and 1 removal in 1,000 games looks as rare as it is. |
| 18 | The slide chart (`fidelity_slide.png`) shows 3 panels with plain labels ("adjacent only", "full pipe rules") and mean scores in points; the six-panel `fidelity.png` keeps the tags | An audience doesn't know the tags. The report chart stays exact for `fidelity.md`. |

## Strategy tournament

Signed off on 6 December 2026, before the agents were written.

| # | Decision | Why |
| --- | --- | --- |
| 19 | Greedy scores a move as (my score − opponent's score) straight after it. After a central play or a Meca swap, the tiles it releases (both players') are first placed greedily, each by its owner | Points only move when a tile lands in a machine, so a literal "right after" would score every arrival-area play the same and greedy would pick at random |
| 20 | The tournament CSV is the `columns.py` schema with `p1_agent` and `p2_agent` in front; `columns.py` is unchanged | One file for all pairings, and the random-play runs keep their schema |
| 21 | "Best agent" = highest average win rate against the other 4 agents, self-play left out. "Luck or skill?" reports its win rate against random | One agent, chosen on how it does against everyone, not only against random |
| 22 | Rule-based: play on my own side when I can; otherwise a central play that releases none of my tiles; put released tiles where they connect to the Source; Meca swap and ties at random | Three simple preferences, easy to explain on a slide |
| 23 | Gardener A2: a "flower tile" has flowers > 0, most flowers first. It goes on my side; if no flower tile can, the tile that best matches my colours goes on my side. A central play is the fallback | How Steph plays |
| 24 | "My colours" = colour counts over my machine tiles plus my side tiles; the highest counts are my target colours | Used by A2 and A4 |
| 25 | Gardener A5 (last 3 rounds, 18–20) overrides A2–A4 | Tiles left on my side at the end score nothing |
| 26 | Gardener A6 = prefer the move that leaves fewer central pile tops in the opponent's most common machine colour | Makes it harder for the opponent to get tiles in their colours |
| 27 | A "gap" is an empty spot where a tile reconnects machine tiles that are cut off from the Source | Used by B1 and C2 |
| 28 | Gardener B order: B1 > B2 > B3, then "connected to the Source" as a tie-break, then B4, then random | Steph places next to the same colour before the pipe connects, on purpose |
| 29 | Gardener C1: if several pile tops have flowers, take the one with the most | |
| 30 | Monte Carlo uses N = 4 rollouts per move, with 100 games per Monte Carlo pairing (50 seeds × 2 seats). Every other pairing gets 200 games (100 seeds × 2 seats) | Keeps the whole tournament under about 30 minutes on 10 cores (about 6.5 s per rollout per Monte Carlo game). N = 2 was too noisy, and N = 8 left only 50 games |
| 31 | Self-play uses twice as many seeds, one game each, and the grid's diagonal shows the first player's win rate | With the seats swapped, the same agent replays the identical game |
| 32 | With two pending tiles of its own, the gardener handles them oldest first | The rules don't set an order |
| 33 | Gardener B1 "matching colour" = the gap-filling tile sits next to at least one tile of its own colour | |
| 34 | Gardener C3 colour groups count all machine tiles, connected to the Source or not | |

## Extras: smarter Monte Carlo, gardener variants, the detective

Signed off on 6 December 2026. Results in `analysis/results/extras/`.

| # | Decision | Why |
| --- | --- | --- |
| 35 | Smart Monte Carlo: N = 10 rollouts with rule-based players, only the 5 best moves by greedy's value (ties at the cut at random), each rollout stops after the current round plus 3 more and scores the machines as they stand | Affordable rollouts that play better than random |
| 36 | Smart Monte Carlo plays the tournament's Monte Carlo (N = 4, random rollouts, every move, full games) and the gardener, 20 seeds × 2 seats each | |
| 37 | The tidy gardener: "connected to the Source" comes first, ahead of B1–B4 | Tests decision 28: the gardener drops 6.8 disconnected tiles per machine |
| 38 | The specialist: at the end of round 2, fixes its targets as the 2 most common colours over its side and machine (ties at random); these replace "my colours" in A2, A4 and C3. Before that it plays as the gardener | Tests whether committing to colours early builds bigger groups |
| 39 | The spoiler: in rounds 18–20, first prefers a central play that releases an opponent's tile with no legal spot in their machine (so it is removed), overriding A1. Otherwise it plays as the gardener | Tests whether forced removals hurt the opponent |
| 40 | Each variant plays random, rule-based, greedy and the gardener, 100 seeds × 2 seats. The gardener's own tournament rows are the comparison | Same seeds as the tournament, so nothing is replayed |
| 41 | The detective's suspects are the 4 tournament types: random, rule-based, greedy, gardener. It plays all 7 opponents (those 4 plus tidy, specialist, spoiler), 50 seeds × 2 seats. Against the 3 variants it can only guess one of its 4 suspects, reported as "unseen opponent → guessed as X" | Every suspect has a column in the tournament grid, so a best response always exists |
| 42 | Detective likelihood = 0.9 × P(move given type) + 0.1 × 1/(number of moves), from a uniform prior. P is uniform over the moves that type would pick between | One unexpected move doesn't rule a type out |
| 43 | From round 6, the detective plays the best response to the most likely type: the highest win rate against that type in the tournament grid only, self-play counted as (1 − draws)/2, never the detective itself. Monte Carlo is never a candidate response | Monte Carlo is too slow for this run, and wherever it tops a column the gap to the next agent is within the intervals (against random: 100%, n = 100, against the gardener's 99.5%, n = 200) |
| 44 | Comparisons: the plain gardener on the same seeds, and an "oracle" that plays the best response from round 1, knowing the true type | Shows what perfect identification would be worth |
