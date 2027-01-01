"""Kartendesign „Aquarell“: auf weißem Papier ein einziges Motiv, groß und mit viel Wasser gemalt.

    python tools/kartendesigns/aquarell.py                 schreibt vendor/cards-aquarell
    python tools/kartendesigns/aquarell.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Die Farben laufen nass ineinander und trocknen am Rand dunkler auf, dahinter steht höchstens ein blasser Fleck in der Farbe des Monats, dazu Spritzer
und dünne Striche vom Bleistift. Die Bänder sind ein einziger Zug mit dem Flachpinsel. Wie Wasserfarbe sich verhält, rechnet wasser.py.
Gemalt wird von vorn nach hinten: Was fertig ist, deckt krepp() ab, denn Wasserfarbe deckt nicht, und zwei Lagen übereinander würden trüb.
Alles ist für dieses Deck gezeichnet, ohne Vorlage. Braucht numpy, scipy und pillow.
"""
from schreiben import SPRUCH, striche
from wasser import *
from werkstoff import aufruf

ZINNOBER, KARMIN, ORANGE, OCKER, GELB = "#dc3a22", "#c2264a", "#ee8a35", "#dba23c", "#f4cf45"
SIENA, UMBRA, SEPIA, INDIGO, PAYNE = "#b5602f", "#7d5a3c", "#4a342a", "#34476f", "#46536a"
ULTRA, COELIN, TUERKIS, SAFT, OLIV, TANNE = "#5f7fc4", "#8dbbe0", "#6fb3b0", "#8fae45", "#77803a", "#3d6b50"
ROSE, MAGENTA, VIOLETT, SCHATTEN = "#ec8fb4", "#d6487f", "#8a6ab0", "#a9b6d2"
SCHWARZ = "#23242c"
GRUEN = [(SAFT, 1), (TANNE, .8), ("#a9b84e", .6)]


# ---------------------------------------------------------------- Handgriffe
def innen(p, x, y):
    a, d = p, np.roll(p, -1, 0)
    g = (a[:, 1] <= y) != (d[:, 1] <= y)
    return np.sum(a[g, 0] + (y - a[g, 1]) / (d[g, 1] - a[g, 1]) * (d[g, 0] - a[g, 0]) < x) % 2 == 1


def haare(B, form, richtung, n, laeng, b=3, farbe=None, dichte=.7, streu=8, wo=None):
    """Feine Striche im Strich des Fells, in Tinte oder mit dem spitzen Pinsel"""
    r = B.r
    P = np.array(richtung, float); v = np.stack([np.cos(np.radians(P[:, 2])), np.sin(np.radians(P[:, 2]))], 1)
    lo, hi = form.min(0), form.max(0); i = 0
    while i < n:
        x, y = r.uniform(lo[0], hi[0]), r.uniform(lo[1], hi[1])
        if not innen(form, x, y) or (wo and r.random() > wo(x, y)):
            i += .2
            continue
        i += 1
        g = 1 / ((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2 + 400); d = (v * g[:, None]).sum(0)
        w = math.degrees(math.atan2(d[1], d[0])) + r.normal(0, streu); L = r.uniform(*laeng)
        q = [(x, y), pol(L * .5, w, x, y), pol(L, w + r.normal(6, 6), x, y)]
        if farbe is None:
            B.feder(q, b * r.uniform(.6, 1.2), (1, .8, .25), .4)
        else:
            f = farbe if isinstance(farbe, str) else farbe[r.integers(len(farbe))]
            B.lavur(rohr(spline(q, 5), (b * .25, b, b * .8, b * .15)), f, dichte * r.uniform(.6, 1.2), franse=.15, rand=.2, hart=.8)


def borsten(B, p, n, L, w0, w1, farben, b=8, dichte=1., ueber=10):
    """Mähne: Pinselstriche, die aus der Linie p herauswachsen; w0, w1: Richtung am Anfang und Ende"""
    c = spline(p, 30); r = B.r
    for i in range(n):
        u = (i + r.uniform(0, 1)) / n
        q = c[int(u * (len(c) - 1))] + r.normal(0, 4, 2); w = w0 + (w1 - w0) * u + r.normal(0, 7)
        l = (L[0] + (L[1] - L[0]) * u) * r.uniform(.6, 1.15)
        a = np.array(pol(-ueber, w, *q))
        B.lavur(rohr(spline([a, pol(l * .5, w + 5, *q), pol(l, w - 6, *q)], 6), (b * .3, b * r.uniform(.8, 1.15), b * .6, 1)), farben[r.integers(len(farben))], dichte * r.uniform(.6, 1.15), franse=.3, rand=.4)


def nadelbusch(B, x, y, R, w0, weit, n, farben=(TANNE, "#57845a", "#2f5560", OLIV), b=5, dichte=.95):
    r = B.r
    for i in range(n):
        w = w0 + weit * ((i + r.uniform(0, 1)) / n - .5); L = R * r.uniform(.72, 1.1)
        B.lavur(rohr(spline([(x, y), pol(L * .5, w + 3, x, y), pol(L, w - 3, x, y)], 6), (b * .6, b, b * .25)), farben[r.integers(len(farben))], dichte * r.uniform(.5, 1.2), franse=.2, rand=.35, hart=.9)



def sp(p, n=10):
    return spline(p, n, True)


def fleck(B, x, y, rx, ry, farben, d=.55, tr=(), verloren=.75, n=11, unruh=.085):
    """Blasser, nasser Fleck hinter dem Motiv"""
    r = B.r; w0 = r.uniform(0, 40)
    p = [pol(1 + r.normal(0, unruh), w0 + 360 * i / n) for i in range(n)]
    B.lavur(sp(np.array(p) * [rx, ry] + [x, y], 12), [(f, 1) for f in farben], d, [(x + a * rx, y + b * ry, .38 * min(rx, ry), f, 1) for a, b, f in tr], verloren=verloren, blueten=3, rand=.35, wolke=.4)


def mit_adern(B, adern, b, male):
    """Dünne Linien mit Rubbelkrepp aussparen, nur für das, was male() malt"""
    alt = B.frei.copy(); B.krepp([rohr(spline(a, 8) if len(a) > 2 else np.array(a, float), (b, b * .8, b * .35)) for a in adern]); male(); B.frei = alt


def band(B, x, farben, monat=0, y0=250, y1=1350, b=196, neig=0.):
    """Ein Zug mit dem Flachpinsel; im Januar, Februar und März steht darauf ein Gruß in Tusche"""
    r = B.r
    p = [(x, y0), (x + neig * .4 - 6, (y0 + y1) / 2), (x + neig, y1)]
    f, u = B.strichfeld(p, (b * .97, b, b * .99, b * .97), .20)
    B.lavur(u, farben[:2], 1.06, [(x - 30, y0 + 170, 120, farben[2][0], .9), (x + neig + 30, y1 - 300, 130, farben[1][0], 1.1), (x + 20, (y0 + y1) / 2, 110, farben[2][0], .6)], feld=f, rand=.7, wolke=.34, franse=1.2)
    B.krepp(u)
    B.spritzer(x + neig, y1 + 40, 9, 70, [f[0] for f in farben], 8)
    if monat in SPRUCH:
        t = SPRUCH[monat]; h = (y1 - y0 - 230) / len(t)
        for i, z in enumerate(t):
            y = y0 + 60 + h * (i + .5)
            for s in striche(z, x + neig * (y - y0) / (y1 - y0), y, min(b * .74, h * .92), r.normal(0, 2)):
                B.feder(s, 17, (.9, 1.1, .85, .95, .45), .5)


ROTBAND = [(ZINNOBER, 1), (KARMIN, .8), ("#ee6a3c", 1)]
BLAUBAND = [("#4a6fc0", 1), (INDIGO, .8), ("#6fb0dc", 1)]


# ---------------------------------------------------------------- Pflanzen. Alle geben ihre Umrisse zurück, zum Abdecken
def ast(B, p, breiten, farben=((UMBRA, 1), (SEPIA, .9), ("#8a6a5a", .5)), trocken=.32):
    B.pinsel(p, breiten, list(farben), .95, trocken=trocken, rand=.6, franse=1.1)
    q = spline(p, 16); n = senkrecht(q); m = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(breiten)), breiten)
    u = q + n * m[:, None] * .24 * np.sign(n[:, 1:2] + 1e-6)
    B.lavur(rohr(u, np.array(breiten) * .42), [(SEPIA, 1), (INDIGO, .5)], .62, franse=1., rand=.4, verloren=.3)


def aeste(B, liste, vorn=True):
    """Erst der dicke Ast, dann die Zweige, die aus ihm wachsen; vorn: was danach kommt, liegt dahinter"""
    alt = B.frei.copy()
    for p, b in liste:
        ast(B, p, b); B.krepp(rohr(spline(p, 16), np.array(b) * .88))
    if not vorn:
        B.frei = alt


def blatt(B, x, y, L, w, b=.40, farben=GRUEN, d=.85, bieg=.10, adern=True):
    """Blatt aus zwei Hälften, dazwischen bleibt die Mittelrippe weiß"""
    r = B.r; t = np.linspace(0, 1, 18); m = np.stack([t * L, bieg * L * np.sin(math.pi * t)], 1); k = b * L * .5 * np.sin(math.pi * t ** .82) ** .9
    aus = []
    for s in (-1, 1):
        q = np.concatenate([m + [0, s * 1.8], (m + np.stack([0 * t, s * (1.8 + k)], 1))[::-1]]); f = leg(q, x, y, 1, w)
        B.lavur(f, farben, d * (r.uniform(.60, .85) if s < 0 else r.uniform(.9, 1.15)), [(*leg(np.array([[L * .2, 0]]), x, y, 1, w)[0], L * .3, farben[min(1, len(farben) - 1)][0], 1.1)], rand=.8, franse=.7, wolke=.4); aus.append(f)
    return aus


def nadeln(B, x, y, R, w0, weit=150, n=30, b=5.5):
    nadelbusch(B, x, y, R, w0, weit, n, b=b); B.lavur(rund(x, y, 10, 14), [(SIENA, 1), (UMBRA, 1)], .9, franse=.5)


def zapfen(B, x, y, g=1., w=0.):
    f = lambda p: leg(np.array(p, float), x, y, g, w)
    k = f(sp([(-34, -50), (0, -62), (34, -50), (52, 0), (34, 56), (0, 76), (-34, 56), (-52, 0)]))
    B.lavur(k, [(SIENA, 1), (UMBRA, 1)], .95, [(*f([(16, 20)])[0], 36 * g, SEPIA, 1.1)], rand=.8)
    for j, yy in enumerate((-34, -8, 20, 46)):
        m = (30, 46, 44, 28)[j]
        for xx in np.linspace(-m, m, 4)[:-1]:
            B.feder(f([(xx, yy - 6), (xx + m / 3, yy + 12), (xx + m * 2 / 3, yy - 6)]), 3.6 * g, zitter=.5, ton=.8)
    return [k]


def pflaume(B, x, y, R, w0=None, kipp=1., dreh=0.):
    """Rote Pflaumenblüte: fünf runde Blätter, nass, mit gelben Staubfäden"""
    r = B.r; w0 = r.uniform(0, 72) if w0 is None else w0; aus = []
    f = lambda p: leg(np.asarray(p, float) * [1, kipp], x, y, 1, dreh)
    for i in range(5):
        m = pol(R * .55, w0 + 72 * i); q = f(sp(rund(0, 0, R * .49, 9) * (1 + r.normal(0, .045, (9, 1))) + m, 6))
        B.lavur(q, [(ZINNOBER, 1), (KARMIN, 1), ("#e8664e", .6)], r.uniform(.78, 1.12), [(x, y, R * .42, "#8e1733", 1.15)], rand=.8, franse=.8, wolke=.4); aus.append(q)
    for i in range(15):
        a = w0 + 24 * i + r.normal(0, 5); L = R * r.uniform(.30, .58); e = f([pol(L, a)])[0]
        B.deckweiss(rohr(np.array([f([pol(R * .06, a)])[0], e]), (2.6, 2)), .85, "#f6dc92"); B.deckweiss(rund(*e, R * .045 + 1.6, 10), 1, "#f2bf35")
    B.lavur(rund(x, y, R * .09, 10), SAFT, 1.1)
    return aus


def knospe(B, x, y, R=22, w=0., farben=((ZINNOBER, 1), (KARMIN, 1))):
    q = leg(sp([(-R, 0), (-R * .3, -R * .85), (R * .7, -R * .6), (R * 1.15, 0), (R * .7, R * .6), (-R * .3, R * .85)], 6), x, y, 1, w)
    B.lavur(q, list(farben), 1.0, rand=.8, franse=.5); B.pinsel([pol(R * 1.3, w + 180, x, y), (x, y)], (R * .5, R * .9), [(UMBRA, 1), (OLIV, .6)], .8, franse=.4)
    return [q]


def kirsche(B, x, y, R, w0=None, kipp=1., dreh=0.):
    """Kirschblüte: fünf blasse Blätter mit Kerbe, innen satter"""
    r = B.r; w0 = r.uniform(0, 72) if w0 is None else w0; aus = []
    f = lambda p: leg(np.asarray(p, float) * [1, kipp], x, y, 1, dreh)
    for i in range(5):
        q = f(leg(sp(np.array([(.05, 0), (.30, -.25), (.66, -.37), (.95, -.25), (.97, -.10), (.87, 0), (.97, .10), (.95, .25), (.66, .37), (.30, .25)]) * R * (1 + r.normal(0, .03, (10, 1))), 6), 0, 0, 1, w0 + 72 * i))
        B.lavur(q, [("#f5b3c9", 1), (ROSE, .7), ("#f9d3d6", .8)], r.uniform(.66, .95), [(x, y, R * .40, MAGENTA, 1.1)], rand=1.1, franse=.7, wolke=.42); aus.append(q)
    for i in range(12):
        a = w0 + 30 * i + r.normal(0, 6); L = R * r.uniform(.28, .50); e = f([pol(L, a)])[0]
        B.lavur(rohr(np.array([(x, y), e]), (2.6, 1.8)), KARMIN, .8, franse=.1, rand=.1); B.lavur(rund(*e, R * .035 + 1.6, 9), "#a8641e", 1.1, franse=.1)
    return aus


def traube(B, x, y, L, b, neig=0.):
    """Hängende Blütentraube der Glyzinie"""
    B.pinsel([(x, y - 30), (x + neig * .2, y + L * .5), (x + neig, y + L * .98)], (5, 4, 2), OLIV, .5, franse=.3)
    r = B.r; lagen = [[], [], []]; n = int(L / 20)
    for i in range(n):
        t = i / (n - 1); k = b * (1 - t ** 1.7) * min(1, .6 + t * 3); yy = y + L * t; xx = x + neig * t * t
        for j in range(max(1, round(k / 9.5))):
            px = xx + r.uniform(-k, k); g = (24 - 13 * t) * r.uniform(.8, 1.2)
            lagen[r.choice(3, p=(.42, .36, .22))].append(leg(sp(rund(0, 0, g, 7) * [1, .74] * (1 + r.normal(0, .12, (7, 1))), 5), px, yy + r.normal(0, 7), 1, r.uniform(-50, 50)))
    for q, farben, d in zip(lagen, ([("#c9b2e6", 1), (ROSE, .3), ("#a9b4e8", .7)], [(VIOLETT, 1), ("#9c86cf", 1)], [("#5b4a9c", 1), (INDIGO, .6), (MAGENTA, .3)]), (.72, .78, .85)):
        if q:
            B.lavur(q, farben, d, [(x + r.normal(0, b * .5), y + L * u, b * .8, c, 1) for u, c in ((.15, "#d9c4ee"), (.55, ULTRA), (.85, MAGENTA))], rand=.8, franse=.6, wolke=.4)


def fieder(B, x, y, L, w, n=5, farben=((SAFT, 1), ("#b5c65a", 1), (OCKER, .3)), d=.75):
    """Gefiedertes Blatt"""
    c = spline([(x, y), pol(L * .55, w - 7, x, y), pol(L, w + 5, x, y)], 12); B.lavur(rohr(c, (5, 3.5, 2)), OLIV, .9, franse=.3)
    for i in range(n):
        j = int((.25 + .68 * i / n) * (len(c) - 1))
        for s in (-1, 1):
            blatt(B, *c[j], L * (.40 - .03 * i), w + s * (62 - 4 * i), .40, list(farben), d)
    blatt(B, *c[-1], L * .36, w + 5, .42, list(farben), d)


def halm(B, p, b, farben=((SAFT, 1), (TANNE, 1), (TUERKIS, .4)), d=.9):
    B.pinsel(p, (b * .5, b, b * .9, b * .55, 2), list(farben), d, [(p[0][0], p[0][1] - 60, b * 2.4, TANNE, 1.1)], rand=.7, franse=.9, wolke=.45)


def iris(B, x, y, g=1., w=0., stiel=None):
    """Schwertlilie: erst das Blatt ganz vorn, dann die dahinter"""
    r = B.r; f = lambda p: leg(np.array(p, float), x, y, g, w); aus = []
    def teil(p, farben, d, tr, adern=()):
        q = f(sp(p)); B.lavur(q, farben, d, [(*f([a])[0], R * g, c, m) for a, R, c, m in tr], rand=.8, wolke=.45, franse=.9)
        for a in adern:
            B.lavur(rohr(spline(f(a), 8), (3.4 * g, 2.6 * g, 1)), INDIGO, .7, franse=.2, rand=.1)
        B.krepp(q); aus.append(q)
    tief = [(VIOLETT, 1), ("#5a63b8", 1), (INDIGO, .5)]; hell = [("#a796d8", 1), ("#9ab4e6", .8), (VIOLETT, .6)]
    teil([(-24, 8), (-74, 70), (-88, 150), (-52, 222), (0, 246), (46, 226), (90, 152), (76, 70), (24, 8)], tief, 1.0, [((0, 34), 40, GELB, 1.15), ((-10, 200), 60, "#6f7fd0", 1)], [[(s * 12, 74), (s * 30, 130), (s * (30 + k), 190)] for s in (-1, 1) for k in (-16, 14)])
    for s in (-1, 1):
        teil([(s * 20, 4), (s * 96, -30), (s * 190, 8), (s * 246, 96), (s * 232, 176), (s * 176, 196), (s * 124, 142), (s * 66, 68)], tief, r.uniform(.85, 1.05), [((s * 58, 20), 34, GELB, 1.1), ((s * 206, 150), 54, "#7c6fd0", 1)], [[(s * 90, 20), (s * 140, 44), (s * 180, 110)], [(s * 92, 2), (s * 160, 20), (s * 212, 90)]])
    teil([(-18, 2), (-62, -84), (-56, -190), (-6, -250), (52, -186), (62, -84), (18, 2)], hell, .85, [((0, -30), 46, VIOLETT, 1.1)], [[(0, -40), (-6, -120), (0, -200)]])
    for s in (-1, 1):
        teil([(s * 22, -8), (s * 92, -116), (s * 158, -214), (s * 186, -160), (s * 150, -66), (s * 84, -14)], hell, .78, [((s * 60, -50), 50, VIOLETT, 1)])
    if stiel:
        B.pinsel([(x, y + 200 * g), ((x + stiel[0]) / 2 + 8, (y + stiel[1]) / 2 + 90), stiel], (20 * g, 17 * g, 20 * g), [(SAFT, 1), (TANNE, .8)], .95, rand=.7)
    return aus


