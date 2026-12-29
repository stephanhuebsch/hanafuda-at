// Vor einer neuen Partie: gegen wen? Alle Gegner stehen als Kacheln da, der gewählte groß daneben (im Hochformat darüber), mit seiner Art
// und wie oft man schon gegen ihn gewonnen hat. Zeigt die Maus auf einen anderen, ist er schon groß zu sehen; ein Finger wählt im Ziehen,
// und am Handy schließt ein Wisch vom großen Bild nach unten die Wahl. Hinein und wieder hinaus geht es durch Shoji-Türen (js/doors.js).
// Bei mehreren Gegnern gibt es Plätze: Wen man antippt, der kommt auf den markierten; ein anderer Platz ist erst markiert, wenn man
// ihn selbst antippt, unten oder als großes Bild. Am Handy ist nur der markierte groß zu sehen.
// „Mensch“ gilt für alle Plätze zugleich. Dann sucht gleich hier ein Fenster nach einem (js/duel-dialogs.js); erst wenn er da ist, geht die Wahl zu Ende.
import { isSignedIn } from "./account.js";
import { left } from "./back.js";
import { icon } from "./designs.js";
import { el } from "./dialogs.js";
import { findFoe } from "./duel-dialogs.js";
import { inviteFriend } from "./friends.js";
import { behind, doorsReady, doorsRunning, enter, leave, prepareDoors, skipDoors } from "./doors.js";
import { t } from "./i18n.js";
import { isPhone } from "./layout.js";
import { noteAgain } from "./log.js";
import { FIGURES, HUMAN, ROSTER, factorOf, opponentOf, toneOf } from "./opponents.js";
import { loadPortraits, portrait } from "./portrait.js";
import { closeSheet, openSheet, setupSheet, swipeDown } from "./sheet.js";
import { play } from "./sound.js";
import * as store from "./store.js";

const $ = (id) => document.getElementById(id);
const ARTICLE = /^(Der|Die|Das|The) /; // auf den Kacheln ist es eng
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let answer = null; // wartet auf die Wahl
let onKey = null; // Tasten für die offene Wahl
let redraw = null; // Konto gewechselt, während sie offen ist
let showPage = null; // öffnet eine Seite der Einstellungen

const button = (className, onClick, ...content) => {
  const b = el("button", className, ...content);
  b.type = "button";
  b.addEventListener("click", onClick);
  return b;
};
const nameOf = (id) => t(`level.${id}`);

