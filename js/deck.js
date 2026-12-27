// Das Hanafuda-Deck ohne Texte und Anzeige: So brauchen es auch die Regeln, die KI und der Server (server/konten/partien.mjs), der sie in Node.js
// ausführt. Darum importiert diese Datei nichts, und was der Server sonst noch braucht (capture.js, koikoi-engine.js, ai.js, koikoi-ai.js, opponents.js), kommt ebenso ohne Browser aus.
// 12 Monate mit je 4 Karten. Die id ist zugleich der Dateiname des Kartenbilds in vendor/cards-…/.
//
// type: hikari (Licht, 20) · tane (Tier/Gegenstand, 10) · tanzaku (Schleife, 5) · kasu (1)
// ribbon: poem (rot mit Gedicht) · red · blue
export const TYPES = {
  hikari: { kanji: "光", points: 20 },
  tane: { kanji: "種", points: 10 },
  tanzaku: { kanji: "短", points: 5 },
  kasu: { kanji: "カス", points: 1 },
};

// Je Monat: [Typ, Motiv, Kanji] bzw. [tanzaku, Farbe]; der Rest sind Kasu
const SPECIAL = [
  [["hikari", "kranich", "鶴"], ["tanzaku", "poem"]],
  [["tane", "buschsaenger", "鶯"], ["tanzaku", "poem"]],
  [["hikari", "vorhang", "幕"], ["tanzaku", "poem"]],
  [["tane", "kuckuck", "鵑"], ["tanzaku", "red"]],
  [["tane", "bruecke", "橋"], ["tanzaku", "red"]],
  [["tane", "schmetterlinge", "蝶"], ["tanzaku", "blue"]],
  [["tane", "eber", "猪"], ["tanzaku", "red"]],
  [["hikari", "vollmond", "月"], ["tane", "wildgaense", "雁"]],
  [["tane", "sakeschale", "盃"], ["tanzaku", "blue"]],
  [["tane", "hirsch", "鹿"], ["tanzaku", "blue"]],
  [["hikari", "dichter", "雨"], ["tane", "schwalbe", "燕"], ["tanzaku", "red"]],
  [["hikari", "phoenix", "鳳"]],
];

export const DECK = SPECIAL.flatMap((special, i) => {
  const mm = String(i + 1).padStart(2, "0");
  const cards = special.map(([type, a, kanji]) => type === "tanzaku"
    ? { id: `${mm}-tanzaku`, month: i, type, ribbon: a, motif: a }
    : { id: `${mm}-${type}`, month: i, type, motif: a, kanji });
  const kasu = 4 - special.length;
  for (let n = 1; n <= kasu; n++) {
    cards.push({ id: kasu === 1 ? `${mm}-kasu` : `${mm}-kasu-${n}`, month: i, type: "kasu", motif: "kasu" });
  }
  return cards;
});

// Fisher-Yates, ohne das Original zu verändern. random: fair, wenn niemand vorhersagen können soll, was kommt; sonst reicht der schnellere Zufall
export const fair = () => crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;
export function shuffled(list, random = Math.random) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
