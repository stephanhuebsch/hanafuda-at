// Großansicht: eine einzelne Karte, die vom Tisch heranfliegt, die Karten einer Hand oder eine Galerie zum Durchwischen.
// Das ganze Deck gibt es auch als Raster, nach Monaten geordnet; ein Tipp auf eine Karte zeigt sie groß. Dritte Ansicht ist
// ein Quiz (js/quiz.js): Dort liegt statt des Streifens mit allen Karten nur die gefragte. Auf der vierten, der Spielwiese
// (js/playground.js), greift und wirft man die Karten. Vom Cover-Flow aus lässt sich ein Motiv in allen Designs vergleichen,
// s. compare(): wieder ein Raster und ein Cover-Flow, nur mit derselben Karte in jedem Design statt mit dem Deck.
// Genauso sucht man die Karten für ein eigenes Deck aus, s. build: Dort ist das Raster das Deck mit seinen Lücken.
// Am Spieltisch liegen im Raster die gewonnenen Karten eines Spielers, nach Arten geordnet, s. openPiles().
// Statt die Seite abzudunkeln, liegt der App-Hintergrund deckend dahinter (s. .sheet in style.css).
import { left, opened, register } from "./back.js";
import { MONTHS, cardById, cardLabel, kindLabel, monthName, plantName, shuffled, storyId, storyOf } from "./cards.js";
import { FINISHES, currentBackground, currentDesign, designOf, finishOf, finishesOf, frayLike, icon, loadDesign, openDesigns, ownDecks, playsOf, removeDeck, renderBack, renderFace, saveDeck } from "./designs.js";
import { copyFoils, enliven, lean, painted, warmUp } from "./foil.js";
import { setupDeckBar } from "./deck-bar.js";
import { shareDeck } from "./deck-share.js";
import { flyHome, flyOut, stance } from "./flight.js";
import { t } from "./i18n.js";
import { load, note } from "./log.js";
import { startPlayground } from "./playground.js";
import { startQuiz } from "./quiz.js";
import { play } from "./sound.js";
import * as store from "./store.js";
import { canSway, followSway } from "./sway.js";
import { Spring } from "./table.js";

const TILT = 14; // Grad, um die sich die Karte zum Zeiger neigt
const EDGE = 1.05; // so weit reicht das Neigen: bis 5 % über den Rand der Karte hinaus
const HOLD = 180; // Millisekunden: So lange liegt der Finger still, bis er die Karte neigt statt zu blättern
const BACK = 220; // Millisekunden, in denen beim Schließen alles ausblendet: Danach kommt die Karte an und schwingt nur noch nach
const WAVE = 1400; // Millisekunden, bis die Welle im Raster den Bildschirm durchquert hat
const AGAIN = WAVE / 2; // so schnell nach der ersten losgeschickt, sieht man zwei Wellen hintereinander: der Erfolg „Welle“
const COAST = 200; // Millisekunden nach dem letzten Scrollen, s. coasting()
const TWICE = 500; // Millisekunden: So lange nach einem Tipp auf „Geschichte“ zählt daneben kein zweiter
const FLICK = 32; // Millisekunden: Dichter folgen die Klänge beim Blättern nicht aufeinander
const $ = (id) => document.getElementById(id);
const middle = (el) => { const r = el.getBoundingClientRect(); return r.left + r.width / 2; };
const clamp = (v, max) => Math.max(-max, Math.min(max, v));
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const low = matchMedia("(max-height: 500px)"); // flaches Fenster, etwa quer am Handy

// cards, slides: die Karten im Streifen und ihre Plätze, im Quiz nur eine; deck, places: immer alle
// grid: Vom Cover-Flow führt der Weg zurück in ein Raster statt hinaus · outer: beim Vergleichen das Deck, zu dem es zurückgeht
// shown: Karte in der Mitte des Streifens, seen: dieselbe oder die zuletzt gezeigte, im ganzen Deck gezählt
// turned: Im Raster sieht man die Rückseiten, sent: wann die letzte Welle losging, s. turnGrid() · story: Im Cover-Flow ist die Geschichte zur Karte offen, s. toggleStory()
// glide: Feder, mit der der Streifen gerade zur Karte goal gleitet, s. scrollToCard() · runs: Animationen des Schließens
let view = null; // { deck, places, cards, slides, mode, sprites, from, loose, alone, covering, flips, shown, seen, goal, glide, stepped, press, closing, runs, arrival, toggling, toggled, stop, grid, turned, sent, story, outer, build, piles, onClose }
let frame = 0, last = 0;
let rolled = -Infinity; // wann der Streifen zuletzt gescrollt hat
let showDecks = () => {}; // Leiste zum Wechseln des Decks, s. setupDeckBar()
const tiltX = new Spring(0, 200, 20);
const tiltY = new Spring(0, 200, 20);
let unsway = null; // hört auf, der Neigung des Geräts zu folgen

// from: je Karte der CardSprite auf dem Tisch. Die gezeigte kommt von dort, und die, bei der man aufhört, kehrt dorthin zurück
// browse: im Raster öffnen und den Wechsel zum Cover-Flow anbieten
// story: gleich mit offener Geschichte · instant: ohne Bewegung und Klang, s. leftViewer()
// piles: gewonnene Karten, s. openPiles()
// build: ein eigenes Deck, wie es gespeichert wird, zum Zusammenstellen · onClose: danach, etwa um die Auswahl neu zu zeichnen
export function openViewer(cards, { index = 0, from = null, browse = false, story = false, instant = false, build = null, piles = null, onClose = null } = {}) {
  const viewer = $("viewer");
  if (viewer.open || view) return; // view: gerade geschlossen, das Ereignis „close“ kommt erst noch
  if (!instant) play("auf");
  if (build) cards = cards.map((c) => ({ ...c, design: openDesigns().find((d) => d.id === build.cards[c.id]) || null }));
  again = browse ? () => openViewer(cards, { browse, index: 0 }) : null;
  const places = cards.map(place);
  view = { deck: cards, places, cards, slides: places, mode: "flow", sprites: from, from: from?.[index], loose: null, alone: !!from && !instant, flips: new Map(), corners: new Set(), shown: -1, seen: index, goal: index, glide: null, stepped: 0, press: null, closing: false, stop: null, grid: browse || !!build || !!piles, turned: false, sent: -Infinity, story, outer: null, build: build && { deck: build, last: null }, piles, onClose };
  tiltX.jump(0);
  tiltY.jump(0);
  if (store.get("sway") && canSway()) unsway = followSway(sway, () => store.set("sway", false));
  $("viewerBg").dataset.bg = currentBackground().id;
  $("viewerDesigns").hidden = openDesigns().length < 2;
  $("viewerTurn").hidden = !!piles;
  showArrows();
  if (piles) showOwners();
  viewer.showModal();
  unzoom();
  setMode(view.grid && !instant ? "grid" : "flow", index);
  if (instant) {
    if (from) view.from.el.style.opacity = 0;
    return;
  }

  const ms = calm.matches ? 0 : 380;
  const fade = { duration: ms * .6, easing: "ease-out" };
  $("viewerBg").animate({ opacity: [0, 1] }, fade);
  for (const e of [$("viewerInfo"), $("deckBar"), $("pilesBar"), $("pilesTitle"), $("viewerModes"), $("viewerDesigns"), $("viewerTurn"), $("viewerClose")]) e.animate({ opacity: [0, 1] }, { duration: ms, easing: "ease-in" });
  $("viewerBar").animate({ transform: [barLift(), "none"] }, { duration: ms * .7, easing: "ease-out" });
  if (from) {
    comeFrom(from[index]);
    cover().animate({ opacity: [1, 0] }, { ...fade, fill: "forwards" });
    view.from.el.style.opacity = 0;
  } else if (build) {
    $("viewerGrid").animate({ opacity: [0, 1] }, fade);
  } else if (piles) {
    carry(true);
  } else {
    showMode();
  }
}

// Mit einer einzelnen Karte gibt es nichts zu blättern
function showArrows() {
  $("viewerPrev").hidden = $("viewerNext").hidden = $("viewerCount").hidden = view.deck.length < 2;
}

// ---------- Gewonnene Karten ----------
// Öffnet die gewonnenen Karten eines Spielers als Raster: je Art ein Abschnitt, darin nach Monaten. Unten wechselt man zu denen der anderen.
// who: wessen · card: nach ihr wurde getippt, sie soll zu sehen sein · owners(): je Spieler { name, cards } in diesem Moment, denn am Tisch geht
// es inzwischen weiter, s. refreshPiles() · place(karte): ihr Element am Tisch
const TYPES = ["hikari", "tane", "tanzaku", "kasu"];
const sorted = (cards) => TYPES.flatMap((type) => cards.filter((c) => c.type === type).sort((a, b) => a.id.localeCompare(b.id)));
export function openPiles({ who, card, owners, place }) {
  const cards = sorted(owners()[who].cards);
  openViewer(cards, { index: Math.max(0, cards.indexOf(card)), piles: { who, owners, place } });
}

function pileSections() {
  return TYPES.map((type) => {
    const cards = view.deck.filter((c) => c.type === type);
    const group = document.createElement("section"), title = document.createElement("h3"), count = document.createElement("small"), row = document.createElement("div");
    count.textContent = cards.length;
    title.append(t(`pile.${type}`, cards.length), count);
    row.className = "viewer-row";
    if (cards.length) row.append(...cards.map((card) => tile(card, cardLabel(card))));
    else row.append(Object.assign(document.createElement("span"), { className: "no-card" })); // so bleibt der Abschnitt beim Umschalten, wo er ist
    group.append(title, row);
    return group;
  });
}

// Der Umschalter: je Spieler sein Name und wie viele Karten er hat
function showOwners() {
  const bar = $("pilesBar"), owners = view.piles.owners();
  if (bar.children.length !== owners.length) {
    bar.replaceChildren(...owners.map((_, who) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "segment";
      b.append(document.createElement("span"), document.createElement("small"));
      b.addEventListener("click", () => showPiles(who));
      return b;
    }));
  }
  owners.forEach(({ name, cards }, who) => {
    const b = bar.children[who];
    b.firstChild.textContent = name;
    b.lastChild.textContent = t("cardCount", cards.length);
    b.setAttribute("aria-pressed", String(who === view.piles.who));
  });
}

