// „Wolle“: Alles ist gestrickt, gehäkelt, gewickelt oder aus Filz geschnitten, wie Spielzeug aus dem Handarbeitskorb. Die Tiere sind Amigurumi: pralle Leiber aus einzelnen
// Maschen, mit glänzenden Knopfaugen. Grund ist ein Stück Filz, ringsum mit Schlingstich eingefasst.
//
// Gerechnet wird überall in Maßen der Karte (976 × 1600), auch in die Tiefe; erst to() macht Kartenbreiten daraus. Eine Masche ist ein kleiner Körper für sich, gemalt werden
// alle gleichen in einem Zug. Damit am iPhone nichts flimmert, ist kein Faden dünner als 7 und keine Masche schmaler als 26
import { cells, clamp, cross, front, grid, H, lettering, mix, norm, normals, place, random, rgb, smooth, sphere, W } from "./leap-draw.js";
const DEG = Math.PI / 180, LOOK = { night: [.50, .47, .60], sun: [1, .985, .95], win: [0, 0, W, H], winR: 50, soft: 1.25 };
const to = ([x, y, z = 0]) => [(x - W / 2) / W, (H / 2 - y) / W, z / W];
const add = (a, b, k = 1) => a.map((x, i) => x + b[i] * k), sub = (a, b) => a.map((x, i) => x - b[i]);
const shade = (c, k) => { const q = typeof c === "string" ? rgb(c) : c; return q.map((x) => clamp(k < 0 ? x * (1 + k) : x + (1 - x) * k)); }; // heller oder dunkler
const times = (A, B) => { const o = new Array(12); for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) o[r * 4 + c] = A[r * 4] * B[c] + A[r * 4 + 1] * B[4 + c] + A[r * 4 + 2] * B[8 + c] + (c === 3 ? A[r * 4 + 3] : 0); return o; };
// Glatte Kurve durch Punkte mit beliebig vielen Werten
const curve = (q) => (t) => { const s = clamp(t) * (q.length - 1), i = Math.min(Math.floor(s), q.length - 2), u = s - i, g = (k) => q[clamp(k, 0, q.length - 1)], a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2); return b.map((_, k) => .5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u ** 3)); };

// ---- Garn
// Fäden als eine Form. Je Faden: p Punkte · r Dicke, Zahl oder r(t) · part: 0 bis 8, wie sehr zweite Farbe · full: rundum, sonst nur die Seite zum Auge · n, m: wie fein
function yarn(list) {
  const p = [], uv = [], idx = [], few = [];
  for (const { p: points, r, part = 0, n = 6, m = 5, full = false } of list) {
    const at = points.length > 2 ? curve(points) : (t) => points[0].map((x, k) => mix(x, points[1][k], t)), first = p.length / 3; let s = 0, old = at(0);
    for (let i = 0; i <= n; i++) {
      const t = i / n, c = at(t), d = norm(sub(at(Math.min(t + .01, 1)), at(Math.max(t - .01, 0)))), side = norm(cross(d, Math.abs(d[2]) > .95 ? [0, 1, 0] : [0, 0, 1])), out = cross(side, d), R = Math.max(typeof r === "function" ? r(t) : r, 1e-5);
      s += Math.hypot(...sub(c, old)) / (2 * R); old = c;
      for (let j = 0; j <= m; j++) { const a = full ? (j / m * 2 - .5) * Math.PI : mix(-.12, 1.12, j / m) * Math.PI; for (let k = 0; k < 3; k++) p.push(c[k] + (side[k] * Math.cos(a) + out[k] * Math.sin(a)) * R); uv.push(s, a / Math.PI - .5 + 4 * part); }
    }
    cells(n, m, false, { idx, few, first });
  }
  return normals({ p: new Float32Array(p), uv: new Float32Array(uv), idx: new Uint32Array(idx), few: new Uint32Array(few) });
}
const swell = (...r) => (t) => curve(r.map((x) => [x]))(t)[0];
const LEG = (m) => ({ p: [[m * .06, -.70, -.10], [m * .15, -.30, .20], [m * .27, .16, .30], [m * .40, .64, .00]], r: swell(.17, .285, .31, .19), n: 6, m: 5 });
const STITCH = yarn([LEG(-1), LEG(1)]);       // eine Masche: zwei Schenkel wie ein V, eine Masche breit, eine Reihe hoch
const TUFT = yarn([{ p: [[0, 0, 0], [.45, .02, .03], [.8, .02, .02], [1, 0, 0]], r: swell(.11, .135, .12, .03), n: 4, m: 6, full: true }]); // Fadenende eines Pompons, nach x
const DASH = yarn([{ p: [[-.5, 0, -.10], [-.30, 0, .10], [.30, 0, .10], [.5, 0, -.10]], r: swell(.10, .13, .13, .10), n: 8, m: 5 }]);  // ein Stich auf Filz
const HOOP = yarn([{ p: Array.from({ length: 25 }, (_, i) => [Math.cos(i * 15 * DEG), Math.sin(i * 15 * DEG), 0]), r: .072, n: 72, m: 8, full: true }]); // eine Windung am Knäuel
const NUB = yarn(Array.from({ length: 6 }, (_, i) => ({ p: [.16, .62, .93, .70, .14].map((r, k) => { const w = (i * 60 + k * 16) * DEG; return [Math.cos(w) * r, Math.sin(w) * r, [.02, .16, .50, .86, .98][k]]; }), r: swell(.10, .30, .36, .26, .10), n: 8, m: 5 }))); // Noppe: sechs Schlingen um einen Punkt
const HAIR = yarn([{ p: [[0, 0, 0], [.34, .10, 0], [.70, .02, .06], [1, -.20, .02]], r: swell(.030, .032, .026, .010), n: 5, m: 3, full: true }]); // ein loses Härchen, nach x
const BALL = sphere(16);

// Blatt, Blütenblatt oder Feder, gehäkelt: vom Ansatz (0) nach außen (1), breit rim(t), t von −1 bis 1 rund um den Rand; innen Stäbchen in der zweiten, außen in der ersten Farbe
function petal(rim, { n = 7, cup = (x, y) => 0, root = .10, two = .45, edge = .055, thick = 1 } = {}) {
  const list = [], z = ([x, y]) => [x, y, cup(x, y)], ends = Array.from({ length: n }, (_, i) => rim((i + .5) / n * 2 - 1)), gap = (i, s) => { const a = ends[Math.max(i - 1, 0)], b = ends[Math.min(i + 1, n - 1)]; return Math.hypot(a[0] - b[0], a[1] - b[1]) / (Math.min(i + 1, n - 1) - Math.max(i - 1, 0)) * mix(.35, 1, s) * .60 * thick; };
  ends.forEach(([x, y], i) => { const inner = typeof two === "function" ? two(i) : two, from = [root, y * .16], on = (s) => z([mix(from[0], x, s), mix(from[1], y, Math.pow(s, .85))]), post = (a, b, part) => list.push({ p: [0, .33, .67, 1].map((s) => on(mix(a, b, s))), r: (t) => gap(i, mix(a, b, t)) * (.80 + .28 * Math.sin(t * Math.PI)), part, n: 5, m: 5 });
    if (inner) { post(0, inner + .04, 8); post(inner, 1, 0); } else post(0, 1, 0); });
  if (edge) list.push({ p: Array.from({ length: 15 }, (_, i) => { const q = z(rim(i / 7 - 1)); q[2] += edge * .45; return q; }), r: edge, n: 30, m: 5 });
  return yarn(list);
}
// Blatt mit Mittelrippe (zweite Farbe), die Maschen stehen schräg daran. half(x): halbe Breite
function leaf(half, { n = 7, slant = .16, cup = (x, y) => -Math.abs(y) * .25, rib = .040, thick = 1, edge = 0 } = {}) {
  const list = [], step = 1 / (n + .5);
  for (const m of [-1, 1]) for (let i = 0; i < n; i++) { const x = (i + .35) * step, e = Math.min(x + slant, .985), y = half(e) * m; list.push({ p: [0, .5, 1].map((s) => { const a = mix(x, e, s), b = y * s; return [a, b, cup(a, b) + .05 * Math.sin(s * Math.PI)]; }), r: (t) => step * (.62 + .10 * Math.sin(t * Math.PI)) * thick * mix(1, .84, t) * mix(1, .55, x ** 3), n: 5, m: 5 }); }
  list.push({ p: [0, .25, .5, .75, .97].map((x) => [x, 0, cup(x, 0) + step * .52 * thick * mix(1, .55, x ** 3) + rib * .75]), r: swell(rib * 1.1, rib * 1.1, rib, rib * .9, rib * .6), n: 10, m: 5, part: 8 });
  if (edge) for (const m of [-1, 1]) list.push({ p: Array.from({ length: 13 }, (_, i) => { const x = i / 12, y = half(Math.min(x, .999)) * m * (i === 12 ? 0 : 1); return [x, y, cup(x, y) + edge * .5]; }), r: edge, n: 26, m: 5 });
  return yarn(list);
}

// ---- Der Korb sammelt, was gleich ist, damit es in einem Zug gemalt wird. Jede Gruppe bewegt sich für sich: move(v) → Lage, oder { flex(v, t) → [dx, dz, Drehung] } für Hängendes
const STILL = { swing: [0, 0], time: 0, pop: .3 };
const out = (lift) => lift && lift * 1.8 + .11; // so weit tritt eine Gruppe wirklich heraus; mit weniger ragen die Figuren auch geneigt nicht über den Rand. Was 0 hat, ist angenäht
class Basket {
  constructor() { this.sets = new Map(); this.moves = [null]; this.lifts = [0]; this.rand = random(7); }
  // Was danach kommt, bewegt sich gemeinsam und tritt beim Neigen um lift weiter heraus
  group(move, lift = 0) { const Z = this.zoom; this.moves.push(!Z || move?.flex ? move : move ? (v) => times(Z, move(v)) : () => Z); this.lifts.push(out(lift)); return this; }
  // Alle Gruppen danach k-mal so groß, vom Punkt x, y aus
  grow(k, x = 0, y = 0) { const p = to([x, y]); this.zoom = k === 1 ? null : [k, 0, 0, p[0] * (1 - k), 0, k, 0, p[1] * (1 - k), 0, 0, k, 0]; return this; }
  add(mesh, kind, row, color, { two = [0, 0, 0], a = 1, t = 0, solid = true, gloss, glow, bend } = {}) {
    const kinds = this.sets.get(mesh) || this.sets.set(mesh, {}).get(mesh), o = kinds[kind] ||= { mesh, kind, rows: [], cols: [], more: [], groups: [], ts: [], solid, free: true, gloss, glow, bend, cast: solid }, g = this.moves.length - 1; o.rows.push(row); o.cols.push([...(typeof color === "string" ? rgb(color) : color), a]); o.more.push([this.lifts[g], ...(typeof two === "string" ? rgb(two) : two)]); o.groups.push(g); o.ts.push(t); return this;
  }
  // Härchen, die von der Wolle abstehen, meist am Rand. p: Ort, q: nach außen
  hair(p, q, color, l = 40, t = 0) { const r = this.rand, d = norm(q.map((x) => x + (r() - .5) * 1.7)), e = norm(cross(d, [r() - .5, r() - .5, r() - .5])), f = cross(d, e), [a, b, c] = to(p), k = l * (.45 + r() * .6) / W; return this.add(HAIR, "fluff", [d[0] * k, e[0] * k, f[0] * k, a, -d[1] * k, -e[1] * k, -f[1] * k, b, d[2] * k, e[2] * k, f[2] * k, c], shade(color, .22), { a: .36, solid: false, t }); }
  tint(c, by = .07) { return shade(c, (this.rand() - .5) * 2 * by); }
  // Eine Fläche aus Maschen. f(u, v) → Ort; Reihen entlang u, Maschen entlang v · flat: gestrickt, die Maschen stehen genau übereinander
  knit(f, color, { w = 42, high = .84, cull = -.32, deep = 1, flat = false, cols, soft = 10, core = true, closed = true, t = 0 } = {}) {
    const N = 90, sum = [0], far = (a, b) => Math.hypot(...sub(a, b)), F = (u, v) => f(clamp(u), closed ? v : clamp(v)); for (let i = 1; i <= N; i++) sum.push(sum[i - 1] + [.12, .5, .88].reduce((s, v) => s + far(F(i / N, v), F((i - 1) / N, v)), 0) / 3);
    const L = sum[N], rows = Math.max(2, Math.round(L / (w * high))), when = (s) => { let i = 1; while (i < N && sum[i] < s) i++; return (i - 1 + (s - sum[i - 1]) / (sum[i] - sum[i - 1] || 1)) / N; };
    for (let i = 0; i < rows; i++) {
      const u = when((i + .5) / rows * L); let C = 0; for (let j = 0, a = F(u, 0); j < 20; j++) { const b = F(u, (j + 1) / 20); C += far(a, b); a = b; } const n = cols || Math.max(3, Math.round(C / w));
      for (let j = 0; j < n; j++) { const v = (j + (flat ? .5 : (i % 2) * .5 + .25)) / n, p = F(u, v), du = sub(F(u + .006, v), F(u - .006, v)), dv = sub(F(u, v + .006), F(u, v - .006)), N0 = norm(cross(du, dv)), N1 = !closed && N0[2] < 0 ? N0.map((x) => -x) : N0; if (N1[2] < cull) continue;
        const X = norm(dv).map((x) => x * C / n), Y = norm(cross(norm(dv), N1)).map((x) => x * L / rows), col = typeof color === "function" ? color({ x: p[0], y: p[1], z: p[2], u, v, i, j, n }) : color; if (!col) continue;
        const D = w * deep, [a, b, c] = to(p); this.add(STITCH, "wool", [X[0] / W, Y[0] / W, N1[0] * D / W, a, -X[1] / W, -Y[1] / W, -N1[1] * D / W, b, X[2] / W, Y[2] / W, N1[2] * D / W, c], this.tint(col), { t: t || u }); if (soft && this.rand() < (N1[2] < .45 ? 1 : .3)) this.hair(add(p, N1, w * .42), N1, col, w * .95, t || u); }
    }
    const of = (u, v) => { const [x, y, z] = F(u, v); return typeof color === "function" ? color({ x, y, z, u, v, i: 0, j: 0, n: 9 }) || "" : color; }, skin = (d) => grid(20, 22, (u, v) => { const p = F(u, v), du = sub(F(u + .01, v), F(u - .01, v)), dv = sub(F(u, v + .01), F(u, v - .01)), q = norm(cross(du, dv)).map((x, _, z) => !closed && z[2] < 0 ? -x : x); return to(Number.isFinite(q[0]) ? add(p, q, d) : p); }, true);
    // darunter dunkler Stoff, je Farbe ein Stück; was weich herabhängt (flow), biegt sich mit den Maschen, s. items()
    if (core) { const mesh = skin(-w * .10), bend = this.moves.at(-1)?.flex, parts = new Map(); for (let q = 0; q < mesh.idx.length; q += 6) { const a = mesh.idx[q], c = of(Math.min(mesh.uv[a * 2] + .02, .98), mesh.uv[a * 2 + 1] + .015); if (!c) continue; if (!parts.has(c)) parts.set(c, []); parts.get(c).push(...mesh.idx.subarray(q, q + 6)); }
      for (const [c, idx] of parts) this.add({ ...mesh, idx: new Uint32Array(idx), few: null }, "felt", place([0, 0, 0]), shade(c, -.42), { bend }); }
    return this;
  }
  // Praller Leib um eine Mittellinie [x, y, z, Dicke], an den Enden rund
  blob(points, color, opt = {}) { return this.knit(round(points, opt), color, opt); }
  cord(points, r, color, { n, full = true, m = 10, two, part = 0 } = {}) { const len = points.slice(1).reduce((s, q, i) => s + Math.hypot(...sub(q, points[i])), 0), R = typeof r === "function" ? (t) => r(t) / W : r / W; return this.add(yarn([{ p: points.map(to), r: R, n: n || Math.max(6, Math.round(len / 13)), m, full, part }]), "wool", place([0, 0, 0]), color, { two }); }
  one(mesh, kind, [x, y, z], s, color, { rz = 0, rx = 0, ry = 0, ...opt } = {}) { return this.add(mesh, kind, place(to([x, y, z]), (Array.isArray(s) ? s : [s, s, s]).map((q) => q / W), -rz * DEG, rx * DEG, ry * DEG), color, opt); }
  eye(p, r, { rx = 0, ry = 0, white = false } = {}) { if (white) this.one(BALL, "felt", p, [r * 1.7, r * 1.9, r * .5], "#fffaf0", { rx, ry }); return this.one(BEAD, "tin", white ? add(p, [0, 0, r * .34]) : p, [r, r * 1.12, r * .72], "#191720", { gloss: 3 }).one(SPARK, "paint", add(p, [-r * .30, -r * .40, r * (white ? 1.0 : .66)]), [r * .24, r * .24, r * .1], "#ffffff"); }
  // Pompon: viele Fadenenden, von der Mitte weg
  pompom([x, y, z], R, colors, { w = 17, flat = .8, dense = 1, cull = -.2, t = 0 } = {}) {
    const c = [colors].flat().map((q) => typeof q === "string" ? rgb(q) : q), n = Math.round(R * R * 4 * Math.PI / (w * w * 2.3) * dense), r = this.rand; this.one(BALL, "felt", [x, y, z], [R * .84, R * .84, R * .84 * flat], shade(c[0], -.52), { t });
    for (let i = 0; i < n; i++) { const h = 1 - (i + .5) / n * 2, a = i * 2.39996, q = Math.sqrt(1 - h * h); let d = norm([q * Math.cos(a) + (r() - .5) * .4, q * Math.sin(a) + (r() - .5) * .4, h + (r() - .5) * .4]); if (d[2] < cull) continue;
      const l = R * .42, o = d, k = R * (.62 + r() * .09), th = w * 4.8, [a0, b0, c0] = to([x + o[0] * k, y - o[1] * k, z + o[2] * k * flat]); d = norm(d.map((x) => x + (r() - .5) * .95)); const e = norm(cross(d, Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), f = cross(d, e);
      this.add(TUFT, "wool", [d[0] * l / W, e[0] * th / W, f[0] * th / W, a0, d[1] * l / W, e[1] * th / W, f[1] * th / W, b0, d[2] * l * flat / W, e[2] * th / W, f[2] * th / W, c0], this.tint(c[Math.floor(r() * c.length)], .10), { t }); if (r() < (d[2] < .4 ? .35 : .10)) this.hair([x + d[0] * R * .96, y - d[1] * R * .96, z + d[2] * R * flat], [d[0], -d[1], d[2]], c[0], 36, t); }
    return this;
  }
  // Knäuel: Bündel von Windungen, jedes in eine andere Richtung
  skein([x, y, z], R, color, { flat = .8, bundles = 7, w = .10, seed = 3, glow = .10 } = {}) {
    const r = random(seed), W0 = 1 - bundles * .030; this.one(BALL, "felt", [x, y, z], [R * W0, R * W0, R * W0 * flat], shade(color, -.45));
    for (let b = 0; b < bundles; b++) { const rx = b ? (r() - .5) * 2.4 : 0, ry = b ? (r() - .5) * 2.4 : 1.3, rz = b * 1.1 + r(), n = b ? 3 + Math.floor(r() * 2) : 7, off = b ? (r() - .5) * .5 : 0; for (let i = -n; i <= n; i++) { const d = clamp(off + i * w * 1.30, -.95, .95), q = Math.sqrt(1 - d * d), g = W0 + b * .030, m = times(place(to([x, y, z]), [R * g / W, R * g / W, R * g * flat / W]), times(place([0, 0, 0], 1, rz, rx, ry), place([0, 0, d], [q, q, 1]))); this.add(HOOP, "wool", m, this.tint(color, .05), { glow }); } }
    for (let i = 0; i < R * 1.1; i++) { const a = r() * 6.283, h = Math.pow(r(), 1.8), q = Math.sqrt(1 - h * h), d = [q * Math.cos(a), q * Math.sin(a), h]; this.hair([x + d[0] * R, y + d[1] * R, z + d[2] * R * flat], d, color, 44); }
    return this;
  }
  // Ausgeschnittener Filz, dick und mit weicher Kante; stitch: Farbe der Naht darauf
  felt(outline, z, color, { thick = 9, stitch, inset = 20, long = 30, gap = 22 } = {}) {
    const p = turnRight(outline); this.add(slab(p, z, thick), "felt", place([0, 0, 0]), color); if (stitch) this.seam(shrink(p, inset), z + thick, stitch, { long, gap, closed: true }); return this;
  }
  seam(p, z, color, { long = 30, gap = 22, closed = false, r = 1 } = {}) { const line = even(closed ? [...p, p[0]] : p), n = Math.max(1, Math.round(line.length / (long + gap))); for (let i = 0; i < n; i++) { const s = (i + .5) / n, [x, y] = line.at(s), [a, b] = line.at(s + .002), [c, d] = line.at(s - .002); this.add(DASH, "wool", place(to([x, y, z]), [long / W, 62 * r / W, 62 * r / W], -Math.atan2(b - d, a - c)), color); } return this; }
  *items() {
    const all = [...this.sets.values()].flatMap((k) => Object.values(k)).sort((a, b) => b.solid - a.solid);
    for (const { groups, ts, ...o } of all) {
      if (o.bend) { const { mesh } = o, rest = mesh.p; yield { ...o, mesh: { ...mesh, p: rest.slice() }, move({ mesh: m }, v) { for (let i = 0; i < rest.length; i += 3) { const [dx, dz] = o.bend(v, m.uv[i / 3 * 2]); m.p[i] = rest[i] + dx; m.p[i + 2] = rest[i + 2] + dz; } m.changed = true; } }; continue; }
      front(o.rows, [o.rows, o.cols, o.more, groups, ts]);
      const base = new Float32Array(o.rows.flat()), moving = groups.some((g) => this.moves[g]), moves = this.moves;
      const set = (to_, v) => { const M = moves.map((m) => m && !m.flex ? m(v) : null); for (let i = 0; i < groups.length; i++) { const g = groups[i], m = M[g], k = i * 12;
        if (m) for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) to_[k + r * 4 + c] = m[r * 4] * base[k + c] + m[r * 4 + 1] * base[k + 4 + c] + m[r * 4 + 2] * base[k + 8 + c] + (c === 3 ? m[r * 4 + 3] : 0);
        else if (moves[g]) { const [dx, dz, w] = moves[g].flex(v, ts[i]), a = Math.cos(w), b = Math.sin(w); for (let c = 0; c < 3; c++) { to_[k + c] = a * base[k + c] - b * base[k + 4 + c]; to_[k + 4 + c] = b * base[k + c] + a * base[k + 4 + c]; to_[k + 8 + c] = base[k + 8 + c]; } to_[k + 3] = base[k + 3] + dx; to_[k + 7] = base[k + 7]; to_[k + 11] = base[k + 11] + dz; }
        else for (let c = 0; c < 12; c++) to_[k + c] = base[k + c]; } };
      const now = base.slice(); if (moving) set(now, STILL); const rows = Array.from({ length: groups.length }, (_, i) => [...now.subarray(i * 12, i * 12 + 12)]);
      yield { ...o, rows, ...moving && { move(it, v) { set(it.rows, v); it.changed = true; } } };
    }
  }
}
const BEAD = sphere(12), SPARK = sphere(6);

