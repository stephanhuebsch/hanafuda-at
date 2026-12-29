"""Kartendesign „Porzellan“: Kobaltblau unter der Glasur, Eisenrot und Gold darauf, wie auf Imari-Porzellan.

    python tools/kartendesigns/porzellan.py                 schreibt vendor/cards-porzellan
    python tools/kartendesigns/porzellan.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Es gibt nur drei Farben und das Weiß des Scherbens. Alles andere ist verdünnt: Rosa ist wenig Rot, Hellblau wenig Kobalt. Zuerst zieht der
Pinsel die Umrisse, dann füllt eine Lavierung sie, die bis an den Rand fließt und sich dort sammelt. Beim Brennen läuft das Kobalt unter
der Glasur leicht aus, Rot und Gold liegen scharf obenauf. Das Bild steht in einem geschweiften Fenster, ringsum läuft eine Ranke, die im
Kobalt ausgespart ist. Formen aus natur.py. Braucht numpy, scipy und pillow.
"""
import math
import haltungen
from natur import *
from werkstoff import *

STR1, STR2 = rausch(26, 1, sx=.5, sy=5, okt=3), rausch(150, 2, okt=3)  # Spuren des breiten Pinsels
LINKS, RECHTS, OBEN, UNTEN = 92, W - 92, 104, H - 104


class Scherben:
    def __init__(self, seed=0):
        self.K, self.R, self.G = (np.zeros((H, W), np.float32) for _ in range(3))
        self.r = np.random.default_rng(seed + 40)
        self.seed = seed

    def leer(self, p, k=None, m=None):
        """Darunter bleibt weißes Porzellan"""
        if m is None:
            k = kasten(p, 2)
            if not k:
                return
            m = maske_in(p, k, 2)
        o = (slice(k[1], k[3]), slice(k[0], k[2]))
        for z in (self.K, self.R, self.G):
            z[o] *= 1 - m

    def lav(self, p, ton, ziel="K", verlauf=None, fuge=0, k=None, m=None):
        """Lavierung: fließt bis an den Umriss und sammelt sich dort. fuge: So viel bleibt am Rand weiß"""
        if m is None:
            k = kasten(p, 4)
            if not k:
                return
            m = maske_in(p, k, 2)
        o = (slice(k[1], k[3]), slice(k[0], k[2]))
        d = nd.distance_transform_edt(np.pad(m > .5, 1))[1:-1, 1:-1].astype(np.float32)
        if fuge:
            m = np.clip(d - fuge + .5, 0, 1)
            d = np.maximum(d - fuge, 0)
        t = ton * (.66 + .40 * STR2[o] + .32 * (STR1[o] - .5)) + ton * .40 * np.exp(-d / 4.5)
        if verlauf is not None:
            t = t * verlauf(XX[o], YY[o])
        z = getattr(self, ziel)
        z[o] = z[o] * (1 - m) + t * m

    def lin(self, p, w, ton=1., ziel="K", zu=False):
        """Pinsellinie, atmet in der Breite und läuft an den Enden spitz aus"""
        p = np.asarray(p, float)
        if zu:
            p = np.concatenate([p, p[:1]])
        l = laenge(p)
        k = kasten(p, w + 3)
        if l[-1] < 3 or not k:
            return
        s = np.arange(0, l[-1], 1.5)
        q = np.stack([np.interp(s, l, p[:, i]) for i in (0, 1)], 1)
        r = np.random.default_rng(int(abs(p[0, 0] * 3 + p[0, 1] * 5)))
        n = len(s)
        b = w * (.82 + .45 * nd.gaussian_filter1d(r.random(n), 14, mode="nearest"))
        if not zu:
            b = b * np.clip(np.minimum(np.arange(n) + 3, n - np.arange(n) + 1) / 12, .25, 1)
        x0, y0, x1, y1 = k
        im = Image.new("L", ((x1 - x0) * 3, (y1 - y0) * 3))
        d = ImageDraw.Draw(im)
        for (x, y), e in zip((q - [x0, y0]) * 3, b * 1.5):
            d.ellipse((x - e, y - e, x + e, y + e), fill=255)
        a = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
        z = getattr(self, ziel)
        o = (slice(y0, y1), slice(x0, x1))
        if ziel == "G":  # Gold deckt, was darunter liegt
            self.K[o] *= 1 - a * .8
            self.R[o] *= 1 - a * .8
        z[o] = np.maximum(z[o], a * ton)

    def brennen(self):
        """Glasur und Licht"""
        K, R, G = self.K, self.R, self.G
        w1, w2 = rausch(60, 3) - .5, rausch(60, 4) - .5
        K = nd.map_coordinates(nd.gaussian_filter(K, 1.0), [YY + w1 * 4, XX + w2 * 4], order=1, mode="nearest")
        K = .88 * K + .17 * nd.gaussian_filter(K, 5)
        b = np.ones((H, W, 3), np.float32) * hexf("#f4f7f6") * (.965 + .05 * rausch(420, 20, okt=2))[..., None]
        b = b * (1 - nd.gaussian_filter(K, 18)[..., None] * np.array([.09, .06, .02], np.float32))
        b = b * np.exp(-np.clip(K, 0, 1.7)[..., None] * np.array([2.35, 1.62, .62], np.float32) * (1 + .10 * (rausch(7, 22) - .5))[..., None])
        b = b * np.exp(-nd.gaussian_filter(R, .6)[..., None] * np.array([.17, 1.55, 2.0], np.float32))
        g = np.clip(nd.gaussian_filter(G, .55), 0, 1)
        hx, hy = np.gradient(nd.gaussian_filter(G, 1.2))
        gg = .84 + .46 * rausch(120, 24, sx=1.6, sy=.7, okt=2) + .10 * (rausch(3, 25) - .5)
        b = misch(b, np.clip(hexf("#cf9c3a") * (gg - (hx + hy) * 1.7)[..., None], 0, 1), g)
        # In der Glasur spiegelt sich ein Fenster; am Rand ist sie gewölbt
        u = XX * .94 + YY * .34 + (rausch(300, 26) - .5) * 46
        gl = nd.gaussian_filter((((u > 205) & (u < 300)) | ((u > 318) & (u < 352))).astype(np.float32), 5) * np.clip(1 - (YY - 90) / 980, 0, 1) * .10
        k = np.clip(1 - RAND / 16, 0, 1)
        b = b + gl[..., None]
        b = b * (1 - .40 * k ** 2)[..., None] + (.20 * np.exp(-((RAND - 13) / 4.5) ** 2) * (1 - (XX / W + YY / H) / 2))[..., None]
        return bild(b)


# ---------------------------------------------------------------- Rand
def fenster(e):
    p = []
    x0, x1, y0, y1 = LINKS - e, RECHTS + e, OBEN - e, UNTEN + e
    q = 66
    for cx, cy, sx, sy in ((x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1), (x0, y0, 1, 1)):
        a = [(cx + sx * q * 1.55, cy), (cx + sx * q * 1.18, cy + sy * q * .42), (cx + sx * q * .74, cy + sy * q * .36), (cx + sx * q * .62, cy + sy * q * .62), (cx + sx * q * .36, cy + sy * q * .74), (cx + sx * q * .42, cy + sy * q * 1.18), (cx, cy + sy * q * 1.55)]
        a = [tuple(z) for z in spline(a, 8)]
        p += a if sx * sy < 0 else a[::-1]
    return np.array(p)


INNEN, BILD = maske(fenster(0), 2), maske(fenster(-12), 2)  # das Motiv endet an der feinen Linie


