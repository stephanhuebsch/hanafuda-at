// Der Anfang: zeigt so schnell wie möglich die Startseite, mit den Karten in der Hand, und holt dann alles Übrige (app.js: Spieltisch, Gegnerwahl, Sammlung, Shop,
// Einstellungen …). Das ist mehr als die Hälfte des Programms, und beim ersten Besuch mit langsamer Verbindung soll niemand darauf warten, etwas zu sehen.
// Was man inzwischen antippt, wird nachgeholt, sobald es geht. Darum gilt: Hier steht nur, was die Startseite selbst braucht, und keine Datei, die von hier aus geladen
// wird, darf app.js, game-table.js, viewer.js oder settings.js importieren; tests/projekt.test.mjs prüft das.
import { DECK } from "./cards.js";
import { setupClouds } from "./clouds.js";
import { applyIcon, applyTheme, applyWorn } from "./designs.js";
import { setupGarden } from "./garden.js";
import { startHomeHand } from "./home-hand.js";
import { applyLanguage } from "./i18n.js";
import { loadSounds, setupSound } from "./sound.js";
import { setupTrays, showTrays } from "./trays.js";

const $ = (id) => document.getElementById(id);
let app = null; // alles Übrige
let first = null; // die Hand, bis app.js sie übernimmt

export function showHome() {
  const hand = startHomeHand($("homeHand"), DECK.filter((c) => c.type === "hikari"), async (...args) => (await app).inspect(...args));
  showTrays(() => [document.querySelector(".logo"), document.querySelector(".menu")].map((e) => e.getBoundingClientRect()).concat(hand.boxes()));
  return hand;
}
// Was hier schon gezeigt wurde, beim ersten Mal, sonst null
export function takeHome() {
  const hand = first;
  first = null;
  return hand;
}

setupSound();
await applyLanguage();
applyTheme();
applyWorn();
applyIcon();
setupTrays();
setupGarden();
setupClouds();
if (!location.hash || /^#(freund|deck)\//.test(location.hash)) first = showHome(); // auch hinter einer Einladung und einem geteilten Deck liegt die Startseite

let tapped = null;
const remember = (e) => {
  const button = e.target.closest("button");
  if (!button) return;
  e.stopImmediatePropagation();
  tapped = button;
};
document.addEventListener("click", remember, true);
app = import("./app.js");
app.then(() => {
  document.removeEventListener("click", remember, true);
  tapped?.click();
}).finally(loadSounds);
