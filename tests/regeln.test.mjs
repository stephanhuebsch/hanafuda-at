// Die Regeln für sich, ohne Anzeige: Stellungen, die im Spiel so selten sind, dass sie sonst niemand prüft.
import assert from "node:assert/strict";
import { test } from "node:test";
import { at, play, sum } from "../js/capture.js";
import { DECK, shuffled } from "../js/deck.js";
import { quickPoints as quick88 } from "../js/hachihachi-ai.js";
import * as hachi from "../js/hachihachi-engine.js";
import { CLASSIC, NINTENDO } from "../js/hachihachi-values.js";
import { quickPoints } from "../js/koikoi-ai.js";
import * as koikoi from "../js/koikoi-engine.js";

const ids = (...names) => names.map(at);
// Spieler 0 hat mit der Kirschblütenschau „Koi-Koi“ gesagt und nimmt jetzt eine Weide, seine zehnte Kasu: Der Regen verdirbt die Schau, dafür sind die Zehn Kasu neu
function rainy({ hand = [], once = koikoi.NINTENDO.once, ...more } = {}) {
  const s = koikoi.newMatch({ ...koikoi.NINTENDO, rain: true, instant: false, once }, 3, 0), willow = ids("11-kasu", "11-tanzaku");
  const taken = [...ids("03-hikari", "09-tane"), ...DECK.flatMap((c, i) => (c.type === "kasu" && ["01", "02", "04", "05"].includes(c.id.slice(0, 2)) ? [i] : []))];
  const rest = DECK.map((_, i) => i).filter((i) => ![...taken, ...willow, ...ids(...hand)].includes(i)), last = rest.find((i) => DECK[i].id === "08-hikari");
  Object.assign(s, { hands: [[willow[0], ...ids(...hand)], rest.filter((i) => DECK[i].id.startsWith("10"))], field: [willow[1]], taken: [taken, []], koi: [1, 0], best: [5, 0], firm: [0, 0], ...more });
  s.deck = rest.filter((i) => i !== last && !s.hands[1].includes(i)).concat(last); // passt zu nichts auf dem Tisch
  assert.ok(koikoi.valid(s));
  play(s, willow[0]);
  koikoi.draw(s);
  return s;
}

test("Verdirbt der Regen eine Schau, führt eine neue Kombination im selben Zug trotzdem zur Frage", () => {
  const s = rainy({ hand: ["12-hikari"], once: false });
  assert.deepEqual([s.phase, s.turn], ["decide", 0]);
  koikoi.decide(s, true);
  assert.deepEqual([s.best, s.firm, s.turn], [[1, 0], [1, 0], 1]);
  const last = rainy(); // und mit der letzten Handkarte zum Gewinn
  assert.deepEqual([last.phase, last.result?.winner, last.result?.points], ["roundEnd", 0, 1]);
});

test("Verdirbt der Regen nur etwas, geht es ohne Frage weiter", () => {
  const s = rainy({ hand: ["12-hikari"], firm: [1, 0], best: [6, 0] }); // die Zehn Kasu gab es schon
  assert.deepEqual([s.phase, s.turn, s.best, s.firm], ["play", 1, [1, 0], [1, 0]]);
});

test("Partien von vorher laufen nach der alten Regel zu Ende", () => {
  const s = rainy({ hand: ["12-hikari"], firm: undefined });
  assert.deepEqual([s.phase, s.turn, s.best, s.firm], ["play", 1, [1, 0], undefined]);
});

test("Nach Nintendo sagt man je Runde nur einmal „Koi-Koi“, die nächste Kombination beendet sie", () => {
  const { sake, once } = koikoi.NINTENDO;
  assert.deepEqual([sake, once], [true, true]);
  const s = rainy({ hand: ["12-hikari"] });
  assert.deepEqual([s.phase, s.result?.winner], ["roundEnd", 0]); // „Koi-Koi“ hat er schon gesagt
});

test("Der Regen verdirbt die Schau: gar nicht, nur mit dem Dichter im Regen, mit jeder Karte der Weide", () => {
  const viewing = ids("03-hikari", "08-hikari", "09-tane"), worth = (rain, ...more) => sum(koikoi.yakuOf([...viewing, ...ids(...more)], { ...koikoi.NINTENDO, rain }));
  for (const [rain, dry, poet, swallow] of [[false, 10, 10, 10], ["poet", 10, 0, 10], [true, 10, 0, 0]]) {
    assert.deepEqual([worth(rain), worth(rain, "11-hikari"), worth(rain, "11-tane"), worth(rain, "11-tanzaku"), worth(rain, "11-kasu")], [dry, poet, swallow, swallow, swallow], String(rain));
  }
});

