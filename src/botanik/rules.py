import logging
logger = logging.getLogger(__name__)

from botanik.board import Board, Column
from botanik.config import DestinationTypes, ColumnIDs, NEIGHBOUR_OFFSETS, PlayerID, RotationDegrees, Side, TileTypes
from botanik.game_state import GameState
from dataclasses import dataclass, replace

from botanik.machine import SOURCE_POSITION, Machine, PlacedTile, TilePosition
from botanik.tile import SourceTile, Tile
from botanik.game_state import PendingTile

@dataclass(frozen=True)
class Action:
    tile: Tile
    kind: DestinationTypes
    column_id: ColumnIDs

    @classmethod
    def player_side_move(cls, tile: Tile, column_id: ColumnIDs) -> "Action":
        return cls(tile=tile, kind=DestinationTypes.player_side, column_id=column_id)

    @classmethod
    def central_pile_move(cls, tile: Tile, column_id: ColumnIDs) -> "Action":
        return cls(tile=tile, kind=DestinationTypes.central_pile, column_id=column_id)

@dataclass(frozen=True)
class Placement:
    pending_tile:PendingTile
    tile_position: TilePosition
    rotation:RotationDegrees

    def __post_init__(self):
        if self.rotation not in RotationDegrees:
            raise ValueError(f"Rotation must be one of {list(RotationDegrees)}, got {self.rotation}")

@dataclass(frozen=True)
class MecaSwap:
    meca_tile: PendingTile
    column_id: ColumnIDs

    def __post_init__(self):
        if self.meca_tile.tile.type != TileTypes.meca_botanist:
            raise ValueError("Only Meca Botanist tiles can be swapped!")

@dataclass(frozen=True)
class Removal:
    pending_tile: PendingTile

@dataclass(frozen=True)
class ScoreBoard:
    player_1_score: int
    player_2_score: int
    player_1_tile_count: int
    player_2_tile_count: int

    def __post_init__(self):
        if self.player_1_score < 0 or self.player_2_score < 0:
            raise ValueError("Scores can not be negative!")
        if self.player_1_tile_count > 67 or self.player_2_tile_count > 67:
            raise ValueError("We can not have more than 67 tiles per player")

    @property
    def winner(self) -> PlayerID | None:
        if self.player_1_score > self.player_2_score:
            return 1
        elif self.player_2_score > self.player_1_score:
            return 2
        elif self.player_2_score == self.player_1_score:
            if self.player_1_tile_count > self.player_2_tile_count:
                return 1
            elif self.player_1_tile_count < self.player_2_tile_count:
                return 2

        return None


# -------- permissions ------
def legal_actions(state: GameState) -> list[Action]:
    """Return the legal actions for the given game state."""
    actions = []
    
    # get the central piles
    if not state.arrival_area:
        return []
    for column in state.board.columns:
        for tile in state.arrival_area:
            actions.append(Action.central_pile_move(tile=tile, column_id=column.id))

    # move a tile to player_side
    # get the current player id 
    player_id = state.player_turn

    for column in state.board.columns:
        # get player tile
        player_tile = column.get_player_tile(player_id)
        if player_tile is None:
            central_tile = column.top_central_tile
            # check if there is a tile in the arrival area that can be placed here
            for tile in state.arrival_area:
                # check if the tile has a link to the central tile of the column (same color and/or same type)
                if central_tile is not None:
                    if tile.color == central_tile.color or tile.type == central_tile.type:
                        actions.append(Action.player_side_move(tile=tile, column_id=column.id))

    return actions

def apply_action(state: GameState, action: Action) -> GameState:
    """Apply the given action to the game state and return the new game state."""

    # get the constants for this action
    new_state = state
    whose_turn = state.player_turn
    column = next(col for col in state.board.columns if col.id == action.column_id)

    # check the actions
    allowed_actions = legal_actions(state=state)
    if action not in allowed_actions:
        raise ValueError("This is not a legal action for this point of the game")

    where = "their side of" if action.kind == DestinationTypes.player_side else "the central pile of"
    logger.debug(f"Player {whose_turn} plays {action.tile.color.value} {action.tile.type.value} on {where} column {action.column_id}")

    # recretae the arrival area, after removing the new tile
    new_arrival_area = tuple(tile for tile in state.arrival_area if tile != action.tile)

    # check the action
    if action.kind ==DestinationTypes.player_side:
        new_column = column.update_player_tile(whose_turn, action.tile)
    
    elif action.kind == DestinationTypes.central_pile:
        # check the player's tiles to check if somethign gets released
        new_column = column.update_central_tile(action.tile)
        new_state, new_column = release_unlinked_tiles(state=state, column=new_column)

    new_board = Board(columns=tuple(new_column if col.id == new_column.id else col for col in state.board.columns))

    return replace(new_state, 
                   board=new_board,
                   arrival_area = new_arrival_area)

