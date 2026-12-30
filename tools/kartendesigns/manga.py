"""Kartendesign „Manga“: zwölf kleine Geschichten in je vier Bildern (四コマ, Yonkoma), alles eigene Zeichnungen in Tusche und Rasterfolie.

    python tools/kartendesigns/manga.py                     schreibt vendor/cards-manga
    python tools/kartendesigns/manga.py ORDNER [07 09 …]    Probebogen: je Monat die vier Karten, groß und so klein wie am Spieltisch

Die Karten eines Monats erzählen in der Reihenfolge der Sammlung (REIHE in linien.py) eine Szene: Der Eber stürmt heran, die Schleife wird
durcheinandergewirbelt, im Gebüsch raschelt es noch, dann sind nur Staub und Zikaden übrig. Menschen kommen nicht vor. Große Augen haben die Tiere und
die Schleifen, die hier lebendig sind wie der Stoffgeist Ittan-momen; den Dichter im Novemberregen spielt ein Frosch, wie auf den Bilderrollen Chōjū-giga,
die gern der erste Manga genannt werden. Im Oktober schaut der Hirsch weg: Von dieser Karte kommt das japanische Wort „shikato“, jemanden schneiden.
Die Schleifen unterscheiden sich ohne Farbe so: rot ist gerastert, blau schwarz mit Glanzlicht, auf denen mit Gedicht steht Schrift.

Werkzeug in rasterfolie.py, Pflanzen in manga_pflanzen.py, Tiere in manga_tiere.py, Augen und Münder in manga_augen.py. Braucht die Schrift Noto Sans CJK
für die Sprechblasen; die Lautmalerei ist selbst gezeichnet.
"""
import math, pathlib, sys, zlib
import numpy as np
from PIL import Image, ImageChops
from ausgabe import H, W, schreibe
from figuren import VENDOR
from linien import leg, pol, probebogen, rund, senkrecht, spline
from manga_augen import Gesicht
from manga_pflanzen import *
from manga_tiere import *
from natur import schrift as pinselschrift
from rasterfolie import *
from rasterfolie import _balken

O, U, L, R = 52, 1548, 52, 924  # Rand des Bilds
BILD = [(L, O), (R, O), (R, U), (L, U)]
KARTE = {}


def karte(k):
    def merke(f):
        KARTE[k] = f
        return f
    return merke


# ---------------------------------------------------------------- Hilfen
def rahmen(b, *panels):
    for p in panels or (BILD,):
        kaestchen(b, p)


def schraeg(links, rechts, fuge=20):
    """teilt das Bild mit einer schrägen Fuge in zwei Panels"""
    return [(L, O), (R, O), (R, rechts - fuge / 2), (L, links - fuge / 2)], [(L, links + fuge / 2), (R, rechts + fuge / 2), (R, U), (L, U)]


def figur(b, male, saum=11., farbe=0., wo=(0, 0, 1., 0), bis=None):
    """Figur auf eigener Lage, mit freigehaltenem Rand aufgelegt. Sie darf aus dem Panel ragen; unterhalb von bis bleibt sie im Rahmen"""
    o = Blatt()
    male(Figur(o, *wo))
    if bis is None:
        return b.lege(o, saum, farbe)
    with b.innen([(-9, -9), (W + 9, -9), (W + 9, bis), (R, bis), (R, U), (L, U), (L, bis), (-9, bis)]):
        b.lege(o, saum, farbe)


def rahmen_unten(b, y):
    """nur der untere Teil des Rahmens, damit er nicht über Flügel läuft"""
    b.strich([(L, y), (L, U), (R, U), (R, y)], 7)


def rahmen_oben(b, y):
    b.strich([(L, y), (L, O), (R, O), (R, y)], 7)


def lichtkreise(b, rng, n=26, ton=(.05, .3), oben=100, unten=1500):
    """Lichtflecke im Raster, wie auf den Folien der Mädchenmangas"""
    for _ in range(n):
        x, y, r = rng.uniform(60, 916), rng.uniform(oben, unten), rng.uniform(16, 84)
        b.flaeche(rund(x, y, r, 40), rng.uniform(*ton) * .4)
        b.flaeche(rund(x, y, r * .82, 40), 0)


def note(b, x, y, g, dreh=0., doppelt=False):
    F = Figur(b, x, y, g, dreh)
    for f, d in ((0., .34), (1., 0.)):
        for u in ((0, 1.1) if doppelt else (0,)):
            F.kreis(u, 0, .3 + d / 2, f, 0, .76, dreh=-22)
            F.zug([(u + .25, -.05), (u + .25, -1.5)], [.13 + d] * 2, f, False)
        if doppelt:
            F.eck([(.19 - d / 2, -1.6 - d / 2), (1.41 + d / 2, -1.6 - d / 2), (1.41 + d / 2, -1.22 + d / 2), (.19 - d / 2, -1.22 + d / 2)], f)
        else:
            F.zug([(.25, -1.5), (.5, -1.12), (.72, -.86), (.6, -.5)], [.3 + d, .2 + d, .12 + d, .02 + d], f)


def schnee(b, rng, n=70, farbe=0., oben=60, unten=1540):
    for _ in range(n):
        r = rng.uniform(4, 15)
        p = rund(rng.uniform(60, 916), rng.uniform(oben, unten), r, 18)
        b.umriss(p, 4, 1 - farbe) if farbe == 0 else None
        b.flaeche(p, farbe)


def bogen_laut(b, wort, p, g, farbe=1., h=None, dreh=0., **mehr):
    """Lautmalerei entlang einer Kurve"""
    q = spline(p, 24)
    n = len(wort)
    aus = []
    for i, c in enumerate(wort):
        x, y = q[int(i / max(1, n - 1) * (len(q) - 1))]
        aus.append((c, x, y, (g + ((h or g) - g) * i / max(1, n - 1)) * (.7 if c in "ッァォャュョゥ" else 1), dreh + (-1) ** i * 5))
    laut(b, aus, farbe, **mehr)


# ---------------------------------------------------------------- Schleifen
class Band:
    """Lebendige Schleife entlang der Linie p. art: rot, blau, gedicht"""

    def __init__(self, b, p, art, breite=306, gedicht=None, saum=13):
        self.b, self.breite, self.art = b, breite, art
        self.q = dicht(spline(p, 30), schritt=5)
        self.n = senkrecht(self.q)
        l, r = self.q - self.n * breite / 2, self.q + self.n * breite / 2  # r liegt links, denn das Band läuft nach unten
        umriss = np.concatenate([l, r[::-1]])
        b.umriss(umriss, saum * 2.4, 0.)
        w = np.degrees(np.arctan2(*np.gradient(self.q, axis=0).T[::-1])) - 90
        if art == "blau":
            b.flaeche(umriss, 1)
        else:
            for i in range(0, len(self.q) - 4, 4):  # wo es sich wegbiegt, liegt Schatten; oben beim Gesicht ist es hell
                j = min(i + 5, len(self.q) - 1)
                grund = np.interp(i / len(self.q), [.0, .22, .4], [.05, .07, .42]) if art == "rot" else .1
                b.flaeche([l[i], l[j], r[j], r[i]], min(.8, grund + abs(w[i]) * (.011 if art == "rot" and grund > .3 else .004)))
        if art == "blau":  # Glanzlicht: weiße Zacken quer über das Schwarz
            rng = np.random.default_rng(4)
            for t in (.5, .9):
                for i in range(26):
                    u = -.47 + .94 * (i + rng.uniform(.2, .8)) / 26
                    k = rng.uniform(.012, .06)
                    b.strich([self.ort(u, t - k), self.ort(u, t), self.ort(u, t + k)], [1, rng.uniform(5, 9), 1], 0.)
            b.umriss(umriss, 7, 0.)
        b.umriss(umriss, 9)
        if gedicht:
            laenge = len(self.q) * 5
            for t in pinselschrift(gedicht, 0, 0, laenge * .57, breite * .72):
                b.flaeche([self.ort(x / breite, .68 + y / laenge) for x, y in t.p], 1)

    def ort(self, u, t):
        i = np.clip(t, 0, 1) * (len(self.q) - 1)
        k = [np.interp(i, np.arange(len(self.q)), z) for z in (*self.q.T, *self.n.T)]
        return k[0] - k[2] * u * self.breite, k[1] - k[3] * u * self.breite

    def gesicht(self, t=.17, dreh=0.):
        a, c = np.array(self.ort(0, t - .06)), np.array(self.ort(0, t + .06))
        w = math.degrees(math.atan2(*(c - a)[::-1])) - 90
        F = Figur(self.b, *self.ort(0, t), self.breite * .46, w + dreh)
        return Gesicht(F, .05, 0. if self.art == "blau" else 1.)


AUGE = {"b": .92, "h": 1.24, "x": .5, "y": .0, "lid": .18, "wimpern": 2}


# ---------------------------------------------------------------- Januar: Samurai
@karte("01-hikari")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 100), (0, 1500), .0, .3))
        fokus(b, rng, (488, 520), 470, 130, (3, 11))
        b.flaeche(rund(488, 520, 408, 120), 0)
        b.flaeche(rund(488, 520, 392, 120), Verlauf((488, 120), (488, 940), 1.1, .2))
    rahmen(b)
    figur(b, kranich, wo=(-10, 60, 1., 0), bis=1240)
    with b.innen(BILD):
        for x, y, r, w in ((60, 1500, 230, -14), (330, 1590, 210, -8), (640, 1600, 220, 8), (920, 1480, 250, 16), (150, 1600, 180, 0), (810, 1610, 190, 0)):
            kiefernfaecher(b, x, y, r, w)
    rahmen_unten(b, 1240)
    laut(b, [("バ", 190, 1190, 210, -12), ("サ", 780, 1160, 190, 8), ("ッ", 856, 1290, 116, 10)], 1, 12)


