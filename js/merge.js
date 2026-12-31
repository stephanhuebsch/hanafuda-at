// Führt zwei Spielstände zusammen, die auf verschiedenen Geräten weitergegangen sind. Reine Rechnung, ohne Anzeige und Speicher.
// base ist der Stand, den beide zuletzt gemeinsam hatten; daran sieht man, wer was geändert hat:
//  - Nur eine Seite hat etwas geändert: Das gilt.
//  - Zähler (Münzen, Siege, gelegte Karten): Was auf beiden Seiten dazukam oder wegging, zählt zusammen. Bestwerte: der höhere.
//  - Listen (Gekauftes, Erfolge, eigene Decks): Was eine Seite dazugetan oder gelöscht hat, gilt. Wurde auf beiden dasselbe gekauft, kostet es nur einmal.
//  - Eine einzelne Wahl (Hintergrund, laufende Partie …): mine gewinnt, also das Gerät, das gerade abgleicht.
// Ein neues Feld im Spielstand (DEFAULTS in store.js), das zählt oder sammelt, hier eintragen; sonst gewinnt mine.
const COUNT = new Set(["coins", "throws", "thrown"]);
const BEST = new Set(["best", "top"]); // in der Statistik, s. best() in store.js
const isObject = (v) => !!v && typeof v === "object" && !Array.isArray(v);

// Gleicher Inhalt? Die Reihenfolge der Felder zählt nicht, sie hängt von der Version der App ab
export function same(a, b) {
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => same(v, b[i]));
  if (!isObject(a) || !isObject(b)) return false;
  return [...new Set([...Object.keys(a), ...Object.keys(b)])].every((key) => same(a[key], b[key]));
}

// Ein Wert: rule entscheidet, wenn beide ihn geändert haben, auch wenn jetzt bei beiden dasselbe steht: Zwei Geräte mit je einem Sieg mehr sind zwei Siege
const pick = (base, mine, theirs, rule) => (same(mine, base) ? theirs : same(theirs, base) ? mine : rule(base, mine, theirs));
// Jedes Feld für sich; undefined heißt: gibt es nicht
function fields(base, mine, theirs, rule) {
  const [b, m, t] = [base, mine, theirs].map((v) => (isObject(v) ? v : {})), out = {};
  for (const key of new Set([...Object.keys(t), ...Object.keys(m)])) {
    const value = pick(b[key], m[key], t[key], rule(key));
    if (value !== undefined) out[key] = value;
  }
  return out;
}

const mineWins = () => (base, mine) => mine;
const count = (base = 0, mine = 0, theirs = 0) => theirs + mine - base;
const counter = (...values) => Math.max(0, count(...values));
// Kleiner als zuvor wird ein Bestwert nur durch Zurücksetzen
const best = (base = 0, mine = 0, theirs = 0) => (mine < base ? mine : theirs < base ? theirs : Math.max(mine, theirs));
const list = (base = [], mine = [], theirs = []) => [...theirs.filter((v) => mine.includes(v) || !base.includes(v)), ...mine.filter((v) => !theirs.includes(v) && !base.includes(v))];
const stat = (key) => (BEST.has(key) ? best : key === "streak" ? mineWins() : counter);
const inside = (rule) => (...values) => fields(...values, rule);
function decks(...values) {
  const byId = values.map((v = []) => Object.fromEntries(v.map((d) => [d.id, d])));
  return Object.values(fields(...byId, () => (base, mine, theirs) => mine ?? theirs)); // hier geändert, dort gelöscht: bleibt
}

const RULES = {
  stats: inside(() => inside(stat)), plays: inside(() => counter),
  cards: list, owned: list, marks: inside(() => list),
  finish: inside(mineWins), matches: inside(mineWins), lostTo: inside(mineWins), decks,
};
// winsBefore darf unter null liegen, s. resetWins() in store.js. Haben beide zurückgesetzt, gilt es nur einmal
const before = (base, mine, theirs) => (mine === theirs ? mine : count(base, mine, theirs));
const ruleOf = (key) => RULES[key] || (key === "winsBefore" ? before : COUNT.has(key) ? counter : mineWins());

// price: Gekauftes → was es gekostet hat, s. priceOf() in designs.js
// origin: der Stand gleich nach dem Einlesen einer Sicherung. Haben beide seit base dieselbe eingelesen (restored), haben sie erst ab ihr wieder etwas gemeinsam
export function merge(base, mine, theirs, price = () => 0, origin = null) {
  if (origin && mine.restored && mine.restored === theirs.restored && mine.restored !== base.restored) base = origin;
  const all = fields(base, mine, theirs, ruleOf);
  const twice = (mine.owned || []).filter((item) => theirs.owned?.includes(item) && !base.owned?.includes(item)).reduce((sum, item) => sum + price(item), 0);
  if (twice) all.coins = counter(base.coins, mine.coins, (theirs.coins || 0) + twice); // erst zurückgeben, dann nicht unter null: Wer zweimal alles ausgab, hat nichts
  return all;
}
