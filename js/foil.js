// Veredelte Karten: malt Perlglanz, Goldstaub, Eissplitter und Goldlack (Aussehen: js/foil-glsl.js) auf eine Leinwand über dem Kartenbild.
//
// Ein einziger, unsichtbarer WebGL-Bereich malt alle Karten nacheinander, das Ergebnis wird auf die Leinwand der Karte kopiert
// (Browser erlauben nur wenige WebGL-Bereiche). Neu gemalt wird eine Karte nur, wenn sie sich neigt, und je Bild nur so viel,
// wie BUDGET erlaubt; am längsten überholte zuerst. Bis eine Leinwand gemalt ist, sieht man darunter die schlichte Karte.
//
// Im animierten Design (js/alive.js) bewegt sich außerdem das Bild: in der Großansicht immer, auf dem Tisch reihum einige wenige
// Karten für ein paar Sekunden, s. choose(). Unveredelt haben sie die Veredelung „plain“; ihre Leinwand ist leer, solange sie ruhen.
// Beim Buntglas ist es das Licht hinter den Scheiben, nur in der Großansicht, bei der Stickerei das Funkeln der Goldfäden
//
// Hinter den Karten der Designs mit room öffnet sich in der Großansicht ein Raum (js/room.js), sobald man einen Augenblick bei der Karte bleibt.
// Ungeneigt sieht er genauso aus wie das Kartenbild darunter. Veredelt wird dann, was man in ihm sieht, statt des Bildes
//
// Bei den Designs mit leap tritt stattdessen etwas aus der Karte heraus (js/leap.js), auch über ihren Rand. Ihre Leinwand ist in der Großansicht darum ringsum
// um PAD größer als die Karte (.leaps in style.css). Für alles hier ist es sonst ein Raum wie jeder andere
import { pose } from "./alive.js";
import { note } from "./log.js";
import { FRAGMENTS, PAD, VERTEX } from "./foil-glsl.js";

const RATIO = 1.63867;
const BUDGET = 700000; // Bildpunkte je Bild; eine Karte wird immer gemalt
const STEP = .012; // Neigung in Bogenmaß, ab der es sich zu malen lohnt
const SMALL = 400, BIG = 1000; // Breite des Kartenbilds am Tisch und in der Großansicht
const LEAP = [1440, 1000]; // größte Breite einer Leinwand mit PAD, am Computer und an Geräten mit Touchscreen
const KEEP = { small: 56, big: 6 }; // so viele bleiben im Speicher der Grafikkarte, s. clean()
const AT_ONCE = 3, PACE = 30, IDLE = 28; // so viele kleine Karten bewegen sich gleichzeitig, und so viele ms liegen zwischen ihren Bildern; IDLE: s. resting()
const EASE = 800; // ms, bis eine Bewegung voll da ist oder wieder ruht
const REST = [.10, -.08]; // So liegt eine Karte, die niemand neigt
const BARE = "goldstaub"; // liegt nur auf Teilen der Karte und braucht ihr Bild nicht
const STAY = 250; // ms, bis sich ein Raum öffnet: Wer blättert, braucht ihn nicht
const WARM = 1500; // ms, bis die übrigen Veredelungen an die Reihe kommen, s. warmUp()
const calm = matchMedia("(prefers-reduced-motion: reduce)"), touch = matchMedia("(pointer: coarse)");

// Leinwand → { canvas, finish, look, w, h, lean, drawn }; im animierten Design dazu force: wie stark es sich gerade bewegt (0 bis
// 1), left: wie lange noch (ms), at: wann zuletzt gemalt; mit Raum dazu room, turn: Neigung in Grad, since: seit wann sie in der Mitte liegt
const states = new WeakMap();
const movers = new Set(); // Leinwände auf der Seite, auf denen sich von Zeit zu Zeit etwas bewegt, s. choose()
const rooms = new Set(); // Leinwände, hinter denen ein Raum offen ist oder sich gerade öffnet: höchstens zwei
const waiting = new Set(), seeds = new Map(), looks = new Map();
let gl, board, frame = 0, living = null, view = [innerWidth, innerHeight];
// Wie fein die große Karte gemalt wird, je Art für sich: 1 ist ganz fein, COARSE das Gröbste, s. govern()
const grades = { leap: 1, room: 1, foil: 1 }, COARSE = .42, PLAIN = .7; // unter PLAIN bekommen auch die Körper weniger Dreiecke
let beat = 17, sure = false, watched = null, slow = 0, pace = 17, steps = [], best = 99; // beat: so viele ms liegen am Display zwischen zwei Bildern, sure: gemessen
let stuck = 0, flat = false; // so oft hintereinander stand mit offenem Raum die Seite; ob das Gerät zu langsam für Räume ist

