// Woraus die Körper bestehen, die in der Großansicht aus der Karte heraustreten (js/leap.js), als Shader (GLSL): Papier mit Lampe dahinter, Seide, Krepp, Blech, Gold.
//
// Gerechnet wird in den Achsen der Karte, eine Kartenbreite ist 1: Ursprung in ihrer Mitte, x nach rechts, y nach oben, z zum Auge. Gemalt wird alles so, wie
// man es vom Auge aus durch die Ebene der Karte sieht; das Neigen der Ebene selbst macht der Browser. Die Lampe steht im Raum still.
//
// Damit beim Neigen nichts flimmert: Kein Muster ist feiner als ein Bildpunkt. Was feiner wird, blendet aus (fwidth), auch Glanz auf engen Rundungen, und
// Schatten haben überall dieselben Stützpunkte statt Zufall
import { EYE } from "./foil-glsl.js";
export { EYE };
export const REACH = 1.36, DEEP = 1.6; // so weit reicht der Schattenwurf seitlich und in die Tiefe
const f = (n) => n.toFixed(4);

// Was die Lampe sieht, gibt es dreimal: fein für scharfe Ränder, grob für weiche, in denen beim feinen zwischen den Stützpunkten Stufen stehen blieben, und ganz grob dafür, wie weit weg
// das ist, was im Weg steht: Je weiter, desto weicher der Schatten. Grobes ändert sich von Punkt zu Punkt kaum, darum wird es nur an den Ecken der Dreiecke gerechnet und nicht für jeden
// Bildpunkt. Große, flache Teile haben dafür zu wenige Ecken, sie bekommen ein eigenes kleines Bild davon, s. CHART
const LAMP = `
uniform highp sampler2DShadow broad, rough; uniform float soft; const int TAPS = 12, RING = 4;
float covered(vec2 c, float z) { // wie viel ringsum näher an der Lampe ist als z
  float o = textureLod(rough, vec3(c, z), 0.); for (int i = 1; i <= RING; i++) { float r = sqrt(float(i) / float(RING)) * .030, t = float(i) * 2.39996; o += textureLod(rough, vec3(c + r * vec2(cos(t), sin(t)), z), 0.); } return 1. - o / float(RING + 1);
}
vec3 survey(vec3 x, vec3 n) { // wie viel ringsum im Weg steht, wie weich der Schatten ist, wie hell es im weichen Schatten ist
  vec3 s = (x + n * .007) * sunny; vec2 c = s.xy / ${f(REACH)} * .5 + .5; float z = -s.z / ${f(DEEP)} * .5 + .5 - .0010, k = covered(c, z - .010), a = 0.;
  if (k < .004) return vec3(0., .004, 1.);
  float gap = .010 + (covered(c, z - .036) * .030 + covered(c, z - .080) * .050 + covered(c, z - .140) * .070) / k, wide = clamp(gap * .20 * soft, .0011, .034);
  for (int i = 0; i < TAPS; i++) { float r = sqrt((float(i) + .5) / float(TAPS)) * max(wide, .008), t = float(i) * 2.39996 + 1.; a += textureLod(broad, vec3(c + r * vec2(cos(t), sin(t)), z - gap * .4), 0.); }
  return vec3(k, wide, a / float(TAPS));
}`;
export const CELL = 96, CELLS = 8;                                 // so groß ist ein Feld in diesen Bildern, und so viele liegen neben- und untereinander
// spot: erstes Feld des Teils und wie viel davon es braucht, 0: keines · frame: wo seine uv beginnen und wie weit sie reichen
const SPOT = `uniform vec3 spot; uniform vec4 frame;
vec2 cell(vec2 q) { int i = int(spot.x) + gl_InstanceID; return (vec2(i % ${CELLS}, i / ${CELLS}) * ${f(CELL)} + .5 + q * (spot.yz - 1.)) / ${f(CELL * CELLS)}; }`;
// role: "shade" ist, was die Lampe sieht, "chart" das kleine Bild, sonst das, was man sieht
export const vertex = (role) => `#version 300 es
${role === "chart" ? "" : "layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv;"}
layout(location=3) in vec4 r0; layout(location=4) in vec4 r1; layout(location=5) in vec4 r2; layout(location=6) in vec4 tint; layout(location=7) in vec4 more;
uniform mat3 turn, sunny; uniform vec3 eye; uniform vec2 half_; uniform float rise, pop; uniform bool desk; // desk: der Tisch
out vec3 w, vn; ${{ shade: "out vec2 at;", chart: `uniform vec3 O, A, B; ${SPOT}` }[role] || `out vec3 dim, tone; out vec2 at; out vec4 col, ext; ${LAMP}
${SPOT}`}
void main() {
  ${role === "chart" ? "vec2 k = mix(-.5 / (spot.yz - 1.), 1. + .5 / (spot.yz - 1.), vec2(gl_VertexID & 1, gl_VertexID >> 1)); vec3 p = O + A * k.x + B * k.y, n = cross(A, B);" : "at = uv;"}
  vec4 q = vec4(p, 1.); w = vec3(dot(r0, q), dot(r1, q), dot(r2, q)); vn = vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
  if (desk) { w = w * turn; vn = vec3(0, 0, 1) * turn; }           // der Tisch neigt sich nicht mit
  else { if (w.z > 0.) w.z *= rise; vn.z /= max(rise, .05); w.z += more.x * pop; w.xy *= (${f(EYE)} - w.z) / ${f(EYE)}; } // ungeneigt sitzt alles dort, wo es gezeichnet wurde
  ${{ shade: `vec3 s = w * sunny; gl_Position = vec4(s.xy / ${f(REACH)}, -s.z / ${f(DEEP)}, 1.);`, chart: "gl_Position = vec4(cell(k) * 2. - 1., 0., 1.);" }[role] || `
  col = tint; ext = more; tone = pow(mix(tint.rgb, more.yzw, floor((uv.y + 2.) / 4.) / 8.), vec3(2.2)); // tone: s. wool
  float d = eye.z - w.z; vec2 at0 = (w.xy * eye.z - eye.xy * w.z) / half_;
  gl_Position = vec4(at0.x, -at0.y, 5.6 / 3.6 * d - 2. * 4.6 / 3.6, d);
  vec3 n0 = normalize(vn); dim = spot.y > 0. ? vec3(cell((uv - frame.xy) / frame.zw), 0.) : survey(w, dot(n0, eye - w) < 0. ? -n0 : n0);`}
}`;
// Das kleine Bild: wie survey(), mit mehr Stützpunkten, denn auf weiten Flächen sieht man Schatten am besten
export const CHART = `#version 300 es
precision highp float; precision highp int; in vec3 w, vn; out vec4 o; uniform mat3 sunny; uniform vec3 eye;
${LAMP.replace("TAPS = 12, RING = 4", "TAPS = 27, RING = 9")}
void main() { vec3 n = normalize(vn), d = survey(w, dot(n, eye - w) < 0. ? -n : n); o = vec4(d.x, d.y / .034, d.z, 1.); }`;

