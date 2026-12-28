"""Werkzeug für die Kartendesigns „Bühne“, „Goldwolken“ und „Laterne“: ein Bogen Papier, der in einer bestimmten Tiefe im Guckkasten steht.

Gezeichnet wird so, wie man die Karte ungeneigt sieht, in den Maßen der anderen Kartendesigns (976 × 1600). Tiefer im Raum wirkt alles kleiner, darum
wird jeder Bogen um weit(d) vergrößert in den Kasten gestellt: Ungeneigt sitzt dann alles genau dort, wo es gezeichnet wurde. Tiefen sind in
Kartenbreiten. Braucht numpy, scipy, pillow und pycairo.
"""
import math
import pathlib
import sys
from collections import namedtuple
from contextlib import contextmanager

import cairo
import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "kartendesigns"))
from natur import *  # noqa: Formen der Pflanzen und Tiere

W, H, AUGE = 976, 1600, 2.7  # AUGE: Abstand des Auges in Kartenbreiten wie in js/foil-glsl.js
weit = lambda d: 1 + d / AUGE


def hexf(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def ton(a, b, t):
    c = hexf(a) * (1 - t) + hexf(b) * t
    return "#%02x%02x%02x" % tuple(int(round(float(v) * 255)) for v in c)


def rauschen(w, h, stufe, seed=0, sx=1., sy=1., okt=1):
    r, aus, amp, ges = np.random.default_rng(seed), 0, 1, 0
    for o in range(okt):
        k = stufe / 2 ** o
        a = r.random((int(h / (k * sy)) + 4, int(w / (k * sx)) + 4)).astype(np.float32)
        z = np.asarray(Image.fromarray(a).resize((math.ceil(a.shape[1] * k * sx), math.ceil(a.shape[0] * k * sy)), Image.BICUBIC))
        aus = aus + amp * z[-h:, -w:]
        ges += amp
        amp *= .5
    return aus / ges


glatt = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Bogen:
    """Ausschnitt x0, y0 bis x1, y1 der Karte in der Tiefe d"""

    def __init__(self, d, x0, y0, x1, y1, k=None):
        self.d, self.kasten = d, (x0, y0, x1, y1)
        self.k = k = k or min(1.7, 1700 / max(x1 - x0, (y1 - y0) * .62))
        self.w, self.h = math.ceil((x1 - x0) * k), math.ceil((y1 - y0) * k)
        self.neu()

    def neu(self):
        self.f = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.w, self.h)
        self.c = c = cairo.Context(self.f)
        c.set_antialias(cairo.ANTIALIAS_BEST)
        c.scale(self.k, self.k)
        c.translate(-self.kasten[0], -self.kasten[1])
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)

    # ------------------------------------------------ Zeichnen
    def pfad(self, p, zu=True):
        p = np.asarray(p, float)
        self.c.new_path()
        self.c.move_to(*p[0])
        for q in p[1:]:
            self.c.line_to(*q)
        if zu:
            self.c.close_path()

    def farbe(self, c, a=1., p=None, ri=90):
        """c: eine Farbe oder mehrere, dann verlaufen sie quer über die Form p in Richtung ri"""
        if isinstance(c, str):
            return self.c.set_source_rgba(*map(float, hexf(c)), a)
        u = np.array([math.cos(math.radians(ri)), math.sin(math.radians(ri))])
        t = np.asarray(p) @ u
        m = np.asarray(p).mean(0)
        g = cairo.LinearGradient(*(m + u * (t.min() - m @ u)), *(m + u * (t.max() - m @ u)))
        for i, q in enumerate(c):
            q = q if isinstance(q, tuple) else (i / (len(c) - 1), q)
            g.add_color_stop_rgba(q[0], *map(float, hexf(q[1])), q[2] if len(q) > 2 else a)
        self.c.set_source(g)

    def fl(self, p, c, a=1., ri=90, linie=None, b=4.5):
        self.pfad(p)
        self.farbe(c, a, p, ri)
        self.c.fill()
        if linie:
            self.lin(p, b, linie, zu=True)

    def lin(self, p, b, c, a=1., zu=False):
        self.pfad(p, zu)
        self.farbe(c, a, p)
        self.c.set_line_width(b)
        self.c.stroke()

    def zug(self, p, b, c, a=1., n=12):
        """Strich, der an- und abschwillt; b: Breiten an den Stützpunkten"""
        self.fl(rohr(p, b, n, rund=True), c, a)

    @contextmanager
    def nur(self, p):
        self.c.save()
        self.pfad(p)
        self.c.clip()
        yield
        self.c.restore()

    # ------------------------------------------------ Als Feld aus Zahlen: Farbe nicht mit der Deckkraft multipliziert
    def feld(self):
        self.f.flush()
        z = np.ndarray((self.h, self.w, 4), np.uint8, self.f.get_data(), strides=(self.f.get_stride(), 4, 1)).astype(np.float32) / 255
        a = z[..., 3:]
        return np.concatenate([z[..., 2::-1] / np.maximum(a, 1e-3), a], 2)

    def lege(self, z):
        z = np.clip(z, 0, 1)
        q = (np.concatenate([z[..., 2::-1] * z[..., 3:], z[..., 3:]], 2) * 255 + .5).astype(np.uint8)
        self.f.flush()
        np.ndarray((self.h, self.w, 4), np.uint8, self.f.get_data(), strides=(self.f.get_stride(), 4, 1))[:] = q
        self.f.mark_dirty()

    def ort(self):
        """x und y jedes Bildpunkts in den Maßen der Karte"""
        y, x = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        return x / self.k + self.kasten[0], y / self.k + self.kasten[1]

    def saum(self, b, c):
        """Wie mit der Schere ausgeschnitten: rundum bleibt ein Rand Papier stehen, enge Buchten bleiben zu"""
        z = self.feld()
        a = z[..., 3]
        r = b * self.k
        weg = nd.distance_transform_edt(a < .5)
        m = np.clip(r - weg + .5, 0, 1)
        m = np.clip((nd.gaussian_filter(m, r * .35) - .5) * r * .9 + .5, 0, 1)
        m = np.maximum(m, a)
        z[..., :3] = z[..., :3] * a[..., None] + hexf(c) * (1 - a[..., None])
        z[..., 3] = m
        self.lege(z)

    def korn(self, staerke=1., seed=1, holz=0.):
        """Papierfasern, dazu auf Wunsch die Maserung des Druckstocks"""
        z = self.feld()
        n = rauschen(self.w, self.h, 3.2 * self.k, seed, okt=2) - .5
        f = rauschen(self.w, self.h, 7 * self.k, seed + 1, sx=5, sy=.35) - .5
        m = 1 + staerke * (.075 * n + .05 * f)
        if holz:
            x, y = self.ort()
            v = rauschen(self.w, self.h, 230 * self.k, seed + 2, sx=2.4, sy=.8, okt=2)
            m = m + holz * .055 * np.sin(v * 95 + y * .02) * (.4 + rauschen(self.w, self.h, 90 * self.k, seed + 3))
        z[..., :3] = np.clip(z[..., :3] * m[..., None], 0, 1)
        self.lege(z)

    def bild(self, fein=1., rand=6):
        """Das fertige Bild, auf das zugeschnitten, was darauf ist, und der Ausschnitt (0 bis 1); fein: Bildpunkte je Maß der Karte"""
        z = self.feld()
        voll = z[..., 3] > .012
        # Schmale Reste von Blättern, die eine Wand abschneidet
        teile, n = nd.label(voll)
        am_rand = set(np.unique(teile[:, 0])) | set(np.unique(teile[:, -1]))
        for i, ort in enumerate(nd.find_objects(teile), 1):
            if n > 1 and i in am_rand and ort[1].stop - ort[1].start < 16 * self.k:
                z[ort][teile[ort] == i] = 0
                voll[ort][teile[ort] == i] = False
        ys, xs = np.nonzero(voll.any(1))[0], np.nonzero(voll.any(0))[0]
        r = int(rand * self.k)
        y0, y1, x0, x1 = max(ys[0] - r, 0), min(ys[-1] + r + 1, self.h), max(xs[0] - r, 0), min(xs[-1] + r + 1, self.w)
        z = z[y0:y1, x0:x1]
        f = min(fein / self.k, 1, 1000 / z.shape[1], 1640 / z.shape[0])
        gross = max(8, round(z.shape[1] * f)), max(8, round(z.shape[0] * f))
        z = np.concatenate([z[..., :3] * z[..., 3:], z[..., 3:]], 2)
        k = [np.asarray(Image.fromarray(z[..., i]).resize(gross, Image.LANCZOS)) for i in range(4)]
        a = np.clip(k[3], 0, 1)
        rgb = np.clip(np.stack(k[:3], 2) / np.maximum(a, 1e-3)[..., None], 0, 1)
        # Wo nichts ist, die Farbe vom nächsten Rand: Sonst zieht die Kompression dunkle Säume herein
        leer = a < .02
        if leer.any() and not leer.all():
            i = nd.distance_transform_edt(leer, return_distances=False, return_indices=True)
            rgb = rgb[i[0], i[1]]
        aus = np.dstack([rgb, a]) if (a < .995).any() else rgb
        return Image.fromarray((aus * 255 + .5).astype(np.uint8)), (x0 / self.w, y0 / self.h, x1 / self.w, y1 / self.h)

    # ------------------------------------------------ Im Kasten: Mitte und die beiden Kanten als Vektoren, y nach unten, z zum Auge
    def platz(self):
        x0, y0, x1, y1 = self.kasten
        s = weit(self.d) / W
        return [((x0 + x1) / 2 - W / 2) * s, ((y0 + y1) / 2 - H / 2) * s, -self.d], [(x1 - x0) * s, 0, 0], [0, (y1 - y0) * s, 0]


