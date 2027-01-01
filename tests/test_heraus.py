# Kartendesigns, aus denen etwas heraustritt (js/leap.js): In der Großansicht steht es über den Rand der Karte hinaus, überall sonst liegt nur das fertige Bild.
import math

from tests.helfer import *

PAINTED = "() => { const c = document.querySelector('.near canvas.foil'); return c?.height > c?.width; }"
# Malt eine Karte klein und ohne die App. Liefert, wie sehr sie geneigt anders aussieht als gerade (0 bis 255), wie viele Punkte neben der Karte dabei
# bedeckt sind und wie sehr sie gerade vom fertigen Bild abweicht
DRAW = """async ([design, card]) => {
  const { openLeap } = await import("./js/leap.js"), [w, h] = [288, 416], [x0, y0, cw, ch] = [44, 44, 200, 328], gl = document.createElement("canvas").getContext("webgl2", { antialias: false, depth: false });
  const leap = openLeap(gl, design, card), into = gl.createFramebuffer();
  while (!leap.ready && !leap.failed) await new Promise(requestAnimationFrame);
  if (leap.failed) return leap.why;
  const paint = (x, y, force) => {
    const px = new Uint8ClampedArray(w * h * 4), picture = leap.draw(w, h, x, y, force);
    gl.bindFramebuffer(gl.FRAMEBUFFER, into);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, picture, 0);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    return px;
  };
  const straight = paint(0, 0, 0), turned = paint(8, 12, 1);
  leap.close();
  const image = Object.assign(new Image(), { src: `vendor/cards-${design}/klein/${card}.webp` });
  await image.decode();
  const g = Object.assign(document.createElement("canvas"), { width: w, height: h }).getContext("2d");
  g.drawImage(image, x0, y0, cw, ch);
  const finished = g.getImageData(0, 0, w, h).data;
  let differ = 0, beside = 0, apart = 0, n = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4;
    if (x < x0 - 2 || y < y0 - 2 || x > x0 + cw + 2 || y > y0 + ch + 2) { beside += turned[i + 3] > 200; continue; }
    if (x < x0 + 8 || y < y0 + 8 || x > x0 + cw - 8 || y > y0 + ch - 8) continue;
    for (const k of [0, 1, 2]) { differ += Math.abs(straight[i + k] - turned[i + k]); apart += Math.abs(straight[i + k] - finished[i + k]); n++; }
  }
  return [differ / n, beside, apart / n];
}"""

# Wie viele Dreiecke die Grafikkarte für ein Bild einer Karte bekommt
COUNT = """async ([design, card]) => {
  const { openLeap } = await import("./js/leap.js"), gl = document.createElement("canvas").getContext("webgl2", { antialias: false, depth: false }), draw = gl.drawElementsInstanced.bind(gl), leap = openLeap(gl, design, card);
  let n = 0;
  gl.drawElementsInstanced = (mode, count, type, from, many) => { n += count / 3 * many; draw(mode, count, type, from, many); };
  while (!leap.ready && !leap.failed) await new Promise(requestAnimationFrame);
  if (leap.failed) throw new Error(leap.why);
  leap.draw(144, 208, 8, 12, 1);
  leap.close();
  return n;
}"""

# Baut eine Karte auf und liefert, wie oft die Seite dabei eine Zeichnung ausgelesen hat; dann muss sie warten, bis die Grafikkarte fertig ist. alone: ohne Worker
BUILD = """async ([design, card, alone]) => {
  if (alone) window.Worker = class { constructor() { throw new Error("keiner"); } };
  let n = 0; const P = CanvasRenderingContext2D.prototype, read = P.getImageData; P.getImageData = function (...a) { n++; return read.apply(this, a); };
  const { openLeap } = await import("./js/leap.js"), gl = document.createElement("canvas").getContext("webgl2", { antialias: false, depth: false }), leap = openLeap(gl, design, card);
  while (!leap.ready && !leap.failed) await new Promise(requestAnimationFrame);
  leap.close();
  return leap.failed ? leap.why : n;
}"""