// ---- Flächen und Umrisse
function round(points, { flat = 1, roll = 0 } = {}) { // Hülle um eine Mittellinie: f(u, v), v = .25 zeigt zum Auge
  const at = points.length > 1 ? curve(points) : () => points[0], a = points[0][3], b = points.at(-1)[3], axis = (t) => points.length > 1 ? norm(sub(at(Math.min(t + .01, 1)), at(Math.max(t - .01, 0))).slice(0, 3)) : [0, -1, 0]; let len = 0; for (let i = 1; i <= 40; i++) len += Math.hypot(...sub(at(i / 40), at((i - 1) / 40)).slice(0, 3)); if (points.length === 1) len = 0;
  const A = a * Math.PI / 2, B = b * Math.PI / 2, all = A + len + B;
  const known = new Map(), cut = (u) => { // ein Querschnitt; dieselben braucht man oft
    let k = known.get(u); if (k) return k; const s = u * all, t = len ? clamp((s - A) / len) : 0, q = at(t), d = axis(t), c = s < A ? (A - s) / a : s > A + len ? (s - A - len) / b : 0, R = Math.max(q[3] * Math.cos(c), .5), o = (s < A ? -1 : 1) * Math.sin(c) * (s < A ? a : b), e = norm(cross(d, Math.abs(d[2]) > .92 ? [0, 1, 0] : [0, 0, 1])), f = cross(e, d);
    k = [q[0] + d[0] * o, q[1] + d[1] * o, q[2] + d[2] * o * flat, e[0] * R, e[1] * R, e[2] * R * flat, f[0] * R, f[1] * R, f[2] * R * flat]; known.set(u, k); return k;
  };
  return (u, v) => { const k = cut(u), w = (v + roll) * 2 * Math.PI, c = Math.cos(w), n = Math.sin(w); return [k[0] + k[3] * c + k[6] * n, k[1] + k[4] * c + k[7] * n, k[2] + k[5] * c + k[8] * n]; };
}
const even = (p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); const length = s.at(-1); return { length, at: (t) => { const L = clamp(t) * length; let i = 1; while (i < p.length - 1 && s[i] < L) i++; const k = (L - s[i - 1]) / (s[i] - s[i - 1] || 1); return [mix(p[i - 1][0], p[i][0], k), mix(p[i - 1][1], p[i][1], k)]; } }; };
const area = (p) => p.reduce((s, [x, y], i) => { const [a, b] = p[(i + 1) % p.length]; return s + x * b - a * y; }, 0);
const turnRight = (p) => area(p) < 0 ? [...p].reverse() : p;
const outward = (p) => p.map((_, i) => { const a = p[(i + p.length - 1) % p.length], b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[1] - a[1]) / l, -(b[0] - a[0]) / l]; });
const shrink = (p, d) => { const o = outward(p); return p.map(([x, y], i) => [x - o[i][0] * d, y - o[i][1] * d]); };
function slab(p, z, thick) { // ausgeschnittene Fläche mit runder Kante, p rechtsherum
  const N = p.length, o = outward(p), P = [], U = [], I = [], ring = (d, h) => p.forEach(([x, y], i) => { const X = x + o[i][0] * d, Y = y + o[i][1] * d; P.push(...to([X, Y, h])); U.push(X / 100, Y / 100); });
  ring(-thick * .9, z + thick); ring(-thick * .35, z + thick * .86); ring(0, z + thick * .45); ring(0, z - thick * .4); for (let r = 0; r < 3; r++) for (let i = 0; i < N; i++) { const a = r * N + i, b = r * N + (i + 1) % N; I.push(a, a + N, b, b, a + N, b + N); }
  const left = p.map((_, i) => i), turn = (a, b, c) => (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0]); let guard = N * N;
  while (left.length > 2 && guard--) { let cut = false; for (let i = 0; i < left.length; i++) { const a = left[(i + left.length - 1) % left.length], b = left[i], c = left[(i + 1) % left.length]; if (turn(a, b, c) <= 0) continue; if (left.some((q) => q !== a && q !== b && q !== c && turn(a, b, q) >= 0 && turn(b, c, q) >= 0 && turn(c, a, q) >= 0)) continue; I.push(a, b, c); left.splice(i, 1); cut = true; break; } if (!cut) { I.push(left[0], left[1], left[2]); left.splice(1, 1); } }
  return normals({ p: new Float32Array(P), uv: new Float32Array(U), idx: new Uint32Array(I) });
}

// ---- Bewegung
const about = ([x, y, z], { rx = 0, ry = 0, rz = 0, dx = 0, dy = 0, dz = 0 }) => { const [a, b, c] = to([x, y, z]); return times(place([a + dx, b + dy, c + dz], 1, rz, rx, ry), place([-a, -b, -c])); };
const wobble = (foot, { much = 1, phase = foot[0] * .01, speed = 1.3 } = {}) => (v) => about(foot, { rz: -(v.swing[0] * .42 + Math.sin(v.time * speed + phase) * .012) * much, rx: (-v.swing[1] * .5 + Math.sin(v.time * speed * .7 + phase) * .010) * much, ry: v.swing[0] * .5 * much }); // steht und wackelt wie ein Stofftier
const dangle = (top, { much = 1, phase = top[0] * .013, speed = 1.2 } = {}) => (v) => about(top, { rz: (v.swing[0] * .8 + Math.sin(v.time * speed + phase) * .022) * much, rx: v.swing[1] * .6 * much });                                                     // hängt an einem Faden
const float = (c, { much = 1, phase = c[0] * .013 + c[1] * .007, speed = 1.4 } = {}) => (v) => about(c, { dx: (v.swing[0] * .14 + Math.sin(v.time * speed + phase) * .0035) * much, dy: (v.swing[1] * .14 + Math.cos(v.time * speed * .8 + phase) * .003) * much, rx: -v.swing[1] * .6 * much, ry: v.swing[0] * .6 * much, rz: -v.swing[0] * .16 * much });
const flow = ({ much = 1, phase = 0, out = .10 } = {}) => ({ flex: (v, t) => { const e = Math.pow(t, 1.4); return [(v.swing[0] * .55 * e + Math.sin(v.time * 1.25 + phase - t * 1.6) * .012 * e) * much, (out * v.pop * t + v.swing[1] * .28 * e) * much, (v.swing[0] * .8 * t + Math.cos(v.time * 1.25 + phase - t * 1.6) * .02 * t) * much]; } }); // hängt lang herab, unten schwingt es am meisten

// ---- Der Grund: Filz mit Schlingstich
function box(x0, y0, x1, y1, r, k = 7) { const p = []; for (const [cx, cy, a] of [[x1 - r, y0 + r, -90], [x1 - r, y1 - r, 0], [x0 + r, y1 - r, 90], [x0 + r, y0 + r, 180]]) for (let i = 0; i <= k; i++) { const w = (a + i * 90 / k) * DEG; p.push([cx + Math.cos(w) * r, cy + Math.sin(w) * r]); } return p; }
let soil = null; // für alle Karten derselbe
function ground(b, color, edge) {
  b.group(null).add(soil ||= slab(turnRight(box(5, 5, W - 5, H - 5, 46)), -8, 8), "felt", place([0, 0, 0]), color);
  const p = box(15, 15, W - 15, H - 15, 38), line = even([...p, p[0]]); b.cord([...Array(163)].map((_, i) => [...line.at((i / 160) % 1), 8]), 11, edge, { n: 420, m: 7 });
  const teeth = 78; for (let i = 0; i < teeth; i++) { const s = (i + .5) / teeth, [x, y] = line.at(s), [a, c] = line.at(s + .001), [d, e] = line.at(s - .001), w = Math.atan2(c - e, a - d) + Math.PI / 2; b.add(DASH, "wool", place(to([x + Math.cos(w) * 24, y + Math.sin(w) * 24, 7]), [52 / W, 74 / W, 74 / W], -w), edge); }
  return b;
}
const hill = (y, amp, seed, base = H + 20) => { const r = random(seed), a = r() * 6, c = r() * 6, p = []; for (let i = 0; i <= 24; i++) { const x = mix(4, W - 4, i / 24); p.push([x, y + Math.sin(x / 170 + a) * amp * .6 + Math.sin(x / 310 + c) * amp]); } p.push([W - 4, H - 40]); for (let i = 1; i <= 5; i++) { const w = i * 18 * DEG; p.push([W - 46 + Math.cos(w) * 42, H - 46 + Math.sin(w) * 42]); } for (let i = 0; i <= 5; i++) { const w = (90 + i * 18) * DEG; p.push([46 + Math.cos(w) * 42, H - 46 + Math.sin(w) * 42]); } return p; };

// ---- Pflanzen
const pose = ([x, y, z], R, turn = 0, rx = 0, ry = 0) => times(place(to([x, y, z]), 1, -turn * DEG, rx * DEG, ry * DEG), place([0, 0, 0], R / W));
const track = (points) => { const at = curve(points), N = 80, s = [0]; for (let i = 1, a = at(0); i <= N; i++) { const b = at(i / N); s.push(s[i - 1] + Math.hypot(...sub(b, a).slice(0, 3))); a = b; } const length = s[N], where = (t) => { const L = clamp(t) * length; let i = 1; while (i < N && s[i] < L) i++; return at((i - 1 + (L - s[i - 1]) / (s[i] - s[i - 1] || 1)) / N); }; return { length, at: where, turn: (t) => { const a = where(t - .01), b = where(t + .01); return Math.atan2(b[1] - a[1], b[0] - a[0]) / DEG; } }; };
const arc = (n, from, step) => Array.from({ length: n }, (_, i) => from + i * step);
const oval = (wide, len = 1, x0 = .10) => (t) => { const a = t * 125 * DEG, m = (len + x0) / 2; return [m + (len - m) * Math.cos(a), wide * Math.sin(a) * (Math.abs(t) > .72 ? mix(1, .80, (Math.abs(t) - .72) / .28) : 1)]; };
const notched = (t) => { const [x, y] = oval(.37)(t); return [x - .17 * Math.exp(-((t / .13) ** 2)) + .02, y]; }, frilled = (t) => { const a = t * 128 * DEG, k = 1 + .055 * Math.cos(t * 17); return [.54 + .46 * Math.cos(a) * k, .52 * Math.sin(a) * k]; };
const PLUM = petal(oval(.45), { n: 7, cup: (x, y) => .10 + .30 * x * x + y * y * .5, edge: .062 }), CHERRY = petal(notched, { n: 6, cup: (x, y) => .08 + .24 * x * x + y * y * .5, edge: .056 }), FRILL = petal(frilled, { n: 9, two: .5, cup: (x, y) => .06 + .42 * x * x + .06 * Math.sin(y * 17) * x, edge: .050 }), FALL = petal((t) => { const a = t * 140 * DEG, x = .54 + .46 * Math.cos(a); return [x, .37 * Math.sin(a) * mix(.52, 1, smooth(.15, .75, x))]; }, { n: 9, two: (i) => [0, 0, 0, .14, .60, .14, 0, 0, 0][i], cup: (x, y) => .30 * Math.sin(x * 2.9) - y * y * .3, edge: .05 }), WING = petal((t) => { const a = t * 132 * DEG; return [.52 + .48 * Math.cos(a), .44 * Math.sin(a) + .06 * Math.sin(a * 2)]; }, { n: 9, two: .62, cup: (x, y) => .10 * Math.sin(x * 3), edge: .06 });
const slim = (b, p = 1.3) => (x) => b * Math.pow(Math.sin(Math.PI * Math.pow(clamp(x), .72)), p) + .012;
const OVAL = leaf(slim(.26, .8), { n: 7 }), LANCE = leaf(slim(.135, .9), { n: 9, slant: .14, rib: .030 }), LOBE = leaf(slim(.18, 1.1), { n: 8, slant: .17, rib: .034, edge: .026 }), ROUND = leaf(slim(.36, .62), { n: 5, slant: .20, rib: .05 });
const HEART = leaf((x) => .56 * Math.pow(Math.sin(Math.PI * clamp(Math.pow((x + .10) / 1.10, .60))), .9), { n: 11, slant: .13, rib: .026, edge: .030, cup: (x, y) => .10 * Math.sin(x * 3) - y * y * .35 });
const LOOP = yarn([{ p: [[.04, -.02, 0], [.45, -.085, .13], [.86, -.095, .16], [1, 0, .13], [.86, .095, .16], [.45, .085, .13], [.04, .02, 0]], r: .062, n: 22, m: 6 }]); // Schlinge, ein Blatt der Chrysantheme
const PLUME = yarn([{ p: [[0, 0, 0], [.34, -.012, .01], [.66, .010, .01]], r: swell(.022, .030, .026, .016), n: 12, m: 5, full: true }, ...Array.from({ length: 24 }, (_, i) => { const q = random(i * 7 + 1), s = i / 23, at = mix(.56, 0, s), a = mix(-.04, .62, s) + q() * .10, l = mix(.46, .64, s) * (.86 + q() * .26), z = (q() - .35) * .20; return { p: [[at, 0, 0], [at + l * .38, a * l * .22, z * .6], [at + l * .72, a * l * .78, z], [at + l * .88, a * l * 1.42 + l * .13, z * .7]], r: swell(.018, .030, .032, .012), n: 12, m: 5, full: true }; })]); // Rispe aus losen Fäden, nach x, neigt sich zu +y

