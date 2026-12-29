// Fenster rund um Partien gegen Menschen: einen Gegner suchen, eine Partie verlassen oder in sie zurückkehren, die Bilanz.
import { allowed, askPermission, callBack, mayAsk } from "./attention.js";
import { currentAvatar } from "./designs.js";
import { el } from "./dialogs.js";
import { avoid, claim, look, seek, stopSeeking } from "./duel.js";
import { GAMES } from "./games.js";
import { t } from "./i18n.js";
import { HUMAN } from "./opponents.js";
import { portrait } from "./portrait.js";
import { closeSheet, openSheet } from "./sheet.js";
import { play } from "./sound.js";

const PATIENCE = 30; // Sekunden, nach denen es einen Bot zur Wahl gibt
const MEET = 2600; // Millisekunden, die der Gegner vor der Partie zu sehen ist

const $ = (id) => document.getElementById(id);
export const faceOf = ({ avatar, bot }) => portrait(bot || `avatar:${avatar}`);
export const listed = (names) => names.reduce((a, b) => t("duel.and", a, b));
export const namesOf = (foes) => listed(foes.map(({ name, bot }) => name || t(`level.${bot}`)));
const met = (v) => !!v && v.won + v.lost + v.tied > 0;
// Die Bilanz gegen jeden Menschen, mit dem es schon eine gibt
export const versusLines = (foes, versus) => foes.flatMap((foe, i) => (met(versus[i]) ? [el("p", "versus", faceOf(foe), el("span", "", t("duel.versus", foe.name, versus[i].won, versus[i].lost, versus[i].tied)))] : []));

// Nach der Partie: wen man nicht mehr treffen will. Der andere erfährt nichts davon; rückgängig geht es auch in der Statistik.
// onChange(name, on): so ist es jetzt
export const avoidLines = (foes, onChange) => foes.filter(({ bot }) => !bot).map(({ name }) => {
  const line = el("p", "quiet-line"), show = (...content) => line.replaceChildren(...content);
  const button = (label, on) => {
    const b = el("button", "text-btn", label);
    b.type = "button";
    b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        await avoid(name, on);
        onChange?.(name, on);
        show(...(on ? [t("avoid.done", name), " ", button(t("avoid.undo"), false)] : [button(t("avoid.ask", name), true)]));
      } catch (e) { show(t(`account.${e.message}`), " ", button(label, on)); }
      line.querySelector("button").focus({ preventScroll: true });
    });
    return b;
  };
  show(button(t("avoid.ask", name), true));
  return line;
});

// buttons: [{ label, value, className }]; Escape und „Zurück“ zählen wie der letzte
let answer = null, leaving = false; // leaving: Gerade steht die Frage, ob man aufgeben will
export function card({ title, body, buttons, sound = "auf", weighty = false }) {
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
  if (!dialog.open || sound) openSheet(dialog, { sound, weighty });
  $("duelActions").firstChild?.focus({ preventScroll: true });
  dialog.scrollTop = 0; // beim Öffnen rückt der Browser den ersten Knopf ins Bild
  return new Promise((done) => { answer = done; });
}
// Unter der Uhr: Man darf inzwischen woanders hin
export function callMe() {
  const line = el("p", "quiet-line"), told = () => { line.textContent = t(allowed() ? "notify.on" : "notify.off"); };
  if (allowed()) told();
  else if (mayAsk()) {
    const b = el("button", "text-btn", t("notify.ask"));
    b.type = "button";
    b.addEventListener("click", async () => { b.disabled = true; await askPermission(); told(); });
    line.append(b);
  } else line.hidden = true;
  return line;
}
export const close = () => { answer = null; return closeSheet($("duelDialog")); };
export async function choose(options) { const value = await card(options); await close(); return value; }

