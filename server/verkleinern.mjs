// Macht die Dateien in einem Ordner klein, bevor sie auf den Server gehen (server/veroeffentlichen.sh). Im Repo bleibt alles, wie es ist:
//     node --expose-internals server/verkleinern.mjs <ordner>            Kommentare und Einrückungen weg, dazu fertig komprimierte Fassungen
//     node --expose-internals server/verkleinern.mjs <ordner> --rasch    ohne die komprimierten, zum Testen (tests/alle.py)
//  - Skripte, style.css und index.html verlieren Kommentare und Einrückungen. Namen und Zeilennummern bleiben, damit man Fehlermeldungen weiter zuordnen kann.
//    Ob dabei genau dasselbe Programm herauskommt, prüft der Vergleich der Syntaxbäume; tut es das nicht, bricht alles ab.
//  - Die Symbole stehen danach in style.css selbst (symbole.mjs).
//  - Jede Seite bekommt ihren Schutz vor fremdem Code (schutz.mjs).
//  - Neben jede Textdatei kommt eine mit .br am Ende, so stark komprimiert, wie es Caddy bei jedem Aufruf nicht könnte (precompressed im Caddyfile).
// Der Parser ist acorn, das in Node steckt; darum --expose-internals. Bilder und JSON bleiben unverändert, sonst passten die Prüfsummen in sw-pictures.js nicht.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { brotliCompress, constants } from "node:zlib";
import { guarded } from "./schutz.mjs";
import { withIcons } from "./symbole.mjs";

const TEXT = new Set([".js", ".css", ".html", ".json", ".svg", ".txt"]);
const lines = (text) => "\n".repeat(text.split("\n").length - 1);
// Zwischen zwei Teilen des Programms: Zeilenumbrüche bleiben alle, sonst reicht ein Leerzeichen
const between = (gap) => lines(gap) || (gap ? " " : "");

export function smallScript(source) {
  const acorn = createRequire(import.meta.url)("internal/deps/acorn/acorn/dist/acorn");
  const parse = (text, more) => {
    try { return acorn.parse(text, { ecmaVersion: "latest", sourceType: "module", ...more }); } catch { return acorn.parse(text, { ecmaVersion: "latest", sourceType: "script", ...more }); }
  };
  const tokens = new Map(), tree = parse(source, { onToken: (t) => tokens.set(t.start, t.end) }); // der zweite Versuch in parse() meldet dieselben noch einmal
  let out = "", at = 0;
  for (const [start, end] of [...tokens].sort(([a], [b]) => a - b)) {
    out += between(source.slice(at, start)) + source.slice(start, end);
    at = end;
  }
  out += between(source.slice(at));
  const plain = (t) => JSON.stringify(t, (key, value) => (key === "start" || key === "end" ? undefined : typeof value === "bigint" || value instanceof RegExp ? String(value) : value));
  if (plain(parse(out)) !== plain(tree)) throw new Error("nicht mehr dasselbe Programm");
  return out;
}

export const smallStyle = (source) => source
  .replace(/("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|url\([^"')]*\))|\/\*[\s\S]*?\*\//g, (all, text) => text ?? (lines(all) || " "))
  .replace(/^[ \t]+|[ \t]+$/gm, "");

// Skripte in der Seite bleiben, wie sie sind
export const smallPage = (source) => source.split(/(<script\b[\s\S]*?<\/script>)/).map((part, i) => (i % 2 ? part : part
  .replace(/<!--[\s\S]*?-->/g, lines)
  .replace(/^[ \t]+(?=<|$)/gm, ""))).join("");

const SMALLER = { ".js": smallScript, ".css": (style, folder) => withIcons(smallStyle(style), folder), ".html": (page) => guarded(smallPage(page)) };

async function main(folder, quick) {
  const files = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((f) => f.isFile()).map((f) => join(f.parentPath, f.name)).filter((f) => TEXT.has(extname(f)) && !/\/(\.github|server|tests|tools)\//.test(f.slice(folder.length)));
  let before = 0, after = 0, squeezed = 0;
  await Promise.all(files.map(async (file) => {
    let data = readFileSync(file);
    const smaller = !file.includes("/vendor/") && SMALLER[extname(file)];
    if (smaller) {
      before += data.length;
      try { data = Buffer.from(smaller(data.toString(), folder)); } catch (e) { throw new Error(`${file}: ${e.message}`); }
      after += data.length;
      writeFileSync(file, data);
    }
    if (quick) return;
    const small = await promisify(brotliCompress)(data, { params: { [constants.BROTLI_PARAM_QUALITY]: 11, [constants.BROTLI_PARAM_SIZE_HINT]: data.length } });
    if (small.length >= data.length) return;
    squeezed++;
    writeFileSync(`${file}.br`, small);
  }));
  const kb = (n) => `${Math.round(n / 1000)} KB`;
  console.log(`Verkleinert: Programm ${kb(before)} → ${kb(after)}${quick ? "" : `, ${squeezed} Dateien vorab komprimiert`}`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [folder, option] = process.argv.slice(2);
  if (!folder) throw new Error("Welcher Ordner?");
  await main(folder.replace(/\/$/, ""), option === "--rasch");
}
