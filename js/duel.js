// Partie gegen Menschen, einen bei Koi-Koi, zwei bei Hachi-Hachi: die Verbindung zum Server (server/konten/partien.mjs). Der führt die Regeln und meldet über einen offenen Kanal
// jede Entscheidung, auch die eigene. Der Tisch (game-table.js) ist wie immer hinter den Regeln her und holt sich hier, was als Nächstes geschah:
//   first: Stand, mit dem er beginnt · fresh: Die Partie fängt gerade erst an, lots: was dabei gezogen wird
//   given(): Entscheidung at ist schon da · step(): wartet auf sie · take(): Der Tisch führt sie aus · did(move): Der Mensch hat sie getroffen
//   drawn(): Karte, die danach vom Stapel kam · hands(): womit alle in die Runde gingen, sobald sie vorbei ist · next(): die nächste Runde oder null
// people: wer mitspielt, je Gegner { name, avatar } oder null für einen Bot. Welche Karte der Server nicht verrät, für die liegt irgendeine andere da, s. hidden.js. Passt etwas nicht zusammen oder ist der Tisch weit
// zurück, etwa nach einer Pause im Hintergrund, holt rebuild() den ganzen Stand neu.
//
// Freunde (friends) kommen über eine Einladung (js/friends.js) an den Tisch, nach eigenen Regeln, auch ohne Konto: Dann ist man Gast, und der Server erkennt einen an einem Cookie.
// Nach der Partie bleibt der Kanal noch eine Weile offen (open), solange eine Revanche möglich ist: rematch sagt, wer noch da ist und wer eine will.
import { request, isSignedIn } from "./account.js";
import { allowed, callBack } from "./attention.js";
import { play } from "./capture.js";
import * as hachihachi from "./hachihachi-engine.js";
import { NINTENDO } from "./hachihachi-values.js";
import { fillIn, follow } from "./hidden.js";
import { t } from "./i18n.js";
import * as koikoi from "./koikoi-engine.js";
import { note } from "./log.js";
import { HUMAN } from "./opponents.js";

const V = 1; // wie in server/konten/partien.mjs
export const RULES = 3; // welche Regeln diese App kennt, s. needed() in server/konten/spiele.mjs
const QUIET = 40000, STALE = 20000; // Millisekunden: Der Server meldet sich alle 15 Sekunden. Hört man so lange nichts, ist der Kanal tot; STALE gilt beim Zurückkommen
const BEHIND = 4; // so viele Entscheidungen zurück wird nicht mehr nachgespielt
const REMATCH = 300000; // so lange nach dem Ende wartet man höchstens auf eine Revanche
const GUEST = "hanafuda-gast", GUEST_DAYS = 2; // im localStorage: { name, at }, wer ohne Konto mitgespielt hat; so lange gilt auch sein Cookie
const HURRY = 10000; // so kurz vor dem Ende der Bedenkzeit steht es dabei
// Die Regeln daneben gelten nur für das, was der Server nicht nennt. cards nennt er nicht, wenn die Partie vor Version 392 begann oder eine ältere App eingeladen hat:
// Dann gilt es, wie es damals war, s. former() in js/hachihachi-values.js
const ENGINES = { koikoi: [{ ...koikoi, play }, koikoi.NINTENDO], hachihachi: [hachihachi, { ...NINTENDO, cards: undefined }] };
const alike = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

let source = null, heard = 0, tries = 0, again = 0;
let current = null; // das laufende Duell
let asking = null; // { game, avatar, onQueue, done, fail }: Jemand sucht Gegner oder, ohne avatar, die laufende Partie · { room, onRoom, done, fail }: Er sitzt in einer Einladung und wartet

