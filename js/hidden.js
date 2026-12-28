// Rechnen mit Karten, die dieses Gerät nicht kennt: Gegen einen Menschen (js/duel.js) verrät der Server weder die Hand des Gegners noch den Stapel, dort steht null.
// Damit Regeln und Tisch trotzdem wie immer arbeiten, liegt an ihrer Stelle irgendeine der unbekannten Karten. Stellt sich heraus, welche es wirklich
// ist, tauschen die beiden ihre Plätze. Solange beide verdeckt sind, sieht das niemand.
import { DECK, shuffled } from "./deck.js";

// Der Stand vom Server, mit Karten statt null
export function fillIn(state) {
  const s = structuredClone(state), known = new Set([...s.hands.flat(), ...s.deck, ...s.field, ...s.taken.flat(), s.drawn]);
  const rest = shuffled(DECK.map((_, c) => c).filter((c) => !known.has(c))), fill = (cards) => cards.map((c) => c ?? rest.pop());
  s.hands = s.hands.map(fill);
  s.deck = fill(s.deck);
  return s;
}

export const trade = (cards, a, b) => cards.map((c) => (c === a ? b : c === b ? a : c));
// Zwei verdeckte Karten tauschen: in den Händen und im Stapel
export function exchange(s, a, b) {
  s.hands = s.hands.map((hand) => trade(hand, a, b));
  s.deck = trade(s.deck, a, b);
}

// Welche Karten zu tauschen sind, damit wirklich card gespielt werden kann, damit wirklich card oben liegt und damit cards die Hand des Gegners ist; [] wenn es
// schon stimmt, sonst Paare
export const toPlay = (s, who, card) => (s.hands[who].includes(card) ? [] : [[card, s.hands[who][Math.floor(Math.random() * s.hands[who].length)]]]);
export const toDraw = (s, card) => (s.deck.at(-1) === card ? [] : [[card, s.deck.at(-1)]]);
export function toHold(s, who, cards) {
  const wrong = s.hands[who].filter((c) => !cards.includes(c));
  return cards.filter((c) => !s.hands[who].includes(c)).map((c, i) => [c, wrong[i]]);
}

// Holt eine Entscheidung nach, ohne Anzeige. step kommt vom Server, s. stepFor() in server/konten/partien.mjs
export function follow(rules, s, { move, drawn }) {
  if (s.phase === "hands") rules.begin(s);
  if (move === "half") return rules.giveUp(s);
  if (s.phase === "decide") return rules.decide(s, move);
  if (s.phase === "pick") return rules.pick(s, move);
  const [card, target = null] = move;
  for (const pair of toPlay(s, s.turn, card)) exchange(s, ...pair);
  rules.play(s, card, target);
  for (const pair of toDraw(s, drawn)) exchange(s, ...pair);
  rules.draw(s);
}
// Was von der Hand übrig ist, die der Gegner in dieser Runde bekam
export const leftOf = (s, hand) => hand.filter((c) => !s.field.includes(c) && !s.taken.some((cards) => cards.includes(c)));
