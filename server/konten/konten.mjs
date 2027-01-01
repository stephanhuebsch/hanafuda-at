// Konten für hanafuda.at: Benutzername und Passwort, sonst nichts. Dazu gehören der Spielstand und die früheren Spiele, damit sie auf
// allen Geräten gleich sind. Den Mehrspielermodus leitet partien.mjs, Einladungen für Freunde einladungen.mjs; die dürfen auch ohne Konto mitspielen, als Gast. Läuft als eigener Dienst (hanafuda-konten.service, s. einrichten.sh) hinter Caddy, das /api/ hierher schickt.
// Braucht nur Node ab 24, keine Pakete. Die Gegenstelle im Browser ist js/account.js.
//
// Was die Datei speichert, steht in der Datenschutzerklärung (index.html, Seite „impressum“). Ändert sich hier etwas daran (Fristen,
// Felder, Protokolle), dort auch, in allen Sprachen. IP-Adressen stehen nur im Arbeitsspeicher, für die Bremse gegen Passwortraten. Die Besucherstatistik zählt besucher.mjs.
//
// Ein Konto, bei dem zum Testen im Shop alles freigeschaltet ist (js/designs.js, testing()), legt man am Server an: sudo hanafuda-tester Admin.
// Das nennt ein neues Passwort, auch wenn es das Konto schon gibt. Nur das mit dem Namen „Admin“ sieht dazu die Besucherstatistik, sonst dürfen solche Konten nicht mehr als alle anderen.
//
// Benimmt sich jemand daneben (anstößige Namen fängt schon namen.mjs ab, aber nicht alle), am Server:
//     sudo hanafuda-konto umbenennen <alt> <neu>   gilt sofort, auch am Tisch; in der App steht der neue Name nach dem nächsten Abgleich
//     sudo hanafuda-konto sperren <name>           darf nicht mehr gegen Menschen spielen, alles andere bleibt
//     sudo hanafuda-konto entsperren <name>
//
// Wer gewinnt, wenn zwei Geräte schreiben? Der Spielstand hat eine laufende Nummer (rev). Ein Gerät nennt beim Schreiben die, die es kennt.
// Ist sie veraltet, bekommt es den neueren Stand zurück (409), führt beide zusammen (js/merge.js) und versucht es noch einmal.
import { createSocket } from "node:dgram";
import { createServer } from "node:http";
import { createHash, randomBytes, scrypt, timingSafeEqual } from "node:crypto";
import { mkdirSync, readdirSync, renameSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { DatabaseSync, backup } from "node:sqlite";
import { deflateSync, inflateSync } from "node:zlib";
import { openVisitors } from "./besucher.mjs";
import { network, openCountries } from "./laender.mjs";
import { improper } from "./namen.mjs";
import { openGames } from "./partien.mjs";

const DAY = 864e5;
export const KEEP = 730; // Tage ohne Einloggen oder Abgleich, nach denen ein Konto gelöscht wird (24 Monate)
const SESSION = 400; // Tage, die eine Anmeldung ohne Benutzung gilt; länger lassen Browser kein Cookie leben
const BACKUPS = 14; // Tage, die eine Sicherung der Datenbank bleibt
const LIMITS = {
  small: 4e3, state: 1e6, matches: 2e6, // Bytes je Anfrage
  match: 3e5, count: 1000, // Bytes je Partie, Partien je Konto
  file: 2e10, // Bytes der ganzen Datenbank, dann gibt es keine neuen Konten mehr
  page: 1e6, // Bytes Partien je Antwort, danach fragt das Gerät weiter
};
const PRESENT = 9e4; // Millisekunden, die jemand nach der letzten Meldung als online gilt
const COOKIE = "__Host-hanafuda", GUEST = "__Host-hanafuda-gast"; // GUEST: wer ohne Konto eine Einladung angenommen hat, gilt GUEST_DAYS Tage
const GUEST_DAYS = 2;
// Bei jedem Hash stehen seine Werte dabei: Sie lassen sich erhöhen, ohne dass alte Passwörter ungültig werden
const COST = { N: 65536, r: 8, p: 2 };
const COMMON = new Set(("12345678 123456789 1234567890 0123456789 987654321 87654321 11111111 00000000 12341234 11223344 password password1 password123 passwort passwort1 "
  + "passwort123 qwertyui qwertyuiop qwertzui qwertzuiop asdfghjk 1q2w3e4r 1qaz2wsx iloveyou sunshine princess football baseball superman hanafuda hanafuda1 "
  + "hanafuda123 koikoikoi hallo123 hallo1234 schatzi1 abcd1234 abc12345 trustno1 letmein1 welcome1 willkommen").split(" "));
// Ein naheliegendes Wort und ein Jahr, etwa „Sommer2027!“
const YEARLY = new RegExp(`^(?:${("passwor[dt] hanafuda koikoi hallo hello willkommen welcome sommer winter herbst fr(?:ü|ue)hling summer spring autumn "
  + "januar februar märz april mai juni juli august september oktober november dezember january february march may june july october december").replaceAll(" ", "|")})[^\\p{L}\\p{N}]*(?:19|20)\\d\\d[^\\p{L}\\p{N}]*$`, "u");
const ADMIN = "admin"; // s. mayCount()
const RESERVED = new Set([ADMIN, "administrator", "moderator", "support", "system", "hanafuda", "server"]);

class Refused extends Error { constructor(status, code, more) { super(code); Object.assign(this, { status, more }); } }
const refuse = (status, code, more) => { throw new Refused(status, code, more); };
// Ein Grund, den Apps vor Version 258 nicht kennen: Sie zeigen den Text zu code, neuere den zu why
const refuseFor = (status, code, why) => refuse(status, code, { body: { why } });

// Lateinische und japanische Schrift, Ziffern, dazwischen auch . _ -. Andere Schriften nicht: Ein kyrillisches а sieht aus wie ein a, und niemand
// soll sich im Mehrspielermodus für jemand anderen ausgeben können
const NAME = /^[\p{Script=Latin}\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Nd}ー々](?:[\p{Script=Latin}\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Nd}ー々._-]*[\p{Script=Latin}\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Nd}ー々])?$/u;
const tidy = (name) => (typeof name === "string" ? name.normalize("NFKC").trim() : "");
const keyOf = (name) => name.toLowerCase();
// own: Der Betreiber sucht den Namen aus, dann geht auch „Admin“
function checkName(name, own = false) {
  const length = [...name].length;
  if (length < 3 || length > 20 || !NAME.test(name)) refuse(400, "nameBad");
  if (!own && (RESERVED.has(keyOf(name)) || improper(name))) refuseFor(400, "nameBad", "nameNo");
}
// Ein Gast nennt sich nur für seine Partie so, darum darf es auch kurz sein und Leerzeichen haben
function guestName(wanted) {
  const name = tidy(wanted).replace(/\s+/g, " ") || "Gast";
  if ([...name].length > 20 || !name.split(" ").every((word) => NAME.test(word))) refuse(400, "guestBad");
  if (RESERVED.has(keyOf(name)) || improper(name)) refuse(400, "nameNo");
  return name;
}
function checkPassword(password, name) {
  if (typeof password !== "string" || [...password].length < 8) refuse(400, "passwordShort");
  if (password.length > 200) refuse(400, "passwordLong");
  const low = password.toLowerCase();
  if (COMMON.has(low) || YEARLY.test(low.normalize("NFC")) || low === keyOf(name) || new Set(low).size < 3) refuse(400, "passwordEasy");
}

