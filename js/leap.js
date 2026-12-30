// Kartendesigns, aus denen etwas heraustritt („Nebuta“, „Blech“, „Kanzashi“ und „Wolle“): In der Großansicht ist die Karte ein Fenster, hinter dem es in die Tiefe geht, und davor stehen
// echte Körper. Neigt man sie, kommen sie einem entgegen und schwingen nach. Wie die Stoffe aussehen, steht in js/leap-glsl.js, was auf den Karten ist, in js/leap-<design>.js,
// gezeichnet mit js/leap-draw.js. js/foil.js lädt all das erst, wenn eine solche Karte groß zu sehen ist; überall sonst liegen fertige Bilder. Auch die malt dieses Skript, in
// tools/leap/karten.py.
//
// Eine Karte ist eine Liste von Teilen, von hinten nach vorn; jedes liefert die Funktion der Karte mit yield, dazwischen darf der Browser Luft holen:
//   mesh    Form, aus grid() oder Sheet.item() · canvas: das Bild darauf · kind: Stoff, s. KINDS in js/leap-glsl.js
//   rows    mehrere Stück derselben Form, je eines aus place() · cols, more: je Stück Farbe und Eigenes (more[0]: hebt sich beim Heraustreten so weit)
//   rise    was vor der Karte steht, tritt mit pop heraus, von REST bis 1 · free: nicht nur im Fenster zu sehen · solid: verdeckt auch, was danach gemalt wird
//   cast    false: wirft keinen Schatten · glow: leuchtet selbst · gloss: Glanz · move(teil, { pop, time, swing }): bewegt es vor jedem Bild
// Zurück gibt sie { night, sun, win, winR, soft }: Farbe von Schatten und Licht, das Fenster in Zeichenmaßen, seine runden Ecken, wie weich Schatten sind.
import { cross, H, norm, ort, place, TALL, W } from "./leap-draw.js";
import { eyeAt, PAD } from "./foil-glsl.js";
import { fragment, SHADE, VERTEX, MILD } from "./leap-glsl.js";

export const REST = .30;       // so weit steht alles schon heraus, wenn die Karte gerade liegt; so zeigen es auch die fertigen Bilder
const MOST = 14;               // Grad Neigung, bei denen alles ganz heraustritt, s. TILT in js/viewer.js
const LIGHT = norm([-.5, .85, 1.25]), SHADOW = [1536, 384, 128], RAD = Math.PI / 180;
const HALF = [.5 + PAD, (TALL / 2) * (1 + 2 * PAD / 1.63867)];
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const frame = () => new Promise(requestAnimationFrame);

