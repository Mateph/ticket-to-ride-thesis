// One train card as a small colored chip
const Card = (color) => (
  <span className={`card card-${color}`}>
    {color}
  </span>
);

export default Card;