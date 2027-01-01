// Zeichnet die Banner für die Kapitel der README, aufgerufen von banner.py in der laufenden App. Karten, Hüllen und Hintergründe kommen darum aus der
// App selbst und sehen genauso aus wie dort. shots: fertige Bilder von Bildschirmen und Regelblättern, die banner.py vorher macht (Name → Adresse).
const { DECK, cardById } = await import("../../js/cards.js");
const { DESIGNS, SLEEVES, renderBack, renderFace } = await import("../../js/designs.js");
const { drawPrint } = await import("../../js/backdrop.js");
const { opponentOf } = await import("../../js/opponents.js");

const TALL = 1600 / 976; // Höhe einer Karte je Breite
let W, H, stage;

function add(css, into = stage) {
  const e = document.createElement("div");
  e.style.cssText = `position: absolute; ${css}`;
  into.append(e);
  return e;
}
function image(src, x, y, w, h, into = stage, css = "") {
  const img = document.createElement("img");
  img.src = src;
  img.style.cssText = `position: absolute; left: ${x}px; top: ${y}px; width: ${w}px; height: ${h}px; max-width: none; ${css}`;
  into.append(img);
}
// Eine Karte mit der Mitte bei x, y und der Breite w
function place(face, x, y, w, turn, into, css) {
  const h = w * TALL;
  Object.assign(face.style, { boxShadow: "none", transform: "none", backfaceVisibility: "visible" }); // eine Rückseite wäre sonst weggedreht
  for (const img of face.querySelectorAll("img")) img.src = img.src.replace("/klein/", "/");
  add(`--w: ${w}px; left: ${x - w / 2}px; top: ${y - h / 2}px; width: ${w}px; height: ${h}px; transform: rotate(${turn}deg); border-radius: ${w * .05}px;
    box-shadow: 0 1px 2px rgb(0 0 0 / .35), 0 ${w * .045}px ${w * .12}px rgb(0 0 0 / .42); ${css}`, into).append(face);
}
const card = (id, x, y, w, turn = 0, into = stage, css = "", design = "mantia") => place(renderFace(cardById(id), DESIGNS.find((d) => d.id === design)), x, y, w, turn, into, css);
const back = (sleeve, x, y, w, into) => place(renderBack(undefined, SLEEVES.find((s) => s.id === sleeve)), x, y, w, 0, into, "");
// Ein Hintergrund der App
async function print(id) {
  const { blob } = await drawPrint({ id, night: false, W, H, k: 2 }).then((r) => (r.blob ? r : { blob: r }));
  image(URL.createObjectURL(blob), 0, 0, W, H);
}
// Eine Ebene, schräg im Raum. Darauf ist alles groß gezeichnet und dann verkleinert, sonst wäre es unscharf
const plane = (scale, lean, turn, down = 0) => add(`left: ${W / 2}px; top: ${H / 2 + down}px; transform: perspective(1500px) rotateX(${lean}deg) rotateZ(${turn}deg) scale(${scale})`);
const edges = () => add("inset: 0; background: radial-gradient(75% 105% at 50% 50%, transparent 62%, rgb(10 11 18 / .5))"); // am Rand etwas dunkler
const NIGHT = "radial-gradient(90% 120% at 50% 40%, #2b3150, #10121c)";

