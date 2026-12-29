// Die Veredelungen als Shader (GLSL) für js/foil.js, von Perlglanz bis Jahreszeit. Hier steht nur, wie sie aussehen.
// Dazu live(): verbiegt das Kartenbild im animierten Design, und lit(): Licht hinter den Scheiben von „Buntglas“,
// Funkeln auf den Goldfäden von „Stickerei“. Alles drei geht mit und ohne Veredelung.
//
// Gerechnet wird in den Achsen der Karte, eine Kartenbreite ist 1. Lampe und Raum stehen still, die Karte dreht sich: Darum
// wandern Glanz und Farben beim Neigen so wie bei einer echten Folie. Jede Veredelung ist eine Funktion design(); sie liefert
// Farbe und Deckkraft. Das Kartenbild liegt über der Folie, die Linien der Zeichnung bleiben deshalb scharf und dunkel.
export const EYE = 2.7; // so weit ist das Auge von der Karte weg, in Kartenbreiten
// Wo das Auge steht, in den Achsen der Karte, wenn sie um so viel Grad geneigt ist wie in rotateX() und rotateY(). So rechnet auch der Raum
export function eyeAt(turnX, turnY) {
  const a = turnX * Math.PI / 180, b = turnY * Math.PI / 180;
  return [-Math.sin(b) * Math.cos(a) * EYE, Math.sin(a) * EYE, Math.cos(b) * Math.cos(a) * EYE];
}

export const VERTEX = `#version 300 es
in vec2 at; out vec2 uv; void main() { uv = vec2(at.x, 1. - at.y); gl_Position = vec4(at * 2. - 1., 0, 1); }`;

const COMMON = `#version 300 es
precision highp float;
in vec2 uv;                 // 0..1, y nach unten
out vec4 result;
uniform sampler2D art;      // das Kartenbild
uniform sampler2D info;     // s. study() in js/foil.js. R: Relief des Gedruckten · G: Hof um alles Dunkle · B: 1 = Hintergrund, auch unter den Linien, 0 = Motiv · A: ohne die Linien
uniform vec2 tilt;          // Neigung im Bogenmaß: nach rechts, nach unten
uniform vec4 site[16];      // Bruchstücke für Kintsugi: Mitte, dazu zwei Zufallszahlen
uniform float seed;         // je Karte anders
uniform float edge;         // Breite des Rahmens
uniform float dark;         // 1 = Kartendesign mit dunklem Papier
uniform float glow;         // 1 = dunkle Linien leuchten vor dem Nachthimmel
uniform bool opened;         // das Bild zeigt den Raum hinter der Karte (js/room.js)
uniform float painted;      // 1 = Gemälde: ohne Flächen und Umrisse, bleibt als Ganzes stehen; 2 = heller Druck, das Bild kommt stärker durch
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
  vec3 c = texture(art, at).rgb;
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

// Was das Kartenbild an dieser Stelle ist, erkennt es an der Farbe: Linie, dunkle Fläche, Farbe oder Papier
vec3 pic; float ink, fill_, colour, paper;
void classify(vec3 c) {
  float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));
  ink = 1. - smoothstep(.22, .5, hi); fill_ = ink * smoothstep(.06, .17, hi);
  colour = smoothstep(.18, .36, (hi - lo) / max(hi, .2)) * (1. - ink); paper = (1. - ink) * (1. - colour);
}
float inside() { vec2 b = min(p, vec2(1., TALL) - p); return min(b.x, b.y); } // Abstand zum Rand der Karte
`;

const MAIN = `
void main() {
  p = vec2(uv.x, uv.y * TALL);
  vec3 q = vec3(p - vec2(.5, TALL * .5), 0.);
  V = normalize(toCard(vec3(0, 0, ${EYE})) - q); L = normalize(toCard(vec3(-.9, -1.7, 2.3)) - q); H = normalize(L + V);
  src = live(uv);
  vec4 c = design();
  if (zones > 0 || opened || lamp + thread > 0.) c = vec4(mix(lit(picture(src), src), c.rgb, c.a), 1.); // sonst sähe man durch den Goldrand das unbewegte Bild
  c.rgb = clamp(c.rgb, 0., 1.); result = vec4(c.rgb * c.a, c.a);
}`;
// Ein Hauch Lack über der ganzen Karte
const GLOSS = "vec3 gloss(vec3 c) { return mix(c, vec3(1), .10 * pow(max(dot(reflect(-L, vec3(0, 0, 1)), V), 0.), 30.)); }\n";

