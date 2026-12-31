// Hachi-Hachi: die beiden Fassungen der Regeln und die Punktwerte der Kombinationen. Ohne Texte und Einstellungen, denn auch der Server rechnet damit.
//
// Die Quellen, verglichen im Dezember 2026:
// - nintendo.com/jp/others/hanafuda_kabufuda/howtoplay/88 (Punkte dort in den Grafiken 手役, 出来役 und 加点要素)
// - ja.wikipedia.org/wiki/八八 (nach Awaji Mamoru, „花札の遊び方“), asahi-net.or.jp/~rp9h-tkhs/hachihachi.htm
// - fudawiki.org/en/hanafuda/games/hachi-hachi, rulespal.com/hachi-hachi, houwow.vercel.app, boardgamearena.com
// Nintendo erklärt online eine vereinfachte Fassung, und so steht es dort:
// - runde Punkte; überschneiden sich Handkombinationen, gilt nur die höhere (手役が重複した場合、点数が高いほうの役を優先), auch von zwei Drillingen. Die
//   Tabelle „手役の重複（正式ルール）“ weiter unten auf der Seite rechnet in Kan und zählt zusammen, das ist hier „Klassisch“ und der Schalter bothHands
// - cards: Jede Runde bringt Handkombinationen, Kombinationen und Kartenpunkte zusammen (手役＋出来役＋取り札の合計), auch wenn jemand sie beendet oder
//   weitergespielt hat. Wer unter 88 liegt, zahlt, was ihm fehlt: einer allein den beiden anderen je die Hälfte, zwei dem dritten
// - Dreimal 88, 168 Kartenpunkte und Sechzehn Kasu sind 加点要素, kommen also dazu und schließen einander nicht aus
// - Sieben Schleifen machen rote und blaue ungültig (七短ができたら無効), auch beide zusammen
// Nichts sagt Nintendo dazu, was ist, wenn alle drei unter 88 liegen, weil die Runde früh endet (hier zahlt dann niemand), und was gilt, wenn nach dem
// Weiterspielen niemand mehr etwas schafft (hier die Hälfte, wie in den übrigen Quellen; ebenso, wenn man vorzeitig aufhört).
//
// „Klassisch“ ist, worin die übrigen Quellen übereinstimmen (Raum Tokyo).
//
// Bis Version 391 zählten die Kartenpunkte auch nach Nintendo nur, wenn niemand eine Kombination hatte. Partien von damals haben kein cards in ihren Regeln: Dann
// gilt alles, wie es war (former()), sonst ließen sie sich nicht mehr nachspielen
export const NINTENDO = { values: "nintendo", cards: true, boarDeer: true, bothHands: false, handBonus: false, blowOut: false, liability: false, goOnPenalty: true };
export const CLASSIC = { values: "kan", cards: false, boarDeer: false, bothHands: true, handBonus: true, blowOut: true, liability: true, goOnPenalty: false };
export const former = (rules) => rules.cards === undefined;

// Die Werte in Kan. Klassisch ist 1 Kan = 12 Punkte; Nintendo rechnet mit 5 Punkten und rundet einzelne Werte
const KAN = {
  triplet: 2, standing: 3, twoTriplets: 6, tripletStanding: 7, twoStanding: 8, threePairs: 4, four: 6, tripletPairs: 7, fourPair: 8, fourTriplet: 20,
  ribbonsKasu: 2, oneRibbon: 3, oneTane: 3, oneBright: 4, onlyKasu: 4,
  fiveBrights: 12, fourBrights: 10, sevenRibbons: 10, poetry: 7, blues: 7, boarDeer: 7,
  all88: 10, points168: 10, sixteenKasu: 12, bonus: 1,
};
const kan = (list, points) => Object.fromEntries(Object.entries(list).map(([id, n]) => [id, n * points]));
export const VALUES = {
  kan: kan(KAN, 12),
  nintendo: { ...kan(KAN, 5), ribbonsKasu: 15, oneRibbon: 20, oneTane: 20, oneBright: 20, onlyKasu: 25, tripletPairs: 30, fourPair: 35, fourTriplet: 50, fiveBrights: 75, sixteenKasu: 50 },
};
// Was jeder Punkt über 168 und jede Kasu-Karte über 16 dazu bringt
export const over168 = (values, n) => (values === "kan" ? n * 12 : 0);
export const over16 = (values, n) => (values === "kan" ? n * 24 : [0, 10, 25, 50][Math.min(n, 3)]);
