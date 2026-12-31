// Hachi-Hachi zu dritt: nur die Regeln, ohne Anzeige. Wie eine Partie gespeichert ist und wie ein Zug abläuft, steht
// in capture.js. Die Spieler 1 und 2 sind die KI; gespielt wird reihum 0, 1, 2.
//
// phase: hands (Handkombinationen ansehen) → play → draw → pick → decide (nur mit neuer Kombination: aufhören oder
// weiterspielen) → play (der nächste) … → roundEnd → matchEnd
//
// Alle Punkte wandern von Spieler zu Spieler, ihre Summe ist immer null. Mit dem Feldfaktor (1, 2 oder 4) wird jede
// Zahlung malgenommen.
import { at, complete, expect, monthOf, stuck, sum } from "./capture.js";
import * as turn from "./capture.js";
import { DECK, TYPES, fair, shuffled } from "./deck.js";
import { VALUES, former, over16, over168 } from "./hachihachi-values.js";

export const HAND = 7; // Karten für jeden, also auch Züge je Runde
const PLAYERS = [0, 1, 2], FIELD = 6;
export const PAR = 88; // ein Drittel aller 264 Kartenpunkte
const WILLOW = 10, PAULOWNIA = 11; // die Weide zählt auf der Hand und bei 16 Kasu immer als Kasu
const STANDING = [3, 4, 6]; // Glyzinie, Iris, Buschklee

const BRIGHTS = ["01-hikari", "03-hikari", "08-hikari", "12-hikari"].map(at), RAIN = at("11-hikari"), PHOENIX = at("12-hikari");
export const SETS = {
  fourBrights: BRIGHTS,
  poetry: ["01-tanzaku", "02-tanzaku", "03-tanzaku"].map(at),
  blues: ["06-tanzaku", "09-tanzaku", "10-tanzaku"].map(at),
  boarDeer: ["07-tane", "10-tane", "06-tane"].map(at),
};

const others = (who) => PLAYERS.filter((p) => p !== who);
const ofType = (cards, type) => cards.filter((c) => DECK[c].type === type && monthOf(c) !== WILLOW);
export const kasuOf = (cards) => cards.filter((c) => DECK[c].type === "kasu" || monthOf(c) === WILLOW);
export const cardPoints = (cards) => cards.reduce((n, c) => n + TYPES[DECK[c].type].points, 0);

// ---------- Kombinationen ----------
// Beide Listen: [{ id, points, cards }], ohne Feldfaktor; die id ist auch der Schlüssel für den Namen in den Spielregeln

// Auf der Hand nach dem Austeilen: höchstens eine aus gleichen Monaten und eine aus vielen Kasu
export function handYaku(hand, rules) {
  const value = VALUES[rules.values], list = [];
  const add = (id, cards) => list.push({ id, points: value[id], cards });

  const months = Array.from({ length: 12 }, (_, m) => hand.filter((c) => monthOf(c) === m));
  const of = (n) => months.filter((cards) => cards.length === n);
  const four = of(4), three = of(3), two = of(2);
  const stands = (cards) => STANDING.includes(monthOf(cards[0])) || (monthOf(cards[0]) === PAULOWNIA && !cards.includes(PHOENIX)), standing = three.filter(stands).length;
  if (four.length && three.length) add("fourTriplet", hand);
  else if (four.length && two.length) add("fourPair", hand);
  else if (four.length) add("four", four[0]);
  else if (three.length === 2 && (rules.bothHands || former(rules))) add(["twoTriplets", "tripletStanding", "twoStanding"][standing], three.flat());
  else if (three.length && two.length === 2) add("tripletPairs", hand);
  else if (three.length) add(standing ? "standing" : "triplet", three.find(stands) ?? three[0]);
  else if (two.length === 3) add("threePairs", two.flat());

  const [brights, tane, ribbons] = ["hikari", "tane", "tanzaku"].map((type) => ofType(hand, type).length);
  if (brights + tane === 0) add(ribbons === 0 ? "onlyKasu" : ribbons === 1 ? "oneRibbon" : "ribbonsKasu", hand);
  else if (brights + tane === 1 && !ribbons) add(brights ? "oneBright" : "oneTane", hand);

  if (list.length === 2 && !rules.bothHands) return [list[0].points >= list[1].points ? list[0] : list[1]];
  return list;
}

