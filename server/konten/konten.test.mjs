// Prüft den Dienst für die Konten und das Zusammenführen der Spielstände: node --test server/konten/konten.test.mjs
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { DatabaseSync } from "node:sqlite";
import { KEEP, openAccounts } from "./konten.mjs";
import { improper } from "./namen.mjs";
import { merge, same } from "../../js/merge.js";

const DAY = 864e5;
let folder, accounts, server, base, clock = Date.UTC(2026, 11, 27, 12), ip = 0;
before(async () => {
  folder = mkdtempSync(join(tmpdir(), "konten-"));
  accounts = openAccounts({ folder, now: () => clock, cost: { N: 1024, r: 8, p: 1 } }); // sonst dauerte jede Anmeldung eine Viertelsekunde
  server = createServer(accounts.handle);
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  base = `http://127.0.0.1:${server.address().port}/api/`;
});
after(() => { server.close(); accounts.close(); rmSync(folder, { recursive: true }); });

// Ein Gerät mit eigener Adresse und eigenem Cookie
function device(address = `10.0.0.${++ip}`) {
  const self = { cookie: "", async ask(method, path, value, headers = {}) {
    const res = await fetch(base + path, { method, body: value && JSON.stringify(value), headers: { "Content-Type": "application/json", "X-Forwarded-For": address, ...(self.cookie && { Cookie: self.cookie }), ...headers } });
    const set = res.headers.get("set-cookie");
    if (set) { self.set = set; self.cookie = set.split(";")[0]; }
    return { status: res.status, ...await res.json() };
  } };
  return self;
}
const PASSWORD = "drei rote Schleifen";
async function signUp(name) { const d = device(); assert.equal((await d.ask("POST", "account", { name, password: PASSWORD })).status, 200); return d; }

test("Namen und Passwörter", async () => {
  const d = device();
  const tryIt = async (name, password = PASSWORD) => (await d.ask("POST", "account", { name, password })).error;
  for (const name of ["ab", "x".repeat(21), "Admin", "a b c", "-abc", "abc.", "аnna", "<b>x</b>", "", null, 5, "a\u0000bc"]) assert.equal(await tryIt(name), "nameBad", String(name));
  assert.equal(await tryIt("Kranich", "kurz"), "passwordShort");
  for (const easy of ["passwort", "12345678", "aaaaaaaaaa", "Kranich1", "sommer2026", "Winter2027", "Frühling2031!", "Passwort-2028", "december1999", "hanafuda2027"]) assert.equal(await tryIt(easy === "Kranich1" ? "kranich1" : "Kranich", easy), "passwordEasy");
  assert.equal(await tryIt("Kranich", "x1".repeat(101)), "passwordLong");
  assert.equal(await tryIt("Kranich"), undefined);
  for (const [i, fine] of ["sommerregen2027", "2027 im Winter am See", "winter20271"].entries()) assert.equal(await tryIt(`Reiher${i}`, fine), undefined, fine);
  for (const again of ["kranich", "ＫＲＡＮＩＣＨ", " Kranich "]) assert.equal(await tryIt(again), "nameTaken");
  assert.equal(await tryIt("桜太郎"), undefined);
});

test("Namen, die niemand sehen soll", async () => {
  // Achtung, hier stehen solche Wörter
  for (const name of ["Arschloch", "F1ck", "f.u.c.k", "FUUUCK", "xXHitlerXx", "Big_Cock", "MegaSex", "5ex", "Nazi88", "K-K-K", "チンポ", "マンコ", "ScheißeMann", "Admin1", "Adm1n", "hanafuda-support"]) assert.ok(improper(name), name);
  // Und nichts Harmloses, das zufällig so ähnlich aussieht
  for (const name of ["Marschall", "Barsch", "Yoshito", "Ashita", "Shiitake", "Hancock", "Essex", "Scunthorpe", "パチンコ", "Pachinko", "Peter88", "Hachi88", "Fagott", "Therapist", "Integer", "Ignazio", "Canal", "SaSa", "Kassandra", "Mississippi",
    "Adolf", "Spicy", "Raccoon", "Mongolei", "Fuchsschwanz", "桜太郎", "しねま"]) assert.ok(!improper(name), name);
  const d = device(), { status, error, why } = await d.ask("POST", "account", { name: "Arschloch", password: PASSWORD });
  assert.deepEqual([status, error, why], [400, "nameBad", "nameNo"]); // error verstehen auch ältere Apps
});