// Ein Hash braucht 64 MB und eine Viertelsekunde. Höchstens zwei zugleich, sonst legt eine Flut von Anmeldungen den Server lahm
let hashing = 0;
const line = [];
async function hash(password, salt, { N, r, p }) {
  if (hashing >= 2) {
    if (line.length >= 40) refuse(503, "busy");
    await new Promise((go) => line.push(go));
  } else hashing++;
  try {
    return await new Promise((done, fail) => scrypt(password.normalize("NFC"), salt, 32, { N, r, p, maxmem: 256 * N * r }, (e, out) => (e ? fail(e) : done(out))));
  } finally {
    const next = line.shift(); // der Platz geht gleich an den Nächsten
    if (next) next(); else hashing--;
  }
}
async function sealWith(cost, password) {
  const salt = randomBytes(16);
  return ["scrypt", cost.N, cost.r, cost.p, salt.toString("base64"), (await hash(password, salt, cost)).toString("base64")].join("$");
}
async function matches(password, sealed) {
  const [, N, r, p, salt, wanted] = sealed.split("$");
  return timingSafeEqual(await hash(password, Buffer.from(salt, "base64"), { N: +N, r: +r, p: +p }), Buffer.from(wanted, "base64"));
}

// Zählt, was jemand in einer Zeitspanne getan hat; nur im Arbeitsspeicher
function brake(now) {
  const seen = new Map(); // schlüssel → { until, n }
  const at = (key) => { const e = seen.get(key); return e && e.until > now() ? e : null; };
  return {
    full: (key, most) => (at(key)?.n || 0) >= most,
    add(key, ms) { const e = at(key); if (e) e.n++; else seen.set(key, { until: now() + ms, n: 1 }); },
    clear: (key) => seen.delete(key),
    prune() { for (const [key, e] of seen) if (e.until <= now()) seen.delete(key); },
  };
}