@karte("01-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        tempo(b, rng, 172, 60, (1.5, 6))
        ast(b, [(990, 1420), (860, 1180), (930, 900), (800, 620), (860, 380)], [84, 66, 50, 34, 16], rng)
        for x, y, r, w in ((760, 420, 220, -10), (900, 760, 200, 6), (770, 1080, 210, -12), (180, 1470, 260, -10), (470, 1560, 230, 0), (800, 1520, 280, 10)):
            kiefernfaecher(b, x, y, r, w)
    rahmen(b)
    g = Band(b, [(380, 150), (350, 480), (400, 850), (340, 1230)], "gedicht", gedicht="akayoroshi").gesicht()
    for s in (-1, 1):
        g.auge(s, **AUGE | {"art": "hart", "schraeg": .16, "h": 1.0, "wimpern": 1, "blick": (.1, 0)})
        g.braue(s, x=.5, y=-.62, b=.78, neig=.2, dick=.14, wuchs=.04)
    g.mund("strich", .86, .7)
    laut(b, reihe("キリッ", (640, 190), (870, 210), 130, dreh=-6), 1, 11)


@karte("01-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 100), (0, 1100), .34, -.1))
        tempo(b, rng, 176, 46, (2, 7), (500, 1500), 0.)
        ast(b, [(120, 1640), (200, 1260), (420, 1040), (330, 720), (560, 420)], [120, 96, 74, 50, 22], rng)
        ast(b, [(410, 1040), (680, 960), (820, 1000)], [56, 40, 20], rng)
        for x, y, r, w in ((560, 420, 290, 4), (230, 760, 230, -16), (760, 960, 270, 10), (330, 1230, 210, -6), (660, 1420, 330, 4), (130, 1540, 230, -10)):
            kiefernfaecher(b, x, y, r, w)
    rahmen(b)
    laut(b, reihe("ザワ", (150, 170), (190, 330), 150, dreh=-8) + reihe("ザワ", (800, 600), (850, 730), 118, dreh=8), 1, 11)


@karte("01-kasu-2")
def _(b, rng):
    o = Blatt()
    with o.innen(BILD):
        o.flaeche(BILD, 0)
        ast(o, [(600, 1650), (540, 1240), (640, 900), (480, 560), (540, 280)], [150, 116, 92, 60, 26], rng)
        for x, y, r, w in ((540, 330, 250, 0), (300, 640, 250, -18), (730, 760, 260, 14), (330, 1100, 260, -14), (770, 1290, 250, 12), (440, 1480, 200, -4)):
            kiefernfaecher(o, x, y, r, w)
    # Ein einziger Hieb: Die obere Hälfte rutscht schon
    oben, unten = [(0, 0), (W, 0), (W, 640), (0, 1130)], [(0, 1130), (W, 640), (W, H), (0, H)]
    for p, dx, dy in ((unten, 0, 0), (oben, 58, -29)):
        v = Blatt()
        for n in ("d", "r", "a"):
            setattr(v, n, ImageChops.offset(getattr(o, n), dx * 3, dy * 3))
        with b.innen(p if dx == 0 else [(x + dx, y + dy) for x, y in p]):
            with b.innen(BILD):
                b.lege(v)
    b.strich([(-10, 1118), (990, 616)], [2, 26, 46, 26, 2], 0.)
    b.strich([(-10, 1100), (990, 596)], [1, 5, 9, 5, 1])
    b.strich([(-10, 1137), (990, 637)], [1, 4, 6, 4, 1])
    rahmen(b)
    b.strich([(0, 1124), (120, 1064)], [60, 40], 0.)
    b.strich([(860, 686), (976, 622)], [40, 60], 0.)
    laut(b, [("ズ", 180, 230, 220, -14), ("バ", 250, 440, 190, -14), ("ッ", 200, 600, 120, -14)], 1, 13)


# ---------------------------------------------------------------- Februar: erste Liebe
@karte("02-tane")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1400), .42, .06))
        lichtkreise(b, rng, 30)
        ast(b, [(-30, 1330), (300, 1240), (620, 1290), (1010, 1180)], [92, 76, 60, 44], rng, 1, 5)
        ast(b, [(840, 1220), (900, 900), (820, 620), (900, 330)], [40, 32, 22, 9], rng, 2, 5)
    rahmen(b)
    figur(b, buschsaenger, wo=(10, 190, .92, 0))
    with b.innen(BILD):
        for x, y, r, w in ((850, 700, 104, 10), (160, 1360, 150, 30), (420, 1450, 128, 0), (700, 1400, 158, 60), (890, 1500, 120, 20), (884, 420, 78, 40)):
            pflaumenbluete(b, x, y, r, w)
        knospe(b, 905, 250, 36, 10)
        knospe(b, 800, 560, 34, -40)
    rahmen(b)
    bogen_laut(b, "ホーホケキョ", [(120, 420), (250, 230), (470, 160), (690, 190), (800, 300)], 142, 1, 120)
    note(b, 150, 640, 74, -12)
    note(b, 690, 480, 56, 14, True)


