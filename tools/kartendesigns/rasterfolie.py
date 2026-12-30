"""Werkzeug für das Kartendesign „Manga“: Zeichenfeder, Rasterfolie, Panels, Fokus- und Tempolinien, Sprechblasen, Lautmalerei.

Gezeichnet wird mit Deckungen von 0 (Papier) bis 1 (Tusche); alles dazwischen wird erst beim Drucken (drucke()) zu Punkten oder Linien, wie bei
echter Rasterfolie. Grau kommt nie vor. Maße sind Bildpunkte der fertigen Karte (976 × 1600), gerechnet wird in dreifacher Größe.
Hier stehen nur Mittel, keine Pflanzen und Figuren: Die zeichnet manga.py.
"""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy import ndimage as nd
from ausgabe import H, W
from linien import leg, pol, rund, senkrecht, spline

S = 3  # so viel größer wird gezeichnet
TUSCHE, PAPIER = np.array([22, 21, 25.]), np.array([249, 247, 241.])
PUNKTE, GROB, WAAGRECHT, SCHRAEG, SAND, SENKRECHT, FEIN, KREUZ = range(8)
SCHRIFTDATEI = "/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc"


# ---------------------------------------------------------------- Raster
@lru_cache(None)
def folie(art):
    """Schwellen von 1 bis 254: Wo die Deckung darüber liegt, wird schwarz gedruckt"""
    y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / S

    def welle(weite, winkel):
        c, s = math.cos(math.radians(winkel)), math.sin(math.radians(winkel))
        return np.cos((x * c + y * s) * (math.tau / weite))
    if art in (PUNKTE, GROB, FEIN):
        weite = {PUNKTE: 11.5, GROB: 19, FEIN: 6.8}[art]
        w = 2 - welle(weite, 45) - welle(weite, 135)
    elif art in (WAAGRECHT, SCHRAEG, SENKRECHT):
        w = -welle(*{WAAGRECHT: (10, 90), SCHRAEG: (10.5, 52), SENKRECHT: (9, 0)}[art])
    elif art == KREUZ:
        w = np.minimum(-welle(13, 38), -welle(13, 112) + .5)
    else:
        rng = np.random.default_rng(3)
        w = rng.random((H * S // 5 + 1, W * S // 5 + 1), np.float32)
        w = np.array(Image.fromarray(w).resize((w.shape[1] * 5, w.shape[0] * 5), Image.BICUBIC))[:H * S, :W * S]
    probe = np.sort(w[::7, ::7].ravel())  # damit die Deckung .3 auch wirklich 30 % schwarz ergibt
    return (1 + 253 * np.interp(w, probe[::50], np.linspace(0, 1, len(probe[::50])))).astype(np.uint8)


class Verlauf:
    """Deckung, die von Punkt a (Wert von) bis Punkt b (Wert bis) läuft; mit rund=True im Kreis um a. Werte dürfen über 0 und 1 hinausgehen"""

    def __init__(self, a, b, von, bis, rund=False):
        self.a, self.b, self.von, self.bis, self.rund = a, b, von, bis, rund

    def bild(self, k):
        y, x = np.mgrid[k[1]:k[3], k[0]:k[2]].astype(np.float32) / S
        (ax, ay), (bx, by) = self.a, self.b
        l = math.hypot(bx - ax, by - ay)
        t = np.hypot(x - ax, y - ay) / l if self.rund else ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l ** 2
        return Image.fromarray((255 * np.clip(self.von + (self.bis - self.von) * np.clip(t, 0, 1), 0, 1)).astype(np.uint8))


# ---------------------------------------------------------------- Zeichenblatt
def dicht(p, zu=False, schritt=4.):
    """Punkte in gleichmäßigem Abstand"""
    p = np.asarray(p, float)
    if zu:
        p = np.concatenate([p, p[:1]])
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = max(2, int(l[-1] / schritt) + 1)
    t = np.linspace(0, l[-1], n)
    return np.stack([np.interp(t, l, p[:, 0]), np.interp(t, l, p[:, 1])], 1)


class Blatt:
    """d: Deckung, r: Art des Rasters, a: wo überhaupt etwas liegt"""

    def __init__(self, ton=None, raster=PUNKTE):
        g = (W * S, H * S)
        self.d, self.r, self.a = (Image.new("L", g) for _ in range(3))
        self.schnitt = None
        if ton is not None:
            self.flaeche([(-9, -9), (W + 9, -9), (W + 9, H + 9), (-9, H + 9)], ton, raster)

    # -- Masken
    def _maske(self, vielecke, punkte=()):
        alle = np.concatenate([np.asarray(p, float).reshape(-1, 2) for p in vielecke] + [np.array([[x - r, y - r], [x + r, y + r]]) for x, y, r in punkte])
        x0, y0 = np.maximum(0, np.floor(alle.min(0) * S).astype(int) - 2)
        x1, y1 = np.minimum((W * S, H * S), np.ceil(alle.max(0) * S).astype(int) + 3)
        if x1 <= x0 or y1 <= y0:
            return None, None
        m = Image.new("L", (int(x1 - x0), int(y1 - y0)))
        z = ImageDraw.Draw(m)
        for p in vielecke:
            z.polygon([(x * S - x0, y * S - y0) for x, y in p], fill=255)
        for x, y, r in punkte:
            z.ellipse(((x - r) * S - x0, (y - r) * S - y0, (x + r) * S - x0, (y + r) * S - y0), fill=255)
        k = (int(x0), int(y0), int(x1), int(y1))
        if self.schnitt is not None:
            m = ImageChops.darker(m, self.schnitt.crop(k))
        return k, m

    def _male(self, k, m, ton, raster):
        if k is None:
            return
        farbe = ton.bild(k) if hasattr(ton, "bild") else round(255 * ton)
        self.d.paste(farbe, k if hasattr(ton, "bild") else k, m)
        self.r.paste(raster, k, m)
        self.a.paste(255, k, m)

    # -- Zeichnen
    def flaeche(self, p, ton=0., raster=PUNKTE, rand=0., farbe=1.):
        """Fläche aus einem Vieleck oder einer Liste von Vielecken; rand: Stärke der Umrisslinie, zur Schattenseite hin kräftiger"""
        viele = [np.asarray(p, float)] if np.ndim(p[0]) == 1 else [np.asarray(q, float) for q in p]
        self._male(*self._maske(viele), ton, raster)
        if rand:
            for q in viele:
                self.umriss(q, rand, farbe)

    def umriss(self, p, rand, farbe=1.):
        q = dicht(p, True)
        n = senkrecht(q)
        flaeche = np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1])
        n = n * (-1 if flaeche > 0 else 1)
        b = rand * (.8 + .55 * np.clip(n @ [.5, .87], -.4, 1))
        self._zug(q, nd.uniform_filter1d(b, 9, mode="wrap"), farbe)

    def strich(self, p, b, farbe=1., raster=PUNKTE):
        """Linie mit wechselnder Stärke; b: eine Zahl oder Stärken, gleichmäßig über die Länge verteilt"""
        q = dicht(p, schritt=3)
        self._zug(q, np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, np.size(b)), np.atleast_1d(b)), farbe, raster)

    def _zug(self, q, b, farbe, raster=PUNKTE):
        n = senkrecht(q) * (b[:, None] / 2)
        l, r = q + n, q - n
        self._male(*self._maske([(l[i], l[i + 1], r[i + 1], r[i]) for i in range(len(q) - 1)], [(x, y, w / 2) for (x, y), w in zip(q, b) if w > 1]), farbe, raster)

    def striche(self, liste, farbe=1.):
        """Viele gerade Striche (x, y, u, v, Stärke am Anfang, am Ende) auf einmal"""
        v = []
        for x, y, u, w, d, e in liste:
            l = math.hypot(u - x, w - y) or 1
            nx, ny = (y - w) / l / 2, (u - x) / l / 2
            v.append([(x + nx * d, y + ny * d), (u + nx * e, w + ny * e), (u - nx * e, w - ny * e), (x - nx * d, y - ny * d)])
        if v:
            self._male(*self._maske(v), farbe, PUNKTE)

    # -- Ausschnitte und Lagen
    def innen(self, p):
        """with blatt.innen(vieleck): zeichnet nur innerhalb davon"""
        return _Innen(self, p)

    def lege(self, o, saum=0., farbe=0.):
        """Legt ein anderes Blatt darüber, auf Wunsch mit freigehaltenem Rand ringsum, wie in Mangas um jede Figur vor Raster"""
        a = o.a
        if saum:
            aa = np.asarray(o.a)[::S, ::S] > 127
            nah = nd.distance_transform_edt(~aa) < saum
            weit = Image.fromarray((nah * 255).astype(np.uint8)).resize(o.a.size, Image.BICUBIC).point(lambda v: 255 * (v > 127))
            if self.schnitt is not None:
                weit = ImageChops.darker(weit, self.schnitt)
            self.d.paste(round(farbe * 255), (0, 0), weit)
            self.a.paste(255, (0, 0), weit)
        if self.schnitt is not None:
            a = ImageChops.darker(a, self.schnitt)
        self.d.paste(o.d, (0, 0), a)
        self.r.paste(o.r, (0, 0), a)
        self.a.paste(255, (0, 0), a)

    def drucke(self):
        d, r = np.asarray(self.d), np.asarray(self.r)
        tinte = d == 255
        for art in np.unique(r):
            tinte |= (r == art) & (d > folie(int(art)))
        t = tinte.reshape(H, S, W, S).mean((1, 3), dtype=np.float32)[..., None]
        return Image.fromarray((PAPIER * (1 - t) + TUSCHE * t + .5).astype(np.uint8))