// ---- Was sich alle Karten teilen, je WebGL-Bereich
const kits = new WeakMap();
function kitOf(gl) {
  let kit = kits.get(gl);
  if (kit && gl.isTexture(kit.views[0].deep)) return kit;
  const views = SHADOW.map((size) => { // was die Lampe sieht: wie weit weg alles ist
    const deep = gl.createTexture(), target = gl.createFramebuffer();
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, deep);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, size, size);
    for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, name, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, deep, 0);
    gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
    return { deep, target, size };
  });
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  const compare = gl.createSampler();
  for (const [name, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.samplerParameteri(compare, name, value);
  kit = { views, compare, programs: new Map(), open: 0, sharp: gl.getExtension("EXT_texture_filter_anisotropic") };
  kits.set(gl, kit);
  return kit;
}
function program(gl, kit, id) {
  if (kit.programs.has(id)) return kit.programs.get(id);
  const p = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, id === "mild" ? MILD[0] : VERTEX], [gl.FRAGMENT_SHADER, id === "mild" ? MILD[1] : id === "shade" ? SHADE : fragment(id, 14, LIGHT[2])]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, source);
    gl.compileShader(s);
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  const made = { p, at: null };
  kit.programs.set(id, made);
  return made;
}
async function linked(gl, made, id) { // das Übersetzen dauert; wo es geht, wartet niemand darauf
  const parallel = gl.getExtension("KHR_parallel_shader_compile");
  while (parallel && !made.at && !gl.isContextLost() && !gl.getProgramParameter(made.p, parallel.COMPLETION_STATUS_KHR)) await frame();
  if (made.at) return;
  if (!gl.getProgramParameter(made.p, gl.LINK_STATUS)) throw new Error(`${id}: ${gl.getProgramInfoLog(made.p)} ${gl.getAttachedShaders(made.p).map((s) => gl.getShaderInfoLog(s)).join(" ")}`);
  made.at = {};
  for (let i = 0, n = gl.getProgramParameter(made.p, gl.ACTIVE_UNIFORMS); i < n; i++) { const { name } = gl.getActiveUniform(made.p, i); made.at[name] = gl.getUniformLocation(made.p, name); }
}
// Das Bild, in das gemalt wird: mit weichen Kanten (vierfach), danach in ein gewöhnliches übertragen
function surface(gl, kit, w, h) {
  if (kit.w === w && kit.h === h) return;
  drop(gl, kit);
  const buffer = (kind, format) => { const b = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, 4, format, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, kind, gl.RENDERBUFFER, b); return b; };
  Object.assign(kit, { w, h, many: gl.createFramebuffer(), one: gl.createFramebuffer(), picture: gl.createTexture() });
  gl.bindFramebuffer(gl.FRAMEBUFFER, kit.many);
  kit.buffers = [buffer(gl.COLOR_ATTACHMENT0, gl.RGBA8), buffer(gl.DEPTH_ATTACHMENT, gl.DEPTH_COMPONENT24)];
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, kit.picture);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, kit.one);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, kit.picture, 0);
  Object.assign(kit, { mild: gl.createFramebuffer(), smoothed: null });
}
// Dasselbe Bild noch einmal, um far Bildpunkte geglättet
function mild(gl, kit, w, h, far) {
  gl.bindFramebuffer(gl.FRAMEBUFFER, kit.mild);
  if (!kit.smoothed) {
    kit.smoothed = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, kit.smoothed);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, kit.smoothed, 0);
  }
  const { p, at } = kit.programs.get("mild");
  gl.useProgram(p);
  gl.bindTexture(gl.TEXTURE_2D, kit.picture);
  gl.uniform1i(at.tex, 0); gl.uniform2f(at.far, far / w, far / h);
  gl.viewport(0, 0, w, h);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  return kit.smoothed;
}
function drop(gl, kit) {
  if (!kit.w) return;
  kit.buffers.forEach((b) => gl.deleteRenderbuffer(b));
  for (const f of [kit.many, kit.one, kit.mild]) gl.deleteFramebuffer(f);
  gl.deleteTexture(kit.picture); gl.deleteTexture(kit.smoothed);
  kit.w = kit.h = 0;
}

// ---- Ein Teil auf der Grafikkarte
function load(gl, kit, it) {
  const m = it.mesh, usage = it.move ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW;
  it.kind ||= "paint";
  it.count = it.rows?.length || 1;
  it.rows = new Float32Array((it.rows || [place([0, 0, 0])]).flat());
  it.buffers = [];
  it.vao = gl.createVertexArray();
  gl.bindVertexArray(it.vao);
  const fill = (data, how = gl.STATIC_DRAW, target = gl.ARRAY_BUFFER) => { const b = gl.createBuffer(); gl.bindBuffer(target, b); gl.bufferData(target, data, how); it.buffers.push(b); return b; };
  const feed = (at, size, stride = 0, from = 0, each = 0) => { gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, size, gl.FLOAT, false, stride, from); gl.vertexAttribDivisor(at, each); };
  it.points = fill(m.p, usage); feed(0, 3);
  it.normals = fill(m.n, usage); feed(1, 3);
  fill(m.uv); feed(2, 2);
  it.places = fill(it.rows, usage); for (let i = 0; i < 3; i++) feed(3 + i, 4, 48, i * 16, 1);
  const each = (list, one) => new Float32Array((list || Array(it.count).fill(one)).flat());
  fill(each(it.cols, it.col || [1, 1, 1, 1])); feed(6, 4, 0, 0, 1);
  fill(each(it.more, it.one || [0, 0, 0, 0])); feed(7, 4, 0, 0, 1);
  fill(m.idx, gl.STATIC_DRAW, gl.ELEMENT_ARRAY_BUFFER);
  gl.bindVertexArray(null);
  if (it.canvas) {
    it.tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, it.tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, it.canvas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); // js/foil.js braucht es so
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
    if (kit.sharp) gl.texParameterf(gl.TEXTURE_2D, kit.sharp.TEXTURE_MAX_ANISOTROPY_EXT, 8);
    it.canvas.width = it.canvas.height = 0; // gibt den Speicher sofort frei, iOS täte es lange nicht
    it.canvas = null;
  }
  return it;
}
function unload(gl, it) { it.buffers.forEach((b) => gl.deleteBuffer(b)); gl.deleteVertexArray(it.vao); if (it.tex) gl.deleteTexture(it.tex); }
const refill = (gl, buffer, data) => { gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.bufferSubData(gl.ARRAY_BUFFER, 0, data); };

