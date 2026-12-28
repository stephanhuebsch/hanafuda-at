// Schreibt sw-pictures.js: zu jedem Bild, das der Service Worker speichert, seine Prüfsumme. Daran erkennt er, welche sich geändert haben.
//     node tools/bilderliste/bilderliste.mjs            schreibt die Liste neu; nötig, wenn ein Bild dazukommt, wegfällt oder sich ändert
//     node tools/bilderliste/bilderliste.mjs --pruefen  sagt nur, ob sie stimmt
// Welche Bilder es sind, steht in sw.js (PICTURE_FILES, ON_DEMAND).
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createContext, runInContext } from "node:vm";

const ROOT = fileURLToPath(new URL("../../", import.meta.url)), LIST = `${ROOT}sw-pictures.js`;

// Führt sw.js aus, ohne dass etwas geschieht, und liest seine Listen
export function worker() {
  const context = createContext({ self: { addEventListener() {} }, URL, location: { href: "https://hanafuda.at/sw.js" }, importScripts() {} });
  runInContext(`${readFileSync(`${ROOT}sw.js`, "utf8")}\n;globalThis.lists = { VERSION, APP_FILES, PICTURE_FILES, ON_DEMAND, VENDOR_FILES, DECKS: Object.keys(DECKS).flatMap(deckFiles) };`, context);
  return JSON.parse(JSON.stringify(context.lists));
}

export function list() {
  const { PICTURE_FILES, ON_DEMAND } = worker();
  const lines = [...PICTURE_FILES, ...ON_DEMAND].map((file) => `  "${file}": "${createHash("sha256").update(readFileSync(ROOT + file)).digest("hex").slice(0, 8)}",\n`);
  return `// Erzeugt von tools/bilderliste/bilderliste.mjs, nicht von Hand ändern\nconst PICTURES = {\n${lines.join("")}};\n`;
}
export const current = () => existsSync(LIST) && readFileSync(LIST, "utf8") === list();

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (!process.argv.includes("--pruefen")) writeFileSync(LIST, list());
  else if (!current()) {
    console.error("sw-pictures.js ist nicht aktuell: node tools/bilderliste/bilderliste.mjs");
    process.exit(1);
  }
}