BL = np.array([(0, -.20), (.35, -.50), (.72, -.55), (.92, -.34), (.87, -.14), (1, 0), (.90, .12), (.95, .32), (.74, .54), (.35, .50), (0, .20)])


def rose(B, x, y, R, innen_=((KARMIN, 1), ("#a3183f", 1)), aussen=((ROSE, 1), ("#f2aabd", 1), (MAGENTA, .5)), platt=.92, w0=0.):
    """Pfingstrose: Ringe aus großen Blättern, innen satt, außen blass"""
    r = B.r; aus = []
    for k, (a, b, n, br) in enumerate(((.02, .34, 6, .36), (.14, .56, 7, .46), (.30, .80, 9, .52), (.46, 1.0, 10, .60))):
        u = k / 3; q_ = []
        for i in range(n):
            w = w0 + k * 23 + 360 * i / n + r.normal(0, 5); L = R * (b - a) * r.uniform(.92, 1.1)
            q = leg(sp(BL * [L, br * R] + r.normal(0, .018 * R, (11, 2)), 6), *pol(R * a, w), 1, w) * [1, platt] + [x, y]
            m = pol(R * a, w); z = pol(R * b * .95, w)
            B.lavur(q, list(innen_) if k < 2 else list(aussen), (1.1, .92, .86, .72)[k] * r.uniform(.85, 1.15), [(x + m[0], y + m[1] * platt, L * .55, "#8f1238" if k < 2 else MAGENTA, 1.1), (x + z[0], y + z[1] * platt, L * .3, "#f6c6cf", .7)], rand=.9, franse=.9, wolke=.45); q_.append(q)
        B.krepp(q_); aus += q_
    for i in range(22):
        e = np.array([x, y]) + r.normal(0, R * .075, 2); B.deckweiss(rund(*e, R * .013 + 2, 9), 1, r.choice([GELB, "#f0b52e"]))
    return aus


def chrysantheme(B, x, y, R, farben=((GELB, 1), ("#f0b532", 1), (ORANGE, .35)), kern=ORANGE, platt=1., tief=SIENA):
    """Chrysantheme: vier Kränze schmaler Blätter"""
    r = B.r; aus = []
    for k, (a, b, n) in enumerate(((.0, .30, 10), (.12, .56, 15), (.26, .80, 18), (.40, 1.0, 21))):
        q_ = []; w0 = r.uniform(0, 30)
        for i in range(n):
            w = w0 + 360 * i / n + r.normal(0, 2.4); L = R * (b - a) * r.uniform(.92, 1.08); br = math.tau * R * (a + b) * .5 / n * .92
            q = leg(sp(np.array([(0, -.26), (.5, -.48), (.88, -.40), (1, 0), (.88, .40), (.5, .48), (0, .26)]) * [L, br], 6), *pol(R * a, w), 1, w) * [1, platt] + [x, y]
            m = pol(R * a, w); B.lavur(q, list(farben), (1.15, 1., .9, .8)[k] * r.uniform(.8, 1.2), [(x + m[0], y + m[1] * platt, L * .5, kern if k else tief, 1.1)], rand=1.0, franse=.6, wolke=.35); q_.append(q)
        B.krepp(q_); aus += q_
    return aus


def kikublatt(B, x, y, L, w, d=.9):
    p = np.array([(0, 0), (.14, -.18), (.28, -.16), (.40, -.42), (.56, -.40), (.60, -.22), (.76, -.34), (.88, -.18), (1, 0), (.88, .18), (.76, .34), (.60, .22), (.56, .40), (.40, .42), (.28, .16), (.14, .18)]) * L
    q = leg(spline(p, 5, True), x, y, 1, w); f = lambda z: leg(np.array(z) * L, x, y, 1, w)
    mit_adern(B, [f([(0, 0), (.5, .01), (.94, 0)]), f([(.22, 0), (.36, -.16), (.46, -.34)]), f([(.22, 0), (.36, .16), (.46, .34)]), f([(.5, 0), (.64, -.12), (.76, -.26)]), f([(.5, 0), (.64, .12), (.76, .26)])], 5, lambda: B.lavur(q, [(TANNE, 1), (SAFT, .9), ("#5b7f86", .5)], d, [(*f([(.1, 0)])[0], L * .3, TANNE, 1.15)], rand=.8, wolke=.45))
    B.krepp(q)


def ahorn(B, x, y, R, w, farben=((ZINNOBER, 1), (ORANGE, .8), (KARMIN, .7)), d=1., tr=(GELB, KARMIN), stiel=1.):
    """Ahornblatt, in dem Rot, Orange und Gelb zusammenlaufen"""
    r = B.r; p = []
    for a, L in ((-142, .50), (-98, .80), (-48, .97), (0, 1.1), (48, .97), (98, .80), (142, .50)):
        L *= r.uniform(.94, 1.06)
        p += [pol(R * .27, a - 24), pol(R * L * .50, a - 15), pol(R * L * .66, a - 12), pol(R * L, a + r.normal(0, 2)), pol(R * L * .66, a + 12), pol(R * L * .50, a + 15)]
    q = leg(np.array(p), x, y, 1, w); f = lambda z: leg(np.array(z), x, y, 1, w)
    mit_adern(B, [f([(0, 0), pol(R * .5, a), pol(R * .8 * (1 if abs(a) < 60 else .7), a)]) for a in (-98, -48, 0, 48, 98)], max(R * .030, 2.6), lambda: B.lavur(q, list(farben), d, [(*f([pol(R * .6, r.uniform(-90, 90))])[0], R * .42, tr[0], 1), (*f([pol(R * .5, r.uniform(-90, 90))])[0], R * .36, tr[1], 1.1), (x, y, R * .22, farben[0][0], 1.2)], rand=.9, franse=.8, wolke=.5, blueten=1 if R > 120 else 0))
    if stiel:
        B.pinsel([(x, y), pol(R * .6 * stiel, w + 176, x, y), pol(R * stiel, w + 160, x, y)], (R * .035 + 2, R * .03 + 2, R * .05 + 2), [(KARMIN, 1), (UMBRA, .6)], .95, franse=.4)
    B.krepp(q); return [q]


def susuki(B, x, y, h, neig, farben=("#d9b27a", "#b98f74", "#cfa3a0"), blaetter=2, g=1.):
    """Silbergras; gibt die Umrisse zurück, damit Mond und Nacht sie aussparen"""
    r = B.r; st = [(x, y), (x + neig * .12, y - h * .5), (x + neig * .55, y - h * .86), (x + neig, y - h)]
    c = spline(st, 24); aus = [rohr(c, (9 * g, 7 * g, 4 * g, 2))]; B.lavur(aus[0], [(OLIV, 1), (OCKER, .8)], .95, franse=.5)
    s = 1 if neig >= 0 else -1; k = int(len(c) * .60); lagen = [[] for _ in farben]
    for i in range(46):
        u = i / 45; p = c[int(k + (len(c) - 1 - k) * u)]; L = (190 - 90 * u) * g * r.uniform(.75, 1.15); w = -90 + s * (22 + 46 * u) + r.normal(0, 9); z = 1 if r.random() < .78 else -1
        w = w if z > 0 else -90 - s * 20 + r.normal(0, 8); L *= 1 if z > 0 else .6
        lagen[r.integers(len(farben))].append(rohr(spline([p, pol(L * .5, w, *p), pol(L, w + s * 34 * z, *p)], 7), (2, 7 * g, 6 * g, 1)))
    for q, f in zip(lagen, farben):
        B.lavur(q, [(f, 1), (OCKER, .3)], .82, rand=.6, franse=.4, wolke=.35); aus += q
    for i in range(blaetter):
        z = s if i % 2 else -s; L = h * r.uniform(.40, .62); q = [(x + r.normal(0, 8), y), (x + z * L * .20, y - L * .72), (x + z * L * .52, y - L * .80), (x + z * L * .86, y - L * .42)]
        B.pinsel(q, (8 * g, 15 * g, 11 * g, 2), [(SAFT, 1), (OLIV, .8), (OCKER, .5)], .85, rand=.7, franse=.6); aus.append(rohr(spline(q, 12), (8 * g, 15 * g, 11 * g, 2)))
    return aus


def weide(B, x, y, L, neig=0., d=.85, ab=.08, farben=((SAFT, 1), (TANNE, .8), ("#a9b84e", .8))):
    """Hängender Weidenzweig"""
    r = B.r; c = spline([(x, y), (x + neig * .15, y + L * .45), (x + neig, y + L)], 30); l = laenge(c); B.lavur(rohr(c, (6, 4, 2)), [(OLIV, 1), (UMBRA, .8)], .9, franse=.4); lagen = [[], []]
    for i, q in enumerate(np.arange(l[-1] * ab, l[-1], 25)):
        j = min(np.searchsorted(l, q), len(c) - 2); t = c[j + 1] - c[j]; w = math.degrees(math.atan2(t[1], t[0])) + (1 if i % 2 else -1) * r.uniform(16, 42); g = r.uniform(58, 92) * (1.1 - .35 * q / l[-1])
        lagen[r.integers(2)].append(rohr(spline([c[j], pol(g * .5, w, *c[j]), pol(g, w * .8 + 18, *c[j])], 7), (2, g * .17, g * .14, 1)))
    for q, f, m in zip(lagen, (farben, ((TANNE, 1), ("#5b7f86", .7), (SAFT, .5))), (.85, 1.05)):
        if q:
            B.lavur(q, list(f), d * m, rand=.8, franse=.5, wolke=.45)


def kiri(B, x, y, R, w=90, d=.9):
    """Großes, herzförmiges Blatt der Paulownie"""
    p = np.array([(0, 0), (-.18, -.30), (-.02, -.66), (.30, -.82), (.56, -.62), (.78, -.50), (1.16, 0), (.78, .50), (.56, .62), (.30, .82), (-.02, .66), (-.18, .30)]) * R
    q = leg(sp(p, 7), x, y, 1, w); f = lambda z: leg(np.array(z) * R, x, y, 1, w)
    ad = [[(0, 0), (.5, .02), (1.02, 0)]] + [[(a, 0), (a + b * .5, s * b * .55), (a + b * .9, s * b * 1.05)] for s in (-1, 1) for a, b in ((.02, .62), (.26, .50), (.50, .34), (.72, .22))]
    mit_adern(B, [f(a) for a in ad], max(R * .026, 5), lambda: B.lavur(q, [(TANNE, 1), (SAFT, 1), ("#4f8a80", .7)], d, [(*f([(.1, 0)])[0], R * .34, "#2f5a48", 1.2), (*f([(.7, B.r.uniform(-.3, .3))])[0], R * .34, "#a9b84e", .9), (*f([(.35, .5)])[0], R * .26, "#5f8fa0", .8)], rand=.8, wolke=.5, blueten=2))
    B.krepp(q); return [q]


def glocke(B, x, y, L, w, farben=((VIOLETT, 1), ("#a98fd6", 1), (ROSE, .5)), d=.9):
    q = leg(sp(np.array([(0, -.15), (.45, -.24), (.78, -.30), (1, -.46), (1.07, -.24), (1.0, -.08), (1.14, 0), (1.0, .10), (1.06, .26), (.98, .46), (.76, .30), (.45, .24), (0, .15)]) * L, 6), x, y, 1, w)
    B.lavur(q, list(farben), d * B.r.uniform(.8, 1.15), [(x, y, L * .42, "#5d3f8c", 1.15), (*pol(L * .92, w, x, y), L * .2, "#f0dca0", .8)], rand=.9, franse=.7, wolke=.4); return [q]


def rispe(B, x, y, h, neig=0., g=1.):
    """Blütenrispe der Paulownie: unten Glocken, oben braune Knospen"""
    r = B.r; c = spline([(x, y), (x + neig * .4, y - h * .5), (x + neig, y - h)], 30); q_ = []; n = int(h / (64 * g))
    for i in range(n):
        u = .10 + .86 * i / n; p = c[int(u * (len(c) - 1))]
        for s in (-1, 1):
            if u < .62:
                a = np.array(pol(28 * g, -90 + s * 62, *p)); q_ += glocke(B, *a, (104 - 46 * u) * g, 90 - s * (66 - 30 * u) + r.normal(0, 7)); B.lavur(rohr(np.array([p, a]), (7 * g, 6 * g)), [(UMBRA, 1), (OLIV, .6)], .9, franse=.3)
            else:
                a = np.array(pol((44 - 20 * u) * g, -90 + s * 48, *p)); B.lavur(rohr(np.array([p, a]), (5 * g, 4 * g)), UMBRA, .9, franse=.3)
                z = leg(sp(rund(0, 0, 15 * g, 8) * [1.25, 1]), *a, 1, -90 + s * 40); B.lavur(z, [(OCKER, 1), (SIENA, .8), (VIOLETT, .3)], .95, rand=.9, franse=.5); q_.append(z)
    B.krepp(q_); B.pinsel([(x, y), (x + neig * .4, y - h * .5), (x + neig, y - h)], (13 * g, 9 * g, 4 * g), [(UMBRA, 1), (OLIV, .7)], .95, franse=.5)


def graeser(B, x0, x1, y, n, h=(50, 96), farben=(SAFT, OLIV, TANNE)):
    r = B.r
    for _ in range(n):
        x = r.uniform(x0, x1); yy = y + r.normal(0, 10); L = r.uniform(*h); s = r.normal(0, 18); B.pinsel([(x, yy), (x + s * .3, yy - L * .55), (x + s, yy - L)], (6, 6, 1), r.choice(farben), .8, franse=.2)


def boden(B, striche_, farben=((SAFT, 1), (OLIV, .8), ("#a8a04a", .5)), d=.7):
    for x0, x1, y, b in striche_:
        B.pinsel([(x0, y), ((x0 + x1) / 2, y + 8), (x1, y - 4)], (4, b, b * .8, 3), list(farben), d, trocken=.6, verloren=.2)


def regen(B, n, frei=(), farbe=SCHATTEN, d=.75, neig=-46, y1=1480):
    r = B.r
    for _ in range(n):
        x, y = r.uniform(30, 970), r.uniform(40, y1)
        if not any(a < x < c and b < y < e for a, b, c, e in frei):
            L = r.uniform(.6, 1.3); B.pinsel([(x, y), (x + neig * L, y + 128 * L)], (1, 4.5, 2), farbe, d * r.uniform(.6, 1.2), franse=.3)


def faellt(B, n, farben, kasten, g=(22, 36), d=.8):
    """Blütenblätter in der Luft"""
    r = B.r
    for _ in range(n):
        q = leg(sp(np.array([(0, 0), (.35, -.32), (.9, -.26), (.84, 0), (.9, .26), (.35, .32)]) * r.uniform(*g), 5), r.uniform(kasten[0], kasten[2]), r.uniform(kasten[1], kasten[3]), 1, r.uniform(0, 360)); B.lavur(q, list(farben), d * r.uniform(.7, 1.1), rand=1, franse=.4)


def klee(B, p, n, g=1., blatt=(SAFT, TANNE, OLIV), bluete=(ROSE, MAGENTA, VIOLETT)):
    """Buschklee: dünner Stiel, Blätter zu dritt, Blüten aus zwei, drei nassen Tupfen"""
    r = B.r
    B.pinsel(p, (8 * g, 5 * g, 3 * g, 2), [(OLIV, 1), (UMBRA, .8)], .95, franse=.4)
    c = spline(p, 24); l = laenge(c)
    for q in np.linspace(26, l[-1], n):
        j = min(np.searchsorted(l, q), len(c) - 2); P = c[j]; t = c[j + 1] - c[j]; w = math.degrees(math.atan2(t[1], t[0])); u = q / l[-1]
        s = r.choice([-1, 1])
        if r.random() > .12 + u * .9:
            st = pol(20 * g, w + s * 60, *P); B.pinsel([P, st], (3, 2), OLIV, .8, franse=.1)
            for dw, L in ((0, 52), (66, 40), (-66, 40)):
                L *= g * r.uniform(.85, 1.15); a = w + s * 60 + dw
                B.pinsel([st, pol(L * .5, a + 5, *st), pol(L, a, *st)], (4, L * .56, L * .5, 3), [(r.choice(blatt), 1), (r.choice(blatt), .7)], r.uniform(.42, .78), rand=.8, franse=.5, wolke=.4)
        if r.random() < .42 + u:
            for _ in range(3 + int(3 * u)):
                x, y = pol(r.uniform(8, 34) * g, w + r.uniform(-130, 130), *P); a = w + r.uniform(-60, 60); L = r.uniform(22, 34) * g
                B.pinsel([(x, y), pol(L * .6, a + 10, x, y), pol(L, a, x, y)], (5, L * .62, 5), [(r.choice(bluete), 1), (ROSE, .8)], r.uniform(.6, 1.1), [(x, y, 9, KARMIN, .9)], rand=.8, franse=.4)




