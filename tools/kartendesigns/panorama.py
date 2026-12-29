"""Kartendesign „Panorama“: Die vier Karten eines Monats ergeben nebeneinander eine durchgehende Landschaft, zwölf Landschaften ein Jahr.

    python tools/kartendesigns/panorama.py                 schreibt vendor/cards-panorama
    python tools/kartendesigns/panorama.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Gebaut ist jede Landschaft wie ein Schaukasten aus geschnittenem Papier: viele Bögen hintereinander, vorn dunkel, hinten hell, das Licht kommt vom
Horizont. Jedes Teil ist ein eigenes Stück Papier und wirft Schatten auf das, was dahinter liegt. Umrisse und bunte Verläufe gibt es nicht, sonst
sieht es nach Clipart aus. lage() fasst Teile zu einer Lage zusammen, blatt() legt einen Bogen über die ganze Breite.

Die Reihenfolge der vier Karten steht in REIHE, sie ist dieselbe wie in der Kartensammlung. Gezeichnet wird immer nur der Ausschnitt einer Karte,
alle Maße sind aber die der ganzen Landschaft (3904 × 1600). Damit an den Rändern alles zusammenpasst, darf Zufall nie vom Ausschnitt abhängen.
Formen aus natur.py. Braucht numpy, scipy und pillow.
"""
import math
from contextlib import contextmanager
from functools import lru_cache
from natur import *
from werkstoff import *
import haltungen

stil(kiku="ball", ahorn="glatt", iris="schmal")

REIHE = {m: ("tane", "tanzaku", "kasu-1", "kasu-2") for m in (2, 4, 5, 6, 7, 9, 10)}
REIHE |= {m: ("hikari", "tanzaku", "kasu-1", "kasu-2") for m in (1, 3)}
REIHE |= {8: ("hikari", "tane", "kasu-1", "kasu-2"), 11: ("hikari", "tane", "tanzaku", "kasu"), 12: ("hikari", "kasu-1", "kasu-2", "kasu-3")}
B, RND = W * 4, 60  # Breite der Landschaft; so viel wird links und rechts der Karte mitgezeichnet
NB = B + 2 * RND
x_ = np.arange(-RND, B + RND, dtype=np.float32)
FLACH = {"ader", "rippe", "irisader", "strich", "falte", "maul", "lid", "braue2", "mund", "glanz", "auge", "augenkern", "tupfen", "froschfleck", "staub", "faden", "kiel"}  # aufgemalt oder geschnitten, ohne Schatten


@lru_cache(1)
def korn():
    """Papier: feines Korn und ein paar Fasern, als Helligkeit um 1"""
    n = rausch(2.4, 91, 1500, 2100, okt=2)
    f = rausch(9, 92, 1500, 2100, sx=5, sy=.35)
    return (1 + 0.11 * (n - nd.shift(n, (1.2, 1.2), order=1, mode="nearest")) + .05 * (n - .5) + .035 * (f - .5)).astype(np.float32)


def ton(a, b, t):
    """Farbe zwischen a und b"""
    c = hexf(a) * (1 - t) + hexf(b) * t
    return "#%02x%02x%02x" % tuple(int(round(float(v) * 255)) for v in c)



# ---------------------------------------------------------------- Schnittkanten über die ganze Breite
welle = lambda y, h, l, ph=0: y + h * np.sin(math.tau * x_ / l + ph) + .38 * h * np.sin(math.tau * x_ / (l * .43) + 2.3 * ph + 1)
buckel = lambda *q: sum(h * np.exp(-((x_ - m) / b) ** 2) for h, m, b in q)


def bogig(g, r, seed, unten=False):
    """Wolkenkante aus Halbkreisen entlang der Linie g; unten: die Bögen hängen"""
    z = np.random.default_rng(seed)
    x, k = -RND - 2 * r, np.full(NB, -1e4, np.float32)
    while x < B + RND + 2 * r:
        q = r * z.uniform(.62, 1.25)
        c = x + q * .8
        k = np.maximum(k, np.sqrt(np.clip(q * q - (x_ - c) ** 2, 0, None)) + r * z.uniform(-.12, .12) - np.where(np.abs(x_ - c) < q, 0, 1e4))
        x += q * 1.35
    k = np.maximum(k, 0)
    return g + k if unten else g - k


def tannen(g, seed, h=(56, 128), b=(20, 34), abstand=31, luecken=()):
    """Nadelwald: gestufte Spitzen entlang der Linie g"""
    r = np.random.default_rng(seed)
    z = np.zeros(NB, np.float32)
    for x in np.arange(-RND, B + RND, abstand):
        x, hh, bb = x + r.uniform(-8, 8), r.uniform(*h), r.uniform(*b)
        if any(a < x < e for a, e in luecken):
            hh *= .25
        d = np.abs(x_ - x) / bb
        t = np.clip(1 - d * .75, 0, 1)
        z = np.maximum(z, hh * np.where(d < 1.3, np.clip(t - .07 * ((t * 3.0) % 1), 0, 1), 0))
    return g - z


