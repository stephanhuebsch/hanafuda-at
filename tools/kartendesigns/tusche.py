"""Kartendesign „Tusche“: wenige Pinselstriche auf handgeschöpftem Papier, wie in der Tuschmalerei (Sumi-e).

    python tools/kartendesigns/tusche.py                 schreibt vendor/cards-tusche
    python tools/kartendesigns/tusche.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Es gibt nur schwarze Tusche, Zinnoberrot und ein wenig Indigo. Jeder Strich besteht aus vielen einzelnen Borsten, denen unterwegs die Tusche
ausgeht; Flächen sind Lavierungen, die am Rand dunkler auftrocknen. Was hell ist, ist das Papier: Der Körper des Kranichs ist nur eine Linie.
Unten steht auf jeder Karte ein rotes Siegel mit dem Namen des Motivs. Formen teils aus natur.py. Braucht numpy, scipy, pillow und die Schrift
Noto Serif CJK.
"""
import math
from natur import *
from werkstoff import *

stil(kiku="spinne")

N1, N2 = rausch(46, 40, okt=3) - .5, rausch(46, 41, okt=3) - .5
KORN, WOLKE = rausch(5, 42, okt=2), rausch(210, 63, okt=4)
S = 2


class Blatt:
    def __init__(self, seed=0):
        self.D, self.R, self.B = (np.zeros((H, W), np.float32) for _ in range(3))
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

    def fleck(self, p, ton, farbe="D", verlauf=None, rand=.5, wolke=.35, v=2.5, fuge=0, m=None):
        """Lavierung: Tusche mit viel Wasser, am Rand trocknet sie dunkler auf"""
        k = kasten(p, 26) if m is None else (0, 0, W, H)
        if not k:
            return
        a = (slice(k[1], k[3]), slice(k[0], k[2]))
        m = maske_in(p, k) if m is None else m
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

    def fertig(self, siegel, x, y):
        r = np.random.default_rng(self.seed + 21)
        pap = np.ones((H, W, 3), np.float32) * hexf("#f4eddd")
        pap = pap * (.955 + .05 * rausch(300, 80, okt=3) + .028 * rausch(6, 81))[..., None]
        fa = Image.new("L", (W, H))
        d = ImageDraw.Draw(fa)
        for _ in range(620):  # Fasern
            px, py, a = r.uniform(0, W), r.uniform(0, H), r.uniform(0, math.tau)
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
        im = Image.new("L", (344, 344))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 6, 338, 338), 34, fill=255)
        ft = schriftart(270)
        bb = d.textbbox((0, 0), siegel, font=ft)
        d.text((172 - (bb[0] + bb[2]) / 2, 172 - (bb[1] + bb[3]) / 2), siegel, font=ft, fill=0)
        a = (slice(y, y + 86), slice(x, x + 86))
        m = np.asarray(im.resize((86, 86), Image.LANCZOS), np.float32) / 255 * np.clip(.62 + 1.1 * rausch(9, 90, okt=2)[a], 0, 1)
        b[a] = misch(b[a], b[a] * hexf("#c42a1c"), m)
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


def huegel(s, *q):
    x = np.linspace(-20, W + 20, 60)
    for h, m, ton, breit in q:
        y = H - h * np.exp(-((x - m) / breit) ** 2)
        p = np.concatenate([np.stack([x, y], 1), [(W + 20, H + 20), (-20, H + 20)]])
        s.leer(p)
        s.fleck(p, ton, verlauf=lambda xx, yy, h=h: np.clip(1.25 - (yy - H + h) / (h * 1.5), .25, 1.25), wolke=.4)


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


