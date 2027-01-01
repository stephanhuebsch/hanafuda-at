// Der Raum hinter den Karten der Designs „Bühne“, „Goldwolken“ und „Laterne“ als Shader (GLSL) für js/room.js. Hier steht nur, wie er aussieht.
//
// Vorbild ist Tatebanko, die Guckkästen aus Papier der Edo-Zeit. Für jeden Bildpunkt geht ein Blickstrahl vom Auge durch die Kartenfläche in den Raum dahinter
// und trifft der Reihe nach die Bögen Papier, die dort stehen. Die Karte ist ein Fenster: Neigt man sie, wandert das Auge, und alles verschiebt sich wie in
// einem echten Kasten. Ungeneigt sieht man genau das fertige Kartenbild, denn auch das entsteht hiermit (tools/tatebanko/).
//
// Maße in Kartenbreiten, Ursprung in der Mitte der Karte, x nach rechts, y nach unten, z zum Auge hin; alles im Kasten hat z < 0. Ein Bogen ist ein Rechteck
// beliebiger Lage: Mitte P, Kanten U und V, dazu M = [Dicke des Papiers, Art, wirft Schatten, Bild] und E, sein eigenes Licht. Sie stehen von vorn nach
// hinten in der Liste. Schatten und Licht stehen still und werden beim Öffnen einmal ausgerechnet (BLOCK); danach ist jedes Bild schnell gemalt. Dabei merkt sich jeder Bogen auch, wo
// er leer ist: Das meiste ist ausgeschnitten, und dort geht der Strahl weiter, ohne das feine Bild zu lesen.
// Was für jeden Bildpunkt dasselbe ist, rechnet js/room.js vorher: U und V kommen geteilt durch das Quadrat ihrer Länge, in w die Länge selbst, N steht senkrecht auf dem Bogen, in w steht E
// Art 0: Papier · 1: Boden, Wand, Decke · 2: Blattgold · 3: Lampe, leuchtet selbst · 4: Wasser, spiegelt · 5: Rückwand mit Sternen · 6: Regen, zieht nach unten
import { EYE } from "./foil-glsl.js";
export const MOST = 24; // mehr geht nicht: Manche Handys erlauben einem Shader nur 224 Angaben, und je Bogen sind es acht

export const VERTEX = `#version 300 es
in vec2 at; out vec2 q; uniform float turned; // −1: auf dem Kopf, so liegen Bilder auf der Grafikkarte
void main() { q = vec2(at.x - .5, (.5 - at.y) * 1.63934); gl_Position = vec4(at.x * 2. - 1., (at.y * 2. - 1.) * turned, 0, 1); }`;

const COMMON = `
precision highp float; precision highp int; precision highp sampler2DArray;
uniform sampler2DArray sheets, shades;   // die Bilder der Bögen; je Bogen, wie viel Licht wo ankommt
uniform vec3 P[${MOST}]; uniform vec4 U[${MOST}], V[${MOST}], N[${MOST}], M[${MOST}];
uniform vec3 X[${MOST}], Y[${MOST}]; uniform vec4 Z[${MOST}]; // für Strahlen vom Auge aus: Wo sie den Bogen treffen, ist nur ein Bruch, s. seen()
uniform int count, sun;                  // wie viele Bögen; welcher davon die Lampe ist
uniform vec3 eye;                        // Auge, in den Achsen der Karte
uniform mat3 around;                     // dreht aus den Achsen der Karte in die des Zimmers
uniform vec2 size;                       // Größe der Bilder in Bildpunkten
uniform float px, time;                  // Größe eines Bildpunkts; Sekunden
uniform vec3 warm, night, ring;          // Farbe des Lichts und der Schatten; Wasserringe: Ort x und z, Stärke
const float TALL = 1.63934;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }

// Wo der Strahl von o in Richtung r den Bogen i trifft: t und die Stelle darauf (0 bis 1)
bool hit(int i, vec3 o, vec3 r, out float t, out vec2 uv) {
  float d = dot(r, N[i].xyz); if (abs(d) < 1e-7) return false;
  vec3 x = o - P[i]; t = -dot(x, N[i].xyz) / d; if (t <= 0.) return false;
  x += r * t; uv = vec2(dot(x, U[i].xyz), dot(x, V[i].xyz)) + .5;
  return true;
}
// Dasselbe für den Strahl vom Auge durch die Stelle c der Karte: viel weniger zu rechnen, und das für jeden Bogen an jedem Punkt
bool seen(int i, vec2 c, out float t, out vec2 uv) {
  vec3 k = vec3(c, 1.); float d = dot(k, Z[i].xyz); t = Z[i].w / d; uv = vec2(dot(k, X[i]), dot(k, Y[i])) / d + .5;
  return t > 0.;
}
bool within(vec2 uv) { return uv.x >= 0. && uv.y >= 0. && uv.x <= 1. && uv.y <= 1.; }
// Verkleinerungsstufe des Bildes, wenn ein Fleck der Größe s darauf fällt
float level(int i, float s) { return max(0., log2(s * max(size.x / U[i].w, size.y / V[i].w))); }
vec3 look(vec3 n, vec3 x) { vec3 v = normalize(eye - x); return around * reflect(-v, n); } // wohin es dort spiegelt, im Zimmer
`;