class Land:
    def __init__(self, i):
        self.x0, self.w = i * W - RND, W + 2 * RND
        self.Y, self.X = np.mgrid[0:H, 0:self.w].astype(np.float32)
        self.X += self.x0
        self.b = np.ones((H, self.w, 3), np.float32)
        self.a = np.ones((H, self.w), np.float32)
        self.licht = None

    # ------------------------------------------------ Papier
    def stueck(self, m, k, f, d, dunkel=.46, rand=1., ab=None):
        """Ein Stück Papier mit der Maske m im Ausschnitt k und der Farbe f, das d über dem Grund schwebt"""
        o = (slice(k[1], k[3]), slice(k[0], k[2]))
        b, a = self.b[o], self.a[o]
        if d:
            s = nd.gaussian_filter(nd.shift(m, (d * .8, d * .45), order=0), d * .66)
            s2 = nd.gaussian_filter(nd.shift(m, (2, 1), order=0), 1.6)
            b = b * (1 - (np.maximum(s * dunkel, s2 * dunkel * .7))[..., None] * np.array([.86, .92, .80], np.float32))
        g = korn()
        y, x = ab or (int(k[1] * 1.7 + k[2]) % 60, int(k[0] * 2.3 + k[3]) % 80)
        f = f * g[y:y + m.shape[0], x:x + m.shape[1]][..., None]
        if d and rand:  # Schnittkante: oben links hell, unten rechts im Schatten
            e, rest = max(1.1, min(3.6, .8 + d * .13)), "nearest" if ab else "constant"
            f = f + (1 - f) * (np.clip(m - nd.shift(m, (e, e * .7), order=1, mode=rest), 0, 1) * .42 * rand)[..., None]
            f = f * (1 - np.clip(m - nd.shift(m, (-e, -e * .7), order=1, mode=rest), 0, 1) * .20 * rand)[..., None]
        n = m + a * (1 - m)
        self.b[o] = np.where(n[..., None] > 1e-4, (f * m[..., None] + b * (a * (1 - m))[..., None]) / np.maximum(n, 1e-4)[..., None], 0)
        self.a[o] = n

    @contextmanager
    def lage(self, d=16, dunkel=.50, von=None):
        """Alles, was darin gezeichnet wird, liegt zusammen als eine Lage d über dem Grund; von: ihre linke und rechte Grenze, das spart viel Zeit"""
        alt = self.x0, self.w, self.X, self.Y, self.b, self.a
        x0, w, X, Y, b0, a0 = alt
        e, z = (0, w) if von is None else (int(min(max(von[0] - x0 - 12, 0), w - 8)), int(min(max(von[1] - x0 + 12, 8), w)))
        self.x0, self.w, self.X, self.Y = x0 + e, z - e, X[:, e:z], Y[:, e:z]
        self.b, self.a = np.zeros((H, z - e, 3), np.float32), np.zeros((H, z - e), np.float32)
        yield
        b1, a1 = self.b, self.a
        self.x0, self.w, self.X, self.Y, self.b, self.a = alt
        ys, xs = np.nonzero(a1.max(1) > .004)[0], np.nonzero(a1.max(0) > .004)[0]
        if len(ys) and len(xs):
            r = int(d * 2.6) + 2
            y0, y1, u0, u1 = max(ys[0] - r, 0), min(ys[-1] + r, H), max(xs[0] + e - r, 0), min(xs[-1] + e + r, w)
            m, f = np.zeros((y1 - y0, u1 - u0), np.float32), np.zeros((y1 - y0, u1 - u0, 3), np.float32)
            v0, v1 = max(u0, e), min(u1, z)
            m[:, v0 - u0:v1 - u0], f[:, v0 - u0:v1 - u0] = a1[y0:y1, v0 - e:v1 - e], b1[y0:y1, v0 - e:v1 - e]
            o = (slice(y0, y1), slice(u0, u1))
            s = nd.gaussian_filter(nd.shift(m, (d * .8, d * .45), order=0), d * .66, truncate=3) * dunkel
            b = b0[o] * (1 - s[..., None] * np.array([.86, .92, .80], np.float32))
            n = m + a0[o] * (1 - m)
            b0[o] = np.where(n[..., None] > 1e-4, (f * m[..., None] + b * (a0[o] * (1 - m))[..., None]) / np.maximum(n, 1e-4)[..., None], 0)
            a0[o] = n

    def farbe(self, c, o, p=None, ri=0):
        """Papier ist einfarbig; bei zwei Farben ihre Mitte mit einem Hauch Verlauf vom Grund zur Spitze"""
        if not isinstance(c, tuple):
            return hexf(c) if self.licht is None else np.clip(hexf(c) * self.licht(o), 0, 1)
        u = np.array([math.cos(math.radians(ri)), math.sin(math.radians(ri))])
        t = np.asarray(p) @ u
        t = np.clip((self.X[o] * u[0] + self.Y[o] * u[1] - t.min()) / (np.ptp(t) + 1e-6), 0, 1)[..., None]
        t = .30 + .45 * t
        return hexf(c[0]) * (1 - t) + hexf(c[1]) * t

    def fl(self, p, c, d=5, ri=0, a=1., rand=1., s=3):
        q = np.asarray(p, float) - [self.x0, 0]
        k = kasten(q, 3 + d * 2.4, self.w)
        if k:
            o = (slice(k[1], k[3]), slice(k[0], k[2]))
            self.stueck(maske_in(q, k, s) * a, k, self.farbe(c, o, p, ri), d, rand=rand)

    def lin(self, p, b, c, d=3, a=1., rund=True):
        self.fl(rohr(p, b if isinstance(b, (list, tuple)) else [b, b], 12, rund=rund), c, d, a=a)

    def feld(self, g):
        return g[self.x0 + RND:self.x0 + RND + self.w][None]

    def blatt(self, g, c, d=22, oben=False, rand=1., dunkel=.52):
        """Ein Bogen über die ganze Breite: alles unter der Linie g, mit oben alles darüber"""
        z = self.feld(g)
        r = int(d * 3.5) + 8  # Nur an der Kante gibt es Schatten und Licht, dahinter ist der Bogen eine glatte Fläche
        y0, y1 = int(np.clip(z.min() - r, 0, H)), int(np.clip(z.max() + r, 0, H))
        c, u, v = hexf(c), self.w % 60, H % 80
        voll = slice(0, y0) if oben else slice(y1, H)
        self.b[voll] = c * korn()[u + voll.start:u + voll.stop, v:v + self.w][..., None]
        self.a[voll] = 1
        if y1 > y0:
            Y = self.Y[y0:y1]
            m = np.broadcast_to(np.clip((z - Y if oben else Y - z) + .5, 0, 1), (y1 - y0, self.w)).astype(np.float32)
            self.stueck(m, (0, y0, self.w, y1), np.broadcast_to(c, m.shape + (3,)), d, dunkel, rand, (u + y0, v))

    def loch(self, p, c, tief=6):
        """Ausgeschnitten: Man sieht auf den Bogen darunter, am Rand oben links liegt Schatten"""
        q = np.asarray(p, float) - [self.x0, 0]
        k = kasten(q, 4, self.w)
        if k:
            o = (slice(k[1], k[3]), slice(k[0], k[2]))
            m = maske_in(q, k, 3)
            s = nd.gaussian_filter(1 - nd.shift(m, (tief * .7, tief * .4), order=1), tief * .5) * .55
            self.b[o] = misch(self.b[o], hexf(c) * (1 - s[..., None]), m)

    def teile(self, t, farben=None, d=None):
        """Stücke aus natur.py; der Schatten wächst mit der Größe"""
        f = {**FARBEN, **(farben or {})}
        for z in t:
            c = f[z.art]
            if c is None:
                continue
            p = np.asarray(z.p, float)
            if p[:, 0].max() < self.x0 - 30 or p[:, 0].min() > self.x0 + self.w + 30:
                continue
            flach = z.art in FLACH
            if z.breite:
                self.lin(p, [z.breite, z.breite * .7], c[0] if isinstance(c, tuple) else c, 0 if flach else 2.5)
            else:
                g = math.sqrt(abs(np.sum(p[:, 0] * np.roll(p[:, 1], 1) - p[:, 1] * np.roll(p[:, 0], 1))) / 2)
                self.fl(p, c, 0 if flach else (d or min(max(g * .045, 2.2), 8)), z.ri)

    def figur(self, t, farben=None, d=18, je=None):
        """Eine Figur aus vielen Stücken, als Ganzes eine Lage"""
        x = np.concatenate([np.asarray(z.p)[:, 0] for z in t])
        if x.max() > self.x0 - 60 and x.min() < self.x0 + self.w + 60:
            with self.lage(d, von=(x.min() - 30, x.max() + 30)):
                self.teile(t, farben, je)

    # ------------------------------------------------ Himmel, Berge, Wasser
    def grund(self, c):
        self.b[:] = hexf(c)

    def scheibe(self, x, y, r, c, hof=(), d=12):
        """Sonne oder Mond, dahinter Ringe aus hellerem Papier"""
        for i, h in enumerate(hof):
            self.fl(kreis(x, y, r + 46 * (len(hof) - i), 140), h, 9)
        self.fl(kreis(x, y, r, 140), c, d)

    def himmel(self, farben, y0=780, y1=95, ph=0., h=44):
        """Bögen vom hellen Horizont (erste Farbe) bis zum dunklen ganz vorn, jeder liegt über dem vorigen"""
        n = len(farben)
        for i, c in enumerate(farben):
            self.blatt(welle(y0 + (y1 - y0) * i / (n - 1), h * (1 - .3 * i / n), 1500 + 310 * ((i * 2.7) % 3), ph + i * 1.83), c, 21 + i, True)

    def wolken(self, c, *q, d=12):
        """Geschwungene Wolken aus zwei Bögen: links ein langer Schweif, rechts die Kuppen; negative Länge spiegelt"""
        for x, y, l, h in q:
            t = np.linspace(0, 1, 120)
            hu = (t ** .9) * np.clip(1 - t, 0, 1) ** .38 * 1.75
            for k, (f, g, u, v) in enumerate(((c[0], 1., 0, 0), (c[1], .56, .07, h * .10))):
                p = x * .013 + k * 1.4
                o = y + v - h * g * hu * (.74 + .26 * np.sin(t * 17 + p)) - h * .03 * np.sin(t * 41 + p)
                un = y + v + h * .13 * np.sin(t * math.pi) * (1 + .7 * np.sin(t * 9 + p))
                X = x + l * (u + t * (1 - u * .6))
                self.fl(np.concatenate([np.stack([X, o], 1), np.stack([X, un], 1)[::-1]]), f, d if k == 0 else 7)

    def kraeusel(self, seed, zahl, y, c, x=(-40, 3950), l=(50, 130)):
        """Wellenkämme: schmale geschwungene Papierstreifen auf dem Wasser, vorn länger"""
        r = np.random.default_rng(seed)
        for i in range(zahl):
            v = (i + r.uniform(0, 1)) / zahl
            a, z = r.uniform(*x), y[0] + (y[1] - y[0]) * v
            g = r.uniform(*l) * (.55 + .75 * v)
            t = np.linspace(-1, 1, 26)
            m = z + 5.5 * (.5 + v) * np.sin(t * r.uniform(4, 6.5) + r.uniform(0, 6))
            w = (1.2 + 5.2 * (.5 + .6 * v) * (1 - t ** 2) ** .8)
            self.fl(np.concatenate([np.stack([a + g * t, m - w / 2], 1), np.stack([a + g * t, m + w / 2], 1)[::-1]]), c, 3.4)

    def buschel(self, x, y, h, c, n=7, d=9):
        """Grasbüschel: schmale Papierstreifen mit runden Enden, die sich öffnen"""
        if x + h < self.x0 or x - h > self.x0 + self.w:
            return
        r = np.random.default_rng(int(x * 3 + y))
        with self.lage(d, von=(x - h, x + h)):
            for i in range(n):
                u = (i / (n - 1) - .5) * 2
                l, k = h * (1 - .34 * abs(u)) * r.uniform(.82, 1.12), u * h * .42
                self.fl(rohr([(x + u * h * .10, y), (x + u * h * .16 + k * .35, y - l * .55), (x + k + u * h * .10, y - l)], [h * .060, h * .070, h * .034], 8, rund=True), c if i % 2 else ton(c, "#ffffff", .10), 3)

    def gras(self, seed, zahl, g, c, h=(60, 120), x=(-30, 3940), weg=()):
        r = np.random.default_rng(seed)
        for _ in range(zahl):
            a, z = r.uniform(*x), r.uniform(*h)
            if not any(p < a < q for p, q in weg):
                self.buschel(a, float(g[int(np.clip(a + RND, 0, NB - 1))]) + 26, z, c, 5 + int(r.integers(4)))

    def fuji(self, px, py, k=1., c="#7f95b0", schnee="#fbf3e6", d=18, fuss=1200):
        d_ = np.abs(x_ - px) / k
        f = py + k * ((d_ - 40).clip(0) * .50 + 189 * (1 - np.exp(-(d_ - 40).clip(0) / 420)))
        self.blatt(np.minimum(f, fuss), c, d)
        q = [(px + v * k * a, py + k * ((a - 40) * .50 + 189 * (1 - math.exp(-max(a - 40, 0) / 420)) if a > 40 else 0)) for v, w in ((-1, (290, 220, 150, 90, 40)), (1, (40, 90, 150, 220, 290))) for a in w]
        z = [(px + k * a, py + k * b) for a, b in ((262, 262), (214, 200), (150, 300), (96, 214), (36, 330), (-24, 222), (-84, 306), (-140, 206), (-206, 286), (-254, 232))]
        self.fl(np.concatenate([np.array(q), spline(z, 8)]), schnee, 9)

    def see(self, y0, farben, h=9, l=300, seed=1, hub=62, d=9):
        """Wasser: Wellenbögen, vorn höher und weiter auseinander"""
        y = y0
        for i, c in enumerate(farben):
            self.blatt(welle(y, h * (1 + i * .35), l * (1 + i * .22), seed + i * 1.9), c, d + i * 1.5)
            y += hub * (1 + i * .22)

    def glitzern(self, x, y0, y1, b, c, seed=2):
        """Spiegelbild als Streifen im Wasser"""
        r = np.random.default_rng(seed)
        for i, y in enumerate(np.arange(y0, y1, 24)):
            l, v = b * r.uniform(.45, 1.) * (1 + .3 * i / 8), r.uniform(-.2, .2) * b
            self.fl(np.array([(x + v - l, y), (x + v - l * .3, y - 6), (x + v + l, y), (x + v + l * .3, y + 6)]), c, 3)

    # ------------------------------------------------ Bäume
    def holz(self, *q, c="#5b352b", hell=None, d=15):
        """Stamm und Äste als ein Stück; hell: Farbe eines schmaleren Streifens darauf"""
        for j, f in enumerate((c, hell)):
            if not f:
                continue
            m = np.zeros((H, self.w), np.float32)
            for num, (p, w) in enumerate(q):
                c_ = np.asarray(p, float)
                if j:
                    if max(w) < 30:
                        continue
                    n = senkrecht(c_) * np.asarray(w)[:, None] * .14
                    c_, w = c_ + n * np.where(n[:, :1] > 0, -1, 1), [b * .42 for b in w]
                    if num:  # Auf einem Zweig beginnt er spitz und erst hinter der Gabelung
                        c_[0], w[0] = c_[0] * .45 + c_[1] * .55, 3
                r = rohr(c_, w, rund=True) - [self.x0, 0]
                k = kasten(r, 2, self.w)
                if k:
                    o = (slice(k[1], k[3]), slice(k[0], k[2]))
                    m[o] = np.maximum(m[o], maske_in(r, k, 3))
            if m.max() > 0:
                self.stueck(m, (0, 0, self.w, H), hexf(f), 4 if j else d)

    def polster(self, cx, cy, w, h, c=("#1c4a43", "#2f6b57", "#5a957a"), schnee=None, d=13):
        """Kiefernpolster: drei Bögen übereinander, oben bucklig, unten flach, darauf vielleicht Schnee"""
        if cx + w * 1.2 < self.x0 or cx - w * 1.2 > self.x0 + self.w:
            return
        n = 5 + int(w / 60)

        def form(k, dy):
            a = np.linspace(0, math.tau, 180, endpoint=False)
            o = np.sin(a) < 0
            z = .90 + np.where(o, .17, .07) * np.abs(np.sin(a * n / 2 + cx * .01)) ** .8
            return np.stack([cx + w * k * z * np.cos(a), cy + dy + h * k * z * np.sin(a) * np.where(o, 1, .42)], 1)
        with self.lage(d, von=(cx - w * 1.2, cx + w * 1.2)):
            self.fl(form(1, 0), c[0], 4)
            self.fl(form(.80, -h * .10), c[1], 6)
            self.fl(form(.56, -h * .22), c[2], 6)
            if schnee:
                P = form(.98, -h * .06)
                P = P[104:167]  # der obere Bogen, von links nach rechts
                u = np.linspace(0, 1, 60)
                x = P[-1, 0] + (P[0, 0] - P[-1, 0]) * u
                self.fl(np.concatenate([P, np.stack([x, P[-1, 1] + (P[0, 1] - P[-1, 1]) * u - h * .22 * np.sin(u * math.pi) + h * .10 * np.sin(u * math.pi) * np.sin(u * 17 + cx)], 1)]), schnee, 5)

    def matsu(self, x, y, g, s=1, schnee=None, c=("#1c4a43", "#2f6b57", "#5a957a"), stamm="#5b352b"):
        self.holz(([(x, y), (x + s * g * .10, y - g * .35), (x - s * g * .07, y - g * .68), (x + s * g * .05, y - g * .98)], [g * .10, g * .075, g * .055, g * .02]), c=stamm, d=6)
        for dx, dy, w, h in ((.34, .42, .24, .14), (-.36, .55, .25, .14), (.30, .72, .23, .13), (-.24, .84, .21, .13), (.05, 1.02, .24, .16)):
            self.polster(x + s * dx * g, y - dy * g, w * g, h * g, c, schnee, 6)

    def krone(self, x, y, g, c, seed=0, stamm=None):
        """Ferner Laubbaum: Büschel aus Papierscheiben, die obersten am hellsten"""
        if x + g * 1.4 < self.x0 or x - g * 1.4 > self.x0 + self.w:
            return
        if stamm:
            self.holz(([(x, y), (x + g * .04, y - g * .5), (x, y - g * .8)], [g * .13, g * .09, g * .05]), c=stamm, d=4)
        r = np.random.default_rng(seed + int(x) + 9999)
        with self.lage(7, von=(x - g * 1.4, x + g * 1.4)):
            for dx, dy, k, t in ((0, .72, .46, 0), (-.42, .74, .36, .15), (.44, .78, .35, .3), (-.22, 1.02, .34, .55), (.24, 1.06, .32, .75), (.02, 1.26, .27, 1)):
                a = np.linspace(0, math.tau, 80, endpoint=False)
                q = 1 + .09 * np.abs(np.sin(a * 4.5 + r.uniform(0, 6)))
                self.fl(np.stack([x + g * (dx + k * q * np.cos(a) * 1.15), y - g * dy + g * k * q * np.sin(a) * .86], 1), ton(c[0], c[1], t), 4)

    def bluehend(self, art, blueten, knospen, *aeste, farben=None, holz="#5b352b", hell="#7c4d3c"):
        alle = list(aeste)
        for x, y, *_ in blueten:
            z = zweig_zu((x, y), aeste, 20, 13)
            alle += [z] if z else []
        for x, y, r, w in knospen:
            z = zweig_zu((x - r * .5 * math.cos(math.radians(w)), y - r * .5 * math.sin(math.radians(w))), aeste, 17, 11)
            alle += [z] if z else []
        self.holz(*alle, c=holz, hell=hell)
        for q in knospen:
            self.figur(knospe(*q, art), farben, 8)
        for x, y, r, *n in blueten:
            f = pflaumenbluete if art == "pflaume" else kirschbluete
            self.figur(f(x, y, r, int(x) * 31 % 72, neig(*n) if n else None), farben, 15, 5)

    # ------------------------------------------------ Bauten
    def haus(self, x, y, k, dach="#7a6250", wand="#a98a6c", licht="#ffd98a", first="#4e3c34", d=8):
        P = lambda *q: np.array([(x + a * k, y + b * k) for a, b in q], float)
        with self.lage(d):
            self.fl(P((-78, -62), (78, -62), (78, 0), (-78, 0)), wand, 2)
            for a in (-52, 8):
                for u in (0, 23):
                    for v in (-48, -28):
                        self.loch(P((a + u, v), (a + u + 19, v), (a + u + 19, v + 16), (a + u, v + 16)), licht, 3)
            self.fl(np.concatenate([spline(P((-112, -50), (-84, -96), (-46, -148)), 8), spline(P((46, -148), (84, -96), (112, -50)), 8)]), dach, 6)
            self.fl(P((-56, -158), (56, -158), (50, -138), (-50, -138)), first, 3)

    def pagode(self, x, y, k, c="#b7432f", dach="#46505f", n=5, spitze="#d3a94f"):
        P = lambda *q: np.array([(x + a * k, y + b * k) for a, b in q], float)
        with self.lage(10):
            z = 0
            for i in range(n):
                w = 62 - i * 7
                self.fl(P((-w * .62, z), (w * .62, z), (w * .62, z - 48), (-w * .62, z - 48)), c, 2)
                self.loch(P((-w * .22, z - 6), (w * .22, z - 6), (w * .22, z - 28), (-w * .22, z - 28)), "#f3c98a", 3)
                z -= 58
            self.lin(P((0, z), (0, z - 74)), [6 * k, 3 * k], spitze, 2)
            for i in range(4):
                self.lin(P((-10 + i, z - 16 - i * 12), (10 - i, z - 16 - i * 12)), 5 * k, spitze, 1.5)
            for i in range(n - 1, -1, -1):
                w, z = 62 - i * 7, -58 * i
                o = spline(P((-w * 1.36, z - 32), (-w * .8, z - 48), (-w * .40, z - 68)), 8)
                u = spline(P((w * .40, z - 68), (w * .8, z - 48), (w * 1.36, z - 32)), 8)
                self.fl(np.concatenate([o, u, P((w * .7, z - 37), (-w * .7, z - 37))]), dach, 5)

    def torii(self, x, y, k, c="#c23f2e", first="#3a2a30"):
        P = lambda *q: np.array([(x + a * k, y + b * k) for a, b in q], float)
        with self.lage(10):
            for s in (-1, 1):
                self.fl(P((s * 72, 0), (s * 58, -170), (s * 42, -170), (s * 54, 0)), c, 3)
            self.fl(P((-94, -130), (94, -130), (94, -112), (-94, -112)), c, 4)
            self.fl(P((-9, -168), (9, -168), (9, -128), (-9, -128)), c, 3)
            self.fl(np.concatenate([spline(P((-122, -198), (0, -186), (122, -198)), 10), P((112, -166), (-112, -166))]), first, 6)

    def boot(self, x, y, k, segel="#fbf1df", rumpf="#4a3430"):
        P = lambda *q: np.array([(x + a * k, y + b * k) for a, b in q], float)
        with self.lage(8):
            self.lin(P((4, -4), (4, -128)), 5 * k, rumpf, 2)
            self.fl(np.concatenate([spline(P((-34, -118), (-26, -70), (-36, -24)), 8), spline(P((44, -24), (52, -70), (42, -118)), 8)]), segel, 4)
            self.fl(spline(P((-64, -16), (-20, -4), (30, -4), (70, -24), (46, 10), (-42, 10)), 8, True), rumpf, 4)

    def laterne(self, x, y, k, c=("#7d868d", "#a4abae"), licht="#ffd98a"):
        P = lambda *q: np.array([(x + a * k, y + b * k) for a, b in q], float)
        with self.lage(13):
            self.fl(P((-20, -20), (20, -20), (17, -152), (-17, -152)), c[0], 3)
            self.fl(P((-64, 0), (64, 0), (52, -28), (-52, -28)), c[1], 4)
            self.fl(P((-40, -240), (40, -240), (40, -164), (-40, -164)), c[0], 3)
            self.loch(P((-21, -226), (21, -226), (21, -180), (-21, -180)), licht, 5)
            self.fl(P((-56, -168), (56, -168), (34, -146), (-34, -146)), c[1], 4)
            self.fl(spline(P((-14, -288), (0, -332), (14, -288)), 8), c[0], 3)
            self.fl(np.concatenate([spline(P((-90, -234), (-48, -262), (-18, -294)), 8), spline(P((18, -294), (48, -262), (90, -234)), 8)]), c[1], 6)

    def bogenbruecke(self, x, y, l, h, c="#c04a35", dunkel="#8d2f26", land="#6d9a70", laub=None):
        """Bogenbrücke, an beiden Enden ein Stück Ufer"""
        t = np.linspace(-1, 1, 41)
        o = np.stack([x + t * l / 2, y - h * (1 - t ** 2)], 1)
        with self.lage(9):
            for i in range(6, 40, 7):
                self.fl(np.array([(o[i, 0] - 8, o[i, 1]), (o[i, 0] + 8, o[i, 1]), (o[i, 0] + 8, y + 34), (o[i, 0] - 8, y + 34)]), dunkel, 2)
            for i in range(0, 41, 4):
                self.fl(np.array([(o[i, 0] - 5, o[i, 1] - 40), (o[i, 0] + 5, o[i, 1] - 40), (o[i, 0] + 5, o[i, 1] + 4), (o[i, 0] - 5, o[i, 1] + 4)]), c, 2)
            self.fl(np.concatenate([o, (o + [0, 24])[::-1]]), c, 4)
            self.lin(o[::4] - [0, 40], 11, c, 3)
        for v in (-1, 1):
            m = x + v * (l / 2 + 84)
            if laub:
                self.krone(m + v * 34, y + 12, 78, laub, 3, dunkel)
            a = np.linspace(math.pi, math.tau, 40)
            self.fl(np.stack([m + 130 * np.cos(a), y + 38 - 50 * np.abs(np.sin(a)) ** .8], 1), land, 7)

    def vereint(self, teile, c, d=4, in_=None, rand=1.):
        """Viele Umrisse als ein einziges Stück Papier; teile: (Umriss, ob Papier oder Loch), in_: nur innerhalb dieses Umrisses"""
        q = [(np.asarray(p, float) - [self.x0, 0], v) for p, v in teile]
        k = kasten(np.concatenate([p for p, v in q if v]), 4 + d * 2.4, self.w)
        if not k:
            return
        im = Image.new("L", ((k[2] - k[0]) * 3, (k[3] - k[1]) * 3))
        z = ImageDraw.Draw(im)
        for p, v in q:
            z.polygon([tuple(t) for t in (p - [k[0], k[1]]) * 3], fill=255 if v else 0)
        m = np.asarray(im.resize((k[2] - k[0], k[3] - k[1]), Image.BOX), np.float32) / 255
        if in_ is not None:
            m = m * maske_in(np.asarray(in_, float) - [self.x0, 0], k, 3)
        self.stueck(m, k, self.farbe(c, (slice(k[1], k[3]), slice(k[0], k[2]))), d, rand=rand)

    def band(self, i, farbe, gedicht=None, dreh=5, x=488, y=800, h=880, b=226):
        """Tanzaku auf Karte i, ganz vorn: Goldpapier, darauf farbiges Papier, gewellt, eine Ecke umgeschlagen, an einer Kordel aufgehängt.
        Mit Gedicht liegen Goldflocken darauf, ohne ein Muster: Hanfblatt auf Rot, Wellen auf Blau"""
        x += i * W
        if x + 260 < self.x0 or x - 260 > self.x0 + self.w:
            return
        co, si, hb = math.cos(math.radians(dreh)), math.sin(math.radians(dreh)), b / 2
        ph = .5 if dreh > 0 else .5 + math.pi

        def leg(p):
            """Aus den Maßen des glatten Streifens (von der Mitte, vom oberen Ende) dorthin, wo er gewellt auf der Karte liegt"""
            p = np.asarray(p, float)
            q, t = p[:, 0] + 24 * np.sin(math.tau * p[:, 1] / h + ph), p[:, 1] - h / 2
            return np.stack([x + q * co - t * si, y + q * si + t * co], 1)

        def fein(p, n=26):
            """Gerade Kanten in Stücke teilen, damit sie sich mitwellen"""
            p = np.asarray(p, float)
            u = np.linspace(0, 1, n, endpoint=False)[:, None]
            return np.concatenate([a + (e - a) * u for a, e in zip(p, np.roll(p, -1, 0))])

        def welle_(staerke):
            def f(o):
                t = -(self.X[o] - x) * si + (self.Y[o] - y) * co
                return (1 + staerke * np.sin(math.tau * (t / h + .5) + ph + 2.2) + staerke * .35 * np.sin(math.tau * 2.3 * t / h + 1))[..., None]
            return f

        # Die Falte läuft unten rechts über Eck
        ecke = 82 if gedicht else 124  # Unter der Falte darf kein Zeichen liegen
        fa, fe = np.array([hb, h - ecke]), np.array([hb - ecke * .82, h])
        m = (fe[1] - fa[1]) / (fe[0] - fa[0])
        bogen_ = lambda r: [(-hb - r, -r), (hb + r, -r), (hb + r, fa[1] + m * r), (fe[0] + r / m, h + r), (-hb - r, h + r)]
        gold, grund, muster = "#e9bd62", {"rot": "#c92f28", "blau": "#2d459c"}[farbe], {"rot": "#dd4a3b", "blau": "#4663bd"}[farbe]
        with self.lage(27, .54, von=(x - 260, x + 260)):
            self.licht = welle_(.20)
            self.fl(leg(fein(bogen_(9))), gold, 0)
            self.licht = welle_(.12)
            self.fl(leg(fein(bogen_(0))), grund, 5)
            innen = leg(fein(bogen_(-14)))
            rahmen = [(leg(np.concatenate([np.linspace(p, q, 26), np.linspace(q2, p2, 26)])), 1) for p, q, p2, q2 in zip(bogen_(-14), bogen_(-14)[1:] + bogen_(-14)[:1], bogen_(-20), bogen_(-20)[1:] + bogen_(-20)[:1])]
            if gedicht:
                r = np.random.default_rng(len(gedicht) + int(x))
                for j in range(50):  # Goldflocken, wie auf echtem Gedichtpapier: an den Enden dicht, zur Mitte hin keine
                    t = r.uniform(0, 1) ** 1.4 * .115 * h + 16
                    q, g, w = r.uniform(-hb + 16, hb - 16), r.uniform(3.5, 9), r.uniform(0, math.tau)
                    if j % 2 and q > hb - ecke - 30 + t * .4 or not j % 2 and abs(q) < 56 and t < 120:  # nicht unter der Falte und nicht unter der Schleife
                        continue
                    p = np.array([(-g, -g * .9), (g * .85, -g), (g, g * .8), (-g * .8, g)])
                    p = p @ np.array([[math.cos(w), math.sin(w)], [-math.sin(w), math.cos(w)]]) + (q, h - t if j % 2 else t)
                    self.fl(leg(p), "#f0c96f", 2.5)
                e = h * .735 / len(GEDICHTE[gedicht])
                for j, z in enumerate(GEDICHTE[gedicht]):  # Jedes Zeichen ist ein Stück
                    teile = []
                    for zug in SCHRIFT[z]:
                        q = np.array(zug, float)
                        c = spline(np.stack([(q[:, 0] - 50) / 100 * b * .72, h * .145 + (j + .5) * e + (q[:, 1] - 50) / 100 * e * 1.02], 1), 12)
                        k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(q)), q[:, 2] / 100 * b * .92) * np.minimum(1, np.minimum(np.arange(len(c)) + 4, (len(c) - np.arange(len(c))) * .55 + 1) / 8)
                        n = senkrecht(c) * k[:, None] / 2
                        teile += [(leg([c[u] + n[u], c[u + 1] + n[u + 1], c[u + 1] - n[u + 1], c[u] - n[u]]), 1) for u in range(len(c) - 1)] + [(leg(kreis(*c[u], k[u] / 2, 12)), 1) for u in range(0, len(c), 2)]
                    self.vereint(teile, "#1b1317", 4)
            elif farbe == "rot":  # Hanfblatt: Dreiecksgitter, von jeder Mitte ein Strich zu den Ecken
                a = (b - 34) / math.sqrt(3)
                teile, hh = [], a * math.sqrt(3) / 2
                strich = lambda p, q: teile.append((leg(rohr([p, (np.asarray(p) + q) / 2, q], [4.6] * 3, 3)), 1))
                for sp in range(-2, 2):
                    for ze in range(-1, int(h / a) + 2):
                        o = lambda s_, z_: np.array([s_ * hh, (z_ + (s_ % 2) / 2) * a + 20])
                        A, C = o(sp, ze), o(sp, ze + 1)
                        for D in (o(sp + 1, ze + (sp % 2)), o(sp - 1, ze + (sp % 2))):
                            M = (A + C + D) / 3
                            for p, q in ((A, C), (A, D), (C, D), (M, A), (M, C), (M, D)):
                                strich(p, q)
                self.vereint(teile + rahmen, muster, 3, innen, .7)
            else:  # Wellen: Reihen aus Halbkreisen, jede liegt vor der darüber
                R = (b - 34) / 4
                teile = []
                for ze in range(0, int(h / (R / 2)) + 4):
                    for sp in range(-2, 3):
                        M = (sp * 2 + ze % 2) * R, 17 + ze * R / 2
                        for g, v in ((1., 0), (.93, 1), (.74, 0), (.60, 1), (.42, 0), (.28, 1)):
                            teile.append((leg(kreis(*M, R * g, 40)), v))
                self.vereint(teile + rahmen, muster, 3, innen, .7)
            # Umgeschlagene Ecke: die Rückseite ist golden
            P, Q, C = np.array([hb + 9, fa[1] + m * 9]), np.array([fe[0] + 9 / m, h + 9]), np.array([hb + 9., h + 9])
            u = (Q - P) / np.hypot(*(Q - P))
            C = 2 * (P + u * ((C - P) @ u)) - C
            self.licht = None
            self.fl(leg(np.concatenate([np.linspace(P, Q, 12), spline([Q, (Q + C) / 2 + (5, -3), C], 8), spline([C, (P + C) / 2 + (-2, -5), P], 8)])), ("#f7dc94", "#d9a544"), 11, -40)
        # Kordel mit Schleife
        with self.lage(15, .5, von=(x - 260, x + 260)):
            o = lambda *p: leg(np.array(p, float))
            loch = o((0, 34))[0]
            self.fl(kreis(*o((0, 41))[0], 14, 40), "#7d1a18" if farbe == "rot" else "#182763", 0)
            hoch = np.array([loch, o((0, 0))[0], o((-si * 60, -90))[0], (o((0, -90))[0][0] + si * 120, -20)])

            def kordel(p, w):
                c = spline(p, 14)
                self.lin(c[::4] if len(c) > 60 else c, w, "#f3d68d", 4)
                weg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
                n = senkrecht(c)
                for z in np.arange(6, weg[-1] - 4, w * 1.15):  # Drehung der Kordel
                    j = min(int(np.searchsorted(weg, z)), len(c) - 1)
                    t = np.array([n[j][1], -n[j][0]])
                    self.lin([c[j] + n[j] * w * .42 - t * w * .28, c[j] - n[j] * w * .42 + t * w * .28], w * .22, "#b9822f", 0)

            kordel(hoch, 10)
            for v in (-1, 1):
                kordel(o((0, -16), (v * 26, 26), (v * 34, 70 + 10 * v)), 8)
                kordel(o((0, -16), (v * 40, -52), (v * 80, -44), (v * 76, -8), (v * 36, -2), (0, -16)), 8)
            self.fl(leg(kreis(0, -16, 13, 30)), "#f7e0a4", 5)

    def einzeln(self, seed, zahl, form, c, y=(100, 1500), d=7):
        """Lose Stücke über die ganze Landschaft verteilt: Blütenblätter, Schnee, Sterne"""
        r = np.random.default_rng(seed)
        for _ in range(zahl):
            x, z, w, g = r.uniform(-30, B + 30), r.uniform(*y), r.uniform(0, 360), r.uniform(.7, 1.25)
            self.fl(form(x, z, w, g), c, d * g)


