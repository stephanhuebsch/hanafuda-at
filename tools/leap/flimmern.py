"""Misst, wie sehr die Karten flimmern, aus denen in der Großansicht etwas heraustritt.

    python tools/leap/flimmern.py kanzashi 09-tane 12-hikari     nur diese Karten, je Karte einige Sekunden
    python tools/leap/flimmern.py kanzashi 09 --bild ORDNER      dazu je Karte ein Bild, auf dem hell ist, was flimmert

Gemalt wird wie am iPhone, zum Vergleich doppelt so fein, jedes Mal ein wenig weiter geneigt. Was dabei hin und her springt und im feinen Bild nicht, das flimmert. Die erste Zahl
ist der Schnitt über alle Bildpunkte, die zweite sagt, wie viele Prozent davon deutlich springen. „Nebuta“ liegt bei 0,45 und 0,8, das wirkt ruhig; ab etwa 0,6 und 1,2 sieht man es.
Meist sind es viele kleine Teile, bei denen Hell und Dunkel nebeneinanderliegen, oder Gold auf dünnen Schnüren. Braucht pillow, playwright und eine Grafikkarte.
"""
import base64
import functools
import http.server
import pathlib
import sys
import threading

import karten

MESSEN = """async ([design, name]) => {
  const { openLeap } = await import("/js/leap.js"), w = 1199, h = 1731, N = 7; // so groß ist die Leinwand am iPhone, die Karte darin 833
  const gl = document.createElement("canvas").getContext("webgl2", { alpha: true, antialias: false }), fb = gl.createFramebuffer(), l = openLeap(gl, design, name);
  while (!l.ready) { if (l.failed) throw new Error(l.why); await new Promise((r) => setTimeout(r, 4)); }
  const hell = (f, x, y) => { // wie hell jeder Punkt ist, gemalt f-mal so groß
    const W = w * f, H = h * f, bild = l.draw(W, H, x, y, 0, 1), px = new Uint8Array(W * H * 4), o = new Float32Array(w * h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, bild, 0);
    gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const k = (j * W + i) * 4; o[Math.floor(j / f) * w + Math.floor(i / f)] += (px[k] * .3 + px[k + 1] * .59 + px[k + 2] * .11) / f / f; }
    return o;
  };
  const grob = [], fein = [], ort = new Float32Array(w * h);
  for (let i = 0; i < N; i++) { grob.push(hell(1, 3 + i * .06, 6 + i * .1)); fein.push(hell(2, 3 + i * .06, 6 + i * .1)); }
  let summe = 0, viel = 0;
  for (let i = 1; i < N - 1; i++) for (let j = 0; j < w * h; j++) {
    const sprung = (b) => Math.abs(b[i + 1][j] - 2 * b[i][j] + b[i - 1][j]), e = Math.max(0, sprung(grob) - sprung(fein));
    summe += e; ort[j] += e; if (e > 12) viel++;
  }
  l.close();
  const c = Object.assign(document.createElement("canvas"), { width: w, height: h }), g = c.getContext("2d"), d = g.createImageData(w, h);
  for (let j = 0; j < w * h; j++) { const v = Math.min(255, ort[j] * 2); d.data.set([v, v, v, 255], j * 4); }
  g.putImageData(d, 0, 0);
  return [summe / (N - 2) / w / h, viel / (N - 2) / w / h * 100, c.toDataURL()];
}"""


def main():
    from playwright.sync_api import sync_playwright
    design, *wahl = sys.argv[1:]
    ordner = pathlib.Path(wahl.pop(wahl.index("--bild") + 1)) if "--bild" in wahl else None
    wahl = [w for w in wahl if not w.startswith("--")]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(karten.Diener, directory=str(karten.WURZEL)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b, s = karten.seite(p, server)
        for n in karten.KARTEN:
            if wahl and not any(n.startswith(w) for w in wahl):
                continue
            schnitt, viel, bild = s.evaluate(MESSEN, [design, n])
            print(f"{design} {n:<11} {schnitt:.2f}  {viel:.2f} %", flush=True)
            if ordner:
                (ordner / f"flimmern-{design}-{n}.png").write_bytes(base64.b64decode(bild.split(",")[1]))
        b.close()
    server.shutdown()


if __name__ == "__main__":
    main()
