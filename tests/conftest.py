from pathlib import Path
from random import Random

import pytest

from core.loader import load_map
from core.models import GameMap, GameState
from core.rules import new_game
from main import store


@pytest.fixture
def game_map() -> GameMap:
    return load_map(Path(__file__).parent / "testdata" / "testmap1.json")


@pytest.fixture
def rng() -> Random:
    return Random(42)


@pytest.fixture
def state(game_map, rng) -> GameState:
    return new_game(game_map=game_map, player_names=["apple", "pear"], rng=rng)


@pytest.fixture
def reset_game_state(game_map, rng):
    store["game_state"] = new_game(
        game_map=game_map, player_names=["apple", "pear"], rng=rng
    )
