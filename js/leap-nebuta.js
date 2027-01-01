// „Nebuta“: Vorbild sind die Festwagen von Aomori, riesige Figuren outer Draht und Papier, von inner beleuchtet. Dicke Tuschelinien, Farben, die zur Lampe hin
// heller werden, Muster mit Wachs ausgespart. Ringsum ist Nacht; die Figuren leuchten selbst und kommen von front auf einen zu.
import { circle, clamp, blend, grid, H, lettering, mix, ort, place, random, regrid, Sheet, smooth, spline, tube, turned, W } from "./leap-draw.js";
const INK = "#0b0813", RIM = 40;
const LOOK = { night: [.35, .32, .50], sun: [.60, .56, .60], win: [RIM, RIM, W - RIM, H - RIM], winR: 26, soft: 1.3 };

const paper = (b, p, c, { ink = 8, ri = 90, lamp, wax, deep } = {}) => { // eine Bahn Papier: Farbe, satter Rand, Lampe dahinter, Tuschelinie
  b.fill(p, c, { ri });
  if (deep) for (const [d, a] of [[34, .22], [20, .26], [10, .30]]) b.within(p, () => b.line(p, d * 2, deep, a, true));
  if (lamp) b.within(p, () => { for (const [x, y, r, f = "#fffbe0", a = .95] of lamp) b.glow(x, y, r, [[0, f, a], [.45, f, a * .45], [1, f, 0]]); });
  if (wax) b.within(p, wax);
  if (ink) b.line(p, ink, INK, 1, true);
};

function night(top, mid, low, seed, spark = "#ffb347") {
  const b = new Sheet(-260, -260, 1236, 1860, .5), r = random(seed);
  b.fill([[-260, -260], [1236, -260], [1236, 1860], [-260, 1860]], [top, mid, low]);
  for (let i = 0; i < 46; i++) { const x = mix(-260, 1236, r()), y = mix(-260, 1860, r()), s = 10 + r() * 38; b.glow(x, y, s, [[0, spark, .30 + r() * .3], [.55, spark, .16], [1, spark, 0]]); }
  return b.item(-.62, { glow: .9, cast: false });
}
function frame(color, lights) { // schmal, schwarz lackiert, damit das Leuchten herausbrechen kann
  const b = new Sheet(0, 0, W, H, 1.1), g = b.g, outer = new Path2D(), inner = new Path2D(); outer.roundRect(0, 0, W, H, 50); inner.roundRect(RIM, RIM, W - 2 * RIM, H - 2 * RIM, 26);
  const p = new Path2D(outer); p.addPath(inner); g.fillStyle = b.paint([blend(color, "#ffffff", .10), color, blend(color, "#000000", .45)], 1, [[0, 0], [W, H]], 70); g.fill(p, "evenodd");
  g.save(); g.clip(p, "evenodd"); for (const [x, y, s, c] of lights) b.glow(x, y, s, [[0, c, .85], [.5, c, .3], [1, c, 0]]); g.restore();
  g.lineWidth = 5; g.strokeStyle = "#e9b44c"; const k = new Path2D(); k.roundRect(RIM - 5, RIM - 5, W - 2 * RIM + 10, H - 2 * RIM + 10, 30); g.stroke(k); g.lineWidth = 2.5; const a = new Path2D(); a.roundRect(9, 9, W - 18, H - 18, 42); g.stroke(a);
  return b.item(0, { gloss: .35, glow: .30, free: true });
}
const halo = (x, y, r, c, z, a = .8, ry = r) => { const b = new Sheet(x - r, y - ry, x + r, y + ry, 160 / r); b.glow(x, y, r, [[0, c, a], [.35, c, a * .5], [.7, c, a * .14], [1, c, 0]], ry); return b.item(z, { kind: "glow", cast: false }); };

// Eine Feder; c: Farben vom Kiel zur Spitze
const LIGHT = [[0, "#ffd98a"], [.35, "#fff6d6"], [.72, "#e9f6ff"], [1, "#7fc4ff"]], DARK = [[0, "#6f5be8"], [.4, "#3a2f9e"], [1, "#120f36"]];
function feather(b, [x, y], w, l, d, c, vein = "#3a3f7a") {
  paper(b, tube(turned([[0, 0], [l * .35, d * .10], [l * .72, d * .06], [l, -d * .12]], w, [x, y]), [d * .5, d * .98, d, d * .82, d * .10], 9), c, { ink: 6.5, ri: w });
  b.line(turned([[l * .1, 0], [l * .5, d * .06], [l * .9, -d * .05]], w, [x, y]), 3, vein, .75, false);
}
// Ein Flügel: Federn an einem Bogen. rows: je Reihe [Anzahl, von, bis (Stelle am Bogen, 0 bis 1), Winkel von, bis, Länge von, bis, Breite, Farben, Ader]
function plumage(b, points, rows, { mirror, edge, deep, ink = 7 } = {}) {
  const X = (x) => mirror ? 2 * mirror - x : x, A = (a) => mirror ? 180 - a : a, arm = spline(points, 20), on = (t) => { const [x, y] = arm[Math.round(clamp(t) * (arm.length - 1))]; return [X(x), y]; };
  for (const [n, t0, t1, w0, w1, l0, l1, d, c, vein] of rows) for (let i = 0; i < n; i++) { const t = n > 1 ? i / (n - 1) : 0; feather(b, on(mix(t0, t1, t)), A(mix(w0, w1, t)), mix(l0, l1, t), d, c, vein); }
  if (edge) paper(b, tube(arm.filter((_, i) => i % 10 === 0).map(([x, y]) => [X(x), y]), edge.w, 6), edge.c, { ink, deep: edge.deep, lamp: edge.lamp?.map(([x, y, r]) => [X(x), y, r]) });
}
function wing(b, m) { // left; m spiegelt
  const X = (x) => m ? W - x : x, w = (a) => m ? 180 - a : a, P = ([x, y]) => [X(x), y];
  const arm = spline([[455, 735], [330, 660], [215, 520], [150, 400], [95, 330]], 20), on = (t) => arm[Math.round(clamp(t) * (arm.length - 1))];
  for (let i = 0; i < 9; i++) { const t = i / 8, q = on(mix(.10, .62, t)); feather(b, P(q), w(mix(84, 128, t)), mix(250, 330, t), 62, DARK, "#a99cff"); }
  for (let i = 0; i < 9; i++) { const t = i / 8, q = on(mix(.60, 1, t)); feather(b, P(q), w(mix(134, 236, t)), mix(330, 268, t), mix(64, 50, t), LIGHT); }
  for (let i = 0; i < 13; i++) { const t = i / 12, q = on(mix(.06, .97, t)); feather(b, P(q), w(mix(92, 205, t)), mix(132, 118, t), 54, LIGHT); }
  for (let i = 0; i < 12; i++) { const t = i / 11, q = on(mix(.03, .92, t)); feather(b, P([q[0] + 4, q[1] - 6]), w(mix(100, 215, t)), 68, 44, LIGHT); }
  const edge0 = tube(arm.filter((_, i) => i % 10 === 0).map(P), [70, 58, 46, 34, 14], 6); paper(b, edge0, "#fff4cf", { ink: 7, deep: "#ff9d3c", lamp: [[X(330), 650, 90], [X(200), 500, 80]] });
}
function pine(b, x, y, r, w = 0) { // Nadeln als Fächer, wie auf den Wagen gemalt
  const p = turned([[-r, 0], ...Array.from({ length: 25 }, (_, i) => { const a = Math.PI - i / 24 * Math.PI, k = r * (i % 2 ? .90 : 1.05); return [Math.cos(a) * k, -Math.sin(a) * k]; }), [r, 0], [0, r * .16]], w, [x, y]);
  paper(b, p, ["#0e5a4a", "#1f9a5e", "#d8f07a"], { ri: 90 + w, ink: 8, lamp: [[x, y, r * .75, "#f8ffb0", .85]] });
  for (let i = 1; i < 12; i++) { const a = Math.PI - i / 12 * Math.PI, q = turned([[Math.cos(a) * r * .16, -Math.sin(a) * r * .16], [Math.cos(a) * r * .84, -Math.sin(a) * r * .84]], w, [x, y]); b.line(q, 4.5, INK, .9); }
}
function clouds(b, list, c, deep) { // Wolkenbank: ein Umriss um alles, darin Wirbel mit Wachslinien
  for (const [x, y, r, , f = 1] of list) b.line(circle(x, y, r, r * f), 18, INK, 1, true);
  for (const [x, y, r, m, f = 1] of list) { const p = circle(x, y, r, r * f); b.fill(p, c, { ri: 75 }); b.within(p, () => { b.line(p, r * .34, deep, .20, true); b.line(p, r * .16, "#ffffff", .30, true); b.glow(x + m * r * .15, y + r * .15, r * .8, [[0, "#ffffff", .75], [.5, "#ffffff", .25], [1, "#ffffff", 0]]); }); }
  for (const [x, y, r, m, f = 1] of list) for (const [k, st, w] of [[INK, 0, .085], ["#ffffff", .10, .05]]) { const q = []; for (let i = 0; i < 15; i++) { const t = i / 14, a = mix(-2.9, 4.4, t), s = r * (1 - st) * mix(.92, .08, t); q.push([x + m * Math.cos(a) * s, y + Math.sin(a) * s * f]); } b.stroke(q, [0, r * w, r * w * .8, r * .02], k, 1, 6); }
}
const tuft = (b, x, y, w, l, d, c, m = 1, opt = {}) => paper(b, tube(turned([[-l * .12, 0], [l * .28, d * .20 * m], [l * .66, d * .06 * m], [l, -d * .42 * m]], w, [x, y]), [d * .75, d, d * .62, 0], 9), c, { ink: 7, ri: w, ...opt }); // Haarbüschel wie eine Flamme

function* crane() {
  const sun0 = new Sheet(90, 110, 930, 950, .9);
  paper(sun0, circle(510, 530, 385), ["#ff2a1e", "#ff4a1c", "#ff8a1e"], { ink: 13, deep: "#c4001e", lamp: [[430, 430, 300, "#ffd23c", .9], [640, 660, 230, "#ff9a2c", .8]] });
  for (let i = 0; i < 26; i++) { const a = i / 26 * 6.283; sun0.stroke([[510 + Math.cos(a) * 372, 530 + Math.sin(a) * 372], [510 + Math.cos(a + .06) * 325, 530 + Math.sin(a + .06) * 325], [510 + Math.cos(a + .02) * (i % 2 ? 250 : 285), 530 + Math.sin(a + .02) * (i % 2 ? 250 : 285)]], [9, 6, 0], INK, .85); }
  const mist = new Sheet(-200, 980, 1176, 1840, .75);
  clouds(mist, [[1040, 1250, 150, -1, .8], [880, 1310, 110, 1, .8], [-70, 1330, 170, 1, .8], [120, 1370, 120, -1, .8]], ["#5aa8ff", "#3049d8", "#2a2aa8"], "#141a7a");
  clouds(mist, [[1010, 1470, 190, -1, .78], [740, 1510, 160, 1, .75], [500, 1500, 130, -1, .75], [250, 1520, 190, 1, .78], [0, 1540, 170, -1, .8]], ["#a5f0ff", "#4a8dff", "#3a3fd6"], "#1b2f9e");
  clouds(mist, [[860, 1700, 200, 1, .7], [560, 1700, 200, -1, .7], [240, 1720, 200, 1, .7], [-60, 1720, 190, 1, .7], [1100, 1710, 180, -1, .7]], ["#d8fbff", "#6fb4ff", "#3f5fe6"], "#1b2f9e");
  const legs = new Sheet(500, 880, 860, 1420, .9);
  for (const p of [[[540, 900], [640, 1080], [742, 1190]], [[585, 900], [720, 1050], [800, 1120]]]) { legs.line(spline(p, 10), 30, INK); legs.line(spline(p, 10), 16, "#5b6fd8"); const [x, y] = p[2]; for (const w of [20, 55, 95]) { const z = turned([[0, 0], [70, 6]], w, [x, y]); legs.line(z, 24, INK); legs.line(z, 11, "#5b6fd8"); } }
  const left = new Sheet(-250, 40, 520, 1130, 1), right = new Sheet(W - 520, 40, W + 250, 1130, 1); wing(left, false); wing(right, true);
  const body = new Sheet(300, 590, 680, 1110, 1.1);
  const down = (b, x, y, w, l, d) => paper(b, tube(turned([[-l * .2, 0], [l * .3, 0], [l * .75, d * .05], [l, 0]], w, [x, y]), [d * .7, d, d * .8, d * .1], 7), [[0, "#ffcf80"], [.5, "#fff9e2"], [1, "#cfeaff"]], { ink: 6, ri: w });
  for (let j = 6; j >= 0; j--) { const y = 670 + j * 52, n = [2, 3, 4, 5, 4, 3, 2][j], br = [44, 84, 118, 124, 112, 82, 44][j]; for (let i = 0; i <= n; i++) { const t = i / n * 2 - 1; down(body, 488 + t * br, y, 90 - t * 34, 92, 58); } }
  paper(body, spline([[432, 742], [440, 660], [488, 628], [538, 660], [546, 742], [488, 770]], 12, true), ["#ffd98f", "#fffbe8"], { ink: 0 });
  const head = new Sheet(130, 690, 700, 1510, 1.15);
  const neck = tube([[492, 760], [530, 860], [575, 950], [560, 1070], [455, 1145], [395, 1190]], [56, 104, 104, 108, 126, 128], 14);
  paper(head, neck, ["#4b3bd0", "#241c78", "#120e3c"], { ink: 10, ri: 110 });
  head.stroke([[512, 790], [606, 965], [594, 1080], [480, 1152], [420, 1160]], [4, 30, 38, 46, 20], "#fff4cf"); head.stroke([[508, 850], [558, 965], [536, 1060], [450, 1112]], [2, 8, 8, 2], "#9a8cff", .9);
  for (const [x, y, w] of [[440, 742, 70], [540, 742, 108], [468, 756, 78], [512, 756, 98], [490, 760, 88]]) down(head, x, y, w, 84, 52);
  const skull = spline([[470, 1100], [495, 1165], [462, 1240], [385, 1282], [322, 1270], [318, 1200], [365, 1120], [420, 1082]], 12, true);
  paper(head, skull, ["#352a9e", "#171247"], { ink: 10, ri: 140 });
  paper(head, spline([[478, 1112], [440, 1070], [372, 1088], [322, 1150], [345, 1168], [420, 1130]], 10, true), ["#ff1e2e", "#ff5a2a"], { ink: 9, lamp: [[395, 1112, 60, "#ffd060", .95]] });
  paper(head, spline([[330, 1185], [352, 1262], [318, 1330], [236, 1442], [178, 1494], [206, 1408], [268, 1268]], 12, true), ["#ffd65a", "#c8b84a", "#6f8a4a"], { ink: 9, ri: 130, lamp: [[310, 1240, 90]] });
  head.stroke([[338, 1238], [285, 1330], [196, 1474]], [12, 8, 3], INK); head.stroke([[300, 1262], [282, 1292]], [3, 9, 2], INK);
  paper(head, spline([[372, 1186], [410, 1158], [452, 1172], [440, 1208], [396, 1218]], 10, true), ["#fff3a0", "#ffb52c"], { ink: 9 }); head.fill(circle(414, 1189, 17), INK); head.fill(circle(409, 1183, 6), "#ffffff");
  head.stroke([[352, 1176], [408, 1140], [474, 1160]], [3, 16, 3], INK);
  const wood = new Sheet(420, 1180, 1200, 1770, .95);
  wood.stroke([[1150, 1556], [1000, 1530], [840, 1560], [640, 1640]], [70, 54, 40, 18], INK); wood.stroke([[1150, 1552], [1000, 1524], [840, 1554], [650, 1634]], [48, 34, 22, 6], "#b0562c");
  paper(wood, circle(1150, 1552, 15, 36, 40, 6), ["#ffd98a", "#e08a3a"], { ink: 8 });
  for (const [x, y, r, w] of [[1080, 1420, 118, 14], [910, 1440, 128, -8], [760, 1520, 112, -14], [1020, 1560, 124, 8], [860, 1610, 120, 0], [620, 1640, 96, -18]]) pine(wood, x, y, r, w);
  const bl = yield* left.bulge(70), br = yield* right.bulge(70), bb = yield* body.bulge(60), bk = yield* head.bulge(90), far = (x) => .32 * Math.pow(clamp((Math.abs(x - W / 2) - 40) / 620), 1.35);
  yield [
    night("#07061c", "#1c0f45", "#3b1057", 3), halo(510, 530, 760, "#ff3a12", -.50, .75), sun0.item(-.42, { glow: .62 }), mist.item((x, y) => -.26 + .10 * smooth(1300, 1700, y), { glow: .55 }),
    legs.item((x) => -.10, { glow: .5 }), frame("#17122b", [[60, 430, 330, "#ffb45a"], [916, 430, 330, "#ffb45a"], [230, 1590, 360, "#ffcf5a"], [900, 1590, 300, "#8fe05a"]]),
    left.item((x, y) => .03 + far(x) + .035 * bl(x, y), { rise: true, glow: .50, free: true }), right.item((x, y) => .03 + far(x) + .035 * br(x, y), { rise: true, glow: .50, free: true }),
    body.item((x, y) => .06 + .10 * bb(x, y), { rise: true, glow: .50, free: true }), wood.item((x, y) => .10 + .20 * smooth(1300, 1700, y), { rise: true, glow: .50, free: true }),
    head.item((x, y) => .12 + .40 * smooth(860, 1480, y) + .06 * bk(x, y), { rise: true, glow: .52, free: true }) ];
  return LOOK;
}

function clover(b, p, n, seed, big = 1) { // Buschklee: Bogen mit Dreierblättern und Blüten
  const r = random(seed), k = spline(p, 14); b.stroke(p, [20, 15, 9], INK); b.stroke(p, [9, 7, 3], "#c8f07a");
  for (let i = 1; i <= n; i++) { const q = k[Math.floor(i / n * (k.length - 1))], s = i % 2 ? 1 : -1, w = 90 - s * 58 + (r() - .5) * 40;
    if (i % 3) for (const a of [-44, 44, 0]) { const l = (62 + r() * 14) * big, o = turned([[0, 0], [l * .35, -l * .25], [l * .8, -l * .22], [l, 0], [l * .8, l * .22], [l * .35, l * .25]], w + a, q); paper(b, spline(o, 6, true), ["#e6ff8a", "#3ec46a", "#0f7a5a"], { ri: w + a, ink: 6 }); }
    else for (let j = 0; j < 5; j++) { const o = [q[0] + s * (14 + j * 17) * big, q[1] + (12 + j * 15 + (r() - .5) * 14) * big], g = (24 - j * 2) * big; paper(b, spline(turned([[-g, 0], [-g * .5, -g * .8], [g * .5, -g * .8], [g, 0], [0, g * .9]], (r() - .5) * 60, o), 6, true), ["#ffd0ee", "#ff3fa8", "#c4107a"], { ink: 5.5 }); } }
}
function* boar() {
  const L = (p) => turned(p, -5, [500, 780]), O = (x, y) => L([[x, y]])[0], both = (f) => { f(-1); f(1); };
  const rays = new Sheet(-280, -280, 1256, 1880, .5); rays.fill([[-280, -280], [1256, -280], [1256, 1880], [-280, 1880]], ["#0c1f6e", "#123fa8", "#0a5a8e"]);
  { const r = random(8); for (let i = 0; i < 40; i++) { const a = i / 40 * 6.283 + r() * .05, d = .035 + r() * .055, f = i % 2 ? "#27b7e8" : "#0a1550"; rays.fill([[500 + Math.cos(a) * 200, 760 + Math.sin(a) * 200], [500 + Math.cos(a - d) * 1500, 760 + Math.sin(a - d) * 1500], [500 + Math.cos(a + d) * 1500, 760 + Math.sin(a + d) * 1500]], f, { a: .75 }); } rays.glow(500, 760, 760, [[0, "#ffe26a", 1], [.42, "#ff9a2c", .72], [1, "#ff4a1c", 0]]); }
  const back = new Sheet(-160, 60, 1136, 1500, .8); clover(back, [[-90, 1200], [60, 620], [380, 250], [640, 330]], 15, 4); clover(back, [[1060, 1260], [960, 720], [760, 380], [560, 190]], 15, 9);
  const dust = new Sheet(-220, 1080, 1196, 1860, .7); clouds(dust, [[-40, 1330, 180, 1, .75], [1010, 1300, 200, -1, .75], [230, 1400, 160, -1, .7], [790, 1390, 160, 1, .7]], ["#ffcf7a", "#e07a2c", "#a8401e"], "#7a2412"); clouds(dust, [[80, 1590, 210, 1, .7], [500, 1560, 210, -1, .66], [900, 1590, 220, -1, .7], [1140, 1610, 190, 1, .7], [-140, 1640, 180, 1, .7]], ["#ffe9ac", "#ffa94a", "#c85a26"], "#8a2c12");
  // Rücken: drei Reihen Borsten
  const spine = new Sheet(60, 170, 940, 1240, 1), hair = [[0, "#4a0f1e"], [.4, "#c4321a"], [.75, "#ff9a2c"], [1, "#ffe98a"]];
  for (const [n, R, l, d, a0] of [[17, 262, 210, 86, 200], [15, 205, 180, 84, 196], [13, 140, 150, 80, 192]]) { const row = Array.from({ length: n }, (_, i) => i).sort((a, b) => Math.abs(b - (n - 1) / 2) - Math.abs(a - (n - 1) / 2)); for (const i of row) { const t = i / (n - 1) * 2 - 1, w = -90 + t * (a0 / 2 + 12), q = O(Math.cos(w * Math.PI / 180) * R * .92, 30 + Math.sin(w * Math.PI / 180) * R * 1.12); tuft(spine, ...q, w - 5, l * (1.12 - .22 * Math.abs(t)), d, hair, t < 0 ? 1 : -1); } }
  // Beine
  const leg = (x0, y0, x1, y1, x2, y2, d, m) => { const p = L([[x0, y0], [x1, y1], [x2, y2]]), b = new Sheet(...[Math.min(...p.map((q) => q[0])) - d * 1.3, Math.min(...p.map((q) => q[1])) - d, Math.max(...p.map((q) => q[0])) + d * 1.3, Math.max(...p.map((q) => q[1])) + d * 1.6], 1);
    paper(b, tube(p, [d * 1.35, d * .95, d * .92], 14), ["#5a1420", "#c4421e", "#ff9a3a"], { ink: 10, lamp: [[...p[1], d * .8, "#ffe08a", .9]] });
    const [hx, hy] = p[2]; for (const s of [-1, 1]) paper(b, spline(turned([[s * 3, -d * .50], [s * d * .56, -d * .36], [s * d * .78, d * .46], [s * d * .44, d * .84], [s * d * .05, d * .74]], -5, [hx, hy]), 9, true), ["#5a55b8", "#201b52", "#0f0c2c"], { ink: 9, lamp: [[hx + s * d * .36, hy + d * .02, d * .36, "#a9a2ff", .8]] });
    for (const s of [-1, 0, 1]) tuft(b, hx + s * d * .34, hy - d * .72, 90 - s * 20, d * .62, d * .32, hair.slice(1), s || 1, { ink: 6 }); return b; };
  const leftLeg = leg(-150, 250, -262, 470, -232, 676, 130, 1), rightLeg = leg(170, 240, 250, 420, 196, 566, 98, -1);
  // Kopf
  const head = new Sheet(110, 330, 890, 1290, 1.1);
  both((s) => { paper(head, spline(L([[s * 100, -150], [s * 168, -262], [s * 292, -340], [s * 288, -220], [s * 222, -96]]), 12, true), ["#ff9a2c", "#b8281c", "#5a1020"], { ink: 11 }); paper(head, spline(L([[s * 150, -160], [s * 188, -238], [s * 262, -300], [s * 252, -210], [s * 204, -130]]), 10, true), ["#ffd0b0", "#ff6a5a"], { ink: 6, lamp: [[...O(s * 205, -205), 60]] }); });
  both((s) => { for (const [x, y, w, l, d] of [[170, -30, 8, 150, 78], [184, 60, 28, 150, 80], [160, 150, 48, 140, 78]]) tuft(head, ...O(s * x, y), s > 0 ? w - 5 : 175 - w, l, d, hair, -s); });
  for (const [x, w, l] of [[-120, 112, 120], [120, 58, 120], [-70, 102, 150], [70, 68, 150], [0, 86, 170]]) tuft(head, ...O(x, 300), w, l, 74, hair, x < 0 ? 1 : -1);
  paper(head, spline(L([[0, -210], [104, -186], [186, -80], [206, 50], [168, 190], [110, 300], [0, 336], [-110, 300], [-168, 190], [-206, 50], [-186, -80], [-104, -186]]), 14, true), ["#8a1a1c", "#e8501e", "#ff9a34", "#e0481e"], { ink: 12, deep: "#7a0f1c", lamp: [[...O(0, 60), 210, "#ffd860", .9], [...O(-120, 60), 90, "#ffe99a", .8], [...O(120, 60), 90, "#ffe99a", .8]] });
  for (const [x, w, l] of [[-84, -118, 130], [84, -62, 130], [-44, -102, 150], [44, -78, 150], [0, -90, 175]]) tuft(head, ...O(x, -120), w - 5, l, 70, hair, x < 0 ? 1 : -1);
  // Maul, Zunge, Zähne
  paper(head, spline(L([[-138, 214], [0, 196], [138, 214], [112, 300], [0, 330], [-112, 300]]), 12, true), ["#3a0616", "#7a0c22"], { ink: 11 });
  paper(head, spline(L([[-66, 272], [0, 250], [66, 272], [50, 322], [0, 336], [-50, 322]]), 10, true), ["#ff8aa0", "#e8304e"], { ink: 7, lamp: [[...O(0, 290), 46]] });
  for (const x of [-88, -52, 52, 88]) paper(head, L([[x - 15, 312 - Math.abs(x) * .14], [x, 268 - Math.abs(x) * .1], [x + 15, 312 - Math.abs(x) * .14]]), ["#fffbe6", "#ffd98a"], { ink: 5 });
  // Rüssel
  paper(head, spline(L([[-58, 10], [0, -8], [58, 10], [92, 96], [124, 168], [0, 210], [-124, 168], [-92, 96]]), 12, true), ["#d8401e", "#ff8a34", "#ffb95a"], { ink: 10, lamp: [[...O(0, 100), 96]] });
  for (const [y, d, w] of [[34, 48, 15], [66, 62, 17], [98, 76, 18]]) head.stroke(L([[-d, y - 12], [-d * .4, y + 8], [0, y - 4], [d * .4, y + 8], [d, y - 12]]), [2, w, w * .7, w, 2], INK);
  // Augen: Gold, darum rote Schminke wie beim Kabuki
  both((s) => { paper(head, spline(L([[s * 46, 20], [s * 96, -52], [s * 178, -86], [s * 196, -34], [s * 150, 30], [s * 92, 44]]), 10, true), ["#ff1430", "#c4001e"], { ink: 0 });
    paper(head, spline(L([[s * 56, 14], [s * 98, -34], [s * 158, -44], [s * 148, 6], [s * 100, 28]]), 10, true), ["#fffbd0", "#ffd23c", "#ff9a1c"], { ink: 9, lamp: [[...O(s * 100, -4), 50]] });
    head.fill(L(circle(s * 102, -8, 21)), INK); head.fill(L(circle(s * 102 - 7, -16, 7)), "#ffffff"); head.stroke(L([[s * 34, 26], [s * 88, -44], [s * 164, -82], [s * 214, -132]]), [8, 34, 30, 2], INK);
    head.stroke(L([[s * 70, 46], [s * 118, 52], [s * 172, 22]]), [2, 12, 2], INK); });
  const nose = new Sheet(340, 860, 680, 1090, 1.2); paper(nose, spline(L([[-132, 166], [-80, 108], [0, 92], [80, 108], [132, 166], [104, 228], [0, 250], [-104, 228]]), 12, true), ["#ffc9a0", "#ff8a70", "#e8485a"], { ink: 11, lamp: [[...O(0, 170), 90, "#fff3d0", .9]] });
  both((s) => { nose.fill(spline(L([[s * 26, 168], [s * 48, 138], [s * 78, 158], [s * 74, 198], [s * 44, 206]]), 9, true), INK); nose.stroke(L([[s * 90, 150], [s * 100, 180], [s * 80, 214]]), [2, 9, 2], "#fff3d0", .9); }); nose.stroke(L([[0, 124], [0, 178], [0, 230]]), [2, 9, 2], INK);
  const tusks = [-1, 1].map((s) => { const p = L([[s * 104, 268], [s * 186, 268], [s * 244, 190], [s * 236, 60]]), b = new Sheet(Math.min(...p.map((q) => q[0])) - 60, Math.min(...p.map((q) => q[1])) - 40, Math.max(...p.map((q) => q[0])) + 60, Math.max(...p.map((q) => q[1])) + 60, 1.1); paper(b, tube(p, [66, 74, 54, 0], 14), ["#fffdf0", "#ffe6a8", "#ffb95a"], { ink: 10, lamp: [[...p[1], 60]] }); b.stroke(L([[s * 120, 284], [s * 196, 276], [s * 246, 200]]), [2, 9, 2], "#d9792a", .8); return b; });
  const front = new Sheet(-190, 1010, 500, 1760, .9); clover(front, [[-120, 1730], [-70, 1420], [90, 1220], [330, 1180]], 11, 5);
  const front2 = new Sheet(640, 1000, 1180, 1760, .9); clover(front2, [[1100, 1730], [1090, 1420], [960, 1220], [760, 1130]], 10, 6);
  const stones = [], r = random(12); for (let i = 0; i < 9; i++) { const g = 26 + r() * 40, x = [90, 850, 430, 700, 40, 930, 600, 90, 800][i], y = [1010, 960, 1610, 1500, 1290, 1180, 1590, 1640, 1610][i], b = new Sheet(x - g * 1.4, y - g * 1.4, x + g * 1.4, y + g * 1.4, 1), n = 7; paper(b, Array.from({ length: n }, (_, k) => { const a = k / n * 6.283, q = g * (.7 + r() * .4); return [x + Math.cos(a) * q, y + Math.sin(a) * q]; }), ["#ffc46a", "#a8481e", "#5a1a14"], { ink: 8 }); stones.push(b.item(.18 + r() * .30, { rise: true, glow: .4, free: true })); }
  const bk = yield* head.bulge(80), bn = yield* nose.bulge(50), br = yield* spine.bulge(60);
  yield [
    rays.item(-.60, { glow: .55, cast: false }), back.item((x, y) => -.30, { glow: .5 }), dust.item((x, y) => -.24 + .14 * smooth(1350, 1700, y), { glow: .5 }), frame("#171030", [[488, 40, 420, "#ff8a2c"], [30, 700, 340, "#ff7a2c"], [946, 700, 340, "#ff7a2c"], [260, 1580, 330, "#ffb45a"]]),
    spine.item((x, y) => .02 + .10 * br(x, y), { rise: true, glow: .46, free: true }), rightLeg.item((x, y) => .10 + .10 * smooth(1050, 1400, y), { rise: true, glow: .48, free: true }), leftLeg.item((x, y) => .08 + .36 * smooth(1000, 1480, y), { rise: true, glow: .5, free: true }),
    front.item((x, y) => .12 + .14 * smooth(1700, 1200, y), { rise: true, glow: .5, free: true }), front2.item((x, y) => .10 + .12 * smooth(1700, 1200, y), { rise: true, glow: .5, free: true }),
    head.item((x, y) => .16 + .20 * bk(x, y) + .06 * smooth(700, 960, y), { rise: true, glow: .5, free: true }), ...tusks.map((b, i) => b.item((x, y) => .34 + .22 * smooth(1050, 840, y), { rise: true, glow: .55, free: true })), nose.item((x, y) => .44 + .07 * bn(x, y), { rise: true, glow: .52, free: true }), ...stones ];
  return LOOK;
}

