// Die Veredelungen als Shader (GLSL) für js/foil.js, von Perlglanz bis Goldlack. Hier steht nur, wie sie aussehen.
// Dazu live(): verbiegt das Kartenbild im animierten Design, und lit(): Licht hinter den Scheiben von „Buntglas“,
// Funkeln auf den Goldfäden von „Stickerei“. Alles drei geht mit und ohne Veredelung.
//
// Jede Veredelung hat zwei Teile. pattern(): wo Flocken, Splitter und Falten liegen. Das ist viel Arbeit und ändert sich nie, darum legt js/foil.js es für die große Karte einmal in zwei Bilder
// ab. design(): das Licht darauf, in jedem Bild neu. Was pattern() weitergibt, steht gepackt in A und B, immer: So sieht die Karte auf beiden Wegen gleich aus.
//
// Gerechnet wird in den Achsen der Karte, eine Kartenbreite ist 1. Lampe und Raum stehen still, die Karte dreht sich: Darum
// wandern Glanz und Farben beim Neigen so wie bei einer echten Folie. Jede Veredelung ist eine Funktion design(); sie liefert
// Farbe und Deckkraft. Das Kartenbild liegt über der Folie, die Linien der Zeichnung bleiben deshalb scharf und dunkel.
export const EYE = 2.7; // so weit ist das Auge von der Karte weg, in Kartenbreiten
export const PAD = .22; // so weit darf bei den Designs mit leap etwas über die Karte ragen, ringsum, in Kartenbreiten. Dieselbe Zahl steht bei .leaps in style.css
// Wo das Auge steht, in den Achsen der Karte, wenn sie um so viel Grad geneigt ist wie in rotateX() und rotateY(). So rechnet auch der Raum
export function eyeAt(turnX, turnY) {
  const a = turnX * Math.PI / 180, b = turnY * Math.PI / 180;
  return [-Math.sin(b) * Math.cos(a) * EYE, Math.sin(a) * EYE, Math.cos(b) * Math.cos(a) * EYE];
}

export const VERTEX = `#version 300 es
in vec2 at; out vec2 uv; uniform vec2 pad; void main() { uv = vec2(at.x, 1. - at.y) * (1. + 2. * pad) - pad; gl_Position = vec4(at * 2. - 1., 0, 1); }`;

