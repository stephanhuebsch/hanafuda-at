"""Zeichnet die Kartendesigns „Bühne“, „Goldwolken“ und „Laterne“: Guckkästen aus Papier (Tatebanko), in die man in der Großansicht beim Neigen hineinsieht.

    python tools/tatebanko/karten.py ORDNER buehne                 alle 48 Karten, dazu klein/, lichter.webp, tane.webp und raum/
    python tools/tatebanko/karten.py ORDNER buehne 03 05-tane      nur diese Monate oder Karten, zur Probe
    python tools/tatebanko/karten.py ORDNER buehne 03 --schau      dazu ORDNER/schau.png: die Karten nebeneinander, gerade und geneigt

Was auf den Karten ist, steht in buehne.py, goldwolken.py und laterne.py: karte(monat, art) nennt die Teile von vorn nach hinten, die Lampe und die Farben des
Lichts. Werkzeug: bogen.py. Jedes Teil entsteht einmal, auch wenn es auf mehreren Karten vorkommt, und bleibt in ORDNER/lager, bis sich sein Code ändert.
Die fertigen Bilder malt dasselbe Skript wie in der App (js/room.js) in einem unsichtbaren Browser; sie passen darum genau zum Raum dahinter.
Braucht numpy, scipy, pillow, pycairo und playwright.
"""
import functools
import hashlib
import http.server
import importlib
import inspect
import io
import json
import pathlib
import pickle
import re
import struct
import sys
import threading
import types
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HIER = pathlib.Path(__file__).parent
WURZEL = HIER.parents[1]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(WURZEL / "tools/kartendesigns"))
REIHE = {m: ("tane", "tanzaku", "kasu-1", "kasu-2") for m in (2, 4, 5, 6, 7, 9, 10)} | {1: ("hikari", "tanzaku", "kasu-1", "kasu-2"), 3: ("hikari", "tanzaku", "kasu-1", "kasu-2"), 8: ("hikari", "tane", "kasu-1", "kasu-2"), 11: ("hikari", "tane", "tanzaku", "kasu"), 12: ("hikari", "kasu-1", "kasu-2", "kasu-3")}
KARTEN = [(m, a) for m in REIHE for a in REIHE[m]]
NAME = lambda m, a: f"{m:02}-{a}"


def runde(x):
    return [runde(v) for v in x] if isinstance(x, (list, tuple)) else round(float(x), 5)


@functools.lru_cache(None)
def quelltext(modul, name):
    """Der Code eines Teils samt allem, was er aus seinem Modul benutzt: Ändert sich der, wird es neu gezeichnet"""
    m, aus, offen, da = importlib.import_module(modul), [], [name], set()
    while offen:
        n = offen.pop()
        if n in da:
            continue
        da.add(n)
        w = getattr(m, n, None)
        w = getattr(w, "zeichnen", w)
        if isinstance(w, types.FunctionType):
            if w.__module__ != modul:
                continue  # natur.py, bogen.py
            aus.append(inspect.getsource(w))
            codes = [w.__code__]
            while codes:
                c = codes.pop()
                offen += c.co_names
                codes += [k for k in c.co_consts if isinstance(k, types.CodeType)]
        elif isinstance(w, (str, int, float, tuple, dict, list)):
            aus.append(f"{n}={w!r}")
    return "\n".join(sorted(aus)) + (HIER / "bogen.py").read_text()


def zeichne(auftrag, lager):
    a, lager = auftrag, pathlib.Path(lager)
    datei = lager / (re.sub(r"\W+", "-", f"{a.name}-{'-'.join(map(str, a.werte))}")[:60] + "." + hashlib.sha1((repr(tuple(a)) + quelltext(a.modul, a.name)).encode()).hexdigest()[:14])
    if datei.exists():
        datei.touch()
        return pickle.loads(datei.read_bytes())
    from bogen import Szene
    s = Szene()
    getattr(importlib.import_module(a.modul), a.name).zeichnen(s, *a.werte)
    bilder = []
    for b, guete, _ in s.bilder:
        f = io.BytesIO()
        b.save(f, "WEBP", quality=guete, method=6, alpha_quality=88)
        bilder.append(f.getvalue())
    datei.write_bytes(pickle.dumps((s.boegen, bilder)))
    return s.boegen, bilder


