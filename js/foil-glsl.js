// Die Veredelungen als Shader (GLSL) für js/foil.js, von Perlglanz bis Jahreszeit. Hier steht nur, wie sie aussehen.
// Dazu live(): verbiegt das Kartenbild im animierten Design, und lit(): Licht hinter den Scheiben von „Buntglas“,
// Funkeln auf den Goldfäden von „Stickerei“. Alles drei geht mit und ohne Veredelung.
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
out vec4 result;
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
// Scheiben. Blei hält das Licht auf; durch das Glas fallen farbige Strahlen in den Raum. Alles bleibt nah an den Farben des Bildes (etwa 0,8- bis
// 1,2-fach): Früher ging es von halb so hell bis doppelt, da war Weiß grell und Blau düster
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
  // Strahlen: was in Richtung Sonne an Glas liegt, färbt sie; Blei wirft dunkle Streifen
  vec3 ray = vec3(0); float all = 0., w = 1.;
  for (int i = 0; i < 14; i++) {
    vec2 s = sun + away * (1. - .052 * (float(i) + .6 * hash(gl_FragCoord.xy)));
    ray += textureLod(art, vec2(s.x, s.y / TALL), 3.).rgb * w; all += w; w *= .93;
  }
  ray /= all;
  vec2 to = away / sqrt(d2 + 1e-6); float fan = .55 * noise(to * 5. + time * .12) + .45 * noise(to * 13. - time * .17 + 3.); // rundum ohne Naht
  float beam = smoothstep(.40, .66, fan) * smoothstep(.01, .12, d2) * exp(-d2 * 1.1);
  vec3 halo = textureLod(art, at, 5.).rgb;                         // Überstrahlen, auch über die Ruten
  vec3 air = ray * mix(ray, vec3(1), .12) * beam * .40 + halo * halo * (near * (.03 + .09 * leaves) + core * .07);
  g = 1. - (1. - min(g, 1.)) * (1. - clamp(air, 0., 1.));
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