const COMMON = `#version 300 es
precision highp float; precision highp int;
in vec2 uv;                 // auf der Karte 0..1, y nach unten; tritt etwas aus ihr heraus (js/leap.js), auch darüber hinaus
layout(location = 0) out vec4 result;
uniform sampler2D art;      // das Kartenbild
uniform vec2 tilt;          // Neigung im Bogenmaß: nach rechts, nach unten
uniform float seed;         // je Karte anders
uniform bool opened;         // das Bild zeigt den Raum hinter der Karte (js/room.js) oder was aus ihr heraustritt (js/leap.js)
uniform vec2 pad, held;     // so weit reicht das, was gemalt wird, und das Bild art über die Karte hinaus
uniform float outside;      // wie viel man davon neben der Karte sieht, 0 bis 1
uniform float px;           // Größe eines Bildpunkts
uniform vec4 zone[64];      // Bewegungen im animierten Design, je vier Vektoren, s. pose() in js/alive.js
uniform int zones;          // wie viele
uniform float flash;        // Blitz
uniform float lamp;         // Buntglas: wie stark man das Licht dahinter sieht, 0 bis 1
uniform float thread;       // Stickerei: wie stark die Goldfäden funkeln, 0 bis 1
uniform float time;         // Sekunden
const float TALL = 1.63867, PI = 3.14159265;
vec2 src;                   // diese Stelle im Kartenbild, s. live()
vec2 p; vec3 V, L, H;       // Stelle auf der Karte; Richtung zum Auge, zur Lampe, dazwischen

float hash(vec2 q) { q = fract(q * vec2(123.34, 456.21)); q += dot(q, q + 45.32); return fract(q.x * q.y); }
vec2 hash2(vec2 q) { return vec2(hash(q), hash(q + 17.17)); }
float noise(vec2 q) { vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
vec2 dir(float a) { return vec2(cos(a), sin(a)); }
vec4 A, B;                  // das Muster an dieser Stelle, acht Bytes
float byte(float v) { return floor(clamp(v, 0., 1.) * 255. + .5) / 255.; }                         // 0 bis 1 in einem
vec2 pack(float v) { float k = floor(clamp(v * .5 + .5, 0., 1.) * 65535. + .5), h = floor(k / 256.); return vec2(h, k - h * 256.) / 255.; } // −1 bis 1 in zweien, sonst sähe man Stufen
float unpack(vec2 b) { b = floor(b * 255. + .5); return (b.x * 256. + b.y) / 65535. * 2. - 1.; }
vec2 onArt(vec2 at) { return (at + held) / (1. + 2. * held); }
float inCard(vec2 at) { vec2 q = abs(vec2(at.x - .5, (at.y - .5) * TALL)) - vec2(.45, TALL * .5 - .05); float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - .05; return clamp(.5 - d / fwidth(d), 0., 1.); }

// Welche Stelle des Bildes hier zu sehen ist: macht die Bewegungen rückwärts, die äußerste zuerst. Am Rahmen steht alles still
vec2 live(vec2 at) {
  if (zones == 0) return at;
  vec2 c = vec2(at.x, at.y * TALL), from = c, k = min(c, vec2(1., TALL) - c); float free = smoothstep(.052, .16, min(k.x, k.y));
  if (free <= 0.) return at;
  for (int i = 0; i < zones; i++) {
    vec4 a = zone[i * 4], b = zone[i * 4 + 1], m = zone[i * 4 + 2], n = zone[i * 4 + 3];
    if (b.w == 1.) {                                              // biegen
      vec2 way = a.zw - a.xy; float l = length(way); way /= l; vec2 d = c - a.xy, side = vec2(-way.y, way.x);
      float s = dot(d, way) / l, w = abs(dot(d, side)) / b.x; if (s <= 0. || w >= 1.) continue;
      s = s < 1. ? s * s * (1.6 - .6 * s) : 1. - smoothstep(.1, 1., (s - 1.) * l / (b.x * 1.8)); // hinter der Spitze klingt es weich aus, sonst knickt sie
      c -= side * m.x * s * (1. - smoothstep(.32, 1., w));
    } else {
      vec2 d = c - a.xy, e = b.w == 0. ? vec2(b.x * d.x + b.y * d.y, -b.y * d.x + b.x * d.y) : d; float r = length(e / a.zw); if (r >= 1.) continue;
      if (b.w == 3.) {                                            // zudrücken: innen gestaucht, dafür außen gedehnt, so reißt nichts
        vec2 u = d / a.zw; float s = mix(n.w, 1., smoothstep(.5, 1., r)), y = abs(u.y), k = .6;
        c.y = a.y + sign(u.y) * a.w * (y < k * s ? y / s : k + (y - k * s) * (1. - k) / (1. - k * s)); continue;
      }
      float force = 1. - smoothstep(b.z, 1., r);
      if (b.w == 2.) { c -= m.xy * sin(dot(d, b.xy) - m.z) * force; continue; } // Wellen
      vec2 q = c - m.xy - n.xy; float s = sin(m.z), o = cos(m.z); // drehen, wachsen, verschieben
      q = vec2(o * q.x + s * q.y, -s * q.x + o * q.y); q = vec2(b.x * q.x + b.y * q.y, -b.y * q.x + b.x * q.y) / n.zw;
      c = mix(c, m.xy + vec2(b.x * q.x - b.y * q.y, b.y * q.x + b.x * q.y), force);
    }
  }
  c = clamp(mix(from, c, free), min(from, vec2(.059)), max(from, vec2(.941, TALL - .059))); // nichts vom Rahmen hereinziehen
  return vec2(c.x, c.y / TALL);
}
vec3 picture(vec2 at) {
  vec4 k = texture(art, onArt(at)); vec3 c = held.x > 0. ? k.rgb / max(k.a, .004) : k.rgb;
  return flash > 0. ? mix(c, vec3(1., .95, .62), flash * .8 * smoothstep(.25, .6, c.r - c.b)) : c;
}

// Buntglas: Hinter dem Fenster steht die Sonne, davor bewegt sich Laub. Beim Neigen bleibt sie, wo sie ist, und scheint durch andere
// Scheiben. Blei hält das Licht auf. Alles bleibt nah an den Farben des Bildes (etwa 0,8- bis 1,2-fach): Früher ging es von halb so hell bis doppelt, da war Weiß
// grell und Blau düster. Strahlen, die durch das Glas in den Raum fallen, gab es bis Version 396: Sie kosteten ein Drittel der Zeit, und man sah sie kaum
vec3 window(vec3 c, vec2 at) {
  vec2 q = vec2(at.x, at.y * TALL), sun = vec2(.5 + .20 * sin(time * .21), .56 + .16 * sin(time * .16 + 1.)) + tilt * vec2(-.85, -.85), away = q - sun;
  float d2 = dot(away, away), near = exp(-d2 * 3.4), core = exp(-d2 * 16.);
  float pane = smoothstep(.13, .42, max(c.r, max(c.g, c.b)));      // Glas oder Blei
  vec2 bent = q + .10 * (c.rg - c.bb);                             // jede Farbe bricht das Licht anders, so blitzt Scheibe für Scheibe auf
  float sway = .5 * noise(bent * 2.1 + vec2(time * .16, time * .09)) + .3 * noise(bent * 4.7 - vec2(time * .21, -time * .12) + 7.) + .2 * noise(bent * 11. + vec2(-time * .3, time * .22));
  float leaves = smoothstep(.36, .66, sway);
  float level = .80 + .15 * leaves + near * (.06 + .16 * leaves) + core * .06; // im Schatten kaum dunkler, in der Sonne kaum heller als das Bild
  vec3 g = c * mix(1., level, pane);
  g += c * c * pane * near * leaves * .12;                         // satte Farben leuchten am stärksten
  g /= max(1., max(g.r, max(g.g, g.b)));                           // nichts brennt aus, der Farbton bleibt
  vec2 b = min(q, vec2(1., TALL) - q);
  return mix(c, g, lamp * smoothstep(.012, .034, min(b.x, b.y)));  // der Rahmen gehört nicht zum Fenster
}

vec3 toCard(vec3 w) { float c = cos(tilt.x), s = sin(tilt.x); w = vec3(c * w.x - s * w.z, w.y, s * w.x + c * w.z); c = cos(tilt.y); s = sin(tilt.y); return vec3(w.x, c * w.y - s * w.z, s * w.y + c * w.z); }
vec3 toRoom(vec3 k) { float c = cos(tilt.y), s = sin(tilt.y); k = vec3(k.x, c * k.y + s * k.z, -s * k.y + c * k.z); c = cos(tilt.x); s = sin(tilt.x); return vec3(c * k.x + s * k.z, k.y, -s * k.x + c * k.z); }
float shine(vec3 n, float k) { return pow(max(dot(H, n), 0.), k); }
// Wie hell der Raum dort ist, wohin eine Fläche mit dieser Normale spiegelt: oben heller, dazu zwei schräge Lichtbänder
float room(vec3 n) {
  vec3 r = toRoom(reflect(-V, n)); float a = r.x * .62 + r.y * .78;
  return .22 + .38 * smoothstep(.7, -.8, r.y) + 1.05 * smoothstep(.20, .04, abs(a + .30)) + .55 * smoothstep(.09, .02, abs(a - .22));
}
// Poliertes Gold. Metall hat keine eigene Farbe, es färbt nur, was sich darin spiegelt: helle Fenster fast weiß, dunkle Ecken
// tiefbraun, weil das Licht dort mehrmals zwischen den Kanten hin und her geht. Dieser Kontrast macht es aus, nicht das Gelb
vec3 gold(vec3 n) {
  vec3 r = toRoom(reflect(-V, n)); float a = r.x * .60 + r.y * .80;
  float s = .10 + .40 * smoothstep(.60, -.70, r.y);
  s += 1.90 * smoothstep(.24, .02, abs(a + .30)) + .75 * smoothstep(.16, .02, abs(a - .30)) + .35 * smoothstep(.55, .95, a);
  s *= .52 + .48 * smoothstep(.0, .20, abs(a - .02));             // zwischen den Fenstern ist die Wand dunkel
  vec3 c = pow(vec3(1., .66, .20), vec3(1. + .75 * exp(-s * 1.8))) * s;
  c += vec3(1., .90, .66) * shine(n, 240.) * 1.8;
  return pow(1. - exp(-c * 1.9), vec3(1. / 2.2));
}
// Beugung an feinen Rillen: welche Farben in dieser Richtung hell werden (u: Gangunterschied, d: Abstand der Rillen)
float bump(float l, float c, float w) { l = (l - c) / w; return exp(-l * l); }
vec3 spectral(float l) { return vec3(bump(l, .615, .06) + .22 * bump(l, .42, .03), bump(l, .54, .052), bump(l, .455, .04)); }
vec3 diffract(float u, float d) { u = abs(u) * d; vec3 c = vec3(0); for (int n = 1; n < 6; n++) c += spectral(u / float(n)) / (.75 + .25 * float(n)); return c; }

// Stickerei: Jede Windung der Goldkordel ist ein kleiner Spiegel und zeigt woandershin. Beim Neigen blitzen darum immer andere auf, die
// hellsten mit einem Stern. Wo Goldfaden liegt, sagt die Deckkraft des Bildes, s. SPUR in tools/kartendesigns/stickerei.py
float golden(vec2 at, float lod) { return clamp((1. - textureLod(art, at, lod).a) * 32., 0., 1.); }
float facet(vec2 h, float k) { return pow(max(dot(H, normalize(vec3((h - .5) * vec2(1.3, 1.5), 1.))), 0.), k); }
vec3 threads(vec3 c, vec2 at) {
  vec2 q = vec2(at.x, at.y * TALL); float g = golden(at, 0.); vec3 o = c;
  if (g > 0.) {
    float s = 0., bright = smoothstep(.12, .55, c.g);
    for (int i = 0; i < 2; i++) {
      vec2 u = q * (i == 0 ? 170. : 96.) + float(i) * .4 + .6 * vec2(noise(q * 60.), noise(q * 60. + 7.));
      s += facet(hash2(floor(u) + seed), 420.) * smoothstep(.62, .12, length(fract(u) - .5));
    }
    vec3 n = normalize(vec3((vec2(noise(q * 4. + seed), noise(q * 4. + 23.)) - .5) * .7, 1.));
    o = mix(c, c * (.66 + .62 * room(n)) + vec3(1., .90, .62) * min(s * 1.4, 1.6) * (.25 + .95 * bright), g);
  }
  vec2 cell = floor(q * 13.);
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    vec2 k = cell + vec2(x, y), h = hash2(k + 3.3 + seed), at0 = (k + .1 + .8 * h) / 13., d = abs(q - at0);
    float on = golden(vec2(at0.x, at0.y / TALL), 1.); if (on < .35) continue;
    float turn = facet(hash2(k + 9.1 + seed), 150.), wink = pow(.5 + .5 * sin(time * (.7 + 1.1 * h.x) + h.y * 44.), 22.), big = on * max(turn, wink * .85);
    if (big < .02) continue;
    float reach = 46. / (.35 + .65 * big), r = length(d);
    o += vec3(1., .95, .80) * big * (exp(-r * r * 90000.) * 1.3 + exp(-d.x * reach * 1.6) * exp(-d.y * d.y * 420000.) + exp(-d.y * reach * 1.6) * exp(-d.x * d.x * 420000.) + .16 * exp(-r * 95.));
  }
  return mix(c, o, thread);
}
vec3 lit(vec3 c, vec2 at) { return lamp > 0. ? window(c, at) : thread > 0. ? threads(c, at) : c; }

`;