# ---------------------------------------------------------------- Figuren
def kranich(B):
    r = B.r
    leib = spline([(306, 812), (236, 900), (232, 1012), (306, 1108), (440, 1160), (590, 1150), (712, 1090), (760, 1010), (690, 900), (590, 826), (470, 776), (380, 764)], 12, True)
    hals = spline([(330, 880), (254, 770), (224, 630), (262, 492), (372, 420), (474, 448)], 14)
    u_hals = rohr(hals, (150, 92, 66, 56, 52, 60))
    kopf = spline([(438, 404), (486, 396), (530, 428), (540, 474), (512, 500), (462, 494), (430, 456)], 10, True)
    # Sonne und nasser Hintergrund, der Vogel bleibt ausgespart
    B.blei(rund(712, 300, 176, 30), ton=.30)
    B.lavur(rund(708, 300, 172), [(ZINNOBER, 1), ("#e8552c", .8)], .92, [(640, 250, 90, ORANGE, .9), (780, 390, 80, KARMIN, .9)], rand=.45, wolke=.35, blueten=2, verloren=.12)
    B.krepp([leib, u_hals, kopf])
    B.lavur(spline([(90, 700), (60, 900), (120, 1100), (300, 1240), (560, 1270), (800, 1240), (930, 1080), (900, 860), (760, 700), (560, 640), (420, 660), (330, 560), (180, 560)], 12, True), [("#a8cfd2", 1), ("#b9cbe6", 1), ("#dcd6b8", .7)], .62, [(840, 980, 130, "#8fc0bd", 1.0), (150, 900, 110, "#9fb6dc", 1)], verloren=.75, blueten=3, rand=.35, wolke=.4)
    B.krepp(None, weg=True)
    # Gefieder: nur Schatten
    B.lavur(spline([(244, 960), (330, 1060), (470, 1100), (640, 1080), (742, 1020), (700, 1100), (590, 1146), (440, 1156), (310, 1104), (240, 1016)], 12, True), [(SCHATTEN, 1), ("#b7a9cf", .6)], .72, [(640, 1110, 70, "#8f9cc4", 1), (380, 1130, 60, "#d8c9a8", .8)], verloren=.55, rand=.5)
    for i, (x, y, L, w, b) in enumerate(((430, 880, 150, 24, 54), (500, 850, 160, 28, 52), (560, 880, 170, 30, 50), (400, 950, 170, 20, 54), (480, 960, 180, 24, 52), (560, 980, 170, 26, 46), (350, 1020, 160, 16, 46), (450, 1040, 170, 18, 44))):
        q = [(x, y), pol(L * .5, w - 8, x, y), pol(L, w + 4, x, y)]
        B.pinsel(q, (6, b * .8, b, b * .55, 4), [(SCHATTEN, 1), ("#c3cbdc", 1), ("#d9cdb4", .35)], .46, verloren=.35, rand=.8, franse=.7)
    # Schmuckfedern: nass in nass, fast schwarz
    for q, b in (([(600, 880), (760, 930), (872, 1070), (900, 1190)], 62), ([(580, 930), (720, 1000), (800, 1130), (812, 1250)], 62), ([(620, 850), (800, 870), (920, 970), (958, 1080)], 52), ([(560, 980), (660, 1070), (722, 1190), (718, 1290)], 54), ([(540, 1030), (600, 1120), (640, 1230)], 42)):
        x, y = q[-2]
        B.pinsel(q, (14, b, b * .95, b * .55, 5), [("#2c3550", 1), ("#23242c", 1.1)], 1.0, [(x, y, 60, INDIGO, .9), (q[1][0], q[1][1], 46, "#5b5f8c", .6), (q[-1][0], q[-1][1] - 20, 36, SIENA, .45)], rand=.6, wolke=.42, franse=.8, trocken=.22)
    # Hals: Der weiße Nacken bleibt ausgespart
    nacken = rohr(spline([(516, 436), (456, 420), (372, 400), (256, 474), (212, 590), (206, 690)], 12), (36, 34, 30, 28, 18, 2))
    B.krepp([nacken, kopf])
    B.lavur(u_hals, [("#2b3148", 1), ("#1f2026", 1.1)], 1.1, [(240, 640, 60, INDIGO, .9), (290, 800, 70, "#5b688f", .8)], rand=.6, wolke=.4, franse=.7, verlauf=(276, 740, 352, 880, 1, 0))
    th = senkrecht(hals)
    for i in range(44):  # läuft in einzelnen Federn auf die Brust aus
        k = int(len(hals) * r.uniform(.10, .30)); o = r.uniform(-1, 1); P = hals[k] + th[k] * o * (88 - 1.5 * k) * .5
        w = math.degrees(math.atan2(th[k][0], -th[k][1])) + 180 - 14 * o; L = r.uniform(34, 62)
        B.pinsel([P, pol(L * .5, w + 3, *P), pol(L, w - 4, *P)], (2, r.uniform(6, 11), 1), r.choice(["#2b3148", "#3b4568", "#23242c", "#5b688f"]), r.uniform(.3, .8), franse=.3, rand=.3)
    B.krepp(None, weg=True)
    B.lavur(nacken, SCHATTEN, .30, rand=1.0)
    # Kopf
    B.lavur(spline([(420, 440), (470, 454), (520, 472), (538, 488), (508, 504), (446, 486), (400, 462)], 8, True), "#23242c", 1.1, rand=.5)
    B.lavur(spline([(442, 410), (484, 388), (530, 416), (548, 462), (518, 446), (478, 432)], 10, True), [(ZINNOBER, 1), (KARMIN, .7)], 1.1, rand=.7)
    sch = rohr(spline([(530, 476), (588, 562), (624, 662)], 10), (31, 19, 2))
    B.lavur(sch, [(OCKER, 1), ("#9c8a5a", .8)], .9, [(545, 500, 30, "#6b6f5a", .7)], rand=.9, franse=.4)
    B.feder([(530, 480), (588, 566), (624, 662)], 2.6, zitter=.4)
    B.klecks(rund(500, 456, 8.5)); B.deckweiss(rund(503, 452, 2.6), 1)
    # Beine, Füße, Wasser
    for p in ([(430, 1150), (424, 1270), (444, 1330), (436, 1492)], [(540, 1152), (566, 1280), (548, 1340), (566, 1500)]):
        B.pinsel(p, (22, 11, 17, 10, 11), [("#5a6470", 1), ("#3c4250", 1)], 1.0, [(p[2][0], p[2][1], 24, SIENA, .5)], rand=.8, franse=.4)
        x, y = p[-1]
        for dx, dy in ((-66, 14), (-18, 30), (54, 16)):
            B.pinsel([(x, y - 4), (x + dx * .5, y + dy * .2), (x + dx, y + dy)], (10, 8, 3), "#3c4250", 1.0, franse=.3)
    for x0, x1, y, b in ((300, 720, 1512, 26), (220, 480, 1540, 14), (520, 820, 1548, 16)):
        B.pinsel([(x0, y), ((x0 + x1) / 2, y + 6), (x1, y - 4)], (4, b, b * .8, 3), [("#9fc4d8", 1), (SCHATTEN, .8)], .6, trocken=.55, verloren=.3)
    # Kiefernzweig oben links
    B.pinsel([(-20, 130), (90, 150), (190, 210), (270, 226)], (26, 20, 13, 5), [(UMBRA, 1), (SEPIA, .8)], .95, trocken=.4, rand=.6)
    for x, y, R, w in ((70, 140, 130, -100), (40, 150, 120, 80), (160, 190, 130, -60), (150, 196, 120, 100), (262, 226, 120, 10), (250, 226, 100, -80)):
        nadelbusch(B, x, y, R, w, 130, 22)
    B.spritzer(700, 620, 9, 160, [ZINNOBER, ORANGE], 8); B.spritzer(820, 1260, 14, 110, ["#2c3550", INDIGO, SCHATTEN], 9); B.spritzer(160, 1180, 12, 90, ["#8fc0bd", "#2c3550"], 8); B.spritzer(210, 330, 10, 90, [TANNE, OLIV], 7)
    for q in ([(236, 900), (228, 1010), (300, 1110), (430, 1166)], [(600, 826), (690, 892), (762, 1000)], [(410, 860), (480, 870), (560, 920)]):
        B.blei(q, 2.6, .5)


def eber(B):
    r = B.r
    leib = spline([(806, 586), (760, 560), (690, 590), (620, 620), (540, 640), (430, 660), (310, 720), (200, 810), (150, 930), (160, 1060), (240, 1130), (390, 1130), (530, 1124), (640, 1076), (696, 980), (700, 880), (716, 806), (782, 742), (838, 690), (846, 630)], 10, True)
    for q in ([(150, 930), (200, 800), (320, 708), (440, 652), (600, 618), (760, 548), (840, 620)], [(160, 1060), (260, 1140), (520, 1130), (660, 980)]):
        B.blei(np.array(q) + [-6, -8], 2.6, .5)
    # hintere Beine
    for p, b in (([(560, 1060), (600, 1180), (590, 1290), (606, 1380)], (96, 48, 30, 32)), ([(280, 1080), (330, 1190), (300, 1290), (316, 1376)], (110, 50, 30, 32))):
        B.pinsel(p, b, [("#4a4550", 1), (SEPIA, 1)], .95, [(p[0][0], p[0][1], 60, UMBRA, .8)], rand=.5, franse=.9, verlauf=(p[0][0], p[0][1] - 10, p[0][0], p[0][1] + 110, 0, 1))
    # Leib: erst die helle Lasur, dann nass hinein
    B.lavur(leib, [(OCKER, 1), ("#cf8a4a", .9), ("#d9b57a", .6)], .80, [(300, 820, 150, SIENA, 1.1), (470, 760, 120, UMBRA, 1.1), (230, 1000, 110, "#5d6480", .95), (600, 900, 110, "#e8c060", .8), (430, 1060, 90, "#7a6f8e", .8), (760, 650, 60, "#c98a6a", .9)], rand=.6, wolke=.38, blueten=2, verloren=.12, trocken=.14)
    B.lavur(spline([(640, 606), (540, 636), (420, 660), (300, 722), (196, 812), (152, 930), (230, 890), (330, 800), (470, 750), (590, 720), (650, 670)], 10, True), [(SEPIA, 1), ("#3b4058", .8), (SIENA, .5)], .86, [(260, 810, 80, INDIGO, .8), (560, 680, 70, SIENA, .9)], rand=.45, wolke=.45, verloren=.35, trocken=.3)
    B.lavur(spline([(170, 1040), (260, 1060), (400, 1066), (560, 1020), (640, 1020), (560, 1110), (400, 1136), (240, 1134)], 10, True), [("#6a6a84", 1), (UMBRA, .8)], .6, verloren=.5)
    # vordere Beine
    for p, b in (([(200, 980), (170, 1120), (206, 1250), (186, 1392)], (150, 84, 38, 36)), ([(590, 960), (528, 1120), (530, 1260), (506, 1400)], (150, 72, 36, 36))):
        B.pinsel(p, b, [(SIENA, .8), (UMBRA, 1), (SEPIA, .9)], .86, [(p[2][0], p[2][1], 60, "#33364a", 1), (p[3][0], p[3][1], 60, "#23242c", 1.1)], rand=.55, franse=.9, verlauf=(p[0][0], p[0][1] + 60, p[1][0], p[1][1] + 30, 0, 1), trocken=.12, verloren=.34)
    for x, y in ((186, 1396), (506, 1404), (606, 1384), (316, 1380)):
        for s in (-1, 1):
            B.lavur([(x + s * 3, y - 16), (x + s * 21, y - 14), (x + s * 19, y + 22), (x + s * 2, y + 20)], "#23242c", 1.1, franse=.5, rand=.5)
    # Mähne und Fell
    borsten(B, [(150, 930), (200, 808), (310, 716), (430, 656), (540, 634), (640, 606)], 120, (46, 92), 222, 246, [SEPIA, "#2c2f40", SIENA, "#23242c"], 9)
    ri = [(740, 620, 160), (640, 700, 150), (600, 900, 110), (480, 760, 170), (440, 960, 150), (300, 820, 150), (260, 1000, 120), (190, 950, 105)]
    haare(B, leib, ri, 150, (26, 60), 5, [SEPIA, "#3b4058", SIENA], .55)
    haare(B, leib, ri, 120, (18, 46), 2.6, None)
    haare(B, spline([(560, 960), (640, 960), (560, 1130), (480, 1140)], 8, True), [(560, 1000, 100)], 20, (18, 40), 2.6); haare(B, spline([(130, 960), (270, 960), (220, 1180), (150, 1160)], 8, True), [(200, 1000, 95)], 26, (18, 46), 2.6)
    # Schwanz
    B.pinsel([(160, 900), (96, 916), (72, 986), (80, 1046)], (16, 9, 7, 5), SEPIA, 1.0); borsten(B, [(78, 1030), (82, 1052)], 9, (40, 52), 96, 80, [SEPIA, "#23242c"], 6, ueber=2)
    # Ohren
    B.lavur(spline([(806, 560), (752, 566), (690, 596), (640, 628), (700, 628), (770, 600)], 8, True), [(SIENA, 1), (UMBRA, .8)], .7, verloren=.4)
    for o, t in ([(596, 634), (540, 570), (530, 494), (590, 528), (636, 604)], 1.0), ([(634, 654), (590, 584), (596, 500), (654, 552), (686, 626)], .8):
        u = spline(o, 10, True)
        B.deckweiss(u, .8, "#f3e2c8"); B.lavur(u, [(UMBRA, 1), (SIENA, .9)], t, [(o[2][0] + 6, o[2][1] + 20, 34, "#2c2f40", 1)], rand=.9)
        borsten(B, o[1:4], 12, (18, 24), 220, 290, [SEPIA, "#23242c"], 4)
    B.lavur(spline([(650, 640), (616, 588), (614, 544), (646, 574), (670, 622)], 8, True), "#d08a7c", .9, rand=.8)
    # Gesicht: Rüssel, Hauer, Auge
    ru = spline([(782, 560), (820, 552), (858, 590), (862, 640), (836, 668), (806, 640), (788, 600)], 10, True)
    B.lavur(ru, [("#c9776a", 1), ("#8c5560", .8)], 1.0, [(840, 640, 24, "#5b3c48", .9)], rand=.9)
    B.klecks(spline([(824, 580), (834, 586), (832, 602), (824, 598)], 5, True)); B.klecks(spline([(840, 618), (850, 622), (848, 638), (840, 634)], 5, True))
    B.feder([(800, 690), (766, 716), (716, 730)], 4, zitter=.8); B.feder([(782, 560), (820, 551), (858, 590), (863, 640), (836, 668)], 3.6)
    B.deckweiss(rohr(spline([(776, 716), (792, 680), (772, 644)], 8), (18, 13, 2)), 1); B.feder([(786, 716), (800, 680), (774, 642)], 2.8); B.feder([(766, 714), (780, 682), (770, 644)], 2.2)
    B.lavur(rund(716, 652, 22), "#c98a5a", .7, weich=5); B.klecks(rund(718, 652, 11)); B.deckweiss(rund(722, 647, 3.4), 1); B.feder([(694, 648), (714, 634), (740, 646)], 3.4)
    # Boden
    for x0, x1, y, b in ((90, 420, 1424, 22), (400, 760, 1432, 26), (220, 620, 1462, 14), (640, 860, 1470, 10)):
        B.pinsel([(x0, y), ((x0 + x1) / 2, y + 8), (x1, y - 4)], (4, b, b * .8, 3), [(SAFT, 1), (OLIV, .8), ("#a8a04a", .5)], .7, trocken=.6, verloren=.2)
    for i in range(34):
        x = r.choice([r.uniform(90, 300), r.uniform(440, 820)]); y = 1430 + r.normal(0, 12)
        B.pinsel([(x, y), (x + r.normal(4, 8), y - 30), (x + r.normal(12, 18), y - r.uniform(50, 96))], (5, 5, 1), r.choice([SAFT, OLIV, TANNE]), .8, franse=.2)
    klee(B, [(1000, 90), (900, 130), (820, 220), (806, 340), (830, 450)], 17, 1.1); klee(B, [(1000, 250), (930, 300), (900, 400), (916, 500)], 11, 1.0); klee(B, [(760, -20), (640, 60), (570, 180), (560, 300)], 13, 1.05)
    B.spritzer(880, 470, 16, 90, [ROSE, MAGENTA], 9); B.spritzer(110, 720, 15, 80, [SEPIA, SIENA, "#33364a"], 9); B.spritzer(720, 1300, 12, 110, [SIENA, SAFT, MAGENTA], 8); B.spritzer(420, 420, 8, 120, [MAGENTA, OCKER], 7)




def auge(B, x, y, R=11, glanz=True):
    B.klecks(rund(x, y, R))
    if glanz:
        B.deckweiss(rund(x + R * .32, y - R * .42, R * .30, 12), 1)