@karte("02-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 1500), (0, 200), .4, .0))
        lichtkreise(b, rng, 22, oben=560)
        ast(b, [(-20, 1080), (150, 860), (90, 560), (260, 230)], [80, 60, 40, 14], rng, 2, 5)
        ast(b, [(-20, 1500), (400, 1440), (760, 1500), (1000, 1380)], [90, 70, 56, 40], rng, 1, 5)
    rahmen(b)
    g = Band(b, [(560, 150), (610, 480), (560, 850), (620, 1240)], "gedicht", gedicht="akayoroshi").gesicht()
    for s in (-1, 1):
        g.zu(s, x=.5, y=.04, b=.84, h=.4, lid=.14, wimpern=3)
    g.mund("offen", .5, .4)
    g.roete(.68, .5, 4, .34)
    with b.innen(BILD):
        for x, y, r, w in ((170, 830, 150, 10), (260, 470, 116, 40), (150, 1240, 170, 0), (370, 1420, 150, 30), (800, 1420, 170, 14), (610, 1500, 110, 50), (850, 760, 96, 0)):
            pflaumenbluete(b, x, y, r, w)
        for x, y, w in ((130, 560, -30), (300, 260, 10), (330, 1190, 60)):
            knospe(b, x, y, 42, w)
    rahmen(b)
    note(b, 790, 330, 82, 12)
    note(b, 330, 700, 60, -10, True)
    note(b, 830, 1080, 58, 8)


@karte("02-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        for i in range(5):  # das Lied zieht als Notenzeile vorbei
            b.strich(spline([(0, 330 + i * 34), (300, 250 + i * 34), (640, 400 + i * 34), (1000, 270 + i * 34)], 20), 4)
        ast(b, [(60, 1640), (240, 1240), (560, 1060), (470, 760), (720, 560)], [120, 92, 62, 40, 16], rng, 2, 6)
        ast(b, [(560, 1060), (820, 1010), (960, 860)], [50, 34, 14], rng, 2, 5)
        for x, y, r, w in ((360, 1000, 200, 0), (720, 1220, 230, 24), (640, 760, 150, 40), (250, 1390, 180, 12), (850, 900, 100, 0), (560, 1460, 120, 30)):
            pflaumenbluete(b, x, y, r, w)
        for x, y, w in ((740, 540, 20), (450, 690, -30), (920, 1080, 50), (130, 1130, -40)):
            knospe(b, x, y, 48, w)
    rahmen(b)
    for x, y, g, w, d in ((180, 400, 84, -4, False), (420, 370, 70, 8, True), (770, 440, 84, 4, False)):
        note(b, x, y, g, w, d)


@karte("02-kasu-2")
def _(b, rng):
    oben = [(L, O), (R, O), (R, 1070), (L, 1130)]
    with b.innen(oben):
        b.flaeche(oben, Verlauf((0, 0), (0, 1100), .4, .0))
        ast(b, [(1000, 1100), (760, 820), (460, 760), (300, 480), (90, 330)], [100, 76, 54, 34, 12], rng, 2, 6)
        for x, y, r, w in ((640, 600, 190, 10), (330, 860, 170, 30), (820, 900, 140, 0), (210, 330, 110, 20)):
            pflaumenbluete(b, x, y, r, w)
        for x, y, w in ((430, 480, 0), (860, 640, 40), (110, 560, -30)):
            knospe(b, x, y, 50, w)
    x = [L, 326, 606, R]
    klein = [[(x[i] + (10 if i else 0), 1150 - (x[i] - L) * .069), (x[i + 1] - (10 if i < 2 else 0), 1150 - (x[i + 1] - L) * .069), (x[i + 1] - (10 if i < 2 else 0), U), (x[i] + (10 if i else 0), U)] for i in range(3)]
    for i, p in enumerate(klein):  # Zeitlupe: Die Knospe geht auf
        with b.innen(p):
            m = ((p[0][0] + p[1][0]) / 2, 1340)
            if i == 0:
                b.flaeche(p, .24)
                ast(b, [(m[0] + 60, 1600), (m[0] - 6, 1410)], [26, 14], rng)
                knospe(b, m[0], 1340, 74)
            if i == 1:
                b.flaeche(p, .1)
                ast(b, [(m[0] + 40, 1600), (m[0], 1390)], [26, 14], rng)
                pflaumenbluete(b, m[0], 1390, 128, 0, seite=True)
            if i == 2:
                fokus(b, rng, m, 150, 70, (3, 8), 1)
                pflaumenbluete(b, *m, 134, 0)
    rahmen(b, oben, *klein)
    laut(b, [("ポ", 700, 1170, 120, -10), ("ン", 806, 1160, 104, -4), ("ッ", 884, 1186, 60, 0)], 1, 10)


# ---------------------------------------------------------------- März: Blütenschau
def vorhang(b, oben=700):
    """Vorhang am Seil: Streifen, von der Last nach unten gebogen"""
    x = np.linspace(-20, 996, 60)
    kante = lambda y, tief: np.stack([x, y + tief * np.sin((x + 20) / 1016 * math.pi)], 1)
    b.flaeche(np.concatenate([kante(oben, 96), [(996, 1640), (-20, 1640)]]), 0)
    n = 7
    for i in range(n):  # breite senkrechte Bahnen, abwechselnd schwarz und weiß
        u0, u1 = i / n, (i + 1) / n
        if i % 2 == 0:
            o = [(-20 + 1016 * u, oben + 96 * math.sin(u * math.pi)) for u in np.linspace(u0, u1, 9)]
            b.flaeche(o + [(-20 + 1016 * u1, 1640), (-20 + 1016 * u0, 1640)], 1)
    for i in range(1, 2 * n):  # Falten
        u = i / n / 2
        y = oben + 96 * math.sin(u * math.pi)
        b.strich([(-20 + 1016 * u, y + 60), (-20 + 1016 * u + 8, y + 420), (-20 + 1016 * u, 1640)], [2, 7, 3], 0. if (i // 2) % 2 == 0 and i % 2 else 1.)
    for y, d in ((oben + 4, 64), (oben + 4, 48)):
        b.strich(kante(y, 96), d, 1. if d == 64 else 0.)
    for i in range(48):  # gedrehtes Seil
        u = i / 48
        p = (-20 + 1016 * u, oben + 4 + 96 * math.sin(u * math.pi))
        b.strich([(p[0] - 10, p[1] + 21), (p[0] + 14, p[1] - 21)], 6)
    for i in range(4):  # Wappen: Kirschblüte
        u = (2 * i + 1) / 7 if i < 3 else None
        if u:
            px, py = -20 + 1016 * (u + 1 / 14), oben + 330 + 60 * math.sin(u * math.pi)
            b.flaeche(rund(px, py, 82, 60), 0, rand=8)
            F = Figur(b, px, py, 62)
            for j in range(5):
                F.eck(leg([(0, 0), (-.42, -.5), (-.3, -.95), (0, -.76), (.3, -.95), (.42, -.5)], 0, 0, 1, j * 72), 1)
            F.kreis(0, 0, .16, 0)


def bluetenmeer(b, rng, n, oben, unten, r=(80, 150), ton=0.):
    p = []
    for _ in range(4000):
        g = rng.uniform(*r)
        x, y = rng.uniform(40, 936), rng.uniform(oben, unten)
        if all(math.hypot(x - u, y - v) > (g + h) * .78 for u, v, h in p):
            p.append((x, y, g))
        if len(p) == n:
            break
    for x, y, g in sorted(p, key=lambda a: a[1]):
        kirschbluete(b, x, y, g, rng.uniform(0, 72), rng.choice([0., 0., .12]) + ton, rng.uniform(.74, 1))


@karte("03-hikari")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 900), .5, .2))
        ast(b, [(-20, 120), (300, 200), (640, 130), (1000, 240)], [70, 56, 44, 30], rng, 2, 5)
        bluetenmeer(b, rng, 15, 100, 700, (92, 150))
    figur(b, katze, wo=(530, 640, 1.12, 5))
    with b.innen(BILD):
        vorhang(b, 742)
        for s in (-1, 1):
            pfote(Figur(b, 530 + s * 236, 856, 1.05, -s * 5))
        kirschblatt(b, 548, 722, 40, 64)
        for x, y, g, w in ((262, 1042, 34, 110), (640, 1010, 30, 20), (345, 1200, 36, 200), (600, 1290, 32, 150), (130, 1330, 30, 70), (850, 1260, 36, 300), (430, 1440, 28, 40), (715, 1450, 34, 240)):
            kirschblatt(b, x, y, g, w)
    rahmen(b)
    laut(b, reihe("チラッ", (128, 470), (150, 690), 122, dreh=-6), 1, 12)


@karte("03-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 100), (0, 1500), .0, .42))
        ast(b, [(1000, 560), (700, 420), (420, 470), (100, 330)], [74, 58, 42, 14], rng, 1, 5)
        ast(b, [(-30, 1260), (260, 1330), (600, 1280), (1000, 1400)], [60, 60, 52, 44], rng, 1, 5)
        for x, y, r, w in ((160, 330, 150, 0), (820, 340, 170, 30), (860, 640, 130, 10), (130, 640, 110, 40), (150, 1220, 170, 20), (840, 1270, 190, 0), (600, 1450, 150, 36), (330, 1440, 160, 10), (110, 1480, 110, 0), (880, 1500, 110, 20)):
            kirschbluete(b, x, y, r, w)
    rahmen(b)
    g = Band(b, [(470, 130), (520, 460), (450, 830), (500, 1230)], "gedicht", gedicht="miyoshino").gesicht()
    for s in (-1, 1):
        g.auge(s, **AUGE | {"blick": (.26, .06), "wimpern": 3})
        g.braue(s, x=.5, y=-.8, b=.5, neig=-.12, dick=.08, wuchs=.03)
    g.mund("wellig", .9, .34)
    g.roete(.68, .74, 5, .4)
    with b.innen(BILD):
        for x, y, w in ((110, 780, 20), (230, 880, 70), (150, 990, 130), (270, 700, 200), (700, 760, 40), (820, 1050, 300), (720, 1120, 90)):
            kirschblatt(b, x, y, 32, w)
    laut(b, reihe("ポッ", (760, 850), (860, 910), 150, dreh=-6), 1, 11)


@karte("03-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        ast(b, [(-30, 300), (260, 330), (560, 210), (1000, 330)], [96, 76, 54, 26], rng, 1, 5)
        ast(b, [(260, 330), (420, 560), (640, 640)], [44, 30, 12], rng, 1, 5)
        for x, y, r, w in ((190, 270, 190, 0), (560, 250, 210, 20), (850, 380, 170, 50), (400, 580, 200, 30), (700, 660, 160, 0), (130, 620, 130, 40)):
            kirschbluete(b, x, y, r, w)
        for i in range(9):  # der Wind trägt sie fort
            y = 900 + i * 74
            b.strich(spline([(-20, y + 60), (300, y - 30), (640, y + 40), (1000, y - 60)], 20), [1, 4, 2, 1])
        for i in range(26):
            x, y = 70 + (i * 211) % 850, 840 + (i * 137) % 690
            kirschblatt(b, x, y, 30 + (i * 7) % 24, (i * 67) % 360, .3 if i % 4 == 0 else 0., .09, .8 if i % 3 else .45)
    rahmen(b)
    laut(b, reihe("ヒラ", (690, 960), (840, 1040), 140, dreh=8) + reihe("ヒラ", (170, 1290), (300, 1390), 116, dreh=-8), 1, 11)


@karte("03-kasu-2")
def _(b, rng):
    m = (470, 930)
    with b.innen(BILD):
        fokus(b, rng, m, 330, 150, (4, 14))
        for i in range(34):  # weggepustet
            w, r = i * 137.5, 330 + 27 * i
            kirschblatt(b, *pol(r, w, *m), 28 + (i * 5) % 22, w + 90, 0, .1)
        for x, y, r, w in ((180, 250, 200, 0), (520, 190, 180, 30), (830, 280, 200, 10), (110, 1420, 190, 20), (480, 1500, 170, 0), (850, 1400, 210, 44)):
            kirschbluete(b, x, y, r, w, 0, .9)
    rahmen(b)
    blase(b, *m, 330, 270, rand=9, art="zackig")
    laut(b, [("ク", 330, 850, 190, -10), ("シ", 500, 870, 190, 4), ("ュ", 620, 910, 120, 0), ("ン", 420, 1040, 150, -6), ("!", 580, 1040, 150, 8)], 1, 0)


# ---------------------------------------------------------------- April: in stiller Nacht
def ranke(b, rng, trauben, blaetter, y=70):
    ast(b, [(-30, y + 40), (300, y), (640, y + 50), (1000, y + 6)], [56, 50, 44, 40], rng, 0, 5)
    for x, l, g, w in trauben:
        traube(b, x, y + 60, l, g, w, rng)
    for x, l, w in blaetter:
        fiederblatt(b, x, y + 20, l, w)


@karte("04-tane")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, 1)
        for _ in range(50):
            b.flaeche(rund(rng.uniform(60, 916), rng.uniform(60, 1500), rng.uniform(2, 5), 10), 0)
        mond = rund(488, 640, 400, 120)
        b.flaeche(mond, 0)
        with b.innen(mond):
            b.flaeche(rund(610, 540, 372, 120), Verlauf((300, 0), (900, 0), .5, 1.1))
    rahmen(b)
    figur(b, kuckuck, wo=(20, 230, .96, 4))
    with b.innen(BILD):
        ranke(b, rng, ((120, 520, 58, 3), (270, 330, 50, -2), (850, 560, 60, -3), (700, 300, 48, 3)), ((190, 260, 40), (450, 260, -24), (620, 250, 30), (890, 240, 20)))
    rahmen_oben(b, 300)
    blase(b, 226, 1316, 150, 184, (420, 1080))
    text(b, "テッペン|カケタカ", 226, 1318, 50, 900)


@karte("04-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1500), .5, .0))
        ranke(b, rng, ((130, 1050, 74, 0), (290, 560, 58, 0), (870, 1180, 78, 0), (740, 480, 56, 0)), ((180, 300, 36), (380, 280, -10), (640, 300, 24), (860, 290, -30)))
    rahmen(b)
    g = Band(b, [(500, 200), (460, 520), (530, 900), (480, 1330)], "rot").gesicht(.17, 4)
    for s in (-1, 1):
        g.zu(s, x=.5, y=-.06, b=.84, h=.36, lid=.14, froh=False, wimpern=3)
    g.mund("o", .56, .2)
    g.F.kreis(.56, .86, .38, 0, .06, 1.05)  # Nasenblase: im Manga schläft man so
    g.F.zug([(.36, .78), (.44, .64), (.56, .6)], [.02, .06, .02])
    laut(b, reihe("スヤ", (720, 1180), (830, 1270), 104, dreh=8) + reihe("スヤ", (650, 1370), (740, 1440), 80, dreh=8), 1, 10)


@karte("04-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        for i in range(9):
            y = 260 + i * 140
            b.strich(spline([(-20, y), (300, y - 50), (650, y + 50), (1000, y - 20)], 20), [1, 5, 3, 1])
        ranke(b, rng, ((140, 900, 76, 9), (340, 1240, 88, 7), (560, 760, 70, 9), (760, 1180, 86, 7)), ((60, 330, 10), (250, 340, -26), (470, 330, -18), (680, 340, -30), (880, 320, 24)))
    rahmen(b)
    laut(b, reihe("ユラ", (150, 1200), (180, 1350), 138, dreh=-8) + reihe("ユラ", (560, 1260), (600, 1390), 112, dreh=8), 1, 11)


@karte("04-kasu-2")
def _(b, rng):
    oben, unten = schraeg(1060, 900)
    with b.innen(oben):
        b.flaeche(oben, 1)
        for _ in range(60):
            b.flaeche(rund(rng.uniform(60, 916), rng.uniform(60, 1060), rng.uniform(2, 6), 10), 0)
        ranke(b, rng, ((150, 720, 74, 0), (330, 560, 66, 0), (520, 780, 78, 0), (720, 520, 66, 0), (870, 690, 72, 0)), ((80, 280, 30), (260, 270, -20), (440, 290, 20), (640, 280, -24), (820, 280, 16)))
    with b.innen(unten):
        b.flaeche(unten, Verlauf((0, 950), (0, 1548), .0, .4))
        verlorene_feder(Figur(b, 420, 1330, .92, 66))  # nur eine Feder ist geblieben
        b.strich(spline([(90, 1130), (200, 1170), (150, 1230), (240, 1250)], 12), [2, 8, 2])
    rahmen(b, oben, unten)
    blase(b, 770, 1120, 104, 116, (880, 1000))
    text(b, "…", 770, 1120, 78, 900)


# ---------------------------------------------------------------- Mai: Komödie
def wasser(b, rng, y, wellen=16):
    b.flaeche([(L, y), (R, y), (R, U), (L, U)], 0)
    b.flaeche([(L, y), (R, y), (R, U), (L, U)], Verlauf((0, y), (0, U), .1, .5), WAAGRECHT)
    b.strich([(L, y), (R, y)], 6)
    for _ in range(wellen):
        x, v, l = rng.uniform(L, R - 100), rng.uniform(y + 24, U - 20), rng.uniform(80, 240)
        b.strich(spline([(x, v), (x + l * .25, v - 9), (x + l * .5, v), (x + l * .75, v + 9), (x + l, v)], 8), [2, 9, 2], 0.)


def ringe(b, x, y, r, n=3):
    for i in range(n):
        k = r * (1 + i * .5)
        p = rund(x, y, k, 60, .26)
        b.strich(np.concatenate([p, p[:1]]), 13 - i * 3, 0.)
        b.strich(np.concatenate([p, p[:1]]), 6 - i)


def steg(b, p, breite=150, dick=34):
    """Bohlensteg, im Zickzack verlegt (八橋)"""
    for (x, y), (u, v) in p:
        l = math.dist((x, y), (u, v))
        n = np.array([-(v - y), u - x]) / l
        n = n * (1 if n[1] > 0 else -1)
        a, c = np.array((x, y)), np.array((u, v))
        q = [a, c, c + n * breite, a + n * breite]
        b.flaeche([q[3], q[2], q[2] + [0, dick], q[3] + [0, dick]], 1, rand=7)
        b.flaeche(q, 0, rand=9)
        for t in (.5,):
            b.strich([a + n * breite * t, c + n * breite * t], 7)
        for i in range(12):
            t, w = (i * .618) % 1, (i * .37) % 1
            m = a + (c - a) * (t * .8 + .05) + n * breite * (.08 + .84 * w)
            b.strich([m, m + (c - a) / l * 60], [1, 5, 1])


@karte("05-tane")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 800), .34, .0))
        for x, l, w, k in ((60, 1000, -40, 60), (160, 1160, 30, 58), (300, 1080, -50, 60), (420, 1220, 40, 54), (560, 960, 90, 56), (240, 820, 60, 50)):
            schwertblatt(b, x, 1130, l * .86, w, k)
        b.strich([(250, 1130), (262, 560)], 20)
        b.strich([(540, 1130), (556, 420)], 18)
        iris(b, 270, 440, 230)
        iris(b, 600, 330, 170, 8)
        b.strich([(850, 1130), (832, 520)], 16)
        irisknospe(b, 830, 520, 90, 4)
        schwertblatt(b, 830, 1130, 760, 60, 54)
        wasser(b, rng, 1060)
        ringe(b, 640, 1290, 250, 3)
    figur(b, kappa, wo=(620, 1070, 1.04, 3))
    with b.innen(BILD):
        steg(b, [((-60, 1130), (520, 1370)), ((300, 1390), (1010, 1270))], 140)
        for s in (-1, 1):
            schwimmhand(Figur(b, 640 + s * 140, 1340 - s * 24, 1.1, -10))
    rahmen(b)
    laut(b, reihe("ヌッ", (160, 840), (270, 930), 170, dreh=-8), 1, 12)


@karte("05-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        fokus(b, rng, (430, 420), 330, 120, (3, 10))
        for x, l, w, k in ((90, 1000, -30, 62), (210, 1120, -60, 58), (560, 1240, 60, 60), (690, 1050, 30, 58), (800, 1200, 70, 60), (900, 900, 30, 58)):
            schwertblatt(b, x, 1600, l, w, k)
        b.strich([(790, 1600), (770, 900)], 22)
        b.strich([(150, 1600), (180, 1130)], 20)
        iris(b, 770, 760, 220, 6)
        iris(b, 190, 1090, 176, -8)
    rahmen(b)
    g = Band(b, [(410, 160), (450, 500), (390, 860), (440, 1290)], "rot").gesicht(.165)
    for s in (-1, 1):
        g.schreck(s, x=.5, y=.0, r=.5, iris=.11)
        g.braue(s, x=.5, y=-.78, b=.56, neig=-.12, dick=.1, wuchs=.05)
    g.mund("o", .86, .32)
    for x, y, w in ((230, 260, -50), (200, 380, -76), (630, 240, 40)):
        tropfen(Figur(b, x, y, 1), 0, 0, 30, w)
    laut(b, reihe("ギョッ", (700, 170), (890, 300), 150, dreh=8), 1, 12)
    with b.innen(BILD):
        for x, l, w, k in ((330, 420, -30, 56), (470, 360, 20, 54), (640, 460, 50, 54)):
            schwertblatt(b, x, 1600, l, w, k)
    rahmen(b)


@karte("05-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        for x, l, w, k in ((80, 900, -30, 62), (200, 1100, 40, 62), (330, 980, -60, 58), (620, 1080, 60, 62), (760, 940, -20, 60), (880, 1040, 40, 60)):
            schwertblatt(b, x, 1300, l, w, k)
        b.strich([(440, 1300), (450, 640)], 24)
        b.strich([(760, 1300), (740, 520)], 20)
        iris(b, 420, 520, 290)
        iris(b, 780, 360, 160, 12)
        b.strich([(150, 1300), (134, 400)], 18)
        irisknospe(b, 134, 400, 100, -4)
        wasser(b, rng, 1230)
        ringe(b, 488, 1390, 210, 3)
        zungen = [(-74, 150, 34), (-52, 250, 40), (-30, 330, 44), (-10, 400, 50), (12, 350, 46), (32, 300, 42), (54, 230, 38), (76, 140, 32)]
        for farbe, dick in ((1., 16), (0., 0)):  # Fontäne: Zungen aus Wasser, die sich oben umlegen
            for w, l, k in zungen:
                a = math.radians(w - 90)
                e = (488 + math.cos(a) * l + w * 1.1, 1400 + math.sin(a) * l)
                q = spline([(488 + w * 1.9, 1400), (488 + w * 2.0 + math.cos(a) * l * .3, 1400 + math.sin(a) * l * .62), e], 14)
                b.strich(q, [k * 1.9 + dick, k * 1.1 + dick, k * .8 + dick, k + dick], farbe)
                b.flaeche(rund(*e, k * .56 + dick / 2, 30), farbe)
            b.flaeche(rund(488, 1404, 176 + dick / 2, 50, .24), farbe)
        for w, l, k in zungen:
            a = math.radians(w - 90)
            b.strich(spline([(488 + w * 1.8, 1390), (488 + w * 2.0 + math.cos(a) * l * .3, 1400 + math.sin(a) * l * .62), (488 + math.cos(a) * l * .86 + w * 1.1, 1400 + math.sin(a) * l * .86)], 10), [1, 6, 1])
        for i in range(13):
            w, r = -90 + (i - 6) * 13, 430 + (i * 53) % 110
            tropfen(Figur(b, *pol(r, w, 488, 1400), 1), 0, 0, 14 + (i * 5) % 14, w + 90)
    rahmen(b)
    laut(b, [("バ", 150, 860, 200, -12), ("シ", 190, 1060, 170, -8), ("ャ", 800, 930, 140, 6), ("ッ", 850, 1070, 116, 8)], 1, 13)


@karte("05-kasu-2")
def _(b, rng):
    oben, unten = schraeg(1010, 1090)
    with b.innen(oben):
        b.flaeche(oben, Verlauf((0, 60), (0, 1000), .3, .0))
        for x, l, w, k in ((90, 860, 30, 62), (230, 700, -40, 60), (560, 900, 50, 62), (700, 820, -50, 60), (870, 760, 40, 60)):
            schwertblatt(b, x, 1120, l, w, k, x == 870)
        b.strich([(380, 1120), (360, 560)], 24)
        b.strich([(690, 1120), (700, 760)], 20)
        iris(b, 350, 420, 260, -6)
        iris(b, 700, 700, 180, 8)
        b.strich([(800, 1120), (786, 330)], 17)
        irisknospe(b, 786, 330, 96, 4)
    with b.innen(unten):
        wasser(b, rng, 990, 10)
        ringe(b, 500, 1420, 170, 3)
        for x, y, r in ((470, 1390, 60), (560, 1340, 42), (420, 1300, 34), (520, 1260, 26), (470, 1200, 18), (590, 1420, 30)):  # Luftblasen
            b.flaeche(rund(x, y, r, 40), 0, rand=8)
            b.strich([pol(r * .62, a, x, y) for a in range(190, 280, 12)], [2, 7, 2])
    rahmen(b, oben, unten)
    laut(b, reihe("ブク", (690, 1230), (830, 1300), 128, dreh=6) + reihe("ブク", (160, 1270), (280, 1350), 104, dreh=-6), 1, 11)


# ---------------------------------------------------------------- Juni: große Gefühle, wie im Mädchenmanga der Siebziger
def rosenbusch(b, x, y, r, rng, blaetter, l=300):
    for w in blaetter:
        px, py = pol(r * .62, w, x, y)
        pfingstblatt(b, px, py, l, w + 90)
    pfingstrose(b, x, y, r, 0, rng)


@karte("06-tane")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1100), .46, .04))
        lichtkreise(b, rng, 30, unten=1100)
        rosenbusch(b, 470, 1330, 300, rng, (-160, -128, -54, -20, 10, 170), 330)
    rahmen(b)
    figur(b, lambda F: falter(F, "offen", 1., -1, 0., True), wo=(410, 470, 1.04, -12))
    figur(b, lambda F: falter(F, "laecheln", .42, 1, 0.), wo=(730, 900, .56, 18))
    laut(b, reihe("フワ", (760, 170), (870, 260), 116, dreh=8) + reihe("フワ", (140, 800), (240, 870), 100, dreh=-8), 1, 11)
    for x, y, r in ((130, 200, 60), (860, 560, 54), (220, 780, 34), (560, 830, 40)):
        funkeln(b, x, y, r, 0, 4)


