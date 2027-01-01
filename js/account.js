// Konto: hält den Spielstand und die früheren Spiele auf allen Geräten gleich, auf denen man angemeldet ist. Freiwillig; ohne Konto geht
// nichts davon an den Server. Die Gegenstelle ist server/konten/konten.mjs, was man davon sieht, macht js/account-page.js.
//
// Gespielt wird immer mit dem Stand auf diesem Gerät, auch offline. Abgeglichen wird im Hintergrund: sofort nach jeder Änderung, beim Start, beim
// Weggehen, wenn die App wieder zu sehen ist und solange sie es ist, jede halbe Minute, falls anderswo etwas geschah. Hat ein anderes Gerät inzwischen geschrieben, führt merge.js beides zusammen.
//
// INFO im localStorage: { id, name, rev, base, origin, pending, since, seen, at, off, choose, replace, newer }
//  rev, base: der Stand, den Server und Gerät zuletzt gemeinsam hatten, und seine Nummer · pending: { id, state }, geschickt, aber die Antwort kam
//  noch nicht · origin: der Stand gleich nach dem Einlesen einer Sicherung, bis er in base steckt, s. merge() · since: bis hierher sind die Änderungen an den Partien bekannt · seen: Partie → Prüfsumme der Fassung, die der Server hat ·
//  at: letzter Abgleich · off: abgemeldet; base bleibt, damit nach dem nächsten Anmelden nichts doppelt zählt. "expired": vom Server aus ·
//  choose: Gerät und Konto haben verschiedene Stände, der Spieler muss erst wählen · replace: Partien, die es hier nicht gibt, auch im Konto löschen ·
//  newer: Das Konto hat schon das Format einer neueren App
import * as archive from "./archive.js";
import { priceOf } from "./designs.js";
import { note } from "./log.js";
import { merge, same } from "./merge.js";
import * as store from "./store.js";

const INFO = "hanafuda-konto", GONE = "hanafuda-konto-weg"; // GONE: hier gelöschte Partien, von denen der Server noch nichts weiß
// Millisekunden: nach einer Änderung (eine Aktion speichert oft mehrmals, etwa Sieg, Münzen und Erfolg, das geht zusammen) · nach einer Änderung, solange
// der Server nicht antwortet · sonst nach einem Fehler · so oft nachsehen, ob es Neues gibt
const SOON = 300, SLOW = 5000, RETRY = 60000, LOOK = 25000;
const PART = 6e5; // Bytes Partien je Anfrage

const memory = {}; // ist der Speicher gesperrt, gilt alles bis zum Schließen
const read = (key) => { try { return JSON.parse(localStorage.getItem(key)) ?? memory[key] ?? null; } catch { return memory[key] ?? null; } };
function write(key, value) {
  memory[key] = value;
  try { if (value) localStorage.setItem(key, JSON.stringify(value)); else localStorage.removeItem(key); } catch { /* voll oder gesperrt */ }
}
const info = () => read(INFO);
const keep = (value) => {
  if (value?.origin && value.origin.restored === value.base?.restored) delete value.origin;
  write(INFO, value);
  if (!value || value.off) store.setTester(false);
  tell();
};
const tell = () => dispatchEvent(new Event("account"));

let busy = false, problem = ""; // für die Anzeige
let timer = 0, due = 0, last = 0;
let games = true; // an den Partien könnte sich etwas geändert haben, hier oder auf dem Server

// Für die Anzeige. state: out (nie angemeldet oder abgemeldet), expired (der Server kennt die Anmeldung nicht mehr), choose, newer, in
export function status() {
  const i = info();
  return { name: i?.name || "", at: i?.at || 0, busy, problem, state: !i || i.off === true ? "out" : i.off ? "expired" : i.choose ? "choose" : i.newer > store.REV ? "newer" : "in" };
}

// Wirft einen Fehler, dessen message der Schlüssel zum Text ist: account.<message>
async function ask(method, path, value, more) {
  let res, answer;
  try {
    res = await fetch(`api/${path}`, { method, ...(value && { body: JSON.stringify(value), headers: { "Content-Type": "application/json" } }), cache: "no-store", credentials: "same-origin", ...more });
    answer = await res.json();
  } catch { throw new Error("offline"); } // kein Netz, oder statt des Dienstes antwortet jemand anderer
  if (res.ok) return answer;
  throw Object.assign(new Error(answer.why || answer.error || "busy"), { status: res.status, answer });
}