export const SHADE = `#version 300 es
precision highp float; in vec2 at; in vec3 w; uniform sampler2D tex; uniform bool hasTex; out vec4 o;
void main() { if (w.z < 0. && (abs(w.x) > .47 || abs(w.y) > .79)) discard; // neben dem Fenster: Dahinter wirft nichts Schatten auf den Tisch
  if (hasTex && texture(tex, at).a < .5) discard; o = vec4(1); }`;

const COMMON = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DShadow;
in vec3 w, vn, dim, tone; in vec2 at; in vec4 col, ext; out vec4 result;
uniform mat3 turn, sunny; uniform bool hasTex, windowed; uniform sampler2D tex, dust, chart; uniform vec3 spot; uniform sampler2DShadow open;
uniform vec3 eye, night, sun, night2, sun2; uniform vec4 win; uniform float winR, gloss, glow, fade;
const float FRONT = LIGHTZ;                                         // so viel Licht bekommt, was genau nach vorn sieht
float noise(vec2 p) { vec2 i = floor(p), f = p - i; return textureLod(dust, (i + f * f * (3. - 2. * f) + .5) / 256., 0.).r; } // s. DUST
// Wohin die Fläche schaut. Zeigt die gerundete Richtung vn vom Auge weg, sagt das Dreieck, ob man wirklich die Rückseite sieht: An gewölbten Rändern sieht man noch die
// Vorderseite, und klappte die Richtung dort um, stünden dunkle Punkte
vec3 facing(vec3 v) {
  vec3 n = normalize(vn), g = cross(dFdx(w), dFdy(w)); float d = dot(n, v);
  return d >= 0. ? n : dot(n, g) * dot(g, v) < 0. ? -n : normalize(n - v * d);
}
float grain(vec2 p) { vec2 k = fwidth(p); return (noise(p) - .5) * smoothstep(.55, .22, max(k.x, k.y)); } // −.5 bis .5, und nichts mehr, wo es zu fein würde
// Wie viel Licht ankommt. Nur scharfe Schatten brauchen jeden Bildpunkt, das Übrige steht in dim oder im kleinen Bild, s. LAMP
float light(vec3 x, vec3 n) {
  vec3 d = spot.y > 0. ? textureLod(chart, dim.xy, 0.).rgb * vec3(1., .034, 1.) : dim;
  if (d.x < .004) return 1.;
  float far = smoothstep(.004, .011, d.y), o = d.z * far;
  if (far < 1.) {
    vec3 s = (x + n * .007) * sunny, c = vec3(s.xy / ${f(REACH)} * .5 + .5, -s.z / ${f(DEEP)} * .5 + .5 - .0010); float a = 0.;
    for (int i = 0; i < 9; i++) { float r = sqrt((float(i) + .5) / 9.) * min(d.y, .010), t = float(i) * 2.39996 + 1.; a += textureLod(open, c + vec3(r * vec2(cos(t), sin(t)), 0.), 0.); }
    o += a / 9. * (1. - far);
  }
  return mix(1., o, smoothstep(.004, .03, d.x));
}
// Was hinter der Karte liegt, sieht man nur durch ihr Fenster
float through() {
  if (!windowed) return fade;
  vec3 q = eye + (w - eye) * eye.z / (eye.z - w.z); vec2 k = abs(q.xy - (win.xy + win.zw) * .5) - (win.zw - win.xy) * .5 + winR;
  float d = length(max(k, 0.)) + min(max(k.x, k.y), 0.) - winR, sharp = clamp(.5 - d / max(fwidth(d), 1e-5), 0., 1.); return w.z >= 0. ? fade : fade * sharp;
}
void done(vec3 o, float a) { result = vec4(clamp(o, 0., 1.) * a, a); }
`;
// Was mit den Nachbarpunkten vergleicht (fwidth, dFdx), steht in SIGHT, vor jedem discard und jeder Verzweigung: Danach ist es undefiniert, und es blieben gepunktete Linien.
// v zum Auge, n: wohin die Fläche schaut, tight: wie eng sie gekrümmt ist (0 flach, 1 zu fein für Glanz)
const SIGHT = `
  vec3 v = normalize(eye - w), n = facing(v); float tight = smoothstep(.12, .75, length(fwidth(n)));`;
// Was fast jeder Stoff braucht: l zur Lampe, s Licht oder Schatten, away: wie sehr die Fläche wegsieht
const PLACE = `
  vec3 l = sunny[2];
  float s = light(w, n), lam = clamp(dot(n, l), 0., 1.), away = 1. - clamp(dot(n, v), 0., 1.);
  vec3 h = normalize(l + v), ref = turn * reflect(-v, n);`;
const INK = `${SIGHT}
  vec4 c = hasTex ? texture(tex, at) : vec4(1); float seen = through(); if (c.a < .004 || seen < .003) discard;
  vec3 base = c.rgb / c.a * col.rgb;`;

const KINDS = {
  // Gemalt: von vorn und im Licht genau die Farbe, die aufgetragen wurde; glow: Sie leuchtet selbst
  paint: `void main() {${INK}${PLACE}
  vec3 o = base * mix(night, sun, s * min(lam / FRONT, 1.16)) + base * glow;
  o += gloss * vec3(1., .96, .9) * (pow(smoothstep(.30, .0, abs(ref.x * .62 + ref.y * .78 - .10)), 2.) * .55 + pow(max(dot(n, h), 0.), 60.) * .5) * s * (1. - tight);
  done(o, c.a * seen * col.a);
}`,
  // Seide: glänzt quer zum Faden, Schatten bleiben satt. ext.y: wie sehr es ein gefaltetes Blatt ist, das zur Blütenmitte hin dunkler wird
  silk: `void main() {${SIGHT}${PLACE}
  vec3 base = tone; float wrap = clamp((dot(n, l) + .35) / 1.35, 0., 1.), ao = 1.;
  if (ext.y > 0.) { ao = mix(.40, 1., smoothstep(.0, .62, at.x)) * mix(.68, 1., smoothstep(.0, .9, abs(at.y) * 1.6 + at.x * .35)); ao *= 1. - .42 * smoothstep(.045, .0, abs(at.y)) * smoothstep(.72, .30, at.x); ao = mix(1., ao, ext.y); }
  vec3 t = normalize(cross(n, vec3(.3, 1., .1))); float th = dot(t, h), sheen = (pow(max(1. - th * th, 0.), 16.) * .22 + pow(away, 2.6) * .34 * (1. - .6 * ext.y)) * (1. - tight); // am Rand gefalteter Blätter wenig Glanz, sonst steht dort eine helle Linie neben der dunklen Fuge
  float weave = 1. + .10 * grain(at * vec2(46., 150.)) * step(.5, ext.y);
  vec3 o = base * (sun2 * 1.02 * s * wrap / .86 + night2 * (.82 + .19 * n.y)) * ao * weave + (base * .55 + .11) * sheen * (s * .85 + .15) * ao;
  done(pow(clamp(o, 0., 1.), vec3(1. / 2.2)), 1.);
}`,
  // Krepp, bedruckt: matt, mit feinen Knitterfalten
  cloth: `void main() {${INK}${PLACE}
  base = pow(base, vec3(2.2)); float crepe = 1. + gloss * (.16 * grain(at * vec2(150., 120.)) + .12 * grain(at * vec2(64., 60.) + 9.));
  float lit = pow(clamp((dot(n, l) + .10) / 1.10, 0., 1.) / .80, 1.5) * crepe; vec3 t = normalize(cross(n, vec3(1., .2, .0))); float th = dot(t, h);
  vec3 o = base * (sun2 * s * lit * .84 + night2 * .62) + (base * .5 + .05) * (pow(max(1. - th * th, 0.), 20.) * .16 * s + pow(away, 3.) * .3 * (1. - tight));
  done(pow(clamp(o, 0., 1.), vec3(1. / 2.2)), c.a * seen * col.a);
}`,
  // Lackiertes Blech: weicher Schimmer von einer großen, matten Lampe, keine harten Spiegelungen. ext.y: blankes Metall
  tin: `void main() {${INK}${PLACE}
  vec2 k = (ref.xy - vec2(-.30, .40)) / vec2(.46, .40); float lamp = exp(-dot(k, k) * 1.5) * (1. - .8 * tight), fres = .03 + .42 * pow(away, 3.2) * (1. - tight);
  vec3 room = mix(vec3(.66, .72, .78), vec3(.32, .26, .24), smoothstep(.35, -.75, ref.y));
  vec3 o = base * mix(night, sun, s * clamp(lam / FRONT, 0., 1.2)) * (1. - fres * .5) + room * fres * (.45 + .55 * s) + vec3(1., .97, .92) * lamp * .17 * gloss * (.35 + .65 * s);
  if (ext.y > 0.) o = mix(o, (mix(base * .34, base * 1.10, smoothstep(-.55, .80, ref.y - ref.x * .3)) + room * .14 + lamp * .42) * (.45 + .55 * s), ext.y);
  done(o + base * glow, c.a * seen * col.a);
}`,
  // Gold: hat keine eigene Farbe, es färbt, was sich darin spiegelt. Auf engen Rundungen bleibt nur ein breiter, weicher Schein: Schmale Streifen flimmern dort
  gold: `void main() {${INK}${PLACE}
  float a = ref.x * .8 + ref.y * .9 + ext.y, k = fwidth(a), wide = smoothstep(.30, .06, k), band = mix(.42 + .30 * dot(n, normalize(l + v * .6)), .46 + .34 * sin(a * 5.2) + .20 * sin(a * 11. + 1.3) * smoothstep(.10, .02, k), wide);
  vec3 o = mix(base * base * .46, base, smoothstep(.0, .75, band)) + vec3(1., .95, .82) * pow(smoothstep(.62, 1.02, band), 2.) * .55;
  done(o * mix(.42, 1., s * .9 + .1), c.a * seen * col.a);
}`,
  // Wolle. at.x: Länge im Faden in seinen Dicken, at.y: wie weit um ihn herum, vorn 0, bis ±.5 zur Seite; je 4 mehr heißt ein Achtel mehr von der zweiten Farbe ext.yzw. Drei
  // Fäden sind verzwirnt, dazwischen und unten zwischen den Maschen ist es dunkel; am Rand scheint das Licht durch die Härchen. gloss: wie deutlich der Zwirn ist
  wool: `void main() {${SIGHT}
  float round_ = at.y - floor((at.y + 2.) / 4.) * 4., ply = round_ * 1.5 + at.x * .62, fine = smoothstep(.55, .18, fwidth(ply)), hair = grain(vec2(ply * 4., at.x * 1.4 - round_)) + .7 * grain(vec2(ply * 9., at.x * 2.6 - round_ * 2.)), mottled = grain(w.xy * 26.);
  ${PLACE}
  vec3 base = tone; float turn_ = 6.28318 * ply, strand = .5 + .5 * cos(turn_), low = smoothstep(.02, .34, .5 - abs(round_));
  float wrap = clamp((dot(n, l) + .5 + .30 * sin(turn_) * fine) / 1.62, 0., 1.), ao = mix(.34, 1., low) * mix(.86, mix(.52, 1.04, pow(strand, .55)), fine);
  vec3 o = base * (sun2 * (s * .86 + .14) * wrap * 1.24 + night2 * (.84 + .22 * n.y)) * ao * (1. + .55 * hair + .16 * mottled);
  o += (base * .60 + .030) * pow(away, 1.8) * .40 * (.35 + .65 * s) * mix(.5, 1., low) + base * glow * ao;
  done(pow(clamp(o, 0., 1.), vec3(1. / 2.2)), 1.);
}`,
  // Lose Härchen an der Wolle: halb durchsichtig, sonst flimmerten sie
  fluff: `void main() {
  vec3 n = normalize(vn); float s = light(w, vec3(0, 0, 1));
  done(pow(pow(col.rgb, vec3(2.2)) * (sun2 * (s * .8 + .2) * (.75 + .25 * dot(n, sunny[2])) + night2 * .8), vec3(1. / 2.2)), col.a);
}`,
  // Filz: matt und fleckig, aus wirren Härchen. at: Ort in Maßen der Karte durch 100
  felt: `void main() {${INK}
  float fleck = grain(at * .9) * .10 + grain(at * 2.6 + 7.) * .12, hair = grain(vec2(at.x + at.y * .6, at.y - at.x * .6) * vec2(5., 22.)) * .13 + grain(vec2(at.x - at.y * .9, at.y + at.x * .9) * vec2(17., 4.6) + 3.) * .13;
  ${PLACE}
  base = pow(base, vec3(2.2)) * (1. + (fleck + hair) * 1.5); float wrap = clamp((dot(n, l) + .4) / 1.4, 0., 1.);
  vec3 o = base * (sun2 * (s * .92 + .08) * wrap * 1.02 + night2 * .66) + (base * .6 + .03) * pow(away, 2.) * .35 * s;
  done(pow(clamp(o, 0., 1.), vec3(1. / 2.2)), c.a * seen * col.a);
}`,
  // Reines Licht, wird addiert
  glow: `void main() {${INK}
  result = vec4(base * c.a * seen * col.a, 0.);
}`,
  // Der Schatten auf dem Tisch, nur neben der Karte
  table: `void main() {
  vec3 q = eye + (w - eye) * eye.z / (eye.z - w.z); if (abs(q.x) < .485 && abs(q.y) < .80) discard;
  float s = light(w, normalize(vn)), far = max(abs(q.x) / .72, abs(q.y) / 1.03); result = vec4(0., 0., 0., (1. - s) * .46 * smoothstep(1., .62, far) * fade);
}`,
};
// Glättet das fertige Bild um einen Hauch: Auf dichten Displays sieht man das nicht, aber die Ränder vieler kleiner Blätter zittern beim Neigen dann nicht mehr
export const MILD = [`#version 300 es
void main() { gl_Position = vec4(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1., 0., 1.); }`, `#version 300 es
precision highp float; uniform sampler2D tex; uniform vec2 far; out vec4 o;
void main() { vec2 p = gl_FragCoord.xy / vec2(textureSize(tex, 0)); o = .25 * (texture(tex, p + far) + texture(tex, p - far) + texture(tex, p + vec2(far.x, -far.y)) + texture(tex, p + vec2(-far.x, far.y))); }`];
// Der Blick der Lampe noch einmal, nur gröber: jeder soundsovielte Punkt aus dem feinen. So muss die Karte dafür nur einmal gezeichnet werden
export const SHRINK = [MILD[0], `#version 300 es
precision highp float; precision highp int; uniform highp sampler2D tex; uniform int each;
void main() { gl_FragDepth = texelFetch(tex, ivec2(gl_FragCoord.xy) * each + each / 2, 0).r; }`];
// Zufallszahlen für Korn und Härchen, einmal gerechnet statt für jeden Bildpunkt viermal
export const DUST = [MILD[0], `#version 300 es
precision highp float; out vec4 o;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void main() { vec2 p = floor(gl_FragCoord.xy); o = vec4(hash(p - 256. * step(128., p)), 0., 0., 1.); }`];
// front: LIGHT[2] in js/leap.js
export const fragment = (kind, front) => COMMON.replace("LIGHTZ", f(front)) + KINDS[kind];
