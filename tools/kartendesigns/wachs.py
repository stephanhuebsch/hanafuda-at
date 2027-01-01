"""Werkzeug für das Kartendesign „Buntstift“: Wachsmalstift und Buntstift auf rauem Papier.

Das Papier hat Höhen und Tiefen (zahn). Ein Stift färbt nur, was er mit seinem Druck erreicht: Mit wenig Druck bleiben überall helle Punkte
stehen, mit viel Druck wird die Fläche satt. Jeder Strich wird einzeln gezogen, auch jede Linie einer Schraffur.
Das Blatt ist vier Karten breit: ein Bild je Monat.
"""
import math
import numpy as np
from scipy import ndimage as nd
from linien import B as BREIT, REIHE, bogen, leg, los, pol, rohr, rund, senkrecht, spline
from werkstoff import H, bild, gleich, hexf, kasten, laenge, maske_in, rausch

YY, XX = np.mgrid[0:H, 0:BREIT].astype(np.float32)


def gleichmaessig(a):
    """Alle Werte kommen gleich oft vor: So sagt der Druck unmittelbar, welcher Anteil der Fläche Farbe annimmt"""
    r = np.empty(a.size, np.float32)
    r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size)
    return r.reshape(a.shape)


def papierkorn(fein, seed=1, lang=1.):
    r = np.random.default_rng(seed)
    n = lambda s: (lambda z: z / z.std())(nd.gaussian_filter(r.normal(0, 1, (H, BREIT)).astype(np.float32), (s, s * lang)))
    return gleichmaessig(n(fein) + .55 * n(fein * 2.1) + .28 * n(fein * 5))


def welle(r, n, stufe):
    """Weiches Zittern entlang einer Linie, Streuung 1"""
    k = max(int(n / stufe) + 3, 4)
    z = np.interp(np.linspace(0, k - 1, n), np.arange(k), r.normal(0, 1, k))
    return nd.gaussian_filter1d(z, max(stufe * .35, 1), mode="nearest") * 1.25


