"""Malt die fertigen Bilder der Kartendesigns „Nebuta“, „Blech“, „Kanzashi“ und „Wolle“, aus denen in der Großansicht etwas heraustritt.

    python tools/leap/karten.py nebuta                      alle 48 Karten nach vendor/cards-nebuta/, dazu klein/, lichter.webp und tane.webp
    python tools/leap/karten.py nebuta 03 05-tane           nur diese Monate oder Karten
    python tools/leap/karten.py nebuta 03 --schau BILD.png  schreibt nichts nach vendor/, sondern zeigt die Karten: gerade, nach mehreren Seiten geneigt und klein wie am Tisch

Was auf den Karten ist, steht in js/leap-<design>.js. Gemalt werden sie mit demselben Skript wie in der App (js/leap.js) in einem unsichtbaren Browser, sie passen darum genau zu dem,
was man in der Großansicht sieht. Nach jeder Änderung an einer Karte, an js/leap.js, js/leap-draw.js oder js/leap-glsl.js neu ausführen, sonst springt das Bild beim Öffnen.
Braucht pillow und playwright.
"""
import base64
import functools
import http.server
import io
import pathlib
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

WURZEL = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WURZEL / "tools/kartendesigns"))
KARTEN = [f"{m:02}-{a}" for m in range(1, 13) for a in {8: ("hikari", "tane", "kasu-1", "kasu-2"), 11: ("hikari", "tane", "tanzaku", "kasu"), 12: ("hikari", "kasu-1", "kasu-2", "kasu-3")}.get(
    m, ("hikari" if m in (1, 3) else "tane", "tanzaku", "kasu-1", "kasu-2"))]
RAND = .22  # PAD in js/foil-glsl.js

SEITE = """<!doctype html><meta charset="utf-8"><style>
body { margin: 0; background: #6d7f74; } #schau { display: grid; width: max-content; }
.reihe { display: flex; align-items: center; } .feld { position: relative; width: calc(var(--b) * 1.42); height: calc(var(--b) * 2.02); display: grid; place-items: center; }
.karte { position: relative; width: var(--b); height: calc(var(--b) * 1.63867); border-radius: calc(var(--b) * .05); box-shadow: 0 calc(var(--b) * .06) calc(var(--b) * .12) calc(var(--b) * -.03) rgb(0 0 0 / .6); }
.karte canvas { position: absolute; inset: calc(var(--b) * -.22); width: calc(var(--b) * 1.44); height: calc(var(--b) * 2.07867); } .klein { display: grid; gap: 12px; } .klein canvas { border-radius: 5px; }
</style><div id="schau"></div><script type="module">
import { openLeap } from "/js/leap.js";
let gl, fb;
const start = () => { gl = document.createElement("canvas").getContext("webgl2", { alpha: true, antialias: false, depth: false }); if (!gl) throw new Error("kein WebGL"); fb = gl.createFramebuffer(); };
async function auf(design, karte) {
  gl || start();
  const t = performance.now(), l = openLeap(gl, design, karte);
  while (!l.ready) { if (l.failed) throw new Error(karte + ": " + l.why); await new Promise((r) => setTimeout(r, 4)); }
  return [l, Math.round(performance.now() - t)];
}
// Liest das Bild samt Rand aus; b: Breite der Karte. Doppelt so groß gemalt und verkleinert
function lies(l, b, x, y, force) {
  const s = 2, w = Math.round(b * 1.44 * s), h = Math.round(b * 2.07867 * s), bild = l.draw(w, h, x, y, 0, force), px = new Uint8ClampedArray(w * h * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, bild, 0);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  for (let i = 0; i < px.length; i += 4) { const a = px[i + 3] / 255; if (a > 0 && a < 1) { px[i] /= a; px[i + 1] /= a; px[i + 2] /= a; } }
  const c = Object.assign(document.createElement("canvas"), { width: w, height: h }); c.getContext("2d").putImageData(new ImageData(px, w, h), 0, 0);
  return c;
}
function karte(c, b) { // nur die Karte selbst, ohne Rand
  const h = b === 976 ? 1600 : Math.round(b * 1.63867), k = Object.assign(document.createElement("canvas"), { width: b, height: h }), g = k.getContext("2d"), rx = c.width * .22 / 1.44, ry = c.height * .22 / 2.07867;
  g.imageSmoothingQuality = "high"; g.drawImage(c, rx, ry, c.width - 2 * rx, c.height - 2 * ry, 0, 0, b, h); return k;
}
window.male = async (design, name) => { const [l, ms] = await auf(design, name), k = karte(lies(l, 976, 0, 0, 0), 976); l.close(); return [k.toDataURL("image/png"), ms]; };
window.schau = async (design, name, b, sichten) => {
  const [l, ms] = await auf(design, name), reihe = document.createElement("div"); reihe.className = "reihe"; reihe.style.setProperty("--b", b + "px");
  for (const [x, y] of sichten) { const f = document.createElement("div"), k = document.createElement("div"); f.className = "feld"; k.className = "karte"; k.style.transform = `perspective(1200px) rotateX(${x}deg) rotateY(${y}deg)`; k.append(lies(l, b, x, y, 1)); f.append(k); reihe.append(f); }
  const klein = document.createElement("div"); klein.className = "klein"; for (const w of [96, 58]) klein.append(karte(lies(l, 976, 0, 0, 0), w)); reihe.append(klein);
  l.close(); document.getElementById("schau").append(reihe); return ms;
};
window.da = true;
</script>"""


