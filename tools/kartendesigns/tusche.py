"""Kartendesign „Tusche“: wenige Pinselstriche auf handgeschöpftem Papier, wie in der Tuschmalerei (Sumi-e).

    python tools/kartendesigns/tusche.py                 schreibt vendor/cards-tusche
    python tools/kartendesigns/tusche.py ORDNER [MONAT …]  zeichnet zur Probe nur einen Bogen dorthin

Die vier Karten eines Monats sind ein einziges Bild: Ein Ast, ein Ufer oder ein Zaun läuft in der Reihenfolge der Sammlung (REIHE in linien.py)
durch alle hindurch. Jede Karte muss trotzdem für sich allein stimmen, was ihren Wert zeigt, steht ganz auf ihr.

Es gibt nur schwarze Tusche, Zinnoberrot und ein wenig Indigo. Jeder Strich besteht aus vielen einzelnen Borsten, denen unterwegs die Tusche
ausgeht; Flächen sind Lavierungen, die am Rand dunkler auftrocknen. Was hell ist, ist das Papier: Der Körper des Kranichs ist nur eine Linie.
Unten steht auf jeder Karte ein rotes Siegel mit dem Namen des Motivs. Formen teils aus natur.py. Braucht numpy, scipy, pillow und die Schrift
Noto Serif CJK.
"""
import math
from functools import lru_cache
import werkstoff
from linien import B as BREIT, REIHE, los
from natur import *
from werkstoff import *

stil(kiku="spinne")

YY, XX = np.mgrid[0:H, 0:BREIT].astype(np.float32)
N1, N2 = rausch(46, 40, w=BREIT, okt=3) - .5, rausch(46, 41, w=BREIT, okt=3) - .5
KORN, WOLKE = rausch(5, 42, w=BREIT, okt=2), rausch(210, 63, w=BREIT, okt=4)
S = 2
K1 = W  # hier beginnt die zweite Karte, auf ihr hängt fast immer das Band


def kasten(p, rand):
    return werkstoff.kasten(p, rand, BREIT)


class Blatt:
    def __init__(self, seed=0):
        self.D, self.R, self.B = (np.zeros((H, BREIT), np.float32) for _ in range(3))
        self.r = np.random.default_rng(seed)
        self.seed = seed

    def leer(self, p, rand=0, weich=1.5):
        """Hier bleibt das Papier frei"""
        k = kasten(p, rand + 8)
        if not k:
            return
        m = maske_in(p, k)
        if rand:
            m = np.clip(rand + .5 - nd.distance_transform_edt(m < .5), 0, 1).astype(np.float32)
        m = nd.gaussian_filter(m, weich)
        for z in (self.D, self.R, self.B):
            z[k[1]:k[3], k[0]:k[2]] *= 1 - m

    def strich(self, p, w, ton=1., trocken=0., nass=1., farbe="D", borsten=None, ende=0., seed=0, rund=True, zu=False):
        """Ein Pinselstrich: p Stützpunkte, w Breiten; trocken: 0 satt bis 1 fast leer; ende: um so viel trockener am Schluss"""
        r = np.random.default_rng(int(abs(p[0][0] * 31 + p[0][1] * 7 + p[-1][0])) + seed)
        c = spline(p, 40, zu)
        k0 = kasten(c, max(w) / 2 + 14)
        l = laenge(c)
        if not k0 or l[-1] < 2:
            return
        x0, y0, x1, y1 = k0
        h, b = y1 - y0, x1 - x0
        m = max(int(l[-1] * S * 1.3), 8)
        s = np.linspace(0, l[-1], m)
        q = np.stack([np.interp(s, l, c[:, i]) for i in (0, 1)], 1)
        k = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(w)), w)
        k = nd.gaussian_filter1d(k, m * .02) * (1 + .10 * nd.gaussian_filter1d(r.normal(0, 1, m), max(m * .03, 3)) * 3)
        nq = senkrecht(q)
        n = borsten or int(max(w) * S * 1.6) + 4
        o = np.sort(r.uniform(-1, 1, n))
        u = np.linspace(0, 1, m)
        leer = nd.gaussian_filter(r.random((n, m)), (max(n * .018, .6), max(m * .05, 6)))
        leer = (leer - leer.min()) / (np.ptp(leer) + 1e-9)
        satt = nd.gaussian_filter1d(r.random(n), max(n * .03, 1))
        satt = .72 + .5 * (satt - satt.min()) / (np.ptp(satt) + 1e-9)
        tr = trocken + ende * u ** 1.6
        offen = np.clip((leer - tr[None] * (.62 + .55 * np.abs(o)[:, None])) * 9 + .5, 0, 1)
        if rund:  # Der Pinsel setzt mit der Spitze auf, also mit einer Rundung
            f = 1 - np.sqrt(1 - o ** 2)
            offen = offen * np.clip((s[None] - f[:, None] * k[0] / 2) / 2 + .5, 0, 1) * np.clip((l[-1] - s[None] - f[:, None] * k[-1] / 2) / 2 + .5, 0, 1)
        x = q[:, 0][None] + nq[:, 0][None] * k[None] / 2 * o[:, None] - x0
        y = q[:, 1][None] + nq[:, 1][None] * k[None] / 2 * o[:, None] - y0
        xi, yi = (x * S).astype(int), (y * S).astype(int)
        g = (x >= 0) & (xi < b * S) & (y >= 0) & (yi < h * S)
        F = np.bincount((yi[g] * b * S + xi[g]), (offen * satt[:, None])[g], h * S * b * S).reshape(h * S, b * S).astype(np.float32)
        F = 1 - np.exp(-nd.gaussian_filter(F, 1.25) * 5.5)
        F = F.reshape(h, S, b, S).mean((1, 3))
        a = (slice(y0, y1), slice(x0, x1))
        if nass > 0:
            v = 2.6 * nass
            F = nd.map_coordinates(F, [np.arange(h)[:, None] + N1[a] * v * 4, np.arange(b)[None] + N2[a] * v * 4], order=1, mode="nearest")
            F = .62 * F + .38 * nd.gaussian_filter(F, 2.2 * nass)
            F = F * (.86 + .24 * KORN[a]) + np.clip(F - nd.gaussian_filter(F, 5), 0, 1) * .35 * nass
        getattr(self, farbe)[a] += F * ton

    def fleck(self, p, ton, farbe="D", verlauf=None, rand=.5, wolke=.35, v=2.5, fuge=0):
        """Lavierung: Tusche mit viel Wasser, am Rand trocknet sie dunkler auf"""
        k = kasten(p, 26)
        if not k:
            return
        a = (slice(k[1], k[3]), slice(k[0], k[2]))
        m = maske_in(p, k)
        if fuge:
            m = np.clip(nd.distance_transform_edt(np.pad(m > .5, 1))[1:-1, 1:-1] - fuge + .5, 0, 1)
        h, b = m.shape
        F = nd.map_coordinates(nd.gaussian_filter(m.astype(np.float32), 1.3), [np.arange(h)[:, None] + N1[a] * v * 4, np.arange(b)[None] + N2[a] * v * 4], order=1, mode="nearest")
        kante = np.clip(F - nd.gaussian_filter(F, 7), 0, 1) * rand
        F = F * (1 - wolke + 2 * wolke * WOLKE[a]) * (.9 + .2 * KORN[a])
        if verlauf is not None:
            t = verlauf(XX[a], YY[a])
            F, kante = F * t, kante * (.4 + .6 * t)
        z = getattr(self, farbe)
        z[a] += (F + kante) * ton

    def fertig(self, siegel):
        """siegel: je Karte (Zeichen, x, y)"""
        r = np.random.default_rng(self.seed + 21)
        for _, x, y in siegel:
            self.leer(np.array([(x - 6, y - 6), (x + 92, y - 6), (x + 92, y + 92), (x - 6, y + 92)]), 0, 1)
        pap = np.ones((H, BREIT, 3), np.float32) * hexf("#f4eddd")
        pap = pap * (.955 + .05 * rausch(300, 80, w=BREIT, okt=3) + .028 * rausch(6, 81, w=BREIT))[..., None]
        fa = Image.new("L", (BREIT, H))
        d = ImageDraw.Draw(fa)
        for _ in range(2480):  # Fasern
            px, py, a = r.uniform(0, BREIT), r.uniform(0, H), r.uniform(0, math.tau)
            q = [(px, py)]
            for _ in range(r.integers(4, 13)):
                a += r.normal(0, .28)
                q.append((q[-1][0] + 7 * math.cos(a), q[-1][1] + 7 * math.sin(a)))
            d.line(q, fill=int(r.uniform(25, 110)), width=1)
        f = nd.gaussian_filter(np.asarray(fa, np.float32) / 255, .6)
        pap = pap * (1 - .13 * f)[..., None] + .02 * nd.shift(f, (1, 1))[..., None]
        b = pap * np.exp(-np.clip(self.D, 0, 4)[..., None] * np.array([1.52, 1.50, 1.40], np.float32))
        b = b * np.exp(-np.clip(self.R, 0, 1.7)[..., None] * np.array([.16, 1.75, 1.95], np.float32))
        b = b * np.exp(-np.clip(self.B, 0, 2)[..., None] * np.array([1.9, 1.15, .50], np.float32))
        fleckig = np.clip(.62 + 1.1 * rausch(9, 90, w=BREIT, okt=2), 0, 1)
        for zeichen, x, y in siegel:
            im = Image.new("L", (344, 344))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((6, 6, 338, 338), 34, fill=255)
            ft = schriftart(270)
            bb = d.textbbox((0, 0), zeichen, font=ft)
            d.text((172 - (bb[0] + bb[2]) / 2, 172 - (bb[1] + bb[3]) / 2), zeichen, font=ft, fill=0)
            a = (slice(y, y + 86), slice(x, x + 86))
            b[a] = misch(b[a], b[a] * hexf("#c42a1c"), np.asarray(im.resize((86, 86), Image.LANCZOS), np.float32) / 255 * fleckig[a])
        return bild(b)


# ---------------------------------------------------------------- Pinselschrift der Pflanzen und Tiere
def richt(p, ri, a, b):
    """Verlauf entlang der Wuchsrichtung: a am Grund, b an der Spitze"""
    u = np.array([math.cos(math.radians(ri)), math.sin(math.radians(ri))])
    t = p @ u
    lo, hi = t.min(), t.max() + 1e-6
    return lambda x, y: a + (b - a) * np.clip((x * u[0] + y * u[1] - lo) / (hi - lo), 0, 1)


def achse(t, n=6):
    """Aus einer Feder wird ein Strich: Mittellinie und Breiten"""
    p = gleich(np.concatenate([t.p, t.p[:1]]), 1.5)
    a = math.radians(t.ri)
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    s, q = p @ u, p @ v
    e = np.linspace(s.min(), s.max(), n)
    d = (e[1] - e[0]) * .5
    mitte, breit = [], []
    for z in e:
        g = q[np.abs(s - z) <= d + 1e-6]
        g = g if len(g) else q
        mitte.append(u * z + v * (g.min() + g.max()) / 2)
        breit.append(g.max() - g.min())
    breit[0] *= .6
    breit[-1] *= .4
    return np.array(mitte), breit