@karte("06-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1500), .1, .5))
        fokus(b, rng, (560, 460), 400, 110, (3, 10), 1.35, 0.)
        rosenbusch(b, 230, 1230, 250, rng, (-170, -110, -60, 150, 100), 280)
        rosenbusch(b, 800, 1380, 210, rng, (-90, -30, -150, 20), 270)
        rosenbusch(b, 160, 330, 150, rng, (-30, 40, 100, 150), 210)
    rahmen(b)
    g = Band(b, [(600, 140), (540, 470), (630, 850), (560, 1260)], "blau").gesicht(.17)
    for s in (-1, 1):
        g.auge(s, **AUGE | {"b": .96, "h": 1.34, "stern": True, "wimpern": 0})
    g.mund("lachen", .9, .4)
    for x, y, r in ((360, 200, 70), (830, 300, 86), (820, 760, 50), (400, 640, 44), (880, 960, 64)):
        funkeln(b, x, y, r, 0, 5)
    laut(b, reihe("キラッ", (760, 460), (850, 640), 128, dreh=6), 1, 12)


@karte("06-kasu-1")
def _(b, rng):
    m = (488, 860)
    with b.innen(BILD):
        fokus(b, rng, m, 470, 170, (3, 12))
        for w in range(-150, 210, 60):
            pfingstblatt(b, *pol(290, w, *m), 360, w + 90)
        pfingstrose(b, *m, 400, 0, rng)
        for x, y, r in ((170, 320, 96), (800, 260, 120), (860, 1300, 100), (130, 1340, 80), (480, 1440, 70)):
            funkeln(b, x, y, r, 0, 7)
    rahmen(b)
    laut(b, reihe("キラ", (170, 160), (330, 170), 126, dreh=-8) + reihe("キラ", (660, 1390), (820, 1420), 126, dreh=6), 1, 12)


@karte("06-kasu-2")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, 1)
        b.flaeche(blitzkranz(488, 640, 470, rng, 84, .22, 1.18), 0)
        b.strich([(300, 1650), (440, 1200), (420, 860)], [40, 34, 28])
        for x, y, l, w in ((400, 1060, 330, -64), (450, 1080, 330, 62), (410, 1010, 280, -104), (450, 1000, 280, 104)):
            pfingstblatt(b, x, y, l, w)
        pfingstrose(b, 440, 640, 350, 10, rng)
        F = Figur(b, 790, 1010, 96, 24)  # eine Knospe daneben
        b.strich([(440, 1240), (640, 1160), (780, 1060)], [26, 22, 16], 0.)
        b.strich([(440, 1240), (640, 1160), (780, 1060)], [16, 14, 10])
        F.kreis(0, 0, 1, 0, .09)
        F.zug([(-.5, -.75), (.3, -.3), (.2, .6)], [.02, .08, .03])
        F.zug([(.2, -.95), (-.3, -.2), (-.5, .6)], [.02, .08, .03])
        F.form([(-.9, .3), (-.3, .1), (0, .4), (.3, .1), (.9, .3), (.5, 1.0), (-.5, 1.0)], 1, .06, farbe=0.)
    rahmen(b)
    laut(b, [("ド", 180, 1340, 250, -10), ("ー", 400, 1370, 190, -8), ("ン", 600, 1380, 220, 2), ("!", 800, 1360, 230, 8)], 0, 16)


