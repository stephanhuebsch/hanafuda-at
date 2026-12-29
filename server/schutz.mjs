// Schutz vor fremdem Code: Sagt dem Browser, was eine Seite darf (Content Security Policy). Schmuggelt je jemand etwas hinein, führt er es nicht aus, lädt nichts von
// anderen Servern und schickt nichts dorthin.
//  - Erlaubt ist nur, was von hanafuda.at selbst kommt, und Bilder, die die App gerade gezeichnet hat (blob:, data:).
//  - Skripte und Stile, die direkt in einer Seite stehen, gelten nur mit ihrer Prüfsumme. Die ändert sich mit jeder Version, denn in der Import Map steht ?v=.
//    Darum steht die Regel in der Seite und nicht im Caddyfile, und eingetragen wird sie erst beim Verkleinern (verkleinern.mjs) und vom lokalen Server (tools/lokal/lokal.mjs).
//  - Dass niemand das Spiel in seine eigene Seite einbettet, geht nur im Caddyfile.
// Braucht die App einmal etwas Neues, etwa Videos oder einen anderen Server: hier erlauben und in der Datenschutzerklärung nachtragen.
import { createHash } from "node:crypto";

const hash = (text) => `'sha256-${createHash("sha256").update(text).digest("base64")}'`;
const RUNS = new Set(["", "module", "importmap", "text/javascript"]); // alles andere sind Daten, etwa für Suchmaschinen
const CHARSET = /<meta charset="utf-8">/i, POLICY = /<meta http-equiv="Content-Security-Policy"[^>]*>/;

export function policyFor(page) {
  const inside = (tag) => [...page.matchAll(new RegExp(`<${tag}\\b([^>]*)>([\\s\\S]*?)</${tag}>`, "g"))].map(([, attributes, text]) => ({ attributes, text }));
  const scripts = inside("script").filter(({ attributes }) => !/\bsrc=/.test(attributes) && RUNS.has(/\btype="([^"]*)"/.exec(attributes)?.[1] ?? ""));
  return Object.entries({
    "default-src": ["'none'"],
    "script-src": ["'self'", ...scripts.map(({ text }) => hash(text))],
    "style-src": ["'self'", ...inside("style").map(({ text }) => hash(text))],
    "img-src": ["'self'", "blob:", "data:"],
    ...Object.fromEntries(["font-src", "connect-src", "media-src", "worker-src", "manifest-src", "form-action"].map((what) => [what, ["'self'"]])),
    "base-uri": ["'none'"],
  }).map(([what, from]) => `${what} ${from.join(" ")}`).join("; ");
}

// Die Seite samt ihrer Regel, die vor allem anderen stehen muss; eine ältere wird ersetzt
export function guarded(page) {
  const bare = page.replace(POLICY, "");
  if (!CHARSET.test(bare)) throw new Error("Kein <meta charset> gefunden, der Schutz hat keinen Platz");
  return bare.replace(CHARSET, (meta) => `${meta}<meta http-equiv="Content-Security-Policy" content="${policyFor(bare)}">`);
}
