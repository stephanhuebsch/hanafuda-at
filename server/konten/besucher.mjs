// Besucherstatistik: wie viele kommen, woher, womit und wie lange sie bleiben. Sehen kann sie nur das Konto „Admin“ (js/visitors.js, in den Einstellungen).
//
// Das geht ohne Einwilligung, also ohne Cookie-Banner, weil (und nur solange!) gilt:
//  - Gezählt wird nur, was der Browser ohnehin schickt. Die App liest für die Statistik nichts am Gerät aus (Bildschirmgröße, installiert oder nicht …) und legt dort nichts ab;
//    beides bräuchte nach § 165 Abs. 3 TKG 2021 eine Einwilligung. Auch kein fremder Dienst ist beteiligt
//  - In der Datenbank stehen nur Summen je Tag, jede für sich: nie, dass jemand aus Japan ein iPhone hat. Zeilen zu einzelnen Besuchern gibt es nicht
//  - Damit niemand am selben Tag doppelt zählt, merkt sich der Dienst für jeden eine Prüfsumme aus Anschluss und Browserkennung, mit einer Zufallszahl, die nur diesen Tag gilt. Beides steht
//    nur im Arbeitsspeicher und ist kurz nach Mitternacht weg (prune()); am nächsten Tag erkennt er niemanden wieder. Startet er neu, zählt an diesem Tag mancher zweimal
//  - Wer im Browser „Do Not Track“ oder „Global Privacy Control“ einschaltet, widerspricht damit (Art. 21 Abs. 5 DSGVO) und wird nicht gezählt
// So steht es auch in der Datenschutzerklärung (index.html, Seite „impressum“). Ändert sich hier etwas daran, dort auch, in allen Sprachen.
//
// KIs und Suchmaschinen sind keine Besucher. Die großen nennen in der Browserkennung ihren Namen und zählen getrennt (ROBOTS), nur über arrived(): welches Programm, und für sich, welche Seite.
// Wer ihn verschweigt oder einen gewöhnlichen Browser bedient, ist von einem Menschen nicht zu unterscheiden.
//
// Zwei Quellen: Die App meldet sich, solange sie zu sehen ist, für die Anzeige „n online“ (js/online.js, seen()). Und Caddy erzählt, welche Seite geladen wurde und von wo der Link kam
// (Caddyfile, arrived()), ohne IP-Adresse. Wer die App schon einmal offen hatte, bei dem kommt sie aus dem Speicher des Geräts: arrived() zählt also vor allem neue Besucher.
//
// visits: eine Zahl je Tag (Wiener Zeit), Art und Schlüssel:
//   visitor all|account · visit all (nach einer halben Stunde Pause beginnt ein neuer) · time seconds · length 0|1|5|15|60 (Besuche, die mindestens so viele Minuten dauerten) ·
//   hour 00…23 (Besucher in dieser Stunde) · peak all (höchstens so viele zugleich) · country AT · language de · device phone|tablet|desktop · system · browser · from <Website> · page <Pfad> ·
//   play <Spiel>|<Spiel>.friends (Partien gegen Menschen) ·
//   asked|gather|search <Programm> (s. ROBOTS) · asked.page|gather.page|search.page <Pfad>. Ein leerer Schlüssel heißt: unbekannt, bei from: ohne Link, etwa selbst eingetippt
import { createHash, randomBytes } from "node:crypto";

const DAY = 864e5, MINUTE = 6e4;
const PAUSE = 30 * MINUTE; // so lange weg, dann ist es ein neuer Besuch
const BEAT = 1.5 * MINUTE; // wer sich so lange nicht meldet, war inzwischen nicht da
const LENGTHS = [60, 15, 5, 1, 0]; // Minuten
const MOST = 5e4, SITES = 200; // Besucher am Tag, Websites am Tag: Mehr will niemand ernsthaft zählen, und so füllt auch niemand absichtlich den Speicher
const RANGES = [1, 7, 30, 90, 365, 0]; // Tage, 0 für alles

