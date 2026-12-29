"""Werkzeug für die flächigen Panoramen (strich, plakat, nebel, rinpa): Kurven rechnen, zwölf Bilder zu je vier Karten ausgeben, Probebogen.

Formen gehören nicht hierher: Jedes dieser Designs zeichnet seine Pflanzen und Tiere selbst, sonst sehen sie bald alle gleich aus.
Gezeichnet wird immer das ganze Bild eines Monats (3904 × 1600), die Karten sind Ausschnitte davon in der Reihenfolge REIHE.
"""
import io, math, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from ausgabe import H, W, schreibe, teile

B = 4 * W
# so liegen die Karten auch in der Sammlung
REIHE = {m: ("tane", "tanzaku", "kasu-1", "kasu-2") for m in (2, 4, 5, 6, 7, 9, 10)}
REIHE |= {m: ("hikari", "tanzaku", "kasu-1", "kasu-2") for m in (1, 3)}
REIHE |= {8: ("hikari", "tane", "kasu-1", "kasu-2"), 11: ("hikari", "tane", "tanzaku", "kasu"), 12: ("hikari", "kasu-1", "kasu-2", "kasu-3")}


# ---------------------------------------------------------------- Kurven, immer als Folge von Punkten
def spline(p, n=24, zu=False):
    """Weiche Kurve durch alle Punkte (Catmull-Rom, zentripetal)"""
    p = np.array(p, float)
    q = np.concatenate([p[-1:], p, p[:2]]) if zu else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    aus = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        t0 = 0; t1 = t0 + math.dist(a, b) ** .5 + 1e-6; t2 = t1 + math.dist(b, c) ** .5 + 1e-6; t3 = t2 + math.dist(c, d) ** .5 + 1e-6
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        aus.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    aus = np.concatenate(aus)
    return aus if zu else np.concatenate([aus, p[-1:]])


def bogen(a, b, hoch, n=26):
    """Kreisbogen von a nach b, der sich um hoch wölbt; geht es nach rechts, wölbt er sich nach oben"""
    a, b = np.array(a, float), np.array(b, float)
    s = math.dist(a, b)
    r = (s * s / 4 + hoch * hoch) / (2 * abs(hoch))
    u = (b - a) / s
    no = np.array([u[1], -u[0]]) * np.sign(hoch)
    m = (a + b) / 2 + no * (abs(hoch) - r)
    w = 2 * math.asin(min(1, s / 2 / r))
    if abs(hoch) > s / 2:
        w = math.tau - w
    t = np.linspace(-w / 2, w / 2, n)
    return m + r * (np.cos(t)[:, None] * no + np.sin(t)[:, None] * u)


