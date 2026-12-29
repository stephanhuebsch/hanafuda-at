// Mondnacht: Die Wolken ziehen ganz langsam nach links. Was hinausgezogen ist, kommt rechts wieder herein. Wann, sagt js/breeze.js.
// Dafür gibt es den Himmel ohne Wolken und jede Wolkenbank einzeln, alles aus js/prints.js und anfangs genau dort, wo es auch im Bild ist.
import { drawParts } from "./backdrop.js";

const SPEED = [1, .78, 1.25, .88, 1.12]; // die Bänke ziehen verschieden schnell, sonst wirkt es wie ein einziges Blatt
const pace = (W) => 2 + W / 320; // CSS-Pixel je Sekunde: am Desktop über drei Minuten für die ganze Breite, am Handy zwei

// Zeichenfläche statt Bild: Sie ist schon fertig und braucht kein erneutes Entpacken
function plate(image, k, x, y) {
  const c = Object.assign(document.createElement("canvas"), { width: image.width, height: image.height });
  c.style.cssText = `left:${x}px;top:${y}px;width:${image.width / k}px;height:${image.height / k}px`;
  c.getContext("2d").drawImage(image, 0, 0);
  image.close();
  return c;
}

export async function build(at, el) {
  const { W, k } = at, parts = await drawParts(at);
  if (!parts) return null;
  const [sky, ...banks] = parts, high = sky.image.height / k;
  el.append(plate(sky.image, k, 0, 0));
  const moves = banks.map(({ x, y, image }, i) => {
    const w = image.width / k, all = W + w, c = plate(image, k, x, y), left = (x + w) / all; // left: Anteil des Wegs bis ganz hinaus
    el.append(c);
    const m = c.animate([
      { transform: "translate3d(0, 0, 0)", offset: 0 }, { transform: `translate3d(${-x - w}px, 0, 0)`, offset: left },
      { transform: `translate3d(${W - x}px, 0, 0)`, offset: left }, { transform: "translate3d(0, 0, 0)", offset: 1 },
    ], { duration: all / (pace(W) * SPEED[i % SPEED.length]) * 1000, iterations: Infinity });
    m.pause();
    return m;
  });
  return { high, run: (on) => moves.forEach((m) => (on ? m.play() : m.pause())), end: () => moves.forEach((m) => m.cancel()) };
}
