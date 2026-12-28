// Holt jemanden zurück, der die App gerade verdeckt hat: im Titel des Tabs und, wenn er es erlaubt hat, mit einer Benachrichtigung vom Gerät.
// Die kommt aus der App selbst, nicht vom Server: Ist sie ganz zu, gibt es keine. iOS hält verdeckte Apps an, dort wird sie darum gar nicht erst angeboten.
import { IOS } from "./sheet.js";

const TAG = "duell";
let plain = null; // der Titel, solange dort etwas anderes steht

export const mayAsk = () => "Notification" in window && Notification.permission === "default" && !IOS;
export const allowed = () => "Notification" in window && Notification.permission === "granted" && !IOS;
// Fragt den Browser, nur nach einem Tipp
export const askPermission = async () => { try { return await Notification.requestPermission() === "granted"; } catch { return false; } };

const worker = () => navigator.serviceWorker?.getRegistration().catch(() => null);
// notify: auch als Benachrichtigung
export async function callBack(text, { notify = false } = {}) {
  if (!document.hidden) return;
  plain ??= document.title;
  document.title = `● ${text}`;
  if (!notify || !allowed()) return;
  const options = { body: text, icon: document.querySelector('link[rel="icon"][sizes]')?.href, tag: TAG, lang: document.documentElement.lang };
  const here = await worker();
  if (!document.hidden) return;
  // Android kennt nur den Weg über den Service Worker; was beim Antippen geschieht, steht in sw.js
  if (here?.active) return here.showNotification("Hanafuda", options).catch(() => {});
  try { new Notification("Hanafuda", options).onclick = () => focus(); } catch { /* geht hier nicht */ }
}
document.addEventListener("visibilitychange", async () => {
  if (document.hidden) return;
  if (plain) document.title = plain;
  plain = null;
  if (allowed()) (await (await worker())?.getNotifications({ tag: TAG }))?.forEach((n) => n.close());
});