def male_teile(s, teile, plan):
    """plan: art → ("strich", Ton, trocken, ende, Farbe) | ("fleck", Ton, Farbe, Grund, Spitze, Fuge) | ("linie", Breite, Ton, Farbe) | ("leer",)"""
    for t in teile:
        q = plan.get(t.art)
        if not q:
            continue
        p = np.asarray(t.p, float)
        for q in (q if isinstance(q, list) else [q]):
            if q[0] == "leer":
                s.leer(p, *q[1:])
            elif t.breite or q[0] == "zug":
                z = p[:: max(1, len(p) // 8)]
                b, ton, farbe = (q[1], q[2], q[3] if len(q) > 3 else "D") if q[0] == "zug" else (t.breite, q[1], q[2])
                s.strich(np.concatenate([z, p[-1:]]) if len(p) > 8 else p, [b * .8, b, b * .5], ton, 0, .5, farbe)
            elif q[0] == "strich":
                m, b = achse(t)
                s.leer(rohr(m, [z + 5 for z in b], 6), 0, 1.0)
                s.strich(m, b, q[1], q[2], .5, q[4] if len(q) > 4 else "D", ende=q[3])
            elif q[0] == "fleck":
                s.fleck(p, q[1], q[2], richt(p, t.ri, q[3], q[4]) if len(q) > 3 else None, fuge=q[5] if len(q) > 5 else 0)
            elif q[0] == "linie":
                z = p[:: max(1, len(p) // 22)]
                s.strich(z, [q[1], q[1] * .55, q[1] * 1.1, q[1] * .7, q[1]], q[2], .08, .6, q[3] if len(q) > 3 else "D", zu=True, rund=False)


def aeste(s, *q, ton=1.05, trocken=.34):
    """Äste: raue Striche, an der Schattenseite noch einmal dunkler, dazu Tupfen von Moos"""
    for i, (p, w) in reversed(list(enumerate(q))):  # Der Stamm zuletzt, er verdeckt die Ansätze der Äste
        s.leer(rohr(p, w, 12, rund=True), 0, 1.2)
        s.strich(p, w, ton * .72, trocken, .6, ende=.18, seed=i)
        c = spline(p, 12)
        k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w)
        if max(w) > 22:
            n = senkrecht(c)
            z = (c + n * (k * .27)[:, None])[::8]
            s.strich(z, [max(v * .36, 3) for v in w], ton * .75, trocken * .9, .6, ende=.3, seed=i + 5)
            for j in range(3, len(c) - 4, max(len(c) // 5, 4)):
                e = c[j] - n[j] * k[j] * .52 * (1 if j % 2 else -1)
                s.fleck(kreis(*e, s.r.uniform(6, 10), 14, .8, j * 40), 1.0, wolke=.1)


def nadeln(s, x, y, rad, ton, n=30, von=150, bis=390, seed=0):
    r = np.random.default_rng(seed + int(x))
    for w in np.linspace(von, bis, n):
        a = math.radians(w + r.normal(0, 3))
        l, m = rad * r.uniform(.80, 1.06), r.uniform(-.06, .06)
        s.strich([(x + 3 * math.cos(a), y + 3 * math.sin(a)), (x + l * .55 * math.cos(a + m), y + l * .55 * math.sin(a + m)), (x + l * math.cos(a), y + l * math.sin(a))], [3.4, 3.6, 1.2], ton * r.uniform(.7, 1.2), 0, .35, borsten=7)
    s.fleck(kreis(x, y, 7, 14), min(ton, 1.1), wolke=.1)


def kiefer(s, hinten, vorn, *q):
    for i, z in enumerate(hinten):
        nadeln(s, *z, .36, seed=50 + i)
    aeste(s, *q)
    for i, z in enumerate(vorn):
        nadeln(s, *z, 1.15, 34, seed=i)


BLUETE = {
    "pflaume": {"pflaume": ("fleck", .95, "R", .75, 1.1, 1.5), "kern": ("fleck", .5, "R"), "staub": ("fleck", 1.2, "D"), "faden": ("zug", 2.2, .95), "knospe": ("fleck", 1.05, "R"), "kelch": ("fleck", 1.1, "D")},
    "kirsche": {"kirsche": ("fleck", .22, "R", 1.7, .72, 1.5), "herz": ("fleck", .6, "R"), "staub": ("fleck", 1.1, "R"), "faden": ("zug", 2, .9, "R"), "knospe": ("fleck", .62, "R"), "kelch": ("fleck", 1.0, "D")},
}


def bluehend(s, art, blueten, knospen, *q):
    alle = list(q)
    for x, y, *_ in blueten:
        z = zweig_zu((x, y), q, 15, 9)
        alle += [z] if z else []
    for x, y, r, w in knospen:
        z = zweig_zu((x - r * .5 * math.cos(math.radians(w)), y - r * .5 * math.sin(math.radians(w))), q, 13, 8)
        alle += [z] if z else []
    aeste(s, *alle)
    for x, y, r, w in knospen:
        t = knospe(x, y, r, w, art)
        s.leer(t[0].p, 1)
        male_teile(s, t, {**BLUETE[art], art: BLUETE[art]["knospe"]})
    for i, (x, y, r, *n) in enumerate(blueten):
        f = pflaumenbluete if art == "pflaume" else kirschbluete
        t = f(x, y, r, i * 31 % 72, neig(*n) if n else None)
        for z in t:
            if z.art == art:
                s.leer(z.p, 1)
        male_teile(s, t, BLUETE[art])


def blaetter(s, *q, ton=.9):
    """Einzelne Blätter, jedes ein Druck mit dem Pinsel: x, y, Richtung, Länge, Breite"""
    for i, (x, y, w, l, b) in enumerate(q):
        a = math.radians(w)
        s.strich([(x, y), (x + l * .5 * math.cos(a + .10), y + l * .5 * math.sin(a + .10)), (x + l * math.cos(a), y + l * math.sin(a))], [b * .25, b, b * .7, 2], ton, .08, .6, ende=.3, seed=i)


def glyzinien(s, ranke, trauben, laub_):
    aeste(s, *ranke)
    c = spline(ranke[0][0], 40)
    an = lambda x: c[int(np.argmin(np.abs(c[:, 0] - x)))]
    for x, w, l in laub_:
        a = an(x)
        e = a + l * np.array([math.cos(math.radians(w)), math.sin(math.radians(w))])
        m = (a + e) / 2 + [8, -6]
        s.strich([a, m, e], [5, 4, 3], .8, 0, .5)
        z = spline([a, m, e], 10)
        for j in range(4, len(z) - 1, 4):
            for v in (-1, 1):
                blaetter(s, (*z[j], w + v * 52, 78, 24), ton=.62)
        blaetter(s, (*e, w, 72, 24), ton=.62)
    for x, y, l, r in trauben:
        a = an(x)
        s.strich([a, ((a[0] + x) / 2 + 6, (a[1] + y) / 2), (x, y), (x + 4, y + l * .5), (x, y + l)], [5, 4, 4, 3, 2], .85, 0, .5)
        n = int(l / (r * .74))
        for i in range(n):
            t = i / (n - 1)
            k = r * (1.10 - .72 * t)
            q = y + l * t
            for v in (-1, 1):
                g = 90 - v * (58 - 30 * t)
                b0 = feder(x + v * 3, q - k * .2, g, k * 1.5, k * .95)
                s.leer(b0, 1)
                s.fleck(b0, .26 + .30 * t, "B", richt(b0, g, 1.5, .8), wolke=.15)
                b1 = feder(x + v * k * .30, q + k * .28, g - v * 6, k * .92, k * .52)
                s.fleck(b1, .72, "B", wolke=.15)


def irisbl(s, x, y, k, ton=1.):
    """Drei stehende Blütenblätter, hell, und drei hängende, satt"""
    P = lambda *q: [(x + a * k, y + b * k) for a, b in q]
    for q, w in ((((-8, -8), (-46, -70), (-62, -138)), (14, 56, 40, 8)), (((8, -8), (46, -70), (62, -138)), (14, 56, 40, 8)), (((0, -6), (3, -92), (0, -176)), (18, 66, 56, 8))):
        s.leer(rohr(P(*q), [z * k + 4 for z in w], 8), 0)
        s.strich(P(*q), [z * k for z in w], .42 * ton, .02, .8, "B")
    for q, w in ((((-12, 0), (-84, -18), (-150, 38), (-166, 116)), (16, 58, 82, 60, 12)), (((12, 0), (84, -18), (150, 38), (166, 116)), (16, 58, 82, 60, 12)), (((0, 6), (-3, 90), (2, 190)), (18, 78, 96, 66, 10))):
        s.leer(rohr(P(*q), [z * k + 5 for z in w], 8), 0)
        s.strich(P(*q), [z * k for z in w], 1.02 * ton, .04, .9, "B", ende=.18)
        s.strich(P(*q[1:]), [2 * k, 5 * k, 1], .55, 0, .5)


def halme(s, *q):
    """Lange Blätter der Iris, in einem Zug von unten"""
    for i, (x, y, x1, y1, b, t) in enumerate(q):
        s.strich([(x, y), (x + (x1 - x) * .25, y + (y1 - y) * .5), (x1, y1)], [b * .7, b, b * .8, 3], t, .14, .6, ende=.45, seed=i)


def wasser(s, *q):
    for i, (x, y, l) in enumerate(q):
        s.strich([(x, y), (x + l * .3, y - 9), (x + l * .62, y + 5), (x + l, y - 3)], [3, 13, 7, 3], .30, .32, .6, ende=.4, seed=i)


def rosen(s, *q):
    plan = {"rose0": ("fleck", .95, "R", 1.35, .62, 2), "rose1": ("fleck", 1.0, "R", 1.25, .62, 2), "rose2": ("fleck", .98, "R", 1.2, .7, 1.6), "rose3": ("fleck", .85, "R", 1.2, .8, 1.4), "staub": ("fleck", 1.2, "D"), "kern": ("fleck", .5, "D")}
    for i, (x, y, r, *n) in enumerate(q):
        for t in pfingstrose(x, y, r, i * 25 + 12, neig(*n) if n else None, 5 + i):
            if t.art.startswith("rose"):
                s.leer(t.p, 0, .8)
            male_teile(s, [t], plan)


def rosenblatt(s, *q, ton=.72):
    for x, y, w, l in q:
        t = rosenlaub(x, y, w, l)
        for z in t:
            if z.breite:
                s.strich(z.p[:: max(1, len(z.p) // 5)], [3.5, 3, 1.5], .75, 0, .4)
            else:
                s.leer(z.p, 0, .8)
                s.fleck(z.p, ton, "D", richt(np.asarray(z.p, float), w, 1.2, .62), wolke=.3)


def stiele(s, *q, b=13, ton=.8):
    for i, p in enumerate(q):
        s.strich(p, [b, b * .8, b * .7], ton, .16, .5, seed=i)


def kiku(s, *q):
    """Chrysanthemen: nur Umrisse, wie der Kranich"""
    for x, y, r, c in q:
        for t in chrysantheme(x, y, r, x % 25):
            p = np.asarray(t.p, float)
            if t.art.startswith("kiku"):
                s.leer(p, 0, .8)
                if c == "r":
                    s.fleck(p, .80, "R", richt(p, t.ri, 1.3, .75), wolke=.2, fuge=1.6)
                else:
                    s.strich(p[:: max(1, len(p) // 14)], [3.2, 4.6, 3.2, 4.2, 3.2], .85, 0, .4, zu=True, rund=False)
                    s.fleck(p, .10, "D", richt(p, t.ri, 1.6, .2))
            else:
                s.fleck(p, .95, "R" if c != "r" else "D", wolke=.1)


def kikublatt(s, *q, ton=.78):
    for x, y, w, l in q:
        for z in kikulaub(x, y, w, l):
            if z.breite:
                s.strich(z.p[:: max(1, len(z.p) // 5)], [3.5, 3, 1.5], .8, 0, .4)
            else:
                s.leer(z.p, 0, .8)
                s.fleck(z.p, ton, "D", richt(np.asarray(z.p, float), w, 1.15, .7))


def ahorn(s, *q):
    """Jede Spitze des Blattes ein Strich aus der Mitte"""
    for x, y, r, w, c, ton in q:
        lapp = [(g * v, l) for g, l in ((128, .40), (82, .70), (40, .92)) for v in (-1, 1)] + [(0, 1.0)]
        for g, l in lapp:
            a = math.radians(w + g)
            e = [(x + r * l * z * math.cos(a), y + r * l * z * math.sin(a)) for z in (.02, .4, .72, 1.)]
            b = [r * .10, r * .27 * l ** .5, r * .20 * l ** .5, 1.5]
            s.leer(rohr(e, [z * .9 for z in b], 6), 0, 1.0)
            s.strich(e, b, ton, .04, .7, c, ende=.12)
        for g, l in lapp:
            a = math.radians(w + g)
            s.strich([(x, y), (x + r * l * .7 * math.cos(a), y + r * l * .7 * math.sin(a))], [3, 1.4], .55, 0, .3)
        a = math.radians(w + 180)
        s.strich([(x, y), (x + r * .3 * math.cos(a + .1), y + r * .3 * math.sin(a + .1)), (x + r * .62 * math.cos(a - .1), y + r * .62 * math.sin(a - .1))], [4, 4, 3], .95, 0, .4)


def gras_(s, *q):
    """Susuki: Halm und überhängender Wedel"""
    for i, (x, y, h, n, v) in enumerate(q):
        c = spline([(x, y), (x + h * n * .28, y - h * .55), (x + h * n, y - h)], 20)
        s.strich(c[::8], [7, 6, 4, 3], .95, .05, .5, seed=i)
        l0 = h * .15 + 95
        o = gleich(c[-14:][::-1], 1)
        for j in range(15):  # Der Wedel fächert sich aus der Spitze auf und hängt über
            b = o[min(int(j * l0 * .035), len(o) - 1)]
            f = j / 14
            l = l0 * (1.12 - .35 * f) * s.r.uniform(.9, 1.08)
            u, z = math.radians(-58 + 62 * f), math.radians(38 + 42 * f)
            e = b + l * .38 * np.array([v * math.cos(u), math.sin(u)])
            g = e + l * .42 * np.array([v * math.cos((u + z) / 2), math.sin((u + z) / 2)])
            s.strich([b, e, g, g + l * .42 * np.array([v * math.cos(z), math.sin(z)])], [3, 8, 8, 1.5], .55, .14, .5, ende=.35, seed=i * 16 + j)
        for v2, l in ((-1, .34), (1, .42)):
            s.strich([(x, y), (x + v2 * h * .08, y - h * l * .7), (x + v2 * h * .26, y - h * l)], [5, 11, 1.5], .70, .15, .5, ende=.3, seed=i)


def ruten(s, *q):
    """Weidenruten"""
    for i, (x, y, l, n) in enumerate(q):
        c = spline([(x, y), (x + l * n * .3 + 6, y + l * .4), (x + l * n, y + l)], 30)
        s.strich(c[::10], [5, 4, 3, 1.5], .75, 0, .4, seed=i)
        m = max(int(l / 40), 3)
        for j in range(1, m + 1):
            b = c[min(int(j / m * (len(c) - 1)), len(c) - 1)]
            v = 1 if j % 2 else -1
            k = 62 - 22 * j / m
            blaetter(s, (*b, 90 - v * 26, k, 13), ton=.95 if (i + j) % 3 else .55)


def paulownie(s, blaetter_, rispen):
    for x, y, r, w in blaetter_:
        for t in paulownienblatt(x, y, r, w):
            if t.breite:
                s.strich(t.p[:: max(1, len(t.p) // 5)], [6, 4, 2], .75, 0, .5)
            else:
                s.leer(t.p, 2)
                s.fleck(t.p, .60, "D", richt(np.asarray(t.p, float), w, 1.35, .6), wolke=.5)
    for z in rispen:
        for t in rispe(*z):
            if not t.breite:
                s.leer(t.p, 1, .8)
            male_teile(s, [t], {"stiel": ("zug", 6, .9), "glocke": ("fleck", .60, "B", .7, 1.3), "glocke2": ("fleck", 1.1, "D"), "knospe": ("fleck", .85, "D"), "kelch": ("fleck", .9, "D")})


def band(s, x, y, dreh, farbe, gedicht=None, h=860, b=190):
    """Die Schleife ist ein einziger breiter Strich"""
    p = streifen(x, y, h, b, dreh)
    s.leer(p, 16, 2.5)
    a = math.radians(90 + dreh)
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    m = np.array([x, y], float)
    q = [m + u * h * t + v * b * z for t, z in ((-.5, .02), (-.25, -.10), (0, 0), (.25, .10), (.5, -.02))]
    s.strich(q, [b * .97, b, b * .96, b, b * .98], 1.0, .10, .8, {"rot": "R", "blau": "B"}[farbe], ende=.24, rund=False)
    s.strich(q, [b * .94] * 5, .26, 0, 1.6, {"rot": "R", "blau": "B"}[farbe], rund=False)
    if gedicht:
        for t in schrift(gedicht, x, y, h * .86, b * .78, dreh):
            s.fleck(t.p, 1.5, "D", wolke=.08, v=.7, rand=.2)


# ---------------------------------------------------------------- die zwölf Bilder. Karte i beginnt bei i * W
def januar(s):
    """Ein einziger Ast greift vom Stamm ganz rechts bis über den Kranich"""
    st = s.strich
    th = np.linspace(0, math.tau, 90, endpoint=False)
    s.fleck(np.stack([610 + (262 + 7 * np.sin(3 * th + 1)) * np.cos(th), 505 + (262 + 7 * np.sin(3 * th + 1)) * np.sin(th)], 1), .92, "R", wolke=.40, v=1.6)
    s.R *= 1 - .55 * np.clip((rausch(38, 71, w=BREIT, sx=6, sy=.35, okt=2) - .56) * 7, 0, 1) * np.clip((YY - 560) / 160, 0, 1)
    land(s, [(-60, 1560), (700, 1520), (1250, 1390), (1700, 1330), (2200, 1420), (2700, 1310), (3150, 1210), (3600, 1290), (3960, 1230)], .15, 300)
    land(s, [(-60, 1620), (1000, 1560), (1700, 1490), (2300, 1380), (2750, 1430), (3300, 1410), (3960, 1480)], .22, 260)
    dunst(s, (80, 900, 1416, 26, .26), (360, 1240, 1462, 14, .22))
    # Der Körper ist nur eine Linie, dahinter scheint die Sonne durch
    st([(448, 470), (452, 560), (500, 640), (600, 700), (704, 818)], [4, 9, 8, 12, 20], .66, .10, .8, ende=.3)
    st([(362, 660), (318, 740), (314, 838), (366, 936), (470, 992), (560, 1000)], [5, 14, 20, 16, 11, 4], .52, .10, 1., ende=.4)
    for i, q in enumerate((((425, 775), (530, 790), (640, 878)), ((410, 830), (520, 850), (618, 920)), ((415, 885), (510, 905), (586, 958)))):
        st(q, [3, 22, 3], .17, .15, 1.2, ende=.5, seed=i)
    for a, b, c in (((522, 1000), (534, 1190), (496, 1398)), ((596, 960), (626, 1168), (602, 1382))):
        st([a, ((a[0] + b[0]) / 2 + 3, (a[1] + b[1]) / 2), b], [10, 8, 13], 1.05, .06, .6, ende=.15)
        st([(b[0] - 1, b[1] + 9), ((b[0] + c[0]) / 2 + 2, (b[1] + c[1]) / 2), c], [12, 7, 9], 1.05, .06, .6, ende=.2)
        for dx, dy in ((-96, 16), (-52, 38), (62, 26)):
            st([c, (c[0] + dx * .5, c[1] + dy * .35), (c[0] + dx, c[1] + dy)], [9, 7, 2], 1., .05, .5, ende=.2)
    for i, (x, y, w, l, b, t) in enumerate(((700, 812, 52, 290, 46, 1.3), (690, 828, 64, 320, 52, 1.4), (674, 846, 76, 305, 54, 1.3), (652, 864, 88, 270, 50, 1.4), (628, 880, 100, 232, 44, 1.2), (606, 894, 112, 190, 36, 1.05))):
        a = math.radians(w)
        q = [(x, y), (x + l * .5 * math.cos(a) + 16, y + l * .5 * math.sin(a) - 8), (x + l * math.cos(a + .10), y + l * math.sin(a + .10))]
        s.leer(rohr(q, [b * .5 + 5, b + 5, b * .7 + 5, 8], 8), 0, 1)
        st(q, [b * .5, b, b * .75, 5], t, .10, .55, ende=.62, seed=i)
    st([(376, 318), (412, 385), (438, 470), (416, 560), (362, 655)], [44, 42, 44, 36, 6], 1.6, 0, .7, ende=.7)
    st([(356, 310), (380, 300), (404, 320)], [34, 54, 44], 1.6, 0, .9)
    st([(352, 306), (270, 330), (166, 352)], [15, 10, 2], 1.2, .03, .5, ende=.15)
    s.leer(kreis(364, 306, 5, 14), 0, .8)
    st([(358, 278), (384, 268), (408, 284)], [16, 26, 14], 1.3, 0, 1., "R")
    kiefer(s, [(560, 190, 112), (655, 120, 104), (770, 262, 108), (905, 66, 108), (1120, 40, 110), (1130, 560, 126), (1750, 60, 120), (2060, 130, 130), (1800, 560, 126), (2190, 660, 134), (2640, 360, 140), (2790, 860, 130), (3060, 420, 136), (3270, 340, 130), (3560, 190, 140), (3200, 930, 130), (3790, 700, 132)],
           [(610, 205, 108), (705, 170, 104), (826, 98, 104), (900, 270, 110), (1010, 90, 116), (1180, 190, 120), (1100, 420, 128), (1160, 680, 130), (1390, 80, 120), (1560, 120, 116), (1900, 150, 128), (1830, 400, 130), (1800, 700, 128), (2200, 240, 138), (2380, 320, 140), (2270, 520, 138), (2290, 820, 142), (2520, 420, 142), (2700, 700, 138), (2660, 990, 140), (2830, 430, 138),
            (3080, 560, 140), (3180, 800, 140), (3110, 1020, 138), (3400, 320, 150), (3640, 420, 146), (3480, 540, 140), (3700, 560, 140), (3760, 860, 138)],
           ([(3880, 1660), (3800, 1380), (3650, 1180), (3560, 960), (3580, 700), (3470, 480), (3400, 330)], [156, 124, 98, 78, 54, 34, 10]),
           ([(3565, 900), (3320, 690), (3000, 640), (2660, 540), (2300, 380), (1900, 250), (1500, 190), (1180, 220), (880, 160), (610, 206)], [74, 68, 62, 58, 52, 46, 40, 34, 24, 8]),
           ([(3580, 700), (3660, 560), (3680, 430)], [34, 22, 8]), ([(3590, 1040), (3700, 980), (3760, 870)], [32, 20, 8]), ([(3320, 690), (3220, 740), (3180, 800)], [26, 16, 8]), ([(3250, 680), (3190, 850), (3115, 1010)], [28, 18, 8]), ([(2760, 570), (2720, 760), (2665, 980)], [34, 22, 8]), ([(2380, 410), (2290, 600), (2290, 810)], [32, 22, 8]),
           ([(1960, 264), (1860, 420), (1802, 690)], [28, 18, 8]), ([(1240, 212), (1120, 400), (1158, 670)], [28, 18, 8]), ([(3000, 640), (3050, 590), (3080, 560)], [22, 14, 8]))
    band(s, K1 + 492, 860, 6, "rot", "akayoroshi")


def februar(s):
    """Der alte Stamm steht auf der dritten Karte; sein linker Ast trägt den Buschsänger, der rechte blüht"""
    land(s, [(-60, 1600), (900, 1560), (1700, 1540), (2300, 1500), (3000, 1550), (3960, 1500)], .12, 200)
    bluehend(s, "pflaume", [(250, 1310, 112), (720, 1340, 116), (806, 480, 108), (540, 1190, 88, 20, .85), (1100, 900, 108), (1120, 420, 112), (1090, 1180, 96, 20, .85), (1810, 1130, 110), (1828, 560, 112), (1786, 830, 92, 30, .85),
                            (2420, 900, 128), (2170, 760, 112), (2390, 470, 122), (2660, 660, 116), (2580, 1180, 120), (2090, 1120, 104, 20, .85), (2790, 1080, 96, 20, .85), (3080, 560, 120), (3260, 980, 122), (3390, 420, 116), (3640, 720, 124), (3580, 230, 108), (3330, 700, 96, 30, .85), (3800, 440, 104, 20, .85)],
             [(380, 1130, 30, -80), (690, 320, 32, -90), (866, 760, 30, 0), (130, 1130, 30, 190), (1080, 230, 32, -90), (1190, 640, 30, -20), (1890, 330, 32, -80), (1720, 690, 28, 190), (1560, 1540, 28, 90), (2330, 250, 32, -90), (2560, 440, 32, -50), (2040, 560, 30, 210), (2700, 1330, 30, 90), (3150, 350, 32, -90), (3250, 1210, 32, 90), (3660, 980, 32, 80), (3730, 190, 30, -50), (3050, 820, 30, 110)],
             ([(2420, 1670), (2300, 1420), (2340, 1180), (2270, 940), (2300, 700), (2390, 540), (2330, 290)], [170, 134, 104, 78, 54, 34, 9]),
             ([(2290, 1400), (2050, 1330), (1760, 1400), (1400, 1450), (1130, 1340), (960, 1216), (800, 1180), (620, 1060), (420, 1060), (200, 1180), (90, 1160)], [92, 84, 78, 72, 68, 64, 58, 48, 38, 26, 10]),
             ([(2330, 1160), (2560, 1060), (2860, 900), (3150, 700), (3430, 590), (3680, 420), (3940, 330)], [78, 68, 62, 54, 44, 32, 22]),
             ([(860, 1200), (850, 900), (780, 660), (700, 350)], [44, 32, 22, 9]), ([(1120, 1330), (1060, 1000), (1140, 700), (1085, 260)], [44, 32, 22, 9]), ([(1760, 1396), (1850, 1060), (1800, 740), (1880, 360)], [46, 34, 22, 9]), ([(2270, 940), (2130, 800), (2060, 590)], [36, 24, 8]), ([(2560, 1060), (2640, 820), (2570, 470)], [36, 22, 8]), ([(2620, 1040), (2660, 1190), (2695, 1300)], [26, 16, 8]), ([(3150, 700), (3240, 960), (3250, 1180)], [34, 24, 8]), ([(3060, 760), (3130, 560), (3152, 380)], [32, 20, 8]), ([(3500, 560), (3640, 730), (3660, 950)], [30, 20, 8]), ([(3560, 510), (3570, 330), (3720, 210)], [28, 18, 8]))
    grasmueckenbild(s, 96, 466, 1.42)
    band(s, K1 + 500, 790, -6, "rot", "akayoroshi")


def maerz(s):
    """Der Kirschast kommt von links und neigt sich über den Vorhang hinweg bis an den rechten Rand"""
    st = s.strich
    land(s, [(-60, 1500), (900, 1480), (1500, 1400), (2000, 1290), (2500, 1360), (3000, 1260), (3500, 1330), (3960, 1420)], .12, 300)
    land(s, [(-60, 1560), (1100, 1540), (1800, 1460), (2400, 1470), (2900, 1400), (3400, 1450), (3960, 1500)], .18, 240)
    bluehend(s, "kirsche", [(210, 230, 116), (470, 186, 112), (740, 230, 118), (340, 460, 118), (620, 470, 122), (850, 500, 104), (140, 520, 100), (1140, 190, 112), (1100, 560, 108), (1130, 880, 112), (1390, 130, 104), (1660, 160, 108), (1830, 330, 112), (1800, 700, 112), (1840, 1010, 104, 10, .85),
                            (2110, 280, 124), (2330, 470, 128), (2130, 640, 116), (2560, 560, 122), (2250, 900, 120), (2600, 900, 124), (2800, 700, 110, 20, .85), (2480, 1150, 108, 20, .85), (3060, 760, 122), (3260, 960, 126), (3080, 1060, 112), (3480, 790, 118), (3560, 1120, 120), (3760, 1000, 112, 20, .85), (3330, 640, 100, 20, .85)],
             [(480, 640, 30, 90), (760, 680, 30, 80), (230, 680, 30, 100), (1060, 720, 28, 190), (1130, 1120, 30, 90), (1520, 300, 28, 90), (1830, 1210, 30, 90), (1760, 500, 28, 200), (2050, 480, 30, 160), (2260, 1110, 30, 90), (2420, 290, 30, -60), (2700, 440, 30, -50), (2640, 1090, 30, 80), (3000, 560, 30, -80), (3100, 1260, 30, 90), (3620, 690, 30, -40), (3600, 1310, 30, 90), (3830, 1240, 30, 70)],
             ([(-40, 430), (200, 356), (460, 350), (720, 372), (1000, 320), (1350, 200), (1700, 230), (2040, 420), (2400, 660), (2760, 800), (3100, 880), (3420, 960), (3700, 1130), (3830, 1220)], [84, 78, 72, 68, 66, 62, 58, 54, 48, 42, 34, 26, 16, 8]),
             ([(400, 350), (470, 480), (480, 620)], [26, 18, 8]), ([(700, 380), (750, 520), (762, 660)], [26, 18, 8]), ([(1060, 290), (1150, 520), (1090, 800), (1128, 1100)], [32, 24, 16, 8]), ([(1760, 250), (1850, 540), (1780, 860), (1828, 1180)], [32, 24, 16, 8]),
             ([(2040, 420), (2200, 640), (2240, 860), (2258, 1090)], [32, 24, 16, 8]), ([(2160, 490), (2360, 400), (2416, 310)], [28, 18, 8]), ([(2520, 710), (2630, 860), (2638, 1070)], [30, 20, 8]), ([(2460, 690), (2620, 560), (2690, 460)], [28, 18, 8]), ([(3060, 870), (3090, 1040), (3100, 1240)], [28, 18, 8]), ([(2900, 830), (2990, 700), (3000, 580)], [28, 18, 8]), ([(3380, 950), (3500, 840), (3610, 710)], [26, 16, 8]), ([(3520, 1010), (3580, 1130), (3600, 1290)], [24, 16, 8]))
    blaetter(s, (300, 330, 70, 90, 26), (560, 340, 60, 90, 26), (880, 340, 110, 90, 26), (1230, 240, 80, 90, 26), (1580, 215, 70, 90, 26), (1960, 370, 130, 90, 26), (2390, 650, 120, 90, 26), (2700, 780, 80, 90, 26), (3180, 900, 60, 90, 26), (3430, 960, 130, 84, 24), ton=.5)
    for x, y, w in ((1250, 1400, 20), (1560, 1452, 130), (1990, 1240, 50), (2380, 1400, 160), (2720, 1290, 30), (2660, 1452, 120), (3260, 1380, 60), (3440, 1500, 10), (3700, 1420, 140)):  # Blüten im Wind
        s.fleck(feder(x, y, w, 40, 26), .55, "R", wolke=.1)
    # Vorhang in Rot und Weiß: jede Bahn ein Strich; rechts hält ihn ein Pfosten
    oben = lambda x: 832 + 50 * math.sin((x + 30) / 950 * math.pi)
    for i in range(5):
        x = 86 + i * 180
        y = oben(x)
        s.leer(rohr([(x, y), (x + 8, y + 290), (x - 6, y + 575)], [170, 170, 170], 6), 0, 2)
    for i in range(5):
        x = 86 + i * 180
        y = oben(x)
        st([(x - 2, y), (x + 8, y + 290), (x - 6, y + 575)], [94, 98, 104], 1.0, .10, .8, "R", ende=.2, rund=False)
        st([(x - 2, y + 4), (x + 8, y + 290), (x - 6, y + 571)], [90, 94, 100], .22, 0, 1.4, "R", rund=False)
    for i in range(5):
        x = -4 + i * 180
        y = oben(x)
        st([(x, y + 40), (x + 12, y + 300), (x - 4, y + 555)], [3, 7, 2], .32, .15, .8, seed=i)
    st([(-40, oben(-20)), (240, oben(240) + 6), (488, oben(488)), (700, oben(700) + 6), (926, oben(920) - 6)], [15, 19, 15, 19, 15], 1.15, .10, .6)
    for i in range(10):
        x = -4 + i * 90
        st([(x - 5, oben(x) - 20), (x + 6, oben(x) + 26)], [7, 9, 5], 1.1, 0, .5)
    s.leer(rohr([(922, 740), (928, 1470)], [44, 44], 4), 0, 1)
    st([(922, 744), (928, 1100), (924, 1476)], [26, 30, 34], 1.2, .12, .6, ende=.25)
    band(s, K1 + 500, 830, 6, "rot", "miyoshino")


def april(s):
    """Der Stamm der Glyzinie windet sich rechts hinauf, seine Ranke läuft über alle vier Karten"""
    th = np.linspace(0, math.tau, 80, endpoint=False)
    s.fleck(np.stack([540 + 205 * np.cos(th), 560 + 205 * np.sin(th)], 1), .0)
    r0 = np.hypot(XX - 540, YY - 560)
    s.D += (np.clip(r0 - 204, 0, 1) * np.exp(-np.clip(r0 - 204, 0, None) / 95) * .42 * (.6 + .7 * WOLKE)).astype(np.float32)  # Der Mond ist ausgespart
    land(s, [(-60, 1610), (1000, 1570), (2000, 1540), (2900, 1470), (3500, 1420), (3960, 1450)], .15, 220)
    glyzinien(s, [([(3900, 1670), (3760, 1390), (3840, 1080), (3750, 760), (3850, 460), (3740, 230), (3420, 150), (3080, 220), (2760, 130), (2400, 190), (2040, 120), (1700, 190), (1330, 130), (980, 180), (640, 130), (300, 180), (-40, 130)], [176, 140, 124, 112, 100, 94, 88, 82, 76, 70, 66, 60, 54, 48, 42, 36, 30]),
                  ([(3770, 720), (3640, 560), (3560, 330), (3470, 170)], [50, 40, 30, 14])],
              [(110, 330, 620, 48), (870, 340, 430, 46), (1140, 380, 680, 54), (1800, 400, 820, 56), (2120, 380, 900, 60), (2440, 410, 950, 62), (2750, 380, 760, 58), (3060, 440, 620, 54), (3290, 400, 880, 60), (3530, 470, 560, 50)],
              [(640, 90, 170), (420, 100, 170), (230, 100, 150), (1000, 110, 160), (1290, 80, 170), (1560, 100, 160), (1950, 80, 190), (2280, 100, 180), (2590, 70, 190), (2910, 100, 190), (3170, 80, 180), (3420, 100, 170)])
    kuckucksbild(s, 920, 470, .96, True)
    band(s, K1 + 490, 850, -5, "rot")


def mai(s):
    """Ein Ufer mit Schwertlilien, deren Blätter der Wind alle nach rechts legt; der Steg kommt von links"""
    ufer = [(-60, 1060), (400, 1070), (760, 1100), (1060, 1240), (1380, 1380), (1700, 1415), (2000, 1380), (2500, 1415), (3000, 1380), (3500, 1410), (3960, 1380)]
    land(s, ufer, .10, 320)
    land(s, [(x, y + 20) for x, y in ufer], .16, 300, "B")
    HA = [(190, 1100, 130, 420, 40, .8), (330, 1100, 420, 560, 40, .6), (640, 1100, 580, 380, 42, .85), (780, 1100, 900, 420, 42, .65), (470, 1100, 500, 640, 36, .5)]
    HA += [(1100, 1420, 1040, 860, 44, .8), (1170, 1420, 1290, 980, 40, .55), (1730, 1420, 1790, 640, 46, .85), (1660, 1420, 1620, 1010, 40, .5), (1800, 1420, 1926, 900, 44, .7)]
    HA += [(2170, 1420, 2080, 640, 46, .85), (2260, 1420, 2390, 860, 44, .6), (2430, 1420, 2480, 400, 48, .9), (2620, 1420, 2850, 700, 48, .8), (2740, 1420, 2900, 980, 44, .6), (2340, 1420, 2230, 1010, 40, .5)]
    HA += [(3480, 1420, 3410, 350, 48, .9), (3300, 1420, 3110, 790, 46, .8), (3680, 1420, 3850, 560, 48, .85), (3590, 1420, 3700, 930, 42, .55), (3200, 1420, 3060, 1060, 40, .5), (3780, 1420, 3884, 1010, 44, .6)]
    halme(s, *HA)
    stiele(s, [(290, 1100), (280, 800), (280, 560)], [(700, 1100), (710, 700), (700, 420)], b=15)
    stiele(s, [(1130, 1420), (1150, 1000), (1160, 600)], [(1770, 1420), (1790, 1100), (1806, 800)], [(2290, 1420), (2290, 1000), (2260, 620)], [(2590, 1420), (2620, 1100), (2650, 900)], [(3640, 1420), (3650, 1000), (3640, 540)], [(3340, 1420), (3290, 1150), (3260, 960)], b=16)
    irisbl(s, 280, 520, .92)
    irisbl(s, 700, 370, 1.0)
    irisbl(s, 1168, 560, .92)
    irisbl(s, 1810, 740, .78)
    irisbl(s, 2250, 560, 1.12)
    irisbl(s, 2660, 850, 1.02)
    irisbl(s, 3640, 490, 1.12)
    irisbl(s, 3250, 900, 1.02)
    wasser(s, (60, 1060, 260), (600, 1060, 330), (560, 1500, 620), (90, 1560, 330), (1060, 1450, 560), (1480, 1530, 760), (2060, 1470, 520), (2500, 1550, 760), (2700, 1460, 480), (3120, 1480, 520), (3420, 1550, 440))
    for a, b_ in ((((-40, 1130), (270, 1180), (560, 1250)), 112), (((330, 1400), (620, 1350), (936, 1290)), 116)):  # zwei Bohlen
        s.leer(rohr(a, [b_, b_, b_], 8), 3)
        n = senkrecht(np.array(a, float))
        for i, (z, b, t) in enumerate(((-.30, .34, .62), (.02, .28, .42), (.32, .34, .80))):  # je Bohle ein trockener Zug
            s.strich([np.array(q) + n[l] * b_ * z for l, q in enumerate(a)], [b_ * b] * 3, t, .36, .6, ende=.25, rund=False, seed=i)
    for x, y, h in ((130, 1060, 290), (500, 1150, 350), (880, 1200, 250), (400, 1290, 230)):
        s.leer(rohr([(x, y), (x + 3, y + h)], [52, 52], 4), 0)
        s.strich([(x, y), (x + 3, y + h * .5), (x - 2, y + h)], [46, 48, 44], 1.25, .12, .6, ende=.35)
    band(s, K1 + 500, 840, 6, "rot")


def juni(s):
    """Ein alter Strauch: Sein Holz kriecht von rechts nach links am Boden entlang, daraus steigen die Blüten"""
    land(s, [(-60, 1560), (700, 1540), (1500, 1500), (2400, 1530), (3200, 1470), (3960, 1500)], .14, 220)
    aeste(s, ([(3960, 1560), (3560, 1420), (3120, 1470), (2640, 1370), (2160, 1450), (1660, 1400), (1160, 1470), (700, 1420), (300, 1480), (110, 1440)], [120, 100, 90, 80, 72, 64, 54, 44, 32, 12]))
    stiele(s, [(560, 1430), (500, 1330), (480, 1240)], [(1260, 1460), (1180, 1330), (1180, 1220)], [(1640, 1410), (1790, 1100), (1740, 760), (1726, 480)], [(2300, 1430), (2370, 1200), (2390, 1000), (2530, 640), (2580, 480)], [(3420, 1440), (3560, 1330), (3570, 1180)], [(3200, 1470), (3390, 1120), (3400, 800), (3370, 560)], b=19)
    rosenblatt(s, (460, 1420, 176, 320), (500, 1430, 8, 330), (390, 1080, -160, 300), (560, 1060, -18, 310), (800, 1440, 24, 260), (1150, 1060, -110, 230), (1190, 1440, 172, 230), (1560, 1420, -160, 210), (1780, 900, 20, 190), (1790, 1160, 150, 210), (1800, 1180, 12, 220), (1620, 330, -140, 230), (1790, 330, -40, 190),
               (2340, 1330, 172, 300), (2360, 1340, 6, 320), (2290, 880, -150, 290), (2510, 850, 4, 300), (2520, 640, 200, 230), (2700, 1380, -30, 250), (2900, 1430, 190, 250), (3530, 1400, 170, 300), (3590, 1400, 10, 280), (3420, 900, 176, 300), (3260, 340, -130, 230), (3490, 380, -30, 260), (3530, 930, -14, 270), (3060, 1470, -150, 240))
    rosen(s, (475, 1130, 246), (1170, 1210, 180), (1726, 440, 178), (2360, 1060, 236), (2600, 430, 168, -80, .84), (3580, 1180, 182, 20, .88), (3360, 560, 238))
    schmetterling(s, 320, 450, 172, -28, 1.0)
    schmetterling(s, 690, 330, 146, 26, .66)
    band(s, K1 + 470, 800, -6, "blau", h=800)


def juli(s):
    """Zwei große Büschel Buschklee; ihre Zweige fallen in weiten Bögen über den Eber und über die Ränder der Karten"""
    K = {"stiel": ("zug", 6, .85), "kleeblatt": ("fleck", .62, "D", 1.3, .8), "klee": ("fleck", 1.0, "R"), "klee2": ("fleck", .55, "R")}
    kl = lambda *q: [male_teile(s, klee(*z), K) for z in q]
    land(s, [(-60, 1290), (500, 1284), (900, 1310), (1400, 1420), (2000, 1400), (2600, 1450), (3200, 1410), (3960, 1470)], .15, 260)
    kl(([(-20, 980), (70, 700), (250, 470)], 10, 27, .55, 1))
    kl(([(1120, 1640), (1100, 1150), (980, 640), (700, 330), (420, 260)], 27, 29, .52, 1))
    eberbild(s, 922, 730, .90, True)
    kl(([(1990, 1640), (1900, 1000), (1700, 420), (1380, 230), (1130, 290)], 30, 30, .55, -1),
       ([(2060, 1640), (2110, 1050), (2290, 520), (2640, 250), (2990, 330), (3120, 520)], 33, 33, .55, 1), ([(2110, 1640), (2270, 1180), (2490, 870), (2760, 740), (2860, 860)], 22, 32, .55, 1), ([(2180, 1640), (2390, 1380), (2640, 1210), (2800, 1290)], 14, 31, .55, 1),
       ([(3700, 1640), (3660, 1100), (3500, 700), (3290, 600), (3180, 740)], 25, 32, .55, -1), ([(3740, 1640), (3800, 1060), (3740, 520), (3560, 260), (3390, 330)], 27, 32, .55, -1), ([(3660, 1640), (3520, 1290), (3330, 1100), (3180, 1120)], 15, 31, .55, -1))
    band(s, K1 + 470, 860, 6, "rot")


def august(s):
    """Ein Moor in der Nacht: Die Hügel laufen durch, und der Wind legt alles Gras zum Mond hin"""
    land(s, [(-60, 1230), (420, 1290), (900, 1120), (1350, 1190), (1800, 1290), (2300, 1110), (2750, 1080), (3250, 1200), (3600, 1130), (3960, 1040)], .28, 420)
    for i, (x0, y, x1, b, t) in enumerate(((700, 1080, 1700, 40, .08), (2300, 950, 3100, 46, .09), (2900, 1030, 3800, 60, .11))):
        s.strich([(x0, y), ((x0 + x1) / 2, y - 16), (x1, y + 6)], [b * .3, b, b * .3], t, .10, 1.6, ende=.4, seed=i)
    land(s, [(-60, 1400), (260, 1275), (700, 1370), (1100, 1410), (1480, 1310), (1800, 1290), (2250, 1400), (2700, 1390), (3100, 1290), (3450, 1270), (3960, 1420)], .90, 330)
    a = np.radians(np.linspace(118, 118 + 352, 26))  # Ensō: der Mond in einem einzigen Zug
    s.strich([(500 + 285 * math.cos(z), 530 + 285 * math.sin(z)) for z in a], [50, 74, 66, 58, 54, 48, 34], 1.15, .10, .8, ende=.62)
    gaensezug(s, (K1 + 600, 130, 30), (K1 + 700, 176, 34), (K1 + 790, 236, 38), (K1 + 850, 316, 42), (K1 + 500, 150, 28))
    for x, y, g, z in ((400, 390, .52, 1), (70, 770, .60, 0)):
        gansbild(s, K1 + x, y, g, z == 1)
    gras_(s, (400, 1560, 420, -.24, -1), (540, 1560, 500, -.26, -1), (880, 1570, 400, -.26, -1), (1180, 1570, 360, -.28, -1), (1330, 1560, 430, -.24, -1), (1900, 1560, 560, -.28, -1),
          (2400, 1580, 880, -.24, -1), (2520, 1570, 1120, -.26, -1), (2700, 1580, 800, -.30, -1), (2840, 1580, 1000, -.32, -1), (3210, 1560, 700, -.38, -1), (3450, 1550, 900, -.40, -1), (3680, 1560, 1060, -.36, -1), (3850, 1570, 720, -.40, -1))


def september(s):
    """Chrysanthemen am Bambuszaun, der durch alle vier Karten läuft"""
    land(s, [(-60, 1520), (900, 1500), (1900, 1530), (2900, 1490), (3960, 1520)], .14, 180)
    r = np.random.default_rng(9)
    for y, b in ((1120, 40), (1390, 44)):  # zwei Stangen, jede aus Stücken von Knoten zu Knoten
        x = -60
        while x < BREIT + 40:
            l = r.uniform(300, 420)
            q = [(x + 6, y + 9 * math.sin(x / 700)), (x + l * .5, y + 9 * math.sin((x + l * .5) / 700)), (x + l - 6, y + 9 * math.sin((x + l) / 700))]
            s.strich(q, [b, b * .88, b], .40, .22, .8, ende=.25, seed=int(x))
            x += l
    for i, x in enumerate(np.arange(66, BREIT, 246)):
        y = 1030 + 26 * math.sin(i * 2.1)
        s.leer(rohr([(x, y), (x + 6, 1540)], [40, 40], 4), 0, 1)
        s.strich([(x, y), (x + 4, 1290), (x + 6, 1560)], [30, 27, 32], .50, .22, .8, ende=.3, seed=i)
        for yy in (1120, 1390):  # Schnur
            s.strich([(x - 26, yy - 18), (x + 30, yy + 20)], [7, 9, 6], .85, .05, .4)
            s.strich([(x + 30, yy - 18), (x - 24, yy + 20)], [7, 9, 6], .85, .05, .4)
    stiele(s, [(200, 1640), (250, 1200), (250, 800), (330, 430)], [(1100, 1640), (1160, 1200), (1170, 800), (1176, 460)], [(1750, 1640), (1786, 1340), (1800, 1140)], [(2512, 1640), (2432, 1300), (2452, 900), (2552, 460)], [(3280, 1640), (3440, 1330), (3480, 1100), (3340, 640)], b=15)
    stiele(s, [(960, 1640), (900, 1300), (870, 980), (862, 700)], [(2060, 1640), (2110, 1300), (2110, 940)], [(2990, 1640), (3060, 1300), (3040, 960)], [(3800, 1640), (3760, 1200), (3790, 820), (3770, 560)], b=13)
    kikublatt(s, (240, 1330, 185, 220), (250, 1080, 20, 250), (250, 640, 190, 210), (270, 640, -5, 230), (230, 1420, 5, 210), (880, 960, 190, 160), (1170, 930, 185, 170), (1175, 960, -10, 180), (1170, 740, 195, 170), (1176, 760, -14, 170), (1786, 1380, 172, 200), (1790, 1380, 4, 180), (1130, 1430, 5, 210),
              (2452, 1390, 175, 260), (2472, 1400, 6, 270), (2452, 780, 200, 250), (2492, 760, -8, 250), (2512, 590, 205, 210), (2100, 1180, 190, 150), (2120, 1230, -10, 180), (3420, 1410, 178, 260), (3460, 1400, 0, 260), (3430, 870, 5, 260), (3400, 880, 185, 260), (3050, 1230, 200, 150), (3060, 1260, -8, 180), (3770, 900, 190, 170), (3780, 1290, 8, 150), (980, 1420, -20, 200))
    kiku(s, (290, 880, 190, "w"), (390, 390, 160, "r"), (850, 690, 116, "r"), (1164, 440, 148, "r"), (1156, 1180, 130, "w"), (1806, 1120, 138, "w"), (2412, 1070, 234, "w"), (2572, 420, 176, "r"), (2110, 900, 116, "r"), (3520, 1130, 200, "r"), (3340, 560, 234, "w"), (3040, 930, 112, "r"), (3770, 520, 118, "r"))
    tasse(s)
    band(s, K1 + 490, 760, -6, "blau", h=800)


def oktober(s):
    """Ein Ahorn neben dem Hirsch streckt seinen Ast nach rechts, von dort treibt der Wind die Blätter in den Bach"""
    land(s, [(-60, 1450), (500, 1440), (980, 1470), (1500, 1540), (2000, 1480), (2700, 1380), (3300, 1420), (3960, 1330)], .15, 300)
    aeste(s, ([(900, 1660), (842, 1270), (876, 870), (800, 540), (846, 210), (800, -30)], [136, 112, 92, 74, 58, 50]), ([(820, 590), (640, 404), (420, 334), (200, 250)], [56, 38, 26, 9]),
          ([(872, 800), (1060, 470), (1400, 250), (1800, 190), (2200, 300), (2600, 470), (3000, 560), (3400, 500), (3700, 620)], [78, 70, 62, 54, 46, 38, 30, 20, 8]),
          ([(1130, 400), (1110, 620), (1150, 820)], [28, 18, 8]), ([(1760, 194), (1840, 420), (1800, 660)], [28, 18, 8]), ([(2240, 316), (2240, 520), (2330, 760)], [30, 20, 8]), ([(2500, 430), (2650, 300), (2740, 180)], [26, 18, 8]), ([(2740, 510), (2760, 720), (2700, 860)], [26, 18, 8]), ([(3100, 560), (3190, 740), (3170, 930)], [26, 18, 8]), ([(3280, 530), (3420, 360), (3440, 250)], [24, 16, 8]))
    ahorn(s, (190, 250, 138, 170, "R", 1.05), (440, 220, 128, -70, "R", .8), (640, 460, 112, 110, "R", 1.05), (800, 330, 118, 30, "R", 1.1), (330, 440, 100, 80, "D", .55), (560, 1520, 96, -30, "R", .9),
          (1130, 330, 140, 100, "R", 1.0), (1130, 850, 150, 100, "R", 1.05), (1400, 210, 128, 40, "D", .6), (1660, 170, 140, 130, "R", .85), (1810, 690, 158, 90, "R", .95), (1100, 1200, 138, 130, "D", .6), (1810, 1210, 150, 70, "R", .85),
          (2080, 250, 150, 110, "R", .9), (2340, 780, 196, 90, "R", 1.05), (2460, 420, 150, 130, "D", .6), (2750, 170, 140, -50, "R", .85), (2700, 890, 160, 100, "R", .95), (2130, 1130, 150, 150, "R", .8), (2560, 1250, 150, 40, "D", .6),
          (3000, 510, 146, 120, "R", .95), (3170, 950, 184, 85, "R", 1.05), (3450, 230, 150, -70, "R", .9), (3430, 560, 146, 70, "D", .6), (3710, 650, 176, 100, "R", 1.05), (3530, 1070, 160, 140, "D", .6), (3760, 1130, 156, 60, "R", .85), (3340, 1290, 140, 160, "R", .95))
    hirschbild(s, 20, 560, .88)
    wasser(s, (1020, 1470, 420), (1260, 1540, 640), (1800, 1480, 520), (2040, 1560, 760), (2500, 1460, 460), (2760, 1530, 700), (3300, 1440, 420), (3420, 1540, 420))
    ahorn(s, (1480, 1500, 92, 170, "R", .9), (2330, 1490, 104, 20, "R", 1.0), (3080, 1490, 100, 150, "R", .9), (3560, 1480, 96, 30, "R", 1.0))
    band(s, K1 + 490, 780, 6, "blau")


def november(s):
    """Die Weide steht auf der dritten Karte und hängt über allen; von rechts zieht das Gewitter herein"""
    t = np.clip((XX - 2350) / 900, 0, 1)
    t = t * t * (3 - 2 * t)
    s.fleck(np.array([(2100, -30), (BREIT + 30, -30), (BREIT + 30, 1500), (2100, 1500)], float), .75, verlauf=lambda x, y: np.clip(1.15 - y / 640, 0, 1.15) ** 1.2 * t[int(y[0, 0]):int(y[0, 0]) + y.shape[0], int(x[0, 0]):int(x[0, 0]) + x.shape[1]], wolke=.9, rand=0)
    wasser(s, (30, 1500, 300), (560, 1470, 620), (1080, 1540, 560), (1560, 1490, 560), (2260, 1530, 700), (2760, 1470, 560), (3160, 1540, 460))
    aeste(s, ([(2100, 1670), (2150, 1250), (2060, 880), (2130, 500), (2070, 200), (2090, -30)], [176, 136, 108, 90, 74, 66]), ([(2120, 520), (1880, 270), (1500, 170), (1100, 200), (700, 130), (330, 160), (-40, 90)], [64, 52, 44, 38, 32, 26, 18]), ([(2110, 430), (2380, 220), (2760, 230), (3060, 150)], [52, 42, 32, 20]))
    ruten(s, (130, 130, 640, -.04), (290, 155, 380, -.03), (440, 150, 250, -.04), (560, 145, 170, 0), (760, 140, 180, -.02), (905, 160, 330, -.02), (1060, 195, 380, -.04), (1200, 190, 260, -.03), (1370, 180, 210, -.03), (1540, 172, 240, -.03), (1700, 195, 330, -.03), (1850, 250, 620, -.05),
          (2290, 280, 760, -.02), (2400, 220, 190, -.03), (2560, 215, 180, -.04), (2760, 225, 960, -.04), (2850, 210, 760, -.06), (2980, 180, 560, -.10))
    for i, (p, w, t_) in enumerate((([(2640, 130), (3168, 330), (3488, 250), (3728, 300)], (30, 170, 150, 30), .75), ([(3968, 90), (3688, 170), (3348, 110), (2860, 120)], (120, 190, 170, 20), .95), ([(3958, 330), (3748, 400), (3528, 370)], (90, 120, 24), .70), ([(2700, 40), (3188, 40), (3448, 70)], (30, 150, 60), 1.0), ([(2988, 430), (3168, 470), (3358, 440)], (24, 74, 12), .45))):
        s.strich(p, w, t_, .16, 1.6, ende=.45, seed=i)
    r = np.random.default_rng(118)
    for i in range(120):  # Der Regen wird nach rechts dichter und stärker
        x = BREIT * (1 - abs(r.uniform(-1, 1)) * r.uniform(.2, 1))
        y, l, k = r.uniform(340, 1360), r.uniform(70, 200), x / BREIT
        if x < 80 or k < .5 and r.random() > .8:
            continue
        s.strich([(x, y), (x - l * .15, y + l * .5), (x - l * .30, y + l)], [2, 3 + 2 * k, 1.5], r.uniform(.18, .34) + .36 * k * k, .10, .4, ende=.4, seed=i)
    gewitter(s, 3 * W)
    dunst(s, (60, 800, 1424, 26, .18))
    dichterbild(s, 262, 462, .92)
    froschbild(s, 66, 1180, .74)
    for q in ((K1 + 440, 860, .84, -52), (K1 + 640, 1310, .34, 34, 5), (K1 + 250, 1370, .24, -20, 9)):
        p = pinsel(s, *q[:3], 0, False, q[3])
        s.leer(p.ort([(-520, 40), (-340, -190), (0, -260), (340, -190), (520, 40), (200, 120), (190, 540), (-190, 540), (-200, 120)]), 0, 6)
        schwalbenbild(s, *q)
    band(s, 2 * W + 560, 860, -5, "rot")


def dezember(s):
    """Der Ast der Paulownie trägt Blätter und Rispen in einer Reihe bis unter den Phönix"""
    land(s, [(-60, 1600), (1200, 1570), (2400, 1580), (3960, 1540)], .12, 160)
    aeste(s, ([(3960, 1400), (3560, 1470), (3100, 1410), (2600, 1480), (2100, 1420), (1560, 1500), (1060, 1440), (600, 1510), (160, 1460)], [110, 96, 88, 80, 72, 62, 50, 36, 12]))
    paulownie(s, [(190, 1360, 190, 130), (790, 1370, 190, 50), (490, 1340, 226, 90)], [(210, 1360, 230, 2, 32, -.1), (490, 1390, 250, 3, 32, 0), (770, 1370, 220, 2, 32, .1)])
    paulownie(s, [(1080, 1180, 230, 130), (1690, 1030, 260, 25), (1400, 1120, 340, 108)], [(1500, 1100, 780, 4, 56, .08), (1150, 1180, 420, 3, 42, -.06)])
    paulownie(s, [(1930, 1230, 220, 100), (2660, 930, 270, 40), (2230, 1130, 280, 145), (2520, 1220, 300, 80)], [(2270, 1150, 640, 4, 48, -.06), (2640, 980, 620, 4, 48, .06)])
    paulownie(s, [(2920, 1210, 220, 90), (3180, 860, 226, 155), (3670, 850, 226, 30), (3190, 1190, 226, 120), (3690, 1180, 226, 60), (3420, 1080, 270, 90)], [(3200, 880, 470, 3, 42, -.08), (3650, 870, 470, 3, 42, .08), (3420, 1100, 820, 4, 52, 0)])
    s.strich([(2990, 1550), (3240, 1530), (3480, 1550), (3670, 1534)], [40, 58, 50, 30], .95, .18, .8, "R", ende=.4)
    phoenixbild(s, 40, 300, .80)


def land(s, p, ton, tief, farbe="D"):
    """Gelände über die ganze Breite: p ist seine Oberkante, nach unten verliert sich die Farbe"""
    c = spline(p, 20)
    q = np.concatenate([c, [(BREIT + 60, H + 30), (-60, H + 30)]])
    if farbe == "D":
        s.leer(q)
    s.fleck(q, ton, farbe, verlauf=lambda x, y: np.clip(1.25 - (y - np.interp(x, c[:, 0], c[:, 1])) / tief, .2, 1.25), wolke=.4)


def dunst(s, *q):
    """Lange, blasse Züge mit dem nassen Pinsel: Nebel und Boden"""
    for i, (x0, x1, y, b, t) in enumerate(q):
        s.strich([(x0, y), ((x0 + x1) / 2, y - 14), (x1, y + 6)], [b * .3, b, b * .3], t, .22, 1.5, ende=.35, seed=i)


# Tiere, Menschen und Dinge: jeder Strich einzeln gesetzt, keine geschlossenen Umrisse, nichts ausgemalt. Was fehlt, ergänzt das Auge.
def pinsel(s, x, y, k=1., seed=0, spiegel=False, dreh=0):
    """Pinsel für eine Figur an x, y in der Größe k: (Punkte, Breiten, Ton, trocken, ende, Farbe); frei lässt ringsum etwas Papier"""
    n = [seed]
    ort = lambda p: drehe(np.asarray(p, float) * [-1 if spiegel else 1, 1], dreh) * k + [x, y]

    def z(p, w, ton=1., trocken=.06, ende=.25, farbe="D", nass=.8, frei=0, voll=False):
        n[0] += 1
        q = ort(p)
        w = [max(b * k, 1.2) for b in w]
        if frei:
            s.leer(rohr(q, [b + 2 * frei for b in w], 8), 0, 1)
        s.strich(q, w, ton, trocken, nass, farbe, ende=ende, seed=n[0], rund=not voll)
    z.ort = ort
    z.k = k
    return z


def frei(s, z, teile, weg=()):
    """Hinter einer Figur bricht alles ab, wie wenn man sie zuerst gemalt hätte"""
    for t in teile:
        if not t.breite and t.art not in weg:
            s.leer(z.ort(t.p), 3, 2)


def fluegel(z, arm, spitzen, b, ton=1.25, farbe="D", innen=None, n=9, von=.97, bis=.06, armton=.62, armfarbe="D"):
    """Ein Strich je Schwungfeder, dicht an dicht wie beim Schwanz des Kranichs, zuletzt der Arm"""
    c = spline(arm, 30)
    sp = gleichmaessig(spline(spitzen, 20), n)
    for i in range(n - 1, -1, -1):
        a = c[int((von + (bis - von) * i / (n - 1)) * (len(c) - 1))]
        e = sp[i]
        d = e - a
        q = np.array([-d[1], d[0]]) * .08 * (1 if (c[-1] - c[0])[0] * (e - c[0])[1] > (c[-1] - c[0])[1] * (e - c[0])[0] else -1)
        f = (innen or farbe) if i >= n * .45 else farbe
        z([a, a + d * .45 + q, a + d * .78 + q * .6, e], [b * .55, b, b * .82, b * .2], ton * (1 - .13 * (i % 3)), .07, .72, f, .55, 2)
    z(arm, [b * .42, b * .74, b * .5], armton, .08, .25, armfarbe, .9, 2)


def auge(s, z, x, y, r):
    s.leer(kreis(*z.ort((x, y)), r * z.k * 1.75, 20), 0, .8)
    s.fleck(kreis(*z.ort((x, y)), r * z.k, 20), 1.7, wolke=.05, v=.5)


def grasmueckenbild(s, x, y, k):
    z = pinsel(s, x, y, k)
    z([(112, 122), (180, 128), (268, 196), (350, 282), (424, 346)], [44, 92, 104, 84, 34], .46, .08, .35, nass=1.3)  # Rücken, ein nasser Zug
    z([(84, 112), (130, 76), (194, 84), (250, 128)], [14, 34, 32, 10], .55, .06, .3)
    s.leer(rohr(z.ort([(92, 122), (138, 100), (204, 124)]), [4 * k, 13 * k, 3 * k], 10), 0, 1)  # Überaugenstreif: Papier
    z([(76, 168), (98, 232), (150, 312), (236, 374), (330, 390)], [4, 10, 13, 9, 3], .55, .10, .35)  # Brust
    z([(170, 262), (220, 322), (292, 356)], [4, 34, 6], .10, .05, .3, nass=1.4)
    for p, w, t in (([(218, 262), (314, 330), (404, 372)], [14, 34, 5], .85), ([(212, 224), (330, 306), (440, 368)], [16, 38, 5], 1.15), ([(240, 188), (366, 282), (486, 372)], [16, 36, 5], 1.35)):
        z(p, w, t, .10, .55, frei=2)
    z([(412, 338), (500, 392), (590, 452)], [22, 28, 10], 1.1, .10, .6, frei=2)
    z([(420, 322), (512, 366), (612, 420)], [22, 30, 10], 1.35, .10, .6, frei=2)
    z([(80, 132), (44, 142), (10, 150)], [15, 9, 2], 1.45, 0, .1, nass=.4)
    z([(78, 150), (24, 156)], [7, 2], 1.0, 0, .1, nass=.4)
    auge(s, z, 126, 134, 9)
    for a in (258, 312):
        z([(a + 8, 388), (a, 424)], [9, 7], 1.2, 0, .1, nass=.4)
        for d in (-26, -10, 20):
            z([(a, 422), (a + d, 430)], [7, 3], 1.2, 0, .1, nass=.4)


def kuckucksbild(s, x, y, k, spiegel=False):
    z = pinsel(s, x, y, k, 0, spiegel)
    frei(s, z, kuckuck())
    fluegel(z, [(430, 372), (470, 190), (690, 80)], [(812, -92), (884, -20), (886, 78), (820, 176), (716, 262), (600, 330)], 60)
    for w, l in ((0, 236), (10, 270), (20, 282), (31, 258)):
        a = math.radians(w)
        z([(540, 398 + w), (540 + l * .5 * math.cos(a), 396 + w + l * .5 * math.sin(a)), (540 + l * math.cos(a), 398 + w + l * math.sin(a))], [20, 42, 16], 1.2, .08, .6, frei=2)
    z([(142, 460), (176, 424), (250, 404), (340, 388), (440, 372), (552, 402)], [22, 58, 54, 46, 40, 16], .72, .08, .3)
    z([(150, 500), (236, 522), (360, 518), (470, 488), (572, 440)], [4, 9, 10, 8, 3], .55, .10, .35)
    for a, b in ((250, 470), (296, 474), (430, 458), (476, 446), (520, 432)):  # gesperberter Bauch
        z([(a, b), (a + 10, b + 17), (a + 4, b + 33)], [3, 8, 3], .75, .05, .2, nass=.5)
    fluegel(z, [(350, 400), (330, 590), (480, 730)], [(470, 972), (556, 934), (596, 836), (590, 730), (574, 630), (536, 520)], 60)
    z([(146, 462), (108, 478), (68, 502)], [24, 14, 2], 1.45, 0, .1, nass=.4)
    auge(s, z, 184, 442, 9)


def gansbild(s, x, y, k, unten=False):
    z = pinsel(s, x, y, k)
    fluegel(z, [(430, 318), (500, 160), (660, 74)], [(786, -84), (836, 0), (818, 100), (750, 190), (640, 262)], 62, n=7)
    for w in (-10, 6, 22):
        a = math.radians(w)
        z([(584, 344), (584 + 128 * math.cos(a), 344 + 128 * math.sin(a))], [26, 24], 1.2, .06, .6, frei=2)
    z([(60, 386), (130, 392), (220, 390), (320, 372), (430, 352), (540, 346), (620, 352)], [34, 28, 34, 62, 84, 74, 24], .74, .05, .35, nass=1.2)  # Kopf, Hals und Leib, ein Zug
    z([(250, 418), (350, 440), (460, 430), (580, 384)], [4, 11, 10, 3], .6, .10, .35)
    z([(60, 384), (100, 386), (170, 394)], [34, 30, 14], .7, .03, .4)
    if unten:
        fluegel(z, [(380, 350), (400, 520), (560, 625)], [(574, 826), (650, 780), (664, 672), (632, 566), (570, 452)], 62, n=7)
    else:
        fluegel(z, [(400, 340), (360, 160), (450, 0)], [(424, -222), (520, -190), (582, -84), (606, 46), (580, 176)], 62, n=7)
    z([(50, 390), (16, 398), (-24, 406)], [20, 14, 3], 1.1, 0, .1, "R", .4)


def schwalbenbild(s, x, y, k, dreh, seed=0):
    """Von oben gesehen, im Gleiten: zwei Sicheln, ein Leib, eine Gabel"""
    z = pinsel(s, x, y, k, seed, False, dreh)
    for v in (-1, 1):
        q = lambda p: [(v * a, b) for a, b in p]
        z(q([(12, 90), (34, 230), (92, 372), (176, 520)]), [26, 19, 11, 2], 1.35, .05, .4)
        fluegel(z, q([(26, -80), (190, -196), (330, -150)]), q([(500, 6), (440, 34), (360, 52), (270, 60), (180, 56), (104, 40)]), 46, 1.35, n=7, armton=1.0)
        z(q([(40, -110), (190, -206), (340, -150), (506, 10)]), [20, 40, 34, 3], 1.4, .08, .5)
    z([(0, -196), (2, -110), (4, 20), (0, 150)], [62, 92, 78, 14], 1.4, .03, .4)
    p = z.ort(spline([(-40, -176), (-16, -206), (4, -196), (-6, -162), (-34, -150)], 8, True))
    s.leer(p, 2, 1)
    s.fleck(p, 1.1, "R", wolke=.15)
    z([(-22, -200), (-52, -216), (-80, -226)], [16, 9, 2], 1.35, 0, .1, nass=.4)


def gaensezug(s, *q):
    """Ferne Gänse: zwei kurze Züge für die Flügel, einer für den Hals"""
    for i, (x, y, g) in enumerate(q):
        for p, w in (([(0, 0), (-.5, -.42), (-1.1, -.30)], (.10, .20, .03)), ([(0, 0), (.42, -.56), (1.0, -.62)], (.10, .20, .03)), ([(.36, .10), (-.1, .10), (-.62, .22)], (.05, .16, .05))):
            s.strich([(x + a * g, y + b * g) for a, b in p], [max(b * g, 1.4) for b in w], .85, .04, .5, ende=.2, seed=i)


def eberbild(s, x, y, k, spiegel=False):
    """Borstig: trockene, breite Züge übereinander, zwischen denen das Papier durchscheint"""
    z = pinsel(s, x, y, k, 0, spiegel)
    z([(372, 400), (330, 530), (344, 622)], [70, 38, 22], .6, .16, .3)
    z([(690, 400), (758, 516), (742, 626)], [90, 42, 22], .6, .16, .3)
    for p, w in (([(360, 452), (470, 446), (600, 430), (770, 430)], (40, 90, 100, 60)), ([(330, 330), (450, 292), (640, 290), (846, 350)], (90, 160, 170, 90))):
        z(p, w, .34, .20, .35, nass=1.2)
    for p, w, t in (([(236, 214), (400, 144), (600, 146), (770, 228), (860, 372)], (50, 92, 104, 96, 44), .85), ([(300, 268), (460, 222), (650, 244), (820, 340)], (50, 92, 92, 44), .70), ([(330, 360), (480, 314), (650, 332), (790, 400)], (40, 84, 84, 40), .55), ([(340, 452), (500, 420), (680, 436)], (30, 66, 40), .55)):
        z(p, w, t, .46, .35, nass=.6)
    z([(300, 492), (440, 504), (580, 486), (700, 486)], [5, 13, 10, 4], .8, .15, .4)
    r = np.random.default_rng(3)
    c = spline([(206, 214), (300, 132), (430, 96), (580, 108), (720, 162), (826, 256)], 20)
    for i in range(30):  # Borstenkamm
        a = c[int(i / 29 * (len(c) - 1))]
        w = math.radians(-116 + 66 * i / 29 + r.uniform(-9, 9))
        l = (54 + 40 * math.sin(math.pi * i / 29)) * r.uniform(.8, 1.15)
        z([a + [0, 24], a + [l * .5 * math.cos(w), l * .5 * math.sin(w)], a + [l * math.cos(w + .2), l * math.sin(w + .2)]], [11, 13, 1.5], 1.25, .05, .4, nass=.45)
    # Kopf: Stirn, Wange und Kiefer laufen auf den Rüssel zu
    z([(236, 312), (176, 362), (104, 414)], [120, 104, 46], .36, .16, .3, nass=1.2)
    z([(290, 216), (190, 262), (110, 346), (56, 402)], [50, 56, 40, 22], .85, .34, .3, nass=.7)
    z([(322, 404), (230, 440), (140, 448), (74, 446)], [18, 24, 18, 9], .75, .26, .35)
    z([(50, 388), (34, 420), (50, 452)], [20, 32, 20], 1.4, .02, .15)
    s.leer(z.ort(spline([(116, 446), (104, 410), (126, 366), (138, 408), (146, 444)], 8, True)), 1, .8)
    z([(118, 448), (108, 412), (127, 366)], [5, 6, 2], 1., 0, .2, nass=.4)
    s.leer(z.ort(spline([(250, 236), (240, 168), (268, 92), (318, 150), (330, 232)], 8, True)), 2, 1)
    z([(286, 236), (276, 168), (268, 98)], [48, 40, 5], 1.35, .05, .35)
    z([(316, 238), (312, 172), (274, 100)], [16, 13, 3], 1.35, .03, .3)
    auge(s, z, 186, 308, 10)
    for p in ([(296, 380), (240, 526), (208, 624)], [(796, 372), (838, 508), (850, 624)]):
        z(p, [96 if p[0][0] > 500 else 80, 44, 24], .95, .20, .35, frei=2)
    for a, b in ((204, 624), (338, 624), (740, 628), (850, 626)):
        z([(a + 14, b), (a - 18, b + 14)], [18, 11], 1.45, 0, .2, nass=.5)
    z([(860, 326), (900, 356), (890, 424)], [14, 10, 3], 1.2, .05, .4)


def hirschbild(s, x, y, k):
    """Wie der Kranich: Umriss in wenigen Zügen, dazu ein Hauch Lavierung mit ausgesparten Tupfen"""
    z = pinsel(s, x, y, k)
    for a, b, c, w, t in (((290, 676), (302, 770), (290, 862), (26, 18, 14), .55), ((606, 600), (652, 730), (624, 832), (40, 25, 14), .55)):
        z([a, b, c], w, t, .10, .25)
        z([(c[0], c[1] + 9), (c[0] + 5, c[1] + 104)], [15, 10], t, .08, .2)
        z([(c[0] - 2, c[1] + 110), (c[0] + 9, c[1] + 122)], [15, 12], 1.2, 0, .1, nass=.5)
    z([(240, 300), (216, 420), (222, 590)], [26, 74, 40], .14, .08, .4, nass=1.6)
    z([(300, 500), (430, 480), (580, 474), (676, 540), (706, 660)], [70, 112, 118, 96, 26], .20, .08, .35, nass=1.6)
    for a, b in ((330, 462), (392, 456), (456, 450), (520, 446), (584, 448), (362, 500), (426, 496), (490, 490), (554, 486), (618, 492), (400, 536), (464, 532), (528, 528), (594, 530)):
        s.leer(kreis(*z.ort((a, b)), 9.5 * k, 14, .75, -10), 0, 1.2)
    z([(228, 236), (190, 320), (166, 430), (168, 550), (214, 654)], [7, 15, 20, 17, 7], .66, .10, .35)  # Hals und Brust
    z([(288, 296), (292, 372), (322, 418), (430, 424), (560, 408), (664, 424), (722, 500), (722, 584)], [5, 9, 11, 13, 11, 16, 18, 7], .66, .10, .3)  # Nacken und Rücken
    z([(306, 700), (420, 692), (540, 664), (610, 664)], [4, 10, 8, 3], .5, .10, .35)
    z([(610, 560), (606, 620), (636, 672)], [3, 10, 4], .4, .10, .3)
    for a, b, c, w in (((214, 632), (212, 750), (222, 862), (24, 21, 15)), ((714, 566), (720, 706), (692, 832), (26, 30, 15))):
        z([a, b, c], w, .92, .10, .25)
        z([(c[0], c[1] + 9), (c[0] - 8 if a[0] < 500 else c[0] + 12, c[1] + 104)], [16, 11], 1.05, .08, .2)
        q = c[0] - 10 if a[0] < 500 else c[0] + 12
        z([(q - 2, c[1] + 110), (q + 9, c[1] + 122)], [16, 12], 1.35, 0, .1, nass=.5)
    z([(714, 452), (752, 500), (748, 566)], [6, 24, 4], 1.0, .08, .5)
    z([(246, 214), (270, 172), (316, 164), (372, 202), (424, 234)], [5, 9, 11, 9, 5], .9, .06, .25)  # Stirn und Nase
    z([(422, 276), (366, 286), (300, 294)], [4, 9, 4], .66, .08, .3)
    z([(416, 238), (436, 252)], [16, 15], 1.5, 0, .1, nass=.5)
    z([(420, 268), (388, 268)], [4, 2], .9, 0, .2, nass=.4)
    auge(s, z, 334, 220, 8.5)
    z([(250, 204), (200, 178), (150, 168)], [8, 28, 3], .95, .05, .4)
    z([(294, 176), (340, 146), (378, 132)], [8, 26, 3], .95, .05, .4)
    for p, w in (([(264, 170), (214, 112), (198, 34), (228, -46)], (15, 14, 11, 3)), ([(298, 164), (330, 104), (338, 24), (386, -46)], (15, 14, 11, 3)), ([(214, 110), (176, 78), (160, 30)], (10, 9, 2)), ([(330, 104), (372, 74), (388, 26)], (10, 9, 2)), ([(198, 36), (168, 6), (164, -36)], (9, 8, 2)), ([(338, 24), (318, -10), (316, -46)], (9, 8, 2))):
        z(p, w, 1.3, .03, .3, nass=.6)


def schmetterling(s, x, y, g, w, o):
    """Jeder Flügel aus zwei, drei nassen Tupfern"""
    a = math.radians(w)
    D = lambda q, v: [((u * (o if v > 0 else 1) * v * math.cos(a) - t * math.sin(a)), (u * (o if v > 0 else 1) * v * math.sin(a) + t * math.cos(a))) for u, t in q]
    z = pinsel(s, x, y, g, 7)
    for v in (-1, 1):
        z(D(((.08, .12), (.40, .36), (.56, .62)), v), (.16, .50, .34), 1.0, .02, .2, "R", 1.2, .02 * g)
        z(D(((.50, .60), (.56, .86), (.54, 1.02)), v), (.20, .13, .06), 1.0, .02, .2, "R", 1.)
        z(D(((.08, .02), (.46, -.12), (.84, -.30)), v), (.16, .46, .34), .62, .03, .25, "D", 1.2, .02 * g)
        z(D(((.06, -.08), (.44, -.46), (.92, -.74)), v), (.10, .34, .20), 1.25, .04, .35, "D", 1.0, .015 * g)
        z(D(((.52, -.10), (.80, -.26)), v), (.10, .13), 1.0, 0, .2, "D", 1.)
        z(D(((.40, .42), (.50, .50)), v), (.10, .12), 1.0, 0, .1, "D", 1.2)
        z(D(((.02, -.28), (.10, -.54), (.26, -.74)), v), (.025, .022, .03), 1.2, 0, .1, nass=.3)
    z(D(((0, -.30), (0, .02), (0, .42)), 1), (.09, .13, .03), 1.6, 0, .15, nass=.5)


def tasse(s):
    """Die Sakeschale: ein Zug für den Rand, zwei für den Bauch"""
    z = pinsel(s, 652, 1236)
    e = lambda a, b, v: [(a * math.cos(q) * math.cos(-.14) - b * math.sin(q) * math.sin(-.14), a * math.cos(q) * math.sin(-.14) + b * math.sin(q) * math.cos(-.14)) for q in v]
    s.leer(z.ort(e(266, 96, np.linspace(0, math.tau, 60))), 0, 1)
    s.leer(z.ort([(-250, 20), (-160, 130), (0, 176), (150, 130), (262, 0)]), 0, 1)
    z(e(236, 132, np.linspace(2.75, .40, 8)), [16, 58, 72, 78, 78, 74, 56, 14], 1.05, .10, .30, "R", 1.)
    z([(-52, 172), (20, 178), (92, 158)], [30, 36, 28], 1.25, .06, .3, "R", .8)
    s.leer(z.ort(e(238, 74, np.linspace(0, math.tau, 60))), 0, 1.4)
    z(e(254, 88, np.linspace(-2.9, 3.05, 22)), [20, 34, 26, 20, 28, 36, 30, 16], 1.25, .05, .40, "R", .8)
    for t in schrift("kotobuki", 652, 1236, 92, 180, -8):
        s.fleck(t.p, 1.45, "D", wolke=.08, v=.9, rand=.2)


def gewitter(s, x0):
    """Ein Blitz in einem einzigen Zug, daneben die Trommel des Donnergotts"""
    zacken = (((900, -70), (670, 300), (478, 604)), (56, 70, 52)), (((474, 600), (570, 588), (676, 562)), (54, 46, 40)), (((684, 556), (530, 800), (356, 1062)), (52, 58, 40)), (((352, 1056), (440, 1046), (528, 1026)), (42, 36, 30)), (((534, 1020), (410, 1240), (262, 1490)), (40, 36, 3))
    zacken = [([(x + x0, y) for x, y in p], w) for p, w in zacken]
    for p, w in zacken:
        s.leer(rohr(p, w, 10), 6, 2)
    for i, (p, w) in enumerate(zacken):  # fünf schnelle Züge mit scharfen Ecken
        s.strich(p, w, 1.15, .10, .7, "R", ende=.42, seed=i)
    s.R = np.minimum(s.R, 1.25)
    cx, cy = x0 + 724, 1230  # Donnertrommel: ein Kreis in einem Zug, darin drei Wirbel
    s.leer(kreis(cx, cy, 172, 60), 0, 4)
    s.strich([(cx + 140 * math.cos(v), cy + 140 * math.sin(v)) for v in np.linspace(-1.9, 4.05, 24)], [34, 46, 40, 34, 30, 20], 1.25, .08, .8, ende=.60)
    for i in range(3):
        v = i * math.tau / 3 - .5
        s.strich([(cx + q * math.cos(v + d), cy + q * math.sin(v + d)) for q, d in ((44, 0), (62, .55), (76, 1.15), (82, 1.75))], [52, 40, 22, 3], 1.15, .02, .7, "R", ende=.35, seed=i)


def dichterbild(s, x, y, k):
    z = pinsel(s, x, y, k)
    frei(s, z, dichter(), ("schirm", "schirm2", "knauf"))
    o = np.array([396, 44.])
    rand = [o + [336 * math.cos(a), 122 * math.sin(a) + 126] for a in np.linspace(math.pi * 1.05, -math.pi * .05, 12)]
    for i, e in enumerate(rand):  # Der Schirm: rote Züge aus der Mitte, dazwischen Papier
        m = o + (e - o) * .5 + [(e[0] - o[0]) * .05, -16]
        z([o + (e - o) * .05, m, e], [7, 30 - abs(i - 5.5) * 2.2, 46 - abs(i - 5.5) * 4.6], 1.05, .10, .38, "R", .8, 2)
    for t in dichter():
        if t.art in ("haut", "haar", "hutband", "ohr2"):
            s.leer(z.ort(t.p), 5, 1)
    z([(396, 60), (394, 28), (398, 2)], [15, 13, 4], 1.4, 0, .2, nass=.5)
    for a, w in (((196, 800), 1), ((268, 806), 2), ((364, 808), 3), ((436, 796), 4)):  # Hosen: vier trockene Züge
        z([a, (a[0] - 6 + w * 3, 890), (a[0] - 4 + w * 2, 966)], [48, 66, 58], 1.0 if w % 2 else .72, .22, .35, frei=2)
    for a in (222, 392):
        z([(a - 58, 992), (a + 48, 994)], [13, 12], 1.45, 0, .2, nass=.5)
        for d in (-34, 20):
            z([(a + d, 998), (a + d, 1024)], [11, 9], 1.45, 0, .2, nass=.4)
    # Gewand: Schultern und Ärmel in großen Bögen, Falten nur gehaucht
    for p, w in (([(230, 470), (170, 600), (110, 730)], (10, 60, 24)), ([(300, 660), (300, 730), (296, 790)], (16, 60, 40)), ([(420, 640), (440, 720), (444, 776)], (14, 44, 24)), ([(470, 520), (520, 620), (550, 716)], (10, 46, 20))):
        z(p, w, .17, .08, .4, nass=1.6)
    z([(366, 392), (468, 466), (556, 606), (592, 726)], [9, 22, 25, 12], .95, .10, .4)
    z([(590, 740), (524, 766), (452, 712)], [9, 17, 5], 1.1, .08, .4)
    z([(248, 396), (172, 470), (102, 610), (38, 748)], [9, 23, 27, 14], .95, .10, .4)
    z([(34, 768), (118, 804), (222, 772)], [11, 20, 7], 1.15, .08, .4)
    z([(286, 478), (270, 620), (220, 762)], [5, 14, 6], .75, .10, .35)
    z([(182, 800), (320, 816), (490, 782)], [6, 14, 6], .85, .10, .35)
    z([(478, 628), (490, 700), (494, 776)], [5, 13, 6], .75, .10, .35)
    z([(334, 670), (344, 730), (342, 796)], [3, 9, 3], .6, .08, .35)
    z([(188, 606), (310, 622), (452, 600)], [32, 40, 30], 1.1, .12, .35, "R", .8)
    z([(266, 388), (300, 450), (344, 522)], [6, 11, 5], .85, .05, .3)
    z([(370, 388), (336, 450), (296, 526)], [6, 11, 5], .85, .05, .3)
    z([(356, 474), (412, 452), (458, 506), (464, 572), (430, 614)], [5, 13, 16, 12, 4], .85, .08, .35)
    s.leer(kreis(*z.ort((420, 544)), 25 * k, 20), 0, 1)
    z([(398, 536), (420, 520), (444, 538), (438, 564), (408, 566)], [5, 7, 7, 6, 3], .85, .02, .2, nass=.5)
    z([(412, 262), (416, 420), (426, 668)], [9, 11, 8], 1.25, .03, .2)
    # Kopf
    z([(270, 286), (258, 326), (280, 368), (318, 390), (354, 372), (374, 332)], [4, 7, 8, 8, 7, 4], .75, .05, .25, nass=.6)
    z([(376, 284), (386, 320), (376, 358)], [15, 17, 5], 1.4, .04, .4)
    s.leer(z.ort(spline([(262, 276), (270, 240), (290, 170), (330, 142), (384, 156), (404, 200), (392, 256), (388, 286), (330, 268)], 10, True)), 4, 1)
    s.fleck(z.ort(spline([(264, 272), (274, 226), (290, 160), (318, 112), (366, 104), (398, 138), (396, 196), (384, 240), (386, 280), (328, 266)], 10, True)), 1.45, wolke=.15, v=1.6, rand=.3)
    z([(256, 280), (324, 264), (396, 286)], [8, 17, 8], 1.6, 0, .2, nass=.5)
    for p, w in (([(268, 297), (281, 291), (294, 295)], (3, 5, 2)), ([(312, 295), (326, 290), (341, 297)], (2, 5, 3)), ([(272, 312), (292, 312)], (4, 3)), ([(313, 312), (336, 313)], (3, 4)), ([(299, 308), (291, 332), (303, 337)], (2.5, 4, 2.5))):
        z(p, w, 1.15, 0, .1, nass=.3)
    z([(289, 354), (313, 353)], [6, 5], 1.25, 0, .1, "R", .4)
    z([(301, 372), (302, 418)], [15, 3], 1.4, .03, .4, nass=.5)


def froschbild(s, x, y, k):
    z = pinsel(s, x, y, k)
    for p, w in (([(122, 264), (52, 290), (76, 356), (12, 404)], (34, 24, 15, 9)), ([(158, 292), (112, 350), (158, 394), (122, 446)], (36, 25, 16, 9)), ([(262, 200), (326, 214), (354, 170)], (22, 15, 8)), ([(236, 232), (290, 270), (344, 250)], (24, 16, 8))):
        z(p, w, 1.05, .06, .3)
    for a, b, ww in ((12, 404, (110, 145, 180)), (122, 446, (70, 108, 146)), (354, 170, (-105, -65, -25)), (344, 250, (-50, -12, 26))):
        for w in ww:
            q = math.radians(w)
            z([(a, b), (a + 40 * math.cos(q), b + 40 * math.sin(q))], [7, 4], 1.1, 0, .2, nass=.4)
    z([(112, 264), (168, 206), (244, 142), (338, 92)], [50, 100, 92, 66], .80, .04, .35, nass=1.2, frei=2)  # Rücken in einem Zug
    z([(176, 312), (262, 250), (330, 178), (354, 116)], [3, 8, 7, 3], .55, .08, .3)
    s.leer(kreis(*z.ort((286, 72)), 22 * k, 20), 0, 1)
    z([(262, 82), (274, 56), (300, 56), (308, 78)], [7, 9, 9, 6], 1.1, 0, .2, nass=.5)
    s.fleck(kreis(*z.ort((288, 74)), 9 * k, 16), 1.7, wolke=.05, v=.4)
    for a, b in ((164, 214), (206, 170), (250, 134)):
        z([(a, b), (a + 12, b - 10)], [12, 9], .9, 0, .1, nass=.8)


def phoenixbild(s, x, y, k):
    z = pinsel(s, x, y, k)
    for p, b in (([(520, 470), (700, 560), (800, 700), (720, 860), (560, 900)], 1.0), ([(530, 450), (740, 500), (880, 640), (868, 820), (760, 930)], 1.1), ([(500, 480), (620, 600), (640, 720), (540, 800), (420, 790)], .9), ([(540, 430), (780, 420), (930, 520), (960, 660), (930, 790)], 1.0)):  # Schweif: vier lange Züge
        z(p, [16 * b, 34 * b, 40 * b, 34 * b, 16 * b], .62, .16, .30, "R", 1., 2)
        z(p, [7, 9, 8, 6, 3], 1.2, .04, .35, nass=.5)
        c = spline(p, 22)
        n = senkrecht(c)
        for i in range(12, len(c) - 14, 9):  # Fahnen, im Schwung hingesetzt
            for v in (-1, 1):
                d = (c[i + 4] - c[i - 4]) / np.hypot(*(c[i + 4] - c[i - 4]))
                z([c[i], c[i] + n[i] * v * 24 * b + d * 26, c[i] + n[i] * v * 34 * b + d * 58], [4, 9, 2], 1.0, .05, .4, nass=.5)
        e, d = c[-1], (c[-1] - c[-8]) / np.hypot(*(c[-1] - c[-8]))
        for l, f, t in ((118, "R", 1.05), (70, "D", 1.35)):  # Auge der Feder
            w = math.degrees(math.atan2(d[1], d[0]))
            p = z.ort(feder(*(e + d * (-22 if f == "R" else 0)), w, l * b, l * .66 * b, 0, .8))
            s.leer(p, 2, 1)
            s.fleck(p, t, f, wolke=.2)
    fluegel(z, [(470, 330), (610, 170), (830, 80)], [(1000, -120), (1060, -20), (1030, 104), (940, 214), (820, 304), (690, 372)], 66, 1.15, "D", "R", armfarbe="R", armton=1.0, n=10)
    z([(196, 176), (206, 240), (242, 326), (336, 396), (450, 430), (570, 466)], [54, 52, 70, 116, 116, 24], .95, .05, .35, "R", 1.1, 2)  # Hals und Leib in einem Zug
    fluegel(z, [(390, 340), (300, 130), (400, -50)], [(346, -346), (446, -306), (530, -196), (580, -50), (594, 100), (566, 240)], 66, 1.15, "D", "R", armfarbe="R", armton=1.0, n=10)
    s.fleck(z.ort(spline([(142, 180), (148, 136), (182, 108), (224, 120), (238, 160), (226, 206), (186, 220), (154, 208)], 12, True)), 1.0, "R", wolke=.15)
    for w, l in ((-36, 118), (-56, 146), (-76, 138), (-96, 110)):
        a = math.radians(w)
        z([(196, 140), (196 + l * .55 * math.cos(a), 128 + l * .55 * math.sin(a)), (196 + l * math.cos(a + .25), 128 + l * math.sin(a + .25))], [9, 17, 3], 1.15, .03, .35, "R", .7)
    z([(166, 146), (120, 156), (86, 192)], [22, 17, 3], 1.45, .02, .1, nass=.5)
    z([(168, 200), (178, 256)], [17, 15], 1.3, 0, .2, "R")
    for a, b in ((214, 226), (232, 272), (262, 318), (312, 352)):  # Schuppen: ein paar Bögen
        z([(a - 14, b - 4), (a, b + 12), (a + 16, b - 2)], [2, 5, 2], .7, 0, .2, nass=.4)
    s.leer(rohr(z.ort([(162, 166), (184, 154), (208, 166)]), [2 * k, 13 * k, 2 * k], 8), 0, .8)
    s.fleck(kreis(*z.ort((186, 161)), 6 * k, 14), 1.7, wolke=.05, v=.4)


ZEICHEN = dict(zip(range(1, 13), "松梅桜藤菖牡萩芒菊楓柳桐"))
EIGEN = {"01-hikari": "鶴", "02-tane": "鶯", "03-hikari": "幕", "04-tane": "鵑", "05-tane": "橋", "06-tane": "蝶", "07-tane": "猪", "08-hikari": "月", "08-tane": "雁", "09-tane": "盃", "10-tane": "鹿", "11-hikari": "雨", "11-tane": "燕", "11-kasu": "雷", "12-hikari": "鳳"}

SIEGEL = {"01-kasu-2": (78, 1460), "04-kasu-2": (78, 1460), "06-kasu-2": (78, 1460), "10-tane": (78, 1460), "12-hikari": (812, 64)}  # sonst unten rechts
MONATE = (januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember)


@lru_cache(1)
def monat(m):
    """Das ganze Bild eines Monats, vier Karten breit"""
    s = Blatt(m * 7 + 4)
    MONATE[m - 1](s)
    k = [f"{m:02}-{a}" for a in REIHE[m]]
    return s.fertig([(EIGEN.get(z, ZEICHEN[m]), i * W + SIEGEL.get(z, (812, 1460))[0], SIEGEL.get(z, (812, 1460))[1]) for i, z in enumerate(k)])


def male(k):
    m = int(k[:2])
    i = REIHE[m].index(k[3:])
    return monat(m).crop((i * W, 0, i * W + W, H))


QUELLEN = """Kartendesign „Tusche“: 48 WebP-Dateien (dazu klein/), Pinselstriche in Tusche, Zinnober und Indigo auf Papier

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/tusche.py; Schrift in den Siegeln: Noto Serif CJK, SIL Open Font License 1.1
"""

if __name__ == "__main__":
    los("tusche", male, QUELLEN)
