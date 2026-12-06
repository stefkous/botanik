from collections import Counter
from functools import partial

from botanik.config import Colours, DestinationTypes, PlayerID, TileTypes
from botanik.game_state import GameState
from botanik.rules import Action
from sim.board_view import (
    is_final_rounds,
    machine_tiles,
    opponent,
    released_by,
    side_tiles,
    top_colours,
)
from sim.preferences import best_by, prefer


def is_central(action: Action) -> bool:
    """A play onto a central pile."""
    return action.kind == DestinationTypes.central_pile


def releases(state: GameState, action: Action) -> dict[PlayerID, int]:
    """For a central play: how many flowers each player's released tile carries, by owner."""
    if not is_central(action):
        return {}
    released = released_by(state, action.column_id, action.tile)
    return {player: tile.flowers for player, tile in released.items()}


def not_only_for_opponent(state: GameState, me: PlayerID, action: Action) -> bool:
    """A1: false for a central play that releases the opponent's tile and none of mine."""
    released = releases(state, action)
    return not (opponent(me) in released and me not in released)


def releases_mine(state: GameState, me: PlayerID, action: Action) -> bool:
    """A5: a central play that sends one of my side tiles to my machine."""
    return me in releases(state, action)


def my_released_flowers(state: GameState, me: PlayerID, action: Action) -> int:
    """A5: the flowers on the tile of mine that this play releases."""
    return releases(state, action).get(me, 0)


def on_my_side(action: Action) -> bool:
    """A play onto my own side of a column."""
    return not is_central(action)


def flowers(action: Action) -> int:
    """A2: the flowers on the tile being played."""
    return action.tile.flowers


def colour_match(counts: Counter[Colours], action: Action) -> int:
    """A2: how many of my tiles share the played tile's colour."""
    return counts[action.tile.color]


def flower_or_colour_on_my_side(
    counts: Counter[Colours], candidates: list[Action]
) -> list[Action]:
    """A2: on my side, the tile with most flowers, else the best colour match."""
    side = [action for action in candidates if on_my_side(action)]
    if not side:
        return candidates
    with_flowers = [action for action in side if action.tile.flowers > 0]
    if with_flowers:
        return best_by(with_flowers, flowers)
    return best_by(side, partial(colour_match, counts))


def is_meca_on_my_side(action: Action) -> bool:
    """A3: a Meca-Botanist kept on my side, so the opponent never gets its swap."""
    return on_my_side(action) and action.tile.type == TileTypes.meca_botanist


def release_balance(
    state: GameState, me: PlayerID, targets: set[Colours], action: Action
) -> int:
    """A4: more of my tiles released, fewer of theirs, target colours first.

    Packed as one number so `best_by` compares the three in that order.
    """
    if not is_central(action):
        return 0
    released = released_by(state, action.column_id, action.tile)
    mine = me in released
    theirs = opponent(me) in released
    on_target = mine and released[me].color in targets
    return 100 * mine - 10 * theirs + on_target


def tops_for_opponent(
    state: GameState, their_colours: set[Colours], action: Action
) -> int:
    """A6: central pile tops in the opponent's main machine colour, after this play (negated)."""
    tops = {col.id: col.top_central_tile for col in state.board.columns}
    if is_central(action):
        tops[action.column_id] = action.tile
    return -sum(top is not None and top.color in their_colours for top in tops.values())


def my_colour_counts(state: GameState, me: PlayerID) -> Counter[Colours]:
    """Colours over my machine tiles plus my side tiles."""
    return Counter(
        tile.color for tile in machine_tiles(state, me) + side_tiles(state, me)
    )


def choose_arrival(
    state: GameState,
    me: PlayerID,
    actions: list[Action],
    fixed_colours: set[Colours] | None = None,
) -> list[Action]:
    """Narrow the arrival-area plays by rules A1 to A6, in order. Ties are left to the caller.

    `fixed_colours`, if given, replaces "my colours" (the specialist's fixed targets).
    """
    if fixed_colours is None:
        counts = my_colour_counts(state, me)
        targets = {colour for colour, count in counts.items() if count == max(counts.values())}
    else:
        counts = Counter(fixed_colours)
        targets = fixed_colours
    their_colours = top_colours(machine_tiles(state, opponent(me)))

    candidates = prefer(actions, partial(not_only_for_opponent, state, me))
    if is_final_rounds(state):
        candidates = prefer(candidates, partial(releases_mine, state, me))
        candidates = best_by(candidates, partial(my_released_flowers, state, me))
    candidates = flower_or_colour_on_my_side(counts, candidates)
    candidates = prefer(candidates, is_meca_on_my_side)
    candidates = best_by(candidates, partial(release_balance, state, me, targets))
    return best_by(candidates, partial(tops_for_opponent, state, their_colours))
