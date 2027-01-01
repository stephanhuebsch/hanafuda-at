"""Werkzeug für das Kartendesign „Aquarell“: Wasserfarben auf rauem Papier, dazu Feder und Bleistift.

Gerechnet wird nicht mit Farben, sondern damit, wie viel Licht ein Farbauftrag schluckt: So mischen sich Lasuren wie echte, das Papier scheint durch,
und wo mehr Farbe steht, wird sie satter statt nur dunkler. Ein Auftrag (lavur) trocknet am Rand dunkler auf, sammelt sich in den Tiefen des Papiers,
und weitere Farben laufen in ihm auseinander. Umrisse sind nie glatt, und trockene Pinsel lassen das Papier blitzen.
Das Blatt ist vier Karten breit: ein Bild je Monat.
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from linien import B as BREIT, REIHE, bogen, leg, los, pol, rohr, rund, senkrecht, spline
from werkstoff import H, bild, hexf, laenge

YY, XX = np.mgrid[0:H, 0:BREIT].astype(np.float32)

M = 420  # so weit sind die Rauschfelder größer als das Blatt: Jeder Auftrag nimmt einen anderen Ausschnitt


def _feld(stufe, seed, okt=1):
    r = np.random.default_rng(seed)
    aus = 0
    for o in range(okt):
        s = stufe / 2 ** o
        k = (int((H + M) / s) + 4, int((BREIT + M) / s) + 4)
        z = np.asarray(Image.fromarray(r.normal(0, 1, k).astype(np.float32)).resize((BREIT + M, H + M), Image.BICUBIC))
        aus = aus + z * .5 ** o
    return (aus / aus.std()).astype(np.float32)


def _papier():
    r = np.random.default_rng(3)
    n = lambda s: (lambda z: z / z.std())(nd.gaussian_filter(r.normal(0, 1, (H + M, BREIT + M)).astype(np.float32), s))
    return (lambda z: z / z.std())(n(3.4) + .55 * n(1.7) + .5 * n(7))


def _fluss(stufe, seed, zug):
    """Rauschen, das wie nasse Farbe in Schlieren verzogen ist"""
    a, u, v = _feld(stufe, seed), _feld(stufe * 1.5, seed + 1), _feld(stufe * 1.5, seed + 2)
    u2, v2 = _feld(stufe * .5, seed + 3), _feld(stufe * .5, seed + 4)
    y, x = np.mgrid[0:H + M, 0:BREIT + M].astype(np.float32)
    z = nd.map_coordinates(a, [y + zug * (u + .3 * u2), x + zug * (v + .3 * v2)], order=1, mode="reflect")
    return (z / z.std()).astype(np.float32)


GROB, MITTEL, FEIN, KORN, RELIEF = _fluss(190, 11, 90), _fluss(64, 21, 34), _feld(15, 13), _feld(2.2, 14), _papier()
RANDIG = (lambda z: z / z.std())(_feld(70, 31) + .55 * _feld(26, 32))  # für Umrisse: nur sanfte Wellen


def schluck(farbe):
    return -np.log(np.clip(hexf(farbe) if isinstance(farbe, str) else farbe, .015, 1))


def stufe(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Blatt:
    def __init__(self, papier="#fdfbf5", seed=0):
        self.K = np.zeros((H, BREIT, 3), np.float32)
        self.papier = hexf(papier)
        self.r = np.random.default_rng(seed)
        self.frei = np.ones((H, BREIT), np.float32)  # Rubbelkrepp: wo 0 steht, bleibt das Papier weiß
        self.tinte = np.zeros((H, BREIT), np.float32)
        self.tintenfarbe = hexf("#15171d")

    # ------------------------------------------------ Masken
    def maske(self, formen, k, s=2):
        x0, y0, x1, y1 = k
        im = Image.new("L", ((x1 - x0) * s, (y1 - y0) * s))
        d = ImageDraw.Draw(im)
        for p in formen:
            d.polygon([tuple(q) for q in (np.asarray(p) - [x0, y0]) * s], fill=255)
        return np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255

    @staticmethod
    def _formen(f):
        return [np.asarray(f, float)] if np.ndim(f[0]) == 1 else [np.asarray(q, float) for q in f]

    def _kasten(self, formen, rand):
        p = np.concatenate(formen)
        x0, y0 = np.floor(p.min(0) - rand).astype(int); x1, y1 = np.ceil(p.max(0) + rand).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, BREIT), min(y1, H)
        return (x0, y0, x1, y1) if x1 - x0 > 2 and y1 - y0 > 2 else None

    def _ausschnitt(self, k):
        """Liefert eine Funktion, die aus einem Rauschfeld immer denselben zufälligen Ausschnitt nimmt"""
        x0, y0, x1, y1 = k
        dx, dy = self.r.integers(0, M, 2)
        return lambda f: f[y0 + dy:y1 + dy, x0 + dx:x1 + dx]

    def krepp(self, formen):
        """Rubbelkrepp: Was danach gemalt wird, lässt diese Formen frei. Zum Abziehen vorher self.frei merken"""
        formen = self._formen(formen)
        k = self._kasten(formen, 16)
        if not k:
            return
        a = (slice(k[1], k[3]), slice(k[0], k[2]))
        m = self.maske(formen, k)
        d = nd.gaussian_filter(m, 1.2) + .05 * RANDIG[40:, 60:][a] * (nd.gaussian_filter(m, 3) * (1 - nd.gaussian_filter(m, 3)) * 4)
        self.frei[a] *= 1 - stufe((d - .3) / .4)

    # ------------------------------------------------ Farbauftrag
    def lavur(self, form, farbe, dichte=1., tropfen=(), rand=.55, wolke=.30, korn=.10, franse=1., weich=0., verloren=0., trocken=0., verlauf=None, blueten=0, hart=1.3, feld=None, schnitt=None):
        """form: Vieleck oder mehrere. farbe: ein Farbton oder Liste (Farbton, Gewicht), die wolkig ineinanderlaufen.
        tropfen: (x, y, r, Farbton, Menge) läuft nass hinein. rand: wie dunkel er auftrocknet. franse: wie unruhig der Umriss ist.
        weich: auf nassem Papier, so weit läuft der Rand aus. verloren: Anteil des Rands, der mit Wasser weggewaschen ist.
        trocken: wie sehr das Papier durchblitzt. verlauf: (x0, y0, x1, y1, a, b) Menge a bei Punkt 0, b bei Punkt 1. blueten: Zahl der Wasserflecken"""
        formen = self._formen(form)
        k = self._kasten(formen, 26 + 3 * weich)
        if not k:
            return
        x0, y0, x1, y1 = k
        a = (slice(y0, y1), slice(x0, x1))
        N, r = self._ausschnitt(k), self.r
        X, Y = XX[a], YY[a]
        m = self.maske(formen, k) if feld is None else feld[a]
        gm = m > .5
        if not gm.any():
            return
        d = np.where(gm, nd.distance_transform_edt(gm) - .5, .5 - nd.distance_transform_edt(~gm)).astype(np.float32)
        d = d + franse * (2.3 * N(RANDIG) + .5 * N(FEIN)) + .22 * N(KORN)
        A = stufe(d / (2 * hart) + .5)
        if weich:
            w = nd.gaussian_filter(np.pad(m, 40, mode="edge"), weich)[40:-40, 40:-40]
            w = nd.map_coordinates(w, [np.arange(m.shape[0])[:, None] + N(MITTEL) * weich * .35, np.arange(m.shape[1])[None] + N(GROB) * weich * .35], order=1, mode="nearest")
            A = stufe(w * 1.25 - .12 + .05 * N(FEIN) * (w * (1 - w) * 4))
        elif verloren:
            w = stufe(nd.gaussian_filter(np.pad(m, 30, mode="edge"), 11)[30:-30, 30:-30] * 1.3 - .15)
            wo = stufe((N(GROB) * .55 + verloren * 2 - .5) * 1.4)
            A = A * (1 - wo) + w * wo
        else:
            wo = 0
        if trocken:
            tief = np.clip(d / 26, 0, 1)
            A = A * stufe((tief * 1.3 + 1.15 - trocken * (1.1 + .62 * N(RELIEF) + .5 * N(MITTEL))) * 2.2)
        C = 1 + wolke * (.8 * N(GROB) + .42 * N(MITTEL)) + korn * (.75 * N(RELIEF) + .55 * N(KORN))
        if rand and not weich:
            e = 1.5 * np.exp(-(np.clip(d, 0, None) / 2.4) ** 2) + .42 * np.exp(-np.clip(d, 0, None) / 9)
            C = C + rand * e * np.clip(.75 + .6 * N(GROB), 0, 2) * (1 - (wo if verloren else 0))
        for _ in range(blueten):
            j = r.integers(gm.sum())
            by, bx = (z[j] for z in np.nonzero(gm))
            R = r.uniform(.12, .30) * min(m.shape) + 14
            w = np.arctan2(Y - y0 - by, X - x0 - bx)
            q = np.hypot(X - x0 - bx, Y - y0 - by) + R * (.13 * N(RANDIG) + .05 * np.sin(w * 7 + by) + .035 * np.sin(w * 13 + bx)) + 1.4 * N(FEIN)
            C = C * (1 - .38 * stufe((R - q) / (R * .6))) + .30 * np.exp(-np.clip(q - R, 0, None) / 7) * stufe((q - R) / 2.5 + .5)
        if verlauf:
            vx, vy, wx, wy, va, vb = verlauf
            t = ((X - vx) * (wx - vx) + (Y - vy) * (wy - vy)) / ((wx - vx) ** 2 + (wy - vy) ** 2)
            C = C * (va + (vb - va) * stufe(t + .10 * N(GROB) + .04 * N(MITTEL)))
        C = np.clip(C, 0 if verlauf else .04, 3.2)
        farben = farbe if isinstance(farbe, (list, tuple)) else [(farbe, 1)]
        if len(farben) == 1:
            K = np.broadcast_to(schluck(farben[0][0]), m.shape + (3,)).astype(np.float32)
        else:  # wolkig ineinander
            g = []
            for i, (f, w) in enumerate(farben):
                n2 = self._ausschnitt(k)
                g.append(w * np.exp(1.7 * n2(GROB) + .55 * n2(MITTEL)))
            s = sum(g)
            K = sum((z / s)[..., None] * schluck(f[0]) for z, f in zip(g, farben)).astype(np.float32)
        for tx, ty, tr, f, menge in tropfen:
            n2 = self._ausschnitt(k)
            q = np.hypot(X - tx + tr * .20 * n2(MITTEL) + tr * .25 * n2(GROB), Y - ty + tr * .20 * N(MITTEL) + tr * .25 * N(GROB))
            w = stufe((1.3 - q / tr) * .9) * min(menge, 1)
            K = K * (1 - w[..., None]) + schluck(f) * w[..., None]
            C = C * (1 + w * max(menge - 1, 0))
        A = A * self.frei[a]
        if schnitt is not None:
            A = A * schnitt[a]
        self.K[a] += K * (C * A * dichte)[..., None]

    def strichfeld(self, p, breiten, trocken=.0, zu=False):
        """Maske eines Pinselstrichs; trocken: 0 satt bis 1, die Borsten lassen Streifen stehen, gegen Ende immer mehr"""
        r = self.r
        c = spline(p, 20, zu)
        l = laenge(c)
        m = max(int(l[-1] / .6), 6)
        s = np.linspace(0, l[-1], m)
        q = np.stack([np.interp(s, l, c[:, i]) for i in (0, 1)], 1)
        k = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(breiten)), breiten)
        n = max(int(max(breiten) / .6) + 2, 4)
        o = np.linspace(-1, 1, n)
        z = nd.gaussian_filter(r.normal(0, 1, (n, m)).astype(np.float32), (max(n * .02, .8), max(60, m * .08)))
        z /= z.std() + 1e-6
        u = np.linspace(0, 1, m)
        auf = stufe((1.6 - trocken * (.5 + 1.5 * u[None] ** 1.5) * (1.3 + .9 * z)) * 1.6)
        nq = senkrecht(q)
        x = np.round(q[:, 0][None] + nq[:, 0][None] * k[None] / 2 * o[:, None]).astype(int)
        y = np.round(q[:, 1][None] + nq[:, 1][None] * k[None] / 2 * o[:, None]).astype(int)
        g = (x >= 0) & (x < BREIT) & (y >= 0) & (y < H)
        feld = np.zeros((H, BREIT), np.float32)
        if g.any():
            x, y, auf = x[g], y[g], auf[g]
            x0, y0 = x.min(), y.min(); b, h = x.max() - x0 + 1, y.max() - y0 + 1
            i = (y - y0) * b + x - x0
            feld[y0:y0 + h, x0:x0 + b] = (np.bincount(i, auf, h * b) / np.maximum(np.bincount(i, minlength=h * b), 1)).reshape(h, b)
        return feld, rohr(q[::8], k[::8] if len(k) > 16 else k)

    def pinsel(self, p, breiten, farbe, dichte=1., tropfen=(), trocken=0., **m):
        """Ein Pinselstrich durch die Punkte p"""
        if trocken:
            f, u = self.strichfeld(p, breiten, trocken)
            return self.lavur(u, farbe, dichte, tropfen, feld=f, **m)
        self.lavur(rohr(spline(p, 16), breiten), farbe, dichte, tropfen, **m)

    def spritzer(self, x, y, n, streu, farben, gross=9., dichte=.9):
        for _ in range(n):
            a, s = self.r.uniform(0, math.tau), abs(self.r.normal(0, streu))
            R = min(gross, 1.6 + self.r.exponential(gross * .28))
            f = farben[self.r.integers(len(farben))]
            t = np.linspace(0, math.tau, 22, endpoint=False)
            rr = R * (1 + .10 * np.sin(3 * t + a) + .07 * np.sin(5 * t + 2 * a))
            self.lavur(np.stack([x + s * math.cos(a) + rr * np.cos(t), y + s * math.sin(a) + rr * np.sin(t)], 1), f, dichte * self.r.uniform(.6, 1.2), franse=min(.25, R * .03), rand=.5, wolke=.1, hart=.9)

    # ------------------------------------------------ Feder und Bleistift
    def _linie(self, p, breiten, zitter, s=3, glatt=True):
        r = self.r
        c = spline(p, 12) if glatt and len(p) > 2 else np.asarray(p, float)
        l = laenge(c)
        m = max(int(l[-1] / 2.2), 4)
        q = np.stack([np.interp(np.linspace(0, l[-1], m), l, c[:, i]) for i in (0, 1)], 1)
        w = lambda st: nd.gaussian_filter1d(r.normal(0, 1, m + 40), st)[20:-20] * math.sqrt(st * 3.5)
        q = q + np.stack([w(9), w(9)], 1) * zitter
        k = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(breiten)), breiten) * np.clip(1 + .22 * w(6), .35, 1.8)
        u = rohr(q, [1]); nq = senkrecht(q)
        u = np.concatenate([q + nq * k[:, None] / 2, (q - nq * k[:, None] / 2)[::-1]])
        kk = self._kasten([u], 6)
        return q, k, u, kk

    def feder(self, p, b=4.5, breiten=None, zitter=.8, ton=.97, glatt=True):
        """Ein Federstrich in Tinte; breiten: Verlauf der Breite als Vielfaches von b"""
        bb = [b * z for z in (breiten or (.55, 1, 1.05, .9, .5))]
        q, k, u, kk = self._linie(p, bb, zitter, glatt=glatt)
        if not kk:
            return
        x0, y0, x1, y1 = kk
        s = 3
        im = Image.new("L", ((x1 - x0) * s, (y1 - y0) * s))
        d = ImageDraw.Draw(im)
        n = senkrecht(q) * k[:, None] / 2
        for i in range(len(q) - 1):
            d.polygon([tuple((z - [x0, y0]) * s) for z in (q[i] + n[i], q[i + 1] + n[i + 1], q[i + 1] - n[i + 1], q[i] - n[i])], fill=255)
        for (x, y), w in zip(q, k):
            d.ellipse([(x - x0 - w / 2) * s, (y - y0 - w / 2) * s, (x - x0 + w / 2) * s, (y - y0 + w / 2) * s], fill=255)
        m = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
        a = (slice(y0, y1), slice(x0, x1))
        N = self._ausschnitt(kk)
        m = np.clip(m * (1.02 + .05 * N(FEIN)) - .10 * np.clip(N(RELIEF) - 1, 0, 2), 0, 1) * ton
        self.tinte[a] = np.maximum(self.tinte[a], m)

    def klecks(self, form, ton=.95):
        """Mit Tinte gefüllte Fläche"""
        formen = self._formen(form)
        k = self._kasten(formen, 8)
        if k:
            a = (slice(k[1], k[3]), slice(k[0], k[2]))
            m = nd.gaussian_filter(self.maske(formen, k, 3), .5)
            self.tinte[a] = np.maximum(self.tinte[a], m * ton)

    def blei(self, p, b=2.6, ton=.42, zitter=.9, glatt=True):
        """Ein Bleistiftstrich der Vorzeichnung, bleibt unter der Farbe sichtbar"""
        q, k, u, kk = self._linie(p, (b * .7, b, b, b * .6), zitter, glatt=glatt)
        if not kk:
            return
        a = (slice(kk[1], kk[3]), slice(kk[0], kk[2]))
        m = self.maske([u], kk, 3)
        N = self._ausschnitt(kk)
        m = nd.gaussian_filter(m, .6) * np.clip(.62 - .42 * N(RELIEF) + .25 * N(KORN) + .25 * N(MITTEL), 0, 1.1)
        self.K[a] += m[..., None] * ton * np.array([1.0, .98, .92], np.float32)

    def deckweiss(self, form, menge=.92, farbe="#fffdf6", weich=.6):
        """Deckende Farbe: verdeckt, was bis jetzt da ist"""
        formen = self._formen(form)
        k = self._kasten(formen, 8)
        if k:
            a = (slice(k[1], k[3]), slice(k[0], k[2]))
            N = self._ausschnitt(k)
            m = np.clip(nd.gaussian_filter(self.maske(formen, k, 3), weich) * (1.3 + .1 * N(RELIEF)), 0, 1) * menge
            self.K[a] = self.K[a] * (1 - m[..., None]) + schluck(farbe) * m[..., None]
            self.tinte[a] *= 1 - m

    def fertig(self):
        R = RELIEF[200:200 + H, 200:200 + BREIT]
        licht = np.clip(nd.sobel(R, 0) * .7 + nd.sobel(R, 1), -8, 8)
        pap = self.papier * (1 + .0046 * licht + .008 * GROB[:H, :BREIT])[..., None]
        b = pap * np.exp(-self.K)
        t = self.tinte[..., None]
        b = b * (1 - t) + self.tintenfarbe * (.9 + .25 * (1 - self.tinte[..., None])) * t
        return bild(b)
