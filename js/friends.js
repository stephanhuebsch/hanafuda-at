// Mit Freunden spielen: jemanden per Link einladen, mit den eigenen Regeln, oder eine solche Einladung annehmen. Wer einlädt, braucht ein Konto, die anderen nicht. Die Gegenstelle ist
// server/konten/einladungen.mjs, die Verbindung hält js/duel.js.
//
// Eine Einladung hat ihre eigene Adresse, #freund/<code>, und zwar dieselbe für alle: Wer sie öffnet, wird gefragt, ob er mitspielen will, und wer schon dabei ist, auch der
// Einladende, sitzt gleich wieder da und wartet. Lädt iOS die App neu, während man den Link verschickt, geht darum nichts verloren. js/app.js öffnet hier openRoom() und danach die Partie.
import { isSignedIn } from "./account.js";
import { currentAvatar, icon } from "./designs.js";
import { el } from "./dialogs.js";
import { accept, enterRoom, guestName, invite, letGo, peek, startRoom, withdraw } from "./duel.js";
import { callMe, card, choose, close, faceOf, introduce, listed, tellError } from "./duel-dialogs.js";
import { GAMES } from "./games.js";
import { t } from "./i18n.js";
import { HUMAN } from "./opponents.js";
import { portrait } from "./portrait.js";

const LENGTH = 6; // Zeichen im Code
const SCREEN = "#freund/";
const linkTo = (code) => `${location.origin}${location.pathname}${SCREEN}${code}`;
const gameOf = (id) => GAMES.find((g) => g.id === id);

const button = (label, onClick, className = "text-btn", ...before) => {
  const b = el("button", className, ...before, el("span", "", label));
  b.type = "button";
  b.addEventListener("click", onClick);
  return b;
};
const line = (...content) => el("p", "", ...content);

// Nach welchen Regeln gespielt wird: der Name der Voreinstellung, bei eigenen auch, was anders ist als bei der ersten (Nintendo)
function ruleBox(game, rules, rounds) {
  const { rules: known } = gameOf(game), base = known.presets[0].rules, preset = known.presetOf(rules), other = (x) => rules[x.id] !== base[x.id];
  const changes = preset.id !== "eigene" ? [] : [...known.switches.filter(other).map((s) => t(rules[s.id] ? "friends.with" : "friends.without", s.name)),
    ...known.choices.filter(other).map((c) => t("friends.choice", c.name, t(c.options.find(([value]) => value === rules[c.id])[1])))];
  return el("div", "house", el("strong", "", t("friends.rules", preset.name, rounds)), ...(changes.length ? [el("ul", "", ...changes.map((text) => el("li", "", text)))] : []));
}

/* ---------- Einladen ---------- */
// Liefert den Code der Einladung, "signIn" oder null. showRules(game) öffnet die Einstellungen des Spiels
export async function inviteFriend(game, showRules) {
  const enter = { label: t("friends.enter"), value: "enter" }, cancel = { label: t("cancel"), value: null };
  if (!isSignedIn()) {
    const way = await choose({ title: t("friends.title"), body: [line(t("friends.signIn"))], buttons: [{ label: t("account.login"), value: "signIn", className: "primary" }, enter, cancel] });
    return way === "enter" ? enterCode() : way;
  }
  const { rules } = gameOf(game), box = el("div", ""), draw = () => box.replaceChildren(ruleBox(game, rules.rules(), rules.rounds()));
  draw();
  addEventListener("rules", draw); // unter „Regeln ändern“ umgestellt
  const way = await choose({ title: t("friends.title"), body: [line(t(game === "hachihachi" ? "friends.text.hachihachi" : "friends.text")), box, button(t("friends.change"), () => showRules(game))],
    buttons: [{ label: t("friends.create"), value: "create", className: "primary" }, enter, cancel] });
  removeEventListener("rules", draw);
  if (way === "enter") return enterCode();
  if (!way) return null;
  try { return await invite(game, rules.rules(), rules.rounds(), currentAvatar().id); } catch (e) { await tellError(`account.${e.message}`); return null; }
}