// Aus den genommenen Karten: Wer eine davon hat, darf die Runde beenden
export function yakuOf(taken, rules) {
  const value = VALUES[rules.values], list = [];
  const add = (id, cards) => list.push({ id, points: value[id], cards });
  const has = (id) => SETS[id].every((c) => taken.includes(c));
  if (has("fourBrights")) {
    if (taken.includes(RAIN)) add("fiveBrights", [...BRIGHTS, RAIN]);
    else add("fourBrights", BRIGHTS);
  }
  // Bei Nintendo ersetzen sieben Schleifen die roten und die blauen, auch wenn beide zusammen mehr wert wären; früher blieben sie dann stehen
  const ribbons = ofType(taken, "tanzaku"), sets = ["poetry", "blues"].filter(has), seven = ribbons.length >= 7;
  const instead = rules.values === "nintendo" && seven, kept = former(rules) && sets.length === 2;
  if (seven && !(instead && kept)) add("sevenRibbons", ribbons);
  if (!instead || kept) sets.forEach((id) => add(id, SETS[id]));
  if (rules.boarDeer && has("boarDeer")) add("boarDeer", SETS.boarDeer);
  return list;
}

// Besonderes: [{ who, id, points, cards }]. Mit der Regel cards kommt es in jeder Runde dazu, alles, was zutrifft. Sonst zählt es nur, wenn alle Karten gespielt
// sind und niemand eine Kombination aus yakuOf hat, und davon nur das Erste
export const SPECIAL = ["all88", "points168", "sixteenKasu"];
function specialsOf(s) {
  const points = s.taken.map(cardPoints), kasu = s.taken.map(kasuOf), { values } = s.rules, value = VALUES[values], list = [];
  if (points.every((p) => p === PAR)) list.push({ who: s.dealer, id: "all88", points: value.all88, cards: [] });
  const high = points.findIndex((p) => p >= 168), many = kasu.findIndex((cards) => cards.length >= 16);
  if (high >= 0) list.push({ who: high, id: "points168", points: value.points168 + over168(values, points[high] - 168), cards: s.taken[high] });
  if (many >= 0) list.push({ who: many, id: "sixteenKasu", points: value.sixteenKasu + over16(values, kasu[many].length - 16), cards: kasu[many] });
  return s.rules.cards ? list : list.slice(0, 1);
}

// ---------- Austeilen ----------
// Lichtkarten auf dem Tisch: Weide und Paulownie vervierfachen, die anderen verdoppeln. Jede gilt eine Runde lang,
// die höchste zuerst; der Rest wandert in carry und gilt in den nächsten Runden
const factorOf = (c) => (DECK[c].type !== "hikari" ? 1 : monthOf(c) >= WILLOW ? 4 : 2);

function deal(s) {
  do {
    s.deck = shuffled(DECK.map((_, i) => i), fair);
    s.hands = PLAYERS.map(() => s.deck.splice(0, HAND)); // unsortiert, wie sie in die Hand kommen
    s.field = s.deck.splice(0, FIELD);
  } while (stuck(s.field));
  const factors = [...s.carry, ...s.field.map(factorOf).filter((f) => f > 1)].sort((a, b) => b - a);
  Object.assign(s, {
    turn: s.dealer, phase: "hands", taken: [[], [], []], drawn: null, result: null, factor: factors[0] ?? 1, carry: factors.slice(1),
    handYaku: s.hands.map((hand) => handYaku(hand.toSorted((a, b) => a - b), s.rules)), // sortiert, damit man sie im Fenster erkennt
    goneOn: [0, 0, 0], // so viel waren die Kombinationen wert, mit denen jemand weitergespielt hat
    firstOn: null, // wer zuerst weitergespielt hat
    fed: {}, // abgelegte Karte → { by, helps }: Wem sie eine Kombination vollenden könnte, s. feed()
  });
  return s;
}

export const newMatch = (rules, rounds, dealer = Math.floor(Math.random() * 3)) =>
  deal({ rules: { ...rules }, rounds, round: 1, dealer, scores: [0, 0, 0], carry: [] });

// Die Handkombinationen sind gezeigt. Bezahlt werden sie erst am Ende der Runde, denn sie können noch verfallen
export function begin(s) {
  expect(s, "hands");
  s.phase = "play";
}

// ---------- Ein Zug ----------
export function play(s, card, target = null) {
  const who = s.turn, got = turn.play(s, card, target);
  if (!got.length) feed(s, who, card);
  return got;
}

export const draw = (s) => turn.draw(s, check);
export const pick = (s, target) => turn.pick(s, target, check);

// Haftung: Fehlt jemandem nur noch eine Karte zu Vier Lichtern, roten oder blauen Schleifen (oder Eber, Hirsch und
// Schmetterlingen) und legt ein anderer sie oder eine desselben Monats ab, dann zahlt dieser allein, wenn die
// Kombination im nächsten Zug damit gelingt. Mit der letzten Handkarte hat man keine Wahl, sie zählt nicht
function feed(s, by, card) {
  delete s.fed[card];
  if (!s.hands[by].length) return;
  const helps = others(by).map((who) => {
    const near = Object.entries(SETS).filter(([id, cards]) => {
      const missing = cards.filter((c) => !s.taken[who].includes(c));
      return (id !== "boarDeer" || s.rules.boarDeer) && missing.length === 1 && monthOf(missing[0]) === monthOf(card);
    });
    return { who, ids: near.map(([id]) => id) };
  }).filter((h) => h.ids.length);
  if (helps.length) s.fed[card] = { by, helps };
}