// Wie viel Licht bei x ankommt, wenn es aus Richtung way kommt. Je weiter weg das Papier ist, das im Weg steht, desto weicher und schwächer sein Schatten.
// lamp: Die Lampe steht im Kasten, way führt bis zu ihr; sie ist so groß wie die Sonne, darum sind Schatten nah am Papier scharf
const BLOCK = `
uniform int self; uniform float reach; uniform bool lamp;
float open_(vec3 x, vec3 way) {
  float s = 1.;
  for (int i = lamp ? 1 : 0; i < count; i++) {
    if (i == self || M[i].z <= 0.) continue;
    float t; vec2 uv; if (!hit(i, x, way, t, uv) || t < (lamp ? .01 : .004) || (lamp && t > .97)) continue;
    float soft = lamp ? clamp(.13 * t / (1. - t), .003, .14) : .006 + t * .10; vec2 k = soft * .62 / vec2(U[i].w, V[i].w);
    bool frame = i == 0;                                          // vorn ringsum geht das Papier weiter
    if (!frame && (uv.x < -k.x * 2. || uv.y < -k.y * 2. || uv.x > 1. + k.x * 2. || uv.y > 1. + k.y * 2.)) continue;
    float lod = level(i, soft * .5), a = 0.;
    for (int j = 0; j < 12; j++) {
      float r = sqrt((float(j) + .5) / 12.) * 1.35, w = float(j) * 2.39996; vec2 at = uv + k * r * vec2(cos(w), sin(w));
      if (frame || within(at)) a += textureLod(sheets, vec3(clamp(at, 0., 1.), M[i].w), lod).a;
    }
    s *= 1. - a / 12. * M[i].z * (lamp ? 1. : exp(-t * reach));
  }
  return s;
}
// Ob in der Nähe etwas vom Bogen zu sehen sein kann. So weit reichen die Nachbarpunkte, die Unschärfe und seine Dicke, schräg gesehen; was nicht gerade steht oder nach unten zieht, gilt immer als voll
float near_(vec2 uv) {
  if (M[self].y == 6. || abs(N[self].z) < .8) return 1.;
  vec2 far = vec2(.018, .012) + M[self].x * 1.5 / vec2(U[self].w, V[self].w); float lod = log2(max(far.x * size.x, far.y * size.y) / 3.), a = 0.;
  for (int j = -3; j < 4; j++) for (int k = -3; k < 4; k++) a = max(a, textureLod(sheets, vec3(clamp(uv + far * vec2(j, k) / 3., 0., 1.), M[self].w), lod).a);
  return step(.0001, a);
}
void main() {
  vec2 uv = vec2(q.x + .5, q.y / TALL + .5); vec3 x = P[self] + (uv.x - .5) * U[self].xyz * U[self].w * U[self].w + (uv.y - .5) * V[self].xyz * V[self].w * V[self].w;
  vec3 n = N[self].xyz; if (dot(n, vec3(0, 0, ${EYE}) - x) < 0.) n = -n;
  x += n * .002;
  result = vec4(open_(x, lamp ? P[sun] + vec3(0., .02, -.10) - x : light()), near_(uv), 0, 1);
}`;