class _Innen:
    def __init__(self, blatt, p):
        self.b, self.p = blatt, p

    def __enter__(self):
        self.vorher = self.b.schnitt
        m = Image.new("L", self.b.d.size)
        z = ImageDraw.Draw(m)
        for q in ([self.p] if np.ndim(self.p[0]) == 1 else self.p):
            z.polygon([(x * S, y * S) for x, y in q], fill=255)
        self.b.schnitt = m if self.vorher is None else ImageChops.darker(m, self.vorher)
        return self.b

    def __exit__(self, *_):
        self.b.schnitt = self.vorher


class Figur:
    """Zeichnet auf ein Blatt in eigenen Maßen: nach x, y gesetzt, um g vergrößert, gedreht, gespiegelt"""

    def __init__(self, blatt, x, y, g=1., dreh=0., spiegel=False):
        self.b, self.wo, self.g = blatt, (x, y, g, dreh, spiegel), g

    def __call__(self, p):
        return leg(p, *self.wo)

    def punkt(self, x, y):
        return tuple(self([(x, y)])[0])

    def form(self, p, ton=0., rand=0., raster=PUNKTE, farbe=1.):
        """geschlossene, weiche Form durch die Punkte"""
        q = self(spline(p, 14, True))
        self.b.flaeche(q, ton, raster, rand * self.g, farbe)
        return q

    def eck(self, p, ton=0., rand=0., raster=PUNKTE, farbe=1.):
        q = self(p)
        self.b.flaeche(q, ton, raster, rand * self.g, farbe)
        return q

    def zug(self, p, b, farbe=1., weich=True):
        self.b.strich(self(spline(p, 16) if weich and len(p) > 2 else p), np.atleast_1d(b) * self.g, farbe)

    def kreis(self, x, y, r, ton=0., rand=0., platt=1., raster=PUNKTE, dreh=0., farbe=1.):
        q = self(leg(rund(0, 0, r, 48, platt), x, y, 1, dreh))
        self.b.flaeche(q, ton, raster, rand * self.g, farbe)
        return q

    def verlauf(self, a, b, von, bis, rund=False):
        return Verlauf(self.punkt(*a), self.punkt(*b), von, bis, rund)

    def innen(self, p, weich=True):
        return self.b.innen(self(spline(p, 14, True) if weich else p))


