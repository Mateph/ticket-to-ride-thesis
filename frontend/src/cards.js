export const LOCOMOTIVE = "locomotive";

// ["red", "red", "locomotive"] -> { red: 2, locomotive: 1 }
export const countCards = (cards) =>
  cards.reduce((counts, card) => ({ ...counts, [card]: (counts[card] ?? 0) + 1 }), {});