const BOT = /(?<!cu)bot|crawl|spider|slurp|headless|lighthouse|preview|monitor|scan|fetch|python|curl|wget|java\/|http|archiv|facebookexternal/i; // Cubot baut Handys
const PAGE = /^\/(?:(?:de|en|ja|regeln)\/[\w-]+\.(?:html|pdf))?$/;

// Programme, die sagen, wer sie sind, so wie es die Anbieter selbst angeben (zuletzt nachgelesen im Januar 2027). Die erste Zeile, die passt, gilt. Die Namen stehen so in der
// Datenbank, darum nicht mehr ändern.
// asked: Eine KI liest nach, weil jemand sie gerade etwas fragt · gather: Eine KI sammelt, zum Lernen oder für ihre eigene Suche · search: Suchmaschinen
const ROBOTS = [
  ["asked", "ChatGPT", /ChatGPT-User/i], ["asked", "Claude", /Claude-(?:User|Agent)/i], ["asked", "Perplexity", /Perplexity-User/i], ["asked", "Mistral", /MistralAI-User/i],
  ["asked", "Google-Agent", /Google-Agent/i], ["asked", "Gemini Notebook", /Google-(?:GeminiNotebook|NotebookLM)/i], ["asked", "Meta AI", /meta-externalfetcher/i], ["asked", "Alexa", /Amzn-User/i],
  ["asked", "DuckDuckGo", /DuckAssistBot/i],
  ["gather", "GPTBot (OpenAI)", /GPTBot/i], ["gather", "OAI-SearchBot (OpenAI)", /OAI-SearchBot/i], ["gather", "ClaudeBot", /ClaudeBot/i], ["gather", "Claude-SearchBot", /Claude-SearchBot/i],
  ["gather", "PerplexityBot", /PerplexityBot/i], ["gather", "MistralAI-Index", /MistralAI-Index/i], ["gather", "MistralAI-Training", /MistralAI-Training/i],
  ["gather", "meta-externalagent", /meta-externalagent/i], ["gather", "meta-webindexer", /meta-webindexer/i], ["gather", "Amazonbot", /Amazonbot/i], ["gather", "Amzn-SearchBot (Amazon)", /Amzn-SearchBot/i],
  ["gather", "Google-CloudVertexBot", /Google-CloudVertexBot/i], ["gather", "GoogleOther", /GoogleOther/i], ["gather", "Bytespider (ByteDance)", /Bytespider/i], ["gather", "CCBot (Common Crawl)", /CCBot/i],
  ["search", "Google", /Googlebot|Google-InspectionTool/i], ["search", "Bing", /bingbot/i], ["search", "Apple", /Applebot/i], ["search", "DuckDuckGo", /DuckDuckBot/i], ["search", "Yandex", /Yandex\w*Bot/i],
  ["search", "Baidu", /Baiduspider/i], ["search", "Yahoo", /Slurp/i], ["search", "Naver", /\bYeti\//i], ["search", "Seznam", /SeznamBot/i], ["search", "Qwant", /Qwant/i], ["search", "Petal", /PetalBot/i],
];
// Welches Programm? { group, name }, oder null
export function robotOf(agent) {
  const [group, name] = ROBOTS.find(([, , r]) => r.test(agent)) || [];
  return group ? { group, name } : null;
}
const isProgram = (agent) => BOT.test(agent) || !!robotOf(agent); // „Claude-User“ etwa kennt BOT nicht

// Was für ein Gerät? Aus der Browserkennung, die jeder mitschickt. iPads geben sich als Mac aus und zählen darum als Computer
export function machineOf(agent) {
  const has = (r) => r.test(agent), first = (list) => list.find(([, r]) => has(r))?.[0] || "";
  const system = first([["iOS", /iPhone|iPad|iPod/], ["Android", /Android/], ["Windows", /Windows/], ["ChromeOS", /CrOS/], ["macOS", /Macintosh/], ["Linux", /Linux|X11/]]);
  return {
    system,
    browser: first([["Edge", /\bEdg(?:e|A|iOS)?\//], ["Opera", /\bOP(?:R|T|X)\//], ["Samsung Internet", /SamsungBrowser/], ["Firefox", /Firefox\/|FxiOS/], ["Chrome", /Chrome\/|CriOS/], ["Safari", /Safari\/|iPhone|iPad/]]),
    device: has(/iPad|Tablet/) || (system === "Android" && !has(/Mobile/)) ? "tablet" : has(/Mobi|iPhone|iPod/) ? "phone" : "desktop",
  };
}
// Von welcher Website? "" für keine, null für die eigene
export function siteOf(referer, own = "hanafuda.at") {
  let host;
  try { host = new URL(referer).hostname.toLowerCase().replace(/^(?:www|m)\./, ""); } catch { return ""; }
  if (host === own) return null;
  return /^(?:[\w-]+\.)*google\.[a-z]{2,3}(?:\.[a-z]{2})?$/.test(host) && !/^(?:mail|docs|classroom)\./.test(host) ? "google.com" : host.slice(0, 80); // in jedem Land unter einer anderen Adresse
}

const vienna = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Vienna", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" });
function moment(ms) {
  const part = Object.fromEntries(vienna.formatToParts(ms).map(({ type, value }) => [type, value]));
  return { day: `${part.year}-${part.month}-${part.day}`, hour: part.hour };
}
const shift = (day, n) => new Date(Date.parse(day) + n * DAY).toISOString().slice(0, 10);

// country(anschluss): s. laender.mjs
export function openVisitors({ db, sql, now, country = () => "" }) {
  db.exec("CREATE TABLE IF NOT EXISTS visits (day TEXT NOT NULL, kind TEXT NOT NULL, key TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, kind, key)) STRICT, WITHOUT ROWID");
  const count = (day, kind, key, n = 1) => { sql("INSERT INTO visits (day, kind, key, n) VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET n = n + excluded.n").run(day, kind, key, n); };

  let today = null; // { day, salt, people: Prüfsumme → { own, last, spent, hour }, most }
  function open(day) {
    if (today?.day !== day) today = { day, salt: randomBytes(32), people: new Map(), most: 0 };
    return today;
  }
  function prune() { if (today && today.day !== moment(now()).day) today = null; }
  const refuses = (headers) => headers["sec-gpc"] === "1" || headers.dnt === "1";

  // Jemand hat die App offen, oder schließt sie gerade. net: der Anschluss · account: angemeldet
  function seen(headers, net, account) {
    const agent = headers["user-agent"] || "", t = now(), { day, hour } = moment(t);
    if (!agent || isProgram(agent) || refuses(headers)) return;
    const { salt, people } = open(day), digest = (...what) => createHash("sha256").update(salt).update(JSON.stringify(what)).digest("base64");
    const mark = digest(net, agent), own = account ? digest(account) : "";
    // Mit Konto erkennt man ihn auch am zweiten Gerät. Zwei Konten am selben Anschluss mit gleichen Handys sind zwei Menschen
    let person = (own && people.get(own)) || people.get(mark);
    if (own && person?.own && person.own !== own) person = null;
    if (!person) {
      if (people.size >= MOST) return;
      person = { own: "", last: -Infinity, spent: 0, hour: "" };
      const machine = machineOf(agent);
      count(day, "visitor", "all");
      count(day, "country", country(net));
      count(day, "language", /^\s*([a-z]{2,3})\b/i.exec(headers["accept-language"] || "")?.[1].toLowerCase() || "");
      for (const kind of ["device", "system", "browser"]) count(day, kind, machine[kind]);
    }
    people.set(mark, person);
    if (own && !person.own) {
      person.own = own;
      people.set(own, person);
      count(day, "visitor", "account");
    }
    if (person.hour !== hour) count(day, "hour", person.hour = hour);

    const gap = t - person.last, lengthOf = () => String(LENGTHS.find((m) => person.spent >= m * MINUTE));
    if (gap > PAUSE) {
      person.spent = 0;
      count(day, "visit", "all");
      count(day, "length", "0");
    } else if (gap <= BEAT) {
      const before = lengthOf(), seconds = Math.round((person.spent + gap) / 1000) - Math.round(person.spent / 1000);
      person.spent += gap;
      if (seconds) count(day, "time", "seconds", seconds);
      if (lengthOf() !== before) { count(day, "length", before, -1); count(day, "length", lengthOf()); }
    }
    person.last = t;
  }
  // So viele sind gerade zugleich da
  function peak(n) {
    const t = open(moment(now()).day);
    if (n <= t.most) return;
    t.most = n;
    sql("INSERT INTO visits (day, kind, key, n) VALUES (?, 'peak', 'all', ?) ON CONFLICT DO UPDATE SET n = max(n, excluded.n)").run(t.day, n);
  }
  const play = (game, friends) => count(moment(now()).day, "play", friends ? `${game}.friends` : game);

  // Eine Seite wurde geladen: die Zeile, die Caddy schickt (Caddyfile). Programme, die nur so tun, als wären sie ein Browser, lassen sec-fetch-mode meist weg
  function arrived(line) {
    let e;
    try { e = JSON.parse(line); } catch { return; }
    const path = e?.path === "/index.html" ? "/" : e?.path;
    if (typeof path !== "string" || ![200, 304].includes(e.status) || typeof e.agent !== "string" || !e.agent || refuses({ "sec-gpc": e.gpc, dnt: e.dnt })) return;
    const { day } = moment(now()), robot = robotOf(e.agent);
    if (robot && (PAGE.test(path) || path === "/llms.txt")) { // sec-fetch-mode schicken sie meist nicht
      count(day, robot.group, robot.name);
      count(day, `${robot.group}.page`, path);
    }
    if (!PAGE.test(path) || e.mode !== "navigate" || isProgram(e.agent)) return;
    const site = siteOf(e.referer);
    count(day, "page", path);
    if (site === null) return; // von einer Seite zur nächsten
    const known = sql("SELECT 1 FROM visits WHERE day = ? AND kind = 'from' AND key = ?").get(day, site);
    if (known || sql("SELECT count(*) AS n FROM visits WHERE day = ? AND kind = 'from'").get(day).n < SITES) count(day, "from", site);
  }

  // Alles für die Anzeige: die letzten days Tage samt heute, 0 für alle
  function report(days) {
    const end = moment(now()).day, since = sql("SELECT min(day) AS day FROM visits").get().day || end;
    const span = RANGES.includes(days) ? days : 30, start = span ? shift(end, 1 - span) : since;
    const list = [], byDay = new Map(), lists = {}, hours = Array.from({ length: 7 }, () => Array(24).fill(0)), weeks = Array(7).fill(0);
    for (let day = start < since ? since : start; day <= end; day = shift(day, 1)) { // davor wurde noch nicht gezählt, das sind keine Nullen
      list.push({ day, visitors: 0, accounts: 0, visits: 0, seconds: 0, peak: 0 });
      byDay.set(day, list.at(-1));
      weeks[weekday(day)]++;
    }
    const field = { "visitor.all": "visitors", "visitor.account": "accounts", "visit.all": "visits", "time.seconds": "seconds", "peak.all": "peak" };
    for (const { day, kind, key, n } of sql("SELECT day, kind, key, n FROM visits WHERE day >= ?").iterate(start)) {
      const own = field[`${kind}.${key}`];
      if (own) { if (byDay.has(day)) byDay.get(day)[own] = n; }
      else if (kind === "hour") hours[weekday(day)][Number(key)] += n;
      else if (n > 0) (lists[kind] ??= {})[key] = (lists[kind][key] || 0) + n;
    }
    const before = span && shift(start, -span);
    return {
      days: list, lists: Object.fromEntries(Object.entries(lists).map(([kind, keys]) => [kind, Object.entries(keys).sort((a, b) => b[1] - a[1])])),
      hours: hours.map((row, w) => row.map((n) => (weeks[w] ? Math.round((n / weeks[w]) * 10) / 10 : 0))), // im Schnitt, 0 ist Montag
      before: before && before >= since ? sql("SELECT total(n) AS n FROM visits WHERE kind = 'visitor' AND key = 'all' AND day >= ? AND day < ?").get(before, start).n : null, // Besucher in der Zeit davor
    };
  }
  const weekday = (day) => (new Date(day).getUTCDay() + 6) % 7;
  return { seen, peak, play, arrived, report, prune };
}
