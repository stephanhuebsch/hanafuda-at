// Prüft den Mehrspielermodus am Server: node --test server/konten/partien.test.mjs
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { DatabaseSync } from "node:sqlite";
import { firstDealer, matches, play } from "../../js/capture.js";
import { fillIn, follow, leftOf } from "../../js/hidden.js";
import * as engine from "../../js/koikoi-engine.js";
import { positions, resultOf } from "../../js/record.js";
import { openAccounts } from "./konten.mjs";
import { rate, rested, START } from "./glicko.mjs";

let folder, accounts, server, base, clock = Date.UTC(2026, 11, 28, 12), ip = 0;
const start = () => { accounts = openAccounts({ folder, now: () => clock }); };
before(async () => {
  folder = mkdtempSync(join(tmpdir(), "partien-"));
  start();
  server = createServer((req, res) => accounts.handle(req, res));
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  base = `http://127.0.0.1:${server.address().port}/api/`;
});
after(() => { accounts.hangUp(); server.close(); server.closeAllConnections(); accounts.close(); rmSync(folder, { recursive: true }); });
const until = async (ok, what = "") => { for (let i = 0; i < 1000; i++) { if (ok()) return; for (const p of everyone) if (p.broken) throw p.broken; await new Promise((go) => setTimeout(go, 5)); } throw new Error(`kam nicht: ${what}`); };

const everyone = [], rules = { ...engine, play };
// Ein Spieler: Anfragen, der offene Kanal und der Stand, wie ihn die App führt
async function player(name) {
  const address = `10.1.0.${++ip}`, self = { name, heard: [], cookie: "" };
  const head = () => ({ "Content-Type": "application/json", "X-Forwarded-For": address, Cookie: self.cookie });
  self.ask = async (method, path, value) => {
    const res = await fetch(base + path, { method, body: value && JSON.stringify(value), headers: head() });
    self.cookie = res.headers.get("set-cookie")?.split(";")[0] || self.cookie;
    return { status: res.status, ...await res.json() };
  };
  self.listen = async (query = "") => {
    self.stop = new AbortController();
    const res = await fetch(`${base}play/live${query}`, { headers: head(), signal: self.stop.signal });
    assert.equal(res.status, 200);
    (async () => {
      let rest = "";
      const text = new TextDecoder();
      for await (const part of res.body) {
        rest += text.decode(part, { stream: true });
        for (let i; (i = rest.indexOf("\n\n")) >= 0; rest = rest.slice(i + 2)) self.hear(JSON.parse(rest.slice(6, i)));
      }
    })().catch((e) => { if (e.name !== "AbortError" && e.message !== "terminated") self.broken = e; });
    await until(() => self.heard.length, "erste Nachricht");
  };
  self.hear = (e) => {
    self.heard.push(e);
    if (e.type === "match") {
      Object.assign(self, { view: e, n: e.base, over: null, s: null });
      for (const d of e.deals) self.deal(d);
      e.steps.forEach(self.step);
    }
    if (e.type === "step") self.step(e);
    if (e.type === "over") self.over = e;
    if (e.type === "status") self.away = e.away;
  };
  self.deal = ({ k, start: s }) => { self.s = Object.assign(fillIn(s), { rules: engine.NINTENDO, rounds: 6 }); assert.equal(s.round, k + 1); if (s.phase !== "roundEnd") assert.deepEqual([...s.hands[1], ...s.deck].filter((c) => c !== null), [], "verdeckte Karten verraten"); };
  self.step = (e) => {
    assert.equal(e.n, self.n++);
    assert.equal(self.s.turn, e.who);
    follow(rules, self.s, e);
    assert.equal(self.s.phase === "roundEnd", !!e.full);
    if (e.full) assert.equal(leftOf(self.s, e.full.hands[1]).length, self.s.hands[1].length);
    for (const d of e.deals) { self.last = self.s; self.deal(d); }
  };
  // Irgendein gültiger Zug
  self.wish = () => {
    const { s } = self;
    if (s.phase === "decide") return Math.random() < .3;
    if (s.phase === "pick") return matches(s.field, s.drawn)[0];
    const card = s.hands[0][Math.floor(Math.random() * s.hands[0].length)], [target] = matches(s.field, card);
    return target === undefined ? [card] : [card, target];
  };
  self.move = (move = self.wish(), n = self.n) => self.ask("POST", "play/move", { match: self.view.id, n, move });
  everyone.push(self);
  assert.equal((await self.ask("POST", "account", { name, password: "drei rote Schleifen" })).status, 200);
  return self;
}
const seek = (p) => p.ask("POST", "play/seek", { avatar: "mond", v: 1 });
async function pairUp(...names) {
  const both = await Promise.all(names.map(player));
  for (const p of both) { await p.listen(); assert.equal((await seek(p)).status, 200); }
  await until(() => both.every((p) => p.view), "Partie");
  return both;
}
const turnOf = (a, b) => (a.s.turn === 0 ? [a, b] : [b, a]);
// n Züge, abwechselnd von beiden; ohne n bis zum Ende
async function playOn(a, b, n = Infinity) {
  for (; n > 0 && !a.over; n--) {
    const [now] = turnOf(a, b), at = now.n;
    clock += 2000;
    assert.equal((await now.move()).status, 200);
    await until(() => (a.n > at && b.n > at && (a.s.phase !== "roundEnd" || a.over)), "Zug bei beiden");
  }
  if (n === Infinity) await until(() => a.over && b.over, "Ende");
}
const row = (text, ...values) => { const db = new DatabaseSync(join(folder, "konten.db")); try { return db.prepare(text).get(...values); } finally { db.close(); } };