def rahmen(s):
    for z in (s.K, s.R, s.G):
        z *= BILD
    ganz = (0, 0, W, H)
    s.lav(None, 1.18, k=ganz, m=1 - INNEN)
    im = Image.new("L", (W * 2, H * 2))
    d = ImageDraw.Draw(im)
    voll = lambda p: d.polygon([tuple(z * 2) for z in np.asarray(p)], fill=255)
    def ranke(a, b, n, seite):
        """Wellenranke von a nach b mit einem Blattpaar oder einer Blüte in jedem Bogen"""
        a, b = np.array(a, float), np.array(b, float)
        l = np.hypot(*(b - a))
        u = (b - a) / l
        v = np.array([-u[1], u[0]])
        t = np.linspace(0, 1, n * 24 + 1)
        c = a + (b - a) * t[:, None] + v * (np.sin(t * math.pi * n) * 15 * seite)[:, None]
        voll(rohr(c[::6], [6.5]))
        g = math.degrees(math.atan2(u[1], u[0]))
        for i in range(n):
            m = a + (b - a) * (i + .5) / n
            z = seite * (1 if i % 2 == 0 else -1)
            if i % 2 == 0:
                m = m - v * z * 6
                for j in range(6):
                    w = math.radians(j * 60 + g)
                    voll(feder(m[0] + 5 * math.cos(w), m[1] + 5 * math.sin(w), math.degrees(w), 19, 15, 0, .72))
            else:
                w = g + 90 * -z
                for q in (-48, 48):
                    voll(feder(*(m + v * z * 13), w + q, 36, 17, q / 300))
    x, y = 45, 52
    for e in (y, H - y):
        ranke((150, e), (W - 150, e), 7, 1 if e == y else -1)
    for e in (x, W - x):
        ranke((e, 162), (e, H - 162), 13, -1 if e == x else 1)
    aus = np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255
    s.K *= 1 - aus * (1 - INNEN) * .93
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):  # Ecken in Eisenrot mit einer goldgefassten Blüte
        p = kreis(cx, cy, 136, 120)
        s.leer(p)
        s.lav(p, 1.05, "R")
        for q in (136, 125):
            s.lin(kreis(cx, cy, q, 120), 3.4, 1, "G", True)
        a = math.degrees(math.atan2(H / 2 - cy, W / 2 - cx))
        a = 45 * (1 if (cx == 0) == (cy == 0) else -1) + (0 if cx == 0 else 180)
        for i in (-2, 2, -1, 1, 0):
            f = feder(cx + 14 * math.cos(math.radians(a + i * 19)), cy + 14 * math.sin(math.radians(a + i * 19)), a + i * 19, 94, 32)
            s.leer(f)
            s.lav(f, .10, "R")
            s.lin(f, 2.4, 1, "G", True)
    for e, w in ((0, 7), (-12, 2.4)):
        s.lin(fenster(e), w, 1.15, "K", True)
    s.lin(fenster(8), 4, 1, "G", True)


# ---------------------------------------------------------------- Glasur der Teile: Farbe, Dichte, Umriss (Farbe, Breite), Verlauf (Grund, Spitze), Fuge
def T(ziel, ton, linie="K", b=2.8, v=None, fuge=0, ltz=1.08):
    return (ziel, ton, linie, b, v, fuge, ltz)


stil(pflaume="korin", kirsche="schmal", rose="schale", kiku="strahl", iris="schmal")
GLASUR = {
    "rachen": T("R", 1.2, None),
    "ast": T("K", .72), "pflaume": T("R", 1.0, None, v=(.72, 1.12), fuge=1.6), "kelch": T("K", .9, None), "kern": T("G", 1, None), "staub": T("G", 1, None), "herz": T("R", .8, None),
    "kirsche": T("R", .20, "R", 2.4, (1.7, .7)), "blatt": T("K", .62, "K", 2.6, (1.2, .75)), "blatt2": T("K", .40, "K", 2.6, (1.2, .7)), "glyzinie": T("K", .30, "K", 2.4, (1.3, .5)), "glyzinie2": T("K", 1.02, None, fuge=.8),
    "iris": T("K", 1.02, "K", 2.6, (.62, 1.15)), "dom": T("K", .34, "K", 2.6, (1.2, .7)), "mal": T("G", 1, None), "irisherz": T("K", .15, "K", 2.4), "schwert": T("K", .58, "K", 2.8, (1.25, .7)), "schwert2": T("K", .34, "K", 2.6),
    "rose0": T("R", 1.06, None, v=(.8, 1.1), fuge=1.4), "rose1": T("R", .78, None, v=(.7, 1.15), fuge=1.4), "rose2": T("R", .46, "R", 1.8, (.6, 1.2)), "rose3": T("R", .16, "R", 1.8, (.5, 1.3)),
    "kleeblatt": T("K", .60, "K", 2.2, (1.2, .8)), "klee": T("R", .96, None, fuge=1), "klee2": T("R", .30, "R", 1.6), "wedel": T("K", .16, "K", 1.8), "gras": T("K", .5, "K", 2.2),
    "kiku0": T("G", .85, "R", 2.2), "kiku1": T("G", .85, "R", 2.2), "kiku2": T("G", .80, "R", 2.0), "kiku3": T("G", .75, "R", 1.8), "ahorn": T("R", 1.0, None, v=(.8, 1.1)), "weide": T("K", .62, "K", 1.8, (1.2, .7)),
    "glocke": T("K", .32, "K", 2.2, (.6, 1.5)), "glocke2": T("K", 1.1, None), "knospe": T("G", .9, "K", 1.8),
    "bein": T("K", .8, "K", 2), "schenkel": T("K", .06), "rumpf": T("K", .05), "hand": T("K", .10, v=(1.6, .5)), "arm": T("K", 1.02, "K", 2.4), "deck0": T("K", .24), "deck1": T("K", .10, "G", 2.4), "bug": T("K", .06), "schwanz": T("K", .12), "schweif": T("K", 1.05, "K", 2.4),
    "hals": T("K", .05), "halsschwarz": T("K", 1.1, "K", 2.4), "kopf": T("K", 1.15, "K", 2.4), "krone": T("R", 1.25, None), "schnabel": T("G", .95, "K", 2.2), "auge": T("K", 1.6, None), "glanz": T("K", 0, None),
    "koerper": T("K", .52), "bauch": T("K", .06), "schwinge": T("K", .95, "G", 2.4), "braue": T("K", 0, None), "streif": T("K", 1, None),
    "falter": T("G", .85, "K", 2.4), "falter2": T("R", .92, "K", 2.4), "falterfleck": T("K", 1.25, None), "falterauge": T("K", .1, None), "leib": T("K", 1.3, None),
    "fell": T("G", .62, "K", 3.2), "fell2": T("G", .85, "K", 3), "huf": T("K", 1.3, None), "borste": T("K", 1.1, "K", 1.6), "ruessel": T("R", .35, "K", 2.4), "nase": T("K", 1.4, None), "hauer": T("K", 0, "K", 2.2), "ohr": T("G", .8, "K", 2.6), "ohrinnen": T("R", .3, None),
    "wedelw": T("K", 0, "K", 2), "wedelr": T("G", .8, "K", 2.4), "latz": T("K", 0, "K", 2), "geweih": T("K", .30, "K", 2.4), "schnauze": T("K", 0, "K", 2), "tupfen": T("K", 0, None), "kehle": T("R", 1.05, None),
    "frosch": T("K", .42), "frosch2": T("K", .72), "froschbauch": T("K", .04), "froschfleck": T("K", 1.1, None),
    "schirm": T("R", 1.0, "K", 2.6), "schirm2": T("K", .05, "K", 2.6), "knauf": T("K", 1.2, None), "stock": T("K", 1.1, None), "fuss": T("K", .04, "K", 2), "geta": T("K", 1.1, None), "hose": T("K", .95, "K", 2.8), "gewand": T("R", .98, "K", 3), "gewand2": T("R", 1.2, "K", 3),
    "guertel": T("G", .9, "K", 2.4), "kragen": T("K", .03, "K", 2.2), "saum": T("G", .95, "K", 2.4), "haut": T("R", .05, "K", 2.4), "haar": T("K", 1.4, None), "ohr2": T("R", .10, "K", 2), "hut": T("K", 1.3, "K", 2.4), "hutband": T("K", .8, "K", 2), "mund": T("R", 1.2, None), "bart": T("K", 1.4, None),
    "schweif2": T("G", .9, None), "augenring": T("G", 1, None), "augenkern": T("K", 1.3, None), "schuppe": T("G", .8, "R", 2), "mantel": T("R", .8, "G", 2.2), "kamm": T("R", 1.05, None), "lappen": T("R", 1.15, None),
    "schale": T("R", 1.02, "G", 3), "schale2": T("R", 1.2, "G", 3), "fussring": T("R", 1.25, None), "schaleinnen": T("R", .85, "G", 2.6), "sake": T("K", .05, "G", 2.8), "tomoe": T("R", 1.1, None),
}
STRICH = {"nadel": ("K", 1.1), "faden": ("G", 1), "stiel": ("K", .95), "ader": ("W", 1), "rippe": ("W", 1), "irisader": ("K", 1.5), "halm": ("K", .95), "falte": ("G", 1), "strich": ("K", 1.1), "maul": ("K", 1.3), "streif": ("K", 1), "fuehler": ("K", 1.1), "braue2": ("K", 1.3), "lid": ("K", 1.3), "kiel": ("G", 1), "korn": ("R", 1.1)}