export const canFoil = () => !!context();

// Übersetzt schon die Shader dieser Veredelungen, für Ansichten, in denen man sie wählt; [] hört damit auf. Jeder hält die Grafikkarte bis zu einer Viertelsekunde auf, und so lange stünde
// eine Karte, die sich bewegt. Darum erst, wenn die Karte angekommen ist und ruhig daliegt, und einen nach dem anderen. Wählt man eine Veredelung vorher, kommt ihrer gleich an die Reihe
let cold = [], warming = 0;
const lights = new Set(); // die kleinen Shader der Veredelungen, die zu sehen sind: Wer so eine Karte groß macht, hat ihren dann schon, s. patternOf()
export function warmUp(finishes) {
  cold = [...finishes];
  clearTimeout(warming);
  warming = setTimeout(heat, WARM);
}
function heat() {
  const open = [...lights, ...cold].filter((id) => !programs[id]);
  if (!living && open.length) program(open.shift());
  if (open.length) warming = setTimeout(heat, living ? WARM : 250);
}

// Leinwand für eine Karte. look: { id, card, src, big, alive, light, room, leap }. Gleiche id heißt gleiches Bild, das
// teilen sich alle · card: ihre Karte · src, big: Bilddatei klein und groß; Schriftdecks haben keine, dann malt write() die
// Schrift ab · alive: animiertes Design · light: „glass“ für Buntglas, „thread“ für
// Goldfäden · room: Ordner mit dem Raum dahinter, leap: id des Designs, aus dem etwas heraustritt, beide nur in der Großansicht
export function foil(finish, look) {
  const canvas = document.createElement("canvas");
  canvas.className = `foil foil-${finish}`;
  canvas.width = canvas.height = 1;
  states.set(canvas, { canvas, finish, look, w: 0, h: 0, lean: REST, turn: [0, 0], drawn: null, force: 0, left: 0, at: 0, room: null });
  program(finish); // fängt schon an zu übersetzen
  if (finish !== "plain" && !programs[`${finish}+`]) { lights.add(`${finish}+`); clearTimeout(warming); warming = setTimeout(heat, WARM); }
  sizes.observe(canvas);
  return canvas;
}

// Neigung in Grad wie in rotateY und rotateX; x, y: Ort am Bildschirm in Pixeln, jeder sieht die Lampe etwas anders
export function lean(canvas, turnY, turnX, x = view[0] / 2, y = view[1] / 2) {
  const s = states.get(canvas), rad = Math.PI / 180 * 1.5;
  s.turn = [turnX, turnY];
  s.lean = [REST[0] + turnY * rad + (x / view[0] - .5) * .5, REST[1] - turnX * rad + (y / view[1] - .5) * .4];
  if (s.finish !== "plain" && (!s.drawn || off(s) > STEP)) request(s);
}

// Bei dieser Karte wandert das Licht langsam von selbst, und im animierten Design bewegt sie sich; null: bei keiner
export function enliven(canvas) {
  const next = canvas ? states.get(canvas) : null;
  if (living && living !== next && living.force) request(living); // kommt zur Ruhe
  if (next && next !== living) next.since = performance.now();
  living = next;
  if (living || rooms.size || patterns.size) wake();
}

// Fertig, sobald unter root alle Kartenbilder geladen und alle Leinwände gemalt sind, spätestens nach most Millisekunden
export function painted(root, most) {
  const next = () => new Promise(requestAnimationFrame);
  const open = () => [...root.querySelectorAll("canvas.foil")].some((c) => { const s = states.get(c); return s?.w && !s.drawn && !s.failed; });
  const all = async () => {
    await Promise.allSettled([...root.querySelectorAll("img")].map((img) => img.decode()));
    await next(); // erst danach kennt sizes die Größen
    do await next(); while (open() && !late);
  };
  let late = false;
  return Promise.race([all(), new Promise((done) => setTimeout(done, most)).then(() => { late = true; })]);
}

// cloneNode() kopiert Leinwände leer
export function copyFoils(from, to) {
  const copies = to.querySelectorAll("canvas.foil");
  from.querySelectorAll("canvas.foil").forEach((c, i) => { if (c.width > 1) copies[i].getContext("2d").drawImage(c, 0, 0); });
}