# Papierfarben der Formen aus natur.py; bei zweien wird daraus eine Mischung
FARBEN = {
    "ast": "#5b352b", "pflaume": ("#b52a3a", "#dc4f58"), "kelch": "#5d2026", "kern": "#f2cd72", "staub": "#ffe3a0", "faden": "#ffe9bd", "herz": "#c43a62", "knospe": ("#b5813a", "#e6bd68"),
    "kirsche": ("#f0a3b4", "#ffe6ea"), "blatt": ("#2c5f4a", "#5a9672"), "blatt2": ("#3b7258", "#74ab84"), "ader": "#214c3c", "rippe": "#214c3c", "stiel": "#4f6b45",
    "glyzinie": ("#a88bcf", "#dccdf0"), "glyzinie2": ("#66459c", "#8463b8"), "iris": ("#5a42a8", "#3b2c80"), "dom": ("#8d78cc", "#c3b4ec"), "mal": "#f2c14e", "irisherz": "#efe6fb", "irisader": "#2c2162", "schwert": ("#24594b", "#4f8f6c"), "schwert2": ("#357561", "#6fae88"),
    "rose0": ("#a92a4c", "#c94166"), "rose1": ("#cc476b", "#de6484"), "rose2": ("#e37c96", "#f09cb0"), "rose3": ("#f3b0c0", "#fcd3dc"),
    "kleeblatt": ("#35694a", "#639a68"), "klee": ("#a13a78", "#c75c98"), "klee2": ("#e08ab8", "#f6bcd6"), "gras": ("#4a7d5a", "#8db580"),
    "kiku0": ("#c47a22", "#dc9634"), "kiku1": ("#dc9a34", "#edb450"), "kiku2": ("#eeb854", "#f8d07a"), "kiku3": ("#f8d688", "#fdeab8"), "ahorn": ("#a8322a", "#d9583a"), "weide": ("#4c7a56", "#8db580"), "rute": "#4f6b45",
    "glocke": ("#8f72bd", "#cbb7e6"), "glocke2": "#4f2f87",
    "glanz": "#ffffff", "auge": "#17131a",
}
KRANICH = {"bein": "#38343c", "schenkel": "#f3f1ec", "rumpf": "#fbf8f1", "schweif": ("#252c42", "#343d58"), "hals": "#fbf8f1", "halsschwarz": "#20263a", "kopf": "#20263a", "krone": "#cf3a2e", "schnabel": "#c39a52", "auge": "#f4e6c0", "glanz": "#ffffff", "deck0": ("#dde1e4", "#eceae4"), "deck1": ("#f6f3ec", "#ffffff"), "deck2": "#ffffff"}
VOGEL = {"schwanz": ("#4a5a32", "#2f3c24"), "bein": "#6b4a34", "koerper": ("#8fa04e", "#5d7038"), "bauch": ("#f3ecc8", "#d9dcae"), "schwinge": ("#4d5f30", "#2c3a20"), "deck0": ("#6d8040", "#50632f"), "deck1": ("#93a656", "#6d8040"), "braue": "#f6f0cf", "schnabel": ("#6b5a3a", "#c9a55a"), "auge": "#1c1a16", "glanz": "#ffffff"}
KUCKUCK = {"koerper": ("#5d6b8a", "#3b4766"), "bauch": ("#f4f0ea", "#cfd0d8"), "hand": ("#3a4464", "#1e2540"), "arm": ("#4a5678", "#2b3452"), "deck0": ("#66749a", "#4a5678"), "deck1": ("#8c9abc", "#66749a"), "bug": ("#7484a8", "#55638a"), "schwanz": ("#3a4464", "#1e2540"), "schnabel": ("#6b5a3a", "#d9a84a"), "auge": "#f4d24a", "kopf": ("#5d6b8a", "#3b4766"), "bein": "#c9a04a", "streif": "#6a7490", "kehle": "#e8e2da", "augenkern": "#1a1a24"}
GANS = {"koerper": ("#8a6f62", "#5a4640"), "bauch": ("#fbeedd", "#d9b9a0"), "hand": ("#453640", "#241c2a"), "arm": ("#5d4a4e", "#3a2c36"), "deck0": ("#8a7268", "#66524e"), "deck1": ("#b59a86", "#8a7268"), "bug": ("#a08878", "#7a645a"), "schwanz": ("#453640", "#241c2a"), "schnabel": "#ffd483", "auge": "#140f16", "hals": ("#6d564e", "#4a3a38"), "kopf": "#4a3a38", "bein": "#f08a3a"}
SCHWALBE = {"koerper": ("#2a3d78", "#1a2550"), "bauch": ("#fdf6ea", "#d9d6d4"), "hand": ("#223264", "#10183a"), "arm": ("#2e4584", "#1a2750"), "deck0": ("#3f5a9c", "#2a3f78"), "deck1": ("#6a86c4", "#3f5a9c"), "bug": ("#4a66ac", "#2f4888"), "schwanz": ("#223264", "#10183a"), "schnabel": "#2a2228", "auge": "#f6ecd4", "kehle": ("#d9402c", "#a82420"), "kopf": ("#2a3d78", "#1a2550"), "bein": "#2a2228"}
FALTER = {"falter": ("#f2a62a", "#ffe27a"), "falter2": ("#e2552e", "#f9a24a"), "falterfleck": "#3a2230", "falterauge": "#7fc4d8", "leib": "#3a2230", "fuehler": "#3a2230"}
EBER = {"fell": ("#8f5f42", "#5a3a2e"), "fell2": ("#5a3a2e", "#40282a"), "huf": "#2a1c20", "borste": ("#40282a", "#241618"), "ruessel": ("#d9898a", "#b86468"), "nase": "#5a2a34", "hauer": "#fff6e0", "ohr": ("#6b4434", "#4a2e28"), "ohrinnen": "#c98a7a", "strich": "#4a2e28", "maul": "#2a1c20", "auge": "#150e10", "schwanz": "#40282a"}
HIRSCH = {"fell": ("#c98246", "#9a5a30"), "fell2": ("#8a5030", "#6b3c28"), "huf": "#2a1c20", "geweih": ("#6b4a34", "#c9a478"), "nase": "#2a1c20", "ohr": ("#b0703e", "#8a5030"), "ohrinnen": "#f0c0a4", "tupfen": "#fff0d4", "schnauze": "#fff0d8", "latz": ("#fff6e4", "#f0d8b4"), "bauch": ("#fff0d8", "#ecd0a8"), "wedelr": "#8a5030", "wedelw": "#fff6e4", "auge": "#150e10", "maul": "#5a3424", "strich": "#6b3c28"}
SCHALE = {"schale": ("#e2452f", "#b81f22"), "schale2": ("#a5181e", "#7d1018"), "fussring": "#7d1018", "schaleinnen": ("#f2694a", "#d23a2c"), "sake": ("#fff3cf", "#ffffff")}
DICHTER = {"schirm": ("#c9302c", "#f0604a"), "schirm2": ("#f3e6cc", "#fffaf0"), "knauf": "#2a2030", "stock": "#5a3a2c", "fuss": "#ffffff", "geta": "#5a3a2c", "hose": ("#4a4f8a", "#2f3368"), "gewand": ("#e8a83c", "#c77a24"), "gewand2": ("#c77a24", "#a05a1c"), "guertel": ("#7a2a4a", "#a8446a"), "kragen": ("#ffffff", "#e8e0e8"), "saum": ("#7a2a4a", "#a8446a"), "haut": ("#f3cba4", "#fbe3c8"), "hand": "#f6d4b0", "haar": "#1c1620", "ohr2": "#eebf98", "hut": ("#2a2438", "#141020"), "hutband": "#6a5a9a", "mund": "#c23a34", "bart": "#1c1620", "falte": "#8a4a18", "strich": "#3a2c30", "auge": "#1c1620", "lid": "#1c1620", "braue2": "#1c1620", "nase": "#c98f6a", "maul": "#7a3a30"}
FROSCH = {"frosch": ("#4f9a4a", "#9fd06a"), "frosch2": ("#3a7d40", "#7dbb58"), "froschbauch": ("#f3f0c8", "#dfe6a8"), "froschfleck": "#2c5f34", "auge": "#1a1a14", "augenring": "#f6d45a", "maul": "#2c5f34", "glanz": "#ffffff"}
PHOENIX = {"hand": ("#2f8a8a", "#1a4f74"), "arm": ("#e2552e", "#b02a3a"), "deck0": ("#f6b83c", "#e2762e"), "deck1": ("#fff0b8", "#f6c85a"), "bug": ("#f0703a", "#c93a34"), "koerper": ("#e8602e", "#b82a34"), "hals": ("#f08a3a", "#d2402e"), "schuppe": ("#fbc85a", "#ea7a34"), "mantel": ("#f6b83c", "#e2552e"), "kopf": ("#f0703a", "#d2402e"), "kamm": "#c91f30", "lappen": "#c91f30", "schnabel": ("#d99a2c", "#ffe08a"), "schweif": ("#1f7a7a", "#3fb09a"), "schweif2": ("#f6b83c", "#ffe58a"), "kiel": "#fbd870", "augenring": ("#ffe58a", "#f2a62a"), "augenkern": "#1a4f74", "auge": "#1c1016", "bein": "#d99a2c", "glanz": "#ffffff"}