// Geht die Bögen durch. shade(i, x, c, n, s) sagt, wie hell und farbig einer an der Stelle x ist; s: wie viel Licht dort ankommt
const TRACE = (name, special = "", find = "seen(i, q, t, uv)", skip = "(mask >> uint(i) & 1u) == 0u", cut = true) => `
void ${name}(vec3 o, vec3 r, inout vec3 light, inout float free) {
  float fast = length(r);
  for (int i = 0; i < count && free > .004; i++) {
    if (${skip}) continue; float t; vec2 uv; if (!${find}) continue;
    vec3 x = o + r * t; ${special}
    float thick = ${cut ? "M[i].x" : "0."}; if (!within(uv) && thick <= 0.) continue;
    vec2 known = textureLod(shades, vec3(clamp(vec2(uv.x, 1. - uv.y), 0., 1.), float(i)), 0.).rg; if (known.g == 0.) continue; // gemalt, darum steht es auf dem Kopf
    vec3 n = N[i].xyz; if (dot(n, r) > 0.) n = -n;
    float s = known.r, slant = abs(dot(n, r)) / fast, spot = px * t * mix(1., 1. / max(slant, .15), .5) * .78;
    vec2 pic = M[i].y == 6. ? vec2(uv.x, fract(uv.y - time * N[i].w)) : uv;
    vec4 c = within(uv) ? textureGrad(sheets, vec3(pic, M[i].w), vec2(spot / U[i].w, 0.), vec2(0., spot / V[i].w)) : vec4(0); // längs und quer verschieden fein: Bögen sind gestreckt
    if (M[i].y == 6.) c *= smoothstep(0., .02, pic.y) * smoothstep(1., .98, pic.y);
    if (c.a > .002) { light += free * c.a * shade(i, x, c.rgb / c.a, n, s); free *= 1. - c.a; }
${cut ? `    // Schnittkante: dahinter ist das Papier noch einmal da, bis zu seiner Dicke
    if (thick > 0. && free > .004) {
      float deep = thick / max(abs(dot(r, n)), 1e-4), lod = level(i, spot); vec2 go = vec2(dot(r, U[i].xyz), dot(r, V[i].xyz)) * deep * .333, at = uv + go;
      float a = within(at) ? textureLod(sheets, vec3(at, M[i].w), lod).a : 0.;
      for (int j = 2; j < 4; j++) { vec2 w = uv + go * float(j); float b = within(w) ? textureLod(sheets, vec3(w, M[i].w), lod).a : 0.; if (b > a) { a = b; at = w; } }
      a *= 1. - c.a; if (a > .01) { light += free * a * edge(i, x + r * deep * .5, textureLod(sheets, vec3(at, M[i].w), lod + 1.5), s); free *= 1. - a; }
    }
` : ""}  }
}`;

const main = (first = "") => `
void main() {
  ${first}
  vec3 r = vec3(q, 0.) - eye, light = vec3(0); float free = 1.;   // free: wie viel man noch durchsieht
  trace(eye, r, light, free);
  result = vec4(clamp(light, 0., 1.), 1.);
}`;

