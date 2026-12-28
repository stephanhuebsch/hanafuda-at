"""Macht die Bildschirmfotos für die README, je Sprache in einen Ordner: .github/screenshots/<sprache>/.

    python tools/bildschirmfotos/bildschirmfotos.py           alle drei Sprachen
    python tools/bildschirmfotos/bildschirmfotos.py en        nur diese

Spielt dafür wirklich ein paar Züge, die Karten sind also jedes Mal andere: danach ansehen und, wenn sie nicht gefallen, noch einmal. Die Namen der
Spieler sind erfunden. Braucht Pillow, Playwright für Python und Node ab 24, wie die Tests (tests/helfer.py).
"""
import io, pathlib, sys
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from tests.helfer import *

LOCALES = dict(en="en-GB", de="de-AT", ja="ja-JP")
TALL = dict(PHONE, device_scale_factor=540 / 390) # 540 × 1169
BROAD = dict(viewport=dict(width=1200, height=712), device_scale_factor=4 / 3) # 1600 × 950


def save(page, lang, name, wait=1500): # so lange, bis alles liegt und der Hintergrund gezeichnet ist
    folder = HERE / ".github/screenshots" / lang
    folder.mkdir(parents=True, exist_ok=True)
    page.evaluate("() => { delete document.documentElement.dataset.keys; }") # kein Rahmen um die Karte mit dem Fokus
    page.wait_for_timeout(wait)
    Image.open(io.BytesIO(page.screenshot())).convert("RGB").save(folder / f"{name}.webp", quality=86, method=6)

def choose(page, game, foe):
    page.click(f"#{game}Btn")
    page.wait_for_selector("#opponentDialog[open]:not(.behind)")
    until(page, "() => !document.querySelector('.doors')")
    page.click(f".tile[data-id={foe}]")

def all_of(world, lang):
    locale = dict(locale=LOCALES[lang])
    page = world.device("Handy", **TALL, **locale)
    page.add_style_tag(content="#online { visibility: hidden; }") # hier ist ja sonst niemand
    save(page, lang, "start")
    page.click("#collectionBtn")
    save(page, lang, "sammlung")
    page.keyboard.press("Escape")
    until(page, "() => !document.querySelector('#viewer').open")
    choose(page, "koikoi", "phoenix")
    save(page, lang, "gegner")
    page.context.close()

    # Am Tisch: ein paar Züge, dann eine Karte aus der Hand, zu der etwas passt
    page = world.device("Computer", hurry=4, **BROAD, **locale)
    choose(page, "koikoi", "kranich")
    page.locator("#opponentGo .btn.primary").click()
    until(page, "() => location.hash === '#koi-koi' && document.querySelectorAll('#table .card').length === 48")
    play((page,), 3)
    until(page, "(turn) => turn.some((words) => document.querySelector('#statusText').textContent.startsWith(words))", TURN)
    for digit in "12345":
        page.keyboard.press(digit)
        page.wait_for_timeout(300)
        if page.evaluate("() => !!document.querySelector('.card.match')"): break
    save(page, lang, "tisch")
    page.context.close()

    people = [world.player(name, **TALL, **locale) for name in ("Aiko", "Haruki", "Momo")]
    meet(*people, game="hachihachi")
    play(people, 4)
    people[0].wait_for_timeout(1500)
    people[1].click(".emote-btn")
    people[1].locator(".emotes .emote").nth(2).click()
    people[0].wait_for_selector(".bubble:not([hidden])")
    save(people[0], lang, "menschen", 150)
    for p in people: p.context.close()


if __name__ == "__main__":
    for lang in sys.argv[1:] or LOCALES:
        world = World(pace=1)
        world.fresh()
        try:
            all_of(world, lang)
            assert not world.errors, world.errors
        finally:
            world.close()
            world.clear()
