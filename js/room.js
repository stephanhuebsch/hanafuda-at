// Der Raum hinter einer Karte der Designs „Bühne“, „Goldwolken“ und „Laterne“: lädt die Bögen Papier, aus denen er besteht, und malt ihn von dort aus gesehen, wo beim
// Neigen das Auge steht. Wie er aussieht, steht in js/room-glsl.js. Nur für die Großansicht, js/foil.js lädt diese Datei erst dann; überall sonst liegen
// fertige Bilder. Auch die malt dieses Skript, in tools/tatebanko/karten.py.
//
// Zu jeder Karte gehören bis zu drei Dateien in vendor/cards-<id>/raum/: ihre eigene, eine für den Monat und eine für das ganze Deck, damit nichts doppelt
// geladen wird. Jede beginnt mit der Länge ihres Inhaltsverzeichnisses (4 Bytes) und diesem als JSON, dahinter liegen die Bilder (WebP) aneinander:
//   pictures  Länge jedes Bildes in Bytes
//   use       nur bei der Karte: welche Bilder sie braucht, je [Datei, Nummer]; Datei 0 ist sie selbst, die übrigen stehen in files
//   sheets    nur bei der Karte: die Bögen von vorn nach hinten: p, u, v, m und e wie P, U, V, M, E im Shader, g: Gelenk [Punkt, Achse, [Grad, Tempo, Verzug]]
//   look, warm, night, ring  nur bei der Karte: s. LOOKS und COMMON dort
import { eyeAt } from "./foil-glsl.js";
import { FIELDS, MOST, NAMES, SHADERS, VERTEX } from "./room-glsl.js";

const SHADE = [224, 368]; // Schatten sind weich, dafür genügt ein kleines Bild
const RAD = Math.PI / 180;
const frame = () => new Promise(requestAnimationFrame);

// Was sich die Karten eines Monats und des Decks teilen, bleibt eine Weile da
const packs = new Map();
function pack(url) {
  const kept = packs.get(url) || unpack(url).catch((e) => { packs.delete(url); throw e; });
  packs.delete(url); packs.set(url, kept);
  if (packs.size > 6) packs.delete(packs.keys().next().value);
  return kept;
}
async function unpack(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const data = await res.arrayBuffer(), long = new DataView(data).getUint32(0, true);
  const about = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, long)));
  let at = 4 + long;
  return { ...about, pictures: about.pictures.map((size) => new Blob([data.slice(at, at += size)], { type: "image/webp" })) };
}

const programs = new WeakMap(); // je WebGL-Bereich: Name → { p, at }
function program(gl, look, part) {
  if (!programs.has(gl)) programs.set(gl, new Map());
  const all = programs.get(gl), id = `${look} ${part}`;
  if (gl.isProgram(all.get(id)?.p || null)) return all.get(id); // sonst neu, auch nachdem das Gerät der App die Grafikkarte weggenommen hat: Dann gilt keines mehr
  const p = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, part === "paint" ? SHADERS[look].tiled : VERTEX], [gl.FRAGMENT_SHADER, SHADERS[look][part]]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, source);
    gl.compileShader(s);
    gl.attachShader(p, s);
  }
  gl.bindAttribLocation(p, 0, "at");
  gl.linkProgram(p);
  const made = { p, at: null, look: `${look} ${part}` };
  all.set(id, made);
  return made;
}
// Das Übersetzen dauert; wo es geht, wartet niemand darauf
async function linked(gl, made) {
  if (made.at) return made;
  const parallel = gl.getExtension("KHR_parallel_shader_compile");
  while (parallel && !gl.isContextLost() && !gl.getProgramParameter(made.p, parallel.COMPLETION_STATUS_KHR)) await frame();
  if (!gl.getProgramParameter(made.p, gl.LINK_STATUS)) throw new Error(`${made.look}: ${gl.getProgramInfoLog(made.p)} ${gl.getAttachedShaders(made.p).map((s) => gl.getShaderInfoLog(s)).join(" ")}`);
  made.at = Object.fromEntries(NAMES.map((n) => [n, gl.getUniformLocation(made.p, n)]));
  return made;
}

