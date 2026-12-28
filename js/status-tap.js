// Ein Tipp auf die Statusleiste (Uhr, Akku) scrollt ein offenes Fenster ganz nach oben, wie in jeder App am iPhone und iPad.
//
// iOS verrät einer Webseite diesen Tipp nicht, es scrollt nur die Seite selbst an den Anfang. Die scrollt hier nie, bloß die Fenster darauf tun es.
// Darum lässt sie sich, solange so ein Fenster offen ist, um ein Pixel scrollen und steht auch dort (data-resting, s. style.css: Zu sehen ist davon
// nichts). Springt sie auf 0, ohne dass ein Finger sie berührt oder die App selbst es war, dann war es der Tipp.
import { note } from "./log.js";
import { IOS } from "./sheet.js";

const LISTS = ".sheet-body, .game-body, .viewer-grid";
const PAUSE = 400; // Millisekunden; vorher wäre iOS mit seinem eigenen Scrollen noch nicht fertig
const root = document.documentElement, calm = matchMedia("(prefers-reduced-motion: reduce)");
let on = false, resting = false, touching = false, timer = 0;

// Die Tastatur verschiebt die Seite, und wer hineinzoomt, auch
const busy = () => touching || visualViewport?.scale > 1.01 || !!document.activeElement?.matches("textarea, select, input:not([type=checkbox], [type=radio], [type=range], [type=file])");
function rest() {
  if (!on || busy()) return;
  scrollTo(0, 1);
  resting = scrollY > .5;
}
function soon() {
  resting = false;
  clearTimeout(timer);
  if (on) timer = setTimeout(rest, PAUSE);
}
// Was in der Mitte des Bildschirms liegt und nach unten gescrollt ist
function listInView() {
  let e = document.elementFromPoint(innerWidth / 2, innerHeight / 2)?.closest(LISTS);
  while (e && !(e.scrollTop > 0)) e = e.parentElement?.closest(LISTS);
  return e;
}
function look() {
  const now = [...document.querySelectorAll("dialog:modal")].some((d) => (d.id === "viewer" ? d.classList.contains("as-grid") : d.querySelector(LISTS)));
  if (now === on) return;
  on = now;
  root.toggleAttribute("data-resting", on);
  soon();
}

// Die Seite an den Anfang holen, ohne dass es als Tipp gilt, s. settle() in app.js
export function toStart() {
  resting = false;
  scrollTo(0, 0);
  soon();
}

export function setupStatusTap() {
  if (!IOS) return;
  history.scrollRestoration = "manual"; // „Zurück“ stellte sonst die 0 von früher wieder her
  const watch = new MutationObserver(look);
  for (const dialog of document.querySelectorAll("dialog")) watch.observe(dialog, { attributeFilter: ["open", "class"] });
  addEventListener("scroll", () => {
    if (!on || !resting || scrollY > .5) return;
    const list = busy() ? null : listInView();
    if (list) {
      note("Statusleiste: nach oben");
      list.scrollTo({ top: 0, behavior: calm.matches ? "auto" : "smooth" });
    }
    soon();
  }, { passive: true });
  const touch = (e) => {
    touching = e.touches.length > 0;
    soon();
  };
  for (const type of ["touchstart", "touchend", "touchcancel"]) addEventListener(type, touch, { capture: true, passive: true });
  document.addEventListener("focusout", soon);
}
