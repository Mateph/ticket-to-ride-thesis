import { useState } from "react";
import { LOCOMOTIVE, countCards } from "../cards";

const RouteRow = ({ route, owner, hand, canClaim, onClaim }) => {
  const counts = countCards(hand);
  const isGray = route.color === "gray";

  // Colors the player could pay with on a gray route
  const handColors = Object.keys(counts).filter((c) => c !== LOCOMOTIVE);

  // Local state of this row: which color and how many locomotives to use
  const [chosenColor, setChosenColor] = useState("");
  const [locomotives, setLocomotives] = useState(0);

  // Colored route: the color is fixed. Gray route: the chosen one, or the
  // first color in hand if nothing (or a color no longer in hand) was chosen
  const color = isGray
    ? handColors.includes(chosenColor)
      ? chosenColor
      : handColors[0]
    : route.color;
  const maxLocomotives = Math.min(counts[LOCOMOTIVE] ?? 0, route.length);


  const locos = Math.max(0, Math.min(locomotives, route.length));
  const cards = [
    ...Array(route.length - locos).fill(color),
    ...Array(locos).fill(LOCOMOTIVE),
  ];

  return (
    <li>
      <span className={`card card-${route.color}`}>{route.color}</span>{" "}
      {route.a} – {route.b} ({route.length})
      {owner ? (
        <> – owned by: {owner}</>
      ) : (
        <>
          {isGray && (
            <select
              value={color ?? ""}
              onChange={(e) => setChosenColor(e.target.value)}
            >
              {handColors.length === 0 && <option value="">nincs szín</option>}
              {handColors.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          )}
          <label>
            {" "}mozdony:{" "}
            <input
              type="number"
              min={0}
              max={maxLocomotives}
              value={locomotives}
              onChange={(e) => setLocomotives(Number(e.target.value))}
            />
          </label>
          <button
            type="button"
            disabled={!canClaim}
            onClick={() => onClaim(route.id, cards)}
          >
            Foglalás
          </button>
        </>
      )}
    </li>
  );
};

export default RouteRow;