// Öffnet den Raum zu einer Karte. folder: Adresse von raum/ mit / am Ende · wide: Breite der Bilder auf der Grafikkarte. Liefert sofort
// { ready, failed, still, draw, close };
// still: Darin bewegt sich nichts von selbst · geladen wird ein Bild je Bildaufbau, damit nichts ruckelt
export function openRoom(gl, folder, card, wide = 832) {
  const size = [wide, Math.round(wide * 1344 / 832 / 16) * 16], room = { ready: false, failed: false, still: true, draw, close };
  let about, sheets, shades, paint, closed = false, last = null;
  const P = new Float32Array(MOST * 3), [U, V, N, M] = [1, 2, 3, 4].map(() => new Float32Array(MOST * 4)), X = new Float32Array(MOST * 3), Y = new Float32Array(MOST * 3), Z = new Float32Array(MOST * 4); // s. room-glsl.js
  build().catch((e) => { if (!closed) { room.failed = true; if (e.message && !gl.isContextLost()) console.warn(e.message); } });
  return room;

  async function build() {
    about = await pack(`${folder}${card}.bin`);
    paint = program(gl, about.look, "paint");
    const bake = program(gl, about.look, "bake"), files = [about, ...await Promise.all(about.files.map((f) => pack(`${folder}${f}.bin`)))];
    if (closed) return;
    sheets = array(gl.RGBA8, size, about.use.length, Math.floor(Math.log2(Math.max(...size))) + 1);
    const canvas = Object.assign(document.createElement("canvas"), { width: size[0], height: size[1] }), g = canvas.getContext("2d");
    g.imageSmoothingQuality = "high";
    g.globalCompositeOperation = "copy";
    for (const [n, [file, i]] of about.use.entries()) {
      const img = new Image(), url = URL.createObjectURL(files[file].pictures[i]);
      img.src = url;
      try { await img.decode(); } finally { URL.revokeObjectURL(url); }
      if (closed) return;
      g.drawImage(img, 0, 0, ...size);
      bind(0, sheets);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, n, ...size, 1, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      await frame();
      if (closed) return;
    }
    canvas.width = canvas.height = 0; // Safari gibt den Speicher sonst erst spät frei
    bind(0, sheets);
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    const fine = gl.getExtension("EXT_texture_filter_anisotropic"); // sonst wäre ein breiter, flacher Bogen wie der Vorhang unscharf
    if (fine) gl.texParameterf(gl.TEXTURE_2D_ARRAY, fine.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(fine.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    about.sheets.forEach((s, i) => place(s, i, 0));
    await linked(gl, bake);
    // Schatten und Licht, die sich nie ändern, und wo er leer ist, einmal für jeden Bogen
    shades = array(gl.RG8, SHADE, about.sheets.length, 5);
    const target = gl.createFramebuffer();
    for (let i = 0; i < about.sheets.length; i++) {
      if (closed) return;
      gl.useProgram(bake.p);
      bind(0, sheets); bind(1, null);
      send(bake.at);
      gl.uniform1i(bake.at.self, i); gl.uniform1f(bake.at.reach, SHADERS[about.look].reach); gl.uniform1i(bake.at.lamp, SHADERS[about.look].lamp); gl.uniform1f(bake.at.turned, 1);
      gl.bindFramebuffer(gl.FRAMEBUFFER, target);
      gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, shades, 0, i);
      gl.viewport(0, 0, ...SHADE);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      if (i % 3 === 2) await frame();
    }
    gl.deleteFramebuffer(target);
    bind(1, shades);
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    bind(1, null);
    await linked(gl, paint);
    room.still = about.look !== "lantern" && !about.sheets.some((s) => s.g || s.m[1] === 6);
    room.ready = !closed;
  }

  function array(format, [w, h], deep, levels) {
    const tex = gl.createTexture();
    bind(0, tex);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, format, w, h, deep);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, levels > 1 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, wrap, gl.CLAMP_TO_EDGE);
    return tex;
  }
  function bind(unit, tex) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex); }

  // Trägt einen Bogen ein. Hat er ein Gelenk, etwa ein Flügel, dreht er sich um dessen Achse; much: von −1 bis 1
  function place({ p, u, v, m, e = 0, g }, i, much) {
    if (g && much) {
      const [o, axis, [most]] = g, a = most * much * RAD, c = Math.cos(a), s = Math.sin(a);
      const turn = (x) => { const d = (x[0] * axis[0] + x[1] * axis[1] + x[2] * axis[2]) * (1 - c), y = [axis[1] * x[2] - axis[2] * x[1], axis[2] * x[0] - axis[0] * x[2], axis[0] * x[1] - axis[1] * x[0]]; return x.map((k, j) => k * c + y[j] * s + axis[j] * d); };
      p = turn(p.map((x, j) => x - o[j])).map((x, j) => x + o[j]); u = turn(u); v = turn(v);
    }
    const wide = Math.hypot(...u), high = Math.hypot(...v), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], long = Math.hypot(...n);
    P.set(p, i * 3);
    U.set([...u.map((x) => x / wide ** 2), wide], i * 4); V.set([...v.map((x) => x / high ** 2), high], i * 4); N.set([...n.map((x) => x / long), e], i * 4);
    M.set(m, i * 4);
  }
  function send(at) {
    gl.uniform1i(at.sheets, 0); gl.uniform1i(at.shades, 1);
    gl.uniform3fv(at.P, P); gl.uniform4fv(at.U, U); gl.uniform4fv(at.V, V); gl.uniform4fv(at.N, N); gl.uniform4fv(at.M, M);
    gl.uniform1i(at.count, about.sheets.length); gl.uniform1i(at.sun, Math.max(0, about.sheets.findIndex((s) => s.m[1] === 3)));
    gl.uniform3fv(at.warm, about.warm); gl.uniform3fv(at.night, about.night); gl.uniform3fv(at.ring, about.ring || [0, 0, 0]);
    gl.uniform2fv(at.size, size);
  }

  // Für den Strahl vom Auge durch (x, y) der Karte: X, Y und Z mal (x, y, 1) sind Zähler und Nenner der Stelle auf dem Bogen
  function aim(eye) {
    for (let i = 0; i < about.sheets.length; i++) {
      const from = [0, 1, 2].map((j) => eye[j] - P[i * 3 + j]), along = (a) => from[0] * a[i * 4] + from[1] * a[i * 4 + 1] + from[2] * a[i * 4 + 2];
      const off = (a) => -(eye[0] * a[i * 4] + eye[1] * a[i * 4 + 1] + eye[2] * a[i * 4 + 2]), n = [N[i * 4], N[i * 4 + 1], off(N)], far = -along(N);
      for (const [to, a] of [[X, U], [Y, V]]) { const at = along(a); to.set([at * n[0] + far * a[i * 4], at * n[1] + far * a[i * 4 + 1], at * n[2] + far * off(a)], i * 3); }
      Z.set([...n, far], i * 4);
    }
  }

  // Malt den Raum w × h Punkte groß dorthin, wohin gerade gemalt wird. turnX, turnY: Neigung in Grad wie in rotateX() und rotateY(), 0 ergibt genau das fertige
  // Kartenbild · time: Sekunden, seit sich etwas bewegt · force: wie stark, 0 bis 1 · turned: s. VERTEX
  function draw(w, h, turnX, turnY, time = 0, force = 0, turned = 1) {
    const a = turnX * RAD, b = turnY * RAD, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
    about.sheets.forEach((s, i) => { if (s.g && (force || last)) { const [, tempo = 1.5, late = 0] = s.g[2], beat = time * tempo - late; place(s, i, force * (Math.sin(beat) * .7 + Math.sin(beat - .9) * .3)); } });
    last = force;
    gl.useProgram(paint.p);
    bind(1, shades); bind(0, sheets);
    send(paint.at);
    const eye = eyeAt(turnX, turnY);
    aim(eye);
    gl.uniform3fv(paint.at.eye, eye); gl.uniform3fv(paint.at.X, X); gl.uniform3fv(paint.at.Y, Y); gl.uniform4fv(paint.at.Z, Z);
    gl.uniformMatrix3fv(paint.at.around, false, [cb, sa * sb, -ca * sb, 0, ca, sa, sb, -sa * cb, ca * cb]);
    gl.uniform1f(paint.at.px, 1 / w); gl.uniform1f(paint.at.time, time); gl.uniform1f(paint.at.turned, turned);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, FIELDS[0] * FIELDS[1]);
    bind(1, null); bind(0, null); // sonst hielten sie den Speicher auch nach close() fest
  }
  function close() {
    closed = true;
    room.ready = false;
    gl.deleteTexture(sheets || null); gl.deleteTexture(shades || null);
    sheets = shades = null;
  }
}
