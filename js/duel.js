// Partie gegen einen Menschen: die Verbindung zum Server (server/konten/partien.mjs). Der führt die Regeln und meldet über einen offenen Kanal
// jede Entscheidung, auch die eigene. Der Tisch (game-table.js) ist wie immer hinter den Regeln her und holt sich hier, was als Nächstes geschah:
//   first: Stand, mit dem er beginnt · fresh: Die Partie fängt gerade erst an, lots: was dabei gezogen wird
//   given(): Entscheidung at ist schon da · step(): wartet auf sie · take(): Der Tisch führt sie aus · did(move): Der Mensch hat sie getroffen
//   drawn(): Karte, die danach vom Stapel kam · hand(): womit der Gegner in die Runde ging, sobald sie vorbei ist · next(): die nächste Runde oder null
// Wen der Server nicht verrät, für den liegt irgendeine andere Karte da, s. hidden.js. Passt etwas nicht zusammen oder ist der Tisch weit
// zurück, etwa nach einer Pause im Hintergrund, holt rebuild() den ganzen Stand neu.
import { request, isSignedIn } from "./account.js";
import { play } from "./capture.js";
import { fillIn, follow } from "./hidden.js";
import * as engine from "./koikoi-engine.js";
import { note } from "./log.js";
import { HUMAN } from "./opponents.js";

const V = 1; // wie in server/konten/partien.mjs
const QUIET = 40000, STALE = 20000; // Millisekunden: Der Server meldet sich alle 15 Sekunden. Hört man so lange nichts, ist der Kanal tot; STALE gilt beim Zurückkommen
const BEHIND = 4; // so viele Entscheidungen zurück wird nicht mehr nachgespielt
const HURRY = 10000; // so kurz vor dem Ende der Bedenkzeit steht es dabei
const rules = { play, draw: engine.draw, pick: engine.pick, decide: engine.decide };
const alike = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

let source = null, heard = 0, tries = 0, again = 0;
let current = null; // das laufende Duell
let asking = null; // { avatar, done, fail }: Jemand sucht einen Gegner oder, ohne avatar, die laufende Partie

/* ---------- Der Kanal ---------- */
const wanted = () => !!asking || (!!current && !current.over);
function connect() {
  source?.close();
  clearTimeout(again);
  heard = Date.now();
  const mine = source = new EventSource(`api/play/live${current && !current.lost ? `?match=${current.id}&after=${current.known}` : ""}`);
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
  if (fail) { hangUp(); fail(new Error(reason)); } else current?.end({ outcome: "none", reason: "void", foe: current.foe, scores: [0, 0], record: null });
}
setInterval(() => { if (source && Date.now() - heard > QUIET) connect(); }, 5000);
addEventListener("online", () => { if (wanted()) connect(); });
document.addEventListener("visibilitychange", () => {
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
    current = createDuel(e);
    return answer(current);
  }
  if (e.type !== "none") { if (e.match === current?.id) current.hear(e); return; }
  if (current && !current.over) return current.finished();
  if (!asking) return;
  if (!asking.avatar) return answer(null);
  try { await request("POST", "play/seek", { avatar: asking.avatar, v: V }); } catch (x) { if (x.status && x.message !== "noStream") failed(x.message); else retry(); }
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
  let starts, steps, sent, waiting, k, clock, timer = 0, offline = false, calling = 0;
  const begin = (round) => Object.assign(fillIn(starts.get(round)), { rules: { ...engine.NINTENDO }, rounds: view.rounds, foes: [HUMAN], human: view.foe });
  const stepAt = (n) => (steps.has(n) ? Promise.resolve(steps.get(n)) : new Promise((done) => waiting.set(n, [...(waiting.get(n) || []), done])));
  const setClock = ({ who, ms }) => {
    clearTimeout(timer);
    clock = ms === null ? null : { who, until: performance.now() + ms };
    if (clock && !who) timer = setTimeout(() => on.change?.(), Math.max(0, ms - HURRY));
  };
  const d = {
    id: view.id, foe: view.foe, versus: view.versus, on, over: null, lost: false, away: [false, false], known: 0, at: 0,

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
      Object.assign(d, { first: s, fresh: now.fresh, lots: now.lots, away: now.away, known: now.base + now.steps.length, lost: false });
      d.at = d.known;
      setClock(now.clock);
      if (renewed) on.renew?.();
    },
    hear(e) {
      if (e.type === "emote") return on.emote?.(e.who, e.id);
      if (e.type === "over") return d.end(e, e.reason !== "played" || d.behind());
      if (e.type === "status") d.away = e.away;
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
    hand: async () => (await stepAt(d.at - 1)).full.hands[1],
    next: () => (starts.has(k + 1) ? begin(++k) : null),

    // Bis wann der am Zug ist, solange der Tisch zeigt, was der Server meint; sonst null
    due: (who) => (clock?.who === who && d.at === d.known && !d.away[who] && !offline ? clock.until : null),
    // Was unter der Kopfzeile steht, wenn es gerade Wichtigeres gibt als die Runde: [schlüssel, …werte]
    notice() {
      if (offline) return ["duel.offline"];
      if (d.away[0]) return ["duel.youAway"];
      if (d.away[1]) return ["duel.foeAway", d.foe.name];
      const until = d.due(0);
      return until && until - performance.now() < HURRY + 500 ? ["duel.hurry"] : null;
    },
    setOffline(now) {
      if (offline === now) return;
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
        const { results } = await request("GET", "play"), mine = results.find((r) => r.id === d.id);
        if (!d.over) d.end(mine || { outcome: "none", reason: "void", foe: d.foe, scores: [0, 0], record: null });
      } catch { retry(); }
    },
    // now: Der Tisch spielt nicht mehr bis dorthin
    end(result, now = true) {
      if (d.over) return;
      d.over = result;
      clearTimeout(timer);
      clock = null;
      if (!asking) hangUp();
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
// Sucht jemanden. Löst mit dem Duell auf, mit null nach stopSeeking(), oder wirft einen Fehler wie in account.js
export function seek(avatar) {
  letGo();
  return new Promise((done, fail) => { asking = { avatar, done, fail }; connect(); });
}
export function stopSeeking() {
  if (!asking) return;
  request("DELETE", "play/seek").catch(() => {});
  answer(null);
  hangUp();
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
  current = null;
}
// { match: läuft gerade eine, results: beendete, die noch kein Gerät gezählt hat }
export const look = () => (isSignedIn() ? request("GET", "play") : Promise.resolve({ match: null, results: [] }));
// Zählt dieses Gerät das Ergebnis? Nur eines soll es tun
export const claim = async (match) => (await request("POST", "play/claim", { match })).first;
export const foes = async () => (await request("GET", "play/foes")).foes;