// ---- Goldrand: eine gegossene Leiste mit abgeschrägten Kanten, auf Gehrung gesetzt, dazwischen ein flaches, von Hand poliertes
// Feld mit einer feinen Rille. Innen wirft sie einen Schatten auf das Bild; der Rest bleibt durchsichtig
const GOLD = `
vec4 design() {
  vec2 size = vec2(1., TALL), c = p - size * .5, s = sign(c), b = min(p, size - p);
  float e = inside(), w = edge;
  vec2 away = b.x < b.y ? vec2(s.x, 0) : vec2(0, s.y);            // zur nächsten Kante hin, an den Ecken auf Gehrung
  vec2 k = abs(c) - size * .5 + .05; float round_ = length(max(k, 0.)) + min(max(k.x, k.y), 0.) - .05; // runde Außenecken
  vec2 out_ = k.x > 0. && k.y > 0. ? normalize(k) * s : away; float o = -round_;
  if (e > w + .03) return vec4(0);
  float x = e / w;                                                // 0 außen, 1 innen
  float outer = smoothstep(.26, .10, o / w), inner_ = smoothstep(.74, .90, x), mid = 1. - max(outer, inner_);
  float groove = smoothstep(.055, .0, abs(x - .50)) * mid;
  vec2 wave = vec2(noise(p * 3.2 + seed), noise(p * 3.2 + seed + 31.)) - .5, fine = vec2(noise(p * 11.), noise(p * 11. + 9.)) - .5;
  vec2 n = wave * .30 + fine * .035;                              // nie ganz eben, so läuft das Licht wie auf echtem Metall
  n += out_ * outer * .62 - away * inner_ * .62 + away * groove * sign(x - .50) * .45;
  float fade = smoothstep(.012, .004, px), along = b.x < b.y ? p.y : p.x, over = b.x < b.y ? p.x : p.y;
  n += away * (noise(vec2(over * 700., along * 5.)) - .5) * .05 * fade * mid; // längs poliert
  vec3 g = gold(normalize(vec3(n, 1.)));
  g *= 1. - .45 * smoothstep(.030, .0, abs(x - .50)) * fade;
  g *= mix(.55, 1., smoothstep(.0, .06, o / w)) * mix(.45, 1., smoothstep(1., .955, x)); // dunkle Kanten
  float a = smoothstep(px * .7, -px * .7, e - w), d = max(e - w, 0.);
  float lit = .5 + .5 * dot(away, normalize(vec2(-.9, -1.7)));    // oben und links steht die Leiste vor dem Licht
  float shade = (.20 + .42 * lit) * exp(-d / (.004 + .007 * lit));
  return vec4(g * a, 1.) * vec4(vec3(1. / max(a + shade * (1. - a), .001)), a + shade * (1. - a));
}`;

