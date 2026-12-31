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
import * as hachihachi from "../../js/hachihachi-engine.js";
import { CLASSIC, NINTENDO } from "../../js/hachihachi-values.js";
import * as koikoi from "../../js/koikoi-engine.js";
import { positions, resultOf } from "../../js/record.js";
import { openAccounts } from "./konten.mjs";
import { rate, rested, START } from "./glicko.mjs";
import { GAMES as TABLES, anyMove, needed } from "./spiele.mjs";

let folder, accounts, server, base, clock = Date.UTC(2026, 11, 28, 12), ip = 0;
const start = () => { accounts = openAccounts({ folder, now: () => clock, cost: { N: 1024, r: 8, p: 1 } }); };
before(async () => {
  folder = mkdtempSync(join(tmpdir(), "partien-"));
  start();
  server = createServer((req, res) => accounts.handle(req, res));
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  base = `http://127.0.0.1:${server.address().port}/api/`;
});
after(() => { accounts.hangUp(); server.close(); server.closeAllConnections(); accounts.close(); rmSync(folder, { recursive: true }); });
const until = async (ok, what = "") => { for (let i = 0; i < 1000; i++) { if (ok()) return; for (const p of everyone) if (p.broken) throw p.broken; await new Promise((go) => setTimeout(go, 5)); } throw new Error(`kam nicht: ${what}`); };

const everyone = [], GAMES = { koikoi: { rules: { ...koikoi, play }, set: koikoi.NINTENDO }, hachihachi: { rules: hachihachi, set: NINTENDO } };
// Ein Besucher: Anfragen, der offene Kanal und der Stand, wie ihn die App führt
function visitor(name) {
  const address = `10.1.0.${++ip}`, self = { name, heard: [], cookie: "" };
  const head = () => ({ "Content-Type": "application/json", "X-Forwarded-For": address, Cookie: self.cookie });
  self.ask = async (method, path, value) => {
    const res = await fetch(base + path, { method, body: value && JSON.stringify(value), headers: head() });
    self.cookie = res.headers.get("set-cookie")?.split(";")[0] || self.cookie;
    return { status: res.status, ...await res.json() };
  };
  self.listen = async (query = "?friends=3") => {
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
    if (e.type === "status") Object.assign(self, { away: e.away, quit: e.quit });
    if (e.type === "room") self.room = e;
    if (e.type === "again") self.again = e;
  };
  self.deal = ({ k, start: s }) => {
    self.s = Object.assign(fillIn(s), { rules: self.view.rules, rounds: self.view.rounds });
    assert.equal(s.round, k + 1);
    const shown = (s.handYaku || []).flat().flatMap((y) => y.cards); // Kombinationen auf der Hand liegen offen
    if (s.phase !== "roundEnd") assert.deepEqual([...s.hands.slice(1).flat(), ...s.deck].filter((c) => c !== null && !shown.includes(c)), [], "verdeckte Karten verraten");
    if (s.phase === "hands") GAMES[self.view.game].rules.begin(self.s);
  };
  self.step = (e) => {
    assert.equal(e.n, self.n++);
    assert.equal(self.s.turn, e.who);
    follow(GAMES[self.view.game].rules, self.s, e);
    assert.equal(self.s.phase === "roundEnd", !!e.full);
    if (e.full) self.s.hands.forEach((hand, q) => assert.equal(leftOf(self.s, e.full.hands[q]).length, hand.length));
    for (const d of e.deals) { self.last = self.s; self.deal(d); }
  };
  // Irgendein gültiger Zug
  self.wish = () => {
    const { s } = self;
    if (s.phase === "decide") return Math.random() < .3;
    if (s.phase === "play" && s.goneOn?.[0] && Math.random() < .3) return "half";
    if (s.phase === "pick") return matches(s.field, s.drawn)[0];
    const card = s.hands[0][Math.floor(Math.random() * s.hands[0].length)], [target] = matches(s.field, card);
    return target === undefined ? [card] : [card, target];
  };
  self.move = (move = self.wish(), n = self.n) => self.ask("POST", "play/move", { match: self.view.id, n, move });
  everyone.push(self);
  return self;
}
// … und einer mit Konto
async function player(name) {
  const self = visitor(name);
  assert.equal((await self.ask("POST", "account", { name, password: "drei rote Schleifen" })).status, 200);
  return self;
}
const seek = (p, game = "koikoi") => p.ask("POST", "play/seek", { game, avatar: "mond", v: 1 });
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
  assert.deepEqual(await a.ask("DELETE", "play/seek"), { status: 200, match: false });
  const b = await player("Sucherin");
  await b.listen();
  await seek(b);
  accounts.tick();
  assert.equal(b.view, undefined); // a sucht nicht mehr
  b.stop.abort();
  await until(() => { accounts.tick(); return true; });
});

