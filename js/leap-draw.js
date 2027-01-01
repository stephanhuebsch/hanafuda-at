// Werkzeug für die Kartendesigns, aus denen etwas heraustritt (js/leap.js): malt auf Papier und formt Körper daraus. Was auf den Karten ist, steht in js/leap-<design>.js.
//
// Gezeichnet wird in den Maßen der anderen Designs: 976 × 1600, y nach unten; was heraussteht, darf über den Rand hinaus. Im Raum ist eine Kartenbreite 1, der Ursprung
// die Mitte der Karte, x geht nach rechts, y nach oben, z zum Auge; ort() rechnet das eine ins andere um.
import { inflate } from "./bulge.js";
export const W = 976, H = 1600, TALL = H / W;
export const ort = (x, y) => [(x - W / 2) / W, (H / 2 - y) / W];

// ---- Zeichnen
export function random(s) { return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const mix = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255), rgba = (c, a = 1) => [...rgb(c), a];
export const blend = (a, b, t) => { const x = rgb(a), y = rgb(b); return "#" + x.map((v, i) => Math.round(mix(v, y[i], t) * 255).toString(16).padStart(2, "0")).join(""); };
const faded = (c, a) => c + Math.round(clamp(a) * 255).toString(16).padStart(2, "0");
export const turned = (p, w, [x, y] = [0, 0], s = 1, sy = s) => { const c = Math.cos(w * Math.PI / 180), n = Math.sin(w * Math.PI / 180); return p.map(([a, b]) => [x + a * s * c - b * sy * n, y + a * s * n + b * sy * c]); };

// Glatte Linie durch die Punkte
export function spline(p, n = 12, closed = false) {
  const out = [], m = p.length, g = (i) => closed ? p[(i + m) % m] : p[clamp(i, 0, m - 1)];
  for (let i = 0; i < (closed ? m : m - 1); i++) { const [a, b, c, d] = [g(i - 1), g(i), g(i + 1), g(i + 2)];
    for (let j = 0; j < n; j++) { const t = j / n, u = t * t, v = u * t; out.push([0, 1].map((k) => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * v))); } }
  if (!closed) out.push(p[m - 1]);
  return out;
}
// Umriss eines Strichs, der an- und abschwillt; b: Breiten an den Stützpunkten
export function tube(p, b, n = 12) {
  const q = p.length > 2 ? spline(p, n) : Array.from({ length: n + 1 }, (_, i) => [mix(p[0][0], p[1][0], i / n), mix(p[0][1], p[1][1], i / n)]), l = [], r = [];
  q.forEach((o, i) => { const a = q[Math.max(i - 1, 0)], c = q[Math.min(i + 1, q.length - 1)], dx = c[0] - a[0], dy = c[1] - a[1], e = Math.hypot(dx, dy) || 1, t = i / (q.length - 1) * (b.length - 1), k = Math.min(Math.floor(t), b.length - 2), w = mix(b[k], b[k + 1], t - k) / 2; l.push([o[0] - dy / e * w, o[1] + dx / e * w]); r.push([o[0] + dy / e * w, o[1] - dx / e * w]); });
  return [...l, ...r.reverse()];
}
export const circle = (x, y, r, ry = r, n = 72, w = 0) => turned(Array.from({ length: n }, (_, i) => [Math.cos(i / n * 2 * Math.PI) * r, Math.sin(i / n * 2 * Math.PI) * ry]), w, [x, y]);