test("Umbenennen und sperren", async () => {
  const a = await signUp("Zikade"), b = await signUp("Libelle");
  assert.throws(() => accounts.rename("Niemand", "Falter"), /unknown/);
  assert.throws(() => accounts.rename("Zikade", "libelle"), /nameTaken/);
  assert.throws(() => accounts.rename("Zikade", "x"), /nameBad/);
  accounts.rename("zikade", "Zikade1");
  assert.equal((await a.ask("GET", "state?rev=0")).name, "Zikade1"); // bleibt angemeldet und erfährt es
  assert.equal((await device().ask("POST", "login", { name: "Zikade", password: PASSWORD })).error, "wrong");
  assert.equal((await device().ask("POST", "login", { name: "Zikade1", password: PASSWORD })).status, 200);
  accounts.rename("Zikade1", "ZIKADE1"); // nur anders geschrieben
  accounts.ban("Libelle"); accounts.ban("Libelle");
  const { status, error, why } = await b.ask("POST", "play/seek", { game: "koikoi", avatar: "mond", v: 1 });
  assert.deepEqual([status, error, why], [403, "broken", "banned"]);
  assert.equal((await b.ask("GET", "state?rev=0")).status, 200); // alles andere geht weiter
  accounts.unban("Libelle");
  assert.equal((await b.ask("POST", "play/seek", { game: "koikoi", avatar: "mond", v: 1 })).error, "noStream");
});

test("Anmelden, abmelden, neues Passwort", async () => {
  const a = await signUp("Fuchs"), b = device(), c = device();
  assert.match(a.set, /^__Host-hanafuda=[\w-]{43}; Path=\/; Max-Age=\d+; Secure; HttpOnly; SameSite=Strict$/);
  assert.equal((await b.ask("GET", "state?rev=0")).status, 401);
  assert.equal((await b.ask("POST", "login", { name: "Fuchs", password: "falsch falsch" })).error, "wrong");
  assert.equal((await b.ask("POST", "login", { name: "Niemand", password: PASSWORD })).error, "wrong");
  assert.equal((await b.ask("POST", "login", { name: "fuchs", password: PASSWORD })).name, "Fuchs");
  await c.ask("POST", "login", { name: "Fuchs", password: PASSWORD });
  assert.equal((await b.ask("POST", "password", { password: "vier blaue Schleifen" })).status, 200);
  assert.equal((await b.ask("GET", "state?rev=0")).status, 200); // dieses bleibt
  assert.equal((await a.ask("GET", "state?rev=0")).status, 401);
  assert.equal((await c.ask("GET", "state?rev=0")).status, 401);
  assert.equal((await a.ask("POST", "login", { name: "Fuchs", password: PASSWORD })).error, "wrong");
  assert.equal((await a.ask("POST", "login", { name: "Fuchs", password: "vier blaue Schleifen" })).status, 200);
  const old = b.cookie;
  await b.ask("POST", "logout", {});
  b.cookie = old;
  assert.equal((await b.ask("GET", "state?rev=0")).status, 401);
  assert.equal((await a.ask("GET", "state?rev=0")).status, 200);
  const last = a.cookie;
  await a.ask("POST", "logout", { everywhere: true });
  a.cookie = last;
  assert.equal((await a.ask("GET", "state?rev=0")).status, 401);
});

test("Im Betrieb kostet Raten Zeit und Speicher", async () => {
  const real = openAccounts({ folder: join(folder, "echt") });
  await real.makeTester("Pruefer");
  real.close();
  const db = new DatabaseSync(join(folder, "echt", "konten.db")), { password } = db.prepare("SELECT password FROM accounts").get();
  db.close();
  const [how, N, r, p] = password.split("$");
  assert.ok(how === "scrypt" && N >= 65536 && r >= 8 && p >= 2, password);
});