const pack = (value) => deflateSync(JSON.stringify(value));
const unpack = (blob) => (blob ? JSON.parse(inflateSync(blob).toString()) : null);
const fingerprint = (token) => createHash("sha256").update(token).digest();
const isObject = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const isId = (v) => typeof v === "string" && /^[\w-]{1,64}$/.test(v);

// folder: hier liegt die Datenbank, darin sicherung/ · countries: die Liste der Länder, s. laender.mjs · now(): die Uhrzeit, cost: wie teuer ein Hash ist, beides nur zum Testen verstellbar
export function openAccounts({ folder, countries, now = Date.now, cost = COST }) {
  const seal = (password) => sealWith(cost, password);
  const NOBODY = ["scrypt", cost.N, cost.r, cost.p, randomBytes(16).toString("base64"), randomBytes(32).toString("base64")].join("$");
  mkdirSync(join(folder, "sicherung"), { recursive: true, mode: 0o700 });
  const db = new DatabaseSync(join(folder, "konten.db"));
  // secure_delete: Gelöschtes wird überschrieben und nicht nur vergessen
  db.exec(`
    PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON; PRAGMA secure_delete = ON; PRAGMA busy_timeout = 5000;
    CREATE TABLE IF NOT EXISTS accounts (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, key TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
      created INTEGER NOT NULL, seen INTEGER NOT NULL,          -- Tage seit 1970, genauer muss es niemand wissen
      rev INTEGER NOT NULL DEFAULT 0, state BLOB, writes TEXT NOT NULL DEFAULT '[]', -- die letzten Schreibvorgänge, s. putState()
      seq INTEGER NOT NULL DEFAULT 0,                           -- zählt jede Änderung an den Partien
      tester INTEGER NOT NULL DEFAULT 0                         -- 1: darf zum Testen alles, bleibt auch ohne Benutzung
    ) STRICT;
    CREATE TABLE IF NOT EXISTS sessions (
      token BLOB PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, seen INTEGER NOT NULL
    ) STRICT;
    CREATE INDEX IF NOT EXISTS sessions_account ON sessions(account);
    CREATE TABLE IF NOT EXISTS matches (                        -- data ist null, wenn die Partie gelöscht wurde: Auch das erfahren die anderen Geräte
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, id TEXT NOT NULL, seq INTEGER NOT NULL, data BLOB,
      PRIMARY KEY (account, id)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS matches_seq ON matches(account, seq);
  `);
  const statements = new Map();
  const sql = (text) => statements.get(text) || statements.set(text, db.prepare(text)).get(text);
  const today = () => Math.floor(now() / DAY);
  const limit = brake(now);
  function together(work) {
    db.exec("BEGIN IMMEDIATE");
    try { const result = work(); db.exec("COMMIT"); return result; } catch (e) { db.exec("ROLLBACK"); throw e; }
  }

  const visitors = openVisitors({ db, sql, now, country: openCountries(countries) });
  const games = openGames({ db, sql, together, now, refuse, refuseFor, pack, unpack, began: visitors.play });

  const cookie = (value, days, name = COOKIE) => `${name}=${value}; Path=/; Max-Age=${days * 86400}; Secure; HttpOnly; SameSite=Strict`;
  function signIn(account) {
    const token = randomBytes(32).toString("base64url");
    sql("INSERT INTO sessions (token, account, seen) VALUES (?, ?, ?)").run(fingerprint(token), account, today());
    sql("UPDATE accounts SET seen = ? WHERE id = ?").run(today(), account);
    return cookie(token, SESSION);
  }

  const tokenIn = (req, name) => new RegExp(`(?:^|;\\s*)${name}=([\\w-]{43})(?:;|$)`).exec(req.headers.cookie || "")?.[1];
  // Wer fragt? Verlängert die Anmeldung, einmal am Tag
  function sessionOf(req) {
    const token = tokenIn(req, COOKIE);
    const session = token && sql("SELECT token, account, seen FROM sessions WHERE token = ?").get(fingerprint(token));
    return { token, session: session?.seen >= today() - SESSION ? session : null };
  }
  function whoIs(req) {
    const { token, session } = sessionOf(req);
    if (!session) refuse(401, "signedOut", { cookie: token && cookie("", 0) });
    let renew;
    if (session.seen !== today()) {
      sql("UPDATE sessions SET seen = ? WHERE token = ?").run(today(), session.token);
      sql("UPDATE accounts SET seen = ? WHERE id = ?").run(today(), session.account);
      renew = cookie(token, SESSION);
    }
    return { id: session.account, token: session.token, cookie: renew };
  }

  // Wer spielt? Ein Gast ist, wer sein Cookie hat: Seine id ergibt sich daraus, gespeichert ist er nirgends. Hat sich jemand inzwischen angemeldet, während seine
  // Partie als Gast noch läuft, gilt erst noch die
  const guestOf = (token) => ({ id: `~${fingerprint(token).toString("base64url")}`, token: fingerprint(token) });
  function playerOf(req) {
    const token = tokenIn(req, GUEST), guest = token && guestOf(token);
    if (guest && (games.playing(guest.id) || (!sessionOf(req).session && games.knows(guest.id)))) return guest;
    return whoIs(req);
  }
  const visitor = (req) => { try { return playerOf(req).id; } catch { return ""; } }; // darf auch niemand sein
  // Eine Einladung annehmen, mit dem Konto oder als Gast
  function accept(req, value) {
    if (sessionOf(req).session) { const who = whoIs(req); return { cookie: who.cookie, ...games.rooms.join({ id: who.id }, value) }; }
    const token = tokenIn(req, GUEST) || randomBytes(32).toString("base64url");
    return { ...games.rooms.join({ id: guestOf(token).id, name: guestName(value.name) }, value), cookie: cookie(token, GUEST_DAYS, GUEST) };
  }
  // Gegen das Durchprobieren von Codes
  function byCode(ip, work) {
    if (limit.full(`code ${ip}`, 40)) refuse(429, "tooMany");
    try { return work(); } catch (e) {
      if (e.message === "roomGone") limit.add(`code ${ip}`, 6e5);
      throw e;
    }
  }

  async function create({ name: wanted, password }, ip) {
    const name = tidy(wanted);
    checkName(name);
    checkPassword(password, name);
    const taken = () => sql("SELECT 1 FROM accounts WHERE key = ?").get(keyOf(name));
    if (taken()) refuse(409, "nameTaken");
    if (limit.full(`new ${ip}`, 10)) refuse(429, "tooMany");
    if (sql("PRAGMA page_count").get().page_count * sql("PRAGMA page_size").get().page_size > LIMITS.file) refuse(503, "busy");
    limit.add(`new ${ip}`, DAY);
    const sealed = await seal(password), id = randomBytes(12).toString("base64url");
    if (taken()) refuse(409, "nameTaken"); // inzwischen
    sql("INSERT INTO accounts (id, name, key, password, created, seen) VALUES (?, ?, ?, ?, ?, ?)").run(id, name, keyOf(name), sealed, today(), today());
    return { id, name, rev: 0, cookie: signIn(id) };
  }

  async function login({ name: wanted, password }, ip) {
    const key = keyOf(tidy(wanted)).slice(0, 64), tries = [[`ip ${ip}`, 30, DAY / 96], [`name ${key}`, 20, DAY / 96], [`day ${key}`, 200, DAY]];
    if (typeof password !== "string" || password.length > 200) refuse(401, "wrong");
    if (tries.some(([of, most]) => limit.full(of, most))) refuse(429, "tooMany");
    for (const [of, , ms] of tries) limit.add(of, ms); // vor dem Rechnen, sonst käme eine Flut gleichzeitiger Versuche durch
    const account = sql("SELECT id, name, password, rev FROM accounts WHERE key = ?").get(key);
    // Auch ohne Konto rechnen, sonst verriete die Zeit, ob es den Namen gibt
    if (!(await matches(password, account?.password || NOBODY)) || !account) refuse(401, "wrong");
    limit.clear(`name ${key}`); // nicht die Adresse: Sonst dürfte man nach jeder Anmeldung am eigenen Konto wieder raten
    // Inzwischen gelöscht oder das Passwort geändert?
    if (sql("SELECT password FROM accounts WHERE id = ?").get(account.id)?.password !== account.password) refuse(401, "wrong");
    return { id: account.id, name: account.name, rev: account.rev, cookie: signIn(account.id) };
  }

  // Ohne das alte Passwort: Es lässt sich nicht zurücksetzen, und wer es vergessen hat, kommt so mit einem angemeldeten Gerät noch zu einem neuen.
  // Alle anderen Geräte werden abgemeldet
  async function newPassword(who, { password }) {
    checkPassword(password, sql("SELECT name FROM accounts WHERE id = ?").get(who.id).name);
    if (limit.full(`change ${who.id}`, 10)) refuse(429, "tooMany");
    limit.add(`change ${who.id}`, DAY / 24);
    const sealed = await seal(password);
    together(() => {
      sql("UPDATE accounts SET password = ? WHERE id = ?").run(sealed, who.id);
      sql("DELETE FROM sessions WHERE account = ? AND token <> ?").run(who.id, who.token);
    });
    games.hangUp(who.id, { except: who.token });
    return {};
  }

  function logout(who, { everywhere }) {
    if (everywhere) sql("DELETE FROM sessions WHERE account = ?").run(who.id);
    else sql("DELETE FROM sessions WHERE token = ?").run(who.token);
    games.hangUp(who.id, everywhere ? {} : { token: who.token });
    return { cookie: cookie("", 0) };
  }
  function remove(who) {
    games.forget(who.id);
    sql("DELETE FROM accounts WHERE id = ?").run(who.id);
    return { cookie: cookie("", 0) };
  }

  // write: Kennung eines Schreibvorgangs, dessen Antwort nie ankam, etwa weil die App geschlossen wurde. landed sagt, ob er doch gegolten hat.
  // Ohne das zählte das Gerät beim Zusammenführen seine eigenen Münzen ein zweites Mal
  // seq: Hat sich an den Partien etwas getan? Dann fragt das Gerät danach
  // name: Der Betreiber kann ein Konto umbenennen
  const answer = (account, rev, write) => ({ name: account.name, rev: account.rev, seq: account.seq, tester: !!account.tester, landed: !!write && JSON.parse(account.writes).includes(write), state: account.rev === rev ? null : unpack(account.state) });
  const stateOf = (id) => sql("SELECT name, rev, seq, tester, state, writes FROM accounts WHERE id = ?").get(id);
  const getState = (who, query) => answer(stateOf(who.id), Number(query.get("rev")), query.get("write"));
  function putState(who, { rev, write, state }) {
    if (!isObject(state) || !isId(write) || !Number.isInteger(rev)) refuse(400, "broken");
    return together(() => {
      const account = stateOf(who.id);
      if (account.rev !== rev) refuse(409, "newer", { body: answer(account, rev, write) });
      sql("UPDATE accounts SET rev = ?, state = ?, writes = ? WHERE id = ?").run(rev + 1, pack(state), JSON.stringify([...JSON.parse(account.writes), write].slice(-40)), who.id);
      return { rev: rev + 1, seq: account.seq, tester: !!account.tester };
    });
  }

  // Alles, was sich an den Partien seit einer Nummer geändert hat. more: Es kommt noch mehr, gleich weiterfragen
  function getMatches(who, query) {
    const since = Number(query.get("since")) || 0, list = [];
    let size = 0, seq = since, more = false;
    for (const row of sql("SELECT id, seq, data FROM matches WHERE account = ? AND seq > ? ORDER BY seq").iterate(who.id, since)) {
      if (size > LIMITS.page) { more = true; break; }
      const text = row.data && inflateSync(row.data).toString();
      size += text?.length || 60;
      seq = row.seq;
      list.push({ id: row.id, data: text ? JSON.parse(text) : null });
    }
    return { seq, more, matches: list };
  }
  function postMatches(who, { put = [], gone = [] }) {
    if (!Array.isArray(put) || !Array.isArray(gone) || !gone.every(isId) || !put.every((m) => isObject(m) && isId(m.id))) refuse(400, "broken");
    return together(() => {
      const before = sql("SELECT seq FROM accounts WHERE id = ?").get(who.id).seq;
      let seq = before, { n } = sql("SELECT count(*) AS n FROM matches WHERE account = ? AND data IS NOT NULL").get(who.id);
      const row = (id) => sql("SELECT data IS NOT NULL AS there FROM matches WHERE account = ? AND id = ?").get(who.id, id);
      const save = (id, data) => sql("INSERT INTO matches (account, id, seq, data) VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET seq = excluded.seq, data = excluded.data").run(who.id, id, ++seq, data);
      for (const id of gone) if (row(id)?.there) { save(id, null); n--; }
      const full = [];
      for (const match of put) {
        const fresh = !row(match.id)?.there;
        if (JSON.stringify(match).length > LIMITS.match || (fresh && n >= LIMITS.count)) { full.push(match.id); continue; }
        save(match.id, pack(match));
        if (fresh) n++;
      }
      sql("UPDATE accounts SET seq = ? WHERE id = ?").run(seq, who.id);
      return { before, seq, full };
    });
  }

  // Wie viele die App gerade offen haben (js/online.js), mit und ohne Konto. Die Kennung würfelt jedes Fenster neu; sie steht nur im Arbeitsspeicher.
  // Ein Konto zählt einmal, auch mit mehreren Geräten. Von einem Anschluss zählen höchstens 30 Fenster, damit niemand die Zahl beliebig aufbläst
  const present = new Map(); // kennung → { until, ip, account }
  function around() {
    const all = [...present.values()].filter((p) => p.until > now()), accounts = new Set(all.map((p) => p.account).filter(Boolean)).size;
    return { online: all.filter((p) => !p.account).length + accounts, accounts };
  }
  const isTester = (id) => !!id && !!sql("SELECT tester FROM accounts WHERE id = ?").get(id)?.tester;
  function online(req, ip, id) {
    const account = sessionOf(req).session?.account;
    if (!/^[0-9a-f]{24}$/.test(id || "")) refuse(400, "broken");
    let near = 0;
    for (const [key, p] of present) {
      if (p.until <= now()) present.delete(key);
      else if (p.ip === ip && key !== id) near++;
    }
    if (near < 30) {
      present.set(id, { until: now() + PRESENT, ip, account });
      if (!isTester(account)) visitors.seen(req.headers, ip, account); // der Betreiber selbst zählt nicht
    }
    const there = around();
    visitors.peak(there.online);
    return { ...there, online: Math.max(1, there.online) };
  }
  function offline(req, ip, id) { // nur vom selben Anschluss
    const p = present.get(id);
    if (p?.ip !== ip) return {};
    present.delete(id);
    if (!isTester(p.account)) visitors.seen(req.headers, ip, p.account); // die Zeit seit der letzten Meldung
    return {};
  }

  // Die Besucherstatistik, nur für den Betreiber: Den Namen kann sich niemand geben, und hanafuda-tester hat das Konto angelegt
  function mayCount(who) {
    const { key, tester } = sql("SELECT key, tester FROM accounts WHERE id = ?").get(who.id);
    if (key !== ADMIN || !tester) refuse(403, "broken");
  }
  function report(who, query) {
    mayCount(who);
    const active = (days) => sql("SELECT count(*) AS n FROM accounts WHERE tester = 0 AND seen > ?").get(today() - days).n, answer = visitors.report(Number(query.get("days") ?? 30));
    const created = new Map(sql("SELECT created, count(*) AS n FROM accounts WHERE tester = 0 GROUP BY created").all().map(({ created: day, n }) => [new Date(day * DAY).toISOString().slice(0, 10), n]));
    for (const day of answer.days) day.created = created.get(day.day) || 0;
    return { ...answer, now: around(), accounts: { all: active(Infinity), week: active(7), month: active(30) } };
  }

  async function body(req, most) {
    if (!/^application\/json\b/i.test(req.headers["content-type"] || "")) refuse(415, "broken");
    if (Number(req.headers["content-length"]) > most) refuse(413, "tooBig");
    const parts = [];
    let size = 0;
    for await (const part of req) {
      if ((size += part.length) > most) refuse(413, "tooBig");
      parts.push(part);
    }
    let value;
    try { value = JSON.parse(Buffer.concat(parts).toString()); } catch { refuse(400, "broken"); }
    return isObject(value) ? value : refuse(400, "broken");
  }

  // Weg und Methode → [Bytes, die ankommen dürfen, was geschieht]; signed: nur angemeldet
  // player: auch als Gast
  const asked = (find) => (work) => async (req, ip, get, query) => { const who = find(req), result = await work(who, await get(), query); return { cookie: who.cookie, ...result }; };
  const signed = asked(whoIs), player = asked(playerOf);
  const ROUTES = {
    "POST /api/account": [LIMITS.small, async (req, ip, get) => create(await get(), ip)],
    "DELETE /api/account": [LIMITS.small, signed(remove)],
    "POST /api/login": [LIMITS.small, async (req, ip, get) => login(await get(), ip)],
    "POST /api/logout": [LIMITS.small, signed(logout)],
    "POST /api/password": [LIMITS.small, signed(newPassword)],
    "GET /api/online": [0, (req, ip, get, query) => online(req, ip, query.get("id"))],
    "DELETE /api/online": [0, (req, ip, get, query) => offline(req, ip, query.get("id"))],
    "GET /api/visitors": [0, signed((who, _, query) => report(who, query))],
    "GET /api/state": [0, signed((who, _, query) => getState(who, query))],
    "PUT /api/state": [LIMITS.state, signed(putState)],
    "GET /api/matches": [0, signed((who, _, query) => getMatches(who, query))],
    "POST /api/matches": [LIMITS.matches, signed(postMatches)],
    "GET /api/play": [0, player((who, _, query) => games.look(who, query))],
    "GET /api/play/live": [0, (req, ip, get, query, res) => { games.live(res, playerOf(req), query); return null; }], // antwortet selbst und bleibt offen
    "POST /api/play/seek": [LIMITS.small, player(games.seek)],
    "DELETE /api/play/seek": [0, player(games.unseek)],
    "POST /api/play/move": [LIMITS.small, player(games.move)],
    "POST /api/play/emote": [LIMITS.small, player(games.emote)],
    "POST /api/play/leave": [LIMITS.small, player(games.leave)],
    "POST /api/play/here": [LIMITS.small, player(games.here)],
    "POST /api/play/claim": [LIMITS.small, player(games.claim)],
    "POST /api/play/again": [LIMITS.small, player(games.again)],
    "POST /api/play/room": [LIMITS.small, signed(games.rooms.create)],
    "GET /api/play/room": [0, (req, ip, get, query) => byCode(ip, () => games.rooms.peek(visitor(req), query.get("code"), query.get("friends")))],
    "DELETE /api/play/room": [0, player((who, _, query) => games.rooms.leave(who, query.get("code")))],
    "POST /api/play/room/join": [LIMITS.small, async (req, ip, get) => { const value = await get(); return byCode(ip, () => accept(req, value)); }],
    "POST /api/play/room/start": [LIMITS.small, player(games.rooms.start)],
    "GET /api/play/foes": [0, signed((who, _, query) => games.foes(who, query))],
    "POST /api/play/avoid": [LIMITS.small, signed(games.avoid)],
    "GET /api/watch": [0, (req, ip, get, query) => games.watch(query)],
    "GET /api/watch/round": [0, (req, ip, get, query) => games.watchRound(query)],
  };

  async function handle(req, res) {
    const send = (status, value, set) => {
      const text = JSON.stringify(value);
      if (!req.complete) res.setHeader("Connection", "close"); // der Rest einer zu großen Anfrage interessiert nicht mehr
      res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Content-Length": Buffer.byteLength(text), "Cache-Control": "no-store", ...(set && { "Set-Cookie": set }) });
      res.end(text);
    };
    try {
      const url = new URL(req.url, "http://x"), route = ROUTES[`${req.method} ${url.pathname}`];
      if (!route) refuse(404, "broken");
      // Nur die eigene Seite darf fragen, zusätzlich zu SameSite=Strict am Cookie
      const { origin, host } = req.headers, site = req.headers["sec-fetch-site"];
      if ((site && site !== "same-origin") || (origin && origin.replace(/^https?:\/\//, "") !== host)) refuse(403, "broken");
      // Caddy ersetzt, was der Browser selbst in diese Zeile schreibt
      const ip = network((req.headers["x-forwarded-for"] || req.socket.remoteAddress || "").split(",").at(-1).trim());
      if (limit.full(`all ${ip}`, 600)) refuse(429, "tooMany");
      limit.add(`all ${ip}`, 6e4);
      const answer = await route[1](req, ip, () => (route[0] ? body(req, route[0]) : null), url.searchParams, res);
      if (!answer) return;
      const { cookie: set, ...value } = answer;
      send(200, value, set);
    } catch (e) {
      if (e instanceof Refused) return send(e.status, { error: e.message, ...e.more?.body }, e.more?.cookie);
      if (req.destroyed && !req.complete) return; // Verbindung weg
      console.error(`${req.method} ${req.url?.split("?")[0]}:`, e); // ohne Namen und Adresse
      if (!res.headersSent) send(500, { error: "busy" });
    }
  }

  // Einmal am Tag, auch gleich beim Start: Altes löschen, dann sichern
  async function tidyUp() {
    limit.prune();
    sql("DELETE FROM accounts WHERE seen < ? AND tester = 0").run(today() - KEEP);
    sql("DELETE FROM sessions WHERE seen < ?").run(today() - SESSION);
    games.tidyUp();
    const stamp = (day) => `konten-${new Date(day * DAY).toISOString().slice(0, 10)}.db`, box = join(folder, "sicherung"), file = join(box, stamp(today()));
    await backup(db, `${file}.neu`); // erst unter anderem Namen: Eine halbe Sicherung soll nie wie eine ganze aussehen
    renameSync(`${file}.neu`, file);
    for (const old of readdirSync(box)) if (/^konten-.*\.db$/.test(old) && old < stamp(today() - BACKUPS + 1)) rmSync(join(box, old));
    db.exec("PRAGMA wal_checkpoint(TRUNCATE)");
  }
  // Nur am Server selbst aufzurufen. Liefert das Passwort; ein vorhandenes Konto bekommt ein neues und wird überall abgemeldet
  async function makeTester(wanted) {
    const name = tidy(wanted), password = randomBytes(12).toString("base64url"), sealed = await seal(password);
    checkName(name, true);
    together(() => {
      sql("INSERT INTO accounts (id, name, key, password, created, seen, tester) VALUES (?, ?, ?, ?, ?, ?, 1) ON CONFLICT (key) DO UPDATE SET password = excluded.password, tester = 1")
        .run(randomBytes(12).toString("base64url"), name, keyOf(name), sealed, today(), today());
      sql("DELETE FROM sessions WHERE account = (SELECT id FROM accounts WHERE key = ?)").run(keyOf(name));
    });
    return password;
  }
  // Dasselbe für die Verwaltung (hanafuda-konto), auch während der Dienst läuft. Werfen einen Fehler, wenn es nicht geht
  const idOf = (name) => sql("SELECT id FROM accounts WHERE key = ?").get(keyOf(tidy(name)))?.id ?? refuse(404, "unknown");
  function rename(old, wanted) {
    const id = idOf(old), name = tidy(wanted);
    checkName(name, true);
    if (sql("SELECT 1 FROM accounts WHERE key = ? AND id <> ?").get(keyOf(name), id)) refuse(409, "nameTaken");
    sql("UPDATE accounts SET name = ?, key = ? WHERE id = ?").run(name, keyOf(name), id);
  }
  const ban = (name) => { sql("INSERT OR IGNORE INTO banned (account, day) VALUES (?, ?)").run(idOf(name), today()); };
  const unban = (name) => { sql("DELETE FROM banned WHERE account = ?").run(idOf(name)); };
  // work(): Die Uhr der laufenden Partien und ein Lebenszeichen auf den offenen Kanälen. Zum Testen einzeln aufzurufen
  function work() { const clocks = [setInterval(games.tick, 500), setInterval(games.ping, 15e3)]; return () => clocks.forEach(clearInterval); }
  return { handle, arrived: visitors.arrived, makeTester, rename, ban, unban, tidyUp, work, tick: games.tick, hangUp: games.close, prune: () => { limit.prune(); visitors.prune(); }, close: () => db.close() };
}

if (import.meta.main) {
  const serves = !process.argv[2], accounts = openAccounts({ folder: process.env.STATE_DIRECTORY || join(dirname(new URL(import.meta.url).pathname), "daten"), countries: serves && process.env.LAENDER });
  if (process.argv[2] === "--tester") {
    console.log(`Benutzername: ${process.argv[3]}\nPasswort:     ${await accounts.makeTester(process.argv[3])}`);
    accounts.close();
    process.exit(0);
  }
  const manage = { umbenennen: [accounts.rename, 2], sperren: [accounts.ban, 1], entsperren: [accounts.unban, 1] }[process.argv[2]];
  if (process.argv[2]) {
    const names = process.argv.slice(3), [work, count] = manage || [];
    let problem = names.length === count ? "" : "Aufruf: umbenennen <alt> <neu> | sperren <name> | entsperren <name>";
    if (!problem) {
      try { work(...names); } catch (e) { problem = { unknown: "Dieses Konto gibt es nicht.", nameTaken: "Diesen Namen gibt es schon.", nameBad: "Dieser Name geht nicht." }[e.message] || String(e); }
    }
    accounts.close();
    console.log(problem || "Erledigt.");
    process.exit(problem ? 1 : 0);
  }
  const tidyUp = () => accounts.tidyUp().catch((e) => console.error("Aufräumen und Sichern:", e));
  const server = createServer(accounts.handle);
  server.listen(Number(process.env.PORT) || 8088, "127.0.0.1", () => { console.log("Bereit."); tidyUp(); });
  // Caddy meldet jede geladene Seite, s. Caddyfile. UDP: Niemand wartet auf eine Antwort, und läuft der Dienst gerade nicht, geht nur diese Zahl verloren
  const pages = createSocket("udp4").on("message", (line) => { try { accounts.arrived(line.toString()); } catch (e) { console.error("Besuch:", e); } }).on("error", (e) => console.error("Besuche:", e));
  pages.bind(Number(process.env.VISITS) || 8089, "127.0.0.1");
  setInterval(tidyUp, DAY);
  setInterval(accounts.prune, 6e5);
  accounts.work();
  process.on("SIGTERM", () => { pages.removeAllListeners("message"); accounts.hangUp(); server.close(() => { accounts.close(); process.exit(0); }); server.closeIdleConnections(); });
}