// Legt diese Karten ins Raster; focus: auf dieser soll der Fokus bleiben
function layPiles(cards, focus = null) {
  const grid = $("viewerGrid"), top = grid.scrollTop;
  land();
  Object.assign(view, { deck: cards, places: cards.map(place), shown: -1, seen: 0 });
  view.flips.clear();
  grid.replaceChildren();
  setMode("grid", 0);
  grid.scrollTop = top;
  showArrows();
  showOwners();
  if (focus) grid.querySelectorAll(".mini")[cards.indexOf(focus)]?.focus({ preventScroll: true });
}

function showPiles(who) {
  if (!isGrid() || view.closing || who === view.piles.who) return;
  const dir = Math.sign(who - view.piles.who), grid = $("viewerGrid");
  view.piles.who = who;
  layPiles(sorted(view.piles.owners()[who].cards));
  grid.scrollTop = 0;
  play("wahl");
  if (!calm.matches) for (const row of grid.querySelectorAll(".viewer-row")) row.animate({ opacity: [0, 1], transform: [`translateX(${dir * 36}px)`, "none"] }, { duration: 240, easing: "cubic-bezier(.2, .9, .3, 1)" });
}

// Am Tisch hat inzwischen jemand Karten gewonnen, oder eine neue Runde hat begonnen: Sie kommen dazu, sobald das Raster zu sehen ist
export function refreshPiles() {
  if (!view?.piles || view.closing || view.outer || !isGrid() || view.fly) return;
  showOwners();
  const before = view.deck, now = sorted(view.piles.owners()[view.piles.who].cards);
  if (now.length === before.length && now.every((c, i) => c === before[i])) return;
  const focused = [...$("viewerGrid").querySelectorAll(".mini")].indexOf(document.activeElement);
  layPiles(now, before[focused]);
  if (calm.matches) return;
  $("viewerGrid").querySelectorAll(".mini").forEach((mini, i) => {
    if (!before.includes(now[i])) mini.animate({ opacity: [0, 1], transform: ["scale(1.25)", "none"] }, { duration: 320, easing: "cubic-bezier(.2, .9, .3, 1)" });
  });
}

// Die Karten kommen von ihren Stößen am Tisch ins Raster (out) oder kehren dorthin zurück. Liefert die Animationen
function carry(out) {
  if (calm.matches) return [];
  const minis = [...$("viewerGrid").querySelectorAll(".mini")];
  const ways = minis.map((mini, i) => { // erst alle messen, dann bewegen
    const at = mini.getBoundingClientRect(), home = view.piles.place(view.deck[i]).getBoundingClientRect();
    return `translate(${home.left + home.width / 2 - at.left - at.width / 2}px, ${home.top + home.height / 2 - at.top - at.height / 2}px) scale(${home.width / at.width})`;
  });
  const how = out ? { duration: 380, easing: "cubic-bezier(.2, 1, .35, 1)", fill: "backwards" } : { duration: BACK, easing: "ease-in-out", fill: "forwards" };
  return minis.map((mini, i) => mini.animate({ transform: out ? [ways[i], "none"] : ["none", ways[i]] }, how));
}

// Hier lässt sich nichts mit zwei Fingern vergrößern, also auch nicht wieder verkleinern. Ist die Seite trotzdem vergrößert, etwa nach einem
// Doppeltippen, geht es zurück auf die normale Größe: Eine Obergrenze zwingt den Browser dazu, danach fällt sie wieder weg
let shrinking = 0, zoomedAgain = false; // währenddessen noch einmal gezoomt: danach gleich noch einmal
function unzoom() {
  if (!$("viewer").open || !(visualViewport?.scale > 1.01)) return;
  if (shrinking) { zoomedAgain = true; return; }
  const meta = document.querySelector('meta[name="viewport"]'), { content } = meta;
  meta.content = `${content}, maximum-scale=1`;
  shrinking = setTimeout(() => {
    meta.content = content;
    shrinking = 0;
    if (zoomedAgain) { zoomedAgain = false; setTimeout(unzoom, 50); }
  }, 400);
}

// Ein Link nach draußen, etwa zur Quelle des Kartenbilds, öffnet in der installierten App auf iOS einen Browser über ihr. Danach
// lädt iOS die App manchmal neu. Darum merkt sie sich, was zu sehen war, bis die Ansicht zugeht. Im localStorage, weil der
// sessionStorage einen Neustart der App nicht übersteht. Beim Vergleichen der Designs geht es zur Karte im Deck zurück
const LEFT = "hanafuda-ansicht";
const LEFT_FOR = 60 * 60 * 1000; // Millisekunden: Danach will wohl niemand mehr dorthin zurück

function remember() {
  if (!view || view.closing || view.build) return;
  const { deck, seen, grid } = view.outer || view;
  const left = { at: Date.now(), hash: location.hash, ids: deck.map((c) => c.id), index: seen, browse: grid && !view.piles, story: view.story, hand: !!view.from };
  try { localStorage.setItem(LEFT, JSON.stringify(left)); } catch { /* dann eben zur Startseite */ }
}

function forget() {
  try { localStorage.removeItem(LEFT); } catch { /* kein Speicher */ }
}

// Was beim Verlassen offen war, oder null; gilt nur einmal
export function leftViewer() {
  try {
    const left = JSON.parse(localStorage.getItem(LEFT));
    forget();
    const known = left?.ids?.length && left.ids.every(cardById) && left.index in left.ids;
    return known && left.hash === location.hash && Date.now() - left.at < LEFT_FOR ? left : null;
  } catch { return null; }
}

function place() {
  const slide = document.createElement("div");
  slide.className = "slide";
  const big = document.createElement("div");
  big.className = "big-card";
  slide.append(big);
  return slide;
}

// Am Handy wächst die Leiste aus dem Streifen der Startseite heraus und zieht sich beim Schließen dorthin zurück
function barLift() {
  const bar = $("viewerBar").offsetHeight;
  return `translateY(${bar && Math.min(0, document.querySelector(".bar").offsetHeight - bar)}px)`;
}

const isGrid = () => view?.mode === "grid";
const isQuiz = () => view?.mode === "quiz";
const isTable = () => view?.mode === "table";
const noBig = () => isGrid() || isTable(); // Ansichten ohne große Karte

// Der Cover-Flow blendet als Ganzes ein. Im Raster liegen alle Karten verdeckt, bis jedes Bild geladen ist; dann
// drehen sie sich einzeln um, als Welle von links oben nach rechts unten. Karten oberhalb des Bildschirms sind schon offen.
function showMode() {
  if (calm.matches) return;
  if (isQuiz()) {
    for (const e of [$("viewerQuiz"), $("quizCount")]) e.animate({ opacity: [0, 1] }, { duration: 260, easing: "ease-out" });
    return;
  }
  if (isTable()) return; // der Stapel kommt von selbst herein
  if (!isGrid()) {
    $("viewerTrack").animate({ opacity: [0, 1], transform: ["scale(.92)", "none"] }, { duration: 260, easing: "ease-out" });
    return;
  }
  const grid = $("viewerGrid"), top = grid.getBoundingClientRect().top;
  const leaves = [...grid.querySelectorAll(".leaf")].filter((leaf) => leaf.getBoundingClientRect().bottom > top); // erst alle messen, dann ändern: Sonst ordnet der Browser nach jeder Karte alles neu an
  const flips = [];
  for (const leaf of leaves) {
    const flip = turnLeaf(leaf, renderBack());
    flip.pause();
    flips.push([leaf.parentElement, flip]);
  }
  const wave = view.wave = {}, opened = performance.now();
  painted(grid, 1500).then(() => {
    if (view?.wave !== wave) return; // inzwischen geschlossen oder neu begonnen
    const rest = Math.max(0, 180 - (performance.now() - opened));
    const delays = waveDelays(flips.map(([mini]) => mini)); // erst jetzt: Man kann inzwischen gescrollt haben
    flips.forEach(([, flip], i) => {
      flip.effect.updateTiming({ delay: rest + delays[i] });
      flip.play();
      rustle(flips[i][0], rest + delays[i]);
    });
  });
}

// Millisekunden, bis die Welle von links oben nach rechts unten bei jeder Karte ankommt
function waveDelays(minis) {
  const area = $("viewerGrid").getBoundingClientRect();
  return minis.map((mini) => {
    const box = mini.getBoundingClientRect();
    return Math.max(0, (box.left - area.left + box.top - area.top) / (area.width + area.height)) * WAVE;
  });
}

// Jede Karte, die sich im Raster umdreht, ist zu hören, aber nur, wenn man sie in dem Moment auch sieht. Als Zeitgeber und nicht über
// die Tonausgabe geplant: So verstummt eine Welle sofort, wenn man das Raster verlässt, s. calmWave()
let rustling = new Set();
function rustle(mini, delay) {
  const timer = setTimeout(() => {
    rustling.delete(timer);
    if (!isGrid() || view.closing) return;
    const area = $("viewerGrid").getBoundingClientRect(), box = mini.getBoundingClientRect();
    if (box.bottom > area.top && box.top < area.bottom) play("umdrehen", { gain: .4, each: true });
  }, delay + 90); // da kommt die Drehung in Schwung
  rustling.add(timer);
}
function hush() {
  rustling.forEach(clearTimeout);
  rustling = new Set();
}

// Legt einer Karte ihre Rückseite an, hier immer mit denselben Spuren (abgenutzte Karten)
const addBack = (card, back) => card.append(frayLike(back, card.querySelector(".front")));

// Dreht eine Karte im Raster um 180° auf die Seite, die oben liegen soll. Jede Drehung zählt zu den noch laufenden dazu
// (composite), darum darf die nächste schon beginnen: Die Karte dreht sich dann ohne Ruck in dieselbe Richtung weiter
// back: null, wenn schon etwas auf der anderen Seite liegt · dir: −1 dreht andersherum
function turnLeaf(leaf, back, { duration = 480, delay = 0, dir = 1 } = {}) {
  if (back && !leaf.querySelector(".back")) addBack(leaf, back);
  leaf.style.transform = `perspective(700px) rotateY(${facedown() ? 180 : 0}deg)`;
  const flip = leaf.animate({ transform: [`rotateY(${dir * -180}deg)`, "rotateY(0deg)"] }, { duration, delay, easing: "cubic-bezier(.35, 0, .3, 1)", fill: "backwards", composite: "add" });
  flip.onfinish = () => { if (view && !leaf.getAnimations().length) settle(leaf); };
  return flip;
}

// Die Karte liegt still; zu zeichnen ist nur noch die Seite, die man sieht
function settle(leaf) {
  leaf.querySelector(".away")?.remove();
  const back = leaf.querySelector(".back"), down = facedown() && !leaf.closest(".empty");
  if (down && !back) addBack(leaf, gridBack());
  if (!down) back?.remove();
  leaf.style.transform = down ? "rotateY(180deg)" : "";
}

