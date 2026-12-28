// Statistik unter Einstellungen, Fortschritt. Gezählt wird in store.js: store.count("koikoi", "koi") erhöht einen Zähler.
import { isSignedIn } from "./account.js";
import { cardById, cardLabel } from "./cards.js";
import { FINISHES, renderFace } from "./designs.js";
import { avoid, foes } from "./duel.js";
import { t } from "./i18n.js";
import { OPPONENTS, rosterOf } from "./opponents.js";
import { openViewer } from "./viewer.js";
import * as store from "./store.js";

const FAVORITES = 4;
const GAMES = ["koikoi", "hachihachi"];

const $ = (id) => document.getElementById(id);
const element = (tag, className, ...content) => {
  const e = document.createElement(tag);
  if (className) e.className = className;
  e.append(...content);
  return e;
};
const rate = (part, all) => (all ? t("percent", Math.round((part / all) * 100)) : "–");
const list = (rows, className = "facts") => element("dl", className, ...rows.map(([name, value]) => element("div", "", element("dt", "", name), element("dd", "", String(value)))));

const basics = (s) => [
  [t("stat.played"), s.played],
  [t("stat.won"), s.won],
  [t("stat.rate"), rate(s.won, s.played)],
  [t("stat.best"), s.best || 0],
  [t("stat.time"), t("duration", s.time || 0)],
];

// Siege gegen jeden Gegner, von wie vielen Spielen
const opponents = (game, s) => [
  element("h4", "", t("stat.opponents")),
  list(OPPONENTS.filter(({ id }) => rosterOf(game).includes(id) || s[`played.${id}`]).map(({ id }) => [t(`level.${id}`), t("wonOf", s[`won.${id}`] || 0, s[`played.${id}`] || 0)])),
];

// Die Bilanz gegen jeden Menschen. Die kennt nur der Server, also kommt sie nach
function humans(game) {
  const box = element("div", "");
  if (isSignedIn()) foes(game).then(({ foes: all_, avoided }) => {
    if (game === GAMES[0]) renderAvoided(avoided);
    if (all_.length) box.append(element("h4", "", t("stat.humans")), list(all_.map(({ name, won, lost, tied }) => [name, t("duel.score", won, lost, tied)])));
  }, () => {}); // ohne Verbindung eben nicht
  return box;
}

// Wen man nicht mehr treffen will, für alle Spiele, s. avoidLines() in js/duel-dialogs.js
function renderAvoided(names) {
  $("avoided").replaceChildren(...(names.length ? [element("h3", "", t("avoid.title")), element("dl", "facts", ...names.map((name) => {
    const b = element("button", "text-btn", t("avoid.allow"));
    b.type = "button";
    b.addEventListener("click", () => {
      b.disabled = true;
      avoid(name, false).then(renderAvoided, () => { b.disabled = false; });
    });
    return element("div", "", element("dt", "", name), element("dd", "", b));
  }))] : []));
}

const yakuRows = (names, s) => list(names.map((n) => [n.textContent, s[`yaku.${n.dataset.t}`] || 0]));

// Gezählt in game-koikoi.js: rounds, roundsWon, koi, koiWon (danach die Runde gewonnen),
// top (meiste Punkte in einer Runde) und yaku.<Kombination>; deren Namen stehen in den Spielregeln
function koikoi(s) {
  const names = [...document.querySelectorAll("[data-game=koikoi] .yaku strong[data-t]")];
  return [
    list([
      ...basics(s),
      [t("stat.rounds"), s.rounds || 0],
      [t("stat.roundsWon"), s.roundsWon || 0],
      [t("stat.koi"), s.koi || 0],
      [t("stat.koiWon"), s.koiWon || 0],
      [t("stat.top"), s.top || 0],
    ]),
    ...opponents("koikoi", s),
    humans("koikoi"),
    element("h4", "", t("stat.yaku")),
    yakuRows(names, s),
  ];
}

// Gezählt in game-hachihachi.js: rounds, roundsWon, over88, goneOn, goneOnWon (danach mit einer neuen Kombination
// beendet), top und yaku.<Kombination>
function hachihachi(s) {
  const names = (part) => [...document.querySelectorAll(`[data-game=hachihachi] [data-part=${part}] .yaku strong[data-t]`)];
  return [
    list([
      ...basics(s),
      [t("stat.rounds"), s.rounds || 0],
      [t("stat.roundsWon"), s.roundsWon || 0],
      [t("stat.over88"), s.over88 || 0],
      [t("stat.goneOn"), s.goneOn || 0],
      [t("stat.goneOnWon"), s.goneOnWon || 0],
      [t("stat.top"), s.top || 0],
    ]),
    ...opponents("hachihachi", s),
    humans("hachihachi"),
    element("h4", "", t("stat.yakuHand")),
    yakuRows(names("hand"), s),
    element("h4", "", t("stat.yakuTaken")),
    yakuRows([...names("taken"), ...names("special")], s),
  ];
}

const SECTIONS = [
  { id: "koikoi", content: koikoi },
  { id: "hachihachi", content: hachihachi },
];

function favorites(plays) {
  const cards = Object.entries(plays).sort((a, b) => b[1] - a[1]).slice(0, FAVORITES).map(([id, n]) => ({ card: cardById(id), n })).filter((x) => x.card);
  return element("div", "favorites", ...cards.map(({ card, n }, index) => {
    const b = element("button", "mini", renderFace(card));
    b.type = "button";
    b.setAttribute("aria-label", t("viewLarge", cardLabel(card)));
    b.addEventListener("click", () => openViewer(cards.map((x) => x.card), { index }));
    return element("div", "", b, element("span", "", t("times", n)));
  }));
}

export function renderStats() {
  const all = store.totals(), plays = store.get("plays");
  const laid = Object.values(plays).reduce((a, b) => a + b, 0);
  const section = (title, ...content) => element("section", "", element("h3", "", title), ...content);
  $("stats").replaceChildren(
    section(t("stat.all"), list([
      [t("stat.played"), all.played],
      [t("stat.won"), all.won],
      [t("stat.rate"), rate(all.won, all.played)],
      [t("stat.time"), t("duration", all.time)],
    ], "tiles")),
    section(t("stat.cards"), list([
      [t("stat.laid"), laid],
      [t("stat.thrown"), store.get("thrown")],
      [t("stat.different"), t("countOf", Object.keys(plays).length, 48)],
    ]), ...(laid ? [element("h4", "", t("stat.favorites")), favorites(plays), element("p", "hint below", t("stat.finish", ...FINISHES.map((f) => f.from)))] : [])),
    ...SECTIONS.map((g) => section(t(`game.${g.id}`),
      ...g.content(store.gameStats(g.id)))),
    Object.assign(element("section", ""), { id: "avoided" }),
  );
}