// Hält man eine Karte ruhig, wandert nur noch ganz langsam das Licht: Dafür genügt jedes zweite Bild, und das Handy bleibt kühl. Heiß gelaufen,
// würde es langsamer. Nur wo sich im Bild selbst etwas bewegt (animiertes Design, Räume), braucht es alle
const resting = (s) => !s.look.alive && !s.look.room && (!s.look.leap || s.force === 1) && s.drawn && off(s) < .0007;
const gradeOf = (s) => (s.look.leap ? "leap" : s.look.room ? "room" : "foil");
const deep = (s) => s.look.room || s.look.leap;
const padOf = (s) => (s.look.leap ? [PAD, PAD / RATIO] : [0, 0]);
const ratioOf = (s) => RATIO * (1 + 2 * padOf(s)[1]) / (1 + 2 * padOf(s)[0]);
const off = (s) => Math.hypot(s.lean[0] - s.drawn[0], s.lean[1] - s.drawn[1]);
const key = (s) => `${s.finish} ${s.look.id}`;
function request(s) { waiting.add(s); wake(); }
function wake() { frame ||= requestAnimationFrame(tick); }
addEventListener("resize", () => { view = [innerWidth, innerHeight]; });
document.addEventListener("visibilitychange", () => { if (living && !document.hidden) wake(); });

// Sobald eine Leinwand auf der Seite liegt, kennt man ihre Größe. Bis das Bild fertig ist, zeigt sie dieselbe Karte vom Tisch
const sizes = new ResizeObserver((entries) => {
  for (const { target, contentRect: r } of entries) {
    const s = states.get(target), w = Math.min(Math.round(r.width * Math.min(devicePixelRatio, 3)), s.look.leap ? LEAP[+touch.matches] : BIG);
    if ((s.look.alive || s.look.light === "thread") && r.width) { movers.add(s); choosing ||= setTimeout(choose, 1500); }
    if (!r.width || w === s.w) continue;
    if (s.finish === "plain") { // liegt still: Das Kartenbild darunter genügt
      Object.assign(s, { w, h: Math.round(w * ratioOf(s)), drawn: REST });
      if (s.force) request(s);
      continue;
    }
    const had = s.canvas.width > 1 && s.drawn ? Object.assign(document.createElement("canvas"), { width: s.w, height: s.h }) : null;
    had?.getContext("2d").drawImage(s.canvas, 0, 0);
    const seed = had || seeds.get(key(s));
    Object.assign(s, { w, h: Math.round(w * ratioOf(s)), drawn: null });
    Object.assign(s.canvas, { width: w, height: s.h });
    if (seed) s.canvas.getContext("2d").drawImage(seed, 0, 0, w, s.h);
    if (s.finish === BARE && ready(program(s.finish))) draw(s, null); // braucht kein Bild und ist so nie nackt zu sehen
    else request(s);
  }
});

// ---- Animiertes Design und Goldfäden: Welche Karte am Tisch bewegt sich als Nächste? Nur eine, die man auch sieht
let choosing = 0, tired = 0, pause = 0; // tired: So oft kam die Grafikkarte dabei nicht nach. Dann bleibt der Tisch eine Minute still
function choose() {
  for (const s of movers) if (!s.canvas.isConnected) movers.delete(s);
  choosing = movers.size ? setTimeout(choose, 500 + Math.random() * 1300) : 0;
  if (document.hidden || calm.matches || performance.now() < pause || living?.look.alive || living?.look.light || (living && deep(living)) || !context()) return;
  const list = [...movers], busy = list.filter((s) => s.left > 0);
  if (busy.length >= AT_ONCE || !list.length) return; // leer: Die Karten sind inzwischen weg
  for (let tries = 0; tries < 8; tries++) {
    const s = list[Math.floor(Math.random() * list.length)];
    if (s.left > 0 || s === last || !seen(s.canvas)) continue;
    last = s;
    s.left = 4500 + Math.random() * 3500;
    program(s.finish);
    request(s);
    return;
  }
}
let last = null;
function seen(canvas) {
  const r = canvas.getBoundingClientRect();
  if (r.width < 40) return false;
  return [[.5, .5], [.2, .3], [.8, .3]].some(([x, y]) => {
    const hit = document.elementFromPoint(r.left + r.width * x, r.top + r.height * y);
    return hit && (canvas.parentElement.contains(hit) || (hit.contains(canvas) && hit.offsetWidth < r.width * 1.6));
  });
}
// Führt die Bewegung ein Stück weiter; false: Sie ist zu Ende
function stir(s, dt) {
  const on = s === living || s.left > 0;
  s.left = Math.max(0, s.left - dt);
  s.force = Math.min(Math.max(s.force + (on ? dt : -dt) / EASE, 0), 1);
  return on || s.force > 0;
}

