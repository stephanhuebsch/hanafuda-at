// Wie viele gerade spielen, dezent oben links auf der Startseite; zeigt die Maus darauf oder tippt man es an, steht da, wie viele davon ein Konto haben. Solange die App zu sehen ist,
// meldet sie sich beim Server (server/konten/konten.mjs) und bekommt die Zahlen zurück; man selbst zählt mit. Die Kennung ist eine Zufallszahl, die nur in
// diesem Fenster gilt und nirgends gespeichert wird: Am nächsten Tag oder nach dem Neuladen weiß niemand, dass es derselbe ist. Wer schließt oder neu lädt,
// meldet sich ab, sonst zählte er nach dem Neuladen doppelt. Ohne Verbindung verschwindet die Anzeige.
import { isSignedIn } from "./account.js";
import { t } from "./i18n.js";

const EVERY = 40000; // Millisekunden; der Server vergisst jeden nach 90 Sekunden
const box = document.getElementById("online"), tab = box.querySelector("button"), more = document.getElementById("onlineMore");
const me = Array.from(crypto.getRandomValues(new Uint8Array(12)), (n) => n.toString(16).padStart(2, "0")).join("");
let count = 0, accounts = 0, asked = 0, signedIn = false;

export function renderOnline() {
  box.hidden = !count;
  if (!count) return open(false);
  tab.querySelector("span").textContent = t("online", count);
  more.querySelector("div").replaceChildren(...[t("onlineAccounts", accounts), t("onlineGuests", count - accounts)].map((text) => Object.assign(document.createElement("p"), { textContent: text })));
}
function open(on) {
  tab.setAttribute("aria-expanded", on);
  more.inert = !on;
}

async function ask() {
  if (document.hidden || Date.now() - asked < EVERY) return;
  asked = Date.now();
  signedIn = isSignedIn();
  try {
    const res = await fetch(`api/online?id=${me}`, { cache: "no-store" }), answer = await res.json();
    [count, accounts] = res.ok && Number.isInteger(answer.online) ? [answer.online, answer.accounts || 0] : [0, 0];
  } catch { count = 0; }
  renderOnline();
}

export function setupOnline() {
  open(false);
  // Die Maus klappt es beim Darüberfahren auf, ein Finger und die Tastatur mit einem Druck
  let mouse = false;
  box.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") open(true); });
  box.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") open(false); });
  tab.addEventListener("pointerdown", (e) => { mouse = e.pointerType === "mouse"; });
  tab.addEventListener("click", (e) => { if (!mouse || !e.detail) open(tab.getAttribute("aria-expanded") !== "true"); });
  addEventListener("pointerdown", (e) => { if (!box.contains(e.target)) open(false); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") open(false); });
  addEventListener("account", () => { if (asked && isSignedIn() !== signedIn) { asked = 0; ask(); } }); // eben an- oder abgemeldet
  setTimeout(ask, 1000); // erst die Startseite, dann das
  setInterval(ask, 5000);
  document.addEventListener("visibilitychange", ask);
  addEventListener("pagehide", () => { if (asked) fetch(`api/online?id=${me}`, { method: "DELETE", keepalive: true }).catch(() => {}); });
  addEventListener("pageshow", (e) => { if (e.persisted) { asked = 0; ask(); } }); // mit „Zurück“ wieder da
  addEventListener("online", () => { asked = 0; ask(); });
  addEventListener("offline", () => { count = 0; renderOnline(); });
}
