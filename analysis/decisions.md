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
| 7 | `removed` is one game-level column; `disconnected` stays per player | `removed_tiles` does not record whose tile it was. Removals are rare (about 1 per 100 games on the full rules), so per-player tracking isn't worth an engine change now. |
| 8 | matplotlib lives in a separate `analysis` Poetry group | The engine stays standard library only. |
| 9 | "Every tile accounted for" = draw stack, arrival area, pending tiles, central piles, player spaces, machines (without the Sources) and `removed_tiles`, with no id twice | Checklist rule 6. |
| 10 | Main win figure: shares of all games, draws included (first + second + draw = 100%). Also report the first-player win rate among decisive games only | The draw rate matters on its own: most rules-v1 games end 0–0 with equal tile counts. |
| 11 | The runner raises `EngineStuckError` when the deciding player has a pending tile but no legal move for it | A clear error instead of a crash on `random.choice([])`. |
| 12 | `winner` is 0 for a draw in the CSV | The column stays numeric, and a draw is explicit rather than looking like missing data. |
| 13 | Two charts: a score histogram over all machines, and an outcome bar chart with 95% Wilson intervals | |
| 14 | Findings are hand-written in `analysis/findings/<label>.md` and added to `summary.md`. With no file, `summary.md` says "No findings written yet" | `summary.md` is regenerated on every run, and an interpretation for one rules version would be wrong for the next. A missing interpretation stays visible. |