const facedown = () => view.turned && !view.outer; // beim Vergleichen liegen die Karten immer offen
// Ein eigenes Deck hat eine gemeinsame Rückseite, auch wenn die Karten aus verschiedenen Designs kommen
const gridBack = () => renderBack(view.build ? ownDecks().find((d) => d.id === view.build.deck.id)?.back : undefined);

// Knopf im Raster: Alle Karten drehen sich um, als Welle wie beim Öffnen; beim nächsten Druck wieder zurück. Zwei kurz
// hintereinander schicken zwei Wellen los, dazwischen sieht man die andere Seite
function turnGrid() {
  if (!isGrid() || view.outer || view.closing) return;
  land();
  view.turned = !view.turned;
  store.reach("kehrseite");
  const now = performance.now();
  if (now - view.sent < AGAIN) store.reach("welle");
  view.sent = now;
  $("viewerTurn").setAttribute("aria-pressed", String(view.turned));
  const minis = [...$("viewerGrid").querySelectorAll(".mini:not(.empty)")];
  if (calm.matches) {
    play("umdrehen"); // alle auf einmal
    return minis.forEach((mini) => settle(mini.firstChild));
  }
  const delays = waveDelays(minis);
  minis.forEach((mini, i) => {
    if (mini.querySelector(".away")) { // wechselt gerade noch das Deck
      mini.firstChild.getAnimations().forEach((a) => a.cancel());
      mini.firstChild.querySelector(".away").remove();
    }
    turnLeaf(mini.firstChild, gridBack(), { delay: delays[i] });
    rustle(mini, delays[i]);
  });
}

// Ein anderes Deck: Die Karten drehen sich als Welle um und zeigen auf der anderen Seite die neue Vorderseite, auch wenn sie verdeckt
// lagen. dir: −1 dreht andersherum. Was man gerade sieht, bleibt bis dahin liegen, bei verdeckten Karten also die alte Rückseite.
// Ist eine Karte noch in der vorigen Welle, wechselt nur, was sie danach zeigt. So darf man die Pfeile schnell hintereinander drücken
function redeck(dir) {
  if (!isGrid() || view.outer || view.closing) return;
  land();
  const down = facedown(), grid = $("viewerGrid"), minis = [...grid.querySelectorAll(".mini")];
  for (const slide of view.places) slide.firstChild.replaceChildren();
  const fronts = minis.map((mini) => new DOMMatrix(getComputedStyle(mini.firstChild).transform).m11 > 0); // welche Seite man sieht
  view.turned = false;
  $("viewerTurn").setAttribute("aria-pressed", "false");
  if (calm.matches) {
    minis.forEach((mini, i) => { mini.firstChild.replaceChildren(renderFace(view.deck[i])); settle(mini.firstChild); });
    return play("umdrehen");
  }
  const flips = minis.map((mini, i) => {
    const leaf = mini.firstChild, other = leaf.querySelector(".back, .away"), front = leaf.querySelector(":scope > :not(.back, .away)");
    if (fronts[i]) {
      other?.remove();
      front.classList.add("away");
    } else front.remove();
    leaf.prepend(renderFace(view.deck[i]));
    if (fronts[i] !== down) turnLeaf(leaf, null, { dir }).pause();
    else leaf.style.transform = "perspective(700px) rotateY(0deg)";
    return leaf.getAnimations().filter((a) => a.playState === "paused"); // auch solche, die noch auf ihre Bilder warteten
  });
  const wave = view.wave = {};
  painted(grid, 1500).then(() => {
    if (view?.wave !== wave) return;
    const delays = waveDelays(minis);
    flips.forEach((waiting, i) => {
      for (const flip of waiting) {
        flip.effect.updateTiming({ delay: delays[i] });
        flip.play();
      }
      if (waiting.length) rustle(minis[i], delays[i]);
    });
  });
}

// Die Welle ist noch nicht durch, aber man verlässt das Raster schon: Beim Zurückkommen liegen alle still
function calmWave() {
  hush();
  view.wave = null;
  const grid = $("viewerGrid");
  for (const a of grid.getAnimations({ subtree: true })) if (a.effect.target.classList.contains("leaf")) a.cancel(); // alle auf einmal erfragt: Jede Frage kostet so viel wie ein Bild
  grid.querySelectorAll(".leaf").forEach(settle);
}

function setMode(mode, index) {
  land();
  arrive();
  if (mode !== "flow") view.alone = false;
  view.glide = null;
  unswipe();
  calmWave();
  view.stop?.();
  view.stop = null;
  view.mode = mode;
  $("viewer").classList.toggle("as-grid", isGrid());
  $("viewer").classList.toggle("as-quiz", isQuiz());
  $("viewer").classList.toggle("as-table", isTable());
  const single = isQuiz() || isTable();
  // Zeile für die Veredelung: für alle Karten, sobald es bei einer etwas zu wählen gibt, sonst sprängen beim Blättern die Größen
  $("viewer").classList.toggle("as-designs", !!view.outer);
  $("viewer").classList.toggle("as-build", !!view.build);
  $("viewer").classList.toggle("as-piles", !!view.piles && !view.outer);
  $("viewerTurn").setAttribute("aria-pressed", String(view.turned));
  $("viewerModes").hidden = !view.grid || !!view.outer || !!view.build || !!view.piles;
  const choice = mode === "flow" && view.deck.length > 1 && view.deck.some((c) => finishesOf(c).length);
  const use = mode === "flow" && !!view.outer; // beim Vergleichen steht in derselben Zeile, ob man mit diesem Deck spielt
  $("viewer").classList.toggle("with-finish", choice || use);
  if (choice && !use) warmUp(new Set(view.deck.flatMap(finishesOf).map((f) => f.id)));
  $("viewer").classList.toggle("gallery", !single && view.deck.length > 1);
  $("viewer").classList.toggle("leaping", view.deck.some((c) => (view.outer ? c.design : designOf(c))?.leap));
  markStory();
  view.cards = single ? [view.deck[index]] : view.deck;
  view.slides = single ? [place()] : view.places;
  $("viewerTable").replaceChildren();
  $("viewerTrack").replaceChildren(...view.slides);
  for (const b of $("viewerModes").children) b.setAttribute("aria-pressed", String(b.dataset.mode === mode));
  const grid = $("viewerGrid"), fresh = isGrid() && !grid.firstChild;
  if (isGrid()) {
    if (fresh) grid.append(...(view.outer ? [variants()] : view.piles ? pileSections() : [...(view.build ? [workbench()] : []), ...months()]));
    if (view.build && !view.outer) showProgress();
    if (!fresh || index || low.matches) { // neu steht es schon richtig, nur in flachen Fenstern nicht; nachzumessen hieße, alle 48 Karten einmal umsonst anzuordnen
      grid.scrollTop = 0; // da steht die erste Überschrift oder das Schild mit dem Namen
      const mini = grid.querySelectorAll(".mini")[index], at = mini?.getBoundingClientRect(); // wer noch nichts gewonnen hat, hat auch keine Karten
      const covered = view.piles && !view.outer ? parseFloat(getComputedStyle(grid).paddingBottom) : 0; // unten steht der Umschalter
      if (at && (index || !view.build) && at.bottom - at.height / 3 > grid.getBoundingClientRect().bottom - covered) mini.scrollIntoView({ block: "center" });
    }
  } else if (isQuiz()) {
    view.stop = startQuiz({ box: $("viewerQuiz"), count: $("quizCount"), cards: view.deck, show: ask, idle: () => !view.press?.tilting && !view.flips.get(0)?.to });
  } else if (isTable()) {
    view.shown = -1;
    level();
    view.stop = startPlayground({ root: $("viewerTable"), shuffle: $("viewerShuffle"), rest: $("viewerRest"), cards: view.deck });
  } else {
    view.flips.clear();
    view.shown = -1;
    view.goal = index;
    park(index);
    paint();
  }
  showDecks(isGrid() && view.grid && !view.outer && !view.build && !view.piles, fresh ? 0 : null);
  tellLevels();
  note("Großansicht:", mode, view.deck[index]?.id, view.outer ? "in allen Designs" : "", load());
}

// Quiz: die nächste Karte, aufgedeckt
function ask(card) {
  view.cards = [card];
  view.flips.clear();
  view.shown = -1;
  view.slides[0].firstChild.replaceChildren();
  paint();
  if (!calm.matches) view.slides[0].animate({ opacity: [0, 1], transform: ["translateX(60px) rotate(4deg)", "none"] }, { duration: 300, easing: "cubic-bezier(.2, 1.1, .35, 1)" });
}

// Je Monat eine Überschrift und seine vier Karten
function months() {
  return MONTHS.map(({ kanji }, month) => {
    const cards = view.deck.filter((c) => c.month === month);
    const group = document.createElement("section");
    const title = document.createElement("h3");
    const sign = document.createElement("span");
    sign.lang = "ja";
    sign.setAttribute("aria-hidden", "true");
    sign.textContent = kanji;
    title.append(sign, t("pair", plantName(cards[0]), monthName(cards[0])));
    const row = document.createElement("div");
    row.className = "viewer-row";
    row.append(...cards.map((card) => tile(card, cardLabel(card))));
    group.append(title, row);
    return group;
  });
}

function tile(card, label) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "mini";
  const taken = !view.outer && view.build && !card.design; // eine Lücke im eigenen Deck
  b.setAttribute("aria-label", taken ? t("fillGap", label) : view.build ? label : t("viewLarge", label));
  b.classList.toggle("empty", !!taken);
  const leaf = document.createElement("span");
  leaf.className = "leaf";
  leaf.append(renderFace(card));
  b.append(leaf);
  b.addEventListener("click", () => {
    const index = view.deck.indexOf(card);
    if (!view.build) enlarge(b, index);
    else if (view.outer) choose(b, card.design);
    else { view.seen = index; compare(); }
  });
  return b;
}

// ---------- Ein Motiv in allen Designs ----------
// Legt statt des Decks dieselbe Karte in jedem Design auf, das man hat; back() führt zurück
function compare() {
  if (!view || view.closing || view.outer) return;
  const card = view.deck[view.seen], grid = $("viewerGrid");
  const { deck, places, seen } = view;
  if (view.build) view.turned = false; // die ausgesuchte Karte soll man danach im Deck sehen
  view.outer = { deck, places, seen, grid: view.grid, months: [...grid.childNodes], top: grid.scrollTop };
  view.deck = openDesigns().map((design) => ({ ...card, design }));
  view.places = view.deck.map(place);
  view.grid = true;
  view.seen = Math.max(0, view.deck.findIndex((c) => c.design === (designOf(card) || view.build?.last)));
  grid.replaceChildren();
  setMode("grid", view.seen);
  store.reach("vergleich");
  play("wahl");
  spread();
  $("viewerBack").focus();
}