const PLACE = `
  p = vec2(uv.x, uv.y * TALL);
  vec3 q = vec3(p - vec2(.5, TALL * .5), 0.);
  V = normalize(toCard(vec3(0, 0, ${EYE})) - q); L = normalize(toCard(vec3(-.9, -1.7, 2.3)) - q); H = normalize(L + V);
  src = live(uv);`;
// Woher das Muster kommt. WHOLE rechnet es selbst, und mit mode 1 legt es nur das ab; READY holt das fertige
const WHOLE = { top: "layout(location = 1) out vec4 rest; uniform int mode;", how: "pattern(); if (mode == 1) { result = A; rest = B; return; }" };
const READY = { top: "uniform highp sampler2D first, second; uniform float low;", how: "ivec2 dot_ = ivec2(gl_FragCoord.xy - vec2(0., low)); A = texelFetch(first, dot_, 0); B = texelFetch(second, dot_, 0);" }; // low: So weit unten beginnt, was gemalt wird
const main = ({ top, how }) => `
${top}
void main() {${PLACE}
  ${how}
  vec4 c = design();
  if (zones > 0 || opened || lamp + thread > 0.) c = vec4(mix(lit(picture(src), src), c.rgb, c.a), 1.); // sonst sähe man zwischen dem Goldstaub das unbewegte Bild
  c.rgb = clamp(c.rgb, 0., 1.);
  if (held.x > 0.) { float a = texture(art, onArt(src)).a; c.rgb = mix(picture(src), c.rgb, smoothstep(.5, .9, a)); c.a *= a; } // Schatten neben der Karte bleiben Schatten
  if (pad.x > 0.) c.a *= mix(outside, 1., inCard(uv));
  result = vec4(c.rgb * c.a, c.a);
}`;
// Ein Hauch Lack über der ganzen Karte
const GLOSS = "vec3 gloss(vec3 c) { return mix(c, vec3(1), .10 * pow(max(dot(reflect(-L, vec3(0, 0, 1)), V), 0.), 30.)); }\n";

