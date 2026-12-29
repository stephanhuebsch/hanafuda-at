"""Kartendesign „Buntglas“: farbige Scheiben in Bleiruten, vom Licht dahinter durchleuchtet.

    python tools/kartendesigns/buntglas.py                 schreibt vendor/cards-buntglas
    python tools/kartendesigns/buntglas.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Gebaut wie ein echtes Fenster: Jede Fläche ist eine eigene Scheibe mit ihrer Nummer, und wo zwei Nummern aneinanderstoßen, liegt Blei,
an den Kreuzungen verlötet. Darum bleibt keine Fuge offen. Was zum Verbleien zu klein ist (Staubgefäße, Adern, Schrift), ist mit
Schwarzlot auf das Glas gemalt oder als farbiger Überfang eingeschmolzen. Auch der Himmel besteht aus Scheiben, in jedem Monat anders
geschnitten. Das Glas hat Schlieren, Blasen und Wellen, und das Licht ist um Sonne und Mond am stärksten. Formen aus natur.py.
Braucht numpy, scipy und pillow.
"""
import math
import haltungen
from natur import *
from werkstoff import *

KLEIN = 850  # Scheiben mit weniger Bildpunkten wären in Blei nicht zu fassen


class Fenster:
    def __init__(self, seed=0):
        self.L = np.zeros((H, W), np.int32)
        self.farbe = [np.array([.5, .5, .5], np.float32)]
        self.fein = [False]
        self.lot = np.zeros((H, W), np.float32)  # Schwarzlot
        self.r = np.random.default_rng(seed + 11)
        self.licht = [(488, 500, 700, .5)]  # x, y, Weite, Kraft

    def ton(self, c, streu=.05):
        c = hexf(c) if isinstance(c, str) else np.asarray(c, np.float32)
        return np.clip(c * self.r.normal(1, streu, 3) * self.r.normal(1, streu), .01, 1)

    def scheibe(self, m, farbe, streu=.05, fein=None, ort=(slice(None), slice(None))):
        """Neue Scheibe, wo m gilt; ort: Ausschnitt der Karte, zu dem m gehört"""
        n = m.sum()
        if n < 12:
            return
        if fein is None:  # zu klein oder zu schmal für Bleiruten
            fein = n < KLEIN or nd.distance_transform_edt(np.pad(m, 1)).max() < 10.5
        self.farbe.append(self.ton(farbe, streu))
        self.fein.append(fein)
        self.L[ort][m] = len(self.farbe) - 1
        self.lot[ort][m] = 0

    def form(self, p, farbe, streu=.05, fein=None):
        k = kasten(p, 2)
        if k:
            self.scheibe(maske_in(p, k, 1) > .5, farbe, streu, fein, (slice(k[1], k[3]), slice(k[0], k[2])))

    def male(self, p, dick=3, ton=1.):
        """Pinselstrich mit Schwarzlot, läuft an den Enden aus"""
        k = kasten(p, dick + 3)
        if not k:
            return
        x0, y0, x1, y1 = k
        im = Image.new("L", ((x1 - x0) * 3, (y1 - y0) * 3))
        d = ImageDraw.Draw(im)
        q = (gleich(p, 1.5) - [x0, y0]) * 3
        n = len(q)
        for i, (x, y) in enumerate(q):
            b = dick * 1.5 * min(1, .45 + (n - i) / max(n * .5, 1))
            d.ellipse((x - b, y - b, x + b, y + b), fill=255)
        a = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255 * ton
        o = (slice(y0, y1), slice(x0, x1))
        self.lot[o] = np.maximum(self.lot[o], a)

    def fuelle(self, p, ton=1.):
        k = kasten(p, 2)
        if k:
            o = (slice(k[1], k[3]), slice(k[0], k[2]))
            self.lot[o] = np.maximum(self.lot[o], maske_in(p, k, 3) * ton)

    def schneide(self, m, schnitte, farben, streu=.05):
        """Zerlegt die Fläche m an den Nulllinien der Schnitte in Scheiben; farben(x, y) sagt den Ton nach der Mitte"""
        k = np.zeros((H, W), np.int64)
        for j, s in enumerate(schnitte):
            k = k * 64 + (np.asarray(s).astype(np.int64) if np.asarray(s).dtype.kind == "i" else (s > 0).astype(np.int64))
        _, k = np.unique(k, return_inverse=True)
        k = k.reshape(H, W) + 1
        k[~m] = 0
        for v in range(1, k.max() + 1):
            lab, n = nd.label(k == v)
            for i, sl in enumerate(nd.find_objects(lab)):
                q = lab[sl] == i + 1
                g = q.sum()
                if g < 60:
                    continue
                cy, cx = nd.center_of_mass(q)
                self.scheibe(q, farben(cx + sl[1].start, cy + sl[0].start), streu, False, sl)

    def fertig(self, seed=0):
        L = self.L
        # Splitter unter dem Mindestmaß gehen in der größten Nachbarscheibe auf
        fein = np.array(self.fein)
        F = np.array(self.farbe)
        lab_gross = ~fein[L]
        grenze = lambda A: np.pad(A[1:] != A[:-1], ((1, 0), (0, 0))) | np.pad(A[:, 1:] != A[:, :-1], ((0, 0), (1, 0)))
        kante = grenze(L)
        # Blei nur zwischen großen Scheiben; an feinen Teilen eine gemalte Linie
        nah = nd.maximum_filter((~lab_gross).astype(np.uint8), 3) > 0
        blei_k, fein_k = kante & ~nah, kante & nah
        D = nd.distance_transform_edt(~blei_k).astype(np.float32)
        dick = 4.6 + 1.0 * rausch(90, 8 + seed)
        blei = np.clip(dick - D + .5, 0, 1)
        # Lötstellen, wo sich drei Ruten treffen
        G = np.where(lab_gross, L, 0)
        v = np.sort(np.stack([np.roll(G, z, (0, 1)) for z in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5), (4, 4), (-4, 4), (4, -4), (-4, -4))]), 0)
        zahl = 1 + (np.diff(v, axis=0) != 0).sum(0)
        lot = nd.gaussian_filter(((zahl >= 3) & (v[0] > 0)).astype(np.float32), 3.0)
        lot = np.clip(lot * 2.5 - .4, 0, 1)
        blei = np.maximum(blei, lot)
        linie = np.clip(2.1 - nd.distance_transform_edt(~fein_k), 0, 1) * .85 if fein_k.any() else 0
        # Glas: Schlieren laufen in jeder Scheibe anders
        wahl = self.r.integers(0, 3, len(F))[L]
        s = np.stack([rausch(150, 21 + seed, okt=4, sy=2.4), rausch(150, 31 + seed, okt=4, sx=2.4), rausch(120, 41 + seed, okt=4)])
        schl = np.take_along_axis(s, wahl[None], 0)[0]
        fein_r = rausch(16, 22, sx=.6, sy=2.6, okt=2)
        g = nd.gaussian_filter(F[L], (.5, .5, 0))
        vers = self.r.random(len(F)).astype(np.float32)[L]
        hell = .62 + .62 * schl + .20 * (fein_r - .5) + .16 * (vers - .5)
        g = np.clip(g, .015, 1) ** (1.55 - .75 * (schl - .2))[..., None] * hell[..., None] * 1.10
        licht = np.full((H, W), .78, np.float32)
        for x, y, r, k in self.licht:
            licht += k * np.exp(-(((XX - x) ** 2 + (YY - y) ** 2) / r ** 2))
        g *= licht[..., None]
        # Bläschen
        bl = np.zeros((H, W), np.float32)
        for _ in range(380):
            x, y, r = self.r.integers(20, W - 20), self.r.integers(20, H - 20), self.r.uniform(1.2, 3.4)
            o = (slice(y - 9, y + 9), slice(x - 9, x + 9))
            d = np.hypot(XX[o] - x, YY[o] - y)
            bl[o] += np.exp(-((d - r) / .8) ** 2) * .45 - np.exp(-(d / r) ** 2) * .16
        g *= (1 + .5 * bl)[..., None]
        gx, gy = np.gradient(nd.gaussian_filter(rausch(34, 23, okt=2), 2))
        g *= np.clip(1 + (gx + gy) * 9, .75, 1.3)[..., None]
        g *= (.62 + .38 * np.clip((D - dick) / 18, 0, 1) ** .6)[..., None]  # am Blei sitzt der Schmutz
        g *= (1 - np.clip(np.maximum(self.lot, linie), 0, 1) * .93)[..., None]
        glueh = np.stack([nd.gaussian_filter(np.minimum(g[..., i], 1.1) * (1 - blei), 14) for i in range(3)], 2)
        # Blei: runder Querschnitt, darauf kaltes Streiflicht
        z = nd.gaussian_filter(np.sqrt(np.clip(1 - (D / np.maximum(dick, 1)) ** 2, 0, 1)) + lot * .8, 1.1)
        zx, zy = np.gradient(z)
        grau = np.clip(.10 - zx * .55 - zy * .35 + .05 * rausch(9, 30), .02, 1)[..., None] * hexf("#c8cfdc")
        b = misch(g, grau, blei) + glueh * .22 * np.array([1, .96, .9], np.float32)
        # Rahmen
        p = np.clip(RAND / 26, 0, 1)
        b = misch(b, (.10 + .17 * np.sin(p * np.pi) ** 2 + .05 * rausch(14, 31))[..., None] * hexf("#c3cad8"), np.clip(26 - RAND, 0, 1))
        b = np.clip(b, 0, 4)
        b = np.where(b > .82, .82 + .18 * (1 - np.exp(-(b - .82) / .18 * .8)), b)  # helles Glas behält Zeichnung
        return bild(b ** .94)


