// Legt die Symbole aus vendor/lucide/ und icons/own/ in style.css hinein, statt dass der Stil auf die Dateien zeigt. Sonst holt der Browser jedes erst, wenn es zum ersten Mal
// zu sehen ist: Wer am iPhone die App startete und gleich die Einstellungen öffnete, sah dort eine halbe Sekunde lang nur die Symbole, die auch auf der Startseite stehen.
// Im Repo bleiben die Dateien, was sie sind. Eingetragen wird es erst beim Verkleinern (verkleinern.mjs) und vom lokalen Server (tools/lokal/lokal.mjs); komprimiert sind es keine 4 KB.
import { readFileSync } from "node:fs";
import { join } from "node:path";

// Ohne Kommentar, Klasse und unnötige Abstände. Die Lizenz steht in vendor/lucide/LICENSE.txt und kommt mit
const inline = (svg) => `data:image/svg+xml,${svg
  .replace(/<!--[\s\S]*?-->| class="[^"]*"|(?<=\s)class="[^"]*"/g, "").replace(/\s+/g, " ").replace(/> </g, "><").replace(/ (?=\/?>)/g, "").trim()
  .replace(/"/g, "'").replace(/[%#<>]/g, encodeURIComponent)}`;

export const withIcons = (style, folder) => style.replace(/url\("((?:vendor\/lucide|icons\/own)\/[\w-]+\.svg)"\)/g, (_, file) => `url("${inline(readFileSync(join(folder, file), "utf8"))}")`);
