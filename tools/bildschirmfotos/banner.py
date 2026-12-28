"""Macht die Banner für die Kapitel der README: .github/screenshots/banner-<name>.webp, für alle Sprachen dieselben.

    python tools/bildschirmfotos/banner.py                    alle
    python tools/bildschirmfotos/banner.py sammeln daten      nur diese

Was darauf zu sehen ist, steht in banner.js. Ein besonders schönes neues Kartendesign kommt dort bei „sammeln“ in die mittlere Reihe. Ändern sich die
Startseite, der Tisch, die Kartensammlung oder die Regelblätter: „ueberall“ und „lernen“ neu machen. Braucht dasselbe wie bildschirmfotos.py, dazu
pdftoppm (Poppler) und die Schriften Noto Sans Mono und Noto Sans CJK.
"""
import base64, io, subprocess, sys
from PIL import Image
from bildschirmfotos import HERE, LOCALES, choose # findet auch tests/helfer.py
from tests.helfer import *

SIZE = dict(width=880, height=220) # so breit zeigt GitHub die README; gespeichert wird doppelt so fein
WEAR = "async (id) => { const s = await import('./js/store.js'); s.setTester(true); s.set('testOpen', true); s.set('background', id); (await import('./js/designs.js')).applyBackground(); }"
WORN = "async (id) => (await import('./js/backdrop.js')).picture()?.id === id"


def sheets():
    """Die Regelblätter als Bilder"""
    names = ["koi-koi-de", "koi-koi-en", "koi-koi-ja", "hachi-hachi-de", "hachi-hachi-ja"]
    return {name: subprocess.run(["pdftoppm", "-r", "110", "-singlefile", "-png", HERE / f"regeln/{name}.pdf"], capture_output=True, check=True).stdout for name in names}

def screens(world):
    """Die Bildschirme der vier Geräte"""
    shots = {}
    def device(name, background, **options):
        page = world.device(name, locale=LOCALES[name[-2:]], **options)
        page.add_style_tag(content="#online { visibility: hidden; }") # hier ist ja sonst niemand
        page.evaluate(WEAR, background)
        until(page, WORN, background)
        return page
    def shoot(page, wait=700):
        page.wait_for_timeout(wait)
        shots[page.name] = page.screenshot()
        page.context.close()
    shoot(device("handy-de", "fuji", **PHONE, device_scale_factor=2))
    shoot(device("handy-ja", "susuki", **PHONE, device_scale_factor=2))
    page = device("tablet-de", "mondnacht", viewport=dict(width=1180, height=820), device_scale_factor=1.5)
    page.click("#collectionBtn")
    shoot(page, 1500)
    page = device("laptop-en", "mondnacht", hurry=4, viewport=dict(width=1280, height=800), device_scale_factor=1.5)
    choose(page, "koikoi", "kranich")
    page.locator("#opponentGo .btn.primary").click()
    until(page, "() => location.hash === '#koi-koi' && document.querySelectorAll('#table .card').length === 48")
    play((page,), 3)
    until(page, "(turn) => turn.some((words) => document.querySelector('#statusText').textContent.startsWith(words))", TURN)
    shoot(page, 1500)
    return shots


if __name__ == "__main__":
    world = World(pace=1)
    world.fresh()
    try:
        page = world.device("Banner", viewport=SIZE, device_scale_factor=2)
        names = sys.argv[1:] or page.evaluate("async () => (await import('./tools/bildschirmfotos/banner.js')).NAMES")
        shots = {**(sheets() if "lernen" in names else {}), **(screens(world) if "ueberall" in names else {})}
        shots = {name: "data:image/png;base64," + base64.b64encode(png).decode() for name, png in shots.items()}
        for name in names:
            page.evaluate("async ([name, w, h, shots]) => (await import('./tools/bildschirmfotos/banner.js')).draw(name, w, h, shots)", [name, SIZE["width"], SIZE["height"], shots])
            page.wait_for_timeout(300)
            Image.open(io.BytesIO(page.screenshot())).convert("RGB").save(HERE / f".github/screenshots/banner-{name}.webp", quality=88, method=6)
        assert not world.errors, world.errors
    finally:
        world.close()
        world.clear()