test("Glicko-2 wie im Beispiel der Beschreibung", () => {
  const now = rate({ rating: 1500, rd: 200, vol: .06 }, [{ rating: 1400, rd: 30, score: 1 }, { rating: 1550, rd: 100, score: 0 }, { rating: 1700, rd: 300, score: 0 }]);
  assert.ok(Math.abs(now.rating - 1464.05) < .02 && Math.abs(now.rd - 151.52) < .01 && Math.abs(now.vol - .059996) < 1e-5);
  assert.ok(rested(now, 70).rd > now.rd);
  assert.equal(rested(START, 9999).rd, 350);
});

test("Suchen: nur angemeldet, mit Kanal, nicht gegen sich selbst", async () => {
  assert.equal((await fetch(`${base}play/live`)).status, 401);
  const a = await player("Sucher");
  assert.equal((await seek(a)).error, "noStream");
  await a.listen();
  assert.equal(a.heard[0].type, "none");
  await a.listen(); // zweites Gerät
  assert.equal((await a.ask("POST", "play/seek", { avatar: "mond", v: 0 })).error, "update");
  await seek(a); await seek(a);
  clock += 6e4;
  accounts.tick();
  assert.equal(a.view, undefined);
  assert.equal((await a.ask("DELETE", "play/seek")).status, 200);
  const b = await player("Sucherin");
  await b.listen();
  await seek(b);
  accounts.tick();
  assert.equal(b.view, undefined); // a sucht nicht mehr
  b.stop.abort();
  await until(() => { accounts.tick(); return true; });
});