def legal_positions(machine:Machine) -> set[TilePosition]:

    allowed_positions = set()
    for position, _ in machine.tiles.items():
        for neighbor_offset in NEIGHBOUR_OFFSETS.values():
            neighbor_position = TilePosition(position.x + neighbor_offset[0], position.y + neighbor_offset[1])
            if neighbor_position in machine.tiles.keys():
                continue
            else:
                allowed_positions.add(neighbor_position)

    return allowed_positions

def legal_placements(state: GameState) -> list[Placement]:
    """Every way to put a pending (non-Meca) tile into its owner's machine."""
    placements = []

    for pending in state.pending_tiles:
        if pending.tile.type == TileTypes.meca_botanist:
            continue  # Mecas are swapped, never placed
        machine = state.machines[pending.player_id - 1]

        for position in legal_positions(machine):
            for rotation in RotationDegrees:
                placed = PlacedTile(tile=pending.tile, rotation=rotation)
                if not tile_fits(machine, position, placed):
                    continue 
                new_machine = machine.with_tile(position=position, tile=pending.tile, rotation=rotation)
                if not network_is_open(new_machine):
                    continue
                placements.append(Placement(pending_tile=pending, tile_position=position, rotation=rotation))
    return placements

def apply_placement(state:GameState, placement:Placement) -> GameState:
    """Place one pending tile into its owner's machine and return the new state."""
    pending = placement.pending_tile

    if placement not in legal_placements(state):
        raise ValueError("This is not a legal placement!")
    
    # get the machine of the player 
    machine = state.machines[pending.player_id-1]

    new_machine = machine.with_tile(
        position = placement.tile_position,
        tile=pending.tile,
        rotation=placement.rotation
    )
    new_machines = tuple(new_machine if i == (pending.player_id -1) else m for i, m in enumerate(state.machines))
    new_pending = tuple(p for p in state.pending_tiles if p != pending)

    position = placement.tile_position
    logger.debug(f"Player {pending.player_id} places {pending.tile.color.value} {pending.tile.type.value} "
                f"at ({position.x}, {position.y}), rotation {placement.rotation * 90}")
    return replace(state,
                   machines=new_machines,
                   pending_tiles=new_pending)

def legal_swaps(state:GameState) -> list[MecaSwap]:

    allowed_swaps = []
    for pending_tile in state.pending_tiles:
        if pending_tile.tile.type == TileTypes.meca_botanist:
            # get all the central tiles
            for column in state.board.columns:
                top_tile = column.top_central_tile
                if top_tile.type != TileTypes.meca_botanist:
                    swap = MecaSwap(meca_tile=pending_tile, column_id=column.id)
                    allowed_swaps.append(swap)

    return allowed_swaps

def apply_swap(state:GameState, swap_move: MecaSwap)->GameState:

    if swap_move not in legal_swaps(state):
        raise ValueError("This is not an allowed swap!")
    # get the column
    column = next(col for col in state.board.columns if col.id == swap_move.column_id)

    # split the top central tile for the rest
    new_central_pile = column.central_tiles[:-1] + (swap_move.meca_tile.tile,)
    new_column = replace(column, central_tiles = new_central_pile)

    new_state, new_column = release_unlinked_tiles(state=state, column=new_column)
    # column updated 
    new_board = Board(columns=tuple(new_column if col.id == new_column.id else col for col in new_state.board.columns))
    # board updated
    # remove the tile from pending
    new_pending_tiles = tuple(p for p in new_state.pending_tiles if p != swap_move.meca_tile)
    # add the new tile to pending
    new_pending_tiles = new_pending_tiles + (PendingTile(tile = column.top_central_tile, player_id=swap_move.meca_tile.player_id),)

    meca, taken = swap_move.meca_tile.tile, column.top_central_tile
    logger.debug(f"Player {swap_move.meca_tile.player_id} swaps {meca.color.value} Meca-Botanist "
                f"for {taken.color.value} {taken.type.value} from column {column.id}")

    
    return replace(new_state,
                   board = new_board,
                   pending_tiles = new_pending_tiles)

