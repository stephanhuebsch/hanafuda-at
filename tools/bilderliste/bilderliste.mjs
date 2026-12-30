// Schreibt sw-pictures.js: zu jedem Bild, das der Service Worker speichert, seine Prüfsumme. Daran erkennt er, welche sich geändert haben.
//     node tools/bilderliste/bilderliste.mjs            schreibt die Liste neu; nötig, wenn ein Bild dazukommt, wegfällt oder sich ändert
//     node tools/bilderliste/bilderliste.mjs --pruefen  sagt nur, ob sie stimmt
// Welche Bilder es sind, steht in sw.js (PICTURE_FILES, ON_DEMAND).
// Dazu kommt, was sich in vendor/ geändert hat (CHANGED), Kartendesigns als Ganzes, s. partOf() in sw.js. Verglichen wird mit vendor-367.json: Das sind die Prüfsummen von Version 367.
// Was damals schon da war, liegt auf den Geräten ohne Prüfsumme im Speicher, und das soll so bleiben, sonst lüden alle alles neu. Darum diese Datei nie neu schreiben
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createContext, runInContext } from "node:vm";

const ROOT = fileURLToPath(new URL("../../", import.meta.url)), LIST = `${ROOT}sw-pictures.js`, FIRST = JSON.parse(readFileSync(new URL("vendor-367.json", import.meta.url), "utf8"));

// Führt sw.js aus, ohne dass etwas geschieht, und liest seine Listen
export function worker() {
  const context = createContext({ self: { addEventListener() {} }, URL, location: { href: "https://hanafuda.at/sw.js" }, importScripts() {} });
  runInContext(`${readFileSync(`${ROOT}sw.js`, "utf8")}\n;globalThis.lists = { VERSION, APP_FILES, PICTURE_FILES, ON_DEMAND, VENDOR_FILES, DECKS: Object.keys(DECKS).flatMap(deckFiles) };
    lists.PARTS = Object.groupBy([...VENDOR_FILES, ...lists.DECKS], partOf);`, context);
  return JSON.parse(JSON.stringify(context.lists));
}
// Prüfsummen für vendor/: Teil → Prüfsumme über alle seine Dateien
export function vendor(root = ROOT) {
  return Object.fromEntries(Object.entries(worker().PARTS).map(([part, files]) => {
    const hash = createHash("sha256");
    for (const file of files.sort()) hash.update(file).update(createHash("sha256").update(readFileSync(root + file)).digest());
    return [part, hash.digest("hex").slice(0, 8)];
  }));
}

export function list() {
  const { PICTURE_FILES, ON_DEMAND } = worker();
  const lines = [...PICTURE_FILES, ...ON_DEMAND].map((file) => `  "${file}": "${createHash("sha256").update(readFileSync(ROOT + file)).digest("hex").slice(0, 8)}",\n`);
  const changed = Object.entries(vendor()).filter(([part, hash]) => FIRST[part] !== hash).map(([part, hash]) => `  "${part}": "${hash}",\n`);
  return `// Erzeugt von tools/bilderliste/bilderliste.mjs, nicht von Hand ändern\nconst PICTURES = {\n${lines.join("")}};\nconst CHANGED = {\n${changed.join("")}};\n`;
}
export const current = () => existsSync(LIST) && readFileSync(LIST, "utf8") === list();

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (!process.argv.includes("--pruefen")) writeFileSync(LIST, list());
  else if (!current()) {
    console.error("sw-pictures.js ist nicht aktuell: node tools/bilderliste/bilderliste.mjs");
    process.exit(1);
  }
}