# ---------------------------------------------------------------- Effekte
def fokus(b, rng, mitte, frei, dichte=150, dick=(3, 13), oval=1.35, farbe=1., streu=.45, weit=1500):
    """集中線: Linien vom Rand auf einen Punkt zu, in Bündeln; um ihn herum bleibt frei"""
    w, aus = 0, []
    while w < math.tau:
        for _ in range(rng.integers(2, 7)):
            c, s = math.cos(w), math.sin(w) * oval
            i = frei * rng.uniform(.95, 1 + streu)
            aus.append((mitte[0] + c * weit, mitte[1] + s * weit, mitte[0] + c * i, mitte[1] + s * i, rng.uniform(*dick) * weit / 700, 0))
            w += rng.uniform(.25, 1) * math.tau / dichte
        w += rng.uniform(.5, 3.4) * math.tau / dichte
    b.striche(aus, farbe)


def tempo(b, rng, winkel, dichte=60, dick=(1.5, 6), laenge=(350, 1300), farbe=1.):
    """流線: gleichlaufende Linien, dicht in Bündeln"""
    c, s = math.cos(math.radians(winkel)), math.sin(math.radians(winkel))
    q, aus = -1150, []
    while q < 1150:
        for _ in range(rng.integers(1, 6)):
            p, l = rng.uniform(-1200, 600), rng.uniform(*laenge)
            x, y = W / 2 + c * p - s * q, H / 2 + s * p + c * q
            aus.append((x, y, x + c * l, y + s * l, rng.uniform(*dick), 0))
            q += rng.uniform(4, 13)
        q += rng.uniform(.3, 2.2) * 2300 / dichte
    b.striche(aus, farbe)