Object.assign(Basket.prototype, {
  // Blüte aus gleichen Blättern. lean: Neigung [um x, um y] · steep: wie weit sich die Blätter heben · wide: Breite der Blätter
  flower(p, R, { mesh, n = 5, turn = 0, steep = 0, color, two, lean = [0, 0], wide = 1, from = 0, up = 0, fuzz = 7, t = 0 }) {
    const base = pose(p, R, turn, ...lean), colors = [color].flat(); for (let i = 0; i < n; i++) this.add(mesh, "wool", times(base, times(place([0, 0, up + (i % 2) * .012], 1, i / n * 2 * Math.PI, 0, -steep * DEG), place([from, 0, 0], [1, wide, 1]))), this.tint(colors[i % colors.length], .04), { two, t });
    for (let i = 0; i < fuzz; i++) { const a = this.rand() * 6.28; this.hair([p[0] + Math.cos(a) * R * .9, p[1] + Math.sin(a) * R * .9, p[2] + R * .3], [Math.cos(a), Math.sin(a), .4], colors[0], 34, t); } return this;
  },
  heart(p, r, color, { lean = [0, 0], t = 0, h = .8 } = {}) { return this.add(NUB, "wool", times(pose(p, 1, 0, ...lean), place([0, 0, 0], [r, r, r * h])), color, { t }); },
  leaf([x, y, z], w, l, b, color, two, { mesh = OVAL, rx = 0, ry = 0, t = 0, roll = 0 } = {}) { return this.add(mesh, "wool", times(place(to([x, y, z]), 1, -w * DEG), times(place([0, 0, 0], 1, 0, roll * DEG, -ry * DEG), place([0, 0, 0], [l / W, b * l / W, l / W]))), this.tint(color, .05), { two: two || shade(color, .28), t }); },
  // Luftmaschenkette, kann beim Schwingen durchhängen
  chain(points, w, color, { from = 0, till = 1, r = 1 } = {}) { const q = track(points), n = Math.max(2, Math.round(q.length / (w * .82))); for (let i = 0; i < n; i++) { const s = (i + .5) / n, [x, y, z] = q.at(s); this.add(STITCH, "wool", place(to([x, y, z]), [w / W, q.length / n / W, w * r / W], -(q.turn(s) + 90) * DEG), this.tint(color, .05), { t: mix(from, till, s) }); } return this; },
  plum(p, R, turn = 0, { lean, color = "#dc3a42", two = "#a81f38", heart = "#f7c843" } = {}) { return this.flower(p, R, { mesh: PLUM, turn, color, two, lean, steep: 4 }).heart(add(p, [0, 0, R * .14]), R * .22, heart, { lean }); },
  cherry(p, R, turn = 0, { lean, color = "#fbc3d3", two = "#ea7ba2", heart = "#fae08a" } = {}) { return this.flower(p, R, { mesh: CHERRY, turn, color, two, lean, steep: 5 }).heart(add(p, [0, 0, R * .13]), R * .16, heart, { lean }); },
  peony(p, R, turn = 0, { lean = [0, 0], colors = ["#e0567f", "#ee7c9c", "#f7a5b8", "#fbc8d0"], two = "#b52c5c", heart = "#f8cf55" } = {}) {
    [[8, 1, 2, 0], [7, .79, 15, 24], [6, .58, 30, 8], [5, .38, 50, 40]].forEach(([n, s, steep, a], i) => this.flower(p, R * s, { mesh: FRILL, n, turn: turn + a, color: colors[i], two, lean, steep, up: .04 + i * .07, wide: [.74, .80, .88, .98][i], fuzz: i ? 0 : 12 }));
    for (let i = 0; i < 8; i++) { const a = i * 360 / 7 * DEG, k = i < 7 ? R * .125 : 0; this.heart(add(p, [Math.cos(a) * k, Math.sin(a) * k, R * (i < 7 ? .40 : .43)]), R * .078, heart, { lean }); } return this;
  },
  kiku(p, R, turn = 0, { lean = [0, 0], colors = ["#f3b62c", "#f9cc45", "#fcdf7c"], heart = "#e08a24", n = 18 } = {}) {
    [[n, 1, 3], [n - 3, .80, 13], [n - 7, .59, 26], [n - 10, .38, 44]].forEach(([k, s, steep], i) => this.flower(p, R * s, { mesh: LOOP, n: k, turn: turn + i * 11, color: colors[Math.min(i, colors.length - 1)], lean, steep, up: .03 + i * .06, wide: [.95, 1, 1.1, 1.3][i], fuzz: i ? 0 : 10 })); return this.heart(add(p, [0, 0, R * .20]), R * .13, heart, { lean });
  },
  // Schwertlilie, von vorn: drei Blätter hängen, drei stehen
  iris([x, y, z], S, { color = "#6847c4", light = "#9478e0", two = "#f7cd48", stem = 0, bend = 0 } = {}) {
    if (stem) this.chain([[x, y + S * .1, z - 6], [x + bend * .4, y + stem * .5, z - 14], [x + bend, y + stem, z - 18]], 32, "#4f9a50");
    const p = (w, l, b, c, t, h, ry) => this.add(FALL, "wool", times(place(to([x, y, z + h]), 1, -w * DEG), times(place([0, 0, 0], 1, 0, 0, -ry * DEG), place([0, 0, 0], [l * S / W, b * S / W, S / W]))), this.tint(c, .04), { two: t });
    p(-122, .80, .66, light, shade(light, .4), 0, 10); p(-58, .80, .66, light, shade(light, .4), 2, 10); p(-90, .98, .80, light, shade(light, .4), S * .07, 14); p(146, .98, .92, color, two, S * .10, 12); p(34, .98, .92, color, two, S * .10, 12); p(90, 1.06, 1.06, color, two, S * .17, 18);
    this.heart([x, y - S * .02, z + S * .24], S * .13, "#f3ead6"); for (let i = 0; i < 8; i++) { const a = this.rand() * 6.28; this.hair([x + Math.cos(a) * S * .8, y + Math.sin(a) * S * .8, z + S * .3], [Math.cos(a), Math.sin(a), .3], color, 34); } return this;
  },
  maple([x, y, z], R, turn = 0, { color = "#e8642c", two = "#f9b54a", lean = [0, 0], stem = true } = {}) {
    const base = pose([x, y, z], R, turn, ...lean); [[0, 1, 1], [-46, .90, .96], [46, .90, .96], [-94, .68, .90], [94, .68, .90], [-140, .42, .9], [140, .42, .9]].forEach(([w, l, b], i) => this.add(LOBE, "wool", times(base, times(place([0, 0, .06 - i * .008], 1, (90 - w) * DEG, 0, .03), place([0, 0, 0], [l, b * 1.05, l]))), this.tint(color, .06), { two }));
    if (stem) { const a = (90 + turn) * DEG; this.cord([[x, y, z + 4], [x + Math.cos(a) * R * .34, y + Math.sin(a) * R * .34, z + 6], [x + Math.cos(a + .25) * R * .62, y + Math.sin(a + .25) * R * .62, z + 4]], R * .036 + 3, two, { m: 6 }); } return this;
  },
  // Schwertförmiges Blatt, gestrickt, unten breit
  blade(points, wide, color, { cols = 3, t = 0 } = {}) { const q = track(points); return this.knit((u, v) => { const c = q.at(u), w = (q.turn(u) + 90) * DEG, b = (v - .5) * wide * Math.pow(1 - Math.pow(u, 2.2), .8); return [c[0] + Math.cos(w) * b, c[1] + Math.sin(w) * b, c[2] + 9 - Math.abs(v - .5) * 18]; }, color, { w: wide / cols, high: 1, cols, flat: true, closed: false, soft: 1 }); },
  // Blütentraube der Glyzinie: Noppen, unten kleiner und dunkler. Hängt an ihrem oberen Ende
  raceme([x, y, z], l, wide, { size = 34, colors = ["#e6d9ff", "#c0a4f2", "#956fe0", "#7048c4"], phase = x * .01, much = 1, lift = .02 } = {}) {
    this.group(flow({ phase, much, out: .12 }), lift); const c = colors.map((q) => typeof q === "string" ? rgb(q) : q), high = size * 1.16, n = Math.round(l / high); for (let i = 0; i <= n; i++) { const t = i / n, w = wide * Math.pow(1 - t, .62) * Math.min(1, .7 + i * .15), r = size * mix(1.06, .74, t), K = Math.max(1, Math.round(w / (size * 1.42))), k = Math.max(1, K - i % 2), E = Math.max(w / 2 - r, r * .3), a = clamp(t * 3 + (this.rand() - .5) * .7, 0, 2.99), C = c[Math.floor(a)].map((v, j) => mix(v, c[Math.floor(a) + 1][j], a % 1));
      for (let j = 0; j < k; j++) { const s = K > 1 ? (j * 2 - k + 1) / (K - 1) : i % 2 ? .8 : -.8, px = x + s * E + (this.rand() - .5) * 9, py = y + t * l + s * s * 10, pz = z + (1 - s * s) * w * .26 + (i % 2) * 6; this.add(NUB, "wool", place(to([px, py, pz]), [r / W, r / W, r / W], this.rand() * 3, .25, s * .5), this.tint(C, .07), { t }); if (this.rand() < .5) this.hair([px + s * r, py, pz + r * .5], [s, .2, .3], C, 32, t); } }
    return this;
  },
  // Rispe des Susuki an ihrem Halm
  susuki(points, L, { color = "#f0dfb6", stalk = "#b9a24e", much = 1, side = 1, lift = .04, thick = 26 } = {}) { const q = track(points), e = q.at(1), w = q.turn(1); this.group(wobble(points[0], { much: much * .6, phase: points[0][0] * .02 }), lift); this.chain(points, thick, stalk);
    for (const [d, s, k, z] of [[-14, 1, 0, 0], [10, .86, .10, 14], [-30, .78, -.06, 24]]) this.add(PLUME, "wool", times(place(to([e[0], e[1], e[2] + z]), 1, -(w + d * side) * DEG), place([0, 0, 0], [s * L / W, side * -s * L / W, s * L / W])), this.tint(k < 0 ? shade(color, k) : shade(color, k), .02)); return this; },
  // Zweig des Buschklees: Kleeblätter und kleine Noppen
  clover(points, n, { size = 66, pink = ["#e0508c", "#f487ae"], green = ["#6cab4c", "#4f9446"], stem = "#8a7a3e", move, lift = .03 } = {}) { this.group(move || dangle(points[0], { much: .5 }), lift); const q = track(points); this.chain(points, 24, stem);
    for (let i = 1; i <= n; i++) { const s = i / n * .98, [x, y, z] = q.at(s), w = q.turn(s), side = i % 2 ? 1 : -1, k = size * mix(1.08, .74, s); for (const d of [-44, 0, 44]) this.leaf([x, y, z + 12 + (d ? 0 : 8)], w + side * 74 + d, k, .74, green[(i + (d ? 0 : 1)) % 2], null, { mesh: OVAL, ry: 12 });
      for (const [a, f, r] of [[-side * 60, .62, .27], [-side * 96, .80, .23], [-side * 74, 1.12, .19]]) { const X = x + Math.cos((w + a) * DEG) * k * f, Y = y + Math.sin((w + a) * DEG) * k * f; this.heart([X, Y, z + 14], k * r * 1.15, this.tint(pink[(i + (r < .25 ? 1 : 0)) % 2], .06)); } } return this; },
  // Weidenrute mit Blättern, hängt lang herab
  willow(x, y, l, { z = 24, size = 92, colors = ["#7dbb50", "#5da046", "#97cb62"], much = 1, step = 74 } = {}) { this.group(flow({ phase: x * .02, much, out: .10 }), .02); this.chain([[x, y, z], [x + Math.sin(x) * 12, y + l * .5, z], [x, y + l, z]], 24, "#6d8a3e"); const n = Math.floor(l / step); for (let i = 1; i <= n; i++) { const t = i / n, side = i % 2 ? 1 : -1; for (const d of [-1, 1]) this.leaf([x + d * 5, y + t * l - 12 + (d === side ? 0 : 26), z + 12], 90 - d * 34, size * mix(1.05, .8, t), 1.35, colors[(i + (d > 0 ? 1 : 0)) % 3], null, { mesh: LANCE, t, ry: 8 }); if (i === n) this.leaf([x, y + l - 6, z + 10], 90, size * .8, 1.3, colors[1], null, { mesh: LANCE, t: 1 }); } return this; },
  // Paulownie: großes Blatt, und die Blüten als Kerze
  broad(p, w, R, { color = "#4c9c55", two = "#a5d37e", lift = .02 } = {}) { this.group(float(p, { much: .7 }), lift); this.leaf(p, w, R, .92, color, two, { mesh: HEART, ry: 5 }); for (let i = 0; i < 9; i++) { const a = (w + (i - 4) * 12) * DEG, k = R * (1 - .095 * Math.abs(i - 4)); this.hair([p[0] + Math.cos(a) * k, p[1] + Math.sin(a) * k, p[2] + 20], [Math.cos(a), Math.sin(a), .3], color, 40); } return this; },
  spire([x, y, z], w, L, { n = 5, r = 46, colors = ["#7a52c8", "#a27fe6", "#cdb6f8"], heart = "#fff0c0", lift = .06 } = {}) { this.group(wobble([x, y, z], { much: .8 }), lift); const c = Math.cos(w * DEG), d = Math.sin(w * DEG); this.chain([[x, y, z], [x + c * L * .5, y + d * L * .5, z + 8], [x + c * L * .94, y + d * L * .94, z + 10]], 24, "#7d8a48");
    for (let i = 0; i <= n; i++) { const t = i / n, k = r * mix(1.5, .95, t), C = colors[Math.min(2, Math.floor(t * 2.6))]; for (const s of i === n ? [0] : [-1, 1]) { const q = [x + c * L * (t * .92 + .07) - d * s * k * .98, y + d * L * (t * .92 + .07) + c * s * k * .98, z + 24 + (n - i) * 5 + (s > 0 ? 4 : 0)], turn = w + s * 46; // Glocke: drei Zipfel nach außen, zwei nach hinten
      for (const [a, l, h] of [[-104, .74, 0], [104, .74, 0], [-52, .96, 5], [52, .96, 5], [0, 1.06, 10]]) this.add(PLUM, "wool", times(place(to([q[0], q[1], q[2] + h]), 1, -(turn + a) * DEG), times(place([0, 0, 0], 1, 0, 0, -18 * DEG), place([0, 0, 0], [k * l / W, k * .92 / W, k / W]))), this.tint(C, .05), { two: shade(C, .5) }); this.heart(add(q, [0, 0, k * .34]), k * .27, i === n ? shade(C, .3) : heart); this.hair([q[0] + c * k, q[1] + d * k, q[2] + 20], [c, d, .3], C, 34); } } return this; },
  // Schal statt Gedichtstreifen: gestrickt, mit Fransen. motif(i, j) → Farbe oder nichts
  scarf({ blue = false, x = 600, y = 190, l = 1060, wide = 246, poem, motif = NORDIC, how = "wave", lean = 0 }) {
    const C = blue ? "#2f56b4" : "#d5303c", D = blue ? "#1f3d8e" : "#a71f2e", L = "#fdf0d6", cols = 7, a = lean * DEG, S = (u) => ({ wave: Math.sin(u * 5.2 - .3) * 26 * (.35 + u), curve: Math.sin(u * 3.0) * 70, zig: Math.sin(u * 6.6) * 34 * (1 - u * .3) })[how];
    const at = (u, v) => { const d = S(u), g = (S(Math.min(u + .01, 1)) - S(Math.max(u - .01, 0))) / (.02 * l), q = (v - .5) * wide, X = d + q, Y = u * l - q * g; return [x + X * Math.cos(a) - Y * Math.sin(a), y + X * Math.sin(a) + Y * Math.cos(a), 34 + 26 * Math.sin(u * 7.5 + .6) + 40 * smooth(0, .3, u) + (v - .5) * 30 * Math.sin(u * 5)]; };
    this.group(flow({ phase: x * .01, out: .16, much: .9 }), .03); this.knit(at, ({ i, j, n }) => j === 0 || j === n - 1 ? D : !poem && motif(i, j) ? L : C, { w: wide / cols, high: .86, cols, flat: true, closed: false, cull: -1 });
    for (const [u, s] of [[1, 1], [0, -1]]) for (let j = 0; j < cols; j++) { const p = at(u, (j + .5) / cols), r = this.rand; this.add(TUFT, "wool", place(to([p[0], p[1] - s * 8, p[2] + 4]), [96 / W, 118 / W, 118 / W], (-90 * s + (r() - .5) * 16 - lean) * DEG), this.tint(j % (cols - 1) ? C : D, .06), { t: u }); }
    if (poem) for (const { points } of lettering(poem, .5, .5, 1, 1)) { const line = points.map(([X, Y]) => { const p = at(mix(.09, .93, Y), mix(.17, .83, X)); return [p[0], p[1], p[2] + 27, mix(.09, .93, Y)]; }); this.embroider(line, L); }
    return this;
  },
  // Kleines aus Filz genäht: Schnäbel, Hufe, Zehen
  soft(points, color, opt = {}) { const f = round(points, opt); return this.add(grid(16, 18, (u, v) => to(f(u, v)), true), "felt", place([0, 0, 0]), color); },
  // Aufgestickt: Stich an Stich entlang der Linie [x, y, z, t]
  embroider(line, color, { step = 15, thick = 98 } = {}) { const q = track(line), n = Math.max(2, Math.round(q.length / step)); for (let i = 0; i < n; i++) { const s = (i + .5) / n, e = q.at(s); this.add(DASH, "wool", place(to(e), [q.length / n * 1.9 / W, thick / W, thick * .86 / W], -q.turn(s) * DEG), color, { t: e[3] || 0 }); } return this; },
  // Gefäß, ein wenig von oben gesehen: rand(u) → [Halbmesser, Höhe], u von oben nach unten
  vessel([x, y, z], rand, color, { deep = .8, tilt = .20, ...opt } = {}) { return this.knit((u, v) => { const [R, h] = rand(u), a = v * 2 * Math.PI; return [x + Math.cos(a) * R, y + h + Math.sin(a) * R * tilt, z + Math.sin(a) * R * deep]; }, color, opt); },
  land(p, z, color, stitch) { this.group(null).felt(p, z, color); return stitch ? this.seam(p.slice(1, 24).map(([x, y]) => [x, y + 22]), z + 9, stitch) : this; },
  // Stricknadel oder Zweig aus Holz
  needle(a, b, r, { color = "#d9a566", knob = "#c8452e" } = {}) { this.add(yarn([{ p: [a, b].map(to), r: r / W, n: 8, m: 12, full: true }]), "tin", place([0, 0, 0]), color, { gloss: 1 }); if (knob) this.one(BALL, "tin", a, r * 2.1, knob, { gloss: 1.6 }); return this; },
  bough(points, r0, r1, color = "#8a5c40", { w = 34 } = {}) { const n = points.length - 1; return this.blob(points.map(([x, y, z], i) => [x, y, z, mix(r0, r1, i / n)]), color, { w, soft: 4 }); },
});
const NORDIC = (i, j) => { const k = i % 8, d = Math.abs(j - 3); return k < 5 ? d + Math.abs(k - 2) === 2 : k === 6 && d % 2 === 0; }, HEARTS = (i, j) => { const k = i % 7, d = Math.abs(j - 3); return k === 1 ? d === 1 || d === 2 : k === 2 ? d < 3 : k === 3 ? d < 2 : k === 4 && d === 0; }, CROSS = (i, j) => { const k = i % 6, d = Math.abs(j - 3); return k < 5 && d === Math.abs(k - 2); }, DOTS = (i, j) => i % 3 === 1 && (j + (i % 6 === 1 ? 0 : 1)) % 2 === 1, WAVES = (i, j) => (i + Math.abs(j - 3)) % 5 === 0;

