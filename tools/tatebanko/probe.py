"""Bilder zum Prüfen: python tools/tatebanko/probe.py ORDNER ID [BREITE] [rx,ry …] schreibt ORDNER/<id>-probe.png, eine Neigung neben der anderen."""
import pathlib
import sys
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright

ordner, id = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2]
breite = int(sys.argv[3]) if len(sys.argv) > 3 else 600
lagen = [tuple(map(float, a.split(","))) for a in sys.argv[4:]] or [(0, 0), (0, 12), (0, -12), (12, 0), (-12, 0)]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=gl", "--enable-gpu", "--ignore-gpu-blocklist"])
    s = b.new_page(viewport=dict(width=breite, height=round(breite * 1600 / 976)))
    s.on("console", lambda m: print(m.text[:3000]))
    s.on("pageerror", lambda e: print("FEHLER", str(e)[:3000]))
    s.goto(f"file://{ordner}/tatebanko.html")
    s.wait_for_function("window.fertig", timeout=60000)
    print(s.evaluate("(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g.getExtension('WEBGL_debug_renderer_info'); return g.getParameter(e.UNMASKED_RENDERER_WEBGL); })()"))
    aus = []
    for rx, ry in lagen:
        s.evaluate("""([id, w, rx, ry]) => { let c = document.getElementById('probe'); if (!c) { document.body.innerHTML = '<canvas id=probe style="position:fixed;inset:0;margin:0"></canvas>'; c = document.getElementById('probe'); }
            c.width = w; c.height = Math.round(w * RAUM.TALL); c.style.width = w + 'px'; RAUM.paint(c, id, rx, ry, 1, 3, 1.5); }""", [id, breite, rx, ry])
        aus.append(Image.open(BytesIO(s.screenshot())).convert("RGB"))
    b.close()
g = Image.new("RGB", (sum(i.width + 10 for i in aus), aus[0].height), "#1c4a38")
for n, i in enumerate(aus):
    g.paste(i, (n * (i.width + 10), 0))
g.save(ordner / f"{id}-probe.png")
