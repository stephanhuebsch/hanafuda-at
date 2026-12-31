# Kartendesigns mit einem Raum hinter der Karte (js/room.js): Er öffnet sich in der Großansicht und nur dort, auch ohne Server.
from tests.helfer import *

# Ohne offenen Raum bleibt die Leinwand über einer schlichten Karte leer, 1 × 1 Punkt oder wie jede neue 300 × 150. Bemalt ist sie hoch wie die Karte
PAINTED = "() => { const c = document.querySelector('.near canvas.foil'); return c?.height > c?.width; }"
# Malt den Raum zu einer Karte klein und ohne die App, einmal gerade und einmal geneigt. Liefert, wie sehr sich die beiden Bilder unterscheiden (0 bis 255).
# season: stattdessen beide Male gerade, aber einmal mit den Blüten der Veredelung „Jahreszeit“. Liefert den größten Unterschied [am Rahmen, im Fenster]
DRAW = """async ([design, card, season = false]) => {
  const { openRoom } = await import("./js/room.js"), [w, h] = [120, 197], canvas = Object.assign(document.createElement("canvas"), { width: w, height: h });
  const gl = canvas.getContext("webgl2", { antialias: false, depth: false });
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const room = openRoom(gl, `vendor/cards-${design}/raum/`, card, 208, season);
  while (!room.ready && !room.failed) await new Promise(requestAnimationFrame);
  if (room.failed) return "geht nicht auf";
  const falling = (much) => season ? { month: parseInt(card, 10), clock: 3, seed: 7, much } : null;
  const paint = (turnX, turnY, much = 0) => { const px = new Uint8Array(w * h * 4); gl.viewport(0, 0, w, h); room.draw(w, h, turnX, turnY, 0, 0, 1, falling(much)); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
  const straight = paint(0, 0), turned = season ? paint(0, 0, 1) : paint(8, 12);
  room.close();
  if (season) {
    const out = [0, 0], rim = w * .025;
    straight.forEach((v, i) => { const x = (i >> 2) % w, y = Math.floor(i / 4 / w); n = +(Math.min(x, w - 1 - x, y, h - 1 - y) > rim); out[n] = Math.max(out[n], Math.abs(v - turned[i])); });
    return out;
  }
  return straight.reduce((sum, v, i) => sum + Math.abs(v - turned[i]), 0) / straight.length;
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
    def test_laterne(self): self.looks_inside("laterne")

    def test_jahreszeit(self):
        """Mit der Veredelung „Jahreszeit“ fallen die Blüten im Raum, hinter dem Rahmen"""
        page = self.world.device("Räume", **DESKTOP)
        for design, card in (("buehne", "03-hikari"), ("goldwolken", "06-tane"), ("laterne", "11-kasu")): # Blüten, Glühwürmchen, Regen
            rim, window = page.evaluate(DRAW, [design, card, True])
            with self.subTest(design=design, card=card): self.assertLess(rim, 30); self.assertGreater(window, 100)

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