def packe(kopf, bilder):
    text = json.dumps(dict(kopf, pictures=[len(b) for b in bilder]), separators=(",", ":"), ensure_ascii=False).encode()
    return struct.pack("<I", len(text)) + text + b"".join(bilder)


def raeume(id, karten, ordner):
    """Schreibt raum/: je Karte eine Datei, dazu eine je Monat und eine fürs Deck mit dem, was mehrere brauchen"""
    modul, lager = importlib.import_module(id), ordner / "lager"
    (ordner / "raum").mkdir(parents=True, exist_ok=True)
    lager.mkdir(exist_ok=True)
    alle = {k: modul.karte(*k) for k in KARTEN}
    monate = Counter(t for m in REIHE for t in {t for a in REIHE[m] for t in alle[m, a]["teile"]})
    mal = {m: Counter(t for a in REIHE[m] for t in alle[m, a]["teile"]) for m in REIHE}
    teile = list(dict.fromkeys(t for k in karten for t in alle[k]["teile"]))
    with ProcessPoolExecutor(7) as p:
        fertig = dict(zip(teile, p.map(zeichne, teile, [str(lager)] * len(teile))))
    dateien, wo = {}, {}
    for (m, a) in karten:
        for t in alle[m, a]["teile"]:
            d = "deck" if monate[t] > 1 else f"{m:02}" if mal[m][t] > 1 else NAME(m, a)
            if t not in wo:
                f = dateien.setdefault(d, [])
                wo[t] = (d, len(f))
                f += fertig[t][1]
    for (m, a) in karten:
        k, eigen = alle[m, a], NAME(m, a)
        namen, use, sheets = [eigen], [], []
        for t in k["teile"]:
            d, ab = wo[t]
            if d not in namen:
                namen.append(d)
            for b in fertig[t][0]:
                n = [namen.index(d), ab + b["m"][3]]
                if n not in use:
                    use.append(n)
                sheets.append({**{x: runde(y) for x, y in b.items()}, "m": runde(b["m"][:3]) + [use.index(n)]})
        assert len(sheets) <= 24, f"{eigen}: {len(sheets)} Bögen"
        kopf = dict(look=modul.LOOK, warm=runde(k["warm"]), night=runde(k["nacht"]), files=namen[1:], use=use, sheets=sheets)
        if k.get("ringe"):
            kopf["ring"] = runde(k["ringe"])
        dateien[eigen] = packe(kopf, dateien.get(eigen, []))
        print(eigen, len(sheets), "Bögen,", len(use), "Bilder,", len(dateien[eigen]) // 1024, "KiB", flush=True)
    for d, inhalt in dateien.items():
        (ordner / "raum" / f"{d}.bin").write_bytes(inhalt if isinstance(inhalt, bytes) else packe({}, inhalt))
    print("zusammen", round(sum(f.stat().st_size for f in (ordner / "raum").glob("*.bin")) / 2 ** 20, 1), "MiB", flush=True)


SEITE = """<!doctype html><script type="module">
import { openRoom } from "/js/room.js";
let gl, board = document.createElement("canvas");
window.male = async (ordner, karte, w, h, neigungen) => {
  if (!gl) { gl = board.getContext("webgl2", { alpha: true, antialias: false, depth: false, preserveDrawingBuffer: true }); if (!gl) throw new Error("kein WebGL");
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); }
  board.width = w * 2; board.height = h * 2;
  const room = openRoom(gl, ordner, karte, 960);
  while (!room.ready) { if (room.failed) throw new Error(karte + " geht nicht"); await new Promise((r) => setTimeout(r, 5)); }
  const aus = [];
  for (const [x, y] of neigungen) {
    gl.viewport(0, 0, w * 2, h * 2);
    room.draw(w * 2, h * 2, x, y);
    const c = Object.assign(document.createElement("canvas"), { width: w, height: h }), g = c.getContext("2d");
    g.imageSmoothingQuality = "high"; g.drawImage(board, 0, 0, w, h);
    aus.push(c.toDataURL("image/png"));
  }
  room.close();
  return aus;
};
window.da = true;
</script>"""


def male(ordner, namen, w, h, neigungen=((0, 0),)):
    """Malt Karten mit js/room.js, doppelt so groß und dann verkleinert; liefert je Karte die Bilder für jede Neigung (rx, ry)"""
    import base64
    from playwright.sync_api import sync_playwright

    class Diener(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, p):
            p = p.split("?")[0]
            return str(ordner / p[7:]) if p.startswith("/karte/") else str(WURZEL / p[1:])

        def do_GET(self):
            if self.path == "/seite":
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                return self.wfile.write(SEITE.encode())
            super().do_GET()

        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Diener)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=gl", "--enable-gpu", "--ignore-gpu-blocklist", "--disable-frame-rate-limit", "--disable-gpu-vsync"])
        s = b.new_page()
        s.on("console", lambda m: print("Browser:", m.text))
        s.on("pageerror", lambda e: print("Browser:", e))
        s.goto(f"http://127.0.0.1:{server.server_port}/seite")
        s.wait_for_function("window.da")
        for n in namen:
            yield n, [Image.open(io.BytesIO(base64.b64decode(q.split(",")[1]))).convert("RGB") for q in s.evaluate("(a) => male(...a)", ["/karte/raum/", n, w, h, [list(x) for x in neigungen]])]
        b.close()
    server.shutdown()


