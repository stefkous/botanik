from collections import Counter

from botanik.board import Column
from botanik.config import Colours, ColumnIDs, DestinationTypes, PlayerID
from botanik.game_state import GameState
from botanik.machine import PlacedTile
from botanik.rules import Action, calculate_score
from botanik.tile import Tile
from sim.agents import Move

PLAYERS: tuple[PlayerID, PlayerID] = (1, 2)
ROUNDS = 20


def on_my_side(move: Move) -> bool:
    """An arrival-area play onto the player's own side of a column."""
    return isinstance(move, Action) and move.kind == DestinationTypes.player_side


def opponent(player: PlayerID) -> PlayerID:
    """The other player."""
    return 2 if player == 1 else 1


def score_difference(state: GameState, player: PlayerID) -> int:
    """`player`'s machine score minus their opponent's, as the machines stand now."""
    mine = calculate_score(state.machines[player - 1])
    theirs = calculate_score(state.machines[opponent(player) - 1])
    return mine - theirs


def column(state: GameState, column_id: ColumnIDs) -> Column:
    """The column with this id."""
    return next(col for col in state.board.columns if col.id == column_id)


def linked(tile: Tile, top: Tile) -> bool:
    """A side tile stays while it shares a colour or a type with the pile top."""
    return tile.color == top.color or tile.type == top.type


def released_by(state: GameState, column_id: ColumnIDs, new_top: Tile) -> dict[PlayerID, Tile]:
    """The side tiles in this column that `new_top` would release, by owner."""
    side_tiles = column(state, column_id).players_tiles
    return {
        player: tile
        for player, tile in zip(PLAYERS, side_tiles)
        if tile is not None and not linked(tile, new_top)
    }


def machine_tiles(state: GameState, player: PlayerID) -> list[Tile]:
    """The tiles in `player`'s machine, without the Source."""
    return [
        placed.tile
        for placed in state.machines[player - 1].tiles.values()
        if isinstance(placed, PlacedTile)
    ]


def side_tiles(state: GameState, player: PlayerID) -> list[Tile]:
    """The tiles on `player`'s side of the board."""
    return [
        tile for col in state.board.columns if (tile := col.get_player_tile(player)) is not None
    ]


def top_colours(tiles: list[Tile]) -> set[Colours]:
    """The colours that appear most often in `tiles` (none if `tiles` is empty)."""
    counts = Counter(tile.color for tile in tiles)
    if not counts:
        return set()
    most = max(counts.values())
    return {colour for colour, count in counts.items() if count == most}


def is_final_rounds(state: GameState, last: int = 3) -> bool:
    """True in the last `last` rounds of the game (rounds 18 to 20 by default)."""
    return state.round > ROUNDS - last