/* ---------- Der Kanal ---------- */
const wanted = () => !!asking || (!!current && (!current.over || current.open));
function connect() {
  source?.close();
  clearTimeout(again);
  heard = Date.now();
  const query = new URLSearchParams({ friends: RULES, ...(current && !current.lost && { match: current.id, after: current.known }), ...(asking?.room && { room: asking.room }) });
  const mine = source = new EventSource(`api/play/live?${query}`);
  mine.onmessage = (e) => {
    if (mine !== source) return;
    heard = Date.now();
    tries = 0;
    current?.setOffline(false);
    hear(JSON.parse(e.data));
  };
  mine.onerror = () => { if (mine === source) retry(); };
}
function hangUp() {
  source?.close();
  source = null;
  clearTimeout(again);
}
async function retry() {
  hangUp();
  if (!wanted()) return;
  current?.setOffline(true);
  again = setTimeout(connect, Math.min(8000, 500 * 2 ** tries++));
  if (tries !== 2) return;
  try { await request("GET", "play"); } catch (e) { if (e.status === 401) failed(e.message); } // abgemeldet: Da hilft kein neuer Versuch
}
function failed(reason) {
  const { fail } = asking || {};
  asking = null;
  if (fail) { hangUp(); fail(new Error(reason)); } else current?.end(current.nothing(reason)); // signedOut: Die Partie läuft noch
}
setInterval(() => { if (source && Date.now() - heard > QUIET) connect(); }, 5000);
addEventListener("online", () => { if (wanted()) connect(); });
document.addEventListener("visibilitychange", () => {
  // Handys halten verdeckte Apps an. Dann soll niemand glauben, man säße da und sähe zu, wie die Partie beginnt; außer man lässt sich benachrichtigen
  if (document.hidden && (asking?.room || current?.open) && matchMedia("(pointer: coarse)").matches && !allowed()) return hangUp();
  if (document.hidden || !wanted()) return;
  if (!source || Date.now() - heard > STALE) connect();
  else if (current?.behind()) current.rebuild();
  else current?.here();
});
document.addEventListener("pointerdown", () => current?.here(), true);

async function hear(e) {
  if (e.type === "ping") return;
  if (e.type === "match") {
    if (current?.id === e.id) return current.load(e);
    const before = asking ? null : current;
    current = createDuel(e);
    answer(current);
    before?.on.next?.(current); // die Revanche
    return;
  }
  if (e.type === "room") {
    if (asking?.room !== e.code) return;
    if (e.gone) failed("roomGone"); else asking.onRoom(e);
    return;
  }
  if (e.type === "queue") return asking?.onQueue?.(e.there, e.others);
  if (e.type !== "none") { if (e.match === current?.id) current.hear(e); return; }
  if (current && !current.over) return current.finished();
  if (!asking) return current?.shut();
  if (asking.room) return failed("roomGone");
  if (!asking.avatar) return answer(null);
  try { await request("POST", "play/seek", { game: asking.game, avatar: asking.avatar, v: V }); } catch (x) { if (x.status && x.message !== "noStream") failed(x.message); else retry(); }
}
function answer(duel) {
  asking?.done(duel);
  asking = null;
  if (!wanted()) hangUp();
}