def senkrecht(p):
    d = np.gradient(np.asarray(p, float), axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    return np.stack([-d[:, 1], d[:, 0]], 1)


def rohr(p, b):
    """Umriss eines Striches um die Linie p; b: Breiten, gleichmäßig über die Länge verteilt"""
    p = np.array(p, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = np.interp(s / (s[-1] or 1), np.linspace(0, 1, len(b)), b)[:, None] / 2
    n = senkrecht(p)
    return np.concatenate([p + n * k, (p - n * k)[::-1]])


def leg(p, x, y, g=1., dreh=0., spiegel=False):
    """Punkte vergrößern, spiegeln, drehen (Grad, im Uhrzeigersinn) und nach x, y setzen"""
    p = np.array(p, float) * g
    if spiegel:
        p = p * [-1, 1]
    c, s = math.cos(math.radians(dreh)), math.sin(math.radians(dreh))
    return p @ np.array([[c, s], [-s, c]]) + [x, y]


def pol(r, w, x=0, y=0):
    """Punkt im Abstand r in Richtung w (Grad, 0 rechts, 90 unten)"""
    return x + r * math.cos(math.radians(w)), y + r * math.sin(math.radians(w))


def rund(x, y, r, n=72, platt=1.):
    t = np.linspace(0, math.tau, n, endpoint=False)
    return np.stack([x + r * np.cos(t), y + r * platt * np.sin(t)], 1)


# ---------------------------------------------------------------- Zeichenblatt für flache Farben
class Blatt:
    """Sammelt Formen als SVG; bild(i) malt daraus die Karte i"""

    def __init__(self, grund):
        self.grund, self.t, self.n = grund, [], 0

    def __iadd__(self, s):
        self.t.append(s)
        return self

    @staticmethod
    def d(p, zu):
        return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p) + ("Z" if zu else "")

    def flaeche(self, p, f, extra=""):
        self.t.append(f'<path d="{self.d(p, True)}" fill="{f}" {extra}/>')

    def zug(self, p, f, b, extra=""):
        self.t.append(f'<path d="{self.d(p, False)}" fill="none" stroke="{f}" stroke-width="{b}" stroke-linecap="round" stroke-linejoin="round" {extra}/>')

    def kreis(self, x, y, r, f, extra=""):
        self.t.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{f}" {extra}/>')

    def rechteck(self, x, y, b, h, f, extra=""):
        self.t.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{b:.1f}" height="{h:.1f}" fill="{f}" {extra}/>')

    def ausschnitt(self, p):
        """Schneidet Formen aus: extra=blatt.ausschnitt(umriss) zeichnet nur innerhalb des Umrisses"""
        self.n += 1
        self.t.append(f'<clipPath id="a{self.n}"><path d="{self.d(p, True)}"/></clipPath>')
        return f'clip-path="url(#a{self.n})"'

    def svg(self, x=0, b=B):
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} 0 {b} {H}"><rect x="{x}" width="{b}" height="{H}" fill="{self.grund}"/>{"".join(self.t)}</svg>'

    def bild(self, i):
        import cairosvg
        png = cairosvg.svg2png(bytestring=self.svg(i * W, W).encode(), output_width=W, output_height=H)
        return Image.open(io.BytesIO(png)).convert("RGB")


# ---------------------------------------------------------------- Ausgabe
def _monat(auftrag):
    male, m = auftrag
    return m, [male(f"{m:02}-{a}").resize((244, 400), Image.LANCZOS) for a in REIHE[m]]


def probebogen(male, monate, ziel):
    """Je Monat das Gesamtbild und daneben die Karten so klein wie am Spieltisch"""
    sp = 2 if len(monate) > 3 else 1
    aus = Image.new("RGB", (sp * 1290 + 10, -(-len(monate) // sp) * 416 + 10), "#4c5a50")

    def karte(c, x, y, w):
        h = round(w * H / W)
        k = Image.new("L", (w * 4, h * 4)); ImageDraw.Draw(k).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), w * .2, fill=255)
        aus.paste(c.resize((w, h), Image.LANCZOS), (x, y), k.resize((w, h), Image.LANCZOS))
    with ProcessPoolExecutor(6) as p:
        for n, (m, k) in enumerate(p.map(_monat, [(male, m) for m in monate])):
            x, y = 10 + n % sp * 1290, 10 + n // sp * 416
            for i, c in enumerate(k):
                karte(c, x + i * 248, y, 244)
                karte(c, x + 1002 + i % 2 * 64, y + 20 + i // 2 * 108, 58)
                karte(c, x + 1140 + i % 2 * 44, y + 20 + i // 2 * 74, 38)
    aus.save(ziel)


def los(id, male, quellen, **mehr):
    """Aufruf von der Kommandozeile: ohne Angaben das ganze Deck nach vendor/, mit ORDNER [MONAT …] nur ein Probebogen dorthin"""
    if len(sys.argv) < 2:
        return schreibe(id, male, quellen, **mehr)
    ziel = pathlib.Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    probebogen(male, [int(a) for a in sys.argv[2:]] or list(range(1, 13)), ziel / f"{id}.png")