// Die Karten kommen aus der Mitte an ihre Plätze
function spread() {
  if (calm.matches) return;
  const box = $("viewer").getBoundingClientRect(), x = box.width / 2, y = box.height * .4;
  $("viewerGrid").querySelectorAll(".mini").forEach((mini, i) => {
    const b = mini.getBoundingClientRect();
    if (b.top > box.bottom || b.bottom < 0) return;
    mini.animate({ transform: [`translate(${x - b.left - b.width / 2}px, ${y - b.top - b.height / 2}px) rotate(${i % 2 ? 7 : -7}deg)`, "none"], opacity: [0, 1] }, { duration: 420, delay: Math.min(i, 24) * 14, easing: "cubic-bezier(.2, 1.05, .35, 1)", fill: "backwards" });
  });
}

function leaveCompare() {
  const { deck, places, seen, grid, months: tiles, top } = view.outer;
  land();
  Object.assign(view, { deck, places, seen, grid, outer: null, shown: -1 });
  $("viewerGrid").replaceChildren(...tiles);
  if (view.build) {
    setMode("grid", seen);
    $("viewerGrid").scrollTop = top;
    $("viewerGrid").querySelectorAll(".mini")[seen].focus({ preventScroll: true });
    return;
  }
  setMode("flow", seen);
  showMode();
  $("viewerDesigns").focus();
}

// ---------- Eigenes Deck zusammenstellen ----------
// Eine Karte ist ausgesucht: Sie fliegt an ihren Platz im Deck
function choose(mini, design) {
  if (view.closing || !view.outer) return;
  const from = mini.getBoundingClientRect(), { seen } = view.outer;
  view.build.last = design;
  leaveCompare();
  setCards([[seen, design]]);
  play("ablegen", { delay: calm.matches ? 0 : 200 });
  if (!calm.matches) flyInto(seen, from);
}

// Nimmt die Karte wieder aus dem Deck
function unchoose() {
  if (view.closing || !view.outer) return;
  const { seen } = view.outer;
  leaveCompare();
  setCards([[seen, null]]);
  play("wahl");
}

// Setzt Karten ins Deck, speichert und zeichnet die Plätze neu: [[stelle, design], …]; ohne design bleibt eine Lücke
function setCards(changes) {
  const { build } = view, minis = $("viewerGrid").querySelectorAll(".mini"), cards = { ...build.deck.cards };
  for (const [i, design] of changes) {
    const card = view.deck[i] = { ...view.deck[i], design };
    if (design) cards[card.id] = design.id;
    else delete cards[card.id];
    const fresh = tile(card, cardLabel(card)), focused = minis[i] === document.activeElement;
    minis[i].replaceWith(fresh);
    if (focused) fresh.focus({ preventScroll: true });
  }
  build.deck = { ...build.deck, cards };
  saveDeck(build.deck);
  if (!gaps().length) store.reach("deck-eigen");
  showProgress();
}

const gaps = () => view.deck.flatMap((c, i) => (c.design ? [] : [i]));

// Füllt alle Lücken auf einmal; die Karten drehen sich der Reihe nach um
function fillGaps(designFor) {
  const open = gaps();
  if (!open.length) return;
  if (view.turned) turnGrid();
  setCards(open.map((i) => [i, designFor(i)]));
  if (calm.matches) return play("austeilen");
  const minis = $("viewerGrid").querySelectorAll(".mini");
  open.forEach((i, n) => {
    turnLeaf(minis[i].firstChild, renderBack(view.deck[i].design), { duration: 420, delay: n * 22 });
    rustle(minis[i], n * 22);
  });
}

// Schild über dem Deck: Name, wie viele Karten noch fehlen, Auffüllen, Löschen und am Ende „Mit diesem Deck spielen“
function workbench() {
  const make = (tag, className, ...content) => { const e = document.createElement(tag); e.className = className; e.append(...content); return e; };
  const button = (id, className, onClick, ...content) => { const b = make("button", `btn ${className}`, ...content); b.type = "button"; b.id = id; b.addEventListener("click", onClick); return b; };
  const { build } = view;
  const name = make("input", "deck-name");
  name.type = "text";
  name.maxLength = 24;
  name.value = build.deck.name;
  name.autocomplete = "off";
  name.enterKeyHint = "done";
  name.setAttribute("aria-label", t("deckName"));
  name.addEventListener("change", () => {
    name.value = name.value.trim() || build.deck.name;
    if (name.value === build.deck.name) return;
    build.deck = { ...build.deck, name: name.value };
    if (ownDecks().some((d) => d.id === build.deck.id)) saveDeck(build.deck);
  });
  name.addEventListener("keydown", (e) => { if (e.key === "Enter") name.blur(); });
  // Unsichtbar unter dem Feld: hält es so breit wie den Namen, damit der Stift gleich daneben steht
  const size = make("span", "deck-size", name.value);
  size.setAttribute("aria-hidden", "true");
  for (const type of ["input", "change"]) name.addEventListener(type, () => { size.textContent = name.value; });
  let sure = false;
  const remove = button("deckDelete", "red", () => {
    if (!sure) { sure = true; remove.lastChild.textContent = t("deckDeleteSure"); return; }
    removeDeck(build.deck.id);
    close();
  }, make("span", "", t("deckDelete")));
  return make("section", "workbench",
    make("label", "deck-title", size, name, icon("own/stift")),
    make("p", "deck-count"),
    make("div", "deck-buttons",
      button("deckRandom", "", () => fillGaps(() => shuffled(openDesigns())[0]), icon("sparkles"), make("span", "", t("fillRandom"))),
      button("deckRest", "", () => fillGaps(() => restDesign()), icon("palette"), make("span", "")),
      button("deckUse", "primary", useDeck, make("span", "", t("deckUse"))),
      button("deckShare", "", () => shareDeck(view.build.deck), icon("own/import"), make("span", "", t("deck.shareIt"))),
      remove));
}
const restDesign = () => view.build.last || designOf(view.deck.findLast((c) => c.design) || {}) || openDesigns()[0];

function showProgress() {
  const box = $("viewerGrid").querySelector(".workbench"), left = gaps().length, saved = ownDecks().some((d) => d.id === view.build.deck.id);
  box.querySelector(".deck-count").textContent = left ? t("deckCount", view.deck.length - left, view.deck.length) : t("deckComplete");
  box.querySelector("#deckRest span:last-child").textContent = t("fillRest", restDesign().name);
  box.querySelector("#deckRandom").hidden = box.querySelector("#deckRest").hidden = !left;
  box.querySelector("#deckUse").hidden = box.querySelector("#deckShare").hidden = !!left;
  box.querySelector("#deckDelete").hidden = !saved;
  $("viewerTurn").hidden = left === view.deck.length; // noch keine Karte da
}

async function useDeck() {
  const { id } = view.build.deck, deck = ownDecks().find((d) => d.id === id);
  if (!deck?.complete || view.closing) return;
  store.set("design", id);
  play("kombination");
  loadDesign(deck).catch(() => {}); // für offline
  close();
}

function variants() {
  const group = document.createElement("section"), title = document.createElement("h3"), sign = document.createElement("span"), row = document.createElement("div");
  const card = view.deck[0];
  sign.lang = "ja";
  sign.setAttribute("aria-hidden", "true");
  sign.textContent = MONTHS[card.month].kanji;
  title.append(sign, `${t("pair", plantName(card), monthName(card))} · ${kindLabel(card)}`);
  group.className = "viewer-designs-all";
  row.className = "viewer-row";
  row.append(...view.deck.map((c) => {
    const cell = document.createElement("div"), name = document.createElement("span");
    const chosen = !!view.build && designOf(view.outer.deck[view.outer.seen]) === c.design;
    cell.classList.toggle("chosen", chosen);
    name.className = "viewer-label";
    name.textContent = c.design.name;
    name.setAttribute("aria-hidden", "true");
    cell.append(tile(c, c.design.name), name);
    if (!view.build) markUsed(cell.firstChild, c.design);
    if (chosen) {
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "deck-remove";
      remove.title = t("cardRemove");
      remove.setAttribute("aria-label", t("cardRemove"));
      remove.append(icon("x"));
      remove.addEventListener("click", unchoose);
      cell.append(remove);
    }
    return cell;
  }));
  group.append(title, row);
  return group;
}

// ---------- Geschichte zur Karte ----------
// Steht auf dem Schild unter der Karte. Die Karte wird dafür kleiner (--more in style.css), bleibt aber zu sehen, und beim
// Blättern wechselt der Text mit
const reading = () => !!view?.story && view.mode === "flow";
function markStory() {
  $("viewer").classList.toggle("with-story", reading());
  $("viewerMore").setAttribute("aria-expanded", String(reading()));
}

// Für die Erfolge: gelesene Geschichten und die Tiere, die man groß gesehen hat. Bis Version 415 zählten sie nur im Design „Animiert“, darum heißt die Liste alive
// Beim schnellen Durchblättern zählt nichts
const SEEN = 1200; // Millisekunden
let seeing = 0;
function markSeen() {
  clearTimeout(seeing);
  const card = view?.cards[view.shown];
  seeing = setTimeout(() => { if (card && !document.hidden && view?.cards[view.shown] === card && !noBig()) sawCard(card); }, SEEN);
}
function sawCard(card) {
  if (reading()) store.mark("stories", storyId(card));
  if (card.type === "tane") store.mark("alive", card.id);
}

function showStory(card) {
  // Japanische Schrift im deutschen oder englischen Text: Ohne lang nähme der Browser womöglich chinesische Zeichen
  const parts = storyOf(card).split(/([\u3040-\u30ff\u4e00-\u9fff]+)/).map((part, i) => {
    if (i % 2 === 0) return part;
    const span = document.createElement("span");
    span.lang = "ja";
    span.textContent = part;
    return span;
  });
  $("viewerStoryText").replaceChildren(...parts);
  $("viewerStoryNote").textContent = t("storyNote");
  $("viewerStory").scrollTop = 0;
  hintStory();
}
// Ist der Text länger als sein Platz, zeigt unten ein Pfeil, dass es weitergeht, bis man fast am Ende ist
function hintStory() {
  const text = $("viewerStory");
  text.parentElement.classList.toggle("more-below", text.scrollHeight - text.clientHeight - text.scrollTop > 10);
}
// Ein Tipp auf den Pfeil blättert weiter. Er selbst fängt nichts ab, sonst ließe sich der Text von dort aus nicht ziehen
function readOn(e) {
  const text = $("viewerStory");
  if (e.target.closest("a") || !text.parentElement.classList.contains("more-below") || e.clientY < text.getBoundingClientRect().bottom - 40) return;
  text.scrollBy({ top: text.clientHeight - 80, behavior: calm.matches ? "auto" : "smooth" });
}