KIEFER = ("#1c4a43", "#2f6b57", "#5a957a")


# ---------------------------------------------------------------- Die zwölf Landschaften
def januar(l):
    """Morgen an der verschneiten Bucht, dahinter der Fuji"""
    l.grund("#fdeacb")
    l.himmel(["#f8d6ae", "#eec3a0", "#c9c2b8", "#8fb0b8", "#5b8a9c", "#2f5f7a"], 700, 90, .6)
    l.scheibe(345, 420, 200, "#cf3f2f", ("#f3c79f", "#efae86"), 14)
    l.fuji(2440, 392, c="#8197b0", fuss=1110)
    l.blatt(welle(930, 34, 1250, .4), "#b4c0c8", 15)
    l.blatt(welle(990, 30, 900, 2.0), "#8ba5b0", 17)
    l.blatt(tannen(welle(1078, 26, 1100, 1.0), 5), "#4d7682", 17)
    l.wolken(("#fdf1e0", "#f6dcc2"), (560, 640, 620, 110), (1520, 560, 640, 120), (3030, 500, 720, 130))
    l.see(1110, ["#eccfb0", "#b9c6c5", "#86a9b4", "#5f8ea0", "#417487"], seed=1)
    l.glitzern(345, 1130, 1420, 90, "#d9553d")
    l.kraeusel(1, 46, (1130, 1330), "#f7ead8")
    l.torii(2320, 1300, 1.0)
    u = 1262 - buckel((120, 1500, 620), (70, 3500, 520), (-190, 520, 330), (-70, 2300, 330))
    for x, g, v in ((1130, 250, 1), (1830, 270, -1), (3190, 250, -1), (3730, 270, -1)):
        l.matsu(x, u[x + RND] + 24, g, v, "#fdf7ee")
    l.blatt(u, "#b9cddb", 24)
    l.blatt(welle(1370, 22, 1900, 2) - buckel((60, 1600, 500)), "#cddbe5", 22)
    l.blatt(1470 - buckel((105, 330, 430), (60, 2950, 520)) + 40 * np.sin(x_ / 330 + 2), "#e3ebf1", 26)
    l.figur(setze(kranich(), 520, 1466, .86, 0, True, um=(560, 1400)), KRANICH, 24, 5)
    l.holz(([(3060, 1700), (3010, 1380), (3100, 1080), (3010, 800), (2880, 560), (2910, 260), (2850, -60)], [210, 165, 140, 118, 96, 74, 56]), ([(3080, 1010), (3290, 930), (3470, 985), (3690, 900), (3850, 930)], [74, 54, 42, 30, 12]),
           ([(2990, 800), (2720, 800), (2440, 890), (2190, 850)], [62, 46, 34, 14]), ([(2890, 250), (2610, 190), (2310, 235), (1950, 180), (1610, 220), (1330, 195)], [60, 50, 40, 32, 24, 10]), ([(2900, 180), (3150, 150), (3450, 210), (3770, 140), (3980, 170)], [56, 42, 34, 24, 14]), ([(3060, 760), (3280, 610), (3560, 620)], [54, 38, 14]), hell="#7c4d3c", d=22)
    for q in ((3270, 895, 160, 104), (3500, 955, 180, 112), (3730, 875, 200, 120), (3300, 600, 175, 108), (3590, 610, 200, 120), (2200, 840, 180, 110), (2450, 880, 190, 114), (2700, 790, 160, 98), (1330, 185, 150, 92), (1570, 210, 200, 108), (1810, 172, 160, 92), (2050, 182, 190, 108), (2310, 232, 200, 114), (2580, 182, 180, 104), (3130, 158, 160, 98), (3360, 212, 190, 108), (3620, 164, 190, 108), (3870, 172, 200, 112), (2850, 70, 210, 118)):
        l.polster(*q, KIEFER, "#fdf7ee")
    l.band(1, "rot", "akayoroshi", 5)