test("Eine ganze Partie", async () => {
  const [a, b] = await pairUp("Ahorn", "Birke");
  assert.deepEqual([a.view.foe, b.view.foe], [{ name: "Birke", avatar: "mond" }, { name: "Ahorn", avatar: "mond" }]);
  assert.deepEqual(a.view.lots, b.view.lots.map(([x, y]) => [y, x]));
  assert.equal(firstDealer(a.view.lots.at(-1)), a.view.deals[0].start.dealer);
  assert.deepEqual(a.s.field, b.s.field);
  // Was nicht geht
  const [now, other] = turnOf(a, b);
  if (now.s.phase === "play") {
    const foreign = other.view.deals.at(-1).start.hands[0][0];
    for (const bad of [[foreign], [99], "x", null, true, [], {}]) assert.equal((await now.move(bad)).status, 400, JSON.stringify(bad));
    assert.equal((await other.move([foreign])).error, "stale");
    assert.equal((await now.move(now.wish(), 7)).error, "stale");
  }
  // Doppelt geschickt zählt einmal
  const wish = now.wish(), n = now.n;
  assert.equal((await now.move(wish, n)).status, 200);
  assert.equal((await now.move(wish, n)).status, 200);
  await until(() => a.n > n && b.n > n);
  assert.equal(a.n, n + 1);
  // Kanal weg und wieder da: Es kommt nur, was fehlt
  await playOn(a, b, 3);
  a.stop.abort();
  await until(() => true);
  const had = a.n;
  if (b.s.turn === 0) await b.move();
  await a.listen(`?match=${a.view.id}&after=${had}`);
  await until(() => a.n === b.n && a.heard.at(-1).type === "status");
  // Zuschauen: nichts aus der laufenden Runde
  const open = async (k) => (await fetch(`${base}watch/round?id=${a.view.id}&k=${k}`)).json(), k = a.s.round - 1;
  assert.deepEqual(await open(k), { wait: true });
  await playOn(a, b);
  assert.deepEqual(a.over.scores, [...b.over.scores].reverse());
  const sign = Math.sign(a.over.scores[0] - a.over.scores[1]);
  assert.deepEqual([a.over.outcome, b.over.outcome], [["lost", "won"], ["tied", "tied"], ["won", "lost"]][sign + 1]);
  assert.equal(a.over.reason, "played");
  // Die Aufzeichnung lässt sich ansehen
  for (const p of [a, b]) {
    const { record } = p.over, rounds = positions({ rules }, record);
    assert.equal(rounds.length, 6);
    assert.deepEqual(rounds.at(-1).at(-1).s.scores, p.over.scores);
    assert.equal(resultOf(record), Math.sign(p.over.scores[0] - p.over.scores[1]));
  }
  const shown = await open(5);
  assert.equal(shown.moves.length, shown.ms.length);
  assert.equal((await open(6)).over.reason, "played");
  // Bilanz, Spielstärke, einmal abholen
  const count = { won: 0, lost: 0, tied: 0, [a.over.outcome]: 1 };
  assert.deepEqual(a.over.versus, count);
  assert.deepEqual((await a.ask("GET", "play/foes")).foes, [{ name: "Birke", ...count }]);
  const rating = (name) => row("SELECT rating FROM players JOIN accounts ON id = account WHERE name = ?", name).rating;
  assert.ok(sign ? Math.sign(rating("Ahorn") - rating("Birke")) === sign : rating("Ahorn") === rating("Birke"));
  const { results, match } = await a.ask("GET", "play");
  assert.equal(match, null);
  assert.equal(results[0].id, a.view.id);
  assert.equal((await a.ask("POST", "play/claim", { match: a.view.id })).first, true);
  assert.equal((await a.ask("POST", "play/claim", { match: a.view.id })).first, false);
  assert.equal((await b.ask("GET", "play")).results.length, 1);
  assert.equal(row("SELECT count(*) AS n FROM games").n, 0);
});

test("Bedenkzeit, weg und wieder da", async () => {
  const [a, b] = await pairUp("Esche", "Fichte"), [now, other] = turnOf(a, b), n = now.n;
  clock += 7e4;
  accounts.tick();
  await new Promise((go) => setTimeout(go, 50));
  assert.equal(now.n, n); // am Anfang ist mehr Zeit
  clock += 3e4;
  accounts.tick();
  await until(() => a.n === n + 1 && b.n === n + 1, "Zug des Bots");
  assert.equal(now.heard.at(-1).auto, true);
  // Verbindung weg: nach 45 Sekunden übernimmt der Bot
  const [gone, stays] = turnOf(a, b);
  gone.stop.abort();
  await new Promise((go) => setTimeout(go, 50));
  clock += 3e4;
  accounts.tick();
  assert.deepEqual(stays.away ?? [false, false], [false, false]);
  clock += 1.6e4;
  const before = stays.n;
  accounts.tick();
  await until(() => stays.away?.[1], "weg");
  clock += 2000;
  accounts.tick();
  await until(() => stays.n > before, "Bot zieht für den, der weg ist");
  // Wieder da
  await gone.listen(`?match=${gone.view.id}&after=${gone.n}`);
  await until(() => stays.away[1] === false && gone.n === stays.n, "zurück");
  // Beide weg: Es steht still und verfällt
  a.stop.abort(); b.stop.abort();
  await new Promise((go) => setTimeout(go, 50));
  clock += 4.6e4;
  accounts.tick();
  const steps = JSON.parse(row("SELECT data FROM games").data).steps.length;
  for (let i = 0; i < 5; i++) { clock += 6e4; accounts.tick(); }
  await new Promise((go) => setTimeout(go, 80));
  assert.equal(JSON.parse(row("SELECT data FROM games").data).steps.length, steps);
  clock += 6e5;
  accounts.tick();
  assert.equal((await a.ask("GET", "play")).match, null);
  assert.deepEqual((await a.ask("GET", "play")).results, []);
  assert.deepEqual((await b.ask("GET", "play/foes")).foes, []);
});