// last: die zuletzt gewählten Bots · human: Zuletzt waren es Menschen. Liefert die ids der gewählten, "watch": zuschauen, { room: code }: Freunde sind eingeladen, s. js/friends.js, null: nichts davon. Bei HUMAN ist das Duell schon da, s.
// currentDuel() in js/duel.js. atOnce: ohne Türen, wenn man vom Zuschauen zurückkommt; sonst blitzte davor noch die Startseite auf
export function pickOpponents(game, last, human = false, atOnce = false) {
  last = last.map((id) => (ROSTER.includes(id) ? id : ROSTER[0]));
  const dialog = $("opponentDialog"), stats = store.gameStats(game), wins = (id) => stats[`won.${id}`] || 0;
  const several = last.length > 1, seats = human ? last.map(() => HUMAN) : [...last];
  let bots = [...last]; // wer dort sitzt, wenn man sich wieder gegen Menschen entscheidet
  let marked = 0; // der Platz, auf den der nächste kommt
  let peek = null; // auf wen die Maus gerade zeigt
  const finish = (choice) => { dialog.classList.add("starting"); answer?.(choice); answer = null; closeSheet(dialog); };
  let searching = false;
  async function start() {
    if (seats[0] !== HUMAN) return finish(seats);
    if (!isSignedIn()) return showPage("konto");
    if (searching) return;
    searching = true;
    const found = await findFoe(game);
    searching = false;
    if (found && answer) finish(last.map(() => (found === "bot" ? "mittel" : HUMAN)));
  }
  async function meetFriends() {
    const code = await inviteFriend(game, (id) => showPage(`spiel-${id}`));
    if (code === "signIn") showPage("konto"); else if (code && answer) finish({ room: code });
  }

  // ---------- Die großen Bilder, je Platz eins ----------
  const heroes = seats.map((_, i) => {
    const hero = el("div", "hero");
    if (several) hero.addEventListener("click", () => mark(i));
    return hero;
  });
  function fill(hero, id) {
    const key = id === HUMAN && !isSignedIn() ? "out" : id;
    if (hero.dataset.key === key) return; // auch beim Wechsel des Platzes: Was schon dasteht, bewegt sich nicht noch einmal
    const first = !hero.dataset.id, o = opponentOf(id), won = wins(id);
    hero.dataset.id = id;
    hero.dataset.key = key;
    const art = el("div", "art", portrait(id, true));
    art.style.backgroundColor = toneOf(o);
    const words = el("div", "", el("strong", "", nameOf(id)), el("p", "", t(id !== HUMAN ? `level.${id}.note` : !isSignedIn() ? "level.mensch.out" : several ? "level.mensch.note.hachihachi" : "level.mensch.note")),
      el("p", "state", el("span", "", ...(won ? [icon("check")] : []), t("opponentWins", won, stats[`played.${id}`] || 0)),
        ...(several ? [el("span", "", t("opponentCoins", o.factor))] : [])));
    hero.replaceChildren(art, el("div", "words", words)); // der dunkle Verlauf dahinter bewegt sich beim Wechsel nicht mit
    if (first || calm.matches) return;
    for (const node of [art.firstChild, words]) node.animate({ opacity: [0, 1], translate: ["24px 0", "0 0"] }, { duration: 260, easing: "ease-out" });
  }

  // ---------- Kacheln und Plätze ----------
  const tiles = ROSTER.map((id) => {
    const won = wins(id);
    const b = button("tile", () => choose(id), el("span", "pic", portrait(id), ...(won ? [el("span", "wins", String(won))] : [])), el("span", "name", nameOf(id).replace(ARTICLE, "")));
    b.dataset.id = id;
    b.setAttribute("aria-label", won ? `${nameOf(id)}, ${t("opponentWins", won, stats[`played.${id}`] || 0)}` : nameOf(id));
    b.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") { peek = id; render(); } });
    if (!several) b.addEventListener("dblclick", start);
    return b;
  });
  const grid = el("div", "arena-tiles", ...tiles);
  grid.addEventListener("pointerleave", () => { peek = null; render(); });
  // Mit dem Finger auf den Kacheln: Die Wahl folgt ihm, solange er liegt. Jeder Schritt geht vom Stand beim Aufsetzen aus, sonst
  // brächte ein Weg über die Figur auf dem anderen Platz auch diesen durcheinander
  let finger = null, slid = false;
  const follow = (e) => {
    const id = document.elementFromPoint(e.clientX, e.clientY)?.closest(".tile")?.dataset.id;
    if (!id || id === finger.at) return; // auch zwischen und neben den Kacheln bleibt die letzte gewählt
    slid = finger.at !== undefined;
    finger.at = id;
    choose(id, finger.seats);
  };
  grid.addEventListener("pointerdown", (e) => {
    slid = false;
    if (e.pointerType === "mouse" || !e.isPrimary) return;
    finger = { pointer: e.pointerId, seats: [...seats] };
    follow(e);
  });
  grid.addEventListener("pointermove", (e) => { if (e.pointerId === finger?.pointer) follow(e); });
  for (const type of ["pointerup", "pointercancel"]) grid.addEventListener(type, (e) => { if (e.pointerId === finger?.pointer) finger = null; });
  // Nach dem Ziehen kann noch ein Klick auf die erste Kachel kommen
  grid.addEventListener("click", (e) => { if (slid && e.detail) e.stopPropagation(); }, true);
  const places = several ? seats.map((_, i) => button("seat", () => mark(i))) : [];
  const go = button("btn primary", start), watch = button("btn watch", () => finish("watch"), icon("eye"), el("span", "", t("watch.go"))), friends = button("btn friends", meetFriends, el("span", "", t("friends.go")));
  watch.setAttribute("aria-label", t("watch.go")); // am Handy steht dort nur das Auge

  function mark(i) {
    marked = i;
    peek = null;
    render();
  }
  // from: der Stand, von dem aus gewählt wird
  function choose(id, from = [...seats]) {
    if (seats[marked] === id) return;
    if (!from.includes(HUMAN)) bots = [...from];
    seats.splice(0, seats.length, ...(id === HUMAN ? from.map(() => HUMAN) : bots));
    // Jede Figur gibt es nur einmal: Sitzt sie schon auf einem anderen Platz, tauschen die beiden
    const other = seats.indexOf(id);
    if (FIGURES.includes(id) && other >= 0 && other !== marked) seats[other] = seats[marked];
    seats[marked] = id;
    peek = null;
    noteAgain("Gegner gewählt", id);
    play("wahl");
    render();
  }
  function render() {
    seats.forEach((id, i) => {
      fill(heroes[i], i === marked && peek && !seats.includes(peek) ? peek : id);
      heroes[i].classList.toggle("marked", i === marked);
    });
    places.forEach((b, i) => {
      if (b.dataset.id !== seats[i]) b.replaceChildren(portrait(seats[i]), el("span", "place", String(i + 1)));
      b.dataset.id = seats[i];
      b.setAttribute("aria-pressed", String(i === marked));
      b.setAttribute("aria-label", t("seat", i + 1, nameOf(seats[i])));
    });
    for (const b of tiles) {
      const at = seats.flatMap((id, i) => (id === b.dataset.id ? [i + 1] : []));
      b.setAttribute("aria-pressed", String(at.length > 0));
      b.querySelector(".place")?.remove();
      if (several && at.length && !seats.includes(HUMAN)) b.querySelector(".pic").append(el("span", "place", at.join("+")));
    }
    const people = seats[0] === HUMAN;
    watch.hidden = friends.hidden = !people;
    for (const b of places) b.hidden = people;
    go.replaceChildren(el("span", "", people ? t(isSignedIn() ? "duel.seek" : "account.login") : several ? t("startMatch") : t("playAgainst", nameOf(seats[0]), FIGURES.includes(seats[0])), el("small", "", t(several || people ? "opponentCoins" : "winCoins", factorOf(seats)))));
  }
  // Pfeiltasten gehen durch die Kacheln; bei einem Gegner wählen sie gleich, und Enter beginnt
  onKey = (e) => {
    const across = tiles.filter((b) => b.offsetTop === tiles[0].offsetTop).length;
    const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across }[e.key];
    const on = tiles.indexOf(document.activeElement);
    if (step) {
      e.preventDefault();
      const to = tiles[(on >= 0 ? on : ROSTER.indexOf(seats[marked])) + step];
      to?.focus();
      if (to && !several) choose(to.dataset.id);
    } else if (e.key === "Enter" && !several && on >= 0 && ROSTER[on] === seats[0]) {
      e.preventDefault();
      start();
    }
  };

  answer?.(null);
  $("opponentTitle").textContent = t("chooseOpponents", last.length);
  $("opponentsBeaten").textContent = t("opponentsBeaten", ROSTER.filter(wins).length, ROSTER.length);
  dialog.classList.remove("starting");
  dialog.classList.toggle("several", several);
  $("opponentHeroes").replaceChildren(...heroes);
  $("opponents").replaceChildren(grid);
  $("opponentGo").replaceChildren(...places, watch, friends, go);
  render();
  redraw = render;
  return new Promise((resolve) => {
    answer = resolve;
    const doors = doorsReady() && !atOnce, focus = () => go.focus({ preventScroll: true });
    openSheet(dialog, doors || atOnce ? { fade: false, sound: null } : {});
    if (doors) enter(dialog, () => { focus(); if (isPhone()) arrive(heroes, tiles); });
    else focus();
  });
}