// ---- Januar: Kiefer und Kranich
const PINE = ["#5cb85a", "#7acb6c", "#459e50"], BARK = "#96654a";
const tufts = (b, list, flat = .7) => { for (const [x, y, z, R] of list) { b.group(wobble([x, y + R, 0], { much: .5 }), .05); b.pompom([x, y, z], R, PINE, { flat }); } return b; };
function* crane() { // sitzt wie ein Stofftier im Regal und lässt die Beine baumeln
  const b = new Basket(), WHITE = "#fbf6ec", BLACK = "#35313f"; ground(b, "#8fcfd0", "#fff4dc"); yield [];
  b.group(float([310, 420, 60], { much: .5 }), .02); b.skein([306, 400, 16], 236, "#e2403a", { flat: .5 }); b.cord([[150, 560, 40], [90, 700, 30], [170, 860, 26], [110, 1040, 26], [230, 1150, 26]], 9, "#e2403a"); yield [];
  tufts(b, [[120, 1400, 30, 170], [860, 1390, 30, 190], [470, 1500, 40, 190]]); yield [];
  const go = wobble([600, 1330, 60]), up = .08; b.group(go, up);
  for (const [x, w] of [[760, 24], [800, 6], [820, -14]]) b.blob([[x - 60, 1090, 60, 46], [x + 40, 1190 + w, 50, 34]], BLACK, { w: 34 });
  b.blob([[650, 1090, 110, 196], [590, 960, 130, 196], [540, 830, 130, 120]], WHITE, { flat: .75 }); yield [];
  b.blob([[520, 800, 160, 80], [576, 640, 170, 58], [590, 500, 170, 50], [540, 390, 172, 52]], ({ y, x }) => y < 690 && y > 420 && x < 588 - (y - 540) * .16 ? BLACK : WHITE, { w: 36 }); yield [];
  b.blob([[520, 360, 180, 100], [492, 366, 184, 92]], ({ y, x, z }) => y < 300 && x < 560 ? "#e2403a" : WHITE, { w: 36 });
  b.soft([[416, 384, 190, 36], [330, 402, 196, 22], [236, 420, 200, 6]], "#e6ae44"); b.one(BALL, "felt", [470, 356, 292], [36, 40, 12], "#fffdf6", { ry: -14 }).eye([465, 356, 304], 24);
  b.leaf([640, 900, 262], 62, 330, 1.35, WHITE, "#fffdf6", { mesh: OVAL }); b.leaf([700, 930, 250], 50, 330, 1.2, WHITE, "#fffdf6", { mesh: OVAL }); b.leaf([740, 980, 236], 42, 300, 1.0, BLACK, "#5a5468", { mesh: OVAL }); yield [];
  for (const [x, y, s] of [[560, 1240, 0], [690, 1250, 1]]) { b.group((v) => times(go(v), dangle([x, y, 250], { much: 1.2, phase: s * 2 })(v)), up); b.cord([[x, y - 60, 240], [x - 14, y + 30, 300], [x - 30, y + 210, 290]], 17, BLACK); b.soft([[x - 26, y + 214, 300, 34], [x - 84, y + 236, 330, 26]], "#ec9440"); }
  yield* b.items();
}
function* pineScarf() { const b = new Basket(); ground(b, "#8fcfd0", "#d5303c"); b.group(null); b.bough([[70, 700, 10], [150, 750, 30], [270, 700, 40], [330, 600, 40]], 34, 20, BARK); b.bough([[905, 1310, 10], [830, 1290, 30], [740, 1360, 40]], 32, 18, BARK); yield []; tufts(b, [[190, 480, 20, 150], [330, 760, 30, 120], [110, 960, 30, 140], [250, 1330, 30, 170], [850, 1150, 20, 130], [820, 1440, 40, 130]]); yield []; b.scarf({ poem: "akayoroshi", x: 620, y: 200 }); yield* b.items(); }
function* pineTree() { const b = new Basket(); ground(b, "#8fcfd0", "#fff4dc"); b.land(hill(1330, 20, 5), -5, "#f0d08a", "#fff6e0"); b.group(null); b.bough([[420, 1500, 20], [470, 1280, 40], [560, 1060, 50], [500, 820, 50], [470, 560, 40]], 76, 34, BARK, { w: 40 }); b.bough([[540, 1040, 50], [660, 940, 60], [760, 930, 50]], 34, 22, BARK); b.bough([[500, 1180, 40], [360, 1060, 50], [250, 1050, 40]], 34, 22, BARK); yield []; tufts(b, [[470, 400, 50, 200], [250, 640, 40, 160], [720, 660, 50, 170], [210, 990, 60, 160], [790, 900, 60, 170]]); yield* b.items(); }
function* pineBough() { const b = new Basket(); ground(b, "#f0b45e", "#2a7d4c"); b.group(float([700, 420, 0], { much: .3 }), .01); b.skein([700, 380, 10], 150, "#e2403a", { flat: .5 }); b.group(null); b.bough([[90, 1130, 20], [230, 1070, 40], [430, 1090, 60], [640, 960, 60], [820, 980, 40]], 58, 24, BARK, { w: 38 }); b.bough([[420, 1090, 60], [500, 1230, 60], [630, 1290, 40]], 30, 18, BARK); yield []; tufts(b, [[230, 870, 50, 190], [530, 800, 60, 170], [820, 880, 60, 180], [660, 1300, 60, 180], [270, 1340, 40, 160]]); yield* b.items(); }

// ---- Februar: Pflaume und Buschsänger
const PLUMWOOD = "#7c5548";
function* warbler() { // kugelrund auf seinem Ast, im Schnabel ein Ende rotes Garn
  const b = new Basket(); ground(b, "#f7dc88", "#dc3a42"); b.group(null); b.bough([[90, 1290, 20], [300, 1220, 50], [560, 1240, 60], [890, 1130, 30]], 52, 30, PLUMWOOD, { w: 38 }); b.bough([[760, 1180, 40], [820, 980, 40], [770, 820, 30]], 28, 16, PLUMWOOD); b.bough([[180, 1250, 40], [140, 1080, 40], [180, 940, 30]], 26, 16, PLUMWOOD); yield [];
  const G = "#94b83c", D = "#6d9330", C = "#f8efcf", go = wobble([470, 1210, 60]); b.grow(1.14, 480, 1230).group(go, .09);
  b.blob([[470, 1010, 120, 212], [450, 850, 140, 196], [430, 740, 150, 168]], ({ x, y, z }) => y > 830 + Math.abs(x - 400) * .35 && z > 150 && x < 610 ? C : G, { w: 40, flat: .85 }); yield [];
  for (const [w, l, d] of [[24, 320, 0], [36, 300, 8]]) b.leaf([610, 1030, 60 + d], w, l, 1.0, D, "#b4cf68", { mesh: OVAL });
  b.leaf([610, 860, 262], 72, 300, 1.25, D, "#b4cf68", { mesh: OVAL, ry: -6 }); b.leaf([262, 900, 210], 100, 220, 1.2, D, "#b4cf68", { mesh: OVAL });
  for (const [x, y, z, ry] of [[352, 742, 292, -24], [512, 736, 304, 14]]) b.one(BALL, "felt", [x, y, z], [42, 44, 12], C, { ry }).eye([x - 4, y, z + 16], 25);
  b.soft([[426, 800, 290, 44], [414, 816, 350, 32], [406, 826, 400, 8]], "#f5a93a"); for (const x of [410, 540]) for (const d of [-22, 0, 22]) b.soft([[x + d * .4, 1200, 236, 15], [x + d, 1242, 262, 15]], "#ec9440");
  b.cord([[404, 836, 386], [352, 900, 380], [322, 1010, 350], [372, 1090, 340], [330, 1190, 330], [250, 1330, 200], [330, 1440, 60], [470, 1420, 30]], 11, "#e2403a"); b.grow(1); yield [];
  for (const [x, y, z, R, t] of [[190, 880, 50, 120, 10], [780, 760, 50, 130, 30], [840, 1010, 60, 104, 0], [150, 1440, 30, 112, 50], [720, 1400, 60, 140, 20], [230, 330, 40, 130, 40], [520, 260, 40, 120, 0], [790, 340, 40, 126, 8]]) { b.group(float([x, y, z]), .04); b.plum([x, y, z], R, t, { lean: [6, -8] }); } b.group(null); b.bough([[90, 180, 20], [300, 230, 30], [560, 170, 30], [870, 250, 20]], 30, 16, PLUMWOOD); yield* b.items();
}
function plums(b, list) { for (const [x, y, z, R, t = 0] of list) { b.group(float([x, y, z], { much: .8 }), .03 + z * .0004); b.plum([x, y, z], R, t, { lean: [((x * 7) % 17) - 8, ((y * 5) % 19) - 9] }); } return b; }
function buds(b, list, c = "#dc3a42") { b.group(null); for (const [x, y, z, r] of list) b.heart([x, y, z], r, c); return b; }
function* plumScarf() { const b = new Basket(); ground(b, "#f7dc88", "#fff4dc"); b.group(null); b.bough([[80, 1420, 20], [200, 1200, 40], [170, 900, 50], [290, 640, 40], [240, 380, 30]], 48, 20, PLUMWOOD, { w: 36 }); b.bough([[180, 1010, 40], [300, 940, 50], [380, 960, 40]], 24, 16, PLUMWOOD); yield []; plums(b, [[240, 330, 50, 140, 10], [320, 640, 60, 122, 40], [130, 800, 60, 120, 0], [330, 990, 70, 126, 20], [210, 1270, 60, 146, 50], [860, 1370, 40, 128, 14]]); yield []; b.scarf({ poem: "akayoroshi", x: 640, y: 180 }); yield* b.items(); }
function* plumBranch() { const b = new Basket(); ground(b, "#f7dc88", "#7c5548"); b.group(null); b.bough([[180, 1470, 20], [300, 1240, 50], [520, 1040, 60], [560, 760, 50], [720, 520, 40], [740, 280, 20]], 62, 20, PLUMWOOD, { w: 40 }); b.bough([[400, 1140, 50], [260, 960, 50], [230, 700, 40], [300, 480, 30]], 34, 16, PLUMWOOD); b.bough([[550, 860, 50], [720, 900, 50], [840, 860, 30]], 28, 16, PLUMWOOD); yield []; plums(b, [[290, 430, 60, 156, 0], [700, 300, 50, 148, 20], [210, 780, 70, 146, 40], [570, 640, 80, 170, 10], [810, 760, 60, 136, 50], [380, 1100, 90, 160, 30], [720, 1130, 50, 150, 6]]); buds(b, [[440, 260, 20, 38], [820, 520, 20, 34], [130, 580, 20, 34], [560, 1290, 20, 38]]); yield* b.items(); }
function* plumHoop() { // im Stickrahmen
  const b = new Basket(), X = 488, Y = 840, R = 408; ground(b, "#efc456", "#dc3a42"); b.group(float([X, Y, 0], { much: .4 }), .03); b.felt(ring(X, Y, R - 10), 8, "#fbf3e0", { thick: 8 }); b.add(yarn([{ p: arc(41, 0, 9).map((w) => to([X + Math.cos(w * DEG) * R, Y + Math.sin(w * DEG) * R, 26])), r: 25 / W, n: 120, m: 12, full: true }]), "tin", place([0, 0, 0]), "#dba866", { gloss: 1 }); b.needle([X - 46, Y - R - 34, 30], [X + 46, Y - R - 34, 30], 15, { color: "#c9ccd4", knob: "#c9ccd4" }); b.one(BALL, "tin", [X, Y - R - 14, 34], [30, 40, 26], "#dba866", { gloss: 1 }); yield [];
  b.group(null, .03); b.bough([[240, 1100, 30], [400, 980, 40], [520, 820, 50], [700, 640, 40]], 30, 16, PLUMWOOD, { w: 30 }); b.bough([[430, 940, 40], [380, 780, 40], [400, 640, 30]], 22, 14, PLUMWOOD, { w: 30 }); plums(b, [[360, 620, 70, 142, 12], [650, 580, 70, 138, 40], [520, 850, 90, 172, 0], [230, 860, 70, 122, 30], [330, 1100, 70, 136, 8], [740, 850, 60, 126, 20], [610, 1110, 60, 126, 50]]); buds(b, [[480, 1190, 30, 32], [500, 470, 30, 30], [800, 690, 30, 30], [180, 700, 30, 30]]); plums(b, [[120, 160, 20, 84, 0], [856, 160, 20, 84, 20], [120, 1440, 20, 84, 40], [856, 1440, 20, 84, 10]]); yield* b.items();
}
const ring = (x, y, R, n = 48, ry = R) => arc(n, 0, 360 / n).map((w) => [x + Math.cos(w * DEG) * R, y + Math.sin(w * DEG) * ry]);