def grasmuecke(B, x, y, g=1., w=36.):
    """Turnt kopfüber am Zweig und schaut nach einer Blüte"""
    r = B.r; f = lambda p: leg(np.array(p, float), x, y, g, w)
    leib = f(sp([(-178, -26), (-112, -82), (0, -112), (104, -110), (176, -112), (244, -78), (270, -26), (244, 26), (186, 62), (116, 106), (16, 126), (-84, 100), (-156, 44)]))
    for a in ([(-140, -10), (-290, -6), (-430, 34)], [(-140, 14), (-280, 30), (-404, 84)], [(-140, -28), (-280, -40), (-420, -14)]):
        B.pinsel(f(a), (40 * g, 42 * g, 34 * g, 12 * g), [(OLIV, 1), ("#5c6a3a", 1), (TANNE, .5)], .92, [(*f([a[2]])[0], 50 * g, SEPIA, .9)], rand=.8, franse=.8)
    B.lavur(leib, [("#e3dfa4", 1), ("#d3d68a", 1), ("#efe3b8", .6)], .72, [(*f([(0, -70)])[0], 100 * g, "#a3ae45", 1.1), (*f([(200, -60)])[0], 76 * g, "#a3ae45", 1.1), (*f([(60, 70)])[0], 80 * g, "#f0d79a", 1)], rand=.7, wolke=.4, verloren=.08)
    B.lavur(f(sp([(-180, -24), (-112, -82), (0, -112), (104, -110), (176, -112), (244, -78), (262, -40), (196, -30), (120, -20), (40, 0), (-60, 10), (-140, 14)])), [("#8a9a3a", 1), (OLIV, 1), (SAFT, .6)], .92, [(*f([(-40, -70)])[0], 80 * g, TANNE, .9), (*f([(210, -74)])[0], 46 * g, "#6d7a34", 1)], rand=.6, wolke=.45, verloren=.3)
    B.lavur(f(sp([(74, -74), (20, -92), (-70, -74), (-210, -24), (-318, 30), (-190, 34), (-60, 44), (34, 20), (80, -28)])), [("#6c7a35", 1), (TANNE, .8), (OLIV, .8)], .8, [(*f([(-200, 6)])[0], 70 * g, "#3f4a3a", 1.1)], rand=.9, wolke=.4)
    for i in range(7):
        a = [(40 - i * 26, -54 + i * 10), (-70 - i * 26, -26 + i * 9), (-190 - i * 16, 8 + i * 4)]; B.lavur(rohr(spline(f(a), 8), (1, 7 * g, 5 * g, 1)), "#3c4630", .75, franse=.3, rand=.3)
    haare(B, leib, [(*f([(200, -60)])[0], w + 176), (*f([(0, 0)])[0], w + 176), (*f([(-100, 60)])[0], w + 170)], 90, (12, 30), 3.4, [OLIV, TANNE, SIENA], .5)
    B.lavur(f(sp([(176, -62), (222, -84), (262, -64), (224, -66)], 8)), "#f4eec2", .2); B.deckweiss(rohr(spline(f([(146, -76), (196, -84), (246, -66)]), 8), (3, 11 * g, 4)), .75, "#f3ecc4"); B.lavur(rohr(spline(f([(140, -48), (196, -46), (262, -34)]), 8), (3, 9 * g, 5)), SEPIA, .9, franse=.4)
    auge(B, *f([(206, -48)])[0], 13 * g); B.feder(f([(188, -46), (206, -62), (224, -48), (206, -36), (188, -46)]), 2.6, zitter=.3)
    B.lavur(f([(256, -42), (322, -10), (252, -8)]), [(UMBRA, 1), (PAYNE, .8)], 1.05, rand=.8, franse=.4); B.feder(f([(254, -22), (292, -16), (320, -10)]), 2.4, zitter=.3)
    for a in (34, 92):
        B.pinsel(f([(a, 108), (a + 6, 146), (a - 10, 172)]), (13 * g, 9 * g, 8 * g), [(SIENA, 1), (UMBRA, 1)], 1.0, franse=.3)
        for d in (-34, 0, 30):
            B.pinsel(f([(a - 10, 168), (a - 10 + d, 186)]), (8 * g, 4), UMBRA, 1.0, franse=.2)
    return [leib, f([(-140, -50), (-420, -40), (-440, 60), (-400, 100), (-130, 50)]), f([(250, -44), (340, -6), (250, -4)])]


def kuckuck(B, x, y, g=1., w=-14.):
    """Mitten im Flügelschlag, beide Flügel unten"""
    r = B.r; f = lambda p: leg(np.array(p, float), x, y, g, w)
    fern = f(sp([(150, -30), (236, 60), (262, 190), (226, 330), (196, 300), (176, 250), (150, 240), (120, 120), (96, 40)]))
    B.lavur(fern, [("#8d9dba", 1), (PAYNE, .7)], .85, [(*f([(226, 290)])[0], 60 * g, INDIGO, 1)], rand=.9)
    leib = f(sp([(-206, 0), (-120, -62), (0, -82), (120, -80), (206, -96), (266, -70), (276, -24), (236, 12), (150, 58), (20, 84), (-110, 60)]))
    B.lavur(leib, [("#e6e6ea", 1), ("#d7dbe6", 1)], .5, rand=1.1)
    B.lavur(f(sp([(-206, 0), (-120, -62), (0, -82), (120, -80), (206, -96), (266, -70), (276, -24), (232, 10), (170, 12), (110, -6), (0, -14), (-120, -4)])), [(PAYNE, 1), ("#7488ad", 1), ("#8fa3c4", .6)], 1.0, [(*f([(0, -50)])[0], 90 * g, INDIGO, 1), (*f([(200, 0)])[0], 60 * g, "#9fb2cf", .9)], rand=.6, wolke=.45, verloren=.12)
    for i in range(8):
        u = -96 + i * 36; B.pinsel(f([(u, 6), (u + 16, 36), (u + 4, 72 - abs(i - 3) * 5)]), (5, 12 * g, 4), [(SEPIA, 1), (INDIGO, .6)], .9, franse=.6)
    B.krepp(leib)
    for i, a in enumerate(([(-120, 0), (-360, 36), (-520, 30)], [(-120, 14), (-350, 76), (-500, 96)], [(-120, -10), (-350, 0), (-500, -24)], [(-110, 26), (-310, 110), (-440, 160)])):
        B.pinsel(f(a), (40 * g, 44 * g, 46 * g, 20 * g), [(PAYNE, 1), (INDIGO, 1)], 1.0, [(*f([a[1]])[0], 60 * g, "#7f93b8", .8)], rand=.8)
        c = spline(f(a), 10)
        for u in (.45, .68, .90):
            q = c[int(u * (len(c) - 1))]; B.deckweiss(leg(sp(rund(0, 0, 9 * g, 8) * [1.3, .7]), *q, 1, w), .9)
    nah = f(sp([(122, -50), (108, 80), (66, 240), (-30, 380), (-170, 486), (-176, 420), (-214, 390), (-196, 330), (-224, 290), (-180, 240), (-186, 190), (-120, 150), (-76, 90), (-40, 10), (20, -50)]))
    B.krepp(None, weg=True); B.deckweiss(nah, .9, "#dfe4ee")
    B.lavur(nah, [(INDIGO, 1), (PAYNE, 1), ("#6f86b0", .8)], .95, [(*f([(60, 20)])[0], 110 * g, "#8fa6cc", 1), (*f([(-130, 420)])[0], 90 * g, "#23242c", 1.15), (*f([(-20, 240)])[0], 80 * g, VIOLETT, .6)], rand=.8, wolke=.45, blueten=1)
    for (a, b, c_) in (((100, 120), (30, 280), (-150, 470)), ((70, 110), (0, 250), (-190, 384)), ((40, 90), (-40, 210), (-200, 288)), ((10, 60), (-60, 150), (-170, 190))):
        B.lavur(rohr(spline(f([a, b, c_]), 10), (1, 7 * g, 6 * g, 2)), SCHWARZ, .85, franse=.4, rand=.3)
    for p in [(70, 40), (44, 76), (88, 84), (30, 22), (8, 66), (62, 0), (50, 118)]:
        B.lavur(leg(sp(rund(0, 0, 15 * g, 7) * [1.5, .6]), *f([p])[0], 1, w + 110), INDIGO, .45, rand=.8)
    a = f([(222, -58)])[0]; B.deckweiss(rund(*a, 19 * g), 1, "#f4cf45"); auge(B, *a, 10.5 * g); B.feder(f([(203, -58), (222, -77), (241, -58), (222, -39), (203, -58)]), 2.8, zitter=.3)
    B.lavur(f([(264, -62), (350, -46), (262, -36)]), [(SEPIA, 1), (PAYNE, .7)], 1.0, rand=.8, franse=.3); B.lavur(f([(262, -38), (338, -24), (250, -12)]), [(OCKER, 1), (UMBRA, .8)], 1.0, rand=.8, franse=.3)
    return [leib, nah, fern, f([(-180, -30), (-530, -40), (-530, 130), (-440, 180), (-170, 50)]), f([(250, -66), (350, -46), (250, -8)])]


def falter_offen(B, x, y, g, w, innen_, rand, hinten, schmal=.84):
    """Schmetterling von oben, leicht schräg"""
    f = lambda p: leg(np.array(p, float), x, y, g, w); aus = []
    for s in (-1, 1):
        k = schmal if s < 0 else 1.
        v = np.array([(10, -16), (70, -130), (190, -240), (300, -262), (322, -210), (282, -110), (190, -18), (70, 18)]) * [s * k, 1]; h = np.array([(12, 8), (110, 8), (214, 50), (250, 130), (214, 206), (168, 226), (132, 180), (84, 148), (34, 84)]) * [s * k, 1]
        for form, far, tr in ((h, hinten, (150, 120)), (v, innen_, (160, -130))):
            q = f(sp(form)); B.lavur(q, list(far), .95, [(*f([(tr[0] * s * k, tr[1])])[0], 70 * g, far[-1][0], 1), (*f([(40 * s, 0)])[0], 60 * g, far[0][0], 1.2)], rand=.8, wolke=.45, blueten=1); aus.append(q)
        saum = lambda p, b: B.pinsel(f(np.array(p) * [s * k, 1]), b, [(rand, 1), (SCHWARZ, .8)], 1.0, rand=.5, franse=1.1)
        saum([(76, -140), (186, -232), (296, -254), (312, -206), (274, -112), (196, -30)], (6, 16 * g, 40 * g, 48 * g, 30 * g, 8)); saum([(206, 54), (238, 130), (206, 198), (166, 214), (130, 172)], (6, 30 * g, 38 * g, 26 * g, 6))
        for p in ([(20, -20), (120, -90), (220, -190)], [(24, -10), (130, -50), (250, -120)], [(18, -26), (90, -130), (170, -210)], [(20, 20), (110, 60), (200, 110)], [(20, 24), (90, 100), (160, 180)]):
            B.lavur(rohr(spline(f(np.array(p) * [s * k, 1]), 8), (4 * g, 3.4 * g, 3 * g)), rand, .85, franse=.3, rand=.2)
        for p in ((290, -222), (286, -176), (262, -130), (226, 110), (214, 160), (178, 194)):
            B.deckweiss(rund(*f([(p[0] * s * k, p[1])])[0], 7.5 * g, 10), .95)
        B.feder(f([(s * 5, -56), (s * 34, -130), (s * 84, -176)]), 3.4, (1, .8, .7, .8, 1), .5); B.klecks(rund(*f([(s * 86, -178)])[0], 6 * g))
    B.pinsel(f([(0, -56), (2, 30), (0, 130)]), (16 * g, 30 * g, 22 * g, 5), [(SEPIA, 1), (SCHWARZ, 1)], 1.1, rand=.5, franse=.5); B.klecks(f(rund(0, -62, 15, 20)), .9)
    return aus


def falter_zu(B, x, y, g, w=0.):
    """Sitzt mit zusammengelegten Flügeln"""
    f = lambda p: leg(np.array(p, float), x, y, g, w)
    h = f(sp([(4, 0), (-40, -60), (-60, -150), (-20, -200), (60, -190), (140, -120), (130, -40), (60, 0)])); v = f(sp([(0, -4), (-110, -90), (-210, -220), (-230, -310), (-170, -330), (-70, -270), (20, -180), (40, -80)]))
    B.lavur(v, [(ORANGE, 1), (GELB, 1), ("#e5692c", .7)], 1.0, [(*f([(-180, -280)])[0], 50 * g, SEPIA, 1.1)], rand=.9); B.krepp(v)
    B.lavur(h, [(GELB, 1), (ORANGE, .8)], .9, [(*f([(100, -110)])[0], 50 * g, SIENA, 1.1)], rand=.9); B.krepp(None, weg=True)
    for p in ([(0, -10), (-90, -130), (-190, -290)], [(0, -10), (-60, -130), (-110, -290)], [(0, -10), (-120, -120), (-214, -240)], [(10, -8), (20, -100), (30, -186)], [(10, -8), (60, -90), (100, -150)], [(10, -8), (70, -50), (128, -80)]):
        B.lavur(rohr(spline(f(p), 8), (4, 3.4, 2.4)), SEPIA, .9, franse=.3, rand=.2)
    B.pinsel(f([(-206, -210), (-232, -300), (-170, -326), (-80, -276)]), (6, 20 * g, 20 * g, 5), [(SEPIA, 1), (SCHWARZ, .6)], .95); B.pinsel(f([(40, -190), (132, -126), (132, -44)]), (4, 16 * g, 5), [(SEPIA, 1), (SIENA, .6)], .9)
    for p in ((-206, -280), (-190, -240), (96, -140), (118, -92)):
        B.deckweiss(rund(*f([p])[0], 6.5 * g, 10), .95)
    B.pinsel(f([(-62, -22), (10, 6), (110, 34)]), (16 * g, 26 * g, 18 * g, 4), [(SEPIA, 1), (SCHWARZ, .8)], 1.1, franse=.5); B.klecks(f(rund(-70, -24, 14, 18)), .9)
    for p in ([(-76, -34), (-130, -90), (-186, -106)], [(-72, -38), (-106, -110), (-150, -146)], [(-40, 0), (-60, 40), (-90, 56)], [(-10, 10), (-10, 50), (-34, 70)], [(20, 18), (30, 52), (10, 74)]):
        B.feder(f(p), 3.4, (1, .8, .8, 1), .5)
    return [v, h]


def gans(B, x, y, g=1., w=0.):
    """Setzt zur Landung an: Flügel hoch, Füße nach vorn"""
    r = B.r; f = lambda p: leg(np.array(p, float), x, y, g, w)
    vorn = f(sp([(-20, -50), (-70, -220), (-40, -400), (40, -560), (112, -640), (126, -560), (170, -540), (166, -450), (214, -420), (200, -330), (246, -290), (220, -200), (230, -130), (150, -40), (60, -20)])); fern = f(sp([(-60, -60), (-170, -190), (-250, -350), (-290, -510), (-220, -470), (-200, -400), (-150, -370), (-110, -260), (-50, -180), (-10, -90)]))
    leib = f(sp([(-150, -30), (-60, -84), (90, -76), (214, -20), (300, 46), (210, 76), (70, 108), (-70, 84), (-150, 30)]))
    B.lavur(vorn, [("#a58a72", 1), (UMBRA, 1), ("#c2a98c", .8)], .9, [(*f([(80, -520)])[0], 120 * g, SEPIA, 1.15), (*f([(60, -130)])[0], 110 * g, "#c9b49a", 1), (*f([(170, -300)])[0], 80 * g, PAYNE, .8)], rand=.8, wolke=.45, blueten=2)
    for p in ([(0, -90), (20, -340), (106, -620)], [(30, -90), (70, -330), (150, -530)], [(56, -80), (110, -270), (190, -410)], [(84, -76), (140, -210), (222, -286)], [(110, -70), (160, -140), (212, -190)], [(-16, -110), (-20, -330), (50, -540)]):
        B.lavur(rohr(spline(f(p), 10), (1, 8 * g, 9 * g, 3)), [(SEPIA, 1), (SCHWARZ, .6)], .85, franse=.5, rand=.3)
    for u in range(3):
        for i in range(6):
            p = (-30 + i * 34 + u * 6, -110 - u * 62 + i * 10); B.lavur(leg(sp(rund(0, 0, 20 * g, 8) * [1.4, .7]), *f([p])[0], 1, w - 76), [(UMBRA, 1), (SIENA, .5)], .42, rand=1.2)
    B.krepp(vorn)
    B.lavur(fern, [(PAYNE, 1), ("#8f8f9c", 1), (UMBRA, .5)], .85, [(*f([(-260, -470)])[0], 70 * g, SCHWARZ, 1.1)], rand=.8)
    for p in ([(-60, -90), (-150, -260), (-270, -490)], [(-40, -100), (-110, -240), (-190, -390)]):
        B.lavur(rohr(spline(f(p), 8), (1, 7 * g, 3)), SCHWARZ, .8, franse=.4)
    B.lavur(leib, [("#cbb59c", 1), ("#e2d3bd", 1), (UMBRA, .5)], .8, [(*f([(120, -30)])[0], 90 * g, UMBRA, 1.1), (*f([(40, 80)])[0], 80 * g, "#f0e6d4", 1)], rand=.8, wolke=.4)
    B.krepp(leib)
    for p in ([(140, -10), (290, 20), (370, 44)], [(140, 16), (290, 50), (360, 84)], [(140, 40), (270, 78), (330, 112)]):
        B.pinsel(f(p), (30 * g, 32 * g, 12 * g), [(SEPIA, 1), (SCHWARZ, .7)], .95, rand=.7)
    B.krepp(None, weg=True)
    for i in range(7):
        q = f([(-96 + i * 34, 20), (-84 + i * 34, 48), (-92 + i * 34, 76)]); B.pinsel(q, (3, 9 * g, 3), [(UMBRA, 1), (SEPIA, .5)], .65, franse=.5)
    hals = spline(f([(-90, -20), (-206, -70), (-318, -54), (-404, 2)]), 14)
    B.lavur(rohr(hals, (118 * g, 72 * g, 50 * g, 50 * g)), [(UMBRA, 1), ("#9a7a5c", 1), (SEPIA, .5)], .92, [(*f([(-380, -6)])[0], 50 * g, SEPIA, 1)], rand=.8, verlauf=(*f([(-90, -20)])[0], *f([(-180, -60)])[0], .2, 1))
    kopf = f(sp([(-372, -24), (-418, -32), (-454, -2), (-452, 30), (-416, 40), (-378, 28)])); B.lavur(kopf, [(SEPIA, 1), (UMBRA, 1)], .8, rand=.6)
    B.lavur(f([(-448, -4), (-528, 40), (-516, 50), (-442, 34)]), [(ORANGE, 1), ("#e5692c", .8)], 1.1, rand=.8, franse=.4); auge(B, *f([(-424, -2)])[0], 8.5 * g)
    for p in ([(-10, 80), (-60, 140), (-130, 170)], [(50, 90), (10, 170), (-50, 218)]):
        B.pinsel(f(p), (22 * g, 13 * g, 12 * g), [(ORANGE, 1), (SIENA, .7)], 1.0, rand=.8)
        e = np.array(p[2]); B.lavur(f(np.array([(8, -8), (-56, -30), (-50, -4), (-66, 14), (-42, 26), (-36, 46), (4, 14)]) + e), [(ORANGE, 1), ("#e5692c", .8)], 1.0, rand=.9, franse=.6)
    return [fern, leib, rohr(hals, (110 * g, 66 * g, 46 * g, 46 * g)), kopf, f([(180, -30), (380, 40), (330, 120), (180, 60)])]


