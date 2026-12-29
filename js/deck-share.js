// Eigenes Deck teilen, als Link oder als Bild. Im Link steckt das ganze Deck: #deck/<name>/<designs, mit Punkten dazwischen>/<je Karte ein Zeichen aus SIGNS, in der Reihenfolge von DECK>.
// Was hinter # steht, schickt der Browser nie an den Server; er erfährt also nichts davon. Wer den Link öffnet, sieht das Deck und kann es übernehmen, auch wenn er noch nicht alle
// Designs darin hat: Diese Plätze bleiben leer, bis er sie freischaltet.
// Links liegen in fremden Nachrichten und sollen immer gelten: Weder ihr Aufbau noch SIGNS, die Reihenfolge von DECK oder die id eines Designs dürfen sich ändern. Was für ein weggefallenes Design gilt, sagt designNow() in js/store.js.
import { DECK } from "./cards.js";
import { DESIGNS, isOpen, newDeck, renderFace, saveDeck } from "./designs.js";
import { el } from "./dialogs.js";
import { choose, tellError } from "./duel-dialogs.js";
import { load, write } from "./foil.js";
import { linkWays } from "./friends.js";
import { currentLanguage, t } from "./i18n.js";
import { saveFile } from "./sheet.js";
import * as store from "./store.js";
import { RATIO } from "./table.js";

const SCREEN = "#deck/", SIGNS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
const NAME = 24; // Zeichen, wie im Feld in js/viewer.js

const linkTo = ({ name, cards }) => {
  const ids = [...new Set(DECK.map((c) => cards[c.id]))], whole = name.toWellFormed?.() ?? name; // ein halbes Emoji am Ende ließe sich nicht verschicken
  return `${location.origin}${location.pathname}${SCREEN}${encodeURIComponent(whole)}/${ids.join(".")}/${DECK.map((c) => SIGNS[ids.indexOf(cards[c.id])]).join("")}`;
};
// { name, cards } oder null, wenn etwas nicht stimmt. Der Name kommt von anderen: Er wird nur als Text gezeigt, ohne unsichtbare Zeichen, die Zeilen umdrehen oder leer aussehen
function deckIn(hash) {
  const [, name, ids = "", signs = ""] = /^#deck\/([^/]*)\/([\w.-]+)\/([0-9A-Za-z]+)$/.exec(hash) || [], designs = ids.split(".").map((id) => DESIGNS.find((d) => d.id === store.designNow(id)));
  const cards = DECK.map((c, i) => [c.id, designs[SIGNS.indexOf(signs[i])]?.id]);
  if (signs.length !== DECK.length || cards.some(([, id]) => !id)) return null;
  let plain = "";
  try { plain = decodeURIComponent(name); } catch { /* halb abgeschnitten */ }
  return { name: [...plain.replace(/\p{C}/gu, "").trim()].slice(0, NAME).join("").trim() || newDeck().name, cards: Object.fromEntries(cards) };
}
const designsOf = ({ cards }) => DESIGNS.filter((d) => Object.values(cards).includes(d.id));
const named = (designs) => new Intl.ListFormat(currentLanguage().id).format(designs.map((d) => d.name));

// Alle Karten klein, je Zeile drei Monate
function spread({ cards }) {
  const box = el("div", "deck-spread", ...DECK.map((c) => el("div", "", renderFace(c, DESIGNS.find((d) => d.id === cards[c.id])))));
  box.setAttribute("aria-hidden", "true");
  return box;
}

/* ---------- Teilen ---------- */
export function shareDeck(deck) {
  const cards = spread(deck), ways = linkWays(linkTo(deck), t("deck.shareText", deck.name)), save = el("button", "btn", t("deck.savePicture")), link = el("p", "invite-link one-line", linkTo(deck));
  save.type = "button";
  // Fertig gemalt, bevor jemand tippt: iOS teilt nur, was gleich da ist
  const picture = new Promise((go) => requestAnimationFrame(() => go(paint(deck, cards))));
  picture.catch(() => {});
  save.addEventListener("click", async () => {
    save.disabled = true;
    try { await saveFile(new File([await picture], `${deck.name.replace(/[\\/:*?"<>|]/g, "-")}.jpg`, { type: "image/jpeg" })); } catch (e) { if (e.name !== "AbortError") ways.say("deck.pictureFailed"); }
    save.disabled = false;
  });
  ways.box.append(save);
  return choose({ title: t("deck.share"), body: [cards, el("p", "", t("deck.shareNote")), link, ways.box, ways.said], buttons: [{ label: t("close"), value: null }] });
}