function blossom(b, x, y, r, w = 0, red = 0) {
  for (let i = 0; i < 5; i++) { const a = w + i * 72, q = spline(turned([[r * .10, 0], [r * .42, -r * .38], [r * .84, -r * .40], [r * 1.02, -r * .16], [r * .88, 0], [r * 1.02, r * .16], [r * .84, r * .40], [r * .42, r * .38]], a, [x, y]), 7, true); paper(b, q, red ? ["#fff0d0", "#ff9ac0", "#ff2f86"] : ["#fff6dc", "#ffe0ee", "#ff7ab8"], { ri: a, ink: Math.max(4, r * .075), deep: null }); b.line(turned([[r * .3, 0], [r * .72, 0]], a, [x, y]), Math.max(2, r * .025), "#d81b72", .7); }
  b.glow(x, y, r * .55, [[0, "#fff6b0", .95], [.5, "#ffd23c", .5], [1, "#ffd23c", 0]]);
  for (let i = 0; i < 10; i++) { const [p, q] = turned([[r * .10, 0], [r * (.34 + (i % 2) * .10), 0]], w + 18 + i * 36, [x, y]); b.line([p, q], Math.max(2.5, r * .03), "#b5124e"); b.fill(circle(...q, r * .045, r * .045, 12), INK); }
}

// ---- Bausteine für alle Monate
// Ein einzelnes Stück, das frei vor der Karte steht. draw(b) malt es um x, y; r: halbe Größe · dish: wie weit sich sein Rand zum Auge wölbt
const single = (draw, x, y, r, z, { dish = .10, fine = 24, k = Math.min(1.4, 300 / r), glow = .5, ...more } = {}) => {
  const b = new Sheet(x - r, y - r, x + r, y + r, k); draw(b, x, y);
  return b.item((p, q) => z + dish * Math.pow(Math.hypot(p - x, q - y) / r, 2) * r / 150, { rise: true, glow, free: true, fine, ...more });
};
// Dreht ein Teil um einen Punkt (in Zeichenmaßen): hängt daran, flattert oder nickt
function turnAbout(it, [x, y], z, rz = 0, rx = 0, ry = 0, s = 1) {
  const [a, b] = ort(x, y), m = place([0, 0, 0], s, rz, rx, ry); // Punkt bleibt, wo er ist
  for (let i = 0; i < 3; i++) m[i * 4 + 3] = [a, b, z][i] - m[i * 4] * a - m[i * 4 + 1] * b - m[i * 4 + 2] * z;
  it.rows.set(m); it.changed = true;
}
// Hängt an seinem Aufhängepunkt und pendelt, von selbst ein wenig und nach jedem Neigen
const hanging = (it, at, z, phase = 0, much = 1) => ({ ...it, move: (i, v) => turnAbout(i, at, z, (.030 * Math.sin(v.time * 1.1 + phase) + v.swing[0] * .55) * much, (.025 * Math.sin(v.time * .9 + phase * 2) + v.swing[1] * .5) * much, 0) });
// Wächst aus dem Kasten heraus: An den genannten Seiten beginnt ein Teil hinter dem Rahmen, erst ab der Stelle dort steht es ganz vorn. So endet nichts abgeschnitten in der Luft
const grown = (z, { left, right, low, top }) => (x, y) => mix(-.16, typeof z === "function" ? z(x, y) : z, (left ? smooth(30, left, x) : 1) * (right ? smooth(946, right, x) : 1) * (low ? smooth(1570, low, y) : 1) * (top ? smooth(30, top, y) : 1));
// Fallende Blütenblätter, Blätter oder Funken: outline(g) → Umriss in der Größe g
function* falling(n, seed, outline, c, { from = [40, 160], to = [940, 1540], z = [.10, .60], size = [26, 50], ink = 5 } = {}) {
  const r = random(seed);
  for (let i = 0; i < n; i++) { const x = mix(from[0], to[0], r()), y = mix(from[1], to[1], r()), g = mix(...size, r()), w = r() * 360, d = mix(...z, r()), b = new Sheet(x - g * 1.35, y - g * 1.35, x + g * 1.35, y + g * 1.35, 1.2), p = turned(outline(g), w, [x, y]);
    paper(b, p, c, { ink, ri: w }); yield b.item((p, q) => d + (p - x) * (q - y) / g / g * .02, { rise: true, glow: .5, free: true, fine: 6 }); }
}
const cherryPetal = (g) => spline([[-g, 0], [-g * .3, -g * .62], [g * .7, -g * .52], [g * .95, -g * .16], [g * .72, 0], [g * .95, g * .16], [g * .7, g * .52], [-g * .3, g * .62]], 6, true), roundPetal = (g) => circle(0, 0, g, g * .78, 24), longPetal = (g) => spline([[-g, 0], [-g * .2, -g * .34], [g * .8, -g * .22], [g, 0], [g * .8, g * .22], [-g * .2, g * .34]], 6, true);
// Äste: erst alle Umrisse, dann Holz und Licht, so wachsen sie ineinander. list: je [Punkte, Breiten]
function boughs(b, list, [dark, wood, bright] = ["#7a2a6a", "#e8587a", "#ffd08a"], ink = 18) {
  for (const [p, w] of list) b.stroke(p, w.map((k) => k + ink), INK);
  for (const [p, w] of list) { b.stroke(p, w, dark); b.stroke(p.map(([x, y]) => [x - 6, y - 8]), w.map((k) => k * .55), wood); b.stroke(p.map(([x, y]) => [x - 10, y - 12]), w.map((k) => k * .22), bright); }
}
// Wasser: Wellenkämme übereinander
function waves(b, y0, rows, c, foam = "#eafcff", seed = 1) {
  for (let j = 0; j < rows; j++) { const y = y0 + j * 78, n = 6, step = 1500 / n, off = j % 2 ? 0 : step / 2, p = [[-280, y + 300]];
    for (let i = 0; i <= n; i++) { const x = -280 + i * step - off; p.push(...turned([[0, 30], [step * .22, 8], [step * .40, -38], [step * .60, -52], [step * .74, -26], [step * .66, -8], [step * .82, 14]], 0, [x, y])); }
    p.push([1400, y + 300]); const q = spline(p, 6); paper(b, q, c, { ink: 9 });
    for (let i = 0; i <= n; i++) { const x = -280 + i * step - off; b.stroke(turned([[step * .20, 24], [step * .42, -12], [step * .60, -30], [step * .68, -18]], 0, [x, y]), [2, 13, 10, 3], foam, .95); b.stroke(turned([[step * .30, 50], [step * .52, 20], [step * .70, 22], [step * .92, 46]], 0, [x, y]), [2, 8, 8, 2], foam, .5); } }
}
// Hintergrund, Kasten und Rahmen in der richtigen Reihenfolge. far: was tief im Kasten steht · bank: was unten davor liegt
function* stage({ sky, seed = 3, spark, light, far, farZ = (x, y) => -.34 + .10 * smooth(400, 1500, y), bank, lights, rim = "#17122b" }) {
  yield night(...sky, seed, spark);
  if (light) yield halo(light[0], light[1], light[2], light[3], -.56, light[4] || .7);
  if (far) { const b = new Sheet(-200, -160, 1176, 1760, .85); far(b); yield b.item(farZ, { glow: .5 }); }
  if (bank) { const b = new Sheet(-230, 900, 1206, 1860, .75); bank(b); yield b.item((x, y) => -.24 + .12 * smooth(1300, 1700, y), { glow: .5 }); }
  yield frame(rim, lights);
}

// ---- Das Band: ein langer Streifen im Raum, der tief im Bild beginnt, vor der Karte hinunterläuft und unten nach vorn ausschwingt. Er lebt: Wellen laufen ihn entlang
const COURSES = {
  loop: [[.30, .10, -.56], [.27, .40, -.50], [.20, .62, -.34], [.13, .69, -.10], [.06, .67, .14], [.02, .52, .30], [-.01, .30, .27], [-.03, .06, .17], [-.04, -.18, .16], [-.03, -.42, .25], [.02, -.64, .42], [.08, -.76, .58], [.15, -.72, .70], [.20, -.56, .68], [.22, -.44, .58]],
  fall: [[.34, .50, -.58], [.22, .66, -.44], [.06, .72, -.20], [-.08, .68, .06], [-.13, .54, .24], [-.10, .34, .26], [-.02, .12, .17], [.05, -.10, .13], [.06, -.32, .20], [-.02, -.54, .34], [-.14, -.70, .50], [-.25, -.74, .62], [-.31, -.64, .66], [-.31, -.50, .60]],
  serpent: [[-.30, -.02, -.58], [-.30, .30, -.48], [-.24, .58, -.30], [-.14, .70, -.06], [-.02, .68, .16], [.07, .52, .28], [.10, .30, .25], [.08, .08, .15], [.02, -.14, .13], [-.03, -.36, .20], [-.03, -.56, .34], [.05, -.70, .50], [.16, -.72, .62], [.25, -.60, .66], [.28, -.46, .58]],
};
function ribbon({ poem, blue = false, course = "loop", mirror = false, seed = 5 } = {}) {
  const [dark, light] = blue ? ["#1a1fa0", "#3f6cff"] : ["#d40a1c", "#ff3a26"], long0 = 2560, q = document.createElement("canvas"); q.width = long0; q.height = 256; const b = new Sheet(0, 0, 256, long0), g = b.g, r = random(seed);
  b.fill([[0, 0], [256, 0], [256, long0], [0, long0]], [dark, light, dark], { ri: 0 });
  for (let i = 0; i < 110; i++) { const s = 8 + r() * 10; b.fill(turned([[-s / 2, -s / 2], [s / 2, -s / 2], [s / 2, s / 2], [-s / 2, s / 2]], r() * 90, [30 + r() * 196, r() * long0]), r() > .3 ? "#ffd25a" : "#ffefb8"); }
  for (const [x, w, c] of [[0, 13, INK], [243, 13, INK], [18, 8, "#ffcf5a"], [230, 8, "#ffcf5a"]]) b.fill([[x, 0], [x + w, 0], [x + w, long0], [x, long0]], c);
  b.fill([[0, long0 - 14], [256, long0 - 14], [256, long0], [0, long0]], INK);
  if (poem) { const h = poem === "miyoshino" ? 840 : 930, z = lettering(poem, 128, 1320, h, 176); for (const { points, widths } of z) b.brush(points, widths.map((w) => w + 20), "#ffe6a0"); for (const { points, widths } of z) b.brush(points, widths.map((w) => w + 3), INK); }
  { const o = q.getContext("2d"); o.transform(0, 1, 1, 0, 0, 0); o.drawImage(b.canvas, 0, 0); b.canvas.width = 0; } // u läuft entlang des Bands
  const m = mirror ? -1 : 1, points = COURSES[course], along = (t) => { const q = t * (points.length - 1), i = Math.min(Math.floor(q), points.length - 2), u = q - i, at = (k) => points[clamp(k, 0, points.length - 1)], [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; return [0, 1, 2].map((k) => .5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u ** 3) * (k ? 1 : m)); };
  const N = 110, lengths = [0]; { let a = along(0); for (let i = 1; i <= 400; i++) { const b = along(i / 400); lengths.push(lengths[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])); a = b; } }
  const whole = lengths[400], spots = Array.from({ length: N + 1 }, (_, k) => { const s = k / N * whole, i = lengths.findIndex((l) => l >= s); return i < 1 ? 0 : (i - 1 + (s - lengths[i - 1]) / (lengths[i] - lengths[i - 1])) / 400; });
  // Ein Band biegt sich nur quer zu seiner Breite: Es läuft in Wellen auf das Auge zu und wieder weg, seine Breite bleibt fast gleich gerichtet
  const shape = (time, sw) => { const row = spots.map((t, i) => { const s = i / N, p = along(t), loose = smooth(.40, 1, s); p[2] += Math.sin(s * 17 - time * 2.0) * (.006 + .022 * loose); p[0] += Math.sin(s * 8 - time * 1.5) * .018 * loose + sw[0] * .12 * loose; p[1] += sw[1] * .05 * loose;
    const w = m * (.20 + .10 * Math.sin(s * 7 + .4) + .06 * Math.sin(s * 9 - time * 1.3) * loose), n = .18 * Math.sin(s * 13 + 1 - time * .9); return [p, [Math.cos(w), -Math.sin(w), n]]; }); return (u, v) => { const [p, q] = row[Math.round(u * N)], w = (v - .5) * .225; return [p[0] + q[0] * w, p[1] + q[1] * w, p[2] + q[2] * w]; }; };
  return { mesh: grid(N, 6, shape(0, [0, 0])), canvas: q, glow: .30, gloss: .22, solid: true, rise: true, move(i, v) { regrid(i.mesh, N, 6, shape(v.time, v.swing)); } };
}

// ---- Januar: Kiefer
const PINESKY = ["#07061c", "#0f2350", "#0c4a58"], PINELIGHTS = [[60, 430, 330, "#ffb45a"], [916, 1100, 330, "#7fe08a"], [230, 1590, 360, "#ffcf5a"], [900, 60, 300, "#ffb45a"]], BARK = ["#3a1a2a", "#b0562c", "#ffc07a"];
const sun = (b, x, y, r) => { paper(b, circle(x, y, r), ["#ff2a1e", "#ff4a1c", "#ff8a1e"], { ink: 12, deep: "#c4001e", lamp: [[x - r * .2, y - r * .25, r * .8, "#ffd23c", .9]] }); };
const pines = (b, list) => { for (const [x, y, r, w = 0] of list) pine(b, x, y, r, w); };
const needles = (list, z) => list.map(([x, y, r, w = 0, d = z]) => single((b) => pine(b, x, y + r * .4, r, w), x, y, r * 1.12, d, { dish: .06 }));
function* pineRibbon() {
  yield* stage({ sky: PINESKY, light: [300, 430, 760, "#ff7a2c", .5], seed: 14, lights: PINELIGHTS,
    far: (b) => { boughs(b, [[[[1130, 1500], [980, 1120], [960, 760], [800, 480], [520, 330]], [170, 120, 96, 66, 20]], [[[960, 900], [700, 820], [470, 860]], [66, 44, 14]], [[[900, 600], [980, 380], [900, 190]], [60, 36, 12]]], BARK); pines(b, [[930, 200, 150, -10], [640, 330, 140, -8], [440, 390, 118, -18], [1010, 420, 140, 12], [700, 830, 130, 0], [430, 900, 116, -10], [880, 720, 118, 6]]); },
    bank: (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1640, 180, -1, .7], [520, 1650, 180, 1, .66], [820, 1640, 190, -1, .7], [1110, 1620, 190, 1, .7]], ["#ffe0a0", "#ff9a3c", "#c8402c"], "#8a1e2c") });
  yield ribbon({ poem: "akayoroshi", course: "loop" });
  yield needles([[150, 230, 165, -14], [856, 980, 170, 14, .16], [120, 1180, 190, -10, .22], [330, 1450, 150, -6, .34], [900, 1400, 190, 10, .30]], .12);
}
function* pineTree() { // ein alter Stamm, der sich aus dem Bild windet
  yield* stage({ sky: ["#1a0730", "#5a1450", "#b0382c"], light: [480, 640, 760, "#ff8a2c", .7], seed: 15, lights: PINELIGHTS,
    far: (b) => { clouds(b, [[700, 560, 170, -1, .75], [900, 510, 200, 1, .75], [500, 640, 130, 1, .75]], ["#fff0b0", "#ff9a4a", "#c83a5a"], "#8a1e4a"); pines(b, [[120, 420, 160, -8], [860, 940, 150, 8]]); },
    bank: (b) => clouds(b, [[-60, 1600, 200, 1, .7], [240, 1640, 180, -1, .7], [540, 1650, 190, 1, .66], [840, 1640, 190, -1, .7], [1110, 1600, 200, 1, .7]], ["#ffe9ac", "#ffa94a", "#c85a26"], "#8a2c12") });
  const b = new Sheet(-60, 90, 1036, 1760, .95), p = [[700, 1720], [560, 1500], [330, 1330], [300, 1110], [520, 960], [640, 790], [520, 590], [330, 470], [300, 300]], w = [300, 220, 176, 156, 150, 130, 104, 74, 30];
  boughs(b, [[p, w], [[[520, 960], [760, 1010], [900, 960]], [96, 60, 16]], [[[560, 640], [760, 600], [850, 480]], [84, 54, 14]], [[[330, 1180], [170, 1080], [110, 960]], [84, 50, 14]]], BARK, 20);
  { const q = spline(p, 9); for (let i = 3; i < q.length - 6; i += 3) { const [x, y] = q[i], t = i / q.length, d = mix(80, 22, t); for (const [k, m] of [[-.5, 1], [.4, -1]]) b.line(spline(turned([[-d * .3, 0], [0, -d * .22 * m], [d * .3, 0], [0, d * .24 * m]], 60, [x + k * d, y + k * d * .4]), 6, true), 5, INK, .8, true); } }
  const f = yield* b.bulge(80); yield b.item(grown((x, y) => .10 + .07 * f(x, y), { low: 1330 }), { rise: true, glow: .46, fine: 96 });
  yield needles([[300, 300, 190, -6], [860, 480, 170, 8, .16], [560, 470, 140, 0, .20], [110, 940, 170, -10, .18], [890, 920, 170, 10, .20], [660, 1010, 130, 0, .24], [120, 1420, 170, -8, .30], [900, 1440, 200, 10, .36]], .14);
}
function* pineSea() { // Zweige über der Brandung
  yield* stage({ sky: ["#050a2a", "#0c3a7a", "#1f8fb0"], light: [488, 900, 700, "#7fe0ff", .45], seed: 16, spark: "#bfe8ff", lights: [[60, 430, 330, "#8fe05a"], [916, 1300, 330, "#8fe8ff"], [230, 1590, 360, "#8fe8ff"]],
    far: (b) => { for (const [x, y, r] of [[250, 300, 120], [430, 240, 90], [120, 360, 90]]) paper(b, circle(x, y, r, r * .3), ["#3a6ad0", "#1a3a9a"], { ink: 7 }); paper(b, spline([[560, 1240], [600, 1010], [690, 820], [800, 760], [900, 860], [980, 1050], [1060, 1240]], 10, true), ["#7a6ad8", "#3a2a8a", "#1a1450"], { ink: 11, lamp: [[760, 960, 150, "#a9a0ff", .5]] }); pines(b, [[760, 800, 130, -6], [900, 900, 110, 8]]); waves(b, 1130, 4, ["#6fe0f0", "#1f7ac8", "#122a8a"]); } });
  const b = new Sheet(-80, 960, 1056, 1720, .95), big = spline([[-80, 1720], [-80, 1420], [20, 1220], [170, 1090], [350, 1040], [520, 1090], [610, 1210], [585, 1330], [525, 1262], [440, 1228], [372, 1270], [380, 1370], [500, 1470], [690, 1500], [880, 1450], [1056, 1370], [1056, 1720]], 12, true);
  paper(b, big, ["#8ff0ff", "#2f9ae8", "#173aa0"], { ink: 12, ri: 70, lamp: [[250, 1330, 260, "#c8fbff", .55]] });
  b.within(big, () => { for (let i = 0; i < 6; i++) { const k = i * 34; b.stroke([[-60 + k * .6, 1640], [40 + k, 1360 + k * .6], [190 + k * .8, 1190 + k], [350 + k * .3, 1130 + k * .9], [470 + k * .2, 1160 + k * .6]], [6, 16, 15, 10, 2], i % 2 ? "#e8fdff" : "#123a9a", .85); b.stroke([[520 + k * 1.4, 1560 + k * .4], [720 + k, 1550 + k * .5], [900 + k * .5, 1500 + k * .8], [1050, 1430 + k]], [3, 13, 13, 3], i % 2 ? "#e8fdff" : "#123a9a", .75); } });
  { const crest = spline([[20, 1220], [170, 1090], [350, 1040], [520, 1090], [610, 1210], [590, 1320]], 8), g = random(5); const list = crest.map(([x, y], i) => [x, y, (24 + 34 * Math.sin(Math.PI * Math.pow(i / crest.length, 1.4))) * (.8 + g() * .4)]).concat([[566, 1360, 22], [548, 1300, 26], [660, 1300, 18], [690, 1210, 24], [640, 1130, 16]]); for (const [x, y, q] of list) b.line(circle(x, y, q, q, 30), 13, INK, 1, true); for (const [x, y, q] of list) b.fill(circle(x, y, q, q, 30), ["#ffffff", "#c8f4ff"]); }
  yield b.item(grown((x, y) => .12 + .26 * smooth(200, 620, x) * smooth(1520, 1200, y), { left: 260, right: 760, low: 1440 }), { rise: true, glow: .5, fine: 96 });
  const c = new Sheet(-190, 60, 700, 960, .95); boughs(c, [[[[-160, 420], [80, 400], [330, 470], [560, 640]], [110, 84, 60, 18]], [[[160, 410], [230, 260], [360, 200]], [54, 34, 12]], [[[260, 450], [200, 620], [240, 760]], [54, 34, 12]]], BARK); yield c.item(grown((x) => .06 + .10 * smooth(200, 600, x), { left: 170 }), { rise: true, glow: .48 });
  yield needles([[90, 330, 150, -10, .10], [370, 180, 160, 6], [230, 520, 140, 0, .16], [250, 760, 160, 4, .20], [590, 640, 190, 10, .30], [450, 420, 130, 4, .20]], .16);
  yield* falling(9, 4, (g) => circle(0, 0, g * .5, g * .5, 20), ["#ffffff", "#bff4ff", "#5ac8ff"], { from: [460, 960], to: [880, 1300], z: [.2, .55], size: [22, 46] });
}