// ---- Milchstraße: Hinter dem Motiv liegt der Nachthimmel. Nebel und Sterne sind verschieden tief und wandern verschieden weit
const GALAXY = `
float fbm(vec2 q) { float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a * noise(q); q = mat2(1.6, 1.2, -1.2, 1.6) * q; a *= .5; } return s; }
vec3 stars(vec2 q, float size, float density, float cut) {
  vec2 c = floor(q); vec3 s = vec3(0);
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    vec2 o = c + vec2(x, y), h = hash2(o + cut + seed); if (hash(o + 4.4 + cut + seed) > density) continue;
    vec2 d = q - o - .2 - .6 * h; float big = pow(h.x, 5.), r = length(d) / (size * (.5 + 1.6 * big));
    float glitter = .35 + 1.3 * pow(.5 + .5 * sin(h.y * 40. + dot(V.xy, dir(h.x * 6.3)) * 16.), 3.);
    float ray = big * (exp(-abs(d.x) * 42.) * exp(-abs(d.y) * 5.) + exp(-abs(d.y) * 42.) * exp(-abs(d.x) * 5.));
    s += glitter * (exp(-r * r * 2.) + ray * .9) * mix(vec3(.75, .86, 1.), vec3(1., .86, .68), h.y);
  }
  return s;
}
${GLOSS}
vec4 design() {
  const vec3 DEEP = vec3(.022, .024, .06);
  vec2 par = V.xy / V.z, close = p - par * .07; float e = inside(), frame = 1. - smoothstep(edge - .006, edge - .002, e);
  vec3 border = DEEP; if (frame > 0.) border += stars(close * 16., .05, .4, 7.) * .5;
  border = mix(border, vec3(.80, .86, 1.) * (.35 + .75 * room(vec3(0, 0, 1))), smoothstep(.0030, .0012, abs(e - edge + .008)));
  if (frame >= 1.) return vec4(gloss(border), 1.);

  pic = picture(src); classify(pic); pic = lit(pic, src); vec4 k = texture(info, src); float sky = k.b;
  vec2 far = p - par * .26, mid = p - par * .15;
  vec2 along = normalize(vec2(.55, -1.)), across = vec2(-along.y, along.x);
  float warp = fbm(far * 2.6 + seed), band = dot(far - vec2(.52, .74), across) + (warp - .5) * .42;
  float cloud = exp(-band * band * 17.) * (.45 + 1.1 * fbm(far * 5. + warp * 2.));
  float rift = smoothstep(.42, .66, fbm(far * 6.5 + 11.)) * exp(-band * band * 60.);
  vec3 night = mix(vec3(.035, .05, .17), vec3(.13, .07, .27), smoothstep(-.3, .9, far.y + warp * .4));
  night += cloud * mix(vec3(.34, .40, .92), vec3(.98, .60, .80), smoothstep(.30, .72, fbm(far * 3.3 + 5.))) * .95;
  night += cloud * cloud * vec3(.30, .24, .16); night *= 1. - .62 * rift; night /= 1. + .55 * max(night.r, max(night.g, night.b));
  // Folie: Beim Neigen schimmern im Nebel Regenbogenfarben auf, dazu ein paar runde Lichter wie bei alten Sammelkarten
  vec3 veil = diffract(dot((L + V).xy, dir(fbm(mid * 2.2) * 9.)) + mid.y * .12, 2.2);
  night += veil * (.05 + .30 * cloud);
  for (int i = 0; i < 9; i++) {
    vec2 h = hash2(vec2(float(i), seed)); float R = .025 + .07 * hash(h * 9.), d = distance(mid, vec2(h.x, h.y * TALL)) / R; if (d > 1.) continue;
    night += diffract(dot((L + V).xy, dir(h.x * 20.)) + d * .10, 2.6) * smoothstep(1., .93, d) * (.10 + .30 * smoothstep(.55, 1., d));
  }
  vec3 dots = stars(far * 21., .075, .55, 1.) * .7 + stars(mid * 12., .055, .45, 2.) * .95 + stars(close * 6.5, .034, .40, 3.) * 1.25;
  night += dots + k.g * vec3(.42, .52, 1.) * .26 * (1. - dark);   // um das Motiv ein Lichtsaum

  colour *= 1. - k.a;                                             // farbiges Papier ist auch Himmel
  vec3 up = vec3(0, 0, 1), white = vec3(1., .975, .90) * (.90 + .10 * noise(p * 14.)) * (.86 + .20 * room(up)) + veil * .08;
  if (dark > .5) white = pic * (.80 + .30 * room(up)) + veil * .10;
  vec2 u = vec2(1. / 256., 0.); vec2 slope = vec2(texture(info, src + u).r - texture(info, src - u).r, texture(info, src + u.yx * .61).r - texture(info, src - u.yx * .61).r);
  vec3 n = normalize(vec3(-slope * 1.2, 1.)); float rim = pow(clamp(length(slope) * 1.3, 0., 1.), 1.5);
  // Farbige Flächen sind wie Glas: Nebel und Sterne scheinen durch
  vec3 glass = pic * (.62 + .22 * room(n) + .75 * cloud) + dots * .55 + pic * veil * .35 * cloud;
  float bright = glow * smoothstep(.04, .22, textureLod(info, src, 3.5).b) * (1. - smoothstep(.45, .80, k.g)); // nur Dünnes im Himmel
  vec3 shade = DEEP + vec3(.35, .45, .95) * rim * .30 + fill_ * vec3(.05, .06, .13);
  shade = mix(shade, vec3(.86, .90, 1.) * (.80 + .35 * room(n)), bright);
  glass = mix(glass, glass * 1.25 + .10, bright);                 // farbige Schrift heller
  vec3 c;
  if (painted > .5) c = pic * (painted > 1.5 ? night * 1.15 + .50 : night * 1.55 + .20) + dots * .7 + k.g * .04; // liegt im Licht der Nacht
  else if (dark > .5) { c = mix(white, glass, colour); c = mix(c, shade + pic * .5, ink); c = mix(c, night, sky * ink); }
  else { c = mix(white, night, sky); c = mix(c, glass, colour); c = mix(c, shade, ink); }
  return vec4(gloss(mix(c, border, frame)), 1.);
}`;