class Blatt:
    def __init__(self, papier="#fbf0dc", fein=1.15, seed=0, hart=.16):
        self.r = np.random.default_rng(seed)
        self.papier = hexf(papier)
        self.zahn = papierkorn(fein, 7)
        self.hart = hart
        self.b = np.ones((H, BREIT, 3), np.float32) * self.papier * (.985 + .02 * rausch(240, 3, w=BREIT, okt=3) + .012 * (1 - self.zahn))[..., None]
        self.dick = np.zeros((H, BREIT), np.float32)
        self.ton = rausch(60, 5, w=BREIT, okt=3) - .5

    # ------------------------------------------------ ein Strich
    def zug(self, p, farbe, b=20, druck=.8, zitter=1.2, glatt=True, an=.05, ab=.10, riefen=.28, deck=.93, zu=False, schnitt=None, breiten=None, druecke=None):
        """p: Stützpunkte; b: Breite; druck: 0 bis 1,2; an, ab: wie lange der Stift am Anfang und Ende leichter aufliegt; schnitt: Maske, in der er bleibt"""
        r = self.r
        p = np.asarray(p, float)
        c = spline(p, 14, zu) if glatt and len(p) > 2 else p
        if zu:
            c = np.concatenate([c, c[:3]])
        l = laenge(c)
        if l[-1] < 1.5:
            c = np.concatenate([c, c[-1:] + [1.6, .6]]); l = laenge(c)
        m = max(int(l[-1] / .7), 4)
        s = np.linspace(0, l[-1], m)
        q = np.stack([np.interp(s, l, c[:, i]) for i in (0, 1)], 1)
        if not glatt and m > 12:  # Wo der Stift umkehrt, dreht er eine kleine Schleife
            e0, e1 = q[0].copy(), q[-1].copy()
            q = nd.gaussian_filter1d(q, b * .34 / .7, axis=0, mode="nearest"); q[0], q[-1] = e0, e1
        if zitter:
            q = q + np.stack([welle(r, m, 60), welle(r, m, 60)], 1) * zitter + np.stack([welle(r, m, 16), welle(r, m, 16)], 1) * zitter * .22
        k = b * (1 + .07 * welle(r, m, 50))
        if breiten is not None:
            k = k * np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(breiten)), breiten)
        bb = max(k.max(), 1)
        x0, y0 = np.floor(q.min(0) - bb).astype(int); x1, y1 = np.ceil(q.max(0) + bb).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, BREIT), min(y1, H)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        h, w = y1 - y0, x1 - x0
        n = max(int(bb * 1.15 / .7), 5)
        o = np.linspace(-1.12, 1.12, n)
        prof = np.clip(1.06 - .42 * np.abs(o) ** 3.2, 0, 1) * np.clip((1.12 - np.abs(o)) / .22, 0, 1)
        u = s / l[-1]
        pr = druck * (1 + .13 * welle(r, m, 45))
        if druecke is not None:
            pr = pr * np.interp(u, np.linspace(0, 1, len(druecke)), druecke)
        if an:
            pr = pr * (.55 + .45 * np.clip(u / an, 0, 1))
        if ab:
            pr = pr * (.45 + .55 * np.clip((1 - u) / ab, 0, 1))
        rille = nd.gaussian_filter(r.normal(0, 1, (n, m)).astype(np.float32), (1.1, 26))
        rille = rille / (rille.std() + 1e-6)
        P = pr[None] * prof[:, None] - riefen * .25 * np.clip(rille, -1.5, 2.5) * (1.15 - np.clip(druck, 0, 1))
        # Kappen: der Strich endet rund
        f = (1 - np.sqrt(np.clip(1 - np.clip(np.abs(o), 0, 1) ** 2, 0, 1))) * bb / 2
        P = P * np.clip((s[None] - f[:, None]) / 2.2 + .6, 0, 1) * np.clip((l[-1] - s[None] - f[:, None]) / 2.2 + .6, 0, 1)
        nq = senkrecht(q)
        x = q[:, 0][None] + nq[:, 0][None] * k[None] / 2 * o[:, None] - x0
        y = q[:, 1][None] + nq[:, 1][None] * k[None] / 2 * o[:, None] - y0
        xi, yi = np.round(x).astype(int), np.round(y).astype(int)
        g = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        i = yi[g] * w + xi[g]
        z = np.bincount(i, minlength=h * w)
        F = (np.bincount(i, P[g], h * w) / np.maximum(z, 1)).reshape(h, w).astype(np.float32)
        a = (slice(y0, y1), slice(x0, x1))
        if schnitt is not None:
            F = F * schnitt[a]
        self.auftrag(a, F, farbe, deck)

    def punkt(self, x, y, r, farbe, druck=1.15, platt=1.):
        """Ein Punkt, auf der Stelle gedreht"""
        k = (slice(max(int(y - r - 6), 0), min(int(y + r + 6), H)), slice(max(int(x - r - 6), 0), min(int(x + r + 6), BREIT)))
        w = np.arctan2(YY[k] - y, XX[k] - x)
        d = r * (1 + .05 * np.sin(2 * w + x) + .04 * np.sin(3 * w + y)) - np.hypot(XX[k] - x, (YY[k] - y) / platt)
        self.auftrag(k, druck * np.clip(d / 2.6 + .5, 0, 1), farbe, 1.)

    def frei(self, p, weich=.8):
        """Hier bleibt das Papier leer: Der Stift ist außen herum gefahren"""
        p = np.asarray(p, float)
        k = kasten(p, 6, BREIT)
        if k:
            a = (slice(k[1], k[3]), slice(k[0], k[2]))
            m = nd.gaussian_filter(maske_in(p, k), weich)[..., None]
            self.b[a] = self.b[a] * (1 - m) + self.papier * .995 * m
            self.dick[a] = self.dick[a] * (1 - m[..., 0])

    def auftrag(self, a, F, farbe, deck=.93):
        """F: Druck des Stifts an jeder Stelle im Ausschnitt a"""
        d = self.dick[a]
        t = .04 + .92 * self.zahn[a] * (1 - .22 * np.clip(d, 0, 1))
        c = np.clip((F - t) / self.hart + .5, 0, 1) * (F > .02)
        c = c * c * (3 - 2 * c) * np.clip(.80 + .35 * (F - t), .6, 1) * deck
        f = hexf(farbe) if isinstance(farbe, str) else np.asarray(farbe, np.float32)
        f = np.clip(f * (1 + .10 * self.ton[a] + .05 * (.5 - self.zahn[a]))[..., None], 0, 1)
        b = self.b[a]
        self.b[a] = b * (1 - c[..., None]) + f * (.72 + .28 * np.clip(b / self.papier, 0, 1)) * c[..., None]
        self.dick[a] = np.clip(d + c * .6, 0, 1.6)

    # ------------------------------------------------ Flächen
    def schraffur(self, poly, farbe, winkel=-35, abstand=15, b=17, druck=.62, streu=.22, kurve=0., zick=True, ueber=3., einzug=None, zitter=1.6, schnitt=None, riefen=.28, deck=.9, luecke=0.):
        """Füllt ein Vieleck mit Strichen. winkel in Grad; kurve: so weit wölben sich die Striche; zick: ohne abzusetzen hin und her;
        ueber: so weit fahren sie über den Rand oder bleiben davor stehen; luecke: Anteil der Striche, die fehlen"""
        r = self.r
        p = np.asarray(poly, float)
        c, s = math.cos(math.radians(winkel)), math.sin(math.radians(winkel))
        R = np.array([[c, -s], [s, c]])  # Zeile mal R dreht um -winkel
        q = p @ R
        e = b * .42 if einzug is None else einzug
        y = q[:, 1].min() + abstand * .5
        zuege, offen = [], []
        while y < q[:, 1].max():
            a, d = q, np.roll(q, -1, 0)
            g = (a[:, 1] <= y) != (d[:, 1] <= y)
            x = np.sort(a[g, 0] + (y - a[g, 1]) / (d[g, 1] - a[g, 1]) * (d[g, 0] - a[g, 0]))
            neu = []
            for x0, x1 in zip(x[::2], x[1::2]):
                x0, x1 = x0 + e - r.normal(0, ueber), x1 - e + r.normal(0, ueber)
                if x1 - x0 < b * .25 or r.random() < luecke:
                    continue
                ym = y + r.normal(0, abstand * streu * .5)
                neig = r.normal(0, abstand * streu * .5)
                t = np.linspace(-1, 1, max(3, int((x1 - x0) / 60) + 2))
                st = np.stack([(x0 + x1) / 2 + t * (x1 - x0) / 2, ym + neig * t - kurve * (1 - t * t) * min(1, (x1 - x0) / 200)], 1)
                wo = next((z for z in offen if zick and z[1] < x1 and z[2] > x0), None)
                if wo:
                    offen = [z for z in offen if z is not wo]
                    k, hin = wo[0], not wo[3]
                else:
                    k, hin = [], r.random() < .5
                    zuege.append(k)
                k.append(st if hin else st[::-1])
                neu.append((k, x0, x1, hin))
            offen = neu
            y += abstand * max(.35, r.normal(1, streu))
        for k in zuege:
            # lange Züge werden ab und zu abgesetzt
            i = 0
            while i < len(k):
                n = int(r.integers(5, 15)) if zick else 1
                st = np.concatenate([self._rund(z) for z in k[i:i + n]]) @ R.T
                self.zug(st, farbe, b * r.uniform(.9, 1.1), druck * r.uniform(.88, 1.12), zitter, glatt=False, an=.02, ab=.03, riefen=riefen, deck=deck, schnitt=schnitt)
                i += n

    @staticmethod
    def _rund(z):
        return spline(z, 5) if len(z) > 2 else z

    def umriss(self, p, farbe, b=20, druck=.95, zu=True, versatz=0., zitter=1.6, **m):
        """Umrisslinie; geschlossene beginnen irgendwo und enden ein Stück weiter, wie von Hand"""
        p = np.asarray(p, float) + self.r.normal(0, versatz or .01, 2)
        if zu:
            i = self.r.integers(len(p))
            p = np.roll(p, -i, 0)
            p = np.concatenate([p, p[:1]])
        self.zug(p, farbe, b, druck, zitter, **m)

    def fertig(self, relief=.05, vignette=0.):
        d = nd.gaussian_filter(self.dick * (1.15 - .5 * self.zahn), .8)
        l = nd.sobel(d, 0) + nd.sobel(d, 1)
        b = self.b * (1 - relief * np.clip(l, -1.5, 1.5))[..., None]
        z = nd.gaussian_filter(self.zahn, .7)
        b = b * (1 + .018 * np.clip(nd.sobel(z, 0) + nd.sobel(z, 1), -2, 2))[..., None]
        return bild(b)
