from dataclasses import dataclass, replace
import random

from botanik.board import Board, Column
from botanik.config import PlayerID
from botanik.machine import Machine
from botanik.tile import AllTiles, Tile

@dataclass(frozen=True)
class PendingTile:
    tile: Tile
    player_id: PlayerID

    def __post_init__(self):
        if self.player_id not in [1, 2]:
            raise ValueError(f"player_id must be 1 or 2, got {self.player_id}")

@dataclass(frozen=True)
class GameState:
    draw_stack: tuple[Tile, ...]
    board: Board
    machines: tuple[Machine, ...]
    player_turn: int
    round: int = 0
    seed: int = 42
    arrival_area: tuple[Tile, ...] = ()
    pending_tiles: tuple[PendingTile, ...] = ()
    removed_tiles: tuple[Tile, ...] = ()
    

    def __post_init__(self):
        if self.player_turn not in [1, 2]:
            raise ValueError(f"player_turn must be 1 or 2, got {self.player_turn}")
        if self.round < 0:
            raise ValueError(f"round must be >= 0, got {self.round}")
        if self.seed < 0 or self.seed is None:
            raise ValueError(f"seed must be >= 0, got {self.seed}")
        # check that machines are for the correct players
        if len(self.machines) != 2:
            raise ValueError(f"machines must be a tuple of length 2, got {len(self.machines)}")
        if self.machines[0].player_id != 1 or self.machines[1].player_id != 2:
            raise ValueError(f"machines must be for players 1 and 2, got {self.machines[0].player_id} and {self.machines[1].player_id}")

    @classmethod
    def initiate_game(cls, seed: int = 42) -> "GameState":
        all_tiles = AllTiles.create_tiles()
        assert len(all_tiles.tiles) == 65, f"Expected 65 tiles, got {len(all_tiles.tiles)}"
        shuffled_tiles = tuple(all_tiles.shuffled_draw_stack(seed=seed))
        columns = []
        for i in range(5):
            central_tile, shuffled_tiles = shuffled_tiles[0], shuffled_tiles[1:]
            column = Column.new(id=chr(65+i), starting_tile=central_tile)
            columns.append(column)
        board = Board(columns=tuple(columns))
        player_turn = random.Random(seed).choice([1, 2])
        # create the two machines
        machines = (Machine.new(player_id=1),
            Machine.new(player_id=2)
        )

        return cls(
            draw_stack=shuffled_tiles,
            board=board,
            player_turn=player_turn,
            round=0,
            seed=seed,
            machines=machines
        )

    def start_new_round(self) -> "GameState":
        """Start a new round of the game, drawing 3 tiles and placing them in the arrival area."""
        current_round = self.round + 1
        if len(self.draw_stack) < 3: #will be replaced by rules
            raise ValueError(f"Not enough tiles in the draw stack to start a new round. Only {len(self.draw_stack)} tiles left.")
        arrival_area, draw_stack = self.draw_stack[:3], self.draw_stack[3:]
        next_player_turn = self.player_turn % 2 + 1  # switch player turn
        return replace(self, 
                       draw_stack=draw_stack, 
                       player_turn=next_player_turn, 
                       round=current_round, 
                       arrival_area=arrival_area)

        




