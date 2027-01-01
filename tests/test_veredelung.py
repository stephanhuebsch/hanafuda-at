# Veredelte Karten (js/foil.js, FINISHES in js/designs.js): Jede lässt sich malen, und man bekommt sie, wenn man die Karte oft genug gespielt hat.
from tests.helfer import *

# Malt eine Karte in jeder Veredelung und liefert je Veredelung, wie viel von der Leinwand bemalt ist (0 bis 1), gemessen an jedem 40. Punkt
PAINT = """async (design) => {
  const D = await import("./js/designs.js"), { DECK } = await import("./js/cards.js"), { painted } = await import("./js/foil.js"), store = await import("./js/store.js"), out = {};
  const card = { ...DECK.find((c) => c.id === "03-hikari"), design: D.DESIGNS.find((d) => d.id === design) };
  store.set("plays", { [card.id]: 5000 });
  for (const { id } of D.FINISHES) {
    store.set("finish", { [card.id]: id });
    const box = document.createElement("div");
    box.style.cssText = "position: fixed; left: 0; top: 0; width: 200px; height: 328px; --w: 200px";
    box.append(D.renderFace(card));
    document.body.append(box);
    await painted(box, 20000);
    const c = box.querySelector("canvas.foil"), px = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
    let full = 0;
    for (let i = 3; i < px.length; i += 160) full += px[i] > 0;
    out[id] = c.width > 1 ? full / (px.length / 160) : 0;
    box.remove();
  }
  return out;
}"""

# Malt jede Veredelung auf beiden Wegen: alles in einem, und nur das Licht auf dem Muster, das vorher abgelegt wurde (js/foil-glsl.js). Liefert je Veredelung den größten Unterschied, 0 bis 255
BOTH = """async () => {
  const { FRAGMENTS, VERTEX } = await import("./js/foil-glsl.js"), w = 240, h = 393, out = {}, c = Object.assign(document.createElement("canvas"), { width: w, height: h }), gl = c.getContext("webgl2", { antialias: false });
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const sheet = (i, from) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, from); for (const n of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, n, gl.NEAREST); return t; };
  sheet(0, Uint8Array.from({ length: w * h * 4 }, (_, i) => i % 4 === 3 ? 255 : 128 + 120 * Math.sin(i / 4 % w / 19 + (i % 4) * 2) * Math.cos(i / 4 / w / 23)));
  const make = (fs) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fs]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(p, x); } gl.bindAttribLocation(p, 0, "at"); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; };
  const paint = (p, given) => { gl.useProgram(p); for (const [n, v] of Object.entries({ seed: 42, px: 1 / w, ...given })) gl.uniform1f(gl.getUniformLocation(p, n), v); gl.uniform2f(gl.getUniformLocation(p, "tilt"), .2, -.1); gl.viewport(0, 0, w, h); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
  const read = () => { const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
  for (const id of Object.keys(FRAGMENTS).filter((id) => FRAGMENTS[id + "+"])) {
    const whole = make(FRAGMENTS[id]), light = make(FRAGMENTS[id + "+"]), into = gl.createFramebuffer(), made = [sheet(1, null), sheet(2, null)];
    paint(whole); const a = read();
    for (const u of [1, 2]) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, null); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, into); made.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    gl.useProgram(whole); gl.uniform1i(gl.getUniformLocation(whole, "mode"), 1); paint(whole); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    made.forEach((t, i) => { gl.activeTexture(gl.TEXTURE1 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
    gl.useProgram(light); gl.uniform1i(gl.getUniformLocation(light, "first"), 1); gl.uniform1i(gl.getUniformLocation(light, "second"), 2); gl.clear(gl.COLOR_BUFFER_BIT); paint(light); const b = read();
    if (gl.getError()) throw new Error("WebGL: " + id);
    out[id] = a.reduce((most, v, i) => Math.max(most, Math.abs(v - b[i])), 0);
    if (!a.some((v) => v)) out[id] = 999;
  }
  return out;
}"""

# Jeder 397. Farbwert der großen Karte
LOOK = "() => { const c = document.querySelector('.near canvas.foil'), px = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; return [...px].filter((_, i) => i % 397 === 0); }"