// Nur ein Fenster gleicht ab, das andere wartet. Alte Browser kennen keine Sperren
const alone = (work) => (navigator.locks ? navigator.locks.request("hanafuda-konto", work) : work());

/* ---------- Spielstand ---------- */
async function syncState(i, more) {
  for (let turn = 0; turn < 6; turn++) {
    if (i.pending || same(store.shared(), i.base)) {
      const { name, rev, seq, landed, state, tester } = await ask("GET", `state?rev=${i.rev}${i.pending ? `&write=${i.pending.id}` : ""}`, null, more);
      store.setTester(!!tester);
      if (name) i.name = name; // der Betreiber kann es umbenennen
      if (landed) i.base = i.pending.state;
      i.pending = null;
      if (seq !== (i.since || 0)) games = true;
      if (state) take(i, rev, state);
      keep(i);
      if (i.choose || i.newer > store.REV || same(store.shared(), i.base)) return;
    } else {
      const state = store.shared();
      i.pending = { id: Math.random().toString(36).slice(2) + Date.now().toString(36), state };
      keep(i); // vor dem Schicken: Wird die App jetzt geschlossen, fragt sie beim nächsten Mal nach
      try {
        const { rev, seq, tester } = await ask("PUT", "state", { rev: i.rev, write: i.pending.id, state }, more);
        store.setTester(!!tester);
        if (seq !== (i.since || 0)) games = true;
        Object.assign(i, { rev, base: state, pending: null });
        return keep(i); // was sich inzwischen geändert hat, kommt mit dem nächsten Mal
      } catch (e) {
        if (e.message !== "newer") {
          if (e.status) i.pending = null; // der Server hat es abgelehnt
          throw e;
        }
        i.pending = null;
        take(i, e.answer.rev, e.answer.state);
        keep(i);
        if (i.choose || i.newer > store.REV) return;
      }
    }
  }
  throw new Error("busy"); // ein anderes Gerät schreibt ununterbrochen
}
// Ein neuerer Stand vom Server. Was hier geschah, seit base, bleibt
function take(i, rev, state) {
  if (!i.base) { i.choose = true; return; } // noch nie abgeglichen, und das Konto hat inzwischen einen Stand
  i.newer = state.rev;
  if (state.rev > store.REV) return; // mit einem neueren Format kommt diese App nicht zurecht: erst aktualisieren
  const theirs = store.upgrade(state), base = store.upgrade(i.base), origin = i.origin && store.upgrade(i.origin); // auch base auf der heutigen Fassung, sonst zählten Münzen, die upgrade() gutschreibt, je Gerät einmal
  const merged = merge(base, store.shared(), theirs, priceOf, origin);
  if (origin) i.origin = merge(base, origin, theirs, priceOf); // kam das von einem Gerät ohne die Sicherung, ist es ab jetzt überall dabei
  Object.assign(i, { rev, base: theirs });
  if (!same(merged, store.shared())) store.adopt(merged);
}