def februar(l):
    """Tauwetter im Dorf, die Pflaumen blühen vor dem letzten Schnee"""
    l.grund("#fde9d4")
    l.himmel(["#fbd8c0", "#ecc3b8", "#c6b9c4", "#95a3bf", "#677fa8", "#3f5a86"], 760, 95, 2.1)
    l.wolken(("#fff4e8", "#f4d9cf"), (520, 330, 620, 110), (2260, 560, 700, 130), (3080, 700, 640, 110))
    l.blatt(welle(850, 60, 1500, 1.0), "#b9bfd0", 15)
    l.blatt(welle(950, 44, 1150, 3.1), "#8f9fb8", 17)
    l.blatt(tannen(welle(1060, 22, 1300, .3), 8), "#5a7690", 17)
    g = welle(1110, 18, 1300, 2.0)
    l.blatt(g, "#e2e9ef", 20)
    for x, y, k in ((2130, 1150, 1.0), (2380, 1176, 1.2), (2660, 1170, .95), (3310, 1180, 1.1)):
        l.haus(x, y, k, "#f7f6f2", "#8f7059", first="#5a463c")
    l.blatt(welle(1220, 22, 1700, 4.0), "#cbd9e3", 20)
    h = welle(1330, 22, 1500, 1.2)
    l.gras(3, 34, h, "#6f9a72", (60, 110))
    l.blatt(h, "#a9c79a", 20)
    l.blatt(welle(1440, 24, 1900, .5), "#e3eaf1", 24)
    l.bluehend("pflaume", [(250, 1240, 96), (520, 1290, 86), (760, 1200, 92), (800, 470, 90), (620, 300, 82), (1130, 300, 92), (1330, 215, 84), (1700, 265, 92), (1160, 1290, 92), (1420, 1390, 84)],
               [(690, 180, 27, -80), (890, 330, 27, -20), (120, 1130, 27, 200), (950, 640, 24, 40), (1500, 350, 27, 80), (1830, 350, 27, 40), (1300, 1220, 25, -80)],
               ([(-40, 1420), (150, 1180), (420, 1130), (700, 1100), (980, 1200), (1240, 1330), (1430, 1330)], [130, 100, 78, 60, 44, 30, 12]), ([(660, 1100), (800, 860), (850, 600), (760, 380), (690, 240)], [56, 42, 32, 22, 10]), ([(830, 520), (1010, 360), (1300, 275), (1600, 285), (1840, 285)], [34, 28, 22, 16, 9]))
    l.figur(setze(grasmuecke(), 880, 542, 1.34, 0, True), VOGEL, 24, 5)
    l.bluehend("pflaume", [(2130, 420, 108), (2380, 640, 116), (2300, 250, 96), (2620, 330, 112), (2700, 760, 104), (2120, 820, 96), (3130, 330, 110), (3400, 210, 100), (3370, 560, 118), (3660, 400, 112), (3700, 760, 104), (3190, 850, 100), (3540, 990, 96)],
               [(2030, 600, 31, 200), (2480, 180, 31, -80), (2840, 520, 31, 0), (3820, 560, 31, 10), (3560, 150, 31, -80), (3260, 700, 29, 170), (3830, 900, 29, 40)],
               ([(3090, 1700), (3010, 1380), (3080, 1080), (2960, 820), (2970, 560), (3030, 260), (2990, -40)], [230, 180, 140, 112, 84, 60, 40]), ([(3010, 900), (2760, 830), (2500, 860), (2260, 760), (2060, 640)], [74, 56, 42, 28, 11]), ([(2960, 560), (2740, 500), (2480, 440), (2260, 360), (2150, 330)], [58, 44, 34, 24, 11]),
               ([(3060, 1000), (3260, 900), (3520, 850), (3740, 830)], [66, 48, 34, 14]), ([(2980, 500), (3200, 460), (3480, 400), (3700, 280)], [54, 42, 30, 14]))
    l.band(1, "rot", "akayoroshi", -5)


BLASS = {"kirsche": ("#f0a3b4", "#ffeef0"), "faden": "#d4486c", "staub": "#f2c45e", "herz": "#c43a62"}


def maerz(l):
    """Kirschblüte am Fluss, gegenüber die Pagode, am Ufer der Festvorhang"""
    l.grund("#fef1dc")
    l.himmel(["#f6ecd2", "#d9e6cd", "#aed4c8", "#7bbabc", "#4c9aa6", "#2f7788"], 800, 95, 3.4)
    l.wolken(("#ffffff", "#f7e6e2"), (960, 650, 700, 130), (3060, 760, 620, 110))
    l.blatt(welle(880, 50, 1400, .2), "#b9d8cb", 15)
    l.blatt(welle(960, 40, 1050, 2.4), "#8cbcae", 17)
    KI = ("#e289a0", "#fbd3da")
    l.pagode(2500, 1050, .98)
    for i, x in enumerate(range(-20, 3960, 116)):
        l.krone(x + 30 * math.sin(i * 2.1), 1104 + 12 * math.sin(i), 96 + 16 * math.sin(i * 1.7), KI, i)
    l.see(1096, ["#f4e6d2", "#cfe6dd", "#a3d0cd", "#7bb8bd", "#559fab"], seed=2)
    l.kraeusel(2, 54, (1120, 1380), "#fbf6ea")
    l.bogenbruecke(3420, 1204, 660, 130, land="#7fb07c", laub=KI)
    l.boot(2160, 1276, 1.05)
    g = 1400 - buckel((190, 200, 620), (50, 2900, 520), (110, 3950, 420)) + 10 * np.sin(x_ / 190)
    l.gras(5, 40, g, "#5b9a62", (60, 120), (900, 3930))
    l.blatt(g, "#8fc07f", 22)
    l.blatt(welle(1480, 22, 1500, 1.6), "#5f9f66", 24)
    vorhang(l)
    l.bluehend("kirsche", [(180, 320, 100), (440, 210, 94), (690, 350, 104), (330, 540, 96), (860, 190, 88), (560, 580, 90), (870, 580, 86), (1120, 280, 96), (1400, 175, 90), (1700, 280, 98), (1850, 540, 92), (1080, 580, 88), (2130, 250, 108), (2400, 420, 116), (2690, 260, 110), (2200, 630, 104), (2490, 600, 98), (2830, 580, 104), (3100, 280, 110), (3380, 440, 116), (3680, 260, 108), (3140, 660, 106), (3520, 730, 108), (3790, 580, 102)],
               [(90, 620, 29, 100), (720, 660, 29, 90), (1240, 440, 29, 80), (1560, 400, 29, 80), (2060, 460, 31, 110), (2360, 800, 31, 90), (2740, 880, 31, 80), (3280, 820, 31, 100), (3700, 890, 31, 80), (3000, 480, 31, 90)],
               ([(-40, 180), (240, 110), (560, 90), (900, 60), (1240, 80), (1620, 60), (1980, 100), (2340, 80), (2700, 130), (3060, 90), (3420, 130), (3780, 80), (3960, 110)], [86, 74, 66, 58, 54, 56, 62, 70, 78, 84, 92, 100, 108]), ([(250, 115), (290, 350), (410, 560)], [36, 26, 12]), ([(620, 90), (760, 300), (800, 560)], [36, 26, 12]), ([(1030, 65), (1140, 310), (1100, 520)], [34, 24, 12]), ([(1660, 65), (1800, 300), (1850, 500)], [34, 24, 12]),
               ([(2300, 82), (2280, 350), (2240, 620), (2350, 770)], [44, 34, 24, 10]), ([(2740, 130), (2650, 400), (2650, 660), (2730, 850)], [46, 36, 26, 10]), ([(3260, 110), (3260, 360), (3180, 580), (3270, 790)], [48, 36, 26, 10]), ([(3740, 90), (3590, 350), (3590, 640), (3690, 860)], [50, 38, 26, 10]), farben=BLASS)
    l.einzeln(7, 90, lambda x, y, w, g: rund(x, y, w, 23 * g, 15 * g, .3), "#fbd3da", (640, 1540), 6)
    l.band(1, "rot", "miyoshino", 5)


def vorhang(l):
    """Der Festvorhang spannt sich über die erste Karte, jede Falte ist ein eigener Streifen"""
    ob = lambda x: 970 + 46 * np.sin((np.asarray(x, float) + 60) / 1050 * math.pi)
    with l.lage(26):
        for i in range(8):
            a, e = -6 + i * 117, -6 + (i + 1) * 117 + 10
            u = np.linspace(a, e, 12)
            un = np.linspace(a - 6, e + 6, 12)
            l.fl(np.concatenate([np.stack([u, ob(u) + 260], 1), np.stack([un, np.full(12, 1640.)], 1)[::-1]]), "#c4322c" if i % 2 else "#f6ece0", 7)
        x = np.linspace(-6, 930, 81)
        for a, b, c in ((200, 292, "#f3c25c"), (0, 226, "#3b3080")):
            l.fl(np.concatenate([np.stack([x, ob(x) + a], 1), np.stack([x, ob(x) + b], 1)[::-1]]), c, 9)
        for i in range(4):
            q = 120 + i * 228
            l.teile(chrysantheme(q, float(ob(q)) + 112, 78, i * 9), {"kiku0": "#e2d9f2", "kiku1": "#efe8fa", "kiku2": "#f8f4fd", "kiku3": "#ffffff", "kern": "#f2cd72"}, 3)
    l.lin(np.stack([x, ob(x) - 2], 1)[::8], 17, "#e9bd62", 8)
    l.fl(np.array([(910, 860), (942, 860), (942, 1640), (910, 1640)]), "#7a4a34", 16)
    l.fl(kreis(926, 852, 27, 40), "#e9bd62", 9)


def april(l):
    """Abend unter der Glyzinienlaube am Teich"""
    l.grund("#fde3b8")
    l.himmel(["#f9ccaa", "#e6adae", "#b98fb8", "#8a74ae", "#5d549b", "#393877"], 800, 95, 5.0)
    l.scheibe(300, 590, 180, "#fff3cf", ("#f3c4a8", "#f6d3a6"), 14)
    l.wolken(("#fbdcc8", "#efb9b4"), (1080, 720, 700, 120), (2560, 560, 640, 110), (40, 800, 560, 90))
    l.blatt(welle(890, 50, 1400, 1.6), "#a78fbe", 15)
    l.blatt(welle(975, 40, 1050, 3.9), "#7d70a8", 17)
    l.blatt(tannen(welle(1075, 22, 1250, 2.0), 11), "#524f86", 17)
    l.haus(2640, 1124, 1.0, "#5d4f6e", "#8a7390", "#ffdf96", "#3d3456")
    l.haus(3300, 1124, 1.15, "#5d4f6e", "#8a7390", "#ffdf96", "#3d3456")
    l.see(1112, ["#eebfa9", "#c79cb2", "#9a7fae", "#7468a2", "#545490"], seed=5)
    l.glitzern(300, 1140, 1440, 80, "#ffe7b0")
    l.kraeusel(4, 50, (1140, 1420), "#e9c6d0")
    l.bogenbruecke(1960, 1230, 520, 100, "#8a3f5a", "#5b2a44", "#3f5570", ("#3c4c78", "#6c78a6"))
    g = 1480 - buckel((80, 1300, 420), (90, 3300, 700), (40, 200, 400)) + 9 * np.sin(x_ / 175)
    for x in (90, 1090, 2050, 2890, 3830):  # Pfosten der Laube
        l.fl(np.array([(x - 21, 90), (x + 21, 90), (x + 23, 1560), (x - 23, 1560)]), "#5b3c3c", 14)
    l.gras(9, 46, g, "#4d8a74", (70, 130))
    l.blatt(g, "#2f6258", 24)
    l.fl(np.array([(-80, 210), (3990, 210), (3990, 246), (-80, 246)]), "#6d4a46", 14)
    trauben = [(180, 500, 28), (640, 420, 28), (860, 470, 30), (1060, 760, 34), (1240, 420, 26), (1700, 470, 28), (1890, 820, 34), (2080, 700, 38), (2270, 930, 42), (2470, 640, 38), (2670, 860, 42), (2860, 600, 34), (3000, 900, 40), (3200, 660, 38), (3400, 960, 42), (3600, 700, 38), (3790, 880, 40)]
    for x, h, r in trauben:
        l.figur(glyzinie(x, 250, h, r), None, 18, 4)
    l.figur(setze(haltungen.kuckuck(), 486, 880, .92, 28), KUCKUCK, 24, 5)
    for i, x in enumerate(range(40, 3920, 118)):
        l.figur(fieder(x, 176 + 12 * math.sin(i), 90 + 34 * math.sin(i * 2.3), 150 + 20 * math.sin(i * 1.3), 4, .40, .14), None, 10, 3)
    l.fl(np.array([(-80, 84), (3990, 84), (3990, 122), (-80, 122)]), "#7d5650", 14)
    l.holz(([(-40, 170), (300, 130), (700, 190), (1100, 140), (1500, 190), (1900, 135), (2300, 190), (2700, 140), (3100, 185), (3500, 135), (3950, 180)], [58, 50, 46, 54, 48, 56, 50, 58, 52, 60, 56]), hell="#7c4d3c")
    for i, x in enumerate(range(100, 3920, 236)):
        l.figur(fieder(x, 150 + 20 * math.sin(i * 3), 60 + 60 * (i % 2), 136, 4, .42, .14), {"blatt": ("#3b7258", "#74ab84")}, 11, 3)
    l.band(1, "rot", None, -5)