def legal_moves(state:GameState) -> list[Action | Placement | MecaSwap]:

    possible_moves = []
    if state.pending_tiles: #pending tiles is priority
        possible_moves.extend(legal_swaps(state))
        possible_moves.extend(legal_placements(state))
        possible_moves.extend(legal_removals(state))
        return possible_moves
    if state.arrival_area: #then arrival area tiles (normal flow of the game)
        possible_moves.extend(legal_actions(state))

    return possible_moves

def apply_move(state:GameState, move:Action | Placement | MecaSwap)-> GameState:
    if isinstance(move, Action):
        new_state = apply_action(state=state, action=move)
    elif isinstance(move, Placement):
        new_state = apply_placement(state=state, placement=move)
    elif isinstance(move, MecaSwap):
        new_state = apply_swap(state=state, swap_move=move)
    elif isinstance(move, Removal):
        new_state = apply_removal(state=state, removal=move)
    else:
        raise TypeError(f"unknown move: {move}")
    
    return new_state

def legal_removals(state:GameState) -> list[Removal]:

    placeable = {placement.pending_tile for placement in legal_placements(state)}
    removals = []
    for pending in state.pending_tiles:
        if pending.tile.type == TileTypes.meca_botanist:
            continue
        if pending not in placeable:
            removals.append(Removal(pending_tile=pending))

    return removals

def apply_removal(state:GameState, removal:Removal)-> GameState:
    if removal not in legal_removals(state):
        raise ValueError("This tile can still be placed, it can not be removed!")
    pending = removal.pending_tile
    new_pending = tuple(p for p in state.pending_tiles if p != pending)
    logger.debug(f"{pending.tile.color.value} {pending.tile.type.value} can not be placed by player {pending.player_id}, removed from the game")
    return replace(state,
                   pending_tiles=new_pending,
                   removed_tiles=state.removed_tiles + (pending.tile,))


# -------- rules -------
def is_over(game_state: GameState) -> bool:
    """Check if the game is over based on the current game state."""
    return len(game_state.draw_stack) == 0 and len(game_state.arrival_area) == 0 and len(game_state.pending_tiles) == 0

def release_unlinked_tiles(state: GameState, column:Column)-> tuple[GameState, Column]:
    new_state = state
    new_column = column
    for player, existing_tile in enumerate(column.players_tiles):
        if existing_tile is None:
            continue
        if existing_tile.type != column.top_central_tile.type and existing_tile.color != column.top_central_tile.color:
            # something gets released
            logger.debug(f"{existing_tile.color.value} {existing_tile.type.value} released from column {column.id} to player {player+1}")
            new_state = new_state.update_pending_tiles(released_tile=existing_tile, player_id=(player+1))
            new_column = new_column.update_player_tile(player_id=(player+1), new_player_tile=None)

    return new_state, new_column

def tile_fits(machine:Machine, position:TilePosition, placed:PlacedTile)-> bool:
    """Rule 2: wherever the new tile touches a neighbour, both have a pipe on that edge, or neither does."""
    
    for side in Side:
        dx, dy = NEIGHBOUR_OFFSETS[side]
        neighbour_position = TilePosition(position.x + dx, position.y + dy)
        if neighbour_position not in machine.tiles:
            continue

        neighbour_tile = machine.tiles[neighbour_position]
        if isinstance(neighbour_tile, SourceTile):
            neighbour_pipes = {neighbour_tile.open_side}
        else:
            neighbour_pipes = neighbour_tile.rotated_open_sides

        my_pipe = side in placed.rotated_open_sides
        their_pipe = (side + 2) % 4 in neighbour_pipes
        if my_pipe != their_pipe:
            return False # one pipe meets a solid side: blocked

    return True

