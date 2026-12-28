"""Macht das Banner mit den Kartendesigns für die README: .github/screenshots/designs.webp, für alle Sprachen dasselbe.

    python tools/bildschirmfotos/banner.py

Zeigt den Kranich in vielen Designs, schräg in drei Reihen. Welche es sind, steht in ROWS: Die mittlere Reihe ist ganz zu sehen, dorthin gehören
die schönsten. Die anderen sind angeschnitten, und die letzte Karte oben und unten liegt schon außerhalb. Die Karten zeichnet die App selbst. Braucht dasselbe wie bildschirmfotos.py.
"""
import io, pathlib, sys
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from tests.helfer import *

ROWS = [
    ["hwatu", "holzschnitt", "edo", "lack", "porzellan", "gold", "bauhaus", "nachtblau", "mon"],
    ["panorama", "ukiyoe", "mantia", "stickerei", "buntglas", "neon", "tusche", "minimal", "origami"],
    ["schwarz", "rot", "manga", "scherenschnitt", "pixel", "pop", "hwatu-japan", "jahreszeiten", "schiefer"],
]
SIZE = dict(width=880, height=380) # so breit zeigt GitHub die README; gespeichert wird doppelt so fein
CARD = "01-hikari"

# Die Karten sind groß gezeichnet und dann verkleinert (scale), sonst wären sie schräg gestellt unscharf
DRAW = """async ({ rows, card, width, height }) => {
  const { DESIGNS, renderFace } = await import("./js/designs.js"), { DECK } = await import("./js/cards.js");
  const crane = DECK.find((c) => c.id === card), w = 280, h = w * 1600 / 976, gap = 22;
  const add = (into, css) => { const e = document.createElement("div"); e.style.cssText = "position: absolute; " + css; into.append(e); return e; };
  const banner = add(document.body, `z-index: 99999; inset: 0 auto auto 0; width: ${width}px; height: ${height}px; overflow: hidden; background: radial-gradient(90% 120% at 50% 40%, #2b3150, #10121c)`);
  const wall = add(banner, `left: ${width / 2 + 6}px; top: ${height / 2 + 4}px; transform: perspective(1300px) rotateX(20deg) rotateZ(-8deg) scale(.4)`);
  rows.forEach((row, j) => row.forEach((id, i) => {
    const x = (i - (row.length - 1) / 2 + (j === 1 ? 0 : .5)) * (w + gap), y = (j - 1) * (h + gap);
    const place = add(wall, `--w: ${w}px; left: ${x - w / 2}px; top: ${y - h / 2}px; width: ${w}px; height: ${h}px; border-radius: ${w * .05}px; box-shadow: 0 12px 28px rgb(0 0 0 / .5)`);
    const face = renderFace(crane, DESIGNS.find((d) => d.id === id));
    face.style.boxShadow = "none";
    for (const img of face.querySelectorAll("img")) img.src = img.src.replace("/klein/", "/");
    place.append(face);
  }));
  add(banner, "inset: 0; background: radial-gradient(75% 105% at 50% 50%, transparent 62%, rgb(10 11 18 / .6))");
  await Promise.all([...banner.querySelectorAll("img")].map((img) => img.decode()));
}"""

if __name__ == "__main__":
    world = World()
    world.fresh()
    try:
        page = world.device("Banner", viewport=SIZE, device_scale_factor=2)
        page.evaluate(DRAW, dict(rows=ROWS, card=CARD, **SIZE))
        page.wait_for_timeout(500)
        Image.open(io.BytesIO(page.screenshot())).convert("RGB").save(HERE / ".github/screenshots/designs.webp", quality=88, method=6)
        assert not world.errors, world.errors
    finally:
        world.close()
        world.clear()
