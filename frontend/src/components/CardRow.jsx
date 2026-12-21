import Card from "./Card";

// The 5 face-up cards plus the deck; clicking one draws it
const CardRow = ({ faceUp, deckSize, onDraw }) => (
  <div className="card-row">
    {faceUp.map((color, index) => (
      // index as key is fine here: the positions are fixed slots
      <button key={index} type="button" onClick={() => onDraw(index)}>
        <Card color={color} />
      </button>
    ))}
    <button type="button" onClick={() => onDraw(null)} disabled={deckSize === 0}>
      Pakli ({deckSize})
    </button>
  </div>
);

export default CardRow;