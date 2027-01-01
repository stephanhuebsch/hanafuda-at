# Zeichnet die kleinen Bilder des Zubehörs für Shop und Einstellungen: aus backgrounds/tablett/<id>-links.svg wird backgrounds/tablett/klein/<id>.webp.
# Die Zeichnungen haben oft Tausende Linien; alle beim Scrollen durch den Shop einzulesen, ließ ihn auf schwachen Geräten stocken. Am Tisch und im Kauffenster stehen weiter die Zeichnungen selbst.
#
#   python tools/vorschauen/zubehoer.py                alle
#   python tools/vorschauen/zubehoer.py temari sushi   nur diese
#
# Braucht Playwright und Pillow. Danach node tools/bilderliste/bilderliste.mjs
import io, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright

FOLDER = pathlib.Path(__file__).resolve().parents[2] / "backgrounds" / "tablett"
SIZE = 224 # Punkte: so groß steht es dort auf den feinsten Displays, 88 % von 84 px, dreifach

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport=dict(width=SIZE, height=SIZE), device_scale_factor=3) # dreimal so groß gezeichnet und verkleinert, damit feine Linien ruhig stehen
    (FOLDER / "klein").mkdir(exist_ok=True)
    for file in sorted(FOLDER.glob("*-links.svg")):
        name = file.name.removesuffix("-links.svg")
        if sys.argv[1:] and name not in sys.argv[1:]: continue
        page.set_content(f"<style>* {{ margin: 0 }} svg {{ display: block; width: {SIZE}px; height: {SIZE}px }}</style>{file.read_text(encoding='utf-8')}")
        picture = Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
        out = FOLDER / "klein" / f"{name}.webp"
        picture.save(out, quality=84, method=6)
        print(f"{name:10} {out.stat().st_size / 1024:5.1f} KB")
    browser.close()