# Wohin die Ecken aller Körper einer Karte kommen, wenn sie gerade so schwingt: je Teil { kind, corners, [Mitte, Ecken] je Stück }
SWUNG = """async ([design, card, swing]) => {
  const { default: deck } = await import(`./js/leap-${design}.js`), out = [];
  for (const it of [...deck[card]()].flat()) {
    const o = { ...it, rows: Float32Array.from((it.rows || [[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]]).flat()) }; o.move?.(o, { swing, time: 0, pop: 1 });
    const { p } = o.mesh, pieces = [];
    for (let i = 0; i < o.rows.length; i += 12) { const m = o.rows.subarray(i, i + 12), lift = o.more?.[i / 12]?.[0] || 0, at = (x, y, z) => [0, 4, 8].map((r) => m[r] * x + m[r + 1] * y + m[r + 2] * z + m[r + 3] + (r === 8 ? lift : 0)), all = []; for (let k = 0; k < p.length; k += 3) all.push(at(p[k], p[k + 1], p[k + 2])); pieces.push([at(0, 0, 0), all]); }
    out.push({ kind: o.kind, corners: p.length / 3, pieces });
  }
"""
# Wie weit der Stoff unter den Maschen seitlich neben ihnen herausschaut, in Kartenbreiten
LINING = SWUNG + """  const rows = {}, row = (y) => Math.round(y / .03); let most = 0;
  for (const { kind, pieces } of out) if (kind === "wool") for (const [[x, y]] of pieces) { const r = rows[row(y)] ||= [9, -9]; r[0] = Math.min(r[0], x); r[1] = Math.max(r[1], x); }
  for (const { kind, corners, pieces } of out) if (kind === "felt" && corners === 21 * 23) for (const [, all] of pieces) for (const [x, y] of all) { const r = rows[row(y)]; if (r) most = Math.max(most, r[0] - x, x - r[1]); }
  return most;
}"""
# Wie viele Stellen es gibt, an denen von zwei Blüten die hintere vor der vorderen liegt
PIERCED = SWUNG + """  const blossoms = [];
  for (const { kind, pieces } of out) if (kind === "silk") for (const [c, all] of pieces) { if (pieces.length < 20) continue; let b = blossoms.find((q) => Math.hypot(q.c[0] - c[0], q.c[1] - c[1]) < .035); if (!b) blossoms.push(b = { c, high: new Map() }); for (const [x, y, z] of all) { const k = Math.round(x / .012) + 1000 * Math.round(y / .012); b.high.set(k, Math.max(b.high.get(k) ?? -9, z)); } }
  let n = 0; blossoms.forEach((a, i) => blossoms.slice(0, i).forEach((b) => { let before = 0, behind = 0; for (const [k, z] of a.high) if (b.high.has(k)) z > b.high.get(k) ? before++ : behind++; n += Math.min(before, behind); }));
  return n;
}"""


