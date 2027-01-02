// Startet das Spiel samt Konten auf diesem Rechner, zum Entwickeln:
//     node tools/lokal/lokal.mjs [port]
// Dann http://localhost:8000/ öffnen. Braucht Node ab 24. Die Konten liegen in tools/lokal/daten/ (nicht im Repo); den Ordner löschen heißt neu anfangen.
// Für die Tests (tests/helfer.py): DATEN ist ein anderer Ordner für die Konten, TEMPO lässt die Uhr des Dienstes so viel schneller gehen, Port 0 sucht einen freien, APP gibt einen
// anderen Ordner mit der App aus (die verkleinerte, s. server/verkleinern.mjs),
// LAENDER ist die Liste der Länder für die Besucherstatistik (server/konten/laender.mjs; ohne sie ist jedes unbekannt), und FASSUNG gibt die App unter einer anderen Versionsnummer aus, als käme ein Update.
// Die Seiten haben denselben Schutz vor fremdem Code wie am Server (server/schutz.mjs); der Python-Server hat ihn nicht. Auch die Symbole stehen schon im Stil (server/symbole.mjs).
// Ohne Konten genügt python3 -m http.server 8000. Anmelden geht nur über localhost oder HTTPS, das Cookie verlangt es.
import { createReadStream, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { openAccounts } from "../../server/konten/konten.mjs";
import { guarded } from "../../server/schutz.mjs";
import { withIcons } from "../../server/symbole.mjs";

const ROOT = process.env.APP ? join(process.env.APP, sep) : fileURLToPath(new URL("../../", import.meta.url)), DATA = process.env.DATEN || fileURLToPath(new URL("daten/", import.meta.url));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".xml": "application/xml", ".woff2": "font/woff2", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".pdf": "application/pdf", ".txt": "text/plain; charset=utf-8" };
const port = Number(process.argv[2] ?? 8000), start = Date.now(), pace = Number(process.env.TEMPO) || 1;
// Der Hash fürs Passwort ist hier billig: Auf diesem Rechner ist nichts zu schützen, und die Tests legen viele Konten an
const accounts = openAccounts({ folder: DATA, countries: process.env.LAENDER, now: () => start + (Date.now() - start) * pace, cost: { N: 1024, r: 8, p: 1 } });
accounts.work();

const server = createServer((req, res) => {
  const path = decodeURIComponent(req.url.split("?")[0]);
  if (path.startsWith("/api/")) return accounts.handle(req, res);
  const file = join(ROOT, normalize(path.endsWith("/") ? `${path}index.html` : path));
  let there = false;
  try { there = file.startsWith(ROOT) && !file.startsWith(DATA) && !file.includes(`${sep}.`) && statSync(file).isFile(); } catch { /* gibt es nicht */ }
  if (!there) return res.writeHead(404).end();
  const { referer, "user-agent": agent, "sec-fetch-dest": dest, "sec-fetch-mode": mode, "sec-gpc": gpc, dnt } = req.headers;
  if (dest === "document" || /^\/(?:$|index\.html$|llms\.txt$|(?:de|en|ja|regeln)\/)/.test(path)) accounts.arrived(JSON.stringify({ path, referer, agent, mode, gpc, dnt, status: 200 })); // am Server schickt das Caddy (server/Caddyfile)
  res.writeHead(200, { "Content-Type": TYPES[extname(file)] || "application/octet-stream", "Cache-Control": "no-cache" });
  if (file === join(ROOT, "style.css")) return res.end(withIcons(readFileSync(file, "utf8"), ROOT));
  const version = process.env.FASSUNG, page = file.endsWith(".html");
  if (page || (version && file === join(ROOT, "sw.js"))) {
    let text = readFileSync(file, "utf8");
    if (version) text = text.replace(/\?v=\d+/g, `?v=${version}`).replace(/VERSION = \d+/, `VERSION = ${version}`);
    return res.end(page ? guarded(text) : text);
  }
  createReadStream(file).pipe(res);
}).listen(port, "127.0.0.1", () => console.log(`http://localhost:${server.address().port}/`));