// ---- Kintsugi: Die Karte ist zerbrochen und mit Gold geflickt. Jedes Stück sitzt ein wenig anders und spiegelt anders
const KINTSUGI = `
${GLOSS}
vec4 design() {
  vec2 w = p + .020 * (vec2(noise(p * 6. + seed), noise(p * 6. + seed + 40.)) - .5) + .007 * (vec2(noise(p * 27.), noise(p * 27. + 9.)) - .5);
  float best = 9.; int id = 0;
  for (int i = 0; i < 16; i++) { float d = distance(w, site[i].xy); if (d < best) { best = d; id = i; } }
  vec2 me = site[id].xy, side = vec2(1, 0); float gap = 9., soft = 0.;
  for (int i = 0; i < 16; i++) if (i != id) { vec2 o = site[i].xy; float d = dot(.5 * (me + o) - w, normalize(o - me)); soft += exp(-d * 95.); if (d < gap) { gap = d; side = normalize(o - me); } }
  gap = max(min(gap, -log(soft) / 95.), 0.);                      // an den Kreuzungen läuft das Gold zusammen
  vec2 r = site[id].zw - .5; float a = r.x * .030;
  vec2 q = me + mat2(cos(a), sin(a), -sin(a), cos(a)) * (p - me) + r.yx * .010;
  vec2 there = live(vec2(q.x, q.y / TALL)); pic = picture(there); classify(pic); pic = lit(pic, there);
  // Splitterfolie: in jedem Stück kleine Facetten, alle anders geneigt
  vec2 g = w * 8.5, c = floor(g), cell = c; float near = 9., second = 9.;
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = c + vec2(x, y); float d = distance(g, o + .15 + .7 * hash2(o + seed)); if (d < near) { second = near; near = d; cell = o; } else second = min(second, d); }
  vec2 h = hash2(cell + 5.5) - .5; vec3 n = normalize(vec3(h * .34 + r * .5, 1.));
  vec3 rainbow = diffract(dot((L + V).xy + n.xy * 1.6, dir((r.x + h.x * .5) * 6.3)), 2.3); float flash = shine(n, 55.);
  vec3 foil = vec3(.70 + .10 * room(n)) + rainbow * .30 + flash * (.10 + rainbow * .7); foil *= 1. - .10 * smoothstep(.10, .0, second - near);
  // Der Hintergrund glitzert, helle Flächen im Motiv schimmern nur, so bleiben auch weiße Vögel zu sehen
  float sky = texture(info, there).a; colour *= 1. - .75 * sky; paper = (1. - ink) * (1. - colour);
  vec3 calm = pic * (.86 + .12 * foil) + flash * rainbow * .30;
  vec3 col = mix(pic, dark > .5 ? pic * (.8 + .2 * foil) + rainbow * .12 : mix(calm, foil * mix(vec3(1), pic, .35), max(sky, .25)), paper * (.95 - .45 * min(painted, 1.)));
  col = mix(col, pic * (.72 + .3 * foil + rainbow * .18) + flash * rainbow * .25, colour);
  col = mix(col, pic + flash * rainbow * .10 + .05 * room(n) + dark * (rainbow * .16 + flash * rainbow * .35), ink);
  // Die Nähte
  float wide = .0065 + .0065 * noise(p * 8. + seed), x = gap / wide, soften = px / wide;
  col *= 1. - .45 * smoothstep(2.6, .9, x);
  vec3 m = normalize(vec3(side * 1.15 * smoothstep(0., 1., x) + (vec2(noise(p * 40.), noise(p * 40. + 5.)) - .5) * .30, 1.));
  return vec4(mix(gold(m), gloss(col), smoothstep(1. - max(.08, soften), 1. + max(.10, soften), x)), 1.);
}`;