const BANNERS = {
  // Die acht Figuren, jede in einem schrägen Streifen, der Kopf überall gleich groß
  spielen() {
    const ids = ["wildschwein", "kranich", "dichter", "reh", "phoenix", "kuckuck", "schwalbe", "wildgans"];
    const HEAD = 62, EDGE = 52, slant = 28, step = (W + slant) / ids.length, w = step + slant; // EDGE: Der schwarze Rand der Karte bleibt draußen
    stage.style.background = "#f6efe0";
    ids.forEach((id, i) => {
      const [file, x, y, r, tone] = opponentOf(id).face, z = HEAD / r;
      const strip = add(`left: ${i * step - slant}px; top: 0; width: ${w}px; height: ${H}px; background: ${tone};
        clip-path: polygon(${slant + 1.5}px 0, ${w - 1.5}px 0, ${step - 1.5}px 100%, 1.5px 100%)`);
      const atX = Math.min(Math.max(w / 2, w - (976 - EDGE - x) * z), (x - EDGE) * z), atY = Math.max(Math.min(H * .49, (y - EDGE) * z), H - (1600 - EDGE - y) * z);
      image(`vendor/cards-mantia/${file}.svg`, atX - x * z, atY - y * z, 976 * z, 1600 * z, strip, "mix-blend-mode: multiply;");
    });
  },

  // Die Regelblätter zum Ausdrucken, in allen drei Sprachen
  async lernen(shots) {
    await print("herbstlaub");
    const w = 214, h = w * Math.SQRT2;
    for (const [name, x, y, turn] of [["hachi-hachi-ja", 78, 196, -9], ["koi-koi-de", 258, 186, -4.5], ["hachi-hachi-de", 622, 186, 4], ["koi-koi-ja", 802, 197, 9], ["koi-koi-en", 440, 178, -.6]]) {
      image(shots[name], x - w / 2, y - h / 2, w, h, stage, `transform: rotate(${turn}deg); border-radius: 2px; box-shadow: 0 1px 3px rgb(0 0 0 / .4), 0 8px 20px rgb(0 0 0 / .42);`);
    }
    card("08-hikari", 168, 160, 66, -15);
    card("03-hikari", 712, 162, 66, 13);
  },

  // Der Kranich in vielen Designs. Ganz zu sehen ist nur die mittlere Reihe, dorthin gehören die schönsten; ähnliche nie nebeneinander
  sammeln() {
    const w = 280, gap = 22;
    stage.style.background = NIGHT;
    const wall = plane(.35, 18, -6, 2);
    [
      ["plakat", "mantia", "panorama", "holzschnitt", "blech", "strich", "porzellan", "nebel", "bauhaus", "buehne", "origami"],
      ["showa", "rinpa", "ukiyoe", "nebuta", "buntstift", "kanzashi", "buntglas", "wolle", "aquarell", "stickerei", "neon"],
      ["goldwolken", "schwarz", "rot", "manga", "scherenschnitt", "pixel", "gold", "pop", "gruen", "tusche", "schrift-schwarz"],
    ].forEach((row, j) => row.forEach((id, i) => card("01-hikari", (i - (j === 1 ? 5 : 4.5)) * (w + gap), (j - 1) * (w * TALL + gap), w, 0, wall, "", id)));
    edges();
  },

  // Dieselbe App auf vier Geräten, in drei Sprachen
  async ueberall(shots) {
    await print("wellen");
    add("inset: 0; background: linear-gradient(rgb(12 20 40 / .1), rgb(12 20 40 / .55))");
    add("left: 40px; right: 40px; top: 192px; height: 20px; border-radius: 50%; background: rgb(0 0 0 / .55); filter: blur(9px)");
    for (const [name, x, y, w, h, round, frame] of [["handy-de", 72, 30, 76, 165, 10, 5], ["tablet-de", 190, 41, 220, 153, 6, 7], ["laptop-en", 462, 17, 272, 170, 4, 6], ["handy-ja", 786, 48, 68, 147, 9, 5]]) {
      const device = add(`left: ${x - frame}px; top: ${y - frame}px; padding: ${frame}px; width: ${w}px; height: ${h}px; box-sizing: content-box; border-radius: ${round + frame}px;
        background: #0b0c10; box-shadow: inset 0 0 0 1px #4a4e5a, 0 8px 20px rgb(0 0 0 / .5)`);
      image(shots[name], frame, frame, w, h, device, `border-radius: ${round}px; object-fit: cover;`);
    }
    add("left: 437px; top: 191px; width: 322px; height: 10px; border-radius: 2px 2px 10px 10px; background: linear-gradient(#c9ccd4, #80848f)");
    add("left: 566px; top: 191px; width: 64px; height: 4px; border-radius: 0 0 6px 6px; background: #6d717c");
  },

  // Alle Karten sind verdeckt, nur die eigene nicht
  daten() {
    const w = 250, gap = 22;
    stage.style.background = NIGHT;
    const wall = plane(.34, 18, -6, 2);
    for (let j = -1; j <= 1; j++) for (let i = -6; i <= 6; i++) if (i || j) back("lack", (i + (j ? .5 : 0)) * (w + gap), j * (w * TALL + gap), w, wall);
    card("01-hikari", 0, -8, w * 1.2, 5, wall, "box-shadow: 0 0 90px 24px rgb(255 214 130 / .55), 0 40px 60px rgb(0 0 0 / .6);");
    edges();
  },

  // Karten auf dem Quelltext der Spielregeln
  async entwickler() {
    const COLORS = ["#7f8aa8", "#b9d98b", "#ff8f7a", "#ffcf6b", "#8ecbff"]; // Kommentar, Text, Schlüsselwort, Zahl, Funktion
    const PARTS = /(\/\/.*$)|("[^"]*"|`[^`]*`)|\b(export|const|let|function|return|if|else|for|of|import|from|async|await|new|null|true|false)\b|\b(\d+)\b|\b([a-zA-Z]+)(?=\()/g;
    const paint = (line) => line.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(PARTS, (part, ...kinds) => `<span style="color: ${COLORS[kinds.findIndex((k) => k !== undefined)]}">${part}</span>`);
    stage.style.background = "#12141f";
    const desk = plane(.44, 16, -5);
    for (const [file, from, x] of [["capture", 14, -1160], ["koikoi-engine", 20, 20]]) {
      const lines = (await (await fetch(`js/${file}.js`)).text()).split("\n").filter((line) => line.trim());
      add(`left: ${x}px; top: -420px; width: 1130px; overflow: hidden; white-space: pre; font: 500 21px/30px "Noto Sans Mono", monospace; color: #e3e6f2`, desk).innerHTML = lines.slice(from, from + 30).map(paint).join("\n");
    }
    [["01-hikari", 16, -5], ["06-tane", -34, 4], ["08-hikari", 20, -3], ["11-hikari", -26, 3], ["10-tane", 22, -4], ["12-hikari", -20, 5]].forEach(([id, y, turn], i) => card(id, (i - 2.5) * 320, y, 210, turn, desk, "box-shadow: 0 24px 44px rgb(0 0 0 / .65);"));
    edges();
  },
};

export const NAMES = Object.keys(BANNERS);
export async function draw(name, width, height, shots) {
  stage?.remove();
  [W, H] = [width, height];
  stage = document.createElement("div");
  stage.style.cssText = `position: fixed; z-index: 99999; inset: 0 auto auto 0; width: ${W}px; height: ${H}px; overflow: hidden; contain: strict`;
  document.body.append(stage);
  await BANNERS[name](shots);
  await Promise.all([...stage.querySelectorAll("img")].map((img) => img.decode()));
}