test("Die KI zählt Kombinationen genauso wie die Regeln", () => {
  for (let i = 0; i < 6000; i++) {
    const rules = { ...Object.fromEntries(Object.keys(koikoi.NINTENDO).map((id) => [id, Math.random() < .5])), rain: [false, "poet", true][i % 3] }, cards = shuffled(DECK.map((_, k) => k)).slice(0, i % 40);
    assert.equal(quickPoints(cards, rules), sum(koikoi.yakuOf(cards, rules)), JSON.stringify({ rules, cards }));
  }
});

/* ---------- Hachi-Hachi, wie Nintendo es erklärt (s. js/hachihachi-values.js) ---------- */
const { cards: always, ...FORMER } = NINTENDO; // wie die Regeln bis Version 391 hießen
// Ein Stand mitten in der Runde: taken sind die gewonnenen Karten der drei, am Zug ist Spieler 0
const table = (rules, taken, more) => Object.assign(hachi.newMatch(rules, 3, 0), { taken, handYaku: [[], [], []], factor: 1, carry: [], phase: "decide", ...more });
const stop = (s) => { hachi.decide(s, false); return s.result.delta; };
// Verteilt alle 48 Karten: je Spieler [Lichter, Tane, Schleifen, Kasu], so gemischt, dass Spieler 0 keine Kombination hat. Zwei Kasu von Spieler 0 kommen erst mit dem letzten Zug dazu
function playedOut(rules, shares, more) {
  const pool = { hikari: [1, 3, 8, 11, 12], tane: [2, 4, 7, 5, 6, 8, 9, 10, 11], tanzaku: [1, 6, 4, 5, 2, 9, 7, 11, 3, 10] };
  const kasu = DECK.map((c, i) => i).filter((i) => DECK[i].type === "kasu"), taken = shares.map(([lights, tane, ribbons, plain]) =>
    [["hikari", lights], ["tane", tane], ["tanzaku", ribbons]].flatMap(([type, n]) => pool[type].splice(0, n).map((m) => at(`${String(m).padStart(2, "0")}-${type}`))).concat(kasu.splice(0, plain)));
  const [x, y] = taken[0].splice(-shares[0][3], 2), s = table(rules, taken, { hands: [[], [], []], field: [x], deck: [y], phase: "draw", ...more });
  hachi.draw(s);
  return s.result;
}

test("Hachi-Hachi: Wer als Einziger unter 88 liegt, zahlt beiden anderen je die Hälfte, zwei zahlen dem dritten alles", () => {
  const one = [[2, 4, 4, 10], [2, 3, 4, 6], [1, 2, 2, 8]];
  assert.deepEqual(playedOut(NINTENDO, one).points, [110, 96, 58]);
  assert.deepEqual(playedOut(NINTENDO, one).delta, [15, 15, -30]);
  assert.deepEqual(playedOut(NINTENDO, one, { factor: 2 }).delta, [30, 30, -60]);
  for (const rules of [CLASSIC, FORMER]) assert.deepEqual(playedOut(rules, one).delta, [22, 8, -30]);
  const odd = playedOut(NINTENDO, [[2, 4, 4, 11], [2, 3, 4, 6], [1, 2, 2, 7]]); // 31 geht nicht auf
  assert.deepEqual([odd.points, odd.delta], [[111, 96, 57], [16, 15, -31]]);
  const two = playedOut(NINTENDO, [[1, 4, 3, 5], [1, 1, 3, 9], [3, 4, 4, 10]]);
  assert.deepEqual([two.points, two.kind, two.winner, two.delta], [[80, 54, 130], "cards", 2, [-8, -34, 42]]);
  assert.deepEqual(two.items.map((x) => [x.id, x.from, x.to, x.amount]), [["cardPoints", 0, 2, 8], ["cardPoints", 1, 2, 34]]);
});

test("Hachi-Hachi: Besonderes kommt nach Nintendo zu den Kartenpunkten dazu", () => {
  const kasu = [[1, 4, 3, 3], [1, 1, 1, 5], [3, 4, 6, 16]], result = playedOut(NINTENDO, kasu); // mit dem Dichter und der Schwalbe sind es 18 oder mehr
  assert.deepEqual([result.points, result.kind, result.winner], [[78, 40, 146], "special", 2]);
  const { points } = result.yaku[0];
  assert.deepEqual(result.delta, [-points - 10, -points - 48, 2 * points + 58]);
  const lone = playedOut(CLASSIC, kasu); // klassisch gilt nur das Besondere
  assert.deepEqual(lone.delta, [-lone.yaku[0].points, -lone.yaku[0].points, 2 * lone.yaku[0].points]);
});

