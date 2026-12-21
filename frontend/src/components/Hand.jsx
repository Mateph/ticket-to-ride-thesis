import { countCards } from "../cards";
import Card from "./Card";

const Hand = ([hand]) => {
  const counts = countCards(hand);

  if (hand.length === 0) {
    return <p>No cards in hand.</p>;
  }

  return (
    <div className="card-row">
      {Object.entries(counts).map(([color, count]) => (
        <Card key={color} color={color} />
      ))}
    </div>
  );
};

export default Hand;