class Szene:
    """Sammelt die Bögen eines Teils von vorn nach hinten"""

    def __init__(self):
        self.boegen, self.bilder = [], []

    def dazu(self, b, platz=None, art=0, dick=0., wirft=1., bild=None, gelenk=None, licht=0., fein=1., guete=82, ganz=False):
        """b: Bogen oder None, dann zeigt er das Bild Nummer bild noch einmal · platz: statt gerade in der Tiefe d · art, licht: s. M und E in js/room-glsl.js ·
        gelenk: [Punkt, Achse, Ausschlag in Grad, Tempo, Verzug], um die der Bogen langsam hin und her schwingt · ganz: nicht zuschneiden"""
        if bild is None:
            bild = len(self.bilder)
            i, teil = b.bild(fein, 1e9 if ganz else 6)
            self.bilder.append((i, guete, teil))
        x0, y0, x1, y1 = self.bilder[bild][2]
        p, u, v = (np.array(q, float) for q in platz or b.platz())
        p, u, v = p + u * ((x0 + x1) / 2 - .5) + v * ((y0 + y1) / 2 - .5), u * (x1 - x0), v * (y1 - y0)
        g = gelenk and dict(g=[list(gelenk[0]), list(gelenk[1]), list(gelenk[2:])])
        self.boegen.append(dict(p=p.tolist(), u=u.tolist(), v=v.tolist(), m=[dick, art, wirft, bild], **(dict(e=licht) if licht else {}), **(g or {})))
        return bild