// ---- Räume
let roomFile = null, leapFile = null; // js/room.js und js/leap.js, geladen beim ersten Mal
async function open(s) {
  const mine = s.room = {};
  rooms.add(s);
  note(`Raum: ${s.look.id}`);
  try {
    if (s.look.leap) {
      const { openLeap } = await (leapFile ||= import("./leap.js"));
      if (s.room === mine) s.room = openLeap(gl, s.look.leap, s.look.card);
      return;
    }
    const { openRoom } = await (roomFile ||= import("./room.js"));
    if (s.room === mine) s.room = openRoom(gl, s.look.room, s.look.card, touch.matches ? 704 : 832);
  } catch (e) { roomFile = leapFile = null; mine.failed = true; note("Raum geht nicht:", e.message); } // etwa offline: Es bleibt beim Bild
}
function shut(s) {
  s.room?.close?.();
  s.room = null;
  s.force = 0;
  rooms.delete(s);
  if (!rooms.size) { gl.deleteTexture(seenThrough?.tex || null); gl.deleteFramebuffer(seenThrough?.target || null); seenThrough = null; }
}
function roomOf(s, now) {
  if (!deep(s) || flat) return null;
  if (s === living && !s.room && now - s.since > STAY) open(s);
  if (s.room?.failed && !s.room.noted) { s.room.noted = true; note("Raum geht nicht:", s.room.why || ""); }
  return s.room?.ready ? s.room : null;
}
// Das Gerät schafft es nicht, etwa ohne Grafikkarte: Bis zum nächsten Start bleibt es überall beim fertigen Bild
function flatten() {
  flat = true;
  note("Raum: zu langsam für dieses Gerät");
  for (const s of [...rooms]) {
    shut(s);
    if (s.finish === "plain") s.canvas.width = s.canvas.height = 1;
    else request(s);
  }
}

// Das Muster einer Veredelung, für die große Karte einmal gerechnet und aufgehoben: wo Flocken, Splitter und Falten liegen. Es kostet das meiste und ändert sich nie. Danach genügt der
// kleine Shader, der nur das Licht darauf setzt. Solange er noch übersetzt wird und für alle kleinen Karten, rechnet der große alles. Zwei Karten, damit man hin und her blättern kann
const patterns = new Map(); // Veredelung, Karte und Größe → { first, second, target }
const PATTERNS = 2, SETTLED = 700; // ms, bis der kleine Shader übersetzt wird: vorher fliegt die Karte noch
function patternOf(s, w, h, pad, now) {
  if (s !== living || s.finish === "plain" || (!programs[`${s.finish}+`] && now - s.since < SETTLED) || !ready(program(`${s.finish}+`))) return null;
  const id = `${s.finish} ${s.look.card} ${w} ${h} ${pad[0]}`;
  let made = patterns.get(id);
  if (!made) {
    const sheet = () => {
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
      for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, name, gl.NEAREST);
      return tex;
    };
    gl.activeTexture(gl.TEXTURE0);
    made = { first: sheet(), second: sheet(), target: gl.createFramebuffer() };
    gl.bindTexture(gl.TEXTURE_2D, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, made.target);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, made.first, 0);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, made.second, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    const { p, at } = program(s.finish);
    gl.viewport(0, 0, w, h);
    gl.useProgram(p);
    gl.uniform1i(at.mode, 1); gl.uniform1i(at.zones, 0);
    gl.uniform2fv(at.pad, pad); gl.uniform1f(at.seed, seedOf(s.look.card)); gl.uniform1f(at.px, (1 + 2 * pad[0]) / w);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.uniform1i(at.mode, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  patterns.delete(id); patterns.set(id, made); // zuletzt gebraucht
  forget(PATTERNS);
  return made;
}
function forget(left) {
  for (const [id, made] of patterns) {
    if (patterns.size <= left) return;
    gl.deleteTexture(made.first); gl.deleteTexture(made.second); gl.deleteFramebuffer(made.target);
    patterns.delete(id);
  }
}

// Für veredelte Karten: malt den Raum in ein Bild, das die Folie dann statt des Kartenbilds nimmt
let seenThrough = null;
function through(room, w, h, how) {
  if (seenThrough?.w !== w) {
    if (seenThrough) { gl.deleteTexture(seenThrough.tex); gl.deleteFramebuffer(seenThrough.target); }
    const tex = gl.createTexture(), target = gl.createFramebuffer();
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    seenThrough = { tex, target, w };
  }
  gl.bindTexture(gl.TEXTURE_2D, null);
  gl.bindFramebuffer(gl.FRAMEBUFFER, seenThrough.target);
  gl.viewport(0, 0, w, h);
  room.draw(w, h, ...how, -1);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return seenThrough.tex;
}

