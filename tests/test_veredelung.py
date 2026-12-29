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

    def test_alte_staende(self):
        """Wer Goldrand, Milchstraße oder Kintsugi hatte, hat jetzt die Veredelung mit derselben Schwelle und ihren Erfolg, und wird damit nicht begrüßt wie mit etwas Neuem"""
        page = self.world.device("Alt", **SMALL)
        page.evaluate("""async () => {
          const { DECK } = await import("./js/cards.js"), [a, b, c] = DECK.map((card) => card.id), old = JSON.parse(localStorage.getItem("hanafuda") || "{}");
          localStorage.setItem("hanafuda", JSON.stringify({ ...old, rev: 2, plays: { [a]: 100, [b]: 500, [c]: 1000 }, finish: { [a]: "gold", [b]: "holo", [c]: "kintsugi" }, marks: { done: ["gold", "holo", "kintsugi"], finished: [a, b, c] } }));
        }""")
        page.reload()
        ready(page)
        have = page.evaluate("""async () => {
          await import("./js/app.js");
          const { DECK } = await import("./js/cards.js"), { finishOf } = await import("./js/designs.js"), { earned } = await import("./js/achievements.js");
          return [DECK.slice(0, 3).map(finishOf), earned().map((e) => e.id)];
        }""")
        self.assertEqual(have[0], ["perlglanz", "eissplitter", "goldlack"])
        for finish in have[0]: self.assertIn(finish, have[1])
        page.wait_for_timeout(600)
        self.assertEqual(page.locator(".notice:not([hidden])").count(), 0)

    def test_jahreszeit(self):
        """Die Blüten fallen in der Großansicht, mit „Bewegung reduzieren“ stehen sie still"""
        for calm in ("no-preference", "reduce"):
            page = self.world.device(calm, reduced_motion=calm, **SMALL)
            run(page, "const { DECK } = await import('./js/cards.js'), { id } = DECK.find((c) => c.month === 2); store.set('plays', { [id]: 2000 }); store.set('finish', { [id]: 'jahreszeit' })")
            page.click("#collectionBtn")
            page.wait_for_timeout(600)
            page.locator(".mini").nth(8).click()
            until(page, "() => document.querySelector('.near canvas.foil-jahreszeit')?.width > 150", seconds=30)
            page.evaluate("async () => { const { painted } = await import('./js/foil.js'), near = document.querySelector('.near'); await Promise.all(near.getAnimations({ subtree: true }).map((a) => a.finished)); await painted(near, 20000); }")
            page.evaluate(f"() => {{ window.look = {LOOK}; window.before = look(); }}")
            moved = "() => look().filter((v, i) => Math.abs(v - before[i]) > 40).length > before.length * .01"
            if calm == "no-preference": until(page, moved, seconds=30)
            else:
                page.wait_for_timeout(1500)
                self.assertFalse(page.evaluate(moved))
