// Prüft die Besucherstatistik: was gezählt wird, was nicht, und wer sie sehen darf: node --test server/konten/besucher.test.mjs
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { DatabaseSync } from "node:sqlite";
import { machineOf, robotOf, siteOf } from "./besucher.mjs";
import { openAccounts } from "./konten.mjs";
import { network, readCountries } from "./laender.mjs";

const DAY = 864e5, MINUTE = 6e4, START = Date.UTC(2027, 0, 4, 11); // Montag, in Wien zwölf Uhr
const PASSWORD = "drei rote Schleifen";
const COUNTRIES = "0.0.0.0,0.255.255.255,ZZ\n1.0.0.0,1.0.0.255,AU\n10.0.0.0,10.0.255.255,AT\n10.1.0.0,10.1.255.255,JP\n2001:db8::,2001:db8:ffff:ffff:ffff:ffff:ffff:ffff,DE\n";
const PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 20_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/20.1 Mobile/15E148 Safari/604.1";
const DESK = "Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0";
let folder, accounts, server, base, clock = START, admin, windows = 0;

before(async () => {
  folder = mkdtempSync(join(tmpdir(), "besucher-"));
  writeFileSync(join(folder, "laender.csv"), COUNTRIES);
  accounts = openAccounts({ folder, countries: join(folder, "laender.csv"), now: () => clock, cost: { N: 1024, r: 8, p: 1 } });
  server = createServer(accounts.handle);
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  base = `http://127.0.0.1:${server.address().port}/api/`;
  admin = device("10.9.0.1");
  assert.equal((await admin.ask("POST", "login", { name: "Admin", password: await accounts.makeTester("Admin") })).status, 200);
});
after(() => { server.close(); accounts.close(); rmSync(folder, { recursive: true }); });

// Ein Browser mit eigener Adresse. ping(): Die App meldet sich, wie alle 40 Sekunden
function device(address, agent = PHONE, headers = {}) {
  const self = { cookie: "", id: (++windows).toString(16).padStart(24, "0"), async ask(method, path, value) {
    const res = await fetch(base + path, { method, body: value && JSON.stringify(value), headers: { "Content-Type": "application/json", "X-Forwarded-For": address, "User-Agent": agent, "Accept-Language": "de-AT,de;q=0.9", ...(self.cookie && { Cookie: self.cookie }), ...headers } });
    const set = res.headers.get("set-cookie");
    if (set) self.cookie = set.split(";")[0];
    return { status: res.status, ...await res.json() };
  }, ping: () => self.ask("GET", `online?id=${self.id}`), leave: () => self.ask("DELETE", `online?id=${self.id}`) };
  return self;
}
// So lange bleibt jemand
async function stay(d, minutes) { for (let t = 0; t <= minutes * MINUTE; t += 40e3) { await d.ping(); clock += 40e3; } }
const report = async (days = 1) => { const answer = await admin.ask("GET", `visitors?days=${days}`); assert.equal(answer.status, 200); return answer; };
const nextDay = () => { clock = START + Math.ceil((clock - START) / DAY + .5) * DAY; };
const listOf = (answer, kind) => Object.fromEntries(answer.lists[kind] || []);

test("Nur das Konto Admin sieht sie", async () => {
  assert.equal((await device("10.0.0.1").ask("GET", "visitors")).status, 401);
  const other = device("10.0.0.2");
  await other.ask("POST", "account", { name: "Neugierig", password: PASSWORD });
  assert.deepEqual(await other.ask("GET", "visitors"), { status: 403, error: "broken" });
  // Auch ein anderes Konto zum Testen nicht, und niemand kann sich den Namen geben
  const tester = device("10.0.0.3");
  await tester.ask("POST", "login", { name: "Pruefer", password: await accounts.makeTester("Pruefer") });
  assert.equal((await tester.ask("GET", "visitors")).status, 403);
  for (const name of ["Admin", "ADMIN", "ａｄｍｉｎ"]) assert.equal((await device("10.0.0.4").ask("POST", "account", { name, password: PASSWORD })).status, 400);
  assert.equal((await report()).accounts.all, 1); // die zum Testen zählen nicht
});