test("Bremse gegen Passwortraten", async () => {
  await signUp("Hirsch");
  const thief = device();
  let n = 0;
  while ((await thief.ask("POST", "login", { name: "Hirsch", password: `geraten ${n}` })).error === "wrong") n++;
  assert.equal(n, 20);
  // Von anderswo auch nicht, der Name ist gesperrt; nach einer Viertelstunde wieder
  assert.equal((await device().ask("POST", "login", { name: "HIRSCH", password: PASSWORD })).error, "tooMany");
  clock += 16 * 6e4;
  assert.equal((await device().ask("POST", "login", { name: "Hirsch", password: PASSWORD })).status, 200);
  // Viele Namen von einem Anschluss, auch wenn IPv6 ständig andere Adressen vergibt; die Anmeldung am eigenen Konto dazwischen hilft nicht
  let tries = 0;
  for (; tries < 40; tries++) if ((await device(`2001:db8:1:2::${tries + 1}`).ask("POST", "login", { name: `Name${tries}`, password: "geraten geraten" })).error === "tooMany") break;
  assert.equal(tries, 30);
  const many = [];
  for (let i = 0; i < 12; i++) many.push((await device("10.9.9.9").ask("POST", "account", { name: `Schwarm${i}`, password: PASSWORD })).status);
  assert.deepEqual(many, [...Array(10).fill(200), 429, 429]);
});

test("Nur die eigene Seite darf fragen", async () => {
  const d = await signUp("Reiher");
  for (const headers of [{ Origin: "https://boese.example" }, { "Sec-Fetch-Site": "cross-site" }, { "Sec-Fetch-Site": "same-site" }]) assert.equal((await d.ask("DELETE", "account", {}, headers)).status, 403);
  assert.equal((await d.ask("DELETE", "account", {}, { "Content-Type": "text/plain" })).status, 415);
  assert.equal((await d.ask("GET", "state?rev=0")).status, 200);
  assert.equal((await d.ask("GET", "geheim")).status, 404);
});

test("Spielstand schreiben, Zusammenstoß, verlorene Antwort", async () => {
  const a = await signUp("Kuckuck"), b = device();
  await b.ask("POST", "login", { name: "Kuckuck", password: PASSWORD });
  assert.deepEqual(await a.ask("GET", "state?rev=0"), { status: 200, name: "Kuckuck", rev: 0, seq: 0, tester: false, landed: false, state: null });
  assert.equal((await a.ask("PUT", "state", { rev: 0, write: "w1", state: { coins: 5, name: "桜" } })).rev, 1);
  assert.deepEqual(await b.ask("GET", "state?rev=0"), { status: 200, name: "Kuckuck", rev: 1, seq: 0, tester: false, landed: false, state: { coins: 5, name: "桜" } });
  assert.equal((await b.ask("PUT", "state", { rev: 1, write: "w2", state: { coins: 9 } })).rev, 2);
  assert.deepEqual(await a.ask("PUT", "state", { rev: 1, write: "w3", state: { coins: 7 } }), { status: 409, error: "newer", name: "Kuckuck", rev: 2, seq: 0, tester: false, landed: false, state: { coins: 9 } });
  assert.equal((await a.ask("GET", "state?rev=1&write=w1")).landed, true);
  assert.equal((await a.ask("GET", "state?rev=1&write=w3")).landed, false);
  assert.equal((await a.ask("GET", "state?rev=2")).state, null);
  for (const bad of [{ rev: 2, write: "w", state: [] }, { rev: 2, state: {} }, { rev: "2", write: "w", state: {} }]) assert.equal((await a.ask("PUT", "state", bad)).status, 400);
  assert.equal((await a.ask("PUT", "state", { rev: 2, write: "w4", state: { x: "y".repeat(1.1e6) } }).catch(() => ({ status: 413 }))).status, 413);
});