// Liefert das Duell, "bot", wenn man nicht länger warten will, oder null
export async function findFoe(game) {
  const clock = el("strong", "seek-clock", "0:00"), text = el("p", "", t("duel.seeking")), others = el("p", "seek-others"), notify = callMe(), since = Date.now();
  const stop = { label: t("cancel"), value: null }, bot = { label: t("duel.bot"), value: "bot", className: "primary" };
  let offered = false, there = 1;
  const picture = el("div", "seek-faces", faceOf({ avatar: currentAvatar().id }), el("span", "seek-dots", el("i", ""), el("i", ""), el("i", "")), portrait(HUMAN), ...(game === "hachihachi" ? [portrait(HUMAN)] : []));
  const say = () => { text.textContent = t(there > 1 ? "duel.third" : offered ? "duel.patience" : "duel.seeking"); };
  const show = (buttons, sound) => card({ title: t("duel.seekTitle"), body: [picture, text, clock, others, notify], buttons, sound });
  // Wie viele sonst noch suchen, für dieses Spiel oder ein anderes: count je Spiel
  const tellOthers = (count = {}) => { others.textContent = t("duel.others", GAMES.filter(({ id }) => count[id]).map(({ id, name }) => [name, count[id]])); };
  let told;
  const said = new Promise((done) => { told = done; });
  show([stop]).then(told);
  const timer = setInterval(() => {
    const seconds = Math.floor((Date.now() - since) / 1000);
    clock.textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
    if (offered || seconds < PATIENCE) return;
    offered = true;
    say();
    show([bot, stop], null).then(told);
  }, 250);
  let found;
  try {
    const search = seek(game, currentAvatar().id, (n, count) => { there = n; say(); if (count) tellOthers(count); });
    found = await Promise.race([search, said.then((value) => ({ value }))]);
    if (found && "value" in found && await stopSeeking()) found = await search;
  } catch (e) {
    clearInterval(timer);
    await choose({ title: t("duel.seekFailed"), body: [el("p", "", t(e.message === "update" ? "duel.update" : `account.${e.message}`))], buttons: [{ label: t("close"), value: null, className: "primary" }], sound: null });
    return null;
  }
  clearInterval(timer);
  if (!found || "value" in found) { await close(); return found?.value ?? null; }
  // Da ist jemand. Läuft die Partie schon länger, etwa von einem anderen Gerät aus, geht es gleich weiter
  if (found.fresh) await introduce(found);
  await close();
  return found;
}
// Stellt vor der Partie kurz die Gegner vor
export async function introduce(duel) {
  navigator.vibrate?.(30);
  play("erfolg");
  const all = duel.nothing().foes, before = versusLines(all, duel.versus), people = all.filter(({ bot }) => !bot).length;
  callBack(t("duel.found", namesOf(all)), { notify: true });
  card({ title: namesOf(all), body: [el("div", "seek-found", ...all.map(faceOf)), ...(before.length ? before : [el("p", "", duel.friends ? t("friends.begins") : t("duel.firstTime", people))])], buttons: [], sound: null });
  await new Promise((done) => setTimeout(done, MEET));
}

// true: aufgeben. Geht die Partie inzwischen zu Ende, erledigt sich die Frage
export function askLeave(duel) {
  const others = duel.names((who) => !duel.quit[who]);
  duel.result.then(() => { if (leaving) answer?.(false); });
  leaving = true;
  return choose({ weighty: true, title: t("duel.leaveTitle"), body: [el("p", "", others.length === 1 ? t("duel.leaveText", others[0], duel.friends) : t("duel.leaveTextMore", duel.friends))],
  buttons: [{ label: t("duel.resign"), value: true, className: "red" }, { label: t("duel.stay"), value: false, className: "primary" }] }).finally(() => { leaving = false; });
}
export const tellError = (key) => choose({ title: t("duel.failed"), body: [el("p", "", t(key))], buttons: [{ label: t("close"), value: null, className: "primary" }] });

// Auf der Startseite: Läuft noch eine Partie, oder ging eine zu Ende, während man weg war? count(ergebnis) zählt sie und liefert die Münzen.
// Liefert true, wenn der Mensch in die laufende zurück will, oder den Code seiner Einladung, wenn dort jemand auf ihn wartet. waits: Dort sitzt jemand und wartet, also auch fragen, wenn etwas anderes offen ist oder man schon spielt
export async function checkDuels(count, resign, waits = false) {
  const busy = () => (waits ? $("duelDialog").open : !!document.querySelector("dialog[open]") || !!location.hash);
  let found;
  try { found = await look(); } catch { return false; } // ohne Verbindung beim nächsten Mal
  const news = [];
  for (const result of found.results) {
    try { if (await claim(result.id)) news.push([result, count(result)]); } catch { break; }
  }
  if (busy()) return false;
  if (news.length) await choose({ title: t("duel.meanwhile"), body: news.flatMap(([result, coins]) => [
    el("p", "versus", faceOf(result.foes[0]), el("span", "", t(`duel.late.${result.outcome}`, namesOf(result.foes)), ...(coins ? [" ", t("duel.lateCoins", coins)] : [])))]),
    buttons: [{ label: t("close"), value: null, className: "primary" }] });
  const { match, room } = found;
  if (busy()) return false;
  if (!match && room) return choose({ title: t("friends.waitingTitle"), body: [...room.people.map((x) => el("p", "versus", faceOf(x), el("span", "", x.name))), el("p", "", t("friends.waitingText", room.people.map((x) => x.name)))],
    buttons: [{ label: t("friends.toTable"), value: room.code, className: "primary" }, { label: t("duel.later"), value: false }] });
  if (!match) return false;
  const back = await choose({ title: t(waits ? "duel.waits" : "duel.running"), body: [el("p", "versus", faceOf(match.foes[0]), el("span", "", waits ? t("duel.waitsText", namesOf(match.foes)) : t("duel.runningText", namesOf(match.foes), match.round, match.rounds, match.scores)))],
    buttons: [{ label: t(waits ? "duel.join" : "duel.back"), value: true, className: "primary" }, { label: t("duel.resign"), value: "resign", className: "red" }, { label: t("duel.later"), value: false }] });
  if (back === "resign") { try { await resign(match.id); } catch { await tellError("account.offline"); } return false; }
  return back;
}

export function setupDuelDialog() {
  $("duelDialog").addEventListener("cancel", (e) => { e.preventDefault(); $("duelActions").lastChild?.click(); });
}