# ---------------------------------------------------------------- Himmel: jeder Monat anders geschnitten
ALLES = np.ones((H, W), bool)


def ueber(t):
    """Farbe nach dem Zufall aus einer Reihe, benachbarte Scheiben verschieden"""
    z = [0]
    def f(x, y):
        z[0] += 1
        return t[(int(x * .013 + y * .007) + z[0]) % len(t)]
    return f


def strahlen(f, cx, cy, ringe, n, farben, ph=.13, m=ALLES, schwung=.10):
    r, w = np.hypot(XX - cx, YY - cy), np.arctan2(YY - cy, XX - cx)
    kreise = [r - k - (12 + 2 * i) * np.sin(w * (4 + i % 2) + i) for i, k in enumerate(ringe)]
    def ton(x, y):
        d = math.hypot(x - cx, y - cy)
        return farben[min(sum(d > k for k in ringe), len(farben) - 1)]
    f.schneide(m, [np.sin((w + ph + schwung * np.sin(r / 210)) * n)] + kreise, ton)


def rauten(f, farben, a=196, b=300, m=ALLES):
    u = np.floor(XX / a + YY / b + 100.25).astype(int) % 32
    v = np.floor(XX / a - YY / b + 100.25).astype(int) % 32
    f.schneide(m, [u, v], ueber(farben))


def wogen(f, farben, w=20, breit=170, quer=330, m=ALLES, hub=34):
    c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    u, v = XX * c + YY * s, -XX * s + YY * c
    v = v + hub * np.sin(u / 170 + v / 260)
    i = np.floor(v / breit + 20).astype(int)
    j = np.floor(u / quer + i * .37 + .06 * np.sin(v / 60) + 20).astype(int) % 40
    f.schneide(m, [i % 40, j], ueber(farben))


def butzen(f, farben, mitte, r=122):
    """Butzenscheiben: runde Scheiben, dazwischen Zwickel"""
    f.schneide(ALLES, [np.floor(XX / (r * 2)).astype(int), np.floor((YY - 30) / (r * 1.732)).astype(int) + 2], ueber(mitte))
    for i in range(-1, 9):
        for j in range(-1, 6):
            x, y = j * r * 2 + (i % 2) * r, 30 + i * r * 1.732
            f.form(kreis(x, y, r - 1, 60), farben[(i * 3 + j) % len(farben)], .05, False)
            f.male(kreis(x, y, r * .30, 40), 1.6, .30)


HIMMEL = {
    2: ["#b4dce8", "#88c4dc", "#d2ebe6", "#6cb0d0"], 3: ["#74b6e2", "#a3d2ee", "#5aa2d8", "#c4e2f2"], 4: ["#bfe09a", "#9ccb80", "#dcedb4", "#84bd84"], 5: ["#f9d98a", "#f4c05c", "#fceabc", "#eeb04a"],
    6: ["#2f62b8", "#4a86d0", "#244a9a", "#6aa6e0"], 7: ["#fbd29a", "#f6b67e", "#fde6bc", "#eea070"], 8: ["#1e3a8a", "#2a52b0", "#16296a", "#3565c0"], 9: ["#7a4a9a", "#9a68b8", "#5c3480", "#b08ac8"],
    10: ["#6cc6cc", "#9adcd6", "#48a8b8", "#bfe8de"], 11: ["#8fb0cc", "#b0c8dc", "#7094b8", "#c8d8e4"], 12: ["#f6c04a", "#f9d777", "#ef9f38", "#fbe9b0"]}

# ---------------------------------------------------------------- Glasfarben der Teile; mehrere: reihum
stil(ahorn="glatt")
GLAS = {
    "rachen": "#c8201c",
    "kiefer": ["#1d7a4b", "#3fa65a", "#14603f", "#4fae55", "#1f8650"], "ast": "#7a4326", "pflaume": ["#e0222a", "#f03a34", "#c8161f"], "kelch": "#5a8a3a", "kern": "#ffc93a", "staub": "#ffd95a",
    "kirsche": ["#f58ab4", "#f9a4c6", "#ee74a4"], "herz": "#e0508a", "blatt": ["#2a8a50", "#3fa65a", "#1f6e44"], "blatt2": ["#5cb458", "#7cc862"], "stiel": "#4f7a34",
    "glyzinie": ["#a58ae8", "#c4b0f6", "#8c6ed8"], "glyzinie2": ["#6a48c0", "#7c5cd0"], "iris": ["#3c3cc0", "#4f50d6"], "dom": ["#8088f0", "#9aa2f8"], "mal": "#ffd23a", "irisherz": "#b4baff",
    "schwert": ["#1f7a4a", "#2f9654", "#176040"], "schwert2": "#7cc45a", "rose0": ["#d01c3a", "#b8122e"], "rose1": ["#e63a52", "#d82a46"], "rose2": ["#f4687a", "#ec5468"], "rose3": ["#ffa4ac", "#f88c98"],
    "kleeblatt": ["#3f9a55", "#5cb45e", "#2a7e48"], "klee": ["#e23a86", "#f05c9c"], "klee2": ["#ff9cc4", "#f880b0"], "halm": "#d8b050", "wedel": ["#fff0c0", "#ffe39a"], "gras": ["#3f8a5a", "#7cb46a"],
    "kiku0": ["#f0a01c", "#f8b430"], "kiku1": ["#fbc43c", "#ffd45a"], "kiku2": ["#ffe07a", "#ffd860"], "kiku3": ["#fff0ac", "#ffe99a"], "ahorn": ["#e8321e"], "weide": ["#4a9a48", "#6cb458", "#38864a"],
    "glocke": ["#8a5ed8", "#a07cea"], "glocke2": "#4a2a9a", "knospe": ["#b698f0", "#a080e6"],
    "bein": "#4b4640", "schenkel": "#e6e6e2", "rumpf": "#ecebe4", "schweif": "#2a2f55", "deck0": ["#dfe9f2", "#f0f4f8"], "deck1": ["#fff3da", "#f8ecd2"], "hals": "#f1eee6", "halsschwarz": "#232848", "schnabel": "#f0b030", "kopf": "#232848", "krone": "#ff2a22",
    "auge": "#0c0c14", "glanz": "#ffffff", "hand": "#4a3a2c", "arm": "#6a543e", "bug": "#a08a6a", "schwanz": "#5a4838", "koerper": "#7a9a3c", "bauch": "#f6ecc4", "schwinge": "#4a7a30", "braue": "#fbf4d8", "streif": "#6a5c50",
    "falter": ["#ffc82e", "#ffb41e"], "falter2": ["#ff8a24", "#f47414"], "falterfleck": "#2a2030", "falterauge": "#3a8af0", "leib": "#2a1c24",
    "fell": "#b8702e", "fell2": "#7c4620", "huf": "#2c2018", "borste": "#5a3018", "ruessel": "#e8a890", "nase": "#1c1410", "hauer": "#fffce8", "ohr": "#9a5a28", "ohrinnen": "#f0b8a0", "wedelw": "#fffaf0", "wedelr": "#b8702e", "latz": "#fbeed2", "geweih": "#e8c88c", "schnauze": "#f4dcb4", "tupfen": "#fff6da",
    "kehle": "#f0402c", "frosch": "#6cb43a", "frosch2": "#4a8a2c", "froschbauch": "#f0f0b4", "froschfleck": "#3a6a22",
    "schirm": "#e83a28", "schirm2": "#ffeec4", "knauf": "#2a2420", "stock": "#6a4226", "fuss": "#f8f4ea", "geta": "#5a3820", "hose": "#6a50c0", "gewand": "#d8242c", "gewand2": "#a0141e", "guertel": "#ffc840", "kragen": "#fdfaf0", "saum": "#ffc840", "haut": "#fbdcb8", "haar": "#1c1a24", "ohr2": "#f0c49c", "hut": "#22202c", "hutband": "#4a4658", "mund": "#d0302c", "bart": "#1c1a24",
    "schweif2": "#3aa878", "augenring": "#ffd040", "augenkern": "#2a5ae0", "schuppe": "#ff9a30", "mantel": "#ffd050", "kamm": "#f0382c", "lappen": "#e82a24",
    "schale": "#e8281c", "schale2": "#a81018", "fussring": "#8a0c14", "schaleinnen": "#f2402c", "sake": "#ffe8b4", "tomoe": "#d8242c",
}


