// Veredelte Karten: malt Perlglanz, Goldstaub, Eissplitter, Goldlack und Jahreszeit (Aussehen: js/foil-glsl.js) auf eine Leinwand über dem Kartenbild.
//
// Ein einziger, unsichtbarer WebGL-Bereich malt alle Karten nacheinander, das Ergebnis wird auf die Leinwand der Karte kopiert
// (Browser erlauben nur wenige WebGL-Bereiche). Neu gemalt wird eine Karte nur, wenn sie sich neigt, und je Bild nur so viel,
// wie BUDGET erlaubt; am längsten überholte zuerst. Bis eine Leinwand gemalt ist, sieht man darunter die schlichte Karte.
//
// Im animierten Design (js/alive.js) bewegt sich außerdem das Bild: in der Großansicht immer, auf dem Tisch reihum einige wenige
// Karten für ein paar Sekunden, s. choose(). Unveredelt haben sie die Veredelung „plain“; ihre Leinwand ist leer, solange sie ruhen.
// Beim Buntglas ist es das Licht hinter den Scheiben, nur in der Großansicht, bei der Stickerei das Funkeln der Goldfäden, bei der Veredelung
// „Jahreszeit“ fallen Blüten, Laub oder Schnee
//
// Hinter den Karten der Designs mit room öffnet sich in der Großansicht ein Raum (js/room.js), sobald man einen Augenblick bei der Karte bleibt.
// Ungeneigt sieht er genauso aus wie das Kartenbild darunter. Veredelt wird dann, was man in ihm sieht, statt des Bildes
//
// Bei den Designs mit leap tritt stattdessen etwas aus der Karte heraus (js/leap.js), auch über ihren Rand. Ihre Leinwand ist in der Großansicht darum ringsum
// um PAD größer als die Karte (.leaps in style.css). Für alles hier ist es sonst ein Raum wie jeder andere
import { pose } from "./alive.js";
import { note } from "./log.js";
import { eyeAt, FRAGMENTS, LEAVES, PAD, sheets, VERTEX } from "./foil-glsl.js";

const RATIO = 1.63867;
const BUDGET = 700000; // Bildpunkte je Bild; eine Karte wird immer gemalt
const STEP = .012; // Neigung in Bogenmaß, ab der es sich zu malen lohnt
const SMALL = 400, BIG = 1000; // Breite des Kartenbilds am Tisch und in der Großansicht
const LEAP = [1440, 1200]; // größte Breite einer Leinwand mit PAD, am Computer und an Geräten mit Touchscreen
const KEEP = { small: 56, big: 6 }; // so viele bleiben im Speicher der Grafikkarte, s. clean()
const AT_ONCE = 3, PACE = 30, SLOW = 50, IDLE = 28; // so viele kleine Karten bewegen sich gleichzeitig, und so viele ms liegen zwischen ihren Bildern; SLOW: s. pace(), IDLE: s. resting()
const EASE = 800; // ms, bis eine Bewegung voll da ist oder wieder ruht
const REST = [.10, -.08]; // So liegt eine Karte, die niemand neigt
const BARE = "goldstaub"; // liegt nur auf Teilen der Karte und braucht ihr Bild nicht
const STAY = 250; // ms, bis sich ein Raum öffnet: Wer blättert, braucht ihn nicht
const calm = matchMedia("(prefers-reduced-motion: reduce)"), touch = matchMedia("(pointer: coarse)");

// Leinwand → { canvas, finish, look, w, h, lean, drawn }; im animierten Design dazu force: wie stark es sich gerade bewegt (0 bis
// 1), left: wie lange noch (ms), at: wann zuletzt gemalt; mit Raum dazu room, turn: Neigung in Grad, since: seit wann sie in der Mitte liegt
const states = new WeakMap();
const movers = new Set(); // Leinwände auf der Seite, auf denen sich von Zeit zu Zeit etwas bewegt, s. choose()
const rooms = new Set(); // Leinwände, hinter denen ein Raum offen ist oder sich gerade öffnet: höchstens zwei
const waiting = new Set(), seeds = new Map(), looks = new Map();
const clocks = new Map(); // Karte → wie viele Sekunden es auf ihr schon geschneit oder geblüht hat. So geht es weiter, wo es aufgehört hat, auch auf einer neuen Leinwand
let gl, board, frame = 0, living = null, view = [innerWidth, innerHeight], quality = 1, slow = 0, smooth = 26; // smooth: so viele ms darf ein Bild dauern
let stuck = 0, flat = false; // so oft hintereinander stand mit offenem Raum die Seite; ob das Gerät zu langsam für Räume ist

