import pytest
from fastapi.testclient import TestClient

from main import app, store


@pytest.fixture(autouse=True)
def fresh_game(reset_game_state):
    pass


client = TestClient(app)


def test_get_map():
    response = client.get("/api/map")
    assert response.status_code == 200
    assert "cities" in response.json()


def test_succesful_claim():
    store["game_state"].players[0].hand = ["red", "red"]
    valid_data = {
        "player_name": "apple",
        "route_id": "bud-vie-1",
        "cards": ["red", "red"],
    }

    response = client.post("/api/claim", json=valid_data)
    assert response.status_code == 200
    assert response.json()["route_owners"]["bud-vie-1"] == "apple"


def test_claim_without_cards_422():
    invalid_data = {"player_name": "apple", "route_id": "bud-vie-1"}

    response = client.post("/api/claim", json=invalid_data)
    assert response.status_code == 422


def test_claim_unknown_card_422():
    invalid_data = {
        "player_name": "apple",
        "route_id": "bud-vie-1",
        "cards": ["gray", "gray"],
    }

    response = client.post("/api/claim", json=invalid_data)
    assert response.status_code == 422


def test_draw_from_deck():
    response = client.post("/api/draw", json={"player_name": "apple"})
    assert response.status_code == 200
    assert len(response.json()["players"][0]["hand"]) == 5


def test_draw_invalid_index_400():
    response = client.post("/api/draw", json={"player_name": "apple", "card_index": 9})
    assert response.status_code == 400


def test_bad_message_400():
    valid_data = {"player_name": "cherry", "route_id": "bud-vie-1", "cards": []}

    response = client.post("/api/claim", json=valid_data)
    assert response.status_code == 400


def test_missing_field_422():
    invalid_data = {"route_id": "bud-vie-1"}

    response = client.post("/api/claim", json=invalid_data)
    assert response.status_code == 422