test("Besucher, Besuche, Dauer", async () => {
  nextDay();
  const a = device("10.0.0.1"), b = device("10.1.0.1", DESK);
  await stay(a, 6);
  await b.ping();
  let r = await report(), [today] = r.days;
  assert.equal(r.days.length, 1);
  assert.deepEqual([today.visitors, today.visits, today.accounts, today.peak], [2, 2, 0, 2]);
  assert.equal(today.seconds, 360);
  assert.deepEqual(listOf(r, "length"), { 0: 1, 5: 1 }); // jeder Besuch nur einmal
  assert.deepEqual(listOf(r, "country"), { AT: 1, JP: 1 });
  assert.deepEqual(listOf(r, "device"), { phone: 1, desktop: 1 });
  assert.deepEqual(listOf(r, "system"), { iOS: 1, Linux: 1 });
  assert.deepEqual(listOf(r, "browser"), { Safari: 1, Firefox: 1 });
  assert.deepEqual(listOf(r, "language"), { de: 2 });
  // Neu geladen: ein anderes Fenster, aber derselbe Besuch. Beim Schließen zählt die Zeit seit der letzten Meldung noch mit
  await b.leave();
  clock += 2000;
  const again = device("10.1.0.1", DESK);
  await again.ping();
  clock += 20e3;
  await again.leave();
  [today] = (await report()).days;
  assert.deepEqual([today.visitors, today.visits, today.seconds], [2, 2, 382]);
  // Eine Stunde später ist es ein neuer Besuch desselben Besuchers
  clock += 60 * MINUTE;
  await device("10.1.0.1", DESK).ping();
  r = await report(); [today] = r.days;
  assert.deepEqual([today.visitors, today.visits, today.seconds], [2, 3, 382]);
  assert.equal(r.hours[1].reduce((x, y) => x + y), 3); // Dienstag: zwei um zwölf, einer später noch einmal
});

test("Mit Konto: an zwei Geräten derselbe, am selben Anschluss zwei", async () => {
  nextDay();
  const a = device("10.0.1.1"), b = device("10.0.2.2", DESK), c = device("10.0.1.1");
  await a.ping(); // noch als Gast
  await a.ask("POST", "account", { name: "Kranich", password: PASSWORD });
  await a.ping();
  await b.ask("POST", "login", { name: "Kranich", password: PASSWORD });
  await b.ping();
  let [today] = (await report()).days;
  assert.deepEqual([today.visitors, today.accounts, today.visits, today.created], [1, 1, 1, 1]);
  await c.ask("POST", "account", { name: "Reiher", password: PASSWORD });
  await c.ping();
  [today] = (await report()).days;
  assert.deepEqual([today.visitors, today.accounts], [2, 2]);
});

