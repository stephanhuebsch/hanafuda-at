// Protokoll für die Fehlersuche: was die App zuletzt getan hat, die letzten LINES Einträge. Stürzt sie ab, etwa weil iOS ihr den Speicher nimmt,
// lädt sie kommentarlos neu, und man steht auf der Startseite. Eine Fehlermeldung gibt es dann nicht. Darum steht jeder Eintrag sofort im
// localStorage, und beim nächsten Start sieht man ihm an, ob der Lauf davor ordentlich zu Ende ging: Vor dem Schließen, Wechseln oder Neuladen
// meldet der Browser, dass die Seite verschwindet, bei einem Absturz nicht. Leider auch nicht, wenn man die App am iPhone im App-Umschalter wegwischt. Beim
// Auseinanderhalten hilft, wie der nächste Lauf begann (Start: …): „reload“, dann hat iOS sie nach einem Absturz selbst neu geladen, „navigate“, dann hat sie jemand
// geöffnet. Ob das auf jedem Gerät stimmt, ist nicht sicher, darum steht es nur im Protokoll. Dann bietet die App an, das Protokoll zu kopieren (crashDialog);
// jederzeit geht das unter Einstellungen, Über die App. Verschickt wird nichts, und es steht nichts Persönliches darin.
//
// Ohne import, damit jedes Modul hier etwas vermerken kann: note("…")
const LINES = 200, PULSE = 2000; // Millisekunden zwischen zwei Lebenszeichen
const RUN = "hanafuda-protokoll"; // dieser Lauf: { id, at, about, open, lines }; open: zu sehen und nicht ordentlich beendet
const CRASH = "hanafuda-absturz"; // der letzte abgestürzte, bleibt bis zum nächsten Absturz
const BEAT = "hanafuda-puls"; // letztes Lebenszeichen

const read = (key) => { try { return JSON.parse(localStorage.getItem(key)); } catch { return null; } };
const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* voll oder gesperrt: dann eben ohne */ } };

const run = { id: Math.random().toString(36).slice(2), at: Date.now(), about: "", open: !document.hidden, lines: [] };
let saving = false; // erst wenn feststeht, dass kein anderes Fenster schreibt
const save = () => { if (saving) write(RUN, run); };

export function note(...parts) {
  run.lines.push(`+${(performance.now() / 1000).toFixed(2)} ${parts.join(" ")}`.slice(0, 400));
  if (run.lines.length > LINES) run.lines.shift();
  save();
}

// Was sich oft hintereinander wiederholt, bekommt nur eine Zeile, mit dem letzten Stand und wie oft es war
let series = null; // { what, times, line }
export function noteAgain(what, detail) {
  const goesOn = series?.what === what && run.lines.at(-1) === series.line;
  if (goesOn) run.lines.pop();
  const times = goesOn ? series.times + 1 : 1;
  note(`${what}: ${detail}${times > 1 ? `, ${times}-mal` : ""}`);
  series = { what, times, line: run.lines.at(-1) };
}

// Wie viel gerade auf der Seite liegt: ein Hinweis darauf, ob der Speicher knapp wird
export function load() {
  const canvases = [...document.querySelectorAll("canvas")], pixels = canvases.reduce((sum, c) => sum + c.width * c.height, 0);
  return `(${document.images.length} Bilder, ${canvases.length} Leinwände mit ${(pixels / 1e6).toFixed(1)} MP)`;
}

// Läuft die App in einem zweiten Fenster, ist deren Lauf offen, aber nicht abgestürzt: Solange ein Fenster lebt, hält es diese Sperre
const lockOf = (id) => `hanafuda-lauf-${id}`;
async function alive(id) {
  try { return (await navigator.locks.query()).held.some((l) => l.name === lockOf(id)); } catch { return false; }
}

// Liefert, ob der letzte Lauf abgestürzt ist. about: Gerät und Einstellungen für den Kopf des Protokolls
export async function startLog(about) {
  run.about = about;
  try { navigator.locks.request(lockOf(run.id), () => new Promise(() => {})).catch(() => {}); } catch { /* alte Browser */ }
  const before = read(RUN), other = !!before?.open && await alive(before.id), crashed = !!before?.open && !other;
  const beat = read(BEAT);
  if (crashed) write(CRASH, { ...before, beat });
  note("Start:", performance.getEntriesByType("navigation")[0]?.type || "?", ...(beat ? [`${Math.round((run.at - beat) / 1000)} s nach dem letzten Lebenszeichen`] : []));
  saving = !other;
  save();
  return crashed;
}

const stamp = (at) => new Date(at).toLocaleString("sv"); // 2026-12-26 21:15:03
const part = (title, { at, about, lines, beat }) => [`== ${title}, gestartet ${stamp(at)}`, about, ...lines, ...(beat ? [`letztes Lebenszeichen +${((beat - at) / 1000).toFixed(0)}`] : [])].join("\n");
export function report() {
  const crash = read(CRASH);
  return ["Hanafuda-Protokoll", ...(crash?.lines ? [part("Absturz", crash)] : []), part("Dieser Lauf", run)].join("\n\n");
}

// Liefert, ob es geklappt hat. Nur gleich nach einem Tipp erlaubt
export async function copyReport() {
  const text = report();
  try { await navigator.clipboard.writeText(text); return true; } catch { /* ohne HTTPS oder in alten Browsern: der alte Weg */ }
  const box = Object.assign(document.createElement("textarea"), { value: text, readOnly: true });
  box.style.cssText = "position: fixed; top: 0; opacity: 0;";
  (document.querySelector("dialog[open]") || document.body).append(box); // außerhalb eines Dialogs ließe sich nichts auswählen
  box.select();
  try { return document.execCommand("copy"); } catch { return false; } finally { box.remove(); }
}

function shown(on) {
  if (run.open === on) return;
  run.open = on;
  note(on ? "wieder zu sehen" : "nicht mehr zu sehen");
}
document.addEventListener("visibilitychange", () => shown(!document.hidden));
addEventListener("pagehide", () => shown(false));
addEventListener("pageshow", () => shown(!document.hidden));

const describe = (e) => (e?.stack ? `${e.name}: ${e.message} ${e.stack}` : String(e)).replaceAll(location.origin, "").replace(/\s+/g, " ");
addEventListener("error", (e) => note("Fehler:", e.error ? describe(e.error) : `${e.message} ${e.filename}:${e.lineno}`));
addEventListener("unhandledrejection", (e) => note("Fehler (Promise):", describe(e.reason)));
addEventListener("popstate", () => note("Verlauf:", location.hash || "Startseite", (history.state?.layers || []).join(" > ")));
new MutationObserver((changes) => {
  for (const { target } of changes) if (target.localName === "dialog") note(target.id, target.open ? "geht auf" : "ist zu");
}).observe(document.body, { subtree: true, attributeFilter: ["open"] });

// Lebenszeichen, und ob die Seite zwischendurch hing
let beaten = performance.now();
setInterval(() => {
  const now = performance.now(), late = now - beaten - PULSE;
  beaten = now;
  if (document.hidden) return;
  if (saving) write(BEAT, Date.now());
  if (late > 700) note(late < 60000 ? `hing ${Math.round(late)} ms` : `schlief ${Math.round(late / 1000)} s`); // so lange hängt nichts: Das Gerät war gesperrt
}, PULSE);
