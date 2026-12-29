// Die Regeln für sich, ohne Anzeige: Stellungen, die im Spiel so selten sind, dass sie sonst niemand prüft.
import assert from "node:assert/strict";
import { test } from "node:test";
import { at, play, sum } from "../js/capture.js";
import { DECK, shuffled } from "../js/deck.js";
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