def network_is_open(machine:Machine) -> bool:
    """Rule 3: the network connected to the Source still has a pipe pointing at an empty space."""

    for position in connected_positions(machine):
        tile = machine.tiles[position]
        if isinstance(tile, SourceTile):
            pipes = {tile.open_side}
        else:
            pipes = tile.rotated_open_sides

        for side in pipes:
            dx, dy = NEIGHBOUR_OFFSETS[side]
            if TilePosition(position.x + dx, position.y + dy) not in machine.tiles:
                return True # there is an open end

    return False 


# ------ scoring -------
def connected_positions(machine:Machine)-> set[TilePosition]:
    
    # get all the machine positions and tiles
    machine_grid = machine.tiles

    # We start from the source tile
    reached = {SOURCE_POSITION}
    # positions left to check
    to_visit = [SOURCE_POSITION]

    while to_visit:
        # actual tile position
        position = to_visit.pop()
        tile = machine_grid[position]

        if isinstance(tile, SourceTile):
            my_pipes = {tile.open_side}
        else:
            my_pipes = tile.rotated_open_sides

        for side in my_pipes:
            dx, dy = NEIGHBOUR_OFFSETS[side]
            neighbour_tile = TilePosition(position.x + dx, position.y + dy)

            if neighbour_tile in machine_grid and neighbour_tile not in reached:
                facing_side = (side + 2) % 4
                if facing_side in machine_grid[neighbour_tile].rotated_open_sides:
                    reached.add(neighbour_tile)
                    to_visit.append(neighbour_tile)

    return reached

def calculate_score(machine:Machine)->int:

    # Score
    flower_score = 0
    colour_score = 0

    # Get the reached tiles
    connected_tiles = connected_positions(machine)
    # remove the source tile from the check
    connected_tiles = connected_tiles - {SOURCE_POSITION}

    # for starters get all the floewers:
    for position in connected_tiles:
        tile_in_position = machine.tiles[position]
        # get the flowers
        flowers_in_tile = tile_in_position.tile.flowers
        if tile_in_position.tile.type == TileTypes.plant or tile_in_position.tile.type == TileTypes.vegetable:
            # check the immediate tile
            (open_side,) = tile_in_position.rotated_open_sides
            # get the offset
            dx, dy = NEIGHBOUR_OFFSETS[open_side]
            next_tile_position = TilePosition(position.x + dx, position.y + dy)
            if next_tile_position == SOURCE_POSITION:
                continue
            else:
                if machine.tiles[next_tile_position].tile.color != tile_in_position.tile.color:
                    flowers_in_tile = 0
        
        flower_score += flowers_in_tile

    colour_groups = set()

    for start in connected_tiles:
        if start in colour_groups:
            continue
        colour = machine.tiles[start].tile.color
        group = {start}
        to_visit = [start]

        while to_visit:
            position = to_visit.pop()
            for dx, dy in NEIGHBOUR_OFFSETS.values():
                neighbour_tile = TilePosition(position.x + dx, position.y + dy)
                if neighbour_tile in connected_tiles and neighbour_tile not in group and machine.tiles[neighbour_tile].tile.color == colour:
                    group.add(neighbour_tile)
                    to_visit.append(neighbour_tile)

        colour_groups |= group
        if len(group) >= 3:
            colour_score += len(group)

    logger.debug(f"Player {machine.player_id}: {len(connected_tiles)} connected tiles, "
                 f"flowers {flower_score}, colour groups {colour_score}")
    return flower_score + colour_score

def write_scores(state:GameState) -> ScoreBoard:

    for machine in state.machines:
        # get the score
        machine_score = calculate_score(machine)
        machine_tiles = connected_positions(machine)
        player_id = machine.player_id
        if player_id == 1:
            player_1_score = machine_score
            player_1_tile_count = len(machine_tiles) - 1
        else:
            player_2_score = machine_score
            player_2_tile_count = len(machine_tiles) - 1

    scoreboard = ScoreBoard(player_1_score=player_1_score,
                            player_1_tile_count = player_1_tile_count,
                            player_2_score = player_2_score,
                            player_2_tile_count = player_2_tile_count)

    if scoreboard.winner is None:
        result = "draw"
    else:
        result = f"player {scoreboard.winner} wins"
    logger.info(f"Final: player 1 scores {player_1_score} ({player_1_tile_count} tiles), "
                f"player 2 scores {player_2_score} ({player_2_tile_count} tiles), {result}")
    return scoreboard
        



