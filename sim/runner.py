import logging
from dataclasses import dataclass

from botanik.config import PlayerID
from botanik.game_state import GameState
from botanik.machine import Machine
from botanik.rules import Action, MecaSwap, apply_move, legal_moves, write_scores
from sim.agents import Agent, Move, Observer

logger = logging.getLogger(__name__)


class EngineStuckError(RuntimeError):
    """Tiles are pending but nobody can move them: an engine bug."""


@dataclass(frozen=True)
class PlayerResult:
    """One player's machine at the end of a game."""

    score: int
    machine_tiles: int
    connected_tiles: int

    @property
    def disconnected(self) -> int:
        """Machine tiles not connected to the Source, dropped at scoring."""
        return self.machine_tiles - self.connected_tiles


@dataclass(frozen=True)
class GameResult:
    """The outcome of one game. `winner` is None for a draw."""

    seed: int
    first_player: PlayerID
    winner: PlayerID | None
    removed: int
    players: tuple[PlayerResult, PlayerResult]


def move_owner(move: Move) -> PlayerID:
    """The player a pending-tile move belongs to."""
    if isinstance(move, MecaSwap):
        return move.meca_tile.player_id
    if isinstance(move, Action):
        raise TypeError("legal_moves never offers an Action while tiles are pending")
    # Placement here; Removal (rules-v2) also carries pending_tile, so it needs no branch
    return move.pending_tile.player_id


def deciding_player(state: GameState, moves: list[Move]) -> tuple[PlayerID, list[Move]]:
    """Who decides next, and the moves that are theirs to choose from."""
    if not state.pending_tiles:
        return state.player_turn, moves
    player = state.pending_tiles[0].player_id
    return player, [move for move in moves if move_owner(move) == player]


def stuck(state: GameState, reason: str) -> EngineStuckError:
    """An EngineStuckError that says where the game got stuck."""
    return EngineStuckError(f"Seed {state.seed}, round {state.round}: {reason}")


def show_opponent(
    agents: dict[PlayerID, Agent], player: PlayerID, state: GameState, moves: list[Move], move: Move
) -> None:
    """Let the other player see `player`'s options and choice, if it wants to."""
    for other, agent in agents.items():
        if other != player and isinstance(agent, Observer):
            agent.observe(state, moves, move)


def play_out(
    state: GameState, agents: dict[PlayerID, Agent], last_round: int | None = None
) -> GameState:
    """Play from `state` until the game is over, or `last_round` is finished, and return it."""
    while True:
        moves = legal_moves(state)
        if not moves:
            if state.pending_tiles:
                raise stuck(state, f"no legal moves with {len(state.pending_tiles)} pending tiles")
            if not state.draw_stack or (last_round is not None and state.round >= last_round):
                return state
            state = state.start_new_round()
            continue
        player, own_moves = deciding_player(state, moves)
        if not own_moves:
            raise stuck(state, f"player {player} has a pending tile but no legal move for it")
        move = agents[player].choose(state, own_moves)
        show_opponent(agents, player, state, own_moves, move)
        state = apply_move(state, move)


def player_result(machine: Machine, score: int, connected_tiles: int) -> PlayerResult:
    """One player's result. Tile counts leave out the Source, as ScoreBoard's do."""
    return PlayerResult(
        score=score, machine_tiles=len(machine.tiles) - 1, connected_tiles=connected_tiles
    )


def play_game(seed: int, agents: dict[PlayerID, Agent]) -> GameResult:
    """Play one full game for `seed` and return its result."""
    start = GameState.initiate_game(seed=seed)
    end = play_out(start, agents)
    scores = write_scores(end)
    machine_1, machine_2 = end.machines
    result = GameResult(
        seed=seed,
        first_player=start.round_starter,
        winner=scores.winner,
        removed=len(end.removed_tiles),
        players=(
            player_result(machine_1, scores.player_1_score, scores.player_1_tile_count),
            player_result(machine_2, scores.player_2_score, scores.player_2_tile_count),
        ),
    )
    logger.debug("Seed %d: winner %s", seed, result.winner)
    return result