test("Koi-Koi sucht nur, wer die Regeln vom Server nimmt; Apps vor Version 292 sollen sich aktualisieren", async () => {
  const old = await player("Altmodisch");
  await old.listen("");
  const { status, error } = await seek(old);
  assert.deepEqual([status, error], [409, "update"]);
  old.stop.abort();
  // Hachi-Hachi rechnet seit Version 392 in jeder Runde die Kartenpunkte ab, das kennt eine ältere App nicht. Koi-Koi kann sie weiter spielen
  const recent = await player("Vorgestern");
  await recent.listen("?friends=2");
  const answer = await seek(recent, "hachihachi");
  assert.deepEqual([answer.status, answer.error], [409, "update"]);
  assert.equal((await seek(recent)).status, 200);
  assert.equal((await recent.ask("DELETE", "play/seek")).status, 200);
  recent.stop.abort();
});

test("Eine ganze Partie", async () => {
  const [a, b] = await pairUp("Ahorn", "Birke");
  assert.deepEqual([a.view.foes, b.view.foes], [[{ name: "Birke", avatar: "mond" }], [{ name: "Ahorn", avatar: "mond" }]]);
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
  await a.listen(`?friends=1&match=${a.view.id}&after=${had}`);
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
    const { record } = p.over, rounds = positions(GAMES.koikoi, record);
    assert.equal(rounds.length, 6);
    assert.deepEqual(rounds.at(-1).at(-1).s.scores, p.over.scores);
    assert.equal(resultOf(record), Math.sign(p.over.scores[0] - p.over.scores[1]));
  }
  const shown = await open(5);
  assert.equal(shown.moves.length, shown.ms.length);
  assert.equal((await open(6)).over.reason, "played");
  // Bilanz, Spielstärke, einmal abholen
  const count = { won: 0, lost: 0, tied: 0, [a.over.outcome]: 1 };
  assert.deepEqual(a.over.versus, [count]);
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
  await gone.listen(`?friends=1&match=${gone.view.id}&after=${gone.n}`);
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
  await a.listen(`?friends=1&match=${a.view.id}&after=${n}`);
  await b.listen(); // die App neu geladen: der ganze Stand der Runde
  assert.equal(b.n, n);
  assert.deepEqual([b.s.field, b.s.turn], [a.s.field, 1 - a.s.turn]);
  await playOn(a, b, 2);
  assert.equal((await a.ask("GET", "play")).match.foes[0].name, "Jasmin");
  await b.ask("DELETE", "account", {});
  await until(() => a.over, "Sieg");
  assert.deepEqual([a.over.outcome, a.over.reason, a.over.quit], ["won", "resigned", [false, true]]);
  assert.deepEqual((await a.ask("GET", "play/foes")).foes, []); // mit dem Konto verschwindet auch die Bilanz
  assert.equal((await (await fetch(`${base}watch?not=`)).json()).match?.id === a.view.id, false);
});

