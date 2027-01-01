# Kartendesigns mit einem Raum hinter der Karte (js/room.js): Er öffnet sich in der Großansicht und nur dort, auch ohne Server.
from tests.helfer import *

# Ohne offenen Raum bleibt die Leinwand über einer schlichten Karte leer, 1 × 1 Punkt oder wie jede neue 300 × 150. Bemalt ist sie hoch wie die Karte
PAINTED = "() => { const c = document.querySelector('.near canvas.foil'); return c?.height > c?.width; }"
# Malt den Raum zu einer Karte klein und ohne die App, einmal gerade und einmal geneigt. Liefert, wie sehr sich die beiden Bilder unterscheiden (0 bis 255).
DRAW = """async ([design, card]) => {
  const { openRoom } = await import("./js/room.js"), [w, h] = [120, 197], canvas = Object.assign(document.createElement("canvas"), { width: w, height: h });
  const gl = canvas.getContext("webgl2", { antialias: false, depth: false });
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const room = openRoom(gl, `vendor/cards-${design}/raum/`, card, 208);
  while (!room.ready && !room.failed) await new Promise(requestAnimationFrame);
  if (room.failed) return "geht nicht auf";
  const paint = (turnX, turnY) => { const px = new Uint8Array(w * h * 4); gl.viewport(0, 0, w, h); room.draw(w, h, turnX, turnY); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
  const straight = paint(0, 0), turned = paint(8, 12);
  room.close();
  return straight.reduce((sum, v, i) => sum + Math.abs(v - turned[i]), 0) / straight.length;
}"""

# Malt den Raum zu einer Karte zweimal geneigt: wie die App, wo jedes Feld nur die Bögen durchgeht, die es für sichtbar hält (js/room-glsl.js, TILED), und so, dass jedes alle durchgeht.
# Liefert, wie viele Farbwerte sich dabei um mehr als 8 unterscheiden
FIELDS = """async ([design, card]) => {
  const { openRoom } = await import("./js/room.js"), { SHADERS } = await import("./js/room-glsl.js"), [w, h] = [160, 262], shots = [];
  for (const all of [false, true]) {
    if (all) for (const s of Object.values(SHADERS)) { const was = s.tiled; s.tiled = was.replace("if (there(", "if (true || there("); if (s.tiled === was) return "nicht gefunden"; }
    const gl = Object.assign(document.createElement("canvas"), { width: w, height: h }).getContext("webgl2", { antialias: false, depth: false });
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const room = openRoom(gl, `vendor/cards-${design}/raum/`, card, 208);
    while (!room.ready && !room.failed) await new Promise(requestAnimationFrame);
    if (room.failed) return "geht nicht auf";
    for (const [x, y] of [[9, -14], [-16, 12]]) { const px = new Uint8Array(w * h * 4); gl.viewport(0, 0, w, h); room.draw(w, h, x, y, 3, 1); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); shots.push(px); }
    room.close();
  }
  return [0, 1].reduce((n, k) => n + shots[k].filter((v, i) => Math.abs(v - shots[k + 2][i]) > 8).length, 0);
}"""

