// Prüft, ob das Projekt in sich stimmt: Versionen, Dateilisten, Texte. Braucht keinen Browser: node --test tests/projekt.test.mjs
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import { current, worker } from "../tools/bilderliste/bilderliste.mjs";
import { withIcons } from "../server/symbole.mjs";
import { files, outdated } from "../tools/seiten/seiten.mjs";

const ROOT = fileURLToPath(new URL("../", import.meta.url)), read = (file) => readFileSync(ROOT + file, "utf8");
const page = read("index.html");
const sw = worker(), modules = [...readdirSync(`${ROOT}js`).filter((f) => f.endsWith(".js")).map((f) => `js/${f}`), ...readdirSync(`${ROOT}js/lang`).map((f) => `js/lang/${f}`)];
const map = JSON.parse(/<script type="importmap">([\s\S]*?)<\/script>/.exec(page)[1]).imports;

test("Eine Version für alles", () => {
  assert.deepEqual([...new Set(page.match(/\?v=\d+/g))], [`?v=${sw.VERSION}`]);
});

test("Jedes Skript steht in der Import Map und im Offline-Speicher", () => {
  for (const file of modules) {
    assert.equal(map[`./${file}`], `./${file}?v=${sw.VERSION}`, file);
    assert.ok(sw.APP_FILES.includes(`${file}?v=${sw.VERSION}`), `${file} fehlt in sw.js`);
  }
  assert.equal(Object.keys(map).length, modules.length, "Import Map: Dateien, die es nicht gibt");
});