// Die Folien liegen unter der Farbe und kennen nur sie. Was Motiv und was Hintergrund ist, müssen sie nicht wissen, darum passen sie auf jedes Design
const UNDER = `${GLOSS}
vec3 art_() { return lit(picture(src), src); }
float lum(vec3 c) { return dot(c, vec3(.30, .59, .11)); }
vec3 pastel(float u) { return .5 + .5 * cos(2. * PI * (u + vec3(0., .33, .67))); }
`;

// ---- Perlglanz: Glimmer im Papier, wie beim Kirazuri der Farbholzschnitte
const PEARL = [`
void pattern() {
  vec2 big = vec2(noise(p * 1.7 + seed), noise(p * 1.7 + seed + 40.)) - .5, fine = vec2(noise(p * 150.), noise(p * 150. + 9.)) - .5, n = big * .55 + fine * .16;
  A = vec4(pack(n.x), pack(n.y)); B = vec4(pack(big.x), 0., 0.);
}`, `${UNDER}
vec4 design() {
  vec3 c = art_(); float b = smoothstep(.12, .80, lum(c));
  vec3 n = normalize(vec3(unpack(A.xy), unpack(A.zw), 1.));
  float r = room(n), u = dot((L + V).xy, dir(.9)) * 1.5 + unpack(B.xy) * .5 + p.y * .22;
  vec3 pearl = mix(vec3(1), pastel(u), .18);
  vec3 foil = (.76 + .22 * min(r, 1.1)) * pearl;
  float s = 0.;
  for (int i = 0; i < 2; i++) {                                    // einzelne Plättchen blitzen auf
    vec2 q = p * (i == 0 ? 95. : 58.) + float(i) * 3.7; vec2 h = hash2(floor(q) + seed);
    s += pow(max(dot(H, normalize(vec3((h - .5) * 1.5, 1.))), 0.), 700.) * smoothstep(.42, .10, length(fract(q) - .5));
  }
  c = mix(c * (.90 + .14 * r), c * foil, b) + s * pearl * (.12 + .42 * b);
  return vec4(gloss(c), 1.);
}`];