def bilder(id, karten, ordner):
    from ausgabe import _streifen
    (ordner / "klein").mkdir(exist_ok=True)
    def sichern(n, i):
        i.save(ordner / f"{n}.webp", "WEBP", quality=84, method=6)
        i.resize((400, 656), Image.LANCZOS).save(ordner / "klein" / f"{n}.webp", "WEBP", quality=86, method=6)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as p:
        for n, (i,) in male(ordner, [NAME(*k) for k in karten], 976, 1600):
            p.submit(sichern, n, i)
    if len(karten) == len(KARTEN):
        for art, ziel in (("hikari", "lichter"), ("tane", "tane")):
            _streifen(ordner, [NAME(*k) for k in sorted(KARTEN) if k[1] == art], ziel)


def schau(karten, ordner, b=420, neigungen=((0, 0), (0, -13), (0, 13), (11, 0), (-11, 0)), je=None):
    h = round(b * 1600 / 976)
    zeilen = [i for _, i in male(ordner, [NAME(*k) for k in karten], b, h, neigungen)]
    if len(neigungen) == 1:  # nur gerade: mehrere Karten in eine Zeile
        je = je or 4
        flach = [z[0] for z in zeilen]
        zeilen = [flach[i:i + je] for i in range(0, len(flach), je)]
    aus = Image.new("RGB", (max(map(len, zeilen)) * (b + 8) + 8, len(zeilen) * (h + 8) + 8), "#1c4a38")
    for y, z in enumerate(zeilen):
        for x, i in enumerate(z):
            aus.paste(i, (8 + x * (b + 8), 8 + y * (h + 8)))
    aus.save(ordner / "schau.png")
    print(ordner / "schau.png", aus.size)


if __name__ == "__main__":
    was = [a for a in sys.argv[1:] if not a.startswith("--")]
    flaggen = {a.split("=")[0]: a.partition("=")[2] for a in sys.argv[1:] if a.startswith("--")}
    ordner, id, wahl = pathlib.Path(was[0]), was[1], was[2:]
    ordner.mkdir(parents=True, exist_ok=True)
    karten = [k for k in KARTEN if not wahl or any(NAME(*k).startswith(w) for w in wahl)]
    raeume(id, karten, ordner)
    if "--schau" in flaggen:
        schau(karten, ordner)
    elif "--gerade" in flaggen:
        schau(karten, ordner, int(flaggen["--gerade"] or 420), ((0, 0),))
    else:
        bilder(id, karten, ordner)