def blitzkranz(x, y, r, rng, n=70, tief=.3, oval=1.):
    """ベタフラッシュ: gezackter Kranz als Vieleck; darin hell, darum herum schwarz"""
    p = []
    for i in range(n):
        w = math.tau * (i + rng.uniform(-.25, .25)) / n
        for k, dw in ((1 - tief * rng.uniform(.25, 1), 0), (1 + tief * rng.uniform(.1, 1.3), math.pi / n)):
            p.append((x + r * k * math.cos(w + dw), y + r * k * oval * math.sin(w + dw)))
    return np.array(p)


def regen(b, rng, winkel=101, n=230, farbe=1., dick=(1.5, 4)):
    c, s = math.cos(math.radians(winkel)), math.sin(math.radians(winkel))
    aus = []
    for _ in range(n):
        x, y, l = rng.uniform(0, W + 250), rng.uniform(-150, H), rng.uniform(80, 310)
        aus.append((x, y, x + c * l, y + s * l, rng.uniform(*dick), .5))
    b.striche(aus, farbe)


def funkeln(b, x, y, r, farbe=0., rand=0., schmal=.16):
    """Vierzackiger Lichtstern"""
    p = []
    for i in range(8):
        k = r * (1 if i % 4 == 0 else .72 if i % 2 == 0 else schmal)
        p.append(pol(k, i * 45 - 90, x, y))
    if rand:
        b.umriss(p, rand * 2, 1 - farbe)
    b.flaeche(p, farbe)


def kaestchen(b, p, rand=7.):
    """Linie um ein Panel, mit dem Lineal gezogen"""
    for i in range(len(p)):
        b.strich([p[i], p[(i + 1) % len(p)]], rand)