/* ---------- Frühere Spiele ---------- */
// Kurze Prüfsumme einer Partie (cyrb53). Verglichen wird nur mit sich selbst, niemand will sie fälschen
function digest(match) {
  const text = JSON.stringify(match);
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let n = 0; n < text.length; n++) {
    const c = text.charCodeAt(n);
    a = Math.imul(a ^ c, 2654435761);
    b = Math.imul(b ^ c, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
}
const gone = () => read(GONE) || [];

async function syncGames(i) {
  games = false;
  try {
    let here = await archive.every();
    i.seen ??= {};
    // Hat der Browser die Datenbank geleert, fehlt etwas, das niemand gelöscht hat: alles noch einmal holen
    if (Object.keys(i.seen).some((id) => !here.has(id) && !gone().includes(id))) Object.assign(i, { since: 0, seen: {} });
    for (let more = true; more;) {
      const answer = await ask("GET", `matches?since=${i.since || 0}`), put = [], drop = [], extra = [];
      here = await archive.every();
      for (const { id, data } of answer.matches) {
        const mine = here.get(id), touched = mine && digest(mine) !== i.seen[id];
        if (!data) {
          if (mine && !touched) drop.push(id);
          delete i.seen[id]; // hier geändert, dort gelöscht: bleibt und wird wieder hochgeladen
        } else {
          if (!mine && i.replace) extra.push(id);
          else if (!mine && !gone().includes(id) || mine && !touched) put.push(data);
          i.seen[id] = digest(data);
        }
      }
      if (extra.length) write(GONE, [...new Set([...gone(), ...extra])]);
      await archive.take(put, drop);
      ({ seq: i.since, more } = answer);
      keep(i);
    }
    delete i.replace;
    here = await archive.every();
    const leaving = gone().filter((id) => !here.has(id));
    const news = [...here.values()].filter((m) => i.seen[m.id] !== digest(m));
    while (news.length || leaving.length) {
      const put = [], away = leaving.splice(0, 500);
      for (let size = 0; news.length && size < PART;) { put.push(news.pop()); size += JSON.stringify(put.at(-1)).length; }
      const { before, seq } = await ask("POST", "matches", { put, gone: away });
      if (before === i.since) i.since = seq; // sonst war ein anderes Gerät dazwischen, dann beim nächsten Mal von dort an
      for (const m of put) i.seen[m.id] = digest(m); // auch was dem Server zu viel war, sonst käme es jedes Mal wieder
      for (const id of away) delete i.seen[id];
      write(GONE, gone().filter((id) => !away.includes(id)));
      keep(i);
    }
    if (gone().length) write(GONE, gone().filter((id) => !here.has(id)));
  } catch (e) {
    games = true;
    throw e;
  }
}

/* ---------- Abgleich ---------- */
// leaving: Die App verschwindet gerade. Dann nur der Spielstand, und so, dass die Anfrage das Schließen überlebt
export function sync({ leaving = false } = {}) {
  const off = () => store.isReplaced() || !["in", "newer"].includes(status().state);
  if (off()) return Promise.resolve();
  clearTimeout(timer);
  timer = 0;
  return alone(async () => {
    if (off()) return;
    const i = info(); // erst hier: Ein anderes Fenster kann inzwischen fertig sein
    busy = true;
    tell();
    try {
      // Browser nehmen für keepalive nur 64 KB an
      await syncState(i, leaving && JSON.stringify(store.shared()).length < 6e4 ? { keepalive: true } : undefined);
      if (!leaving && games && !i.choose && !(i.newer > store.REV)) await syncGames(i);
      i.at = last = Date.now();
      problem = "";
    } catch (e) {
      if (e.status === 401) i.off = "expired";
      else {
        problem = e.message;
        if (e.message !== "offline") note("Konto:", e.message);
        plan(RETRY);
      }
    } finally {
      busy = false;
      if (info()) keep(i);
    }
    if (problem || i.off || leaving) return;
    if (games || !same(store.shared(), i.base)) plan(SOON);
  });
}
function plan(ms = problem ? SLOW : SOON) {
  if (status().state !== "in") return;
  const at = Date.now() + ms;
  if (timer && due <= at) return; // kommt schon früher dran
  clearTimeout(timer);
  due = at;
  timer = setTimeout(() => { timer = 0; sync(); }, ms);
}

/* ---------- Anmelden ---------- */
export const create = (name, password) => alone(async () => {
  const { id, name: known } = await ask("POST", "account", { name, password });
  forget();
  keep({ id, name: known, rev: 0, base: null });
}).then(() => sync());

export const login = (name, password) => alone(async () => {
  const { id, name: known } = await ask("POST", "login", { name, password }), before = info();
  if (before?.id === id) { // dasselbe Konto wie zuletzt: weiter, wo es war
    const { off, ...rest } = before;
    return keep({ ...rest, name: known });
  }
  const i = { id, name: known, rev: 0, base: null }, { rev, state } = await ask("GET", "state?rev=0");
  forget();
  const alike = state && same(store.upgrade(state), store.shared());
  if (state && !alike) {
    if (store.isFresh() && !(await archive.all()).length) i.base = store.shared(); // hier ist noch nichts geschehen: Alles kommt vom Konto
    else i.choose = true;
  } else if (alike) Object.assign(i, { rev, base: store.shared() });
  keep(i);
}).then(() => sync());

function forget() {
  games = true;
  problem = "";
  write(GONE, null);
  write(INFO, null);
}

// Beide Stände zum Vergleichen
export async function sides() {
  const { rev, state } = await ask("GET", "state?rev=0").catch(expire), sum = ({ stats, coins }) => ({ ...store.totals(stats), coins });
  if (state?.rev > store.REV) throw new Error("newer");
  return { rev, state, here: sum(store.shared()), there: state ? sum(store.upgrade(state)) : null };
}
// Der Stand dieses Geräts soll gelten, auch für das Konto
export const useDevice = ({ rev, state }) => alone(async () => {
  const { choose, ...i } = info();
  keep({ ...i, rev, base: state && store.upgrade(state), replace: true });
}).then(() => sync());
// Der Stand des Kontos soll gelten. Danach muss die Seite neu laden, der Tisch gehört zum alten
export const useAccount = ({ rev, state }) => alone(async () => {
  const { choose, ...i } = info(), theirs = store.upgrade(state);
  store.restore(store.withOwn(theirs));
  await archive.replaceAll([]);
  write(GONE, null);
  keep({ ...i, rev, base: theirs, since: 0, seen: {} });
});

const expire = (e) => {
  if (e.status === 401 && isSignedIn()) keep({ ...info(), off: "expired" });
  throw e;
};
// Für alles, was am Konto hängt, aber nichts mit dem Spielstand zu tun hat (js/duel.js)
export const request = (method, path, value) => ask(method, path, value).catch(expire);
// Darf die Besucherstatistik sehen? Nur, um den Weg dorthin zu zeigen; entscheiden tut es der Server (mayCount() in konten.mjs)
export const isAdmin = () => isSignedIn() && store.get("tester") && status().name.toLowerCase() === "admin";
export const isSignedIn = () => !["out", "expired"].includes(status().state);
export const changePassword = (password) => ask("POST", "password", { password }).catch(expire);
// Vorher noch schicken, was fehlt. Der Spielstand bleibt auf dem Gerät. Ist der Server nicht zu erreichen, geht es nicht: Das Gerät bliebe dort angemeldet
export async function logout(everywhere = false) {
  await sync();
  if (!info() || info().off) return;
  await alone(async () => {
    await ask("POST", "logout", { everywhere }).catch((e) => { if (e.status !== 401) throw e; });
    keep({ ...info(), off: true });
  });
}
export const remove = () => alone(async () => {
  await ask("DELETE", "account", {}).catch(expire);
  forget();
  keep(null);
});

/* ---------- Wann ---------- */
export function setupAccount() {
  const i = info();
  // Der Browser hat den Spielstand gelöscht, das Konto kennt er noch: Was jetzt da ist, ist nichts Neues, also gilt der Stand vom Server
  if (i && !i.choose && !store.found) keep({ ...i, rev: -1, base: store.shared(), pending: null });
  // Eben wurde eine Sicherung eingelesen, danach hat die Seite neu geladen: Hier ist noch nichts dazugekommen
  else if (i?.base && store.get("restored") && ![i.base.restored, i.origin?.restored].includes(store.get("restored"))) keep({ ...i, origin: store.shared() });
  addEventListener("progress", () => plan());
  addEventListener("archive", ({ detail }) => {
    games = true;
    if (detail.length && info()) write(GONE, [...new Set([...gone(), ...detail])]);
    plan();
  });
  addEventListener("storage", (e) => { if (e.key === INFO) tell(); });
  addEventListener("online", () => sync());
  setInterval(() => { if (!document.hidden && !problem && Date.now() - last > LOOK) sync(); }, 5000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) sync();
    else if (info()?.pending || (info() && !same(store.shared(), info().base))) sync({ leaving: true });
  });
  sync();
}
