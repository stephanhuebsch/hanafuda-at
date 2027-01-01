// Sagt dem Service Worker (sw.js), was er für dieses Gerät zusätzlich im Speicher haben soll, damit es auch offline da ist: die Karten des gewählten Designs, die
// Schiebetüren in der Form dieses Bildschirms, und die Bilder für abgenutzte Karten nur, wenn sie eingeschaltet sind. Bei der Gelegenheit lädt er nach, was ihm sonst fehlt,
// räumt nach einem Update die alte Version weg und übernimmt auch eine Seite, die an ihm vorbei geladen wurde. Und liest die Karten schon ein, s. readAhead().
import { currentDesign, filesOf, wornPictures } from "./designs.js";
import { doorPictures } from "./doors.js";
import * as store from "./store.js";

export async function stockUp() {
  if (!("serviceWorker" in navigator)) return;
  const { active } = await navigator.serviceWorker.ready;
  active?.postMessage({ version: new URL(import.meta.url).searchParams.get("v"), fill: currentDesign().id, pictures: [...doorPictures(), ...(store.get("worn") ? wornPictures() : [])] });
}

// Karten als SVG muss der Browser erst einlesen, bevor er sie zum ersten Mal zeigt. Alle 48 auf einmal, das hielt die Seite auf schwachen Geräten gut eine
// Viertelsekunde an, gerade wenn die Sammlung oder der Tisch aufging. Darum vorher, eine nach der anderen, wenn nichts anderes zu tun ist
export const idle = () => new Promise((go) => (window.requestIdleCallback ? requestIdleCallback(go) : setTimeout(go, 50)));
export async function readAhead() {
  if (navigator.connection?.saveData) return;
  const design = currentDesign();
  for (const src of filesOf(design, false).filter((file) => file.endsWith(".svg"))) {
    await idle();
    if (design !== currentDesign()) return; // das neue lädt loadDesign()
    await new Promise((done) => { Object.assign(new Image(), { onload: done, onerror: done, fetchPriority: "low", src }); });
  }
}