// ---- März: Kirsche und Vorhang
function cherries(b, list) { for (const [x, y, z, R, t = 0, white] of list) { b.group(float([x, y, z], { much: .8 }), .03 + z * .0004); b.cherry([x, y, z], R, t, { lean: [((x * 7) % 17) - 8, ((y * 5) % 19) - 9], ...white && { color: "#fff0f2", two: "#f7a9c0" } }); } return b; }
function greens(b, list, color = "#79b84e", mesh = OVAL) { b.group(null, .02); for (const [x, y, w, l, z = 14] of list) b.leaf([x, y, z], w, l, 1, color, null, { mesh, ry: 6 }); return b; }
function* curtain() { // hängt noch an der Stricknadel
  const b = new Basket(), Y = 730, cols = 21; ground(b, "#74b7e6", "#fff4dc"); yield [];
  const at = (u, v) => [88 + v * 800, Y + u * (600 + 26 * Math.sin(v * 9)), 40 + 34 * Math.sin(v * 21) * (.35 + .65 * u) + u * 20]; b.group(flow({ much: .7, out: .10 }), .04);
  b.knit(at, ({ i, j, u, v, n }) => n < cols ? u < .15 ? "#5b3f9c" : Math.floor(v * 7) % 2 ? "#fdf4e2" : "#dc3640" : i < 5 ? i === 2 ? j % 4 === 1 ? "#f7c843" : "#5b3f9c" : i % 4 === 0 ? "#f7c843" : "#5b3f9c" : Math.floor(j / 3) % 2 ? "#fdf4e2" : "#dc3640", { w: 38, high: .86, cols, flat: true, closed: false, cull: -1, soft: 3 }); yield [];
  for (let j = 0; j < cols; j++) { const p = at(1, (j + .5) / cols); b.add(TUFT, "wool", place(to([p[0], p[1] - 6, p[2] + 4]), [92 / W, 120 / W, 120 / W], (-90 + (b.rand() - .5) * 14) * DEG), b.tint(Math.floor(j / 3) % 2 ? "#fdf4e2" : "#dc3640", .05), { t: 1 }); }
  b.group(null, .04); b.needle([48, Y - 14, 62], [940, Y - 2, 62], 17); for (let j = 0; j < cols; j++) { const p = at(0, (j + .5) / cols); b.add(DASH, "wool", place(to([p[0], Y - 6, 80]), [64 / W, 96 / W, 90 / W], 80 * DEG), "#5b3f9c"); } yield [];
  greens(b, [[120, 560, 160, 130], [860, 600, 20, 130], [500, 610, 80, 120], [300, 160, -120, 120], [700, 150, -60, 120]]); cherries(b, [[150, 210, 30, 150, 0], [480, 170, 40, 158, 30, 1], [810, 220, 30, 152, 10], [310, 400, 60, 164, 50], [650, 410, 70, 170, 20], [110, 540, 50, 122, 12, 1], [870, 530, 50, 132, 44, 1], [480, 590, 90, 138, 8]]); yield* b.items();
}
function* cherryScarf() { const b = new Basket(); ground(b, "#74b7e6", "#d5303c"); b.group(null); b.bough([[900, 1420, 20], [800, 1180, 40], [830, 880, 50], [730, 600, 40], [780, 340, 30]], 48, 20, BARK, { w: 36 }); b.bough([[90, 1390, 20], [200, 1330, 30], [330, 1390, 30]], 30, 16, BARK); yield []; greens(b, [[700, 460, -150, 120], [900, 760, 20, 110], [690, 1040, 170, 120], [230, 1250, -70, 110]]); cherries(b, [[780, 290, 50, 146, 10], [700, 620, 60, 128, 40, 1], [850, 850, 60, 136, 0], [740, 1140, 70, 150, 20], [860, 1390, 60, 130, 50, 1], [170, 1360, 50, 132, 14]]); yield []; b.scarf({ poem: "miyoshino", x: 330, y: 170, how: "curve" }); yield* b.items(); }
function* cherryTree() { const b = new Basket(); ground(b, "#74b7e6", "#f58fb0"); b.land(hill(1310, 20, 2), -5, "#8fca6a", "#fff6e0"); b.group(null); b.bough([[520, 1490, 20], [480, 1280, 40], [500, 1060, 50], [440, 820, 50]], 84, 44, BARK, { w: 42 }); b.bough([[490, 1080, 50], [660, 920, 50], [740, 780, 40]], 44, 24, BARK); b.bough([[470, 960, 50], [310, 860, 50], [220, 760, 40]], 38, 22, BARK); yield [];
  cherries(b, [[190, 620, 40, 150, 0], [460, 250, 40, 160, 30, 1], [720, 330, 40, 150, 12], [260, 370, 50, 156, 44], [800, 610, 50, 156, 20, 1], [480, 500, 80, 180, 6], [670, 790, 80, 158, 36], [330, 780, 80, 156, 50, 1], [170, 890, 60, 116, 10], [860, 880, 50, 108, 30]]); b.group(null); cherries(b, [[180, 1420, 14, 72, 10, 1], [760, 1400, 14, 80, 40]]); yield* b.items(); }
function* cherryShower() { const b = new Basket(); ground(b, "#f49ab4", "#fff4dc"); b.group(null); b.bough([[90, 240, 20], [300, 330, 50], [560, 300, 50], [860, 420, 30]], 50, 22, BARK, { w: 38 }); b.bough([[420, 320, 50], [500, 480, 50], [470, 640, 40]], 26, 16, BARK); yield []; greens(b, [[640, 190, -70, 120], [180, 380, 110, 120], [880, 560, 60, 110]], "#8cc65a"); cherries(b, [[210, 250, 60, 160, 0, 1], [480, 330, 80, 176, 30], [780, 370, 70, 166, 12, 1], [470, 700, 80, 168, 44, 1], [180, 560, 40, 118, 20], [760, 690, 40, 116, 50]]);
  for (const [x, y, w, s] of [[230, 940, 20, 100], [620, 980, 130, 108], [820, 1120, 70, 92], [380, 1180, 200, 104], [160, 1310, 300, 92], [600, 1360, 10, 110], [840, 1420, 160, 90], [340, 1470, 80, 86]]) { b.group(float([x, y, 30], { much: 1.4 }), .04); b.add(CHERRY, "wool", times(place(to([x, y, 24]), 1, w * DEG, .3, -.2), place([-.5 * s / W, 0, 0], s / W)), "#fff0f2", { two: "#f7a9c0" }); } yield* b.items(); }

// ---- April: Glyzinie und Kuckuck
const FUJILEAF = "#6fae48";
function fuji(b, list) { for (const [x, y, l, w, z = 26] of list) { b.raceme([x, y, z], l, w); b.group(null, .02); for (const [d, k] of [[-160, 1], [-20, 1], [-125, .8], [-55, .8], [200, .7], [-10 - 10, .6]]) b.leaf([x, y - 4, z + 24], d, w * .62 * k, .95, FUJILEAF, null, { mesh: OVAL, ry: 10 }); } return b; }
function* cuckoo() { // fliegt als Mobile am Mond vorbei
  const b = new Basket(); ground(b, "#cbe08f", "#6847c4"); yield []; fuji(b, [[130, 110, 470, 170], [330, 90, 270, 140, 16], [860, 110, 560, 176], [690, 90, 260, 130, 16]]); yield [];
  const moon = dangle([560, 60, 40], { much: .6 }); b.group(moon, .02); b.cord([[560, 60, 24], [570, 190, 24], [560, 330, 36]], 7, "#fff4dc"); b.blob(arc(9, 20, 28).map((w, i) => [600 + Math.cos(w * DEG) * 176, 500 + Math.sin(w * DEG) * 176, 40, 14 + 66 * Math.sin(i / 8 * Math.PI)]), "#f8cc4a", { w: 38, flat: .7 }); yield [];
  const G = "#6f86b0", D = "#4f6592", go = dangle([470, 500, 120], { much: .8, phase: 2 }); b.group(go, .11); const y0 = 1130;
  b.blob([[700, y0 + 80, 120, 74], [560, y0 + 40, 140, 128], [420, y0 - 20, 150, 132], [320, y0 - 90, 160, 104]], ({ x, y, i }) => y > y0 + 10 + (x - 420) * .42 ? i % 3 === 1 ? "#5a6a8c" : "#fbf4e4" : G, { w: 38, flat: .85 }); yield [];
  b.blob([[290, y0 - 150, 190, 104], [262, y0 - 158, 194, 98]], G, { w: 36 }); b.soft([[180, y0 - 150, 200, 34], [110, y0 - 134, 206, 18], [70, y0 - 122, 208, 6]], "#f0b53e"); b.soft([[186, y0 - 112, 196, 24], [124, y0 - 84, 200, 7]], "#d8902e"); b.one(BALL, "felt", [248, y0 - 182, 306], [38, 40, 12], "#f8cc4a", { ry: -8 }).eye([244, y0 - 182, 318], 23);
  for (const [w, l, d] of [[12, 280, 0], [26, 300, 10], [40, 270, 20]]) b.leaf([690, y0 + 80, 100 + d], w, l, 1.1, d === 10 ? G : D, "#b9c6de", { mesh: LANCE });
  for (const [x, y, z, far] of [[470, y0 - 80, 60, 1], [500, y0 - 40, 270, 0]]) { b.group((v) => times(go(v), about([x, y, z], { rx: -.25 + Math.sin(v.time * 2 + far) * .10 + v.swing[1] * .8, rz: v.swing[0] * .2 })), .11); for (let i = 0; i < 5; i++) b.leaf([x + i * 26, y + i * 8, z + (4 - i) * 7], (far ? -118 : -96) + i * 17, 400 - i * 34, 1.05, i % 2 ? G : D, shade(i % 2 ? G : D, .16), { mesh: LANCE }); }
  yield* b.items();
}
function* fujiScarf() { const b = new Basket(); ground(b, "#cbe08f", "#d5303c"); yield []; fuji(b, [[170, 130, 800, 220], [360, 110, 430, 160, 14], [860, 130, 640, 190]]); yield []; b.scarf({ x: 590, y: 270, l: 1000, motif: NORDIC }); fuji(b, [[600, 100, 240, 150, 60]]); yield* b.items(); }
function* fujiNeedle() { // wie frisch von der Nadel gestrickt
  const b = new Basket(); ground(b, "#cbe08f", "#fff4dc"); b.group(null, .02); b.needle([60, 190, 40], [930, 170, 40], 18, { color: "#d9a566", knob: "#6847c4" }); yield []; fuji(b, [[170, 210, 900, 214], [380, 205, 620, 180, 34], [600, 200, 1060, 226, 30], [820, 195, 740, 200]]); yield* b.items(); }
function* fujiGrand() { const b = new Basket(); ground(b, "#6f4bb8", "#cbe08f"); b.group(null); b.bough([[90, 330, 20], [280, 230, 50], [520, 260, 60], [880, 170, 30]], 48, 26, BARK, { w: 38 }); yield []; const light = { colors: ["#fffaff", "#eee2ff", "#cdb4f6", "#a884ea"] }; b.raceme([500, 360, 60], 1010, 480, { ...light, lift: .05, size: 46 }); yield []; b.group(null, .05); for (const [w, l, z] of [[-172, 330, 230], [-8, 330, 230], [-208, 270, 220], [28, 270, 220], [-140, 270, 210], [-40, 270, 210]]) b.leaf([500, 330, z], w, l, 1, "#8cc65a", null, { mesh: OVAL, ry: 8 }); b.raceme([170, 380, 20], 440, 150, light); b.raceme([850, 300, 20], 520, 160, light); yield* b.items(); }

// ---- Mai: Schwertlilie und Brücke
const BLADE = ["#5fae5a", "#4a9450"];
const IRIS = [{}, { color: "#4a62cc", light: "#7690ea" }, { color: "#f6effc", light: "#cfc0f2" }];
function irises(b, list) { for (const [x, y, z, S, stem, kind = 0, bend = 0] of list) { b.group(wobble([x + bend, y + (stem || S), 0], { much: .7, phase: x * .02 }), .04); b.iris([x, y, z], S, { ...IRIS[kind], stem, bend }); } return b; }
function blades(b, list) { for (const [x, y, dx, l, w = 78, z = 14] of list) { b.group(wobble([x, y, 0], { much: .6, phase: x * .03 }), .03); b.blade([[x, y, z], [x + dx * .25, y - l * .5, z + 16], [x + dx, y - l, z + 10]], w, BLADE[(x + y) % 2]); } return b; }
const pond = (b, y, seed, c = "#5a9bd6") => { b.group(null); b.land(hill(y, 16, seed), -5, c, "#dff1fb"); for (const [d, k] of [[90, 1], [170, 2]]) if (y + d < 1520) b.seam(Array.from({ length: 13 }, (_, i) => [80 + i * 68, y + d + Math.sin(i * 1.1 + k * 2) * 14]), 6, "#dff1fb", { long: 40, gap: 34 }); return b; };
function* bridge() { // acht Bretter, gestrickt, über dem Teich
  const b = new Basket(); ground(b, "#f7b27e", "#4a62cc"); pond(b, 640, 4); yield []; blades(b, [[120, 780, -30, 520], [200, 800, 40, 440], [850, 720, 30, 460], [770, 700, -40, 360]]); irises(b, [[170, 300, 40, 150, 400, 0], [810, 330, 40, 146, 360, 1]]); yield [];
  const W1 = "#c98f5a", W2 = "#b57a48"; for (const [i, [x0, y0, x1, y1]] of [[200, 800, 620, 700], [360, 1010, 800, 900], [170, 1220, 610, 1110], [340, 1440, 800, 1320]].entries()) { b.group(null, .03 + i * .012); const w = Math.atan2(y1 - y0, x1 - x0), nx = -Math.sin(w), ny = Math.cos(w); for (const e of [.16, .84]) { const X = mix(x0, x1, e), Y = mix(y0, y1, e); b.blob([[X, Y + 10, 8, 26], [X, Y + 130, 4, 24]], "#8a5a38", { w: 30 }); } for (const k of [-1, 0, 1]) b.knit((u, v) => { const a = (v - .5) * 2, q = k * 62 + a * 30, X = mix(x0, x1, u), Y = mix(y0, y1, u); return [X + nx * q, Y + ny * q, 52 + i * 8 + 22 * Math.sqrt(1 - a * a * .96)]; }, k ? W1 : W2, { w: 31, high: 1, cols: 2, flat: true, closed: false, soft: 1, cull: -1 }); yield []; }
  blades(b, [[870, 1500, 20, 420], [800, 1510, -40, 330], [110, 1510, -20, 360]]); irises(b, [[850, 1130, 60, 150, 330, 0], [140, 1050, 50, 118, 400, 1]]); yield* b.items();
}
function* irisScarf() { const b = new Basket(); ground(b, "#f7b27e", "#d5303c"); pond(b, 1330, 6); yield []; blades(b, [[640, 1500, -50, 800], [760, 1500, 30, 900]]); yield []; blades(b, [[880, 1500, 40, 760], [560, 1510, -60, 420]]); yield []; irises(b, [[740, 420, 50, 190, 820, 0], [850, 860, 70, 164, 500, 1], [610, 960, 60, 150, 460, 2]]); yield []; b.scarf({ x: 290, y: 180, l: 1040, how: "zig", motif: CROSS }); yield* b.items(); }
function* irisTrio() { const b = new Basket(); ground(b, "#f7b27e", "#fff4dc"); pond(b, 1300, 3); yield []; blades(b, [[200, 1500, -80, 820], [330, 1510, -30, 900]]); yield []; blades(b, [[480, 1510, 50, 700], [640, 1510, 10, 960], [790, 1500, 80, 760]]); yield []; irises(b, [[490, 380, 50, 210, 1000, 0], [230, 760, 70, 184, 640, 1], [740, 800, 80, 190, 600, 2]]); yield* b.items(); }
function* irisGrand() { const b = new Basket(); ground(b, "#55b0a6", "#f7cd48"); yield []; blades(b, [[190, 1520, -60, 860, 104], [340, 1530, 30, 720, 104]]); yield []; blades(b, [[640, 1530, -30, 760, 104], [800, 1520, 60, 900, 104]]); yield []; irises(b, [[488, 640, 70, 380, 800, 0]]); yield* b.items(); }

// Blumentopf mit Rand, y: Oberkante
function pot(b, x, y, [c, c2], S = 1) { b.group(wobble([x, y + 300 * S, 60], { much: .4 }), .06); b.felt(ring(x, y, 206 * S, 40, 40 * S), 86, "#6b4636", { thick: 6 }); b.vessel([x, y + 40 * S, 90], (u) => [mix(196, 142, u) * S, u * 270 * S], ({ i }) => i % 5 === 3 ? c2 : c, { w: 42 }); b.vessel([x, y, 90], (u) => [222 * S, u * 84 * S], shade2(c), { w: 42 }); return b; }
const shade2 = (c) => "#" + shade(c, .16).map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("");