// ---- Februar: Pflaume und Buschsänger
const PLUMSKY = ["#06142a", "#0c3a4a", "#0a6a5a"], PLUMLIGHTS = [[130, 60, 330, "#ff8a7a"], [60, 1100, 300, "#ffcf5a"], [820, 1580, 380, "#ff5a4a"], [930, 260, 260, "#7fe0b0"]], PLUMWOOD = ["#2a1430", "#8a3a4a", "#ffb08a"];
function plum(b, x, y, r, w = 0) { // fünf runde Blätter, immer rot
  for (let i = 0; i < 5; i++) { const a = w + i * 72, [q] = turned([[r * .56, 0]], a, [x, y]); paper(b, circle(...q, r * .43, r * .41, 40), ["#ff8a5a", "#ff2a3a", "#c4001e"], { ri: a, ink: Math.max(4, r * .075) }); b.glow(...q, r * .3, [[0, "#ffb08a", .5], [1, "#ffb08a", 0]]); }
  b.glow(x, y, r * .5, [[0, "#fff6b0", .95], [.5, "#ffd23c", .6], [1, "#ffd23c", 0]]);
  for (let i = 0; i < 9; i++) { const [p, q] = turned([[r * .08, 0], [r * (.36 + (i % 2) * .10), 0]], w + 10 + i * 40, [x, y]); b.line([p, q], Math.max(3, r * .034), "#fff0c0"); b.fill(circle(...q, r * .055, r * .055, 12), "#ffe27a", { edge: INK, b: Math.max(1.5, r * .016) }); }
  b.fill(circle(x, y, r * .11, r * .11, 20), "#ffe27a", { edge: INK, b: Math.max(2, r * .03) });
}
const plumBud = (b, x, y, r) => paper(b, circle(x, y, r, r, 30), ["#ff8a6a", "#e8142e"], { ink: 6 });
const plumSet = (b, list, seed) => { const r = random(seed); for (const [x, y, g] of list) g < 40 ? plumBud(b, x, y, g) : plum(b, x, y, g, r() * 72); };
const plums = (list) => list.map(([x, y, g, z, w = 12]) => single((b) => plum(b, x, y, g, w), x, y, g * 1.12, z, { dish: .09 }));
const plumFall = (n, seed) => falling(n, seed, roundPetal, ["#ff9a7a", "#ff3a4a", "#c4001e"], { size: [20, 38] });
const PLUMTREE = [[[[-80, 1560], [120, 1220], [210, 900], [420, 640], [700, 520], [930, 260]], [180, 140, 110, 82, 52, 14]], [[[210, 960], [120, 640], [220, 380], [180, 190]], [90, 62, 38, 12]], [[[430, 640], [470, 400], [620, 230]], [60, 38, 12]], [[[620, 550], [800, 700], [960, 720]], [50, 32, 10]]];
const PLUMFLOWERS = [[190, 220, 84], [300, 340, 70], [130, 470, 88], [620, 240, 84], [500, 380, 74], [700, 420, 92], [900, 300, 88], [820, 200, 30], [860, 660, 84], [960, 760, 70], [330, 640, 78], [170, 700, 70], [560, 560, 74], [420, 230, 26], [760, 560, 28], [60, 340, 28]];
const plumBank = (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#ffe6b0", "#f0a03c", "#b8442c"], "#7a1e2a");
function* warbler() { // flattert einem singend entgegen
  yield* stage({ sky: PLUMSKY, spark: "#ffd07a", light: [488, 760, 760, "#ffe05a", .8], lights: PLUMLIGHTS, bank: plumBank, far: (b) => { boughs(b, PLUMTREE, PLUMWOOD); plumSet(b, PLUMFLOWERS, 5); } });
  const G = [[0, "#1f7a3a"], [.5, "#8fd04a"], [1, "#f0ff9a"]], D = [[0, "#0f4a4a"], [.5, "#1f8a5a"], [1, "#a8e06a"]], arm = [[440, 800], [340, 710], [225, 610], [140, 460]];
  const tail = new Sheet(330, 960, 660, 1420, 1); for (const a of [118, 106, 62, 74, 96, 84]) feather(tail, [492, 1030], a, 330, 66, D, "#d8ff9a"); yield tail.item((x, y) => .04 - .02 * smooth(1000, 1400, y), { rise: true, free: true, glow: .5 });
  for (const m of [0, 488]) { const X = m ? 488 : 0, b = m ? new Sheet(440, 230, 1130, 1110, 1) : new Sheet(-154, 230, 536, 1110, 1); plumage(b, arm, [[8, .25, 1, 112, 238, 290, 280, 80, D, "#d8ff9a"], [9, .1, .97, 104, 226, 190, 190, 74, G, "#1f6a3a"], [8, .05, .9, 100, 220, 110, 100, 60, [[0, "#c8f07a"], [1, "#fbffd0"]], "#4a8a3a"]], { mirror: m, edge: { w: [84, 72, 56, 34, 12], c: ["#e8ff9a", "#7ac04a"], deep: "#1f7a3a" } }); const f = yield* b.bulge(60);
    const it = b.item((x, y) => .06 + .30 * Math.pow(clamp(Math.abs(x - 488) / 560), 1.3) + .03 * f(x, y), { rise: true, free: true, glow: .5 }); yield { ...it, move: (i, v) => turnAbout(i, [488, 800], .06, 0, 0, (m ? -1 : 1) * (.05 + .10 * Math.sin(v.time * 3.2)) + v.swing[0] * .3) }; }
  const b = new Sheet(270, 470, 706, 1190, 1.15);
  for (const s of [-1, 1]) for (const a of [60, 90, 120]) { b.line([[488 + s * 62, 1080], turned([[70, 0]], a, [488 + s * 62, 1090])[0]], 26, INK); b.line([[488 + s * 62, 1080], turned([[66, 0]], a, [488 + s * 62, 1090])[0]], 12, "#ffb05a"); }
  paper(b, spline([[488, 700], [600, 770], [640, 900], [590, 1040], [488, 1090], [386, 1040], [336, 900], [376, 770]], 12, true), ["#fffbe0", "#fff0a0", "#c8e06a"], { ink: 11, deep: "#7ab83a", lamp: [[488, 900, 150]] });
  for (let j = 0; j < 4; j++) for (let i = -2; i <= 2; i++) if (Math.abs(i) < 3 - (j > 2)) b.stroke(turned([[-22, -10], [0, 12], [22, -10]], 0, [488 + i * 56 + (j % 2) * 28 - 14, 850 + j * 52]), [2, 9, 2], "#7a9a2a", .9);
  paper(b, spline([[488, 492], [620, 540], [676, 650], [630, 770], [488, 810], [346, 770], [300, 650], [356, 540]], 12, true), ["#d8f57a", "#7ac83a", "#2f8a3a"], { ink: 12, deep: "#1f7a3a", lamp: [[488, 600, 130, "#fbffc0", .8]] });
  for (const a of [-118, -90, -62]) tuft(b, 488 + (a + 90) * 1.2, 520, a, 78, 40, ["#5ab03a", "#e8ff8a"], a > -90 ? 1 : -1);
  for (const s of [-1, 1]) { paper(b, spline(turned([[s * 40, -40], [s * 110, -64], [s * 156, -20], [s * 130, 44], [s * 60, 34]], 0, [488, 650]), 9, true), ["#fff6b0", "#ffd23c"], { ink: 0 }); b.fill(circle(488 + s * 100, 646, 34), "#ffffff", { edge: INK, b: 8 }); b.fill(circle(488 + s * 94, 650, 21), INK); b.fill(circle(488 + s * 88, 641, 8), "#ffffff"); b.stroke([[488 + s * 36, 622], [488 + s * 100, 580], [488 + s * 178, 600]], [4, 22, 3], INK); }
  yield b.item(((f) => (x, y) => .12 + .20 * f(x, y))(yield* b.bulge(70)), { rise: true, free: true, glow: .5 });
  const s = new Sheet(388, 610, 588, 850, 1.4); // weit offener Schnabel
  paper(s, spline([[488, 632], [552, 700], [540, 770], [488, 824], [436, 770], [424, 700]], 10, true), ["#7a0c22", "#ff3a4a"], { ink: 11 }); paper(s, spline([[488, 736], [520, 770], [488, 806], [456, 770]], 8, true), ["#ff9aa8", "#ff5a6a"], { ink: 5 });
  paper(s, [[488, 626], [560, 706], [488, 690], [416, 706]], ["#ffe27a", "#ff9a2c"], { ink: 9 }); paper(s, [[428, 762], [488, 790], [548, 762], [488, 836]], ["#ffb03c", "#e8702c"], { ink: 9 });
  yield s.item((x, y) => .34 + .12 * Math.max(0, 1 - Math.hypot(x - 488, y - 730) / 110), { rise: true, free: true, glow: .5 });
  yield plums([[90, 1250, 130, .20], [880, 1330, 160, .30, 40], [250, 1490, 110, .36, 20], [60, 200, 110, .16], [900, 170, 120, .20, 50], [640, 1530, 84, .28]]);
  yield* plumFall(9, 7);
}
function* plumRibbon() {
  yield* stage({ sky: PLUMSKY, spark: "#ffd07a", light: [560, 640, 760, "#ffb03c", .55], lights: PLUMLIGHTS, bank: plumBank, far: (b) => { boughs(b, PLUMTREE.map(([p, w]) => [p.map(([x, y]) => [976 - x, y]), w]), PLUMWOOD); plumSet(b, PLUMFLOWERS.map(([x, y, g]) => [976 - x, y, g]), 6); } });
  yield ribbon({ poem: "akayoroshi", course: "fall", seed: 8 });
  yield plums([[850, 200, 120, .16], [900, 1010, 130, .16, 30], [120, 1010, 104, .16], [820, 1370, 170, .30, 50], [140, 1340, 96, .30], [500, 1560, 90, .24], [80, 330, 96, .12, 44]]);
  yield* plumFall(10, 9);
}
function* plumClouds() { // Zweige vor goldenen Wolken
  yield* stage({ sky: ["#050a26", "#0f2a5a", "#0a5a6a"], spark: "#ffe9a0", light: [560, 560, 760, "#ffe05a", .8], lights: PLUMLIGHTS, bank: plumBank, far: (b) => { clouds(b, [[640, 380, 150, -1, .75], [830, 330, 190, 1, .75], [470, 440, 110, 1, .75]], ["#fff6c0", "#ffc04a", "#c8603a"], "#8a2c3a"); clouds(b, [[880, 1010, 130, -1, .7], [1010, 960, 170, 1, .7]], ["#c8fff0", "#4ac0a8", "#1a6a7a"], "#0f4a5a"); } });
  const b = new Sheet(-190, 60, 1100, 1700, .9); boughs(b, [[[[-160, 1480], [140, 1240], [330, 960], [430, 700], [380, 420], [450, 190]], [170, 130, 104, 78, 50, 14]], [[[340, 960], [590, 900], [790, 760], [860, 560]], [84, 62, 42, 12]], [[[420, 640], [220, 560], [100, 400]], [56, 38, 12]], [[[240, 1110], [500, 1160], [720, 1100]], [66, 44, 14]]], PLUMWOOD);
  plumSet(b, [[450, 200, 80], [380, 340, 70], [450, 470, 78], [110, 400, 84], [230, 540, 70], [860, 560, 84], [790, 730, 80], [620, 880, 78], [700, 1080, 82], [500, 1150, 70], [330, 860, 74], [300, 440, 26], [900, 690, 28], [560, 1010, 26]], 11); yield b.item(grown((x) => .06 + .10 * smooth(200, 900, x), { left: 210 }), { rise: true, glow: .5, fine: 96 });
  yield plums([[840, 420, 120, .24, 30], [130, 250, 110, .18], [620, 1290, 150, .30, 10], [170, 1430, 170, .34, 44], [890, 1200, 130, .32, 20], [470, 700, 96, .26]]);
  yield* plumFall(8, 13);
}
function* plumRain() { // ein Strauß, von oben hängend, und Blüten im Fall
  yield* stage({ sky: ["#2a0a2a", "#7a1440", "#c8382c"], spark: "#ffd07a", light: [400, 1000, 760, "#ffb03c", .6], lights: [[130, 60, 330, "#ffcf5a"], [60, 1100, 300, "#ffcf5a"], [820, 1580, 380, "#ffb05a"]], bank: (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#c8fff0", "#4ac0a8", "#1a6a7a"], "#0f4a5a"), far: (b) => { boughs(b, [[[[1090, 160], [820, 260], [560, 230], [260, 320], [60, 260]], [120, 90, 64, 42, 12]], [[[840, 260], [760, 520], [820, 800], [760, 1010]], [74, 50, 34, 10]], [[[520, 240], [440, 470], [480, 660]], [54, 34, 10]]], ["#1a1430", "#5a3a7a", "#c8a0ff"]); plumSet(b, [[80, 270, 80], [260, 330, 88], [420, 230, 70], [600, 240, 84], [460, 460, 78], [490, 650, 70], [760, 480, 84], [820, 700, 76], [760, 1000, 80], [920, 190, 84], [340, 180, 28], [700, 640, 26], [540, 560, 26]], 17); } });
  yield plums([[250, 560, 150, .20, 20], [640, 880, 180, .30, 48], [200, 1080, 130, .32, 8], [860, 340, 130, .20], [820, 1360, 150, .40, 30], [420, 1440, 120, .36, 60], [90, 180, 100, .14], [60, 1440, 96, .28, 30]]);
  yield* plumFall(12, 21);
}

// ---- März: Kirsche
const CHERRYSKY = ["#0a0a30", "#3a1266", "#8a1a5e"], CHERRYLIGHTS = [[130, 60, 360, "#ff8ac0"], [60, 1100, 300, "#ff9ac8"], [820, 1580, 380, "#ff6a3a"], [930, 260, 260, "#ff8ac0"]];
const cherrySet = (b, list, seed) => { const r = random(seed); for (const [x, y, g] of list) blossom(b, x, y, g, r() * 72, r() > .55); };
const cherries = (list) => list.map(([x, y, g, w, red, z]) => single((b) => blossom(b, x, y, g, w, red), x, y, g * 1.12, z));
const cherryFall = (n, seed, opt) => falling(n, seed, cherryPetal, ["#fff3e0", "#ffb0d0", "#ff5a9e"], opt);
const CHERRYTREE = [[[[1090, 1500], [930, 1130], [900, 800], [720, 520], [420, 330], [120, 260]], [170, 130, 104, 74, 46, 16]], [[[905, 850], [1000, 560], [900, 300], [700, 130]], [84, 60, 38, 12]], [[[760, 560], [560, 560], [330, 640], [170, 610]], [56, 42, 28, 8]]];
const CHERRYFLOWERS = [[120, 262, 84], [240, 200, 74], [330, 330, 96], [480, 250, 86], [600, 400, 100], [720, 130, 84], [880, 250, 96], [980, 430, 88], [800, 420, 76], [180, 620, 86], [330, 590, 76], [470, 620, 92], [960, 760, 92], [800, 690, 84], [60, 420, 70]];
const cherryBank = (b) => { clouds(b, [[20, 1390, 170, 1, .75], [250, 1450, 130, -1, .75], [1000, 1420, 170, -1, .75], [780, 1490, 130, 1, .75]], ["#7ae0d8", "#1f8fb0", "#1a4a9a"], "#0f2f7a"); clouds(b, [[-80, 1640, 190, 1, .7], [200, 1640, 190, -1, .7], [520, 1630, 190, 1, .68], [820, 1650, 190, -1, .7], [1110, 1640, 180, 1, .7]], ["#d6fff0", "#5ad0d0", "#2a7ac0"], "#125a9a"); };
function* cherryRibbon() {
  yield* stage({ sky: CHERRYSKY, seed: 9, spark: "#ff9ad0", light: [420, 700, 800, "#ff4a9a", .55], lights: CHERRYLIGHTS, rim: "#1b1030", bank: cherryBank, far: (b) => { boughs(b, CHERRYTREE); cherrySet(b, CHERRYFLOWERS, 21); } });
  yield ribbon({ poem: "miyoshino" });
  yield cherries([[120, 1090, 158, 10, 1, .18], [880, 1010, 108, 30, 0, .14], [860, 1370, 186, 50, 0, .24], [206, 1430, 128, 0, 0, .40], [54, 800, 82, 44, 0, .12], [330, 1590, 80, 20, 1, .22], [60, 150, 128, 12, 1, .16], [916, 640, 74, 12, 0, .10]]);
  yield* cherryFall(12, 31);
}
function* curtain() { // Der Vorhang des Blütenfests, vom Wind aus dem Bild gerissen
  yield* stage({ sky: ["#101040", "#5a1a80", "#e8488a"], seed: 19, spark: "#ffd0e8", light: [500, 560, 800, "#ffd23c", .75], lights: CHERRYLIGHTS, rim: "#1b1030", bank: cherryBank, far: (b) => { boughs(b, [[[[-60, 1300], [150, 960], [230, 640], [430, 420], [720, 330], [980, 200]], [170, 130, 104, 74, 46, 16]], [[[240, 650], [120, 420], [220, 180]], [80, 52, 12]], [[[420, 430], [640, 560], [900, 560]], [56, 40, 10]], [[[200, 800], [480, 800], [700, 900]], [66, 44, 12]]]);
    cherrySet(b, [[210, 180, 92], [120, 330, 84], [80, 520, 76], [330, 300, 88], [450, 160, 84], [480, 420, 96], [640, 260, 90], [780, 380, 84], [900, 220, 100], [620, 560, 84], [820, 560, 96], [960, 440, 80], [330, 560, 84], [420, 780, 92], [600, 860, 84], [740, 760, 76], [220, 760, 80], [900, 760, 88]], 8); } });
  const q = new Sheet(0, 0, 1500, 760, .9), g = q.g, n = 10; q.fill([[0, 0], [1500, 0], [1500, 760], [0, 760]], "#fff6e0"); // Bahnen in Weiß, Rot und Violett
  for (let i = 0; i < n; i++) { const x = i * 150; q.fill([[x, 0], [x + 150, 0], [x + 150, 760], [x, 760]], [["#ff3a4a", "#d40a2a"], ["#fffbe8", "#ffe6b8"], ["#8a4ae8", "#4a1fb0"], ["#fffbe8", "#ffe6b8"]][i % 4]); q.line([[x, 0], [x, 760]], 9, INK); }
  for (let i = 0; i < 5; i++) { const x = 75 + i * 300 + (i > 2 ? 0 : 0), y = 430; q.fill(circle(x + 150, y, 88), "#ffcf4a", { edge: INK, b: 8 }); for (let k = 0; k < 5; k++) { const [p] = turned([[44, 0]], k * 72 - 90, [x + 150, y]); q.fill(circle(...p, 30), "#ff5a8a", { edge: INK, b: 5 }); } q.fill(circle(x + 150, y, 15), "#fff6b0", { edge: INK, b: 4 }); }
  q.fill([[0, 0], [1500, 0], [1500, 96], [0, 96]], ["#241a5a", "#120c34"]); q.fill([[0, 100], [1500, 100], [1500, 116], [0, 116]], "#ffcf4a"); q.fill([[0, 724], [1500, 724], [1500, 760], [0, 760]], "#ffcf4a"); for (const y of [5, 722, 755]) q.line([[0, y], [1500, y]], 10, INK); for (const x of [5, 1495]) q.line([[x, 0], [x, 760]], 11, INK); void g;
  const N = 70, M = 26, form = (time, sw) => (u, v) => { const loose = smooth(.10, 1, u), low = v * v, wave = Math.sin(u * 13 - time * 2.4 + v * 1.4), slow = Math.sin(u * 5.2 - time * 1.5 + .6);
    return [mix(-.62, .56, u) + .05 * low * Math.sin(u * 9 - time * 1.7) * loose, mix(-.16, -.05, u) + .05 * slow * loose - v * mix(.60, .50, u) + .10 * low * smooth(.5, 1, u) + sw[1] * .06 * loose, mix(-.34, .24, smooth(0, .75, u)) + (.045 * wave + .05 * slow) * loose + low * (.10 + .16 * loose) + sw[0] * .10 * loose * low]; };
  { const o = document.createElement("canvas"); o.width = 760; o.height = 1500; const h = o.getContext("2d"); h.transform(0, 1, 1, 0, 0, 0); o.width = 1500; o.height = 760; o.getContext("2d").drawImage(q.canvas, 0, 0, 1500, 760);
    yield { mesh: grid(N, M, form(0, [0, 0]), true), canvas: o, glow: .34, gloss: .16, solid: true, rise: true, move(i, v) { regrid(i.mesh, N, M, form(v.time, v.swing)); } }; }
  for (const [x, y, z, k] of [[640, 1010, .20, 0], [860, 960, .26, 1.4]]) { const b = new Sheet(x - 90, y - 20, x + 90, y + 420, 1.1); b.line([[x, y], [x - 8, y + 130], [x + 6, y + 230]], 26, INK); b.line([[x, y], [x - 8, y + 130], [x + 6, y + 230]], 12, "#ffcf4a"); paper(b, circle(x, y + 16, 34, 34, 30), ["#ff6a7a", "#d40a2a"], { ink: 8 }); paper(b, circle(x + 6, y + 236, 30, 26, 30), ["#ffe27a", "#ff9a2c"], { ink: 8 });
    for (let i = -3; i <= 3; i++) paper(b, tube([[x + 6 + i * 7, y + 252], [x + 6 + i * 13, y + 320], [x + 6 + i * 18, y + 396]], [18, 22, 12], 8), ["#ff4a5a", "#c4001e"], { ink: 5 }); yield hanging(b.item(z + .14, { rise: true, free: true, glow: .5 }), [x, y], z + .14, k, 1.6); }
  yield cherries([[140, 940, 150, 20, 1, .20], [70, 190, 130, 10, 0, .16], [900, 260, 140, 40, 1, .20], [880, 1420, 120, 0, 0, .44], [150, 1470, 150, 50, 0, .34], [540, 640, 100, 30, 0, .16]]);
  yield* cherryFall(12, 5);
}
function* cherryTree() { // Der Stamm wächst aus dem Kasten, die Krone füllt das Bild
  yield* stage({ sky: ["#0c1450", "#2a3ab0", "#e85a9a"], seed: 23, spark: "#ffd0e8", light: [500, 1180, 760, "#ffb0d8", .6], lights: CHERRYLIGHTS, rim: "#1b1030", bank: cherryBank, far: (b) => { boughs(b, [[[[500, 1000], [300, 760], [160, 480], [240, 200]], [90, 62, 38, 10]], [[[520, 1000], [760, 720], [880, 420], [780, 160]], [90, 62, 38, 10]]]); cherrySet(b, [[230, 190, 100], [400, 130, 92], [570, 210, 104], [740, 150, 96], [900, 260, 104], [110, 340, 92], [280, 390, 100], [450, 340, 90], [620, 420, 100], [800, 420, 92], [950, 480, 84], [90, 560, 90], [230, 620, 84], [880, 660, 96]], 14); } });
  const b = new Sheet(60, 420, 940, 1740, .95); boughs(b, [[[[430, 1740], [470, 1500], [540, 1300], [490, 1080], [560, 860], [500, 640]], [260, 190, 150, 126, 90, 30]], [[[500, 1100], [330, 960], [260, 800], [140, 720]], [96, 66, 40, 12]], [[[560, 900], [740, 840], [860, 900]], [80, 54, 14]]]); cherrySet(b, [[150, 720, 84], [280, 800, 76], [860, 900, 84], [500, 640, 88]], 3);
  yield b.item(grown(.10, { low: 1340 }), { rise: true, glow: .48, fine: 90 });
  yield cherries([[180, 260, 170, 20, 0, .20], [480, 420, 190, 44, 1, .30], [800, 300, 170, 10, 0, .24], [860, 640, 140, 34, 1, .20], [140, 560, 130, 8, 1, .18], [330, 700, 120, 60, 0, .24], [660, 640, 130, 20, 0, .26], [180, 960, 110, 30, 0, .20], [890, 1050, 120, 50, 0, .22]]);
  yield* cherryFall(14, 41, { from: [60, 900] });
}
function* cherryRiver() { // Blütenblätter auf nächtlichem Wasser, ein Zweig von oben
  yield* stage({ sky: ["#050a2a", "#1a1a6a", "#0c3a8a"], seed: 29, spark: "#ffd0e8", light: [640, 360, 620, "#ff9ad0", .6], lights: [[130, 60, 360, "#ff8ac0"], [60, 1300, 330, "#8fe8ff"], [820, 1580, 380, "#8fe8ff"], [930, 260, 260, "#ff8ac0"]], rim: "#1b1030", far: (b) => { clouds(b, [[260, 330, 150, 1, .72], [90, 380, 120, -1, .72], [420, 390, 100, -1, .72]], ["#ffd0f0", "#a86ad8", "#3a2a9a"], "#2a1a7a"); waves(b, 1040, 6, ["#6fc8ff", "#2a5ad8", "#1a2a90"]); } });
  const b = new Sheet(300, -190, 1166, 1010, .95); boughs(b, [[[[1130, -60], [930, 130], [860, 360], [660, 560], [430, 640]], [120, 90, 66, 42, 10]], [[[880, 300], [960, 520], [900, 760], [950, 900]], [62, 42, 28, 8]], [[[700, 520], [640, 700], [690, 840]], [44, 28, 8]]]); cherrySet(b, [[440, 640, 80], [560, 600, 72], [690, 830, 80], [950, 890, 84], [930, 640, 72], [820, 200, 84], [960, 330, 76]], 6);
  yield b.item(grown((x) => .10 + .10 * smooth(900, 400, x), { top: 260, right: 830 }), { rise: true, glow: .5, fine: 96 });
  yield cherries([[760, 420, 170, 12, 0, .26], [520, 520, 140, 40, 1, .30], [890, 740, 150, 20, 1, .24], [640, 780, 130, 56, 0, .30], [900, 160, 130, 30, 1, .16], [260, 1180, 150, 10, 0, .22], [700, 1330, 170, 44, 1, .32], [180, 1480, 130, 24, 1, .34]]);
  yield* cherryFall(16, 51, { from: [60, 620] });
}

// ---- April: Glyzinie und Kuckuck
const WISTSKY = ["#120a3a", "#3a1a86", "#7a3ab8"], WISTLIGHTS = [[130, 60, 360, "#b08aff"], [60, 1100, 300, "#8a7aff"], [820, 1580, 380, "#ffb05a"], [930, 260, 260, "#c8a0ff"]];
function raceme(b, x, y, l, w, seed = 1) { // eine Traube: oben offene Blüten, unten Knospen
  const r = random(seed), rows = Math.round(l / (w * .22)), list = []; b.line([[x, y - 20], [x, y + l * .92]], 9, INK);
  for (let j = rows - 1; j >= 0; j--) { const t = j / rows, half = w * .5 * Math.pow(1 - t, .62) * (t < .1 ? .8 : 1), n = Math.max(1, Math.round(half / (w * .088))), g = w * mix(.165, .09, t); for (let i = 0; i < n; i++) { const u = n > 1 ? i / (n - 1) * 2 - 1 : (j % 2 ? .25 : -.25); list.push([x + u * half * .82 + (r() - .5) * w * .04, y + t * l + Math.abs(u) * -w * .05 + (r() - .5) * w * .03, g, t, u]); } }
  for (const [a, c, g, t, u] of list) { const p = spline(turned([[-g * .95, -g * .30], [-g * .45, -g * .92], [0, -g * .62], [g * .45, -g * .92], [g * .95, -g * .30], [g * .55, g * .55], [0, g * .95], [-g * .55, g * .55]], u * -22, [a, c]), 5, true); paper(b, p, t > .72 ? ["#8a5ae8", "#4a1fb0"] : ["#f4e0ff", "#b88aff", "#6a2ae0"], { ink: Math.max(4, g * .16) }); if (t < .72) { b.glow(a, c - g * .2, g * .5, [[0, "#fff6c0", .95], [1, "#fff6c0", 0]]); b.stroke([[a - g * .4, c + g * .22], [a, c + g * .42], [a + g * .4, c + g * .22]], [1, g * .13, 1], "#3a0f9a", .8); } }
}
function wistLeaf(b, p, n = 7, l = 80) { // gefiedertes Blatt
  const k = spline(p, 12); b.stroke(p, [14, 11, 7], INK);
  for (let i = 1; i <= n; i++) { const q = k[Math.floor(i / n * (k.length - 1))], o = k[Math.max(0, Math.floor(i / n * (k.length - 1)) - 4)], a = Math.atan2(q[1] - o[1], q[0] - o[0]) * 180 / Math.PI, g = l * mix(1, .7, i / n); for (const d of i === n ? [0] : [-58, 58]) paper(b, spline(turned([[0, 0], [g * .35, -g * .20], [g * .8, -g * .13], [g, 0], [g * .8, g * .13], [g * .35, g * .20]], a + d, q), 6, true), ["#e6ff8a", "#5ac45a", "#177a4a"], { ri: a + d, ink: 6 }); }
}
const racemes = (list) => list.map(([x, y, l, w, z], i) => { const b = new Sheet(x - w * .75, y - 40, x + w * .75, y + l + w * .2, 1.05); raceme(b, x, y, l, w, i + 3); return hanging(b.item((p, q) => z + .05 * (1 - Math.pow(Math.abs(p - x) / (w * .6), 2)) + .06 * (q - y) / l, { rise: true, free: true, glow: .5, fine: 26 }), [x, y], z, i * 1.7); });
const wistLeaves = (list) => list.map(([p, z, n = 7, l = 80]) => { const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]), b = new Sheet(Math.min(...xs) - l * 1.2, Math.min(...ys) - l * 1.2, Math.max(...xs) + l * 1.2, Math.max(...ys) + l * 1.2, 1); wistLeaf(b, p, n, l); return b.item((x, y) => z + .04 * Math.sin(x / 60), { rise: true, free: true, glow: .5, fine: 20 }); });
const wistFar = (list) => (b) => { boughs(b, [[[[-120, 210], [200, 150], [520, 210], [820, 130], [1100, 190]], [70, 84, 76, 84, 66]], [[[180, 160], [330, 60], [520, 40]], [44, 30, 10]]], ["#3a1a2a", "#a0603a", "#ffc890"]); list.forEach(([x, y, l, w], i) => raceme(b, x, y, l, w, i + 20)); };
const wistFall = (n, seed, opt) => falling(n, seed, roundPetal, ["#f0dcff", "#a87aff", "#6a2ae0"], { size: [16, 32], ...opt });
const wistBank = (b) => clouds(b, [[-60, 1610, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1610, 190, 1, .7]], ["#ffd0f0", "#c87ae8", "#5a2ab0"], "#3a1080");
function* cuckoo() { // stürzt schreiend vor dem Mond herab
  yield* stage({ sky: ["#070a2a", "#1a1a5e", "#5a2a9a"], seed: 33, spark: "#e8d0ff", light: [640, 480, 700, "#ffd23c", .75], lights: WISTLIGHTS, bank: wistBank, farZ: () => -.36, far: (b) => { paper(b, circle(640, 500, 270), ["#fff6c0", "#ffd84a", "#ff9a2c"], { ink: 12, deep: "#ff8a1c", lamp: [[590, 430, 220]] }); wistFar([[90, 170, 640, 170], [890, 160, 560, 160]])(b); } });
  const Q = [[0, "#2a2a6a"], [.45, "#5a6ad0"], [.8, "#b8c8ff"], [1, "#ffffff"]], C = [[0, "#4a5ac8"], [.6, "#a8b8ff"], [1, "#f4f6ff"]], V = "#1a1a4a";
  const tail = new Sheet(520, 170, 1130, 800, 1); for (const a of [-72, -26, -62, -36, -54, -45]) feather(tail, [640, 720], a, 400, 74, [[0, "#1a1a4a"], [.6, "#4a4ab0"], [.86, "#7a8af0"], [.9, "#ffffff"], [1, "#ffffff"]], "#e8e8ff"); yield tail.item((x, y) => .10 - .06 * smooth(700, 1000, x), { rise: true, free: true, glow: .5 });
  const wing1 = new Sheet(60, 80, 640, 960, 1); plumage(wing1, [[520, 850], [390, 740], [290, 600], [250, 430]], [[8, .2, 1, 316, 254, 330, 280, 80, Q, V], [8, .1, .95, 318, 262, 190, 170, 70, C, V], [7, .05, .9, 320, 268, 100, 90, 56, [[0, "#8a9aff"], [1, "#ffffff"]], V]], { edge: { w: [84, 70, 52, 34, 12], c: ["#8a9aff", "#3a3a9a"], deep: "#1a1a5a" } }); yield flap(wing1.item((x, y) => .10 + .26 * smooth(560, 200, x), { rise: true, free: true, glow: .5 }), [520, 850], .1, 1);
  const wing2 = new Sheet(480, 640, 1160, 1330, 1); plumage(wing2, [[560, 900], [690, 910], [800, 980], [880, 1120]], [[8, .2, 1, -48, 48, 300, 250, 80, Q, V], [8, .1, .95, -50, 40, 170, 160, 70, C, V], [7, .05, .9, -52, 34, 96, 84, 56, [[0, "#8a9aff"], [1, "#ffffff"]], V]], { edge: { w: [84, 70, 52, 34, 12], c: ["#8a9aff", "#3a3a9a"], deep: "#1a1a5a" } }); yield flap(wing2.item((x, y) => .12 + .28 * smooth(600, 1000, x), { rise: true, free: true, glow: .5 }), [560, 900], .1, -1);
  const b = new Sheet(190, 640, 760, 1300, 1.15), body = spline([[690, 690], [660, 830], [560, 1010], [440, 1080], [370, 1010], [400, 860], [520, 720], [640, 660]], 12, true);
  paper(b, body, ["#4a5ac8", "#f4f6ff", "#ffffff"], { ri: 120, ink: 11, lamp: [[500, 920, 130]] }); b.within(body, () => { for (let i = 0; i < 9; i++) b.stroke(turned([[-150, 0], [-60, 16], [20, -4], [130, 12]], -44, [416 + i * 26, 1010 - i * 34]), [4, 14, 11, 4], "#2a2a6a", .9); });
  const head = spline([[470, 930], [530, 1030], [500, 1130], [400, 1180], [300, 1150], [270, 1050], [330, 950], [410, 910]], 12, true); paper(b, head, ["#a8b8ff", "#5a6ad8", "#2a2a80"], { ink: 12, ri: 120, lamp: [[420, 1010, 90, "#e8ecff", .7]] });
  for (const [x, y, w] of [[440, 920, -70], [476, 940, -48], [404, 916, -92]]) tuft(b, x, y, w, 88, 40, ["#4a5ac8", "#e8ecff"]);
  paper(b, spline([[372, 1010], [430, 990], [480, 1030], [450, 1082], [390, 1076]], 9, true), ["#fff6b0", "#ffc42c"], { ink: 9 }); b.fill(circle(424, 1037, 21), INK); b.fill(circle(416, 1029, 8), "#ffffff"); b.stroke([[350, 1000], [420, 960], [504, 1002]], [4, 20, 3], INK);
  yield b.item(((f) => (x, y) => .14 + .18 * smooth(700, 380, x) + .10 * f(x, y))(yield* b.bulge(70)), { rise: true, free: true, glow: .5 });
  const m = new Sheet(120, 1040, 440, 1390, 1.3); paper(m, spline([[352, 1080], [300, 1190], [268, 1290], [240, 1310], [250, 1220], [270, 1120]], 10, true), ["#7a0c22", "#ff2a4a"], { ink: 9 }); paper(m, spline([[330, 1080], [262, 1080], [196, 1150], [160, 1260], [230, 1200], [300, 1150]], 10, true), ["#ffe27a", "#ff9a2c", "#c85a1c"], { ink: 10, ri: 120 }); paper(m, spline([[372, 1100], [356, 1200], [306, 1300], [262, 1350], [290, 1240], [320, 1150]], 10, true), ["#ffd05a", "#e8702c"], { ink: 10, ri: 120 }); m.stroke([[330, 1110], [292, 1180], [262, 1250]], [4, 20, 4], "#ff9aa8");
  yield m.item((x, y) => .34 + .12 * smooth(1080, 1320, y), { rise: true, free: true, glow: .5 });
  yield racemes([[60, 60, 560, 190, .16], [930, 60, 470, 190, .18], [110, 1130, 420, 150, .20]]); yield wistLeaves([[[[-20, 60], [140, 90], [290, 60]], .24], [[[990, 40], [840, 70], [700, 30]], .24]]);
  yield* wistFall(9, 3);
}
// Schlägt um einen Punkt langsam mit einem Flügel
const flap = (it, at, z, m) => ({ ...it, move: (i, v) => turnAbout(i, at, z, .03 * m * Math.sin(v.time * 2.6) + v.swing[0] * .12, 0, m * .09 * Math.sin(v.time * 2.6) + v.swing[0] * .3) });
function* wistRibbon() {
  yield* stage({ sky: WISTSKY, seed: 34, spark: "#e8d0ff", light: [400, 760, 780, "#ff8ae0", .5], lights: WISTLIGHTS, bank: wistBank, far: wistFar([[110, 180, 760, 190], [330, 190, 520, 160], [660, 190, 620, 180], [880, 160, 820, 190]]) });
  yield ribbon({ course: "serpent", seed: 12 });
  yield racemes([[70, 10, 640, 200, .16], [890, 60, 760, 210, .20], [700, 960, 500, 160, .16], [160, 1000, 520, 170, .26]]); yield wistLeaves([[[[-20, 50], [150, 90], [320, 60]], .24], [[[1000, 60], [840, 100], [680, 60]], .28], [[[60, 960], [180, 990], [300, 950]], .30, 5, 66]]);
  yield* wistFall(10, 8);
}
function* wistCurtain() { // ein Vorhang aus Trauben
  yield* stage({ sky: ["#0a1a4a", "#2a4ab0", "#b06ae0"], seed: 35, spark: "#ffe0ff", light: [488, 1100, 760, "#ffe08a", .6], lights: WISTLIGHTS, bank: (b) => clouds(b, [[-60, 1610, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1610, 190, 1, .7]], ["#ffe6a0", "#ff9a5a", "#d8407a"], "#7a1450"), far: wistFar([[160, 180, 900, 190], [400, 200, 760, 180], [610, 190, 980, 190], [830, 160, 700, 180]]) });
  yield racemes([[80, 30, 900, 230, .14], [320, 60, 640, 200, .22], [880, 20, 1040, 240, .18], [540, 40, 1130, 250, .30], [690, 60, 560, 190, .24]]); yield wistLeaves([[[[-20, 70], [170, 110], [360, 60]], .28], [[[1000, 60], [820, 110], [620, 70]], .34], [[[330, 40], [480, 90], [600, 40]], .36, 6]]);
  yield* wistFall(12, 14, { from: [60, 800] });
}
function* wistPond() { // Trauben, die sich über das Wasser neigen
  yield* stage({ sky: ["#06122e", "#0f3a6a", "#1f7a9a"], seed: 36, spark: "#d0f4ff", light: [330, 520, 640, "#b08aff", .6], lights: [[130, 60, 360, "#b08aff"], [60, 1300, 330, "#8fe8ff"], [820, 1580, 380, "#8fe8ff"], [930, 260, 260, "#c8a0ff"]], far: (b) => { waves(b, 1080, 6, ["#7ae8f0", "#2a8ad0", "#1a3a9a"]); raceme(b, 200, 330, 560, 170, 4); raceme(b, 760, 220, 480, 160, 5); } });
  const b = new Sheet(-190, 60, 1000, 720, .95); boughs(b, [[[[-150, 560], [110, 400], [380, 300], [660, 330], [900, 220]], [130, 104, 78, 52, 12]], [[[330, 310], [400, 180], [560, 130]], [50, 32, 10]]], ["#3a1a2a", "#a0603a", "#ffc890"]); yield b.item(grown((x) => .08 + .10 * smooth(200, 800, x), { left: 200 }), { rise: true, glow: .5, fine: 80 });
  yield racemes([[190, 390, 660, 210, .16], [430, 320, 820, 240, .26], [680, 340, 560, 200, .22], [870, 260, 760, 210, .28]]); yield wistLeaves([[[[330, 320], [460, 230], [620, 210]], .24], [[[600, 330], [760, 390], [930, 370]], .34], [[[130, 380], [40, 300], [20, 190]], .18, 6]]);
  yield* wistFall(12, 24, { from: [60, 900] });
}

// ---- Mai: Schwertlilie und Brücke
const IRISSKY = ["#062a3a", "#0c5a6a", "#1f9a8a"], IRISLIGHTS = [[130, 60, 360, "#8ab0ff"], [60, 1100, 300, "#8fe8c0"], [820, 1580, 380, "#ffcf5a"], [930, 260, 260, "#a08aff"]];
function iris(b, x, y, r, w = 0, white = false) {
  const T = (p) => turned(p, w, [x, y], r), deep = white ? ["#ffffff", "#e8e0ff", "#a88af0"] : ["#8a7aff", "#4a3ae0", "#26128a"], pale = white ? ["#ffffff", "#f4ecff", "#c8a8ff"] : ["#d8c8ff", "#8a6aff", "#4a2ad0"], S = Math.max(5, r * .055);
  for (const m of [-1, 1]) paper(b, T(spline([[m * .06, -.05], [m * .20, -.62], [m * .46, -.98], [m * .62, -.70], [m * .46, -.28]], 8, true)), pale, { ri: w - 90 * m, ink: S }); // stehende Blätter
  paper(b, T(spline([[-.10, .02], [-.20, -.56], [0, -1.06], [.20, -.56], [.10, .02]], 8, true)), pale, { ri: w + 90, ink: S });
  for (const [m, p] of [[-1, [[-.02, -.06], [-.42, -.22], [-.92, -.02], [-1.10, .42], [-.84, .72], [-.50, .52], [-.22, .16]]], [1, [[.02, -.06], [.42, -.22], [.92, -.02], [1.10, .42], [.84, .72], [.50, .52], [.22, .16]]], [0, [[-.14, -.02], [-.46, .34], [-.52, .82], [0, 1.14], [.52, .82], [.46, .34], [.14, -.02]]]]) { // hängende
    const q = T(spline(p, 9, true)); paper(b, q, deep, { ri: w + 90 - m * 55, ink: S * 1.15, deep: white ? "#8a6ae0" : "#1a0a6a" });
    const [a, c, d] = m ? T([[m * .10, .02], [m * .48, .10], [m * .72, .32]]) : T([[0, .06], [0, .40], [0, .66]]); b.stroke([a, c, d], [r * .10, r * .16, 0], "#ffe14a"); b.stroke([a, c, d], [r * .03, r * .04, 0], "#fffbe0");
    for (const k of [-1, 1]) { const v = m ? T([[m * .16, .02 + k * .03], [m * (.52 + k * .10), .12 - k * .17], [m * (.80 + k * .08), .40 - k * .22]]) : T([[k * .06, .10], [k * .22, .44], [k * .26, .80]]); b.stroke(v, [1, r * .03, 1], white ? "#6a3ae0" : "#c8b8ff", .9); } }
  paper(b, T(circle(0, .02, .13, .11, 20)), ["#fff3a0", "#ffb52c"], { ink: S * .8 });
}
const irisBud = (b, x, y, r, w = 0) => { paper(b, turned(spline([[0, .6], [-.22, .1], [-.12, -.5], [.02, -1], [.16, -.5], [.24, .1]], 7, true), w, [x, y], r), ["#a89aff", "#4a3ae0", "#26128a"], { ink: 6 }); paper(b, turned(spline([[0, .9], [-.20, .5], [-.16, .1], [0, -.1], [.20, .2], [.20, .6]], 6, true), w, [x, y], r), ["#c8f07a", "#2f9a5a"], { ink: 6 }); };
const blade = (b, x, y, l, w, d, m = 1) => paper(b, tube(turned([[0, 0], [l * .4, -d * .5 * m], [l * .78, -d * .2 * m], [l, d * 1.2 * m]], w, [x, y]), [d * .8, d, d * .7, 0], 9), [[0, "#0c5a4a"], [.5, "#2fa85a"], [1, "#e0ff7a"]], { ri: w, ink: 6 }); // Schwertblatt
const irisStem = (b, p) => { b.stroke(p, [26, 24, 22], INK); b.stroke(p, [12, 11, 9], "#7ac84a"); };
const irisBed = (b, list, seed, y = 1700, l = [360, 760]) => { const r = random(seed); for (const x of list.map((x) => clamp(x, 150, 826))) for (let i = 0; i < 4; i++) blade(b, x + (r() - .5) * 90, y, mix(...l, r()), -90 + (r() - .5) * 34, 34 + r() * 14, r() > .5 ? 1 : -1); };
const irises = (list) => list.map(([x, y, r, z, w = 0, white]) => single((b) => iris(b, x, y, r, w, white), x, y, r * 1.22, z, { dish: .11 }));
// Stängel mit Blättern, die aus dem Kasten nach vorn wachsen
const irisFront = (list, seed, blades) => { const b = new Sheet(-150, 420, 1126, 1760, .95); irisBed(b, blades, seed, 1740, [420, 860]); for (const [x, y, x0] of list) irisStem(b, [[x0, 1720], [mix(x0, x, .5) + 14, mix(1720, y, .5)], [x, y]]); return b.item(grown((x, y) => .10 + .10 * smooth(1500, 700, y), { low: 1330 }), { rise: true, glow: .5, fine: 90 }); };
const irisWater = (y0, n) => (b) => waves(b, y0, n, ["#a0fff0", "#2ab0b0", "#0c5a7a"], "#eafffb");
function* bridge() { // die Zickzackbrücke kommt aus dem Bild gelaufen
  yield* stage({ sky: ["#0a1a5a", "#2a5ad0", "#ffb06a"], seed: 41, spark: "#fff0c0", light: [420, 620, 700, "#fff0a0", .75], lights: IRISLIGHTS, far: (b) => { waves(b, 760, 10, ["#a0fff0", "#2ab0c8", "#0c4a8a"], "#eafffb"); const r = random(4); for (const [x, y, k] of [[120, 800, .42], [260, 770, .36], [780, 780, .40], [900, 830, .46], [660, 750, .34], [60, 960, .5]]) { for (let i = 0; i < 5; i++) blade(b, x + (r() - .5) * 60, y + 60, 300 * k * (1 + r() * .7), -90 + (r() - .5) * 40, 16, r() > .5 ? 1 : -1); iris(b, x, y - 90 * k, 150 * k, (r() - .5) * 20, r() > .6); } } });
  const b = new Sheet(-190, 700, 1130, 1790, 1.05), plank = (q, h) => { // ein Stück Steg: Brett für Brett, vorn die dicke Kante. q: hinten links, hinten rechts, vorn rechts, vorn links
    const [A, B, C, D] = q, low = (p, k = 1) => [p[0], p[1] + h * k]; paper(b, [D, C, low(C), low(D)], ["#8a3a2a", "#4a1420"], { ink: 9 }); paper(b, C[0] > B[0] ? [B, C, low(C), low(B, .7)] : [A, D, low(D), low(A, .7)], ["#6a2a24", "#3a1020"], { ink: 9 });
    paper(b, q, ["#ffcf7a", "#f08a3a", "#c84a2a"], { ink: 10, lamp: [[(A[0] + C[0]) / 2, (A[1] + C[1]) / 2, Math.abs(B[0] - A[0]) * .7, "#fff0b0", .7]] });
    for (const t of [.2, .4, .6, .8]) b.line([[mix(A[0], B[0], t), mix(A[1], B[1], t)], [mix(D[0], C[0], t), mix(D[1], C[1], t)]], 5 + h * .05, INK, .85); for (const t of [.12, .88]) for (const u of [.1, .3, .5, .7, .9]) b.fill(circle(mix(mix(A[0], B[0], u), mix(D[0], C[0], u), t), mix(mix(A[1], B[1], u), mix(D[1], C[1], u), t), 4 + h * .05), "#4a1420"); };
  const post = (x, y, w, h) => { paper(b, [[x - w, y], [x + w, y], [x + w, y + h], [x - w, y + h]], ["#a8502a", "#4a1420"], { ink: 8, ri: 0 }); };
  post(330, 850, 13, 90); post(560, 860, 13, 90); post(700, 960, 18, 130); post(420, 1040, 20, 150); post(170, 1190, 28, 200); post(560, 1250, 28, 200); post(960, 1330, 36, 260);
  plank([[300, 776], [420, 770], [660, 836], [520, 858]], 26); plank([[500, 850], [690, 838], [560, 1010], [300, 1010]], 38); plank([[250, 1000], [560, 992], [470, 1190], [70, 1200]], 56); plank([[120, 1190], [620, 1180], [1000, 1300], [430, 1370]], 72); plank([[390, 1350], [1040, 1296], [900, 1590], [150, 1606]], 84);
  yield b.item((x, y) => mix(-.42, .44, smooth(760, 1600, y)), { rise: true, free: true, glow: .48, fine: 64 });
  yield irises([[150, 470, 150, .16, -6], [860, 560, 170, .22, 8, true], [890, 990, 150, .28, 10], [60, 930, 130, .20, -10, true], [90, 1420, 150, .40, -6]]);
}
function* irisRibbon() {
  yield* stage({ sky: IRISSKY, seed: 43, spark: "#d0fff0", light: [488, 560, 780, "#ffe08a", .55], lights: IRISLIGHTS, bank: irisWater(1420, 4), far: (b) => { irisBed(b, [60, 220, 400, 560, 740, 900], 5, 1500, [500, 1000]); for (const [x, y, r, w] of [[150, 520, 120, -8], [820, 480, 130, 8], [470, 330, 110, 0], [900, 900, 110, 6], [90, 900, 110, -6]]) iris(b, x, y, r, w, x === 470); } });
  yield irisFront([[140, 820, 220], [860, 760, 800], [860, 1210, 760]], 9, [60, 240, 800, 930]);
  yield ribbon({ course: "loop", mirror: true, seed: 21 });
  yield irises([[140, 760, 170, .22, -8], [860, 700, 160, .20, 8, true], [850, 1190, 170, .30, 6], [130, 1290, 130, .34, -10, true], [130, 260, 110, .14, -6]]);
}
function* irisBank() { // Lilien am Wasser im Morgenlicht
  yield* stage({ sky: ["#3a1a6a", "#d84a8a", "#ffc06a"], seed: 44, spark: "#fff0c0", light: [488, 900, 760, "#ffe88a", .75], lights: IRISLIGHTS, bank: irisWater(1380, 5), far: (b) => { clouds(b, [[200, 560, 130, 1, .7], [60, 610, 110, -1, .7], [330, 620, 90, -1, .7]], ["#fff0c0", "#ffa06a", "#d84a8a"], "#7a1f6a"); irisBed(b, [60, 220, 400, 580, 760, 920], 15, 1560, [500, 900]); for (const [x, y, r, w, q] of [[220, 700, 110, -8], [760, 720, 110, 8, true]]) iris(b, x, y, r, w, q); } });
  yield irisFront([[300, 520, 380], [680, 720, 620], [140, 980, 230], [860, 1080, 800]], 19, [120, 330, 520, 700, 880]);
  yield irises([[300, 430, 210, .26, -6], [690, 660, 220, .32, 8, true], [140, 930, 170, .30, -10, true], [860, 1050, 180, .36, 8]]);
  { const b = new Sheet(480, 900, 620, 1160, 1.2); irisBud(b, 540, 1020, 110, 4); yield b.item(.24, { rise: true, free: true, glow: .5 }); }
}
function* irisNight() { // eine einzige große Blüte unter dem Mond
  yield* stage({ sky: ["#050a2a", "#0f2a6a", "#0c5a7a"], seed: 45, spark: "#d0f4ff", light: [700, 330, 600, "#c8e8ff", .6], lights: [[130, 60, 360, "#8ab0ff"], [60, 1300, 330, "#8fe8ff"], [820, 1580, 380, "#8fe8ff"], [930, 260, 260, "#a08aff"]], bank: irisWater(1440, 4), far: (b) => { paper(b, spline([[640, 120], [800, 170], [880, 320], [820, 480], [670, 540], [770, 420], [770, 260]], 12, true), ["#fffbe0", "#ffe27a"], { ink: 11, lamp: [[800, 330, 110]] }); irisBed(b, [80, 260, 700, 880], 25, 1540, [500, 900]); for (const [x, y, r, w, q] of [[180, 560, 110, -8, true], [860, 860, 110, 8]]) iris(b, x, y, r, w, q); } });
  yield irisFront([[480, 830, 520], [830, 1230, 760], [170, 1290, 260]], 29, [90, 330, 640, 900]);
  yield irises([[470, 740, 330, .30, -4], [840, 1240, 160, .36, 10, true], [160, 1310, 150, .34, -8, true]]);
  const r = random(9); for (let i = 0; i < 9; i++) { const x = 60 + r() * 860, y = 200 + r() * 1200, b = new Sheet(x - 60, y - 60, x + 60, y + 60, 1); b.glow(x, y, 60, [[0, "#f0ff9a", 1], [.18, "#d8ff5a", .8], [.5, "#a8ff3a", .22], [1, "#a8ff3a", 0]]); b.fill(circle(x, y, 9), "#fbffd0"); yield { ...b.item(.2 + r() * .4, { rise: true, free: true, kind: "glow", cast: false }), move: ((k) => (it, v) => { it.rows[3] = .03 * Math.sin(v.time * .7 + k) + v.swing[0] * .1; it.rows[7] = .03 * Math.sin(v.time * .9 + k * 2); it.changed = true; })(i * 1.3) }; }
}

// ---- Juni: Pfingstrose und Schmetterlinge
const PEONYSKY = ["#0a1040", "#1f2a8a", "#6a2a9a"], PEONYLIGHTS = [[130, 60, 360, "#ff8ab0"], [60, 1100, 300, "#8ab0ff"], [820, 1580, 380, "#ff6a7a"], [930, 260, 260, "#ffcf5a"]];
const PEONY = { red: ["#ff9a8a", "#ff2a4a", "#a80a3a"], pink: ["#fff0f0", "#ff9ac0", "#e02a7a"], white: ["#ffffff", "#ffe8f0", "#ffa8c8"] };
function peony(b, x, y, r, c = "red", w = 0) { // Schale um Schale gekräuselte Blätter, in der Mitte Gold
  const col = PEONY[c], S = Math.max(5, r * .042), petal = (a, q, l, d) => { const p = []; for (let i = 0; i <= 12; i++) { const t = i / 12 * 2 - 1, k = 1 - .16 * t * t + (i % 3 === 1 ? .05 : i % 3 === 2 ? -.02 : 0); p.push([l * k * Math.cos(t * .62), d * t * (1.02 - .1 * Math.abs(t))]); } return turned([[q, -d * .30], ...p, [q, d * .30]], a, [x, y], r); };
  for (const [n, q, l, d, off] of [[8, .30, 1, .46, 0], [7, .20, .78, .40, 26], [6, .10, .57, .33, 8], [5, .02, .38, .25, 40]]) for (let i = 0; i < n; i++) { const a = w + off + i * 360 / n, p = petal(a, q, l, d); paper(b, p, [...col].reverse(), { ri: a, ink: S, deep: null }); const [u, v] = turned([[l * .5, 0], [l * .86, 0]], a, [x, y], r); b.stroke([u, [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2], v], [1, r * .035, 1], col[0], .7); }
  b.glow(x, y, r * .34, [[0, "#fff3a0", 1], [.6, "#ffcf3c", .6], [1, "#ffcf3c", 0]]); for (let i = 0; i < 14; i++) { const [q] = turned([[r * (.08 + (i % 3) * .06), 0]], i * 137.5, [x, y]); b.fill(circle(...q, r * .036, r * .036, 12), "#ffe25a", { edge: INK, b: Math.max(2, r * .012) }); }
}
function peonyLeaf(b, x, y, l, w) { // dreiteilig
  for (const [a, k] of [[-46, .78], [46, .78], [0, 1]]) { const g = l * k, p = spline(turned([[0, 0], [g * .28, -g * .20], [g * .62, -g * .17], [g, 0], [g * .62, g * .17], [g * .28, g * .20]], w + a, [x, y]), 6, true); paper(b, p, [[0, "#0c5a4a"], [.5, "#2fa85a"], [1, "#d8ff7a"]], { ri: w + a, ink: 7 }); b.line(turned([[g * .1, 0], [g * .85, 0]], w + a, [x, y]), 4, INK, .85); }
}
const peonies = (list) => list.map(([x, y, r, z, c = "red", w = 0]) => single((b) => peony(b, x, y, r, c, w), x, y, r * 1.1, z, { dish: .13 }));
const peonyLeaves = (list) => list.map(([x, y, l, w, z]) => { const b = new Sheet(x - l * 1.1, y - l * 1.1, x + l * 1.1, y + l * 1.1, 1); peonyLeaf(b, x, y, l, w); return b.item((p, q) => z + .07 * Math.hypot(p - x, q - y) / l, { rise: true, free: true, glow: .5, fine: 18 }); });
const peonyFar = (seed) => (b) => { const r = random(seed); for (let i = 0; i < 16; i++) peonyLeaf(b, 60 + r() * 860, 200 + r() * 1300, 150 + r() * 90, r() * 360); for (const [x, y, g, c] of [[140, 330, 130, "pink"], [820, 230, 140, "red"], [480, 560, 130, "white"], [90, 900, 120, "red"], [900, 820, 130, "pink"]]) peony(b, x, y, g, c, r() * 60); };
const peonyFall = (n, seed, c = "red") => falling(n, seed, roundPetal, [...PEONY[c]], { size: [24, 46] });
const peonyBank = (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#ffe6a0", "#ffa04a", "#d8407a"], "#7a1450");
// Ein Schmetterling von oben: zwei Flügelpaare, die um den Leib schlagen. c: innen, Mitte, Rand
function* butterfly(x, y, s, w, z, c, phase = 0) {
  const B = (p) => turned(p, w, [x, y], s), R = s * 1.9, box = () => new Sheet(x - R, y - R, x + R, y + R, Math.min(1.3, 340 / R)), axis = w * Math.PI / 180;
  for (const m of [-1, 1]) { const b = box(), M = (p) => B(p.map(([a, q]) => [a * m, q])), [i, mid, o] = c, S = Math.max(6, s * .04);
    paper(b, M(spline([[.06, .10], [.52, .20], [.84, .56], [.74, .98], [.52, 1.06], [.40, 1.42], [.28, 1.02], [.12, .62]], 10, true)), [i, mid, o], { ri: w + (m > 0 ? 60 : 120), ink: S, deep: o }); paper(b, M(circle(.52, .66, .15, .15, 30)), ["#fff6b0", "#ffcf3c"], { ink: S * .8 }); b.fill(M(circle(.52, .66, .06, .06, 20)), INK);
    paper(b, M(spline([[.05, .04], [.30, -.52], [.74, -1.02], [1.26, -1.16], [1.34, -.86], [1.14, -.42], [.92, -.02], [.50, .24]], 10, true)), [i, mid, o], { ri: w + (m > 0 ? -35 : 215), ink: S * 1.2, deep: o, lamp: [[...M([[.55, -.45]])[0], s * .4, "#fff6c0", .8]] });
    for (const [p, k] of [[[[.14, -.06], [.48, -.46], [1.12, -.96]], 1], [[[.14, 0], [.54, -.28], [1.14, -.62]], 1], [[[.14, .04], [.52, -.06], [.94, -.20]], 1], [[[.12, .16], [.36, .52], [.42, 1.0]], 1]]) b.stroke(M(p), [2, s * .045 * k, 2], INK); for (const [a, q, k] of [[1.18, -.98, .07], [1.18, -.74, .06], [1.08, -.52, .05], [.70, .92, .05], [.76, .70, .05]]) b.fill(M(circle(a, q, k, k, 18)), "#fffbe0", { edge: INK, b: S * .4 });
    yield { ...b.item((p, q) => { const [u] = turned([[p - x, q - y]], -w); return z + .06 + .34 * Math.abs(u[0]) / s * s / 420; }, { rise: true, free: true, glow: .52, fine: 20 }), move: (it, v) => { const k = m * (.16 + .30 * Math.sin(v.time * 3.4 + phase)) + v.swing[0] * .4; turnAbout(it, [x, y], z, 0, -Math.sin(axis) * k, -Math.cos(axis) * k); } }; }
  const b = box(); for (const m of [-1, 1]) { b.stroke(B([[m * .04, -.34], [m * .20, -.72], [m * .44, -.94]]), [s * .03, s * .03, s * .03], INK); b.fill(B(circle(m * .46, -.96, .05, .05, 16)), INK); }
  paper(b, B(spline([[0, -.42], [.10, -.30], [.09, .1], [.07, .66], [0, .92], [-.07, .66], [-.09, .1], [-.10, -.30]], 8, true)), ["#ffe27a", "#c85a2a", "#5a1a3a"], { ri: w + 90, ink: Math.max(6, s * .045) }); for (const q of [-.12, .1, .3, .5]) b.line(B([[-.08, q], [.08, q]]), s * .03, INK); yield b.item(z + .05, { rise: true, free: true, glow: .5 });
}
function* butterflies() {
  yield* stage({ sky: PEONYSKY, seed: 51, spark: "#ffe0f0", light: [488, 700, 780, "#ff9a4a", .7], lights: PEONYLIGHTS, bank: peonyBank, far: peonyFar(5) });
  yield peonyLeaves([[300, 1250, 230, 200, .10], [760, 1180, 240, -20, .10], [560, 1480, 220, 80, .14], [90, 1480, 200, 170, .16]]);
  yield peonies([[320, 1320, 250, .20, "red", 10], [800, 1420, 220, .30, "pink", 30], [900, 1080, 150, .16, "white", 0]]);
  yield* butterfly(520, 580, 300, 22, .24, ["#fff6a0", "#ffb52c", "#e8402a"], 0); yield* butterfly(230, 880, 170, -34, .36, ["#d8fbff", "#4ab8ff", "#2a3ad0"], 1.8);
  yield* peonyFall(8, 6);
}
function* peonyRibbon() {
  yield* stage({ sky: ["#3a0a3a", "#8a1a5a", "#e85a4a"], seed: 52, spark: "#ffe0c0", light: [400, 600, 780, "#ffcf5a", .6], lights: PEONYLIGHTS, bank: peonyBank, far: peonyFar(9) });
  yield ribbon({ blue: true, course: "fall", mirror: true, seed: 31 });
  yield peonyLeaves([[150, 1180, 200, 190, .10], [860, 1420, 210, 20, .12], [820, 420, 180, -30, .08]]);
  yield peonies([[130, 1220, 200, .20, "pink", 0], [820, 1380, 210, .32, "red", 20], [130, 260, 150, .16, "red", 40], [880, 560, 140, .16, "white", 10], [360, 1530, 110, .34, "white", 30]]);
  yield* peonyFall(8, 16, "pink");
}
function* peonyGreat() { // eine einzige Blüte, so groß wie die Karte
  yield* stage({ sky: ["#06202a", "#0c5a5a", "#1f8a6a"], seed: 53, spark: "#e0ffd0", light: [488, 760, 800, "#ff9ac0", .7], lights: PEONYLIGHTS, bank: peonyBank, far: peonyFar(13) });
  yield peonyLeaves([[250, 1000, 280, 160, .08], [740, 1030, 280, 30, .08], [500, 1130, 270, 90, .08], [230, 520, 240, 215, .08], [760, 500, 240, -35, .08]]);
  yield single((b) => peony(b, 488, 760, 372, "pink", 12), 488, 760, 400, .12, { dish: .17, fine: 44, k: 1.1 });
  yield peonies([[820, 1360, 190, .34, "red", 20], [150, 1430, 170, .30, "white", 0], [140, 210, 130, .16, "red", 10]]);
  yield* peonyFall(9, 26, "pink");
}
function* peonyGarden() { // drei Blüten übereinander, dahinter Abendwolken
  yield* stage({ sky: ["#1a0a4a", "#6a1a8a", "#ff6a4a"], seed: 54, spark: "#ffe0c0", light: [600, 420, 760, "#ffd23c", .75], lights: PEONYLIGHTS, bank: (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#c8fff0", "#4ac0a8", "#1a6a7a"], "#0f4a5a"), far: (b) => { clouds(b, [[640, 360, 150, -1, .75], [830, 310, 190, 1, .75], [470, 420, 110, 1, .75]], ["#fff0b0", "#ff9a4a", "#c83a6a"], "#7a1450"); const r = random(3); for (let i = 0; i < 12; i++) peonyLeaf(b, 60 + r() * 860, 700 + r() * 800, 170 + r() * 80, r() * 360); } });
  { const b = new Sheet(60, 380, 900, 1760, .9); for (const [p, w] of [[[[470, 1740], [430, 1400], [330, 1080], [300, 560]], [34, 32, 26, 20]], [[[500, 1740], [560, 1400], [690, 1200], [700, 900]], [34, 30, 26, 20]]]) { b.stroke(p, w.map((k) => k + 16), INK); b.stroke(p, w, "#4aa84a"); } yield b.item(grown(.09, { low: 1360 }), { rise: true, glow: .5, fine: 60 }); }
  yield peonyLeaves([[330, 840, 230, 200, .10], [330, 700, 200, -30, .10], [660, 1130, 230, 20, .12], [690, 1260, 220, 150, .12], [430, 1380, 230, 170, .14], [560, 1420, 220, 40, .14]]);
  yield peonies([[300, 480, 240, .20, "red", 0], [710, 880, 230, .28, "white", 20], [310, 1240, 250, .34, "pink", 40], [860, 1430, 130, .30, "red", 10]]);
  yield* peonyFall(9, 36);
}

// ---- Juli: Buschklee
const KLEELIGHTS = [[488, 40, 420, "#ff8ac0"], [30, 700, 340, "#8fe05a"], [946, 700, 340, "#ff8ac0"], [260, 1580, 330, "#ffb45a"]];
const clovers = (list) => list.map(([p, n, seed, z, from]) => { const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]), b = new Sheet(Math.min(...xs) - 130, Math.min(...ys) - 130, Math.max(...xs) + 130, Math.max(...ys) + 130, .95); clover(b, p, n, seed, 1.25); const h = (x, y) => z + .05 * Math.sin(y / 170); return b.item(from ? grown(h, from) : h, { rise: true, free: !from, glow: .5, fine: 60 }); });
const cloverFall = (n, seed, opt) => falling(n, seed, roundPetal, ["#ffd0ee", "#ff3fa8", "#c4107a"], { size: [14, 26], ...opt });
const hills = (b, list) => { for (const [p, c] of list) paper(b, spline([[-300, 1800], ...p, [1280, 1800]], 12, true), c, { ink: 11 }); };
const cloverBank = (b) => hills(b, [[[[-200, 1470], [120, 1390], [420, 1440], [720, 1530], [1180, 1500]], ["#8ae06a", "#1f8a5a", "#0c4a4a"]], [[[-200, 1640], [200, 1600], [560, 1540], [860, 1500], [1180, 1540]], ["#c8f07a", "#3aa85a", "#0f5a4a"]]]);
function* cloverRibbon() {
  yield* stage({ sky: ["#0a1450", "#3a2a9a", "#d84a8a"], seed: 61, spark: "#ffe0f0", light: [560, 560, 760, "#ffb06a", .65], lights: KLEELIGHTS, rim: "#171030", bank: cloverBank, far: (b) => { clover(b, [[-60, 1500], [60, 900], [260, 480], [620, 330]], 17, 4); clover(b, [[1040, 1500], [960, 900], [760, 560], [420, 560]], 16, 9); clover(b, [[500, 1560], [460, 1200], [560, 860], [820, 700]], 13, 12); } });
  yield ribbon({ course: "serpent", mirror: true, seed: 41 });
  yield clovers([[[[90, 1740], [50, 1420], [140, 1130], [330, 960]], 11, 5, .22, { low: 1260 }], [[[900, 1740], [940, 1420], [880, 1180], [700, 1040]], 11, 6, .30, { low: 1260 }], [[[-40, 200], [120, 170], [260, 230], [340, 360]], 9, 14, .18, { left: 120 }]]);
  yield* cloverFall(12, 7);
}
function* cloverHills() { // Bögen von Buschklee über den Hügeln
  yield* stage({ sky: ["#060a30", "#1a2a7a", "#4a3a9a"], seed: 62, spark: "#ffe0f0", light: [560, 520, 700, "#fff0a0", .75], lights: KLEELIGHTS, rim: "#171030", bank: cloverBank, far: (b) => { hills(b, [[[[-200, 900], [160, 720], [430, 860], [760, 660], [1180, 860]], ["#6a7af0", "#2a3ab0", "#1a1a6a"]], [[[-200, 1120], [240, 1060], [560, 960], [860, 1060], [1180, 980]], ["#5ac0c8", "#1f6a9a", "#0c2a5a"]]]); clover(b, [[1040, 1560], [980, 1000], [820, 620], [520, 480]], 16, 19, 1.1); clover(b, [[-40, 1500], [40, 900], [180, 500], [420, 260]], 17, 23, 1.1); } });
  yield clovers([[[[180, 1760], [120, 1180], [260, 620], [660, 380]], 19, 5, .16, { low: 1260 }], [[[420, 1760], [420, 1300], [560, 940], [900, 800]], 15, 6, .24, { low: 1260 }], [[[640, 1760], [680, 1430], [790, 1180], [980, 1040]], 12, 8, .22, { low: 1160 }], [[[150, 1740], [70, 1440], [50, 1180], [120, 980]], 10, 13, .20, { low: 1160 }]]);
  yield* cloverFall(14, 17);
}
function* cloverWind() { // Wind fährt durch die Zweige
  yield* stage({ sky: ["#0c3a4a", "#1f8a7a", "#ffd06a"], seed: 63, spark: "#fff6d0", light: [300, 900, 760, "#fff0a0", .7], lights: KLEELIGHTS, rim: "#171030", bank: cloverBank, far: (b) => { clouds(b, [[700, 330, 130, -1, .75], [880, 290, 160, 1, .75], [560, 380, 90, 1, .75]], ["#ffffff", "#a8f0e0", "#3aa8a0"], "#1f7a7a"); clover(b, [[-60, 1560], [120, 1160], [420, 940], [860, 900]], 16, 24); } });
  yield clovers([[[[90, 1760], [160, 1320], [420, 1010], [880, 940]], 17, 25, .18, { low: 1260 }], [[[-60, 760], [150, 640], [440, 620], [780, 720]], 15, 26, .24, { left: 170 }], [[[-60, 1420], [180, 1330], [520, 1310], [960, 1400]], 15, 28, .24, { left: 200 }], [[[-60, 260], [160, 190], [430, 210], [700, 320]], 13, 29, .16, { left: 170 }]]);
  yield* cloverFall(18, 27, { size: [16, 30] });
}

// ---- August: Pampasgras, Mond und Wildgänse
const GRASSLIGHTS = [[130, 60, 360, "#ffcf5a"], [60, 1100, 300, "#ff8a4a"], [820, 1580, 380, "#ffcf5a"], [930, 260, 260, "#ffb06a"]];
function plume(b, p, l, w, m = 1, d = 26) { // Halm mit wehender Rispe. l, w: Länge und Richtung der Rispe
  b.stroke(p, [22, 18, 13], INK); b.stroke(p, [10, 8, 5], "#e8c04a"); const [x, y] = p[p.length - 1];
  for (const k of [6, -1, 5, 0, 4, 1, 3, 2]) { const a = w + (k - 2.5) * 13 * m, g = l * (1 - Math.abs(k - 2.5) * .09); paper(b, tube(turned([[-g * .06, 0], [g * .3, -g * .05 * m], [g * .7, g * .02 * m], [g, g * .20 * m]], a, [x, y]), [d * .5, d, d * .9, 0], 9), [[0, "#f0a03c"], [.45, "#ffe9a8"], [1, "#ffffff"]], { ri: a, ink: 6 }); }
}
const reeds = (b, list) => { for (const [x, y, x0, l, w, m] of list) { blade(b, x0 + 30, 1720, (1720 - y) * .62, -90 + (m || 1) * 12, 36, m); plume(b, [[x0, 1720], [mix(x0, x, .35), mix(1720, y, .55)], [x, y]], l, w, m); } };
const reedFront = (list, z = .14) => { const b = new Sheet(-190, 380, 1166, 1740, .95); reeds(b, list.map(([x, y, x0, ...q]) => [x, y, clamp(x0, 140, 836), ...q])); return b.item(grown((x, y) => z + .16 * smooth(1200, 600, y), { low: 1180 }), { rise: true, glow: .5, fine: 90 }); };
const moonHill = (b, c = ["#3a2a7a", "#1a1450", "#0c0a2a"], y = 1240) => hills(b, [[[[-200, y + 160], [160, y + 20], [488, y - 40], [820, y + 40], [1180, y + 200]], c]]);
const seedFluff = (n, seed) => falling(n, seed, longPetal, ["#ffffff", "#ffe9a8", "#f0a03c"], { size: [16, 28], ink: 4 });
function* moon() { // eine Laterne, so groß wie ein Mond
  yield* stage({ sky: ["#2a0a3a", "#a81e3a", "#ff6a2c"], seed: 71, spark: "#ffd07a", light: [488, 640, 800, "#ffe88a", .9], lights: GRASSLIGHTS, farZ: () => -.34, far: (b) => { clouds(b, [[60, 1010, 130, 1, .5], [240, 1040, 100, -1, .5], [900, 980, 150, -1, .5], [720, 1030, 100, 1, .5]], ["#ff9a5a", "#d83a3a", "#7a1240"], "#5a0a3a"); moonHill(b); } });
  const b = new Sheet(100, 230, 876, 1010, 1.1), R = 370; paper(b, circle(488, 620, R), ["#fffef0", "#fff3b8", "#ffd86a"], { ink: 13, deep: "#ffb84a", lamp: [[420, 540, 300]] });
  b.within(circle(488, 620, R - 8), () => { const c = "#f0a83c", f = (p, a = .55) => b.fill(p, c, { a }); // der Hase im Mond, mit Mörser
    f(spline([[330, 850], [320, 720], [380, 640], [470, 640], [520, 720], [500, 850]], 10, true)); f(circle(455, 590, 74, 62, 40, 14)); for (const [a, l] of [[-104, 190], [-76, 180]]) f(tube(turned([[0, 0], [l * .5, 8], [l, -6]], a, [440, 556]), [30, 52, 12], 10)); f(tube([[480, 700], [560, 690], [610, 650]], [44, 40, 30], 8)); f(tube([[640, 480], [612, 640], [600, 760]], [54, 30, 26], 8)); f([[560, 770], [700, 770], [680, 850], [700, 910], [560, 910], [580, 850]]); });
  const dome = (x, y) => .02 + .34 * Math.sqrt(Math.max(0, 1 - Math.pow(Math.hypot(x - 488, y - 620) / (R + 16), 2))); yield b.item(dome, { rise: true, free: true, glow: .62, fine: 60, gloss: .3 });
  yield reedFront([[150, 900, 240, 250, -118, -1], [330, 1120, 330, 230, -72, 1], [860, 960, 760, 260, -62, 1], [640, 1180, 600, 220, -108, -1], [60, 1250, 160, 210, -120, -1], [920, 1290, 830, 210, -56, 1]], .20);
  yield* seedFluff(9, 4);
}
function goose(b, x, y, s, up) { // fliegt nach links vorn, der Hals gestreckt
  const T = (p) => p.map(([u, v]) => [x + u * s, y + v * s]), S = Math.max(5, s * .032), F = [[0, "#4a2a5a"], [.6, "#a8704a"], [1, "#ffe0a8"]], G = [[0, "#8a5a5a"], [1, "#fff0d0"]], M = [[0, "#a8704a"], [1, "#ffd9a0"]];
  const wing = (m, k) => { const arm = up ? [[.02, -.04], [.08 * k, -.36], [.30 * k, -.70], [.66 * k, -.94]] : [[.02, 0], [.10 * k, .22], [.34 * k, .44], [.70 * k, .56]], [a, c, d, e, f, g] = up ? [70, -30, 60, -34, 52, -36] : [2, 26, 6, 28, 8, 30]; // Schwingen, darüber zwei Reihen Deckfedern
    plumage(b, T(arm), [[13, .04, 1, a, c, s * .46, s * .50, s * .13, F, INK], [12, .04, .96, d, e, s * .30, s * .30, s * .12, G, INK], [11, .03, .92, f, g, s * .17, s * .16, s * .10, M, INK]], { edge: { w: [s * .13, s * .10, s * .07, s * .02], c: ["#e0b07a", "#8a5a4a"], deep: "#5a2a3a" }, ink: S }); };
  wing(1, .8); for (const [a, l] of [[8, .40], [-6, .42], [20, .36]]) feather(b, T([[.44, -.02]])[0], a, s * l, s * .15, F, INK);
  paper(b, T(spline([[-.46, -.04], [-.30, -.20], [.10, -.22], [.52, -.08], [.50, .08], [.10, .22], [-.30, .16]], 10, true)), ["#a8704a", "#ffe0b0", "#ffffff"], { ink: S, lamp: [[...T([[0, .06]])[0], s * .3]] });
  paper(b, T(tube([[-.36, -.06], [-.62, -.12], [-.84, -.05], [-1.02, -.10]], [.26, .17, .15, .17], 10)), ["#c8906a", "#7a4a4a"], { ink: S }); paper(b, T(circle(-1.06, -.10, .13, .11, 30)), ["#c8906a", "#6a3a4a"], { ink: S }); paper(b, T([[-1.14, -.16], [-1.38, -.04], [-1.14, -.01]]), ["#ffd25a", "#ff8a2c"], { ink: S * .9 }); b.fill(T(circle(-1.08, -.13, .035, .035, 16)), "#ffffff", { edge: INK, b: S * .5 }); b.fill(T(circle(-1.09, -.13, .017, .017, 12)), INK);
  if (!up) wing(1, 1); else wing(1, 1.15);
}
function* geese() {
  yield* stage({ sky: ["#0a1040", "#4a2a9a", "#ff8a5a"], seed: 72, spark: "#ffd07a", light: [560, 900, 760, "#ffcf6a", .8], lights: GRASSLIGHTS, far: (b) => { clouds(b, [[120, 960, 130, 1, .5], [330, 990, 100, -1, .5], [860, 930, 150, -1, .5], [680, 980, 100, 1, .5]], ["#ffd0a0", "#ff8a6a", "#a83a7a"], "#6a1a5a"); goose(b, 330, 250, 150, true); goose(b, 560, 190, 120, false); moonHill(b, ["#4a5a9a", "#2a2a6a", "#14123a"], 1290); } });
  for (const [x, y, s, up, z] of [[660, 480, 270, false, .18], [470, 850, 400, true, .32]]) { const b = new Sheet(x - s * 1.5, y - s * 1.55, x + s * 1.35, y + s * 1.2, Math.min(1.2, 420 / s)); goose(b, x, y, s, up); yield { ...b.item((p, q) => z + .16 * smooth(x + s * .2, x - s * 1.3, p) + .10 * smooth(y, y - s, q), { rise: true, free: true, glow: .5, fine: 40 }), move: (it, v) => turnAbout(it, [x, y], z, .03 * Math.sin(v.time * 1.3 + s) + v.swing[0] * .15, .10 * Math.sin(v.time * 2.2 + s) + v.swing[1] * .3) }; }
  yield reedFront([[140, 1180, 240, 230, -118, -1], [860, 1140, 770, 240, -60, 1], [420, 1330, 420, 200, -76, 1], [640, 1370, 620, 190, -104, -1]], .18);
  yield* seedFluff(8, 14);
}
function* reedWind() {
  yield* stage({ sky: ["#3a0a3a", "#c82a4a", "#ffb04a"], seed: 73, spark: "#ffe0a0", light: [300, 900, 760, "#fff0a0", .7], lights: GRASSLIGHTS, far: (b) => { clouds(b, [[700, 300, 130, -1, .6], [880, 270, 170, 1, .6], [540, 340, 90, 1, .6]], ["#ffe0a0", "#ff8a5a", "#a82a5a"], "#7a1240"); moonHill(b, ["#7a3a8a", "#3a1a5a", "#1a0a3a"], 1180); reeds(b, [[200, 640, 160, 270, -46, 1], [440, 540, 360, 280, -44, 1], [660, 660, 560, 260, -42, 1], [860, 760, 740, 240, -40, 1]]); } });
  yield reedFront([[250, 860, 180, 300, -42, 1], [560, 760, 420, 320, -40, 1], [760, 1020, 640, 280, -36, 1], [380, 1200, 300, 260, -44, 1], [880, 1290, 800, 230, -34, 1], [110, 1160, 140, 240, -48, 1]], .20);
  yield* seedFluff(16, 24);
}
function* reedNight() { // blaue Stunde, Glühen hinter dem Hügel
  yield* stage({ sky: ["#050a2a", "#143a7a", "#3a9ab8"], seed: 74, spark: "#e8f4ff", light: [488, 1160, 640, "#c8fff0", .7], lights: [[130, 60, 360, "#8fc8ff"], [60, 1100, 300, "#8fe8ff"], [820, 1580, 380, "#ffcf5a"], [930, 260, 260, "#8fc8ff"]], far: (b) => { const r = random(6); for (let i = 0; i < 16; i++) { const x = 60 + r() * 860, y = 80 + r() * 620, g = 8 + r() * 14; b.fill(turned([[0, -g * 2.4], [g * .5, -g * .5], [g * 2.4, 0], [g * .5, g * .5], [0, g * 2.4], [-g * .5, g * .5], [-g * 2.4, 0], [-g * .5, -g * .5]], 0, [x, y]), "#fff6c0", { edge: INK, b: 4 }); } moonHill(b, ["#2a6a8a", "#143a6a", "#0a1a3a"], 1160); reeds(b, [[160, 760, 160, 240, -110, -1], [820, 700, 800, 250, -72, 1]]); } });
  yield reedFront([[330, 700, 380, 330, -112, -1], [640, 620, 580, 340, -66, 1], [120, 1020, 220, 270, -124, -1], [860, 1000, 760, 280, -54, 1], [480, 1080, 480, 270, -86, 1], [880, 1330, 830, 200, -50, 1], [90, 1340, 160, 200, -128, -1]], .20);
  yield* seedFluff(10, 34);
}

// ---- September: Chrysantheme und Schale
const KIKUSKY = ["#0a2a2a", "#0f5a4a", "#6aa83a"], KIKULIGHTS = [[130, 60, 360, "#ffe06a"], [60, 1100, 300, "#8fe8a0"], [820, 1580, 380, "#ffb03c"], [930, 260, 260, "#ffe06a"]];
const KIKU = { gold: ["#fff6a0", "#ffc42c", "#e8701c"], white: ["#ffffff", "#fff3d0", "#ffc890"], red: ["#ffb08a", "#ff3a3a", "#a80a2a"], violet: ["#ffd8ff", "#c85ae0", "#5a1a9a"] };
function kiku(b, x, y, r, c = "gold", w = 0) { // drei Kränze schmaler Blätter, innen eingerollt
  const col = KIKU[c], S = Math.max(4, r * .034);
  for (const [n, q, l, d, off] of [[18, .30, 1, .30, 0], [16, .22, .80, .27, 11], [13, .12, .60, .24, 4], [10, .05, .41, .21, 18], [6, .0, .23, .17, 0]]) for (let i = 0; i < n; i++) { const a = w + off + i * 360 / n; paper(b, spline(turned([[q, -d * .20], [mix(q, l, .55), -d * .40], [l * .95, -d * .36], [l, 0], [l * .95, d * .36], [mix(q, l, .55), d * .40], [q, d * .20]], a, [x, y], r), 5, true), [...col].reverse(), { ri: a, ink: S }); b.stroke(turned([[mix(q, l, .35), 0], [mix(q, l, .6), 0], [l * .88, 0]], a, [x, y], r), [1, r * .03, 1], col[0], .75); }
  b.glow(x, y, r * .3, [[0, "#fff6b0", .7], [1, "#fff6b0", 0]]);
}
function kikuLeaf(b, x, y, l, w) { paper(b, spline(turned([[0, 0], [.22, -.16], [.30, -.34], [.44, -.18], [.60, -.32], [.70, -.12], [1, 0], [.70, .12], [.60, .32], [.44, .18], [.30, .34], [.22, .16]], w, [x, y], l), 6, true), [[0, "#0c4a3a"], [.5, "#2f9a4a"], [1, "#d0f07a"]], { ri: w, ink: 7 }); b.line(turned([[.08, 0], [.86, 0]], w, [x, y], l), 5, INK, .85); for (const m of [-1, 1]) b.line(turned([[.34, 0], [.56, .20 * m]], w, [x, y], l), 4, INK, .7); }
const kikus = (list) => list.map(([x, y, r, z, c = "gold", w = 0]) => single((b) => kiku(b, x, y, r, c, w), x, y, r * 1.08, z, { dish: .13 }));
const kikuLeaves = (list) => list.map(([x, y, l, w, z]) => { const b = new Sheet(x - l * 1.1, y - l * 1.1, x + l * 1.1, y + l * 1.1, 1); kikuLeaf(b, x, y, l, w); return b.item((p, q) => z + .08 * Math.hypot(p - x, q - y) / l, { rise: true, free: true, glow: .5, fine: 18 }); });
const kikuFar = (seed, list = [[140, 330, 120, "gold"], [830, 240, 130, "white"], [480, 520, 110, "red"], [90, 860, 120, "violet"], [900, 760, 120, "gold"]]) => (b) => { const r = random(seed); for (let i = 0; i < 16; i++) kikuLeaf(b, 60 + r() * 860, 200 + r() * 1300, 170 + r() * 90, r() * 360); for (const [x, y, g, c] of list) kiku(b, x, y, g, c, r() * 60); };
const kikuBank = (b) => { clouds(b, [[-40, 1400, 160, 1, .7], [200, 1450, 120, -1, .7], [1010, 1400, 170, -1, .7], [790, 1460, 120, 1, .7]], ["#a8f0ff", "#3a8ad8", "#1a2a9a"], "#14226a"); clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#e0fbff", "#6ac0ff", "#2a5ad8"], "#1b2f9e"); };
const kikuFall = (n, seed, c = "gold") => falling(n, seed, longPetal, KIKU[c], { size: [28, 48] });
function* cup() { // die Schale kippt nach vorn, der Sake schwappt heraus
  yield* stage({ sky: KIKUSKY, seed: 81, spark: "#fff0a0", light: [488, 700, 780, "#ffe06a", .85], lights: KIKULIGHTS, bank: kikuBank, far: kikuFar(5) });
  yield kikuLeaves([[230, 560, 230, 200, .06], [760, 540, 230, -20, .06], [260, 1180, 230, 160, .08], [740, 1200, 230, 25, .08]]);
  const b = new Sheet(30, 400, 946, 1230, 1.1), X = 488, rim = circle(X, 740, 400, 262, 90), inner = circle(X, 744, 366, 230, 90);
  paper(b, [[X - 130, 1050], [X + 130, 1050], [X + 160, 1160], [X - 160, 1160]], ["#c41a1a", "#5a0a14"], { ink: 12 }); b.stroke([[X - 150, 1138], [X, 1158], [X + 150, 1138]], [12, 14, 12], "#ffcf4a");
  paper(b, spline([[X - 400, 740], [X - 350, 920], [X - 200, 1050], [X, 1086], [X + 200, 1050], [X + 350, 920], [X + 400, 740]], 14).concat(circle(X, 740, 400, 262, 90).slice(45).reverse().slice(0, 0)), ["#ff4a2a", "#d41a1a", "#6a0a18"], { ink: 13, lamp: [[X - 200, 930, 130, "#ffb06a", .7]] });
  for (const [x, y, w] of [[X - 250, 930, 24], [X, 1010, 0], [X + 250, 930, -24]]) { for (let i = 0; i < 5; i++) b.fill(turned(circle(26, 0, 17, 12, 20), w + i * 72, [x, y]), "#ffcf4a", { edge: INK, b: 3 }); b.fill(circle(x, y, 9), "#fff6c0", { edge: INK, b: 3 }); }
  paper(b, rim, ["#ffd86a", "#ff9a2c"], { ink: 13 }); paper(b, inner, ["#8a0f1a", "#e8281e", "#ff6a3a"], { ink: 10, lamp: [[X, 800, 230, "#ffb04a", .7]] });
  { const z = lettering("kotobuki", X, 730, 300, 280); for (const { points, widths } of z) b.brush(points, widths.map((w) => w * 1.25 + 16), INK); for (const { points, widths } of z) b.brush(points, widths.map((w) => w * 1.25 + 2), "#ffd84a"); }
  const tilt = (x, y) => .10 + .30 * smooth(480, 1000, y) - .10 * smooth(1000, 1160, y); yield b.item(tilt, { rise: true, free: true, glow: .5, gloss: .3, fine: 60 });
  const d = new Sheet(420, 740, 1130, 1420, 1), W1 = spline([[520, 930], [610, 870], [750, 850], [870, 920], [940, 1060], [915, 1190], [866, 1130], [820, 1220], [776, 1110], [710, 1190], [690, 1070], [610, 1050]], 12, true); // der Schwapp
  paper(d, W1, ["#ffffff", "#ffe9a0", "#ffb84a"], { ink: 11, ri: 60, lamp: [[760, 960, 160]] }); d.stroke([[580, 930], [730, 905], [840, 980], [895, 1090]], [3, 20, 16, 3], "#ffffff"); d.stroke([[620, 990], [740, 990], [800, 1060]], [2, 12, 3], "#e88a2c", .8);
  yield d.item((x, y) => .30 + .12 * smooth(600, 1000, x), { rise: true, free: true, glow: .56, gloss: .4 }); for (const [x, y, r, z] of [[930, 1260, 32, .50], [840, 1310, 26, .52], [740, 1270, 20, .48], [985, 1010, 22, .46], [640, 1240, 16, .44]]) yield single((q) => { paper(q, turned(spline([[-1.3, 0], [-.2, -.72], [.7, -.62], [1, 0], [.7, .62], [-.2, .72]], 7, true), 70, [x, y], r), ["#ffffff", "#ffe9a0", "#ffb84a"], { ink: 7 }); q.fill(circle(x - r * .2, y - r * .1, r * .25), "#ffffff"); }, x, y, r * 2, z, { dish: 0 });
  yield kikus([[180, 1330, 210, .24, "gold", 5], [820, 1450, 150, .36, "white", 0], [480, 1430, 140, .26, "red", 10], [150, 360, 150, .14, "white", 0], [830, 330, 160, .16, "gold", 8]]);
  yield* kikuFall(7, 5);
}
function* kikuRibbon() {
  yield* stage({ sky: ["#3a1a0a", "#a84a1a", "#ffb03c"], seed: 82, spark: "#fff0a0", light: [500, 640, 780, "#fff0a0", .7], lights: KIKULIGHTS, bank: kikuBank, far: kikuFar(9) });
  yield ribbon({ blue: true, course: "loop", seed: 51 });
  yield kikuLeaves([[150, 1140, 220, 190, .10], [840, 1420, 220, 20, .12], [860, 620, 200, -20, .08]]);
  yield kikus([[130, 1130, 190, .20, "gold", 0], [850, 1400, 200, .30, "white", 6], [140, 290, 150, .16, "red", 0], [890, 700, 140, .16, "gold", 10], [240, 1470, 130, .36, "violet", 0]]);
  yield* kikuFall(8, 15);
}
function* kikuGreat() { // eine einzige Blüte wie eine Sonne
  yield* stage({ sky: ["#1a0a3a", "#5a1a7a", "#c83a6a"], seed: 83, spark: "#fff0a0", light: [488, 720, 820, "#ffd84a", .9], lights: KIKULIGHTS, bank: kikuBank, far: kikuFar(13, [[120, 260, 120, "violet"], [860, 1080, 120, "violet"]]) });
  yield kikuLeaves([[230, 1010, 300, 155, .08], [750, 1030, 300, 25, .08], [488, 1130, 290, 90, .08], [220, 470, 260, 215, .08], [770, 450, 260, -35, .08]]);
  yield single((b) => kiku(b, 488, 740, 380, "gold", 6), 488, 740, 405, .12, { dish: .17, fine: 44, k: 1.1 });
  yield kikus([[180, 1400, 170, .30, "white", 0], [830, 1360, 200, .34, "red", 8], [860, 210, 130, .16, "white", 0]]);
  yield* kikuFall(9, 25);
}
function* kikuBush() { // ein Busch in allen Farben
  yield* stage({ sky: ["#04122e", "#0f3a6a", "#1f9a8a"], seed: 84, spark: "#fff0a0", light: [488, 560, 760, "#8fe8ff", .6], lights: KIKULIGHTS, bank: kikuBank, far: kikuFar(23, [[150, 260, 110, "gold"], [840, 220, 120, "white"], [500, 170, 100, "red"]]) });
  yield kikuLeaves([[330, 760, 230, 200, .10], [660, 640, 230, -20, .10], [300, 1130, 230, 170, .12], [700, 1160, 230, 10, .12], [500, 960, 220, 90, .10]]);
  yield kikus([[330, 560, 200, .16, "white", 0], [690, 520, 170, .18, "gold", 5], [180, 930, 180, .24, "red", 0], [520, 920, 210, .30, "gold", 8], [830, 900, 170, .24, "violet", 0], [330, 1310, 200, .34, "violet", 4], [740, 1290, 210, .38, "white", 0]]);
  yield* kikuFall(8, 35, "white");
}

// ---- Oktober: Ahorn und Hirsch
const MAPLESKY = ["#1a0a3a", "#7a1a4a", "#e8501c"], MAPLELIGHTS = [[130, 60, 360, "#ff8a3c"], [60, 1100, 300, "#ffcf5a"], [820, 1580, 380, "#ff5a3a"], [930, 260, 260, "#ffb03c"]];
const MAPLE = { red: ["#ffb03c", "#ff3a1c", "#b8101c"], orange: ["#fff08a", "#ff9a1c", "#e0441a"], gold: ["#fffbb0", "#ffd02c", "#f08a1c"] };
const mapleShape = (() => { const p = []; for (let i = -3; i <= 3; i++) { const a = i * 40, l = [1, .96, .80, .52][Math.abs(i)]; const [x, y, z, u, v] = turned([[.24, -.10], [l * .55, -.13], [l * .72, -.17], [l * .78, -.09], [l, 0]], a - 90), [d, e, f, g] = turned([[l * .78, .09], [l * .72, .17], [l * .55, .13], [.24, .10]], a - 90); p.push(x, y, z, u, v, d, e, f, g); } p.push([.05, .20], [-.05, .20]); return p; })();
function maple(b, x, y, r, w = 0, c = "red") {
  b.stroke(turned([[0, .1], [.04, .5], [.14, .86]], w, [x, y], r), [r * .10, r * .09, r * .10], INK); b.stroke(turned([[0, .1], [.04, .5], [.14, .84]], w, [x, y], r), [r * .04, r * .035, r * .04], "#ffcf5a");
  paper(b, turned(mapleShape, w, [x, y], r), [...MAPLE[c]].reverse(), { ri: w - 90, ink: Math.max(5, r * .055), lamp: [[x, y, r * .5, MAPLE[c][0], .8]] }); for (let i = -3; i <= 3; i++) b.stroke(turned([[.04, 0], [.4, 0], [[.86, .82, .66, .40][Math.abs(i)], 0]], w - 90 + i * 40, [x, y], r), [r * .05, r * .035, 1], INK, .85);
}
const maples = (list) => list.map(([x, y, r, z, w = 0, c = "red"]) => single((b) => maple(b, x, y, r, w, c), x, y, r * 1.15, z, { dish: .11 }));
const mapleFall = (n, seed, opt = {}) => { const r = random(seed); return Array.from({ length: n }, () => { const x = 40 + r() * 900, y = 160 + r() * (opt.to || 1340), g = 36 + r() * 30, c = ["red", "orange", "gold"][Math.floor(r() * 3)], w = r() * 360, z = .12 + r() * .46; return single((b) => maple(b, x, y, g, w, c), x, y, g * 1.2, z, { dish: .05, fine: 8 }); }); };
const MAPLETREE = [[[[1090, 1500], [960, 1120], [930, 780], [760, 500], [500, 300], [180, 230]], [160, 124, 96, 66, 42, 12]], [[[900, 700], [980, 420], [860, 160]], [70, 46, 12]], [[[800, 560], [540, 620], [300, 560]], [52, 34, 10]]], MAPLEWOOD = ["#2a0f2a", "#7a2a3a", "#ff9a6a"];
const mapleSet = (b, list, seed) => { const r = random(seed); for (const [x, y, g, c] of list) maple(b, x, y, g, (r() - .5) * 150, c || ["red", "orange", "red", "gold"][Math.floor(r() * 4)]); };
const MAPLELEAVES = [[180, 230, 110], [330, 320, 100], [470, 200, 110], [620, 400, 110], [740, 260, 120], [880, 180, 110], [960, 420, 120], [320, 580, 110], [480, 660, 100], [780, 600, 110], [900, 820, 110], [120, 420, 100]];
const mapleBank = (b) => { waves(b, 1440, 4, ["#8ae8ff", "#2a6ad8", "#1a2090"]); mapleSet(b, [[150, 1530, 60], [420, 1500, 70], [720, 1540, 64], [880, 1480, 54]], 4); };
function* deer() { // springt aus dem Laub
  yield* stage({ sky: MAPLESKY, seed: 91, spark: "#ffcf7a", light: [440, 720, 800, "#ffb03c", .85], lights: MAPLELIGHTS, bank: mapleBank, far: (b) => { boughs(b, MAPLETREE, MAPLEWOOD); mapleSet(b, MAPLELEAVES, 5); } });
  const FELL = ["#ffb04a", "#e8641c", "#a8301c"], leg = (p, w, hoof = 1) => { const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]), b = new Sheet(Math.min(...xs) - 90, Math.min(...ys) - 90, Math.max(...xs) + 90, Math.max(...ys) + 90, 1.05); paper(b, tube(p, w, 12), FELL, { ink: 10, lamp: [[...p[0], w[0] * .7, "#ffe08a", .7]] }); const [a, c] = p.slice(-2), k = Math.atan2(c[1] - a[1], c[0] - a[0]) * 180 / Math.PI; for (const m of [-1, 1]) paper(b, spline(turned([[-14, m * 2], [-4, m * 24], [42, m * 26], [66, m * 5], [30, 0]], k, c), 6, true), ["#6a5ac8", "#1a1450"], { ink: 8 }); return b; };
  yield leg([[770, 800], [900, 900], [900, 1050], [990, 1160]], [150, 84, 46, 40]).item((x, y) => .02 - .06 * smooth(900, 1100, y), { rise: true, free: true, glow: .46 });
  yield leg([[420, 860], [330, 1010], [400, 1130], [330, 1220]], [120, 70, 42, 38]).item((x, y) => .06 + .10 * smooth(900, 1200, y), { rise: true, free: true, glow: .46 });
  const b = new Sheet(210, 520, 1010, 1080, 1.1), body = spline([[340, 700], [430, 620], [600, 640], [760, 640], [880, 720], [890, 840], [790, 920], [620, 920], [460, 950], [350, 880]], 14, true);
  for (const w of [-60, -34, -10]) tuft(b, 878, 716, w, 110, 60, ["#ffffff", "#fff0c0"], w > -30 ? 1 : -1); paper(b, body, FELL, { ink: 12, deep: "#7a1a1a", lamp: [[600, 760, 170, "#ffe08a", .8]] }); b.within(body, () => { b.fill(spline([[330, 860], [480, 930], [640, 890], [800, 910], [760, 1000], [420, 1000]], 10, true), "#fff3d0", { a: .95 }); });
  for (const [x, y, r] of [[480, 690, 22], [560, 720, 24], [640, 690, 22], [720, 720, 24], [800, 730, 20], [520, 790, 20], [610, 800, 22], [700, 800, 22], [790, 810, 20]]) b.fill(circle(x, y, r, r * .85, 24), "#fff6d8", { edge: INK, b: 5 });
  yield b.item(((f) => (x, y) => .08 + .12 * f(x, y) + .06 * smooth(700, 350, x))(yield* b.bulge(60)), { rise: true, free: true, glow: .5 });
  yield leg([[800, 850], [860, 1010], [780, 1120], [850, 1260]], [160, 90, 48, 40]).item((x, y) => .14 + .08 * smooth(900, 1250, y), { rise: true, free: true, glow: .5 });
  yield leg([[380, 850], [230, 930], [170, 1080], [60, 1090]], [140, 78, 46, 38]).item((x, y) => .18 + .22 * smooth(380, 80, x), { rise: true, free: true, glow: .5 });
  const g = new Sheet(60, 40, 720, 560, 1.1); for (const [p, w] of [[[[330, 480], [390, 340], [360, 200], [250, 100]], [40, 34, 26, 8]], [[[385, 330], [500, 260], [540, 140]], [28, 22, 6]], [[[372, 230], [440, 150], [430, 60]], [24, 18, 6]], [[[300, 490], [250, 370], [170, 290], [90, 270]], [34, 28, 22, 6]], [[[235, 350], [250, 240], [200, 160]], [24, 18, 6]]]) paper(g, tube(p, w, 12), ["#fff3c0", "#f0b04a", "#b8602c"], { ink: 9 }); yield g.item((x, y) => .30 + .20 * smooth(460, 100, y), { rise: true, free: true, glow: .52 });
  const h = new Sheet(50, 390, 620, 990, 1.15); for (const [x, y, w] of [[455, 640, 40], [430, 560, 20], [470, 720, 60]]) tuft(h, x, y, w, 120, 64, FELL, 1); paper(h, tube([[430, 840], [450, 700], [400, 590], [330, 520]], [210, 160, 124, 110], 14), FELL, { ink: 11, lamp: [[410, 690, 100, "#ffe08a", .8]] }); h.fill(tube([[372, 850], [385, 720], [345, 620]], [96, 60, 10], 10), "#fff3d0"); for (const [x, y, w, l, c] of [[520, 820, 64, 110, 0], [478, 842, 76, 120, 0], [436, 850, 86, 120, 0], [330, 830, 112, 90, 1], [362, 846, 102, 120, 1], [396, 852, 92, 130, 1]]) tuft(h, x, y - 22, w, l, 62, c ? ["#fff3d0", "#ffffff"] : ["#d8501c", "#ffb04a"], c ? 1 : -1, { ink: 9 });
  for (const [w, k] of [[-30, 1], [-64, .9]]) { paper(h, spline(turned([[0, -20], [60, -46], [150, -14], [64, 30], [0, 22]], w, [390, 490], k), 8, true), ["#ffb04a", "#c8481c"], { ink: 9 }); paper(h, spline(turned([[20, -10], [62, -24], [118, -8], [62, 14]], w, [390, 490], k), 7, true), ["#ffd0c0", "#ff7a6a"], { ink: 0 }); }
  paper(h, spline([[400, 500], [360, 450], [290, 450], [220, 520], [130, 600], [116, 650], [160, 680], [250, 670], [350, 630], [410, 570]], 12, true), FELL, { ink: 12, lamp: [[310, 540, 90, "#ffe08a", .8]] }); h.fill(spline([[128, 616], [116, 652], [160, 678], [250, 668], [310, 640], [230, 624]], 8, true), "#fff3d0"); h.line(spline([[126, 610], [116, 652], [160, 680], [250, 670]], 8), 11, INK); paper(h, spline([[104, 604], [140, 580], [172, 600], [150, 632], [112, 634]], 7, true), ["#5a3a9a", "#14103a"], { ink: 7 }); h.stroke([[150, 650], [210, 648], [262, 628]], [3, 9, 2], INK);
  h.fill(spline([[236, 540], [300, 480], [372, 500], [330, 560], [272, 574]], 9, true), "#ff1430"); paper(h, spline([[256, 540], [306, 500], [354, 512], [322, 550], [280, 558]], 9, true), ["#fff8c0", "#ffc42c"], { ink: 8 }); h.fill(circle(306, 528, 19), INK); h.fill(circle(299, 521, 7), "#ffffff"); h.stroke([[236, 540], [300, 480], [384, 498]], [4, 20, 3], INK);
  yield h.item(((f) => (x, y) => .22 + .20 * smooth(440, 130, x) + .08 * f(x, y))(yield* h.bulge(70)), { rise: true, free: true, glow: .52 });
  yield maples([[870, 300, 150, .20, 20, "red"], [120, 1330, 170, .34, -20, "orange"], [560, 1480, 140, .30, 30, "red"], [900, 1430, 130, .34, 60, "gold"], [90, 160, 110, .16, -40, "red"]]);
  yield mapleFall(6, 9);
}
function* mapleRibbon() {
  yield* stage({ sky: MAPLESKY, seed: 92, spark: "#ffcf7a", light: [440, 640, 780, "#ffcf5a", .7], lights: MAPLELIGHTS, bank: mapleBank, far: (b) => { boughs(b, MAPLETREE, MAPLEWOOD); mapleSet(b, MAPLELEAVES, 15); } });
  yield ribbon({ blue: true, course: "serpent", mirror: true, seed: 61 });
  yield maples([[130, 1010, 190, .20, -20, "red"], [860, 1080, 170, .22, 24, "orange"], [860, 1440, 150, .32, -30, "red"], [150, 280, 160, .16, 10, "gold"], [420, 1540, 110, .34, 40, "orange"], [120, 1470, 110, .30, 70, "gold"]]);
  yield mapleFall(6, 19);
}
function* mapleRiver() { // Laub treibt auf dem Fluss
  yield* stage({ sky: ["#0a1a5a", "#1f5ac8", "#5ac8f0"], seed: 93, spark: "#e0f4ff", light: [488, 300, 640, "#ffcf8a", .7], lights: MAPLELIGHTS, far: (b) => { boughs(b, [[[[-100, 300], [220, 220], [560, 260], [860, 160]], [90, 66, 42, 10]], [[[300, 230], [420, 380], [400, 520]], [44, 30, 8]]], MAPLEWOOD); mapleSet(b, [[80, 240, 110], [220, 330, 100], [360, 210, 110], [420, 440, 110], [540, 300, 100], [680, 190, 110], [840, 230, 110], [940, 350, 100]], 7); waves(b, 640, 12, ["#8ae8ff", "#2a6ad8", "#1a2090"]); mapleSet(b, [[200, 760, 70], [640, 720, 60], [860, 900, 80], [420, 960, 76]], 27); } });
  yield maples([[330, 860, 230, .20, -24, "red"], [730, 1080, 210, .28, 30, "orange"], [240, 1240, 200, .32, 60, "gold"], [600, 1440, 190, .38, -50, "red"], [890, 1430, 120, .34, 10, "red"], [130, 230, 140, .16, 20, "orange"], [820, 330, 150, .18, -30, "red"]]);
  yield mapleFall(5, 29);
}
function* mapleBough() { // ein Zweig greift aus der Karte
  yield* stage({ sky: ["#2a1a0a", "#c8781c", "#ffd86a"], seed: 94, spark: "#fff6c0", light: [488, 700, 800, "#fff6b0", .8], lights: MAPLELIGHTS, bank: mapleBank, far: (b) => { mapleSet(b, [[160, 260, 90, "gold"], [820, 1100, 90, "gold"], [120, 1240, 90, "orange"], [760, 230, 90, "gold"]], 8); } });
  const b = new Sheet(-120, 100, 1100, 1300, .95); boughs(b, [[[[-120, 1160], [160, 940], [420, 780], [640, 560], [860, 420]], [130, 100, 74, 48, 12]], [[[330, 830], [360, 560], [280, 330]], [58, 38, 10]], [[[480, 740], [720, 820], [880, 960]], [50, 34, 10]]], MAPLEWOOD); mapleSet(b, [[270, 340, 130], [400, 480, 120], [250, 560, 110], [620, 460, 130], [860, 420, 130], [720, 640, 120], [560, 700, 110], [860, 940, 130], [680, 900, 110], [420, 930, 110]], 31); yield b.item(grown((x) => .06 + .14 * smooth(200, 900, x), { left: 230 }), { rise: true, glow: .5, fine: 90 });
  yield maples([[840, 300, 170, .28, 20, "red"], [300, 250, 150, .20, -20, "orange"], [860, 1080, 180, .34, 50, "red"], [180, 1330, 190, .34, -30, "red"], [560, 1290, 150, .36, 20, "gold"], [500, 420, 140, .26, 4, "red"]]);
  yield mapleFall(7, 39);
}

// ---- November: Weide, Regen, Blitz
const WILLOWLIGHTS = [[130, 60, 360, "#8fe05a"], [60, 1100, 300, "#8fc8ff"], [820, 1580, 380, "#ffcf5a"], [930, 260, 260, "#c8f07a"]];
function willow(b, x, y, l, k = 1, bend = 40) { // eine hängende Rute mit schmalen Blättern
  const p = spline([[x, y], [x + bend * .7, y + l * .3], [x + bend * .5, y + l * .66], [x - bend * .4, y + l]], 20), n = Math.round(l / (44 * k)); b.line(p, 13 * k, INK); b.line(p, 5 * k, "#d8b04a");
  for (let i = 1; i <= n; i++) { const [q, z] = p[Math.min(p.length - 1, Math.round(i / n * (p.length - 1)))], m = i % 2 ? 1 : -1, g = 92 * k * mix(1, .7, i / n), w = 90 - m * (i === n ? 0 : 34); paper(b, spline(turned([[0, 0], [g * .35, -g * .13], [g, 0], [g * .35, g * .13]], w, [q, z]), 6, true), [[0, "#0f6a4a"], [.5, "#5ac85a"], [1, "#f0ff9a"]], { ri: w, ink: 5.5 * k }); }
}
// Ruten, die oben hinter dem Rahmen beginnen und pendeln. list: je [x, y, Länge, Tiefe, Größe]
const willows = (list) => list.map(([x, y, l, z, k = 1, bend = 40], i) => { const b = new Sheet(x - 130 * k - Math.abs(bend), y - 20, x + 130 * k + Math.abs(bend), y + l + 90, .95); willow(b, x, y, l, k, bend); return hanging(b.item(grown(z, { top: 230 }), { rise: true, glow: .52, fine: 44 }), [x, 60], 0, i * 1.4, 1.1); });
const willowFar = (b, seed, xs) => { const r = random(seed); for (const x of xs) willow(b, x, -120, 500 + r() * 760, .8, (r() - .5) * 90); };
const willowTrunk = (b, m = 1) => { const X = (p) => p.map(([x, y]) => [m > 0 ? x : W - x, y]); boughs(b, [[X([[1080, 1600], [960, 1160], [1000, 760], [880, 420], [900, 60]]), [210, 160, 130, 100, 70]], [X([[900, 460], [680, 260], [420, 160], [120, 140]]), [80, 60, 40, 12]]], ["#2a1a2a", "#7a5a3a", "#ffd08a"]); };
function* rain(n, seed, c = ["#ffffff", "#a8e8ff", "#3a9ae8"], clear = [0, 0, 0, 0]) { // dicke Tropfen, die vor der Karte fallen; clear: hier keine, sonst sehen sie auf einem Gesicht wie Tränen aus
  const r = random(seed); for (let i = 0; i < n; i++) { const x = 60 + r() * 860, y = 120 + r() * 1300, l = 34 + r() * 26, z = .12 + r() * .40, w = 100; if (x > clear[0] && x < clear[2] && y > clear[1] && y < clear[3]) continue; yield single((b) => { paper(b, turned(spline([[-1.9, 0], [-.4, -.42], [.5, -.56], [1, 0], [.5, .56], [-.4, .42]], 7, true), w, [x, y], l), c, { ri: w, ink: 6 }); b.fill(turned(circle(.35, .18, .16, .16, 14), w, [x, y], l), "#ffffff"); }, x, y, l * 2.1, z, { dish: 0, fine: 6 }); }
}
const stormBank = (b) => { waves(b, 1420, 4, ["#8fe8ff", "#2a7ac8", "#142a7a"]); };
function frog(b, x, y, s) { // springt einem entgegen
  const T = (p) => p.map(([u, v]) => [x + u * s, y + v * s]), S = s * .045, c = ["#f0ff8a", "#5ad84a", "#0f7a4a"], toe = (u, v, w, k = 1) => { for (const a of [-52, -18, 18, 52]) { const [q] = turned([[.26 * k, 0]], w + a, [u, v]); paper(b, T(tube([[u, v], q], [.10 * k, .06 * k], 6)), ["#8ae85a", "#2fa84a"], { ink: S }); paper(b, T(circle(...q, .062 * k, .062 * k, 20)), ["#fff08a", "#ffb02c"], { ink: S * .8 }); } };
  for (const m of [-1, 1]) { paper(b, T(tube([[m * .30, -.10], [m * .86, -.42], [m * .62, -.80]], [.34, .26, .13], 12)), c, { ink: S, lamp: [[...T([[m * .66, -.34]])[0], s * .22]] }); paper(b, T(tube([[m * .62, -.78], [m * .86, -1.06], [m * 1.02, -1.18]], [.13, .11, .10], 8)), c, { ink: S }); toe(m * 1.02, -1.18, m > 0 ? -40 : 220, .95); }
  paper(b, T(spline([[-.50, -.10], [-.36, -.52], [0, -.66], [.36, -.52], [.50, -.10], [.40, .30], [0, .44], [-.40, .30]], 10, true)), c, { ink: S * 1.1, lamp: [[...T([[0, -.20]])[0], s * .40]] });
  for (const [u, v, q] of [[-.24, -.42, .07], [.10, -.50, .08], [.30, -.30, .06], [-.06, -.26, .06]]) b.fill(T(circle(u, v, q, q * .8, 20)), "#0f7a4a", { edge: INK, b: S * .4 });
  for (const m of [-1, 1]) { paper(b, T(tube([[m * .34, .22], [m * .70, .34], [m * .84, .66]], [.24, .18, .12], 10)), c, { ink: S }); toe(m * .85, .70, m > 0 ? 62 : 118, 1.05); }
  for (const m of [-1, 1]) paper(b, T(circle(m * .37, -.21, .215, .205, 40)), ["#f0ff8a", "#5ad84a", "#1f9a4a"], { ink: S * 1.1 }); // Augen sitzen oben auf dem Kopf
  paper(b, T(spline([[-.60, .16], [-.46, -.12], [0, -.22], [.46, -.12], [.60, .16], [.44, .46], [0, .58], [-.44, .46]], 12, true)), ["#e8ff8a", "#6ae04a", "#1f9a4a"], { ink: S * 1.2, lamp: [[...T([[0, .10]])[0], s * .42]] });
  b.within(T(spline([[-.60, .16], [-.46, -.12], [0, -.22], [.46, -.12], [.60, .16], [.44, .46], [0, .58], [-.44, .46]], 12, true)), () => b.fill(T(spline([[-.62, .26], [0, .34], [.62, .26], [.5, .7], [-.5, .7]], 8, true)), "#fffbd0")); b.stroke(T([[-.54, .20], [-.30, .32], [0, .35], [.30, .32], [.54, .20]]), [S * .5, S * 1.4, S * 1.5, S * 1.4, S * .5], INK);
  for (const m of [-1, 1]) { b.stroke(T([[m * .05, .05], [m * .08, .09]]), [S * .6, S * .6], INK); paper(b, T(circle(m * .37, -.22, .145, .140, 40)), ["#fffbd0", "#ffb52c"], { ink: S * .6 }); b.fill(T(circle(m * .37, -.20, .060, .095, 24)), INK); b.fill(T(circle(m * .37 - .035, -.255, .034, .034, 12)), "#ffffff"); }
}
function* michikaze() { // Ono no Michikaze unter dem Schirm, und der Frosch springt ab
  yield* stage({ sky: ["#050a2a", "#143a6a", "#1f8a8a"], seed: 101, spark: "#c8f4ff", light: [488, 560, 760, "#ffb04a", .75], lights: WILLOWLIGHTS, bank: stormBank, far: (b) => { willowTrunk(b, 1); willowFar(b, 5, [40, 170, 320, 470, 640]); } });
  yield willows([[70, -40, 760, .06, 1.05, 50], [920, -40, 640, .08, 1.05, -50]]);
  const u = new Sheet(-20, 30, 996, 800, 1.05), C = [500, 330], R = [440, 268], at = (a, k) => [C[0] + Math.cos(a) * R[0] * k, C[1] + Math.sin(a) * R[1] * k], n = 18, ring = (k, bow = 0) => { const p = []; for (let i = 0; i < n; i++) for (const t of [0, .5]) p.push(at((i + t) / n * 6.283, k * (t ? 1 - bow : 1))); return spline(p, 4, true); };
  paper(u, ring(1, .035), ["#ff5a2a", "#e0202a", "#a80a2a"], { ink: 13, deep: "#7a0a2a", lamp: [[C[0], C[1] + 60, 330, "#ffd23c", .9]] }); u.fill(ring(.80, .03), "#fff3c8", { edge: INK, b: 5 }); u.fill(ring(.60, .02), ["#ff5a2a", "#d81a2a"], { edge: INK, b: 5 }); u.glow(...C, 240, [[0, "#ffe68a", .9], [.6, "#ffb03c", .4], [1, "#ffb03c", 0]]);
  for (let i = 0; i < n; i++) { const a = i / n * 6.283; u.line([at(a, .05), at(a, .985)], 9, INK); u.line([at(a, .1), at(a, .97)], 3, "#ffcf5a"); u.fill(circle(...at(a, 1), 11), "#ffcf5a", { edge: INK, b: 5 }); } paper(u, circle(...C, 34, 26, 30), ["#ffe27a", "#e08a2c"], { ink: 8 });
  yield u.item((x, y) => { const d = Math.hypot((x - C[0]) / R[0], (y - C[1]) / R[1]); return -.02 + .20 * d * d; }, { rise: true, free: true, glow: .5, fine: 40 });
  const g = new Sheet(120, 620, 900, 1500, 1), robe = ["#7af0a8", "#1f9a6a", "#0c4a5a"]; // Gewand: weite Ärmel, darunter rotes Futter
  paper(g, spline([[330, 860], [230, 1010], [170, 1250], [230, 1470], [760, 1470], [830, 1250], [760, 1010], [660, 860], [500, 800]], 12, true), robe, { ink: 12, deep: "#0a2a4a", lamp: [[500, 1080, 220, "#d8ffb0", .7]] });
  for (const [x, y, q] of [[330, 1130, 58], [650, 1160, 58], [480, 1280, 60], [280, 1330, 50], [720, 1350, 50]]) { b0(g, x, y, q); }
  for (const m of [-1, 1]) { paper(g, spline([[500 + m * 20, 850], [500 + m * 120, 820], [500 + m * 60, 960], [500 - m * 40, 1080], [500 - m * 80, 1060]], 9, true), m > 0 ? ["#ff6a3a", "#d81a2a"] : ["#fff3c8", "#ffcf7a"], { ink: 9 }); }
  yield g.item(((f) => (x, y) => .04 + .10 * f(x, y))(yield* g.bulge(60)), { rise: true, free: true, glow: .5 });
  const h = new Sheet(250, 330, 760, 1010, 1.15), F = spline([[500, 560], [610, 590], [650, 690], [625, 800], [560, 880], [500, 905], [440, 880], [375, 800], [350, 690], [390, 590]], 12, true);
  paper(h, spline([[400, 600], [380, 470], [420, 380], [520, 360], [600, 400], [620, 500], [600, 600], [500, 570]], 10, true), ["#4a3f9a", "#1c1650", "#0c0a26"], { ink: 11, lamp: [[470, 460, 70, "#8a7aff", .7]] }); h.stroke([[405, 545], [500, 520], [598, 545]], [6, 14, 6], "#ffcf5a"); // Eboshi
  for (const m of [-1, 1]) paper(h, circle(500 + m * 148, 715, 28, 48, 30), ["#fff3e0", "#ffc8a8"], { ink: 9 }); paper(h, F, ["#ffffff", "#fff3dc", "#ffd9b0"], { ink: 12, lamp: [[500, 720, 130]] });
  h.within(F, () => { for (const m of [-1, 1]) { const M = (p) => p.map(([x, y]) => [500 + m * x, y]); h.stroke(M([[30, 640], [80, 606], [150, 590]]), [4, 26, 10], "#e8142e"); h.stroke(M([[36, 745], [92, 768], [150, 720]]), [3, 26, 14], "#e8142e"); h.stroke(M([[30, 790], [84, 836], [120, 800]]), [3, 20, 8], "#e8142e"); h.fill(M(circle(130, 700, 24, 90, 30)), "#e8142e", { a: .5 }); } });
  for (const m of [-1, 1]) { const M = (p) => p.map(([x, y]) => [500 + m * x, y]); h.stroke(M([[26, 668], [70, 634], [132, 622]]), [8, 24, 6], INK); paper(h, M(spline([[30, 706], [66, 680], [116, 678], [126, 700], [90, 726], [50, 724]], 8, true)), ["#ffffff", "#ffe9b0"], { ink: 8 }); h.fill(M(circle(76, 704, 19)), INK); h.fill([...circle(500 + m * 76 - 6, 698, 6)], "#ffffff"); }
  h.stroke([[486, 700], [478, 768], [500, 782], [524, 770]], [4, 9, 10, 3], INK); paper(h, spline([[452, 826], [480, 812], [500, 818], [520, 812], [548, 826], [500, 850]], 7, true), ["#ff3a3a", "#c80a2a"], { ink: 7 }); for (const w of [70, 90, 110]) tuft(h, 500, 882, w, 104, 34, ["#4a3f9a", "#0c0a26"], w > 90 ? 1 : -1, { ink: 6 }); for (const m of [-1, 1]) h.stroke([[500 + m * 16, 806], [500 + m * 66, 800], [500 + m * 104, 828]], [4, 15, 2], INK);
  yield h.item(((f) => (x, y) => .13 + .11 * f(x, y))(yield* h.bulge(70)), { rise: true, free: true, glow: .54 });
  { const b = new Sheet(560, 300, 960, 1180, 1); b.line([[640, 420], [742, 1120]], 34, INK); b.line([[640, 420], [742, 1120]], 18, ["#ffd98a"][0]); paper(b, spline([[850, 1040], [760, 930], [680, 940], [650, 1010], [700, 1080], [820, 1150]], 9, true), robe, { ink: 11, lamp: [[760, 1030, 70, "#d8ffb0", .7]] }); for (const [x, y] of [[694, 930], [702, 966], [708, 1002], [712, 1036]]) paper(b, circle(x, y, 40, 20, 24, 8), ["#fff3dc", "#ffc8a0"], { ink: 7 }); yield b.item((x, y) => .18 + .04 * smooth(1000, 500, y), { rise: true, free: true, glow: .5 }); }
  yield single((b) => frog(b, 350, 1330, 250), 350, 1290, 350, .40, { dish: .06, fine: 30, k: 1.15 });
  yield* rain(11, 6, undefined, [300, 60, 780, 1100]);
}
const b0 = (b, x, y, q) => { for (let i = 0; i < 5; i++) b.fill(turned(circle(q * .52, 0, q * .36, q * .28, 20), i * 72 - 90, [x, y]), "#ffd84a", { edge: INK, b: 4 }); b.fill(circle(x, y, q * .2), "#fff6c0", { edge: INK, b: 4 }); }; // Blüte im Stoff
function* swallow() { // steigt steil auf, die Schwanzspieße wehen nach
  yield* stage({ sky: ["#0c1a5a", "#2a6ac8", "#8fe0c8"], seed: 102, spark: "#f0fff0", light: [420, 700, 760, "#fff0a0", .75], lights: WILLOWLIGHTS, bank: stormBank, far: (b) => { willowTrunk(b, 1); willowFar(b, 9, [60, 200, 360, 520, 680]); } });
  yield willows([[110, -40, 620, .10, 1.1, 50], [880, -40, 900, .12, 1.1, -60]]);
  const B = [[0, "#8a9aff"], [.4, "#3a4ae0"], [1, "#14126a"]], D = [[0, "#4a5ae8"], [1, "#0f0c4a"]], w = -58, at = [530, 770], s = 292, T = (p) => turned(p, w, at, s), S = 9, box = () => new Sheet(-150, 130, 1130, 1560, .95), A = (a) => a + w;
  const t = box(); for (const m of [-1, 1]) { const p = T([[-.46, m * .06], [-1.0, m * .16], [-1.60, m * .30], [-2.15, m * .70]]); paper(t, tube(p, [70, 62, 34, 4], 12), B, { ri: A(180), ink: S }); t.stroke(p, [2, 6, 1], "#c8d0ff", .8); for (const q of [.05, .16]) paper(t, tube(T([[-.40, m * q], [-.86, m * (q + .10)], [-1.16, m * (q + .16)]]), [54, 50, 6], 8), D, { ink: S }); }
  yield t.item((x, y) => .20 - .22 * smooth(860, 1450, y), { rise: true, free: true, glow: .48 });
  for (const m of [-1, 1]) { const b = box(), arm = T([[.16, m * .10], [.40, m * .50], [.30, m * .98], [-.22, m * 1.42]]); plumage(b, arm, [[14, .16, 1, A(180 - m * 12), A(180 + m * -52), 210, 270, 54, D, "#6a7aff"], [12, .10, .94, A(180 - m * 14), A(180 - m * 46), 120, 130, 48, B, "#14126a"], [10, .08, .86, A(180 - m * 16), A(180 - m * 40), 66, 60, 42, [[0, "#c8d8ff"], [1, "#5a6aff"]], "#14126a"]], { edge: { w: [60, 46, 34, 8], c: ["#a8b8ff", "#3a4ae0"], deep: "#14126a" }, ink: S });
    const [c] = T([[0, 0]]), [e] = turned([[0, m]], w); yield { ...b.item((x, y) => { const q = Math.max(0, (x - c[0]) * e[0] + (y - c[1]) * e[1]) / s; return .16 + (m > 0 ? .20 : .10) * q * q * .6; }, { rise: true, free: true, glow: .5, fine: 70 }), move: (it, v) => { const k = -m * (.07 * Math.sin(v.time * 2.6) + v.swing[0] * .25), a = w * Math.PI / 180; turnAbout(it, c, .16, 0, Math.cos(a) * k, -Math.sin(a) * -k); } }; }
  const b = new Sheet(260, 200, 960, 1110, 1.15); paper(b, T(spline([[-.62, 0], [-.30, -.17], [.16, -.20], [.50, -.12], [.50, .12], [.16, .20], [-.30, .17]], 10, true)), ["#8a9aff", "#3a4ae0", "#14126a"], { ri: A(90), ink: 11, lamp: [[...T([[0, 0]])[0], 90, "#d8e8ff", .7]] });
  for (const [q, k] of [[-.30, .13], [-.14, .16], [.02, .17], [.18, .17]]) for (const m of [-.6, 0, .6]) b.stroke(T([[q + .05, (m - .28) * k], [q - .05, m * k], [q + .05, (m + .28) * k]]), [2, 8, 2], INK, .8);
  paper(b, T(circle(.62, 0, .21, .20, 40)), ["#a8b8ff", "#2a3ad0"], { ri: A(90), ink: 11 }); paper(b, T(spline([[.60, -.12], [.78, -.12], [.86, 0], [.78, .12], [.60, .12], [.66, 0]], 8, true)), ["#ff7a4a", "#e01a2a"], { ink: 7 }); paper(b, T([[.80, -.085], [.97, 0], [.80, .085]]), ["#6a5ac8", "#1a1450"], { ink: 8 }); for (const m of [-1, 1]) { b.fill(T(circle(.66, m * .135, .058, .05, 24)), "#ffd84a", { edge: INK, b: 6 }); b.fill(T(circle(.675, m * .135, .028, .028, 16)), INK); b.fill(T(circle(.69, m * .135 - .012, .010, .010, 10)), "#ffffff"); }
  yield b.item(((f) => (x, y) => .18 + .10 * f(x, y) + .16 * smooth(760, 420, y))(yield* b.bulge(60)), { rise: true, free: true, glow: .52 });
  yield willows([[330, -40, 420, .22, .95, 30], [600, 960, 520, .30, 1, -40], [150, 900, 560, .28, 1, 40]].filter(([, y]) => y < 0));
  yield* rain(10, 16, undefined, [300, 480, 860, 1050]);
}
function* willowRibbon() {
  yield* stage({ sky: ["#0a1a3a", "#1f4a7a", "#5a8a8a"], seed: 103, spark: "#e0fff0", light: [488, 600, 760, "#c8f07a", .5], lights: WILLOWLIGHTS, bank: stormBank, far: (b) => { willowTrunk(b, -1); willowFar(b, 13, [330, 480, 640, 790, 920]); } });
  yield ribbon({ course: "fall", seed: 71 });
  yield willows([[90, -40, 980, .16, 1.15, 50], [230, -40, 560, .10, 1, 40], [900, -40, 1120, .20, 1.15, -60], [770, -40, 620, .12, 1, -40]]);
  yield* rain(7, 26);
}
function* thunder() { // die Trommel des Donnergotts, seine Klaue und der Blitz
  yield night("#12040e", "#4a0a1e", "#a81e1e", 104, "#ffcf5a"); yield halo(488, 700, 820, "#ff7a2c", -.56, .75);
  { const b = new Sheet(-200, -160, 1176, 1760, .85); willowFar(b, 19, [40, 160, 290, 860, 960]); clouds(b, [[-20, 240, 170, 1, .7], [190, 190, 140, -1, .7], [380, 250, 110, 1, .7], [820, 1210, 150, -1, .7], [1000, 1150, 180, 1, .7]], ["#8a7ac8", "#3a2a7a", "#1a1040"], "#0c0826"); yield b.item((x, y) => -.34 + .10 * smooth(400, 1500, y), { glow: .5 }); }
  { const b = new Sheet(-230, 900, 1206, 1860, .75); clouds(b, [[-60, 1560, 210, 1, .7], [220, 1620, 190, -1, .7], [540, 1610, 200, 1, .66], [840, 1600, 200, -1, .7], [1110, 1560, 210, 1, .7]], ["#ffb06a", "#d83a2a", "#5a0a2a"], "#3a061c"); yield b.item(-.18, { glow: .5 }); } yield frame("#1a0a14", [[130, 60, 360, "#ff5a3a"], [60, 1100, 300, "#ffcf5a"], [820, 1580, 380, "#ff8a3a"], [930, 260, 260, "#ffe06a"]]);
  yield willows([[70, -40, 700, .06, 1, 40], [910, -40, 1180, .10, 1.05, -50]]);
  const d = new Sheet(60, 590, 690, 1210, 1.1), C = [372, 900], R = 282; paper(d, circle(...C, R), ["#ff5a2a", "#c41424", "#5a0820"], { ink: 14, lamp: [[C[0], C[1], R, "#ffb04a", .6]] }); for (let i = 0; i < 20; i++) { const [q] = turned([[R * .90, 0]], i * 18, C); paper(d, circle(...q, 17), ["#fff0a0", "#e8902c"], { ink: 6 }); } paper(d, circle(...C, R * .79), ["#fffbe0", "#ffe9b0", "#ffc87a"], { ink: 11, lamp: [[C[0], C[1], R * .6]] });
  for (let i = 0; i < 3; i++) { const p = []; for (let j = 0; j <= 9; j++) { const a = (i * 120 + j * 15) * Math.PI / 180, q = R * mix(.35, .62, j / 9); p.push([C[0] + Math.cos(a) * q, C[1] + Math.sin(a) * q]); } const h = p[0]; d.stroke(p, [R * .42, R * .30, R * .20, R * .10, 2].map((k) => k + 8), INK); d.fill(circle(...h, R * .235), INK); d.stroke(p, [R * .38, R * .26, R * .16, R * .06, 0], "#d4142a"); d.fill(circle(...h, R * .20), ["#ff5a3a", "#c80a24"]); }
  yield d.item((x, y) => { const q = Math.min(1, Math.hypot(x - C[0], y - C[1]) / R); return .06 + .20 * Math.sqrt(Math.max(0, 1 - q * q * .9)); }, { rise: true, free: true, glow: .54, fine: 50 });
  const z = new Sheet(20, 150, 960, 1700, 1), bolt = [[690, 250], [560, 690], [690, 680], [560, 1060], [700, 1045], [590, 1600], [900, 930], [765, 945], [890, 560], [770, 575], [850, 250]]; z.line(bolt, 44, "#ff7a1c", .35, true); paper(z, bolt, ["#ffe25a", "#ffd02c", "#ff9a1c"], { ink: 15, lamp: [[730, 800, 200, "#ffffff", .7]] }); z.line([[760, 270], [645, 640], [800, 630], [650, 1010], [800, 990], [650, 1420]], 12, "#ffffff"); yield z.item((x, y) => .20 + .30 * smooth(200, 1600, y), { rise: true, free: true, glow: .75 });
  const h = new Sheet(400, 20, 1130, 760, 1.05), RED = ["#ff9a5a", "#e8281e", "#8a0a24"], fing = (p, k) => { paper(h, tube(p, [108 * k, 92 * k, 74 * k], 12), RED, { ink: 11, lamp: [[...p[1], 50 * k, "#ffd08a", .8]] }); const [a, c] = p.slice(-2), w = Math.atan2(c[1] - a[1], c[0] - a[0]) * 180 / Math.PI; tuft(h, ...c, w, 130 * k, 66 * k, ["#ffcf7a", "#fffbe0", "#ffffff"], -1, { ink: 9 }); };
  paper(h, tube([[1180, 120], [1000, 230], [850, 300]], [250, 220, 170], 14), RED, { ink: 12, lamp: [[980, 240, 110, "#ffb06a", .8]] }); fing([[800, 360], [820, 480], [760, 570]], .9); fing([[760, 370], [700, 510], [600, 560]], 1); fing([[740, 330], [610, 420], [510, 430]], 1.02); fing([[770, 260], [660, 220], [560, 270]], .92);
  paper(h, spline([[900, 190], [780, 190], [700, 270], [710, 380], [800, 430], [900, 400]], 10, true), RED, { ink: 11, lamp: [[800, 300, 90, "#ffd08a", .8]] }); for (const k of [0, 1]) paper(h, tube([[930 + k * 66, 130 - k * 30], [980 + k * 66, 250 - k * 36], [960 + k * 66, 380 - k * 30]], [44, 56, 44], 10), ["#fff0a0", "#ffb02c", "#c8601c"], { ink: 10 });
  yield h.item(((f) => grown((x, y) => .24 + .08 * f(x, y) + .14 * smooth(800, 550, x), { right: 760 }))(yield* h.bulge(60)), { rise: true, glow: .5, fine: 90 });
  yield* rain(5, 36, ["#ffffff", "#ffe9a0", "#ffa02c"]);
}

// ---- Dezember: Paulownie und Phönix
const KIRISKY = ["#1a0a3a", "#4a1a8a", "#c84a6a"], KIRILIGHTS = [[130, 60, 360, "#ffcf5a"], [60, 1100, 300, "#c88aff"], [820, 1580, 380, "#8fe05a"], [930, 260, 260, "#ffcf5a"]];
function kiriLeaf(b, x, y, l, w, c = ["#0c4a3a", "#2f9a4a", "#e0f08a"]) { // groß, mit drei Spitzen
  const S = Math.max(6, l * .032), h = [[.02, -.10], [-.06, -.30], [.12, -.50], [.40, -.66], [.44, -.44], [.66, -.36], [.84, -.18], [1.08, 0]], o = [...h, ...h.slice(0, -1).reverse().map(([a, q]) => [a, -q])]; paper(b, spline(turned([[.06, 0], ...o], w, [x, y], l), 6, true), c, { ri: w, ink: S, lamp: [[...turned([[.34, 0]], w, [x, y], l)[0], l * .4, "#f0ffa0", .6]] });
  b.stroke(turned([[.06, 0], [.5, 0], [.94, 0]], w, [x, y], l), [S * 1.1, S * .8, 1], INK); for (const m of [-1, 1]) { b.stroke(turned([[.10, 0], [.26, m * .28], [.38, m * .52]], w, [x, y], l), [S * .9, S * .7, 1], INK); b.stroke(turned([[.34, 0], [.50, m * .18], [.62, m * .28]], w, [x, y], l), [S * .7, S * .6, 1], INK); b.stroke(turned([[.56, 0], [.68, m * .10], [.78, m * .15]], w, [x, y], l), [S * .6, S * .5, 1], INK); }
}
const BELL = { violet: ["#fff0ff", "#d88aff", "#7a2ae0"], white: ["#ffffff", "#f0e0ff", "#b88af0"], gold: ["#fffbd0", "#ffd24a", "#f0801c"] };
function bells(b, x, y, l, w = -90, c = "violet") { // Blütenrispe: unten Glocken, oben Knospen
  const T = (p, a, o, k) => turned(p, a, o, k), S = Math.max(5, l * .022), at = (t) => T([[l * t, 0]], w, [x, y])[0]; b.stroke([at(0), at(.5), at(.95)], [l * .06, l * .05, l * .03].map((k) => k + S * 2), INK); b.stroke([at(0), at(.5), at(.95)], [l * .06, l * .05, l * .03], "#8ac84a");
  for (const [t, q, k] of [[.92, 0, .12], [.80, -42, .13], [.78, 42, .13]]) paper(b, circle(...T([[l * k * .6, 0]], w + q, at(t))[0], l * k * .62, l * k * .56, 24), ["#ffe27a", "#e89a2c"], { ink: S });
  for (const [t, q, k] of [[.60, -40, .24], [.60, 40, .24], [.40, -56, .30], [.40, 56, .30], [.62, 0, .24], [.16, -70, .34], [.16, 70, .34], [.36, 0, .30]]) { const g = l * k, o = at(t), a = w + q; paper(b, T(spline([[0, -.13], [.44, -.20], [.70, -.30], [.82, -.52], [1.02, -.44], [1.04, -.20], [1.20, 0], [1.04, .20], [1.02, .44], [.82, .52], [.70, .30], [.44, .20], [0, .13]], 6, true), a, o, g), [...BELL[c]].reverse(), { ri: a, ink: S }); for (const [m, e] of [[-1, .40], [0, 0], [1, .40]]) b.stroke(T([[.30, m * .06], [.62, m * .14], [.94, m * e]], a, o, g), [1, g * .06, 1], c === "white" ? "#8a4ae0" : "#ffe9ff", .85); b.stroke(T([[.70, -.30], [.76, 0], [.70, .30]], a, o, g), [1, S * .8, 1], INK, .8); paper(b, T(spline([[-.06, -.14], [.16, -.20], [.24, 0], [.16, .20], [-.06, .14]], 6, true), a, o, g), ["#c8f07a", "#3a9a4a"], { ink: S * .8 }); }
}
const kiriLeaves = (list) => list.map(([x, y, l, w, z, c]) => { const b = new Sheet(x - l * 1.15, y - l * 1.15, x + l * 1.15, y + l * 1.15, 1); kiriLeaf(b, x, y, l, w, c); return b.item((p, q) => z + .14 * Math.pow(Math.hypot(p - x, q - y) / l, 2), { rise: true, free: true, glow: .5, fine: 26 }); });
const kiriFlowers = (list) => list.map(([x, y, l, w, z, c]) => { const b = new Sheet(x - l * 1.1, y - l * 1.1, x + l * 1.1, y + l * .45, 1.05); bells(b, x, y, l, w, c); return hanging(b.item((p, q) => z + .10 * smooth(y, y - l, q), { rise: true, free: true, glow: .52, fine: 20 }), [x, y], z, x * .01, .7); });
const kiriFar = (seed, list, c) => (b) => { const r = random(seed); for (const [x, y, l] of list) { for (const a of [150, 30, 90]) kiriLeaf(b, x, y, l, a + (r() - .5) * 24, c); for (const [a, k] of [[-125, .72], [-55, .72], [-90, 1]]) bells(b, x, y, l * k * 1.05, a); } };
const kiriBank = (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#ffe9b0", "#ffa86a", "#a84ac8"], "#4a1a8a");
const kiriFall = (n, seed) => falling(n, seed, roundPetal, BELL.violet, { size: [22, 38] });
function* phoenix() { // landet, die Schwanzfedern kommen nach vorn
  yield* stage({ sky: ["#0a0a3a", "#3a1a8a", "#e0502c"], seed: 111, spark: "#ffe07a", light: [500, 640, 820, "#ffcf4a", .9], lights: KIRILIGHTS, bank: kiriBank, far: kiriFar(4, [[110, 1180, 170], [890, 1130, 150]]) });
  const FAR = [[0, "#ffcf4a"], [.4, "#ff5a2a"], [1, "#a80a3a"]], NEAR = [[0, "#ffe27a"], [.35, "#ff8a2c"], [.75, "#ff2a3a"], [1, "#a81a9a"]], COV = [[0, "#fff6b0"], [1, "#ffb02c"]], GRN = [[0, "#fffbb0"], [.5, "#5ae08a"], [1, "#0f7a8a"]];
  const f = new Sheet(-140, -40, 760, 960, 1); plumage(f, [[470, 800], [420, 620], [380, 460], [280, 310]], [[13, .10, 1, -20, -158, 210, 270, 64, FAR, "#ffcf5a"], [11, .10, .95, -30, -150, 120, 140, 56, COV, "#c8501c"], [9, .10, .85, -36, -140, 66, 66, 48, GRN, "#0f5a5a"]], { edge: { w: [60, 48, 36, 10], c: ["#fff0a0", "#ff9a2c"], deep: "#c8301c" } });
  yield { ...f.item((x, y) => .02 + .16 * smooth(420, 60, x), { rise: true, free: true, glow: .5 }), move: (it, v) => turnAbout(it, [470, 800], .02, .04 * Math.sin(v.time * 1.4) + v.swing[0] * .1, v.swing[1] * .3, .06 * Math.sin(v.time * 1.4 + .5)) };
  const tails = [[[[640, 880], [850, 900], [960, 1060], [950, 1290], [830, 1420]], .24, GRN], [[[560, 900], [560, 1080], [450, 1200], [280, 1200], [150, 1080]], .28, FAR], [[[620, 900], [770, 1010], [810, 1200], [700, 1380], [500, 1440]], .34, NEAR], [[[590, 910], [660, 1060], [630, 1230], [470, 1330], [270, 1350]], .42, GRN]];
  let k = 0; for (const [p, z, c] of tails) { const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]), b = new Sheet(Math.min(...xs) - 150, Math.min(...ys) - 130, Math.max(...xs) + 150, Math.max(...ys) + 150, 1), q = spline(p, 9), n = q.length - 1;
    for (let i = 3; i <= n; i += 1) { const [x, y] = q[i], [u, v] = q[Math.max(0, i - 1)], w = Math.atan2(y - v, x - u) * 180 / Math.PI, g = mix(52, 104, i / n); for (const m of [-1, 1]) paper(b, tube(turned([[0, 0], [g * .55, m * g * .20], [g, m * g * .62]], w, [x, y]), [g * .16, g * .26, 1], 6), c, { ri: w, ink: 5 }); }
    b.stroke(p, [30, 22, 18], INK); b.stroke(p, [16, 10, 7], "#fff0a0"); const [ex, ey] = p[p.length - 1], [bx, by] = q[n - 2], w = Math.atan2(ey - by, ex - bx) * 180 / Math.PI, [cx, cy] = turned([[46, 0]], w, [ex, ey])[0]; for (const [g, o] of [[96, c], [66, ["#fff6b0", "#ffb52c"]], [44, ["#5ac8ff", "#1a3ad0"]], [22, ["#ff5a4a", "#d80a2a"]]]) paper(b, spline(turned([[-1.1, 0], [-.4, -.72], [.4, -.80], [1, 0], [.4, .80], [-.4, .72]], w, [cx, cy], g), 7, true), o, { ri: w, ink: 7 });
    const o = p[0], phase = k++ * 1.3; yield { ...b.item((x, y) => .04 + z * smooth(60, 640, Math.hypot(x - o[0], y - o[1])), { rise: true, free: true, glow: .52, fine: 60 }), move: (it, v) => turnAbout(it, o, .04, .035 * Math.sin(v.time * 1.1 + phase) + v.swing[0] * .25, v.swing[1] * .3, .05 * Math.sin(v.time * .9 + phase)) }; }
  const b = new Sheet(90, 380, 760, 1010, 1.15), body = spline([[380, 700], [470, 680], [590, 760], [690, 870], [640, 930], [500, 940], [390, 880], [340, 780]], 12, true); paper(b, body, ["#ffcf4a", "#ff6a2c", "#c81a3a"], { ink: 11, lamp: [[480, 810, 130]] }); for (let j = 0; j < 4; j++) for (let i = 0; i <= 3; i++) tuft(b, 420 + j * 52 + i * 12, 745 + i * 48 + j * 14, 28 + j * 4, 74, 50, j % 2 ? COV : [[0, "#ff8a2c"], [1, "#ffe27a"]], 1, { ink: 6 });
  paper(b, tube([[430, 830], [370, 740], [350, 640], [290, 560]], [190, 136, 96, 84], 14), ["#fff0a0", "#ffa02c", "#ff4a2a"], { ink: 11, lamp: [[380, 720, 90]] }); for (const [x, y, w, l] of [[330, 610, 70, 70], [380, 620, 88, 70], [350, 670, 74, 80], [410, 690, 92, 80], [360, 740, 70, 90], [430, 760, 84, 90], [390, 810, 66, 90]]) tuft(b, x, y, w, l, 50, GRN, 1, { ink: 6 });
  for (const [w, l] of [[-28, 170], [-52, 190], [-76, 160]]) { tuft(b, 318, 520, w, l, 40, NEAR, -1, { ink: 7 }); const [q] = turned([[l * .98, l * .10]], w, [318, 520]); paper(b, circle(...q, 21), ["#fff6b0", "#ffb02c"], { ink: 6 }); }
  paper(b, spline([[360, 560], [340, 490], [270, 470], [214, 510], [210, 570], [260, 606], [330, 604]], 10, true), ["#fff0a0", "#ff9a2c"], { ink: 11, lamp: [[290, 530, 60]] }); paper(b, spline([[222, 516], [170, 530], [128, 590], [136, 640], [170, 604], [226, 590]], 8, true), ["#ffe27a", "#e8601c"], { ink: 9 }); b.stroke([[222, 562], [180, 570], [142, 622]], [3, 8, 2], INK); for (const w of [80, 104]) tuft(b, 236, 600, w, 70, 34, ["#ff5a3a", "#c80a24"], 1, { ink: 6 });
  b.fill(spline([[244, 536], [290, 500], [344, 510], [320, 546], [274, 556]], 8, true), "#e8142e"); paper(b, spline([[256, 536], [290, 512], [326, 520], [306, 542], [276, 546]], 8, true), ["#fffbd0", "#ffd02c"], { ink: 7 }); b.fill(circle(292, 529, 12), INK); b.fill(circle(288, 525, 4.5), "#ffffff");
  yield b.item(((f) => (x, y) => .08 + .12 * f(x, y) + .16 * smooth(420, 160, x))(yield* b.bulge(60)), { rise: true, free: true, glow: .52 });
  const n = new Sheet(380, -70, 1130, 1060, 1); plumage(n, [[500, 850], [640, 680], [700, 490], [670, 300]], [[15, .10, 1, 66, -100, 230, 290, 66, NEAR, "#ffe27a"], [13, .08, .96, 60, -90, 140, 160, 58, COV, "#c8501c"], [11, .06, .90, 54, -84, 78, 80, 50, GRN, "#0f5a5a"]], { edge: { w: [96, 66, 46, 12], c: ["#fff0a0", "#ff8a2c"], deep: "#c8301c", lamp: [[560, 760, 60]] } });
  yield { ...n.item((x, y) => .16 + .16 * smooth(620, 1000, x) + .06 * smooth(500, 100, y), { rise: true, free: true, glow: .5 }), move: (it, v) => turnAbout(it, [500, 850], .16, -.04 * Math.sin(v.time * 1.4) + v.swing[0] * .1, v.swing[1] * .3, -.07 * Math.sin(v.time * 1.4 + .5)) };
  yield* kiriFall(7, 5);
}
function* kiriTall() { // das Zeichen selbst: drei Blätter, drei Rispen
  yield* stage({ sky: KIRISKY, seed: 112, spark: "#ffe0ff", light: [488, 760, 800, "#ffb06a", .75], lights: KIRILIGHTS, bank: kiriBank, far: kiriFar(9, [[150, 420, 130], [850, 380, 130]]) });
  yield kiriLeaves([[470, 960, 420, 158, .04], [506, 960, 420, 22, .04], [488, 990, 440, 90, .10]]);
  yield kiriFlowers([[400, 930, 480, -112, .10, "violet"], [576, 930, 480, -68, .10, "violet"], [488, 960, 680, -90, .20, "white"]]);
  yield* kiriFall(8, 15);
}
function* kiriGold() { // Goldgrund, Herbstlaub
  yield* stage({ sky: ["#8a2a0a", "#e8901c", "#ffe07a"], seed: 113, spark: "#fffbd0", light: [488, 700, 800, "#fff6b0", .8], lights: KIRILIGHTS, bank: (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#ffffff", "#ffd86a", "#e8701c"], "#8a2a0a"), far: kiriFar(14, [[820, 330, 150], [140, 1240, 140]]) });
  yield kiriLeaves([[270, 640, 300, 170, .06], [300, 650, 310, 80, .08], [690, 1190, 320, 100, .16], [700, 1180, 310, 10, .14], [670, 1180, 300, 190, .14]]);
  yield kiriFlowers([[230, 630, 330, -118, .10, "white"], [340, 630, 420, -76, .14, "violet"], [630, 1160, 360, -116, .20, "violet"], [760, 1160, 360, -64, .20, "violet"], [695, 1180, 520, -90, .28, "white"]]);
  yield* kiriFall(8, 25);
}
function* kiriNight() { // Winternacht, es schneit
  yield* stage({ sky: ["#040a2a", "#123a8a", "#3a8ad8"], seed: 114, spark: "#e8f4ff", light: [488, 560, 760, "#a8d8ff", .6], lights: [[130, 60, 360, "#8fc8ff"], [60, 1100, 300, "#c88aff"], [820, 1580, 380, "#8fe8ff"], [930, 260, 260, "#c8e8ff"]], bank: (b) => clouds(b, [[-60, 1620, 190, 1, .7], [220, 1650, 190, -1, .7], [540, 1640, 190, 1, .66], [840, 1650, 190, -1, .7], [1120, 1620, 190, 1, .7]], ["#ffffff", "#c8e8ff", "#5a8ae0"], "#1a3a9a"), far: kiriFar(24, [[180, 1060, 150], [860, 1180, 140]]) });
  yield kiriLeaves([[660, 560, 320, 10, .06], [640, 580, 330, 95, .08], [620, 560, 320, 185, .06], [270, 1250, 260, 170, .16], [300, 1260, 270, 75, .18]]);
  yield kiriFlowers([[560, 540, 330, -122, .12, "white"], [720, 540, 330, -58, .12, "white"], [640, 560, 480, -90, .18, "violet"], [220, 1230, 270, -116, .24, "violet"], [340, 1230, 330, -74, .28, "white"]]);
  yield* falling(16, 35, (g) => circle(0, 0, g, g, 24), ["#ffffff", "#ffffff", "#a8d8ff"], { size: [9, 24], ink: 5, from: [30, 60] });
}

const DECK = { "01-hikari": crane, "01-tanzaku": pineRibbon, "01-kasu-1": pineTree, "01-kasu-2": pineSea, "02-tane": warbler, "02-tanzaku": plumRibbon, "02-kasu-1": plumClouds, "02-kasu-2": plumRain, "03-hikari": curtain, "03-tanzaku": cherryRibbon, "03-kasu-1": cherryTree, "03-kasu-2": cherryRiver, "04-tane": cuckoo, "04-tanzaku": wistRibbon, "04-kasu-1": wistCurtain, "04-kasu-2": wistPond, "05-tane": bridge, "05-tanzaku": irisRibbon, "05-kasu-1": irisBank, "05-kasu-2": irisNight, "06-tane": butterflies, "06-tanzaku": peonyRibbon, "06-kasu-1": peonyGreat, "06-kasu-2": peonyGarden,
  "07-tane": boar, "07-tanzaku": cloverRibbon, "07-kasu-1": cloverHills, "07-kasu-2": cloverWind, "08-hikari": moon, "08-tane": geese, "08-kasu-1": reedWind, "08-kasu-2": reedNight,
  "09-tane": cup, "09-tanzaku": kikuRibbon, "09-kasu-1": kikuGreat, "09-kasu-2": kikuBush, "10-tane": deer, "10-tanzaku": mapleRibbon, "10-kasu-1": mapleRiver, "10-kasu-2": mapleBough,
  "11-hikari": michikaze, "11-tane": swallow, "11-tanzaku": willowRibbon, "11-kasu": thunder, "12-hikari": phoenix, "12-kasu-1": kiriTall, "12-kasu-2": kiriGold, "12-kasu-3": kiriNight };
export default Object.fromEntries(Object.entries(DECK).map(([id, card]) => [id, function* () { yield* card(); return LOOK; }]));