test("Ähnlich Starke zuerst", async () => {
  const people = await Promise.all(["Kiefer", "Linde", "Mispel"].map(player)), db = new DatabaseSync(join(folder, "konten.db"));
  for (const [i, rating] of [1200, 2000, 2050].entries()) db.prepare("INSERT INTO players SELECT id, 'koikoi', ?, 60, 0.06, ? FROM accounts WHERE name = ?").run(rating, Math.floor(clock / 864e5), people[i].name);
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

test("Wer jemanden meidet, trifft ihn nicht mehr", async () => {
  const [a, b] = await pairUp("Zeder", "Zypresse");
  assert.equal((await a.ask("POST", "play/avoid", { name: "Kiefer", on: true })).status, 404); // nie gegeneinander gespielt
  assert.equal((await a.ask("POST", "play/avoid", { name: "Zeder", on: true })).status, 404);
  assert.deepEqual((await a.ask("POST", "play/avoid", { name: "Zypresse", on: true })).avoided, ["Zypresse"]); // schon während der Partie
  await b.ask("POST", "play/leave", { match: b.view.id });
  await until(() => a.over && b.over, "Ende");
  assert.deepEqual((await a.ask("GET", "play/foes")).avoided, ["Zypresse"]);
  assert.deepEqual((await b.ask("GET", "play/foes")).avoided, []); // der andere erfährt nichts
  const first = [a.view.id, b.view.id];
  await seek(a); await seek(b);
  clock += 3e5;
  accounts.tick();
  await new Promise((go) => setTimeout(go, 50));
  assert.deepEqual([a.view.id, b.view.id], first);
  // Auch die Zahl der Suchenden verrät es nicht: Beide sehen niemanden
  for (const p of [a, b]) assert.deepEqual(p.heard.at(-1), { type: "queue", there: 1, others: { koikoi: 0, hachihachi: 0 } });
  assert.ok(![...a.heard, ...b.heard].some((e) => e.others?.koikoi));
  // Zu dritt auch nicht, und keiner der beiden hört, dass „schon jemand da ist“
  await seek(a, "hachihachi"); await seek(b, "hachihachi");
  const c = await player("Zitterpappel");
  await c.listen(); await seek(c, "hachihachi");
  clock += 1.3e4;
  accounts.tick();
  await until(() => c.view, "eine Partie mit einer Figur");
  assert.equal(c.view.foes.filter((f) => f.bot).length, 1);
  assert.equal([a, b].filter((p) => p.view.id === c.view.id).length, 1);
  await a.ask("DELETE", "play/seek"); await b.ask("DELETE", "play/seek");
  for (const p of [a, b, c]) await p.ask("POST", "play/leave", {});
  // Wieder erlaubt
  assert.deepEqual((await a.ask("POST", "play/avoid", { name: "zypresse", on: false })).avoided, []);
  await seek(a); await seek(b);
  clock += 2e4; // nach dem Aufgeben sind sie verschieden stark
  accounts.tick();
  await until(() => a.view.game === "koikoi" && a.view.id === b.view.id && a.view.id !== first[0], "wieder gegeneinander");
  // Umbenannt: Der neue Name gilt auch am Tisch
  accounts.rename("Zypresse", "Zypresse2");
  assert.equal((await a.ask("GET", "play")).match.foes[0].name, "Zypresse2");
  await a.ask("POST", "play/leave", {});
});

test("Versagt ein Bot, geht die Partie trotzdem weiter", async () => {
  const [a, b] = await pairUp("Aloe", "Agave"), log = console.error, { bot } = TABLES.koikoi, said = [];
  console.error = (...what) => said.push(what[0]);
  try {
    // Die KI wirft einen Fehler: Dann wird irgendetwas Erlaubtes gespielt
    TABLES.koikoi.bot = () => { throw new Error("Probe"); };
    const [gone, stays] = turnOf(a, b);
    gone.stop.abort();
    await new Promise((go) => setTimeout(go, 50));
    clock += 4.6e4; accounts.tick();
    await until(() => stays.away?.[1], "weg");
    for (let i = 0; i < 3; i++) {
      const n = stays.n;
      if (stays.s.turn === 0) await stays.move(); else { clock += 5000; accounts.tick(); }
      await until(() => stays.n > n, "Zug trotz Fehler");
    }
    assert.ok(said.includes("Bot:"));
    // Auch der geht nicht: Die Partie wird abgebrochen, statt ewig zu hängen
    const { engine } = TABLES.koikoi;
    TABLES.koikoi.engine = { ...engine, play() { throw new Error("Probe"); }, pick() { throw new Error("Probe"); }, decide() { throw new Error("Probe"); } };
    while (!stays.over) { clock += 5e4; accounts.tick(); await new Promise((go) => setTimeout(go, 20)); }
    TABLES.koikoi.engine = engine;
    assert.deepEqual([stays.over.outcome, stays.over.reason], ["none", "void"]);
    assert.equal(row("SELECT count(*) AS n FROM games").n, 0);
  } finally { console.error = log; TABLES.koikoi.bot = bot; }
});

test("Irgendein erlaubter Zug führt immer bis ans Ende", () => {
  for (const { engine, create } of Object.values(TABLES)) for (let i = 0; i < 40; i++) {
    const s = create(0);
    for (let n = 0; s.phase !== "matchEnd"; n++) {
      assert.ok(n < 2000);
      if (s.phase === "hands") engine.begin(s);
      else if (s.phase === "roundEnd") engine.nextRound(s);
      else {
        const move = anyMove(s);
        if (s.phase === "play") { engine.play(s, move[0], move[1] ?? null); engine.draw(s); }
        else if (s.phase === "pick") engine.pick(s, move);
        else engine.decide(s, move);
      }
    }
  }
});

// Hachi-Hachi: alle spielen, bis die Partie zu Ende ist; Bots ziehen, wenn die Uhr weitergeht
async function playAll(people, n = Infinity) {
  for (; n > 0 && people.some((p) => !p.over); n--) {
    const here = people.filter((p) => !p.over), at = here[0].n, mover = here.find((p) => p.s.turn === 0);
    clock += 2000;
    if (mover) { const wish = mover.wish(), res = await mover.move(wish); assert.equal(res.status, 200, JSON.stringify([wish, mover.s.phase, res])); } else { clock += 2e4; accounts.tick(); }
    await until(() => here.every((p) => p.over || (p.n > at && p.s.phase !== "roundEnd")), "Zug bei allen");
  }
}
const sameTable = (people) => {
  const [a, ...others] = people;
  for (const p of others) assert.deepEqual([[...p.s.field].sort(), p.s.factor, p.s.round], [[...a.s.field].sort(), a.s.factor, a.s.round]);
};

test("Hachi-Hachi zu dritt", async () => {
  const people = await Promise.all(["Olive", "Pappel", "Quitte"].map(player)), [a, b, c] = people;
  for (const p of people) await p.listen();
  await seek(a, "hachihachi"); await seek(b, "hachihachi");
  assert.equal(a.view, undefined);
  await until(() => a.heard.at(-1).there === 2 && b.heard.at(-1).there === 2, "zwei sind da");
  const alone = await player("Robinie"); // Koi-Koi sucht für sich
  await alone.listen(); await seek(alone);
  // Alle sehen, wie viele sonst noch suchen, auch für das andere Spiel; zu zweit fehlt nie ein dritter
  const last = (p) => p.heard.at(-1), all = [a, b, alone];
  await until(() => last(a).others.koikoi === 1, "noch jemand sucht");
  assert.deepEqual(all.map((p) => [last(p).there, last(p).others]), [[2, { koikoi: 1, hachihachi: 1 }], [2, { koikoi: 1, hachihachi: 1 }], [1, { koikoi: 0, hachihachi: 2 }]]);
  await seek(c, "hachihachi");
  await until(() => people.every((p) => p.view), "Partie");
  await until(() => last(alone).others?.hachihachi === 0, "niemand sucht mehr");
  assert.equal(alone.view, undefined);
  await alone.ask("DELETE", "play/seek");
  // Jeder sieht die anderen in der Reihenfolge, in der gespielt wird
  for (const p of people) {
    const [next, last] = p.view.foes.map((f) => people.find((x) => x.name === f.name));
    assert.deepEqual([next.view.foes[1].name, last.view.foes[0].name], [p.name, p.name]);
    assert.deepEqual(p.view.lots.map(([, x]) => x), next.view.lots.map(([x]) => x));
    assert.equal((p.s.turn + 2) % 3, next.s.turn);
  }
  await playAll(people, 9);
  sameTable(people);
  assert.equal((await (await fetch(`${base}watch?not=&game=hachihachi&friends=3`)).json()).match?.id === a.view.id, a.s.round > 1);
  await playAll(people);
  for (const p of people) {
    const { scores, record, outcome, foes, versus } = p.over, most = Math.max(...scores.slice(1));
    assert.equal(scores.reduce((x, y) => x + y), 0);
    assert.equal(outcome, scores[0] > most ? "won" : scores[0] < most ? "lost" : "tied");
    assert.deepEqual(record.people, foes);
    assert.deepEqual(positions(GAMES.hachihachi, record).at(-1).at(-1).s.scores, scores);
    versus.forEach((v, i) => assert.deepEqual(v, { won: 0, lost: 0, tied: 0, [["lost", "tied", "won"][Math.sign(scores[0] - scores[i + 1]) + 1]]: 1 }));
  }
  assert.equal((await a.ask("GET", "play/foes?game=hachihachi")).foes.length, 2);
  assert.equal((await a.ask("GET", "play/foes?game=koikoi")).foes.length, 0);
  for (const known of ["", "&friends=2"]) assert.notEqual((await (await fetch(`${base}watch?not=&game=hachihachi${known}`)).json()).match?.game, "hachihachi"); // eine ältere App rechnete anders
  const { match } = await (await fetch(`${base}watch?not=&game=hachihachi&friends=3`)).json();
  assert.deepEqual([match.game, match.players.length], ["hachihachi", 3]);
  const { over } = await (await fetch(`${base}watch/round?id=${match.id}&k=6`)).json();
  assert.equal(over.scores[over.winner], Math.max(...over.scores));
});

test("Hachi-Hachi zu zweit mit einer Figur; einer gibt auf", async () => {
  const people = await Promise.all(["Schlehe", "Tanne"].map(player)), [a, b] = people;
  for (const p of people) { await p.listen(); await seek(p, "hachihachi"); }
  clock += 5000; accounts.tick();
  assert.equal(a.view, undefined);
  clock += 8000; accounts.tick();
  await until(() => a.view && b.view, "Partie");
  assert.equal(a.view.foes.filter((f) => f.bot).length, 1);
  await playAll(people, 12);
  sameTable(people);
  await b.ask("POST", "play/leave", { match: b.view.id });
  await until(() => a.over && b.over, "Ende");
  assert.deepEqual([a.over.outcome, a.over.reason, b.over.outcome, b.over.reason], ["won", "resigned", "lost", "resigned"]);
  const at = b.over.foes.findIndex((f) => f.name === "Schlehe");
  assert.equal(b.over.versus[at].lost, 1);
  assert.equal(b.over.versus[1 - at], null);
});

test("Hachi-Hachi: Zwei spielen weiter, wenn der dritte aufgibt", async () => {
  const people = await Promise.all(["Ulme", "Vogelbeere", "Weide"].map(player)), [a, b, c] = people;
  for (const p of people) { await p.listen(); await seek(p, "hachihachi"); }
  await until(() => people.every((p) => p.view), "Partie");
  await playAll(people, 5);
  await c.ask("POST", "play/leave", { match: c.view.id });
  await until(() => c.over && a.quit?.includes(true) && b.quit?.includes(true), "aufgegeben");
  assert.deepEqual([c.over.outcome, a.over, b.over], ["lost", null, null]);
  assert.equal((await c.ask("GET", "play")).match, null);
  assert.equal((await c.move(true)).error, "stale");
  await seek(c); // kann gleich etwas anderes spielen
  await c.ask("DELETE", "play/seek");
  // Neustart mittendrin
  accounts.hangUp(); accounts.close(); start();
  await a.listen(`?friends=3&match=${a.view.id}&after=${a.n}`); await b.listen();
  await playAll([a, b]);
  const sat = a.over.foes.findIndex((f) => f.name === "Weide"), theirs = a.over.scores[sat + 1], other = a.over.scores[2 - sat];
  assert.equal(a.over.outcome, a.over.scores[0] > Math.max(theirs, other) ? "won" : other > a.over.scores[0] ? "lost" : "none");
  assert.deepEqual(a.over.versus[sat], { won: Number(a.over.scores[0] > theirs), lost: 0, tied: 0 });
  assert.equal(row("SELECT count(*) AS n FROM games").n, 0);
});

/* ---------- Einladungen und Revanche ---------- */
const pause = () => new Promise((go) => setTimeout(go, 50));
const HOUSE = { ...koikoi.NINTENDO, rain: true, instant: false, once: true };
// Lädt ein und wartet; liefert den Code
async function invite(host, value = {}) {
  const { code, status } = await host.ask("POST", "play/room", { game: "koikoi", rules: HOUSE, rounds: 3, avatar: "mond", ...value });
  assert.equal(status, 200);
  await host.listen(`?friends=3&room=${code}`);
  return code;
}
async function accept(p, code, name = p.name) {
  const answer = await p.ask("POST", "play/room/join", { code, name, avatar: "reh", friends: 3 });
  assert.equal(answer.status, 200, JSON.stringify(answer));
  await p.listen(`?friends=3&room=${code}`);
}

test("Einladung: mit eigenen Regeln gegen einen Gast ohne Konto", async () => {
  const a = await player("Gastgeber"), b = visitor("Fred"), code = await invite(a);
  assert.match(code, /^[2-9A-HJKMNP-Z]{6}$/);
  assert.deepEqual([a.room.host, a.room.people], [true, [{ name: "Gastgeber", avatar: "mond", there: true, me: true }]]);
  // Was der andere sieht, bevor er annimmt; der Code geht auch klein geschrieben
  const seen = await b.ask("GET", `play/room?code=${code.toLowerCase()}`);
  assert.deepEqual([seen.host.name, seen.rules, seen.rounds, seen.mine, seen.full], ["Gastgeber", HOUSE, 3, false, false]);
  for (const path of ["play", "play/foes"]) assert.equal((await b.ask("GET", path)).status, 401); // noch ist er niemand
  assert.equal((await b.ask("POST", "play/room", { game: "koikoi" })).status, 401); // einladen nur mit Konto
  for (const [name, error] of [["x".repeat(21), "guestBad"], ["<b>", "guestBad"], ["Hitler", "nameNo"], ["Admin", "nameNo"]]) assert.equal((await b.ask("POST", "play/room/join", { code, name })).error, error, name);
  await accept(b, code, "  Fred  Feuer ");
  await until(() => a.view && b.view, "Partie");
  assert.deepEqual([a.view.friends, a.view.rules, a.view.rounds], [true, HOUSE, 3]);
  assert.deepEqual([a.view.foes, b.view.foes], [[{ name: "Fred Feuer", avatar: "reh", guest: true }], [{ name: "Gastgeber", avatar: "mond" }]]);
  assert.deepEqual([a.view.versus, b.view.versus], [[null], [null]]);
  assert.equal(row("SELECT count(*) AS n FROM rooms").n, 0); // verbraucht
  assert.equal((await b.ask("GET", `play/room?code=${code}`)).error, "roomGone");
  assert.ok(a.view.clock.ms > 1e5); // unter Freunden ist mehr Zeit
  // Niemand schaut zu, und eine ältere App, die eigene Regeln nicht kennt, erfährt davon nichts
  assert.notEqual((await (await fetch(`${base}watch?not=`)).json()).match?.id, a.view.id);
  assert.equal((await fetch(`${base}watch/round?id=${a.view.id}&k=0`)).status, 404);
  assert.equal((await a.ask("GET", "play")).match, null);
  assert.equal((await a.ask("GET", "play?friends=1")).match.id, a.view.id);
  await playOn(a, b, 4);
  // Neustart: Der Gast ist noch derselbe
  accounts.hangUp(); accounts.close(); start();
  await a.listen(`?friends=1&match=${a.view.id}&after=${a.n}`); await b.listen("?friends=1");
  assert.deepEqual(b.s.field, a.s.field);
  await playOn(a, b);
  assert.equal(a.over.friends, true);
  assert.deepEqual(a.over.record.rules, HOUSE);
  assert.equal(positions(GAMES.koikoi, a.over.record).length, 3);
  assert.deepEqual(positions(GAMES.koikoi, b.over.record).at(-1).at(-1).s.scores, b.over.scores);
  // Keine Spielstärke, keine Bilanz; jeder zählt sein Ergebnis einmal
  assert.equal(row("SELECT count(*) AS n FROM players JOIN accounts ON id = account WHERE name = ?", "Gastgeber").n, 0);
  assert.deepEqual((await a.ask("GET", "play/foes")).foes, []);
  for (const p of [a, b]) {
    assert.deepEqual((await p.ask("GET", "play?friends=1")).results.map((r) => r.id), [a.view.id]);
    for (const first of [true, false]) assert.equal((await p.ask("POST", "play/claim", { match: a.view.id })).first, first);
    assert.deepEqual((await p.ask("GET", "play?friends=1")).results, []);
  }
  for (const [method, path] of [["GET", "play/foes"], ["GET", "state?rev=0"], ["GET", "matches"], ["DELETE", "account"]]) assert.equal((await b.ask(method, path, method === "GET" ? undefined : {})).status, 401, path); // ein Gast darf nur spielen
  assert.equal((await b.ask("POST", "play/seek", { game: "koikoi", v: 1 })).status, 401);
});

test("Einladung mit einer Regel, die ältere Apps nicht kennen: Sie erfahren nichts davon, sonst rechneten sie anders als der Server", async () => {
  const rules = { ...HOUSE, rain: "poet" }, a = await player("Neueste"), b = visitor("Neuer"), old = visitor("Alter"), code = await invite(a, { rules });
  assert.deepEqual(a.room.rules, rules);
  assert.equal((await old.ask("GET", `play/room?code=${code}`)).error, "broken");
  assert.equal((await old.ask("POST", "play/room/join", { code, name: "Alter" })).error, "broken");
  // Dasselbe Konto hat auf einem zweiten Gerät noch die ältere App offen
  const second = Object.assign(visitor("Zweitgerät"), { cookie: a.cookie });
  await second.listen("?friends=1");
  assert.equal((await b.ask("GET", `play/room?code=${code}&friends=2`)).status, 200);
  await accept(b, code);
  await until(() => a.view && b.view, "Partie");
  await pause();
  assert.deepEqual([a.view.rules, second.heard[0].type, second.heard.some((e) => e.type === "match")], [rules, "none", false]);
  assert.deepEqual([(await a.ask("GET", "play?friends=1")).match, (await a.ask("GET", "play?friends=2")).match.id], [null, a.view.id]);
  await playOn(a, b);
  assert.deepEqual(positions(GAMES.koikoi, b.over.record).at(-1).at(-1).s.scores, b.over.scores);
});

test("Einladung: weg, zurück, zurückgezogen, abgelaufen, voll", async () => {
  const a = await player("Wirt"), b = visitor("Gast"), c = visitor("Dritter"), code = await invite(a, { rules: { sake: "ja", unsinn: true, rain: true }, rounds: 99 });
  assert.deepEqual([a.room.rules, a.room.rounds], [{ ...koikoi.NINTENDO, rain: true }, 3]); // Unsinn zählt nicht
  // Der Einladende verschickt gerade den Link: Erst wenn er zurück ist, geht es los
  a.stop.abort();
  await pause();
  await accept(b, code, "");
  await pause();
  assert.equal(b.view, undefined);
  assert.deepEqual(b.room.people.map((x) => [x.name, x.there, x.me]), [["Wirt", false, false], ["Gast", true, true]]);
  assert.equal((await c.ask("POST", "play/room/join", { code })).error, "roomFull");
  assert.deepEqual((await a.ask("GET", "play?friends=1")).room, { code, game: "koikoi", people: [{ name: "Gast", avatar: "reh" }] }); // die App sagt ihm, dass jemand wartet
  accounts.hangUp(); accounts.close(); start(); // auch ein Neustart ändert daran nichts
  await b.listen(`?friends=1&room=${code}`);
  await a.listen(`?friends=1&room=${code}`);
  await until(() => a.view && b.view, "Partie");
  await b.ask("POST", "play/leave", { match: a.view.id });
  await until(() => a.over && b.over, "Ende");
  // Eine neue zieht die alte zurück; ein Gast kann auch wieder aufstehen
  const old = await invite(a), next = await invite(a);
  assert.equal((await b.ask("GET", `play/room?code=${old}`)).error, "roomGone");
  a.stop.abort();
  await pause();
  await accept(b, next);
  await b.ask("DELETE", `play/room?code=${next}`);
  assert.deepEqual((await c.ask("GET", `play/room?code=${next}`)).others, []);
  await accept(c, next);
  await a.ask("DELETE", `play/room?code=${next}`);
  await until(() => c.room.gone, "zurückgezogen");
  // Nach einem Tag gilt sie nicht mehr
  const last = await invite(a);
  clock += 864e5;
  assert.equal((await c.ask("GET", `play/room?code=${last}`)).error, "roomGone");
  accounts.tick();
  await until(() => a.room.gone && a.room.code === last, "abgelaufen");
  assert.equal(row("SELECT count(*) AS n FROM rooms").n, 0);
  // Codes durchprobieren
  const thief = visitor("Dieb");
  for (let i = 0; i < 40; i++) assert.equal((await thief.ask("GET", `play/room?code=AAAAA${i % 8 + 2}`)).status, 404);
  assert.equal((await thief.ask("GET", `play/room?code=${last}`)).status, 429);
});

test("Einladung zu Hachi-Hachi: zu dritt, oder zu zweit mit einer Figur", async () => {
  const a = await player("Hausherrin"), b = await player("Freundin"), c = visitor("Freund"), rules = { ...NINTENDO, values: "kan", handBonus: true };
  let code = await invite(a, { game: "hachihachi", rules });
  await accept(b, code);
  await until(() => a.room.people.length === 2 && a.room.people[1].there, "eine ist da");
  assert.equal((await b.ask("POST", "play/room/start", { code })).status, 409); // nur wer einlädt
  await accept(c, code);
  await until(() => [a, b, c].every((p) => p.view), "Partie");
  assert.deepEqual(a.view.rules, rules);
  await playAll([a, b, c], 6);
  sameTable([a, b, c]);
  for (const p of [a, b]) await p.ask("POST", "play/leave", { match: a.view.id });
  await until(() => c.over && a.over, "Ende");
  // Die Bilanz gilt auch unter Freunden, wenn beide ein Konto haben
  assert.equal((await b.ask("GET", "play/foes?game=hachihachi")).foes.length, 0); // sie hat nach a aufgegeben, also zählt es zwischen den beiden nicht
  assert.equal((await a.ask("GET", "play/foes?game=hachihachi")).foes[0].name, "Freundin");
  for (const p of [a, b, c]) p.view = undefined;
  code = await invite(a, { game: "hachihachi" });
  assert.equal((await a.ask("POST", "play/room/start", { code })).status, 409);
  await accept(b, code);
  await until(() => a.room.people[1]?.there, "eine ist da");
  assert.equal((await a.ask("POST", "play/room/start", { code })).status, 200);
  await until(() => a.view && b.view, "Partie");
  assert.equal(a.view.foes.filter((f) => f.bot).length, 1);
  await a.ask("POST", "play/leave", {});
});

test("Hachi-Hachi mit einer App von vor Version 392: Die neue Abrechnung sieht sie nicht, ihre eigene Einladung spielen alle nach der alten", async () => {
  const { cards, ...before } = NINTENDO, a = await player("Neuling"), b = visitor("Altbau"), old = { avatar: "reh", name: "Altbau", friends: 2 };
  assert.equal(cards, true);
  const fresh = await invite(a, { game: "hachihachi", rules: NINTENDO });
  assert.equal((await b.ask("POST", "play/room/join", { ...old, code: fresh })).error, "update");
  a.stop.abort();
  const classic = await invite(a, { game: "hachihachi", rules: CLASSIC });
  assert.equal((await b.ask("GET", `play/room?code=${classic}&friends=2`)).status, 200); // daran hat sich nichts geändert
  a.stop.abort();
  // Zwei Drillinge zählen ohne bothHands nur noch einmal, auch mit den klassischen Werten: Das rechnete sie anders
  for (const [rules, level] of [[CLASSIC, 1], [before, 1], [{ ...CLASSIC, bothHands: false }, 3], [{ ...CLASSIC, values: "nintendo" }, 3], [NINTENDO, 3]]) assert.equal(needed(rules), level, JSON.stringify(rules));
  const code = await invite(a, { game: "hachihachi", rules: before });
  assert.equal((await b.ask("POST", "play/room/join", { ...old, code })).status, 200);
  await b.listen(`?friends=2&room=${code}`);
  await until(() => a.room.people[1]?.there, "er ist da");
  assert.equal((await a.ask("POST", "play/room/start", { code })).status, 200);
  await until(() => a.view && b.view, "Partie");
  assert.deepEqual([a.view.rules, b.view.rules], [before, before]);
  await playAll([a, b]);
  assert.deepEqual(positions(GAMES.hachihachi, a.over.record).at(-1).at(-1).s.scores, a.over.scores);
});

test("Revanche: dieselben Leute, dieselben Regeln", async () => {
  const a = await player("Rosa"), b = visitor("Bernd"), code = await invite(a);
  await accept(b, code);
  await until(() => a.view && b.view, "Partie");
  const first = a.view.id;
  await playOn(a, b);
  await until(() => a.again && b.again, "beide sind noch da");
  assert.deepEqual([a.again.there, a.again.wants], [[true, true], [false, false]]);
  await a.ask("POST", "play/again", { match: first });
  await until(() => b.again.wants[1], "b hört davon");
  await a.ask("POST", "play/again", { match: first, on: false }); // doch nicht
  await until(() => !b.again.wants[1], "zurückgenommen");
  await b.ask("POST", "play/again", { match: first });
  assert.equal(a.view.id, first);
  await a.ask("POST", "play/again", { match: first });
  await until(() => a.view.id !== first && a.view.id === b.view.id, "Revanche");
  assert.deepEqual([a.view.rules, a.view.rounds, a.view.friends], [HOUSE, 3, true]);
  // Einer geht: Der andere erfährt es
  const second = a.view.id;
  await b.ask("POST", "play/leave", { match: second });
  await until(() => a.over && a.again.match === second && a.again.there[1], "Ende");
  await a.ask("POST", "play/again", { match: second });
  b.stop.abort();
  await until(() => !a.again.there[1], "b ist gegangen");
  assert.equal((await a.ask("POST", "play/again", { match: "weg" })).status, 404);
});

test("Revanche gegen Unbekannte; wer den anderen meidet, wird nicht gefragt, und der erfährt nichts", async () => {
  const [a, b] = await pairUp("Tulpe", "Veilchen"), first = a.view.id;
  await b.ask("POST", "play/leave", { match: first });
  await until(() => a.again?.there[1] && b.again?.there[1], "Ende");
  await a.ask("POST", "play/again", { match: first });
  await b.ask("POST", "play/again", { match: first });
  await until(() => a.view.id !== first && b.view.id === a.view.id, "Revanche");
  assert.deepEqual([a.view.friends, a.view.rounds], [false, 6]);
  const second = a.view.id;
  await a.ask("POST", "play/leave", { match: second });
  await until(() => a.again.match === second && b.again.match === second, "Ende");
  await b.ask("POST", "play/avoid", { name: "Tulpe", on: true });
  await a.ask("POST", "play/again", { match: second });
  await pause();
  assert.deepEqual([b.again.wants, a.again.wants, a.again.there], [[false, false], [true, false], [true, true]]);
  await b.ask("POST", "play/again", { match: second });
  await pause();
  assert.equal(a.view.id, second);
  assert.deepEqual(a.again.wants, [true, false]);
  // Wer weitersucht, ist nicht mehr da
  await b.listen();
  b.stop.abort();
  accounts.tick();
});