def setz(f, teile, farben=None, streu=.05, weg=()):
    """Setzt Teile aus natur.py ein: Flächen als Scheiben, Linien als Schwarzlot"""
    z = {}
    for t in teile:
        if t.art in weg:
            continue
        p = np.asarray(t.p, float)
        if t.breite:
            f.male(p, max(t.breite * .55, 3.2 if t.art == "fuehler" else 1.8), .9)
            continue
        c = {**GLAS, **(farben or {})}.get(t.art, "#ff00ff")
        if t.art == "schrift":
            f.fuelle(p)
            continue
        if isinstance(c, list):
            z[t.art] = z.get(t.art, -1) + 1
            c = c[z[t.art] % len(c)]
        f.form(p, c, streu)


def ruten(f, *q, farbe="#7a4326"):
    """Äste, in Längen gebrochen, wie ein Glaser sie schneiden könnte. Der erste ist der Stamm und liegt vorn, seine Zweige stoßen an ihn"""
    from scipy.spatial import cKDTree
    for p, w in reversed(q):
        r = np.asarray(rohr(p, w, rund=True))
        k = kasten(r, 2)
        if not k:
            continue
        ort = (slice(k[1], k[3]), slice(k[0], k[2]))
        m = maske_in(r, k, 1) > .5
        c = spline(p, 12)
        l = laenge(c)
        n = max(1, round(l[-1] / 260))
        ys, xs = np.where(m)
        _, i = cKDTree(c).query(np.stack([xs + k[0], ys + k[1]], 1))
        A = np.zeros(m.shape, np.int32)
        A[ys, xs] = np.minimum((l[i] / l[-1] * n).astype(int), n - 1) + 1
        for v in range(1, n + 1):
            f.scheibe(A == v, farbe, .10, None, ort)


def faecher(x, y, b, h, n=5):
    """Kiefernpolster für Glas: n Keile mit gerundetem Rand"""
    out = []
    for i in range(n):
        a0, a1 = math.pi + math.pi * i / n, math.pi + math.pi * (i + 1) / n
        p = [(x, y + h * .22)]
        for t in np.linspace(0, 1, 14):
            a = a0 + (a1 - a0) * t
            z = .86 + .22 * math.sin(math.pi * t) ** .7
            p.append((x + b * z * math.cos(a), y + h * 1.1 * z * math.sin(a) + h * .10 * (1 - abs(math.sin(a)))))
        out.append(Teil("kiefer", np.array(p), 0))
        for d in (-.22, 0, .22):
            a = (a0 + a1) / 2 + d * (a1 - a0) * 1.2
            out.append(Teil("nadel", np.array([(x + b * .30 * math.cos(a), y + h * .32 * math.sin(a) + h * .08), (x + b * .86 * math.cos(a), y + h * .94 * math.sin(a) + h * .04)]), 0, 4.5))
    return out


def bluetenrad(x, y, r, dreh, art="kiku", kraenze=((12, 1.0, .34), (10, .72, .32), (7, .44, .28))):
    """Chrysantheme aus breiten Scheiben"""
    out = []
    for k, (n, l, b) in enumerate(kraenze):
        for i in list(range(0, n, 2)) + list(range(1, n, 2)):
            w = dreh + (i + k * .5) * 360 / n
            out.append(Teil(f"{art}{k}", rund(x + r * .06 * math.cos(math.radians(w)), y + r * .06 * math.sin(math.radians(w)), w, r * l, r * b * 1.36, grund=.4), w))
            u = math.radians(w)
            out.append(Teil("rippe", np.array([(x + r * l * .45 * math.cos(u), y + r * l * .45 * math.sin(u)), (x + r * l * .86 * math.cos(u), y + r * l * .86 * math.sin(u))]), w, 3.6))
    out.append(Teil("kern", kreis(x, y, r * .17, 30), 0))
    for i in range(6):
        out.append(Teil("korn", np.array([(x + r * .08 * math.cos(i), y + r * .08 * math.sin(i)), (x + r * .09 * math.cos(i + .3), y + r * .09 * math.sin(i + .3))]), 0, 6))
    return out


def traube(x, y, l, r, neig=0):
    """Glyzinie aus rundlichen Scheiben, die nach unten kleiner werden"""
    out, reihen, v = [], [], 0.
    while v < l:  # Abstand nach der Größe, damit unten keine Lücken bleiben
        u = v / l
        g = r * (1.10 - .74 * u ** 1.2) * (.80 + .20 * min(1, u / .12))
        reihen.append((u, g))
        v += g * 1.04
    for i, (u, g) in reversed(list(enumerate(reihen))):
        cx, cy = x + neig * l * u * u, y + l * u
        if u > .90:
            out.append(Teil("glyzinie2", feder(cx, cy - g * .7, 90, g * 2.5, g * 1.7, 0, .7), 90))
            continue
        for s in ((-1, 1) if i % 2 else (1, -1)):
            out.append(Teil("glyzinie", drehe(spline([(0, -.5), (.7, -.62), (1.15, -.1), (.95, .62), (.35, .78), (0, .4)], 6, True) * [s * g, g], 0) + [cx, cy], 90))
            out.append(Teil("ader", np.array([(cx + s * g * .45, cy - g * .2), (cx + s * g * .68, cy + g * .34)]), 90, 4))
        out.append(Teil("glyzinie2", feder(cx, cy - g * .55, 90, g * 1.5, g * .78, 0, .8), 90))
    return out


def weidenzweig(x, y, l, neig=0, r=92):
    c = spline([(x, y), (x + neig * l * .4, y + l * .5), (x + neig * l, y + l)], 20)
    out = [Teil("rute", c, 90, 7)]
    n = int(l / (r * .62))
    for i in range(n):
        a = c[int((i + .3) / n * (len(c) - 1))]
        s = 1 if i % 2 else -1
        out.append(Teil("weide", feder(*a, 90 - s * 30, r * 1.42, r * .42, s * .10), 90))
    out.append(Teil("weide", feder(*c[-1], 90, r * 1.1, r * .36), 90))
    return out


def strauch(p, n, r, seite=1, blueten=.55):
    """Buschklee für Glas: größere Blätter und Blüten als in natur.py"""
    c = spline(p, 26)
    q = senkrecht(c)
    out = [Teil("rute", c, 90, 8)]
    for i in range(n):
        u = (i + .5) / n
        j = int(u * (len(c) - 1))
        s = seite if i % 2 else -seite
        w = math.degrees(math.atan2(-q[j][0], q[j][1])) + s * 62
        g = r * (1.2 - .35 * u)
        a = c[j] + g * .5 * np.array([math.cos(math.radians(w)), math.sin(math.radians(w))])
        out.append(Teil("rute", np.array([c[j], a]), w, 5))
        if u < 1 - blueten:
            for d in (-60, 60, 0):
                out.append(Teil("kleeblatt", feder(*a, w + d, g * 1.75, g * 1.10, 0, .8), w + d))
        else:
            for d in (-64, 64, 0):  # Schmetterlingsblüten: eine runde Fahne, davor das schmale Schiffchen
                z = a + g * (.62 if d else .82) * np.array([math.cos(math.radians(w + d)), math.sin(math.radians(w + d))])
                out += bluetchen(*z, g * .56, w + d * .6)
    w = math.degrees(math.atan2(*(c[-1] - c[-5])[::-1]))
    for d in (-50, 50, 0):
        z = c[-1] + r * (.5 if d else .85) * np.array([math.cos(math.radians(w + d)), math.sin(math.radians(w + d))])
        out += bluetchen(*z, r * .42, w + d)
    return out


def bluetchen(x, y, r, w):
    c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    return [Teil("klee", kreis(x, y, r, 22, .88, w + 90), w), Teil("klee2", feder(x - r * .35 * c, y - r * .35 * s, w, r * 1.75, r * .86, .08, .8), w)]