class Diener(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/seite":
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(SEITE.encode())

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *_):
        pass


Diener.extensions_map[".js"] = "text/javascript"


def seite(p, server):
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=gl", "--enable-gpu", "--ignore-gpu-blocklist"])
    s = b.new_page(reduced_motion="reduce")  # so schwingt nichts, und jede Neigung ist sofort ganz da
    s.on("console", lambda m: print("Browser:", m.text))
    s.on("pageerror", lambda e: print("Browser:", e))
    s.goto(f"http://127.0.0.1:{server.server_port}/seite")
    s.wait_for_function("window.da", timeout=15000)
    return b, s


def main():
    from playwright.sync_api import sync_playwright
    design, *mehr = sys.argv[1:]
    ziel = pathlib.Path(mehr.pop(mehr.index("--schau") + 1)) if "--schau" in mehr else None
    breite = int(mehr.pop(mehr.index("--breite") + 1)) if "--breite" in mehr else 230
    nur = [k for k in KARTEN if not (wahl := [w for w in mehr if not w.startswith("--")]) or any(k.startswith(w) for w in wahl)]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Diener, directory=str(WURZEL)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b, s = seite(p, server)
        if ziel:
            for n in nur:
                print(n, s.evaluate("(a) => schau(...a)", [design, n, breite, [[0, 0], [0, -14], [2, 14], [-13, -4]]]), "ms")
            s.locator("#schau").screenshot(path=str(ziel))
        else:
            ordner = WURZEL / f"vendor/cards-{design}"
            (ordner / "klein").mkdir(parents=True, exist_ok=True)

            def sichern(n, i):
                i.save(ordner / f"{n}.webp", "WEBP", quality=84, method=6)
                i.resize((400, 656), Image.LANCZOS).save(ordner / "klein" / f"{n}.webp", "WEBP", quality=86, method=6)
            with ThreadPoolExecutor(6) as t:
                for n in nur:
                    daten, ms = s.evaluate("(a) => male(...a)", [design, n])
                    t.submit(sichern, n, Image.open(io.BytesIO(base64.b64decode(daten.split(",")[1]))).convert("RGB"))
                    print(n, ms, "ms")
            if len(nur) == len(KARTEN):
                from ausgabe import _streifen
                _streifen(ordner, [k for k in KARTEN if k.endswith("hikari")], "lichter")
                _streifen(ordner, [k for k in KARTEN if k.endswith("tane")], "tane")
        b.close()
    server.shutdown()


if __name__ == "__main__":
    main()