# ---------------------------------------------------------------- Juli: Kampfsport
@karte("07-tane")
def _(b, rng):
    with b.innen(BILD):
        fokus(b, rng, (488, 760), 420, 190, (4, 15), 1.3)
        for p in ([(-20, 520), (160, 260), (420, 130), (640, 210)], [(1000, 470), (860, 230), (640, 90), (420, 110)]):
            kleezweig(b, p, rng, 76, .8, (14, 5))
    for x, y, r in ((130, 1430, 170), (850, 1440, 180), (330, 1500, 150), (650, 1510, 150)):
        with b.innen(BILD):
            wolke(Figur(b, 0, 0, 1), x, y, r, rng)
    rahmen(b)
    figur(b, lambda F: eber(F, rng), 22, wo=(488, 830, 1.0, -4), bis=1420)
    with b.innen(BILD):
        for x, y, r in ((488, 1530, 150), (180, 1520, 120), (800, 1540, 130)):
            wolke(Figur(b, 0, 0, 1), x, y, r, rng)
        for s in (-1, 1):  # Schnauben
            for i in range(3):
                b.strich(spline([(488 + s * (90 + i * 20), 940 + i * 18), (488 + s * (190 + i * 26), 980 + i * 30), (488 + s * (300 + i * 20), 960 + i * 46)], 8), [2, 16, 2], 0.)
    rahmen_unten(b, 1420)
    laut(b, [("ド", 800, 340, 250, 10), ("ド", 480, 280, 190, 2), ("ド", 200, 330, 150, -8)], 1, 14)


@karte("07-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        tempo(b, rng, 14, 70, (2, 8))
        for p in ([(-20, 640), (150, 330), (420, 170), (700, 260)], [(1000, 1560), (900, 1100), (760, 820), (560, 700)], [(-20, 1560), (160, 1280), (420, 1130), (680, 1170)], [(1000, 700), (930, 440), (800, 280), (650, 210)]):
            kleezweig(b, p, rng, 72, .62, (15, 5))
    rahmen(b)
    g = Band(b, [(330, 190), (520, 400), (420, 720), (560, 1000), (420, 1330)], "rot", 296).gesicht(.15, 12)
    for s in (-1, 1):
        g.schreck(s, x=.5, y=.0, r=.5, ringe=True)
    g.mund("wellig", .8, .6)
    for i, (x, y) in enumerate(((560, 190), (640, 260), (600, 340))):  # Sternchen vor den Augen
        F = Figur(b, x + 40, y - 40, 34, i * 22)
        F.eck([pol(1 if j % 2 == 0 else .42, j * 36 - 90) for j in range(10)], 0, .16)
    with b.innen(BILD):
        for x, y, r in ((160, 1480, 120), (800, 1500, 130), (480, 1530, 110)):
            wolke(Figur(b, 0, 0, 1), x, y, r, rng)
    rahmen(b)
    laut(b, reihe("クラ", (700, 480), (830, 560), 120, dreh=8) + reihe("クラ", (150, 830), (240, 930), 100, dreh=-10), 1, 11)


@karte("07-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        for p in ([(260, 1600), (180, 1180), (240, 740), (520, 380)], [(420, 1600), (420, 1100), (560, 640), (860, 420)], [(620, 1600), (680, 1160), (840, 800), (960, 700)], [(200, 1600), (100, 1300), (70, 900), (180, 520)],
                  [(540, 1600), (560, 1300), (680, 960), (880, 1080)]):
            kleezweig(b, p, rng, 92, .74, (20, 6))
        busch = [(L, 1190), (180, 1120), (330, 1180), (480, 1110), (640, 1180), (790, 1110), (R, 1200), (R, U), (L, U)]
        b.flaeche(spline(busch, 8, True), 1)
        for i in range(24):
            x, y = 80 + (i * 173) % 840, 1190 + (i * 97) % 340
            F = Figur(b, x, y, 54, (i * 47) % 360)
            for w in (-68, 68, 0):
                F.form(leg([(0, .02), (-.36, -.34), (-.38, -.8), (0, -1.16), (.38, -.8), (.36, -.34)], 0, 0, 1, w), 1, .06, farbe=0.)
                F.zug(leg([(0, -.14), (0, -.9)], 0, 0, 1, w), [.05, .02], 0., False)
        # Da ist noch jemand
        b.flaeche(spline([(330, 1370), (470, 1290), (620, 1370), (470, 1440)], 14, True), 1)
        for s in (-1, 1):
            b.flaeche(rund(474 + s * 54, 1366, 32, 40, 1.1), 0)
            b.flaeche(rund(474 + s * 54 + 5, 1370, 12, 30), 1)
    rahmen(b)
    laut(b, reihe("ガサ", (150, 230), (290, 330), 150, dreh=-10) + reihe("ガサ", (720, 210), (840, 320), 126, dreh=10), 1, 12)


@karte("07-kasu-2")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 700), .3, .0))
        for x, y, r in ((190, 250, 170), (300, 330, 140)):  # Sommerwolke
            wolke(Figur(b, 0, 0, 1), x, y, r, rng)
        for p in ([(100, 1600), (190, 1050), (420, 640), (760, 560)], [(300, 1600), (400, 1180), (640, 900), (900, 960)], [(60, 1600), (80, 1200), (220, 860), (470, 860)], [(520, 1600), (620, 1330), (800, 1200), (960, 1260)]):
            kleezweig(b, p, rng, 90, .62, (18, 5))
    rahmen(b)
    with b.innen(BILD):  # nur noch Staubwölkchen, eins kleiner als das andere
        for x, y, r in ((840, 1330, 46), (730, 1390, 70), (540, 1450, 104), (260, 1500, 140)):
            wolke(Figur(b, 0, 0, 1), x, y, r, rng)
    rahmen(b)
    bogen_laut(b, "ミーンミーン", [(420, 190), (610, 150), (770, 230), (850, 420)], 112, 1, 86)