// Kommt die Grafikkarte bei der großen Karte nicht mit, malt sie gröber, und zwar gleich so viel, wie fehlt: Flüssig geht vor fein. took: ms seit dem letzten Bild
function govern(took) {
  const kind = gradeOf(living), inside = living.room?.ready, grade = grades[kind];
  if (watched !== living) { watched = living; slow = stuck = 0; steps = []; best = 99; pace = beat; }
  if (deep(living) && !inside && !flat) { // noch liegt nur das fertige Bild da, das kostet nichts: So schnell ist also das Display. Im Stromsparmodus sind es oft nur 30 Bilder je Sekunde
    slow = 0;
    if (living.finish !== "plain" || [...rooms].some((s) => s !== living)) return; // beim Blättern malt noch die Karte davor
    steps = [...steps, took].slice(-3);
    if (steps.length === 3) best = Math.min(best, (steps[0] + steps[1] + steps[2]) / 3);
    return;
  }
  if (best < 60) { beat = Math.min(Math.max(best, 16.7), 34); pace = beat; sure = true; best = 99; }
  pace += (Math.min(took, 120) - pace) * .2;
  if (pace < beat * .8) beat = Math.max(pace, 16.7); // das Display kann mehr als gedacht, etwa weil es beim Messen gerade stockte
  slow = took > beat * 1.5 ? slow + 1 : Math.max(0, slow - .25); // mehr als jedes fünfte Bild fällt aus
  stuck = inside && took > (grade > .5 ? 200 : 100) ? stuck + 1 : 0;
  if (stuck > 2) return flatten();
  if (slow <= 8) return;
  if (grade > COARSE) {
    grades[kind] = Math.max(COARSE, grade * Math.min(Math.max(Math.sqrt(beat / pace) * .95, .5), .85));
    note("Großansicht gröber:", kind, grades[kind].toFixed(2), `${Math.round(pace)} ms`);
    slow = 0;
  // Auch grob nicht schneller, aber gleichmäßig, und das Display ist nicht gemessen: Dann zeigt es wohl selbst nur 30 Bilder je Sekunde. Also wieder fein
  } else if (!sure && pace < 40 && beat < 30) { beat = 33.4; grades[kind] = 1; slow = 0; }
  else if (inside && slow > 30 && pace > beat * 2.2) flatten();
}

// ---- Malen
let then = 0;
function tick(now) {
  frame = 0;
  if (!context() || gl.isContextLost()) return; // die Karten zeigen so lange ihr letztes Bild
  if (living && (!living.canvas.isConnected || (calm.matches && !deep(living)))) { living.force = 0; living = null; }
  if (living) {
    if (!document.hidden) { waiting.add(living); wake(); }
    govern(now - then);
  }
  if (!living && now - then < 1000) for (const s of waiting) if (s.at) { tired = now - then > 70 ? tired + 1 : Math.max(0, tired - .2); break; }
  if (tired > 25) { tired = 0; pause = now + 60000; }
  const dt = Math.min(now - then, 100);
  then = now;
  let left = BUDGET, loaded = 0;
  const list = [...waiting].sort((a, b) => (b.drawn ? off(b) : 9) - (a.drawn ? off(a) : 9));
  for (const s of list) {
    if (left <= 0) break;
    if (!s.canvas.isConnected || !s.w || s.failed) { waiting.delete(s); continue; }
    if (!ready(program(s.finish))) continue;
    const room = roomOf(s, now), alive = (s.look.alive || s.look.light || room) && (s === living || s.left > 0 || s.force > 0);
    if (s.finish === "plain" && !alive) { waiting.delete(s); continue; }
    const last = alive ? s.at : s === living && s.drawn ? s.last : 0;
    if (last && now - last < (s !== living ? PACE : resting(s) ? IDLE : 0)) { s.passed = (s.passed || 0) + dt; continue; }
    let look = null;
    if ((s.finish !== BARE || alive) && !(room && s.finish === "plain")) {
      look = lookOf(s);
      if (look.failed) { s.failed = true; s.force = s.left = 0; waiting.delete(s); continue; } // offline: bleibt schlicht
      if (!look.art) {
        if (!look.picture || loaded >= 3) continue; // lädt noch, oder: Mehr je Bild, und es ruckelt
        loaded++;
        prepare(look);
      }
    }
    waiting.delete(s);
    if (alive) {
      const on = stir(s, s.at ? dt + (s.passed || 0) : 0);
      Object.assign(s, { passed: 0, at: on ? now : 0 });
      if (on) waiting.add(s);
      else if (s.finish === "plain") { s.canvas.width = s.canvas.height = 1; continue; }
      else if (s.finish === BARE) look = null;
    }
    if (room?.still && s.finish === "plain" && s.force === 1 && s.canvas.width === s.w && s.shown?.every((a, i) => Math.abs(a - s.turn[i]) < .02)) continue; // nichts hat sich gerührt
    const at = s === living && !calm.matches ? [Math.sin(now / 2300) * .11, Math.sin(now / 3100 + 1) * .08] : [0, 0];
    left -= draw(s, look, at, now / 1000, room);
    s.last = now;
  }
  for (const s of rooms) if (!s.canvas.isConnected || (s !== living && !s.force)) shut(s);
  if (!living) forget(0);
  if (waiting.size) wake();
}