// Das Bild: der Name, die Karten und darunter, von wem ihre Bilder sind, denn das verlangen deren Lizenzen
const PICTURE = { width: 1600, edge: 70, gap: 16, band: 22, paper: "#1f2748", red: "#c5301f", ink: "#fbf1dd" };
async function paint(deck, spreadOut) {
  const { width, edge, gap, band, paper, red, ink } = PICTURE, columns = 8, rows = DECK.length / columns;
  const w = Math.floor((width - 2 * edge - (columns - 1) * gap) / columns), h = Math.round(w * RATIO), left = Math.round((width - columns * w - (columns - 1) * gap) / 2);
  const canvas = document.createElement("canvas"), g = canvas.getContext("2d"), family = getComputedStyle(document.body).fontFamily;
  const type = (weight, size) => { g.font = `${weight} ${size}px ${family}`; g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "alphabetic"; };
  await document.fonts.ready;
  type(400, 24);
  const credits = inLines(g, t("deck.credits", [...new Set(designsOf(deck).map((d) => d.by).filter(Boolean))].join(" · ")), width - 2 * edge), own = !designsOf(deck).some((d) => d.by);
  const top = band + 150, end = top + rows * h + (rows - 1) * gap;
  canvas.width = width;
  canvas.height = end + 100 + (own ? 0 : credits.length * 34) + band;
  g.fillStyle = paper; g.fillRect(0, 0, width, canvas.height);
  g.fillStyle = red; g.fillRect(0, 0, width, band); g.fillRect(0, canvas.height - band, width, band);
  type(700, 72);
  g.fillText(deck.name, width / 2, band + 100, width - 2 * edge);
  const easel = el("div", "deck-easel"); // Schriftzeichen malt write() ab, dafür müssen sie groß dastehen
  easel.style.setProperty("--w", `${2 * w}px`);
  spreadOut.after(easel);
  // Eines nach dem anderen: 48 Bilder zugleich entpackt sprengten am Handy den Speicher
  for (const [i, card] of DECK.entries()) {
    const design = DESIGNS.find((d) => d.id === deck.cards[card.id]), face = renderFace(card, design), img = face.querySelector("img"), x = left + i % columns * (w + gap), y = top + Math.floor(i / columns) * (h + gap);
    if (!img) easel.replaceChildren(face);
    const picture = img ? await load(img.src, 2 * w) : await write(face, 2 * w);
    g.save();
    g.beginPath(); g.roundRect(x, y, w, h, w * .05); g.clip();
    g.fillStyle = "#f7f3ea"; g.fillRect(x, y, w, h); // „Gold“ hat durchsichtiges Papier
    g.imageSmoothingQuality = "high";
    g.drawImage(picture, x, y, w, h);
    g.restore();
  }
  easel.remove();
  type(600, 34);
  g.fillText("hanafuda.at", width / 2, end + 64);
  type(400, 24);
  if (!own) credits.forEach((line, i) => g.fillText(line, width / 2, end + 108 + i * 34));
  return new Promise((done, fail) => canvas.toBlob((blob) => (blob ? done(blob) : fail(new Error("kein Bild"))), "image/jpeg", .92));
}
function inLines(g, text, width) {
  return text.split(" ").reduce((lines, word) => {
    const longer = `${lines.at(-1)} ${word}`.trim();
    return g.measureText(longer).width <= width ? [...lines.slice(0, -1), longer] : [...lines, word];
  }, [""]);
}

/* ---------- Bekommen ---------- */
// Zeigt das Deck aus dem Link. Liefert es, sobald man es übernommen hat, sonst null
export async function openDeck(hash) {
  const deck = deckIn(hash);
  if (!deck) { await tellError("deck.broken"); return null; }
  const mine = store.get("decks").find((d) => DECK.every((c) => d.cards[c.id] === deck.cards[c.id])), missing = designsOf(deck).filter((d) => !isOpen(d));
  const words = mine ? t("deck.known", mine.name) : missing.length ? t("deck.missing", named(missing), missing.length) : t("deck.ready");
  const yes = await choose({ title: t("deck.forYou"), body: [el("p", "", el("strong", "", deck.name)), spread(deck), el("p", "", words)], buttons: [{ label: t(mine ? "deck.open" : "deck.take"), value: true, className: "primary" }, { label: t("deck.no"), value: false }] });
  if (!yes || mine) return yes ? mine : null;
  const taken = { ...newDeck(), ...deck };
  saveDeck(taken);
  return taken;
}
