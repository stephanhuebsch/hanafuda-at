// Startet das Spiel samt Konten auf diesem Rechner, zum Entwickeln:
//     node tools/lokal/lokal.mjs [port]
// Dann http://localhost:8000/ öffnen. Braucht Node ab 24. Die Konten liegen in tools/lokal/daten/ (nicht im Repo); den Ordner löschen heißt neu anfangen.
// Ohne Konten genügt python3 -m http.server 8000. Anmelden geht nur über localhost oder HTTPS, das Cookie verlangt es.
import { createReadStream, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { openAccounts } from "../../server/konten/konten.mjs";

const ROOT = fileURLToPath(new URL("../../", import.meta.url)), DATA = process.env.DATEN || fileURLToPath(new URL("daten/", import.meta.url));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png", ".woff2": "font/woff2", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".pdf": "application/pdf", ".txt": "text/plain; charset=utf-8" };
const port = Number(process.argv[2]) || 8000, accounts = openAccounts({ folder: DATA });
accounts.work();

createServer((req, res) => {
  const path = decodeURIComponent(req.url.split("?")[0]);
  if (path.startsWith("/api/")) return accounts.handle(req, res);
  const file = join(ROOT, normalize(path.endsWith("/") ? `${path}index.html` : path));
  let there = false;
  try { there = file.startsWith(ROOT) && !file.startsWith(DATA) && !file.includes(`${sep}.`) && statSync(file).isFile(); } catch { /* gibt es nicht */ }
  if (!there) return res.writeHead(404).end();
  res.writeHead(200, { "Content-Type": TYPES[extname(file)] || "application/octet-stream", "Cache-Control": "no-cache" });
  createReadStream(file).pipe(res);
}).listen(port, "127.0.0.1", () => console.log(`http://localhost:${port}/`));