class Heraus(Browser):
    def look(self, design, **options):
        page = self.world.device("Sammlung", **{**DESKTOP, **options})
        page.loaded = []
        page.on("request", lambda r: page.loaded.append(r.url) if "js/leap" in r.url else None)
        run(page, "store.set('owned', ['design:' + given]); store.set('design', given)", design)
        page.reload()
        ready(page)
        return page

    def big(self, page):
        """Öffnet die Kartensammlung und dort die erste Karte groß"""
        page.click("#collectionBtn")
        page.wait_for_selector(".mini")
        page.wait_for_timeout(600)
        self.assertEqual(page.loaded, []) # bis hierher kostet es nichts
        page.locator(".mini").first.click()
        until(page, PAINTED, seconds=30)

    def leaps_out(self, design, *cards):
        """Die Leinwand ist größer als die Karte, geneigt tritt etwas über ihren Rand, und gerade gleicht sie dem fertigen Bild"""
        page = self.look(design, reduced_motion="reduce") # so bewegt sich nichts von selbst
        self.big(page)
        wide, card = page.evaluate("() => ['canvas.foil', 'img'].map((q) => document.querySelector(`.near .big-card ${q}`).offsetWidth)")
        self.assertAlmostEqual(wide / card, 1.44, delta=.02)
        for card in cards:
            with self.subTest(card=card):
                differ, beside, apart = page.evaluate(DRAW, [design, card])
                self.assertGreater(differ, 8)
                self.assertGreater(beside, 20)
                self.assertLess(apart, 9)

    def test_nebuta(self): self.leaps_out("nebuta", "01-hikari", "07-tane", "11-kasu")

    def test_blech(self): self.leaps_out("blech", "03-hikari", "08-tane", "12-kasu-1")

    def test_kanzashi(self): self.leaps_out("kanzashi", "01-hikari", "07-tane", "11-hikari")

    def test_wolle(self): self.leaps_out("wolle", "01-hikari", "07-tane", "11-hikari")

    def test_fluessig(self):
        """Auch die aufwendigsten Karten kommen je Bild mit einer halben Million Dreiecke aus, samt denen für die Schatten: Sonst ruckelt es am Handy"""
        page = self.world.device("Zählen", **DESKTOP)
        for design, card in (("wolle", "07-tane"), ("wolle", "12-hikari"), ("kanzashi", "09-tane"), ("nebuta", "07-tane"), ("blech", "11-hikari")):
            with self.subTest(design=design, card=card): self.assertLess(page.evaluate(COUNT, [design, card]), 500_000)

    def test_ohne_stillstand(self):
        """Figuren bläst ein Worker auf, sonst stünde die Seite beim Öffnen still. Geht das nicht, entstehen sie trotzdem"""
        for alone in (False, True):
            page = self.world.device(f"Aufbau {alone}", **DESKTOP)
            for design, card in (("nebuta", "07-tane"), ("blech", "11-hikari")):
                with self.subTest(design=design, alone=alone):
                    reads = page.evaluate(BUILD, [design, card, alone])
                    self.assertGreater(reads, 2) if alone else self.assertEqual(reads, 0)

    def test_stoff(self):
        """Schwingt etwas Gestricktes, schwingt der dunkle Stoff unter den Maschen mit und schaut nicht daneben heraus"""
        page = self.world.device("Schwingen", **DESKTOP)
        for card in ("03-hikari", "03-tanzaku", "10-tanzaku"):
            still = page.evaluate(LINING, ["wolle", card, [0, 0]]) # auch Äste haben solchen Stoff, sie schwingen aber nicht
            for swing in ([-.32, .1], [.32, -.1]):
                with self.subTest(card=card, swing=swing): self.assertLess(page.evaluate(LINING, ["wolle", card, swing]) - still, .04)

    def test_blueten(self):
        """Blüten, die sich überschneiden, liegen übereinander: Auch beim Schwingen sticht keine durch die andere"""
        page = self.world.device("Blüten", **DESKTOP)
        for card in ("03-hikari", "03-kasu-1"):
            for swing in ([0, 0], [-.3, .1], [.1, .3]):
                with self.subTest(card=card, swing=swing): self.assertLess(page.evaluate(PIERCED, ["kanzashi", card, swing]), 30)

    def test_alle_karten(self):
        """Jede Karte jedes solchen Designs lässt sich zeichnen"""
        page = self.world.device("Zeichnen", **DESKTOP)
        missing = page.evaluate("""async () => {
          const { DESIGNS } = await import("./js/designs.js"), { DECK } = await import("./js/cards.js"), out = [];
          for (const { id } of DESIGNS.filter((d) => d.leap)) { const deck = (await import(`./js/leap-${id}.js`)).default; for (const c of DECK) if (!deck[c.id]) out.push(`${id} ${c.id}`); }
          return out;
        }""")
        self.assertEqual(missing, [])

    def test_zu_langsam(self):
        """Schafft ein Gerät nur vier Bilder je Sekunde, bleibt es beim fertigen Kartenbild"""
        page = self.look("nebuta")
        page.evaluate("() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); }")
        self.big(page)
        until(page, "() => document.querySelector('.near canvas.foil').width === 1", seconds=30)
        self.assertIn("zu langsam", page.evaluate("async () => (await import('./js/log.js')).report()"))

    def turn(self, page, steps, wide=60):
        """Neigt die große Karte mit der Maus hin und her"""
        box = page.locator(".near .big-card").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        for i in range(steps): page.mouse.move(x + wide * math.sin(i / 4), y + wide * math.cos(i / 5))

    def test_starr(self):
        """Was heraustritt, steht starr: Hält man die Karte ruhig, wird nichts mehr gemalt, auch kurz nach einer schnellen Bewegung nicht, und wieder gleich geneigt sieht sie wieder gleich aus"""
        page = self.look("wolle")
        page.evaluate("() => { const P = WebGL2RenderingContext.prototype, blit = P.blitFramebuffer; window.n = 0; P.blitFramebuffer = function (...a) { window.n++; return blit.apply(this, a); }; }")
        self.big(page)
        still = "async () => { const before = n; await new Promise((r) => setTimeout(r, 300)); return n > 0 && n === before; }"
        shot = "() => document.querySelector('.near canvas.foil').toDataURL()"
        box = page.locator(".near .big-card").bounding_box()
        goal = box["x"] + box["width"] * .7, box["y"] + box["height"] * .4
        pictures = []
        for _ in range(2):
            self.turn(page, 30)
            page.mouse.move(*goal)
            until(page, still, seconds=30)
            pictures.append(page.evaluate(shot))
        self.assertEqual(*pictures)

    def paced(self, cost, beat, pictures):
        """Neigt eine große Karte an einer erfundenen Grafikkarte hin und her: So viele ms kostet ein Bild in voller Größe, kleinere entsprechend weniger, und alle beat ms zeigt das Display
        eines. Liefert, wie breit jedes gemalt wurde, und die Abstände der letzten. Hier malt der Prozessor, und jedes Bild dauert lange: nur so viele, wie es braucht"""
        page = self.look("nebuta", viewport=dict(width=320, height=560))
        page.evaluate("""([cost, beat]) => {
          const P = WebGL2RenderingContext.prototype, blit = P.blitFramebuffer; let due = 0, full = 0, clock = performance.now(), calls = []; window.sizes = []; window.gaps = [];
          P.blitFramebuffer = function (...a) { full ||= a[2] * a[3]; due = cost * a[2] * a[3] / full; sizes.push(a[2]); return blit.apply(this, a); };
          const tilt = () => { const el = document.querySelector(".near .big-card"), r = el.getBoundingClientRect(), t = gaps.length; el.dispatchEvent(new PointerEvent("pointermove", { bubbles: true, pointerId: 7, pointerType: "mouse", isPrimary: true, clientX: r.left + r.width * (.5 + .35 * Math.sin(t / 7)), clientY: r.top + r.height * (.5 + .35 * Math.cos(t / 9)) })); };
          const run = () => { const gap = Math.max(beat, Math.ceil(due / beat) * beat), now = calls; due = 0; clock += gap; if (sizes.length) { gaps.push(gap); tilt(); } calls = []; now.forEach((f) => f(clock)); setTimeout(run, 12); };
          window.requestAnimationFrame = (f) => calls.push(f); run();
        }""", [cost, beat])
        self.big(page)
        until(page, f"() => sizes.length > {pictures}", seconds=60)
        return page.evaluate("[sizes, gaps.slice(-12)]")

    def test_schwaches_handy(self):
        """Schafft die Grafikkarte es fein nicht, wird die Karte rasch gröber und läuft dann flüssig"""
        sizes, gaps = self.paced(50, 16.7, 32)
        self.assertLessEqual(max(gaps), 16.8) # am Ende fällt kein Bild mehr aus
        self.assertLess(sizes[-1], sizes[0] * .7)
        self.assertLess(sum(w > sizes[-1] for w in sizes), 20) # und bis dahin dauert es keine Sekunde

    def test_stromsparmodus(self):
        """Zeigt das Display selbst nur 30 Bilder je Sekunde, bleibt die Karte fein"""
        sizes, _ = self.paced(5, 33.3, 20)
        self.assertEqual(sizes[-1], sizes[0])

    def test_starkes_handy(self):
        """Kommt die Grafikkarte mit, bleibt die Karte fein"""
        sizes, _ = self.paced(5, 16.7, 20)
        self.assertEqual(sizes[-1], sizes[0])

    def test_ohne_server(self):
        """Wer ein solches Design gewählt hat, kann es auch ohne Netz groß ansehen"""
        page = self.look("nebuta", workers="allow")
        until(page, """async () => navigator.serviceWorker.controller && (await Promise.all((await caches.keys()).map(async (n) => (await (await caches.open(n)).keys())
          .filter((r) => r.url.includes("/cards-nebuta/")).length))).some((n) => n >= 48 * 2)""", seconds=60)
        page.context.set_offline(True)
        page.reload()
        ready(page)
        self.big(page)