class Veredelung(Browser):
    def test_alle(self):
        """Jede Veredelung wird gemalt, auf einem gezeichneten Design wie auf einem aus Schrift. Goldstaub lässt das meiste frei"""
        page = self.world.device("Tisch", **DESKTOP)
        for design in ("mantia", "schrift"):
            for finish, full in page.evaluate(PAINT, design).items():
                with self.subTest(design=design, finish=finish):
                    if finish == "goldstaub": self.assertTrue(.05 < full < .7, full)
                    else: self.assertGreater(full, .95)

    def test_waehlen(self):
        """Hat man die Karte 500-mal gespielt, stehen drei zur Wahl, die Pfeile führen der Reihe nach hin, und darunter steht, wie viel zur nächsten fehlt"""
        page = self.world.device("Sammlung", reduced_motion="reduce", **SMALL) # klein und ruhig, sonst ist der Browser ohne Grafikkarte nur mit Malen beschäftigt
        run(page, "const { DECK } = await import('./js/cards.js'); store.set('plays', { [DECK[0].id]: 500 })")
        page.click("#collectionBtn")
        page.wait_for_timeout(600)
        page.locator(".mini").first.click()
        name = "#viewerFinish strong"
        self.assertEqual(text(page, name), "Schlicht")
        for finish in ("Perlglanz", "Goldstaub", "Eissplitter"):
            page.click("#viewerFinish .more")
            self.assertEqual(text(page, name), finish)
        self.assertEqual(text(page, "#viewerFinish small"), "Goldlack: noch 500-mal spielen")
        self.assertEqual(page.locator("#viewerFinish .more").count(), 0)
        until(page, "() => document.querySelectorAll('.near .foil').length === 1") # überblendet
        shot(page, "eissplitter")
        done = run(page, "return store.get('marks').done")
        for finish in ("perlglanz", "goldstaub", "eissplitter"): self.assertIn(finish, done)

    def test_zwei_wege(self):
        """Ob eine Veredelung ihr Muster selbst rechnet oder das fertige nimmt, sieht man nicht"""
        apart = self.world.device("Tisch", **DESKTOP).evaluate(BOTH)
        self.assertEqual(len(apart), 4)
        for finish, most in apart.items():
            with self.subTest(finish=finish): self.assertLessEqual(most, 2)

    def test_muster_nur_einmal(self):
        """Bei der großen Karte entsteht das Muster einer Veredelung nur einmal, auch wenn man sie lange neigt: Es jedes Mal neu zu rechnen, kostete bei Goldstaub das Achtfache"""
        page = self.world.device("Sammlung", **SMALL)
        run(page, "const { DECK } = await import('./js/cards.js'); store.set('plays', { [DECK[0].id]: 5000, [DECK[1].id]: 5000 }); store.set('finish', { [DECK[0].id]: 'goldstaub', [DECK[1].id]: 'eissplitter' })")
        page.add_init_script("window.made = []; window.drawn = 0; { const P = WebGL2RenderingContext.prototype, { drawBuffers: many, drawArrays: draw, viewport: view } = P; let next = false; P.drawBuffers = function (list) { next = list.length === 2; return many.call(this, list); }; P.viewport = function (x, y, w, h) { if (next) made.push(w); next = false; return view.call(this, x, y, w, h); }; P.drawArrays = function (...a) { window.drawn++; return draw.apply(this, a); }; }")
        page.reload()
        ready(page)
        page.click("#collectionBtn")
        page.wait_for_selector(".mini")
        page.locator(".mini").first.click()
        until(page, "() => made.length", seconds=30)
        box = page.locator(".near .big-card").bounding_box()
        before = page.evaluate("drawn")
        for i in range(20): page.mouse.move(box["x"] + box["width"] * (.2 + .03 * i), box["y"] + box["height"] * .4); page.wait_for_timeout(20)
        until(page, "(n) => drawn > n + 12", before)
        sizes = page.evaluate("made")
