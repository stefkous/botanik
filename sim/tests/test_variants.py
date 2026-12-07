from dataclasses import replace

from botanik.config import Colours, TileTypes
from botanik.game_state import GameState
from botanik.rules import legal_placements
from botanik.tile import AllTiles, PendingTile
from sim.agents import RandomAgent
from sim.gardener.machine import connects
from sim.gardener.variants import SpecialistAgent, TidyGardenerAgent
from sim.runner import play_game

SEED = 0


def corner_waiting_for_player_1() -> GameState:
    corner = next(t for t in AllTiles.create_tiles().tiles if t.type == TileTypes.corner)
    state = GameState.initiate_game(seed=SEED)
    return replace(state, pending_tiles=(PendingTile(tile=corner, player_id=1),))


def test_tidy_gardener_only_places_connected_when_it_can():
    state = corner_waiting_for_player_1()
    machine = state.machines[0]
    placements = legal_placements(state)

    chosen = TidyGardenerAgent(seed=SEED, player_id=1).placement(machine, placements)

    assert not all(connects(machine, p) for p in placements)
    assert chosen and all(connects(machine, p) for p in chosen)


def test_specialist_locks_in_two_colours():
    specialist = SpecialistAgent(seed=SEED, player_id=1)
    play_game(SEED, {1: specialist, 2: RandomAgent(seed=SEED, player_id=2)})

    assert specialist.targets is not None
    assert len(specialist.targets) == 2
    assert specialist.targets <= set(Colours)