const worthOf = (s, who) => sum(yakuOf(s.taken[who], s.rules));

// Der Wert ändert sich nur mit einer neuen Kombination; weniger wird er, wenn nach den roten und blauen auch sieben Schleifen gelingen
function check(s) {
  const worth = worthOf(s, s.turn);
  if (!worth || worth === s.goneOn[s.turn]) next(s);
  else if (s.hands[s.turn].length) s.phase = "decide";
  else stop(s); // mit leerer Hand ist nichts mehr zu holen
}

function next(s) {
  // Wer am Zug war, hatte seine Gelegenheit: Für ihn haftet niemand mehr
  for (const [card, { helps }] of Object.entries(s.fed)) {
    s.fed[card].helps = helps.filter((h) => h.who !== s.turn);
    if (!s.fed[card].helps.length || !s.field.includes(+card)) delete s.fed[card];
  }
  if (s.hands.some((hand) => hand.length)) {
    s.turn = (s.turn + 1) % 3;
    s.phase = "play";
  } else exhausted(s);
}

// Mit einer neuen Kombination: weiterspielen (on) oder die Runde beenden
export function decide(s, on) {
  expect(s, "decide");
  if (!on) return stop(s);
  s.goneOn[s.turn] = worthOf(s, s.turn);
  s.firstOn ??= s.turn;
  next(s);
}

// Wer weitergespielt hat, darf die Runde zu Beginn seines Zugs doch noch beenden, für die Hälfte
export const canGiveUp = (s) => s.phase === "play" && s.goneOn[s.turn] > 0;
export function giveUp(s) {
  if (!canGiveUp(s)) throw new Error("Aufgeben geht nur, wenn man weitergespielt hat");
  const paid = ledger(s);
  half(s, paid, s.turn);
  finish(s, "half", s.turn, paid, { yaku: yakuOf(s.taken[s.turn], s.rules) });
}

// ---------- Abrechnung ----------
// Buchführung einer Runde: paid.delta sind die Punkte je Spieler, paid.items die einzelnen Posten
function ledger(s) {
  const paid = { delta: [0, 0, 0], items: [] };
  // full zahlt from an to, mit dem Feldfaktor; bei pay() ist amount noch ohne ihn
  paid.exact = (id, from, to, full) => {
    if (!full) return;
    paid.delta[from] -= full;
    paid.delta[to] += full;
    paid.items.push({ id, from, to, amount: full });
  };
  paid.pay = (id, from, to, amount) => paid.exact(id, from, to, amount * s.factor);
  return paid;
}
const fromAll = (paid, id, who, amount) => others(who).forEach((from) => paid.pay(id, from, who, amount));
const halfOf = (points) => Math.ceil(points / 2); // Nintendos Werte sind teils ungerade
// Kartenpunkte mit der Regel cards: Wer unter 88 liegt, zahlt, was ihm fehlt. Einer allein zahlt beiden anderen je die Hälfte (bleibt ein Punkt übrig, bekommt ihn, wer
// mehr Karten hat), zwei zahlen dem dritten. Endet die Runde so früh, dass alle drei darunter liegen, ist niemand da, der etwas bekäme
export function payCards(points, factor, pay) {
  const low = PLAYERS.filter((p) => points[p] < PAR), rest = PLAYERS.filter((p) => points[p] >= PAR).sort((a, b) => points[b] - points[a]);
  for (const from of rest.length ? low : []) {
    const owed = (PAR - points[from]) * factor;
    if (rest.length === 1) pay(from, rest[0], owed);
    else {
      pay(from, rest[0], Math.ceil(owed / 2));
      pay(from, rest[1], Math.floor(owed / 2));
    }
  }
}
const half = (s, paid, who) => yakuOf(s.taken[who], s.rules).forEach((y) => fromAll(paid, y.id, who, halfOf(y.points)));

function finish(s, kind, winner, paid, more = {}) {
  if (!more.voided) {
    PLAYERS.forEach((who) => s.handYaku[who].forEach((y) => fromAll(paid, y.id, who, y.points)));
    if (s.rules.handBonus) handBonus(s, paid);
    if (s.rules.cards) {
      if (!s.rules.blowOut) specialsOf(s).forEach((x) => fromAll(paid, x.id, x.who, x.points));
      payCards(s.taken.map(cardPoints), s.factor, (from, to, full) => paid.exact("cardPoints", from, to, full));
    }
  }
  PLAYERS.forEach((who) => { s.scores[who] += paid.delta[who]; });
  s.result = { kind, winner, points: s.taken.map(cardPoints), delta: paid.delta, items: paid.items, yaku: [], ...more };
  s.phase = "roundEnd";
}