// ---- Juni: Päonie und Schmetterlinge
const PINK = {}, RED = { colors: ["#c92f4e", "#dc4a62", "#ea6a7c", "#f492a0"], two: "#8c1c3c" }, WHITEP = { colors: ["#fbe9e4", "#fff4ee", "#fffaf4", "#fffdf8"], two: "#f3a9b8" };
function peonies(b, list) { for (const [x, y, z, R, t = 0, how = PINK] of list) { b.group(float([x, y, z], { much: .8 }), .04 + z * .0003); b.peony([x, y, z], R, t, how); } return b; }
const foliage = (b, list, color = "#4f9e58", two = "#93cf7a") => { for (const [x, y, w, l, z = 14, k = 1.1] of list) { b.group(float([x, y, z], { much: .5 }), .02); b.leaf([x, y, z], w, l, k, color, two, { mesh: OVAL, ry: 6 }); } return b; };
function butterfly(b, [x, y, z], S, w, [c1, t1, c2, t2]) { // von schräg oben, die Flügel klappen
  const go = float([x, y, z], { much: 1.8, phase: x }), a = (w - 90) * DEG, p = (u, v, h = 0) => [x + (Math.cos(a) * v - Math.sin(a) * -u) * S, y + (Math.sin(a) * v - Math.cos(a) * u) * S, z + h]; const ax = [Math.cos(a), Math.sin(a)];
  for (const m of [-1, 1]) { const open = (v) => { const f = .30 + Math.sin(v.time * 2.6 + x) * .22 + (v.pop - .3) * .5 + v.swing[0] * m * .8; return times(go(v), times(place(to([x, y, z]), 1, -a), times(place([0, 0, 0], 1, 0, 0, -m * f), times(place([0, 0, 0], 1, a), place(to([x, y, z]).map((q) => -q)))))); }; b.group(open, .12);
    const wing = (deg, l, bw, c, t, off) => b.add(WING, "wool", times(place(to([x + (ax[0] * m * 14 + -ax[1] * -off) * 1, y + (ax[1] * m * 14 + ax[0] * -off) * 1, z + (off > 0 ? 10 : 0)]), 1, -(w - 90 + (m > 0 ? deg : 180 - deg)) * DEG), place([0, 0, 0], [l * S / W, bw * S / W, S * .7 / W])), c, { two: t });
    wing(-38, 250, 270, c1, t1, 34); wing(34, 180, 210, c2, t2, -30); const q = [x + ax[0] * m * 150 * S + ax[1] * 90 * S, y + ax[1] * m * 150 * S - ax[0] * 90 * S, z + 34]; b.heart(q, 28 * S, "#fff4dc", { h: .5 }); }
  b.group(go, .12); const L = (u) => [x + ax[1] * u * S, y - ax[0] * u * S]; b.blob([[...L(-120), z + 20, 16 * S], [...L(-30), z + 26, 30 * S], [...L(70), z + 30, 32 * S]], "#4a3a44", { w: 26 }); for (const m of [-1, 1]) { const [hx, hy] = L(96), [ex, ey] = L(210); b.cord([[hx, hy, z + 40], [(hx + ex) / 2 + ax[0] * m * 26 * S, (hy + ey) / 2 + ax[1] * m * 26 * S, z + 60], [ex + ax[0] * m * 74 * S, ey + ax[1] * m * 74 * S, z + 66]], 7, "#4a3a44"); b.heart([ex + ax[0] * m * 74 * S, ey + ax[1] * m * 74 * S, z + 58], 17 * S, "#f8cf55"); } return b;
}
function* butterflies() { const b = new Basket(); ground(b, "#cdbdee", "#4f9e58"); foliage(b, [[360, 1180, 200, 340], [640, 1170, -20, 330], [380, 1340, 150, 360], [620, 1350, 40, 350], [490, 1000, -90, 300]]); yield []; peonies(b, [[490, 1210, 50, 330, 10]]); yield []; butterfly(b, [350, 440, 90], 1.15, -28, ["#f08a2c", "#f8cc4a", "#f4a83c", "#e2553a"]); yield []; butterfly(b, [740, 720, 110], .82, 24, ["#3f86d6", "#a8dcf4", "#5fa4e6", "#2f5cb4"]); yield* b.items(); }
function* peonyScarf() { const b = new Basket(); ground(b, "#cdbdee", "#2f56b4"); foliage(b, [[250, 560, 190, 240], [330, 640, 60, 220], [240, 980, 170, 240], [380, 1020, 20, 200], [250, 1390, 200, 220], [400, 1380, 30, 220]]); yield []; peonies(b, [[250, 440, 50, 200, 0], [270, 860, 70, 214, 30, RED], [260, 1270, 60, 204, 14, WHITEP]]); yield []; b.scarf({ blue: true, x: 690, y: 190, l: 1060, how: "wave", motif: HEARTS }); yield* b.items(); }
function* peonyGrand() { const b = new Basket(); ground(b, "#cdbdee", "#fff4dc"); foliage(b, [[300, 480, 215, 330], [680, 470, -35, 330], [220, 900, 180, 260], [760, 900, 0, 260], [300, 1240, 140, 360], [680, 1240, 42, 360], [488, 1300, 90, 300], [488, 420, -90, 270]]); yield []; peonies(b, [[488, 830, 50, 440, 0, RED]]); yield* b.items(); }
function* peonyBasket() { // im gehäkelten Körbchen
  const b = new Basket(); ground(b, "#8fc9a0", "#ee7c9c"); foliage(b, [[180, 760, 200, 220], [800, 760, -20, 220], [360, 480, -125, 230], [620, 480, -55, 230]]); yield []; b.group(wobble([488, 1480, 60], { much: .5 }), .04); b.vessel([488, 1080, 80], (u) => [mix(312, 236, u * u), u * 380], ({ i }) => i % 5 === 1 ? "#fbf0d6" : i % 5 === 2 ? "#e6a94c" : "#c98f5a", { w: 44, deep: .5, tilt: .14 }); yield [];
  foliage(b, [[230, 1010, 150, 210, 100], [750, 1010, 30, 210, 100]]); peonies(b, [[488, 625, 70, 214, 40], [272, 850, 140, 206, 0, WHITEP], [704, 850, 140, 206, 20, RED], [488, 985, 220, 206, 10]]); yield* b.items();
}

// ---- Juli: Buschklee und Wildschwein
const spray = (b, list) => { for (const [p, n, o] of list) b.clover(p, n, o); return b; };
function* boar() { // sitzt da wie ein Teddy
  const b = new Basket(), B = "#8f6242", D = "#6c4630", C = "#f0dcb4", up = .10; ground(b, "#f4e8cf", "#d84e88"); yield []; spray(b, [[[[70, 330, 20], [260, 210, 40], [520, 170, 40], [820, 260, 30]], 7], [[[900, 260, 20], [840, 480, 30], [880, 760, 30]], 5, { size: 60 }], [[[80, 420, 20], [130, 640, 30], [90, 860, 30]], 4, { size: 58 }]]); yield [];
  const go = wobble([488, 1450, 60]); b.grow(1.14, 488, 1480).group(go, up); b.blob([[488, 1290, 110, 222], [488, 1130, 120, 214], [488, 980, 120, 150]], ({ x, y, z }) => z > 190 && Math.hypot((x - 488) / 132, (y - 1220) / 170) < 1 ? C : B, { w: 42, flat: .85 }); yield [];
  for (const m of [-1, 1]) { b.blob([[488 + m * 190, 1360, 150, 74], [488 + m * 214, 1380, 280, 66]], B, { w: 38 }); b.blob([[488 + m * 216, 1382, 318, 60], [488 + m * 217, 1384, 346, 48]], "#4a3a3c", { w: 34 }); b.blob([[488 + m * 170, 1010, 190, 60], [488 + m * 206, 1110, 270, 52], [488 + m * 150, 1180, 330, 46]], B, { w: 36 }); b.one(BALL, "wool", [488 + m * 146, 1190, 350], [1, 1, 1], B); } yield [];
  const head = (v) => times(go(v), about([488, 980, 200], { rz: v.swing[0] * .35 + Math.sin(v.time * .9) * .02, rx: v.swing[1] * .4 })); b.group(head, up + .03);
  b.blob([[488, 860, 170, 214], [488, 740, 170, 196]], ({ x, y, i }) => { const d = Math.abs(x - 488); return y < 800 && (Math.abs(d - 84) < 20) ? C : B; }, { w: 40, flat: .85 }); yield [];
  for (const m of [-1, 1]) { b.leaf([488 + m * 120, 640, 200], -90 + m * 38, 210, 1.7, D, "#d88f7c", { mesh: OVAL, ry: 10 }); b.one(BALL, "felt", [488 + m * 94, 792, 338], [40, 44, 14], "#fff8ea", { ry: m * 18 }).eye([488 + m * 90, 792, 352], 25); b.soft([[488 + m * 100, 940, 370, 22], [488 + m * 132, 908, 396, 17], [488 + m * 142, 856, 404, 5]], "#fffdf4"); b.heart([488 + m * 152, 880, 316], 34, "#f0a08c", { h: .4 }); }
  b.blob([[488, 890, 300, 112], [488, 896, 400, 92]], ({ v, u }) => u > .72 ? "#eba48e" : B, { w: 36 }); for (const m of [-1, 1]) b.one(BEAD, "tin", [488 + m * 34, 892, 490], [17, 24, 10], "#4a2e2c", { gloss: 1 }); yield [];
  for (let i = 0; i < 26; i++) { const a = (-90 + (i % 13 - 6) * 5.6) * DEG, k = i < 13 ? 206 : 176; b.add(TUFT, "wool", times(place(to([488 + Math.cos(a) * k * .98, 762 + Math.sin(a) * k, 150 + (i < 13 ? 0 : 70)]), 1, -a), place([0, 0, 0], [(130 - Math.abs(i % 13 - 6) * 7) / W, 150 / W, 150 / W])), b.tint(D, .12)); } yield [];
  spray(b, [[[[110, 1500, 20], [160, 1330, 30], [120, 1160, 30]], 4, { size: 62, move: wobble([110, 1500, 0], { much: .5 }) }], [[[870, 1500, 20], [830, 1360, 30], [870, 1210, 30]], 4, { size: 62, move: wobble([870, 1500, 0], { much: .5 }) }]]); yield* b.items();
}
function* cloverScarf() { const b = new Basket(); ground(b, "#f4e8cf", "#d5303c"); yield []; spray(b, [[[[900, 170, 20], [700, 330, 40], [600, 620, 50], [640, 900, 50]], 9, { size: 78 }], [[[900, 560, 20], [820, 800, 40], [840, 1080, 50], [760, 1330, 40]], 8, { size: 78 }], [[[560, 1500, 20], [620, 1340, 40], [560, 1180, 40]], 4, { size: 70 }]]); yield []; b.scarf({ x: 300, y: 190, l: 1060, how: "curve", motif: DOTS }); yield* b.items(); }
function* cloverFall() { const b = new Basket(); ground(b, "#79a7dc", "#fff4dc"); b.land(hill(1380, 18, 8), -5, "#8fca6a", "#fff6e0"); yield []; spray(b, [[[[150, 1480, 20], [180, 1040, 50], [330, 620, 60], [170, 330, 40]], 12, { size: 86, move: wobble([150, 1480, 0], { much: .6 }) }], [[[430, 1490, 20], [470, 1060, 60], [640, 640, 70], [540, 260, 50]], 12, { size: 90, move: wobble([430, 1490, 0], { much: .6 }) }], [[[760, 1480, 20], [780, 1130, 50], [880, 800, 50], [800, 460, 40]], 10, { size: 84, move: wobble([760, 1480, 0], { much: .6 }) }]]); yield* b.items(); }
function* cloverPot() { // im gehäkelten Topf
  const b = new Basket(); ground(b, "#f4e8cf", "#4f9446"); b.land(hill(1330, 6, 3), -5, "#e8b06a", "#fff6e0"); yield []; const bend = (p) => ({ move: wobble(p[0], { much: .7, phase: p[2][0] * .01 }), lift: .06, size: 82 });
  for (const p of [[[430, 1100, 60], [330, 800, 80], [150, 640, 60], [90, 780, 50]], [[460, 1090, 70], [400, 660, 100], [240, 370, 80], [130, 400, 60]], [[500, 1090, 80], [510, 620, 120], [500, 240, 90]], [[530, 1090, 70], [600, 660, 100], [760, 390, 80], [860, 440, 60]], [[560, 1100, 60], [660, 800, 80], [830, 660, 60], [900, 800, 50]]]) spray(b, [[p, 9, bend(p)]]); yield [];
  pot(b, 488, 1140, ["#d9694a", "#fbf0d6"]); yield* b.items();
}

// ---- August: Mond, Susuki, Wildgänse
const plumes = (b, list) => { for (const [p, L, o] of list) b.susuki(p, L, o); return b; };
function* moon() { // ein Knäuel als Mond
  const b = new Basket(); ground(b, "#33417e", "#f0dfb6"); b.group(float([500, 560, 40], { much: .4 }), .03); b.skein([500, 560, 20], 340, "#ffe9ae", { flat: .4, w: .085, seed: 11, glow: .34 }); yield []; for (const [x, y, r] of [[120, 160, 24], [860, 150, 28], [830, 960, 20], [110, 900, 22]]) b.group(null).heart([x, y, 4], r, "#f8dd8a"); b.land(hill(1130, 40, 9), -4, "#263060", "#8fa0dc"); b.land(hill(1300, 26, 4), 2, "#1d2650", "#8fa0dc"); yield [];
  b.group(null, .03); b.cord([[770, 760, 30], [850, 900, 30], [770, 1040, 30], [860, 1160, 30], [780, 1260, 34]], 10, "#fbefc8"); plumes(b, [[[[180, 1500, 20], [200, 1240, 40], [150, 1010, 50]], 330, { side: -1 }], [[[360, 1510, 30], [340, 1300, 50], [360, 1120, 60]], 300, { side: 1 }], [[[640, 1510, 30], [660, 1290, 50], [620, 1070, 60]], 320, { side: -1 }], [[[830, 1500, 20], [820, 1320, 40], [840, 1150, 50]], 300, { side: 1 }]]); yield* b.items();
}
function goose(b, [x, y, z], S, w, phase) { const go = float([x, y, z], { much: 1.3, phase }), a = -w * DEG, base = place(to([x, y, z]), 1, a), lay = (v) => times(go(v), base), G = "#a58a74", D = "#6e5a52", C = "#f6ead2", p = (u, v, h = 0) => [W / 2 + u * S, H / 2 + v * S, h * S], up = .06 + z * .0004; // fliegt nach rechts, in eigenen Maßen um die Mitte
  b.group(lay, up); b.blob([[...p(-170, -6, 10), 36 * S], [...p(-70, 14, 20), 92 * S], [...p(60, 10, 26), 100 * S], [...p(130, -14, 34), 62 * S]], ({ y: q }) => q > H / 2 + 34 * S ? C : G, { w: 34, flat: .85 }); b.blob([[...p(130, -20, 40), 48 * S], [...p(230, -70, 50), 36 * S], [...p(300, -96, 54), 40 * S]], G, { w: 30 }); b.blob([[...p(322, -104, 58), 56 * S], [...p(346, -102, 60), 50 * S]], G, { w: 30 }); b.soft([[...p(396, -98, 64), 28 * S], [...p(466, -86, 66), 9 * S]], "#f5a03a"); b.eye(p(352, -118, 116), 15 * S + 3); for (const [d, l] of [[-14, 170], [0, 190], [14, 170]]) b.leaf(p(-170, 0, 20 + d), 180 + d, l * S, 1.3, D, shade(D, .2), { mesh: OVAL });
  for (const [far, dz] of [[1, -10], [0, 100]]) { b.group((v) => times(lay(v), about(p(20, -30, dz), { rx: (far ? 1 : -1) * (.12 + Math.sin(v.time * 2.2 + phase) * .16 + v.swing[1] * .8) })), up); for (let i = 0; i < 5; i++) b.leaf(p(96 - i * 34, -36, dz + (4 - i) * 6), (far ? -62 : -96) - i * 12, (far ? 320 : 360) * S * (1 - i * .08), 1.2, i % 2 ? G : D, shade(i % 2 ? G : D, .2), { mesh: LANCE }); } return b; }