def streifenglas(f, x, y, dreh, farbe, gedicht=None, h=900, b=208):
    """Gedichtstreifen: drei Scheiben übereinander, die Schrift in Schwarzlot"""
    p = streifen(x, y, h, b, dreh)
    n = len(p) // 2
    l, r = p[:n], p[::-1][:n]
    toene = {"rot": ["#f0281e", "#e01c1a", "#f0281e"], "blau": ["#2c44d8", "#2236bc", "#2c44d8"]}[farbe]
    for i in range(3):
        a, e = int(i * (n - 1) / 3), int((i + 1) * (n - 1) / 3) + 1
        f.form(np.concatenate([l[a:e], r[a:e][::-1]]), toene[i], .03, False)
    i = streifen(x, y, h - 34, b - 34, dreh)
    f.male(np.concatenate([i, i[:1]]), 1.8, .55)
    if gedicht:
        setz(f, schrift(gedicht, x, y, h * .88, b * .80, dreh))


def pfingst(f, *q):
    for i, (x, y, r, *n) in enumerate(q):
        setz(f, pfingstrose(x, y, r, i * 25 + 12, neig(*n) if n else None, 5 + i))


# ---------------------------------------------------------------- Die Karten
ROT, ORANGE, GELB, GRUEN = "#e8261c", "#ff7a1c", "#ffc428", "#5aac3c"
AST = "#7a4326"