# ---------------------------------------------------------------- August: Stille
def himmel(b, rng, n=70, unten=1000):
    b.flaeche(BILD, 1)
    for _ in range(n):
        x, y, r = rng.uniform(60, 916), rng.uniform(60, unten), rng.uniform(2, 6)
        b.flaeche(rund(x, y, r, 10), 0)


@karte("08-hikari")
def _(b, rng):
    with b.innen(BILD):
        himmel(b, rng)
        b.flaeche(rund(488, 590, 436, 140), Verlauf((488, 590), (488, 1026), .3, 1.4, True))
        b.flaeche(rund(488, 590, 370, 140), 0)
        for x, y, r in ((330, 430, 60), (620, 370, 84), (690, 560, 44), (300, 640, 40), (560, 520, 30), (420, 300, 30)):
            b.flaeche(rund(x, y, r, 40), .16)
        huegel(b, 1010, rng)
        b.strich([(x, 1010 + 150 * ((x - 488) / 560) ** 2) for x in np.linspace(40, 940, 40)], 6, 0.)
        for x, y, l, w in ((90, 1500, 640, 170), (180, 1580, 560, 210), (900, 1520, 700, -190), (800, 1600, 520, -170)):
            schilf(b, x, y, l, w, rng, 0.)
    figur(b, hase, 9, 1., wo=(500, 800, .8, 0))
    rahmen(b)


@karte("08-tane")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1000), .3, .0))
        tempo(b, rng, 172, 40, (1.5, 5))
        huegel(b, 1310, rng, 60)
    rahmen(b)
    figur(b, lambda F: gans(F, "fleissig", True), 10, wo=(690, 390, .64, 4))
    figur(b, lambda F: gans(F, "muede", True), 10, wo=(800, 1215, .56, 8))
    figur(b, lambda F: gans(F, "mutig", False), 11, wo=(520, 610, .92, 3))
    blase(b, 250, 1080, 108, 132, (478, 1176), 7)
    text(b, "待って！", 250, 1080, 50, 900)


@karte("08-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        tempo(b, rng, 178, 60, (2, 7))
        huegel(b, 960, rng, -40)
        for x, y, l, w in ((120, 1100, 640, 330), (300, 1060, 760, 380), (470, 1080, 560, 330), (620, 1100, 620, 300)):
            schilf(b, x, y, l, w, rng, 1., 1.3)
        for x, y, l, w in ((200, 1600, 480, 260), (560, 1600, 420, 260)):
            schilf(b, x, y, l, w, rng, 0., 1.1)
    rahmen(b)
    laut(b, [("ザ", 180, 260, 210, -10), ("ァ", 330, 330, 150, -8), ("ァ", 440, 280, 120, -6)], 1, 13)


@karte("08-kasu-2")
def _(b, rng):
    with b.innen(BILD):
        huegel(b, 1000, rng, 80)
        for x, y, l, w in ((760, 1130, 520, -150), (850, 1160, 420, -110)):
            schilf(b, x, y, l, w, rng, 1., 1.1)
        for x, y, l, w in ((170, 1600, 420, -120), (480, 1600, 360, 110)):
            schilf(b, x, y, l, w, rng, 0., 1.1)
    rahmen(b)
    laut(b, [("シ", 330, 300, 116, 0), ("|", 332, 440, 120, 0), ("ン", 330, 580, 112, 0)], 1, 6, .15)
    for i in range(3):
        b.flaeche(rund(334, 690 + i * 44, 9, 20), 1)


# ---------------------------------------------------------------- September: Trinkgelage
def kikustaude(b, x, y, r, rng, blaetter, unten=1640, spitz=False, bieg=0):
    b.strich(spline([(x + bieg, unten), (x + bieg * .4, (y + unten) / 2), (x, y)], 12), [28, 24, 20])
    for u, v, l, w in blaetter:
        chrysanthemenblatt(b, u, v, l, w)
    chrysantheme(b, x, y, r, 0, rng, spitz=spitz)


def kotobuki(b, x, y, g, dreh=0.):
    for z in KOTOBUKI:
        s = z[-1] == "/"
        b.flaeche(leg(_balken(z[:-1] if s else z, .11, s) - .5, x, y, g, dreh), 1)


@karte("09-tane")
def _(b, rng):
    m = (500, 900)
    with b.innen(BILD):
        fokus(b, rng, m, 430, 120, (3, 10), 1.3)
        for x, y, l, w in ((330, 420, 300, 120), (120, 520, 280, 170), (640, 330, 260, 70), (900, 470, 240, 150), (460, 200, 220, 60)):
            chrysanthemenblatt(b, x, y, l, w)
        chrysantheme(b, 220, 290, 230, 0, rng)
        chrysantheme(b, 760, 230, 190, 8, rng, spitz=True)
        chrysanthemenblatt(b, 80, 1560, 280, 40)
        chrysanthemenblatt(b, 900, 1560, 280, -40)
        b.flaeche(rund(500, 1352, 300, 50, .13), 1)
    rahmen(b)
    o = Blatt()
    F = Figur(o, 500, 900, .96, -5)
    arm(F, [(-330, 40), (-420, -40), (-400, -190)])
    arm(F, [(330, 40), (420, -40), (400, -190)])
    for s in (-1, 1):
        F.kreis(s * 400, -206, 36, 0, 8)
    sakeschale(F, kotobuki)
    b.lege(o, 12)
    for x, y, g, w in ((330, 610, 34, -20), (430, 560, 26, -8), (560, 590, 36, 10), (680, 620, 24, 26), (500, 500, 18, 0)):  # übergeschwappt
        tropfen(Figur(b, x, y, 1), 0, 0, g, w)
    blase(b, 800, 560, 100, 140, (640, 760), 7)
    text(b, "乾杯！", 800, 558, 62, 900)


@karte("09-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1500), .3, .02))
        kikustaude(b, 760, 1010, 200, rng, ((690, 1240, 280, -70), (820, 1260, 260, 70), (640, 1420, 260, 200)))
        kikustaude(b, 180, 1230, 210, rng, ((330, 1360, 270, 90), (90, 1460, 260, 210), (330, 1540, 240, 60)), spitz=True)
        chrysanthemenblatt(b, 820, 250, 240, 40)
        chrysanthemenblatt(b, 760, 300, 230, 130)
        chrysantheme(b, 830, 330, 140, 0, rng, spitz=True)
    rahmen(b)
    g = Band(b, [(390, 150), (440, 480), (380, 850), (450, 1270)], "blau").gesicht(.165)
    for s in (-1, 1):
        g.auge(s, **AUGE | {"h": 1.24, "blick": (.2, .12), "stern": True, "wimpern": 0})
    g.mund("offen", .88, .5)
    F = g.F  # ihm läuft das Wasser im Mund zusammen
    F.form([(.2, 1.02), (.3, 1.02), (.34, 1.34), (.25, 1.54), (.16, 1.34)], 0, .05)
    g.roete(.7, .78, 3, .24)
    laut(b, reihe("ゴクリ", (650, 480), (720, 760), 128, dreh=6), 1, 12)


@karte("09-kasu-1")
def _(b, rng):
    m = (500, 640)
    with b.innen(BILD):
        fokus(b, rng, m, 440, 150, (4, 14))
        kikustaude(b, *m, 370, rng, ((380, 1080, 400, -96), (590, 1130, 420, 84), (430, 1330, 360, -120), (560, 1360, 360, 110)), bieg=-30)
    rahmen(b)
    laut(b, [("パ", 180, 1290, 230, -8), ("ァ", 790, 1290, 160, 6), ("ッ", 860, 1430, 130, 8)], 1, 14)


@karte("09-kasu-2")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 1548), (0, 500), .4, -.05))
        for x, y, r in ((130, 300, 50), (240, 190, 32), (120, 520, 26), (860, 1130, 44), (780, 1240, 28), (880, 1290, 20)):
            b.flaeche(rund(x, y, r, 40), 0, rand=7)
        for x, y, l, w in ((560, 1150, 380, 96), (500, 1330, 380, -70), (610, 1420, 340, 110)):
            chrysanthemenblatt(b, x, y, l, w)
        p = spline([(560, 1640), (560, 1300), (680, 960), (560, 700)], 20)  # der Stiel gibt nach
        b.strich(p, [44, 40, 36, 32], 0.)
        b.strich(p, [30, 26, 24, 20])
        chrysanthemenblatt(b, 660, 960, 260, 60)
        chrysantheme(b, 420, 700, 330, -24, rng, platt=.82)
        kikustaude(b, 180, 1290, 170, rng, ((300, 1440, 240, 80),), spitz=True)
    rahmen(b)
    laut(b, [("ヒ", 640, 200, 170, -8), ("ッ", 770, 250, 110, 0), ("ク", 846, 370, 150, 10)], 1, 12)