def hirsch(B):
    """Steht vor einem und schaut einen an"""
    r = B.r
    # Geweih
    for s in (-1, 1):
        f = lambda p: np.array(p, float) * [s, 1] + [488, 0]
        for p, b in (([(38, 470), (86, 400), (168, 330), (212, 230), (182, 96)], (32, 27, 24, 18, 5)), ([(64, 424), (66, 340), (40, 262)], (20, 15, 4)), ([(176, 322), (252, 272), (286, 186)], (19, 14, 4)), ([(212, 226), (262, 160), (262, 92)], (15, 11, 3))):
            B.pinsel(f(p), b, [(UMBRA, 1), ("#9a7452", 1), (SEPIA, .7)], .95, [(*f([p[-1]])[0], 46, "#d8c19a", 1)], rand=.9, franse=.9)
        B.krepp([rohr(spline(f(p), 10), b) for p, b in (([(38, 470), (86, 400), (168, 330), (212, 230), (182, 96)], (30, 26, 23, 17, 5)),)])
        o = f(sp([(58, 512), (112, 444), (206, 418), (236, 436), (204, 498), (128, 546), (72, 552)])); B.lavur(o, [(SIENA, 1), ("#c98a5a", 1)], .9, rand=.9); B.lavur(f(sp([(90, 512), (136, 462), (204, 440), (190, 482), (128, 524)])), [("#8a5a4c", 1), (ROSE, .4)], .7, verloren=.3); B.krepp(o)
    kopf = sp([(412, 486), (446, 448), (488, 438), (530, 448), (564, 486), (566, 560), (544, 640), (530, 706), (488, 728), (446, 706), (432, 640), (410, 560)])
    B.lavur(kopf, [("#cf8a52", 1), (SIENA, 1), (OCKER, .7)], .9, [(488, 480, 70, UMBRA, 1.15), (488, 620, 46, "#e8c89a", 1.1), (430, 560, 40, SIENA, 1), (488, 690, 50, "#f0ddc0", 1.1)], rand=.9, wolke=.35)
    B.lavur(sp([(446, 672), (470, 656), (506, 656), (530, 672), (522, 708), (488, 724), (454, 708)]), "#8c6a58", .35, verloren=.6)
    B.klecks(sp([(462, 664), (488, 656), (514, 664), (506, 684), (488, 694), (470, 684)], 6), .95); B.deckweiss(rohr(spline([(474, 666), (488, 662), (498, 665)], 6), (2, 5, 2)), .6); B.feder([(488, 692), (488, 706)], 3); B.feder([(462, 708), (488, 712), (514, 706)], 3.2)
    for s in (-1, 1):
        x = 488 + s * 56; B.lavur(rund(x, 560, 24), SEPIA, .5, weich=6); B.klecks(leg(sp(rund(0, 0, 15, 10) * [1.15, .95]), x, 560, 1, s * 20)); B.deckweiss(rund(x + 5, 554, 4.5, 12), 1); B.feder([(x - 24, 560 + s * 4), (x, 541), (x + 24, 560 - s * 4)], 3.4, zitter=.4)
    haare(B, kopf, [(488, 480, 270), (430, 560, 120), (546, 560, 60), (488, 640, 90)], 46, (10, 26), 3, [SEPIA, SIENA], .6)
    B.krepp(kopf)
    hals = sp([(420, 620), (394, 760), (356, 900), (338, 1040), (376, 1160), (488, 1206), (600, 1160), (638, 1040), (620, 900), (582, 760), (556, 620)])
    B.lavur(hals, [("#cf8a52", 1), (SIENA, 1), (OCKER, .8)], .88, [(488, 770, 90, "#f0dcb8", 1.1), (390, 1000, 110, SIENA, 1.15), (590, 980, 100, UMBRA, 1.1), (488, 1120, 90, "#a8643c", 1), (488, 920, 70, "#dca468", 1)], rand=.7, wolke=.45, blueten=2, trocken=.10)
    haare(B, hals, [(488, 760, 90), (380, 900, 110), (600, 900, 70), (488, 1160, 90)], 150, (22, 52), 4.6, [SEPIA, SIENA, "#e8c89a"], .5)
    for s in (-1, 1):
        x = 488 + s * 78; p = [(x, 1090), (x + s * 6, 1240), (x - s * 2, 1330), (x + s * 4, 1446)]
        B.pinsel(p, (104, 46, 32, 34), [(SIENA, 1), ("#b9794a", 1), (UMBRA, .6)], .9, [(p[2][0], p[2][1], 50, UMBRA, 1), (p[3][0], p[3][1], 44, SCHWARZ, 1.2)], rand=.7, verlauf=(x, 1100, x, 1190, 0, 1))
        for k in (-1, 1):
            B.lavur(np.array([(k * 2, -24), (k * 19, -20), (k * 21, 16), (k * 3, 18)]) + [x + s * 4, 1452], SCHWARZ, 1.1, franse=.5)
    B.krepp([hals] + [rohr(spline([(488 + s * 78, 1090), (488 + s * 84, 1240), (488 + s * 76, 1330), (488 + s * 82, 1450)], 10), (84, 44, 32, 34)) for s in (-1, 1)])
    leib = sp([(560, 830), (680, 812), (780, 860), (830, 960), (820, 1090), (760, 1180), (660, 1200), (580, 1160)])
    for p in ([(780, 1080), (806, 1210), (776, 1310), (788, 1410)], [(680, 1130), (696, 1230), (676, 1320), (684, 1420)]):
        B.pinsel(p, (112, 44, 28, 30), [(UMBRA, 1), (SIENA, 1)], .85, [(p[3][0], p[3][1], 40, SCHWARZ, 1.2)], rand=.7, verlauf=(*p[0], p[0][0], p[0][1] + 80, 0, 1)); B.lavur(np.array([(-17, -20), (17, -20), (20, 16), (-20, 16)]) + [p[3][0], p[3][1] + 4], SCHWARZ, 1.1, franse=.6)
    alt = B.frei.copy(); B.krepp([sp(rund(x, y, R, 8), 5) for x, y, R in ((690, 870, 15), (750, 900, 16), (790, 960, 14), (670, 930, 16), (730, 970, 17), (780, 1030, 14), (690, 1010, 15), (740, 1060, 15), (664, 1080, 13))])
    B.lavur(leib, [("#c17a46", 1), (SIENA, 1), (UMBRA, .6)], .92, [(800, 1000, 90, UMBRA, 1.1), (700, 860, 70, "#dca468", 1), (660, 1160, 80, "#8a6a7e", .8)], rand=.8, wolke=.45, blueten=1); B.frei = alt
    B.lavur(sp([(812, 900), (846, 880), (862, 930), (836, 970)]), [(SEPIA, 1), (SIENA, .6)], .9)
    B.krepp([leib])


def schwalbe(B, x, y, g=1., w=0.):
    """Von unten gesehen, steigt auf"""
    f = lambda p: leg(np.array(p, float), x, y, g, w); aus = []
    for s in (-1, 1):
        m = lambda p: f(np.array(p, float) * [s, 1])
        for p in ([(14, 130), (44, 290), (112, 520)], [(8, 130), (22, 230), (50, 330)]):
            B.pinsel(m(p), (34 * g, 24 * g, 9 * g, 3), [(INDIGO, 1), (SCHWARZ, .8)], 1.05, rand=.6)
        q = m(sp([(40, -112), (150, -166), (280, -130), (400, -14), (486, 160), (384, 96), (292, 56), (214, 44), (126, 22), (48, 22)]))
        B.lavur(q, [(INDIGO, 1), ("#2f4fa0", 1), (SCHWARZ, .7)], 1.05, [(*m([(150, -90)])[0], 100 * g, ULTRA, 1), (*m([(430, 60)])[0], 90 * g, SCHWARZ, 1.15), (*m([(250, -60)])[0], 60 * g, VIOLETT, .7)], rand=.8, wolke=.5, blueten=1); aus.append(q)
        for p in ([(90, -60), (270, -20), (460, 140)], [(80, -30), (220, 10), (370, 84)], [(70, -6), (180, 20), (280, 48)]):
            B.lavur(rohr(spline(m(p), 8), (1, 6 * g, 2)), SCHWARZ, .7, franse=.3)
    leib = f(sp([(0, -196), (40, -164), (62, -84), (58, 40), (36, 140), (12, 204), (-12, 204), (-36, 140), (-58, 40), (-62, -84), (-40, -164)])); B.deckweiss(leib, 1); B.lavur(leib, [("#f1e2cf", 1), ("#e4dfe6", 1)], .42, [(*f([(30, 60)])[0], 50 * g, SCHATTEN, 1)], rand=1.3)
    B.lavur(f(sp([(0, -214), (38, -188), (50, -140), (20, -120), (-20, -120), (-50, -140), (-38, -188)])), [(INDIGO, 1), (SCHWARZ, .6)], .9); B.deckweiss(f(sp([(0, -184), (26, -166), (36, -120), (0, -92), (-36, -120), (-26, -166)])), 1, "#f8dccb")
    B.lavur(f(sp([(0, -184), (26, -166), (36, -120), (0, -92), (-36, -120), (-26, -166)])), [(ZINNOBER, 1), (KARMIN, .8), (SIENA, .5)], 1.05, rand=.8); B.pinsel(f([(-60, -84), (0, -66), (60, -84)]), (16 * g, 24 * g, 16 * g), [(INDIGO, 1), (SCHWARZ, .7)], 1.05)
    B.klecks(f([(-9, -208), (0, -240), (9, -208)])); [B.klecks(rund(*f([(s * 31, -176)])[0], 5.5 * g, 12)) for s in (-1, 1)]
    return aus + [leib]


def dichter(B):
    """Geht gebeugt gegen den Regen, den Schirm vor sich"""
    r = B.r
    d = lambda p: leg(np.array(p, float), 396, 500, 1.06, -21)
    rand = spline([(330, 70), (232, 34), (110, 62), (0, 30), (-110, 62), (-232, 34), (-330, 70)], 10); dach = np.concatenate([spline([(-330, 70), (-272, -60), (-140, -150), (0, -184), (140, -150), (272, -60), (330, 70)], 14), rand[1:-1]])
    ring = np.concatenate([spline([(-262, 20), (-130, -40), (0, -66), (130, -40), (262, 20)], 10), spline([(236, -28), (120, -86), (0, -110), (-120, -86), (-236, -28)], 10)])
    alt = B.frei.copy(); B.krepp(d(ring))
    B.lavur(d(dach), [(ZINNOBER, 1), (KARMIN, .9), ("#ee6a3c", .8)], 1.05, [(*d([(-180, -60)])[0], 110, ORANGE, 1), (*d([(200, 10)])[0], 100, "#8e1733", 1.1), (*d([(0, -140)])[0], 70, KARMIN, 1)], rand=.9, wolke=.45, blueten=2); B.frei = alt
    for x in (-330, -232, -110, 0, 110, 232, 330):
        B.feder(d([(0, -184), (x * .62, -92 + abs(x) * .10), (x, 70 if abs(x) in (110, 330) else 34)]), 3.6, zitter=.6)
    B.klecks(d([(-9, -180), (-6, -214), (6, -214), (9, -180)])); B.krepp(d(dach))
    stiel = d([(0, 40), (0, 260), (4, 400)]); B.pinsel(stiel, (11, 11, 12), [(UMBRA, 1), (SEPIA, 1)], 1.05, franse=.4); B.krepp(rohr(spline(stiel, 8), (10, 10)))
    # Hand und vorderer Ärmel
    hand = sp(rund(*d([(4, 352)])[0], 27, 8)); B.lavur(hand, [("#eab793", 1), ("#dd9a7a", .7)], .9, rand=1.1); B.krepp(hand)
    arm = sp([(636, 806), (600, 790), (560, 830), (520, 850), (500, 890), (520, 960), (566, 1060), (640, 1100), (704, 1040), (716, 920)])
    B.lavur(arm, [(COELIN, 1), (ULTRA, .9), ("#a9c6e6", .7)], .95, [(600, 1030, 70, INDIGO, 1), (620, 850, 60, "#bcd6ee", 1)], rand=.9, wolke=.45); [B.feder(p, 3, zitter=.6) for p in ([(600, 850), (592, 940), (620, 1050)], [(660, 850), (670, 940), (668, 1040)], [(504, 888), (530, 900), (560, 884)])]; B.krepp(arm)
    # Kopf im Profil, hoher schwarzer Hut
    hut = sp([(566, 640), (580, 560), (620, 480), (676, 470), (700, 510), (690, 590), (684, 650), (626, 662)]); B.lavur(hut, [(SCHWARZ, 1), (INDIGO, .7)], 1.1, [(650, 540, 50, PAYNE, .9)], rand=.6, wolke=.5); B.krepp(hut)
    kopf = spline([(690, 650), (700, 710), (680, 760), (640, 786), (596, 782), (574, 766), (578, 752), (566, 744), (572, 730), (552, 716), (568, 690), (568, 652), (600, 640), (650, 640)], 5, True)
    B.lavur(kopf, [("#efc3a0", 1), ("#e7ab88", .8)], .8, [(610, 730, 26, "#e08a7c", .9)], rand=1.1, wolke=.3); B.lavur(sp([(690, 640), (716, 690), (700, 750), (672, 730), (664, 680), (640, 650)]), [(SCHWARZ, 1), (INDIGO, .6)], 1.0)
    B.feder([(584, 694), (596, 701), (610, 697)], 4, zitter=.3); B.feder([(580, 672), (598, 665), (616, 672)], 4.6, zitter=.3); B.feder([(574, 745), (590, 748)], 3, zitter=.3); B.feder([(646, 696), (656, 690), (658, 710), (648, 718)], 2.6, zitter=.3); B.krepp([kopf, sp([(690, 640), (716, 690), (700, 750), (672, 730)])])
    # Gewand, vom Wind nach rechts gezogen
    kragen = rohr(spline([(606, 790), (640, 800), (690, 780)], 8), (16, 22, 14)); B.lavur(kragen, SCHATTEN, .4, rand=1.3); B.krepp(kragen)
    kleid = sp([(640, 794), (716, 806), (772, 900), (806, 1020), (880, 1130), (930, 1210), (850, 1250), (800, 1300), (640, 1322), (500, 1300), (480, 1180), (520, 1040), (560, 900)])
    B.lavur(kleid, [(INDIGO, 1), (ULTRA, 1), (VIOLETT, .8)], 1.0, [(560, 1200, 120, INDIGO, 1.15), (820, 1150, 110, "#8fa6dc", 1), (720, 900, 90, VIOLETT, 1), (700, 1230, 90, TUERKIS, .8)], rand=.8, wolke=.5, blueten=3)
    for p in ([(716, 1090), (740, 1190), (730, 1300)], [(620, 1110), (610, 1210), (620, 1310)], [(780, 1010), (830, 1120), (900, 1200)], [(540, 1080), (530, 1190), (550, 1296)]):
        B.lavur(rohr(spline(p, 8), (2, 9, 3)), SCHWARZ, .6, franse=.5)
    for x, y in ((590, 1150), (680, 1180), (770, 1100), (660, 1270), (780, 1230), (560, 1250)):
        for w in range(0, 360, 72):
            B.deckweiss(rund(*pol(11, w, x, y), 6.5, 10), .8, "#f3e6f4")
    B.krepp(kleid)
    hose = [(520, 1290), (640, 1316), (790, 1294), (778, 1392), (660, 1404), (646, 1350), (620, 1404), (510, 1390)]; B.lavur(sp(hose, 6), [(OCKER, 1), (SIENA, .8)], .9, rand=.9, wolke=.4); B.krepp(sp(hose, 6))
    for x in (560, 716):
        B.pinsel([(x, 1388), (x - 4, 1424)], (22, 18), "#e7ab88", .9); B.lavur([(x - 58, 1420), (x + 44, 1418), (x + 42, 1438), (x - 56, 1440)], [(SEPIA, 1), (UMBRA, .7)], 1.05); [B.lavur([(x + a, 1438), (x + a + 15, 1438), (x + a + 13, 1464), (x + a + 1, 1464)], SEPIA, 1.05) for a in (-40, 14)]


def frosch(B, x, y, g=1.):
    """Sitzt am Wasser und schaut zum Weidenzweig hinauf"""
    f = lambda p: np.array(p, float) * g + [x, y]
    gr = [(SAFT, 1), ("#6f9a3c", 1), (TANNE, .6)]
    schenkel = f(sp([(-70, 10), (-118, -30), (-104, -84), (-50, -96), (4, -60), (6, 0), (-30, 24)])); leib = f(sp([(-96, -60), (-70, -130), (-10, -190), (44, -236), (100, -250), (124, -214), (108, -160), (70, -90), (50, -20), (-20, 10), (-80, 0)]))
    B.lavur(leib, gr, .95, [(*f([(-50, -110)])[0], 60 * g, TANNE, 1.1), (*f([(50, -70)])[0], 50 * g, "#e6e0a0", 1.1)], rand=.8, wolke=.4); B.lavur(schenkel, gr, .8, [(*f([(-80, -50)])[0], 46 * g, TANNE, 1.1)], rand=1.0)
    B.pinsel(f([(50, -80), (80, -30), (64, 20)]), (32 * g, 20 * g, 15 * g), gr, .95, rand=.9)
    for a, b in (((64, 18), ((92, 26), (80, 36), (56, 38))), ((-34, 20), ((20, 30), (6, 40), (-20, 42)))):
        for q in b:
            B.pinsel(f([a, q]), (12 * g, 5 * g), gr, 1.0, franse=.3)
    B.lavur(f(rund(66, -244, 22, 20)), gr, .9, rand=1.0); B.deckweiss(rund(*f([(70, -248)])[0], 14 * g), 1, GELB); auge(B, *f([(73, -250)])[0], 8.5 * g); B.feder(f([(122, -210), (90, -196), (66, -204)]), 3, zitter=.4)
    for p in ((-60, -120), (-30, -150), (-84, -84), (-20, -110), (-96, -40), (-60, -60)):
        B.lavur(f(sp(rund(*p, 9, 7), 5)), TANNE, .7, rand=.8)
    return [leib, schenkel]