/* ---------- Ein Duell ---------- */
// on: { change(): Uhr, Hinweis oder Anwesenheit · step(): eine Entscheidung kam herein · emote(wer, id) · renew(): Tisch neu aufbauen · over(): vorbei,
// ohne dass zu Ende gespielt wurde }, vom Tisch und von app.js gesetzt
function createDuel(view) {
  const on = {};
  let starts, steps, sent, waiting, k, clock, timer = 0, closing = 0, offline = false, calling = 0;
  const [rules, set] = ENGINES[view.game], people = view.foes.map((foe) => (foe.bot ? null : foe)), foes = view.foes.map((foe) => foe.bot || HUMAN);
  const begin = (round) => Object.assign(fillIn(starts.get(round)), { rules: { ...set, ...view.rules }, rounds: view.rounds, foes, people });
  const stepAt = (n) => (steps.has(n) ? Promise.resolve(steps.get(n)) : new Promise((done) => waiting.set(n, [...(waiting.get(n) || []), done])));
  const setClock = ({ who, ms }) => {
    clearTimeout(timer);
    clock = ms === null ? null : { who, until: performance.now() + ms };
    if (clock && !who) timer = setTimeout(() => on.change?.(), Math.max(0, ms - HURRY));
  };
  const d = {
    id: view.id, game: view.game, friends: !!view.friends, people, foes, versus: view.versus, on, over: null, open: false, rematch: null, lost: false, away: [], quit: [], known: 0, at: 0,
    names: (which) => people.filter((x, i) => x && which(i + 1)).map((x) => x.name),
    // Hier kommt kein Ergebnis mehr. reason: gone, der Server weiß von der Partie nichts mehr, oder signedOut
    nothing: (reason = "gone") => ({ id: d.id, game: d.game, outcome: "none", reason, foes: view.foes, scores: [0, ...foes.map(() => 0)], away: [], quit: [], record: null }),

    // Der ganze Stand der Runde, gleich zu Beginn oder nach rebuild()
    load(now) {
      const renewed = d.lost || !!steps;
      view = now;
      starts = new Map(now.deals.map((deal) => [deal.k, deal.start]));
      steps = new Map(now.steps.map((step) => [step.n, step]));
      [sent, waiting] = [new Map(), new Map()];
      k = now.fresh ? 0 : now.deals.at(-1).k;
      const s = begin(k);
      for (const step of now.steps) follow(rules, s, step);
      Object.assign(d, { first: s, fresh: now.fresh, lots: now.lots, away: now.away, quit: now.quit, known: now.base + now.steps.length, lost: false });
      d.at = d.known;
      setClock(now.clock);
      if (renewed) on.renew?.();
    },
    hear(e) {
      if (e.type === "emote") return on.emote?.(e.who, e.id);
      if (e.type === "over") return d.end(e, e.reason !== "played" || d.behind());
      if (e.type === "again") {
        if (d.open) d.rematch = { there: e.there, wants: e.wants };
        return on.again?.();
      }
      if (e.type === "status") Object.assign(d, { away: e.away, quit: e.quit });
      if (e.clock) setClock(e.clock);
      if (e.type === "step") {
        if (e.n < d.known || d.lost) return;
        if (e.n > d.known) return d.rebuild();
        steps.set(e.n, e);
        d.known++;
        for (const deal of e.deals) starts.set(deal.k, deal.start);
        // Der Server hat für einen entschieden, während man selbst gerade zog
        if (sent.has(e.n) && !alike(sent.get(e.n), e.move)) return d.rebuild();
        waiting.get(e.n)?.forEach((done) => done(e));
        waiting.delete(e.n);
        if (d.behind() && !document.hidden) return d.rebuild();
        if (clock && !clock.who) callBack(t("yourTurn")); // nur wenn die App verdeckt ist
        on.step?.();
      }
      on.change?.();
    },
    behind: () => d.known - d.at >= BEHIND,
    rebuild() {
      note("Duell: hole den Stand neu");
      d.lost = true;
      connect();
    },

    given: () => steps.has(d.at),
    step: () => stepAt(d.at),
    take() { d.at++; },
    did(move) {
      const n = d.at++;
      sent.set(n, move);
      send(n, move);
    },
    drawn: async () => (await stepAt(d.at - 1)).drawn,
    hands: async () => (await stepAt(d.at - 1)).full.hands,
    next: () => (starts.has(k + 1) ? begin(++k) : null),

    // Bis wann der am Zug ist, solange der Tisch zeigt, was der Server meint; sonst null
    due: (who) => (clock?.who === who && d.at === d.known && !d.away[who] && !offline ? clock.until : null),
    // Was unter der Kopfzeile steht, wenn es gerade Wichtigeres gibt als die Runde: [schlüssel, …werte]
    notice() {
      if (offline) return ["duel.offline"];
      if (d.away[0]) return ["duel.youAway"];
      const until = d.due(0);
      if (until && until - performance.now() < HURRY + 500) return ["duel.hurry"];
      const away = d.names((who) => d.away[who] && !d.quit[who]);
      return away.length ? ["duel.foeAway", away] : null;
    },
    setOffline(now) {
      if (offline === now || d.over) return;
      offline = now;
      on.change?.();
    },

    say: (id) => request("POST", "play/emote", { match: d.id, id }).catch(() => {}),
    // Wieder da, nachdem ein Bot übernommen hat
    here() {
      if (!d.away[0] || d.over || Date.now() - calling < 2000) return;
      calling = Date.now();
      request("POST", "play/here", {}).catch(() => {});
    },
    async resign() {
      await request("POST", "play/leave", { match: d.id });
      await wait(1500); // sonst sagt es der Kanal
      if (!d.over) await d.finished();
    },
    // Der Server kennt die Partie nicht mehr: Vielleicht liegt das Ergebnis noch da
    async finished() {
      try {
        const { results } = await look(), mine = results.find((r) => r.id === d.id);
        if (!d.over) d.end(mine || d.nothing());
      } catch { retry(); }
    },
    askAgain: (want) => request("POST", "play/again", { match: d.id, on: want }),
    // Keine Revanche mehr
    shut() {
      clearTimeout(closing);
      if (!d.open) return;
      d.open = false;
      d.rematch = null;
      if (current === d && !asking) hangUp();
      on.again?.();
    },
    // now: Der Tisch spielt nicht mehr bis dorthin
    end(result, now = true) {
      if (d.over) return;
      d.over = result;
      clearTimeout(timer);
      clock = null;
      d.open = !asking && ["played", "resigned"].includes(result.reason);
      if (d.open) closing = setTimeout(d.shut, REMATCH); else if (!asking) hangUp();
      d.settle(result);
      on.change?.();
      if (now) on.over?.();
    },
  };
  d.result = new Promise((done) => { d.settle = done; });

  // Eine Entscheidung zweimal zu schicken schadet nicht: Der Server erkennt sie an der Nummer
  async function send(n, move) {
    for (let ms = 700; current === d && !d.over && d.known <= n; ms = Math.min(5000, ms * 1.6)) {
      try { return await request("POST", "play/move", { match: d.id, n, move }); } catch (e) {
        if (e.status && e.status < 500 && d.known <= n && !d.over) return d.rebuild();
      }
      await wait(ms);
    }
  }
  d.load(view);
  return d;
}