# ---------------------------------------------------------------- Sprechblasen
def blase(b, x, y, rb, rh, spitze=None, rand=6., art="rund", rng=None):
    """Sprechblase; spitze: wohin sie zeigt. art: rund, zackig (gerufen), wolke (gedacht)"""
    if art == "zackig":
        n, p = 17, []
        for i in range(n):
            w = math.tau * i / n
            p.append((x + rb * .86 * math.cos(w), y + rh * .86 * math.sin(w)))
            k = 1.12 + .2 * ((i * 7) % 5) / 4
            p.append((x + rb * k * math.cos(w + math.pi / n), y + rh * k * math.sin(w + math.pi / n)))
        aus = []
        for i in range(0, len(p), 2):  # Seiten nach innen gewölbt
            for u, v in ((p[i - 1], p[i]), (p[i], p[i + 1])):
                aus += [u, ((u[0] + v[0]) / 2 * .985 + x * .015, (u[1] + v[1]) / 2 * .985 + y * .015)]
        b.flaeche(aus, 0, rand=rand)
        return
    if art == "wolke":
        t = np.linspace(0, math.tau, 220, endpoint=False)
        k = .9 + .13 * np.abs(np.sin(t * 5))
        b.flaeche(np.stack([x + rb * k * np.cos(t), y + rh * k * np.sin(t)], 1), 0, rand=rand)
        if spitze:
            for f, r in ((.42, .16), (.72, .1), (.95, .06)):
                b.flaeche(rund(x + (spitze[0] - x) * (.55 + f * .45), y + (spitze[1] - y) * (.55 + f * .45), rb * r), 0, rand=rand)
        return
    e = rund(x, y, 1, 120)
    e = np.stack([x + (e[:, 0] - x) * rb, y + (e[:, 1] - y) * rh], 1)
    if spitze:
        w = math.atan2((spitze[1] - y) / rh, (spitze[0] - x) / rb)
        fuss = [(x + rb * .96 * math.cos(w + d), y + rh * .96 * math.sin(w + d)) for d in (-.2, .2)]
        q = [fuss[0], ((fuss[0][0] + spitze[0]) / 2 + (spitze[1] - y) * .04, (fuss[0][1] + spitze[1]) / 2 - (spitze[0] - x) * .04), spitze, fuss[1]]
        b.umriss(q, rand * 2)
        b.umriss(e, rand * 2)
        b.flaeche(e, 0)
        b.flaeche(q, 0)
    else:
        b.flaeche(e, 0, rand=rand)


@lru_cache(None)
def _schrift(g, fett):
    f = ImageFont.truetype(SCHRIFTDATEI, g * S, index=0)
    f.set_variation_by_axes([fett])
    return f


def text(b, zeilen, x, y, g, fett=700, farbe=1., abstand=1.08):
    """Senkrechter Text, Zeilen von rechts nach links; x, y ist die Mitte"""
    zeilen = zeilen.split("|")
    f = _schrift(int(g), fett)
    z = Image.new("L", b.d.size)
    d = ImageDraw.Draw(z)
    hoch = max(len(q) for q in zeilen)
    for i, q in enumerate(zeilen):
        px = x + ((len(zeilen) - 1) / 2 - i) * g * 1.25
        for j, c in enumerate(q):
            py = y + (j - (hoch - 1) / 2) * g * abstand
            if c in "…ー―～":
                k = Image.new("L", (int(g * S * 2),) * 2)
                ImageDraw.Draw(k).text((g * S,) * 2, c, 255, f, anchor="mm")
                k = k.rotate(-90)
                z.paste(255, (int((px - g) * S), int((py - g) * S)), k)
            else:
                d.text((px * S, py * S), c, 255, f, anchor="mm")
    m = z.point(lambda v: 255 * (v > 127))
    b.d.paste(round(farbe * 255), (0, 0), m)
    b.a.paste(255, (0, 0), m)