export class Sheet {
  constructor(x0, y0, x1, y1, k = 1) {
    this.rect = [x0, y0, x1, y1]; this.k = k; const c = this.canvas = document.createElement("canvas"); c.width = Math.round((x1 - x0) * k); c.height = Math.round((y1 - y0) * k);
    const g = this.g = c.getContext("2d"); g.scale(k, k); g.translate(-x0, -y0); g.lineCap = g.lineJoin = "round";
  }
  path(p, closed = true) { if (p instanceof Path2D) return p; const q = new Path2D(); q.moveTo(...p[0]); for (let i = 1; i < p.length; i++) q.lineTo(...p[i]); if (closed) q.closePath(); return q; }
  // c: Farbe oder mehrere, dann verlaufen sie in Richtung ri über die Form; je Farbe auch [Stelle, Farbe, Deckkraft]
  paint(c, a, p, ri) {
    if (typeof c === "string") return a < 1 ? faded(c, a) : c; if (!Array.isArray(c)) return c;
    const x = Math.cos(ri * Math.PI / 180), y = Math.sin(ri * Math.PI / 180); let lo = 1e9, hi = -1e9, mx = 0, my = 0; for (const q of p) { const t = q[0] * x + q[1] * y; lo = Math.min(lo, t); hi = Math.max(hi, t); mx += q[0]; my += q[1]; }
    mx /= p.length; my /= p.length; const m = mx * x + my * y, v = this.g.createLinearGradient(mx + x * (lo - m), my + y * (lo - m), mx + x * (hi - m), my + y * (hi - m));
    c.forEach((q, i) => { const [s, f, d] = Array.isArray(q) ? q : [i / (c.length - 1), q]; v.addColorStop(s, faded(f, (d ?? 1) * a)); }); return v;
  }
  fill(p, c, { a = 1, ri = 90, edge, b = 5 } = {}) { const g = this.g, w = this.path(p); if (edge) { g.strokeStyle = edge; g.lineWidth = b * 2; g.stroke(w); } g.fillStyle = this.paint(c, a, p, ri); g.fill(w); return this; }
  line(p, b, c, a = 1, closed = false) { const g = this.g; g.strokeStyle = typeof c === "string" ? faded(c, a) : c; g.lineWidth = b; g.stroke(this.path(p, closed)); return this; }
  stroke(p, b, c, a = 1, n = 12) { return this.fill(tube(p, b, n), c, { a }); }
  // Pinselzug, der sich auch kreuzen darf: Punkt an Punkt gesetzt
  brush(p, b, c, a = 1) { const g = this.g, q = spline(p, 16); g.fillStyle = faded(c, a); g.beginPath(); q.forEach(([x, y], i) => { const t = i / (q.length - 1) * (b.length - 1), k = Math.min(Math.floor(t), b.length - 2), r = Math.max(mix(b[k], b[k + 1], t - k) / 2, .1); g.moveTo(x + r, y); g.arc(x, y, r, 0, 7); }); g.fill(); return this; }
  within(p, f) { this.g.save(); this.g.clip(this.path(p)); f(); this.g.restore(); return this; }
  // Schatten oder Licht am Rand: alles in der Form, was nicht in derselben, verschobenen Form liegt
  rim(p, dx, dy, c, a = 1, s = 1) {
    const g = this.g; let mx = 0, my = 0; for (const q of p) { mx += q[0] / p.length; my += q[1] / p.length; }
    this.within(p, () => { const w = new Path2D(); w.rect(-2000, -2000, 6000, 6000); w.addPath(this.path(p.map(([x, y]) => [mx + (x - mx) * s + dx, my + (y - my) * s + dy]))); g.fillStyle = typeof c === "string" ? faded(c, a) : c; g.fill(w, "evenodd"); }); return this;
  }
  glow(x, y, r, colors, ry = r) { const g = this.g; g.save(); g.translate(x, y); g.scale(1, ry / r); const v = g.createRadialGradient(0, 0, 0, 0, 0, r); colors.forEach(([s, c, a = 1]) => v.addColorStop(s, faded(c, a))); g.fillStyle = v; g.fillRect(-r, -r, 2 * r, 2 * r); g.restore(); return this; }
  // Papierkorn auf allem, was schon da ist
  grain(st = .05, seed = 1, size = 1) {
    const { canvas: c } = this, k = document.createElement("canvas"); k.width = k.height = 256; const q = k.getContext("2d"), d = q.createImageData(256, 256), r = random(seed);
    for (let i = 0; i < d.data.length; i += 4) { const v = r(); d.data[i] = d.data[i + 1] = d.data[i + 2] = v > .5 ? 255 : 0; d.data[i + 3] = Math.abs(v - .5) * 2 * 255 * st; }
    q.putImageData(d, 0, 0); const g = this.g; g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-atop"; const m = g.createPattern(k, "repeat"); m.setTransform(new DOMMatrix().scale(size)); g.fillStyle = m; g.fillRect(0, 0, c.width, c.height); g.restore(); return this;
  }
  // Als Fläche im Raum. z: Tiefe oder z(x, y) in den Maßen der Karte
  item(z, opt = {}) {
    const [x0, y0, x1, y1] = this.rect, curved = typeof z === "function", n = curved ? opt.fine || 72 : 1;
    return { mesh: grid(n, n, (u, v) => { const x = mix(x0, x1, u), y = mix(y0, y1, v); return [...ort(x, y), curved ? z(x, y) : z]; }, true), canvas: this.canvas, ...opt };
  }
  // Bläst auf, was gezeichnet ist: liefert eine Höhe von 0 am Rand bis 1 in der Mitte, für jeden Ort. const f = yield* b.bulge(70). Das rechnet ein Worker (js/bulge.js): Um die
  // Zeichnung auszulesen, muss die Grafikkarte erst mit allem fertig sein, was sie noch zu malen hat, und so lange stünde sonst die Seite. Wer auf until nicht wartet, bekommt es gleich hier gerechnet
  *bulge(fine = 84) {
    const [x0, y0, x1, y1] = this.rect, s = fine / Math.max(x1 - x0, y1 - y0), nx = Math.ceil((x1 - x0) * s) + 2, ny = Math.ceil((y1 - y0) * s) + 2; let f = null;
    yield Object.assign([], { until: async () => { f = await elsewhere(this.canvas, nx, ny); } });
    f ||= inflate(this.canvas, nx, ny, document.createElement("canvas"));
    return (x, y) => { const a = clamp((x - x0) * s + .5, 0, nx - 1.001), b = clamp((y - y0) * s + .5, 0, ny - 1.001), i = Math.floor(a), j = Math.floor(b), u = a - i, v = b - j, k = j * nx + i; return mix(mix(f[k], f[k + 1], u), mix(f[k + nx], f[k + nx + 1], u), v); };
  }
}