test("Partien", async () => {
  const a = await signUp("Falter"), b = await signUp("Falter2");
  const game = (id, more) => ({ id, game: "koikoi", ...more });
  assert.deepEqual(await a.ask("POST", "matches", { put: [game("p1"), game("p2")] }), { status: 200, before: 0, seq: 2, full: [] });
  assert.deepEqual((await a.ask("GET", "matches?since=0")).matches.map((m) => m.id), ["p1", "p2"]);
  await a.ask("POST", "matches", { put: [game("p1", { fav: true })], gone: ["p2", "nie"] });
  const { matches, seq, more } = await a.ask("GET", "matches?since=2");
  assert.deepEqual([matches, seq, more], [[{ id: "p2", data: null }, { id: "p1", data: game("p1", { fav: true }) }], 4, false]);
  assert.deepEqual((await b.ask("GET", "matches?since=0")).matches, []); // fremde sieht man nicht
  assert.deepEqual((await a.ask("POST", "matches", { put: [game("p3", { x: "y".repeat(4e5) })] })).full, ["p3"]);
  assert.equal((await a.ask("POST", "matches", { put: [{ id: "../x" }] })).status, 400);
  for (let i = 0; i < 6; i++) await a.ask("POST", "matches", { put: [game(`g${i}`, { x: "z".repeat(2.9e5) })] });
  const first = await a.ask("GET", "matches?since=4"), rest = await a.ask("GET", `matches?since=${first.seq}`);
  assert.deepEqual([first.more, rest.more, first.matches.length + rest.matches.length], [true, false, 6]);
});

test("Löschen, Fristen, Sicherungen", async () => {
  const gone = await signUp("Motte"), idle = await signUp("Schnecke"), busy = await signUp("Biene");
  await gone.ask("PUT", "state", { rev: 0, write: "w", state: { marke: "weg" } });
  await gone.ask("POST", "matches", { put: [{ id: "p" }] });
  assert.equal((await gone.ask("DELETE", "account", {})).status, 200);
  assert.equal((await gone.ask("POST", "login", { name: "Motte", password: PASSWORD })).error, "wrong");
  const db = new DatabaseSync(join(folder, "konten.db"));
  const names = () => db.prepare("SELECT name FROM accounts").all().map((r) => r.name);
  assert.ok(!names().includes("Motte"));
  assert.equal(db.prepare("SELECT count(*) AS n FROM sessions WHERE account NOT IN (SELECT id FROM accounts)").get().n, 0);
  assert.equal(db.prepare("SELECT count(*) AS n FROM matches WHERE account NOT IN (SELECT id FROM accounts)").get().n, 0);
  assert.equal((await signUp("Motte")).cookie.length > 20, true); // der Name ist wieder frei
  for (let day = 0; day <= KEEP; day += 30) { clock += 30 * DAY; assert.equal((await busy.ask("GET", "state?rev=0")).status, 200); }
  await accounts.tidyUp();
  assert.ok(names().includes("Biene"));
  assert.ok(!names().includes("Schnecke"));
  assert.equal((await idle.ask("GET", "state?rev=0")).status, 401);
  db.close();
  for (let i = 0; i < 20; i++) { clock += DAY; await accounts.tidyUp(); }
  const files = readdirSync(join(folder, "sicherung"));
  assert.equal(files.length, 14);
  const copy = new DatabaseSync(join(folder, "sicherung", files.at(-1)));
  assert.ok(copy.prepare("SELECT 1 FROM accounts WHERE name = 'Biene'").get());
  copy.close();
  const all = readFileSync(join(folder, "konten.db"), "latin1");
  assert.ok(!all.includes(PASSWORD) && !all.includes("Schnecke"));
});