// Karte und Schild gleiten von ihrer alten Größe und Stelle an die neue. Beim Blättern gilt die Karte, zu der es geht
// Gleitet der Streifen noch vom Wischen, hält der Browser an seinem Ziel in Pixeln fest. Die Karten sind jetzt aber anders breit: Er liefe ins
// Leere und dann zu einer anderen Karte. Darum scrollt der Streifen so lange nicht, s. loosen(); nur das hält auch iOS an
function toggleStory() {
  if (!view || view.closing || view.mode !== "flow") return;
  const track = $("viewerTrack"), info = $("viewerInfo"), at = Math.max(0, heading()), slide = view.slides[at];
  const measure = () => {
    const box = slide.getBoundingClientRect(); // ist noch die vorige Bewegung im Gang, samt deren Größe
    return { x: box.left + box.width / 2, y: box.top + box.height / 2, w: slide.firstChild.offsetWidth * box.width / slide.offsetWidth, top: info.firstElementChild.getBoundingClientRect().top };
  };
  const a = measure(), gliding = coasting();
  view.toggling?.forEach((run) => run.cancel());
  view.toggling = null;
  view.story = !view.story;
  tellLevels();
  markStory();
  markSeen();
  park(at);
  if (gliding) loosen({ at, left: at * stride() });
  paint();
  play("wahl");
  if (calm.matches) { // zwei Bilder: Im ersten erfährt der Browser, dass der Streifen nicht mehr scrollt
    const { loose } = view;
    if (loose) requestAnimationFrame(() => requestAnimationFrame(() => { if (view?.loose === loose && !view.closing) fasten(); }));
    return;
  }
  const b = measure(), box = track.getBoundingClientRect();
  const transformOrigin = `${b.x - box.left}px ${b.y - box.top}px`, move = { duration: 320, easing: "cubic-bezier(.2, .9, .3, 1)" };
  const run = track.animate({ transformOrigin: [transformOrigin, transformOrigin], transform: [`translate(${a.x - b.x}px, ${a.y - b.y}px) scale(${a.w / b.w})`, "none"] }, move);
  view.toggling = [run, info.animate({ transform: [`translateY(${a.top - b.top}px)`, "none"] }, move)];
  if (view.loose) fastenAfter(run);
  if (reading()) $("viewerStory").parentElement.animate({ opacity: [0, 1] }, { duration: 320, easing: "ease-in" });
}

// Veredelung der gezeigten Karte: ihr Name, links und rechts davon ein Pfeil zur Stufe davor und danach. Darunter steht, wie oft
// die Karte bis zur nächsten Stufe noch zu spielen ist
function showFinish(card) {
  const box = $("viewerFinish"), open = [null, ...finishesOf(card).map((f) => f.id)], at = open.indexOf(finishOf(card) || null);
  const next = FINISHES.find((f) => !open.includes(f.id)), name = (id) => t(`finish.${id || "none"}`);
  const label = document.createElement("span");
  label.append(Object.assign(document.createElement("strong"), { textContent: name(open[at]) }));
  if (next && at === open.length - 1) label.append(Object.assign(document.createElement("small"), { textContent: t("finishLeft", name(next.id), next.from - playsOf(card)) }));
  const arrow = (to, side) => {
    if (!(to in open)) return [];
    const b = document.createElement("button");
    b.type = "button";
    b.className = `icon-btn ${side}`;
    b.setAttribute("aria-label", t("finishTo", name(open[to])));
    b.append(icon("chevron-right"));
    b.addEventListener("click", () => {
      store.setFinish(card.id, open[to]);
      play(open[to] ? "kombination" : "wahl");
      showFinish(card);
      (box.querySelector(`.${side}`) || box.querySelector("button")).focus();
      refinish(card);
    });
    return [b];
  };
  box.setAttribute("role", "group");
  box.replaceChildren(...arrow(at - 1, "less"), label, ...arrow(at + 1, "more"));
}

// Beim Vergleichen: mit dem gezeigten Design spielen, oder dass man es schon tut
function showUse(design, note = "") {
  const box = $("viewerFinish");
  box.removeAttribute("role"); // sonst hieße die Zeile „Veredelung“
  if (design.id === currentDesign().id) {
    const label = document.createElement("strong");
    label.className = "deck-yours";
    label.append(icon("check"), t("deckYours"));
    return box.replaceChildren(label);
  }
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn deck-take";
  b.append(note || t("deckTake"));
  b.addEventListener("click", () => takeDesign(design));
  box.replaceChildren(b);
}

async function takeDesign(design) {
  const here = view, shows = () => view === here && !view.closing && view.outer && view.mode === "flow" && view.cards[view.shown]?.design === design;
  const patience = setTimeout(() => { if (shows()) showUse(design, t("loading")); }, 250);
  try { await loadDesign(design); } catch {
    if (shows()) showUse(design, t("needsNetwork"));
    return;
  } finally { clearTimeout(patience); }
  if (!shows()) return; // schon weitergeblättert
  store.set("design", design.id);
  play("kombination");
  showUse(design);
  $("viewerGrid").querySelectorAll(".viewer-designs-all .mini").forEach((mini, i) => markUsed(mini, view.deck[i].design));
  // Auch das Deck, zu dem es zurückgeht, sieht jetzt so aus
  view.outer.months.flatMap((n) => [...n.querySelectorAll(".leaf")]).forEach((leaf, i) => leaf.replaceChildren(renderFace(view.outer.deck[i])));
  for (const slide of view.outer.places) slide.firstChild.replaceChildren();
}

function markUsed(mini, design) {
  const used = design.id === currentDesign().id;
  mini.parentElement.classList.toggle("chosen", used);
  if (used) mini.setAttribute("aria-current", "true");
  else mini.removeAttribute("aria-current");
}

// Zeigt die Karte überall in ihrer neuen Veredelung, auch schon dort, wohin sie zurückkehrt. Die große blendet über, sobald die neue gemalt ist
function refinish(card) {
  changed();
  const big = view.slides[view.shown].firstChild, old = [...big.querySelectorAll(":scope > :not(.back)")];
  const face = renderFace(card, undefined, true);
  big.prepend(face);
  paint();
  painted(big, 5000).then(() => {
    for (const o of old) o.animate({ opacity: [1, 0] }, { duration: calm.matches ? 0 : 280, easing: "ease-in-out", fill: "forwards" }).finished.then(() => o.remove(), () => {});
  });
  const same = (c) => c.id === card.id;
  $("viewerGrid").querySelectorAll(".leaf").forEach((leaf, i) => { if (same(view.deck[i])) leaf.replaceChildren(renderFace(view.deck[i])); });
  if (view.outer) { // auch im Deck, zu dem es zurückgeht
    const i = view.outer.deck.findIndex(same);
    view.outer.months.flatMap((n) => [...n.querySelectorAll(".leaf")])[i]?.replaceChildren(renderFace(view.outer.deck[i]));
    view.outer.places[i].firstChild.replaceChildren();
  }
}

// Die Karte in der Mitte fliegt von ihrem Platz heran. Vorher trägt nur sie ein Bild (view.alone), damit sie nach dem Tipp gleich losfliegt; die Nachbarn
// im Streifen kommen dazu, wenn sie unterwegs ist, und blenden ein
function comeFrom(place) {
  const opening = view, fade = calm.matches ? 0 : 300;
  // Erst lesen, dann ändern: Fliegt die Karte schon, rückt der Browser den Streifen zurecht, und nach loosen() müsste er alles noch einmal anordnen
  const held = scrolled(), { run } = flyOut(view.slides[view.shown], place);
  loosen(held);
  fastenAfter(run);
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (view !== opening || view.closing || !view.alone) return;
    gather();
    if (run.playState !== "finished") for (const slide of others(view.shown)) slide.animate({ opacity: [0, 1] }, { duration: fade, delay: fade / 3, easing: "ease-out", fill: "backwards" });
  }));
}
function gather() {
  if (!view.alone) return;
  view.alone = false;
  paint();
}

// Vom Raster in den Cover-Flow: Die Karte zeigt dieselbe Seite wie dort
function enlarge(mini, index) {
  if (view.closing) return;
  if (view.piles) store.reach("nah");
  view.alone = true;
  setMode("flow", index);
  if (facedown()) { view.flips.set(index, new Spring(180, 120, 17)); paint(); }
  comeFrom(mini);
  $("viewerInfo").animate({ opacity: [0, 1] }, { duration: calm.matches ? 0 : 340, easing: "ease-in" });
  (view.outer || view.piles ? $("viewerBack") : $("viewerModes").querySelector('[data-mode="grid"]')).focus(); // führt zurück ins Raster
}

// Vom Cover-Flow oder Quiz zurück ins Raster: Die große Karte fliegt auf ihren Platz und federt dort ein, das Raster liegt schon
// fertig da. vy: Schwung eines Wischens nach oben oder unten in Pixeln je Sekunde, mit dem sie losfliegt
function flyToGrid(vy = 0) {
  if (isTable()) { // dort gibt es keine große Karte
    setMode("grid", view.seen);
    $("viewerGrid").animate({ opacity: [0, 1] }, { duration: calm.matches ? 0 : 220, easing: "ease-out" });
    return;
  }
  const index = view.seen, from = stance(view.slides[Math.max(0, view.shown)]), held = pose();
  // Alle Karten des Rasters zu zeichnen dauert am Handy mehrere Bilder lang. Darum bleibt es noch unsichtbar, bis die Karte unterwegs ist
  const grid = $("viewerGrid");
  grid.classList.add("waiting");
  setMode("grid", index);
  flyInto(index, { ...held, from, vy });
  requestAnimationFrame(() => requestAnimationFrame(() => {
    grid.classList.remove("waiting");
    if (isGrid()) grid.animate({ opacity: [0, 1] }, { duration: calm.matches ? 0 : 220, easing: "ease-out" });
  }));
}

