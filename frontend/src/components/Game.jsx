import { useEffect, useState } from "react";
import api from "../api";
import CardRow from "./CardRow";
import Hand from "./Hand";
import RouteRow from "./RouteRow";

const Game = () => {
  const [gameMap, setGameMap] = useState(null);
  const [game, setGame] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.get("/map"), api.get("/state")])
      .then(([mapResponse, stateResponse]) => {
        setGameMap(mapResponse.data);
        setGame(stateResponse.data);
      })
      .catch((err) => {
        console.error("Error loading the game", err);
        setError("Failed to load the game.");
      });
  }, []);

  if (game === null || gameMap === null) {
    return <p>{error || "Loading..."}</p>;
  }

  // No login yet: the UI always acts as the current player
  const currentPlayer = game.players[game.current_player_index];

  // Every action returns the new GameState, so we use it directly
  const sendAction = async (path, body) => {
    try {
      const response = await api.post(path, { player_name: currentPlayer.name, ...body });
      setGame(response.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail ?? "Unknown error");
    }
  };

  return (
    <div className="game">
      <p>
        <b>{currentPlayer.name}</b>'s turn
        {game.draws_this_turn === 1 && " – draw one more card"}
      </p>
      {error && <p className="error">{error}</p>}

      <h3>Face-up cards</h3>
      <CardRow
        faceUp={game.face_up}
        deckSize={game.deck.length}
        onDraw={(index) => sendAction("/draw", { card_index: index })}
      />

      <h3>Hand</h3>
      <Hand hand={currentPlayer.hand} />

      <h3>Routes</h3>
      <ul className="routes">
        {gameMap.routes.map((route) => (
          <RouteRow
            key={route.id}
            route={route}
            owner={game.route_owners[route.id]}
            hand={currentPlayer.hand}
            canClaim={game.draws_this_turn === 0}
            onClaim={(routeId, cards) =>
              sendAction("/claim", { route_id: routeId, cards })
            }
          />
        ))}
      </ul>
    </div>
  );
};

export default Game;