test("Wie viele online sind", async () => {
  const id = (n) => n.toString(16).padStart(24, "0"), see = async (n, ip) => (await device(ip).ask("GET", `online?id=${id(n)}`)).online;
  assert.equal(await see(1), 1);
  assert.equal(await see(1), 1); // dasselbe Fenster zählt einmal
  assert.equal(await see(2), 2);
  clock += 6e4;
  assert.equal(await see(2), 2);
  clock += 4e4; // 1 hat sich seit 100 Sekunden nicht gemeldet
  assert.equal(await see(2), 1);
  for (let n = 10; n < 60; n++) await see(n, "10.8.8.8");
  assert.equal(await see(2), 31);
  for (const bad of ["", "x", "<script>", id(1) + "0"]) assert.equal((await device().ask("GET", `online?id=${encodeURIComponent(bad)}`)).status, 400);
  await device("10.9.9.9").ask("DELETE", `online?id=${id(10)}`); // fremde kann niemand abmelden
  assert.equal(await see(2), 31);
  await device("10.8.8.8").ask("DELETE", `online?id=${id(10)}`);
  assert.equal(await see(2), 30);
  clock += 2e5;
  // Mit Konto, einmal an zwei Geräten; wer sich abmeldet, ist wieder Gast
  const a = await signUp("Reiher"), b = device(), look = async (d, n) => { const { online, accounts } = await d.ask("GET", `online?id=${id(n)}`); return [online, accounts]; };
  assert.deepEqual(await look(a, 100), [1, 1]);
  assert.deepEqual(await look(b, 101), [2, 1]);
  await b.ask("POST", "login", { name: "Reiher", password: PASSWORD });
  assert.deepEqual(await look(b, 101), [1, 1]);
  assert.deepEqual(await look(device(), 102), [2, 1]);
  await b.ask("POST", "logout", {});
  assert.deepEqual(await look(b, 101), [3, 1]);
  clock += 2e5;
});

test("Konto zum Testen", async () => {
  const d = device(), password = await accounts.makeTester("Admin");
  assert.equal((await d.ask("POST", "account", { name: "Admin", password: PASSWORD })).error, "nameBad"); // niemand sonst kommt an den Namen
  assert.equal((await d.ask("POST", "login", { name: "admin", password })).name, "Admin");
  assert.equal((await d.ask("GET", "state?rev=0")).tester, true);
  assert.equal((await d.ask("PUT", "state", { rev: 0, write: "w", state: { coins: 1 } })).tester, true);
  const second = await accounts.makeTester("Admin");
  assert.equal((await d.ask("GET", "state?rev=0")).status, 401);
  assert.equal((await d.ask("POST", "login", { name: "Admin", password })).error, "wrong");
  assert.equal((await d.ask("POST", "login", { name: "Admin", password: second })).status, 200);
  assert.deepEqual((await d.ask("GET", "state?rev=0")).state, { coins: 1 });
});