// So liegt die Karte in der Mitte gerade in der Luft, für flyHome()
function pose() {
  const off = Math.max(0, view.shown) - (view.slides.length > 1 ? position() : 0); // gleitet der Streifen noch, steht sie schräg, s. paint()
  return { tilt: [tiltX.value, tiltY.value - off * 26], flip: view.flips.get(view.shown)?.value || 0 };
}

// Eine Karte fliegt auf ihren Platz im Raster. Den Streifen mit der großen gibt es da schon nicht mehr, darum fliegt eine Kopie. how: s. flyHome()
function flyInto(index, how) {
  const mini = $("viewerGrid").querySelectorAll(".mini")[index], leaf = mini.firstChild;
  const el = document.createElement("div"), big = document.createElement("div");
  el.className = "viewer-fly";
  el.inert = true;
  big.className = "big-card";
  big.append(renderFace(view.deck[index], undefined, true));
  addBack(big, view.outer ? renderBack(view.deck[index].design) : gridBack());
  el.append(big);
  $("viewer").append(el);
  leaf.style.opacity = 0;
  const side = !facedown() ? 0 : how.flip < 0 ? -180 : 180; // wie die anderen im Raster, auf dem kürzeren Weg
  const fly = view.fly = { el, leaf };
  flyHome(el, mini, { ...how, side }).landed.then(() => { if (view?.fly === fly) { land(); refreshPiles(); } });
}

// Die fliegende Karte ist angekommen, oder es geht vorher schon weiter: die im Raster zeigen
function land() {
  if (!view?.fly) return;
  view.fly.el.remove();
  view.fly.leaf.style.opacity = "";
  view.fly.leaf.parentElement.classList.remove("landing");
  view.fly = null;
}

// Wischen nach oben oder unten: Die mittlere Karte folgt dem Finger, die Beschreibung blendet dabei aus
function swipeTo(dy) {
  const slide = view.slides[view.shown];
  if (!slide) return;
  slide.style.transform = `translateY(${dy}px) scale(${(1 - Math.min(.12, Math.abs(dy) / 1800)).toFixed(4)})`;
  $("viewerInfo").style.opacity = Math.max(0, 1 - Math.abs(dy) / 220).toFixed(3);
}

// Eine Ebene zurück: aus dem Cover-Flow oder Quiz ins Raster, sonst schließen. vy, dir: Schwung und Richtung eines Wischens
function back(vy = 0, dir = 0) {
  if (!view || view.closing) return;
  if (!isGrid() && view.grid) flyToGrid(vy);
  else if (view.outer) leaveCompare();
  else close(vy, dir);
}

// Für „Zurück“ und „Vorwärts“, s. back.js: die Ebenen, auf denen man gerade ist, passend zu back() und retreat()
function tellLevels() {
  const { outer, build, grid } = view, path = ["viewer"];
  if (outer) {
    if (outer.grid && !build) path.push("viewer/karte");
    path.push("viewer/designs");
  }
  if (!isGrid() && grid) path.push(outer ? "viewer/design" : "viewer/karte");
  if (reading()) path.push("viewer/geschichte");
  opened("viewer", path);
}
let again = null; // öffnet die Sammlung wieder; eine Karte vom Tisch liegt vielleicht nicht mehr dort
function reopen(key) {
  if (key === "viewer") return again?.();
  if (!view || view.closing) return;
  if (key === "viewer/designs") compare();
  else if (key === "viewer/geschichte") toggleStory();
  else enlarge($("viewerGrid").querySelectorAll(".mini")[view.seen], view.seen);
}

// Esc, „Zurück“ am Handy und ein Tipp daneben schließen zuerst die Geschichte
const retreat = () => (reading() ? toggleStory() : back());

// Beim Loslassen: weit oder schnell genug, dann eine Ebene zurück (ins Raster oder, wo es keines gibt, weg; eine Karte aus
// dem Spiel fliegt dabei an ihren Platz), sonst federt die Karte zurück
function endSwipe(p, cancelled) {
  const trail = p.trail.filter(([at]) => p.trail.at(-1)[0] - at < 90);
  const [t0, y0] = trail[0], [t1, y1] = trail.at(-1);
  const vy = t1 > t0 ? (y1 - y0) / (t1 - t0) * 1000 : 0, dy = y1 - p.y;
  if (!cancelled && Math.abs(dy + vy * .12) > 110 && vy * dy >= 0) return back(vy, Math.sign(dy));
  const slide = view.slides[view.shown], info = $("viewerInfo");
  const now = [slide.style.transform, info.style.opacity];
  unswipe();
  const spring = { duration: calm.matches ? 0 : 320, easing: "cubic-bezier(.2, 1.3, .4, 1)" }; // nicht „back“: das verdeckte back() oben
  slide?.animate({ transform: [now[0], "none"] }, spring);
  info.animate({ opacity: [now[1], 1] }, spring);
}

function unswipe() {
  for (const slide of view.slides) slide.style.transform = "";
  $("viewerInfo").style.opacity = "";
}

// Liegen mehrere Karten im Streifen, schneidet er an seinen Rändern ab, was vom Tisch heranfliegt oder dorthin zurück. Für den Flug
// scrollt er darum nicht mehr, sondern ist um dieselbe Strecke verschoben: Alles bleibt, wo es ist, nur ohne Rand
const scrolled = () => ({ at: position(), left: $("viewerTrack").scrollLeft });
function loosen({ at, left } = scrolled()) {
  if (view.loose || view.cards.length < 2) return;
  const track = $("viewerTrack");
  view.glide = null;
  view.loose = { at, left };
  track.classList.add("loose");
  track.style.translate = `${-left}px`;
}
function fasten() {
  if (!view?.loose) return;
  const { left } = view.loose, track = $("viewerTrack");
  view.loose = view.arrival = null;
  track.classList.remove("loose");
  track.style.translate = "";
  track.scrollLeft = left;
}
// Wieder scrollen, sobald diese Bewegung zu Ende ist. Ist sie überholt, entscheidet die nächste
function fastenAfter(run) {
  view.arrival = run;
  run.finished.then(() => { if (view?.arrival === run && !view.closing) fasten(); }, () => {});
}
// Man blättert schon, während die Karte noch heranfliegt: Sie ist sofort da
function arrive() {
  if (!view.loose || view.closing) return;
  view.arrival?.finish();
  fasten();
  gather();
}
const others = (index) => view.slides.filter((slide, i) => i !== index && slide.firstChild.firstChild); // die Nachbarn, die man sieht

// Im Fächer liegen Nachbarkarten über der Karte. Damit sie beim Flug nicht erst obenauf liegt und dann
// darunter springt, liegt über der großen Karte eine Kopie dieser Nachbarn. Sie blendet gegenläufig zum
// Hintergrund; die echten sind so lange unsichtbar, sonst sähe man ihre Schatten doppelt. Dafür opacity
// statt visibility: Versteckte Karten können ihre fertig gezeichnete Ebene verlieren, und bis sie neu gezeichnet
// ist, fehlen sie beim Zurückkehren kurz.
function cover() {
  uncover();
  const { el } = view.from, root = el.parentElement, box = root.getBoundingClientRect();
  const layer = document.createElement("div");
  layer.className = "viewer-cover";
  layer.inert = true;
  layer.style.cssText = `left: ${box.left}px; top: ${box.top}px; width: ${box.width}px; height: ${box.height}px`;
  layer.style.setProperty("--w", `${el.offsetWidth}px`);
  view.covering = [...root.querySelectorAll(".card")].filter((c) => +c.style.zIndex > +el.style.zIndex);
  for (const card of view.covering) {
    const copy = card.cloneNode(true);
    for (const img of copy.querySelectorAll("img")) img.decoding = "sync"; // sonst fehlt das Bild kurz
    copyFoils(card, copy);
    layer.append(copy);
    card.style.opacity = 0;
  }
  $("viewer").append(layer);
  return layer;
}

function uncover() {
  $("viewer").querySelector(".viewer-cover")?.remove();
  for (const card of view.covering || []) card.style.opacity = "";
  view.covering = null; // sonst deckte ein zweites uncover() auch die Karte wieder auf, die gerade zurückfliegt
}

// Die Karte liegt wieder auf dem Tisch
function putBack() {
  if (!view.from) return;
  uncover();
  view.from.el.style.opacity = "";
}

// vy, dir: mit welchem Schwung weggewischt, und nach oben (-1) oder unten (1); dann fliegt die Karte von dort, wo der Finger sie losgelassen hat
async function close(vy = 0, dir = 0) {
  if (!view || view.closing) return;
  view.closing = true;
  note("Großansicht schließt aus", view.mode);
  left("viewer");
  view.stop?.();
  view.stop = null;
  land();
  const slide = view.slides[view.shown], swiped = slide?.style.transform || "", held = slide && pose();
  if (view.sprites) { // inzwischen weitergeblättert: Diese Karte kehrt zurück, nicht die, mit der es anfing
    putBack();
    view.from = slide && !view.outer ? view.sprites[view.shown] : null; // beim Vergleichen der Designs blendet alles nur aus
    if (view.from) {
      loosen();
      view.from.el.style.opacity = 0;
    }
  }
  play("zu");
  tiltX.to = tiltY.to = 0;
  wake();
  const opt = { duration: calm.matches ? 0 : BACK, easing: "ease-out", fill: "forwards" };
  const runs = [$("viewerBg"), $("deckBar"), $("pilesBar"), $("pilesTitle"), $("viewerModes"), $("viewerBack"), $("viewerDesigns"), $("viewerTurn"), $("viewerClose"), $("viewerGrid"), $("viewerQuiz"), $("quizCount"), $("viewerTable"), $("viewerShuffle")].map((e) => e.animate({ opacity: 0 }, opt));
  runs.push($("viewerInfo").animate({ opacity: [$("viewerInfo").style.opacity || 1, 0] }, opt)); // beim Wischen schon blasser
  $("viewerInfo").style.opacity = "";
  runs.push($("viewerBar").animate({ transform: barLift() }, opt));
  if (view.piles && !view.outer && isGrid()) runs.push(...carry(false));
  if (view.from) runs.push(cover().animate({ opacity: [0, 1] }, opt), ...others(view.shown).map((s) => s.animate({ opacity: 0 }, { ...opt, duration: opt.duration * .6 })));
  if (view.from) { // erst wenn sie ruht, wird getauscht: Übernähme der Tisch sie in voller Fahrt, stünde sie kurz still, bis die Ansicht geschlossen ist
    view.landing = flyHome(slide, view.from, { ...held, vy });
    runs.push(...view.landing.runs);
  }
  else if (swiped) runs.push(slide.animate({ transform: [swiped, `translateY(${dir * innerHeight}px)`], opacity: [1, 0] }, { ...opt, easing: "ease-in" }));
  else runs.push($("viewerTrack").animate({ opacity: 0 }, opt));
  const closed = view;
  view.runs = runs;
  await Promise.allSettled(runs.map((r) => r.finished));
  if (view !== closed) return; // ein zweites „Zurück“: Der Browser hat die Ansicht schon selbst geschlossen
  putBack(); // im selben Bild wie das Schließen: Das Ereignis „close“ kommt womöglich ein Bild zu spät
  $("viewer").close();
  runs.forEach((r) => r.cancel());
}

