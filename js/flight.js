// Eine Karte wird groß und fliegt wieder zurück, überall gleich: von der Hand auf der Startseite und am Spieltisch (ihr Platz ist dort ein CardSprite)
// und aus dem Raster der Sammlung (dort ist es eine .mini). Hinaus geht es in einer festen Bewegung. Zurück tragen sie Federn: Sie nehmen den Schwung
// eines Wischens mit, und am Ziel schwingt die Karte kurz nach. Der ganze Flug wird vorher ausgerechnet und läuft als Animation: Das Gerät führt ihn
// weiter, auch wenn die Seite gerade mit etwas anderem beschäftigt ist.
//
// Es fliegt ein Element (mover), in dessen Mitte die große Karte steckt (.big-card): in js/viewer.js ihr Platz im Streifen oder .viewer-fly.
import { copyFoils } from "./foil.js";
import { Spring } from "./table.js";

const OUT = 380; // Millisekunden für den Hinflug
const BEAT = 1 / 60; // so viele Sekunden liegen zwischen zwei ausgerechneten Stellen
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const flights = new WeakMap(); // was zu einem Element gerade fliegt

const cardIn = (mover) => mover.querySelector(":scope > .big-card");
const middle = (box) => ({ x: box.left + box.width / 2, y: box.top + box.height / 2 });

// Wo die große Karte gerade ist, auch mitten im Flug: ihre Mitte am Bildschirm, Breite und Drehung. rest: wo sie ohne jede Bewegung stünde
export function stance(mover) {
  const { a, b, e, f } = new DOMMatrix(getComputedStyle(mover).transform), { x, y } = middle(mover.getBoundingClientRect());
  const w = parseFloat(getComputedStyle(cardIn(mover)).width); // offsetWidth ist gerundet, damit landete sie knapp daneben
  return { x, y, w: w * Math.hypot(a, b), angle: Math.atan2(b, a) * 180 / Math.PI, rest: { x: x - e, y: y - f, w } };
}

// Dasselbe für ihren Platz
function spot(place) {
  const box = (place.el || place).getBoundingClientRect();
  return { ...middle(box), w: box.width, angle: place.angle?.value || 0 };
}

const css = ({ x, y, w, angle }, rest) => `translate(${(x - rest.x).toFixed(2)}px, ${(y - rest.y).toFixed(2)}px) rotate(${angle.toFixed(2)}deg) scale(${(w / rest.w).toFixed(4)})`;

// Groß wirft eine Karte einen anderen Schatten als an ihrem Platz. Im Flug geht der eine in den anderen über, sonst spränge er beim Tausch. Es sind zwei
// Ebenen, die ineinander überblenden: Einen Schatten zu verändern hieße, ihn in jedem Bild neu zu malen. Der vom Platz ist um so viel größer, wie die
// Karte noch schrumpft. share: wie sehr es der vom Platz ist, 0 bis 1
function shades(mover, place, zoom, angle, share, timing) {
  const large = document.createElement("div"), small = document.createElement("div");
  let strength = 1;
  large.className = small.className = "shade";
  if (place.shadow) { // am Tisch ein Bild, 2px tiefer, s. paint() in table.js
    const own = getComputedStyle(place.shadow), rad = angle * Math.PI / 180;
    strength = own.visibility === "hidden" ? 0 : +own.opacity;
    small.className = "shadow";
    small.style.translate = `${2 * Math.sin(rad) * zoom}px ${2 * Math.cos(rad) * zoom}px`;
  } else {
    small.style.boxShadow = getComputedStyle(place.firstChild).boxShadow.replace(/(-?[\d.]+)px/g, (_, n) => `${n * zoom}px`);
  }
  mover.append(small, large);
  mover.classList.add("flying");
  return { nodes: [small, large], runs: [small.animate({ opacity: share.map((v) => v * strength) }, timing), large.animate({ opacity: share.map((v) => 1 - v) }, timing)] };
}