// ---- Perlglanz: Glimmer im Papier, wie beim Kirazuri der Farbholzschnitte. Diese und die nächsten Folien liegen unter der Farbe und kennen nur sie:
// Was Motiv und was Hintergrund ist, müssen sie nicht wissen, darum passen sie auf jedes Design
const UNDER = `${GLOSS}
vec3 art_() { return lit(picture(src), src); }
float lum(vec3 c) { return dot(c, vec3(.30, .59, .11)); }
vec3 pastel(float u) { return .5 + .5 * cos(2. * PI * (u + vec3(0., .33, .67))); }
`;
const TURN = "mat2 turn(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }\n";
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
    float e = min(min(where.x, 1. - where.x), min(where.y, TALL - where.y));
    float mist = smoothstep(.50, .74, noise(where * vec2(1.6, 4.6) + seed * 1.7) * .7 + .3 * noise(where * 9. + seed));
    float want = density * (1.25 * exp(-e * 10.) + .50 * mist * smoothstep(.62, .20, e) + .015); if (hash(k + 7.7 + seed) > want) continue;
    vec2 d = turn(h.x * 6.3) * (q - at0); float s = size * (.45 + .75 * hash(k + 3.1)); d.y *= 1. + .7 * h.y;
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
  vec2 c = floor(g), cell = c, mid = c; float near = 9.;
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = c + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); float d = distance(g, s); if (d < near) { near = d; cell = o; mid = s; } }
  float gap = 9.; for (int y = -2; y < 3; y++) for (int x = -2; x < 3; x++) { vec2 o = cell + vec2(x, y), s = o + .06 + .88 * hash2(o + seed + salt); if (o != cell) gap = min(gap, dot(.5 * (s + mid) - g, normalize(s - mid))); }
  return vec4(cell, gap, near);
}
vec4 design() {
  vec3 c = art_(); vec2 w = p + .012 * (vec2(noise(p * 5. + seed), noise(p * 5. + 30.)) - .5);
  vec4 a = crack(w * vec2(3.7, 3.3), 0.), b = crack(w * 8.4, 50.);
  vec2 h = hash2(a.xy + 5.5) - .5, k = hash2(b.xy + 1.5) - .5; float fine = step(.42, hash(a.xy + 8.)); // manche Stücke sind noch einmal zersprungen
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
float light(vec2 at, float lod) { return lum(textureLod(art, at, lod).rgb); }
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
// Chrysanthemen, Ahorn, Regen, wieder Schnee. Drei Ebenen; die nahe wandert beim Neigen weiter als die fernen, und alles wirft Schatten auf die Karte.
// Bei den Designs mit einem Raum dahinter fällt es in ihm, zwischen den Bögen: Dort malt es js/room-glsl.js mit derselben Funktion boxed_()
export const FALLING = `${TURN}
uniform int month;
uniform float clock;        // Sekunden, in denen es gefallen ist; steht still, solange die Karte ruht
float petal(vec2 d, float notch) { d.y += .10; float r = length(d * vec2(1.35 + .5 * d.y, 1.)); return r - .42 + notch * .16 * exp(-d.x * d.x * 90.) * step(0., d.y); }
float maple(vec2 d) {                                             // sieben Zipfel, unten kürzer
  float t = atan(d.x, d.y), r = length(d), a = abs(t), k = .19;
  for (int i = 0; i < 4; i++) { float c = float(i) * .80, w = i == 3 ? .34 : .40, l = i == 3 ? .30 : .52 - .035 * float(i * i); k = max(k, l * (1. - .62 * min(abs(a - c) / w, 1.))); }
  return min(r - k, max(abs(d.x) - .014, max(d.y, -d.y - .52)));
}
bool glowing() { return month == 6 || month == 8; }                // leuchtet selbst, statt etwas zu verdecken
// Eine Ebene, at: Stelle darin in Kartenbreiten. id: Welche · scale: Felder je Kartenbreite, in jedem höchstens ein Blatt · amount: in wie vielen eines ist · pace: Tempo
// soft: wie unscharf · spot: Größe eines Bildpunkts · toLight: zwischen Auge und Lampe · walls: wo links, rechts und unten Schluss ist, von der Mitte der Karte aus; kurz
// davor vergeht ein Blatt, sonst schnitte die Wand es ab. Liefert Farbe und Deckkraft
vec4 drift(vec2 at, float id, float scale, float amount, float pace, float soft, float spot, vec3 toLight, vec2 walls) {
  int m = month; bool rain = m == 11; vec2 size = rain ? vec2(.55, 2.6) : vec2(1.);
  float fall = clock * pace * (rain ? 1.25 : m == 1 || m == 12 ? .055 : glowing() ? -.012 : .075);
  vec2 gone = vec2(rain ? -.64 : .12, 1.) * fall, q = at - gone; if (rain) q.x += q.y * -.13;
  q = q * scale / size; vec2 c = floor(q); vec4 o = vec4(0);
  // Kein Blatt reicht über mehr als ein halbes Nachbarfeld, darum genügen die vier nächsten Felder; nur weiche Schatten sind größer
  ivec2 far = soft > .08 ? ivec2(9) : ivec2(q.x - c.x < .5 ? 1 : -1, q.y - c.y < .5 ? 1 : -1); float some = amount * (rain ? 2.4 : glowing() ? 2. : 1.);
  for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) {
    if (x == far.x || y == far.y) continue;
    vec2 k = c + vec2(x, y), z = hash2(k + id * 17. + 5.); if (z.x > some) continue;
    vec2 h = hash2(k + id * 31. + seed); float ph = h.x * 40.; vec2 mid = k + .24 + .52 * h; if (!rain) mid += .14 * vec2(sin(clock * (.5 + h.y * .5) + ph), .5 * cos(clock * .7 + ph));
    vec2 d = (q - mid) * size; float big = .62 + .5 * z.y, s = soft + spot * scale / big, there = 1.;
    if (walls.x < 1. && !rain) { vec2 x = mid / scale + gone - vec2(.5, TALL * .5), r = walls - vec2(abs(x.x), x.y) - (glowing() ? .02 : .42 * big / scale); there = smoothstep(.0, .05, min(r.x, r.y)); if (there <= 0.) continue; }
    float spin = clock * (h.y - .5) * 1.1 + ph, flip = cos(clock * (.6 + h.x * .7) + ph); vec2 e = turn(spin) * d / big; e.y /= .35 + .65 * abs(flip);
    vec3 col; float a, bright = .74 + .30 * abs(flip);
    if (m == 2) { e *= 1.25; a = smoothstep(s, -s, length(e) - .36); col = mix(vec3(.93, .30, .44), vec3(1., .72, .78), smoothstep(-.3, .35, e.y)); }
    else if (m == 3) { a = smoothstep(s, -s, petal(e, 1.)); col = mix(vec3(.96, .52, .64), vec3(1., .90, .93), smoothstep(-.42, .25, e.y)); }
    else if (m == 4) { e *= 1.35; a = smoothstep(s, -s, petal(e, .3)); col = mix(vec3(.42, .27, .66), vec3(.80, .70, .95), smoothstep(-.4, .3, e.y)); }
    else if (m == 5) { e *= 1.30; a = smoothstep(s, -s, petal(e, 0.)); col = mix(vec3(.93, .80, .30), vec3(.36, .30, .74), smoothstep(-.44, -.24, e.y)); }
    else if (m == 7) { e *= 1.7; a = smoothstep(s, -s, petal(e, .2)); col = mix(vec3(.62, .10, .36), vec3(.93, .46, .66), smoothstep(-.4, .3, e.y)); }
    else if (m == 9) { a = smoothstep(s * 2., -s * 2., length(e * vec2(3.1, 1.15)) - .44); col = mix(vec3(.88, .52, .08), vec3(1., .86, .36), smoothstep(-.4, .3, e.y)); }
    else if (m == 10) { a = smoothstep(s, -s, maple(e * .92)); col = mix(vec3(.93, .45, .10), vec3(.78, .10, .08), smoothstep(.0, .42, length(e) + .2 * (h.x - .5))); col *= 1. - .22 * smoothstep(.02, .0, abs(e.x)); }
    else if (rain) { float w = .012 + .010 * z.y; a = smoothstep(w + spot * scale, w * .2, abs(d.x)) * smoothstep(.95, .2, abs(d.y)) * .75; col = vec3(.80, .89, 1.); }
    else if (glowing()) {
      float r = length(d), on = pow(.5 + .5 * sin(clock * (.8 + h.x) + ph), m == 6 ? 2. : 5.);
      a = (exp(-r * r * 170.) + .55 * exp(-r * 8.5)) * (.15 + .85 * on) * smoothstep(.56, .3, r); col = mix(m == 6 ? vec3(.80, 1., .30) : vec3(1., .97, .84), vec3(1), exp(-r * r * 420.));
    } else { float r = length(d) / big; a = smoothstep(.20 + s, .12 - s, r); col = vec3(.97, .985, 1.); bright = 1.; if (r < .3) a *= .72 + .28 * abs(sin(atan(e.y, e.x) * 3.)); }
    if (!rain && !glowing()) col = col * bright + vec3(1., .97, .95) * pow(max(dot(toLight, normalize(vec3(dir(spin) * flip * .5, 1.))), 0.), 30.) * .22;
    a *= there; if (a > o.a) o = vec4(col, a);
  }
  return o;
}
// Im Kasten: vier Ebenen hintereinander, die vorderste zuerst. x: wie tief sie steht · y, z: scale und amount
const vec3 LAYER[4] = vec3[4](vec3(.075, 6.5, .13), vec3(.24, 7.4, .17), vec3(.42, 7.8, .19), vec3(.66, 8.2, .21));
// Was man vom Auge aus in Richtung way auf Ebene i sieht; mit way ist man genau an der Karte. at: wo im Kasten, wie in js/room-glsl.js · walled: ob er Wände und
// Boden hat; der Boden steigt nach hinten an
vec4 boxed_(int i, vec3 eye, vec3 way, float spot, bool walled, out vec3 at) {
  float t = 1. + LAYER[i].x / eye.z; at = eye + way * t;
  return drift(at.xy + vec2(.5, TALL * .5), float(i) + 5., LAYER[i].y, LAYER[i].z, 1., 0., spot * t, normalize(vec3(-.22, -.35, 1.)), walled ? vec2(.458, .772 - .15 * LAYER[i].x) : vec2(9.));
}
`;
const SEASON = `${UNDER}${FALLING}
uniform bool boxed;         // Design mit Raum: Es fällt hinter dem Rahmen, auch wenn nur das fertige Bild da ist
uniform vec3 pane;          // was außer dem Rahmen davor hängt, in Kartenbreiten: links ein Vorhang, oben ein Gitter; z: 1 = Rahmen aus goldenen Wolken
uniform vec3 eye;           // dort steht das Auge, wie in js/room.js
uniform float front;        // wie viel davon hier zu malen ist, 0 bis 1; den Rest hat schon der Raum
vec4 design() {
  vec3 c = art_(); int m = month;
  if (boxed && front > 0.) {
    vec2 at0 = p - vec2(pane.x - .046 * p.y * step(.001, pane.x), pane.y), b = min(p, vec2(1., TALL) - p); vec3 near = textureLod(art, src, .8).rgb;
    float gilt = pane.z * smoothstep(.16, .30, near.r - near.b) * smoothstep(.12, .24, near.g - near.b) * max(step(b.x, .085), step(b.y, .22));
    float window_ = smoothstep(edge, edge + .004, inside()) * smoothstep(.0, .008, min(at0.x, at0.y)) * (1. - gilt) * front, day = mix(.50, 1.05, smoothstep(.0, .5, lum(textureLod(art, src, 5.).rgb))); vec3 at; // nicht heller als die Karte dort
    for (int i = 3; i >= 0; i--) { vec4 a = boxed_(i, eye, vec3(p - vec2(.5, TALL * .5), 0.) - eye, px, true, at); a.a *= window_; c = glowing() ? c + a.rgb * a.a : mix(c, a.rgb * day, a.a); }
    c = min(c, 1.);
  }
  float l = lum(c);
  // Licht der Jahreszeit auf der Karte: ein breiter, weicher Schein
  vec3 tint = m == 1 || m == 12 ? vec3(.84, .91, 1.) : glowing() ? vec3(.62, .68, .86) : m == 11 ? vec3(.74, .80, .90) : m > 8 ? vec3(1., .93, .82) : vec3(1., .96, .95);
  if (boxed) tint = mix(tint, vec3(1.08), .7);                    // der Raum hat schon sein eigenes Licht
  else if (glowing()) tint = mix(tint, vec3(.90, .92, .96), .8 * smoothstep(.55, .95, l)); // Nacht, aber Mond und Weiß bleiben hell
  vec3 n = normalize(vec3((vec2(noise(p * 1.4 + seed), noise(p * 1.4 + 20.)) - .5) * .5, 1.)); float r = room(n);
  c = c * tint * (.80 + .24 * r) + pastel(dot((L + V).xy, dir(.8)) * 1.6 + p.y * .4) * (.03 + .07 * l) * r;
  if (boxed) return vec4(gloss(c), 1.);
  const vec3 DEEP = vec3(.05, .12, .24), SCALE = vec3(6.8, 4.6, 3.1), AMOUNT = vec3(.26, .20, .10); // wie weit vor der Karte
  if (m != 11 && !glowing()) {
    float shade = 0.;
    for (int i = 0; i < 3; i++) shade = max(shade, drift(p + vec2(-.39, -.74) * DEEP[i] * .45, float(i), SCALE[i], AMOUNT[i], 1. + .35 * float(i), vec3(.10, .16, .30)[i], px, H, vec2(9.)).a * vec3(.20, .24, .22)[i]);
    c *= 1. - shade * vec3(1., .92, .80);
  }
  for (int i = 0; i < 3; i++) {
    vec4 a = drift(p + V.xy / V.z * DEEP[i] * 1.4, float(i), SCALE[i], AMOUNT[i], 1. + .35 * float(i), i == 2 ? .07 : 0., px, H, vec2(9.)); a.a *= i == 2 ? .94 : 1.;
    c = glowing() ? 1. - (1. - min(c, 1.)) * (1. - min(a.rgb * a.a, 1.)) : mix(c, a.rgb, a.a);
  }
  return vec4(gloss(c), 1.);
}`;

// ---- Ohne Veredelung: nur das bewegte Bild, s. js/alive.js, das Licht im Buntglas oder das Funkeln der Stickerei
const PLAIN = "vec4 design() { return vec4(0); }";

export const FRAGMENTS = Object.fromEntries(Object.entries({ plain: PLAIN, gold: GOLD, holo: GALAXY, kintsugi: KINTSUGI, perlglanz: PEARL, goldstaub: DUST, eissplitter: ICE, goldlack: LACQUER, jahreszeit: SEASON }).map(([id, code]) => [id, COMMON + code + MAIN]));