# ---------------------------------------------------------------- Lautmalerei: Katakana aus wenigen Strichen, wie mit dem Messer geschnitten
# Punkte im Feld von 0 bis 1; „/“ am Ende heißt: läuft spitz aus
KANA = {
    "ァ": [[(.08, .14), (.92, .12), (.64, .46), "/"], [(.5, .34), (.46, .64), (.16, .99), "/"]],
    "カ": [[(.04, .31), (.9, .27), (.82, .96), (.64, .84), "/"], [(.5, .02), (.45, .52), (.06, .99), "/"]],
    "キ": [[(.1, .31), (.9, .21)], [(.02, .66), (.98, .55)], [(.4, .01), (.6, .99)]],
    "ク": [[(.4, .01), (.3, .32), (.02, .58), "/"], [(.33, .2), (.9, .17), (.74, .62), (.2, .99), "/"]],
    "ケ": [[(.33, .01), (.24, .34), (.0, .6), "/"], [(.24, .31), (.99, .27)], [(.7, .3), (.65, .66), (.3, .99), "/"]],
    "コ": [[(.08, .15), (.88, .12), (.87, .93)], [(.03, .87), (.9, .85)]],
    "サ": [[(.0, .33), (1, .29)], [(.29, .04), (.31, .64)], [(.73, .01), (.71, .56), (.36, .99), "/"]],
    "シ": [[(.13, .07), (.4, .21)], [(.02, .35), (.3, .49)], [(.04, .96), (.56, .77), (.98, .17), "/"]],
    "ス": [[(.08, .14), (.86, .11), (.6, .54), (.02, .98), "/"], [(.55, .55), (.96, .97)]],
    "ッ": [[(.08, .28), (.24, .58)], [(.42, .22), (.55, .51)], [(.96, .22), (.8, .64), (.34, .99), "/"]],
    "ト": [[(.34, .01), (.34, .99)], [(.36, .35), (.9, .62)]],
    "ハ": [[(.36, .16), (.27, .55), (.0, .95), "/"], [(.6, .12), (.76, .5), (.99, .93)]],
    "ヒ": [[(.9, .18), (.18, .47)], [(.16, .03), (.17, .82), (.32, .92), (.96, .89)]],
    "フ": [[(.04, .14), (.93, .11), (.78, .6), (.2, .99), "/"]],
    "ホ": [[(.04, .29), (.96, .25)], [(.5, .01), (.51, .98), (.36, .87), "/"], [(.28, .46), (.02, .86), "/"], [(.7, .45), (.97, .82)]],
    "ミ": [[(.18, .05), (.88, .22)], [(.18, .39), (.82, .55)], [(.06, .73), (.93, .96)]],
    "ャ": [[(.02, .39), (.95, .22), (.72, .55), "/"], [(.28, .03), (.52, .99)]],
    "ュ": [[(.14, .2), (.76, .17), (.67, .84)], [(.0, .87), (1, .85)]],
    "ョ": [[(.08, .12), (.86, .09), (.86, .97)], [(.14, .49), (.82, .47)], [(.05, .89), (.84, .87)]],
    "ラ": [[(.17, .1), (.82, .07)], [(.04, .39), (.93, .36), (.77, .72), (.2, .99), "/"]],
    "リ": [[(.18, .08), (.19, .64)], [(.8, .03), (.78, .6), (.34, .99), "/"]],
    "ロ": [[(.1, .13), (.12, .95)], [(.08, .16), (.92, .13), (.89, .95)], [(.12, .85), (.88, .84)]],
    "ワ": [[(.1, .13), (.12, .48)], [(.08, .15), (.94, .12), (.82, .58), (.3, .99), "/"]],
    "ン": [[(.05, .11), (.39, .31)], [(.03, .95), (.56, .77), (.99, .19), "/"]],
    "イ": [[(.88, .03), (.5, .37), (.02, .59), "/"], [(.57, .32), (.57, .99)]],
    "ォ": [[(.04, .31), (.97, .27)], [(.62, .01), (.63, .98), (.47, .87), "/"], [(.58, .33), (.36, .65), (.0, .89), "/"]],
    "チ": [[(.8, .03), (.18, .2)], [(.0, .47), (1, .42)], [(.54, .14), (.52, .62), (.12, .99), "/"]],
    "ヌ": [[(.08, .14), (.9, .11), (.7, .6), (.02, .98), "/"], [(.28, .4), (.88, .94)]],
    "ル": [[(.3, .1), (.28, .56), (.0, .97), "/"], [(.6, .04), (.6, .92), (.99, .56), "/"]],
    "ー": [[(.03, .52), (.97, .46)]], "|": [[(.5, .02), (.47, .99), "/"]], "!": [[(.56, .0), (.48, .68), "/"], [(.46, .88), (.47, .99)]],
}
KANA |= {"ヤ": KANA["ャ"], "ユ": KANA["ュ"]}
STIMMHAFT = dict(zip("ガギグゴザズドバビブ", "カキクコサストハヒフ"))
GEHAUCHT = dict(zip("パピプポ", "ハヒフホ"))