test("Zusammenführen", () => {
  const old = { coins: 100, winsBefore: 0, stats: { koikoi: { played: 10, won: 5, best: 3, top: 20, streak: 1, time: 60 } }, plays: { a: 3 }, owned: ["x"], marks: { days: ["1"] }, cards: ["a"],
    decks: [{ id: "d1", name: "eins" }, { id: "d2", name: "zwei" }], finish: { a: "gold" }, design: "mantia", background: "fuji", matches: { koikoi: { n: 1 } }, language: null };
  const change = (more) => ({ ...structuredClone(old), ...more });
  assert.deepEqual(merge(old, old, old), old);
  const here = change({ coins: 130, owned: ["x", "y"], stats: { koikoi: { played: 12, won: 7, best: 4, top: 20, streak: 3, time: 90 } }, plays: { a: 5, b: 1 }, design: "neon", decks: [{ id: "d1", name: "eins!" }, { id: "d3", name: "drei" }], matches: { koikoi: null }, marks: { days: ["1", "2"], done: ["nacht"] } });
  assert.deepEqual(merge(old, here, old), here);
  assert.deepEqual(merge(old, old, here), here);
  const there = change({ coins: 60, owned: ["x", "z"], stats: { koikoi: { played: 11, won: 5, best: 3, top: 25, streak: 0, time: 70 }, hachihachi: { played: 1, won: 1 } }, plays: { a: 4 }, background: "tatami", marks: { days: ["1", "3"] } });
  const both = merge(old, here, there);
  assert.equal(both.coins, 90);
  assert.deepEqual(both.stats, { koikoi: { played: 13, won: 7, best: 4, top: 25, streak: 3, time: 100 }, hachihachi: { played: 1, won: 1 } });
  assert.deepEqual(both.plays, { a: 6, b: 1 });
  assert.deepEqual([both.owned.toSorted(), both.marks.days.toSorted(), both.marks.done], [["x", "y", "z"], ["1", "2", "3"], ["nacht"]]);
  assert.deepEqual([both.design, both.background, both.matches], ["neon", "tatami", { koikoi: null }]);
  assert.deepEqual(both.decks.map((d) => d.name).toSorted(), ["drei", "eins!"]);
  assert.equal(merge(old, change({ coins: 0 }), change({ coins: 10 })).coins, 0); // beide haben dieselben Münzen ausgegeben
  const won = (more) => change({ coins: 110, plays: { a: 4 }, stats: { koikoi: { played: 11, won: 6, best: 4, top: 20, streak: 2, time: 70 } }, winsBefore: -5, ...more });
  const twice = merge(old, won(), won()); // auf beiden Geräten geschah genau gleich viel: Auch das zählt zusammen
  assert.deepEqual([twice.coins, twice.plays, twice.stats.koikoi], [120, { a: 5 }, { played: 12, won: 7, best: 4, top: 20, streak: 2, time: 80 }]);
  assert.deepEqual([twice.winsBefore, twice.owned, twice.decks], [-5, old.owned, old.decks]); // was kein Zähler ist, bleibt einfach
  assert.equal(merge(old, won(), won({ coins: 150 })).stats.koikoi.played, 12);
  // Auf beiden Geräten dasselbe gekauft: bezahlt wird es nur einmal, und unter null geht es auch dann nicht
  const price = (item) => ({ y: 40, z: 100 })[item] || 0, bought = (coins, ...owned) => change({ coins, owned: ["x", ...owned] });
  assert.deepEqual([merge(old, bought(60, "y"), bought(65, "y"), price)].map((s) => [s.coins, s.owned]), [[65, ["x", "y"]]]);
  assert.equal(merge(old, bought(100, "y"), bought(60, "y"), price).coins, 100); // hier kam inzwischen genau der Preis wieder herein
  assert.equal(merge(old, bought(0, "z"), bought(0, "z"), price).coins, 0);
  assert.equal(merge(old, bought(60, "y"), bought(0, "z"), price).coins, 0); // zwei verschiedene Käufe, für die es zusammen nicht reicht: nichts zurück
  // Auf beiden Geräten dieselbe Sicherung eingelesen und danach weitergespielt: Gerechnet wird ab der Sicherung, sonst zählte ihr Inhalt doppelt
  const saved = change({ coins: 900, plays: { a: 50 }, restored: 7 }), since = (coins, a, more) => ({ ...structuredClone(saved), coins, plays: { a }, ...more });
  const common = merge(old, since(910, 51), since(925, 53), price, saved);
  assert.deepEqual([common.coins, common.plays, common.restored], [935, { a: 54 }, 7]);
  assert.equal(merge(since(910, 51), since(912, 51), since(925, 53), price, saved).coins, 927); // seit dem Einlesen schon abgeglichen: ab dort
  assert.equal(merge(old, since(910, 51), change({ coins: 105 }), price, saved).coins, 915); // das andere Gerät hat sie nicht eingelesen
  const reset = merge(old, change({ stats: {}, plays: {}, winsBefore: -5, coins: 0, owned: [] }), there); // hier zurückgesetzt, dort weitergespielt
  assert.deepEqual([reset.stats.koikoi.played, reset.stats.koikoi.best ?? 0, reset.plays.a, reset.winsBefore, reset.owned], [1, 0, 1, -5, ["z"]]);
  assert.ok(same({ a: 1, b: { c: [1] } }, { b: { c: [1] }, a: 1 }) && same({ a: undefined }, {}) && !same({ a: [1, 2] }, { a: [2, 1] }) && !same({ a: null }, {}));
});