// Groß trägt eine Karte auch ein viel feineres Bild als an ihrem Platz. Auf ein Viertel verkleinert flimmert es am Handy (Streifen, gleißende Ränder),
// und beim Tausch spränge es um. Darum liegt über ihr eine Kopie der Karte von ihrem Platz, in deren Größe gemalt und so weit vergrößert, wie die
// große noch schrumpft: Am Platz ist sie Punkt für Punkt dieselbe. opacity: wie weit sie die große verdeckt · pose: s. flyHome()
function likeness(mover, place, zoom, opacity, timing, pose = ["", ""]) {
  const node = document.createElement("div"), own = place.body || place.firstChild, copy = own.cloneNode(true);
  for (const img of copy.querySelectorAll("img")) img.decoding = "sync"; // sonst fehlt das Bild kurz
  copyFoils(own, copy);
  copy.classList.remove("up", "under"); // umgedreht sieht man beide Seiten
  copy.style.opacity = "";
  node.className = "likeness";
  node.style.setProperty("--w", `${parseFloat(getComputedStyle(cardIn(mover)).width) / zoom}px`);
  node.append(copy);
  mover.append(node);
  // Die Vergrößerung steht nur in der Animation: Bei einem festen Wert dürfte der Browser die Kopie gleich so groß malen, dann flimmerte sie ebenso
  return { node, runs: [node.animate({ opacity }, timing), copy.animate({ transform: pose.map((at) => `${at} scale(${zoom})`) }, timing)] };
}

// Kein Flug mehr: Die Karte steht, wo sie ohne ihn stünde
function clear(mover) {
  const flight = flights.get(mover);
  if (!flight) return;
  flights.delete(mover);
  flight.runs.forEach((run) => run.cancel());
  flight.nodes.forEach((node) => node.remove());
  mover.classList.remove("flying", "turns");
}

// Von ihrem Platz heran. run: die Animation; ist sie fertig, räumt alles von selbst auf
export function flyOut(mover, place) {
  clear(mover);
  const { rest } = stance(mover), from = spot(place), duration = calm.matches ? 0 : OUT;
  const zoom = rest.w / from.w, timing = { duration, easing: "ease-out", fill: "forwards" };
  const { nodes, runs } = shades(mover, place, zoom, from.angle, [1, 0], timing), like = likeness(mover, place, zoom, [1, 0], { ...timing, duration: duration * .4 });
  const run = mover.animate({ transform: [css(from, rest), "none"] }, { duration, easing: "cubic-bezier(.2, 1.12, .35, 1)" });
  const flight = { run, runs: [run, ...runs, ...like.runs], nodes: [...nodes, like.node] };
  flights.set(mover, flight);
  run.finished.then(() => { if (flights.get(mover) === flight) clear(mover); }, () => {}); // abgebrochen: Sie fliegt schon wieder zurück
  return flight;
}

