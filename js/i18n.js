// Sprachen. Neue Sprache: js/lang/en.js übersetzen, hier und in index.html (Import Map und das Skript danach) und sw.js eintragen.
// Geladen wird nur die gewählte. applyLanguage() muss darum fertig sein, bevor irgendwo t() steht; beim Start wartet js/start.js darauf.
// Schrift und Umbruch für Japanisch: style.css, :lang(ja).
// Namen von Kartendesigns, Hintergründen und Icons dürfen höchstens 120 px breit sein, sonst passen sie nicht in ihre Zeile.
// Die deutschen Texte der Seite stehen in index.html; Elemente mit data-t="schlüssel" bekommen in anderen
// Sprachen den Text aus page. Alles, was die Skripte schreiben, holen sie mit t("schlüssel").
import * as store from "./store.js";

export const LANGUAGES = [
  { id: "de", name: "Deutsch", load: () => import("./lang/de.js") },
  { id: "en", name: "English", load: () => import("./lang/en.js") },
  { id: "ja", name: "日本語", load: () => import("./lang/ja.js") },
];

// Ohne eigene Wahl gilt die Sprache des Geräts: Deutsch für Deutschland, Österreich und die Schweiz (Firefox
// meldet nur „de“), Japanisch für Geräte auf Japanisch, für alle anderen Englisch. Dieselbe Regel steht im Skript in index.html
const detect = () => {
  const device = navigator.languages?.[0] || navigator.language || "";
  const id = /^de(-(de|at|ch))?$/i.test(device) ? "de" : /^ja\b/i.test(device) ? "ja" : "en";
  return LANGUAGES.find((l) => l.id === id);
};
const wanted = () => LANGUAGES.find((l) => l.id === store.get("language")) || detect();
let current = LANGUAGES[0], texts = {}; // was gerade gilt
export const currentLanguage = () => current;

// Manche Texte sind Funktionen, etwa für Einzahl und Mehrzahl: t("wins", 3)
export function t(key, ...values) {
  const text = texts[key] ?? key;
  return typeof text === "function" ? text(...values) : text;
}

// Gibt item Felder wie name, die immer in der aktuellen Sprache antworten: localize({ id: "x" }, "design") liest „design.x.name“
export function localize(item, group, fields = ["name"]) {
  for (const f of fields) Object.defineProperty(item, f, { enumerable: true, get: () => t(`${group}.${item.id}.${f}`) });
  return item;
}

// data-t: Inhalt · data-t-label: aria-label und, falls vorhanden, title · data-t-title: Titel einer Dialogseite · data-t-content: Inhalt eines meta
const originals = new Map();
// Lädt die gewählte Sprache, wenn sie noch nicht da ist, und stellt die Seite um. Kommt sie nicht, wirft es, und alles bleibt, wie es war
export async function applyLanguage() {
  const next = wanted(), loaded = (await next.load()).default;
  if (next !== wanted()) return applyLanguage(); // inzwischen schon wieder eine andere
  [current, texts] = [next, loaded];
  document.documentElement.lang = current.id;
  const put = (node, slot, key, read, write) => {
    const seen = originals.get(node) || originals.set(node, {}).get(node);
    seen[slot] ??= read();
    write(texts.page?.[key] ?? seen[slot]);
  };
  for (const n of document.querySelectorAll("[data-t]")) put(n, "html", n.dataset.t, () => n.innerHTML, (v) => { n.innerHTML = v; });
  for (const n of document.querySelectorAll("[data-t-label]")) {
    put(n, "label", n.dataset.tLabel, () => n.getAttribute("aria-label"), (v) => {
      n.setAttribute("aria-label", v);
      if (n.title) n.title = v;
    });
  }
  for (const n of document.querySelectorAll("[data-t-content]")) put(n, "content", n.dataset.tContent, () => n.content, (v) => { n.content = v; });
  for (const n of document.querySelectorAll("[data-t-title]")) put(n, "title", n.dataset.tTitle, () => n.dataset.title, (v) => { n.dataset.title = v; });
}