// Zusatzpunkte für Handkombinationen: den vierten zum Drilling genommen, oder trotz vieler Kasu über 88 gekommen
const TRIPLETS = ["triplet", "standing", "twoTriplets", "tripletStanding", "twoStanding", "tripletPairs"], ESCAPES = ["ribbonsKasu", "oneRibbon", "oneTane", "onlyKasu"];
function handBonus(s, paid) {
  const { bonus } = VALUES[s.rules.values];
  for (const who of PLAYERS) {
    const mine = s.taken[who];
    for (const y of s.handYaku[who]) {
      if (TRIPLETS.includes(y.id)) {
        const months = [...new Set(y.cards.map(monthOf))].filter((m) => y.cards.filter((c) => monthOf(c) === m).length === 3);
        for (const m of months) if (mine.filter((c) => monthOf(c) === m).length === 4) fromAll(paid, "caughtFourth", who, bonus);
      } else if (ESCAPES.includes(y.id) && cardPoints(mine) > PAR) fromAll(paid, "escaped", who, bonus);
    }
  }
}

// Der am Zug beendet die Runde und bekommt seine Kombinationen von beiden anderen. Einer allein zahlt für beide, wenn
// er dafür haftet oder wenn nur er weitergespielt hatte
function stop(s) {
  const who = s.turn, yaku = yakuOf(s.taken[who], s.rules), paid = ledger(s);
  const wentOn = others(who).filter((p) => s.goneOn[p]);
  for (const y of yaku) {
    const alone = liable(s, who, y) ?? (wentOn.length === 1 ? wentOn[0] : null);
    if (alone === null) fromAll(paid, y.id, who, y.points);
    else paid.pay(y.id, alone, who, y.points * 2);
  }
  if (s.rules.goOnPenalty) for (const p of wentOn) others(p).forEach((to) => paid.pay("goOnPenalty", p, to, halfOf(s.goneOn[p])));
  finish(s, "yaku", who, paid, { yaku });
}

function liable(s, who, y) {
  if (!s.rules.liability) return null;
  const id = y.id === "fiveBrights" ? null : y.id; // für Fünf Lichter haftet niemand
  const hit = Object.entries(s.fed).find(([card, { helps }]) => s.taken[who].includes(+card) && helps.some((h) => h.who === who && h.ids.includes(id)));
  return hit ? hit[1].by : null;
}

// Alle Handkarten sind gespielt, und niemand hat beendet
function exhausted(s) {
  const paid = ledger(s);
  if (s.firstOn !== null) { // wer weitergespielt und nichts mehr dazubekommen hat, bekommt die Hälfte
    PLAYERS.forEach((who) => { if (s.goneOn[who]) half(s, paid, who); });
    return finish(s, "half", s.firstOn, paid, { yaku: yakuOf(s.taken[s.firstOn], s.rules) });
  }
  const points = s.taken.map(cardPoints), specials = specialsOf(s), [special] = specials, voided = !!special && s.rules.blowOut;
  // Bei Gleichstand gewinnt, wer näher am Geber sitzt
  const order = PLAYERS.map((i) => (s.dealer + i) % 3), most = order.reduce((best, p) => (points[p] > points[best] ? p : best));
  if (!s.rules.cards || voided) specials.forEach((x) => fromAll(paid, x.id, x.who, x.points)); // sonst rechnet finish() auch das ab
  if (!s.rules.cards && !voided) PLAYERS.forEach((who) => { paid.delta[who] += (points[who] - PAR) * s.factor; });
  finish(s, special ? "special" : "cards", special ? special.who : most, paid, { yaku: specials.filter((x) => x.who === special.who), voided });
}

// Der Sieger der Runde gibt die nächste
export function nextRound(s) {
  expect(s, "roundEnd");
  if (s.round === s.rounds) { s.phase = "matchEnd"; return s; }
  s.dealer = s.result.winner;
  s.round++;
  return deal(s);
}

// Lässt sich mit diesem gespeicherten Stand weiterspielen?
export function valid(s) {
  try {
    return complete(s) && ["hands", "play", "draw", "pick", "decide", "roundEnd"].includes(s.phase) && [s.turn, s.dealer].every((p) => PLAYERS.includes(p))
      && [s.hands, s.taken, s.handYaku, s.goneOn, s.scores].every((x) => x.length === 3) && [1, 2, 4].includes(s.factor)
      && [...s.scores, ...s.goneOn, s.round, s.rounds].every(Number.isFinite) && s.round <= s.rounds
      && !!VALUES[s.rules.values] && (s.phase === "roundEnd") === !!s.result && (s.phase === "pick") === (s.drawn !== null);
  } catch { return false; }
}