// Zurück auf ihren Platz, von dort, wo sie gerade ist. from: stance() eines anderen Elements, wenn dieses hier dessen Karte übernimmt
// vy: Schwung nach oben oder unten in Pixeln je Sekunde · tilt: so weit ist sie geneigt, [rotateX, rotateY] in Grad · flip, side: so weit ist sie
// umgedreht, und welche Seite an ihrem Platz oben liegt. landed erfüllt sich, wenn sie ruht; stehen bleibt sie bis dahin, dass jemand mover wegnimmt
export function flyHome(mover, place, { from = stance(mover), vy = 0, tilt = [0, 0], flip = 0, side = 0 } = {}) {
  clear(mover);
  mover.style.transform = "";
  const { rest } = stance(mover), card = cardIn(mover);
  let home = spot(place); // ihr Platz im letzten Bild
  const x = new Spring(from.x, 260, 23), y = new Spring(from.y, 260, 23), size = new Spring(from.w / rest.w, 260, 25), angle = new Spring(from.angle, 260, 25);
  const turn = new Spring(flip, 260, 28), tiltX = new Spring(tilt[0], 200, 20), tiltY = new Spring(tilt[1], 200, 20);
  const springs = [x, y, size, angle, turn, tiltX, tiltY];
  const aim = () => { x.to = home.x; y.to = home.y; size.to = home.w / rest.w; angle.to = home.angle; };
  const move = (dt) => { const steps = Math.ceil(dt / .004); for (const s of springs) for (let i = 0; i < steps; i++) s.step(dt / steps); };
  const there = () => x.resting(.3) && y.resting(.3) && size.resting(.002) && angle.resting(.1) && [turn, tiltX, tiltY].every((s) => s.resting(.3));
  const lie = (at = rest) => css({ x: x.value, y: y.value, w: size.value * rest.w, angle: angle.value }, at);
  y.velocity = vy;
  turn.to = side;
  tiltX.to = tiltY.to = 0;
  aim();

  const path = [], pose = [], share = [], marks = [], start = size.value; // Stelle für Stelle: Lage, Neigung, wie klein sie schon ist (0 bis 1), Stand der Federn
  const mark = () => {
    path.push(lie());
    pose.push(`perspective(1200px) rotateX(${tiltX.value.toFixed(2)}deg) rotateY(${(tiltY.value + turn.value).toFixed(2)}deg)`);
    share.push(size.to < start ? Math.min(1, Math.max(0, (start - size.value) / (start - size.to))) : 1);
    marks.push(springs.map((s) => [s.value, s.velocity]));
  };
  mark();
  do { move(BEAT); mark(); } while (!there() && path.length < 240);
  for (const s of springs) s.jump(s.to); // auf den Punkt genau, sonst zuckte sie beim Tausch gegen die an ihrem Platz noch ein wenig
  mark();

  const timing = { duration: calm.matches ? 0 : (path.length - 1) * BEAT * 1000, fill: "both" };
  const zoom = rest.w / home.w, turned = flip || side || Math.hypot(...tilt) > .05;
  const { nodes, runs } = shades(mover, place, zoom, home.angle, share, timing);
  const alike = share.map((v) => Math.min(1, Math.max(0, (v - .4) / .4))), like = likeness(mover, place, zoom, alike, timing, turned ? pose : undefined);
  runs.push(...like.runs, card.animate({ visibility: alike.map((v) => (v === 1 ? "hidden" : "visible")) }, timing)); // ganz verdeckt sähe ihr Rand noch hervor. Nie über die Deckkraft: Damit wäre sie flach, und man sähe beim Umdrehen die Vorderseite von hinten
  mover.classList.toggle("turns", !!(flip || side)); // ohne das sähe man die Vorderseite spiegelverkehrt durch
  if (turned) for (const node of [card, ...nodes]) runs.push(node.animate({ transform: pose }, timing));
  const run = mover.animate({ transform: path }, timing);
  const flight = { run, runs: [run, ...runs], nodes: [...nodes, like.node] };
  flights.set(mover, flight);
  flight.landed = new Promise((done) => {
    run.finished.then(done, () => {}); // abgebrochen: s. unten
    if (!place.el) ride(done);
  });
  return flight;

  // Scrollt man inzwischen, fährt die Karte mit dem Raster mit. Ab da rechnen wieder die Federn, wo sie liegt, und sie hängt an ihrem Platz: iOS scrollt
  // der Seite voraus, und sie zitterte sonst hinterher
  function ride(done) {
    let last = 0, riding = false;
    requestAnimationFrame(function step(now) {
      if (flights.get(mover) !== flight || !mover.isConnected || (!riding && run.playState === "finished")) return;
      const to = spot(place), moved = [to.x - home.x, to.y - home.y];
      if (!riding && (moved[0] || moved[1])) {
        riding = true;
        last = now - 1;
        const at = marks[Math.min(marks.length - 1, Math.round((run.currentTime || 0) / 1000 / BEAT))];
        springs.forEach((s, i) => { [s.value, s.velocity] = at[i]; });
        mover.style.setProperty("--w", `${rest.w}px`);
        place.classList.add("landing");
        place.append(mover);
        run.cancel();
      }
      if (riding) {
        // Liefe nur das Ziel davon, jagte die Feder ihm nach und schwänge auf und ab
        x.value += moved[0];
        y.value += moved[1];
        home = to;
        aim();
        move(Math.min(.05, Math.max(.001, (now - last) / 1000)));
        last = now;
        const { left, top } = place.getBoundingClientRect(); // von hier aus gerechnet liegt sie jetzt, vorher von der Ecke des Bildschirms
        mover.style.transform = lie({ x: left + rest.x, y: top + rest.y, w: rest.w });
        if (there()) return done();
      }
      requestAnimationFrame(step);
    });
  }
}