// Auf dem Tisch in doppelter Auflösung malen und verkleinern, sonst flimmern feine Muster. Liefert, wie viel gemalt wurde
function draw(s, look, [dx, dy] = [0, 0], t = 0, room = null) {
  const grade = s.w > SMALL || s === living || rooms.has(s) ? grades[gradeOf(s)] : 1, finer = s.w <= 170 ? 2 : s.w <= SMALL ? 1.5 * grade : grade, w = Math.round(s.w * finer), h = Math.round(w * ratioOf(s));
  if (board.width < w || board.height < h) Object.assign(board, { width: Math.max(w, board.width), height: Math.max(h, board.height) });
  const force = look || room ? s.force * s.force * (3 - 2 * s.force) : 0, pad = padOf(s), leaps = room && s.look.leap;
  let art = look?.art;
  if (room) {
    s.shown = s.turn;
    room.since ||= t;
    const how = [...s.turn.map((a) => a * force), ...(calm.matches ? [0, 0] : [t - room.since, force])];
    if (leaps) art = room.draw(w, h, how[0], how[1], force, grade < PLAIN);
    else if (look) art = through(room, w, h, how);
    else { gl.viewport(0, board.height - h, w, h); room.draw(w, h, ...how); return copy(s, w, h); }
  }
  const made = patternOf(s, w, h, pad, t * 1000), { p, at } = program(made ? `${s.finish}+` : s.finish);
  gl.viewport(0, board.height - h, w, h);
  gl.useProgram(p);
  if (made) {
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, made.first); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, made.second);
    gl.uniform1i(at.first, 1); gl.uniform1i(at.second, 2); gl.uniform1f(at.low, board.height - h);
  }
  if (art) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, art); }
  gl.uniform2fv(at.pad, pad); gl.uniform2fv(at.held, leaps ? pad : [0, 0]); gl.uniform1f(at.outside, leaps ? force : 0);
  const moves = force > 0 && s.look.alive && pose(s.look.card, t, force * (s.w <= SMALL ? 1.35 : 1)); // klein sähe man es sonst kaum
  gl.uniform1f(at.lamp, s.look.light === "glass" ? force : 0); gl.uniform1f(at.thread, s.look.light === "thread" ? force : 0); gl.uniform1f(at.time, t % 3600); gl.uniform1i(at.opened, +!!room);
  gl.uniform1i(at.zones, moves ? moves.count : 0); gl.uniform1f(at.flash, moves ? moves.flash : 0);
  if (moves) gl.uniform4fv(at["zone[0]"], moves.zones);
  gl.uniform1i(at.art, 0);
  gl.uniform2f(at.tilt, s.lean[0] + dx, s.lean[1] + dy);
  gl.uniform1f(at.seed, seedOf(s.look.card)); gl.uniform1f(at.px, (1 + 2 * pad[0]) / w);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  if (s.w <= SMALL && !force) {
    seeds.delete(key(s)); seeds.set(key(s), s.canvas);
    if (seeds.size > 100) seeds.delete(seeds.keys().next().value);
  }
  return copy(s, w, h);
}
function copy(s, w, h) {
  if (s.canvas.width !== s.w) Object.assign(s.canvas, { width: s.w, height: s.h });
  const g = s.canvas.getContext("2d");
  g.imageSmoothingQuality = "high";
  g.globalCompositeOperation = "copy";
  g.drawImage(board, 0, 0, w, h, 0, 0, s.w, s.h);
  s.drawn = [...s.lean];
  return w * h;
}

