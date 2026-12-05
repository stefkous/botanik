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
    round_starter: PlayerID
    round: int = 0
    seed: int = 42
    arrival_area: tuple[Tile, ...] = ()
    pending_tiles: tuple[PendingTile, ...] = ()
    removed_tiles: tuple[Tile, ...] = ()
    

    def __post_init__(self):
        if self.round_starter not in [1, 2]:
            raise ValueError(f"round_starter must be 1 or 2, got {self.round_starter}")
        if self.round < 0:
            raise ValueError(f"round must be >= 0, got {self.round}")
        if self.seed is None or self.seed < 0:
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
        round_starter = player_turn
        # create the two machines
        machines = (Machine.new(player_id=1),
            Machine.new(player_id=2)
        )

        return cls(
            draw_stack=shuffled_tiles,
            board=board,
            round_starter=round_starter,
            round=0,
            seed=seed,
            machines=machines
        )

    @property
    def player_turn(self) -> PlayerID:
        """Return the player whose turn it is to play."""
        if len(self.arrival_area) == 0:
            raise ValueError("There are no tiles in arrival area currently to play.")
        return self.round_starter if len(self.arrival_area) % 2 == 1 else (self.round_starter % 2 + 1)

    def start_new_round(self) -> "GameState":
        """Start a new round of the game, drawing 3 tiles and placing them in the arrival area."""
        current_round = self.round + 1
        current_starter = self.round_starter
        if len(self.draw_stack) < 3: #will be replaced by rules
            raise ValueError(f"Not enough tiles in the draw stack to start a new round. Only {len(self.draw_stack)} tiles left.")
        if self.arrival_area:
            raise ValueError("Arrival area is not empty, can not start a new round.")
        arrival_area, draw_stack = self.draw_stack[:3], self.draw_stack[3:]
        if current_round > 1:
            # alternate the round starter
            current_starter = 2 if self.round_starter == 1 else 1
        return replace(self, 
                       draw_stack=draw_stack, 
                       round=current_round, 
                       round_starter=current_starter,
                       arrival_area=arrival_area)

    def update_pending_tiles(self, released_tile:Tile, player_id:PlayerID)-> "GameState":
        new_pending_tile = PendingTile(tile=released_tile, player_id=player_id)
        new_pending_tiles = self.pending_tiles + (new_pending_tile,)
        return replace(self, 
                       pending_tiles=new_pending_tiles)

        