def mai(l):
    """Iris im Morgendunst, über das Moor führt der Steg in Zacken"""
    l.grund("#fdf6d6")
    l.himmel(["#f1eec4", "#dce6bd", "#b9d3b2", "#8fbaa4", "#639a8e", "#3f7c77"], 780, 95, .5)
    l.scheibe(3416, 440, 135, "#fffbe4", ("#dbe6bb", "#eef0c8"), 12)
    l.blatt(welle(880, 44, 1500, 1.4), "#c5dcbc", 15)
    l.blatt(welle(970, 34, 1100, 3.0), "#94bda4", 17)
    l.blatt(tannen(welle(1056, 22, 1300, .3), 14), "#5c9583", 17)
    l.see(1085, ["#eef0cf", "#cfe2c6", "#a9cfba"], seed=4)
    for i, x in enumerate(range(1020, 3920, 170)):  # ferne Horste
        x += 30 * math.sin(i * 3)
        busch(l, x, 1236, 160, 7, i + 50, 8, ("#4f8f7c", "#5f9f88", "#74b096"))
        l.figur(irisbluete(x, 1062 + 26 * math.sin(i * 2), 42, 0), {"iris": "#7a68b8", "dom": "#a99bd8", "irisader": "#7a68b8"}, 8, 2)
    l.blatt(welle(1204, 12, 420, 1.0), "#9ac8b5", 13)
    for x, h, n, xb, yb in ((205, 640, 9, 250, 560), (565, 590, 8, 610, 440), (850, 680, 7, 860, 640)):
        busch(l, x, 1290, h, n, int(x))
        l.lin([(x + 24, 1290), (xb, yb)], [18, 14], "#3f7d62", 7)
    l.blatt(welle(1252, 13, 520, 2.4), "#79b0a2", 15)
    l.kraeusel(6, 26, (1225, 1330), "#dcefdc")
    l.blatt(welle(1352, 15, 640, 4.0), "#4f9288", 17)
    l.blatt(welle(1470, 17, 760, .8), "#357a74", 19)
    l.kraeusel(7, 26, (1370, 1540), "#9fd0c0")
    steg(l, (2560, 1172), (3240, 1244), 26, 40, .5)
    steg(l, (3300, 1240), (1960, 1294), 40, 66, .7)
    steg(l, (1000, 1220), (2060, 1310), 62, 80, .8)
    for x, y, r in ((250, 540, 140), (610, 418, 148), (864, 620, 110)):
        l.figur(irisbluete(x, y, r, 4 * math.sin(x)), None, 22, 6)
    steg(l, (1030, 1240), (380, 1300), 104, 124, 1.25)
    steg(l, (-60, 1340), (560, 1450), 130, 150, 1.5)
    for x, y in ((2596, 470), (3236, 430), (3566, 450)):
        l.figur(knospe_iris(x, y), None, 14)
    for x, h, s in ((1070, 760, 11), (1880, 700, 12), (2120, 1000, 13), (2420, 840, 14), (2760, 1020, 15), (3060, 860, 16), (3380, 1040, 17), (3720, 900, 18)):
        busch(l, x, 1640, h, 9, s, 20)
    for x, y, r0, x1 in ((1080, 960, 116, 1072), (1880, 1040, 112, 1880), (2110, 680, 154, 2120), (2440, 900, 150, 2420), (2760, 640, 158, 2760), (3080, 860, 150, 3060), (3400, 620, 158, 3390), (3720, 850, 154, 3720)):
        l.lin([(x1, 1640), (x, y)], [20, 15], "#3f7d62", 7)
        l.figur(irisbluete(x, y - 14, r0, 6 * math.sin(x)), None, 24, 6)
    l.band(1, "rot", None, 5)


def busch(l, x, y, h, n, seed, d=17, c=("#24594b", "#357561", "#4f8f6c")):
    """Horst aus Schwertblättern in zwei Lagen"""
    r = np.random.default_rng(seed)
    for j in range(2):
        with l.lage(d * (.6 + .4 * j)):
            for i in range(n):
                w, k, b = r.uniform(-104, -76), h * r.uniform(.66, 1.05), r.uniform(-.06, .06)
                if (i + j) % 2:
                    l.teile(schwert(x + (i - n / 2) * h * .066, y, w, k, h * .07, b), {"schwert": c[j + (i % 3 == 0)]}, 5)


def steg(l, a, b, w0, w1, dick=1.):
    """Ein Stück Steg: drei Bohlen auf Pfosten"""
    a, b = np.array(a, float), np.array(b, float)
    with l.lage(15 * dick):
        for t in (.08, .92):
            m, k = a + (b - a) * t, (w0 + (w1 - w0) * t)
            for s in (-.42, .42):
                x, y = m[0], m[1] + k * s
                l.fl(np.array([(x - 12 * dick, y), (x + 12 * dick, y), (x + 12 * dick, y + 120 * dick), (x - 12 * dick, y + 120 * dick)]), "#7a5238", 3)
        l.fl(np.array([a - [0, w0 / 2], b - [0, w1 / 2], b + [0, w1 / 2 + 9 * dick], a + [0, w0 / 2 + 9 * dick]]), "#8a5f40", 3)
        for i in range(3):
            u0, u1 = -.5 + i / 3 + .012, -.5 + (i + 1) / 3 - .012
            l.fl(np.array([a + [0, w0 * u0], b + [0, w1 * u0], b + [0, w1 * u1], a + [0, w0 * u1]]), ton("#c99a68", "#e8c795", i / 2), 3.5 * dick)


def knospe_iris(x, y):
    return [Teil("schwert2", rohr([(x + 6, 1640), (x, y + 60)], [16, 12]), -90), Teil("iris", feder(x, y + 80, -90, 150, 46), -90), Teil("schwert2", feder(x, y + 130, -94, 120, 40), -94)]


def juni(l):
    """Ein Garten nach dem Regen, die Pfingstrosen sind offen"""
    l.grund("#fdf3c8")
    l.himmel(["#f3e9b4", "#d9e2ae", "#a9cfaa", "#78b29f", "#4c8f8f", "#2f6c78"], 780, 95, 4.2)
    l.wolken(("#fffbe6", "#eee9c0"), (1020, 520, 700, 130), (2920, 470, 680, 130), (-20, 760, 560, 90))
    l.blatt(welle(860, 56, 1400, 2.8), "#b5d3a9", 15)
    l.blatt(welle(950, 44, 1050, .6), "#86b596", 17)
    l.blatt(tannen(welle(1056, 24, 1300, 4.1), 17), "#4f8e7e", 17)
    l.pagode(1190, 1092, 1.0, "#a8503a")
    l.see(1092, ["#f0e8bb", "#c6dfba", "#96c5ad", "#6cab9d"], seed=3)
    l.kraeusel(8, 34, (1110, 1270), "#f6f3d6")
    g = 1290 - buckel((70, 300, 700), (60, 3300, 700), (-50, 2400, 420)) + 9 * np.sin(x_ / 180)
    l.gras(15, 50, g, "#5a9a64", (60, 120))
    l.blatt(g, "#8cbd78", 22)
    l.laterne(3384, 1372, 1.3)
    l.blatt(welle(1400, 22, 1500, 2.2), "#5c9c66", 22)
    l.blatt(welle(1510, 20, 1200, .4), "#3b7a56", 24)
    H1 = {"rose0": "#f0bccb", "rose1": "#f7d2dc", "rose2": "#fce6eb", "rose3": "#ffffff"}

    def rose(x, y, r, sicht=None, seed=1, f=None):
        l.lin([(x + 14, 1660), (x - 8, (1660 + y) / 2), (x, y)], [22, 20], "#4f7a4c", 7)
        for i, z in enumerate(np.arange(y + r * 1.75, 1600, 170)):
            for u, w in ((0, 26 - 8 * (i % 2)), (40, 154 + 8 * (i % 2))):
                l.figur(rosenlaub(x + 3, z + u, w, min(r * 1.3, 210)), None, 11, 3)
        for w, k in ((168, 1.0), (12, 1.0), (-154, .95), (-26, .95), (128, .9), (52, .9)):
            a = math.radians(w)
            l.figur(rosenlaub(x + r * .55 * math.cos(a), y + r * .5 * math.sin(a), w, r * 1.15 * k), None, 12, 3)
        l.figur(pfingstrose(x, y, r, seed * 25, sicht, seed), f, 22, 7)
    for x, y, r in ((2810, 640, 70), (1960, 1040, 60)):  # Knospen
        l.lin([(x + 10, 1660), (x, y)], [15, 12], "#4f7a4c", 6)
        l.figur(rosenlaub(x + 2, y + r * 1.3, 24, r * 1.8) + rosenlaub(x, y + r * 1.9, 158, r * 1.8), None, 10, 3)
        l.figur(pfingstrose(x, y, r, 10, neig(80, .8), 3), None, 14, 4)
    rose(470, 1130, 218, None, 2)
    rose(820, 1400, 132, neig(20, .85), 3, H1)
    rose(130, 1420, 136, neig(-20, .85), 4)
    rose(1130, 1220, 140, None, 5, H1)
    rose(1840, 1270, 142, None, 6)
    rose(2210, 760, 190, neig(-60, .9), 7)
    rose(2620, 1120, 204, None, 8, H1)
    rose(2300, 1330, 164, neig(10, .86), 9)
    rose(3110, 860, 186, None, 11)
    rose(3130, 1370, 154, neig(-10, .86), 12, H1)
    rose(3700, 1090, 204, None, 13)
    for x, y, g0, w, o in ((290, 540, 162, -26, 1.0), (690, 390, 142, 24, .7)):
        l.figur(setze([Teil(a.art, np.asarray(a.p) * g0, a.ri, a.breite and a.breite * g0) for a in falter(o)], x, y, 1, w), FALTER, 24, 5)
    l.band(1, "blau", None, -5)


def juli(l):
    """Hochsommer: Quellwolken über den Hügeln, der Buschklee hängt voll"""
    l.grund("#eaf3e6")
    l.himmel(["#cfe6e6", "#a3d0e2", "#74b3d8", "#4794c6", "#2a74ad", "#1d5688"], 760, 95, 1.3)

    def quell(x, y, k, seed):
        """Quellwolke aus vier Bögen, der vorderste am hellsten"""
        r = np.random.default_rng(seed)
        for j, c in enumerate(("#a9cbdd", "#c9deea", "#e4eff4", "#fbfdfd")):
            q, h = 1 - j * .13, k * (250 - j * 62)
            P = []
            for i in range(9):
                a = i / 8
                P.append((x + k * (a - .5) * 640 * q + r.uniform(-16, 16) * k + j * 18, y - h * math.sin(a * math.pi) ** .8 * r.uniform(.72, 1.05), k * r.uniform(70, 104) * (1 - j * .08)))
            m = [(a[0] + a[2] * math.cos(w), a[1] + a[2] * math.sin(w)) for a in P for w in np.linspace(0, math.tau, 40)]
            with l.lage(13):
                for a in P:
                    l.fl(kreis(a[0], a[1], a[2], 60), c, 0)
                l.fl(np.array([(P[0][0], y - h * .1)] + [(a[0], a[1]) for a in P[1:-1]] + [(P[-1][0], P[-1][1]), (P[-1][0] + P[-1][2], P[-1][1]), (P[-1][0] + P[-1][2], y + 300), (P[0][0] - P[0][2], y + 300), (P[0][0] - P[0][2], P[0][1])]), c, 0)
    for q in ((560, 800, 1.0, 2), (1480, 830, 1.05, 5), (2480, 800, 1.35, 3), (3560, 830, 1.05, 4)):
        quell(*q)
    l.blatt(welle(905, 40, 1400, 3.3), "#9fd0c0", 16)
    l.blatt(welle(985, 34, 1000, 1.1), "#74b698", 17)
    l.blatt(tannen(welle(1066, 22, 1300, 2.7), 21), "#3f8a6c", 17)
    l.blatt(welle(1110, 20, 1500, .4), "#c3d97f", 18)
    for i, x in enumerate((1230, 2160, 2720, 3480)):
        l.haus(x, 1150 + 10 * (i % 2), .9)
    for i, x in enumerate((1066, 2350, 3150, 3710)):
        l.krone(x, 1160, 120, ("#2f7a52", "#84bf6e"), i, "#5b3f30")
    l.blatt(welle(1196, 14, 900, 2.9), "#a5cb6c", 16)
    l.blatt(welle(1270, 16, 1100, 5.0), "#82b95f", 18)
    h = welle(1368, 20, 1500, 1.9) - buckel((40, 500, 600))
    l.gras(18, 60, h, "#4c9a56", (70, 130))
    l.blatt(h, "#5da75a", 22)
    k = lambda *q: [l.figur(klee(*z), None, 15, 3) for z in q]
    k(([(60, 1640), (30, 1100), (110, 640), (330, 340), (520, 310)], 21, 31, .55, 1), ([(1010, 1640), (960, 1060), (850, 620), (690, 410)], 19, 29, .55, -1))
    l.figur(setze(eber(), 34, 850, .76), EBER, 26, 5)
    for x, y, g in ((676, 1180, .30), (520, 1236, .27)):  # zwei Frischlinge laufen hinterher
        l.figur(setze(haltungen.frischling(), x, y, g), EBER | {"streifhell": "#f0cf9a"}, 16, 3)
    v = welle(1470, 20, 1300, .2)
    l.gras(19, 46, v, "#7cbd68", (60, 110))
    l.blatt(v, "#38824f", 24)
    k(([(1040, 1640), (1060, 1100), (1130, 640), (1330, 290)], 20, 30, .55, 1), ([(1900, 1640), (1890, 1140), (1820, 700), (1640, 310)], 20, 30, .55, -1))
    k(([(2030, 1640), (2060, 1080), (2190, 560), (2520, 240)], 23, 34, .55, 1), ([(2180, 1640), (2320, 1160), (2560, 800), (2850, 700)], 18, 33, .55, 1), ([(2420, 1640), (2620, 1330), (2860, 1200)], 11, 32, .55, 1),
      ([(3860, 1640), (3840, 1080), (3700, 560), (3380, 240)], 23, 34, .55, -1), ([(3700, 1640), (3560, 1160), (3330, 830), (3060, 730)], 18, 33, .55, -1), ([(3450, 1640), (3270, 1340), (3020, 1210)], 11, 32, .55, -1))
    l.band(1, "rot", None, 5)