test("Hachi-Hachi: Nach Nintendo zählen die Kartenpunkte auch, wenn eine Kombination die Runde beendet", () => {
  const red = ids("01-tanzaku", "02-tanzaku", "03-tanzaku"), mine = [...red, ...ids("01-hikari")];
  const rich = ids("03-hikari", "08-hikari", "12-hikari", "02-tane", "04-tane", "05-tane"), poor = ids("11-hikari");
  assert.deepEqual([mine, rich, poor].map(hachi.cardPoints), [35, 90, 20]);
  assert.deepEqual(stop(table(NINTENDO, [mine, rich, poor])), [70 - 53, -35 + 53 + 68, -35 - 68]);
  assert.deepEqual(stop(table(FORMER, [mine, rich, poor])), [70, -35, -35]);
  assert.deepEqual(stop(table(NINTENDO, [mine, poor, []])), [70, -35, -35]); // alle unter 88: Niemand bekommt Kartenpunkte
  // Ein anderer hat weitergespielt: Er zahlt für beide und jedem die Hälfte seiner Kombination
  const blue = ids("06-tanzaku", "09-tanzaku", "10-tanzaku");
  assert.deepEqual(stop(table(NINTENDO, [mine, blue, poor], { goneOn: [0, 35, 0] })), [70 + 18, -70 - 36, 18]);
  // Selbst weitergespielt, und niemand schafft mehr etwas: die Hälfte, dazu die Kartenpunkte
  const s = table(NINTENDO, [mine, rich, poor], { hands: [[], [], []] });
  hachi.decide(s, true);
  assert.deepEqual([s.result.kind, s.result.delta], ["half", [36 - 53, -18 + 53 + 68, -18 - 68]]);
});

test("Hachi-Hachi: Sieben Schleifen ersetzen nach Nintendo auch rote und blaue zusammen, und danach darf man aufhören", () => {
  const six = ids("01-tanzaku", "02-tanzaku", "03-tanzaku", "06-tanzaku", "09-tanzaku", "10-tanzaku"), seven = [...six, ...ids("04-tanzaku")], of = (cards, rules) => hachi.yakuOf(cards, rules).map((y) => y.id);
  assert.deepEqual([of(six, NINTENDO), of(seven, NINTENDO)], [["poetry", "blues"], ["sevenRibbons"]]);
  assert.deepEqual([of(seven, FORMER), of(seven, CLASSIC)], [["poetry", "blues"], ["sevenRibbons", "poetry", "blues"]]);
  for (const [rules, phase, turn] of [[NINTENDO, "decide", 0], [FORMER, "play", 1]]) {
    const s = table(rules, [six, [], []], { goneOn: [70, 0, 0], field: ids("04-kasu-1"), deck: ids("04-tanzaku"), phase: "draw", hands: [ids("12-hikari"), ids("12-kasu-1"), ids("12-kasu-2")] });
    hachi.draw(s);
    assert.deepEqual([s.phase, s.turn], [phase, turn]);
  }
});

test("Hachi-Hachi: Von zwei Drillingen auf der Hand zählt nach Nintendo nur der höhere", () => {
  const plain = ids("02-tane", "02-kasu-1", "02-kasu-2", "10-tane", "10-kasu-1", "10-kasu-2", "01-hikari"), standing = ids("02-tane", "02-kasu-1", "02-kasu-2", "04-tane", "04-kasu-1", "04-kasu-2", "01-hikari");
  const of = (hand, rules) => hachi.handYaku(hand, rules).map((y) => [y.id, y.points, y.cards.length]);
  assert.deepEqual([of(plain, NINTENDO), of(standing, NINTENDO)], [[["triplet", 10, 3]], [["standing", 15, 3]]]);
  assert.deepEqual(hachi.handYaku(standing, NINTENDO)[0].cards, ids("04-tane", "04-kasu-1", "04-kasu-2"));
  assert.deepEqual([of(plain, FORMER), of(standing, CLASSIC)], [[["twoTriplets", 30, 6]], [["tripletStanding", 84, 6]]]);
});

test("Hachi-Hachi: Die KI zählt Kombinationen genauso wie die Regeln", () => {
  for (let i = 0; i < 6000; i++) {
    const rules = { values: ["nintendo", "kan"][i % 2], cards: [true, false, undefined][i % 3], boarDeer: Math.random() < .5 }, cards = shuffled(DECK.map((_, k) => k)).slice(0, i % 40);
    assert.equal(quick88(cards, rules), sum(hachi.yakuOf(cards, rules)), JSON.stringify({ rules, cards }));
  }
});