# Sucht in den Räumen eines Decks Bögen, auf denen etwas bis an den Rand gemalt ist, obwohl man ihn sieht, wenn man die Karte neigt: Dort endet es an einer geraden Kante. Nur für Decks ohne Wände
CUT = """async (design) => {
  const EYE = 2.7, files = new Map(), strips = new Map(), found = [];
  const load = (name) => files.get(name) ?? files.set(name, fetch(`vendor/cards-${design}/raum/${name}.bin`).then((r) => r.arrayBuffer()).then((data) => {
    const size = new DataView(data).getUint32(0, true), about = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size)));
    let at = 4 + size;
    return { about, pictures: about.pictures.map((n) => new Blob([new Uint8Array(data, (at += n) - n, n)], { type: "image/webp" })) };
  })).get(name);
  // Wie deckend der Rand ist: je Seite eine Reihe von Werten
  const edges = async (blob) => {
    const img = await createImageBitmap(blob), { width: w, height: h } = img, g = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true });
    g.drawImage(img, 0, 0);
    const alpha = (...box) => g.getImageData(...box).data.filter((_, i) => i % 4 === 3);
    return { left: alpha(1, 0, 1, h), right: alpha(w - 2, 0, 1, h), top: alpha(0, 1, w, 1), bottom: alpha(0, h - 2, w, 1) };
  };
  const inside = ([x, y, z]) => [[0, 0], [14, 0], [-14, 0], [0, 14], [0, -14]].some(([a, b]) => { // durch den Rahmen zu sehen, gerade oder geneigt?
    const see = (v, turn) => (v * EYE - EYE * Math.tan(turn * Math.PI / 180) * z) / (EYE - z);
    return Math.abs(see(x, a)) < .45 && Math.abs(see(y, b)) < .72;
  });
  for (const month of Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, "0"))) for (const kind of ["hikari", "tane", "tanzaku", "kasu", "kasu-1", "kasu-2", "kasu-3"]) {
    const card = `${month}-${kind}`;
    if (!(await fetch(`vendor/cards-${design}/${card}.webp`, { method: "HEAD" })).ok) continue;
    const { about } = await load(card), names = [card, ...about.files];
    for (const [i, { p, u, v, m }] of about.sheets.entries()) {
      if (p[2] < -1.9 || m[1] === 6) continue; // der Grund, aus vier Bögen ohne Lücke, und Regen, der am Rand weitergeht
      const [file, number] = about.use[m[3]], id = `${names[file]} ${number}`;
      if (!strips.has(id)) strips.set(id, await edges((await load(names[file])).pictures[number]));
      for (const [side, line] of Object.entries(strips.get(id))) {
        const spot = (t) => { const [a, b] = { left: [-.5, t], right: [.5, t], top: [t, -.5], bottom: [t, .5] }[side]; return p.map((c, k) => c + u[k] * a + v[k] * b); };
        const seen = [...line].filter((alpha, j) => alpha > 100 && inside(spot((j + .5) / line.length - .5))).length;
        if (seen > 6) found.push(`${card}, Bogen ${i}, ${side}: ${seen}`);
      }
    }
  }
  return [files.size, found];
}"""