test("Die Startseite lädt nur, was sie braucht", () => {
  const needed = new Set(), visit = (file) => {
    if (needed.has(file)) return;
    needed.add(file);
    for (const [, from] of read(file).matchAll(/^(?:import|export)\b[^;]*?from "\.\/([^"]+)";/gm)) visit(`js/${from}`);
  };
  visit("js/start.js");
  assert.match(page, /<script type="module" src="js\/start\.js/);
  for (const file of ["app", "game-table", "viewer", "settings", "shop", "duel", "accessory", "opponent-picker", "achievements", "lang/de"]) assert.ok(!needed.has(`js/${file}.js`), `${file}.js`);
  const size = [...needed].reduce((sum, file) => sum + gzipSync(read(file)).length, 0);
  assert.ok(size < 130e3, `${Math.round(size / 1000)} KB für den Anfang, zuletzt waren es unter 130`);
});

test("Alles, was der Service Worker lädt, gibt es, und nichts steht doppelt da", () => {
  for (const list of [sw.APP_FILES, [...sw.PICTURE_FILES, ...sw.ON_DEMAND], sw.VENDOR_FILES, sw.DECKS]) {
    for (const file of list) assert.ok(file === "./" || existsSync(ROOT + file.split("?")[0]), file);
    assert.deepEqual(list.filter((f, i) => list.indexOf(f) !== i), []);
  }
});

test("Jedes Symbol steht in style.css und kommt mit dem Stil zu den Nutzern", () => {
  const style = read("style.css"), known = new Map([...style.matchAll(/^((?:\.i-[\w-]+(?:, )?)+) \{ --icon: url\("([^"]+)"\); \}$/gm)].flatMap(([, names, file]) => names.split(", ").map((name) => [name.slice(3), file])));
  for (const folder of ["vendor/lucide", "icons/own"]) {
    for (const file of readdirSync(ROOT + folder).filter((f) => f.endsWith(".svg"))) assert.equal(known.get(file.slice(0, -4)), `${folder}/${file}`, `${folder}/${file} fehlt in style.css`);
  }
  const used = [...page.matchAll(/class="icon i-([\w-]+)/g)].map(([, name]) => name);
  for (const file of modules) for (const [, a, b, c] of read(file).matchAll(/\bicon\("([^"]+)"|\bicon: "([^"]+)", (?:goal|label)|\bonce\("[^"]+", "([^"]+)"/g)) used.push((a ?? b ?? c).replace("own/", ""));
  assert.ok(used.length > 150);
  for (const name of used) assert.ok(known.has(name), `Symbol ${name} gibt es nicht`);
  const ready = withIcons(style, ROOT);
  assert.doesNotMatch(ready, /vendor\/lucide|icons\/own/);
  for (const [, text] of ready.matchAll(/url\("data:image\/svg\+xml,([^"]*)"\)/g)) assert.match(decodeURIComponent(text), /^<svg xmlns='http:\/\/www\.w3\.org\/2000\/svg'[^<]*>(<\w+ [^<]*\/>)+<\/svg>$/);
});

test("Die Prüfsummen der Bilder stimmen", () => {
  assert.ok(current(), "node tools/bilderliste/bilderliste.mjs");
});

test("Die Seiten zum Nachlesen stimmen mit der App überein, und jeder Link darin führt irgendwohin", () => {
  assert.deepEqual(outdated(), [], "node tools/seiten/seiten.mjs");
  const pages = { ...files(), "index.html": page };
  for (const [file, text] of Object.entries(pages)) {
    for (const [, link] of text.matchAll(/(?:href|src)="([^"#][^"]*)"/g)) {
      const url = new URL(link, `https://hanafuda.at/${file}`);
      if (url.origin === "https://hanafuda.at") assert.ok(url.pathname === "/" || existsSync(ROOT + url.pathname.slice(1)), `${file}: ${link}`);
    }
    if (!file.endsWith(".html")) continue;
    const [title, description] = [/<title[^>]*>(.*?)<\/title>/, /name="description"[^>]* content="([^"]*)"/].map((r) => r.exec(text)[1]);
    assert.ok(title.length <= 65, `${file}: Titel mit ${title.length} Zeichen, Google schneidet ihn ab`);
    assert.ok(description.length <= 170, `${file}: Beschreibung mit ${description.length} Zeichen`);
    assert.doesNotMatch(text, /undefined|\[object/, file);
  }
  assert.equal(new Set(Object.entries(pages).filter(([f]) => f.endsWith(".html")).map(([, text]) => /<title[^>]*>(.*?)<\/title>/.exec(text)[1])).size, Object.keys(pages).length - 2, "zwei Seiten mit demselben Titel");
});

test("Jeder Import führt zu einer Datei, die ihn auch ausführt", async () => {
  for (const file of modules) for (const [, names, from] of read(file).matchAll(/^import \{([^}]+)\} from "\.\/([^"]+)";/gm)) {
    const source = read(`js/${from}`);
    for (const name of names.split(",").map((n) => n.trim().split(" as ")[0]).filter(Boolean)) {
      assert.match(source, new RegExp(`export (async )?(const|let|function|class) (\\{[^}]*\\b)?${name}\\b|export \\{[^}]*\\b${name}\\b|export (const|let) [^=;]*\\b${name}\\b|export (const|let) .*, ${name} =`), `${file}: ${name} aus ${from}`);
    }
  }
});

test("Alle Texte in allen Sprachen, und mit denselben Werten", async () => {
  const [de, en, ja] = await Promise.all(["de", "en", "ja"].map(async (id) => (await import(`../js/lang/${id}.js`)).default)), keys = (x) => Object.keys(x).filter((k) => k !== "page").sort();
  const kind = (v) => (Array.isArray(v) ? `Liste ${v.length}` : v && typeof v === "object" ? Object.keys(v).join() : "Text"); // eine Sprache braucht für die Mehrzahl eine Funktion, die andere nicht
  for (const [name, other] of [["en", en], ["ja", ja]]) {
    assert.deepEqual(keys(other), keys(de), name);
    for (const key of keys(de)) assert.equal(kind(other[key]), kind(de[key]), `${name}: ${key}`);
  }
  // Was fest auf der Seite steht, steht deutsch in index.html
  const wanted = [...new Set([...page.matchAll(/\sdata-t(?:-label|-title|-content)?="([^"]+)"/g)].map(([, key]) => key))].sort();
  for (const [name, { page: texts }] of [["en", en], ["ja", ja]]) {
    assert.deepEqual(wanted.filter((key) => !(key in texts)), [], `${name}: fehlt`);
  }
});

test("Japanisch: Runde, Partie, Punkte und Lehrmeister heißen überall gleich", () => {
  const text = readFileSync(`${ROOT}js/lang/ja.js`, "utf8");
  // 局 statt 回 für eine Runde, 対戦 statt 対局 für eine Partie (nur das Lernspiel heißt 練習対局), 師匠 statt 先生
  for (const wrong of [/回戦|(?:この|次の|最初の|最後の)回(?!数|答)|1回分|回目を対戦/g, /(?<!練習)対局/g, /先生/g]) assert.deepEqual(text.match(wrong) || [], [], String(wrong));
  assert.match(text, /"watch\.round": .*\$\{points\}文/); // 点 sind Kartenpunkte
});

test("Jeder Text, den ein Skript mit festem Schlüssel holt, ist da", async () => {
  const de = (await import("../js/lang/de.js")).default;
  for (const file of modules) for (const [, key] of read(file).replace(/^\s*\/\/.*$/gm, "").matchAll(/(?<![\w.$])t\("([\w.-]+)"/g)) assert.ok(key in de, `${file}: ${key}`);
});

test("Die KI rechnet nie lange am Stück", async () => {
  const { judge, study } = await import(`${ROOT}js/ai.js`), { now } = performance, wait = globalThis.setTimeout;
  let clock = 0, since = 0, longest = 0;
  performance.now = () => clock;
  globalThis.setTimeout = (go) => { longest = Math.max(longest, clock - since); since = clock; queueMicrotask(go); };
  try {
    const cards = [...Array(20).keys()], options = [...Array(12).keys()]; // ein langsames Gerät: 2 ms für jede Runde
    await judge(cards, options, () => { clock += 2; return 0; }, 10);
    await study(cards, options, () => { clock += 2; return [0, 0, 0]; }, 10);
  } finally { performance.now = now; globalThis.setTimeout = wait; }
  assert.ok(longest > 0 && longest < 8, `${longest} ms`);
});

test("Was der Server aus js/ benutzt, läuft ohne Browser", async () => {
  for (const file of ["capture", "deck", "koikoi-engine", "koikoi-ai", "hachihachi-engine", "hachihachi-ai", "ai", "opponents", "merge", "record", "hidden"]) await import(`../js/${file}.js`);
});

test("Wer genannt werden will, steht auch auf dem Bild eines geteilten Decks", () => {
  const credits = [...page.matchAll(/<li data-deck="([\w-]+)">[\s\S]*?<strong><\/strong>\s*(.*)/g)], source = read("js/designs.js");
  assert.ok(credits.length > 30);
  for (const [, id, text] of credits) {
    const [license] = /CC BY[-A-Z]* \d\.\d|Lizenz MIT/.exec(text.replace(/<[^>]+>/g, "")) || [], line = source.split("\n").find((l) => l.startsWith(`  { id: "${id}", `) && /group: /.test(l));
    if (license) assert.ok(/ by: MANTIA /.test(line) ? license === "CC BY-SA 4.0" : line.includes(license.replace("Lizenz ", "")), `${id}: ${license}`);
  }
});

test("Jedes Kartendesign hat im Shop seinen Abschnitt, die mit Tiefe den eigenen", () => {
  const sections = [...page.matchAll(/data-group="([\w-]+)"/g)].map((m) => m[1]);
  const designs = [.../export const DESIGNS = \[([\s\S]*?)\n\]/.exec(read("js/designs.js"))[1].matchAll(/\{ id: "([\w-]+)",.* group: "([\w-]+)"(.*)/g)].map(([, id, group, rest]) => ({ id, group, deep: /\b(room|leap): /.test(rest) }));
  assert.deepEqual(sections, ["klassisch", "modern", "3d", "besonders"]);
  assert.equal(designs.length, read("js/designs.js").match(/^  \{ id: .* group: /gm).length);
  for (const { id, group, deep } of designs) assert.equal(group === "3d", deep, id);
  assert.deepEqual([...new Set(designs.map((d) => d.group))], sections); // auch jedes in einem, den es gibt
  assert.deepEqual(designs.map((d) => sections.indexOf(d.group)), designs.map((d) => sections.indexOf(d.group)).sort()); // und in der Liste beisammen
});

test("Kein Name in einer Schleife der Shader verdeckt ihren Zähler", async () => {
  // Erlaubt ist das, aber mit einem continue darin zählt Safari auf Apples Geräten dann den falschen hoch und lehnt den ganzen Shader ab. So fehlte bis Version 328 eine Veredelung, die es inzwischen nicht mehr gibt
  const { FRAGMENTS } = await import("../js/foil-glsl.js"), { SHADERS } = await import("../js/room-glsl.js");
  const all = [...Object.entries(FRAGMENTS), ...Object.entries(SHADERS).flatMap(([id, s]) => ["bake", "tiled", "paint"].map((part) => [`Raum ${id}, ${part}`, s[part]])), ["Hintergrund", read("js/sheer.js")]];
  const end = (s, i, open, close) => { for (let deep = 0; i < s.length; i++) { if (s[i] === open) deep++; else if (s[i] === close && !--deep) return i; } };
  let loops = 0;
  for (const [id, source] of all) {
    const s = source.replace(/\/\/.*$/gm, "");
    for (const loop of s.matchAll(/\bfor \(int (\w+)/g)) {
      const after = end(s, loop.index + 4, "(", ")") + 1, rest = s.slice(after), brace = rest.indexOf("{"), stop = rest.indexOf(";");
      const body = brace >= 0 && (brace < stop || /^\s*for/.test(rest)) ? rest.slice(0, end(rest, brace, "{", "}")) : rest.slice(0, stop + 1);
      for (const [, list] of body.matchAll(/\b(?:float|int|bool|[iub]?vec[234]|mat[234])\s+(\w[^;]*);/g)) {
        let flat = list; // ohne alles in Klammern bleiben nur die Namen zwischen den Kommas
        for (let was; was !== flat;) { was = flat; flat = flat.replace(/\([^()]*\)|\[[^[\]]*\]/g, ""); }
        for (const part of flat.split(",")) assert.notEqual(part.trim().match(/^\w+/)?.[0], loop[1], `${id}: ${list.slice(0, 80)}`);
      }
      loops++;
    }
  }
  assert.ok(loops > 40, `${loops} Schleifen`);
});