def phoenix(B):
    """Sitzt oben auf dem Ast und lässt den Schweif bis zum unteren Rand fallen"""
    r = B.r; bunt = [("#d8452f", ORANGE), ("#2f8f8a", SAFT), (ULTRA, VIOLETT), (OCKER, GELB), (MAGENTA, VIOLETT), ("#d8452f", GELB), (TUERKIS, ULTRA)]
    # Kopf, Hals
    kopf = sp([(392, 196), (440, 176), (486, 196), (498, 236), (470, 268), (420, 270), (388, 240)]); B.lavur(kopf, [(ZINNOBER, 1), (KARMIN, .8)], 1.0, [(440, 250, 30, GELB, 1)], rand=.9)
    B.lavur(sp([(490, 206), (540, 210), (580, 250), (566, 262), (530, 240), (492, 240)], 7), [(OCKER, 1), (GELB, .8)], 1.0, rand=1.); B.feder([(494, 226), (530, 228), (566, 252)], 2.8, zitter=.3); auge(B, 462, 218, 9.5); B.feder([(444, 216), (462, 204), (482, 214)], 3.2, zitter=.3)
    B.lavur(sp([(470, 266), (494, 262), (504, 300), (486, 326), (470, 300)]), KARMIN, 1.0, rand=.9)
    for p, c in (([(430, 184), (396, 120), (330, 84)], ZINNOBER), ([(442, 178), (430, 104), (386, 44)], TUERKIS), ([(456, 178), (470, 104), (456, 36)], OCKER)):
        B.pinsel(p, (7, 6, 4), [(c, 1)], .95, franse=.4); B.lavur(leg(sp(rund(0, 0, 19, 8) * [1.3, .8]), *p[-1], 1, 230), [(c, 1), (GELB, .4)], 1.0, rand=1.0); B.lavur(rund(*p[-1], 7, 12), INDIGO, .9)
    B.krepp(kopf)
    hals = spline([(446, 240), (392, 320), (372, 420), (420, 540)], 14); hf = rohr(hals, (64, 74, 104, 170)); B.lavur(hf, [(ORANGE, 1), (GELB, 1), (ZINNOBER, .8)], .95, [(430, 280, 60, ZINNOBER, 1.1), (370, 400, 70, "#e9a53a", 1), (400, 500, 80, KARMIN, 1)], rand=.8, wolke=.45)
    for i in range(26):
        u = r.uniform(.12, .85); q = hals[int(u * (len(hals) - 1))] + [r.normal(0, 20 + 30 * u), 0]; B.lavur(rohr(spline([q, q + [-6, 18], q + [-2, 38]], 6), (2, 10, 3)), r.choice([KARMIN, ZINNOBER, SIENA]), .6, franse=.3)
    # Flügel, vorn
    fl = sp([(392, 480), (470, 440), (560, 470), (650, 560), (730, 690), (760, 800), (690, 770), (600, 720), (500, 670), (420, 590)])
    B.krepp(fl); leib = sp([(330, 470), (400, 440), (520, 460), (610, 560), (640, 680), (580, 760), (470, 760), (380, 690), (330, 580)]); B.lavur(leib, [(ZINNOBER, 1), (KARMIN, 1), (ORANGE, .7)], .98, [(390, 560, 80, ORANGE, 1), (480, 730, 80, "#8e1733", 1.1)], rand=.8, wolke=.45, blueten=1); B.krepp(None, weg=True)
    B.lavur(fl, [(TUERKIS, 1), (ULTRA, .9), (SAFT, .5)], .9, [(440, 510, 80, GELB, 1.1), (540, 560, 80, "#3a8f86", 1), (720, 750, 90, INDIGO, 1.2), (640, 660, 70, VIOLETT, 1)], rand=.9, wolke=.45)
    for i in range(7):
        a = [(430 + i * 20, 486 + i * 6), (540 + i * 14, 560 + i * 12), (742 - i * 34, 786 - i * 18)]; B.lavur(rohr(spline(a, 10), (1, 8, 7, 2)), INDIGO, .75, franse=.4, rand=.3)
    for u in range(3):
        for i in range(5):
            B.lavur(leg(sp(rund(0, 0, 17, 8) * [1.3, .75]), 430 + i * 32 + u * 22, 500 + i * 12 + u * 34, 1, 40), [(OCKER, 1), (TUERKIS, .6)], .6, rand=1.3)
    for x in (470, 540):
        B.pinsel([(x, 750), (x + 4, 800), (x - 4, 838)], (18, 12, 11), [(OCKER, 1), (SIENA, .7)], 1.0); [B.pinsel([(x - 4, 832), (x - 4 + d, 858)], (10, 5), SIENA, 1.0, franse=.3) for d in (-30, -4, 24)]
    vorn = [kopf, hf, leib, fl]; B.krepp(vorn)
    # Schweif
    bahnen = ([(560, 700), (660, 860), (610, 1060), (700, 1260), (640, 1470)], [(520, 720), (560, 900), (460, 1080), (520, 1280), (430, 1500)], [(600, 690), (770, 830), (760, 1030), (870, 1190), (840, 1380)], [(480, 730), (440, 900), (320, 1060), (350, 1230), (250, 1400)], [(620, 680), (840, 780), (900, 930), (920, 1090)], [(450, 720), (360, 840), (200, 960), (170, 1120)])
    for p, (c1, c2) in zip(bahnen, bunt):
        c = spline(p, 26); n = len(c); e = c[-1]; aug = [sp(rund(0, 0, R, 9) * [.8, 1.15] + e + [0, 12], 6) for R in (52, 32, 16)]
        B.lavur(aug[2], [(INDIGO, 1)], 1.1); B.krepp(aug[2]); B.lavur(aug[1], [(c2, 1), (GELB, 1)], .9, rand=1.); B.krepp(aug[1]); B.lavur(aug[0], [(c1, 1), (c2, .5)], .95, rand=1.); B.krepp(aug[0])
        fed = []
        for j in range(5, n - 6, 2):
            t = c[min(j + 1, n - 1)] - c[j - 1]; w = math.degrees(math.atan2(t[1], t[0])); u = j / n; L = (26 + 34 * math.sin(math.pi * min(u * 1.05, 1)))
            for s in (-1, 1):
                fed.append(rohr(spline([c[j], pol(L * .6, w + s * 40, *c[j]), pol(L * r.uniform(.85, 1.15), w + s * 26, *c[j])], 5), (2, 8, 6, 1)))
        B.lavur(fed, [(c1, 1), (c2, .9)], .9, [(*c[int(n * u)], 70, k, 1) for u, k in ((.25, c1), (.5, c2), (.75, c1))], rand=.6, franse=.5, wolke=.45); B.lavur(rohr(c, (16, 9, 8, 6)), [(c1, 1), (SEPIA, .7)], 1.0, franse=.4); B.krepp(rohr(c, (12, 54, 66, 40)))


# ---------------------------------------------------------------- die 48 Karten
def m01(B, art, n):
    if art == "hikari":
        kranich(B)
    elif art == "tanzaku":
        band(B, 690, ROTBAND, 1, neig=-10); q = zapfen(B, 330, 690, 1.05, 12) + zapfen(B, 200, 780, .95, -8); B.krepp(q)
        aeste(B, (([(-30, 250), (130, 330), (280, 470), (430, 540)], (60, 46, 32, 12)), ([(140, 340), (150, 500), (110, 680), (150, 860)], (34, 26, 18, 8)), ([(290, 480), (320, 560), (330, 630)], (18, 12, 8))), False)
        for x, y, R, w in ((120, 300, 170, -90), (250, 430, 170, -60), (420, 536, 170, -10), (400, 530, 150, 90), (270, 460, 150, -130), (60, 300, 150, 120), (140, 560, 150, 10), (120, 660, 160, 170), (150, 850, 180, 80), (140, 840, 160, 190), (150, 850, 160, 0)):
            nadeln(B, x, y, R, w, 130, 30)
        B.spritzer(300, 1180, 16, 120, [TANNE, OLIV, TUERKIS], 9)
    elif n == 1:
        q = zapfen(B, 430, 930, 1.5, -14) + zapfen(B, 590, 860, 1.25, 16); B.krepp(q)
        aeste(B, (([(-30, 1360), (180, 1190), (380, 960), (600, 760), (790, 440)], (84, 66, 50, 34, 10)), ([(380, 960), (330, 760), (210, 600)], (38, 26, 10)), ([(190, 1180), (400, 1180), (600, 1240)], (36, 24, 10)), ([(600, 760), (760, 760), (860, 800)], (28, 18, 8))), False)
        for x, y, R, w in ((790, 440, 240, -60), (760, 500, 210, -170), (770, 500, 210, 10), (210, 600, 230, -110), (240, 640, 190, 170), (230, 630, 200, -20), (600, 1240, 220, 20), (560, 1230, 190, 110), (560, 1220, 180, -60), (860, 800, 200, 30), (840, 790, 180, -60), (600, 740, 190, -100)):
            nadeln(B, x, y, R, w, 130, 36, 6)
        fleck(B, 520, 720, 400, 420, ["#cfe3dc", "#dbe6ee", "#ece7cc"], .42); B.spritzer(770, 1180, 18, 120, [TANNE, OLIV, SIENA], 10)
    else:
        aeste(B, (([(1000, 60), (820, 200), (640, 300), (430, 560), (380, 900)], (70, 54, 42, 28, 10)), ([(640, 300), (760, 520), (800, 760)], (30, 22, 8)), ([(820, 200), (600, 130), (420, 150)], (28, 20, 8))), False)
        for x, y, R, w in ((380, 900, 300, 95), (385, 860, 260, 175), (390, 850, 260, 10), (420, 640, 220, 190), (430, 620, 220, -10), (800, 760, 260, 85), (796, 720, 220, 0), (790, 710, 220, 170), (420, 150, 220, 185), (440, 150, 180, 110), (600, 140, 180, 80)):
            nadeln(B, x, y, R, w, 126, 40, 6.5)
        q = zapfen(B, 560, 560, 1.3, 20); B.spritzer(560, 1320, 22, 150, [TANNE, OLIV, "#2f5560"], 10)


def m02(B, art, n):
    zweig = lambda *a: aeste(B, a)
    if art == "tane":
        q = pflaume(B, 804, 1180, 104) + pflaume(B, 900, 900, 78) + pflaume(B, 300, 1270, 88) + pflaume(B, 620, 400, 62, kipp=.75) + knospe(B, 760, 620, 24, -70) + knospe(B, 470, 1330, 24, 60) + knospe(B, 120, 880, 24, 110)
        v = grasmuecke(B, 440, 690, 1.02, 34); B.krepp(q + v)
        zweig(([(-30, 560), (180, 660), (420, 880), (640, 1040), (1000, 1230)], (40, 46, 48, 52, 66)), ([(660, 1050), (790, 900), (760, 640)], (26, 16, 8)), ([(800, 890), (900, 900)], (12, 8)), ([(400, 860), (360, 1060), (310, 1230)], (22, 14, 8)), ([(370, 1060), (440, 1200), (466, 1310)], (12, 8, 6)), ([(160, 650), (150, 760), (126, 860)], (16, 11, 7)), ([(760, 640), (700, 500), (630, 410)], (12, 9, 6)))
        fleck(B, 470, 660, 400, 400, ["#f4dcc0", "#f2d2cf", "#e3e6c0"], .5, [(.5, .3, "#f0c4c0"), (-.5, -.4, "#e9e4a8")]); B.spritzer(620, 1400, 20, 120, [KARMIN, ZINNOBER, OLIV], 10)
    elif art == "tanzaku":
        band(B, 268, ROTBAND, 2, neig=12); q = pflaume(B, 640, 300, 118) + pflaume(B, 850, 560, 96) + pflaume(B, 560, 760, 90) + pflaume(B, 800, 920, 116) + pflaume(B, 590, 1180, 92) + knospe(B, 870, 250, 24, -60) + knospe(B, 700, 560, 22, 200) + knospe(B, 900, 1140, 22, 30); B.krepp(q)
        zweig(([(1000, 1420), (800, 1260), (700, 1020), (730, 720), (740, 480), (650, 320)], (66, 52, 42, 30, 20, 8)), ([(730, 720), (600, 770)], (18, 8)), ([(740, 500), (850, 400), (872, 280)], (18, 12, 6)), ([(700, 1030), (800, 940)], (18, 10)), ([(740, 1160), (600, 1180)], (20, 8)), ([(750, 640), (850, 570)], (14, 8)), ([(800, 1260), (890, 1200), (900, 1150)], (18, 12, 6))); B.spritzer(560, 1420, 14, 100, [KARMIN, ZINNOBER], 9)
    elif n == 1:
        q = pflaume(B, 300, 380, 150) + pflaume(B, 690, 300, 120) + pflaume(B, 560, 680, 165) + pflaume(B, 250, 860, 124) + pflaume(B, 800, 960, 130) + knospe(B, 470, 220, 30, -80) + knospe(B, 860, 560, 30, -20) + knospe(B, 130, 620, 28, 190) + knospe(B, 560, 1020, 28, -40); B.krepp(q)
        zweig(([(470, 1640), (440, 1320), (500, 1060), (440, 820), (420, 560), (460, 250)], (86, 68, 52, 40, 24, 8)), ([(470, 1180), (660, 1080), (800, 980)], (40, 26, 10)), ([(450, 880), (340, 880), (260, 860)], (26, 16, 8)), ([(430, 620), (560, 440), (690, 320)], (24, 16, 8)), ([(420, 560), (300, 560), (150, 620)], (18, 12, 6)), ([(700, 1060), (840, 800), (858, 590)], (20, 12, 6)))
        fleck(B, 500, 620, 420, 440, ["#f6dfd0", "#f3d2d4", "#f4e8c4"], .45); B.spritzer(700, 1330, 20, 120, [KARMIN, ZINNOBER, UMBRA], 10)
    else:
        q = pflaume(B, 380, 560, 265, 10) + pflaume(B, 720, 1080, 205, 30) + pflaume(B, 800, 300, 120, kipp=.8) + knospe(B, 180, 1120, 46, 200) + knospe(B, 560, 1400, 42, 70); B.krepp(q)
        zweig(([(1000, 720), (760, 800), (520, 900), (300, 1120), (120, 1480), (60, 1640)], (30, 44, 56, 66, 76, 84)), ([(330, 1080), (220, 1110)], (22, 14)), ([(760, 800), (820, 560), (800, 340)], (26, 18, 8)), ([(250, 1220), (420, 1280), (540, 1370)], (28, 20, 10))); B.spritzer(300, 250, 18, 130, [KARMIN, ZINNOBER], 11)