const spring = (k, c, value = 0) => ({ value, speed: 0, step(to, dt) { this.speed += ((to - this.value) * k - this.speed * c) * dt; this.value += this.speed * dt; } });

// Baut eine Karte auf. ready: Sie ist fertig · failed: Es geht hier nicht · draw(): malt sie und liefert das Bild, um PAD größer als die Karte und oben beginnend, wie ein Kartenbild
export function openLeap(gl, design, card) {
  const kit = kitOf(gl), items = [];
  let look = null, closed = false, then = 0;
  const out = spring(120, 9, REST), sideways = spring(70, 4.6), upward = spring(70, 4.6);
  kit.open++;
  const leap = {
    ready: false, failed: false,
    get still() { return calm.matches; },
    close() {
      if (closed) return;
      closed = true;
      items.forEach((it) => unload(gl, it));
      if (!--kit.open) drop(gl, kit);
    },
    // turnX, turnY: Neigung in Grad · time: Sekunden · force: wie weit sie sich schon rührt, 0 (wie das fertige Bild) bis 1
    draw(w, h, turnX, turnY, time, force) {
      const strong = Math.min(1, Math.hypot(turnX, turnY) / (MOST * .55)), to = REST + (1 - REST) * strong * strong * (3 - 2 * strong), dt = Math.min(Math.max(time - then, 0), .05);
      then = time;
      if (calm.matches) { out.value = to; sideways.value = turnY; upward.value = turnX; }
      else for (let i = 0; i < 4; i++) { out.step(to, dt / 4); sideways.step(turnY, dt / 4); upward.step(turnX, dt / 4); }
      const pop = Math.max(0, REST + (out.value - REST) * force), swing = [(sideways.value - turnY) / MOST * .55 * force, (turnX - upward.value) / MOST * .55 * force];
      return paint(gl, kit, look, items, { w, h, turnX, turnY, pop, time: calm.matches ? 0 : time, swing });
    },
  };
  (async () => {
    const { default: deck } = await import(`./leap-${design}.js`);
    const wait = [program(gl, kit, "shade"), program(gl, kit, "table"), program(gl, kit, "mild")]; // fangen schon an zu übersetzen
    const make = deck[card]();
    let start = performance.now();
    for (;;) {
      const { done, value } = make.next();
      if (closed || gl.isContextLost()) return;
      if (done) { look = value; break; }
      for (const it of [value].flat()) { items.push(load(gl, kit, it)); wait.push(program(gl, kit, it.kind)); }
      if (performance.now() - start > 10) { await frame(); start = performance.now(); }
      if (closed) return;
    }
    items.unshift(load(gl, kit, table()));
    for (const made of new Set(wait)) await linked(gl, made, [...kit.programs].find(([, m]) => m === made)[0]);
    if (!closed) leap.ready = true;
  })().catch((e) => { leap.failed = true; leap.why = e.message; });
  return leap;
}
// Fängt die Schatten neben der Karte auf
const table = () => ({ mesh: { p: new Float32Array([-2, -2, -.17, 2, -2, -.17, -2, 2, -.17, 2, 2, -.17]), n: new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), uv: new Float32Array(8), idx: new Uint32Array([0, 1, 2, 2, 1, 3]) }, kind: "table", cast: false, free: true });