// Von einer Karte zur nächsten, auf Bruchteile genau: offsetWidth rundet, und bis zur letzten Karte wären das etliche Pixel
function stride() {
  const { slides } = view, n = slides.length - 1;
  return n ? (slides[n].offsetLeft - slides[0].offsetLeft) / n : slides[0].offsetWidth;
}
// Der Streifen scrollt gerade von selbst oder unter dem Finger. Ob ein Wischen schon ausgelaufen ist, sagt der Browser nicht überall; kurz nach der letzten Bewegung gilt es noch
const coasting = () => performance.now() - rolled < COAST || (!view.loose && !view.glide && Math.abs(position() - view.shown) > .002);
const position = () => (view.loose ? view.loose.at : $("viewerTrack").scrollLeft / stride());

// Der Streifen steht sofort bei dieser Karte und rastet wieder ein
function park(index) {
  arrive();
  const track = $("viewerTrack");
  view.glide = null;
  track.style.scrollSnapType = "";
  track.scrollLeft = index * stride();
}

// Schreibt nur, was sich geändert hat: Bei 240 Bildern pro Sekunde bleiben je Bild gut 4 ms
const written = new WeakMap();
function put(node, name, value) {
  const seen = written.get(node) || written.set(node, {}).get(node);
  if (seen[name] === value) return;
  seen[name] = value;
  node.style.setProperty(name, value);
}

// Jede Karte, die in die Mitte kommt, schnippt einmal, wie beim Daumenkino. Rauschen viele vorbei, etwa mit dem Mausrad, werden die
// Klänge leiser und nie zu dicht, und beim Auslaufen hört man sie wieder einzeln. Vier Aufnahmen, nie dieselbe zweimal nacheinander
let flicked = 0, sample = 1;
function flick() {
  const now = performance.now(), since = now - flicked;
  if (since < FLICK) return;
  flicked = now;
  sample = (sample + Math.floor(Math.random() * 3)) % 4 + 1;
  play(`blaettern-${sample}`, { gain: .4 + .6 * Math.min(1, since / 250), each: true });
}

// Nur die Karten in Sichtweite tragen ein Bild
function paint() {
  if (noBig() || !$("viewer").open) return; // gerade geschlossen, das Ereignis dazu kommt erst noch
  const track = $("viewerTrack");
  const pos = position();
  const reach = Math.ceil(track.clientWidth / view.slides[0].offsetWidth / 2) + 1;
  const near = clamp(Math.round(pos), view.cards.length - 1);
  view.slides.forEach((slide, i) => {
    const big = slide.firstChild;
    const off = i - pos;
    if (Math.abs(off) > (view.alone ? .5 : reach)) { if (big.firstChild) big.replaceChildren(); view.flips.delete(i); return; }
    if (!big.firstChild) {
      big.append(renderFace(view.cards[i], undefined, true));
      addBack(big, renderBack(view.outer ? view.cards[i].design : undefined));
    }
    const side = clamp(off, 1.5);
    const share = i === near ? Math.max(0, 1 - 2 * Math.abs(off)) : 0; // beim Blättern gibt eine Karte die Neigung an die nächste weiter
    const rx = tiltX.value * share, ry = tiltY.value * share;
    const flip = view.flips.get(i)?.value || 0;
    put(big, "transform", `perspective(1200px) rotateX(${rx.toFixed(2)}deg) rotateY(${(ry - side * 26 + flip).toFixed(2)}deg) scale(${(1 - Math.abs(side) * .12).toFixed(3)})`);
    big.classList.toggle("turning", Math.abs(flip) > .01); // umgedreht oder gerade dabei
    const foil = big.querySelector(".foil");
    if (foil) lean(foil, ry - side * 26, rx);
    if (i === near) enliven(foil);
    if (share > .9 && Math.min(Math.abs(rx), Math.abs(ry)) > TILT * .45) { // in alle vier Richtungen schräg gehalten
      view.corners.add(`${rx > 0}${ry > 0}`);
      if (view.corners.size === 4) store.reach("licht");
    }
    put(big, "--shine", Math.min(1, Math.hypot(rx, ry) / TILT).toFixed(2));
    if (!rx && !ry) return; // ohne Neigung ist der Glanz unsichtbar
    put(big, "--shine-x", `${(50 + ry * 3.2).toFixed(1)}%`);
    put(big, "--shine-y", `${(50 - rx * 3.2).toFixed(1)}%`);
  });
  if (near !== view.shown) {
    if (view.shown >= 0) flick();
    view.shown = near;
    for (const [i, flip] of view.flips) if (i !== near) flip.to = 0; // weitergeblättert: wieder aufdecken
    view.slides.forEach((slide, i) => slide.classList.toggle("near", i === near));
    const c = view.cards[near];
    view.seen = view.deck.indexOf(c);
    $("viewerKanji").textContent = MONTHS[c.month].kanji;
    $("viewerName").textContent = view.outer ? c.design.name : t("pair", plantName(c), monthName(c));
    $("viewerType").textContent = kindLabel(c);
    $("viewerCount").textContent = t("countOf", near + 1, view.cards.length);
    fitText();
    // Die Quelle steht bei den Lizenzen in den Einstellungen; selbst gestaltete Designs haben keine
    const source = document.querySelector(`[data-deck="${designOf(c).id}"] a[rel="noopener"]`);
    $("viewerSource").hidden = !source;
    if (source) $("viewerSource").href = source.href;
    showStory(c);
    markSeen();
    if ($("viewer").classList.contains("with-finish")) view.outer ? showUse(c.design) : showFinish(c);
  }
}

// Hoch am Handy bricht die Beschriftung nicht um; eine zu lange Zeile wird kleiner, damit sie zwischen die Pfeile passt
function fitText() {
  const text = document.querySelector(".viewer-text");
  text.style.setProperty("--fit", 1);
  const { clientWidth: room, scrollWidth: wide } = text; // sonst ist .viewer-text kein Kasten und beide sind 0
  if (wide > room) text.style.setProperty("--fit", (room / wide).toFixed(3));
}

function wake() {
  if (frame) return;
  last = performance.now();
  frame = requestAnimationFrame(tick);
}

function tick(now) {
  frame = 0;
  if (!view) return;
  const dt = Math.min(.05, Math.max(.001, (now - last) / 1000));
  last = now;
  const steps = Math.ceil(dt / .004);
  const springs = [tiltX, tiltY, ...view.flips.values()];
  for (const s of springs) for (let i = 0; i < steps; i++) s.step(dt / steps);
  const { glide } = view;
  if (glide) {
    for (let i = 0; i < steps; i++) glide.step(dt / steps);
    if (glide.resting(.002)) park(glide.to);
    else $("viewerTrack").scrollLeft = glide.value * stride();
  }
  paint();
  if (view.glide || !springs.every((s) => s.resting(.05))) frame = requestAnimationFrame(tick);
}

function tiltTo(e) {
  if (noBig()) return;
  // Die Maus liest oder blättert unten oder ist oben in der Zeile mit den Knöpfen
  if (e.pointerType === "mouse" && (e.target.closest("#viewerInfo, #viewerQuiz") || e.clientY < $("viewerClose").getBoundingClientRect().bottom)) return level();
  const box = view.slides[view.shown].getBoundingClientRect();
  const big = view.slides[view.shown].firstChild;
  // Abstand von der Mitte der ungeneigten Karte, 1 = Rand
  const x = (e.clientX - box.left - box.width / 2) / (big.offsetWidth / 2);
  const y = (e.clientY - box.top - box.height / 2) / (big.offsetHeight / 2);
  if (Math.max(Math.abs(x), Math.abs(y)) > EDGE) return level();
  tiltY.to = clamp(x, 1) * TILT;
  tiltX.to = clamp(-y, 1) * TILT;
  wake();
}

// Die Karte neigt sich mit dem Gerät, s. js/sway.js; ein Finger, der sie neigt oder wegwischt, geht vor
function sway(x, y) {
  const p = view?.press;
  if (!view || view.closing || noBig() || (p?.held && (p.tilting || p.swipe))) return;
  if (Math.hypot(y * -TILT - tiltX.to, x * TILT - tiltY.to) < .1) return; // das Zittern der Hand: nicht dauernd neu malen
  tiltX.to = -y * TILT;
  tiltY.to = x * TILT;
  wake();
}

// Der Finger liegt still auf der mittleren Karte: Ab jetzt neigt er sie. Bewegt er sich vorher, ist es ein Wischen
function hold(p) {
  if (view?.press !== p || p.moved || view.closing || noBig() || Math.abs(position() - view.shown) > .02) return;
  p.tilting = true;
  tiltTo(p.last);
}

function release() {
  const p = view?.press;
  if (!p) return;
  clearTimeout(p.timer);
  p.held = false;
  if (p.tilting) p.moved = true; // hat sich die Karte schon geneigt, ist das Loslassen kein Tipp, der sie umdreht
  p.tilting = false;
}

function level() {
  tiltX.to = tiltY.to = 0;
  if (view) wake();
}

// Am Ende geht es vorn weiter. Schnelles Weiterschalten zählt vom Ziel aus, nicht vom Zwischenstand
function step(by) {
  const n = view.cards.length, start = heading();
  const goal = (start + by + n) % n;
  scrollToCard(goal, Math.abs(goal - start) === 1);
}

// Dreht die Karte in der Mitte um und wieder zurück. Die angetippte Hälfte der Karte weicht nach hinten aus: rechts (dir 1) dreht sie um +180°, links um −180°.
// Das Ziel bleibt zwischen −180 und 180 (0 = Vorderseite), sonst drehte sie sich beim Aufdecken mehrmals
function turn(dir = 1) {
  const flip = view.flips.get(view.shown) || new Spring(0, 120, 17);
  view.flips.set(view.shown, flip);
  let to = flip.to + dir * 180;
  if (Math.abs(to) > 180) {
    const lap = Math.sign(to) * 360; // dieselbe Lage, eine Runde weniger
    to -= lap;
    flip.value -= lap;
  }
  flip.to = to;
  play("umdrehen");
  wake();
}

