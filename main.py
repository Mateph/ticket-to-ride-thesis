from pathlib import Path
from random import Random

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from core.loader import load_map
from core.models import CardTypes, ClaimRoute, DrawCard, GameMap, GameState
from core.rules import RuleError, apply_action, new_game

rng = Random()


class ClaimRequest(BaseModel):
    player_name: str
    route_id: str
    cards: list[CardTypes]


class DrawRequest(BaseModel):
    player_name: str
    card_index: int | None = None  # 0-4 for face up, None for deck


app = FastAPI()
game_map = load_map()

PLAYERS = ["apple", "pear"]

store = {"game_state": new_game(game_map, PLAYERS, rng)}


@app.get("/api/map")
def get_map() -> GameMap:
    return game_map


@app.get("/api/state")
def get_state() -> GameState:
    return store["game_state"]


@app.post("/api/claim")
def post_claim(req: ClaimRequest) -> GameState:

    try:
        new_game_state = apply_action(
            store["game_state"],
            req.player_name,
            ClaimRoute(action="claim", route_id=req.route_id, cards=req.cards),
            game_map,
            rng,
        )
    except RuleError as e:
        raise HTTPException(status_code=400, detail=str(e))
    store["game_state"] = new_game_state
    return new_game_state


@app.post("/api/draw")
def post_draw(req: DrawRequest) -> GameState:

    try:
        new_game_state = apply_action(
            store["game_state"],
            req.player_name,
            DrawCard(action="draw", card_index=req.card_index),
            game_map,
            rng,
        )
    except RuleError as e:
        raise HTTPException(status_code=400, detail=str(e))
    store["game_state"] = new_game_state
    return new_game_state


frontend_dist = Path(__file__).resolve().parent / "frontend" / "dist"

if frontend_dist.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(frontend_dist / "assets")),
        name="assets",
    )

    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        requested_path = (frontend_dist / full_path).resolve()
        if (
            full_path
            and requested_path.is_file()
            and frontend_dist in requested_path.parents
        ):
            return FileResponse(str(requested_path))
        return FileResponse(str(frontend_dist / "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