function paint(gl, kit, look, items, { w, h, turnX, turnY, pop, time, swing }) {
  const a = turnX * RAD, b = turnY * RAD, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
  const turn = [cb, -sa * sb, -ca * sb, 0, ca, -sa, sb, sa * cb, ca * cb], [ex, ey, ez] = eyeAt(turnX, turnY); // Spalten von Rx · Ry
  const back = (v) => [0, 1, 2].map((i) => turn[i * 3] * v[0] + turn[i * 3 + 1] * v[1] + turn[i * 3 + 2] * v[2]);
  const lx = norm(cross([0, 1, 0], LIGHT)), ly = cross(LIGHT, lx), sunny = [...back(lx), ...back(ly), ...back(LIGHT)];
  surface(gl, kit, w, h);
  for (const it of items) if (it.move) {
    it.move(it, { pop, time, swing });
    if (it.mesh.changed) { refill(gl, it.points, it.mesh.p); refill(gl, it.normals, it.mesh.n); it.mesh.changed = false; }
    if (it.changed) { refill(gl, it.places, it.rows); it.changed = false; }
  }
  const use = (id) => {
    const { p, at } = kit.programs.get(id);
    gl.useProgram(p);
    gl.uniformMatrix3fv(at.turn, false, turn); gl.uniformMatrix3fv(at.sunny, false, sunny); gl.uniform1f(at.pop, pop);
    gl.uniform3f(at.eye, ex, -ey, ez); gl.uniform2f(at.half_, ...HALF); gl.uniform1i(at.tex, 0);
    return at;
  };
  const show = (at, it) => {
    gl.uniform1f(at.rise, it.rise ? pop : 1); gl.uniform1i(at.hasTex, it.tex ? 1 : 0);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, it.tex || null);
    gl.bindVertexArray(it.vao);
    gl.drawElementsInstanced(gl.TRIANGLES, it.mesh.idx.length, gl.UNSIGNED_INT, 0, it.count);
  };
  // Aus der Sicht der Lampe: wie weit das Licht kommt
  for (const u of [1, 2, 3]) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, null); }
  gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
  let at = use("shade");
  gl.uniform1i(at.pass, 1);
  for (const { target, size } of kit.views) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, target); gl.viewport(0, 0, size, size); gl.clear(gl.DEPTH_BUFFER_BIT);
    for (const it of items) if (it.cast !== false) show(at, it);
  }
  // Und aus der Sicht des Auges
  gl.bindFramebuffer(gl.FRAMEBUFFER, kit.many); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  kit.views.forEach(({ deep }, i) => { gl.activeTexture(gl.TEXTURE1 + i); gl.bindTexture(gl.TEXTURE_2D, deep); gl.bindSampler(1 + i, kit.compare); });
  const [x0, y0, x1, y1] = look.win || [0, 0, W, H], [left, top] = ort(x0, y0), [right, low] = ort(x1, y1);
  let now = null;
  for (const it of items) {
    if (it.kind !== now) {
      at = use(now = it.kind);
      gl.uniform1i(at.pass, now === "table" ? 2 : 0); gl.uniform1i(at.open, 1); gl.uniform1i(at.broad, 2); gl.uniform1i(at.rough, 3);
      gl.uniform3fv(at.night, look.night); gl.uniform3fv(at.sun, look.sun || [1, 1, 1]); gl.uniform1f(at.soft, look.soft || 1);
      gl.uniform4f(at.win, left, low, right, top); gl.uniform1f(at.winR, (look.winR || 0) / W);
    }
    gl.uniform1i(at.windowed, it.free ? 0 : 1); gl.uniform1f(at.gloss, it.gloss || 0); gl.uniform1f(at.glow, it.glow || 0); gl.uniform1f(at.fade, 1);
    gl.depthMask(!!it.solid);
    show(at, it);
  }
  gl.bindVertexArray(null);
  gl.depthMask(true); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
  for (const u of [1, 2, 3]) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindSampler(u, null); }
  gl.activeTexture(gl.TEXTURE0);
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, kit.many); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, kit.one);
  gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
  gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
  const far = Math.min(Math.max((w - 650) / 700, 0), .5), picture = far ? mild(gl, kit, w, h, far) : kit.picture; // grobe Bildschirme bleiben scharf
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return picture;
}