const heading = () => (view.glide ? view.goal : view.shown);

// Der Streifen gleitet an einer Feder, nicht mit dem sanften Scrollen des Browsers: Das finge bei jeder weiteren Karte wieder aus
// dem Stand an, und schnelles Blättern ruckelte. Hier rückt nur das Ziel weiter, der Schwung bleibt. Gerechnet wird in Karten
function scrollToCard(index, smooth = true) {
  arrive();
  view.goal = index;
  view.stepped = performance.now();
  if (!view.glide) {
    view.glide = new Spring(position(), 200, 28);
    $("viewerTrack").style.scrollSnapType = "none"; // sonst rastet der Browser bei jedem Zwischenschritt ein
  }
  if (smooth && !calm.matches) view.glide.to = index;
  else view.glide.jump(index);
  wake();
}

// Mausrad: eine Raste, eine Karte, auch wenn der Browser schnelle Rasten in einem Ereignis zusammenfasst. Eine Raste erkennt man an
// wheelDelta: 120, mit Skalierung in Windows 150, 180, …; die kleinste bisher (notch) ist das Maß. Touchpads melden viele kleine
// Schritte, darum wird gesammelt und das Tempo begrenzt. Seitliches Wischen auf dem Touchpad scrollt der Browser selbst.
const wheel = { sum: 0, at: 0, notch: Infinity };
function onWheel(e) {
  if (!view || noBig() || view.cards.length < 2 || e.ctrlKey) return;
  if (Math.abs(e.deltaX) > Math.abs(e.deltaY) && !e.shiftKey) {
    if (view.glide) e.preventDefault(); // zwei Bewegungen zugleich zerrten am Streifen
    return;
  }
  const story = e.target.closest("#viewerStory");
  if (story && story.scrollHeight > story.clientHeight) return; // der Text ist länger als sein Platz und scrollt selbst
  e.preventDefault();
  if (view.closing) return;
  const now = performance.now();
  const delta = (e.deltaY || e.deltaX) * [1, 40, 800][e.deltaMode];
  const turned = Math.abs(e.wheelDeltaY || e.wheelDeltaX || 0);
  let by = Math.sign(delta);
  if (turned >= 120 && turned % 30 === 0) {
    wheel.notch = Math.min(wheel.notch, turned);
    by *= Math.round(turned / wheel.notch);
  } else {
    if (now - wheel.at > 300 || delta * wheel.sum < 0) wheel.sum = 0;
    wheel.sum += delta;
    wheel.at = now;
    if (Math.abs(wheel.sum) < 50 || now - view.stepped < 80) return;
    wheel.sum = 0;
  }
  const goal = Math.max(0, Math.min(view.cards.length - 1, heading() + by)); // an den Enden ist Schluss, anders als bei den Pfeilen
  if (goal !== heading()) scrollToCard(goal);
}

let changed = null; // s. setupViewer()
// onLook: Karten können jetzt anders aussehen, weil eine eine andere Veredelung hat oder die Ansicht zu ist
export function setupViewer(onLook) {
  changed = onLook;
  const viewer = $("viewer");
  const gallery = () => view?.cards.length > 1;
  showDecks = setupDeckBar(redeck);
  $("viewerPrev").addEventListener("click", () => step(-1));
  $("viewerNext").addEventListener("click", () => step(1));
  $("viewerTrack").addEventListener("scroll", () => {
    rolled = performance.now();
    if (view) wake();
  }, { passive: true });
  $("viewerDesigns").addEventListener("click", compare);
  $("viewerTurn").addEventListener("click", turnGrid);
  $("viewerMore").addEventListener("click", () => {
    if (view) view.toggled = performance.now();
    toggleStory();
  });
  $("viewerStory").addEventListener("scroll", hintStory, { passive: true });
  $("viewerStory").addEventListener("click", readOn);
  const resized = new ResizeObserver(hintStory); // auch beim Öffnen: Solange die Geschichte zu ist, hat sie keine Größe
  for (const node of [$("viewerStory"), ...$("viewerStory").children]) resized.observe(node);
  $("viewerSource").addEventListener("click", remember);
  $("viewerBack").addEventListener("click", () => back());
  for (const b of $("viewerModes").children) {
    b.addEventListener("click", () => {
      if (!view || view.closing || view.mode === b.dataset.mode) return;
      if (b.dataset.mode === "grid") return flyToGrid();
      setMode(b.dataset.mode, view.seen);
      showMode();
    });
  }
  new ResizeObserver(() => {
    if (!view || noBig()) return;
    fitText();
    if (!view.glide && !view.loose) park(Math.max(0, view.shown)); // sonst passt es das nächste Bild an oder die Karte fliegt gerade
    wake();
  }).observe($("viewerTrack"));

  visualViewport?.addEventListener("resize", unzoom);
  viewer.addEventListener("wheel", onWheel, { passive: false });
  viewer.addEventListener("pointerdown", (e) => {
    if (!view || !e.isPrimary) return;
    if (view.closing) { // die Karte federt nur noch nach: gleich fertig, dann geht es am Tisch weiter
      if (view.landing?.run.currentTime > BACK) view.landing.runs.forEach((run) => run.finish());
      return;
    }
    arrive();
    release();
    const p = view.press = { x: e.clientX, y: e.clientY, at: performance.now(), held: true, moved: false, tilting: false, last: e, swipe: null, trail: [] };
    // Nach oben oder unten wischen führt ins Raster zurück oder schließt; ob es ein solches Wischen ist, entscheidet die
    // erste Bewegung. Neigen lässt sich die Karte mit dem Finger erst, wenn er still auf ihr liegt, s. hold()
    if (e.pointerType === "mouse" || noBig() || isQuiz() || e.target.closest("#viewerInfo, button, a")) p.swipe = false;
    if (e.pointerType === "mouse") { if (!gallery()) tiltTo(e); }
    else if (e.target.closest(".near .big-card")) p.timer = setTimeout(hold, HOLD, p);
  });
  viewer.addEventListener("pointermove", (e) => {
    if (!view || view.closing) return;
    const p = view.press;
    if (p) p.last = e;
    if (p && Math.hypot(e.clientX - p.x, e.clientY - p.y) > 8) p.moved = true;
    if (p?.swipe === null && !p.tilting && p.moved) {
      p.swipe = Math.abs(e.clientY - p.y) > Math.abs(e.clientX - p.x) * 1.2;
      if (p.swipe) { clearTimeout(p.timer); level(); }
    }
    if (p?.swipe) {
      p.trail.push([e.timeStamp, e.clientY]);
      return swipeTo(e.clientY - p.y);
    }
    if (e.pointerType === "mouse" || p?.tilting) tiltTo(e);
  });
  viewer.addEventListener("pointerup", (e) => {
    release();
    if (e.pointerType !== "mouse") level();
    if (view?.press?.swipe && view.press.trail.length && !view.closing && !noBig()) endSwipe(view.press);
  });
  viewer.addEventListener("pointercancel", () => {
    if (view?.glide) park(view.goal); // der Finger übernimmt und scrollt selbst
    release();
    level();
    if (view?.press?.swipe && view.press.trail.length && !view.closing && !noBig()) endSwipe(view.press, true);
  });
  // Neigt der Finger die Karte, darf der Browser nicht scrollen; das geht nur hier, touch-action gilt schon ab der Berührung
  $("viewerTrack").addEventListener("touchmove", (e) => { if (view?.press?.tilting && e.cancelable) e.preventDefault(); }, { passive: false });
  // Langes Drücken öffnet unter Android sonst das Menü für Bilder
  viewer.addEventListener("contextmenu", (e) => { if (e.pointerType !== "mouse" && !e.target.closest("a")) e.preventDefault(); });
  viewer.addEventListener("pointerleave", level);
  // Der Klick des Tipps, der die Ansicht geöffnet hat, trifft schon, was jetzt unter dem Finger liegt, etwa „Geschichte“.
  // Einen eigenen Klick erkennt man am press davor, einen von der Tastatur am fehlenden detail. Ebenso der zweite eines Doppeltipps
  // auf „Geschichte“: Der Knopf ist da schon weggerückt
  viewer.addEventListener("click", (e) => {
    if (!view || !e.detail || (view.press && !(performance.now() - view.toggled < TWICE && !e.target.closest("button")))) return;
    e.preventDefault();
    e.stopPropagation();
  }, true);
  viewer.addEventListener("click", (e) => {
    if (e.target.closest("[data-close]")) return close();
    if (!view?.press || view.press.moved || view.closing || noBig() || e.target.closest("a")) return;
    if (!e.target.isConnected) return; // die Rückseite einer Karte, die sich im Raster noch umdrehte: Sie ist schon weg, die Karte aber offen
    // Überall gleich: Ein Tipp auf die Karte dreht sie um, einer auf eine Nachbarkarte holt sie in die Mitte, einer daneben
    // (auch links und rechts neben der Beschreibung, nur nicht auf sie und keinen Knopf) führt eine Ebene zurück, s. retreat()
    const big = e.target.closest(".big-card"), index = view.slides.indexOf(big?.parentElement);
    if (index === view.shown) turn(Math.sign(e.clientX - middle(big)) || 1);
    else if (index >= 0) scrollToCard(index);
    else if (!isQuiz() && !e.target.closest(".viewer-plate, button")) retreat(); // im Quiz tippt man leicht daneben
  });
  viewer.addEventListener("cancel", (e) => { e.preventDefault(); retreat(); }); // Esc, am Handy die Geste „Zurück“
  register("viewer", { back: retreat, reopen });
  viewer.addEventListener("close", () => {
    left("viewer");
    forget();
    hush();
    unsway?.();
    unsway = null;
    warmUp([]);
    putBack(); // falls der Browser die Ansicht ohne close() geschlossen hat, etwa beim zweiten „Zurück“ kurz nacheinander
    view.stop?.();
    view.runs?.forEach((r) => r.cancel()); // sonst bliebe alles unsichtbar
    land();
    fasten();
    $("viewerInfo").style.opacity = "";
    $("viewerTrack").replaceChildren();
    for (const id of ["viewerGrid", "viewerQuiz", "quizCount", "viewerTable", "pilesBar"]) $(id).replaceChildren();
    const then = view.onClose;
    view = null;
    changed();
    then?.();
  });
  addEventListener("keydown", (e) => {
    if (!gallery() || isGrid() || (e.key !== "ArrowLeft" && e.key !== "ArrowRight") || e.altKey || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    step(e.key === "ArrowLeft" ? -1 : 1);
  }, true);
}