def lauf(p, ri, a, b):
    """Verlauf entlang der Wuchsrichtung, a am Grund, b an der Spitze"""
    u = np.array([math.cos(math.radians(ri)), math.sin(math.radians(ri))])
    t = p @ u
    lo, hi = t.min(), t.max() + 1e-6
    return lambda x, y: a + (b - a) * np.clip((x * u[0] + y * u[1] - lo) / (hi - lo), 0, 1)


def male_teile(s, teile, farben=None, weg=()):
    for t in teile:
        if t.art in weg:
            continue
        p = np.asarray(t.p, float)
        if t.breite:
            ziel, ton = {**STRICH, **{k: v for k, v in (farben or {}).items() if len(v) == 2}}.get(t.art, ("K", 1.05))
            b = max(t.breite * .8, 2.2)
            if ziel == "W":  # im Blau ausgespart
                k = kasten(p, b + 3)
                if k and laenge(p)[-1] > 3:
                    s.leer(None, k, maske_in(rohr(p[:: max(1, len(p) // 6)] if len(p) > 6 else p, [b, b * .5]), k, 3) * .85)
            else:
                s.lin(p, b, ton, ziel)
            continue
        if t.art == "schrift":
            s.leer(p)
            continue
        ziel, ton, li, b, v, fuge, ltz = {**GLASUR, **(farben or {})}.get(t.art, T("R", 2))
        s.leer(p)
        if ton:
            s.lav(p, ton, ziel, lauf(p, t.ri, *v) if v else None, fuge)
        if li:
            s.lin(p, b, ltz if li != "G" else 1, li, True)


# ---------------------------------------------------------------- Zutaten
def zweige(s, *q, ton=.66):
    """Äste als ein Stück mit gemeinsamem Umriss, darauf Striche für die Rinde"""
    m = np.zeros((H, W), np.float32)
    for p, w in q:
        r = rohr(p, w, rund=True)
        k = kasten(r, 2)
        if k:
            o = (slice(k[1], k[3]), slice(k[0], k[2]))
            m[o] = np.maximum(m[o], maske_in(r, k, 2))
    ganz = (0, 0, W, H)
    s.leer(None, ganz, m)
    s.lav(None, ton, k=ganz, m=m)
    d = nd.distance_transform_edt(m > .5) + nd.distance_transform_edt(m <= .5)
    s.K = np.maximum(s.K, np.clip(3.0 - d, 0, 1).astype(np.float32) * 1.12)
    for p, w in q:
        c = gleich(spline(p, 14), 1)
        n = senkrecht(c)
        b = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w)
        i = 14.
        while i < len(c) - 14:
            j = int(i)
            if b[j] > 24:
                for z in (-.24, .20):
                    a = c[j] + n[j] * b[j] * (z + s.r.uniform(-.06, .06))
                    e = c[min(j + 20, len(c) - 1)] + n[j] * b[j] * (z + s.r.uniform(.02, .12))
                    s.lin([a, (a + e) / 2 + n[j] * 3, e], 2.6, 1.1)
            i += s.r.uniform(26, 44)


def kiefer(s, *q):
    for x, y, b, h in q:
        P = polster(x, y, b, h)
        p = P[0].p
        s.leer(p)
        s.lav(p, .60, verlauf=lambda xx, yy: np.clip(1.30 - (y - yy) / (h * 1.45), .42, 1.3))
        s.lin(p, 3.8, 1.1, "K", True)
        for t in P[1:]:
            s.lin(t.p, 2.7, 1.1)
        s.lin([(x - b * .26, y - h * .80), (x, y - h * .90), (x + b * .26, y - h * .80)], 3.4, 1, "G")


def wolken(s, *q):
    """Goldene Wolkenstreifen"""
    for x, y, l in q:
        for i, (dx, dy, u) in enumerate(((0, 0, l), (l * .22, -24, l * .62), (l * .12, 24, l * .5))):
            s.lin([(x + dx + u * t, y + dy + 4 * math.sin(t * 9 + i)) for t in np.linspace(0, 1, 16)], 9, 1, "G")


def wellen(s, y0, ton=.20, stufe=.05, r=56):
    """Seigaiha, das Muster aus Wellenbögen, bis zum unteren Rand"""
    z = 0
    y = y0
    while y - r < UNTEN:
        for i in range(-1, int(W / (r * 2)) + 2):
            x = i * r * 2.0 + (z % 2) * r
            p = kreis(x, y, r, 60)
            s.leer(p)
            s.lav(p, ton + stufe * z)
            for q, w in ((r - 2, 4), (r * .73, 2.6), (r * .50, 2.6), (r * .27, 2.6)):
                s.lin([(x + q * math.cos(a), y + q * math.sin(a)) for a in np.linspace(math.pi, math.tau, 30)], w, 1.0)
        z += 1
        y += r * .58


def boden(s, y, ton=.30):
    """Ein Hauch Boden: laviert, mit ein paar Grashalmen"""
    p = np.concatenate([np.stack([np.linspace(60, 916, 40), y + 10 * np.sin(np.linspace(0, 7, 40) + s.seed)], 1), [(916, H), (60, H)]])
    s.leer(p)
    s.lav(p, ton, verlauf=lambda xx, yy: np.clip(1.4 - (yy - y) / 160, .3, 1.4))
    s.lin(p[:40], 3.4, 1.05)


def graeser(s, *q):
    for x, y, h in q:
        for w, l in ((-112, .8), (-98, 1.05), (-84, 1.0), (-70, .78)):
            s.lin(feder(x, y, w, h * l, 8, .12 if w > -90 else -.12)[:22], 3.6, 1.0)


def band(s, x, y, dreh, farbe, gedicht=None, h=850, b=196):
    p = streifen(x, y, h, b, dreh)
    s.leer(streifen(x, y, h + 14, b + 14, dreh))
    s.lav(p, *{"rot": (1.06, "R"), "blau": (1.30, "K")}[farbe])
    s.lin(p, 5, 1, "G", True)
    i = streifen(x, y, h - 34, b - 34, dreh)
    s.lin(i, 2.6, 1, "G", True)
    if gedicht:
        male_teile(s, schrift(gedicht, x, y, h * .87, b * .72, dreh))


def bluetenast(s, art, blueten, knospen, *aeste):
    alle = list(aeste)
    for x, y, *_ in blueten:
        z = zweig_zu((x, y), aeste, 24, 16)
        alle += [z] if z else []
    for x, y, r, w in knospen:
        z = zweig_zu((x - r * .5 * math.cos(math.radians(w)), y - r * .5 * math.sin(math.radians(w))), aeste, 18, 12)
        alle += [z] if z else []
    zweige(s, *alle)
    for q in knospen:
        male_teile(s, knospe(*q, art))
    for i, (x, y, r, *n) in enumerate(blueten):
        f = pflaumenbluete if art == "pflaume" else kirschbluete
        male_teile(s, f(x, y, r, i * 31 % 72, neig(*n) if n else None), {"faden": ("G", 1)} if art == "pflaume" else {"faden": ("R", 1), "staub": T("G", 1, None)})


# ---------------------------------------------------------------- Die Karten
def szene(s, k):
    m, art = int(k[:2]), k[3:]
    if m == 1:
        if art == "hikari":
            p = kreis(628, 450, 186, 90)
            s.lav(p, .98, "R")
            s.lin(kreis(628, 450, 194, 90), 3.6, 1, "G", True)
            wolken(s, (140, 1010, 250), (560, 236, 210))
            wellen(s, 1290)
            zweige(s, ([(930, 1400), (870, 1200), (806, 1105), (815, 1010), (770, 920)], [92, 62, 46, 34, 20]))
            kiefer(s, (790, 930, 112, 76), (690, 1024, 92, 62), (812, 1140, 104, 66), (222, 1270, 122, 78), (330, 1340, 98, 58))
            male_teile(s, setze(kranichflug(), 458, 745, .72, -2, um=(490, 740)))
        elif art == "kasu-1":
            wolken(s, (560, 300, 240), (130, 640, 200))
            boden(s, 1370)
            zweige(s, ([(200, 1420), (280, 1200), (420, 1010), (390, 790), (500, 590), (480, 400)], [104, 84, 68, 52, 38, 20]), ([(410, 1000), (590, 930), (720, 950)], [46, 34, 18]), ([(395, 800), (270, 710), (200, 730)], [38, 28, 16]), ([(425, 850), (560, 740), (680, 700)], [40, 30, 16]))
            kiefer(s, (490, 410, 178, 120), (230, 690, 150, 104), (680, 640, 158, 106), (700, 910, 160, 108), (230, 1040, 142, 98), (560, 1170, 170, 112), (330, 1350, 150, 98))
        elif art == "kasu-2":
            wellen(s, 1240)
            wolken(s, (130, 250, 220), (560, 1130, 230))
            zweige(s, ([(930, 330), (760, 400), (580, 360), (400, 450), (250, 420)], [100, 78, 60, 40, 20]), ([(610, 370), (530, 600), (590, 820), (480, 1010)], [62, 48, 34, 18]), ([(575, 780), (710, 880), (770, 970)], [36, 26, 16]), ([(535, 600), (390, 680), (310, 760)], [36, 26, 16]), ([(540, 730), (620, 730), (680, 690)], [32, 24, 14]))
            kiefer(s, (770, 360, 170, 114), (490, 310, 160, 108), (240, 420, 150, 104), (290, 740, 158, 106), (680, 640, 150, 100), (770, 960, 150, 100), (470, 1020, 170, 114))
        else:
            wolken(s, (130, 260, 200))
            boden(s, 1410)
            zweige(s, ([(930, 540), (760, 480), (560, 530), (330, 460), (200, 490)], [92, 70, 52, 36, 18]), ([(150, 1460), (190, 1240), (260, 1090), (210, 940)], [80, 60, 42, 20]), ([(840, 510), (850, 720), (790, 880)], [46, 34, 18]))
            kiefer(s, (740, 420, 150, 104), (240, 440, 140, 98), (790, 880, 118, 84), (220, 940, 116, 82), (190, 1190, 120, 84), (740, 1360, 170, 112), (400, 1420, 150, 98))
            band(s, 500, 800, 6, "rot", "akayoroshi")
    elif m == 2:
        if art == "tane":
            wolken(s, (130, 260, 230))
            bluetenast(s, "pflaume", [(740, 420, 120), (720, 930, 118), (300, 1310, 118), (740, 1340, 112, 30, .8)], [(330, 1060, 36, 200), (530, 1290, 34, 80), (640, 220, 36, -80), (800, 680, 32, 0)],
                       ([(930, 1230), (780, 1160), (590, 1120), (400, 1150), (200, 1090)], [100, 78, 60, 42, 20]), ([(720, 1140), (800, 850), (750, 580), (680, 270)], [56, 42, 32, 18]))
            male_teile(s, setze(haltungen.grasmuecke("flug"), 130, 610, 1.14), {"deck0": T("K", .82, "G", 2.4), "deck1": T("K", .30, "G", 2.4), "schwanz": T("K", .8), "hand": T("K", .95, "K", 2.2), "arm": T("K", .55, "K", 2.2), "bug": T("K", .7)})
        elif art == "kasu-1":
            wolken(s, (540, 270, 260))
            boden(s, 1420)
            bluetenast(s, "pflaume", [(420, 1130, 146), (650, 850, 130), (300, 700, 124), (640, 1290, 116, 20, .85), (600, 460, 112, 40, .85)], [(250, 350, 38, -90), (770, 580, 36, -30), (190, 960, 34, 190), (800, 1060, 36, 20), (470, 290, 36, -80)],
                       ([(210, 1480), (290, 1290), (430, 1130), (530, 910), (500, 660), (510, 370)], [116, 92, 72, 54, 38, 18]), ([(470, 1060), (340, 870), (260, 640), (250, 410)], [48, 36, 26, 16]), ([(530, 910), (700, 790), (740, 630)], [42, 30, 18]))
        elif art == "kasu-2":
            wolken(s, (120, 300, 220), (130, 1200, 200))
            boden(s, 1420)
            bluetenast(s, "pflaume", [(590, 1080, 146), (310, 830, 128), (650, 610, 130), (350, 460, 110, -40, .85)], [(530, 230, 38, -90), (790, 840, 36, 0), (190, 610, 36, 190), (800, 1230, 36, 40), (770, 400, 36, -60), (420, 1090, 34, 150)],
                       ([(830, 1480), (730, 1290), (580, 1100), (430, 910), (480, 660), (530, 280)], [116, 92, 72, 54, 38, 18]), ([(480, 720), (340, 600), (310, 430)], [42, 30, 18]), ([(620, 1130), (780, 960), (720, 720), (740, 470)], [46, 34, 26, 16]))
        else:
            pass
            bluetenast(s, "pflaume", [(230, 1190, 122), (740, 1220, 130), (210, 640, 108, 20, .85), (760, 540, 116)], [(240, 300, 36, -90), (770, 270, 36, -80), (800, 840, 34, 10), (490, 1350, 36, 90), (160, 900, 32, 180)],
                       ([(140, 1480), (200, 1260), (170, 960), (230, 640), (230, 340)], [96, 74, 54, 36, 18]), ([(200, 1320), (470, 1340), (720, 1280), (900, 1320)], [48, 38, 40, 48]), ([(900, 950), (790, 780), (780, 540), (770, 310)], [56, 42, 30, 16]))
            band(s, 500, 790, -6, "rot", "akayoroshi")
    elif m == 3:
        if art == "hikari":
            bluetenast(s, "kirsche", [(230, 260, 124), (500, 220, 118), (760, 270, 122), (350, 500, 124), (630, 500, 126), (190, 690, 112), (800, 690, 112), (470, 750, 116)], [(630, 720, 34, 90), (320, 740, 32, 110)],
                       ([(60, 460), (280, 390), (520, 370), (740, 420), (930, 390)], [56, 46, 42, 38, 34]), ([(430, 370), (430, 610)], [34, 18]), ([(670, 400), (750, 600)], [30, 18]))
            oben = lambda x: 890 + 34 * np.sin((x - 40) / 900 * math.pi)
            x = np.linspace(70, 906, 80)
            falte = lambda xx, yy: .84 + .26 * np.cos(xx / 31.0)
            for a, b, q in ((0, 210, (1.12, "K")), (210, 300, (.05, "K")), (300, 700, (1.02, "R"))):
                p = np.concatenate([np.stack([x, oben(x) + a], 1), np.stack([x, oben(x) + b], 1)[::-1]])
                s.leer(p)
                s.lav(p, *q, verlauf=falte)
                s.lin(np.stack([x, oben(x) + b], 1), 3, 1.1)
            for i in range(9):  # Falten
                q = 88 + i * 100
                s.lin(spline([(q, oben(q) + 330), (q + 10, oben(q) + 440), (q - 4, oben(q) + 580)], 8), 3, 1, "G")
            for i in range(4):
                q = 188 + i * 200
                male_teile(s, chrysantheme(q, oben(q) + 106, 74, i * 9), {z: T("G", 1, None, fuge=1.2) for z in ("kiku0", "kiku1", "kiku2", "kiku3")})
            s.lin(np.stack([x, oben(x)], 1), 15, 1, "G")
        elif art == "kasu-1":
            wolken(s, (130, 280, 220), (140, 1380, 200))
            bluetenast(s, "kirsche", [(340, 1130, 140), (650, 920, 132), (370, 740, 128), (690, 480, 124), (620, 1300, 118, 20, .85), (360, 420, 110, 30, .85)], [(190, 640, 34, 200), (550, 250, 36, -80), (190, 950, 34, 180), (800, 1110, 34, 10)],
                       ([(930, 1500), (830, 1270), (800, 1000), (670, 770), (690, 520), (590, 280)], [120, 94, 74, 54, 38, 18]), ([(805, 1060), (580, 1070), (340, 1130)], [52, 38, 24]), ([(680, 780), (500, 690), (360, 520)], [44, 32, 20]))
        elif art == "kasu-2":
            wolken(s, (600, 260, 220), (620, 1390, 200))
            bluetenast(s, "kirsche", [(600, 1150, 140), (290, 960, 130), (650, 750, 130), (320, 570, 126), (300, 1290, 118, -20, .85), (640, 390, 112, -30, .85)], [(470, 240, 36, -90), (790, 580, 34, -10), (170, 760, 34, 190), (800, 1000, 34, 10)],
                       ([(50, 1440), (220, 1220), (420, 1090), (440, 830), (390, 590), (450, 280)], [120, 94, 72, 54, 38, 18]), ([(420, 1100), (620, 1140), (790, 1070)], [48, 36, 20]), ([(440, 820), (610, 710), (640, 490)], [44, 32, 20]))
        else:
            pass
            bluetenast(s, "kirsche", [(220, 440, 114), (750, 430, 120), (200, 840, 108, 10, .85), (770, 860, 108, -10, .85), (250, 1220, 120), (740, 1250, 124)], [(500, 240, 36, -70), (480, 1390, 36, 90), (810, 640, 32, 0), (160, 1030, 32, 180)],
                       ([(930, 300), (730, 260), (480, 290), (230, 240)], [72, 52, 38, 20]), ([(60, 1360), (260, 1320), (510, 1360), (750, 1300), (930, 1340)], [72, 58, 44, 40, 32]), ([(260, 250), (150, 560), (180, 850)], [38, 28, 18]), ([(800, 280), (830, 590), (790, 850)], [38, 28, 18]))
            band(s, 497, 820, 6, "rot", "miyoshino")
    elif m == 4:
        def laube(ranke, blaetter, trauben):
            c = spline(ranke[0], 40)
            an = lambda x: c[int(np.argmin(np.abs(c[:, 0] - x)))]
            for x, y, l, r, n in trauben:
                a = an(x)
                s.lin(spline([a, ((a[0] + x) / 2 + 8, (a[1] + y) / 2), (x, y + r)], 8), 5, 1.05)
            zweige(s, ranke)
            for x, w, l in blaetter:
                male_teile(s, fieder(*an(x), w, l, 4, .40, .14 if w < 90 else -.14))
            for x, y, l, r, n in sorted(trauben, key=lambda q: -q[1]):
                male_teile(s, glyzinie(x, y, l, r, n))
        if art == "tane":
            p = kreis(330, 560, 200, 90)
            s.lav(p, .30, "G")
            s.lin(p, 4, 1, "G", True)
            wolken(s, (570, 1420, 200))
            laube(([(930, 200), (740, 250), (520, 190), (260, 240), (50, 200)], [70, 54, 44, 36, 32]), [(800, 110, 180), (600, 100, 170), (400, 80, 170), (200, 100, 170)], [(130, 420, 420, 40, 0), (700, 430, 330, 38, 0), (820, 410, 760, 44, -.01)])
            male_teile(s, setze(haltungen.kuckuck("ruft"), 96, 700, .90), {"koerper": T("K", .95), "hand": T("K", 1.05, "K", 2.4), "arm": T("K", .80), "deck0": T("K", .45), "deck1": T("K", .22, "G", 2.4), "bug": T("K", .60), "schwanz": T("K", 1.0)})
        elif art == "kasu-1":
            wolken(s, (580, 1290, 230))
            laube(([(930, 190), (710, 250), (470, 180), (220, 240), (50, 210)], [84, 66, 52, 40, 32]), [(790, 100, 210), (580, 80, 200), (340, 100, 200), (170, 80, 180)], [(240, 420, 720, 46, .02), (500, 390, 930, 52, 0), (740, 440, 700, 46, -.02)])
        elif art == "kasu-2":
            wolken(s, (640, 1430, 190))
            laube(([(50, 200), (250, 260), (500, 190), (740, 260), (930, 220)], [84, 66, 52, 40, 32]), [(170, 80, 200), (390, 100, 200), (640, 80, 200), (800, 100, 180)], [(210, 430, 760, 46, .02), (440, 400, 560, 46, 0), (690, 420, 920, 52, 0)])
        else:
            laube(([(930, 230), (710, 190), (480, 250), (260, 200), (50, 240)], [78, 60, 48, 38, 32]), [(780, 100, 190), (580, 100, 170), (360, 80, 170), (190, 90, 180)], [(210, 420, 740, 44, .02), (770, 420, 800, 44, -.02)])
            band(s, 497, 830, -5, "rot")
    elif m == 5:
        bl = lambda *q: [male_teile(s, schwert(*z)) for z in q]
        def ir(*q):
            for x, y, r, w, u in q:
                p = rohr([(x + (x - 488) * -.10, u), (x, y + 40)], [22, 18])
                s.leer(p)
                s.lav(p, .34)
                s.lin(p, 2.6, 1.05, "K", True)
            for x, y, r, w, u in q:
                male_teile(s, irisbluete(x, y, r, w))
        if art == "tane":
            wolken(s, (130, 260, 220), (610, 200, 200))
            bl((170, 1200, -86, 700, 58, .04), (340, 1200, -94, 780, 60, -.03), (530, 1200, -84, 700, 58, .05), (690, 1200, -96, 820, 60, -.04), (820, 1200, -82, 620, 56, .06))
            ir((320, 580, 156, -4, 1200), (660, 450, 164, 5, 1200))
            wellen(s, 1210, .16, .04, 48)
            def brett(a, b, w):
                a, b = np.array(a, float), np.array(b, float)
                n = senkrecht(np.array([a, b]))[0] * w / 2
                p = np.array([a + n, b + n, b - n, a - n])
                s.leer(p)
                s.lav(p, .70, "G")
                s.lin(p, 3.6, 1.15, "K", True)
                for u in (-.45, .05, .5):
                    s.lin([a + n * u + (b - a) * .05, a + n * u + (b - a) * .5], 2.4, 1.05)
                    s.lin([a + n * u + (b - a) * .56, a + n * u + (b - a) * .95], 2.4, 1.05)
            def pfosten(x, y, h):
                p = np.array([(x - 27, y), (x + 27, y), (x + 27, y + h), (x - 27, y + h)])
                s.leer(p)
                s.lav(p, .90)
                s.lin(p, 3.2, 1.15, "K", True)
                e = kreis(x, y, 28, 30, .44)
                s.leer(e)
                s.lav(e, .8, "G")
                s.lin(e, 3, 1.15, "K", True)
            pfosten(610, 1090, 260)
            brett((930, 1060), (420, 1220), 108)
            pfosten(800, 1190, 340)
            brett((50, 1210), (610, 1390), 112)
            pfosten(200, 1170, 340)
            pfosten(540, 1300, 260)
        elif art == "kasu-1":
            wolken(s, (560, 270, 230))
            bl((150, 1420, -86, 900, 64, .04), (320, 1420, -92, 800, 62, -.02), (500, 1420, -86, 1040, 66, .02), (810, 1420, -94, 880, 62, -.03), (670, 1420, -88, 620, 60, .03))
            ir((330, 560, 176, -5, 1420), (660, 800, 174, 5, 1420))
            bl((230, 1420, -96, 500, 60, -.05), (420, 1420, -84, 440, 58, .05), (580, 1420, -94, 320, 54, -.03), (750, 1420, -86, 380, 58, .04))
            wellen(s, 1400, .18, .06, 48)
        elif art == "kasu-2":
            wolken(s, (130, 270, 230))
            bl((150, 1420, -86, 720, 62, .05), (310, 1420, -92, 980, 66, -.02), (480, 1420, -88, 1100, 66, .02), (690, 1420, -92, 820, 64, -.03), (820, 1420, -92, 1020, 64, -.04))
            ir((650, 540, 176, 5, 1420), (320, 830, 172, -5, 1420))
            bl((220, 1420, -92, 400, 58, -.03), (410, 1420, -86, 370, 56, .04), (560, 1420, -92, 560, 60, -.03), (760, 1420, -86, 490, 60, .04))
            wellen(s, 1400, .18, .06, 48)
        else:
            wolken(s, (370, 230, 230))
            bl((160, 1420, -86, 860, 62, .04), (290, 1420, -92, 660, 60, -.02), (690, 1420, -88, 720, 60, .03), (820, 1420, -93, 920, 62, -.03))
            ir((230, 560, 138, -5, 1420), (745, 640, 138, 5, 1420))
            bl((220, 1420, -92, 420, 58, -.03), (410, 1420, -88, 320, 54, .03), (600, 1420, -92, 330, 54, -.03), (760, 1420, -88, 420, 58, .03))
            wellen(s, 1400, .18, .06, 48)
            band(s, 492, 840, 6, "rot")
    elif m == 6:
        laub_ = lambda *q: [male_teile(s, rosenlaub(x, y, w, l)) for x, y, w, l in q]
        rosen = lambda *q: [male_teile(s, pfingstrose(x, y, r, i * 25 + 12, neig(*n) if n else None, 5 + i)) for i, (x, y, r, *n) in enumerate(q)]
        def stiel(*p):
            p = rohr(p, [24, 20])
            s.leer(p)
            s.lav(p, .6)
            s.lin(p, 2.8, 1.08, "K", True)
        if art == "tane":
            wolken(s, (130, 260, 200))
            boden(s, 1420)
            stiel((430, 1470), (450, 1250))
            laub_((430, 1320, 165, 300), (470, 1320, 15, 300), (390, 1040, -160, 300), (550, 1040, -20, 300), (410, 950, -115, 260), (530, 950, -65, 260))
            rosen((470, 1110, 238))
            for x, y, g, w, o in ((310, 470, 168, -30, 1.0), (670, 390, 148, 26, .66)):
                male_teile(s, setze([Teil(a.art, a.p * g, a.ri, a.breite and a.breite * g * 1.3) for a in falter(o)], x, y, 1, w))
        elif art == "kasu-1":
            wolken(s, (130, 320, 220))
            boden(s, 1420)
            stiel((490, 1470), (490, 1150), (570, 520))
            laub_((470, 1380, 172, 280), (450, 910, -150, 290), (550, 880, -10, 270), (550, 610, 200, 250), (580, 580, -30, 230))
            rosen((450, 1080, 226), (580, 450, 158, -80, .84))
        elif art == "kasu-2":
            wolken(s, (610, 250, 200), (120, 1190, 150))
            boden(s, 1430)
            stiel((450, 1470), (510, 1150), (450, 680))
            laub_((450, 1380, 180, 280), (470, 1400, 10, 280), (490, 920, 165, 280), (430, 500, -140, 250), (490, 490, -40, 260), (610, 970, -20, 240))
            rosen((580, 1190, 188, 20, .88), (440, 620, 226))
        else:
            boden(s, 1430)
            stiel((270, 1470), (260, 1240))
            stiel((720, 1470), (750, 1050), (700, 510))
            laub_((260, 1380, 180, 250), (280, 1390, 0, 260), (250, 1000, -100, 250), (745, 740, 25, 250), (740, 1100, 20, 250), (740, 1290, 160, 240), (630, 360, -140, 240))
            rosen((280, 1180, 184), (690, 470, 178))
            band(s, 508, 830, -6, "blau", h=800)
    elif m == 7:
        def st(*q):
            for z in q:
                male_teile(s, klee(*z), {"stiel": ("K", 1.0)})
        if art == "tane":
            wolken(s, (130, 280, 210))
            st(([(920, 1200), (800, 800), (620, 490), (350, 340)], 16, 29, .55, 1), ([(70, 980), (170, 720), (350, 540)], 13, 27, .55, 1))
            boden(s, 1330)
            male_teile(s, setze(haltungen.eber("wuehlt"), 896, 800, .84, 0, True))
            st(([(70, 1450), (290, 1390), (530, 1400), (790, 1340)], 15, 27, .55, 1))
        elif art == "kasu-1":
            wolken(s, (130, 300, 230))
            boden(s, 1420)
            st(([(190, 1450), (240, 1050), (360, 640), (610, 330)], 18, 32, .55, 1), ([(300, 1450), (480, 1130), (680, 900), (810, 830)], 13, 30, .55, 1), ([(420, 1450), (620, 1310), (800, 1230)], 9, 30, .55, 1))
        elif art == "kasu-2":
            wolken(s, (600, 300, 230))
            boden(s, 1420)
            st(([(790, 1450), (740, 1050), (610, 640), (370, 330)], 18, 32, .55, -1), ([(680, 1450), (500, 1130), (300, 900), (170, 830)], 13, 30, .55, -1), ([(560, 1450), (370, 1290), (200, 1200)], 9, 30, .55, -1))
        else:
            wolken(s, (370, 230, 230))
            boden(s, 1430)
            st(([(150, 1460), (170, 1100), (220, 720), (390, 340)], 18, 28, .55, 1), ([(830, 1460), (810, 1100), (750, 720), (590, 350)], 18, 28, .55, -1))
            band(s, 495, 870, 6, "rot")
    elif m == 8:
        if art == "hikari":
            m_ = kreis(520, 520, 262, 120)  # der Mond bleibt weiß, der Himmel darum ist laviert
            s.lav(np.array([(60, 60), (916, 60), (916, 1540), (60, 1540)], float), .80, verlauf=lambda xx, yy: np.clip(1.25 - yy / 1500, .25, 1.2))
            s.leer(m_)
            s.lin(kreis(520, 520, 270, 120), 4.4, 1, "G", True)
        wolken(s, *{"hikari": ((130, 640, 230), (610, 380, 200)), "tane": ((620, 950, 190),), "kasu-1": ((130, 300, 240),), "kasu-2": ((600, 280, 230),)}[art])
        h0 = {"hikari": 430, "tane": 400}.get(art, 520)
        for q, (h, ton, mm) in enumerate(((h0 + 70, .30, 290), (h0, .52, 690), (h0 - 150, .85, 340))):
            x = np.linspace(60, 916, 80)
            y = H - 40 - h * np.exp(-((x - mm) / 620) ** 2)
            p = np.concatenate([np.stack([x, y], 1), [(916, H), (60, H)]])
            s.leer(p)
            s.lav(p, ton, verlauf=lambda xx, yy, h=h: np.clip(1.35 - (yy - (H - 40 - h)) / 420, .55, 1.35))
            s.lin(p[:80], 3.6, 1.12)
        def ris(*q):
            for x, y, h, n, a in q:
                t = susuki(x, y, h, n, 7, a)
                c = t[0].p[::4]
                s.leer(rohr(c, [15, 13, 11, 9]))
                s.lin(t[0].p, 4.6, 1, "G")
                male_teile(s, t[1:], {"wedel": T("K", .05, "K", 2.2)})
        if art == "hikari":
            ris((230, 1500, 700, .24, 1), (720, 1500, 620, -.22, 1), (520, 1500, 470, .26, 1))
        elif art == "tane":
            G = {"koerper": T("K", .55), "hand": T("K", 1.02, "K", 2.2), "arm": T("K", .74, "K", 2.2), "deck0": T("K", .40, "K", 2.2), "deck1": T("K", .18, "K", 2), "bug": T("K", .28), "schwanz": T("K", 1), "bauch": T("K", .04), "schnabel": T("R", .9, "K", 2)}
            G["bein"] = T("R", .8, "K", 2)
            for x, y, g, t in ((420, 250, .46, gans(0)), (300, 560, .46, haltungen.gans()), (100, 860, .46, haltungen.gans())):  # sie fallen ins Schilf ein
                male_teile(s, setze(t, x, y, g), G)
            ris((280, 1500, 380, .24, 1), (560, 1500, 450, .24, 1), (800, 1500, 380, -.24, 1))
        elif art == "kasu-1":
            ris((230, 1500, 920, .20, 1), (420, 1500, 1030, .22, 1), (650, 1500, 780, .22, 1), (800, 1500, 620, -.25, 1), (150, 1500, 580, .24, 1))
        else:
            ris((750, 1500, 920, -.20, 1), (550, 1500, 1030, -.22, 1), (330, 1500, 780, -.18, 1), (180, 1500, 620, .25, 1), (830, 1500, 580, -.24, 1))
    elif m == 9:
        rot = {"kiku0": T("R", 1.05, None, fuge=1.4), "kiku1": T("R", .84, None, fuge=1.4), "kiku2": T("R", .55, "R", 1.6), "kiku3": T("R", .25, "R", 1.6)}
        blau = {"kiku0": T("K", .16, "K", 2.4), "kiku1": T("K", .10, "K", 2.4), "kiku2": T("K", .05, "K", 2.2), "kiku3": T("K", .05, "K", 2)}
        ku = lambda *q: [male_teile(s, chrysantheme(x, y, r, x % 25), {"g": {}, "r": rot, "b": blau}[c]) for x, y, r, c in q]
        lb = lambda *q: [male_teile(s, kikulaub(*z)) for z in q]
        def stiel(*p):
            p = rohr(p, [22, 18])
            s.leer(p)
            s.lav(p, .6)
            s.lin(p, 2.8, 1.08, "K", True)
        if art == "tane":
            wolken(s, (600, 330, 210))
            boden(s, 1430)
            stiel((290, 1470), (310, 1100), (270, 680), (370, 420))
            lb((290, 1230, 185, 220), (300, 1090, -15, 240), (280, 650, 190, 190), (290, 700, -10, 210), (290, 1370, 165, 200), (290, 950, 170, 200))
            ku((310, 870, 184, "g"), (390, 400, 150, "r"))
            male_teile(s, schale(590, 1220, 258, -8))
            male_teile(s, [Teil("zeichen", t.p, t.ri) for t in schrift("kotobuki", 592, 1238, 92, 180, -8)], {"zeichen": T("K", 1.3, None)})
        elif art == "kasu-1":
            wolken(s, (130, 330, 210))
            boden(s, 1420)
            stiel((480, 1470), (510, 1100), (550, 440))
            lb((490, 1330, 175, 250), (505, 1330, 8, 250), (510, 790, 195, 230), (530, 810, -15, 230), (540, 590, 195, 200), (550, 590, -20, 200))
            ku((465, 1050, 224, "g"), (560, 460, 174, "r"))
        elif art == "kasu-2":
            wolken(s, (610, 300, 200))
            boden(s, 1430)
            stiel((520, 1470), (550, 1130), (430, 590))
            lb((540, 1390, 5, 240), (500, 880, 10, 240), (470, 890, 180, 240), (390, 500, 215, 300), (490, 500, -40, 300))
            ku((575, 1160, 202, "r"), (440, 610, 218, "b"))
        else:
            boden(s, 1430)
            stiel((250, 1470), (240, 960), (280, 520))
            stiel((735, 1470), (725, 1100))
            lb((240, 960, 195, 170), (250, 920, -20, 200), (262, 740, 200, 170), (735, 1370, 5, 170), (725, 1360, 170, 200), (730, 860, -60, 200), (700, 850, -110, 180), (245, 1390, 165, 160))
            ku((280, 480, 168, "r"), (705, 1090, 180, "g"), (250, 1190, 138, "b"))
            band(s, 512, 810, -6, "blau", h=800)
    elif m == 10:
        FARBE = {"r": T("R", 1.02, None, v=(.8, 1.1)), "b": T("K", .85, None, v=(.7, 1.15)), "g": T("G", .95, "R", 2), "h": T("R", .30, "R", 2.4)}
        ADER = {"b": ("W", 1), "r": ("G", 1), "g": ("R", 1), "h": ("R", 1)}
        ah = lambda *q: [male_teile(s, ahornblatt(x, y, r, w), {"ahorn": FARBE[c], "ader": ADER[c], "rippe": ADER[c]}) for x, y, r, w, c in q]
        if art == "tane":
            wolken(s, (560, 640, 160))
            boden(s, 1420)
            zweige(s, ([(930, 1500), (820, 1190), (850, 830), (750, 530), (800, 260), (740, 60)], [150, 120, 96, 76, 62, 54]), ([(775, 600), (600, 450), (390, 390), (230, 290)], [56, 40, 28, 16]))
            ah((230, 270, 140, -100, "r"), (480, 270, 138, -60, "g"), (760, 280, 132, -20, "r"), (800, 690, 120, 40, "r"))
            male_teile(s, setze(haltungen.hirsch("sprung"), 118, 520, .74), {"geweih": T("K", .30, "K", 2.4)})
            ah((800, 1060, 114, 70, "g"), (180, 1360, 96, -40, "r"), (500, 1390, 90, -140, "b"))
        elif art == "kasu-1":
            wellen(s, 130, .13, .003, 60)  # Blätter treiben auf dem Tatsuta
            ah((290, 330, 184, -80, "r"), (680, 390, 178, -110, "b"), (430, 700, 182, 40, "g"), (740, 820, 168, -10, "r"), (250, 1000, 170, 150, "h"), (560, 1130, 184, -60, "r"), (260, 1310, 130, 20, "b"))
        elif art == "kasu-2":
            wolken(s, (130, 240, 220))
            blaetter = ((330, 480, 160, 110, "r"), (740, 500, 172, 70, "g"), (650, 800, 170, 60, "r"), (250, 840, 150, 100, "b"), (780, 1050, 150, 60, "h"), (400, 1130, 170, 110, "r"), (680, 1330, 150, 70, "b"), (240, 1350, 120, 100, "g"))
            aeste = [([(930, 240), (740, 330), (540, 290), (330, 330), (200, 300)], [80, 60, 44, 28, 14]), ([(600, 300), (510, 540), (560, 780), (500, 1000), (560, 1200)], [44, 34, 26, 18, 10]), ([(515, 560), (380, 660), (180, 690)], [26, 18, 9]),
                     ([(505, 980), (350, 1060), (180, 1210)], [16, 12, 7]), ([(560, 760), (700, 880), (850, 930)], [20, 14, 7])]
            stiele = [zweig_zu((x - .60 * r * math.cos(math.radians(w)), y - .60 * r * math.sin(math.radians(w))), aeste, 12, 7) for x, y, r, w, _ in blaetter]
            zweige(s, *aeste, *[z for z in stiele if z])
            ah(*blaetter)
        else:
            wolken(s, (360, 1420, 250))
            ah((235, 380, 158, -70, "r"), (750, 370, 160, -110, "g"), (190, 790, 140, 160, "b"), (800, 800, 140, 20, "r"), (240, 1190, 160, -60, "g"), (750, 1210, 160, -120, "h"))
            band(s, 497, 810, 6, "blau")
    elif m == 11:
        we = lambda *q: [male_teile(s, weide(x, y, l, n, 58), {"stiel": ("K", .9), "rute": ("K", .9)}) for x, y, l, n in q]
        if art == "kasu":
            s.lav(np.array([(60, 60), (916, 60), (916, 1540), (60, 1540)], float), 1.0, verlauf=lambda xx, yy: np.clip(1.25 - yy / 2600, .6, 1.25))
            for i in range(90):
                x, y, l = s.r.uniform(90, 880), s.r.uniform(420, 1440), s.r.uniform(60, 140)
                p = rohr([(x, y), (x - l * .32, y + l)], [3.4, 1.6])
                s.leer(p)
            for x0, y0, b in ((210, 240, 190), (510, 200, 220), (780, 250, 190), (350, 340, 180), (640, 350, 190)):
                p = spline([(x0 + b * math.cos(a), y0 + b * .56 * math.sin(a) * (1 + .10 * math.sin(a * 5))) for a in np.linspace(0, math.tau, 26, endpoint=False)], 6, True)
                s.leer(p)
                s.lav(p, .34)
                s.lin(p, 4, 1.15, "K", True)
                a = np.linspace(.5, 10.5, 70)
                s.lin(np.stack([x0 + b * .05 * a * np.cos(a), y0 + b * .030 * a * np.sin(a)], 1), 4, 1.0)
            for p in (np.array([(560, 420), (730, 420), (620, 640), (740, 632), (540, 900), (650, 892), (440, 1180), (505, 960), (400, 970), (505, 720), (390, 730)], float), np.array([(400, 735), (440, 760), (300, 960), (360, 955), (190, 1190), (270, 1000), (205, 1005)], float)):
                s.leer(p)  # der Blitz gabelt sich
                s.lav(p, .92, "G")
                s.lin(p, 4.4, 1.15, "R", True)
            for x, y, r0 in ((215, 1330, 104), (760, 1330, 104), (488, 1340, 146)):  # drei Trommeln des Donnergotts
                for f, q in ((1, (1.1, "R")), (.80, (.03, "K"))):
                    p = kreis(x, y, r0 * f, 80)
                    s.leer(p)
                    s.lav(p, *q)
                    s.lin(p, 4, 1, "G", True)
                for i in range(12):
                    a = i * math.tau / 12
                    s.lin(kreis(x + r0 * .90 * math.cos(a), y + r0 * .90 * math.sin(a), 3.4, 12), 6, 1, "G", True)
                male_teile(s, tomoe(x, y, r0 * .69))
        elif art == "hikari":
            zweige(s, ([(930, 1000), (830, 640), (860, 340), (790, 60)], [116, 90, 72, 62]), ([(855, 370), (630, 230), (360, 200), (50, 150)], [52, 38, 28, 18]), ton=.42)
            we((180, 170, 560, 0), (300, 190, 380, .03), (430, 210, 260, 0), (560, 230, 200, 0))
            x = np.linspace(60, 916, 60)
            for i in range(5):
                y = 1080 + i * 44 + 7 * np.sin(x / 60 + i)
                p = np.concatenate([np.stack([x, y], 1), np.stack([x, y + 90], 1)[::-1]])
                s.leer(p)
                s.lav(p, .26 + .07 * (i % 2))
                s.lin(np.stack([x, y], 1), 3, 1.05)
            boden(s, 1280, .62)
            male_teile(s, setze(haltungen.dichter("steht", 13), 262, 512, .82), {"falte": ("G", 1)})
            male_teile(s, setze(frosch(), 110, 1140, .74))
        elif art == "tane":
            wolken(s, (130, 1330, 230))
            zweige(s, ([(930, 1500), (820, 1190), (850, 830), (780, 470), (820, 60)], [140, 112, 90, 74, 64]), ([(800, 480), (590, 270), (340, 220), (50, 170)], [54, 38, 28, 20]), ton=.42)
            zweige(s, ([(850, 880), (640, 960), (400, 940), (170, 1000)], [50, 38, 28, 12]), ton=.42)
            we((170, 180, 560, 0), (310, 210, 320, .03), (480, 240, 260, 0), (640, 310, 220, 0))
            male_teile(s, setze(haltungen.schwalbe("sitzt"), 130, 452, 1.18), {"koerper": T("K", 1.1), "hand": T("K", 1.15, None, fuge=1.4), "arm": T("K", .9), "deck0": T("K", .55), "deck1": T("K", .25, "G", 2.4), "bug": T("K", .8), "schwanz": T("K", 1.15), "bauch": T("K", .04)})
        else:
            zweige(s, ([(50, 1500), (170, 1180), (130, 820), (200, 460), (160, 60)], [130, 104, 84, 70, 60]), ([(185, 440), (380, 240), (640, 210), (930, 150)], [50, 36, 28, 20]), ton=.42)
            we((290, 310, 900, 0), (690, 220, 1020, .02), (820, 190, 780, 0), (440, 240, 340, 0), (570, 230, 230, 0))
            band(s, 507, 860, -5, "rot")
    else:
        def bla(*q):
            for x, y, r, w in q:
                male_teile(s, paulownienblatt(x, y, r, w), {"blatt": T("K", .66, "K", 3, (1.25, .7))})
        ri = lambda *q: [male_teile(s, rispe(*z), {"stiel": ("K", 1.0)}) for z in q]
        if art == "hikari":
            male_teile(s, setze(haltungen.phoenix("kreis"), 96, 300, .74), {"hand": T("K", 1.02, "G", 2.4), "arm": T("R", 1.0, "G", 2.4), "deck0": T("G", .85, "R", 2), "deck1": T("K", .06, "R", 2), "bug": T("R", 1.05, "G", 2.6), "koerper": T("R", 1.0, "R", 2.4), "hals": T("R", 1.0, "R", 2.4), "kopf": T("R", 1.0, "R", 2.4), "schweif": T("K", .95, None), "schweif2": T("K", .45, None), "auge": T("K", 1.6, None)})
            bla((250, 1270, 158, 125), (725, 1280, 162, 55), (485, 1255, 196, 90))
            ri((265, 1270, 190, 2, 28, -.1), (485, 1290, 180, 2, 28, 0), (715, 1275, 160, 2, 27, .1))
        elif art == "kasu-1":
            wolken(s, (130, 330, 210), (620, 270, 180))
            p = kreis(488, 800, 352, 120)  # Medaillon mit blauem Grund, das Blatt darin fast weiß ausgespart
            s.lav(p, 1.0)
            for r0 in (352, 372):
                s.lin(kreis(488, 800, r0, 120), 4.4, 1, "G", True)
            hell = {"blatt": T("K", .12, "K", 3, (1.6, .5)), "rippe": ("K", 1), "ader": ("K", .8)}
            for w, z in ((90, 250), (208, 216), (-28, 216)):  # drei Blätter im Rund
                p = paulownienblatt(488 + 30 * math.cos(math.radians(w)), 830 + 30 * math.sin(math.radians(w)), z, w)
                s.leer(p[0].p)
                male_teile(s, p, hell)
            for z in ((488, 850, 370, 3, 38, 0),):
                male_teile(s, rispe(*z), {"stiel": ("G", 1.0), "glocke": T("K", .22, "K", 2.2, (.6, 1.5))})
        elif art == "kasu-2":
            wolken(s, (130, 270, 220), (600, 1390, 200))
            bla((660, 860, 236, 45), (320, 1010, 236, 140), (550, 1090, 262, 85))
            ri((350, 1030, 520, 4, 41, -.06), (630, 890, 540, 4, 42, .06))
        else:
            bla((280, 850, 204, 150), (700, 840, 212, 35), (310, 1160, 204, 120), (680, 1150, 212, 60), (490, 1010, 236, 90))
            ri((310, 860, 400, 3, 39, -.08), (670, 850, 400, 3, 39, .08), (490, 1020, 680, 4, 46, 0))
            if art == "kasu-3":
                x = np.linspace(60, 916, 60)
                p = np.concatenate([np.stack([x, 1370 + 10 * np.sin(x / 100)], 1), [(916, H), (60, H)]])
                s.leer(p)
                s.lav(p, .9, "G")
                s.lin(p[:60], 4, 1.1, "R")


def male(k):
    s = Scherben(int(k[:2]))
    szene(s, k)
    rahmen(s)
    return s.brennen()


QUELLEN = """Kartendesign „Porzellan“: 48 WebP-Dateien (dazu klein/), Kobalt, Eisenrot und Gold auf weißem Porzellan

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/porzellan.py
"""

if __name__ == "__main__":
    aufruf("porzellan", male, QUELLEN)