test("Wer nicht zählt: Programme, der Betreiber selbst und wer es nicht will", async () => {
  nextDay();
  for (const d of [device("10.0.0.1", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"), device("10.0.0.2", ""), device("10.0.0.3", PHONE, { "Sec-GPC": "1" }), device("10.0.0.4", PHONE, { DNT: "1" }), admin]) {
    assert.equal((await d.ping()).status, 200); // die Anzeige „n online“ gibt es trotzdem
    await d.leave();
  }
  const r = await report();
  assert.deepEqual([r.days[0].visitors, r.days[0].visits, r.days[0].seconds, r.lists.country], [0, 0, 0, undefined]);
  await device("10.0.0.5", "Mozilla/5.0 (Linux; Android 14; CUBOT X70) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36").ping(); // ein Handy, kein Programm
  assert.equal((await report()).days[0].visitors, 1);
});

test("Woher sie kommen und was sie lesen", async () => {
  nextDay();
  const page = (more) => accounts.arrived(JSON.stringify({ path: "/", status: 200, mode: "navigate", agent: PHONE, ...more }));
  page({});
  page({ referer: "https://www.google.at/" });
  page({ referer: "https://www.google.co.jp/", path: "/ja/koikoi-rules.html" });
  page({ referer: "https://hanafuda.at/ja/koikoi-rules.html" }); // schon da
  page({ referer: "https://old.reddit.com/r/hanafuda/comments/1?geheim=1", path: "/index.html" });
  for (const no of [{ status: 404, path: "/de/nichts.html" }, { path: "/wp-login.php" }, { path: "/js/app.js" }, { path: 5 }, { mode: "cors" }, { mode: undefined }, { agent: "curl/8" }, { gpc: "1" }, { dnt: "1" }]) page(no);
  for (const broken of ["", "null", "{", "[]", "5"]) accounts.arrived(broken);
  const r = await report();
  assert.deepEqual(listOf(r, "from"), { "google.com": 2, "": 1, "old.reddit.com": 1 }); // nur die Website, nie die ganze Adresse
  assert.deepEqual(listOf(r, "page"), { "/": 4, "/ja/koikoi-rules.html": 1 });
  for (let i = 0; i < 300; i++) page({ referer: `https://werbung${i}.example/` });
  assert.equal((await report()).lists.from.length, 200); // niemand füllt damit die Datenbank
});

test("KIs und Suchmaschinen zählen getrennt, nie als Besucher", async () => {
  nextDay();
  const CHATGPT = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot", CLAUDE = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0)";
  const fetched = (agent, path, more) => accounts.arrived(JSON.stringify({ path, status: 200, agent, ...more }));
  fetched(CHATGPT, "/en/koikoi-rules.html");
  fetched(CHATGPT, "/index.html");
  fetched(CLAUDE, "/llms.txt");
  fetched(CLAUDE, "/en/koikoi-rules.html", { mode: "navigate" }); // auch mit einem echten Browser
  fetched("GPTBot/1.4", "/llms.txt", { status: 304 });
  fetched("Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "/");
  // Nicht: was es nicht gibt, was keine Seite ist, ein unbekanntes Programm, und ein Mensch zählt nur als Mensch
  fetched(CHATGPT, "/de/nichts.html", { status: 404 });
  for (const path of ["/robots.txt", "/sitemap.xml", "/js/app.js"]) fetched(CHATGPT, path);
  for (const agent of ["curl/8", PHONE, 5, undefined]) fetched(agent, "/");
  fetched(PHONE, "/llms.txt", { mode: "navigate" });
  for (const agent of [CHATGPT, CLAUDE]) await device("10.0.0.1", agent).ping();
  const r = await report();
  assert.deepEqual(listOf(r, "asked"), { ChatGPT: 2, Claude: 2 });
  assert.deepEqual(listOf(r, "asked.page"), { "/en/koikoi-rules.html": 2, "/": 1, "/llms.txt": 1 });
  assert.deepEqual([listOf(r, "gather"), listOf(r, "gather.page")], [{ "GPTBot (OpenAI)": 1 }, { "/llms.txt": 1 }]);
  assert.deepEqual([listOf(r, "search"), listOf(r, "search.page")], [{ Bing: 1 }, { "/": 1 }]);
  assert.deepEqual([r.days[0].visitors, r.lists.page, r.lists.from], [0, undefined, undefined]);
});

test("Programme erkennen", () => {
  const like = "AppleWebKit/537.36 (KHTML, like Gecko; compatible;";
  for (const [agent, group, name] of [
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36; compatible; OAI-SearchBot/1.4; +https://openai.com/searchbot", "gather", "OAI-SearchBot (OpenAI)"],
    ["Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)", "asked", "Perplexity"], ["Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", "gather", "PerplexityBot"],
    [`Mozilla/5.0 ${like} MistralAI-User/1.0; +https://docs.mistral.ai/robots)`, "asked", "Mistral"], [`Mozilla/5.0 ${like} Amzn-User/0.1) Chrome/143.0.0.0 Safari/537.36`, "asked", "Alexa"],
    [`Mozilla/5.0 (X11; Linux x86_64) ${like} Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent) Chrome/143.0.0.0 Safari/537.36`, "asked", "Google-Agent"],
    ["Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36 (compatible; Google-GeminiNotebook; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-gemininotebook)", "asked", "Gemini Notebook"],
    ["DuckAssistBot/1.2; (+http://duckduckgo.com/duckassistbot.html)", "asked", "DuckDuckGo"], ["meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/web-crawlers)", "gather", "meta-externalagent"],
    ["Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "search", "Google"],
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)", "search", "Apple"],
  ]) assert.deepEqual(robotOf(agent), { group, name }, agent);
  for (const agent of [PHONE, DESK, "", "curl/8", "facebookexternalhit/1.1", "Mozilla/5.0 (Linux; Android 14; CUBOT X70) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"]) assert.equal(robotOf(agent), null, agent);
});

test("Zeiträume", async () => {
  const days = (await report(0)).days;
  assert.equal(days[0].day, "2027-01-05"); // davor wurde noch nicht gezählt
  assert.equal(days.length, 5);
  assert.deepEqual((await report(7)).days, days);
  assert.equal((await report(7)).before, null);
  for (const odd of ["abc", "-5", "1e9", "31"]) assert.deepEqual((await report(odd)).days, days);
  nextDay();
  await device("10.0.0.1").ping();
  const one = await report(1);
  assert.deepEqual([one.days.length, one.days[0].visitors, one.before], [1, 1, 0]);
  // Kurz vor Mitternacht und kurz danach, nach der Uhr in Wien
  clock = Date.UTC(2027, 6, 1, 21, 59); // Sommerzeit
  await device("10.0.0.7").ping();
  clock += 2 * MINUTE;
  await device("10.0.0.7").ping();
  const two = (await report(7)).days.slice(-2);
  assert.deepEqual(two.map((d) => [d.day, d.visitors]), [["2027-07-01", 1], ["2027-07-02", 1]]);
});

test("In der Datenbank steht nichts, woran man jemanden erkennt", async () => {
  await device("10.1.77.88", DESK).ping();
  const db = new DatabaseSync(join(folder, "konten.db"), { readOnly: true }), rows = db.prepare("SELECT * FROM visits").all();
  db.close();
  assert.deepEqual([...new Set(rows.flatMap((r) => Object.keys(r)))].sort(), ["day", "key", "kind", "n"]);
  for (const { key } of rows) assert.ok(!/10\.\d+\.|Mozilla|Kranich/.test(key) && key.length < 81, key);
  for (const file of ["konten.db", "konten.db-wal"]) assert.ok(!/10\.1\.77\.88|rv:146/.test(readFileSync(join(folder, file), "latin1")), file);
});

test("Länder", () => {
  const look = readCountries(COUNTRIES);
  for (const [ip, code] of [["1.0.0.7", "AU"], ["1.0.1.0", ""], ["0.1.2.3", ""], ["::ffff:10.1.2.3", "JP"], ["2001:db8:5::1", "DE"], ["2001:db9::1", ""], ["::1", ""], ["", ""], ["unsinn", ""]]) assert.equal(look(network(ip)), code, ip);
  assert.equal(readCountries("")(network("1.2.3.4")), "");
});

test("Geräte und Websites", () => {
  const chrome = "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0";
  for (const [agent, ...wanted] of [
    [PHONE, "phone", "iOS", "Safari"], [DESK, "desktop", "Linux", "Firefox"],
    ["Mozilla/5.0 (iPhone; CPU iPhone OS 20_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148", "phone", "iOS", "Safari"], // auf dem Home-Bildschirm
    [`Mozilla/5.0 (Windows NT 10.0; Win64; x64) ${chrome} Safari/537.36 Edg/143.0.0.0`, "desktop", "Windows", "Edge"],
    [`Mozilla/5.0 (Linux; Android 10; K) ${chrome} Mobile Safari/537.36`, "phone", "Android", "Chrome"],
    [`Mozilla/5.0 (Linux; Android 10; K) ${chrome} Safari/537.36`, "tablet", "Android", "Chrome"],
    [`Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/29.0 Chrome/136.0.0.0 Mobile Safari/537.36`, "phone", "Android", "Samsung Internet"],
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/20.1 Safari/605.1.15", "desktop", "macOS", "Safari"],
    ["etwas ganz anderes", "desktop", "", ""],
  ]) { const m = machineOf(agent); assert.deepEqual([m.device, m.system, m.browser], wanted, agent); }
  for (const [referer, site] of [["", ""], [undefined, ""], ["https://hanafuda.at/", null], ["https://www.hanafuda.at/x", null], ["android-app://com.reddit.frontpage/", "com.reddit.frontpage"], ["https://docs.google.com/x", "docs.google.com"], ["https://notgoogle.com/", "notgoogle.com"], ["https://m.youtube.com/watch", "youtube.com"]]) assert.equal(siteOf(referer), site, referer);
});