// Je Design: das Licht von außen (null: Die Lampe steht im Kasten), wie weit Schatten reichen, und wie Papier und Schnittkanten aussehen
const LOOKS = {
  // Bühne: Lampen vorn oben links, wie im Theater. In den Ecken des Kastens sammelt sich Dunkel
  stage: { light: "vec3(-.42, -.62, 1.)", reach: 2.4, glsl: `
vec3 shade(int i, vec3 x, vec3 c, vec3 n, float s) {
  float lit = M[i].y == 1. ? .55 + .45 * clamp(dot(n, normalize(light())) * 1.25, 0., 1.) : 1.;
  if (M[i].y == 1. || x.z < -.86) {
    vec3 k = vec3(.458 - abs(x.x), .772 - abs(x.y), .95 + x.z);
    if (abs(n.x) > .5) k.x = 9.; if (abs(n.y) > .5) k.y = 9.; if (abs(n.z) > .5) k.z = 9.;
    lit *= 1. - .42 * exp(-k.x / .07) - .30 * exp(-k.y / .08) - .42 * exp(-k.z / .08);
  }
  vec3 o = c * mix(night, warm, s) * lit;
  if (i == 0) { vec3 v = look(normalize(vec3((c.rg - .4) * .12, 1.)), x); o += vec3(1., .86, .6) * (.05 + .5 * smoothstep(.25, .8, c.r)) * smoothstep(.22, .0, abs(v.x * .6 + v.y * .8 + .22)); }
  return mix(o * (1. + .05 * x.z), c, M[i].y == 6. ? 0. : N[i].w);
}
vec3 edge(int i, vec3 x, vec4 c, float s) { return i == 0 ? vec3(.36, .22, .13) * (x.y > 0. ? 1.2 : .5) : vec3(.80, .70, .53) * (.55 + .45 * s); }
${TRACE("trace")}` },
  // Goldwolken, ein Kasten ohne Wände: Sonne von links oben, alles glänzt. Jedes Blatt Gold liegt ein wenig anders und spiegelt darum etwas anderes
  gold: { light: "vec3(-.36, -.55, 1.)", reach: 1.2, glsl: `
float metal(vec3 c) { return smoothstep(.16, .34, c.r - c.b) * smoothstep(.14, .28, c.g - c.b); }
vec3 shade(int i, vec3 x, vec3 c, vec3 n, float s) {
  float g = M[i].y == 2. ? 1. : metal(c) * .8 * step(0., N[i].w);     // E < 0: gelbe Farbe, kein Gold
  float lit = .80 + .24 * clamp(dot(n, normalize(light())) * 1.2, 0., 1.); if (M[i].y == 0. && abs(n.z) < .995) lit = .60 + .48 * clamp(dot(n, normalize(light())) * 1.10, 0., 1.);
  vec3 paper = c * mix(night, warm, s) * lit, gold = paper;
  if (g > 0.) {
    vec2 leaf = floor(((x.xy / (1. - x.z / ${EYE}) + vec2(.5, TALL * .5)) * 976. + 2000.) / 74.); // dieselben Quadrate wie in wolke() in tools/tatebanko/goldwolken.py
    float h = hash(leaf + float(i) * 3.), k = hash(leaf + 40. + float(i));
    vec3 m = normalize(n + vec3(h - .5, k - .5, 0.) * .045 + vec3(noise(x.xy * 3.) - .5, noise(x.xy * 3. + 30.) - .5, 0.) * .10), v = look(m, x);
    float a = v.x * .55 + v.y * .83, sheen = .84 + .20 * smoothstep(.5, -.6, v.y) + .40 * smoothstep(.34, .0, abs(a + .22)) + .20 * smoothstep(.18, .0, abs(a - .26));
    gold = (c * min(sheen, 1.04) + vec3(.95, .90, .74) * max(sheen - 1.04, 0.) * .62) * mix(vec3(.68, .58, .50), vec3(1.), s);
  }
  vec3 o = mix(mix(paper, gold, g), vec3(.10, .20, .38), .16 * smoothstep(.4, 2., -x.z)); // Luft dazwischen
  return mix(o, c, M[i].y == 6. ? 0. : max(N[i].w, 0.));
}
vec3 edge(int i, vec3 x, vec4 c, float s) { return M[i].y == 2. ? mix(vec3(.45, .27, .10), vec3(.95, .74, .36), hash(floor(x.xy * 40.)) * .5 + .2) * (.45 + .6 * s) : (c.rgb / max(c.a, .01) * .5 + .12); }
${TRACE("trace")}` },
  // Laterne: Das Licht steht im Kasten. Vor ihm leuchtet das Papier durch, und was dazwischen steht, wirft seinen Schatten nach vorn. E: wie viel Licht ein
  // Bogen von vorn bekommt, sonst sähe man an der Hauptfigur keine Farben; unter 0 ein bläulicher Schein für das, was ganz vorn schwarz stünde
  lantern: { reach: 0, glsl: `
vec3 lampAt() { return P[sun] + vec3(0., .02, -.10); }
float glow;                                                        // wie hell die Lampe gerade flackert, für alle Punkte gleich
float flame() { return 1. + .05 * (noise(vec2(time * 2.3, 1.)) - .5) + .03 * (noise(vec2(time * 7., 5.)) - .5); }
vec3 shade(int i, vec3 x, vec3 c, vec3 n, float s) {
  float own = M[i].y == 6. ? 0. : N[i].w;
  if (M[i].y == 3.) { float r = distance(x.xy, P[sun].xy); return c * (1.12 - .6 * r) * glow + warm * vec3(.10, .12, .07) * exp(-r * r * 28.); }
  vec3 way = lampAt() - x; float d = length(way), fall = 1. / (1. + d * d * 3.2), face = M[i].y == 1. ? .50 + .50 * abs(dot(n, way / d)) : 1.;
  float star = smoothstep(.93, .99, min(c.r, min(c.g, c.b))) * float(M[i].y == 5.);
  vec3 dark = (own > 0. ? mix(night, vec3(.95, .89, .89), own) : night * (1. - own * 1.3)) * mix(1., .72, clamp(-x.z, 0., 1.));
  return c * (dark + warm * fall * s * face * glow * (M[i].y == 5. ? 1.05 : .95)) + star * vec3(.9, .9, 1.);
}
vec3 edge(int i, vec3 x, vec4 c, float s) {
  vec3 way = lampAt() - x; float d = length(way), f = 1. / (1. + d * d * 3.);
  return i == 0 ? vec3(.20, .12, .075) * (.35 + 3.55 * warm * f * s) : c.rgb / max(c.a, .01) * .55 + warm * .19 * f;
}
// Licht in der Luft um die Lampe
vec3 haze(vec3 x) { float r = distance(x.xy, P[sun].xy); return (warm * warm * vec3(.26, .35, .45) * exp(-r * r * 11.) + warm * vec3(.09, .075, .12) * exp(-r * r * 2.5)) * .40 * glow; }
${TRACE("mirror", "if (t < .002) continue; if (M[i].y == 3.) light += free * haze(x); if (M[i].y == 4.) continue;", "hit(i, o, r, t, uv)", "false", false)}
// Wasser: kleine Wellen verbiegen das Spiegelbild, um eine Figur, die darin steht, laufen Ringe
// x liegt nie ganz an der Wand, sonst finge das Spiegelbild dahinter an, und in der Ecke bliebe eine schwarze Linie
vec3 water(vec3 x, vec3 r, float rise) {
  vec2 k = x.xz; float e = .012;
  vec2 g = vec2(0); for (int j = 0; j < 3; j++) { float f = j == 0 ? 9. : j == 1 ? 21. : 46.; vec2 u = k * vec2(f * .45, f * 1.6) + float(j) * 7. + time * vec2(.10, .35 + .2 * float(j));
    g += vec2(noise(u + vec2(e * f, 0)) - noise(u), noise(u + vec2(0, e * f)) - noise(u)) / (e * f) * (j == 0 ? .030 : j == 1 ? .026 : .016); }
  if (ring.z > 0.) { vec2 c = k - ring.xy; float d = length(c); g += c / max(d, .01) * sin(d * 105. - time * 2.6) * exp(-d * 8.) * .045 * ring.z; }
  vec3 n = normalize(vec3(-g.x, -1., -g.y)), back = reflect(r, n); if (back.z > -.05) back.z = -.05; back.y = min(back.y, back.z * rise); // das Wasser steigt nach hinten an: nie darunter
  vec3 light = vec3(0); float free = 1.; mirror(x, back, light, free);
  float flat_ = pow(1. - abs(dot(normalize(r), n)), 3.);
  return light * mix(vec3(.70, .72, .84), vec3(.96, .96, 1.), flat_) + night * .06;
}
${TRACE("trace", "if (M[i].y == 3.) light += free * haze(x); if (M[i].y == 4.) { if (within(uv)) { float half_ = .5 * U[i].x * U[i].w * U[i].w; light += free * water(vec3(clamp(x.x, .004 - half_, half_ - .004), x.yz), r, abs(V[i].y / V[i].z) * 1.04); free = 0.; } continue; }")}` },
};