export const canFoil = () => !!context();

// Übersetzt schon die Shader dieser Veredelungen, das dauert bis zu einer Sekunde. Für Ansichten, in denen man sie wählt
export function warmUp(finishes) { finishes.forEach(program); }

// Leinwand für eine Karte. look: { id, card, src, big, alive, light, room, boxed }. Gleiche id heißt gleiches Bild, das
// teilen sich alle · card: ihre Karte · src, big: Bilddatei klein und groß; Schriftdecks haben keine, dann malt write() die
// Schrift ab · alive: animiertes Design · light: „glass“ für Buntglas, „thread“ für
// Goldfäden · room: Ordner mit dem Raum dahinter, leap: id des Designs, aus dem etwas heraustritt, beide nur in der Großansicht · boxed: hat das Design einen, was dort vor dem Fenster ist, s. room bei DESIGNS in js/designs.js
export function foil(finish, look) {
  const canvas = document.createElement("canvas");
  canvas.className = `foil foil-${finish}`;
  canvas.width = canvas.height = 1;
  states.set(canvas, { canvas, finish, look, w: 0, h: 0, lean: REST, turn: [0, 0], drawn: null, force: 0, left: 0, at: 0, room: null });
  program(finish); // fängt schon an zu übersetzen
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
  if (living || rooms.size) wake();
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

const falls = (s) => s.finish === "jahreszeit";
// Klein sinken Blüten, Laub und Schnee nur ein paar Bildpunkte in der Sekunde: Öfter zu malen sähe niemand. Regen ist schnell
const pace = (s) => (falls(s) && !s.look.alive && !s.look.light && parseInt(s.look.card, 10) !== 11 ? SLOW : PACE);
// Hält man eine Karte ruhig, aus der etwas heraustritt, wiegt es sich nur noch ganz langsam: Dafür genügt jedes zweite Bild, und das Handy bleibt kühl. Heiß gelaufen, würde es langsamer
const resting = (s, room) => s.look.leap && room?.idle && s.force === 1 && !falls(s) && s.shown?.every((a, i) => Math.abs(a - s.turn[i]) < .04);
const deep = (s) => s.look.room || s.look.leap;
const padOf = (s) => (s.look.leap ? [PAD, PAD / RATIO] : [0, 0]);
const ratioOf = (s) => RATIO * (1 + 2 * padOf(s)[1]) / (1 + 2 * padOf(s)[0]);
const opening = (s) => deep(s) && !flat && !s.room?.failed && !s.room?.ready; // Der Raum dahinter kommt erst: So lange liegt alles still
const clockOf = (s) => (clocks.get(s.look.card) || 0) % 3600;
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
    if ((s.look.alive || s.look.light === "thread" || falls(s)) && r.width) { movers.add(s); choosing ||= setTimeout(choose, 1500); }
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

// ---- Animiertes Design, Goldfäden und Jahreszeit: Welche Karte am Tisch bewegt sich als Nächste? Nur eine, die man auch sieht
let choosing = 0, tired = 0, pause = 0; // tired: So oft kam die Grafikkarte dabei nicht nach. Dann bleibt der Tisch eine Minute still
function choose() {
  for (const s of movers) if (!s.canvas.isConnected) movers.delete(s);
  choosing = movers.size ? setTimeout(choose, 500 + Math.random() * 1300) : 0;
  if (document.hidden || calm.matches || performance.now() < pause || living?.look.alive || living?.look.light || (living && deep(living)) || (living && falls(living)) || !context()) return;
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
    if (s.room === mine) s.room = openRoom(gl, s.look.room, s.look.card, touch.matches ? 704 : 832, falls(s));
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

// Für veredelte Karten: malt den Raum in ein Bild, das die Folie dann statt des Kartenbilds nimmt
let seenThrough = null;
function through(room, w, h, how, falling) {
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
  room.draw(w, h, ...how, -1, falling);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return seenThrough.tex;
}

// ---- Malen
let then = 0;
function tick(now) {
  frame = 0;
  if (!context() || gl.isContextLost()) return; // die Karten zeigen so lange ihr letztes Bild
  if (living && (!living.canvas.isConnected || (calm.matches && !deep(living)))) { living.force = 0; living = null; }
  if (living) {
    if (!document.hidden) { waiting.add(living); wake(); }
    // Kommt die Grafikkarte bei der großen Karte nicht mit, malt sie gröber
    const took = now - then, inside = living.room?.ready;
    slow = deep(living) && !inside ? 0 : took > smooth ? slow + 1 : Math.max(0, slow - .5); // solange ein Raum lädt, zählt es nicht
    if (slow > 14 && quality > .5) { quality *= .75; slow = 0; }
    // Auch grob nicht schneller, aber gleichmäßig: Dann zeigt das Gerät nur 30 Bilder je Sekunde, etwa im Stromsparmodus. Also wieder fein
    else if (slow > 14 && took < 40 && smooth < 40) { quality = 1; smooth = 40; slow = 0; }
    stuck = inside && took > (quality > .5 ? 200 : 100) ? stuck + 1 : 0;
    if (stuck > 2) flatten();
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
    if (!ready(program(s.finish)) || (falls(s) && !ready(program("leaves")) && !program("leaves").failed)) continue;
    const room = roomOf(s, now), alive = (s.look.alive || s.look.light || room || (falls(s) && !opening(s))) && (s === living || s.left > 0 || s.force > 0);
    if (s.finish === "plain" && !alive) { waiting.delete(s); continue; }
    if (alive && s.at && now - s.at < (s !== living ? pace(s) : resting(s, room) ? IDLE : 0)) { s.passed = (s.passed || 0) + dt; continue; }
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
      const passed = s.at ? dt + (s.passed || 0) : 0, on = stir(s, passed);
      if (falls(s) && !calm.matches) clocks.set(s.look.card, (clocks.get(s.look.card) || 0) + passed / 1000 * s.force);
      Object.assign(s, { passed: 0, at: on ? now : 0 });
      if (on) waiting.add(s);
      else if (s.finish === "plain") { s.canvas.width = s.canvas.height = 1; continue; }
      else if (s.finish === BARE) look = null;
    }
    if (room?.still && s.finish === "plain" && s.force === 1 && s.shown?.every((a, i) => Math.abs(a - s.turn[i]) < .02)) continue; // nichts hat sich gerührt
    const at = s === living && !calm.matches ? [Math.sin(now / 2300) * .11, Math.sin(now / 3100 + 1) * .08] : [0, 0];
    left -= draw(s, look, at, now / 1000, room);
  }
  for (const s of rooms) if (!s.canvas.isConnected || (s !== living && !s.force)) shut(s);
  if (waiting.size) wake();
}

// Auf dem Tisch in doppelter Auflösung malen und verkleinern, sonst flimmern feine Muster. „Jahreszeit“ hat keine, und auf den dichten Bildschirmen der
// Handys genügt die einfache. Liefert, wie viel gemalt wurde
function draw(s, look, [dx, dy] = [0, 0], t = 0, room = null) {
  const finer = s.w <= 170 ? 2 : s.w <= SMALL ? (falls(s) && devicePixelRatio > 2.5 ? 1 : 1.5) : quality, w = Math.round(s.w * finer), h = Math.round(w * ratioOf(s));
  if (board.width < w || board.height < h) Object.assign(board, { width: Math.max(w, board.width), height: Math.max(h, board.height) });
  const { p, at } = program(s.finish), seed = seedOf(s.look.card);
  const force = look || room ? s.force * s.force * (3 - 2 * s.force) : 0, pad = padOf(s), leaps = room && s.look.leap;
  let art = look?.art;
  if (room) {
    s.shown = s.turn;
    room.since ||= t;
    const how = [...s.turn.map((a) => a * force), ...(calm.matches ? [0, 0] : [t - room.since, force])];
    if (leaps) art = room.draw(w, h, ...how.slice(0, 2), t - room.since, force);
    else if (look) art = through(room, w, h, how, falls(s) && { month: parseInt(s.look.card, 10), clock: clockOf(s), seed, much: force });
    else { gl.viewport(0, board.height - h, w, h); room.draw(w, h, ...how); return copy(s, w, h); }
  }
  gl.viewport(0, board.height - h, w, h);
  gl.useProgram(p);
  if (art) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, art); }
  gl.uniform2fv(at.pad, pad); gl.uniform2fv(at.held, leaps ? pad : [0, 0]); gl.uniform1f(at.outside, leaps ? force : 0);
  const moves = force > 0 && s.look.alive && pose(s.look.card, t, force * (s.w <= SMALL ? 1.35 : 1)); // klein sähe man es sonst kaum
  gl.uniform1f(at.lamp, s.look.light === "glass" ? force : 0); gl.uniform1f(at.thread, s.look.light === "thread" ? force : 0); gl.uniform1f(at.time, t % 3600); gl.uniform1i(at.opened, +!!room);
  if (falls(s)) { gl.uniform1i(at.month, parseInt(s.look.card, 10)); gl.uniform1i(at.boxed, +!!s.look.boxed); }
  gl.uniform1i(at.zones, moves ? moves.count : 0); gl.uniform1f(at.flash, moves ? moves.flash : 0);
  if (moves) gl.uniform4fv(at["zone[0]"], moves.zones);
  gl.uniform1i(at.art, 0);
  gl.uniform2f(at.tilt, s.lean[0] + dx, s.lean[1] + dy);
  gl.uniform1f(at.seed, seed); gl.uniform1f(at.px, (1 + 2 * pad[0]) / w);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  if (falls(s)) leaves(s, w, h, seed, [s.lean[0] + dx, s.lean[1] + dy], room && !leaps ? 1 - force : 1, leaps ? pad : [0, 0], eyeAt(...s.turn.map((a) => a * (room ? force : +!opening(s)))));
  if (s.w <= SMALL && !force) {
    seeds.delete(key(s)); seeds.set(key(s), s.canvas);
    if (seeds.size > 100) seeds.delete(seeds.keys().next().value);
  }
  return copy(s, w, h);
}
// Veredelung „Jahreszeit“: Blüten, Laub oder Schnee über die Karte malen, die schon daliegt. front: wie viel davon, den Rest hat der Raum
function leaves(s, w, h, seed, tilt, front, held, eye) {
  const prog = program("leaves"), month = parseInt(s.look.card, 10), glows = month === 6 || month === 8, { boxed } = s.look;
  if (!front || !ready(prog)) return;
  const { p, at } = prog, { rim = 0, left = 0, top = 0, gold = false } = boxed || {}, own = s.look.leap, [left0, top0] = padOf(s), wide = w / (1 + 2 * left0), high = h / (1 + 2 * top0);
  gl.viewport(left0 * wide, board.height - h + top0 * high, wide, high); // nur auf der Karte, auch wenn etwas aus ihr herausragt
  gl.useProgram(p); // das Kartenbild ist noch gebunden
  gl.uniform1i(at.art, 0); gl.uniform1i(at.month, month); gl.uniform1f(at.clock, clockOf(s)); gl.uniform1f(at.seed, seed); gl.uniform1f(at.px, 1 / wide); gl.uniform2fv(at.tilt, tilt); gl.uniform2fv(at.held, held);
  gl.uniform1i(at.boxed, +!!boxed); gl.uniform1f(at.edge, rim); gl.uniform3f(at.pane, left, top, +gold); gl.uniform1f(at.front, front); gl.uniform3fv(at.eye, eye);
  gl.enable(gl.BLEND);
  for (const { kind, which, grid } of sheets(month, !!boxed)) {
    // Schatten dunkeln ab, was leuchtet, hellt auf, alles andere verdeckt. Die Karte selbst bleibt überall gleich dicht
    if (!kind) gl.blendFuncSeparate(gl.ZERO, gl.ONE_MINUS_SRC_COLOR, gl.ZERO, gl.ONE);
    else if (glows) gl.blendFuncSeparate(own ? gl.DST_ALPHA : gl.ONE, gl.ONE_MINUS_SRC_COLOR, gl.ZERO, gl.ONE);
    else if (own) gl.blendFuncSeparate(gl.DST_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); // ihre runden Ecken bleiben frei
    else gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform1i(at.kind, kind); gl.uniform1i(at.which, which); gl.uniform2iv(at.grid, grid);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, grid[0] * grid[1]);
  }
  gl.disable(gl.BLEND);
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
  if (finish === "jahreszeit") program("leaves"); // gehört dazu
  const p = gl.createProgram(), { vertex, fragment } = finish === "leaves" ? LEAVES : { vertex: VERTEX, fragment: FRAGMENTS[finish] };
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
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
  prog.at = Object.fromEntries(["art", "tilt", "seed", "edge", "px", "zone[0]", "zones", "flash", "lamp", "thread", "time", "opened", "month", "clock", "boxed", "pane", "front", "eye", "kind", "which", "grid", "pad", "held", "outside"].map((n) => [n, gl.getUniformLocation(prog.p, n)]));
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
