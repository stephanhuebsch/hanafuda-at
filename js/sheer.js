// Was sich in einem Hintergrund leicht bewegt: Flossen, Laternen, Zweige. Gezeichnet wird dafür nichts, ein Shader verbiegt das fertige Bild an diesen Stellen, wie beim
// animierten Kartendesign (js/alive.js). Wann es sich bewegt, sagt js/breeze.js. Welche Stellen es sind, weiß die Zeichnung selbst (S.moves in js/prints.js), alles in CSS-Pixeln:
//   { a, b, wide, far }                                   biegt sich von der Wurzel a zur Spitze b, die um far nach der Seite ausschlägt; wide: so weit links und rechts macht es mit
//   { at: [x, y, rx, ry], pivot, turn, lift, core }       eine Ellipse dreht sich um pivot, turn im Bogenmaß, und schwebt um lift auf und ab; innerhalb von core ganz, zum Rand hin immer weniger
//   dazu T: Dauer in Sekunden, f: Versatz, damit nicht alles im Takt geht
// Stellen, die einander berühren, malt der Shader zusammen in einem Rechteck, was später in der Liste steht, macht die Bewegungen davor mit. Außerhalb ist die Leinwand durchsichtig.
import { motionOf, pixelsOf } from "./backdrop.js";
import { note } from "./log.js";

const PACE = 30; // ms zwischen zwei Bildern; schneller sieht man bei so langsamen Bewegungen nicht
const EASE = 2600, STOP = 700; // ms, bis alles in Bewegung ist oder wieder ruht
const MOST = 16; // Bewegungen je Rechteck
const SLOW = 90, TIRED = 25; // so lange darf ein Bild dauern (ms); kommt das Gerät dauernd nicht nach, lassen wir es. Ein Ruckler dann und wann zählt nicht

export const VERTEX = `#version 300 es
in vec2 at; uniform vec4 box; uniform vec2 size; out vec2 spot; // box: Rechteck in CSS-Pixeln, size: Größe der Leinwand
void main() { spot = mix(box.xy, box.zw, at); vec2 q = spot / size * 2. - 1.; gl_Position = vec4(q.x, -q.y, 0, 1); }`;
export const FRAGMENT = `#version 300 es
precision highp float;
in vec2 spot;
out vec4 result;
uniform sampler2D art;           // das Bild
uniform vec2 size;               // seine Größe in CSS-Pixeln
uniform vec2 dots;               // und in Bildpunkten
uniform vec4 part[${MOST * 3}];  // je Bewegung drei, s. set() unten
uniform int parts;
// Zwischen den Bildpunkten scharf gemittelt (Catmull-Rom), sonst würde das Korn des Papiers weich, sobald sich etwas bewegt
vec3 look(vec2 c) {
  vec2 q = c / size * dots, m = floor(q - .5) + .5, f = q - m;
  vec2 w0 = f * (-.5 + f * (1. - .5 * f)), w1 = 1. + f * f * (-2.5 + 1.5 * f), w2 = f * (.5 + f * (2. - 1.5 * f)), w3 = f * f * (-.5 + .5 * f), w = w1 + w2;
  vec2 p0 = (m - 1.) / dots, p1 = (m + w2 / w) / dots, p3 = (m + 2.) / dots;
  vec4 s = vec4(texture(art, vec2(p1.x, p0.y)).rgb, 1.) * w.x * w0.y + vec4(texture(art, vec2(p0.x, p1.y)).rgb, 1.) * w0.x * w.y + vec4(texture(art, p1).rgb, 1.) * w.x * w.y
    + vec4(texture(art, vec2(p3.x, p1.y)).rgb, 1.) * w3.x * w.y + vec4(texture(art, vec2(p1.x, p3.y)).rgb, 1.) * w.x * w3.y;
  return s.rgb / s.a;
}
void main() {
  vec2 c = spot;
  for (int i = 0; i < parts; i++) { // rückwärts gedacht: Welche Stelle des Bilds ist hier zu sehen?
    vec4 a = part[i * 3], b = part[i * 3 + 1], m = part[i * 3 + 2];
    if (m.w == 1.) {               // biegen
      vec2 way = a.zw - a.xy; float l = length(way); way /= l; vec2 d = c - a.xy, side = vec2(-way.y, way.x);
      float s = dot(d, way) / l, w = abs(dot(d, side)) / b.x; if (s <= 0. || w >= 1.) continue;
      s = s < 1. ? s * s * (1.6 - .6 * s) : 1. - smoothstep(.1, 1., (s - 1.) * l / (b.x * 1.8)); // hinter der Spitze klingt es weich aus
      c -= side * b.y * s * (1. - smoothstep(.32, 1., w));
    } else {                       // drehen und schweben
      float r = length((c - a.xy) / a.zw); if (r >= 1.) continue;
      vec2 q = c - b.xy - vec2(0, m.y); float s = sin(m.x), o = cos(m.x);
      c = mix(c, b.xy + vec2(o * q.x + s * q.y, -s * q.x + o * q.y), 1. - smoothstep(m.z, 1., r));
    }
  }
  result = vec4(look(c), 1.);
}`;

const wave = (t, T, f) => Math.sin((t / T + f) * Math.PI * 2);
const wind = (t, T, f) => .62 * wave(t, T, f) + .38 * wave(t, T * .61, f * 1.7); // -1 bis 1, nie zweimal ganz gleich
const smooth = (x) => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };

