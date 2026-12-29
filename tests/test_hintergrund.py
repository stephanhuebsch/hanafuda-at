# Hintergründe: gezeichnet, gespeichert und auf der Startseite leicht in Bewegung (js/backdrop.js, js/breeze.js, js/clouds.js, js/sheer.js).
import base64
from tests.helfer import *

DRAWN = "async (given) => (await import('./js/backdrop.js')).picture()?.id === given"
MOVES = ".drift.on canvas"
ONLY = "body > *:not(.drift), .home, .bar { visibility: hidden !important; } .drift { opacity: 1 !important; transition: none !important; }" # nur der Hintergrund und was sich darauf bewegt
# Hier rechnet statt der Grafikkarte der Prozessor, und wie lang ein Bild dauert, hängt davon ab, was der Rechner sonst tut. Darum hat die Seite ihre eigene
# Uhr: Mit jedem Bild vergeht genau diese Zeit (ms)
FRAMES = """(() => { const ask = window.requestAnimationFrame.bind(window); let now = performance.now(), next = 0;
  performance.now = () => now;
  window.requestAnimationFrame = (f) => ask((real) => { if (real !== next) { next = real; now += %d; } f(now); }); })()"""
# Größter Unterschied zwischen zwei Bildschirmfotos, 0 bis 255, und wie viele Punkte sich um mehr als 12 unterscheiden
APART = """async (shots) => {
  const [a, b] = await Promise.all(shots.map(async (s) => { const i = await createImageBitmap(await (await fetch(`data:image/png;base64,${s}`)).blob()), c = new OffscreenCanvas(i.width, i.height).getContext("2d"); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; }));
  let most = 0, many = 0;
  a.forEach((v, i) => { const d = Math.abs(v - b[i]); most = Math.max(most, d); many += d > 12; });
  return [most, many];
}"""


class Hintergrund(Browser):
    def show(self, id, frames=0, **options):
        page = self.world.device(id, **{**DESKTOP, **options})
        if frames:
            page.add_init_script(FRAMES % frames)
            page.reload()
            ready(page)
        page.drawn = [] # so oft wurde ein Zeichner gestartet
        page.on("worker", lambda w: page.drawn.append(w.url) if "prints.js" in w.url else None)
        run(page, "const { applyTheme } = await import('./js/designs.js'); store.set('owned', ['background:' + given]); store.set('background', given); applyTheme()", id)
        until(page, DRAWN, id, seconds=25)
        return page

    def photo(self, page):
        return base64.b64encode(page.screenshot()).decode()

    def test_koiteich(self):
        """Die Karpfen bewegen sich auf der Startseite, am Spieltisch ist es still, und zurück geht es weiter"""
        page = self.show("koiteich", frames=40, **SMALL)
        page.wait_for_selector(MOVES, state="attached")
        page.add_style_tag(content=ONLY)
        first, moved = self.photo(page), [0, 0]
        for _ in range(20):
            page.wait_for_timeout(250)
            moved = page.evaluate(APART, [first, self.photo(page)])
            if moved[1] > 200: break
        self.assertGreater(moved[1], 200, "nichts bewegt sich")
        page.evaluate("document.documentElement.dataset.view = 'game'")
        until(page, "() => getComputedStyle(document.querySelector('.drift')).visibility === 'hidden'")
        page.evaluate("document.documentElement.dataset.view = 'home'")
        page.wait_for_selector(MOVES, state="attached")

    def test_langsam(self):
        """Kommt das Gerät dauernd nicht nach, steht das Bild wieder still, und die App versucht es nicht noch einmal"""
        page = self.show("koiteich", frames=120, **SMALL)
        page.wait_for_selector(MOVES, state="attached")
        until(page, "() => !document.querySelector('.drift')", seconds=20)
        self.assertIn("zu langsam", page.evaluate("localStorage.getItem('hanafuda-protokoll')"))
        page.evaluate("document.documentElement.dataset.view = 'game'")
        page.evaluate("document.documentElement.dataset.view = 'home'")
        page.wait_for_timeout(1800) # sonst wäre die Ebene längst wieder da
        self.assertEqual(page.locator(".drift").count(), 0)

    def test_mondnacht(self):
        """Der Himmel mit den Wolken deckt sich anfangs mit dem Bild, und beim nächsten Start muss nichts neu gezeichnet werden"""
        page = self.show("mondnacht")
        page.wait_for_selector(MOVES, state="attached")
        self.assertGreater(page.locator(".drift canvas").count(), 2)
        page.add_style_tag(content=ONLY)
        page.evaluate("document.getAnimations().forEach((a) => { a.pause(); a.currentTime = 0; })")
        above = self.photo(page)
        page.add_style_tag(content=".drift { display: none !important; }")
        # Einige Hundert Werte weichen immer ab, weil das ganze Bild als JPEG gespeichert ist. Lägen die Wolken auch nur zwei Pixel daneben, wären es Zehntausende
        self.assertLess(page.evaluate(APART, [above, self.photo(page)])[1], 4000, "die Wolken liegen anders als im Bild")
        page.drawn.clear()
        page.reload()
        ready(page)
        page.wait_for_selector(MOVES, state="attached")
        self.assertEqual(page.drawn, [])

    def test_ruhe(self):
        """Wer Bewegung reduziert, sieht nur das Bild"""
        page = self.show("laternen", reduced_motion="reduce")
        page.wait_for_timeout(1800) # sonst wäre die Ebene längst da
        self.assertEqual(page.locator(".drift").count(), 0)

    def test_stellen(self):
        """Jeder bewegte Hintergrund sagt in jeder Form des Bildschirms, was sich bewegt, und das liegt im Bild"""
        page = self.world.device(**PHONE)
        wrong = page.evaluate("""async () => {
          const { motionOf } = await import("./js/backdrop.js"), { WAYS } = await import("./js/breeze.js"), { BACKGROUNDS } = await import("./js/designs.js"), wrong = [];
          await Promise.all(Object.keys(WAYS).filter((id) => id !== "mondnacht").map(async (id) => {
            if (!BACKGROUNDS.some((b) => b.id === id)) wrong.push(`${id} gibt es nicht`);
            for (const [W, H] of [[320, 520], [390, 790], [820, 1130], [812, 330], [1200, 760], [2560, 1080]]) {
              const moves = await motionOf({ id, W, H, k: 1, night: false }), at = `${id} ${W} × ${H}`;
              if (!moves?.length) wrong.push(`${at}: nichts`);
              for (const m of moves || []) {
                const [x, y] = m.at || m.b, numbers = [m.T, m.f, ...(m.at ? [...m.at, ...m.pivot, m.turn] : [...m.a, ...m.b, m.wide, m.far])];
                if (!numbers.every(Number.isFinite)) wrong.push(`${at}: ${JSON.stringify(m)}`);
                if (x < -W * .2 || x > W * 1.2 || y < -H * .2 || y > H * 1.2) wrong.push(`${at}: daneben, ${Math.round(x)}, ${Math.round(y)}`);
              }
            }
          }));
          return wrong;
        }""")
        self.assertEqual(wrong, [])
