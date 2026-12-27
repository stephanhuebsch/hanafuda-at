// Wie viele gerade spielen, dezent oben links auf der Startseite. Solange die App zu sehen ist, meldet sie sich beim Server (server/konten/konten.mjs)
// und bekommt die Zahl zurück; man selbst zählt mit. Die Kennung ist eine Zufallszahl, die nur in diesem Fenster gilt und nirgends gespeichert wird:
// Am nächsten Tag oder nach dem Neuladen weiß niemand, dass es derselbe ist. Wer schließt oder neu lädt, meldet sich ab,
// sonst zählte er nach dem Neuladen doppelt. Ohne Verbindung verschwindet die Anzeige.
import { t } from "./i18n.js";

const EVERY = 40000; // Millisekunden; der Server vergisst jeden nach 90 Sekunden
const box = document.getElementById("online");
const me = Array.from(crypto.getRandomValues(new Uint8Array(12)), (n) => n.toString(16).padStart(2, "0")).join("");
let count = 0, asked = 0;

export function renderOnline() {
  box.hidden = !count;
  box.querySelector("span").textContent = count ? t("online", count) : "";
}

async function ask() {
  if (document.hidden || Date.now() - asked < EVERY) return;
  asked = Date.now();
  try {
    const res = await fetch(`api/online?id=${me}`, { cache: "no-store" }), { online } = await res.json();
    count = res.ok && Number.isInteger(online) ? online : 0;
  } catch { count = 0; }
  renderOnline();
}

export function setupOnline() {
  setTimeout(ask, 1000); // erst die Startseite, dann das
  setInterval(ask, 5000);
  document.addEventListener("visibilitychange", ask);
  addEventListener("pagehide", () => { if (asked) fetch(`api/online?id=${me}`, { method: "DELETE", keepalive: true }).catch(() => {}); });
  addEventListener("pageshow", (e) => { if (e.persisted) { asked = 0; ask(); } }); // mit „Zurück“ wieder da
  addEventListener("online", () => { asked = 0; ask(); });
  addEventListener("offline", () => { count = 0; renderOnline(); });
}
