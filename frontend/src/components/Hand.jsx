import Card from "./Card";

const Hand = ({ hand }) => {
  if (hand.length === 0) {
    return <p>No cards in hand.</p>;
  }

  
  return (
    <div className="card-row">
      {hand.toSorted().map((color, index) => (
        <Card key={index} color={color} />
      ))}
    </div>
  );
};

export default Hand;