// Am Handy, während die Türen aufgleiten: Das große Bild rückt von nahem zurück, und die Kacheln kommen von der Mitte aus nach, wie die
// Türen. Am Desktop steht hinter ihnen schon alles fertig da
function arrive(heroes, tiles) {
  const middle = innerWidth / 2;
  for (const hero of heroes) hero.querySelector(".portrait").animate({ scale: [1.18, 1] }, { duration: 1000, easing: "cubic-bezier(.2, .8, .3, 1)" });
  for (const b of tiles) {
    const { left, width } = b.getBoundingClientRect(), off = Math.abs(left + width / 2 - middle) / middle;
    b.animate({ opacity: [0, 1], translate: ["0 18px", "0 0"] }, { duration: 280, delay: 260 + off * 260, easing: "ease-out", fill: "backwards" });
  }
}

// onPage(id): öffnet diese Seite der Einstellungen
export function setupOpponentPicker(onPage) {
  showPage = onPage;
  addEventListener("account", () => { if ($("opponentDialog").open) redraw?.(); });
  prepareDoors();
  loadPortraits();
  const dialog = $("opponentDialog");
  // Ohne Wahl geht es durch die Türen zurück. Laufen sie schon, kürzt Escape sie ab
  setupSheet(dialog, [], null, () => {
    if (doorsRunning()) return skipDoors();
    if (!doorsReady()) return closeSheet(dialog);
    left(dialog.id);
    return leave(dialog);
  });
  swipeDown(dialog, $("opponentHeroes"), dialog.querySelector(".arena"), () => (doorsReady() ? behind(dialog) : null));
  dialog.addEventListener("keydown", (e) => onKey?.(e));
  dialog.addEventListener("close", () => { answer?.(null); answer = null; });
}