class Raum(Browser):
    def look(self, design, **options):
        page = self.world.device("Sammlung", **{**DESKTOP, **options})
        page.loaded = [] # was zum Raum gehört. Die Liste im Browser selbst (performance) hört nach 250 Dateien auf
        page.on("request", lambda r: page.loaded.append(r.url[len(self.world.url):].split("?")[0]) if "/raum/" in r.url or "js/room" in r.url else None)
        run(page, "store.set('owned', ['design:' + given]); store.set('design', given)", design)
        page.reload()
        ready(page)
        return page

    def big(self, page):
        """Öffnet die Kartensammlung und dort die erste Karte groß"""
        page.click("#collectionBtn")
        page.wait_for_selector(".mini")
        page.wait_for_timeout(600)
        self.assertEqual(page.loaded, []) # bis hierher kostet er nichts
        page.locator(".mini").first.click()
        until(page, PAINTED, seconds=30)

    def looks_inside(self, design):
        """Der Raum kommt erst mit der großen Karte, und geneigt sieht er anders aus als gerade"""
        page = self.look(design, reduced_motion="reduce") # so bewegt sich nichts von selbst
        self.big(page)
        for name in ("deck", "01", "01-hikari"): self.assertIn(f"vendor/cards-{design}/raum/{name}.bin", page.loaded)
        for card in ("03-hikari", "11-kasu"): self.assertGreater(page.evaluate(DRAW, [design, card]), 4)

    def test_buehne(self): self.looks_inside("buehne")
    def test_goldwolken(self): self.looks_inside("goldwolken")

    def test_nichts_abgeschnitten(self):
        """Bei „Goldwolken“ gibt es keine Wände: Flügel, Geweihe und Zweige enden nirgends an einer geraden Kante. Dem Kranich und den Gänsen fehlten so die Flügelspitzen"""
        files, found = self.world.device(**DESKTOP).evaluate(CUT, "goldwolken")
        self.assertGreater(files, 48)
        self.assertEqual(found, [])
    def test_laterne(self): self.looks_inside("laterne")

    def test_felder(self):
        """Gemalt wird in Feldern, die vorher wissen, welche Bögen dort zu sehen sind. Keines darf einen übersehen"""
        for design, card in (("buehne", "11-hikari"), ("goldwolken", "01-hikari"), ("laterne", "11-hikari")):
            with self.subTest(design=design):
                self.assertLess(self.world.device(design, **DESKTOP).evaluate(FIELDS, [design, card]), 12)

    def test_grafikkarte_weg(self):
        """iOS nimmt Apps im Hintergrund die Grafikkarte weg: Kommt sie wieder, öffnet sich der Raum von Neuem und bleibt nicht leer"""
        page = self.look("buehne", reduced_motion="reduce")
        page.add_init_script("""(() => {
          const get = HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext = function (kind, ...more) { const g = get.call(this, kind, ...more); if (kind === "webgl2") window.lastGl = g; return g; };
          // Eine Uhr, die mit jedem Bild gleich weit geht: Sonst hält die App einen ausgelasteten Rechner für zu langsam und lässt den Raum absichtlich zu
          const next = window.requestAnimationFrame.bind(window), beat = () => { now += 16; next(beat); };
          let now = 0;
          next(beat);
          performance.now = () => now;
          window.requestAnimationFrame = (f) => next(() => f(now));
        })()""")
        page.reload()
        ready(page)
        page.loaded.clear()
        self.big(page)
        page.evaluate("() => { window.lose = window.lastGl.getExtension('WEBGL_lose_context'); window.lose.loseContext(); }")
        until(page, "() => window.lastGl.isContextLost()")
        page.wait_for_timeout(100)
        page.evaluate("() => window.lose.restoreContext()")
        until(page, "() => !window.lastGl.isContextLost()")
        # Geneigt wird neu gemalt, sobald der Raum wieder offen ist. Vorher geleert, sieht man, ob wirklich etwas ankommt
        page.evaluate("() => { const c = document.querySelector('.near canvas.foil'); c.getContext('2d').clearRect(0, 0, c.width, c.height); }")
        box = page.locator(".near .big-card").first.bounding_box()
        full = """() => { const c = document.querySelector(".near canvas.foil"), d = c.getContext("2d").getImageData(c.width >> 1, c.height >> 1, 1, 1).data; return d[3] === 255; }"""
        for i in range(300):
            page.mouse.move(box["x"] + box["width"] * (.2 + .6 * (i % 2)), box["y"] + box["height"] * .3, steps=3)
            page.wait_for_timeout(100)
            if page.evaluate(full): break
        self.assertTrue(page.evaluate(full), "Der Raum bleibt leer")

    def test_zu_langsam(self):
        """Schafft ein Gerät nur vier Bilder je Sekunde, bleibt es beim fertigen Kartenbild"""
        page = self.look("buehne")
        page.evaluate("() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); }")
        self.big(page)
        until(page, "() => document.querySelector('.near canvas.foil').width === 1")
        self.assertIn("zu langsam", page.evaluate("async () => (await import('./js/log.js')).report()"))

    def test_ohne_server(self):
        """Wer ein solches Design gewählt hat, sieht den Raum auch ohne Netz"""
        page = self.look("laterne", workers="allow")
        until(page, """async () => navigator.serviceWorker.controller && (await Promise.all((await caches.keys()).map(async (n) => (await (await caches.open(n)).keys())
          .filter((r) => r.url.includes("/cards-laterne/")).length))).some((n) => n >= 48 * 2 + 61)""", seconds=60)
        self.world.stop()
        page.reload()
        ready(page)
        self.big(page)
        self.world.start()
