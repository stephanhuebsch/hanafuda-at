// Der Guckkasten: Für jeden Bildpunkt der Karte geht ein Blickstrahl vom Auge durch die Kartenfläche in den Raum dahinter und trifft der Reihe nach die Bögen
// Papier, die dort stehen. Die Karte ist wie ein Fenster: Neigt man sie, wandert das Auge, und alles verschiebt sich so, wie es in einem echten Kasten wäre.
//
// Maße in Kartenbreiten, Ursprung in der Mitte der Karte, x nach rechts, y nach unten, z zum Auge hin; alles im Kasten hat z < 0. Ein Bogen ist ein
// Rechteck beliebiger Lage: Mitte p, Kanten u und v, dazu m = [Dicke des Papiers, Art, wirft Schatten, Bild]. Sie stehen von vorn nach hinten in der Liste.
// Art 0: Papier · 1: Boden, Wand, Decke (in den Ecken dunkler) · 2: Blattgold · 3: Lampe, leuchtet selbst · 4: Wasser, spiegelt · 5: Rückwand mit Sternen
const RAUM = (() => {
  const TALL = 1600 / 976, AUGE = 2.7, MOST = 18, TEX = [832, 1344];
  const VERTEX = `#version 300 es
in vec2 at; out vec2 q; void main() { q = vec2(at.x - .5, (.5 - at.y) * ${TALL.toFixed(5)}); gl_Position = vec4(at * 2. - 1., 0, 1); }`;

  const COMMON = `#version 300 es
precision highp float; precision highp sampler2DArray;
in vec2 q; out vec4 result;
uniform sampler2DArray bild;
uniform vec3 P[${MOST}], U[${MOST}], V[${MOST}]; uniform vec4 M[${MOST}];
uniform int zahl;
uniform vec3 eye;        // Auge, in den Achsen der Karte
uniform mat3 room;       // dreht aus den Achsen der Karte in die des Zimmers
uniform float px, time;  // Größe eines Bildpunkts; Sekunden
const vec2 TEX = vec2(${TEX.join(".,")}.);
const float TALL = ${TALL.toFixed(5)};

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }

// Wo der Strahl von o in Richtung r den Bogen i trifft: t und die Stelle darauf (0 bis 1)
bool hit(int i, vec3 o, vec3 r, out float t, out vec2 uv) {
  vec3 n = cross(U[i], V[i]); float d = dot(r, n); if (abs(d) < 1e-7) return false;
  t = dot(P[i] - o, n) / d; vec3 x = o + r * t - P[i];
  uv = vec2(dot(x, U[i]) / dot(U[i], U[i]), dot(x, V[i]) / dot(V[i], V[i])) + .5;
  return t > 0.;
}
bool within(vec2 uv) { return uv.x >= 0. && uv.y >= 0. && uv.x <= 1. && uv.y <= 1.; }
// Verkleinerungsstufe des Bildes, wenn ein Fleck der Größe s darauf fällt
float level(int i, float s) { return max(0., log2(s * max(TEX.x / length(U[i]), TEX.y / length(V[i])))); }

// Wie viel Licht aus Richtung l bei x ankommt. Je weiter weg das Papier ist, das im Weg steht, desto weicher und schwächer sein Schatten
float open_(vec3 x, vec3 l, int self, float reach) {
  float s = 1.;
  for (int i = 0; i < zahl; i++) {
    if (i == self || M[i].z <= 0.) continue;
    float t; vec2 uv; if (!hit(i, x, l, t, uv) || t < .004) continue;
    float soft = .006 + t * .10; vec2 k = soft * .55 / vec2(length(U[i]), length(V[i]));
    if (i > 0 && (uv.x < -k.x * 2. || uv.y < -k.y * 2. || uv.x > 1. + k.x * 2. || uv.y > 1. + k.y * 2.)) continue;
    float lod = level(i, soft * .8), a = 0.;
    for (int j = 0; j < 4; j++) {
      vec2 w = uv + k * (j == 0 ? vec2(-1, -.6) : j == 1 ? vec2(.6, -1) : j == 2 ? vec2(1, .6) : vec2(-.6, 1));
      if (i == 0 || within(w)) a += textureLod(bild, vec3(clamp(w, 0., 1.), M[i].w), lod).a;
    }
    s *= 1. - a * .25 * M[i].z * exp(-t * reach);
  }
  return s;
}
vec3 look(vec3 n, vec3 x) { vec3 v = normalize(eye - x); return room * reflect(-v, n); } // wohin es dort spiegelt, im Zimmer
`;

  const MAIN = `
void main() {
  vec3 r = vec3(q, 0.) - eye, light = vec3(0); float free = 1.;   // free: wie viel man noch durchsieht
  result = vec4(0); trace(eye, r, light, free);
  result = vec4(clamp(light, 0., 1.), 1.);
}`;

  // Geht die Bögen durch. shade(i, x, c, n) sagt, wie hell und farbig einer an der Stelle x ist
  const TRACE = (name, floor_) => `
void ${name}(vec3 o, vec3 r, inout vec3 light, inout float free) {
  for (int i = 0; i < zahl && free > .004; i++) {
    float t; vec2 uv; if (!hit(i, o, r, t, uv)) continue;
    vec3 n = normalize(cross(U[i], V[i])); if (dot(n, r) > 0.) n = -n;
    float slant = abs(dot(n, normalize(r))), lod = level(i, px * t * mix(1., 1. / max(slant, .15), .5)) - .35, thick = M[i].x;
    if (!within(uv) && thick <= 0.) continue;
    vec4 c = within(uv) ? textureLod(bild, vec3(uv, M[i].w), max(lod, 0.)) : vec4(0);
    vec3 x = o + r * t; ${floor_}
    if (c.a > .002) { light += free * c.a * shade(i, x, c.rgb / c.a, n); free *= 1. - c.a; }
    // Schnittkante: dahinter ist das Papier noch einmal da, bis zu seiner Dicke
    if (thick > 0. && free > .004) {
      vec3 way = r / max(abs(dot(r, n)), 1e-4) * thick; float a = 0.; vec2 at;
      for (int j = 1; j < 4; j++) {
        vec3 y = x + way * float(j) * .333 - P[i]; vec2 w = vec2(dot(y, U[i]) / dot(U[i], U[i]), dot(y, V[i]) / dot(V[i], V[i])) + .5;
        if (!within(w)) continue; float b = textureLod(bild, vec3(w, M[i].w), max(lod, 0.)).a; if (b > a) { a = b; at = w; }
      }
      a *= 1. - c.a; if (a > .01) { light += free * a * edge(i, x + way * .5, textureLod(bild, vec3(at, M[i].w), lod + 1.5)); free *= 1. - a; }
    }
  }
}`;

  const ART = {
    // ---- Bühne: Lampen vorn oben links, wie im Theater. Die Schatten sind bläulich
    buehne: `
const vec3 L = vec3(-.42, -.62, 1.);
vec3 shade(int i, vec3 x, vec3 c, vec3 n) {
  float s = open_(x + n * .002, L, i, 1.9), d = -x.z;
  float lit = M[i].y == 1. ? .55 + .45 * clamp(dot(n, normalize(L)) * 1.25, 0., 1.) : 1.;
  if (M[i].y == 1. || i > 11) {                                   // in den Ecken des Kastens sammelt sich Dunkel
    vec3 k = vec3(.458 - abs(x.x), .772 - abs(x.y), .95 + x.z);
    if (abs(n.x) > .5) k.x = 9.; if (abs(n.y) > .5) k.y = 9.; if (abs(n.z) > .5) k.z = 9.;
    lit *= 1. - .42 * exp(-k.x / .07) - .30 * exp(-k.y / .08) - .42 * exp(-k.z / .08);
  }
  vec3 o = c * mix(vec3(.46, .45, .60), vec3(1.06, 1.03, .98), s) * lit;
  if (i == 0) { vec3 v = look(normalize(vec3((c.rg - .4) * .12, 1.)), x); o += vec3(1., .86, .6) * (.05 + .5 * smoothstep(.25, .8, c.r)) * smoothstep(.22, .0, abs(v.x * .6 + v.y * .8 + .22)); }
  return o * (1. - .05 * d);
}
vec3 edge(int i, vec3 x, vec4 c) { return i == 0 ? vec3(.36, .22, .13) * (x.y > 0. ? 1.2 : .5) : vec3(.80, .70, .53) * (.55 + .45 * open_(x, L, i, .9)); }
`,
    // ---- Goldwolken: Sonne von links oben, alles glänzt. Jedes Blatt Gold liegt ein wenig anders und spiegelt darum etwas anderes
    wolken: `
const vec3 L = vec3(-.36, -.55, 1.);
float metal(vec3 c) { return smoothstep(.16, .34, c.r - c.b) * smoothstep(.14, .28, c.g - c.b); }
vec3 shade(int i, vec3 x, vec3 c, vec3 n) {
  float s = open_(x + n * .002, L, i, 1.2), g = M[i].y == 2. ? 1. : metal(c) * .8;
  vec2 leaf = floor(((x.xy / (1. - x.z / 2.7) + vec2(.5, TALL * .5)) * 976. + 2000.) / 74.); // dieselben Quadrate wie in wolke() in wolken.py
  float h = hash(leaf + float(i) * 3.), k = hash(leaf + 40. + float(i));
  vec3 m = normalize(n + vec3(h - .5, k - .5, 0.) * .045 + vec3(noise(x.xy * 3.) - .5, noise(x.xy * 3. + 30.) - .5, 0.) * .10), v = look(m, x);
  float a = v.x * .55 + v.y * .83, sheen = .84 + .20 * smoothstep(.5, -.6, v.y) + .40 * smoothstep(.34, .0, abs(a + .22)) + .20 * smoothstep(.18, .0, abs(a - .26));
  float lit = .80 + .24 * clamp(dot(n, normalize(L)) * 1.2, 0., 1.); if (M[i].y == 0. && abs(n.z) < .995) lit = .60 + .48 * clamp(dot(n, normalize(L)) * 1.10, 0., 1.);
  vec3 paper = c * mix(vec3(.52, .52, .68), vec3(1.05, 1.02, .97), s) * lit;
  vec3 gold = (c * min(sheen, 1.04) + vec3(.95, .90, .74) * max(sheen - 1.04, 0.) * .62) * mix(vec3(.68, .58, .50), vec3(1.), s);
  return mix(mix(paper, gold, g), vec3(.10, .20, .38), .16 * smoothstep(.4, 2., -x.z)); // Luft dazwischen
}
vec3 edge(int i, vec3 x, vec4 c) { return M[i].y == 2. ? mix(vec3(.45, .27, .10), vec3(.95, .74, .36), hash(floor(x.xy * 40.)) * .5 + .2) * (.45 + .6 * open_(x, L, i, .9)) : (c.rgb / max(c.a, .01) * .5 + .12); }
`,
    // ---- Laterne: Das Licht steht hinter der Sonne im Kasten. Vor ihm leuchtet das Papier durch, und was dazwischen steht, wirft seinen Schatten nach vorn
    laterne: (COMMON, TRACE, MAIN) => `${COMMON}
uniform int sun;
vec3 lampAt() { return P[sun] + vec3(0., .02, -.10); }
float flame() { return 1. + .05 * (noise(vec2(time * 2.3, 1.)) - .5) + .03 * (noise(vec2(time * 7., 5.)) - .5); }
// Wie viel Licht von der Lampe durch die Bögen dazwischen bei x ankommt. Sie ist so groß wie die Sonne: Nah am Papier sind Schatten scharf
float reach(vec3 x, vec3 way, int self) {
  float s = 1.;
  for (int i = 1; i < zahl; i++) {
    if (i == self || M[i].z <= 0.) continue;
    float t; vec2 uv; if (!hit(i, x, way, t, uv) || t < .01 || t > .97) continue;
    float soft = clamp(.13 * t / (1. - t), .003, .14); vec2 k = soft * .6 / vec2(length(U[i]), length(V[i]));
    if (uv.x < -k.x || uv.y < -k.y || uv.x > 1. + k.x || uv.y > 1. + k.y) continue;
    float lod = level(i, soft * .8), a = 0.;
    for (int j = 0; j < 4; j++) { vec2 w = uv + k * (j == 0 ? vec2(-1, -.6) : j == 1 ? vec2(.6, -1) : j == 2 ? vec2(1, .6) : vec2(-.6, 1)); if (within(w)) a += textureLod(bild, vec3(w, M[i].w), lod).a; }
    s *= 1. - a * .25 * M[i].z;
  }
  return s;
}
const vec3 WARM = vec3(1.55, .84, .42);
vec3 shade(int i, vec3 x, vec3 c, vec3 n) {
  float glow = flame();
  if (M[i].y == 3.) { float r = distance(x.xy, P[sun].xy); return c * (1.12 - .6 * r) * glow + vec3(.16, .10, .03) * exp(-r * r * 28.); }
  vec3 way = lampAt() - x; float d = length(way), fall = 1. / (1. + d * d * 3.2), s = reach(x + n * .002, way, i), face = 1.;
  if (M[i].y == 1.) face = .50 + .50 * abs(dot(n, way / d));
  float star = smoothstep(.93, .99, min(c.r, min(c.g, c.b))) * float(M[i].y == 5.);
  vec3 night = (i == 3 ? vec3(.93, .86, .86) : i == 4 ? vec3(.66, .67, .76) : // der Flügel steht im Schatten des Rumpfs, sonst wäre er grau
    vec3(.20, .25, .42) * (i == 0 ? 2.4 : i < 3 ? 2.2 : 1.)) * mix(1., .72, clamp(-x.z, 0., 1.));
  vec3 o = c * (night + WARM * fall * s * face * glow * (M[i].y == 5. ? 1.05 : .95));
  return o + star * vec3(.9, .9, 1.);
}
vec3 edge(int i, vec3 x, vec4 c) {
  vec3 way = lampAt() - x; float d = length(way), f = 1. / (1. + d * d * 3.);
  return i == 0 ? vec3(.20, .12, .075) * (.35 + 5.5 * vec3(1.2, .78, .42) * f * reach(x, way, 0)) : c.rgb / max(c.a, .01) * .55 + vec3(.30, .15, .06) * f;
}
// Licht in der Luft um die Lampe
vec3 haze(vec3 x) { float r = distance(x.xy, P[sun].xy); return (vec3(.62, .25, .09) * exp(-r * r * 11.) + vec3(.14, .06, .05) * exp(-r * r * 2.5)) * .40 * flame(); }
${TRACE("mirror", "if (t < .002) continue; if (M[i].y == 3.) light += free * haze(x); if (M[i].y == 4.) continue;")}
// Wasser: kleine Wellen verbiegen das Spiegelbild, um die Beine des Kranichs laufen Ringe
vec3 water(vec3 x, vec3 r, float rise) {
  vec2 k = x.xz; float e = .012, fine = 1.;
  vec2 g = vec2(0); for (int j = 0; j < 3; j++) { float f = j == 0 ? 9. : j == 1 ? 21. : 46.; vec2 u = k * vec2(f * .45, f * 1.6) + float(j) * 7. + time * vec2(.10, .35 + .2 * float(j));
    g += vec2(noise(u + vec2(e * f, 0)) - noise(u), noise(u + vec2(0, e * f)) - noise(u)) / (e * f) * (j == 0 ? .030 : j == 1 ? .026 : .016); }
  for (int j = 0; j < 1; j++) { vec2 c = k - vec2(P[3].x + .03, P[3].z); float d = length(c); g += c / max(d, .01) * sin(d * 105. - time * 2.6) * exp(-d * 8.) * .045; }
  vec3 n = normalize(vec3(-g.x, -1., -g.y)), back = reflect(r, n); if (back.z > -.05) back.z = -.05; back.y = min(back.y, back.z * rise); // das Wasser steigt nach hinten an: nie darunter
  vec3 light = vec3(0); float free = 1.; mirror(x, back, light, free);
  float flat_ = pow(1. - abs(dot(normalize(r), n)), 3.);
  return light * mix(vec3(.70, .72, .84), vec3(.96, .96, 1.), flat_) + vec3(.012, .022, .06);
}
${TRACE("trace", "if (M[i].y == 3.) light += free * haze(x); if (M[i].y == 4.) { if (within(uv)) { light += free * water(x, r, abs(V[i].y / V[i].z) * 1.04); free = 0.; } continue; }")}
${MAIN}`,
  };

  const CARDS = {};
  let gl, board;
  function start() {
    board = document.createElement("canvas");
    gl = board.getContext("webgl2", { alpha: true, antialias: false, depth: false });
    if (!gl) return false;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    return true;
  }
  function program(id) {
    const p = gl.createProgram(), art = ART[id], text = typeof art === "function" ? art(COMMON, TRACE, MAIN) : COMMON + art + TRACE("trace", "") + MAIN;
    for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, text]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(`${id}: ${gl.getShaderInfoLog(s)}`);
      gl.attachShader(p, s);
    }
    gl.bindAttribLocation(p, 0, "at");
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const at = {};
    for (const n of ["bild", "P", "U", "V", "M", "zahl", "eye", "room", "px", "time", "sun"]) at[n] = gl.getUniformLocation(p, n);
    return { p, at };
  }
  async function load(card) {
    const pictures = await Promise.all(card.bilder.map(async (src) => { const i = new Image(); i.src = src; await i.decode(); return i; }));
    const tex = gl.createTexture(), levels = Math.floor(Math.log2(Math.max(...TEX))) + 1;
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, gl.RGBA8, ...TEX, pictures.length);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    pictures.forEach((i, n) => gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, n, ...TEX, 1, gl.RGBA, gl.UNSIGNED_BYTE, i));
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, w, gl.CLAMP_TO_EDGE);
    CARDS[card.id] = { ...card, bilder: null, tex, ...program(card.id) };
  }

  // Dreht einen Bogen mit Gelenk um dessen Achse, etwa die Flügel des Kranichs; much von −1 bis 1
  function swing(s, much) {
    const [o, e, [most]] = s.g, a = most * much * Math.PI / 180, c = Math.cos(a), n = Math.sin(a);
    const turn = (v) => { const d = (v[0] * e[0] + v[1] * e[1] + v[2] * e[2]) * (1 - c), x = [e[1] * v[2] - e[2] * v[1], e[2] * v[0] - e[0] * v[2], e[0] * v[1] - e[1] * v[0]]; return v.map((q, i) => q * c + x[i] * n + e[i] * d); };
    return { ...s, p: turn(s.p.map((v, i) => v - o[i])).map((v, i) => v + o[i]), u: turn(s.u), v: turn(s.v) };
  }

  // Malt die Karte id auf eine Leinwand. rx, ry: Neigung in Grad wie in rotateX() und rotateY(); deep: 1 = so tief wie gezeichnet, 0 = flach
  function paint(canvas, id, rx, ry, deep = 1, time = 0, finer = 1) {
    const c = CARDS[id]; if (!c) return;
    const w = Math.round(canvas.width * finer), h = Math.round(canvas.height * finer);
    if (board.width < w || board.height < h) Object.assign(board, { width: Math.max(w, board.width), height: Math.max(h, board.height) });
    const a = rx * Math.PI / 180, b = ry * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
    gl.viewport(0, board.height - h, w, h);
    gl.useProgram(c.p);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, c.tex);
    gl.uniform1i(c.at.bild, 0);
    // Alles gerade Stehende wird mit der Tiefe auch kleiner oder größer, damit das Bild ungeneigt immer gleich aussieht
    const P = [], U = [], V = [], M = [], flat = (v, z) => { const k = (1 - z * deep / AUGE) / (1 - z / AUGE); return [v[0] * k, v[1] * k, v[2] * deep]; };
    const beat = Math.sin(time * 1.5) * .7 + Math.sin(time * 1.5 - .9) * .3;
    for (const q of c.boegen) {
      const s = q.g ? swing(q, beat) : q;
      P.push(...flat(s.p, s.p[2])); U.push(...flat(s.u, s.p[2])); V.push(...flat(s.v, s.p[2])); M.push(...s.m);
    }
    gl.uniform3fv(c.at.P, P); gl.uniform3fv(c.at.U, U); gl.uniform3fv(c.at.V, V); gl.uniform4fv(c.at.M, M);
    gl.uniform1i(c.at.zahl, c.boegen.length); gl.uniform1i(c.at.sun, c.boegen.findIndex((s) => s.m[1] === 3));
    gl.uniform3f(c.at.eye, -sb * ca * AUGE, sa * AUGE, cb * ca * AUGE);
    gl.uniformMatrix3fv(c.at.room, false, [cb, sa * sb, -ca * sb, 0, ca, sa, sb, -sa * cb, ca * cb]);
    gl.uniform1f(c.at.px, 1 / w); gl.uniform1f(c.at.time, time);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    const g = canvas.getContext("2d");
    g.imageSmoothingQuality = "high";
    g.globalCompositeOperation = "copy";
    g.drawImage(board, 0, 0, w, h, 0, 0, canvas.width, canvas.height);
  }
  return { start, load, paint, cards: CARDS, TALL };
})();
