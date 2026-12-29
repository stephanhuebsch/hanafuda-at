// Ein Hauch Bewegung hinter der Startseite: Bei manchen Hintergründen ziehen Wolken, schaukeln Laternen, fächeln Karpfen mit den Flossen. Alles langsam und
// kaum zu merken, am Spieltisch steht es still. Der Hintergrund bleibt dabei das Bild aus js/backdrop.js. Darüber liegt eine Ebene (.drift), die am Anfang genauso
// aussieht: Darum springt nichts, wenn sie kommt, und wenn etwas nicht klappt, bleibt einfach das Bild.
// Hier steht, wann sie da ist und wann sie ruht; was sich darin bewegt, machen js/clouds.js und js/sheer.js, die erst bei Bedarf geladen werden.
// Beide liefern build(at, el): füllt die Ebene und gibt { high, run(on), end() } zurück, high ist ihre Höhe in CSS-Pixeln, oder null.
import { onPicture, picture } from "./backdrop.js";
import { calm } from "./motion.js";

const clouds = () => import("./clouds.js"), sheer = () => import("./sheer.js");
export const WAYS = { mondnacht: clouds, koiteich: sheer, laternen: sheer, bambus: sheer, susuki: sheer, weide: sheer, kirschzweig: sheer }; // was sich bei sheer bewegt, steht als S.moves in js/prints.js
const LATER = 900; // ms: erst in Ruhe, nachdem alles andere da ist

let layer = null; // { el, W, H, y, high, run, end }
let turn = 0; // was ein älterer Auftrag noch liefert, kommt zu spät
let timer = 0;

const atHome = () => document.documentElement.dataset.view === "home";
const wanted = () => !layer && WAYS[picture()?.id] && !calm.matches && atHome() && !document.hidden;

function clear() {
  turn++;
  layer?.end();
  layer?.el.remove();
  layer = null;
}

async function build() {
  const at = picture(), me = ++turn, el = Object.assign(document.createElement("div"), { className: "drift" });
  const made = await WAYS[at.id]().then((way) => way.build(at, el)).catch(() => null);
  if (!made) return;
  if (me !== turn || picture() !== at) { made.end(); return; }
  const { W, H, y } = at;
  el.setAttribute("aria-hidden", "true");
  el.style.cssText = `top:${y}px;width:${W}px;height:${made.high}px`;
  layer = { el, W, H, y, ...made };
  document.getElementById("trays").before(el);
  el.getBoundingClientRect(); // sonst blendet sie sich nicht ein
  check();
}

// Zu sehen nur am Startbildschirm und nur, solange sie sich mit dem Bild deckt (nicht, während man das Fenster zieht); sie ruht, wenn etwas sie verdeckt
function check() {
  if (!layer) return;
  const { el, W, H, y, run } = layer, box = document.getElementById("trays");
  const fits = Math.abs(Math.max(box.clientWidth, (box.clientHeight - y) * W / H) - W) < 1;
  el.classList.toggle("fits", fits);
  el.classList.toggle("on", fits && atHome());
  run(atHome() && fits && !document.querySelector("#viewer[open], #opponentDialog[open]"));
}

export function setupBreeze() {
  const soon = () => { clearTimeout(timer); if (wanted()) timer = setTimeout(() => (window.requestIdleCallback || setTimeout)(() => { if (wanted()) build(); }), LATER); };
  const renew = () => { clear(); soon(); };
  onPicture(renew);
  calm.addEventListener("change", renew);
  addEventListener("resize", check);
  document.addEventListener("visibilitychange", soon);
  document.addEventListener("breeze-lost", renew); // iOS hat der Ebene im Hintergrund die Grafikkarte weggenommen
  new MutationObserver(() => { check(); soon(); }).observe(document.documentElement, { attributeFilter: ["data-view"] });
  for (const id of ["viewer", "opponentDialog"]) new MutationObserver(check).observe(document.getElementById(id), { attributeFilter: ["open"] });
}
