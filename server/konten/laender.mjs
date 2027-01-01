// Aus welchem Land kommt eine IP-Adresse? Nachgesehen wird nur hier am Server, in einer Liste von DB-IP (db-ip.com, CC BY 4.0), keine Adresse verlässt ihn. Die Liste liegt
// nicht im Repo: hanafuda-laender.timer holt jeden Monat die neue, mit node laender.mjs --laden. Fehlt sie, bleibt das Land eben unbekannt.
// Wer das Ergebnis zeigt, muss DB-IP nennen und verlinken (js/visitors.js).
import { readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";

// Der Anschluss zu einer Adresse. Bei IPv6 hat jeder mindestens ein /64: Das zählt als einer
export const network = (ip) => {
  if (!ip.includes(":") || /^::ffff:/i.test(ip)) return ip;
  const [head, tail] = ip.split("::"), left = head ? head.split(":") : [], right = tail ? tail.split(":") : [];
  return (tail === undefined ? left : [...left, ...Array(Math.max(0, 8 - left.length - right.length)).fill("0"), ...right]).slice(0, 4).map((g) => parseInt(g, 16).toString(16)).join(":");
};

// Eine Adresse als Zahl. Von IPv6 genügen die ersten drei Gruppen: Feiner teilt niemand Länder auf, und sie passen noch in eine gewöhnliche Zahl
const four = (ip) => { let sum = 0; for (const part of ip.split(".")) sum = sum * 256 + Number(part); return sum; };
function six(ip) {
  let sum = 0, groups = 0;
  for (const part of ip.split(":", 3)) { if (!part) break; sum = sum * 65536 + parseInt(part, 16); groups++; }
  return sum * 65536 ** (3 - groups);
}

// Zeilen „erste Adresse,letzte Adresse,Land“, der Größe nach. Liefert network(ip) → „AT“, oder "" für unbekannt
export function readCountries(text) {
  const all = { four: { from: [], to: [], code: [] }, six: { from: [], to: [], code: [] } };
  for (let at = 0, end; at < text.length; at = end + 1) {
    end = text.indexOf("\n", at);
    if (end < 0) end = text.length;
    const [from, to, code] = text.slice(at, end).trim().split(",");
    if (!/^[A-Z]{2}$/.test(code || "")) continue;
    const [list, number] = from.includes(":") ? [all.six, six] : [all.four, four];
    list.from.push(number(from));
    list.to.push(number(to));
    list.code.push(code.charCodeAt(0) << 8 | code.charCodeAt(1));
  }
  // So dicht gepackt wie möglich, es sind Hunderttausende
  for (const list of Object.values(all)) Object.assign(list, { from: Float64Array.from(list.from), to: Float64Array.from(list.to), code: Uint16Array.from(list.code) });
  const find = ({ from, to, code }, value) => {
    let low = 0, high = from.length - 1;
    while (low < high) { const mid = (low + high + 1) >> 1; if (from[mid] <= value) low = mid; else high = mid - 1; }
    const name = from[low] <= value && value <= to[low] ? String.fromCharCode(code[low] >> 8, code[low] & 255) : "";
    return name === "ZZ" ? "" : name;
  };
  const look = (net) => {
    const plain = net.replace(/^::ffff:/i, "");
    if (/^\d+(\.\d+){3}$/.test(plain)) return find(all.four, four(plain));
    return /^[0-9a-f]+(:[0-9a-f]+){3}$/i.test(plain) ? find(all.six, six(plain)) : "";
  };
  return Object.assign(look, { size: all.four.code.length + all.six.code.length });
}

export function openCountries(file) {
  try { return readCountries(readFileSync(file, "utf8")); } catch { return () => ""; }
}

// Holt die Liste dieses Monats, am Monatsanfang notfalls noch die vom vorigen
async function load(folder) {
  for (const back of [0, 1]) {
    const day = new Date();
    day.setUTCDate(1);
    day.setUTCMonth(day.getUTCMonth() - back);
    const res = await fetch(`https://download.db-ip.com/free/dbip-country-lite-${day.toISOString().slice(0, 7)}.csv.gz`, { signal: AbortSignal.timeout(120e3) });
    if (!res.ok) continue;
    const text = gunzipSync(Buffer.from(await res.arrayBuffer()), { maxOutputLength: 2e8 }).toString(), look = readCountries(text);
    if (look.size < 2e5 || !look("193.171.1.1")) throw new Error(`Die Liste sieht falsch aus: ${look.size} Zeilen`); // lieber die alte behalten
    writeFileSync(join(folder, "laender.csv.neu"), text, { mode: 0o644 });
    renameSync(join(folder, "laender.csv.neu"), join(folder, "laender.csv"));
    return look.size;
  }
  throw new Error("DB-IP hat keine Liste für diesen und den vorigen Monat");
}
if (import.meta.main && process.argv[2] === "--laden") console.log(`${await load(process.env.STATE_DIRECTORY)} Zeilen.`);