def m03(B, art, n):
    zweig = lambda *a: aeste(B, a)
    rosa = ["#f8d6de", "#f4dfe8", "#dfe6f4"]
    if art == "hikari":
        q = kirsche(B, 250, 330, 150) + kirsche(B, 560, 200, 128) + kirsche(B, 800, 400, 144) + kirsche(B, 500, 500, 112) + kirsche(B, 110, 560, 92, kipp=.8) + kirsche(B, 850, 680, 82) + knospe(B, 360, 120, 26, -80, ((ROSE, 1), (MAGENTA, .8))) + knospe(B, 690, 560, 26, 80, ((ROSE, 1), (MAGENTA, .8))); B.krepp(q)
        zweig(([(1000, 180), (760, 250), (520, 330), (280, 440), (90, 480)], (54, 42, 32, 20, 8)), ([(760, 250), (800, 400)], (18, 8)), ([(520, 330), (510, 480)], (16, 8)), ([(540, 320), (560, 220)], (14, 8)), ([(300, 430), (110, 550)], (14, 6)), ([(400, 380), (366, 150)], (12, 6)), ([(800, 400), (790, 560), (846, 670)], (12, 9, 6)), ([(650, 290), (700, 420), (692, 530)], (12, 9, 6)))
        # Der Vorhang, vom Wind gehoben
        o = spline([(-20, 790), (240, 850), (520, 850), (760, 800), (996, 720)], 30); u = spline([(-20, 1420), (110, 1480), (230, 1400), (350, 1470), (470, 1380), (600, 1430), (720, 1310), (850, 1330), (996, 1190)], 20)
        g = lambda c, t: np.stack([np.interp(t, np.linspace(0, 1, len(c)), c[:, i]) for i in (0, 1)], -1)
        P = lambda a, v: g(o, a) * (1 - v)[:, None] + g(u, a) * v[:, None] + np.stack([26 * v * np.sin(v * 3 + a * 9), 0 * a], -1)
        N = 9; z = np.linspace(0, 1, 14)
        for i in range(7):
            a = (i + .5) / 7; m = P(np.array([a]), np.array([.13]))[0]
            bl = [leg(sp(rund(0, 0, 15, 8) * [1, 1]), *pol(17, w - 90, *m)) for w in range(0, 360, 72)]; B.lavur(bl, [(GELB, 1), ("#f0b532", .6)], 1.0, rand=.8); B.krepp(bl)
        kopf = np.concatenate([P(np.linspace(0, 1, 40), np.zeros(40)), P(np.linspace(1, 0, 40), np.full(40, .26))]); B.lavur(kopf, [(ZINNOBER, 1), (KARMIN, 1), ("#ee6a3c", .7)], 1.05, rand=.8, wolke=.5, blueten=2); B.krepp(kopf)
        for i in range(N):
            a0, a1 = i / N, (i + 1) / N; q = np.concatenate([P(np.full(14, a0), .24 + .76 * z), P(np.linspace(a0, a1, 8), np.ones(8)), P(np.full(14, a1), 1 - .76 * z)])
            if i % 2 == 0:
                B.lavur(q, [(VIOLETT, 1), ("#6a4a9a", 1), ("#a070b8", .8)], 1.1, [(*P(np.array([a1 - .03]), np.array([.9]))[0], 90, "#3f3478", 1.1)], rand=.8, wolke=.5, blueten=1)
            else:
                B.lavur(q, [("#e7e3ee", 1), ("#f1eadb", 1)], .42, rand=1.2); B.lavur(np.concatenate([P(np.full(14, a0), .24 + .76 * z), P(np.full(14, a0 + .035), 1 - .76 * z)]), SCHATTEN, .55, verloren=.5)
        B.pinsel(o[::12] - [0, 4], (9, 9), [(SEPIA, 1)], 1.0, franse=.5); fleck(B, 520, 420, 470, 330, ["#cfe2f2", "#dbe6f4", "#f4dfe8"], .5); faellt(B, 9, ((ROSE, 1), ("#f5b3c9", 1)), (60, 1480, 940, 1560)); B.spritzer(700, 1500, 10, 120, [MAGENTA, ROSE], 8)
    elif art == "tanzaku":
        band(B, 700, ROTBAND, 3, neig=-12); q = kirsche(B, 220, 250, 128) + kirsche(B, 440, 420, 104) + kirsche(B, 150, 620, 124) + kirsche(B, 400, 800, 112) + kirsche(B, 200, 1010, 104) + kirsche(B, 420, 1180, 88, kipp=.8) + knospe(B, 470, 200, 26, -60, ((ROSE, 1), (MAGENTA, .8))) + knospe(B, 90, 820, 24, 120, ((ROSE, 1), (MAGENTA, .8))) + knospe(B, 260, 1250, 24, 90, ((ROSE, 1), (MAGENTA, .8))); B.krepp(q)
        zweig(([(-30, 120), (120, 360), (290, 560), (290, 820), (330, 1040), (270, 1230)], (52, 42, 32, 24, 14, 6)), ([(190, 440), (360, 330), (456, 220)], (20, 12, 6)), ([(290, 560), (430, 430)], (16, 8)), ([(290, 600), (160, 620)], (14, 8)), ([(290, 800), (400, 800)], (14, 8)), ([(300, 900), (200, 1000)], (14, 8)), ([(320, 1040), (420, 1170)], (12, 6)), ([(290, 760), (110, 800)], (12, 6))); faellt(B, 10, ((ROSE, 1), ("#f5b3c9", 1)), (90, 1300, 560, 1520))
    elif n == 1:
        q = kirsche(B, 500, 640, 235, 8) + kirsche(B, 230, 330, 160) + kirsche(B, 760, 330, 165) + kirsche(B, 220, 1000, 140) + kirsche(B, 790, 980, 150, kipp=.86) + knospe(B, 500, 250, 32, -80, ((ROSE, 1), (MAGENTA, .8))) + knospe(B, 510, 1080, 30, 90, ((ROSE, 1), (MAGENTA, .8))); B.krepp(q)
        zweig(([(-30, 1500), (200, 1260), (480, 940), (760, 660), (1000, 540)], (80, 64, 50, 36, 26)), ([(480, 940), (350, 700), (240, 350)], (30, 22, 8)), ([(760, 660), (770, 350)], (22, 10)), ([(260, 1200), (230, 1010)], (22, 10)), ([(480, 940), (700, 1020), (790, 990)], (22, 16, 8)), ([(600, 830), (520, 560), (500, 290)], (18, 14, 6)), ([(420, 1010), (500, 1060)], (14, 8)))
        fleck(B, 500, 640, 430, 470, rosa, .5); faellt(B, 9, ((ROSE, 1), ("#f5b3c9", 1)), (420, 1240, 900, 1500)); B.spritzer(650, 1380, 12, 130, [MAGENTA, ROSE], 9)
    else:
        orte = ((260, 760, 112), (440, 860, 118), (640, 760, 112), (350, 1010, 116), (560, 1040, 122), (740, 960, 108), (470, 1210, 108), (680, 1190, 92)); q = []
        for x, y, R in orte:
            q += kirsche(B, x, y, R, kipp=.92); B.krepp(q[-5:])
        q += knospe(B, 250, 1160, 30, 120, ((ROSE, 1), (MAGENTA, .8))) + knospe(B, 860, 1110, 30, 60, ((ROSE, 1), (MAGENTA, .8))); B.krepp(q[-2:])
        ast(B, [(1000, 120), (760, 220), (500, 260), (200, 200), (-30, 260)], (74, 60, 50, 40, 30)); 
        for x, y, _ in orte + ((250, 1150, 0), (850, 1100, 0)):
            B.pinsel([(500 + (x - 500) * .06, 270), (500 + (x - 500) * .6, 480), (x, y - 20)], (10, 8, 9), [(SAFT, 1), (SIENA, .9)], .9, franse=.4)
        for x, y, L, w in ((470, 270, 260, 160), (530, 270, 250, 20), (700, 230, 170, -40), (300, 215, 180, -130)):
            blatt(B, x, y, L, w, .44, [("#a8604a", 1), (SAFT, .9), (SIENA, .7)], .85)
        B.spritzer(480, 1420, 20, 160, [MAGENTA, ROSE], 10)


def m04(B, art, n):
    def ranke(p, b, tr, bl):
        for t in tr:
            traube(B, *t)
        for t in bl:
            fieder(B, *t)
        ast(B, p, b)
    if art == "tane":
        v = kuckuck(B, 470, 820, .98, -14); B.krepp(v)
        ranke([(1000, 110), (820, 160), (640, 110), (470, 130)], (40, 32, 22, 8), ((880, 190, 500, 84), (700, 170, 320, 70), (560, 160, 200, 52)), ((780, 150, 190, 150), (640, 120, 170, 170), (900, 120, 150, 40), (500, 130, 150, 160)))
        mond = rund(270, 430, 190); B.lavur(mond, [("#f6e7ae", 1), ("#f0d690", 1)], .62, rand=.7, blueten=2, wolke=.4); B.krepp(mond)
        fleck(B, 420, 700, 440, 520, ["#c9c6e6", "#b9cbe6", "#e6d3dc"], .62, [(-.4, -.3, "#a9b1dc"), (.4, .5, "#d9cfe8")]); B.spritzer(700, 1400, 18, 130, [VIOLETT, INDIGO, SAFT], 10)
    elif art == "tanzaku":
        band(B, 290, ROTBAND, neig=10); ranke([(1000, 130), (760, 190), (560, 150), (460, 190)], (44, 34, 22, 8), ((870, 220, 900, 96), (670, 210, 620, 84), (520, 190, 340, 54)), ((790, 180, 200, 30), (660, 160, 180, 165), (920, 140, 170, -40), (540, 160, 150, 200))); B.spritzer(620, 1250, 18, 130, [VIOLETT, MAGENTA, SAFT], 9)
    elif n == 1:
        ranke([(-30, 190), (260, 150), (560, 210), (1000, 130)], (56, 46, 36, 24), ((180, 230, 640, 92), (420, 240, 1010, 112), (650, 230, 560, 84), (850, 210, 800, 98)), ((330, 170, 230, 160), (130, 180, 190, 200), (640, 200, 230, 20), (880, 160, 200, 150), (560, 190, 180, -70)))
        fleck(B, 490, 700, 430, 560, ["#ded6ee", "#d5dff0", "#eedfe6"], .42); B.spritzer(780, 1300, 18, 130, [VIOLETT, MAGENTA, ULTRA], 10)
    else:
        traube(B, 610, 330, 1020, 136, -60); traube(B, 300, 300, 420, 74, 20)
        for t in ((560, 300, 320, 200), (640, 290, 300, -20), (420, 250, 260, -140), (800, 220, 220, 60)):
            fieder(B, *t)
        ast(B, [(1000, 60), (800, 200), (600, 270), (330, 260), (120, 130)], (58, 46, 34, 20, 6)); B.pinsel([(330, 260), (190, 330), (130, 470), (210, 520), (230, 450)], (9, 8, 6, 5, 3), [(SAFT, 1), (OLIV, .8)], .9, franse=.4); B.spritzer(300, 1200, 20, 140, [VIOLETT, MAGENTA, SAFT], 10)


def m05(B, art, n):
    wasser = ["#b9dcd8", "#c6dcf0", "#d9e6c8"]
    def wellen(l):
        for x0, x1, y, b in l:
            B.pinsel([(x0, y), ((x0 + x1) / 2, y + 7), (x1, y - 4)], (4, b, b * .8, 3), [("#8fc6d4", 1), (SCHATTEN, .7), (TUERKIS, .6)], .7, trocken=.5, verloren=.25)
    if art == "tane":
        # Der Steg: zwei Bohlen, gegeneinander versetzt
        for (x0, y0, x1, y1), h in (((330, 1226, 1010, 1170), 80), ((-30, 1390, 690, 1334), 88)):
            for a in (.16, .52, .86):
                px = x0 + (x1 - x0) * a; py = y0 + (y1 - y0) * a; B.pinsel([(px, py + h * .7), (px + 2, py + h + 92)], (30, 26), [(SEPIA, 1), (UMBRA, 1)], .95, rand=.7)
            for k in range(2):
                q = [(x0, y0 + k * h * .52), (x1, y1 + k * h * .52), (x1, y1 + (k + .94) * h * .52), (x0, y0 + (k + .94) * h * .52)]; B.lavur(q, [(SIENA, 1), ("#c98a5a", 1), (UMBRA, .8)], .9 + .15 * k, [(x0 + (x1 - x0) * B.r.uniform(.2, .8), y0, 110, SEPIA, 1)], rand=.9, franse=1.3, wolke=.5)
                for j in range(4):
                    a = B.r.uniform(0, .7); xx = x0 + (x1 - x0) * a; yy = y0 + (y1 - y0) * a + (k + B.r.uniform(.2, .8)) * h * .52; B.feder([(xx, yy), (xx + 70, yy - 3), (xx + 150, yy - 11)], 2.4, zitter=.6, ton=.7)
            B.krepp([(x0, y0), (x1, y1), (x1, y1 + h), (x0, y0 + h)])
        iris(B, 610, 470, 1.08, 4, (620, 1300)); iris(B, 260, 640, .84, -8, (290, 1420))
        for p, b in (([(560, 1300), (500, 960), (420, 700)], 46), ([(660, 1300), (740, 940), (860, 700)], 48), ([(240, 1420), (170, 1000), (80, 860)], 38), ([(330, 1420), (390, 1060), (370, 860)], 36), ([(700, 1300), (800, 1060), (930, 980)], 40)):
            halm(B, p, b); B.krepp(rohr(spline(p, 12), (b * .5, b * .9, b * .5, 2)))
        wellen(((40, 300, 1290, 16), (720, 960, 1380, 20), (200, 700, 1530, 22), (640, 940, 1500, 14), (60, 300, 1556, 14))); fleck(B, 480, 760, 420, 460, wasser, .42); B.spritzer(840, 380, 12, 90, [VIOLETT, ULTRA], 9)
    elif art == "tanzaku":
        band(B, 262, ROTBAND, neig=-10); iris(B, 690, 460, 1.0, 6, (680, 1400))
        for p, b in (([(630, 1400), (560, 1080), (500, 840)], 44), ([(730, 1400), (800, 1060), (900, 760)], 50), ([(690, 1400), (720, 1120), (700, 860)], 40), ([(780, 1400), (880, 1220), (950, 1140)], 38)):
            halm(B, p, b); B.krepp(rohr(spline(p, 12), (b * .5, b * .9, b * .5, 2)))
        wellen(((470, 930, 1420, 20), (560, 840, 1460, 14))); B.spritzer(520, 300, 12, 80, [VIOLETT, ULTRA], 9)
    elif n == 1:
        iris(B, 480, 420, 1.28, -3, (490, 1420)); iris(B, 800, 860, .72, 14, (720, 1420))
        for p, b in (([(420, 1420), (330, 1060), (170, 700)], 56), ([(560, 1420), (640, 1080), (660, 760)], 52), ([(370, 1420), (230, 1200), (90, 1080)], 46), ([(640, 1420), (800, 1250), (930, 1200)], 44), ([(460, 1420), (420, 1160), (360, 920)], 44)):
            halm(B, p, b); B.krepp(rohr(spline(p, 12), (b * .5, b * .9, b * .5, 2)))
        wellen(((200, 800, 1440, 24), (100, 480, 1490, 16), (540, 900, 1496, 16))); fleck(B, 480, 660, 420, 480, wasser, .42); B.spritzer(180, 420, 14, 100, [VIOLETT, ULTRA, INDIGO], 10)
    else:
        iris(B, 490, 800, 1.86, 2, (500, 1640)); halm(B, [(330, 1640), (230, 1300), (70, 900)], 70); halm(B, [(660, 1640), (780, 1320), (930, 1060)], 66)
        kn = leg(sp([(0, 0), (-34, -70), (-26, -160), (4, -230), (30, -150), (32, -70)]), 850, 420, 1.1, 10); B.lavur(kn, [(VIOLETT, 1), (INDIGO, .8)], 1.0, rand=.9); B.pinsel([(852, 410), (870, 700), (830, 1000)], (22, 15, 14), GRUEN, .9); B.spritzer(160, 300, 18, 120, [VIOLETT, ULTRA, INDIGO], 11)


def m06(B, art, n):
    def stiele(l, bl):
        for t in bl:
            blatt(B, *t, .46, [(TANNE, 1), (SAFT, .9), ("#5b7f86", .5)], .9); 
        for p, b in l:
            B.pinsel(p, b, GRUEN, .95, rand=.7)
    if art == "tane":
        q = falter_zu(B, 690, 824, .86, 10); B.krepp(q); q = falter_offen(B, 366, 380, .96, -24, ((COELIN, 1), (ULTRA, 1), (TUERKIS, .7)), INDIGO, (("#9a8ad0", 1), (ULTRA, .8), (ROSE, .7))); B.krepp(q)
        rose(B, 540, 1130, 340); stiele([], ((280, 1290, 260, 150), (800, 1290, 240, 30), (420, 1440, 220, 110), (690, 1440, 220, 62), (250, 1040, 210, 200)))
        fleck(B, 440, 620, 440, 440, ["#f6ecc0", "#f2dccb", "#dfe8cf"], .46); B.spritzer(820, 330, 14, 100, [ULTRA, ORANGE, KARMIN], 10)
    elif art == "tanzaku":
        band(B, 262, BLAUBAND, neig=10); rose(B, 680, 590, 250); kn = sp([(640, 1120), (600, 1040), (640, 960), (710, 950), (760, 1030), (720, 1110)]); B.lavur(kn, [(KARMIN, 1), (ROSE, .8)], .95, rand=.9); B.krepp(kn)
        stiele([([(690, 800), (720, 1100), (700, 1440)], (22, 24, 28)), ([(680, 1110), (690, 1200), (710, 1290)], (18, 18, 18))], ((710, 980, 230, 24), (712, 1240, 230, 30), (706, 1300, 220, 160), (700, 900, 190, 150), (704, 1400, 170, 20))); B.spritzer(520, 300, 14, 80, [KARMIN, ROSE, BLAUBAND[0][0]], 9)
    elif n == 1:
        rose(B, 490, 620, 420); stiele([([(500, 980), (520, 1260), (490, 1640)], (30, 34, 40))], ((520, 1240, 340, 20), (510, 1330, 340, 158), (300, 980, 230, 140), (700, 980, 230, 40), (500, 1470, 230, 40))); fleck(B, 490, 660, 450, 480, ["#f6e6d0", "#f2d6d8", "#e6ead0"], .42); B.spritzer(190, 1340, 16, 110, [KARMIN, ROSE, TANNE], 10)
    else:
        rose(B, 350, 440, 270, (("#f6dfa6", 1), ("#f2c9a0", 1)), (("#fbe9d8", 1), ("#f6d3d0", 1), (ROSE, .25))); rose(B, 660, 940, 290, ((MAGENTA, 1), (KARMIN, .8)), ((MAGENTA, .7), (ROSE, 1), ("#c77fc0", .5)))
        stiele([([(380, 690), (460, 1000), (470, 1640)], (24, 28, 36)), ([(650, 1210), (600, 1400), (560, 1640)], (24, 26, 30))], ((430, 890, 250, 165), (456, 1120, 260, 150), (468, 1290, 260, 200), (600, 1400, 260, 20), (560, 1500, 220, 160), (640, 560, 200, 10))); B.spritzer(800, 300, 16, 110, [MAGENTA, ROSE, SAFT], 10)


def m07(B, art, n):
    if art == "tane":
        eber(B)
    elif art == "tanzaku":
        band(B, 268, ROTBAND, neig=10)
        for p, k, g in (([(1000, 1180), (860, 820), (740, 540), (560, 400), (500, 520)], 30, 1.25), ([(960, 1500), (820, 1180), (680, 920), (520, 800), (470, 900)], 30, 1.25), ([(1000, 700), (900, 420), (760, 250), (640, 230)], 20, 1.2)):
            klee(B, p, k, g)
        B.spritzer(560, 1250, 18, 110, [ROSE, MAGENTA, SAFT], 9)
    elif n == 1:
        for p, k, g in (([(440, 1560), (420, 1100), (460, 640), (620, 300), (800, 260)], 42, 1.45), ([(400, 1560), (300, 1200), (200, 860), (120, 640), (60, 700)], 34, 1.4), ([(480, 1560), (620, 1240), (760, 1020), (900, 980)], 28, 1.4), ([(430, 1100), (330, 700), (280, 420), (360, 250)], 28, 1.35)):
            klee(B, p, k, g)
        fleck(B, 480, 720, 420, 500, ["#f2dfe6", "#e9e6cf", "#e2e0ef"], .42); B.spritzer(760, 720, 20, 130, [ROSE, MAGENTA, VIOLETT], 10)
    else:
        for p, k, g in (([(-20, 300), (240, 180), (520, 260), (700, 560), (740, 920)], 34, 1.9), ([(-20, 620), (180, 560), (360, 700), (430, 980), (420, 1260)], 30, 1.8), ([(640, -20), (800, 120), (900, 360), (900, 620)], 20, 1.7)):
            klee(B, p, k, g)
        faellt(B, 12, ((ROSE, 1), (MAGENTA, .9)), (460, 1180, 900, 1500), (26, 40)); B.spritzer(660, 1300, 14, 130, [ROSE, MAGENTA, VIOLETT], 9)