# ---------------------------------------------------------------- Oktober: Abfuhr
@karte("10-tane")
def _(b, rng):
    with b.innen(BILD):
        for x, y, r, w, a in ((130, 160, 190, 200, "s"), (330, 100, 130, 150, "w"), (850, 130, 200, 170, "s"), (700, 90, 120, 200, .36), (110, 430, 130, 60, .36), (900, 370, 110, 100, "w")):
            ahornblatt(b, x, y, r, w, a)
    rahmen(b)
    o = Blatt()
    with o.innen([(L, -99), (R + 40, -99), (R + 40, 1000), (R, 1000), (R, U), (L, U)]):
        hirsch(Figur(o, -10, 130, 1., 0))
    b.lege(o, 11)
    with b.innen(BILD):
        for x, y, r, w, a in ((850, 1390, 230, -30, "s"), (640, 1520, 150, 20, "w"), (110, 1450, 200, 40, "s"), (330, 1540, 130, -10, .36), (880, 1130, 130, 20, .36)):
            ahornblatt(b, x, y, r, w, a)
    rahmen(b)
    for i in range(3):  # mit Schwung weggedreht
        b.strich([pol(330 + i * 26, a, 470, 760) for a in range(-38 + i * 6, 12, 6)], [2, 12 - i * 3, 2])
    laut(b, [("プ", 640, 980, 190, -6), ("イ", 770, 1010, 160, 4), ("ッ", 866, 1040, 100, 8)], 1, 13)


@karte("10-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        for i in range(60):  # 縦線: So schwer ums Herz wird es einem nur im Manga
            x = 56 + i * 14.8
            b.strich([(x, 52), (x, 260 + 420 * abs(math.sin(i * 1.7)) * (.5 + .5 * abs(i - 30) / 30))], [6, 4, 1])
        for x, y, r, w, a in ((180, 1000, 210, -20, "s"), (820, 860, 200, 30, "s"), (170, 1370, 230, 150, "w"), (820, 1330, 250, -40, "s"), (600, 1500, 150, 80, .36), (400, 1500, 170, 10, "s"), (850, 580, 130, 200, .36), (120, 680, 120, 60, "w")):
            ahornblatt(b, x, y, r, w, a)
    rahmen(b)
    g = Band(b, [(500, 200), (440, 500), (530, 880), (470, 1300)], "blau").gesicht(.17)
    for s in (-1, 1):
        g.auge(s, **AUGE | {"nass": True, "wimpern": 1, "blick": (0, -.04), "ton": .1})
        g.braue(s, x=.5, y=-.8, b=.66, neig=-.2, dick=.1, wuchs=.02)
    g.mund("wellig", .98, .5)
    laut(b, [("ガ", 176, 250, 210, -8), ("|", 184, 440, 190, 4), ("ン", 820, 310, 200, 8)], 1, 13)


def windkringel(b, p, dick=12, farbe=1.):
    b.strich(spline(p, 24), [2, dick, dick * .8, 2], farbe)


@karte("10-kasu-1")
def _(b, rng):
    with b.innen(BILD):  # kalter Wind, wie immer, wenn ein Witz nicht ankommt
        for x, y, r, f in ((600, 800, 150, 11), (420, 1130, 100, 9)):  # die Böe rollt sich am Ende ein
            windkringel(b, [(-40, y - r + 40), (x - 1.6 * r, y - r + 6)] + [pol(r * (1 - i * .058), -90 + i * 45, x, y) for i in range(13)], f)
        windkringel(b, [(-20, 740), (180, 716), (400, 740)], 8)
        windkringel(b, [(80, 800), (240, 786), (410, 800)], 6)
        windkringel(b, [(560, 1080), (760, 1050), (960, 1090)], 7)
        for x, y, r, w, a, s in ((250, 330, 260, -30, "s", 1.), (700, 270, 220, 40, "w", 1.), (200, 930, 160, 70, .36, 1.), (790, 1080, 200, 160, "s", 1.), (330, 1290, 270, -160, "w", 1.), (760, 1400, 180, 20, .36, 1.)):
            ahornblatt(b, x, y, r, w, a, True, s)
    rahmen(b)
    laut(b, [("ヒ", 440, 520, 170, -10), ("ュ", 560, 560, 116, -4), ("ー", 700, 545, 170, -8)], 1, 12)


@karte("10-kasu-2")
def _(b, rng):
    oben, unten = schraeg(700, 860)
    with b.innen(oben):
        b.flaeche(oben, 1)
        for x, y, r, w, a in ((220, 260, 210, 20, "w"), (560, 420, 250, -26, "w"), (850, 240, 170, 60, .3), (850, 700, 140, 10, "w"), (130, 590, 120, 100, .3)):
            ahornblatt(b, x, y, r, w, a)
    with b.innen(unten):
        b.flaeche(unten, Verlauf((0, 760), (0, 1400), .0, .3))
        for i in range(26):  # ein Haufen Laub
            x = 90 + (i * 331) % 800
            y = 1560 - (i % 5) * 52 - 130 * math.exp(-((x - 488) / 260) ** 2)
            ahornblatt(b, x, y, 120 + (i * 13) % 60, (i * 83) % 360, ("s", "w", "s", .36)[i % 4], False)
        ahornblatt(b, 660, 1050, 130, 24, "s")
        b.strich(spline([(500, 900), (590, 930), (560, 980), (640, 990)], 12), [2, 8, 2])
    rahmen(b, oben, unten)
    laut(b, [("カ", 180, 950, 136, -6), ("サ", 320, 990, 122, 4)], 1, 11)
    for i in range(3):
        b.flaeche(rund(416 + i * 36, 1046, 10, 20), 1)


# ---------------------------------------------------------------- November: Gruselnacht
@karte("11-hikari")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1500), .5, .04))
        for x, l, w in ((90, 1050, 60), (200, 760, 50), (330, 560, 40), (800, 620, 40), (900, 1000, 40)):
            weidenrute(b, x, 30, l, w, rng, 42, 1., 4)
        regen(b, rng, 104, 150, 0., (3, 6))
        regen(b, rng, 104, 90)
        b.flaeche([(L, 1440), (300, 1400), (700, 1420), (R, 1380), (R, U), (L, U)], 1)
    rahmen(b)
    o = Blatt()
    F = Figur(o, 410, 830, .93, 0)
    dichterfrosch(F, lambda: (F.zug([(268, 420), (268, -500)], [26, 24]), F.zug([(263, 400), (263, -500)], [5, 5], 0.), schirm(Figur(o, 540, 380, 1.0, 5))))
    b.lege(o, 11)
    figur(b, frosch, 9, wo=(778, 1306, .54, -12))
    rahmen(b)
    laut(b, reihe("ピョン", (730, 960), (880, 1060), 104, dreh=8), 1, 11)


@karte("11-tane")
def _(b, rng):
    with b.innen(BILD):
        tempo(b, rng, 130, 80, (2, 8))
        for x, l, w in ((110, 900, -170), (240, 640, -150), (370, 480, -130)):
            weidenrute(b, x + 60, 30, l, w, rng, 46, 1., 5)
        for x, l, w in ((820, 1480, -190), (930, 1300, -170), (700, 420, -120), (980, 900, -150)):
            weidenrute(b, x + 60, 30, l, w, rng, 46, 1., 5)
    rahmen(b)
    figur(b, schwalbe, 12, wo=(470, 880, 1.06, -6))
    laut(b, [("ビ", 180, 610, 200, -10), ("ュ", 260, 770, 140, -8), ("ッ", 190, 900, 130, -10)], 1, 13)


@karte("11-tanzaku")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1500), .55, .08))
        for x, l, w in ((80, 1300, 40), (190, 980, 40), (300, 640, 30), (760, 760, 40), (860, 1360, 30), (960, 1050, 0)):
            weidenrute(b, x, 30, l, w, rng, 48, 1., 5)
        regen(b, rng, 100, 170, 0., (3, 6))
        regen(b, rng, 100, 80)
    rahmen(b)
    # zittert am ganzen Leib: der Umriss doppelt
    t = np.linspace(0, 1, 26)
    p = [(490 + 14 * math.sin(a * 26) + 30 * math.sin(a * 5), 190 + 1110 * a) for a in t]
    band_ = Band(b, p, "rot", 300)
    for s in (-1, 1):
        for d in (22, 40):
            q = [band_.ort(s * (.5 + d / 300), a) for a in np.linspace(.03 + d * .002, .97 - d * .004, 60)]
            for i in range(0, 60, 10):
                b.strich(q[i:i + 7], [1, 7 if d == 22 else 5, 1])
    g = band_.gesicht(.17)
    for s in (-1, 1):
        g.auge(s, **AUGE | {"nass": True, "wimpern": 1, "pupille": .6, "ton": .05, "blick": (.04, -.1)})
        g.braue(s, x=.5, y=-.8, b=.6, neig=-.2, dick=.1, wuchs=.03)
    g.mund("wellig", .98, .6)
    laut(b, reihe("ブル", (740, 880), (850, 960), 122, dreh=6) + reihe("ブル", (140, 1190), (240, 1270), 104, dreh=-8), 1, 11)