def szene(f, k):
    m, art = int(k[:2]), k[3:]
    t = HIMMEL.get(m)
    if m == 1:
        def polster_(*q):
            for x, y, b, h in q:
                setz(f, faecher(x, y, b, h))
        gold = ["#ffd77a", "#fbc062", "#8fd0d0", "#3f9cc4", "#2a66ae", "#23408c"]
        if art == "hikari":
            f.licht = [(655, 560, 620, .62)]
            strahlen(f, 655, 560, (430, 600, 800, 1000), 7, ["#ffe08a", "#fbc062", "#8fd0d0", "#3f9cc4", "#2a66ae"])
            r, w = np.hypot(XX - 655, YY - 560), np.arctan2(YY - 560, XX - 655)
            f.schneide(r < 285, [np.sin((w + .25) * 3.5), r - 165 - 10 * np.sin(w * 4)], lambda x, y: "#ff4a2a" if math.hypot(x - 655, y - 560) < 150 else "#e0221c")
            f.schneide(YY > 1330 + 60 * np.sin(XX / 210 + .6), [YY - (1450 + 36 * np.sin(XX / 160)), np.sin(XX / 95 + YY / 210)], lambda x, y: "#eaf5fa" if y < 1440 else "#bcd9ec")
            ruten(f, ([(980, 1660), (890, 1440), (905, 1230), (860, 1060), (880, 930)], [110, 80, 62, 46, 28]), ([(-10, 1660), (80, 1480), (60, 1300), (110, 1180)], [100, 72, 52, 26]))
            polster_((905, 925, 150, 105), (815, 1105, 130, 90), (915, 1265, 140, 95), (800, 1420, 150, 100), (100, 1190, 135, 98), (60, 1370, 130, 92), (180, 1530, 160, 104))
            setz(f, setze(kranich(), -40, -60, 1.05))
        elif art == "kasu-1":
            strahlen(f, 990, -40, (420, 700, 960, 1240, 1500), 11, gold, .05)
            ruten(f, ([(180, 1660), (260, 1380), (440, 1140), (400, 880), (520, 640), (500, 430)], [150, 118, 94, 72, 52, 28]), ([(430, 1130), (640, 1040), (790, 1060)], [62, 46, 24]), ([(425, 960), (590, 820), (740, 750)], [54, 40, 22]), ([(410, 880), (250, 780), (160, 800)], [54, 38, 22]), ([(290, 1360), (520, 1390), (730, 1330)], [60, 46, 24]))
            polster_((500, 440, 230, 160), (180, 770, 200, 140), (740, 720, 200, 140), (780, 1030, 200, 140), (180, 1170, 190, 132), (620, 1330, 220, 150), (850, 1520, 180, 124), (250, 1520, 210, 140))
        elif art == "kasu-2":
            strahlen(f, -20, 1640, (430, 720, 980, 1240, 1500), 11, gold, .08)
            ruten(f, ([(1000, 300), (780, 380), (560, 330), (360, 430), (180, 390)], [130, 100, 76, 50, 26]), ([(590, 340), (500, 620), (580, 880), (450, 1120), (480, 1300)], [80, 64, 50, 36, 22]), ([(560, 860), (740, 980), (820, 1100)], [48, 34, 20]), ([(505, 620), (320, 720), (230, 830)], [46, 34, 20]), ([(505, 730), (610, 720), (700, 670)], [46, 34, 20]), ([(465, 1080), (400, 1130), (330, 1110)], [40, 32, 20]))
            polster_((800, 330, 210, 145), (460, 270, 200, 140), (170, 380, 190, 130), (220, 790, 200, 138), (700, 640, 190, 130), (810, 1060, 190, 130), (330, 1080, 190, 130), (520, 1330, 220, 150))
        else:
            strahlen(f, 500, 800, (400, 640, 880, 1080), 9, ["#ffe08a", "#ffd77a", "#8fd0d0", "#3f9cc4", "#2a66ae"], .1)
            ruten(f, ([(1000, 560), (800, 480), (560, 540), (300, 440), (140, 480)], [110, 84, 60, 42, 22]), ([(-20, 1500), (220, 1420), (480, 1480), (760, 1400)], [110, 84, 60, 26]), ([(860, 500), (900, 760), (850, 960)], [56, 40, 22]), ([(160, 1440), (110, 1200), (180, 1040)], [56, 40, 22]))
            polster_((790, 400, 200, 140), (200, 400, 200, 140), (850, 940, 160, 112), (170, 1010, 160, 112), (250, 1340, 200, 136), (770, 1360, 200, 136), (500, 1520, 190, 120))
            streifenglas(f, 500, 830, 6, "rot", "akayoroshi")
    elif m == 2:
        rauten(f, t)
        def pfl(blueten, knospen, *aeste):
            alle = list(aeste)
            for x, y, *_ in blueten:
                z = zweig_zu((x, y), aeste, 26, 20)
                alle += [z] if z else []
            for x, y, r, w in knospen:
                z = zweig_zu((x - r * .5 * math.cos(math.radians(w)), y - r * .5 * math.sin(math.radians(w))), aeste, 20, 14)
                alle += [z] if z else []
            ruten(f, *alle, farbe=AST)
            for q in knospen:
                setz(f, knospe(*q))
            for i, (x, y, r, *n) in enumerate(blueten):
                setz(f, pflaumenbluete(x, y, r, i * 29 % 72, neig(*n) if n else None))
        if art == "tane":
            pfl([(810, 420, 150), (760, 1000, 148), (300, 1420, 140), (820, 1420, 130, 30, .8)], [(330, 1090, 44, 200), (560, 1380, 42, 80), (690, 160, 44, -80), (900, 720, 40, 0)],
                ([(1000, 1300), (820, 1210), (600, 1170), (380, 1210), (150, 1140)], [130, 100, 78, 54, 28]), ([(740, 1190), (860, 860), (800, 560), (720, 200)], [70, 54, 40, 24]))
            setz(f, setze(haltungen.grasmuecke("blick"), 90, 470, 1.62), {"schwanz": ["#8aa04a", "#a8b85c"], "deck0": ["#5a8a30", "#74a040"], "deck1": ["#a4bc54", "#8cac48"]})
        elif art == "kasu-1":
            pfl([(400, 1190, 178), (700, 860, 160), (310, 700, 150), (640, 1400, 146, 20, .85), (640, 420, 134, 40, .85)], [(250, 330, 46, -90), (820, 560, 44, -30), (180, 1010, 42, 190), (860, 1160, 44, 20), (480, 250, 44, -80)],
                ([(150, 1660), (260, 1420), (430, 1200), (560, 940), (520, 640), (540, 330)], [140, 112, 88, 66, 46, 24]), ([(480, 1120), (330, 900), (250, 620), (250, 380)], [58, 44, 32, 22]), ([(560, 950), (760, 800), (800, 610)], [50, 36, 22]))
        elif art == "kasu-2":
            pfl([(620, 1180, 180), (300, 930, 158), (690, 640, 160), (300, 1390, 148, -10, .85), (340, 480, 134, -40, .85)], [(560, 210, 46, -90), (860, 900, 44, 0), (170, 660, 44, 190), (850, 1430, 44, 40), (840, 400, 44, -60)],
                ([(980, 1660), (820, 1440), (620, 1220), (440, 1000), (500, 700), (560, 270)], [140, 112, 88, 66, 46, 24]), ([(500, 760), (330, 620), (300, 400)], [50, 36, 22]), ([(660, 1240), (840, 1060), (760, 760), (800, 460)], [56, 42, 32, 22]))
        else:
            pfl([(220, 1230, 150), (790, 1290, 160), (180, 640, 132, 20, .85), (820, 520, 140)], [(230, 280, 44, -90), (830, 230, 44, -80), (860, 860, 42, 10), (520, 1490, 44, 90), (120, 930, 40, 180)],
                ([(80, 1660), (180, 1340), (150, 1000), (220, 660), (220, 330)], [120, 92, 66, 44, 24]), ([(190, 1400), (480, 1440), (780, 1360), (1000, 1420)], [60, 48, 50, 60]), ([(990, 1000), (860, 800), (840, 520), (830, 280)], [70, 52, 38, 22]))
            streifenglas(f, 505, 800, -6, "rot", "akayoroshi")
    elif m == 3:
        wogen(f, t, 24)
        def kir(blueten, knospen, *aeste):
            alle = list(aeste)
            for x, y, *_ in blueten:
                z = zweig_zu((x, y), aeste, 24, 16)
                alle += [z] if z else []
            for x, y, r, w in knospen:
                z = zweig_zu((x - r * .5 * math.cos(math.radians(w)), y - r * .5 * math.sin(math.radians(w))), aeste, 18, 13)
                alle += [z] if z else []
            ruten(f, *alle, farbe="#6a3a30")
            for q in knospen:
                setz(f, knospe(*q, "kirsche"), {"kelch": "#b04050"})
            for i, (x, y, r, *n) in enumerate(blueten):
                setz(f, kirschbluete(x, y, r, i * 31 % 72, neig(*n) if n else None), {"kirsche": (["#f27aa8", "#f794bc", "#ea6498"], ["#fab4d0", "#fcc8de", "#f69ec2"])[i % 2]}, weg=("herz",))
        if art == "hikari":
            kir([(190, 190, 158), (520, 160, 150), (830, 230, 156), (340, 480, 156), (680, 500, 158), (110, 680, 140), (900, 700, 140), (480, 770, 146)], [(660, 760, 42, 90), (290, 730, 40, 110)], ([(-20, 440), (240, 360), (520, 340), (780, 400), (1000, 360)], [66, 54, 50, 44, 40]), ([(420, 340), (420, 620)], [40, 24]), ([(700, 370), (800, 620)], [36, 22]))
            oben = lambda x: 870 + 40 * np.sin((x - 40) / 900 * math.pi)
            for i, (a, b, c) in enumerate(((0, 250, ["#5a3cc0", "#6c4ed0"]), (250, 370, ["#fff6e0", "#fdeec8"]), (370, 800, ["#e8281e", "#d41a18"]))):
                n = 6
                for j in range(n):
                    x = np.linspace(-10 + j * 996 / n, -10 + (j + 1) * 996 / n, 14)
                    f.form(np.concatenate([np.stack([x, oben(x) + a], 1), np.stack([x, oben(x) + b], 1)[::-1]]), c[j % 2], .03, False)
            for j in range(3):
                x = 162 + j * 326
                setz(f, bluetenrad(x, oben(x) + 128, 88, 0, kraenze=((12, 1.0, .30), (8, .60, .30))), {"kiku0": ["#ffcf3a", "#ffc020"], "kiku1": ["#ffe68a"]}, weg=("rippe", "korn"))
            x = np.linspace(-10, 990, 11)
            f.form(rohr(np.stack([x, oben(x)], 1), [26]), "#ffc83a", .03, False)
        elif art == "kasu-1":
            kir([(330, 1200, 176), (690, 960, 166), (370, 770, 160), (720, 470, 156), (650, 1390, 150, 20, .85), (330, 400, 140, 30, .85)], [(150, 620, 42, 200), (560, 210, 44, -80), (150, 1000, 42, 180), (860, 1180, 42, 10)],
                ([(1000, 1660), (880, 1360), (840, 1060), (700, 780), (720, 500), (600, 240)], [150, 118, 92, 68, 46, 24]), ([(850, 1120), (600, 1140), (330, 1200)], [64, 48, 30]), ([(710, 790), (500, 700), (330, 500)], [54, 40, 26]))
        elif art == "kasu-2":
            kir([(620, 1230, 176), (270, 1010, 164), (690, 760, 164), (300, 560, 158), (300, 1400, 150, -20, .85), (680, 340, 142, -30, .85)], [(480, 200, 44, -90), (860, 560, 42, -10), (120, 780, 42, 190), (860, 1060, 42, 10)],
                ([(-30, 1560), (180, 1300), (420, 1160), (440, 860), (380, 580), (460, 240)], [150, 118, 90, 66, 46, 24]), ([(410, 1170), (640, 1220), (840, 1140)], [60, 44, 24]), ([(440, 850), (640, 720), (680, 460)], [54, 40, 26]))
        else:
            kir([(200, 430, 146), (790, 420, 152), (170, 860, 140, 10, .85), (820, 890, 140, -10, .85), (230, 1290, 156), (770, 1330, 158)], [(500, 230, 44, -70), (480, 1500, 44, 90), (880, 650, 40, 0), (110, 1080, 40, 180)],
                ([(1000, 300), (760, 240), (480, 280), (200, 220)], [90, 66, 48, 26]), ([(-20, 1440), (240, 1400), (520, 1450), (800, 1390), (1000, 1430)], [90, 72, 56, 50, 40]), ([(240, 230), (110, 560), (150, 860)], [46, 34, 22]), ([(850, 270), (900, 600), (850, 880)], [46, 34, 22]))
            streifenglas(f, 495, 850, 6, "rot", "miyoshino")
    elif m == 4:
        wogen(f, t, 78, 150, 420, hub=22)
        def laube(ranke, blaetter, trauben):
            c = spline(ranke[0], 40)
            an = lambda x: c[int(np.argmin(np.abs(c[:, 0] - x)))]
            for x, y, l, r, n in trauben:
                a = an(x)
                f.form(rohr([a, ((a[0] + x) / 2 + 8, (a[1] + y) / 2), (x, y + r * .4)], [12, 11, 11]), "#6a8a3a", .05, False)
            ruten(f, ranke)
            for x, w, l in blaetter:
                setz(f, fieder(*an(x), w, l, 3, .46, .14 if w < 90 else -.14), {"blatt": ["#2a8a50", "#4fae55", "#1f6e44"]})
            for x, y, l, r, n in sorted(trauben, key=lambda q: -q[1]):
                setz(f, traube(x, y, l, r, n))
        if art == "tane":
            strahlen(f, 646, 590, (330, 520, 720, 940), 6, ["#fbe49a", "#dcedb4", "#bfe09a", "#9ccb80", "#84bd84"], .2)
            f.licht = [(646, 590, 480, .7)]
            f.form(kreis(646, 590, 240, 90), "#fff3b0", .02, False)
            laube(([(1010, 130), (780, 190), (520, 120), (240, 180), (-20, 130)], [84, 66, 54, 44, 40]), [(880, 110, 230), (640, 100, 220), (400, 80, 220), (160, 100, 220)],
                  [(116, 380, 700, 74, 0), (290, 400, 380, 64, 0), (880, 380, 520, 72, 0)])
            setz(f, setze(kuckuck(), 946, 480, 1.10, 0, True), {"koerper": "#7a5c44", "hand": ["#4a3426", "#5a4230"], "arm": ["#6a4c36", "#7a5a40"], "deck0": ["#8a6a4c", "#9a7a58"], "deck1": ["#b89468", "#c8a478"], "bug": "#a8845c", "schwanz": ["#4a3426", "#6a4c36"], "bauch": "#fff6e4"})
        elif art == "kasu-1":
            laube(([(1010, 100), (740, 190), (460, 110), (180, 200), (-20, 150)], [100, 80, 62, 48, 40]), [(880, 100, 260), (610, 80, 250), (330, 100, 250), (100, 80, 220)],
                  [(220, 400, 860, 84, .02), (540, 360, 1120, 92, 0), (820, 430, 860, 82, -.02)])
        elif art == "kasu-2":
            laube(([(-20, 110), (220, 190), (500, 110), (780, 200), (1010, 150)], [100, 80, 62, 48, 40]), [(110, 80, 250), (380, 100, 250), (660, 80, 250), (900, 100, 230)],
                  [(170, 420, 830, 82, .02), (440, 370, 660, 84, 0), (760, 400, 1090, 92, 0)])
        else:
            laube(([(1010, 150), (740, 100), (480, 180), (220, 110), (-20, 170)], [94, 74, 58, 46, 40]), [(860, 100, 240), (600, 100, 220), (340, 80, 220), (110, 90, 220)],
                  [(170, 380, 880, 82, .02), (830, 380, 960, 84, -.02)])
            streifenglas(f, 500, 840, -5, "rot")
    elif m == 5:
        strahlen(f, 488, 1760 if art != "tane" else 1300, (420, 700, 980, 1240, 1500), 10, ["#eeb04a", "#f4c05c", "#f9d98a", "#fceabc", "#f9d98a", "#f4c05c"], .1)
        def bl(*q):
            for x, y, w, l, b, *r in q:
                setz(f, schwert(x, y, w, l, b, *r))
        def ir(*q):
            for x, y, r, w, u in q:
                f.form(rohr([(x + (x - 488) * -.10, u), (x, y + 40)], [30, 26]), "#3f9a4c", .05, False)
            for x, y, r, w, u in q:
                setz(f, irisbluete(x, y, r, w))
        if art == "tane":
            bl((110, 1300, -86, 840, 84, .04), (330, 1300, -94, 900, 86, -.03), (560, 1300, -84, 820, 84, .05), (740, 1300, -96, 940, 86, -.04), (900, 1300, -82, 760, 80, .06))
            ir((290, 600, 200, -4, 1300), (700, 470, 206, 5, 1300))
            i = np.floor((YY - 1230 + 13 * np.sin(XX / 70)) / 74).astype(int)
            f.schneide(YY > 1230 - 13 * np.sin(XX / 70), [np.clip(i, 0, 40), np.floor(XX / 210 + i * .5 + 9).astype(int)], ueber(["#3aa8cc", "#7cd0e0", "#2484b8", "#b0e6ec"]))
            def brett(a, b, w):
                a, b = np.array(a, float), np.array(b, float)
                n = senkrecht(np.array([a, b]))[0] * w / 2
                for u, v in ((-1, 0), (0, 1)):
                    f.form(np.array([a + n * u, b + n * u, b + n * v, a + n * v]), ["#b87038", "#9a5828"][v], .06, False)
                for u in (-.55, .45):
                    f.male([a + n * u + (b - a) * .06, a + n * u + (b - a) * .46], 2, .5)
                    f.male([a + n * u + (b - a) * .56, a + n * u + (b - a) * .93], 2, .5)
            pfosten = lambda x, y, h: (f.form(np.array([(x - 34, y), (x + 34, y), (x + 34, y + h), (x - 34, y + h)]), "#7a4420", .05, False), f.form(kreis(x, y, 36, 30, .46), "#e0a058", .04, False))
            pfosten(620, 1130, 300)
            brett((1000, 1090), (400, 1280), 128)
            pfosten(850, 1230, 400)
            brett((-30, 1270), (640, 1480), 134)
            pfosten(180, 1230, 400)
            pfosten(560, 1360, 300)
        elif art == "kasu-1":
            bl((90, 1640, -86, 1120, 92, .04), (300, 1640, -92, 1000, 90, -.02), (520, 1640, -86, 1250, 94, .02), (900, 1640, -94, 1060, 90, -.03), (720, 1640, -88, 800, 88, .03))
            ir((310, 600, 226, -5, 1640), (690, 850, 224, 5, 1640))
            bl((180, 1640, -96, 640, 88, -.05), (420, 1640, -84, 560, 84, .05), (600, 1640, -94, 420, 80, -.03), (820, 1640, -86, 480, 84, .04))
        elif art == "kasu-2":
            bl((90, 1640, -86, 900, 90, .05), (280, 1640, -92, 1200, 94, -.02), (480, 1640, -88, 1340, 96, .02), (740, 1640, -92, 1000, 92, -.03), (900, 1640, -92, 1240, 92, -.04))
            ir((680, 560, 226, 5, 1640), (300, 890, 222, -5, 1640))
            bl((170, 1640, -92, 500, 84, -.03), (400, 1640, -86, 460, 82, .04), (580, 1640, -92, 700, 88, -.03), (820, 1640, -86, 620, 88, .04))
        else:
            bl((90, 1640, -86, 1060, 90, .04), (260, 1640, -92, 820, 88, -.02), (720, 1640, -88, 900, 88, .03), (890, 1640, -93, 1130, 92, -.03))
            ir((210, 540, 178, -5, 1640), (780, 640, 182, 5, 1640))
            bl((170, 1640, -92, 520, 84, -.03), (400, 1640, -88, 420, 80, .03), (620, 1640, -92, 430, 80, -.03), (810, 1640, -88, 520, 84, .03))
            streifenglas(f, 495, 870, 6, "rot")
    elif m == 6:
        x0, y0 = {"tane": (470, 1130), "kasu-1": (470, 1110), "kasu-2": (440, 620), "tanzaku": (500, 800)}[art]
        strahlen(f, x0, y0, (420, 610, 820, 1040, 1300), 9, ["#8ac0f0", "#6aa6e0", "#4a86d0", "#2f62b8", "#244a9a", "#1c3a80"], .1)
        f.licht = [(x0, y0, 560, .45)]
        laub_ = lambda *q: [setz(f, rosenlaub(x, y, w, l)) for x, y, w, l in q]
        stiel = lambda *p: f.form(rohr(p, [34, 30]), "#3f8a40", .05, False)
        if art == "tane":
            stiel((420, 1660), (450, 1300))
            laub_((430, 1390, 165, 380), (470, 1390, 15, 380), (380, 1060, -160, 380), (560, 1060, -20, 380), (400, 960, -115, 330), (540, 960, -65, 330))
            pfingst(f, (470, 1140, 300))
            for x, y, g, w, o in ((290, 480, 205, -30, 1.0), (710, 380, 180, 26, .66)):
                setz(f, setze([Teil(a.art, a.p * g, a.ri, a.breite and a.breite * g * 1.3) for a in falter(o)], x, y, 1, w))
        elif art == "kasu-1":
            stiel((520, 1660), (500, 1200), (580, 500))
            laub_((490, 1440, 170, 380), (530, 1440, 10, 380), (440, 940, -150, 370), (560, 900, -10, 340), (560, 600, 200, 320), (600, 560, -30, 300))
            pfingst(f, (470, 1130, 288), (600, 420, 200, -80, .84))
        elif art == "kasu-2":
            stiel((440, 1660), (520, 1200), (450, 700))
            laub_((450, 1440, 180, 360), (480, 1480, 10, 360), (500, 940, 165, 360), (430, 480, -140, 330), (500, 470, -40, 340), (640, 1010, -20, 320))
            pfingst(f, (600, 1240, 238, 20, .88), (440, 610, 284))
        else:
            stiel((260, 1660), (250, 1300))
            stiel((740, 1660), (780, 1100), (720, 500))
            laub_((250, 1470, 180, 320), (270, 1480, 0, 330), (240, 1010, -100, 320), (770, 760, 25, 320), (760, 1160, 20, 330), (760, 1360, 160, 300), (640, 300, -140, 300))
            pfingst(f, (270, 1240, 236), (720, 440, 226))
            streifenglas(f, 520, 840, -6, "blau")
    elif m == 7:
        wogen(f, t, -28, 200, 380)
        st = lambda *q: [setz(f, strauch(*z)) for z in q]
        if art == "tane":
            st(([(1000, 1250), (870, 800), (640, 440), (330, 280)], 13, 58, 1), ([(-20, 1000), (110, 700), (330, 500)], 8, 54, 1))
            setz(f, setze(haltungen.eber("galopp"), 6, 730, 1.0), {"borste": ["#5a3018", "#6e3e20"]})
            st(([(-20, 1560), (260, 1490), (540, 1500), (820, 1430)], 11, 54, 1))
        elif art == "kasu-1":
            st(([(120, 1660), (180, 1150), (330, 660), (620, 300)], 15, 66, 1), ([(260, 1660), (480, 1240), (720, 980), (890, 900)], 11, 62, 1), ([(400, 1660), (640, 1470), (880, 1380)], 7, 60, 1))
        elif art == "kasu-2":
            st(([(860, 1660), (800, 1150), (640, 660), (350, 300)], 15, 66, -1), ([(720, 1660), (500, 1240), (260, 980), (90, 900)], 11, 62, -1), ([(580, 1660), (340, 1470), (100, 1380)], 7, 60, -1))
        else:
            st(([(80, 1660), (110, 1180), (170, 720), (380, 260)], 15, 58, 1), ([(900, 1660), (880, 1180), (800, 720), (620, 280)], 15, 58, -1))
            streifenglas(f, 495, 880, 6, "rot")
    elif m == 8:
        mx, my, mr = 500, 560, 340
        if art == "hikari":
            strahlen(f, mx, my, (460, 640, 860, 1100), 8, ["#5a8ae0", "#3565c0", "#2a52b0", "#1e3a8a", "#16296a"], .2)
            f.licht = [(mx, my, 520, .9)]
            r, w = np.hypot(XX - mx, YY - my), np.arctan2(YY - my, XX - mx)
            f.schneide(r < mr, [r - 180, np.where(r > 180, np.sin((w + .4) * 3), 1)], lambda x, y: "#fff6cc" if math.hypot(x - mx, y - my) < 90 else "#ffecaa", .02)
        else:
            wogen(f, t, 14, 190, 420)
            f.licht = [(488, 500, 700, .5)]
        h0 = {"hikari": 430, "tane": 400}.get(art, 560)
        for q, (h, c, mm, ph) in enumerate(((h0 + 80, ["#2a6a8a", "#348098", "#22587a"], 260, 0), (h0, ["#2f8a6a", "#3f9c70", "#26785c"], 730, 1), (h0 - 200, ["#4fa050", "#68b45a", "#3c8a48"], 330, 2))):
            y = H - h * np.exp(-((XX - mm) / 680) ** 2)
            f.schneide(YY > y, [np.sin((XX + (YY - y) * .5 * (1 if q % 2 else -1)) / 86 + ph)], ueber(c))
        def ris(*q):
            for x, y, h, n, s in q:
                t_ = susuki(x, y, h, n, 5, s)
                f.form(rohr(t_[0].p[::4], [15, 13, 10, 8]), "#d8b050", .04, False)
                for z in t_[1:]:
                    c = (z.p[:len(z.p) // 2] + z.p[::-1][:len(z.p) // 2]) / 2
                    f.form(rohr(c[::3], [10, h * .050, h * .046, 5]), ["#fff4cc", "#ffe9a8"][int(z.p[0][1]) % 2], .03, False)
        if art == "hikari":
            ris((200, 1640, 860, .24, 1), (760, 1640, 760, -.22, 1), (520, 1640, 560, .26, 1))
        elif art == "tane":
            G = {"koerper": "#c09a70", "hand": ["#6a4c36", "#7a5a40"], "arm": ["#8a6a4c", "#a07c58"], "deck0": ["#b89468", "#c8a478"], "deck1": ["#e0c49c", "#ecd4b0"], "bug": "#e8d0a8", "schwanz": "#6a4c36", "bauch": "#fff6e4", "schnabel": "#ff9a28"}
            for x, y, g, z, w in ((92, 205, .64, 0, 4), (362, 425, .67, 1, -4), (70, 835, .61, 0, 2)):
                setz(f, setze(gans(z), x, y, g, w), G)
            ris((210, 1640, 420, .24, 1), (560, 1640, 520, .24, 1), (860, 1640, 440, -.24, 1))
        elif art == "kasu-1":
            ris((180, 1640, 1120, .20, 1), (420, 1640, 1240, .22, 1), (680, 1640, 940, .22, 1), (860, 1640, 760, -.25, 1), (80, 1640, 700, .24, 1))
        else:
            ris((800, 1640, 1120, -.20, 1), (560, 1640, 1240, -.22, 1), (300, 1640, 940, -.18, 1), (120, 1640, 760, .25, 1), (900, 1640, 700, -.24, 1))
    elif m == 9:
        butzen(f, t, ["#4a2a6a", "#6a4a8a"])
        kk = {"rot": {"kiku0": ["#d81e24", "#e8322c"], "kiku1": ["#f0503a", "#fa6a48"], "kiku2": ["#ff9468", "#ffa87c"]}, "gelb": {}, "weiss": {"kiku0": ["#f4f0e6", "#e8e6e0"], "kiku1": ["#fffaf0", "#f8f2e4"], "kiku2": ["#fff6d8", "#fff0c4"]}}
        ku = lambda *q: [setz(f, bluetenrad(x, y, r, x % 25), kk[c]) for x, y, r, c in q]
        lb = lambda *q: [setz(f, kikulaub(x, y, w, l)) for x, y, w, l in q]
        stiel = lambda *p: f.form(rohr(p, [34, 28]), "#3f8a40", .05, False)
        if art == "tane":
            stiel((270, 1660), (300, 1200), (260, 700), (380, 380))
            lb((280, 1330, 185, 300), (290, 1180, -15, 320), (270, 640, 190, 270), (290, 700, -10, 290), (290, 1500, 165, 280), (285, 980, 170, 280))
            ku((300, 900, 240, "gelb"), (400, 370, 190, "rot"))
            setz(f, schale(600, 1290, 320, -8))
            setz(f, schrift("kotobuki", 603, 1313, 110, 220, -8))
        elif art == "kasu-1":
            stiel((480, 1660), (520, 1200), (560, 400))
            lb((490, 1450, 175, 340), (510, 1440, 8, 340), (520, 800, 195, 320), (540, 820, -15, 320), (560, 560, 195, 290), (570, 560, -20, 290))
            ku((470, 1130, 292, "gelb"), (570, 420, 220, "rot"))
        elif art == "kasu-2":
            stiel((520, 1660), (560, 1200), (420, 560))
            lb((530, 1500, 175, 320), (560, 1480, 5, 320), (500, 880, 10, 330), (470, 900, 180, 330), (420, 340, 215, 280), (430, 340, -40, 280))
            ku((590, 1240, 258, "rot"), (430, 590, 282, "gelb"))
        else:
            stiel((230, 1660), (220, 1000), (270, 480))
            stiel((770, 1660), (760, 1150))
            lb((220, 1000, 195, 260), (230, 960, -20, 280), (250, 760, 200, 250), (770, 1480, 5, 260), (760, 1470, 170, 280), (770, 880, -60, 300), (720, 860, -110, 260), (225, 1500, 165, 240))
            ku((260, 440, 216, "rot"), (740, 1150, 236, "gelb"), (230, 1250, 180, "weiss"))
            streifenglas(f, 520, 810, -6, "blau")
    elif m == 10:
        wogen(f, t, 62, 190, 400, hub=60)
        def ah(*q):
            for x, y, r, w, c in q:
                teile = ahornblatt(x, y, r, w)
                f.form(rohr(teile[0].p[::3], [9, 8]), "#a86a30", .05, False)
                setz(f, teile[1:], {"ahorn": c})
        if art == "tane":
            ruten(f, ([(1000, 1660), (880, 1300), (920, 880), (800, 520), (860, 200), (780, -20)], [180, 146, 118, 94, 76, 64]), ([(830, 600), (620, 420), (360, 360), (170, 240)], [70, 50, 36, 22]))
            ah((170, 190, 190, -100, ROT), (490, 210, 186, -60, ORANGE), (820, 240, 180, -20, GELB), (560, 590, 150, 150, ORANGE), (870, 700, 160, 40, ROT))
            setz(f, setze(haltungen.hirsch("ruft"), 70, 470, 1.02), {"fell": ["#c07a34", "#b06c2c"]})
            ah((860, 1130, 150, 70, ORANGE), (120, 1480, 130, -40, ROT), (520, 1500, 120, -140, GELB))
        elif art == "kasu-1":
            ah((250, 270, 250, -80, ROT), (720, 340, 240, -110, ORANGE), (430, 720, 246, 40, GELB), (800, 860, 226, -10, ROT), (210, 1080, 230, 150, GRUEN), (590, 1230, 250, -60, ROT), (210, 1450, 180, 20, ORANGE), (860, 1430, 176, 80, GELB))
        elif art == "kasu-2":
            ah((690, 260, 250, -100, ORANGE), (240, 390, 240, -60, ROT), (560, 730, 250, 130, ROT), (180, 830, 216, 60, GELB), (820, 1000, 226, -160, GRUEN), (360, 1180, 250, -110, ORANGE), (740, 1400, 230, -60, ROT), (190, 1490, 170, 10, GELB))
        else:
            ah((210, 350, 220, -70, ROT), (780, 330, 226, -110, ORANGE), (150, 820, 200, 160, GELB), (840, 830, 200, 20, ROT), (210, 1280, 226, -60, ORANGE), (790, 1310, 226, -120, GELB), (500, 1500, 160, -90, ROT))
            streifenglas(f, 500, 820, 6, "blau")
    elif m == 11:
        def we(*q):
            for x, y, l, n in q:
                setz(f, weidenzweig(x, y, l, n))
        if art == "kasu":
            u = np.floor((XX * .94 + YY * .34 + 26 * np.sin(YY / 180)) / 118 + 9).astype(int)
            f.schneide(ALLES, [u, np.floor(YY / 330 + u * .43 + 9).astype(int)], ueber(["#23345c", "#34487a", "#1a2648", "#485e92"]))
            f.licht = [(560, 800, 520, .8)]
            r = np.random.default_rng(3)
            for _ in range(60):
                x, y, l = r.uniform(40, 960), r.uniform(360, 1540), r.uniform(70, 160)
                f.male([(x, y), (x - l * .32, y + l)], 1.8, .5)
            for x0, y0, b, c in ((150, 170, 250, "#7c86b0"), (520, 130, 280, "#98a2c8"), (850, 190, 250, "#6c769e"), (330, 290, 230, "#8a94bc"), (690, 310, 240, "#a8b0d2")):
                p = spline([(x0 + b * math.cos(a), y0 + b * .56 * math.sin(a) * (1 + .10 * math.sin(a * 5))) for a in np.linspace(0, math.tau, 26, endpoint=False)], 6, True)
                f.form(p, c, .04, False)
                a = np.linspace(.5, 10.5, 70)
                f.male(np.stack([x0 + b * .05 * a * np.cos(a), y0 + b * .030 * a * np.sin(a)], 1), 4, .6)
            for r0, c in ((372, "#9a1820"), (316, "#fff0cc")):  # die Trommel groß wie ein Rosettenfenster, der Blitz schlägt davor ein
                f.form(kreis(488, 930, r0, 110), c, .03, False)
            for i in range(20):
                a = (i + .5) * math.tau / 20
                f.form(kreis(488 + 344 * math.cos(a), 930 + 344 * math.sin(a), 13, 18), "#ffd040", .02, True)
            setz(f, tomoe(488, 930, 276))
            blitz = np.array([(600, 330), (840, 330), (660, 700), (820, 690), (500, 1110), (670, 1100), (270, 1590), (410, 1200), (240, 1215), (480, 810), (310, 822)], float)
            f.schneide(maske(rohr(np.concatenate([blitz, blitz[:1]]), [26], 1), 1) > .5, [np.sin(XX / 90)], lambda x, y: "#1a2648", .02)
            bm = maske(blitz, 1) > .5
            f.schneide(bm, [YY - 700 + (XX - 500) * .1, YY - 1110 + (XX - 500) * .05], lambda x, y: "#ffec6a" if y < 700 else "#ffc02a" if y < 1090 else "#ff641e", .02)
        else:
            u = np.floor((XX * .97 + YY * .24 + 20 * np.sin(YY / 200)) / 160 + 9).astype(int)
            f.schneide(ALLES, [u, np.floor(YY / 400 + u * .43 + 9).astype(int)], ueber(t))
            holz = "#6a5238"
            if art == "hikari":
                ruten(f, ([(1000, 1000), (890, 620), (930, 300), (840, -20)], [140, 110, 88, 76]), ([(920, 330), (640, 160), (320, 130), (-10, 60)], [64, 48, 36, 24]), farbe=holz)
                f.schneide((YY > 1090 + 14 * np.sin(XX / 80)) & (YY < 1330), [np.floor((YY - 1080 + 14 * np.sin(XX / 80)) / 60).astype(int) + 3, np.floor(XX / 230 + np.floor(YY / 60) * .4 + 9).astype(int)], ueber(["#3aa0c8", "#8cd4e4", "#2480b0"]))
                f.schneide(YY > 1300 + 26 * np.sin(XX / 170 + 1), [np.sin(XX / 80 + YY / 180)], ueber(["#4f9a44", "#68b050", "#3c8440"]))
                we((120, 90, 620, -.02), (260, 110, 420, .03), (420, 140, 300, 0), (880, 300, 640, .03))
                setz(f, setze(dichter(), 760, 440, .98, 0, True))
                setz(f, setze(frosch(), 960, 1180, .92, 0, True))
            elif art == "tane":
                ruten(f, ([(-24, 1660), (106, 1300), (66, 900), (146, 480), (96, -20)], [170, 138, 112, 92, 80]), ([(116, 460), (376, 200), (676, 140), (986, 70)], [66, 48, 36, 26]), farbe=holz)
                we((866, 100, 960, 0), (676, 140, 480, -.03), (476, 170, 360, 0), (290, 280, 300, 0))
                setz(f, setze(schwalbe(), 1010, 600, 1.0, 0, True), {"koerper": "#24389a", "hand": ["#1c2a78", "#24389a"], "arm": ["#2c48b8", "#3a5ad0"], "deck0": ["#4a70e0", "#5a80ec"], "deck1": ["#7c9cf4", "#8caafa"], "bug": "#2c48b8", "schwanz": "#24389a", "bauch": "#fff8ea"})
            else:
                ruten(f, ([(-20, 1660), (120, 1280), (70, 880), (150, 460), (110, -20)], [160, 130, 106, 86, 74]), ([(130, 420), (360, 180), (660, 150), (990, 60)], [62, 46, 36, 26]), farbe=holz)
                we((250, 280, 1140, 0), (720, 170, 1240, .02), (880, 120, 960, 0), (430, 190, 400, 0))
                streifenglas(f, 510, 860, -5, "rot")
    else:
        strahlen(f, 488, 1900, (700, 940, 1180, 1420, 1680), 10, ["#fbe9b0", "#f9d777", "#f6c04a", "#f2ac3c", "#ef9f38", "#e8862c"], .12)
        f.licht = [(488, 900, 700, .45)]
        def bla(*q):
            for x, y, r, w in q:
                T = paulownienblatt(x, y, r, w)
                p = T[0].p
                m_ = maske(p, 1) > .5
                a = math.radians(w)
                u, v = (XX - x) * math.cos(a) + (YY - y) * math.sin(a), -(XX - x) * math.sin(a) + (YY - y) * math.cos(a)
                f.schneide(m_, [v, np.abs(v) - np.maximum(u - r * .02, -r) * .92], ueber(["#2a8a50", "#3fa65a", "#1f6e44", "#4fae55"]))
                setz(f, [z for z in T[1:] if z.art == "ader" or z.art == "rippe"][1:])
        def ri(*q):
            for x, y, h, n, r, w in q:
                T = rispe(x, y, h, n, r, w)
                f.form(rohr(T[0].p[::5], [13, 11]), "#5a8a3a", .05, False)
                for z in T[1:]:
                    if z.art == "stiel":
                        f.form(rohr(z.p, [9, 8]), "#6a9a40", .05, True)
                    else:
                        setz(f, [z])
        if art == "hikari":
            setz(f, setze(phoenix(), 22, 300, .84), {"hand": ["#7a3ac8", "#9258dc"], "arm": ["#e0281e", "#f04028"], "deck0": ["#ff8a20", "#ffa03a"], "deck1": ["#ffd040", "#ffe070"], "bug": "#e8301e", "koerper": "#e8301e", "hals": "#ffc02a", "kopf": "#f0382c", "schweif": ["#6a34b8", "#8250cc"], "schweif2": "#2aa070"})
            bla((230, 1330, 210, 125), (740, 1340, 215, 55), (485, 1300, 260, 90))
            ri((230, 1340, 250, 2, 40, -.1), (485, 1360, 230, 2, 40, 0), (745, 1340, 200, 2, 38, .1))
        elif art == "kasu-1":
            bla((488, 960, 500, 90))
            ri((488, 980, 800, 3, 86, 0))
        elif art == "kasu-2":
            bla((680, 900, 310, 45), (300, 1090, 310, 140), (560, 1180, 340, 85))
            ri((330, 1110, 640, 3, 66, -.06), (650, 950, 640, 3, 68, .06))
        else:
            bla((250, 900, 270, 150), (730, 890, 280, 35), (290, 1270, 270, 120), (710, 1260, 280, 60), (490, 1090, 310, 90))
            ri((290, 910, 500, 2, 64, -.08), (690, 900, 500, 2, 64, .08), (490, 1100, 820, 3, 74, 0))
            if art == "kasu-3":
                f.schneide(YY > 1440 + 16 * np.sin(XX / 120), [np.sin(XX / 74 + YY / 160)], ueber(["#ffd23a", "#ffe06a", "#ffc020"]))


def male(k):
    f = Fenster(int(k[:2]))
    szene(f, k)
    return f.fertig(int(k[:2]))


QUELLEN = """Kartendesign „Buntglas“: 48 WebP-Dateien (dazu klein/), farbige Scheiben in Bleiruten

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/buntglas.py
"""

if __name__ == "__main__":
    aufruf("buntglas", male, QUELLEN)
