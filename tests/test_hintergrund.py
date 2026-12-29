# Hintergründe: gezeichnet, gespeichert und auf der Startseite mit ziehenden Wolken (js/backdrop.js, js/clouds.js).
import base64
from tests.helfer import *

DRAWN = "async (given) => (await import('./js/backdrop.js')).picture()?.id === given"
MOVES = ".drift.on canvas"
ONLY = "body > *:not(.drift), .home, .bar { visibility: hidden !important; } .drift { opacity: 1 !important; transition: none !important; }" # nur der Hintergrund und was sich darauf bewegt
# Größter Unterschied zwischen zwei Bildschirmfotos, 0 bis 255, und wie viele Punkte sich um mehr als 12 unterscheiden
APART = """async (shots) => {
  const [a, b] = await Promise.all(shots.map(async (s) => { const i = await createImageBitmap(await (await fetch(`data:image/png;base64,${s}`)).blob()), c = new OffscreenCanvas(i.width, i.height).getContext("2d"); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; }));
  let most = 0, many = 0;
  a.forEach((v, i) => { const d = Math.abs(v - b[i]); most = Math.max(most, d); many += d > 12; });
  return [most, many];
}"""


class Hintergrund(Browser):
    def show(self, id, **options):
        page = self.world.device(id, **{**DESKTOP, **options})
        page.drawn = [] # so oft wurde ein Zeichner gestartet
        page.on("worker", lambda w: page.drawn.append(w.url) if "prints.js" in w.url else None)
        run(page, "const { applyTheme } = await import('./js/designs.js'); store.set('owned', ['background:' + given]); store.set('background', given); applyTheme()", id)
        until(page, DRAWN, id, seconds=25)
        return page

    def photo(self, page):
        return base64.b64encode(page.screenshot()).decode()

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