/* ---------- Für die App ---------- */
export const currentDuel = () => current;
// Sucht jemanden für ein Spiel. Löst mit dem Duell auf, mit null nach stopSeeking(), oder wirft einen Fehler wie in account.js. onQueue(n): So viele warten
// jetzt, man selbst mitgezählt
export function seek(game, avatar, onQueue) {
  letGo();
  return new Promise((done, fail) => { asking = { game, avatar, onQueue, done, fail }; connect(); });
}
// Liefert true, wenn sich im selben Augenblick doch noch jemand fand: Der sitzt dann schon am Tisch, und seek() liefert das Duell.
// Antwortet der Server zu langsam, wartet man nicht darauf. Stellt sich danach heraus, dass doch jemand dasitzt, meldet es das Ereignis „duelwaits“
export async function stopSeeking() {
  const mine = asking, told = request("DELETE", "play/seek").then(({ match }) => match, () => null); // null: kam nicht durch
  const match = await Promise.race([told, wait(2000)]);
  if (match || (asking !== mine && current)) return true; // current: Der Kanal war schneller als die Antwort
  if (mine && asking === mine) { answer(null); hangUp(); }
  if (match !== false) lookAgain(told);
  return false;
}
async function lookAgain(told) {
  let match = await told;
  for (let ms = 1500; match === null && ms < 60000; ms *= 2) {
    await wait(ms);
    match = await look().then((now) => !!now.match, () => null);
  }
  if (match && !asking && !current) dispatchEvent(new Event("duelwaits"));
}
// Die Partie, die noch läuft, oder null
export function resume() {
  letGo();
  return new Promise((done, fail) => { asking = { avatar: null, done, fail }; connect(); });
}
// Der Tisch ist weg. Läuft die Partie noch, wartet der Server eine Weile, dann übernimmt ein Bot
export function letGo() {
  if (asking) answer(null);
  hangUp();
  const before = current;
  current = null;
  before?.shut();
}

/* ---------- Mit Freunden, s. js/friends.js ---------- */
const guest = () => { try { return JSON.parse(localStorage.getItem(GUEST)); } catch { return null; } };
const isGuest = () => !isSignedIn() && Date.now() - (guest()?.at || 0) < GUEST_DAYS * 864e5;
export const guestName = () => guest()?.name || ""; // wie man sich zuletzt genannt hat
// Liefert den Code für den Link
export const invite = async (game, rules, rounds, avatar) => (await request("POST", "play/room", { game, rules, rounds, avatar })).code;
export const peek = (code) => request("GET", `play/room?code=${encodeURIComponent(code)}&friends=${RULES}`);
// name: ohne Konto, wie man am Tisch heißen will
export async function accept(code, avatar, name) {
  await request("POST", "play/room/join", { code, avatar, name, friends: RULES });
  if (!isSignedIn()) try { localStorage.setItem(GUEST, JSON.stringify({ name, at: Date.now() })); } catch { /* voll oder gesperrt: Dann fragt nach einem Neustart niemand, ob man zurück will */ }
}
export const startRoom = (code) => request("POST", "play/room/start", { code });
// Wer eingeladen hat, zieht zurück, ein anderer steht nur auf
export const withdraw = (code) => request("DELETE", `play/room?code=${encodeURIComponent(code)}`).catch(() => {});
// Wartet am Tisch. onRoom(e) bei jeder Änderung, s. show() in einladungen.mjs; löst mit dem Duell auf, mit null nach letGo()
export function enterRoom(code, onRoom) {
  letGo();
  return new Promise((done, fail) => { asking = { room: code, onRoom, done, fail }; connect(); });
}
// { match: läuft gerade eine, results: beendete, die noch kein Gerät gezählt hat, room: In der eigenen Einladung wartet jemand }
export const look = () => (isSignedIn() || isGuest() ? request("GET", `play?friends=${RULES}`) : Promise.resolve({ match: null, results: [] }));
// Zählt dieses Gerät das Ergebnis? Nur eines soll es tun
export const claim = async (match) => (await request("POST", "play/claim", { match })).first;
// { foes: die Bilanz gegen jeden, avoided: die Namen derer, die man nicht mehr treffen will }
export const foes = (game) => request("GET", `play/foes?game=${game}`);
// on: Den will man nicht mehr treffen, sonst wieder. Liefert, wen man jetzt alles meidet
export const avoid = async (name, on) => (await request("POST", "play/avoid", { name, on })).avoided;