def _balken(p, b, spitz):
    """Strich mit festen Ecken an den Knicken und schräg geschnittenem Anfang"""
    p = np.array(p, float)
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = senkrecht(p)
    k = np.array([b * (1.12 - .12 * t) if not spitz else b * (1.15 - 1.07 * t ** 1.7) for t in l / l[-1]])
    aus, zurueck = [], []
    for i in range(len(p)):
        if 0 < i < len(p) - 1:  # Gehrung
            u, v = p[i] - p[i - 1], p[i + 1] - p[i]
            u, v = u / np.hypot(*u), v / np.hypot(*v)
            m = np.array([-(u + v)[1], (u + v)[0]])
            m /= np.hypot(*m)
            w = m / max(.45, m @ [-u[1], u[0]])
        else:
            w = n[i]
        aus.append(p[i] + w * k[i] / 2)
        zurueck.append(p[i] - w * k[i] / 2)
    u = (p[0] - p[1]) / np.hypot(*(p[0] - p[1]))
    aus[0] = aus[0] + u * b * .34
    if not spitz:
        u = (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2]))
        zurueck[-1] = zurueck[-1] + u * b * .3
    return np.array(aus + zurueck[::-1])


def zeichen(c, x, y, g, dreh=0., dick=.21, schmal=.92):
    """Vielecke eines Katakana, Mitte bei x, y"""
    daku, handaku = c in STIMMHAFT, c in GEHAUCHT
    aus = []
    for zug in KANA[STIMMHAFT.get(c, GEHAUCHT.get(c, c))]:
        spitz = zug[-1] == "/"
        p = np.array(zug[:-1] if spitz else zug, float)
        if daku or handaku:
            p = p * [.9, .92] + [-.02, .1]
        aus.append(_balken(p, dick * (.9 if len(zug) > 3 else 1), spitz))
    if daku:
        aus += [_balken([(.8, -.06), (.9, .13)], dick * .72, False), _balken([(1.0, -.13), (1.1, .05)], dick * .72, False)]
    aus = [leg((p - .5) * [schmal, 1], x, y, g, dreh) for p in aus]
    if handaku:
        aus.append(("ring", leg(rund(.93 - .5, .06 - .5, .13, 40), x, y, g, dreh), leg(rund(.93 - .5, .06 - .5, .055, 40), x, y, g, dreh)))
    return aus


def laut(b, zeilen, farbe=1., saum=11., dick=.21, ton=None, raster=PUNKTE):
    """zeilen: Liste von (Zeichen, x, y, Größe, Drehung). Schrift in der Farbe, darum ein Saum in der Gegenfarbe; ton: Füllung mit Raster"""
    alle = [t for c, x, y, g, dreh in zeilen for t in zeichen(c, x, y, g, dreh, dick)]
    ganz = [t if isinstance(t, np.ndarray) else t[1] for t in alle]
    for p in ganz:
        b.strich(np.concatenate([p, p[:1]]), saum * 2, 1 - farbe)
        b.flaeche(p, 1 - farbe)
    if ton is not None:
        for p in ganz:
            b.strich(np.concatenate([p, p[:1]]), saum * .9, farbe)
    for t in alle:
        p = t if isinstance(t, np.ndarray) else t[1]
        b.flaeche(p, farbe if ton is None else ton, raster)
        if not isinstance(t, np.ndarray):
            b.flaeche(t[2], 1 - farbe)


def reihe(wort, a, b, g, h=None, dreh=0., wackel=6., rng=None):
    """Verteilt die Zeichen eines Wortes auf der Strecke von a nach b, Größe von g nach h; kleine Zeichen (ッ, ャ …) kleiner"""
    n, aus = len(wort), []
    for i, c in enumerate(wort):
        t = i / max(1, n - 1)
        gr = (g + ((h or g) - g) * t) * (.68 if c in "ッァォャュョゥ" else 1)
        d = dreh + (0 if rng is None else rng.uniform(-wackel, wackel))
        aus.append((c, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, gr, d))
    return aus