Auftrag = namedtuple("Auftrag", "modul name werte")


def teil(f):
    """Macht aus f(s, …) ein Teil: Der Aufruf ohne s zeichnet noch nichts, sondern merkt es nur vor. Gleiche Teile mit gleichen Werten entstehen so nur einmal"""
    def vormerken(*werte):
        return Auftrag(f.__module__, f.__name__, werte)
    vormerken.zeichnen = f
    vormerken.__name__, vormerken.__module__ = f.__name__, f.__module__
    return vormerken


def drehen(p, u, v, um, achse, grad):
    """Dreht einen Bogen im Raum: um den Punkt um, um eine der Achsen 0, 1, 2"""
    a = math.radians(grad)
    c, s = math.cos(a), math.sin(a)
    i, j = [(1, 2), (2, 0), (0, 1)][achse]
    m = np.eye(3)
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m @ (np.array(p) - um) + um, m @ np.array(u), m @ np.array(v)


# ------------------------------------------------ Von Hand geschnitten, für alle drei Designs
def zittern(p, seed, st=1.1):
    """Von Hand geschnitten: Linien sind nie ganz glatt"""
    p = np.asarray(p, float)
    r = np.random.default_rng(seed)
    n = nd.gaussian_filter1d(r.normal(size=(len(p), 2)), 3, axis=0, mode="wrap") * 3.4 * st
    return p + n


HOLZ = ["#a06f47", "#8a5a3a", "#5a3829"]


def geaest(b, aeste, farbe=HOLZ, rinde="#1b1820", fuss=True, linie=4.8):
    """Stamm und Äste [(Punkte, Breiten)] in einem Stück: erst alle Umrisse, darüber alle Flächen, so sieht man keine Ansätze. fuss: Der erste steht mit
    Wurzeln am Boden"""
    formen = []
    for i, (p, w) in enumerate(aeste):
        f = zittern(rohr(p, w, 16, rund=True), i + len(p), 2.2 if max(w) > 34 else 1)
        if i == 0 and fuss:
            (x, y), k = p[0], w[0]
            f = [f, spline([(x - k * 1.02, y + 3), (x - k * .74, y - k * .16), (x - k * .47, y - k * .62), (x - k * .30, y - k * 1.2), (x + k * .30, y - k * 1.2), (x + k * .46, y - k * .58), (x + k * .78, y - k * .15), (x + k * 1.06, y + 3)], 10)]
        else:
            f = [f]
        formen += [(q, max(w)) for q in f]
    for f, w in formen:
        b.lin(f, linie * 2 if w > 34 else linie * 1.5, rinde, zu=True)
    alles = np.concatenate([f for f, _ in formen])
    for f, w in formen:  # die Farbe verläuft über den ganzen Baum, nicht über jeden Ast für sich
        b.pfad(f)
        b.farbe(list(farbe), 1, alles, 78)
        b.c.fill()
    r = np.random.default_rng(len(aeste))
    for p, w in aeste:
        if max(w) < 34:
            continue
        c = spline(p, 26)
        for i in range(8, len(c) - 4, 5):
            k = np.interp(i / len(c) * (len(w) - 1), range(len(w)), w)
            if k < 26:
                continue
            for s in (-.24, .10, .32):  # Borke wie Schuppen
                q = c[i] + [s * k + r.uniform(-6, 6), r.uniform(-6, 6)]
                a = np.linspace(.2, math.pi - .2, 9)
                b.lin(np.stack([q[0] + k * .15 * np.cos(a), q[1] + k * .13 * np.sin(a)], 1), 2.2, rinde, .62, False)