// ---- Goldstaub: gestreutes Blattgold wie beim Sunago auf alten Papieren, dichter am Rand und in Schwaden. Der Rest bleibt durchsichtig
const DUST = [`
mat2 turn(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }
vec3 flakes(float scale, float size, float density, float rough) { // Neigung der Flocke, Deckkraft
  vec2 q = p * scale, c = floor(q); vec3 o = vec3(0);
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    vec2 k = c + vec2(x, y), h = hash2(k + scale + seed), at0 = k + .15 + .7 * h, where = at0 / scale;
    float s = size * (.45 + .75 * hash(k + 3.1)), reach = 1.4143 * (s * (1. + .5 * rough) + px * scale); if (dot(q - at0, q - at0) > reach * reach) continue; // reicht nie bis hierher, wie bei den meisten
    float e = min(min(where.x, 1. - where.x), min(where.y, TALL - where.y)), luck = hash(k + 7.7 + seed);
    float rim = density * (1.25 * exp(-e * 10.) + .015), cloud = density * .50 * smoothstep(.62, .20, e); if (luck > rim + cloud) continue; // auch im dichtesten Schwaden läge hier keine
    float mist = smoothstep(.50, .74, noise(where * vec2(1.6, 4.6) + seed * 1.7) * .7 + .3 * noise(where * 9. + seed)); if (luck > rim + cloud * mist) continue;
    vec2 d = turn(h.x * 6.3) * (q - at0); d.y *= 1. + .7 * h.y;
    float r = max(abs(d.x), abs(d.y)) + (noise(d * 6. / size + k) - .5) * rough * s, m = smoothstep(s + px * scale, s - px * scale, r); if (m <= o.z) continue;
    o = vec3((hash2(k + 19.) - .5) * .62 + (vec2(noise(q * 3.), noise(q * 3. + 8.)) - .5) * .20, m);
  }
  return o;
}
// Drei Größen übereinander. Mehr als zwei Flocken sieht man an keiner Stelle: eine, und an ihrem Rand die darunter
void pattern() {
  vec3 a = flakes(74., .32, .56, .5), b = flakes(30., .35, .36, .6), c = flakes(13., .30, .22, .5);
  vec3 w = vec3(a.z > 0. ? (1. - b.z) * (1. - c.z) : 0., b.z * (1. - c.z), c.z); // wie viel jede zeigt
  vec3 top = vec3(a.xy, w.x), low = vec3(b.xy, w.y), last = vec3(c.xy, w.z), x;
  if (low.z > top.z) { x = top; top = low; low = x; } if (last.z > low.z) low = last; if (low.z > top.z) { x = top; top = low; low = x; }
  A = vec4(pack(top.x), pack(top.y));
  B = vec4(byte(low.x + .5), byte(low.y + .5), (floor(top.z * 15. + .5) * 16. + floor(low.z * 15. + .5)) / 255., byte(1. - (1. - a.z) * (1. - b.z) * (1. - c.z)));
}`, `
vec3 flake(vec2 t) { vec3 n = normalize(vec3(t, 1.)); return gold(n) + vec3(1., .92, .70) * shine(n, 120.) * 1.2; }
vec4 design() {
  if (B.w == 0.) return vec4(0);
  float k = floor(B.z * 255. + .5), top = floor(k / 16.), low = k - top * 16.;
  vec3 o = flake(vec2(unpack(A.xy), unpack(A.zw))) * top / 15.; if (low > 0.) o += flake(B.xy - .5) * low / 15.;
  return vec4(o, B.w);
}`];

