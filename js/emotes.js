// Sprüche in einer Partie gegen Menschen: ein Knopf an der eigenen Tafel öffnet die Auswahl, und was jemand sagt, steht als Blase neben seiner
// Tafel. Es gibt nur diese; jeder liest sie in seiner Sprache. Frei schreiben kann man nicht, also muss auch niemand etwas löschen.
import { icon } from "./designs.js";
import { el } from "./dialogs.js";
import { t } from "./i18n.js";
import { play } from "./sound.js";
import * as store from "./store.js";

const EMOTES = ["hallo", "glueck", "schoen", "gut", "wow", "ups", "danke", "moment"]; // wie in server/konten/partien.mjs
const STAYS = 3800, PAUSE = 2000; // Millisekunden, die eine Blase steht und bis zum nächsten Spruch vergehen
const SIZE = 32; // des Knopfs

// Liefert say(wer, id) für das, was der Server meldet, und place(plate, wide), damit alles bei den Tafeln steht
export function createEmotes(root, link) {
  let where = null, said = 0;
  const button = el("button", "emote-btn", icon("message-circle"));
  button.type = "button";
  const panel = el("div", "emotes");
  panel.hidden = true;
  panel.setAttribute("role", "group");
  const bubbles = [0, ...link.foes.map((_, i) => i + 1)].map((who) => {
    const b = el("p", `bubble who-${who}`);
    b.hidden = true;
    b.setAttribute("role", "status");
    return b;
  });
  root.append(button, panel, ...bubbles);

  function open(on) {
    panel.hidden = !on;
    button.setAttribute("aria-expanded", String(on));
    if (!on) return;
    play("auf");
    const muted = el("button", "emote-mute", t(store.get("emotes") ? "emote.mute" : "emote.unmute"));
    muted.type = "button";
    muted.addEventListener("click", () => { store.set("emotes", !store.get("emotes")); open(false); button.focus(); });
    panel.replaceChildren(...EMOTES.map((id) => {
      const b = el("button", "emote", t(`emote.${id}`));
      b.type = "button";
      b.addEventListener("click", () => {
        open(false);
        button.focus({ preventScroll: true });
        if (Date.now() - said < PAUSE) return play("gehtnicht");
        said = Date.now();
        link.say(id);
        if (id === "gut") store.reach("m-spruch");
      });
      return b;
    }), muted);
    if (document.documentElement.dataset.keys !== undefined) panel.firstChild.focus();
  }
  button.addEventListener("click", () => open(panel.hidden));
  root.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || panel.hidden) return;
    e.stopPropagation();
    open(false);
    button.focus();
  });
  root.addEventListener("pointerdown", (e) => { if (!panel.hidden && !panel.contains(e.target) && !button.contains(e.target)) open(false); });

  return {
    say(who, id) {
      if (!EMOTES.includes(id) || (who && !store.get("emotes"))) return;
      const b = bubbles[who];
      b.textContent = t(`emote.${id}`);
      b.hidden = false;
      b.getAnimations().forEach((a) => a.cancel());
      play("ueber");
      b.animate({ opacity: [0, 1, 1, 0], scale: [.6, 1, 1, .96], offset: [0, .05, .93, 1] }, { duration: STAYS }).finished.then(() => { b.hidden = true; }, () => {});
    },
    place(plate, wide) {
      where = bubbles.map((_, who) => plate(who));
      const [{ x, y, w, h }] = where;
      button.setAttribute("aria-label", button.title = t("emotes"));
      panel.setAttribute("aria-label", t("emotes"));
      // Hoch an der oberen Ecke, an der unteren läge die Hand darüber
      button.style.transform = `translate(${x + w - SIZE * .55}px, ${wide ? y + h - SIZE * .55 : y - SIZE * .4}px)`;
      // Quer steht die Auswahl neben der Tafel, hoch darüber
      Object.assign(panel.style, wide ? { left: `${x + w + 20}px`, bottom: "10px" } : { left: `${Math.max(8, x - 8)}px`, bottom: `${root.clientHeight - y + 10}px` });
      bubbles.forEach((b, who) => {
        // Eine Tafel in der rechten Hälfte hat ihre Blase links. Hoch ist zwischen zwei Gegnern kein Platz für beide, da stehen sie darunter
        const p = where[who], left = p.x > root.clientWidth / 2, below = !wide && who > 0 && bubbles.length > 2, side = below ? -4 - p.w : 12;
        b.classList.toggle("left", left);
        b.classList.toggle("below", below);
        Object.assign(b.style, { left: left ? "" : `${Math.max(8, p.x + p.w + side)}px`, right: left ? `${Math.max(8, root.clientWidth - p.x + side)}px` : "", top: `${below ? p.y + p.h + 22 : p.y + p.h / 2}px` });
      });
    },
  };
}