# Kommt das Gerät nicht mit, malt die App gröber oder später wieder fein (js/foil.js, govern()) und braucht es in der neuen Größe, aber nie zweimal hintereinander in derselben
        self.assertFalse([w for w, after in zip(sizes, sizes[1:]) if w == after], sizes)
        self.assertLess(len(sizes), 6)
        page.keyboard.press("ArrowRight")
        until(page, "(n) => made.length > n", len(sizes), seconds=30)

    def test_vorbereiten(self):
        """Die Shader der Veredelungen, die man wählen könnte, kommen erst an die Reihe, wenn die Karte ruhig daliegt: Sonst stockte eine, die sich bewegt, jedes Mal"""
        for design, still in (("mantia", True), ("stickerei", False)):
            with self.subTest(design=design):
                page = self.world.device(design, **SMALL)
                run(page, "const { DECK } = await import('./js/cards.js'); store.set('owned', ['design:' + given]); store.set('design', given); store.set('plays', { [DECK[0].id]: 5000 })", design)
                page.add_init_script("window.ice = 0; { const P = WebGL2RenderingContext.prototype, f = P.shaderSource; P.shaderSource = function (s, text) { if (text.includes('vec4 crack(')) window.ice++; return f.call(this, s, text); }; }")
                page.reload()
                ready(page)
                page.click("#collectionBtn")
                page.wait_for_timeout(600)
                page.locator(".mini").first.click()
                page.wait_for_selector("#viewerFinish .more")
                self.assertEqual(page.evaluate("ice"), 0) # noch fliegt sie
                if still: until(page, "() => ice === 1", seconds=30)
                else:
                    page.wait_for_timeout(3500)
                    self.assertEqual(page.evaluate("ice"), 0)

    def test_grosse_bilder(self):
        """Große Kartenbilder entpackt ein Worker, sonst hinge das Blättern bei jeder Karte. Geht er nicht, geht es wie früher, und beides sieht gleich aus"""
        looks = []
        for blocked in (False, True):
            page = self.world.device(f"Goldfäden {blocked}", reduced_motion="reduce", device_scale_factor=2, **PHONE)
            if blocked: page.route("**/js/unpack.js*", lambda r: r.abort())
            run(page, "const { DECK } = await import('./js/cards.js'); store.set('owned', ['design:stickerei']); store.set('design', 'stickerei'); store.set('plays', { [DECK[0].id]: 100 }); store.set('finish', { [DECK[0].id]: 'perlglanz' })")
            page.add_init_script("window.drawn = 0; { const f = WebGL2RenderingContext.prototype.texImage2D; WebGL2RenderingContext.prototype.texImage2D = function (...a) { if (a.at(-1)?.width === 1000) window.drawn++; return f.apply(this, a); }; }")
            page.reload()
            ready(page)
            page.click("#collectionBtn")
            page.wait_for_timeout(600)
            page.locator(".mini").first.click()
            until(page, "() => document.querySelector('.near canvas.foil-perlglanz')?.width > 150", seconds=30)
            page.evaluate("async () => { const { painted } = await import('./js/foil.js'), near = document.querySelector('.near'); await Promise.all(near.getAnimations({ subtree: true }).map((a) => a.finished)); await painted(near, 20000); }")
            self.assertEqual(page.evaluate("drawn") > 0, blocked)
            looks.append(page.evaluate(LOOK))
        self.assertEqual(len(looks[0]), len(looks[1]))
        self.assertLess(sum(abs(a - b) > 6 for a, b in zip(*looks)), len(looks[0]) * .01)

    def test_alte_staende(self):
        """Wer Goldrand, Milchstraße oder Kintsugi hatte, hat jetzt die Veredelung mit derselben Schwelle, wer „Jahreszeit“ hatte, die höchste, samt ihrem Erfolg, und wird damit nicht begrüßt wie mit etwas Neuem"""
        page = self.world.device("Alt", **SMALL)
        page.evaluate("""async () => {
          const { DECK } = await import("./js/cards.js"), [a, b, c, d] = DECK.map((card) => card.id), old = JSON.parse(localStorage.getItem("hanafuda") || "{}");
          localStorage.setItem("hanafuda", JSON.stringify({ ...old, rev: 2, plays: { [a]: 100, [b]: 500, [c]: 1000, [d]: 2000 }, finish: { [a]: "gold", [b]: "holo", [c]: "kintsugi", [d]: "jahreszeit" }, marks: { done: ["gold", "holo", "kintsugi", "jahreszeit"], finished: [a, b, c, d] } }));
        }""")
        page.reload()
        ready(page)
        have = page.evaluate("""async () => {
          await import("./js/app.js");
          const { DECK } = await import("./js/cards.js"), { finishOf } = await import("./js/designs.js"), { earned } = await import("./js/achievements.js");
          return [DECK.slice(0, 4).map(finishOf), earned().map((e) => e.id)];
        }""")
        self.assertEqual(have[0], ["perlglanz", "eissplitter", "goldlack", "goldlack"])
        for finish in have[0]: self.assertIn(finish, have[1])
        page.wait_for_timeout(600)
        self.assertEqual(page.locator(".notice:not([hidden])").count(), 0)

    def test_hand_auf_der_startseite(self):
        """Ändert man die Veredelung einer Handkarte, bleibt die Hand liegen: Keine Karte sinkt weg oder verschwindet, und die eine sieht gleich anders aus"""
        page = self.world.device("Hand", **SMALL)
        run(page, "const { DECK } = await import('./js/cards.js'); store.set('plays', Object.fromEntries(DECK.map((c) => [c.id, 200])))")
        page.reload()
        ready(page)
        hand = "() => [...document.querySelectorAll('#homeHand .card')].map((c) => new DOMMatrix(c.style.transform).f)"
        page.evaluate(f"() => {{ window.hand = {hand}; }}")
        until(page, "() => { const now = hand().join(), rests = now === window.last; window.last = now; return rests && hand().every((y) => y < innerHeight); }")
        page.evaluate("() => { window.lowest = -Infinity; window.bare = 0; const look = () => { lowest = Math.max(lowest, ...hand()); bare += [...document.querySelectorAll('#homeHand .body')].some((b) => ![...b.querySelectorAll('.front')].some((f) => f.style.visibility !== 'hidden')); requestAnimationFrame(look); }; look(); }")
        start = page.evaluate("() => Math.max(...hand())")
        card = page.locator("#homeHand .card").nth(2)
        for _ in range(2): card.click(force=True)
        page.wait_for_selector("#viewer[open] #viewerFinish .more")
        page.click("#viewerFinish .more")
        until(page, "() => document.querySelectorAll('#homeHand canvas.foil-perlglanz').length === 1")
        until(page, "() => document.querySelectorAll('#homeHand .front').length === 5") # die alte Vorderseite ist weg
        page.click("#viewerClose")
        until(page, "() => !document.querySelector('#viewer').open")
        page.wait_for_timeout(900) # so lange dauerte es, bis die Hand versunken und wieder ausgeteilt war
        self.assertLess(page.evaluate("lowest"), start + 30)
        self.assertEqual(page.evaluate("bare"), 0)