def m08(B, art, n):
    nacht = [INDIGO, "#2b3a6b", PAYNE]
    if art == "hikari":
        q = []
        for t in ((170, 1560, 900, 150), (330, 1580, 1080, 190), (820, 1560, 860, -170), (700, 1580, 620, -120), (90, 1580, 560, 90)):
            q += susuki(B, *t, ("#ead2a0", "#dcb98c", "#e3c0b4"), 2, 1.1)
        B.krepp(q); mond = rund(510, 560, 300, 90); B.lavur(mond, [("#fbf0c4", 1), ("#f4dfa0", 1), ("#f3e6cf", .7)], .62, [(620, 680, 90, "#e6c98a", 1), (430, 450, 80, "#efdcae", 1)], rand=.6, wolke=.4, blueten=4); B.krepp(mond)
        fleck(B, 490, 640, 450, 590, nacht, 1.1, [(-.5, -.5, VIOLETT), (.5, -.3, ULTRA), (-.4, .5, "#3f7f96"), (.4, .6, "#6a5a9c")], .55, 12, .05); B.krepp(None, weg=True); B.spritzer(150, 180, 16, 80, nacht, 11)
    elif art == "tane":
        v = gans(B, 560, 840, .92, -4); B.krepp(v)
        for x, y, s in ((800, 190, .8), (900, 300, .62)):
            f = lambda p: np.array(p) * s + [x, y]; B.pinsel(f([(-110, 20), (-40, -6), (70, 10)]), (4, 26 * s, 6), [(SEPIA, 1), (PAYNE, 1)], 1.0); B.pinsel(f([(0, 0), (20, -70), (70, -120)]), (24 * s, 18 * s, 3), [(SEPIA, 1), (PAYNE, 1)], 1.0); B.pinsel(f([(-10, 0), (-30, -60), (-20, -120)]), (18 * s, 14 * s, 3), PAYNE, .8)
        q = []
        for t in ((200, 1570, 420, 90), (330, 1580, 330, 90), (800, 1570, 380, -90), (100, 1580, 300, 70)):
            q += susuki(B, *t, blaetter=2, g=.9)
        B.krepp(q); fleck(B, 480, 760, 440, 480, ["#f3c8a8", "#efb9b0", "#f4dfae"], .6, [(-.4, .4, "#e9a08c"), (.5, -.3, "#d9c0dc")]); B.spritzer(820, 1200, 14, 100, [SIENA, ORANGE, SEPIA], 9)
    elif n == 1:
        for t in ((380, 1580, 1260, 190), (480, 1580, 1040, -230), (300, 1580, 900, -130), (600, 1580, 1100, 210), (520, 1580, 760, 130)):
            susuki(B, *t, blaetter=3, g=1.35)
        fleck(B, 490, 620, 420, 480, ["#f1dcc0", "#ecd0c8", "#e6e2c6"], .42); B.spritzer(180, 1180, 18, 110, [OCKER, SIENA, OLIV], 10)
    else:
        for t in ((180, 1330, 940, 330), (330, 1360, 820, 360), (90, 1340, 640, 210), (560, 1420, 560, 260)):
            susuki(B, *t, blaetter=3, g=1.35)
        h = np.concatenate([spline([(-20, 1290), (260, 1270), (560, 1360), (1000, 1480)], 14), [(1000, 1620), (-20, 1620)]]); B.lavur(h, [(INDIGO, 1), (TANNE, .9), (PAYNE, .8)], .85, [(300, 1420, 200, VIOLETT, .7)], verloren=.3, wolke=.5, blueten=3); B.spritzer(760, 1150, 14, 110, [OCKER, SIENA, INDIGO], 10)


def m09(B, art, n):
    weiss = (("#fbe7e0", 1), ("#f3c9d0", 1), (ROSE, .5)); rot = (("#d6402c", 1), (KARMIN, 1), (ORANGE, .4))
    def stiel(p, b, bl):
        for t in bl:
            kikublatt(B, *t)
        B.pinsel(p, b, GRUEN, .95, rand=.7)
    if art == "tane":
        # Flache Schale, darin ein Zeichen und ein Blatt
        o = (470, 1170); rd_ = lambda a, b, dy=0, k=60: rund(0, 0, 1, k) * [a, b] + [o[0], o[1] + dy]
        for s in striche("寿", o[0] + 6, o[1] + 6, 190):
            p = (s - [o[0], o[1]]) * [1.25, .62] + [o[0], o[1]]; q = rohr(spline(p, 6) if len(p) > 2 else p, (16, 19, 15)); B.lavur(q, [(GELB, 1), (OCKER, .8)], 1.15, franse=.4, rand=.3); B.krepp(q)
        B.lavur(rd_(318, 108), [(ZINNOBER, 1), (KARMIN, 1), ("#ee6a3c", .7)], .92, [(300, 1130, 120, ORANGE, 1), (620, 1210, 120, "#8e1733", 1.1)], rand=.9, wolke=.45, blueten=3); B.krepp(rd_(322, 111))
        B.lavur(rd_(372, 140), [("#8e1733", 1), (KARMIN, 1)], 1.05, rand=.9, wolke=.4); B.krepp(rd_(372, 140)); bauch = np.concatenate([spline([(o[0] - 370, o[1] + 20), (o[0] - 270, o[1] + 170), (o[0] - 110, o[1] + 226), (o[0] + 110, o[1] + 226), (o[0] + 270, o[1] + 170), (o[0] + 370, o[1] + 20)], 12)]); B.lavur(bauch, [(ZINNOBER, 1), (KARMIN, 1)], 1.1, [(300, 1330, 90, ORANGE, 1)], rand=.9, wolke=.45); B.krepp(bauch)
        B.lavur([(360, 1380), (580, 1380), (610, 1446), (330, 1446)], [("#8e1733", 1), (ZINNOBER, .7)], 1.05, rand=.9)
        chrysantheme(B, 420, 440, 330); chrysantheme(B, 800, 760, 170, weiss, MAGENTA, tief=MAGENTA); stiel([(440, 760), (500, 900), (520, 1060)], (22, 20, 18), ((520, 880, 260, 196), (760, 920, 200, 70), (700, 560, 190, -30), (236, 690, 200, 140)))
        fleck(B, 480, 620, 440, 420, ["#e6dcf0", "#f2e4c8", "#dfe8d8"], .45); B.spritzer(850, 360, 14, 90, [OCKER, ZINNOBER, ORANGE], 10)
    elif art == "tanzaku":
        band(B, 262, BLAUBAND, neig=-10); chrysantheme(B, 680, 480, 250); chrysantheme(B, 740, 990, 176, rot, "#8e1733", tief="#8e1733"); stiel([(690, 720), (600, 1100), (700, 1480)], (20, 24, 28), ((620, 860, 200, 200), (610, 1180, 220, 190), (700, 1300, 230, 20), (640, 1420, 170, 170))); B.spritzer(520, 230, 14, 80, [OCKER, ORANGE, BLAUBAND[0][0]], 9)
    elif n == 1:
        chrysantheme(B, 490, 580, 420); stiel([(500, 980), (470, 1260), (500, 1640)], (30, 34, 40), ((480, 1180, 340, 164), (480, 1240, 340, 14), (486, 1440, 280, 180), (500, 1470, 260, 30))); fleck(B, 490, 660, 450, 480, ["#f3ead0", "#e6e0f0", "#e4ead4"], .42); B.spritzer(180, 1150, 16, 100, [OCKER, ORANGE, TANNE], 10)
    else:
        chrysantheme(B, 330, 420, 260, weiss, MAGENTA, tief=MAGENTA); chrysantheme(B, 660, 900, 300, rot, "#8e1733", tief="#8e1733"); chrysantheme(B, 800, 300, 130); stiel([(340, 670), (400, 1000), (520, 1640)], (24, 28, 36), ((380, 900, 270, 170), (410, 1100, 290, 190), (460, 1320, 260, 200), (640, 1230, 260, 40), (520, 1480, 230, 20), (560, 560, 180, -60))); B.pinsel([(660, 1180), (620, 1400), (560, 1640)], (24, 26, 30), GRUEN, .95); B.pinsel([(800, 420), (780, 540), (740, 640)], (14, 14, 14), GRUEN, .95); B.spritzer(180, 1380, 16, 100, [KARMIN, MAGENTA, OCKER], 10)


def m10(B, art, n):
    rot = ((ZINNOBER, 1), (ORANGE, .8), (KARMIN, .7)); gold = ((GELB, 1), (ORANGE, 1), (SAFT, .4)); dunkel = ((KARMIN, 1), ("#9c2436", 1), (ZINNOBER, .6))
    fa = ((rot, (GELB, KARMIN)), (gold, (ZINNOBER, SAFT)), (dunkel, (ORANGE, "#6a1a3a")))
    blaetter = lambda l: [ahorn(B, x, y, R, w, *((fa[i % 3][0], 1., fa[i % 3][1])), stiel=s) for i, (x, y, R, w, s) in enumerate(l)]
    zweig = lambda *a: aeste(B, a)
    if art == "tane":
        blaetter(((860, 250, 120, 120, .6), (130, 300, 104, 60, .6), (900, 560, 92, 100, 1), (110, 720, 84, 30, 1), (180, 1420, 96, 20, 1), (880, 1470, 104, 200, 1), (330, 1500, 70, 110, 1))); hirsch(B)
        fleck(B, 500, 860, 430, 470, ["#f3dcae", "#efc8a0", "#e6e0bc"], .55, [(-.5, .3, "#eab88a"), (.5, -.4, "#e9d9a0")]); boden(B, ((180, 560, 1480, 24), (480, 860, 1492, 20), (300, 700, 1530, 14)), ((OCKER, 1), (OLIV, .8), (SIENA, .5))); B.spritzer(820, 760, 10, 80, [ZINNOBER, OCKER], 9)
    elif art == "tanzaku":
        band(B, 262, BLAUBAND, neig=10); blaetter(((720, 330, 170, 150, .4), (560, 640, 130, 190, .4), (850, 700, 150, 60, .4), (640, 980, 160, 130, .4), (870, 1100, 120, 80, .4), (600, 1390, 100, 100, 1))); zweig(([(1000, 180), (860, 340), (790, 600), (760, 860), (720, 1120)], (46, 36, 26, 18, 6)), ([(860, 330), (740, 300)], (16, 8)), ([(800, 560), (640, 610)], (16, 6)), ([(770, 800), (660, 920)], (14, 6)), ([(765, 840), (860, 1040)], (12, 6)))
        B.spritzer(820, 1380, 16, 100, [ZINNOBER, ORANGE, GELB], 9)
    elif n == 1:
        blaetter(((500, 640, 260, 100, .3), (190, 380, 160, 200, .3), (560, 250, 150, -50, .3), (830, 420, 170, 20, .3), (220, 860, 160, 150, .3), (800, 900, 176, 60, .3), (470, 1130, 140, 110, .3)))
        zweig(([(1000, 700), (780, 640), (560, 480), (330, 470), (210, 400)], (52, 42, 32, 20, 8)), ([(560, 480), (520, 560), (500, 640)], (18, 12, 8)), ([(600, 510), (540, 360), (552, 262)], (20, 13, 7)), ([(780, 640), (760, 520), (820, 430)], (20, 13, 7)), ([(400, 480), (300, 640), (230, 840)], (20, 14, 7)), ([(830, 655), (850, 780), (806, 890)], (18, 13, 7)), ([(330, 590), (380, 900), (460, 1110)], (13, 10, 6)))
        fleck(B, 490, 640, 440, 500, ["#f6e2b8", "#f2cfb0", "#eadfc4"], .45); B.spritzer(640, 1330, 20, 140, [ZINNOBER, ORANGE, KARMIN], 11)
    else:
        blaetter(((430, 620, 400, 62, 1), (760, 1210, 250, 150, 1), (190, 1260, 170, 30, 1), (800, 230, 150, 110, 1))); B.spritzer(470, 1400, 22, 160, [ZINNOBER, ORANGE, GELB, KARMIN], 12)


def m11(B, art, n):
    if art == "hikari":
        dichter(B); q = frosch(B, 190, 1440, .86); B.krepp(q)
        for x, L, d in ((60, 860, 60), (150, 1060, 40), (930, 620, -30), (850, 380, -20)):
            weide(B, x, -20, L, d)
        regen(B, 46, ((60, 300, 760, 640),)); fleck(B, 480, 820, 440, 560, ["#c3d2df", "#cfd4e6", "#d3dfd8"], .55, [(-.4, -.4, "#a9bdd0"), (.4, .4, "#bcc4de")])
        for x0, x1, y, b in ((60, 420, 1490, 26), (380, 920, 1504, 24), (200, 640, 1540, 14)):
            B.pinsel([(x0, y), ((x0 + x1) / 2, y + 6), (x1, y - 4)], (4, b, b * .8, 3), [("#8fb6cc", 1), (SCHATTEN, .8)], .8, trocken=.45, verloren=.3)
    elif art == "tane":
        v = schwalbe(B, 500, 760, .92, 24); B.krepp(v)
        for x, L, d in ((90, 760, 50), (200, 480, 40), (900, 1060, -50), (790, 420, -20), (310, 300, 20)):
            weide(B, x, -20, L, d)
        regen(B, 24, y1=1400); fleck(B, 480, 820, 430, 440, ["#c9dbe6", "#d2d8ec", "#dbe6dc"], .5); B.spritzer(300, 1330, 18, 130, [INDIGO, ULTRA, SAFT], 10)
    elif art == "tanzaku":
        band(B, 290, ROTBAND, neig=10)
        for x, L, d in ((560, 1020, 60), (680, 1330, 30), (800, 1120, 20), (900, 1380, -20)):
            weide(B, x, -20, L, d, .95)
        B.spritzer(560, 1360, 16, 90, [SAFT, TANNE, TUERKIS], 9)
    else:
        bl = [(590, 470), (372, 880), (520, 872), (350, 1400), (760, 760), (604, 770), (790, 470)]; B.lavur(bl, [(GELB, 1), (ORANGE, .8)], 1.0, [(700, 520, 120, ZINNOBER, 1), (420, 860, 80, ZINNOBER, 1), (390, 1260, 120, ZINNOBER, 1)], rand=1., franse=1.2); B.krepp(bl)
        for x, L, d in ((70, 1060, 150), (190, 820, 130), (880, 1000, 120), (960, 1240, 60)):
            weide(B, x, 330, L, d, 1.0, farben=((TANNE, 1), (OLIV, 1), (SAFT, .5)))
        regen(B, 54, farbe=INDIGO, d=.8)
        wo = sp([(-20, -20), (996, -20), (996, 420), (880, 540), (720, 470), (600, 590), (440, 500), (290, 610), (150, 500), (-20, 560)]); B.lavur(wo, [(INDIGO, 1), (SCHWARZ, .9), (VIOLETT, .8)], 1.15, [(250, 300, 200, "#5a5f96", 1), (720, 260, 210, SCHWARZ, 1.1), (520, 420, 130, VIOLETT, .9)], verloren=.5, wolke=.6, blueten=6)
        fleck(B, 500, 900, 440, 460, ["#9fa9c4", "#a79fc4", "#8f9db4"], .7); B.krepp(None, weg=True); B.spritzer(480, 1470, 20, 170, [INDIGO, PAYNE, OCKER], 10)


def m12(B, art, n):
    if art == "hikari":
        phoenix(B)
        for t in ((820, 700, 200, 60), (170, 760, 190, 120), (180, 1250, 0, 0)):
            if t[3]:
                kiri(B, *t)
        rispe(B, 860, 640, 380, 20, .92); rispe(B, 120, 720, 330, -30, .85); ast(B, [(1000, 880), (760, 820), (500, 850), (250, 800), (-30, 860)], (54, 50, 46, 38, 30))
        fleck(B, 500, 760, 450, 620, ["#f6e6b0", "#f3d9b8", "#efe3c8"], .5); B.spritzer(880, 1480, 14, 80, [OCKER, ZINNOBER, TUERKIS], 10)
    elif n == 1:
        kiri(B, 500, 940, 360, 92); rispe(B, 500, 900, 740, 20, 1.15); rispe(B, 250, 860, 500, -50, .95); rispe(B, 750, 860, 500, 50, .95); kiri(B, 300, 900, 300, 158); kiri(B, 690, 900, 300, 22)
        fleck(B, 490, 560, 430, 430, ["#e6dcf0", "#f0e2d0", "#dfe6ee"], .42); B.spritzer(800, 1350, 16, 100, [VIOLETT, TANNE, OCKER], 10)
    elif n == 2:
        kiri(B, 380, 860, 330, 120); rispe(B, 330, 830, 640, -30, 1.1); rispe(B, 660, 800, 520, 40, 1.0); kiri(B, 680, 840, 310, 48)
        B.lavur(np.concatenate([spline([(-20, 1170), (260, 1130), (560, 1180), (1000, 1110)], 14), [(1000, 1620), (-20, 1620)]]), [(GELB, 1), ("#f0b532", 1), ("#f8e08a", .7)], .95, [(250, 1420, 220, ORANGE, .9), (760, 1330, 200, "#f8e08a", 1)], wolke=.5, blueten=5, verloren=.15); B.krepp(None, weg=True); B.spritzer(820, 1060, 14, 90, [OCKER, VIOLETT], 10)
    else:
        rispe(B, 480, 1060, 940, 60, 1.75); kiri(B, 420, 1080, 340, 130); kiri(B, 600, 1090, 320, 40); B.spritzer(230, 420, 16, 110, [VIOLETT, "#a98fd6", OCKER], 11)


MONATE = dict(zip(range(1, 13), (m01, m02, m03, m04, m05, m06, m07, m08, m09, m10, m11, m12)))
SAAT = {"01-hikari": 41, "07-tane": 47}


def male(k):
    m, art, *n = k.split("-")
    B = Blatt(seed=SAAT.get(k, int(m) * 100 + sum(map(ord, k))))
    MONATE[int(m)](B, art, int(n[0]) if n else 1)
    return B.fertig()


QUELLEN = """Kartendesign „Aquarell“: 48 WebP-Dateien (dazu klein/), wie mit Wasserfarben gemalt

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/aquarell.py
"""

if __name__ == "__main__":
    aufruf("aquarell", male, QUELLEN)