def august(l):
    """Der Herbstmond geht über den Grashügeln auf"""
    l.grund("#fcd894")
    l.himmel(["#f5a552", "#ea8342", "#d2553a", "#a63238", "#73233c", "#43183a"], 800, 90, 1.0, 48)
    l.scheibe(500, 540, 270, "#fff3d2", ("#f0924a", "#f7b264"), 18)
    l.fuji(3290, 660, .74, "#8f3e48", "#efb08c", 17, 1160)
    l.wolken(("#fbc988", "#f0a25c"), (190, 800, 640, 100), (1480, 900, 640, 110), (2560, 400, 760, 120))
    l.blatt(welle(990, 30, 1500, .8), "#b04e3f", 17)
    l.blatt(tannen(welle(1090, 24, 1200, 2.2), 25), "#7c3240", 18)
    l.blatt(welle(1150, 26, 1000, 4.0), "#d98a50", 15)
    a, b = 1290 - buckel((250, 300, 560), (200, 2050, 700), (150, 3500, 620)), 1410 - buckel((150, 900, 560), (160, 2900, 720))
    l.gras(26, 80, a, "#7a3a4e", (60, 110))
    l.blatt(a, "#55263c", 22)
    l.gras(27, 80, b, "#55294a", (70, 130))
    l.blatt(b, "#371a33", 24)
    for x, y, g, z, w in ((1120, 270, .58, 0, 4), (1440, 470, .56, 1, -4), (1086, 748, .52, 0, 2)):
        l.figur(setze(gans(z), x, y, g, w), GANS, 22, 3)
    for x, y, g in ((2110, 300, .17), (2220, 346, .17), (2330, 396, .17), (2006, 424, .17)):
        l.figur(setze(gans(0), x, y, g, 3), {k: "#2f1730" for k in GANS} | {"bauch": "#5a2b40"}, 9, 0)
    for x, h, n in ((120, 640, .20), (330, 520, .22), (820, 620, -.18), (1050, 430, .20), (1340, 540, .20), (1650, 460, .22), (1790, 640, -.16), (2060, 860, .18), (2230, 1060, .18), (2430, 780, .20), (2640, 980, .16), (2830, 700, -.20),
                    (3020, 600, .18), (3170, 440, .20), (3400, 540, .20), (3560, 1040, .16), (3690, 780, .18), (3850, 930, -.14)):
        l.figur(susuki(x, 1620, h, n, 8, 1), {"halm": "#d9a86c", "stiel": "#d9a86c", "wedel": ("#eed0a0", "#fdf0d2")}, 20, 3)
    c = welle(1530, 18, 1500, 1)
    l.gras(28, 60, c, "#35193a", (80, 150))
    l.blatt(c, "#1f1024", 26)


def september(l):
    """Chrysanthemen am Bambuszaun, im Tal liegt goldener Nebel"""
    l.grund("#fff0c0")
    l.himmel(["#fbdc96", "#f3c078", "#e3b888", "#b9b698", "#7fa0a0", "#456f86"], 760, 95, 2.9)
    l.wolken(("#fff3cd", "#f7d694"), (60, 420, 700, 120), (2280, 400, 760, 130), (3380, 560, 620, 110), (1320, 760, 560, 90))
    l.blatt(welle(850, 60, 1500, 4.4), "#e0bd84", 15)
    l.blatt(welle(945, 44, 1100, .9), "#b9976a", 17)
    l.blatt(tannen(welle(1050, 24, 1300, 2.6), 29), "#7d7a56", 17)
    l.pagode(3400, 1110, .95, "#8f4a34")
    l.blatt(welle(1096, 20, 1000, 5.2), "#f6d692", 15)
    l.haus(1250, 1170, 1.05)
    g = welle(1186, 18, 1500, 1.7)
    l.blatt(g, "#c9bf72", 20)
    with l.lage(15):  # Bambuszaun
        for x in range(-40, 3970, 74):
            y = 1136 + 12 * math.sin(x)
            l.fl(np.array([(x - 14, y), (x + 14, y), (x + 14, 1470), (x - 14, 1470)]), ("#a3a354", "#bdb968")[x % 148 > 74], 4)
        for y in (1190, 1370):
            l.fl(np.array([(-80, y), (3990, y), (3990, y + 26), (-80, y + 26)]), "#d5cd80", 6)
            for x in range(-40, 3970, 148):
                for v in (-1, 1):
                    l.lin([(x - 15, y + 13 - v * 17), (x + 15, y + 13 + v * 17)], 7, "#5a4430", 2)
    h = welle(1436, 14, 1300, 3)
    l.gras(31, 50, h, "#6f9a5c", (60, 110))
    l.blatt(h, "#4f7f50", 22)
    KF = {"g": {}, "w": {"kiku0": "#e0d8e6", "kiku1": "#ece6f0", "kiku2": "#f8f4f8", "kiku3": "#fff8e6"}, "r": {"kiku0": "#a5283f", "kiku1": "#c0435a", "kiku2": "#d96a7c", "kiku3": "#f0a0aa"}}

    def ku(x, y, r, c):
        l.lin([(x + 10, 1660), (x - 6, (1660 + y) / 2), (x, y)], [18, 16], "#56733c", 6)
        for i, z in enumerate(np.arange(y + r * 1.2, 1580, 175)):
            l.figur(kikulaub(x, z, 172 if i % 2 else 188, r * 1.1), None, 10, 5)
            l.figur(kikulaub(x, z + 30, -8 if i % 2 else 10, r * 1.1), {"blatt": ("#3b7258", "#74ab84")}, 10, 5)
        l.figur(chrysantheme(x, y, r, int(x) % 25), KF[c], 20, 5)
    for q in ((130, 640, 132, "w"), (380, 860, 180, "g"), (150, 1110, 116, "r"), (1120, 500, 130, "r"), (1090, 1080, 134, "g"), (1840, 640, 134, "g"), (1840, 1180, 128, "w"),
              (2110, 560, 160, "r"), (2420, 900, 200, "g"), (2740, 520, 168, "w"), (2160, 1240, 154, "w"), (2760, 1220, 150, "r"), (3100, 640, 180, "g"), (3430, 960, 194, "r"), (3730, 600, 168, "w"), (3080, 1230, 154, "w"), (3760, 1230, 160, "g")):
        ku(*q)
    l.fl(np.array([(330, 1440), (972, 1440), (972, 1640), (330, 1640)]), "#7a5038", 18)  # Tischchen
    l.fl(np.array([(330, 1356), (986, 1356), (986, 1462), (300, 1462)]), "#b07c56", 9)
    l.figur(schale(660, 1236, 258, -5), SCHALE, 22, 8)
    l.teile([Teil("zeichen", t.p, t.ri) for t in schrift("kotobuki", 662, 1252, 92, 182, -5)], {"zeichen": "#8f1a20"}, 2.5)
    l.band(1, "blau", None, -5)


def oktober(l):
    """Rotes Laub im Tal, hinten fällt ein Wasserfall"""
    l.grund("#fdebbf")
    l.himmel(["#f8dca4", "#e8cfa4", "#bccbb8", "#8ab0b6", "#5786a0", "#335f86"], 720, 95, .2)
    l.wolken(("#fff6e0", "#f3dcb4"), (1300, 480, 640, 110), (3060, 460, 700, 120))
    l.blatt(welle(740, 90, 1350, 5.6), "#c6bdb8", 15)
    l.blatt(welle(850, 70, 1050, 3.0), "#a39ca4", 17)
    with l.lage(17):  # Felsen, der Wasserfall in der Mitte
        for p, c in (([(2420, 1200), (2446, 1040), (2500, 930), (2530, 800), (2600, 730), (2690, 716), (2800, 700), (2860, 760), (2874, 880), (2900, 980), (2922, 1200)], "#6f7884"), ([(2446, 1200), (2462, 1060), (2520, 1010), (2548, 880), (2610, 800), (2648, 860), (2640, 980), (2700, 1200)], "#8b939c"), ([(2520, 1200), (2560, 1090), (2620, 1050), (2690, 1200)], "#a4abb2"), ([(2780, 1200), (2790, 860), (2826, 790), (2850, 900), (2846, 1010), (2894, 1200)], "#59626f")):
            l.fl(np.array(p, float), c, 7)
        for i, c in enumerate(("#c3dfe9", "#dcedf3", "#f5fafb")):
            l.fl(np.array([(2690 + i * 14, 706), (2772 - i * 14, 706), (2796 - i * 20, 1220), (2664 + i * 20, 1220)]), c, 4)
    F = (("#9c2f28", "#d9583a"), ("#b9552a", "#eb9650"), ("#b98a30", "#efc866"), ("#7f2430", "#c04038"), ("#6f7a42", "#adb56a"))
    for x, y, g, f in ((2560, 780, 70, 0), (2866, 780, 62, 1), (2458, 980, 66, 2), (2900, 1010, 66, 3)):
        l.krone(x, y, g, F[f], int(g))
    for rei, (yb, g0, dx) in enumerate(((1060, 88, 96), (1140, 118, 128))):
        for i, x in enumerate(range(-40, 3960, dx)):
            z = x + 20 * math.sin(i * 2.7)
            if not 2560 < z < 2880:
                l.krone(z, yb + 14 * math.sin(i * 1.3), g0 + 14 * math.sin(i * 1.9), F[(i * 7 + rei * 3) % 5], i)
    l.see(1130, ["#f0ecd0", "#b9d8d4", "#86b9c2", "#5a98aa", "#3a7a92"], seed=6)
    l.fl(kreis(2730, 1170, 130, 60, .16), "#fbfdfb", 5)
    l.kraeusel(9, 50, (1150, 1420), "#f2f6ee")
    g = 1360 - buckel((110, 300, 640), (-90, 2800, 420), (120, 3800, 480)) + 9 * np.sin(x_ / 185)
    l.gras(34, 40, g, "#a8863c", (60, 110), weg=((2350, 3150),))
    l.blatt(g, "#d3ab55", 22)
    l.blatt(welle(1480, 22, 1500, 2.6), "#a97c3c", 24)
    l.holz(([(1000, 1700), (930, 1300), (990, 900), (890, 520), (960, 200), (920, -60)], [190, 146, 116, 96, 78, 60]), ([(890, 580), (700, 380), (440, 320), (180, 240)], [58, 42, 30, 11]), ([(960, 330), (1240, 210), (1620, 200), (1960, 142)], [56, 42, 32, 27]),
           ([(1900, 146), (1980, 144), (2300, 200), (2640, 130), (3000, 190), (3400, 120), (3950, 180)], [26, 28, 34, 40, 48, 58, 70]), ([(2280, 198), (2230, 440), (2330, 700)], [28, 22, 10]), ([(2600, 135), (2640, 330), (2560, 520)], [28, 22, 10]), ([(3080, 180), (3060, 420), (3150, 700)], [34, 26, 11]), ([(3520, 130), (3600, 380), (3530, 640), (3640, 860)], [38, 30, 20, 10]), hell="#7c4d3c", d=22)
    AF = {"r": ("#b0352b", "#d9583a"), "o": ("#cf6a2c", "#ee9a4a"), "g": ("#d6a03a", "#f3cf68"), "t": ("#86222e", "#bb3a3c")}

    def ah(*q):
        for x, y, r, w, c in q:
            l.figur(ahornblatt(x, y, r, w), {"ahorn": AF[c], "ader": ton(AF[c][0], "#3a1014", .35), "rippe": ton(AF[c][0], "#3a1014", .35), "stiel": "#7a2a20"}, 17, 6)
    ah((160, 250, 126, 160, "r"), (420, 210, 116, -80, "o"), (330, 470, 108, 100, "t"), (640, 270, 116, -60, "r"), (640, 530, 108, 100, "g"), (860, 340, 108, 30, "r"), (890, 770, 100, 60, "o"))
    ah((1130, 290, 122, 80, "r"), (1350, 160, 108, -80, "g"), (1700, 180, 112, -70, "o"), (1850, 340, 126, 90, "r"), (1090, 1050, 128, 120, "o"), (1840, 1000, 130, 60, "t"), (1130, 1420, 122, 20, "r"), (1830, 1420, 116, 160, "g"))
    ah((2090, 290, 146, 110, "r"), (2350, 430, 150, 80, "o"), (2140, 630, 152, 120, "t"), (2430, 810, 150, 80, "r"), (2600, 270, 142, 70, "g"), (2690, 570, 144, 60, "r"), (2170, 1010, 144, 100, "g"), (2490, 1260, 142, 60, "t"), (2800, 1350, 122, 40, "o"), (2150, 1390, 132, 150, "o"))
    ah((3080, 310, 146, 110, "o"), (3330, 270, 142, 60, "r"), (3080, 650, 150, 110, "r"), (3310, 570, 144, 70, "g"), (3600, 340, 150, 100, "t"), (3790, 240, 136, 40, "o"), (3530, 750, 154, 100, "r"), (3790, 630, 144, 60, "g"), (3280, 960, 150, 120, "t"), (3690, 1040, 150, 70, "o"), (3130, 1300, 136, 160, "g"), (3500, 1360, 140, 80, "r"))
    tier = [Teil(t.art, spline([(236, 306), (270, 302), (260, 380), (282, 446), (250, 428), (234, 364)], 10, True), 85) if t.art == "latz" else t for t in haltungen.hirsch("aest") if t.art not in ("wedelw", "wedelr")]
    wedel = [Teil("wedelw", feder(690, 452, 62, 150, 74, .10), 62), Teil("wedelr", feder(690, 450, 58, 122, 46, .10), 58)]
    l.figur(setze(wedel + tier, 150, 570, .84), HIRSCH, 26, 5)
    ah((160, 1480, 90, -30, "o"), (700, 1490, 86, -150, "r"))
    l.band(1, "blau", None, 5)