// Für alle, bei denen ein Link nicht in der App aufgeht: Am iPhone öffnet er immer Safari, und die installierte App weiß davon nichts
async function enterCode() {
  const input = Object.assign(el("input", "code"), { type: "text", autocomplete: "off", autocapitalize: "characters", spellcheck: false, maxLength: 200 }), problem = el("p", "problem");
  problem.setAttribute("role", "alert");
  for (;;) {
    const go = await ask([line(t("friends.codeText")), el("label", "field", el("span", "", t("friends.code")), input), problem], input, t("friends.enter"), t("friends.next"), t("cancel"));
    if (!go) { await close(); return null; }
    const code = codeIn(input.value);
    if (code) { await close(); return code; }
    problem.textContent = t("friends.codeBad");
  }
}
// Der Code allein oder der ganze Link
function codeIn(text) {
  const plain = (/#freund\/(\w+)/.exec(text)?.[1] || text).replace(/[\s-]/g, "").toUpperCase();
  return new RegExp(`^[A-Z0-9]{${LENGTH}}$`).test(plain) ? plain : null;
}
// Ein Fenster mit einem Feld; Enter darin gilt wie der erste Knopf
function ask(body, input, title, yes, no) {
  const { open } = document.getElementById("duelDialog");
  const answer = card({ title, body, buttons: [{ label: yes, value: true, className: "primary" }, { label: no, value: false }], sound: open ? null : "auf" });
  if (input) {
    input.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); document.querySelector("#duelActions button").click(); } };
    if (matchMedia("(hover: hover)").matches || input.value === "") input.focus({ preventScroll: true });
  }
  return answer;
}

/* ---------- Die Einladung ---------- */
// Annehmen und warten, bis alle da sind. Liefert das Duell oder null
export async function openRoom(code) {
  let room;
  try { room = await peek(code); } catch (e) { return refused(e); }
  if (!room.mine && !await join(room)) return null;
  return wait(room);
}
async function refused(e) {
  await choose({ title: t(e.message === "roomGone" ? "friends.goneTitle" : "duel.failed"), body: [line(t(e.message === "update" ? "duel.update" : `account.${e.message}`))], buttons: [{ label: t("close"), value: null, className: "primary" }] });
  return null;
}

async function join(room) {
  if (room.full) return refused(new Error("roomFull"));
  const { name } = gameOf(room.game), guest = !isSignedIn(), problem = el("p", "problem");
  problem.setAttribute("role", "alert");
  const input = guest && Object.assign(el("input", ""), { type: "text", autocomplete: "nickname", maxLength: 20, value: guestName(), placeholder: t("friends.guest") });
  const body = [el("div", "seek-found small", faceOf(room.host)), line(t("friends.invites", room.host.name, name)), ...(room.others.length ? [line(t("friends.others", listed(room.others)))] : []), ruleBox(room.game, room.rules, room.rounds),
    button(t("friends.learn", name), () => document.querySelector(`[data-rules="${room.game}"]`).click()),
    ...(guest ? [el("label", "field", el("span", "", t("friends.name")), input), el("p", "hint", t("friends.guestNote"))] : []), problem];
  for (;;) {
    if (!await ask(body, input, t("friends.invitation"), t("friends.join"), t("friends.decline"))) { await close(); return false; }
    try { await accept(room.code, currentAvatar().id, input ? input.value.trim() || t("friends.guest") : ""); return true; } catch (e) {
      if (["roomGone", "roomFull", "update"].includes(e.message)) return refused(e);
      problem.textContent = t(`account.${e.message}`);
    }
  }
}