def szene(s, k):
    m, art = int(k[:2]), k[3:]
    st = s.strich
    if m == 1:
        if art == "hikari":
            th = np.linspace(0, math.tau, 90, endpoint=False)
            s.fleck(np.stack([610 + (262 + 7 * np.sin(3 * th + 1)) * np.cos(th), 505 + (262 + 7 * np.sin(3 * th + 1)) * np.sin(th)], 1), .92, "R", wolke=.40, v=1.6)
            s.R *= 1 - .55 * np.clip((rausch(38, 71, sx=6, sy=.35, okt=2) - .56) * 7, 0, 1) * np.clip((YY - 560) / 160, 0, 1)
            boden(s, 1400, .13)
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
            kiefer(s, [(560, 190, 112), (655, 120, 104), (760, 265, 108), (880, 335, 112), (905, 60, 104)], [(610, 205, 108), (705, 170, 104), (812, 236, 106), (826, 98, 100), (935, 300, 112), (950, 150, 108)],
                   ([(1010, 96), (880, 150), (770, 132), (660, 196), (600, 200)], [62, 46, 34, 22, 8]), ([(872, 150), (840, 200), (812, 230)], [24, 16, 8]), ([(1000, 250), (960, 270), (935, 296)], [34, 20, 9]))
        elif art == "kasu-1":
            kiefer(s, [(250, 300, 140), (560, 250, 140), (760, 560, 140), (330, 700, 130), (800, 860, 130)], [(170, 380, 146), (380, 330, 150), (640, 340, 150), (840, 470, 142), (420, 640, 142), (640, 760, 150), (760, 960, 142)],
                   ([(-30, 640), (140, 520), (330, 440), (560, 430), (840, 480)], [88, 66, 50, 34, 10]), ([(180, 500), (170, 440), (170, 390)], [30, 18, 8]), ([(340, 440), (370, 390), (380, 340)], [26, 16, 8]), ([(540, 430), (610, 400), (640, 350)], [24, 16, 8]), ([(300, 450), (370, 560), (420, 640)], [36, 22, 8]), ([(520, 430), (600, 600), (640, 760), (760, 960)], [36, 28, 20, 8]))
            boden(s, 1420, .12)
        elif art == "kasu-2":
            huegel(s, (330, 260, .16, 420), (230, 760, .22, 380))
            kiefer(s, [(300, 420, 140), (640, 330, 140), (260, 820, 130), (560, 950, 130)], [(480, 300, 152), (740, 420, 146), (230, 500, 146), (420, 560, 142), (200, 900, 140), (700, 760, 146), (420, 1010, 142)],
                   ([(930, 1640), (860, 1380), (720, 1180), (610, 960), (640, 700), (520, 500), (480, 310)], [150, 118, 92, 70, 52, 34, 10]), ([(640, 700), (720, 560), (740, 430)], [34, 22, 8]), ([(540, 540), (380, 590), (230, 510)], [32, 22, 8]), ([(620, 960), (440, 900), (200, 910)], [40, 26, 8]), ([(625, 850), (690, 810), (700, 770)], [26, 16, 8]), ([(660, 1060), (540, 1060), (420, 1020)], [32, 20, 8]))
        else:
            kiefer(s, [(620, 170, 120), (860, 330, 120), (160, 1180, 120)], [(760, 190, 130), (880, 240, 130), (560, 220, 120), (840, 480, 122), (130, 1060, 130), (230, 1290, 134), (110, 1400, 124)],
                   ([(1010, 120), (860, 260), (700, 260), (560, 226)], [76, 52, 34, 9]), ([(880, 250), (870, 380), (840, 480)], [34, 24, 8]), ([(-30, 1580), (90, 1420), (130, 1240), (130, 1070)], [76, 54, 36, 9]), ([(100, 1400), (180, 1350), (230, 1295)], [32, 20, 8]))
            band(s, 492, 800, 6, "rot", "akayoroshi")
    elif m == 2:
        if art == "tane":
            bluehend(s, "pflaume", [(250, 1290, 112), (720, 1330, 116), (800, 460, 108), (540, 1180, 92, 20, .85)], [(380, 1130, 30, -80), (690, 300, 32, -90), (860, 700, 30, 0), (130, 1130, 30, 190)],
                     ([(1010, 1220), (800, 1180), (620, 1060), (420, 1060), (200, 1180), (90, 1160)], [104, 78, 58, 44, 28, 12]), ([(860, 1190), (850, 900), (780, 640), (700, 330)], [54, 38, 24, 9]))
            grasmueckenbild(s, 96, 466, 1.42)
        elif art == "kasu-1":
            bluehend(s, "pflaume", [(420, 1080, 134), (640, 820, 120), (270, 760, 112), (560, 480, 104, 40, .85), (690, 1230, 108, 20, .85)], [(230, 480, 32, -90), (760, 570, 32, -40), (450, 240, 32, -85), (820, 1040, 30, 10), (150, 960, 28, 190)],
                     ([(120, 1640), (250, 1360), (460, 1160), (520, 900), (440, 650), (460, 270)], [140, 108, 80, 54, 32, 9]), ([(500, 1080), (330, 900), (250, 700), (230, 510)], [42, 30, 20, 8]), ([(520, 900), (700, 780), (750, 600)], [36, 24, 8]))
        elif art == "kasu-2":
            bluehend(s, "pflaume", [(620, 330, 126), (330, 420, 116), (720, 690, 118), (450, 790, 108, 30, .85), (240, 980, 110)], [(180, 280, 32, 200), (820, 900, 32, 40), (560, 1040, 32, 80), (150, 1200, 30, 110), (460, 180, 30, -90)],
                     ([(1010, 120), (820, 240), (600, 440), (390, 640), (280, 880), (170, 1180)], [128, 96, 70, 50, 32, 9]), ([(660, 380), (420, 330), (210, 290)], [38, 26, 8]), ([(560, 480), (690, 640), (800, 870)], [42, 28, 8]), ([(400, 630), (500, 850), (555, 1010)], [32, 22, 8]))
        else:
            bluehend(s, "pflaume", [(200, 560, 110), (812, 1190, 112), (800, 360, 108), (240, 1180, 104, 20, .85)], [(240, 280, 32, -90), (840, 830, 30, 0), (120, 880, 30, 190), (620, 1390, 32, 90)],
                     ([(-30, 1560), (130, 1300), (150, 980), (220, 640), (240, 310)], [110, 80, 54, 34, 9]), ([(110, 1330), (360, 1400), (620, 1350), (800, 1200)], [46, 36, 26, 10]), ([(1010, 640), (880, 560), (800, 420), (790, 230)], [62, 42, 26, 8]))
            band(s, 505, 780, -6, "rot", "akayoroshi")
    elif m == 3:
        if art == "hikari":
            bluehend(s, "kirsche", [(210, 230, 116), (470, 190, 112), (740, 240, 118), (340, 460, 118), (620, 470, 122), (850, 500, 104), (140, 520, 100)], [(480, 640, 30, 90), (760, 680, 30, 80), (230, 680, 30, 100)],
                     ([(-20, 420), (200, 350), (460, 350), (720, 380), (1000, 330)], [58, 48, 42, 36, 30]), ([(400, 350), (470, 480), (480, 620)], [26, 18, 8]), ([(700, 380), (750, 520), (762, 660)], [26, 18, 8]))
            blaetter(s, (300, 330, 70, 90, 26), (560, 340, 60, 90, 26), (880, 340, 110, 90, 26), ton=.5)
            # Vorhang in Rot und Weiß: jede Bahn ein Strich
            oben = lambda x: 832 + 52 * math.sin((x + 10) / 996 * math.pi)
            for i in range(5):
                x = 104 + i * 192
                y = oben(x)
                st([(x - 2, y), (x + 8, y + 290), (x - 6, y + 575)], [98, 104, 110], 1.0, .10, .8, "R", ende=.2, rund=False)
                st([(x - 2, y + 4), (x + 8, y + 290), (x - 6, y + 571)], [94, 100, 106], .22, 0, 1.4, "R", rund=False)
            for i in range(6):
                x = 8 + i * 192
                y = oben(x)
                st([(x, y + 40), (x + 12, y + 300), (x - 4, y + 555)], [3, 7, 2], .32, .15, .8, seed=i)
            st([(-20, oben(-20)), (240, oben(240) + 6), (488, oben(488)), (740, oben(740) + 6), (1000, oben(1000))], [15, 19, 15, 19, 15], 1.15, .10, .6)
            for i in range(10):
                x = 8 + i * 96
                st([(x - 5, oben(x) - 20), (x + 6, oben(x) + 26)], [7, 9, 5], 1.1, 0, .5)
        elif art == "kasu-1":
            bluehend(s, "kirsche", [(330, 1060, 132), (650, 880, 126), (360, 640, 124), (700, 470, 120), (560, 1240, 110, 20, .85)], [(170, 860, 30, 200), (560, 250, 32, -80), (190, 480, 30, 210), (820, 700, 30, 10), (300, 1300, 30, 120)],
                     ([(1000, 1600), (860, 1310), (800, 1040), (690, 780), (690, 560), (580, 280)], [140, 108, 80, 54, 32, 9]), ([(810, 1080), (580, 1060), (330, 1120)], [50, 34, 10]), ([(700, 800), (500, 700), (330, 600), (210, 500)], [42, 30, 20, 8]))
            blaetter(s, (480, 1070, 100, 84, 24), (560, 730, 250, 84, 24), (720, 330, 290, 0.1, 1), ton=.5)
        elif art == "kasu-2":
            bluehend(s, "kirsche", [(280, 300, 124), (560, 370, 128), (790, 560, 114, 20, .85), (440, 640, 122), (700, 870, 116)], [(140, 520, 30, 160), (600, 780, 30, 60), (420, 890, 30, 100), (840, 1090, 32, 70), (820, 330, 30, -30)],
                     ([(-30, 90), (160, 180), (400, 260), (620, 480), (720, 720), (820, 1050)], [120, 92, 66, 46, 30, 9]), ([(300, 220), (360, 470), (420, 700), (425, 860)], [40, 30, 20, 8]), ([(560, 400), (700, 430), (810, 360)], [34, 22, 8]))
            blaetter(s, (330, 380, 140, 84, 24), (650, 560, 210, 84, 24), ton=.5)
            boden(s, 1400, .12)
        else:
            bluehend(s, "kirsche", [(210, 330, 112), (770, 300, 118), (170, 820, 100, 10, .85), (220, 1220, 116), (770, 1210, 120)], [(500, 170, 32, -80), (840, 640, 30, 20), (490, 1390, 32, 80), (130, 1020, 28, 180)],
                     ([(1010, 160), (780, 180), (500, 220), (230, 230), (140, 480), (160, 760)], [72, 54, 40, 30, 22, 9]), ([(840, 180), (880, 420), (845, 620)], [32, 22, 8]), ([(-30, 1400), (240, 1330), (500, 1350), (780, 1290), (1010, 1360)], [70, 54, 42, 38, 34]))
            band(s, 497, 780, 6, "rot", "miyoshino")
    elif m == 4:
        if art == "tane":
            th = np.linspace(0, math.tau, 80, endpoint=False)
            s.fleck(np.stack([540 + 205 * np.cos(th), 560 + 205 * np.sin(th)], 1), .0)
            r0 = np.hypot(XX - 540, YY - 560)
            s.D += (np.clip(r0 - 204, 0, 1) * np.exp(-np.clip(r0 - 204, 0, None) / 95) * .42 * (.6 + .7 * WOLKE)).astype(np.float32)  # Der Mond ist ausgespart
            glyzinien(s, [([(1010, 110), (780, 190), (520, 130), (240, 180), (-30, 130)], [74, 56, 42, 34, 28])], [(110, 330, 620, 48), (870, 330, 420, 46)], [(640, 80, 170), (420, 100, 170), (230, 100, 150)])
            kuckucksbild(s, 920, 470, .96, True)
        elif art == "kasu-1":
            glyzinien(s, [([(1010, 90), (760, 200), (500, 130), (250, 220), (90, 420)], [104, 78, 56, 38, 10])], [(250, 470, 640, 54), (510, 380, 900, 60), (760, 470, 560, 54)], [(860, 95, 220), (640, 70, 200), (380, 105, 200), (170, 120, 170)])
        elif art == "kasu-2":
            glyzinien(s, [([(-30, 150), (240, 120), (480, 220), (720, 150), (900, 320)], [104, 78, 56, 38, 10])], [(200, 400, 860, 58), (460, 480, 620, 54), (730, 430, 780, 58)], [(110, 80, 200), (340, 70, 200), (600, 110, 200), (840, 75, 170)])
        else:
            glyzinien(s, [([(1010, 130), (740, 180), (480, 130), (220, 200), (-30, 150)], [84, 62, 48, 38, 30])], [(180, 420, 760, 50), (800, 400, 880, 52)], [(880, 110, 170), (600, 80, 160), (380, 110, 160), (90, 80, 160)])
            band(s, 492, 830, -5, "rot")
    elif m == 5:
        if art == "tane":
            halme(s, (190, 1080, 120, 420, 40, .8), (330, 1080, 400, 560, 40, .6), (640, 1000, 560, 380, 42, .85), (780, 1000, 880, 420, 42, .65), (470, 1060, 480, 640, 36, .5))
            stiele(s, [(290, 1080), (280, 800), (280, 560)], [(700, 1000), (710, 700), (700, 420)], b=15)
            irisbl(s, 280, 520, .92)
            irisbl(s, 700, 370, 1.0)
            wasser(s, (60, 1140, 330), (560, 1120, 360), (90, 1500, 300), (560, 1480, 260), (420, 1390, 260))
            for a, b_ in ((((1010, 1030), (720, 1120), (430, 1200)), 112), (((-40, 1190), (270, 1280), (610, 1380)), 118)):
                s.leer(rohr(a, [b_, b_, b_], 8), 3)
                n = senkrecht(np.array(a, float))
                for i, (z, b, t) in enumerate(((-.30, .34, .62), (.02, .28, .42), (.32, .34, .80))):  # je Bohle ein trockener Zug
                    st([np.array(q) + n[l] * b_ * z for l, q in enumerate(a)], [b_ * b] * 3, t, .36, .6, ende=.25, rund=False, seed=i)
            for x, y, h in ((560, 1090, 230), (800, 1010, 290), (170, 1160, 320), (470, 1260, 250)):
                s.leer(rohr([(x, y), (x + 3, y + h)], [52, 52], 4), 0)
                st([(x, y), (x + 3, y + h * .5), (x - 2, y + h)], [46, 48, 44], 1.25, .12, .6, ende=.35)
        elif art == "kasu-1":
            wasser(s, (60, 1420, 380), (520, 1450, 380), (240, 1510, 420))
            halme(s, (200, 1420, 110, 640, 46, .85), (300, 1420, 420, 860, 44, .6), (460, 1420, 500, 420, 48, .9), (640, 1420, 860, 700, 48, .8), (760, 1420, 900, 960, 42, .5), (380, 1420, 250, 1000, 40, .5))
            stiele(s, [(330, 1420), (310, 1000), (300, 620)], [(620, 1420), (650, 1100), (670, 900)], b=16)
            irisbl(s, 300, 560, 1.12)
            irisbl(s, 680, 830, 1.02)
        elif art == "kasu-2":
            wasser(s, (90, 1430, 360), (500, 1410, 400), (300, 1500, 420))
            halme(s, (760, 1420, 880, 520, 48, .85), (640, 1420, 520, 760, 46, .6), (500, 1420, 420, 330, 48, .9), (320, 1420, 110, 780, 46, .8), (230, 1420, 90, 1020, 40, .5), (560, 1420, 700, 980, 40, .5))
            stiele(s, [(660, 1420), (680, 1000), (690, 540)], [(380, 1420), (320, 1150), (300, 960)], b=16)
            irisbl(s, 690, 490, 1.12)
            irisbl(s, 300, 900, 1.02)
        else:
            wasser(s, (60, 1430, 380), (520, 1460, 380))
            halme(s, (170, 1420, 70, 760, 44, .8), (260, 1420, 330, 900, 40, .55), (760, 1420, 900, 640, 46, .85), (690, 1420, 650, 960, 40, .55))
            stiele(s, [(220, 1420), (200, 1000), (200, 540)], [(730, 1420), (770, 1100), (780, 700)], b=15)
            irisbl(s, 200, 490, .92)
            irisbl(s, 782, 640, .92)
            band(s, 490, 830, 6, "rot")
    elif m == 6:
        if art == "tane":
            stiele(s, [(480, 1640), (470, 1420), (480, 1240)], b=20)
            rosenblatt(s, (460, 1420, 170, 330), (490, 1440, 12, 330), (390, 1060, -160, 300), (560, 1050, -18, 310))
            rosen(s, (475, 1130, 246))
            schmetterling(s, 320, 450, 172, -28, 1.0)
            schmetterling(s, 690, 330, 146, 26, .66)
        elif art == "kasu-1":
            stiele(s, [(330, 1640), (420, 1300), (440, 1000), (560, 640), (620, 480)], b=20)
            rosenblatt(s, (400, 1400, 170, 290), (420, 1390, 8, 330), (330, 900, -150, 290), (560, 860, 4, 310), (560, 640, 200, 230))
            rosen(s, (400, 1060, 236), (640, 430, 164, -80, .84))
        elif art == "kasu-2":
            stiele(s, [(690, 1640), (610, 1340), (640, 1160), (480, 800), (430, 560)], b=20)
            rosenblatt(s, (600, 1420, 168, 330), (650, 1430, 14, 280), (520, 900, 176, 310), (330, 340, -130, 230), (560, 380, -30, 260), (600, 930, -14, 270))
            rosen(s, (650, 1180, 178, 20, .88), (420, 560, 238))
        else:
            stiele(s, [(180, 1640), (220, 1430), (230, 1260)], [(730, 1640), (780, 1200), (740, 760), (740, 480)], b=17)
            rosenblatt(s, (210, 1440, 10, 260), (190, 1060, -110, 230), (770, 860, 20, 230), (780, 1160, 15, 200), (760, 1320, 165, 200), (650, 330, -140, 240), (820, 320, -40, 200))
            rosen(s, (220, 1230, 186), (750, 440, 182))
            band(s, 505, 830, -6, "blau", h=820)
    elif m == 7:
        K = {"stiel": ("zug", 6, .85), "kleeblatt": ("fleck", .62, "D", 1.3, .8), "klee": ("fleck", 1.0, "R"), "klee2": ("fleck", .55, "R")}
        kl = lambda *q: [male_teile(s, klee(*z), K) for z in q]
        if art == "tane":
            kl(([(1000, 1100), (880, 640), (660, 320), (400, 210)], 15, 28, .55, 1), ([(-20, 900), (90, 620), (280, 440)], 10, 27, .55, 1))
            boden(s, 1400, .16, False)
            eberbild(s, 922, 730, .90, True)
            kl(([(40, 1560), (280, 1490), (520, 1500), (760, 1450)], 11, 26, .5, 1))
        elif art == "kasu-1":
            kl(([(140, 1620), (190, 1100), (330, 600), (640, 240)], 20, 33, .55, 1), ([(260, 1620), (430, 1180), (640, 880), (850, 760)], 15, 31, .55, 1), ([(400, 1620), (590, 1380), (820, 1240)], 10, 30, .55, 1))
        elif art == "kasu-2":
            kl(([(-20, 160), (240, 200), (490, 420), (610, 880)], 19, 32, .55, 1), ([(-20, 470), (140, 610), (270, 890), (300, 1250)], 15, 31, .55, 1), ([(1000, 380), (880, 640), (850, 1010)], 13, 30, .55, 1))
        else:
            kl(([(90, 1620), (120, 1140), (190, 700), (400, 250)], 20, 30, .55, 1), ([(900, 1620), (870, 1140), (800, 700), (600, 230)], 20, 30, .55, -1))
            band(s, 495, 840, 6, "rot")
    elif m == 8:
        if art == "hikari":
            a = np.radians(np.linspace(118, 118 + 352, 26))  # Ensō: der Mond in einem einzigen Zug
            st([(500 + 285 * math.cos(z), 530 + 285 * math.sin(z)) for z in a], [50, 74, 66, 58, 54, 48, 34], 1.15, .10, .8, ende=.62)
            huegel(s, (470, 780, .30, 620), (330, 250, .95, 640))
            gras_(s, (190, 1560, 410, .20, 1), (330, 1560, 510, .22, 1), (760, 1570, 370, -.18, -1))
        elif art == "tane":
            huegel(s, (430, 250, .26, 560), (300, 760, .85, 660))
            gaensezug(s, (600, 130, 30), (700, 176, 34), (790, 236, 38), (850, 316, 42), (500, 150, 28))
            for x, y, g, z in ((400, 390, .52, 1), (70, 770, .60, 0)):
                gansbild(s, x, y, g, z == 1)
            gras_(s, (200, 1560, 390, .20, 1), (760, 1570, 480, -.20, -1))
        elif art == "kasu-1":
            huegel(s, (360, 780, .24, 560), (240, 220, .85, 620))
            gras_(s, (180, 1570, 980, .18, 1), (330, 1580, 1150, .20, 1), (560, 1580, 820, .16, 1), (120, 1580, 640, .24, 1))
        else:
            # Wind über dem Moor: Alles biegt sich zu einer Seite, dahinter nur Nebel
            for i, (x0, y, x1, b, t) in enumerate(((40, 900, 700, 46, .10), (330, 1010, 1010, 60, .13), (-20, 1150, 640, 70, .15), (420, 1290, 1010, 54, .20))):
                st([(x0, y), ((x0 + x1) / 2, y - 16), (x1, y + 6)], [b * .3, b, b * .3], t, .10, 1.6, ende=.4, seed=i)
            gras_(s, (690, 1540, 800, -.52, -1), (800, 1560, 960, -.46, -1), (900, 1540, 620, -.50, -1), (560, 1570, 520, -.56, -1))
            wasser(s, (80, 1470, 380), (420, 1530, 460))
    elif m == 9:
        if art == "tane":
            stiele(s, [(200, 1640), (250, 1200), (250, 800), (330, 430)], b=15)
            kikublatt(s, (240, 1330, 185, 220), (250, 1080, 20, 250), (250, 640, 190, 210), (270, 640, -5, 230), (230, 1420, 5, 210))
            kiku(s, (290, 880, 190, "w"), (390, 390, 160, "r"))
            tasse(s)
        elif art == "kasu-1":
            stiele(s, [(560, 1640), (480, 1300), (500, 900), (600, 460)], b=16)
            kikublatt(s, (500, 1390, 175, 270), (520, 1400, 6, 270), (500, 780, 200, 250), (540, 760, -8, 250), (560, 590, 205, 210))
            kiku(s, (460, 1070, 238, "w"), (620, 420, 176, "r"))
        elif art == "kasu-2":
            stiele(s, [(380, 1640), (520, 1330), (560, 1100), (420, 640)], b=16)
            kikublatt(s, (500, 1400, 178, 260), (540, 1390, 0, 260), (510, 870, 5, 260), (480, 880, 185, 260))
            kiku(s, (600, 1130, 200, "r"), (420, 560, 234, "w"))
        else:
            stiele(s, [(150, 1640), (190, 1200), (200, 800), (200, 460)], [(770, 1640), (800, 1340), (818, 1140)], b=14)
            kikublatt(s, (200, 930, 185, 160), (205, 960, -10, 170), (200, 740, 195, 170), (205, 760, -14, 170), (800, 1360, 172, 190), (800, 1360, 4, 160), (170, 1430, 5, 200))
            kiku(s, (188, 440, 148, "r"), (830, 1120, 142, "w"), (180, 1180, 136, "w"))
            band(s, 502, 780, -6, "blau", h=800)
    elif m == 10:
        if art == "tane":
            aeste(s, ([(1010, 1640), (880, 1260), (890, 860), (800, 520), (850, 200), (800, -30)], [170, 128, 98, 76, 60, 52]), ([(820, 580), (640, 400), (420, 330), (200, 250)], [56, 38, 26, 9]))
            ahorn(s, (190, 250, 138, 170, "R", 1.05), (440, 220, 128, -70, "R", .8), (640, 460, 120, 110, "R", 1.05), (810, 330, 118, 30, "R", 1.1), (330, 440, 108, 80, "D", .55), (880, 1130, 110, 60, "R", .95), (560, 1500, 96, -30, "R", .9))
            hirschbild(s, 20, 560, .88)
            boden(s, 1440, .14, False)
        elif art == "kasu-1":
            ahorn(s, (420, 600, 330, 74, "R", 1.05), (740, 1080, 170, 110, "D", .7), (260, 1230, 150, 60, "R", .85))
        elif art == "kasu-2":
            aeste(s, ([(1010, 150), (800, 260), (560, 240), (300, 340)], [96, 68, 44, 9]), ([(620, 250), (560, 440), (620, 640)], [40, 26, 8]), ([(840, 250), (850, 420), (800, 560)], [34, 22, 8]))
            ahorn(s, (290, 380, 180, 100, "R", 1.05), (560, 300, 150, 60, "R", .75), (820, 600, 178, 80, "R", 1.0), (590, 710, 180, 95, "D", .7), (260, 860, 160, 120, "R", .9), (470, 1160, 176, 75, "R", 1.05), (760, 1140, 150, 40, "D", .5), (240, 1360, 140, 150, "R", .85))
        else:
            ahorn(s, (190, 350, 168, 100, "R", 1.05), (790, 320, 170, 70, "R", .8), (160, 790, 146, 130, "D", .6), (850, 800, 146, 60, "R", 1.05), (210, 1230, 172, 70, "R", .9), (770, 1220, 160, 110, "D", .7))
            band(s, 497, 800, 6, "blau")
    elif m == 11:
        if art == "kasu":
            gewitter(s)
        elif art == "hikari":
            aeste(s, ([(1010, 1200), (900, 700), (940, 340), (860, -30)], [130, 98, 76, 64]), ([(930, 330), (700, 170), (430, 150), (-30, 80)], [54, 38, 28, 18]))
            ruten(s, (130, 110, 640, 0), (290, 135, 380, .02), (440, 160, 260, 0), (600, 170, 190, 0), (740, 200, 170, .02))
            boden(s, 1420, .16)
            wasser(s, (40, 1100, 260), (30, 1190, 220), (720, 1230, 240))
            dichterbild(s, 262, 462, .92)
            froschbild(s, 66, 1180, .74)
        elif art == "tane":
            aeste(s, ([(1010, 1640), (890, 1240), (930, 860), (840, 480), (890, -30)], [150, 118, 92, 74, 62]), ([(860, 480), (640, 250), (360, 190), (-30, 130)], [54, 38, 28, 18]))
            ruten(s, (120, 150, 420, 0), (270, 180, 300, .02), (430, 215, 230, 0), (590, 240, 200, 0), (740, 350, 260, 0))
            schwalbenbild(s, 430, 860, .86, -52)
            schwalbenbild(s, 640, 1330, .34, 34, 5)
            schwalbenbild(s, 250, 1390, .24, -20, 9)
        else:
            aeste(s, ([(-30, 1640), (110, 1240), (70, 860), (150, 480), (100, -30)], [150, 118, 92, 74, 62]), ([(130, 470), (360, 230), (640, 180), (1010, 110)], [54, 38, 28, 18]))
            ruten(s, (250, 330, 960, 0), (720, 190, 1130, .01), (860, 160, 820, 0), (410, 220, 210, 0), (570, 195, 190, 0))
            band(s, 490, 860, -5, "rot")
    else:
        if art == "hikari":
            paulownie(s, [(190, 1360, 190, 130), (790, 1370, 190, 50), (490, 1340, 226, 90)], [(210, 1360, 230, 2, 32, -.1), (490, 1390, 250, 3, 32, 0), (770, 1370, 220, 2, 32, .1)])
            phoenixbild(s, 40, 300, .80)
        elif art == "kasu-1":
            paulownie(s, [(640, 880, 250, 25), (400, 980, 350, 108)], [(520, 960, 720, 4, 56, .10)])
        elif art == "kasu-2":
            paulownie(s, [(700, 760, 270, 40), (270, 1010, 270, 145), (560, 1080, 300, 80)], [(320, 1030, 580, 4, 47, -.06), (670, 790, 560, 4, 47, .06)])
        else:
            paulownie(s, [(250, 780, 226, 155), (730, 770, 226, 30), (260, 1130, 226, 120), (720, 1130, 226, 60), (490, 1000, 262, 90)], [(270, 800, 440, 3, 42, -.08), (710, 790, 440, 3, 42, .08), (490, 1020, 760, 4, 52, 0)])
            if art == "kasu-3":
                st([(60, 1490), (300, 1470), (560, 1490), (780, 1474)], [40, 58, 50, 30], .95, .18, .8, "R", ende=.4)