float inside() { vec2 b = min(p, vec2(1., TALL) - p); return min(b.x, b.y); } // Abstand zum Rand der Karte
`;

const PLACE = `
  p = vec2(uv.x, uv.y * TALL);
  vec3 q = vec3(p - vec2(.5, TALL * .5), 0.);
  V = normalize(toCard(vec3(0, 0, ${EYE})) - q); L = normalize(toCard(vec3(-.9, -1.7, 2.3)) - q); H = normalize(L + V);
  src = live(uv);`;
const MAIN = `
void main() {${PLACE}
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
const TURN = "mat2 turn(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }\n";

// ---- Perlglanz: Glimmer im Papier, wie beim Kirazuri der Farbholzschnitte
const PEARL = `${UNDER}
vec4 design() {
  vec3 c = art_(); float b = smoothstep(.12, .80, lum(c));
  vec2 big = vec2(noise(p * 1.7 + seed), noise(p * 1.7 + seed + 40.)) - .5, fine = vec2(noise(p * 150.), noise(p * 150. + 9.)) - .5;
  vec3 n = normalize(vec3(big * .55 + fine * .16, 1.));
  float r = room(n), u = dot((L + V).xy, dir(.9)) * 1.5 + big.x * .5 + p.y * .22;
  vec3 pearl = mix(vec3(1), pastel(u), .18);
  vec3 foil = (.76 + .22 * min(r, 1.1)) * pearl;
  float s = 0.;
  for (int i = 0; i < 2; i++) {                                    // einzelne Plättchen blitzen auf
    vec2 q = p * (i == 0 ? 95. : 58.) + float(i) * 3.7; vec2 h = hash2(floor(q) + seed);
    s += pow(max(dot(H, normalize(vec3((h - .5) * 1.5, 1.))), 0.), 700.) * smoothstep(.42, .10, length(fract(q) - .5));
  }
  c = mix(c * (.90 + .14 * r), c * foil, b) + s * pearl * (.12 + .42 * b);
  return vec4(gloss(c), 1.);
}`;

// ---- Goldstaub: gestreutes Blattgold wie beim Sunago auf alten Papieren, dichter am Rand und in Schwaden. Der Rest bleibt durchsichtig
const DUST = `${TURN}
vec4 flakes(float scale, float size, float density, float rough) {
  vec2 q = p * scale, c = floor(q); vec4 o = vec4(0);
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    vec2 k = c + vec2(x, y), h = hash2(k + scale + seed), at0 = k + .15 + .7 * h, where = at0 / scale;
    float s = size * (.45 + .75 * hash(k + 3.1)), reach = 1.4143 * (s * (1. + .5 * rough) + px * scale); if (dot(q - at0, q - at0) > reach * reach) continue; // reicht nie bis hierher, wie bei den meisten
    float e = min(min(where.x, 1. - where.x), min(where.y, TALL - where.y));
    float mist = smoothstep(.50, .74, noise(where * vec2(1.6, 4.6) + seed * 1.7) * .7 + .3 * noise(where * 9. + seed));
    float want = density * (1.25 * exp(-e * 10.) + .50 * mist * smoothstep(.62, .20, e) + .015); if (hash(k + 7.7 + seed) > want) continue;
    vec2 d = turn(h.x * 6.3) * (q - at0); d.y *= 1. + .7 * h.y;
    float r = max(abs(d.x), abs(d.y)) + (noise(d * 6. / size + k) - .5) * rough * s, m = smoothstep(s + px * scale, s - px * scale, r); if (m <= o.a) continue;
    vec2 t = hash2(k + 19.) - .5; vec3 n = normalize(vec3(t * .62 + (vec2(noise(q * 3.), noise(q * 3. + 8.)) - .5) * .20, 1.));
    o = vec4(gold(n) + vec3(1., .92, .70) * shine(n, 120.) * 1.2, m);
  }
  return o;
}
vec4 design() {
  vec4 a = flakes(74., .32, .56, .5), b = flakes(30., .35, .36, .6), c = flakes(13., .30, .22, .5);
  vec4 o = a; o = mix(o, vec4(b.rgb, 1.), b.a); o = mix(o, vec4(c.rgb, 1.), c.a);
  return vec4(o.rgb, o.a);
}`;

// ---- Eissplitter: gesprungenes Eis, jedes Stück spiegelt anders, und manche sind noch einmal zersprungen
const ICE = `${UNDER}
// Folie unter der Farbe: Helles lässt sie ganz durch, Dunkles kaum
vec3 under(vec3 c, vec3 foil) { return c * foil + max(foil - 1., 0.) * (.10 + .25 * lum(c)); }
vec4 crack(vec2 g, float salt) {                                  // Kennung, Abstand zur Fuge, Mitte
  vec2 c = floor(g), cell = c, mid = c; float near = 9., next = 9.;
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = c + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); float d = distance(g, s); if (d < near) { next = near; near = d; cell = o; mid = s; } else next = min(next, d); }
  float gap = 9.; if (next - near < .102 + px * 51.) for (int y = -2; y < 3; y++) for (int x = -2; x < 3; x++) { vec2 o = cell + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); if (o != cell) gap = min(gap, dot(.5 * (s + mid) - g, normalize(s - mid))); }
  return vec4(cell, gap, near);                                    // weit weg von jeder Fuge ist gap 9: Genau braucht man ihn nur, wo man sie sieht
}
vec4 design() {
  vec3 c = art_(); vec2 w = p + .012 * (vec2(noise(p * 5. + seed), noise(p * 5. + 30.)) - .5);
  vec4 a = crack(w * vec2(3.7, 3.3), 0.); float fine = step(.42, hash(a.xy + 8.)); // manche Stücke sind noch einmal zersprungen
  vec4 b = fine > 0. ? crack(w * 8.4, 50.) : vec4(0); vec2 h = hash2(a.xy + 5.5) - .5, k = hash2(b.xy + 1.5) - .5;
  vec3 n = normalize(vec3(h * .62 + k * .42 * fine, 1.)); float s = shine(n, 24.);
  vec3 rainbow = diffract(dot((L + V).xy + n.xy * 1.5, dir(h.x * 6.3 + k.y * 2. * fine)) + dot(p, dir(h.y * 9.)) * .55, 2.3);
  vec3 foil = vec3(.70 + .20 * room(n) + .26 * s) + rainbow * (.20 + .50 * s);
  float seam = max(smoothstep(.012 + px * 4., .0, a.z / 3.5 * 1.), fine * .6 * smoothstep(.006 + px * 3., .0, b.z / 8.4));
  c = under(c, foil) + (1. - lum(c)) * rainbow * (.04 + .16 * s);
  c = mix(c, c * .72 + vec3(.95, 1., 1.) * .26 * room(normalize(vec3(h.yx, 1.))), seam * .85);
  return vec4(gloss(c), 1.);
}`;

// ---- Goldlack: Blasses wird Blattgold, Kräftiges bleibt als Email stehen, Dunkles wird Lack, wie beim Maki-e
const LACQUER = `${UNDER}
float light(vec2 at, float lod) { return lum(textureLod(art, onArt(at), lod).rgb); }
vec2 slope(vec2 at, float r, float lod) { return vec2(light(at + vec2(r, 0), lod) - light(at - vec2(r, 0), lod), light(at + vec2(0, r / TALL), lod) - light(at - vec2(0, r / TALL), lod)); }
vec4 design() {
  vec3 c = art_(); float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b)), sat = (hi - lo) / max(hi, .2), l = lum(c);
  float warm = c.r >= c.g && c.g >= c.b ? smoothstep(.40, .62, (c.g - c.b) / max(c.r - c.b, .02)) : 0., yellow = warm * smoothstep(.62, .74, (c.g - c.b) / max(c.r - c.b, .02)); // gelbliches Papier ist auch blass, blasses Rosa oder Violett nicht
  float email = mix(smoothstep(.10, .24, sat), smoothstep(.46, .66, sat), warm) * smoothstep(.10, .25, hi) * (1. - yellow), leaf = smoothstep(.34, .66, hi) * (1. - email);
  vec2 g = slope(src, max(.0026, px * 1.2), 0.) * .9 + slope(src, .008, 2.5) * .7;
  // Blattgold liegt in Blättern, die sich an den Rändern ein wenig überlappen
  vec2 q = (p + vec2(.07, .11) + .006 * (vec2(noise(p * 9.), noise(p * 9. + 4.)) - .5)) / .335, id = floor(q), f = fract(q); vec2 h = hash2(id + seed) - .5;
  float lap = max(smoothstep(.035, .030, f.x) * smoothstep(-.01, .004, f.x), smoothstep(.035, .030, f.y));
  vec2 crease = (vec2(noise(p * 5. + id * 3.), noise(p * 5. + id * 3. + 9.)) - .5) * .23 + (vec2(noise(p * 26.), noise(p * 26. + 3.)) - .5) * .10;
  vec3 n = normalize(vec3(h * .16 + crease + g * 1.0, 1.)); vec3 metal = gold(n);
  metal = mix(metal, vec3(.86, .60, .20) * (.62 + .45 * room(n)), .52) * (.52 + .54 * l) * (1. - .13 * lap); // ruhiger als eine polierte Leiste
  vec3 up = normalize(vec3(g * .7 + (vec2(noise(p * 2.4), noise(p * 2.4 + 6.)) - .5) * .10, 1.)); float r = room(up);
  vec3 enamel = pow(c, vec3(1.12)) * (.84 + .24 * r) + shine(up, 70.) * .22;
  vec3 lacquer = c * .80 + vec3(.95, .80, .62) * (pow(r, 2.) * .055 + shine(up, 60.) * .14);
  c = mix(lacquer, enamel, smoothstep(.16, .40, hi) * (1. - leaf)); c = mix(c, enamel, email); c = mix(c, metal, leaf);
  return vec4(gloss(c), 1.);
}`;

// ---- Jahreszeit: Vor der Karte schwebt, was zum Monat gehört: Schnee, Pflaumen- und Kirschblüten, Glyzinien, Iris, Glühwürmchen, Buschklee, Mondstaub,
// Chrysanthemen, Ahorn, Regen, wieder Schnee. Drei Ebenen; die nahe wandert beim Neigen weiter als die fernen, und alles wirft Schatten auf die Karte (LEAVES).
// Bei den Designs mit einem Raum dahinter fällt es in ihm, zwischen den Bögen: Dort malt es js/room-glsl.js mit derselben Funktion boxed_()
// Die Ebenen, je [wie weit vor oder hinter der Karte, Felder je Kartenbreite, in wie vielen ein Blatt ist]
const FRONT = [[.05, 6.8, .26], [.12, 4.6, .20], [.24, 3.1, .10]], BOX = [[.075, 6.5, .13], [.24, 7.4, .17], [.42, 7.8, .19], [.66, 8.2, .21]];
const float = (n) => (Number.isInteger(n) ? `${n}.` : String(n));
const MONTH = `
uniform int month;
bool glowing() { return month == 6 || month == 8; }                // leuchtet selbst, statt etwas zu verdecken
bool rainy() { return month == 11; }
bool snowy() { return month == 1 || month == 12; }
`;
export const FALLING = `${TURN}${MONTH}uniform float clock;        // Sekunden, in denen es gefallen ist; steht still, solange die Karte ruht
float petal(vec2 d, float notch) { d.y += .10; float r = length(d * vec2(1.35 + .5 * d.y, 1.)); return r - .42 + notch * .16 * exp(-d.x * d.x * 90.) * step(0., d.y); }
float maple(vec2 d) {                                             // sieben Zipfel, unten kürzer
  float t = atan(d.x, d.y), r = length(d), a = abs(t), k = .19;
  for (int i = 0; i < 4; i++) { float c = float(i) * .80, w = i == 3 ? .34 : .40, l = i == 3 ? .30 : .52 - .035 * float(i * i); k = max(k, l * (1. - .62 * min(abs(a - c) / w, 1.))); }
  return min(r - k, max(abs(d.x) - .014, max(d.y, -d.y - .52)));
}
// Jede Ebene ist in Felder geteilt, in jedem höchstens ein Blatt. fields(): Form eines Felds, für Regen schmal und hoch · gone(): wie weit alles schon gefallen ist
vec2 fields() { return rainy() ? vec2(.55, 2.6) : vec2(1.); }
vec2 gone(float pace) { return vec2(rainy() ? -.64 : .12, 1.) * clock * pace * (rainy() ? 1.25 : snowy() ? .055 : glowing() ? -.012 : .075); }
// Das Blatt in Feld k, false: Dort ist keines. id: welche Ebene · mid: seine Mitte, in Feldern · how: Größe, Drehung, wie weit es gekippt ist, und eine eigene Zahl
bool leaf_(vec2 k, float id, float amount, out vec2 mid, out vec4 how) {
  vec2 z = hash2(k + id * 17. + 5.); if (z.x > amount * (rainy() ? 2.4 : glowing() ? 2. : 1.)) return false;
  vec2 h = hash2(k + id * 31. + seed); float ph = h.x * 40.; mid = k + .24 + .52 * h; if (!rainy()) mid += .14 * vec2(sin(clock * (.5 + h.y * .5) + ph), .5 * cos(clock * .7 + ph));
  how = vec4(.62 + .5 * z.y, clock * (h.y - .5) * 1.1 + ph, cos(clock * (.6 + h.x * .7) + ph), ph); return true;
}
// Ob es noch da ist, 0 bis 1: Kurz vor den Wänden vergeht es, sonst schnitten sie es ab. walls: wo links, rechts und unten Schluss ist, von der Mitte der Karte aus
float there_(vec2 mid, float big, float scale, vec2 fallen, vec2 walls) {
  if (walls.x >= 1. || rainy()) return 1.;
  vec2 now = mid / scale + fallen - vec2(.5, TALL * .5), r = walls - vec2(abs(now.x), now.y) - (glowing() ? .02 : .42 * big / scale); return smoothstep(.0, .05, min(r.x, r.y));
}
float thin(float flip) { return .35 + .65 * abs(flip); }           // gekippt sieht man es schmaler
// Farbe und Deckkraft an der Stelle d, von seiner Mitte aus. soft: wie unscharf · spot: Größe eines Bildpunkts in Feldern · toLight: zwischen Auge und Lampe
vec4 look_(vec2 d, vec4 how, float soft, float spot, vec3 toLight) {
  int m = month; float big = how.x, spin = how.y, flip = how.z, ph = how.w, s = soft + spot / big; vec2 e = turn(spin) * d / big; e.y /= thin(flip);
  vec3 col; float a, bright = .74 + .30 * abs(flip);
  if (m == 2) { e *= 1.25; a = smoothstep(s, -s, length(e) - .36); col = mix(vec3(.93, .30, .44), vec3(1., .72, .78), smoothstep(-.3, .35, e.y)); }
  else if (m == 3) { a = smoothstep(s, -s, petal(e, 1.)); col = mix(vec3(.96, .52, .64), vec3(1., .90, .93), smoothstep(-.42, .25, e.y)); }
  else if (m == 4) { e *= 1.35; a = smoothstep(s, -s, petal(e, .3)); col = mix(vec3(.42, .27, .66), vec3(.80, .70, .95), smoothstep(-.4, .3, e.y)); }
  else if (m == 5) { e *= 1.30; a = smoothstep(s, -s, petal(e, 0.)); col = mix(vec3(.93, .80, .30), vec3(.36, .30, .74), smoothstep(-.44, -.24, e.y)); }
  else if (m == 7) { e *= 1.7; a = smoothstep(s, -s, petal(e, .2)); col = mix(vec3(.62, .10, .36), vec3(.93, .46, .66), smoothstep(-.4, .3, e.y)); }
  else if (m == 9) { a = smoothstep(s * 2., -s * 2., length(e * vec2(3.1, 1.15)) - .44); col = mix(vec3(.88, .52, .08), vec3(1., .86, .36), smoothstep(-.4, .3, e.y)); }
  else if (m == 10) { a = smoothstep(s, -s, maple(e * .92)); col = mix(vec3(.93, .45, .10), vec3(.78, .10, .08), smoothstep(.0, .42, length(e) + .2 * (ph / 40. - .5))); col *= 1. - .22 * smoothstep(.02, .0, abs(e.x)); }
  else if (rainy()) { float w = .02 * big; a = smoothstep(w + spot, w * .2, abs(d.x)) * smoothstep(.95, .2, abs(d.y)) * .75; col = vec3(.80, .89, 1.); }
  else if (glowing()) {
    float r = length(d), on = pow(.5 + .5 * sin(clock * (.8 + ph / 40.) + ph), m == 6 ? 2. : 5.);
    a = (exp(-r * r * 170.) + .55 * exp(-r * 8.5)) * (.15 + .85 * on) * smoothstep(.56, .3, r); col = mix(m == 6 ? vec3(.80, 1., .30) : vec3(1., .97, .84), vec3(1), exp(-r * r * 420.));
  } else { float r = length(d) / big; a = smoothstep(.20 + s, .12 - s, r); col = vec3(.97, .985, 1.); bright = 1.; if (r < .3) a *= .72 + .28 * abs(sin(atan(e.y, e.x) * 3.)); }
  if (!rainy() && !glowing()) col = col * bright + vec3(1., .97, .95) * pow(max(dot(toLight, normalize(vec3(dir(spin) * flip * .5, 1.))), 0.), 30.) * .22;
  return vec4(col, a);
}
// Im Kasten: vier Ebenen hintereinander, die vorderste zuerst. x: wie tief sie steht · y, z: scale und amount
const vec3 LAYER[4] = vec3[4](${BOX.map((l) => `vec3(${l.map(float)})`)});
const vec3 SUN_ = normalize(vec3(-.22, -.35, 1.));                // zwischen Auge und Lampe, im Kasten überall gleich
vec2 walls_(int i) { return vec2(.458, .772 - .15 * LAYER[i].x); }
`;
// Nur für den Raum hinter der Karte, s. js/room-glsl.js
export const DRIFT = `
// Eine Ebene, at: Stelle darin in Kartenbreiten, scale: Felder je Kartenbreite. Fragt an jedem Bildpunkt alle Felder ringsum, das ist teuer: nur für den Raum, wo die Bögen
// dazwischen stehen. Sonst bekommt jedes Blatt ein eigenes Viereck, s. LEAVES
vec4 drift(vec2 at, float id, float scale, float amount, float pace, float spot, vec3 toLight, vec2 walls) {
  vec2 size = fields(), fallen = gone(pace), q = at - fallen; if (rainy()) q.x += q.y * -.13;
  q = q * scale / size; vec2 c = floor(q); vec4 o = vec4(0);
  ivec2 far = ivec2(q.x - c.x < .5 ? 1 : -1, q.y - c.y < .5 ? 1 : -1); // kein Blatt reicht über mehr als ein halbes Nachbarfeld, darum genügen die vier nächsten Felder
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    if (x == far.x || y == far.y) continue;
    vec2 mid; vec4 how; if (!leaf_(c + vec2(x, y), id, amount, mid, how)) continue;
    float there = there_(mid, how.x, scale, fallen, walls); if (there <= 0.) continue;
    vec4 a = look_((q - mid) * size, how, 0., spot * scale, toLight); a.a *= there; if (a.a > o.a) o = a;
  }
  return o;
}
// Was man vom Auge aus in Richtung way auf Ebene i sieht; mit way ist man genau an der Karte. at: wo im Kasten, wie in js/room-glsl.js · walled: ob er Wände und
// Boden hat; der Boden steigt nach hinten an
vec4 boxed_(int i, vec3 eye, vec3 way, float spot, bool walled, out vec3 at) {
  float t = 1. + LAYER[i].x / eye.z; at = eye + way * t;
  return drift(at.xy + vec2(.5, TALL * .5), float(i) + 5., LAYER[i].y, LAYER[i].z, 1., spot * t, SUN_, walled ? walls_(i) : vec2(9.));
}
`;
const LIGHT = `
uniform bool boxed;         // Design mit Raum: Es fällt hinter dem Rahmen, auch wenn nur das fertige Bild da ist
// Licht der Jahreszeit auf der Karte: ein breiter, weicher Schein
vec3 season(vec3 c) {
  int m = month; float l = lum(c);
  vec3 tint = snowy() ? vec3(.84, .91, 1.) : glowing() ? vec3(.62, .68, .86) : rainy() ? vec3(.74, .80, .90) : m > 8 ? vec3(1., .93, .82) : vec3(1., .96, .95);
  if (boxed) tint = mix(tint, vec3(1.08), .7);                    // der Raum hat schon sein eigenes Licht
  else if (glowing()) tint = mix(tint, vec3(.90, .92, .96), .8 * smoothstep(.55, .95, l)); // Nacht, aber Mond und Weiß bleiben hell
  vec3 n = normalize(vec3((vec2(noise(p * 1.4 + seed), noise(p * 1.4 + 20.)) - .5) * .5, 1.)); float r = room(n);
  return c * tint * (.80 + .24 * r) + pastel(dot((L + V).xy, dir(.8)) * 1.6 + p.y * .4) * (.03 + .07 * l) * r;
}
`;
const SEASON = `${UNDER}${MONTH}${LIGHT}
vec4 design() { return vec4(gloss(season(art_())), 1.); }`;

// Was vor der Karte oder in ihr fällt: Jedes Blatt hat ein eigenes kleines Viereck, und gerechnet wird nur dort. Früher fragte jeder Bildpunkt der Karte alle Felder
// ringsum, für jede Ebene und für jeden Schatten noch einmal; das kostete die Grafikkarte ein Mehrfaches. Eine Ebene ist ein einziger Auftrag, s. leaves() in js/foil.js
const SHEET = `
uniform int kind;           // 0: Schatten auf der Karte, 1: Blätter davor, 2: Blätter im Kasten
uniform int which;          // die wievielte Ebene
const vec3 FRONT_[3] = vec3[3](${FRONT.map((l) => `vec3(${l.map(float)})`)}); // davor
vec3 layer() { return kind == 2 ? LAYER[which] : FRONT_[which]; }
float softly() { return kind == 0 ? vec3(.10, .16, .30)[which] : kind == 1 && which == 2 ? .07 : 0.; }
float beyond() { return kind == 2 ? 1. + layer().x / eye.z : 1.; } // was hinter der Karte liegt, sieht man kleiner
`;
const LEAF_VERTEX = `#version 300 es
precision highp float; precision highp int;
in vec2 at; out vec2 uv; out vec2 d; flat out vec4 how; flat out float there;
uniform vec2 tilt; uniform float seed, px; uniform vec3 eye; uniform ivec2 grid; // grid: so viele Felder nebeneinander und untereinander
const float TALL = 1.63867, PI = 3.14159265;
float hash(vec2 q) { q = fract(q * vec2(123.34, 456.21)); q += dot(q, q + 45.32); return fract(q.x * q.y); }
vec2 hash2(vec2 q) { return vec2(hash(q), hash(q + 17.17)); }
vec2 dir(float a) { return vec2(cos(a), sin(a)); }
${FALLING}${SHEET}
vec3 toCard(vec3 w) { float c = cos(tilt.x), s = sin(tilt.x); w = vec3(c * w.x - s * w.z, w.y, s * w.x + c * w.z); c = cos(tilt.y); s = sin(tilt.y); return vec3(w.x, c * w.y - s * w.z, s * w.y + c * w.z); }
void main() {
  vec3 l = layer(); vec2 half_ = vec2(.5, TALL * .5), size = fields(), fallen = gone(kind == 2 ? 1. : 1. + .35 * float(which));
  // Von der Stelle p auf der Karte zu der in der Ebene: p * wide + off. Die nahe wandert beim Neigen weiter als die fernen
  float wide = 1.; vec2 off = vec2(-.39, -.74) * l.x * .45;
  if (kind == 1) { vec3 e = toCard(vec3(0, 0, ${EYE})); float k = l.x * 1.4 / e.z; wide = 1. - k; off = (e.xy + half_) * k; }
  if (kind == 2) { wide = beyond(); off = half_ + eye.xy - (half_ + eye.xy) * wide; }
  vec2 low = off - fallen; if (rainy()) low.x -= .13 * (off.y + TALL * wide - fallen.y);
  vec2 k = floor(low * l.y / size) - 1. + vec2(gl_InstanceID % grid.x, gl_InstanceID / grid.x), mid;
  uv = d = vec2(0); how = vec4(0); there = 0.; gl_Position = vec4(2., 2., 0., 1.); // kein Blatt: nichts zu malen
  if (!leaf_(k, float(kind == 2 ? which + 5 : which), l.z, mid, how)) return;
  there = there_(mid, how.x, l.y, fallen, kind == 2 ? walls_(which) : vec2(9.)); if (there <= 0.) return;
  // So groß, dass alles hineinpasst, samt weichem Rand
  float spot = px * wide * l.y, s = softly() + spot / how.x; vec2 c = at * 2. - 1.;
  if (rainy()) d = c * vec2(.02 * how.x + spot, .95);
  else if (glowing()) d = c * .56;
  else if (snowy()) d = c * how.x * (.20 + s);
  else d = turn(-how.y) * (c * vec2(1., thin(how.z)) * (.6 + 1.75 * s) * how.x);
  vec2 q = (mid * size + d) / l.y; if (rainy()) q.x += .13 * q.y;
  vec2 p = (q + fallen - off) / wide; uv = p / vec2(1., TALL); gl_Position = vec4(uv.x * 2. - 1., 1. - uv.y * 2., 0., 1.);
}`;
const LEAF = `${COMMON}uniform vec3 eye;          // dort steht das Auge, wie in js/room.js
${UNDER}${FALLING}${LIGHT}${SHEET}
in vec2 d; flat in vec4 how; flat in float there;
uniform float edge;         // Breite des Rahmens
uniform vec3 pane;          // was außer dem Rahmen davor hängt, in Kartenbreiten: links ein Vorhang, oben ein Gitter; z: 1 = Rahmen aus goldenen Wolken
uniform float front;        // wie viel davon hier zu malen ist, 0 bis 1; den Rest hat schon der Raum
void main() {${PLACE}
  vec4 a = look_(d, how, softly(), px * beyond() * layer().y, kind == 2 ? SUN_ : H); a.a *= there;
  if (kind == 0) { result = vec4(vec3(1., .92, .80) * a.a * vec3(.20, .24, .22)[which], 0.); return; }
  if (kind == 1) { a.a *= which == 2 ? .94 : 1.; if (!glowing()) a.rgb = gloss(a.rgb); }
  else {
    vec2 at0 = p - vec2(pane.x - .046 * p.y * step(.001, pane.x), pane.y), b = min(p, vec2(1., TALL) - p); vec3 near = textureLod(art, onArt(src), .8).rgb;
    float gilt = pane.z * smoothstep(.16, .30, near.r - near.b) * smoothstep(.12, .24, near.g - near.b) * max(step(b.x, .085), step(b.y, .22));
    a.a *= smoothstep(edge, edge + .004, inside()) * smoothstep(.0, .008, min(at0.x, at0.y)) * (1. - gilt) * front;
    if (glowing()) a.rgb = season(a.rgb) - season(vec3(0));
    else a.rgb = gloss(season(a.rgb * mix(.50, 1.05, smoothstep(.0, .5, lum(textureLod(art, onArt(src), 5.).rgb))))); // nicht heller als die Karte dort
  }
  result = vec4(clamp(a.rgb, 0., 1.) * a.a, a.a);
}`;
export const LEAVES = { vertex: LEAF_VERTEX, fragment: LEAF };
// Welche Ebenen zu malen sind, der Reihe nach: { kind, which, grid }, s. SHEET
export function sheets(month, boxed) {
  const rain = month === 11, glow = month === 6 || month === 8, [w, h] = rain ? [.55, 2.6] : [1, 1];
  const list = (kind, layers, wide) => layers.map(([, scale], which) => ({ kind, which, grid: [Math.ceil((wide + (rain ? .25 : 0)) * scale / w) + 3, Math.ceil(1.63867 * wide * scale / h) + 3] }));
  if (boxed) return list(2, BOX, 1.3).reverse();
  return [...(rain || glow ? [] : list(0, FRONT, 1)), ...list(1, FRONT, 1)];
}

// ---- Ohne Veredelung: nur das bewegte Bild, s. js/alive.js, das Licht im Buntglas oder das Funkeln der Stickerei
const PLAIN = "vec4 design() { return vec4(0); }";

export const FRAGMENTS = Object.fromEntries(Object.entries({ plain: PLAIN, perlglanz: PEARL, goldstaub: DUST, eissplitter: ICE, goldlack: LACQUER, jahreszeit: SEASON }).map(([id, code]) => [id, COMMON + code + MAIN]));