// ---- Eissplitter: gesprungenes Eis, jedes Stück spiegelt anders, und manche sind noch einmal zersprungen
const ICE = [`
vec4 crack(vec2 g, float salt) {                                  // Kennung, Abstand zur Fuge, Mitte
  vec2 c = floor(g), cell = c, mid = c; float near = 9., next = 9.;
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = c + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); float d = distance(g, s); if (d < near) { next = near; near = d; cell = o; mid = s; } else next = min(next, d); }
  float gap = 9.; if (next - near < .102 + px * 51.) for (int y = -2; y < 3; y++) for (int x = -2; x < 3; x++) { vec2 o = cell + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); if (o != cell) gap = min(gap, dot(.5 * (s + mid) - g, normalize(s - mid))); }
  return vec4(cell, gap, near);                                    // weit weg von jeder Fuge ist gap 9: Genau braucht man ihn nur, wo man sie sieht
}
void pattern() {                                                  // zwei Zufallszahlen für das Stück, zwei für den Splitter darin, ob es einen gibt, Fuge
  vec2 w = p + .012 * (vec2(noise(p * 5. + seed), noise(p * 5. + 30.)) - .5);
  vec4 a = crack(w * vec2(3.7, 3.3), 0.); float fine = step(.42, hash(a.xy + 8.)); // manche Stücke sind noch einmal zersprungen
  vec4 b = fine > 0. ? crack(w * 8.4, 50.) : vec4(0); vec2 h = hash2(a.xy + 5.5) - .5, k = hash2(b.xy + 1.5);
  A = vec4(pack(h.x), pack(h.y)); B = vec4(byte(k.x), byte(k.y), fine, byte(max(smoothstep(.012 + px * 4., .0, a.z / 3.5 * 1.), fine * .6 * smoothstep(.006 + px * 3., .0, b.z / 8.4))));
}`, `${UNDER}
// Folie unter der Farbe: Helles lässt sie ganz durch, Dunkles kaum
vec3 under(vec3 c, vec3 foil) { return c * foil + max(foil - 1., 0.) * (.10 + .25 * lum(c)); }
vec4 design() {
  vec3 c = art_(); vec2 h = vec2(unpack(A.xy), unpack(A.zw)), k = B.xy - .5; float fine = B.z, seam = B.w;
  vec3 n = normalize(vec3(h * .62 + k * .42 * fine, 1.)); float s = shine(n, 24.);
  vec3 rainbow = diffract(dot((L + V).xy + n.xy * 1.5, dir(h.x * 6.3 + k.y * 2. * fine)) + dot(p, dir(h.y * 9.)) * .55, 2.3);
  vec3 foil = vec3(.70 + .20 * room(n) + .26 * s) + rainbow * (.20 + .50 * s);
  c = under(c, foil) + (1. - lum(c)) * rainbow * (.04 + .16 * s);
  c = mix(c, c * .72 + vec3(.95, 1., 1.) * .26 * room(normalize(vec3(h.yx, 1.))), seam * .85);
  return vec4(gloss(c), 1.);
}`];