def boden(s, y, ton, striche=True):
    x = np.linspace(90, 890, 40)
    p = np.concatenate([np.stack([x, y - 16 * np.sin((x - 90) / 800 * math.pi) - 14], 1), np.stack([x, y + 34 * np.sin((x - 90) / 800 * math.pi) + 4 * np.sin(x / 40)], 1)[::-1]])
    s.fleck(p, ton, rand=.2, wolke=.6, v=3)
    for x0, y0, x1, w in () if not striche else ((60, y + 74, 500, 26), (540, y + 40, 760, 16)):
        s.strich([(x0, y0), ((x0 + x1) / 2, y0 - 12), (x1, y0 + 6)], [6, w, 4], .28, .35, .6, ende=.3)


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


def gewitter(s):
    """Hingeworfene Wolken, Regen und ein Blitz in einem einzigen Zug"""
    s.fleck(np.array([(-30, -30), (W + 30, -30), (W + 30, 1500), (-30, 1500)], float), .75, verlauf=lambda x, y: np.clip(1.15 - y / 640, 0, 1.15) ** 1.2, wolke=.9, rand=0)
    for i, (p, w, t) in enumerate((([(-60, 250), (240, 330), (560, 250), (800, 300)], (90, 170, 150, 30), .75), ([(1040, 90), (760, 170), (420, 110), (120, 170)], (120, 190, 170, 40), .95), ([(1030, 330), (820, 400), (600, 370)], (90, 120, 24), .70), ([(-40, 60), (260, 40), (520, 70)], (100, 150, 60), 1.0), ([(60, 430), (240, 470), (430, 440)], (24, 74, 12), .45))):
        s.strich(p, w, t, .16, 1.6, ende=.45, seed=i)
    for i in range(46):
        x, y, l = s.r.uniform(60, 980), s.r.uniform(440, 1320), s.r.uniform(80, 210)
        s.strich([(x, y), (x - l * .15, y + l * .5), (x - l * .30, y + l)], [2, 5, 1.5], s.r.uniform(.25, .7), .10, .4, ende=.4, seed=i)
    zacken = (((900, -70), (670, 300), (478, 604)), (56, 70, 52)), (((474, 600), (570, 588), (676, 562)), (54, 46, 40)), (((684, 556), (530, 800), (356, 1062)), (52, 58, 40)), (((352, 1056), (440, 1046), (528, 1026)), (42, 36, 30)), (((534, 1020), (410, 1240), (262, 1490)), (40, 36, 3))
    for p, w in zacken:
        s.leer(rohr(p, w, 10), 6, 2)
    for i, (p, w) in enumerate(zacken):  # fünf schnelle Züge mit scharfen Ecken
        s.strich(p, w, 1.15, .10, .7, "R", ende=.42, seed=i)
    s.R = np.minimum(s.R, 1.25)
    cx, cy = 724, 1230  # Donnertrommel: ein Kreis in einem Zug, darin drei Wirbel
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

SIEGEL = {"01-kasu-2": (78, 1460), "03-kasu-1": (78, 1460), "06-kasu-2": (78, 1460), "10-tane": (78, 1460), "11-tane": (78, 1460), "12-hikari": (812, 64)}  # sonst unten rechts


def male(k):
    s = Blatt(int(k[:2]) * 7 + len(k))
    szene(s, k)
    x, y = SIEGEL.get(k, (812, 1460))
    s.leer(np.array([(x - 6, y - 6), (x + 92, y - 6), (x + 92, y + 92), (x - 6, y + 92)]), 0, 1)
    return s.fertig(EIGEN.get(k, ZEICHEN[int(k[:2])]), x, y)


QUELLEN = """Kartendesign „Tusche“: 48 WebP-Dateien (dazu klein/), Pinselstriche in Tusche, Zinnober und Indigo auf Papier

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/tusche.py; Schrift in den Siegeln: Noto Serif CJK, SIL Open Font License 1.1
"""

if __name__ == "__main__":
    aufruf("tusche", male, QUELLEN)