function* geese() { const b = new Basket(); ground(b, "#ef9a62", "#6e4a78"); b.group(float([700, 330, 20], { much: .4 }), .02); b.skein([700, 330, 20], 170, "#ffe9ae", { flat: .5, seed: 5, glow: .32 }); b.group(null); b.land(hill(1330, 34, 7), -5, "#7a4f86", "#f0c6d8"); yield []; goose(b, [330, 420, 40], .74, -14, 0); yield []; goose(b, [630, 760, 80], .82, -10, 2); yield []; goose(b, [350, 1080, 130], .98, -16, 4); yield []; plumes(b, [[[[800, 1510, 20], [790, 1400, 30], [810, 1290, 40]], 240, { side: 1 }], [[[640, 1510, 20], [650, 1430, 30], [630, 1350, 40]], 200, { side: -1 }]]); yield* b.items(); }
function* susukiNight() { const b = new Basket(); ground(b, "#33417e", "#f8dd8a"); b.land(hill(1360, 26, 5), -5, "#1f2958", "#8fa0dc"); b.group(null); for (const [x, y, r] of [[150, 200, 26], [330, 130, 18], [560, 220, 24], [820, 160, 28], [880, 420, 18], [110, 520, 18], [430, 380, 16]]) b.heart([x, y, 4], r, "#f8dd8a"); yield []; plumes(b, [[[[200, 1500, 20], [250, 1000, 50], [190, 660, 60]], 390, { side: 1 }], [[[380, 1510, 30], [400, 1080, 60], [420, 820, 80]], 400, { side: 1 }], [[[560, 1510, 30], [600, 960, 60], [540, 560, 70]], 440, { side: 1 }], [[[760, 1500, 20], [740, 1140, 50], [780, 860, 60]], 390, { side: 1 }], [[[660, 1510, 40], [640, 1300, 80], [590, 1130, 90]], 340, { side: -1 }]]); yield* b.items(); }
function* susukiVase() { // im gehäkelten Krug, wie zum Mondfest
  const b = new Basket(); ground(b, "#5d5aa8", "#f0dfb6"); b.land(hill(1310, 4, 3), -5, "#d58a56", "#fff6e0"); yield []; plumes(b, [[[[440, 1060, 60], [360, 760, 80], [270, 520, 80]], 410, { side: -1, lift: .06 }], [[[480, 1060, 70], [470, 700, 100], [500, 400, 90]], 420, { side: 1, lift: .06 }], [[[530, 1060, 60], [620, 800, 80], [680, 620, 80]], 430, { side: 1, lift: .06 }], [[[460, 1060, 80], [380, 940, 110], [300, 850, 110]], 330, { side: -1, lift: .07 }]]); yield []; b.group(wobble([488, 1470, 60], { much: .4 }), .06); b.blob([[488, 1340, 80, 190], [488, 1220, 90, 180], [488, 1110, 90, 96], [488, 1060, 90, 104]], ({ i }) => i > 7 && i < 11 ? i === 9 ? "#fbf0d6" : "#4c78c8" : "#e9dcc0", { w: 42, flat: .85 }); for (const [x, y] of [[760, 1420], [850, 1420], [805, 1350]]) { b.group(null, .03); b.blob([[x, y, 50, 48]], "#fffaf0", { w: 30 }); } yield* b.items(); }

// ---- September: Chrysantheme und Sakeschale
const GELB = {}, WEISS = { colors: ["#fbf1de", "#fffaf0", "#fffdf8"], heart: "#f3b62c" }, ROST = { colors: ["#d8492f", "#ea6a3c", "#f49a5a"], heart: "#f9cc45" }, LILA = { colors: ["#c878b8", "#dd9ace", "#f0c2e4"], heart: "#f9cc45" };
function kikus(b, list) { for (const [x, y, z, R, how = GELB, t = 0] of list) { b.group(float([x, y, z], { much: .8 }), .04 + z * .0003); b.kiku([x, y, z], R, t, { n: R > 260 ? 22 : 18, ...how }); } return b; }
function* sake() { // Chrysanthemenwein: In der Schale schwimmt eine Blüte
  const b = new Basket(), X = 488, Y = 760, R = 330; ground(b, "#7d3a66", "#f9cc45"); foliage(b, [[180, 420, 150, 180], [800, 380, 30, 180], [130, 1330, 160, 190], [850, 1330, 20, 190], [488, 260, -90, 160]]); yield []; kikus(b, [[260, 270, 30, 178], [710, 260, 30, 186, WEISS], [488, 440, 20, 130, ROST]]); yield [];
  const go = wobble([X, Y + 480, 60], { much: .7 }); b.group(go, .07); b.vessel([X, Y + 330, 110], (u) => [mix(120, 150, u), u * 90], "#b92a34", { w: 40, tilt: .16 }); yield [];
  b.vessel([X, Y, 120], (u) => [R * Math.pow(Math.cos(u * 1.18), .72), 350 * Math.sin(u * 1.35)], ({ i }) => i === 1 ? "#f9cc45" : "#d5303c", { w: 42, tilt: .22, deep: .7 }); yield [];
  b.felt(ring(X, Y, R - 16, 48, (R - 16) * .22), 116, "#8e1f2c", { thick: 6 }); b.felt(ring(X, Y + 10, R - 50, 48, (R - 50) * .20), 122, "#fff6de", { thick: 6 }); b.cord(arc(49, 0, 7.5).map((w) => [X + Math.cos(w * DEG) * R, Y + Math.sin(w * DEG) * R * .22, 120 + Math.sin(w * DEG) * R * .7]), 17, "#f9cc45", { n: 110 });
  b.kiku([X + 90, Y - 6, 150], 96, 0, { lean: [-48, 0], n: 14 }); for (const { points } of lettering("kotobuki", X, Y + 212, 212, 230)) b.embroider(points.map(([x, y]) => [x, y, 132 + .7 * Math.sqrt(Math.max(0, (R * .985) ** 2 * (1 - ((y - Y - 40) / 420) ** 2) - (x - X) ** 2)) + 22]), "#f9cc45", { step: 14, thick: 84 }); yield [];
  kikus(b, [[180, 1360, 60, 168, LILA, 10], [800, 1370, 60, 176, GELB, 4], [500, 1450, 90, 140, WEISS]]); yield* b.items();
}
function* kikuScarf() { const b = new Basket(); ground(b, "#7d3a66", "#2f56b4"); foliage(b, [[720, 560, 60, 220], [860, 600, 10, 160], [600, 900, 170, 170], [830, 1040, 40, 190], [640, 1420, 190, 180]]); yield []; kikus(b, [[730, 360, 40, 216, GELB], [760, 820, 60, 222, WEISS, 8], [710, 1280, 50, 220, ROST, 4]]); yield []; b.scarf({ blue: true, x: 290, y: 180, l: 1060, how: "wave", motif: CROSS }); yield* b.items(); }
function* kikuGrand() { const b = new Basket(); ground(b, "#7d3a66", "#fff4dc"); foliage(b, [[260, 420, 215, 300], [720, 420, -35, 300], [260, 1220, 145, 340], [720, 1220, 35, 340], [488, 1270, 90, 280]]); yield []; kikus(b, [[488, 800, 40, 440, GELB]]); yield* b.items(); }
function* kikuBunch() { const b = new Basket(); ground(b, "#e8a04c", "#7d3a66"); foliage(b, [[120, 700, 190, 160], [860, 720, -10, 160], [160, 1180, 170, 170], [820, 1180, 10, 170]]); b.group(wobble([488, 1500, 0], { much: .5 }), .03); for (const [x0, y0, x1] of [[300, 700, 440], [660, 640, 520], [488, 900, 480], [250, 1080, 450], [720, 1060, 530]]) b.chain([[x0, y0, 20], [mix(x0, x1, .6), mix(y0, 1330, .6), 30], [x1, 1500, 30]], 34, "#4f9e58"); yield []; kikus(b, [[290, 330, 40, 190, WEISS], [670, 300, 40, 196, ROST, 6], [488, 620, 60, 214, GELB, 3], [220, 830, 60, 172, LILA], [760, 810, 60, 180, WEISS, 8], [400, 1070, 80, 170, ROST], [660, 1130, 70, 158, GELB]]);
  b.group(null, .10); for (const m of [-1, 1]) { b.cord([[488, 1360, 130], [488 + m * 90, 1290, 160], [488 + m * 170, 1330, 160], [488 + m * 100, 1390, 150], [488, 1364, 134]], 15, "#2f56b4"); b.cord([[488, 1364, 130], [488 + m * 50, 1440, 150], [488 + m * 96, 1520, 140]], 15, "#2f56b4"); } b.blob([[470, 1362, 146, 26], [506, 1362, 146, 26]], "#2f56b4", { w: 30 }); yield* b.items(); }

// ---- Oktober: Ahorn und Hirsch
const AHORN = [{}, { color: "#d13a34", two: "#f4805a" }, { color: "#f2a32f", two: "#fbd97a" }, { color: "#b92e3c", two: "#ec7058" }];
function maples(b, list) { for (const [x, y, z, R, t = 0, k = 0] of list) { b.group(float([x, y, z], { much: 1 }), .04 + z * .0003); b.maple([x, y, z], R, t, { ...AHORN[k], lean: [((x * 7) % 21) - 10, ((y * 5) % 23) - 11] }); } return b; }
function* deer() { // schaut über den Rücken zurück und tut, als ginge ihn das nichts an
  const b = new Basket(), B = "#c47a42", D = "#8a5232", C = "#fbf0d8", up = .08; ground(b, "#2f6d5b", "#f2a32f"); b.land(hill(1330, 18, 6), -5, "#d99a4e", "#fff0d0"); yield []; maples(b, [[160, 210, 20, 160, 20, 1], [850, 170, 20, 140, -30, 2], [890, 1150, 20, 130, 40, 0]]); yield [];
  const go = wobble([470, 1420, 60]); b.group(go, up); for (const [x, y, z, x1] of [[340, 1060, 50, 330], [640, 1070, 50, 660]]) b.blob([[x, y, z, 58], [x1, 1240, z - 10, 44], [x1, 1330, z - 10, 42]], shade(B, -.18), { w: 38 });
  const spots = ({ x, y, z, i, j }) => y > 1080 ? C : y < 1010 && i % 4 === 1 && (j + (i % 8 === 1 ? 0 : 2)) % 4 === 0 ? C : B; b.blob([[690, 980, 130, 146], [520, 990, 140, 158], [360, 960, 140, 150]], spots, { w: 40, flat: .85 }); yield [];
  for (const [x, z, x1] of [[290, 210, 270], [710, 200, 724]]) b.blob([[x, 1050, z, 64], [x1, 1250, z + 10, 48], [x1, 1340, z + 10, 46]], B, { w: 38 }); for (const [x, z] of [[330, 40], [660, 40], [270, 220], [724, 210]]) b.soft([[x, 1392, z, 46], [x, 1408, z, 48]], "#4a3630"); b.blob([[826, 900, 130, 34], [866, 850, 130, 40]], C, { w: 32 }); yield [];
  b.blob([[330, 900, 170, 112], [320, 740, 190, 84], [350, 600, 200, 78]], ({ x, y }) => x < 290 - (y - 800) * .1 ? C : B, { w: 38 }); yield [];
  const head = (v) => times(go(v), about([350, 620, 200], { rz: v.swing[0] * .35 + Math.sin(v.time * .8) * .025, rx: v.swing[1] * .4 })); b.group(head, up + .03);
  b.blob([[350, 520, 220, 118], [400, 530, 230, 112]], B, { w: 38 }); b.blob([[460, 556, 240, 78], [550, 584, 246, 58]], ({ y, x }) => y > 582 ? C : B, { w: 34 }); b.soft([[606, 566, 250, 26], [616, 566, 250, 24]], "#3a2c30"); b.one(BALL, "felt", [430, 494, 334], [38, 42, 12], "#fff8ea").eye([436, 494, 346], 25); b.heart([470, 600, 300], 28, "#ef9a84", { h: .4 });
  b.leaf([290, 440, 230], -158, 190, 1.5, B, "#f2b9a0", { mesh: OVAL }); b.leaf([400, 420, 200], -40, 150, 1.4, D, "#f2b9a0", { mesh: OVAL }); yield [];
  for (const [x, m, z] of [[320, -1, 230], [380, 1, 220]]) { b.cord([[x, 430, z], [x + m * 34, 340, z + 8], [x + m * 110, 250, z + 14], [x + m * 120, 130, z + 18]], (t) => mix(21, 13, t), "#efdcb4"); b.cord([[x + m * 40, 330, z + 8], [x + m * 8, 250, z + 12], [x + m * 14, 180, z + 16]], (t) => mix(16, 12, t), "#efdcb4"); b.cord([[x + m * 100, 262, z + 14], [x + m * 180, 230, z + 16], [x + m * 214, 160, z + 18]], (t) => mix(16, 12, t), "#efdcb4"); } yield [];
  maples(b, [[130, 1440, 60, 150, -20, 0], [500, 1470, 60, 140, 10, 2], [850, 1450, 60, 156, 30, 1], [700, 640, 40, 130, -10, 3]]); yield* b.items();
}
function* mapleScarf() { const b = new Basket(); ground(b, "#2f6d5b", "#2f56b4"); b.group(null); b.bough([[80, 420, 20], [230, 330, 40], [420, 360, 40]], 32, 18, BARK); b.bough([[80, 1240, 20], [240, 1180, 40], [400, 1230, 40]], 32, 18, BARK); yield []; maples(b, [[230, 260, 50, 200, 10, 0], [380, 560, 60, 180, -24, 2], [170, 700, 50, 176, 30, 1], [340, 980, 60, 196, -8, 3], [190, 1320, 60, 190, 20, 2], [430, 1370, 60, 150, -30, 0]]); yield []; b.scarf({ blue: true, x: 700, y: 180, l: 1060, how: "zig", motif: NORDIC }); yield* b.items(); }
function* mapleGrand() { const b = new Basket(); ground(b, "#2f6d5b", "#fff4dc"); yield []; maples(b, [[488, 860, 60, 570, 0, 0], [160, 240, 30, 150, 24, 2], [830, 270, 30, 130, -30, 1], [160, 1370, 30, 120, -20, 1], [830, 1360, 30, 140, 16, 2]]); yield* b.items(); }
function* mapleStream() { // Blätter treiben auf einem Bach aus blauem Garn
  const b = new Basket(); ground(b, "#efd79a", "#d13a34"); b.group(null); for (let i = 0; i < 9; i++) { const d = i * 44; b.cord(Array.from({ length: 9 }, (_, k) => [mix(38, 938, k / 8), clamp(520 + d + Math.sin(k * .95 + 1.1) * 190 + k * 36, 70, 1530), 8 + (i % 2) * 6]), 20, ["#4a90d2", "#6fb0e6", "#3b78bc"][i % 3]); } yield []; maples(b, [[260, 250, 30, 210, -16, 1], [720, 230, 30, 180, 24, 2], [230, 720, 60, 190, 30, 0], [640, 660, 60, 200, -20, 3], [830, 1000, 60, 170, 12, 2], [420, 1010, 60, 160, -40, 1], [220, 1300, 40, 200, 10, 2], [650, 1340, 40, 210, -14, 0]]); yield* b.items();
}

