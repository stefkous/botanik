PLAYER_IDS = (1, 2)
GAME_FIELDS = ("seed", "first_player", "winner", "removed")
PLAYER_FIELDS = ("score", "machine_tiles", "connected_tiles", "disconnected")


def player_column(player_id: int, name: str) -> str:
    """The CSV column for one player's value, e.g. p1_score."""
    return f"p{player_id}_{name}"


COLUMNS = [
    *GAME_FIELDS,
    *(player_column(player_id, name) for player_id in PLAYER_IDS for name in PLAYER_FIELDS),
]