// ---- Bilder: je Karte und Design das Kartenbild, klein und groß getrennt
const kindOf = (s) => (s.w > SMALL * 1.1 ? "big" : "small");
const pictureOf = (s) => `${kindOf(s)} ${s.look.id}`;

function lookOf(s) {
  const kind = kindOf(s), id = pictureOf(s);
  let look = looks.get(id);
  if (look) looks.delete(id); // wandert ans Ende: zuletzt gebraucht
  else {
    look = { ...s.look, kind };
    (s.look.src ? (kind === "big" ? loadBig(s.look) : load(s.look.src)) : write(s.canvas.parentElement, BIG)).then((picture) => { look.picture = picture; }, () => { look.failed = true; looks.delete(id); });
    clean(kind);
  }
  looks.set(id, look);
  return look;
}

// Wirft die ältesten Bilder weg, aber keines, auf das noch eine Karte wartet: Sonst lüde es gleich wieder, und das ohne Ende
function clean(kind) {
  const needed = new Set([...waiting].map(pictureOf)), same = [...looks].filter(([, l]) => l.kind === kind);
  let over = same.length + 1 - KEEP[kind];
  for (const [id, l] of same) {
    if (over <= 0) return;
    if (needed.has(id)) continue;
    gl.deleteTexture(l.art || null);
    looks.delete(id);
    over--;
  }
}

// Große Bilder entpackt ein Worker (js/unpack.js). SVG kann er nicht, und wo es ihn nicht gibt, etwa in Safari vor 16.4, geht es wie bei den kleinen
let unpacker;
const jobs = new Map(); // Bilddatei → wer darauf wartet
function loadBig({ big, light }) {
  if (unpacker === undefined) {
    const give = (src, pixels) => { jobs.get(src)?.forEach((done) => done(pixels)); jobs.delete(src); };
    try {
      unpacker = new Worker(import.meta.resolve("./unpack.js")); // resolve: samt ?v= aus der Import Map
      unpacker.onmessage = ({ data: { src, pixels } }) => give(src, pixels);
      unpacker.onerror = (e) => { e.preventDefault(); unpacker = null; for (const src of [...jobs.keys()]) give(src, null); };
    } catch { unpacker = null; }
  }
  if (!unpacker || big.endsWith(".svg")) return load(big);
  return new Promise((done) => {
    if (jobs.has(big)) { jobs.get(big).push(done); return; }
    jobs.set(big, [done]);
    unpacker.postMessage({ src: big, w: BIG, h: Math.round(BIG * RATIO), paper: paperOf(light) });
  }).then((pixels) => pixels || load(big));
}
const paperOf = (light) => (light === "thread" ? null : "#f7f3ea"); // durchsichtiges Papier im Deck „Gold“; bei Goldfäden sagt die Deckkraft, wo sie sind

// SVG-Karten haben keine feste Größe. Auf eine Leinwand gemalt, nähme der Browser 300 × 150 an und stauchte sie
export async function load(src, w = BIG) {
  let url = src;
  if (src.endsWith(".svg")) {
    const res = await fetch(src);
    if (!res.ok) throw new Error(`${src}: ${res.status}`);
    // Nur im Text: Als Dokument eingelesen, wiese der Schutz vor fremdem Code (server/schutz.mjs) die Stile darin ab
    const sized = (await res.text()).replace(/<svg\b[^>]*>/, (tag) => tag.replace(/\s(width|height|preserveAspectRatio)="[^"]*"/g, "")
      .replace("<svg", `<svg width="${w}" height="${Math.round(w * RATIO)}" preserveAspectRatio="none"`));
    url = URL.createObjectURL(new Blob([sized], { type: "image/svg+xml" }));
  }
  const img = new Image();
  img.src = url;
  try { await img.decode(); } finally { if (url !== src) URL.revokeObjectURL(url); }
  return img;
}

