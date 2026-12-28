// Fenster rund um Partien gegen Menschen: einen Gegner suchen, eine Partie verlassen oder in sie zurückkehren, die Bilanz.
import { currentAvatar } from "./designs.js";
import { el } from "./dialogs.js";
import { claim, look, seek, stopSeeking } from "./duel.js";
import { t } from "./i18n.js";
import { portrait } from "./portrait.js";
import { closeSheet, openSheet } from "./sheet.js";
import { play } from "./sound.js";

const PATIENCE = 30; // Sekunden, nach denen es einen Bot zur Wahl gibt
const MEET = 2600; // Millisekunden, die der Gegner vor der Partie zu sehen ist

const $ = (id) => document.getElementById(id);
const faceOf = ({ avatar }) => portrait(`avatar:${avatar}`);
export const versusLine = ({ name, avatar }, { won, lost, tied }) => el("p", "versus", faceOf({ avatar }), el("span", "", t("duel.versus", name, won, lost, tied)));

// buttons: [{ label, value, className }]; Escape und „Zurück“ zählen wie der letzte
let answer = null;
function card({ title, body, buttons, sound = "auf" }) {
  const dialog = $("duelDialog");
  $("duelTitle").textContent = title;
  $("duelBody").replaceChildren(...body);
  $("duelActions").replaceChildren(...buttons.map(({ label, value, className = "" }) => {
    const b = el("button", `btn ${className}`, label);
    b.type = "button";
    b.addEventListener("click", () => answer?.(value));
    return b;
  }));
  $("duelActions").hidden = !buttons.length;
  if (!dialog.open || sound) openSheet(dialog, { sound });
  $("duelActions").firstChild?.focus({ preventScroll: true });
  return new Promise((done) => { answer = done; });
}
const close = () => { answer = null; return closeSheet($("duelDialog")); };
async function choose(options) { const value = await card(options); await close(); return value; }

// Liefert das Duell, "bot", wenn man nicht länger warten will, oder null
export async function findFoe() {
  const clock = el("strong", "seek-clock", "0:00"), text = el("p", "", t("duel.seeking")), since = Date.now();
  const stop = { label: t("cancel"), value: null }, bot = { label: t("duel.bot"), value: "bot", className: "primary" };
  let offered = false;
  const picture = el("div", "seek-faces", faceOf({ avatar: currentAvatar().id }), el("span", "seek-dots", el("i", ""), el("i", ""), el("i", "")), portrait("mensch"));
  const show = (buttons, sound) => card({ title: t("duel.seekTitle"), body: [picture, text, clock], buttons, sound });
  let told;
  const said = new Promise((done) => { told = done; });
  show([stop]).then(told);
  const timer = setInterval(() => {
    const seconds = Math.floor((Date.now() - since) / 1000);
    clock.textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
    if (offered || seconds < PATIENCE) return;
    offered = true;
    text.textContent = t("duel.patience");
    show([bot, stop], null).then(told);
  }, 250);
  let found;
  try { found = await Promise.race([seek(currentAvatar().id), said.then((value) => ({ value }))]); } catch (e) {
    clearInterval(timer);
    await choose({ title: t("duel.seekFailed"), body: [el("p", "", t(e.message === "update" ? "duel.update" : `account.${e.message}`))], buttons: [{ label: t("close"), value: null, className: "primary" }], sound: null });
    return null;
  }
  clearInterval(timer);
  if (!found || "value" in found) { stopSeeking(); await close(); return found?.value ?? null; }
  // Da ist jemand. Läuft die Partie schon länger, etwa von einem anderen Gerät aus, geht es gleich weiter
  if (found.fresh) {
    navigator.vibrate?.(30);
    play("erfolg");
    const { foe, versus } = found, met = versus.won + versus.lost + versus.tied;
    card({ title: foe.name, body: [el("div", "seek-found", faceOf(foe)), el("p", "", met ? t("duel.versus", foe.name, versus.won, versus.lost, versus.tied) : t("duel.firstTime"))], buttons: [], sound: null });
    await new Promise((done) => setTimeout(done, MEET));
  }
  await close();
  return found;
}

// true: aufgeben
export const askLeave = (foe) => choose({ title: t("duel.leaveTitle"), body: [el("p", "", t("duel.leaveText", foe.name))],
  buttons: [{ label: t("duel.resign"), value: true, className: "red" }, { label: t("duel.stay"), value: false, className: "primary" }] });
export const tellError = (key) => choose({ title: t("duel.failed"), body: [el("p", "", t(key))], buttons: [{ label: t("close"), value: null, className: "primary" }] });

// Auf der Startseite: Läuft noch eine Partie, oder ging eine zu Ende, während man weg war? count(ergebnis) zählt sie und liefert die Münzen.
// Liefert true, wenn der Mensch in die laufende zurück will
export async function checkDuels(count, resign) {
  let found;
  try { found = await look(); } catch { return false; } // ohne Verbindung beim nächsten Mal
  const news = [];
  for (const result of found.results) {
    try { if (await claim(result.id)) news.push([result, count(result)]); } catch { break; }
  }
  if (document.querySelector("dialog[open]") || location.hash) return false;
  if (news.length) await choose({ title: t("duel.meanwhile"), body: news.flatMap(([result, coins]) => [
    el("p", "versus", faceOf(result.foe), el("span", "", t(`duel.late.${result.outcome}`, result.foe.name), ...(coins ? [" ", t("duel.lateCoins", coins)] : [])))]),
    buttons: [{ label: t("close"), value: null, className: "primary" }] });
  const { match } = found;
  if (!match || document.querySelector("dialog[open]") || location.hash) return false;
  const back = await choose({ title: t("duel.running"), body: [el("p", "versus", faceOf(match.foe), el("span", "", t("duel.runningText", match.foe.name, match.round, match.rounds, ...match.scores)))],
    buttons: [{ label: t("duel.back"), value: true, className: "primary" }, { label: t("duel.resign"), value: "resign", className: "red" }, { label: t("duel.later"), value: false }] });
  if (back === "resign") { try { await resign(match.id); } catch { await tellError("account.offline"); } return false; }
  return back;
}

export function setupDuelDialog() {
  $("duelDialog").addEventListener("cancel", (e) => { e.preventDefault(); $("duelActions").lastChild?.click(); });
}