@karte("11-kasu")
def _(b, rng):
    def zacke(p, dick, farbe=0.):
        b.strich(p, [dick, dick * .8, dick * .5, 3], farbe)
    with b.innen(BILD):
        b.flaeche(BILD, 1)
        for i in range(13):  # die Wolke aus hellen Bögen
            x, y, r = 60 + (i * 167) % 860, 90 + (i * 71) % 130, 90 + (i * 31) % 70
            b.strich([pol(r, a, x, y) for a in range(20 + i * 9, 170 + i * 9, 10)], [1, 5, 1], 0.)
        blitz = [(700, 640), (560, 900), (680, 890), (470, 1200), (600, 1190), (330, 1560)]
        b.flaeche([(760, 620), (600, 860), (740, 850), (520, 1150), (670, 1140), (330, 1580), (450, 1230), (330, 1250), (520, 930), (400, 940), (560, 620)], 0)
        for p in ([(560, 930), (770, 1040), (740, 1150), (900, 1260)], [(480, 1200), (240, 1240), (250, 1330), (90, 1400)], [(410, 950), (250, 1000), (200, 960), (70, 1040)]):
            zacke(p, 17)
        regen(b, rng, 100, 110, 0., (2, 5))
        donner(Figur(b, 488, 330, 1.08, 0), rng)
    trommel(Figur(b, 250, 1390, .86, 0))
    figur(b, klaue, 8, 1., wo=(690, 1330, .86, 0), bis=0)
    rahmen(b)
    laut(b, [("ゴ", 170, 880, 190, -10), ("ロ", 260, 1050, 130, -6), ("ゴ", 820, 880, 170, 8), ("ロ", 850, 1040, 120, 10)], 0, 0)


# ---------------------------------------------------------------- Dezember: Heldensage, letztes Kapitel
def paulownie(b, x, y, r, bluete=600, g=80, seiten=True):
    if seiten:
        kiribluete(b, x - r * .72, y - r * .2, bluete * .68, g * .8, 4, -13)
        kiribluete(b, x + r * .72, y - r * .2, bluete * .68, g * .8, 4, 13)
    kiribluete(b, x, y - r * .2, bluete, g, 5)
    kiriblatt(b, x - r * .92, y + r * .14, r * .92, 26)
    kiriblatt(b, x + r * .92, y + r * .14, r * .92, -26, True)
    kiriblatt(b, x, y + r * .3, r)


@karte("12-hikari")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, 1)
        b.flaeche(blitzkranz(488, 780, 480, rng, 80, .12, 1.52), 0)
        b.flaeche(rund(488, 560, 330, 100), Verlauf((488, 560), (488, 890), .5, .0, True))
    rahmen(b)
    figur(b, phoenix, 11, wo=(-8, -30, 1., 0), bis=1300)
    with b.innen(BILD):
        for x, w in ((120, -4), (856, 4)):
            kiribluete(b, x, 1400, 330, 58, 4, w)
        for x, w, sp in ((110, 24, False), (866, -24, True)):
            kiriblatt(b, x, 1450, 230, w, sp)
        for x, w, sp in ((330, 10, False), (646, -10, True)):
            kiriblatt(b, x, 1550, 170, w, sp)
    rahmen_unten(b, 1300)
    laut(b, [("ゴ", 150, 180, 180, -10), ("ォ", 170, 326, 120, -6), ("ォ", 146, 436, 104, 0)], 1, 13)


@karte("12-kasu-1")
def _(b, rng):
    with b.innen(BILD):
        b.flaeche(BILD, Verlauf((0, 60), (0, 1300), .5, .1))
        figur(b, lambda F: paulownie(F.b, 488, 1130, 360, 700, 92), 10)
        for x, y, br in ((488, 1056, 250), (190, 1080, 190), (786, 1080, 190)):  # Schnee auf den Blättern
            p = [(x - br, y + 34), (x - br * .6, y - 16), (x - br * .15, y - 8), (x, y + 14), (x + br * .15, y - 8), (x + br * .6, y - 16), (x + br, y + 34), (x + br * .55, y + 40), (x + br * .2, y + 62), (x, y + 46), (x - br * .24, y + 66), (x - br * .55, y + 38)]
            b.flaeche(spline(p, 8, True), 0, rand=7)
        schnee(b, rng, 90)
    rahmen(b)
    laut(b, reihe("シン", (150, 200), (190, 340), 126, dreh=-6) + reihe("シン", (800, 330), (840, 450), 104, dreh=6), 1, 11)


@karte("12-kasu-2")
def _(b, rng):
    oben, unten = schraeg(560, 440)
    with b.innen(oben):
        b.flaeche(oben, 1)
        F = Figur(b, 0, 0, 1)  # eine Feder des Phönix fällt, sie glüht noch
        b.flaeche(blitzkranz(470, 270, 190, rng, 46, .3, .8), 0)
        schweiffeder(F, [(250, 170), (400, 230), (540, 250), (680, 340)], 62)
        for x, y, r in ((160, 330, 30), (800, 180, 44), (740, 440, 26), (300, 440, 22)):
            funkeln(b, x, y, r, 0)
    with b.innen(unten):
        fokus(b, rng, (488, 400), 520, 90, (3, 9), 1.6)
        paulownie(b, 488, 1210, 340, 600, 84)
    rahmen(b, oben, unten)
    laut(b, [("ポ", 770, 600, 150, -4), ("ッ", 870, 650, 100, 4)], 1, 11)


@karte("12-kasu-3")
def _(b, rng):
    with b.innen(BILD):  # Kreisblende: So hören Geschichten auf
        b.flaeche(BILD, 1)
        m, r = (488, 800), 420
        b.flaeche(rund(*m, r + 26, 140), 0)
        b.flaeche(rund(*m, r + 14, 140), 1)
        b.flaeche(rund(*m, r, 140), 0)
        with b.innen(rund(*m, r, 140)):
            b.flaeche(rund(*m, r, 140), Verlauf((0, 380), (0, 1200), .24, .0))
            paulownie(b, 488, 960, 236, 470, 64)
    rahmen(b)
    b.flaeche([(706, 1300), (880, 1300), (880, 1474), (706, 1474)], 0)
    b.umriss([(718, 1312), (868, 1312), (868, 1462), (718, 1462)], 6)
    text(b, "完", 793, 1384, 118, 900)


# ---------------------------------------------------------------- Rückseite
#  花札 als Titelschrift: Punkte im Feld von 0 bis 1 wie bei KANA
HANA = [[(.0, .19), (1, .13)], [(.27, .0), (.31, .34)], [(.74, -.03), (.66, .32)], [(.36, .36), (.24, .62), (.0, .82), "/"], [(.2, .62), (.21, 1.02)], [(.92, .4), (.6, .62), (.42, .7), "/"], [(.56, .36), (.56, .84), (.66, .95), (.98, .94), (1.0, .76)]]
FUDA = [[(.0, .28), (.56, .22)], [(.29, .0), (.3, 1.04)], [(.27, .3), (.16, .58), (-.04, .8), "/"], [(.34, .38), (.56, .66)], [(.68, .02), (.68, .82), (.78, .94), (1.04, .93), (1.06, .72)]]


def schriftzug(b, zuege, x, y, g, dreh=0., dick=.15, breit=1.):
    """Titelschrift eines Actionmangas: weiß, dicke schwarze Kontur, darum noch eine weiße, der Schlagschatten geht in Tempolinien über"""
    teile = []
    for z in zuege:
        s = z[-1] == "/"
        teile.append(leg((_balken(z[:-1] if s else z, dick, s) - .5) * [breit, 1], x, y, g, dreh))
    zu = [np.concatenate([p, p[:1]]) for p in teile]
    for dx in range(0, 34, 3):  # Block nach rechts unten
        for p in zu:
            b.strich(p + [dx, dx * 1.1], 44)
            b.flaeche(p + [dx, dx * 1.1], 1)
    for p in zu:
        b.strich(p, 44)
    for p in teile:
        b.flaeche(p, 0)
    y0, y1 = y - g * .5, y + g * .5
    for p in teile:  # unten läuft Raster hinein, wie Farbe
        b.flaeche(p, Verlauf((0, y0 + g * .35), (0, y1 + g * .1), -.1, .75))


def rueckseite(b, rng):
    b.flaeche([(0, 0), (W, 0), (W, H), (0, H)], 0)
    with b.innen(BILD):
        b.flaeche(BILD, 1)
        fokus(b, rng, (488, 800), 520, 230, (5, 18), 1.42, 0.)
        b.flaeche(blitzkranz(488, 800, 420, rng, 64, .2, 1.5), 0)
        fokus(b, rng, (488, 800), 330, 90, (3, 9), 1.7)
        for x, y, r, w in ((150, 190, 118, 10), (836, 1420, 118, 46)):
            kirschbluete(b, x, y, r, w)
        for x, y, r, w in ((290, 120, 34, 40), (110, 350, 30, 100), (700, 1490, 34, 200), (872, 1250, 30, 300), (840, 160, 34, 10), (130, 1440, 34, 80)):
            kirschblatt(b, x, y, r, w)
    rahmen(b)
    schriftzug(b, HANA, 462, 470, 530, -7, .15, 1.12)
    schriftzug(b, FUDA, 474, 1094, 530, -7, .15, 1.06)
    for x, y, r in ((790, 260, 70), (180, 1370, 58)):
        funkeln(b, x, y, r, 0, 7)


def male(k):
    b = Blatt(0)
    (rueckseite if k == "rueckseite" else KARTE[k])(b, np.random.default_rng(zlib.crc32(k.encode())))
    return b.drucke()


QUELLEN = """Kartendesign „Manga“: 48 WebP-Dateien (dazu klein/) und rueckseite.webp, zwölf kleine Bildergeschichten in Tusche und Rasterfolie

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/manga.py; in den Sprechblasen steht die Schrift Noto Sans CJK (SIL Open Font License 1.1)
"""

if __name__ == "__main__":
    if sys.argv[1:]:
        ziel = pathlib.Path(sys.argv[1])
        ziel.mkdir(parents=True, exist_ok=True)
        probebogen(male, [int(a) for a in sys.argv[2:]] or list(range(1, 13)), ziel / "manga.png")
        male("rueckseite").save(ziel / "rueckseite.png")
    else:
        schreibe("manga", male, QUELLEN, verlustfrei=True)
        male("rueckseite").resize((488, 800), Image.LANCZOS).save(VENDOR / "cards-manga" / "rueckseite.webp", "WEBP", lossless=True, quality=80, method=6)