// ---- Goldlack: Blasses wird Blattgold, Kräftiges bleibt als Email stehen, Dunkles wird Lack, wie beim Maki-e
const LACQUER = [`
void pattern() {                                                  // Falten und Ränder des Blattgolds, die Wellen im Lack
  // Blattgold liegt in Blättern, die sich an den Rändern ein wenig überlappen
  vec2 q = (p + vec2(.07, .11) + .006 * (vec2(noise(p * 9.), noise(p * 9. + 4.)) - .5)) / .335, id = floor(q), f = fract(q); vec2 h = hash2(id + seed) - .5;
  float lap = max(smoothstep(.035, .030, f.x) * smoothstep(-.01, .004, f.x), smoothstep(.035, .030, f.y));
  vec2 crease = (vec2(noise(p * 5. + id * 3.), noise(p * 5. + id * 3. + 9.)) - .5) * .23 + (vec2(noise(p * 26.), noise(p * 26. + 3.)) - .5) * .10 + h * .16;
  A = vec4(pack(crease.x), pack(crease.y)); B = vec4(byte(noise(p * 2.4)), byte(noise(p * 2.4 + 6.)), byte(lap), 1.);
}`, `${UNDER}
float light(vec2 at, float lod) { return lum(textureLod(art, onArt(at), lod).rgb); }
vec2 slope(vec2 at, float r, float lod) { return vec2(light(at + vec2(r, 0), lod) - light(at - vec2(r, 0), lod), light(at + vec2(0, r / TALL), lod) - light(at - vec2(0, r / TALL), lod)); }
vec4 design() {
  vec3 c = art_(); float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b)), sat = (hi - lo) / max(hi, .2), l = lum(c);
  float warm = c.r >= c.g && c.g >= c.b ? smoothstep(.40, .62, (c.g - c.b) / max(c.r - c.b, .02)) : 0., yellow = warm * smoothstep(.62, .74, (c.g - c.b) / max(c.r - c.b, .02)); // gelbliches Papier ist auch blass, blasses Rosa oder Violett nicht
  float email = mix(smoothstep(.10, .24, sat), smoothstep(.46, .66, sat), warm) * smoothstep(.10, .25, hi) * (1. - yellow), leaf = smoothstep(.34, .66, hi) * (1. - email);
  vec2 g = slope(src, max(.0026, px * 1.2), 0.) * .9 + slope(src, .008, 2.5) * .7;
  vec3 n = normalize(vec3(vec2(unpack(A.xy), unpack(A.zw)) + g, 1.)); vec3 metal = gold(n);
  metal = mix(metal, vec3(.86, .60, .20) * (.62 + .45 * room(n)), .52) * (.52 + .54 * l) * (1. - .13 * B.z); // ruhiger als eine polierte Leiste
  vec3 up = normalize(vec3(g * .7 + (B.xy - .5) * .10, 1.)); float r = room(up);
  vec3 enamel = pow(c, vec3(1.12)) * (.84 + .24 * r) + shine(up, 70.) * .22;
  vec3 lacquer = c * .80 + vec3(.95, .80, .62) * (pow(r, 2.) * .055 + shine(up, 60.) * .14);
  c = mix(lacquer, enamel, smoothstep(.16, .40, hi) * (1. - leaf)); c = mix(c, enamel, email); c = mix(c, metal, leaf);
  return vec4(gloss(c), 1.);
}`];

// ---- Ohne Veredelung: nur das bewegte Bild, s. js/alive.js, das Licht im Buntglas oder das Funkeln der Stickerei
const PLAIN = ["void pattern() { A = B = vec4(0); }", "vec4 design() { return vec4(0); }"];

// Je Veredelung zwei Shader: <id> rechnet alles, <id>+ nur das Licht auf dem fertigen Muster
export const FRAGMENTS = {};
for (const [id, [pattern, light]] of Object.entries({ plain: PLAIN, perlglanz: PEARL, goldstaub: DUST, eissplitter: ICE, goldlack: LACQUER })) {
  FRAGMENTS[id] = COMMON + pattern + light + main(WHOLE);
  if (id !== "plain") FRAGMENTS[`${id}+`] = COMMON + light + main(READY);
}
