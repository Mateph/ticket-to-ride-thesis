import Card from "./Card";

const CardRow = ({ faceUp, deckSize, onDraw }) => (
  <div className="card-row">
    {faceUp.map((color, index) => (
      <button key={index} type="button" onClick={() => onDraw(index)}>
        <Card color={color} />
      </button>
    ))}
    <button type="button" onClick={() => onDraw(null)} disabled={deckSize === 0}>
      Deck ({deckSize})
    </button>
  </div>
);

export default CardRow;