// Aufblasen in einem eigenen Thread; null: Das geht hier nicht, etwa in Safari vor 16.4
let pump; // der Worker, null: keiner
const waiting = new Map(); let orders = 0;
async function elsewhere(canvas, nx, ny) {
  if (pump === undefined) {
    const give = (id, high) => { waiting.get(id)?.(high); waiting.delete(id); };
    try {
      pump = new Worker(import.meta.resolve("./bulge.js"), { type: "module" }); // resolve: samt ?v= aus der Import Map
      pump.onmessage = ({ data: { id, high } }) => give(id, high);
      pump.onerror = (e) => { e.preventDefault(); pump = null; for (const id of [...waiting.keys()]) give(id, null); };
    } catch { pump = null; }
  }
  if (!pump) return null;
  try {
    const picture = await createImageBitmap(canvas), id = ++orders;
    return pump && await new Promise((done) => { waiting.set(id, done); pump.postMessage({ id, picture, nx, ny }, [picture]); });
  } catch { return null; }
}

// ---- Schrift der Gedichtstreifen: Pinselzüge in einem Feld von 100 × 100, Punkte (x, y, Breite), dieselben wie in tools/kartendesigns/natur.py
const STROKES = {
  a: [[[24,24,8], [48,23,7], [74,17,9]], [[46,6,9], [45,34,8], [44,62,7], [50,78,5]], [[66,34,7], [54,60,8], [34,76,8], [22,68,7], [30,50,6], [54,42,6], [76,52,8], [76,74,8], [58,90,6]]],
  ka: [[[26,22,8], [50,17,8], [76,17,9]], [[58,32,7], [46,56,8], [28,72,9], [21,58,8], [38,42,7], [64,40,8], [78,56,9], [68,78,8], [46,92,5]]],
  yo: [[[54,30,9], [76,24,7]], [[52,6,9], [54,36,8], [53,66,8], [44,84,8], [28,82,8], [28,68,7], [46,66,7], [74,82,8]]],
  ro: [[[28,16,8], [66,13,9], [50,34,6], [26,56,7], [48,46,6], [74,52,9], [74,76,8], [46,93,6]]],
  shi: [[[38,4,9], [36,40,9], [37,70,9], [50,90,8], [76,78,5]]],
  mi: [[[24,20,7], [54,17,8], [44,44,7], [28,74,8], [18,70,7], [24,56,6], [52,58,7], [84,74,7]], [[74,42,8], [70,68,8], [54,92,5]]],
  kotobuki: [[[22,17,6], [50,15,6], [80,13,7]], [[28,33,6], [50,31,5], [74,30,7]], [[8,50,7], [48,47,6], [94,45,8]], [[49,3,7], [47,34,7], [38,62,7], [12,94,3]], [[36,66,6], [64,63,6], [90,61,7]], [[68,52,7], [69,74,7], [67,95,7], [55,88,3]], [[46,74,5], [55,85,7]]],
  no: [[[56,22,7], [50,52,9], [30,74,9], [20,56,8], [34,28,7], [60,18,8], [82,40,9], [76,70,8], [56,88,5]]],
};
export const POEMS = { akayoroshi: ["a", "ka", "yo", "ro", "shi"], miyoshino: ["mi", "yo", "shi", "no"], kotobuki: ["kotobuki"] };
// Liefert die Züge als Punkte mit Breite; Mitte in x, y, eine Zeile h hoch, ein Zeichen w breit
export function lettering(poem, x, y, h, w) {
  const signs = POEMS[poem], e = h / signs.length;
  return signs.flatMap((s, i) => STROKES[s].map((q) => ({ points: q.map(([a, b]) => [x + (a - 50) / 100 * w, y - h / 2 + (i + .5) * e + (b - 50) / 100 * e * 1.02]), widths: q.map((p) => p[2] / 100 * w * 1.28) })));
}