// Knöpfe, um einen Link zu verschicken; words steht in der Nachricht davor. said: wo steht, was daraus wurde, say(schlüssel) schreibt dort hinein
export function linkWays(link, words) {
  const said = el("p", "quiet-line"), say = (key) => { said.textContent = t(key); }, copy = button(t("friends.copy"), async () => {
    let done = true;
    try { await navigator.clipboard.writeText(link); } catch { done = false; }
    say(done ? "friends.copied" : "friends.copyFailed");
  }, "btn");
  said.setAttribute("role", "status");
  const share = navigator.share && matchMedia("(pointer: coarse)").matches && button(t("friends.share"), () => navigator.share({ text: words, url: link }).catch(() => {}), "btn primary", icon("own/import"));
  if (!share) copy.classList.add("primary");
  return { box: el("div", "invite-ways", ...(share ? [share] : []), copy), said, say };
}
// Der Link zur Einladung, mit dem Code zum Abtippen
function linkBox(code, game) {
  const link = linkTo(code), ways = linkWays(link, t("friends.shareText", game));
  return el("div", "invite", el("p", "invite-link", link), ways.box, el("p", "quiet-line", t("friends.codeIs"), " ", el("strong", "", code)), ways.said);
}

async function wait(room) {
  const { name: game } = gameOf(room.game), { code } = room, faces = el("div", "seek-faces"), text = line(""), notify = callMe();
  let link = null, first = true, told, count = 0, latest = null;
  const said = new Promise((done) => { told = done; });
  function show(now) {
    latest = now;
    const others = now.people.filter((x) => !x.me), here = others.filter((x) => x.there), away = others.filter((x) => !x.there), free = now.seats - now.people.length, host = now.people[0];
    faces.replaceChildren(faceOf({ avatar: currentAvatar().id }), el("span", "seek-dots", el("i", ""), el("i", ""), el("i", "")),
      ...others.map((x) => { const face = faceOf(x); face.classList.add(x.there ? "known" : "away"); return face; }), ...Array.from({ length: free }, () => { const face = portrait(HUMAN); face.classList.add("away"); return face; }));
    text.textContent = away.length ? t("friends.away", away.map((x) => x.name)) : !here.length ? t(now.seats > 2 ? "friends.sendMore" : "friends.send") : now.host ? t("friends.third", here[0].name) : t("friends.thirdGuest", host.name);
    const startNow = now.host && now.seats > 2 && here.length > 0;
    link ||= now.host ? linkBox(code, game) : null;
    link?.querySelector(".btn").classList.toggle("primary", !startNow); // nur einer ist der wichtigste
    // Neu aufbauen nur, wenn sich die Knöpfe ändern, sonst verlöre der gedrückte den Fokus
    if (first || startNow !== show.startNow) card({ title: t(now.host ? "friends.title" : "friends.waitTitle"), body: [faces, text, ...(link ? [link] : []), ruleBox(now.game, now.rules, now.rounds), notify],
      buttons: [...(startNow ? [{ label: t("friends.startNow"), value: "start", className: "primary" }] : []), { label: t(now.host ? "friends.withdraw" : "friends.stand"), value: null }], sound: first ? "auf" : null }).then(told);
    if (!first && here.length > count) navigator.vibrate?.(30);
    [first, show.startNow, count] = [false, startNow, here.length];
  }
  let found, way = said;
  try {
    const seated = enterRoom(code, show);
    for (;;) {
      found = await Promise.race([seated, way.then((value) => ({ value }))]);
      if (!found || found.value !== "start") break;
      way = new Promise((done) => { told = done; });
      await startRoom(code).catch((e) => { // kam nicht an, oder eben ist er doch gegangen, dann steht es gleich da
        show.startNow = null; // Jeder Knopf gilt nur einmal: neu aufbauen, sonst täte er nichts mehr
        show(latest);
        if (e.message === "offline") text.textContent = t("account.offline");
      });
    }
  } catch (e) {
    letGo();
    return refused(e);
  }
  if (found && "value" in found) { // zurückgezogen oder nicht länger gewartet
    letGo();
    withdraw(code);
    found = null;
  }
  if (found?.fresh) await introduce(found);
  await close();
  return found;
}