// ---- November: Weide, Regen, Schwalbe
const rain = (b, list) => { for (const [x, y, l] of list) { b.group(dangle([x, y, 10], { much: .8 }), .02); b.seam([[x, y], [x - 8, y + l]], 8, "#d8ecfa", { long: 44, gap: 40 }); b.soft([[x - 9, y + l + 44, 24, 20], [x - 9, y + l + 14, 20, 6]], "#a9d4f2"); } return b; };
const willows = (b, list) => { for (const [x, l, z = 24, o] of list) b.willow(x, 60, l, { z, ...o }); return b; };
function frog(b, [x, y, z], S) { // sitzt da und schaut zu ihm hinauf
  const G = "#6cb84a", D = "#4f9a3a", C = "#f4f0c0", go = wobble([x, y + 120 * S, z], { much: 1.4, speed: 1.6 }), p = (u, v, h = 0) => [x + u * S, y + v * S, z + h * S], up = .10; b.group(go, up);
  for (const m of [-1, 1]) { b.blob([[...p(m * 96, 50, 20), 56 * S], [...p(m * 128, 90, 50), 46 * S]], D, { w: 32 }); b.soft([[...p(m * 110, 132, 90), 24 * S], [...p(m * 156, 136, 100), 20 * S]], "#f0a63c"); }
  b.blob([[...p(0, 60, 40), 112 * S], [...p(0, -30, 60), 106 * S]], ({ y: q, x: a, z: h }) => h > z + 90 * S && q > y + 6 * S && Math.abs(a - x) < 66 * S ? C : G, { w: 32, flat: .85 }); for (const m of [-1, 1]) { b.blob([[...p(m * 62, 60, 120), 26 * S], [...p(m * 58, 120, 140), 24 * S]], G, { w: 28 }); b.blob([[...p(m * 58, -128, 80), 42 * S], [...p(m * 58, -124, 90), 40 * S]], G, { w: 30 }); b.one(BALL, "felt", p(m * 60, -134, 116), [30 * S, 32 * S, 14 * S], "#fffbe6").eye(p(m * 62, -138, 130), 19 * S); b.heart(p(m * 74, -46, 140), 18 * S, "#f29a8a", { h: .4 }); }
  b.embroider([p(-44, -48, 158), p(0, -28, 170), p(44, -48, 158)], "#38702c", { step: 13, thick: 66 }); return b;
}
function* rainman() { // Ono no Michikaze unter seinem Schirm
  const b = new Basket(), X = 590; ground(b, "#8ba3bd", "#5b3f9c"); b.land(hill(1370, 12, 2), -5, "#6f9a62", "#dff0d0"); yield []; willows(b, [[110, 860], [230, 560, 30]]); rain(b, [[330, 700, 110], [70, 1040, 90], [330, 1080, 90], [910, 780, 110], [880, 1160, 90]]); yield [];
  const go = wobble([X, 1450, 60], { much: .8 }), up = .07; b.group(go, up); for (const x of [X - 70, X + 70]) b.soft([[x, 1440, 180, 40], [x - 10, 1446, 230, 36]], "#2c2935");
  b.blob([[X, 1310, 110, 196], [X, 1160, 120, 160], [X, 1030, 120, 106]], ({ y, x, z, i }) => y > 1410 ? "#f0dcb4" : y > 1180 && y < 1230 ? "#f7c843" : z > 160 && Math.abs(x - X - (y - 1040) * .25) < 14 && y < 1180 ? "#fbf4e4" : "#7a52c0", { w: 40, flat: .85 }); yield [];
  b.blob([[X + 120, 1080, 150, 58], [X + 180, 1190, 190, 72]], "#8f68d4", { w: 36 }); b.blob([[X - 100, 1070, 170, 54], [X - 170, 1040, 230, 62]], "#8f68d4", { w: 36 }); b.soft([[X - 196, 996, 260, 34], [X - 190, 980, 262, 32]], "#f8d8bc"); b.soft([[X + 196, 1266, 210, 30], [X + 198, 1276, 214, 30]], "#f8d8bc");
  const hd = (v) => times(go(v), about([X, 990, 130], { rz: v.swing[0] * .3 + Math.sin(v.time * .8) * .02, rx: v.swing[1] * .3 })); b.group(hd, up + .02); b.blob([[X, 900, 150, 120], [X, 870, 150, 116]], ({ y, z }) => y < 832 ? "#2c2935" : "#f8d8bc", { w: 36, flat: .9 }); b.blob([[X + 6, 772, 150, 62], [X + 30, 690, 140, 44]], "#2c2935", { w: 34 }); for (const m of [-1, 1]) { b.eye([X - 14 + m * 46, 896, 280], 19); b.heart([X - 14 + m * 76, 940, 236], 24, "#f0968c", { h: .4 }); } b.embroider([[X - 42, 946, 284], [X - 14, 960, 286], [X + 14, 946, 284]], "#c04a4a", { step: 13, thick: 60 }); yield [];
  const lean = (v) => times(go(v), about([X - 190, 990, 260], { rz: v.swing[0] * .5 + Math.sin(v.time * .9) * .014, rx: v.swing[1] * .4 })); b.group(lean, up + .05); b.needle([X - 196, 1090, 290], [X - 120, 470, 220], 14, { color: "#c98f5a", knob: "#8a5232" });
  const Ux = 500, Uy = 560, R = 400; b.knit((u, v) => { const a = v * 2 * Math.PI, q = mix(.03, 1, u) * Math.PI / 2, r = R * Math.sin(q) * (1 + (u > .9 ? .03 * Math.abs(Math.sin(a * 5)) : 0)); return [Ux + Math.cos(a) * r, Uy - 330 * Math.cos(q) + Math.sin(a) * r * .20, 230 + Math.sin(a) * r * .62]; }, ({ v, u }) => u > .93 ? "#fbf0d6" : Math.floor(v * 16 + .5) % 2 ? "#d5303c" : "#fbf0d6", { w: 44, cull: -.1 }); b.heart([Ux, Uy - 336, 250], 40, "#f7c843"); yield [];
  frog(b, [200, 1330, 70], 1.05); yield* b.items();
}
function* swallow() { // sitzt auf der Wäscheleine und wartet, dass der Regen aufhört
  const b = new Basket(), N = "#2f4684", M = "#3f5ca6", C = "#fbf6ea"; ground(b, "#f0b458", "#2f4684"); yield []; willows(b, [[100, 1080], [220, 640, 30], [880, 900], [770, 420, 30]]); rain(b, [[330, 200, 120], [560, 150, 100], [690, 620, 90], [330, 1290, 90], [720, 1330, 90], [500, 1430, 60]]); yield [];
  b.group(null, .05); b.chain([[60, 1090, 60], [488, 1150, 80], [916, 1080, 60]], 40, "#fff4dc"); const go = wobble([500, 1140, 90], { much: 1.1 }), up = .10; b.grow(1.1, 500, 1140).group(go, up);
  for (const [w, l, d] of [[64, 620, 0], [82, 560, 10]]) b.leaf([600, 1010, 60 + d], w, l, .85, N, shade(N, .16), { mesh: LANCE }); b.leaf([600, 1030, 84], 74, 330, 1.3, M, shade(M, .16), { mesh: LANCE });
  b.blob([[540, 1010, 130, 156], [470, 850, 150, 170], [430, 700, 160, 142]], ({ x, y, z }) => x < 520 + (y - 860) * .45 && y > 800 && z > 120 ? C : N, { w: 40, flat: .85 }); yield [];
  b.blob([[410, 640, 180, 148], [390, 620, 186, 142]], ({ x, y, z }) => y > 668 && x < 440 && z > 150 ? "#d5403a" : x < 300 && y > 600 ? "#d5403a" : N, { w: 38 }); b.soft([[250, 660, 210, 34], [200, 676, 214, 20], [160, 690, 216, 5]], "#3a3440"); b.one(BALL, "felt", [356, 596, 338], [38, 42, 12], C, { ry: -10 }).eye([350, 596, 350], 25); yield [];
  for (let i = 0; i < 4; i++) b.leaf([600 - i * 12, 780 + i * 34, 300 - i * 16], 72 - i * 5, 470 - i * 60, 1.0, i % 2 ? M : N, shade(i % 2 ? M : N, .18), { mesh: LANCE, ry: -8 }); for (const x of [470, 560]) b.soft([[x, 1130, 200, 16], [x - 8, 1160, 210, 18]], "#8a5232"); yield* b.items();
}
function* willowScarf() { const b = new Basket(); ground(b, "#8ba3bd", "#d5303c"); yield []; willows(b, [[110, 1180], [220, 760, 34], [330, 460, 24], [770, 600, 24], [870, 1240, 30]]); rain(b, [[210, 1060, 110], [330, 1220, 90], [760, 1000, 110], [700, 1360, 70], [330, 760, 90]]); yield []; b.scarf({ x: 540, y: 190, l: 1080, how: "wave", motif: DOTS }); yield* b.items(); }
function* thunder() { // eine Gewitterwolke aus Pompons
  const b = new Basket(); ground(b, "#43366e", "#f7c843"); yield []; willows(b, [[110, 1330, 24, { colors: ["#6fa85a", "#527f48", "#88bc68"] }], [860, 1240, 24, { colors: ["#6fa85a", "#527f48", "#88bc68"] }]]); yield [];
  const bolt = [[560, 470], [330, 960], [500, 950], [360, 1470], [720, 830], [540, 830], [700, 470]], in_ = shrink(turnRight(bolt), 26); b.group(dangle([600, 480, 60], { much: .6 }), .09); b.felt(bolt, 60, "#f7a92c", { thick: 14 }); b.felt(in_, 74, "#ffd84a", { thick: 12 }); b.seam([...shrink(turnRight(bolt), 48), shrink(turnRight(bolt), 48)[0]], 88, "#fff4c8", { long: 30, gap: 20 }); yield [];
  for (const [x, y, R] of [[230, 1000, 120], [780, 1080, 128]]) { b.group(dangle([x, 480, 40], { much: .8, phase: x }), .07); b.cord([[x, 480, 30], [x, y - R, 40]], 8, "#fbf0d6"); b.felt(ring(x, y, R), 76, "#fbf0d6", { thick: 14 }); b.cord(arc(37, 0, 10).map((w) => [x + Math.cos(w * DEG) * R, y + Math.sin(w * DEG) * R, 86]), 20, "#d5303c", { n: 80 }); for (let k = 0; k < 3; k++) { const at = (d, q) => [x + Math.cos((k * 120 + d) * DEG) * R * q, y + Math.sin((k * 120 + d) * DEG) * R * q, 98]; b.cord([at(0, .36), at(-34, .50), at(-70, .64), at(-108, .74)], (t) => R * mix(.17, .06, t), "#43366e", { n: 14 }); b.one(BALL, "wool", at(0, .36), [R * .17, R * .17, R * .17], "#43366e"); } } yield [];
  const P = [["#8d86b8", "#a7a0d0", "#7a72a8"], ["#b6b0da", "#cdc8ea", "#9f98c8"], ["#e2def4", "#f4f1fc", "#cbc5e6"]]; for (const [x, y, z, R, k] of [[180, 330, 40, 160, 0], [800, 320, 40, 168, 0], [390, 210, 40, 170, 0], [610, 200, 50, 172, 1], [310, 430, 90, 150, 1], [690, 430, 90, 156, 0], [490, 400, 130, 186, 2]]) { b.group(float([x, y, z], { much: .9 }), .06); b.pompom([x, y, z], R, P[k]); yield []; } yield* b.items();
}

// ---- Dezember: Paulownie und Phönix
const kiri = (b, leaves, spires) => { for (const [p, w, R, k] of leaves) b.broad(p, w, R, k ? { color: k === 1 ? "#3f8a55" : "#7ab850" } : {}); for (const [p, w, L, o] of spires) b.spire(p, w, L, o); return b; };
const HELL = { colors: ["#b99af0", "#e2d3ff", "#fffaff"], heart: "#f8cc4a" };
function* phoenix() { // sitzt auf der Paulownie, der Schweif fällt in weitem Bogen herab
  const b = new Basket(), O = "#f0742c", Y = "#f9c43c", R = "#d5303c", T = "#2a9a94", V = "#7a52c8", up = .09; ground(b, "#f6d9a4", "#7a52c8"); yield []; kiri(b, [[[640, 1130, 20], 60, 330, 1], [[660, 1120, 30], -8, 270], [[700, 1470, 20], 200, 260, 2]], [[[840, 1500, 40], -96, 330, { n: 3, r: 46, ...HELL }]]); b.group(null, .02); b.bough([[900, 1210, 30], [740, 1130, 50], [560, 1110, 60], [420, 1130, 40]], 40, 24, BARK, { w: 34 }); yield [];
  const go = wobble([560, 1090, 60], { much: .9 });
  for (const [i, [p, c, e]] of [[[[420, 940, 40], [250, 900, 50], [130, 1000, 50], [120, 1180, 46]], V, 82], [[[430, 960, 50], [290, 1000, 70], [230, 1160, 70], [170, 1400, 60]], T, 92], [[[440, 980, 60], [360, 1080, 90], [360, 1260, 90], [370, 1430, 80]], R, 104], [[[460, 990, 50], [470, 1130, 100], [540, 1270, 90], [580, 1400, 70]], V, 88]].entries()) {
    const h = dangle(p[0], { much: .7, phase: i * 1.3 }); b.group((v) => times(go(v), h(v)), up); b.chain(p, 38, Y); const [x, y, z] = p[3], q = track(p); for (let k = 1; k < 8; k++) { const s = k / 9, a = q.at(s), w = q.turn(s); for (const m of [-1, 1]) b.leaf([a[0], a[1], a[2] + 12], w + m * 44, 104, .85, k % 2 ? c : O, Y, { mesh: OVAL, ry: 8 }); }
    b.flower([x, y, z + 14], e, { mesh: PLUM, n: 8, color: c, two: Y, wide: .72, steep: 4 }).flower([x, y, z + 26], e * .62, { mesh: PLUM, n: 7, turn: 20, color: O, two: Y, wide: .8, steep: 10, fuzz: 0 }).heart([x, y, z + 44], e * .20, "#fff4dc"); yield []; }
  b.group(go, up); b.blob([[430, 960, 120, 84], [540, 900, 140, 156], [640, 780, 150, 140]], ({ i, j, y, x }) => x > 560 && (i + j) % 4 === 0 ? Y : i % 3 === 2 ? O : R, { w: 38, flat: .85 }); b.blob([[660, 730, 160, 104], [690, 600, 170, 72], [670, 480, 176, 70]], ({ i }) => i % 3 === 0 ? Y : O, { w: 36 }); for (const x of [540, 610]) b.soft([[x, 1050, 190, 16], [x + 4, 1100, 200, 18]], "#8a5232"); yield [];
  for (const [far, z, x0] of [[1, 70, 600], [0, 300, 560]]) { b.group((v) => times(go(v), about([x0, 830, z], { rz: Math.sin(v.time * 1.5 + far) * .05 - v.swing[0] * .25, rx: v.swing[1] * .5 })), up); for (const [n, l, bw, cs, dz] of [[6, 560, .85, far ? [V] : [V, T], 0], ...far ? [] : [[5, 390, 1.05, [Y, O], 26], [4, 240, 1.35, [R, O], 50]]]) for (let i = 0; i < n; i++) { const t = i / (n - 1), a = mix(far ? -84 : -104, far ? -130 : -172, t); b.leaf([x0 - 60 * t, 820 + 50 * t, z + dz + (n - i) * 4], a, l * mix(1, .74, t), bw, cs[i % cs.length], null, { mesh: LANCE, ry: far ? 2 : 6 }); } yield []; }
  const hd = (v) => times(go(v), about([680, 560, 180], { rz: v.swing[0] * .4 + Math.sin(v.time * .9) * .03, rx: v.swing[1] * .4 })); b.group(hd, up + .03); for (const [w, l, c] of [[-158, 180, T], [-134, 210, R], [-108, 190, V]]) { b.leaf([630, 320, 210], w, l, 1.2, c, Y, { mesh: LANCE }); const a = w * DEG; b.heart([630 + Math.cos(a) * l, 320 + Math.sin(a) * l, 226], 28, Y); }
  b.blob([[650, 370, 200, 108], [676, 374, 206, 102]], Y, { w: 36 }); b.soft([[772, 392, 220, 34], [820, 404, 222, 20], [862, 426, 218, 5]], "#d8622a"); b.soft([[724, 470, 236, 22], [728, 516, 238, 18]], R); b.one(BALL, "felt", [714, 354, 326], [36, 40, 12], "#fffaf0", { ry: 10 }).eye([720, 354, 338], 24); b.heart([684, 424, 312], 25, "#ef7a5a", { h: .4 }); yield* b.items();
}
function* kiriCrest() { const b = new Basket(); ground(b, "#dd6a55", "#fff4dc"); yield []; kiri(b, [[[430, 880, 30], 165, 400, 0], [[546, 880, 30], 15, 400, 0], [[488, 846, 90], 90, 600, 2]], [[[390, 850, 110], -120, 430, { n: 4, r: 52, ...HELL }], [[586, 850, 110], -60, 430, { n: 4, r: 52, ...HELL }], [[488, 860, 150], -90, 660, { n: 5, r: 66 }]]); yield* b.items(); }
function* kiriBough() { const b = new Basket(); ground(b, "#f6d9a4", "#4c9c55"); b.group(null); b.bough([[120, 1420, 20], [300, 1240, 40], [500, 1080, 50], [640, 860, 50]], 60, 26, BARK, { w: 38 }); b.bough([[420, 1150, 50], [330, 960, 50], [290, 820, 40]], 30, 18, BARK); yield []; kiri(b, [[[620, 930, 70], 10, 340, 0], [[330, 980, 70], 190, 280, 1], [[540, 1080, 100], 74, 420, 2]], [[[290, 850, 80], -100, 480, { n: 4, r: 56 }], [[640, 880, 90], -84, 640, { n: 5, r: 62, ...HELL }]]); yield* b.items(); }
function* kiriPot() { // unten ein gelber Streifen, wie auf den alten Karten
  const b = new Basket(); ground(b, "#7f64c0", "#f7c843"); b.land(hill(1220, 0, 1), -5, "#f7c843", "#fff4dc"); yield []; kiri(b, [[[380, 1010, 60], 170, 320, 1], [[600, 1010, 60], 10, 320, 0], [[488, 1000, 130], 60, 260, 2], [[488, 1000, 120], 124, 260, 2]], [[[420, 1010, 80], -112, 520, { n: 4, r: 52, ...HELL }], [[560, 1010, 80], -66, 560, { n: 4, r: 52, ...HELL }], [[488, 1010, 110], -89, 820, { n: 6, r: 64, ...HELL }]]); yield []; pot(b, 488, 1190, ["#3f7fc4", "#fbf0d6"]); yield* b.items();
}

const DECK = { "01-hikari": crane, "01-tanzaku": pineScarf, "01-kasu-1": pineTree, "01-kasu-2": pineBough, "02-tane": warbler, "02-tanzaku": plumScarf, "02-kasu-1": plumBranch, "02-kasu-2": plumHoop,
  "03-hikari": curtain, "03-tanzaku": cherryScarf, "03-kasu-1": cherryTree, "03-kasu-2": cherryShower, "04-tane": cuckoo, "04-tanzaku": fujiScarf, "04-kasu-1": fujiNeedle, "04-kasu-2": fujiGrand,
  "05-tane": bridge, "05-tanzaku": irisScarf, "05-kasu-1": irisTrio, "05-kasu-2": irisGrand, "06-tane": butterflies, "06-tanzaku": peonyScarf, "06-kasu-1": peonyGrand, "06-kasu-2": peonyBasket,
  "07-tane": boar, "07-tanzaku": cloverScarf, "07-kasu-1": cloverFall, "07-kasu-2": cloverPot, "08-hikari": moon, "08-tane": geese, "08-kasu-1": susukiNight, "08-kasu-2": susukiVase,
  "09-tane": sake, "09-tanzaku": kikuScarf, "09-kasu-1": kikuGrand, "09-kasu-2": kikuBunch, "10-tane": deer, "10-tanzaku": mapleScarf, "10-kasu-1": mapleGrand, "10-kasu-2": mapleStream,
  "11-hikari": rainman, "11-tane": swallow, "11-tanzaku": willowScarf, "11-kasu": thunder, "12-hikari": phoenix, "12-kasu-1": kiriCrest, "12-kasu-2": kiriBough, "12-kasu-3": kiriPot };
export default Object.fromEntries(Object.entries(DECK).map(([id, card]) => [id, function* () { yield* card(); return LOOK; }]));