// ---- Formen im Raum
export function norm(v) { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); }
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

export function normals(m) {
  const { p, idx } = m, n = m.n || (m.n = new Float32Array(p.length)); n.fill(0);
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i] * 3, b = idx[i + 1] * 3, c = idx[i + 2] * 3, ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
    for (const k of [a, b, c]) { n[k] += x; n[k + 1] += y; n[k + 2] += z; }
  }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; n[i] /= l; n[i + 1] /= l; n[i + 2] /= l; }
  return m;
}
// Dreiecke eines Gitters aus (nu + 1) × (nv + 1) Punkten, ab dem Punkt first. few: dieselbe Form mit einem Viertel davon für ihren Schatten, dem sieht man es nicht an
const every = (n, k) => Array.from({ length: Math.ceil(n / k) + 1 }, (_, i) => Math.round(i * n / Math.ceil(n / k)));
export function cells(nu, nv, flip, { idx = [], few = [], first = 0 } = {}) {
  for (const [out, U, V] of [[idx, every(nu, 1), every(nv, 1)], [few, every(nu, 2), every(nv, 2)]]) for (let i = 1; i < U.length; i++) for (let j = 1; j < V.length; j++) {
    const at = (u, v) => first + u * (nv + 1) + v, a = at(U[i - 1], V[j - 1]), b = at(U[i], V[j - 1]), c = at(U[i - 1], V[j]), d = at(U[i], V[j]);
    out.push(...(flip ? [a, c, b, c, d, b] : [a, b, c, c, b, d]));
  }
  return { idx, few };
}
// Gitter aus f(u, v) → [x, y, z], u und v von 0 bis 1
export function grid(nu, nv, f, flip = false) {
  const p = [], uv = [], { idx, few } = cells(nu, nv, flip);
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { p.push(...f(i / nu, j / nv)); uv.push(i / nu, j / nv); }
  return normals({ p: new Float32Array(p), uv: new Float32Array(uv), idx: new Uint32Array(idx), few: new Uint32Array(few) });
}
export function regrid(m, nu, nv, f) { let k = 0; for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { const q = f(i / nu, j / nv); m.p[k++] = q[0]; m.p[k++] = q[1]; m.p[k++] = q[2]; } normals(m); m.changed = true; }
export function sphere(k = 12) { return grid(k, k * 2, (u, v) => { const a = u * Math.PI, b = v * Math.PI * 2; return [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)]; }); }

// Ordnet gleiche Stücke von vorn nach hinten: Dann erspart sich die Grafikkarte, was dahinter verschwindet. lists: was je Stück dazugehört, alles in derselben Reihenfolge
export function front(rows, lists) {
  const first = rows.map((r, i) => [r[11], i]).sort((a, b) => b[0] - a[0]);
  for (const list of lists.map((l) => [l, l.slice()])) first.forEach(([, i], k) => { list[0][k] = list[1][i]; });
}
// Lage im Raum als drei Zeilen: erst Größe, dann Drehung um x, y, z, dann Ort
export function place([x, y, z], s = 1, rz = 0, rx = 0, ry = 0) {
  const [sx, sy, sz] = Array.isArray(s) ? s : [s, s, s], a = Math.cos(rx), b = Math.sin(rx), c = Math.cos(ry), d = Math.sin(ry), e = Math.cos(rz), f = Math.sin(rz);
  // Rz · Ry · Rx
  return [e * c * sx, (e * d * b - f * a) * sy, (e * d * a + f * b) * sz, x, f * c * sx, (f * d * b + e * a) * sy, (f * d * a - e * b) * sz, y, -d * sx, c * b * sy, c * a * sz, z];
}