test("Wer geht, verliert; wer bleibt, muss den Bot schlagen", async () => {
  const [a, b] = await pairUp("Ginster", "Hasel");
  await playOn(a, b, 4);
  b.stop.abort();
  await new Promise((go) => setTimeout(go, 50));
  clock += 4.6e4;
  accounts.tick();
  while (!a.over) {
    const n = a.n;
    if (a.s.turn === 0) await a.move();
    else { clock += 3e4; accounts.tick(); }
    await until(() => a.n > n || a.over, "Zug");
    await until(() => a.over || a.s.phase !== "roundEnd", "nächste Runde");
  }
  assert.equal(a.over.outcome, a.over.scores[0] > a.over.scores[1] ? "won" : "none");
  const [late] = (await b.ask("GET", "play")).results;
  assert.equal(late.outcome, "lost");
  assert.equal(late.record.played.length, 6);
  assert.deepEqual((await b.ask("GET", "play/foes")).foes, [{ name: "Ginster", won: 0, lost: 1, tied: 0 }]);
});

test("Aufgeben, Sprüche, Neustart, Konto löschen", async () => {
  const [a, b] = await pairUp("Iris", "Jasmin");
  assert.equal((await a.ask("POST", "play/emote", { match: a.view.id, id: "glueck" })).status, 200);
  assert.equal((await a.ask("POST", "play/emote", { match: a.view.id, id: "gut" })).error, "tooMany");
  assert.equal((await a.ask("POST", "play/emote", { match: a.view.id, id: "du Depp" })).status, 400);
  await until(() => b.heard.some((e) => e.type === "emote" && e.who === 1 && e.id === "glueck"));
  await playOn(a, b, 5);
  // Der Dienst startet neu, die Partie geht weiter
  const n = a.n;
  accounts.hangUp(); accounts.close();
  start();
  await a.listen(`?match=${a.view.id}&after=${n}`);
  await b.listen(); // die App neu geladen: der ganze Stand der Runde
  assert.equal(b.n, n);
  assert.deepEqual([b.s.field, b.s.turn], [a.s.field, 1 - a.s.turn]);
  await playOn(a, b, 2);
  assert.equal((await a.ask("GET", "play")).match.foe.name, "Jasmin");
  await b.ask("DELETE", "account", {});
  await until(() => a.over, "Sieg");
  assert.deepEqual([a.over.outcome, a.over.reason, a.over.by], ["won", "resigned", 1]);
  assert.deepEqual((await a.ask("GET", "play/foes")).foes, []); // mit dem Konto verschwindet auch die Bilanz
  assert.equal((await (await fetch(`${base}watch?not=`)).json()).match?.id === a.view.id, false);
});

test("Ähnlich Starke zuerst", async () => {
  const people = await Promise.all(["Kiefer", "Linde", "Mispel"].map(player)), db = new DatabaseSync(join(folder, "konten.db"));
  for (const [i, rating] of [1200, 2000, 2050].entries()) db.prepare("INSERT INTO players SELECT id, ?, 60, 0.06, ? FROM accounts WHERE name = ?").run(rating, Math.floor(clock / 864e5), people[i].name);
  db.close();
  for (const p of people) await p.listen();
  for (const p of people.slice(0, 2)) await seek(p);
  accounts.tick();
  assert.equal(people[0].view, undefined);
  await seek(people[2]);
  await until(() => people[1].view && people[2].view, "die beiden Starken");
  assert.equal(people[0].view, undefined);
  const late = await player("Nelke");
  await late.listen();
  await seek(late);
  clock += 2e4;
  accounts.tick();
  await until(() => people[0].view, "nach einer Weile ist es egal");
});