// Die Karte wird in kleinen Feldern gemalt. Für jedes stellt die Grafikkarte hier einmal fest, welche Bögen dort überhaupt zu sehen sein können (mask, je Bogen ein Bit); meist sind es nur ein paar.
// Sonst müsste jeder Bildpunkt alle durchgehen, und das war die meiste Arbeit. Im Zweifel zählt ein Bogen mit
export const FIELDS = [16, 26];
const TILED = `#version 300 es
${COMMON}
in vec2 at; out vec2 q; flat out uint mask; uniform float turned;
bool there(int i, vec2 from, vec2 to) {
  if (M[i].y == 3.) return true;                                   // ihr Schein reicht weiter als sie selbst
  vec2 lo = vec2(9), hi = vec2(-9); float side = 0.;
  for (int j = 0; j < 4; j++) { vec2 uv; float t; side += seen(i, vec2(j % 2 == 0 ? from.x : to.x, j < 2 ? from.y : to.y), t, uv) ? 1. : 0.; lo = min(lo, uv); hi = max(hi, uv); }
  if (side == 0.) return false; if (side < 4.) return true;
  bool flat_ = abs(N[i].z) >= .8; if (!flat_ && M[i].x > 0.) return true;
  vec2 more = M[i].x * 1.5 / vec2(U[i].w, V[i].w) + .002; if (any(lessThan(hi, -more)) || any(greaterThan(lo, 1. + more))) return false;
  if (!flat_ || M[i].y == 4. || M[i].y == 6.) return true;
  vec2 grid = vec2(textureSize(shades, 0).xy), a = clamp(vec2(lo.x, 1. - hi.y), 0., 1.) * grid - .5, b = clamp(vec2(hi.x, 1. - lo.y), 0., 1.) * grid + .5; // gemalt, darum auf dem Kopf; .5: weil dazwischen gemittelt wird
  float wide = max(b.x - a.x, b.y - a.y), fine = clamp(ceil(log2(wide)), 0., 4.); ivec2 u = ivec2(floor(max(a, 0.) / exp2(fine))), v = ivec2(floor(min(b, grid - 1.) / exp2(fine))); // höher nicht: Dort wäre eine einzelne Stelle weggerundet
  for (int y = u.y; y <= v.y; y++) for (int x = u.x; x <= v.x; x++) if (texelFetch(shades, ivec3(x, y, i), int(fine)).g > 0.) return true;
  return false;
}
void main() {
  ivec2 cell = ivec2(gl_InstanceID % ${FIELDS[0]}, gl_InstanceID / ${FIELDS[0]}); vec2 grid = vec2(${FIELDS}), c = (vec2(cell) + at) / grid, a = vec2(cell) / grid - .5, b = vec2(cell + 1) / grid - .5;
  mask = 0u; for (int i = 0; i < count; i++) if (there(i, vec2(a.x, -b.y * TALL), vec2(b.x, -a.y * TALL))) mask |= 1u << uint(i);
  q = vec2(c.x - .5, (.5 - c.y) * TALL); gl_Position = vec4(c.x * 2. - 1., (c.y * 2. - 1.) * turned, 0, 1);
}`;

const head = ({ light }, mask = "") => `#version 300 es
${COMMON}
in vec2 q; ${mask} out vec4 result;\nvec3 light() { return ${light || "vec3(0)"}; }`;
export const SHADERS = Object.fromEntries(Object.entries(LOOKS).map(([id, l]) => [id, { bake: head(l) + BLOCK, tiled: TILED, paint: head(l, "flat in uint mask;") + l.glsl + main(l.light ? "" : "glow = flame();"), reach: l.reach, lamp: !l.light }]));
export const NAMES = ["sheets", "shades", "P", "U", "V", "N", "M", "X", "Y", "Z", "count", "sun", "eye", "around", "size", "px", "time", "warm", "night", "ring", "self", "reach", "lamp", "turned"];