def november(l):
    """Regen am Weidenfluss, von Osten zieht ein Gewitter heran"""
    l.grund("#ece6d2")
    l.himmel(["#d9d9c8", "#bcc8c2", "#9ab0b4", "#7994a0", "#5a7688", "#405a6e"], 790, 95, 3.9)
    l.blatt(welle(880, 46, 1400, 2.2), "#b3c2be", 15)
    l.blatt(welle(970, 38, 1100, .5), "#8ba4a8", 17)
    l.blatt(tannen(welle(1066, 22, 1300, 3.2), 37), "#587a82", 17)
    s = lambda a, h: (lambda t: t * t * (3 - 2 * t))(np.clip((x_ - a) / 760, 0, 1)) * h - 260 * (1 - np.clip((x_ - a) / 300, 0, 1))
    for i, (c, a, h) in enumerate((("#8a90a8", 2420, 1190), ("#6a6c92", 2560, 1100), ("#4d4b78", 2700, 1000), ("#35315f", 2830, 900))):  # Das Gewitter schiebt sich vor den Himmel
        r = np.random.default_rng(60 + i)
        g = s(a, h)
        with l.lage(22):
            l.blatt(g, c, 0, True)
            weg = np.concatenate([[0], np.cumsum(np.hypot(1, np.diff(g)))])  # Weg entlang der Kante: So liegen die Ballen überall gleich dicht
            z = float(weg[int(np.argmax(g > -90))])
            while z < weg[-1]:
                n, q = int(np.searchsorted(weg, z)), r.uniform(70, 112)
                l.fl(kreis(float(x_[n]), float(g[n]), q, 70), c, 0)
                z += q * 1.18
    l.haus(2130, 1126, 1.0, "#6b5a50", "#94806c")
    l.haus(2730, 1126, 1.05, "#5a4c4e", "#7d6d68")
    l.see(1112, ["#d3d6c8", "#a9bcbc", "#83a0a6", "#61858f", "#466c78"], seed=7)
    l.kraeusel(10, 50, (1135, 1390), "#e6ebe2")
    l.bogenbruecke(1590, 1226, 470, 90, "#9a5a46", "#5f3830", "#7d9a78", ("#4f7a60", "#93b388"))
    r = np.random.default_rng(8)
    for i in range(330):  # Regen: schmale Streifen, nach rechts dichter
        x, y, h = r.uniform(0, 1) ** .75 * 4000 - 40, r.uniform(40, 1480), r.uniform(60, 130)
        if x < 2900 or y > 420:
            l.fl(np.array([(x - 1.6, y), (x + 1.6, y), (x + 1.2 - h * .22, y + h), (x - 1.2 - h * .22, y + h)]), "#f3f5ee" if x < 2900 else "#cfd0f2", 2, 0, .8, 0)
    zacken = np.array([(3470, 260), (3650, 260), (3530, 640), (3690, 625), (3430, 960), (3565, 945), (3200, 1330), (3345, 1040), (3205, 1058), (3370, 760), (3220, 780)], float)
    with l.lage(24):
        l.fl(zacken, "#f0a93a", 0)
        l.fl((zacken - zacken.mean(0)) * [.80, .955] + zacken.mean(0) + [-4, -6], "#fbd25e", 6)
        l.fl((zacken - zacken.mean(0)) * [.52, .90] + zacken.mean(0) + [-8, -12], "#fff0b4", 6)
    for i, (c, y) in enumerate((("#5d5790", 330), ("#453f74", 250), ("#2f2a59", 160), ("#1f1b42", 70))):  # Wolken davor
        l.blatt(bogig(np.where(x_ > 2700 + i * 40, y * np.clip((x_ - 2700 - i * 40) / 260, 0, 1) ** .6 - 90, -300), 82, 70 + i, True), c, 22, True)
    g = 1410 - buckel((110, 420, 620), (50, 1700, 420), (80, 3300, 620)) + 9 * np.sin(x_ / 170)
    l.gras(38, 60, g, "#5f8a60", (60, 120))
    l.blatt(g, "#7f9c66", 22)
    l.blatt(welle(1490, 20, 1500, .8), "#4b7052", 24)
    l.holz(([(960, 1700), (900, 1300), (960, 900), (880, 520), (950, 200), (900, -60)], [190, 146, 116, 96, 78, 60]), ([(880, 500), (700, 250), (400, 190), (-60, 110)], [58, 40, 30, 20]), ([(940, 300), (1240, 150), (1640, 170), (2000, 110), (2420, 140), (2760, 110)], [58, 46, 38, 30, 22, 10]), hell="#7c4d3c", d=22)
    for x, y, h, n in ((90, 140, 620, 0), (210, 160, 430, .02), (330, 175, 330, 0), (720, 270, 200, 0), (1060, 230, 1000, 0), (1200, 170, 620, 0), (1350, 160, 380, 0), (1520, 165, 300, 0), (1700, 160, 420, 0), (1850, 138, 760, 0), (2010, 115, 1180, 0), (2110, 120, 900, 0), (2220, 128, 250, 0), (2560, 126, 260, 0), (2700, 114, 800, 0)):
        l.figur(weide(x, y, h, n, 66), None, 13, 3)
    l.figur(setze(haltungen.dichter("beugt"), 252, 518, .88), DICHTER, 26, 5)
    l.figur(setze(frosch(), 86, 1132, .72), FROSCH, 18, 4)
    l.figur(setze(schwalbe(), 1880, 560, .84, 0, True), SCHWALBE, 24, 4)
    with l.lage(24):
        for r0, c in ((170, "#efc878"), (154, "#b52e2c"), (120, "#fbf1dc")):
            l.fl(kreis(3640, 1240, r0, 100), c, 6)
        for i in range(3):  # Drei Wirbel
            v = i * math.tau / 3 - .5
            l.fl(rohr([(3640 + a * math.cos(v + d), 1240 + a * math.sin(v + d)) for a, d in ((44, 0), (60, .5), (76, 1.05), (86, 1.75), (90, 2.2))], [62, 54, 34, 14, 2], 10, rund=True), "#1f1b38", 5)
    l.band(2, "rot", None, -5)


def dezember(l):
    """Winternacht: Der Phönix kommt zu den Paulownien, und in der Ferne wartet wieder der Fuji"""
    l.grund("#f3e2ac")
    l.himmel(["#b9c8a4", "#7fae9f", "#4a8796", "#2b6283", "#1b4166", "#0f2548"], 860, 95, 1.9)
    l.einzeln(12, 110, lambda x, y, w, g: kreis(x, y, 4.6 * g, 14), "#f7e3a6", (90, 700), 4)
    l.scheibe(500, 520, 300, "#f6c85c", ("#3d7a90", "#5b99a0"), 18)
    l.wolken(("#f0c766", "#d9a544"), (1040, 440, 680, 110), (2560, 400, 700, 120), (3440, 520, 620, 110), (-40, 900, 620, 90))
    l.fuji(2045, 500, .82, "#4a7590", "#eef3ee", 18, 1180)
    l.blatt(welle(990, 36, 1400, 1.0), "#7fa8ad", 16)
    l.blatt(tannen(welle(1086, 24, 1200, 3.6), 41), "#2f5f78", 18)
    l.blatt(welle(1176, 26, 1500, .4), "#a9c4d2", 20)
    l.blatt(welle(1300, 24, 1200, 2.4), "#c9dae4", 22)
    l.blatt(welle(1430, 24, 1700, 4.6), "#e0eaf0", 24)
    BF = {"knospe": ("#c9983a", "#f0cb70"), "stiel": "#7a5a40"}
    bl = lambda *q: [l.figur(paulownienblatt(*z), BF, 18, 8) for z in q]
    ri = lambda *q: [l.figur(rispe(*z), BF, 16, 3) for z in q]
    l.holz(([(200, 1700), (196, 1560), (190, 1390)], [24, 20, 14]), ([(770, 1700), (776, 1560), (780, 1390)], [24, 20, 14]), ([(490, 1700), (490, 1390)], [26, 16]))
    bl((170, 1360, 172, 130), (800, 1360, 172, 50), (490, 1322, 188, 90))
    ri((190, 1370, 200, 2, 30, -.1), (490, 1370, 210, 3, 29, 0), (780, 1370, 200, 2, 30, .1))
    l.figur(setze(haltungen.phoenix(), 34, 360, .80), PHOENIX, 26, 4)
    for c, s in ((1464, 0), (2440, 1), (3416, 2)):
        v = (-1, 1, -1)[s]
        l.holz(([(c + 14, 1720), (c - 6, 1400), (c, 1070)], [46, 36, 22]), ([(c, 1330), (c + v * 90, 1000), (c + v * 220, 790)], [26, 21, 13]), ([(c, 1400), (c - v * 110, 1130), (c - v * 230, 930)], [26, 21, 13]), ([(c + 2, 1450), (c + v * 110, 1330), (c + v * 230, 1220)], [22, 17, 11]), ([(c + 4, 1520), (c - v * 110, 1420), (c - v * 215, 1320)], [22, 17, 11]))
        bl((c + v * 250, 760, 214, 90 - v * 62), (c - v * 260, 900, 220, 90 + v * 58), (c + v * 240, 1180, 214, 90 - v * 34), (c - v * 230, 1270, 206, 90 + v * 34), (c, 1060, 262, 90))
        ri((c + v * 220, 780, 440, 3, 42, .07 * v), (c - v * 230, 920, 440, 3, 42, -.07 * v), (c, 1080, 700, 4, 50, 0))
    l.einzeln(13, 150, lambda x, y, w, g: kreis(x, y, 7 * g, 18), "#ffffff", (100, 1520), 6)


SZENEN = [januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember]


def oeffnung(i):
    """Abstand zum Rand der Öffnung im vordersten Bogen. Oben und unten läuft die Schnittkante über alle vier Karten durch"""
    x = XX + i * W
    w = lambda z, l, p: np.sin(math.tau * z / l + p) + .55 * np.sin(math.tau * z / (l * .47) + 1.9 * p) + .22 * np.sin(math.tau * z / (l * .21) + p)
    kanten = [YY - (50 + 15 * w(x, 1180, .7)), (H - 50 - 14 * w(x, 1330, 2.6)) - YY, XX - (25 + 5 * w(YY, 900, 1.1 + i)), (W - 25 - 5 * w(YY, 820, 3.0 + i)) - XX]
    k = 26.
    return -k * np.log(sum(np.exp(-np.clip(a, -400, 400) / k) for a in kanten))


def male(k):
    m, art = int(k[:2]), k[3:]
    i = REIHE[m].index(art)
    l = Land(i)
    SZENEN[m - 1](l)
    b = l.b[:, RND:-RND]
    f = oeffnung(i)
    g = nd.gaussian_filter(f, 2)
    ny, nx = np.gradient(g)
    n = np.hypot(nx, ny) + 1e-3
    licht = -(.80 * ny + .45 * nx) / n  # Welche Seite der Schnittkante Licht bekommt
    zu = 1 - np.clip(f + .5, 0, 1)
    for d, a in ((34, .50), (11, .34)):  # Schatten des Rahmens auf der Landschaft
        s = nd.shift(nd.gaussian_filter(np.pad(zu, 90, mode="edge"), d * .62), (d * .8, d * .45), order=1, mode="nearest")[90:-90, 90:-90]
        b = b * (1 - a * s[..., None] * np.array([.86, .92, .80], np.float32))
    papier = hexf("#faf7f1") * korn()[7:7 + H, 11:11 + W][..., None]
    dick = np.clip(8.5 - f, 0, 1) * np.clip(f + .5, 0, 1)  # Der Bogen ist dick: Man sieht seine Schnittkante
    b = misch(b, papier * (.80 + .20 * licht)[..., None] * np.array([1, .985, .96], np.float32), dick)
    b = misch(b, papier + (1 - papier) * (np.clip(3.2 + f, 0, 1) * .8)[..., None], zu)
    return bild(b)


QUELLEN = """Kartendesign „Panorama“: 48 WebP-Dateien (dazu klein/), je vier Karten ergeben eine Landschaft

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/panorama.py
"""

if __name__ == "__main__":
    aufruf("panorama", male, QUELLEN, 78)