// Wohin eine Bewegung höchstens reicht: [x0, y0, x1, y1]
function reach({ a, b, wide, far, at }) {
  if (at) return [at[0] - at[2], at[1] - at[3], at[0] + at[2], at[1] + at[3]];
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / l, uy = (b[1] - a[1]) / l, e = l + wide * 1.8, x = [], y = [];
  for (const [u, v] of [[0, -wide], [0, wide], [e, -wide], [e, wide]]) { x.push(a[0] + ux * u - uy * v); y.push(a[1] + uy * u + ux * v); }
  return [Math.min(...x) - far, Math.min(...y) - far, Math.max(...x) + far, Math.max(...y) + far];
}
// Rechtecke, die sich überschneiden, werden eins; jedes auf ganze CSS-Pixel und das Bild beschnitten
function group(moves, W, H) {
  let all = moves.map((m) => ({ box: reach(m), list: [m] }));
  for (let again = true; again;) {
    again = false;
    for (let i = 0; i < all.length && !again; i++) for (let j = i + 1; j < all.length && !again; j++) {
      const p = all[i].box, q = all[j].box;
      if (p[0] >= q[2] || q[0] >= p[2] || p[1] >= q[3] || q[1] >= p[3] || all[i].list.length + all[j].list.length > MOST) continue;
      all[i] = { box: [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[2], q[2]), Math.max(p[3], q[3])], list: moves.filter((m) => all[i].list.includes(m) || all[j].list.includes(m)) };
      all.splice(j, 1);
      again = true;
    }
  }
  return all.map(({ box: [x0, y0, x1, y1], list }) => ({ box: [Math.max(0, Math.floor(x0)), Math.max(0, Math.floor(y0)), Math.min(W, Math.ceil(x1)), Math.min(H, Math.ceil(y1))], list })).filter(({ box }) => box[2] > box[0] && box[3] > box[1]);
}

let given = false; // zu langsam oder der Shader geht nicht: nicht wieder versuchen

export async function build(at, el) {
  if (given) return null;
  const { W, H, k } = at, moves = await motionOf(at);
  if (!moves?.length) return null;
  const groups = group(moves, W, H), high = Math.max(...groups.map(({ box }) => box[3]));
  const image = await pixelsOf(at, Math.min(Math.round(H * k), Math.ceil(high * k)));
  if (!image) return null;
  const canvas = Object.assign(document.createElement("canvas"), { width: image.width, height: image.height });
  const gl = canvas.getContext("webgl2", { alpha: true, antialias: false, depth: false, powerPreference: "low-power" });
  if (!gl) { given = true; image.close(); return null; }
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.bindAttribLocation(program, 0, "at");
  gl.linkProgram(program);
  const free = () => gl.getExtension("WEBGL_lose_context")?.loseContext();
  // Das Übersetzen dauert; wo es geht, wartet niemand darauf
  const parallel = gl.getExtension("KHR_parallel_shader_compile");
  while (parallel && !gl.isContextLost() && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) await new Promise((next) => setTimeout(next, 30));
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    if (!gl.isContextLost()) {
      const why = [gl.getProgramInfoLog(program), ...gl.getAttachedShaders(program).map((s) => gl.getShaderInfoLog(s))].join(" ");
      given = true;
      console.error(why);
      note("Shader geht nicht: Hintergrund", why);
    }
    image.close();
    free();
    return null;
  }
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [name, value] of [["MIN_FILTER", "LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]]) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${name}`], gl[value]);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
  const size = [image.width * W / Math.round(W * k), image.height * H / Math.round(H * k)], at_ = Object.fromEntries(["box", "size", "dots", "part[0]", "parts"].map((n) => [n, gl.getUniformLocation(program, n)]));
  image.close();
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.uniform2f(at_.size, ...size);
  gl.uniform2f(at_.dots, canvas.width, canvas.height);
  canvas.style.cssText = `left:0;top:0;width:${size[0]}px;height:${size[1]}px`;
  el.append(canvas);

  const data = new Float32Array(MOST * 12);
  const set = (m, i, t, force) => {
    const v = wind(t, m.T, m.f) * force;
    if (m.at) data.set([...m.at, ...m.pivot, 0, 0, m.turn * v, (m.lift || 0) * wave(t, m.T * 1.3, m.f + .3) * force, m.core ?? .5, 0], i * 12);
    else data.set([...m.a, ...m.b, m.wide, m.far * v, 0, 0, 0, 0, 0, 1], i * 12);
  };
  let on = false, ended = false, frame = 0, last = 0, time = 0, force = 0, slow = 0;
  const paint = () => {
    gl.clear(gl.COLOR_BUFFER_BIT);
    for (const { box, list } of groups) {
      list.forEach((m, i) => set(m, i, time, smooth(force)));
      gl.uniform4f(at_.box, ...box);
      gl.uniform4fv(at_["part[0]"], data);
      gl.uniform1i(at_.parts, list.length);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  };
  const tick = (now) => {
    frame = 0;
    if (ended) return;
    const gone = now - last;
    if (gone >= PACE - 4) {
      last = now;
      const dt = Math.min(gone, 100);
      slow = on && gone > SLOW && gone < 1000 ? slow + 1 : Math.max(0, slow - .1);
      if (slow > TIRED && !given) { note("Hintergrund: zu langsam für Bewegung"); given = true; on = false; } // kommt erst zur Ruhe, dann gibt es wieder nur das Bild
      time += dt / 1000;
      force = Math.min(1, Math.max(0, force + (on ? dt / EASE : -dt / STOP)));
      paint();
    }
    if (on || force > 0) frame = requestAnimationFrame(tick);
    else if (given) document.dispatchEvent(new Event("breeze-lost"));
  };
  canvas.addEventListener("webglcontextlost", () => { if (!ended) document.dispatchEvent(new Event("breeze-lost")); });
  paint();
  return {
    high: size[1],
    run(next) { on = next && !given; if (on && !frame) { last = performance.now(); frame = requestAnimationFrame(tick); } },
    end() { ended = true; cancelAnimationFrame(frame); free(); },
  };
}