// Schriftdecks haben kein Bild: malt die Zeichen dorthin, wo sie auf der Karte stehen
export async function write(face, w) {
  await document.fonts.ready;
  const canvas = Object.assign(document.createElement("canvas"), { width: w, height: Math.round(w * RATIO) }), g = canvas.getContext("2d");
  const css = getComputedStyle(face), k = w / face.offsetWidth, rim = face.clientLeft * k;
  if (!face.offsetWidth) throw new Error("nicht zu sehen");
  g.fillStyle = css.borderTopColor; g.fillRect(0, 0, w, canvas.height);
  g.fillStyle = css.getPropertyValue("--sheet"); g.fillRect(rim, rim, w - 2 * rim, canvas.height - 2 * rim);
  for (const span of face.querySelectorAll("span")) {
    const own = getComputedStyle(span), size = parseFloat(own.fontSize) * k, text = [...span.textContent];
    const x = rim + (span.offsetLeft + span.offsetWidth / 2) * k, y = rim + (span.offsetTop + span.offsetHeight / 2) * k - text.length * size / 2;
    if (span.dataset.ribbon) { g.fillStyle = own.backgroundColor; g.fillRect(rim + span.offsetLeft * k, rim + span.offsetTop * k, span.offsetWidth * k, span.offsetHeight * k); }
    g.font = `${size}px ${own.fontFamily}`; g.fillStyle = own.color; g.textAlign = "center"; g.textBaseline = "alphabetic";
    text.forEach((c, i) => g.fillText(c, x, y + (i + .88) * size));
  }
  return canvas;
}

function prepare(look) {
  const w = look.kind === "big" ? BIG : SMALL, h = Math.round(w * RATIO), fill = (...from) => { look.art = texture(() => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, ...from)); };
  if (look.picture.buffer) fill(w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, look.picture); // fertig aus dem Worker
  else {
    const art = Object.assign(document.createElement("canvas"), { width: w, height: h }), g = art.getContext("2d"), paper = paperOf(look.light);
    if (paper) { g.fillStyle = paper; g.fillRect(0, 0, w, h); }
    g.imageSmoothingQuality = "high";
    g.drawImage(look.picture, 0, 0, w, h);
    fill(gl.RGBA, gl.UNSIGNED_BYTE, art);
  }
  look.picture = null; // braucht viel Speicher
}

// Zufallszahl, je Karte anders, aber immer dieselbe
const seedOf = (card) => 1 + [...card].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7) % 97;

// ---- WebGL
let parallel = null, programs = {};
function context() {
  if (gl !== undefined) return gl;
  board = document.createElement("canvas");
  board.width = board.height = 1;
  gl = board.getContext("webgl2", { alpha: true, antialias: false, depth: false, powerPreference: "low-power" }); // null: dann gibt es nur den schlichten Goldrand aus style.css
  if (!gl) return gl;
  setup();
  // iOS nimmt Apps im Hintergrund die Grafikkarte weg: danach alles neu
  board.addEventListener("webglcontextlost", (e) => { e.preventDefault(); note("WebGL verloren"); }); // sonst käme sie nicht wieder
  board.addEventListener("webglcontextrestored", () => {
    note("WebGL wieder da");
    programs = {};
    patterns.clear();
    looks.clear();
    for (const s of rooms) s.room = null;
    rooms.clear();
    seenThrough = null;
    setup();
    if (living) wake();
    for (const c of document.querySelectorAll("canvas.foil")) { const s = states.get(c); if (s?.w) { s.failed = false; if (s.finish !== "plain" || s.force) request(s); } }
  });
  return gl;
}
function setup() {
  parallel = gl.getExtension("KHR_parallel_shader_compile");
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
}
function program(finish) {
  if (!context() || programs[finish]) return programs[finish];
  const p = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENTS[finish]]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(p, shader);
  }
  gl.bindAttribLocation(p, 0, "at");
  gl.linkProgram(p);
  return programs[finish] = { p, at: null };
}
// Das Übersetzen dauert; wo es geht, wartet niemand darauf
function ready(prog) {
  if (!prog || prog.failed) return false;
  if (prog.at) return true;
  if (parallel && !gl.getProgramParameter(prog.p, parallel.COMPLETION_STATUS_KHR)) return false;
  if (!gl.getProgramParameter(prog.p, gl.LINK_STATUS)) {
    if (!gl.isContextLost()) {
      const why = [gl.getProgramInfoLog(prog.p), ...gl.getAttachedShaders(prog.p).map((s) => gl.getShaderInfoLog(s))].join(" ");
      prog.failed = true;
      console.error(why);
      note("Shader geht nicht:", Object.keys(programs).find((id) => programs[id] === prog), why);
    }
    return false;
  }
  prog.at = Object.fromEntries(["art", "tilt", "seed", "px", "zone[0]", "zones", "flash", "lamp", "thread", "time", "opened", "pad", "held", "outside", "mode", "first", "second", "low"].map((n) => [n, gl.getUniformLocation(prog.p, n)]));
  return true;
}
function texture(fill) {
  const tex = gl.createTexture();
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  fill();
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
  return tex;
}
