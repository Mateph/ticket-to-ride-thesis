
import { useEffect, useState } from "react";
import api from "../api";
import CardRow from "./CardRow";
import Hand from "./Hand";
import RouteRow from "./RouteRow";

const Game = () => {
  const [gameMap, setGameMap] = useState(null);
  const [game, setGame] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [gameError, setGameError] = useState("");

  useEffect(() => {
    api
      .get("/map")
      .then((response) => setGameMap(response.data))
      .catch((error) => {
        console.error("Error fetching game map", error);
        setLoadError("Failed to load the game map.");
      });

    api
      .get("/state")
      .then((response) => setGame(response.data))
      .catch((error) => {
        console.error("Error fetching game state", error);
        setLoadError("Failed to load the game state.");
      });
  }, []);

  // Every action returns the new GameState, so we can use it directly
  const sendAction = async (path, body) => {
    try {
      const response = await api.post(path, body);
      setGame(response.data);
      setGameError("");
    } catch (error) {
      console.error(`Error on ${path}`, error);
      setGameError(error.response?.data?.detail ?? "Unknown error");
    }
  };

  if (loadError) {
    return <p>{loadError}</p>;
  }

  if (game === null || gameMap === null) {
    return <p>Loading...</p>;
  }

  // No login yet: the UI always acts as the current player (hot seat)
  const currentPlayer = game.players[game.current_player_index];

  const drawCard = (cardIndex) =>
    sendAction("/draw", { player_name: currentPlayer.name, card_index: cardIndex });

  const claimRoute = (routeId, cards) =>
    sendAction("/claim", {
      player_name: currentPlayer.name,
      route_id: routeId,
      cards,
    });

  return (
    <div className="game">

      <p>
        <b>{currentPlayer.name}</b> következik
        {game.draws_this_turn === 1 && " – még egy lapot húzhat"}
      </p>
      {gameError && <p className="error">{gameError}</p>}

      <h3>Felcsapott lapok</h3>
      <CardRow
        faceUp={game.face_up}
        deckSize={game.deck.length}
        onDraw={drawCard}
      />

      <h3>{currentPlayer.name} kezében</h3>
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
            onClaim={claimRoute}
          />
        ))}
      </ul>
    </div>
  );
};

export default Game;
