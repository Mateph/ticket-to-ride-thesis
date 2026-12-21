
import { useState } from "react";
import { LOCOMOTIVE } from "../cards";

const RouteRow = ({ route, owner, hand, canClaim, onClaim }) => {
  const [chosenColor, setChosenColor] = useState("");
  const [locomotives, setLocomotives] = useState(0);

  const isGray = route.color === "gray";
  const handColors = [...new Set(hand)].filter((card) => card !== LOCOMOTIVE);
  const color = isGray
    ? handColors.includes(chosenColor) ? chosenColor : handColors[0]
    : route.color;

  const claim = () => {
    const locos = Math.min(locomotives, route.length);
    const cards = [
      ...Array(route.length - locos).fill(color),
      ...Array(locos).fill(LOCOMOTIVE),
    ];
    onClaim(route.id, cards);
  };

  return (
    <li>
      <span className={`card card-${route.color}`}>{route.color}</span>{" "}
      {route.a} – {route.b} ({route.length})
      {owner ? (
        <> – owned by {owner}</>
      ) : (
        <>
          {isGray && (
            <select value={color ?? ""} onChange={(e) => setChosenColor(e.target.value)}>
              {handColors.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          )}
          <label>
            {" "}locomotives:{" "}
            <input
              type="number"
              min={0}
              max={route.length}
              value={locomotives}
              onChange={(e) => setLocomotives(Math.max(0, Number(e.target.value)))}
            />
          </label>
          <button type="button" disabled={!canClaim} onClick={claim}>
            Claim
          </button>
        </>
      )}
    </li>
  );
};

export default RouteRow;
