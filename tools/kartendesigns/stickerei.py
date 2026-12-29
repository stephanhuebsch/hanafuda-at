"""Kartendesign „Stickerei“: Seidenfäden und Goldkordel auf gewebter Seide, wie auf einem festlichen Kimono.

    python tools/kartendesigns/stickerei.py                 schreibt vendor/cards-stickerei
    python tools/kartendesigns/stickerei.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin

Jeder Faden ist einzeln gezogen. Er glänzt, je nachdem wie er zum Licht liegt; darum sehen zwei Blätter aus demselben Garn verschieden
hell aus, sobald die Stiche anders laufen. Blätter sind von der Mittelrippe aus gestickt (Plattstich), große Flächen in versetzten
Stichen (Nadelmalerei), Umrisse sind aufgenähte Goldkordel, Staubgefäße Knötchen, Augen Perlen. Jeder Monat hat seine eigene Seide mit
eingewebtem Muster. Goldfaden glitzert (glanz()): Wo er liegt, steht außerdem unsichtbar im Bild, denn dort ist es um einen Hauch
durchsichtig (SPUR). In der Großansicht lässt js/foil-glsl.js genau diese Stellen beim Neigen aufblitzen. Die Formen kommen aus natur.py. Braucht numpy, scipy und pillow.
"""
import math
import haltungen
from natur import *
from werkstoff import *

S = 2  # so viel feiner werden die Fäden gezogen
LICHT = math.radians(-52)
SPUR = 247  # Deckkraft von Goldfaden, sonst 255; threads() in js/foil-glsl.js liest sie
_g = lambda c: tuple(int(min(max(z, 0), 1) * 255) for z in c) + (255,)


def ist_gold(c):
    return c[0] > .6 and c[0] > c[1] > c[2] + .1 and c[0] - c[2] > .3


class Stoff:
    def __init__(self, bild):
        self.b = bild
        self.gold = np.zeros((H, W), np.float32)  # wo Goldfaden liegt
        self.holz = []  # Äste, die noch zu sticken sind: (Stützpunkte, Breiten)

    def _auflegen(self, im, k, hoch, dunkel, rund=3.4, gold=False):
        """Legt gestickte Fäden mit Schatten und Wölbung auf den Stoff"""
        x0, y0, x1, y1 = k
        sl = (slice(y0, y1), slice(x0, x1))
        st = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
        al = st[..., 3]
        sch = nd.shift(nd.gaussian_filter(al, hoch), (hoch * 1.3, hoch * .9), order=1) * dunkel
        self.b[sl] *= (1 - np.clip(sch, 0, 1) * (1 - al))[..., None]
        rgb = st[..., :3] / np.maximum(al, 1e-3)[..., None]
        if rund:
            gx, gy = np.gradient(nd.gaussian_filter(al, rund * 1.2))
            rgb = rgb * ((.76 + .28 * np.clip(nd.gaussian_filter(al, rund), 0, 1)) * np.clip(1 + (gx + gy) * 3.0, .7, 1.35))[..., None]
        self.b[sl] = misch(self.b[sl], np.clip(rgb, 0, 1), al)
        self.gold[sl] = self.gold[sl] * (1 - al) + al * gold

    def sticke(self, polys, farben, stich=46, dicht=3.1, verlauf=None, hoch=4.2, gold=False):
        """polys: [(Vieleck, Richtung)], zusammen ein Teil. farben: Töne entlang des Stichs, oder nach verlauf(x, y) von 0 bis 1"""
        alle = np.concatenate([p for p, _ in polys])
        k = kasten(alle, 14)
        if not k:
            return
        x0, y0, x1, y1 = k
        im = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S))
        d = ImageDraw.Draw(im)
        F = np.array([hexf(c) for c in farben])
        for p, ri in polys:
            p = np.asarray(p, float)
            r = np.random.default_rng(int(abs(p[0, 0] * 7 + p[0, 1] * 13)) + int(ri) % 97)
            a = math.radians(ri)
            u = np.array([math.cos(a), math.sin(a)])
            v = np.array([-u[1], u[0]])
            M = maske_in(p, k, 1) > .45
            pu, pv = p @ u, p @ v
            lo, hi = pu.min(), pu.max()
            glanz = .88 + .30 * abs(math.cos(a - LICHT)) ** 2
            s = np.arange(lo - 2, hi + 2, 1.)
            for t in np.arange(pv.min() + dicht * .35, pv.max(), dicht):
                X = s[:, None] * u + t * v - [x0, y0]
                xi, yi = np.round(X).astype(int).T
                drin = (xi >= 0) & (xi < x1 - x0) & (yi >= 0) & (yi < y1 - y0)
                drin[drin] = M[yi[drin], xi[drin]]
                e = np.flatnonzero(np.diff(np.concatenate([[0], drin.astype(int), [0]])))
                for i0, i1 in zip(e[::2], e[1::2]):
                    lang = i1 - i0 > stich * 1.25
                    q = i0 - (r.random() * stich * .7 if lang else 0)
                    while q < i1:
                        L = stich * (.8 + .4 * r.random()) if lang else i1 - i0 + 1
                        q0, q1 = max(q, i0), min(q + L, i1)
                        q += L
                        if q1 - q0 < 2:
                            continue
                        A, B = s[int(q0)] * u + t * v, s[min(int(q1), len(s) - 1)] * u + t * v
                        mm = (A + B) / 2
                        f = verlauf(*mm) if verlauf else (mm @ u - lo) / (hi - lo + 1e-6)
                        f = min(max(f + r.normal(0, .07), 0), .999) * (len(F) - 1)
                        c = (F[int(f)] * (1 - f % 1) + F[min(int(f) + 1, len(F) - 1)] * (f % 1)) * glanz * r.normal(1, .045)
                        P = [tuple((z - [x0, y0]) * S) for z in (A, B)]
                        br = dicht * S
                        d.line(P, fill=_g(c * .66), width=int(br + 2))
                        d.line(P, fill=_g(c), width=max(1, int(br * .72)))
                        o = v * S * np.sign(v @ [.5, .86] or 1) * .55
                        z0, z1 = np.array(P[0]) - o, np.array(P[1]) - o  # Glanz in der Mitte des Stichs, wo der Faden am höchsten liegt
                        d.line([tuple(z0 * .72 + z1 * .28), tuple(z0 * .28 + z1 * .72)], fill=_g(np.minimum(c * 1.28 + .05, 1)), width=max(1, int(br * .3)))
        self._auflegen(im, k, hoch, .62, gold=gold)

    def kordel(self, p, farbe="#cf9238", dick=4.4, steig=7., zu=False):
        """Goldfaden, auf den Stoff geheftet: eine kleine gedrehte Kordel; unter 3 Bildpunkten ein einfacher Faden"""
        p = np.asarray(p, float)
        if zu:
            p = np.concatenate([p, p[:1]])
        k = kasten(p, 14)
        if not k or laenge(p)[-1] < 3:
            return
        x0, y0, x1, y1 = k
        im = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S))
        d = ImageDraw.Draw(im)
        c = hexf(farbe)
        q = gleich(p, 1.2)
        if len(q) < 3:
            return
        Q = (q - [x0, y0]) * S
        if dick < 3:
            t = np.gradient(q, axis=0)
            t /= np.hypot(*t.T)[:, None] + 1e-9
            d.line([tuple(z) for z in Q], fill=_g(c * .55), width=max(2, round(dick * S)), joint="curve")
            hell = .85 + .4 * np.abs(t @ [math.cos(LICHT), math.sin(LICHT)])
            for i in range(0, len(Q) - 1, 5):
                e = Q[i:i + 6]
                d.line([tuple(z - [.5, .8]) for z in e], fill=_g(np.minimum(c * hell[i] * 1.1, 1)), width=max(1, round(dick * S * .62)))
            return self._auflegen(im, k, 1.6, .5, 0, ist_gold(c))
        t = np.gradient(q, axis=0)
        t /= np.hypot(*t.T)[:, None] + 1e-9
        d.line([tuple(z) for z in Q], fill=_g(c * .42), width=int(dick * S) + 2, joint="curve")
        for i in range(0, len(q), int(steig / 1.7) + 1):
            n = np.array([-t[i, 1], t[i, 0]])
            dd = (t[i] * .75 + n) * dick * S * .42
            z = Q[i]
            hell = .78 + .62 * abs(n @ [math.cos(LICHT), math.sin(LICHT)])
            d.line([tuple(z - dd), tuple(z + dd)], fill=_g(np.minimum(c * hell * 1.12, 1)), width=int(steig * S * .45))
            e = dd * .35
            d.line([tuple(z - e - n * 2), tuple(z + e - n * 2)], fill=_g(np.minimum(c * hell * 1.5 + .1, 1)), width=2)
        self._auflegen(im, k, 2, .7, 0, ist_gold(c))

    def knoten(self, x, y, r, farbe, perle=False):
        """Knötchenstich, ein aufgerollter Faden; oder eine Perle"""
        k = kasten([(x, y)], r + 10)
        if not k:
            return
        x0, y0, x1, y1 = k
        im = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S))
        d = ImageDraw.Draw(im)
        c = hexf(farbe)
        X, Y, R = (x - x0) * S, (y - y0) * S, r * S
        for i in range(10):
            u = 1 - i / 10
            o = R * (1 - u) * .42
            hell = (.50 + .75 * (1 - u)) if not perle else (.75 + .5 * (1 - u) ** 2)
            d.ellipse((X - R * u - o, Y - R * u - o, X + R * u - o, Y + R * u - o), fill=_g(np.minimum(c * hell + (.10 * (1 - u)), 1)))
        if not perle and r > 4:
            a = np.linspace(0, math.tau * 2.2, 40)
            d.line([(X + R * .82 * (1 - z / 16) * math.cos(z), Y + R * .82 * (1 - z / 16) * math.sin(z)) for z in a], fill=_g(c * .55), width=2)
        if perle:
            d.ellipse((X - R * .5, Y - R * .58, X - R * .05, Y - R * .13), fill=(255, 255, 255, 235))
        self._auflegen(im, k, 1.8, .7, 0, ist_gold(c) and not perle)


# ---------------------------------------------------------------- Seide
SEIDE = [None, "#0f4a50", "#1b2c5c", "#31506b", "#17443a", "#a9812f", "#15322f", "#4a4068", "#141b3c", "#5a1826", "#23384c", "#33505a", "#3c2145"]


def muster(m):
    """Eingewebtes Muster als Linien, je Monat ein anderes überliefertes"""
    L = Image.new("L", (W * 2, H * 2))
    d = ImageDraw.Draw(L)
    zieh = lambda p: d.line([(x * 2, y * 2) for x, y in p], fill=255, width=4)
    if m in (1, 7):  # Hanfblatt
        a, h = 74., 74 * math.sqrt(3) / 2
        for r in range(-1, int(H / h) + 2):
            for c in range(-1, int(W / a) + 2):
                x, y = c * a + r % 2 * a / 2, r * h
                for t in (((x, y), (x + a, y), (x + a / 2, y + h)), ((x, y), (x + a / 2, y + h), (x - a / 2, y + h))):
                    q = (sum(z[0] for z in t) / 3, sum(z[1] for z in t) / 3)
                    for i in range(3):
                        zieh([t[i], q])
                        zieh([t[i], t[(i + 1) % 3]])
    elif m in (2, 9):  # Schildkrötenpanzer
        r = 40.
        for i in range(-1, int(H / (r * 1.5)) + 2):
            for j in range(-1, int(W / (r * 1.732)) + 2):
                x, y = j * r * 1.732 + i % 2 * r * .866, i * r * 1.5
                for k in (1, .55):
                    zieh([(x + r * k * math.sin(a), y + r * k * math.cos(a)) for a in np.linspace(0, math.tau, 7)])
    elif m in (5, 11):  # Wellen
        for i in range(-1, int(H / 26) + 3):
            for j in range(-1, int(W / 104) + 2):
                x, y = j * 104 + i % 2 * 52, i * 26
                for r in (50, 36, 22):
                    zieh([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(math.pi * (1.17 if r > 40 else 1.12), math.pi * (1.83 if r > 40 else 1.88), 14)])
    elif m in (3, 10):  # Sieben Schätze: Kreise, die sich vierteln
        r = 46
        for i in range(-1, int(H / r) + 2):
            for j in range(-1, int(W / r) + 2):
                if (i + j) % 2 == 0:
                    zieh([(j * r + r * math.cos(a), i * r + r * math.sin(a)) for a in np.linspace(0, math.tau, 40)])
    elif m in (4, 12):  # Pfauenrauten
        a = 58
        for k in range(-30, 60):
            for f in (0, 13):
                zieh([(k * a + f, 0), (k * a + f + H * .58, H)])
                zieh([(k * a + f, 0), (k * a + f - H * .58, H)])
    else:  # Mäander aus versetzten Quadraten
        a = 62
        for i in range(-1, int(H / a) + 2):
            for j in range(-1, int(W / a) + 2):
                x, y = j * a, i * a
                for k in (0, 10, 20):
                    zieh([(x + k, y + k), (x + a - k, y + k), (x + a - k, y + a - k), (x + k, y + a - k), (x + k, y + k)])
    return np.asarray(L.resize((W, H), Image.BOX), np.float32) / 255


def seide(m):
    c = hexf(SEIDE[m])
    kette = .5 + .5 * np.sin(YY * 2 * np.pi / 3.0 + np.sin(XX * 2 * np.pi / 6) * .9)
    koeper = .5 + .5 * np.sin((XX + YY * .5) * 2 * np.pi / 5)
    b = np.ones((H, W, 3), np.float32) * c * (.86 + .16 * kette + .06 * koeper)[..., None]
    b = misch(b, np.clip(c * 1.55 + .06, 0, 1), muster(m) * (.18 + .30 * kette))
    return b * (.74 + .56 * rausch(520, 3 + m, okt=2))[..., None]


def borte(s):
    """Rand: gewebte Borte in Rot und Gold, gefasst von zwei Kordeln"""
    rand = np.clip((46 - RAND) / 1.5, 0, 1)
    web = .78 + .22 * np.sin((XX + YY) * 2 * np.pi / 7) * np.sin((XX - YY) * 2 * np.pi / 7)
    raute = (np.abs(((XX + YY - (W + H) / 2) % 46) - 23) < 3.2) | (np.abs(((XX - YY - (W - H) / 2) % 46) - 23) < 3.2)
    gold = misch(np.ones((H, W, 3), np.float32) * hexf("#8c1f28"), hexf("#e0b85c"), raute.astype(np.float32) * .95) * web[..., None]
    s.b *= (1 - .45 * np.clip(1 - (RAND - 46) / 16, 0, 1) * (RAND >= 46))[..., None]
    s.b = misch(s.b, gold, rand)
    s.gold = np.where(rand > .5, raute.astype(np.float32), s.gold)
    for e in (46, 5):
        s.kordel([(e, e), (W - e, e), (W - e, H - e), (e, H - e), (e, e)], "#d8a048", 7, 9)


# ---------------------------------------------------------------- Garn: art → Töne, Stichart, Umriss, Stichlänge
# blatt: von der Mittelrippe schräg nach außen · laengs: in Wuchsrichtung · quer: quer dazu · knoten, perle
GOLD, DUNKELGOLD = "#cf9440", "#a8742c"
stil(pflaume="gefuellt", kirsche="gefuellt", ahorn="fein")
GARN = {
    "rachen": (["#d8402c", "#7a1018"], "laengs", None, 20),
    "kiefer": (["#123f2c", "#2b7547", "#6fae5a"], "polster", "#d6b050", 40), "ast": (["#8a5a38", "#6a4229", "#4a2c1c"], "laengs", "#caa04a", 54),
    "pflaume": (["#a3121f", "#d9282c", "#f0584a"], "laengs", GOLD, 40), "kelch": (["#4f7a3a", "#7fa64e"], "laengs", None, 30),
    "kirsche": (["#e0688f", "#f7b4c8", "#ffe9ee"], "laengs", GOLD, 40), "herz": (["#c03060", "#e0688f"], "laengs", None, 20),
    "blatt": (["#1f5a3c", "#3a8a50", "#79b765"], "blatt", GOLD, 40), "blatt2": (["#2b6a3c", "#5a9f50", "#a2cc72"], "blatt", GOLD, 40),
    "glyzinie": (["#8d74cc", "#c3b2ee", "#efe8ff"], "laengs", None, 26), "glyzinie2": (["#5a3fa8", "#7d62c8"], "laengs", None, 26),
    "iris": (["#2a2f8c", "#4a50c0", "#8088e4"], "laengs", "#e8c470", 40), "dom": (["#5058c4", "#8f96ea", "#c8ccfb"], "laengs", "#e8c470", 40), "mal": (["#fff1b0", "#f0b82c"], "laengs", None, 26), "irisherz": (["#6a70d6", "#a9aef4"], "laengs", None, 26),
    "schwert": (["#174a34", "#2f7a48", "#7ab860"], "blatt", "#7a5a1e", 46), "schwert2": (["#5a9f50", "#9ccb6c"], "blatt", "#7a5a1e", 40),
    "rose0": (["#8c0f2a", "#c0203c", "#e0485a"], "laengs", GOLD, 40), "rose1": (["#a81a36", "#d63a50", "#ee7078"], "laengs", GOLD, 40), "rose2": (["#c43450", "#ea6a78", "#fba4a4"], "laengs", GOLD, 36), "rose3": (["#e06a80", "#fbb0b4", "#ffe2dc"], "laengs", GOLD, 30),
    "kleeblatt": (["#2f7a4c", "#6fb468"], "blatt", None, 24), "klee": (["#c02c6c", "#ee6a9c"], "laengs", None, 22), "klee2": (["#fbb8d0", "#e04a84"], "laengs", None, 22),
    "wedel": (["#c9a45a", "#f2dfae", "#fff8e2"], "laengs", None, 40), "gras": (["#2c5a4a", "#6f9a68", "#c0c88a"], "blatt", None, 46),
    "kiku0": (["#b8741a", "#e8a828", "#fbd868"], "laengs", DUNKELGOLD, 36), "kiku1": (["#c9851c", "#f2bc3c", "#ffe690"], "laengs", DUNKELGOLD, 34), "kiku2": (["#d99a2a", "#fad05c", "#fff0b0"], "laengs", DUNKELGOLD, 30), "kiku3": (["#e8b03c", "#ffe48a", "#fffbd6"], "laengs", DUNKELGOLD, 26),
    "ahorn": (["#a81c18", "#dc3a20", "#f47a34"], "laengs", GOLD, 40), "weide": (["#2f6a44", "#6fae5e", "#b0d684"], "blatt", None, 26),
    "glocke": (["#6a48b8", "#9a7ee0", "#d8c8fb"], "laengs", GOLD, 28), "glocke2": (["#3a2080", "#5a3aa8"], "laengs", None, 20), "knospe": (["#8a68cc", "#c4b0f0"], "laengs", None, 20),
    "bein": (["#6b6256", "#4a443e"], "quer", None, 20), "hand": (["#d9dbe0", "#ffffff", "#fbf7ee"], "laengs", GOLD, 52), "arm": (["#3a3f55", "#1b1d2b", "#10111a"], "laengs", GOLD, 48), "deck0": (["#cfd3da", "#ffffff"], "laengs", GOLD, 40), "deck1": (["#c9c6c0", "#fdfbf4"], "laengs", GOLD, 34),
    "bug": (["#ffffff", "#f6f3ec", "#dcd9d6"], "laengs", GOLD, 40), "schwanz": (["#ffffff", "#f6f3ec", "#dcd9d6"], "laengs", GOLD, 44), "rumpf": (["#ffffff", "#f4efe6", "#d9d4cf"], "laengs", GOLD, 44), "hals": (["#ffffff", "#f1ede6"], "quer", GOLD, 34), "halsschwarz": (["#23263a", "#15161f"], "quer", None, 30),
    "schnabel": (["#e2b45a", "#b88433"], "laengs", None, 24), "kopf": (["#1d1f2c", "#12131a"], "laengs", None, 20), "krone": (["#ff5a3c", "#d8201e"], "laengs", None, 20), "auge": ("#0c0c12", "perle"), "glanz": None,
    "koerper": (["#4f7a34", "#7fa648", "#b4c86a"], "laengs", GOLD, 34), "bauch": (["#fff6da", "#efe0a8", "#d8c27a"], "laengs", None, 34), "schwinge": (["#3a5a28", "#5a7c36"], "laengs", GOLD, 40), "braue": (["#fff6da", "#f0e2b0"], "laengs", None, 20),
    "falter": (["#f8d860", "#f0a828", "#d87818"], "laengs", GOLD, 30), "falter2": (["#f0a828", "#e06a1c", "#b83a18"], "laengs", GOLD, 30), "falterfleck": (["#2a2030", "#4a3048"], "laengs", None, 22), "falterauge": ("#4a90e0", "perle"), "leib": (["#3a2a34", "#1c141c"], "quer", None, 20),
    "fell": (["#c98a4c", "#9a5c2c", "#6e3c1c"], "laengs", GOLD, 34), "fell2": (["#8a5228", "#5a3218"], "laengs", GOLD, 34), "huf": (["#3a2c24", "#1c1410"], "laengs", None, 20), "borste": (["#5a3218", "#2c1810"], "laengs", None, 40), "ruessel": (["#e8b098", "#c08070"], "laengs", None, 20), "nase": (["#1c1410", "#3a2c24"], "laengs", None, 20),
    "hauer": (["#fffdf0", "#f0e4c0"], "laengs", None, 30), "ohr": (["#7a4420", "#a86a38"], "laengs", GOLD, 24), "ohrinnen": (["#e8b8a0", "#d09078"], "laengs", None, 24), "wedelw": (["#ffffff", "#e8e4da"], "laengs", None, 30), "wedelr": (["#c98a4c", "#8a5228"], "laengs", None, 30),
    "latz": (["#fff6e0", "#f0dcb4"], "laengs", None, 30), "geweih": (["#f0e0b8", "#c8a468", "#94703c"], "laengs", None, 30), "schnauze": (["#fff0d8", "#e0c49c"], "laengs", None, 20), "tupfen": ("#fff8e6", "knoten"),
    "kehle": (["#ff6a3c", "#c8281c"], "laengs", None, 24), "frosch": (["#4a8a34", "#86bc4c", "#c0d868"], "laengs", GOLD, 28), "frosch2": (["#2f6a28", "#5c9238"], "laengs", GOLD, 28), "froschbauch": (["#fbf6c8", "#dcd890"], "laengs", None, 24), "froschfleck": ("#2f6428", "knoten"),
    "schirm": (["#e8503a", "#c02c24", "#8c1820"], "laengs", GOLD, 40), "schirm2": (["#fbf0d4", "#ecd8a8", "#d0b478"], "laengs", GOLD, 40), "knauf": (["#3a2c24", "#1c1410"], "laengs", None, 20), "stock": (["#8a5a38", "#5a3a24"], "laengs", None, 50),
    "fuss": (["#ffffff", "#e8e4da"], "laengs", None, 20), "geta": (["#7a4a2c", "#4a2c1c"], "laengs", None, 20), "hose": (["#7c6cc4", "#5a4aa4", "#3a2c7c"], "laengs", GOLD, 44), "gewand": (["#e04038", "#c0242c", "#8c1424"], "laengs", GOLD, 48), "gewand2": (["#a81c28", "#74101c"], "laengs", GOLD, 48),
    "guertel": (["#f8dc84", "#d8a038"], "quer", None, 20), "kragen": (["#ffffff", "#ece8dc"], "laengs", GOLD, 24), "saum": (["#f8dc84", "#d8a038"], "quer", None, 20), "haut": (["#fbe6cc", "#f0cda8"], "laengs", None, 24), "haar": (["#2a2830", "#101014"], "laengs", None, 24), "ohr2": (["#f4d4b0", "#e0b088"], "laengs", None, 20),
    "hut": (["#34323c", "#18161c"], "laengs", GOLD, 34), "hutband": (["#6a6470", "#3a3640"], "quer", None, 20), "mund": (["#c83a34", "#a82824"], "laengs", None, 20), "bart": (["#2a2830", "#101014"], "laengs", None, 24),
    "schweif": (["#1d2130", "#0f1018"], "laengs", GOLD, 48), "schweif2": (["#d8a038", "#fbe08c"], "laengs", None, 30), "augenring": (["#f8dc84", "#d8a038"], "laengs", None, 20), "augenkern": (["#3a6ad8", "#1c3a94"], "laengs", None, 20), "schuppe": (["#e87a28", "#fbc454"], "laengs", GOLD, 20), "mantel": (["#e8a82c", "#fbe08c"], "laengs", GOLD, 24),
    "kamm": (["#c0242c", "#f0603c"], "laengs", GOLD, 30), "lappen": (["#e04038", "#a81c28"], "laengs", None, 20), "schenkel": (["#ffffff", "#e8e4da"], "laengs", GOLD, 40),
    "schale": (["#f0583c", "#c8281c"], "laengs", GOLD, 60), "schale2": (["#8c1420", "#c0242c"], "laengs", GOLD, 50), "fussring": (["#8c1420", "#5a0c14"], "laengs", GOLD, 30), "schaleinnen": (["#c8281c", "#e8503a"], "laengs", GOLD, 60), "sake": (["#fdf0d0", "#e8c88c"], "laengs", GOLD, 60),
    "schrift": (["#fbe6a0", "#e0b050"], "laengs", None, 24),
    "tomoe": (["#d8302c", "#a81c24"], "laengs", "#e0b050", 34), "staub": ("#fbd048", "knoten"), "kern": ("#e8a428", "knoten"),
}
LINIEN = {"nadel": "#c7a34a", "faden": "#ffe7a0", "rippe": "#d8b85c", "ader": "#8fbf74", "stiel": "#6f8a3c", "irisader": "#1c1f60", "halm": "#b08c48", "falte": "#5a0c18", "strich": "#5a3218", "maul": "#2c1810", "streif": "#6a5c50", "fuehler": "#d8a840", "braue2": "#1c1a1e", "lid": "#1c1a1e", "kiel": "#fbe08c"}


def haelften(p):
    """Zerlegt ein Blatt an seiner Mittelrippe; alle Blätter in natur.py beginnen am Stiel und laufen einmal herum"""
    n = len(p) // 2
    a, b = p[:n], p[::-1][:n]
    m = (a + b) / 2
    return np.concatenate([a, m[::-1]]), np.concatenate([b, m[::-1]])


def naehe(s, teile, farben=None, kontur=None, dick=None):
    """Stickt Teile aus natur.py; farben und kontur weichen für einzelne Arten von GARN ab"""
    for t in teile:
        p = np.asarray(t.p, float)
        if t.breite:
            c = (farben or {}).get(t.art) or LINIEN.get(t.art, "#cf9238")
            s.kordel(p, c, max(t.breite, 1.8), 6)
            continue
        g = GARN.get(t.art, (["#ff00ff"], "laengs", None, 30))
        if g is None:
            continue
        if g[1] in ("knoten", "perle"):
            m = p.mean(0)
            r = np.hypot(*(p - m).T)
            s.knoten(*m, (r.min() + r.max()) / 2 * 1.1, (farben or {}).get(t.art, g[0]), g[1] == "perle")
            continue
        f, modus, k, stich = g
        f = (farben or {}).get(t.art, f)
        k = (kontur or {}).get(t.art, k)
        gross = np.ptp(p, axis=0).max()
        if modus == "blatt" and gross > 26:
            a, b = haelften(p)
            q = math.radians(t.ri)
            o = a.mean(0) - b.mean(0)
            z = 1 if math.cos(q) * o[1] - math.sin(q) * o[0] > 0 else -1  # auf welcher Seite der Rippe a liegt
            polys = [(a, t.ri + z * 38), (b, t.ri - z * 38)]
        else:
            polys = [(p, t.ri + (90 if modus == "quer" else 0))]
        v = None
        if modus == "polster":
            cy, h = p[:, 1].max(), np.ptp(p[:, 1])
            v = lambda x, y, cy=cy, h=h: (cy - y) / h
        elif modus == "blatt":
            lo = (p @ [math.cos(math.radians(t.ri)), math.sin(math.radians(t.ri))])
            v = lambda x, y, u=(math.cos(math.radians(t.ri)), math.sin(math.radians(t.ri))), l0=lo.min(), l1=lo.max(): (x * u[0] + y * u[1] - l0) / (l1 - l0 + 1e-6)
        s.sticke(polys, f, stich, 3.1 if gross > 60 else 2.7, v, 4.2 if gross > 60 else 2.8, t.art in ("schrift", "guertel", "saum", "mantel"))
        if k and gross > 34:
            s.kordel(p, k, dick or (3.6 if gross > 90 else 3.0), 6.4, True)


def aeste(s, anschluss=(), weit=9999, farben=("#8a5a38", "#6a4229", "#4a2c1c"), kontur="#caa04a"):
    """Stickt die gesammelten Äste als ein Stück; anschluss: (Punkt, Breite am Ast, Breite am Ende) von allem, was daran wächst"""
    alle = list(s.holz)
    for q, b0, b1 in anschluss:
        z = zweig_zu(q, s.holz, b0, b1, weit=weit)
        if z:
            alle.append(z)
    alle.sort(key=lambda a: max(a[1]))
    formen = []
    for p, w in alle:
        formen.append(rohr(p, w, rund=True))
        c = spline(p, 8)
        # Der Faden folgt dem Ast: je Stück eine eigene Richtung
        n = max(2, len(p) - 1)
        k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w)
        nq = senkrecht(c) * k[:, None] / 2
        stuecke = []
        for j in range(n):
            a, b = int(j * (len(c) - 1) / n), int((j + 1) * (len(c) - 1) / n) + 1
            v = c[b - 1] - c[a]
            stuecke.append((np.concatenate([c[a:b] + nq[a:b], (c[a:b] - nq[a:b])[::-1]]), math.degrees(math.atan2(v[1], v[0]))))
        g = np.random.default_rng(int(abs(c[0][0]) + abs(c[-1][1])))
        ph = g.uniform(0, 6)
        s.sticke(stuecke, farben, 46, 3.2, lambda x, y: .5 + .22 * math.sin(x * .031 + y * .013 + ph), 4.2 if max(w) > 26 else 2.6)
    # Umrisse nur, wo kein anderer Ast liegt
    gross = [np.zeros((H + 400, W + 400), bool) for _ in formen]
    for g, f in zip(gross, formen):
        im = Image.new("L", (W + 400, H + 400))
        ImageDraw.Draw(im).polygon([tuple(z + 200) for z in f], fill=255)
        g[:] = np.asarray(im) > 0
    for i, f in enumerate(formen):
        p = gleich(np.concatenate([f, f[:1]]), 2)
        xi = np.clip(np.round(p + 200).astype(int), 0, [W + 399, H + 399])
        frei = np.ones(len(p), bool)
        for j, g in enumerate(gross):
            if j != i:
                frei &= ~g[xi[:, 1], xi[:, 0]]
        e = np.flatnonzero(np.diff(np.concatenate([[0], frei.astype(int), [0]])))
        duenn = max(alle[i][1]) < 20
        for a, b in zip(e[::2], e[1::2]):
            if b - a > 5:
                s.kordel(p[a:b], kontur, 2.6 if duenn else 3.6, 6.4)
    s.holz = []


def sonne(s, x, y, r, farben=("#e4452c", "#d42a22", "#b3141d")):
    s.sticke([(kreis(x, y, r, 90), -4)], farben, 62, 3.6, lambda a, b: (b - y + r) / (2 * r))
    s.kordel(kreis(x, y, r, 90), "#d8a048", 4.6, zu=True)


def wolke(s, x, y, l, h=40, farben=("#e9c875", "#c99a3e", "#e3bd63")):
    """Wolkenband mit runden Enden, wie auf den Goldwolken alter Stellschirme"""
    r = h / 2
    a = np.linspace(math.pi / 2, math.pi * 1.5, 20)
    p = np.concatenate([np.stack([x + r + r * np.cos(a), y + r * np.sin(a)], 1), np.stack([x + l - r - r * np.cos(a), y - r * np.sin(a)], 1)])
    s.sticke([(p, 0)], farben, 70, 3.4, gold=True)
    s.kordel(p, "#e0b060", 4, zu=True)


def goldwolken(s, *w):
    for x, y, l in w:
        wolke(s, x, y, l)


def band(s, x, y, dreh, farbe, gedicht=None, h=880, b=196):
    """Gedichtstreifen aus Satin, mit Goldkordel aufgenäht"""
    toene = {"rot": ["#e8382e", "#cf1f24", "#a81420"], "blau": ["#4a5ad0", "#3440a8", "#222a7c"]}[farbe]
    p = streifen(x, y, h, b, dreh)
    s.sticke([(p, 90 + dreh)], toene, 90, 3.2, lambda a, c: .5 + .5 * math.sin((c - y) / h * 9 + (a - x) / b), 7)
    s.kordel(p, "#e0b050", 5.4, 7.5, True)
    k = drehe(np.array([(-b * .34, -h / 2 + 26), (b * .28, -h / 2 + 26)]), dreh) + [x, y]
    m = streifen(x, y, h, b - 34, dreh)
    s.kordel(m, "#c98a34", 2.2, zu=True)
    if gedicht:
        naehe(s, schrift(gedicht, x, y, h * .86, b * .74, dreh))


# ---------------------------------------------------------------- Die Karten
def maerz(s, blueten, laubwerk=(), knospen=()):
    aeste(s, [((x, y), 13, 8) for x, y, *_ in blueten] + [((x, y), 11, 5) for x, y, *_ in laubwerk] + [((x - r * .7 * math.cos(math.radians(w)), y - r * .7 * math.sin(math.radians(w))), 11, 6) for x, y, r, w in knospen], farben=("#7a4a40", "#5a342e", "#3c2220"))
    for q in laubwerk:
        naehe(s, laub(*q, adern=3), {"blatt": ["#7a4a2c", "#a86a3c", "#7fa04c"]})
    for x, y, r, w in knospen:
        naehe(s, knospe(x, y, r, w, "kirsche"), {"kelch": ["#8a3a40", "#b85a58"]})
    for i, (x, y, r, *m) in enumerate(blueten):
        naehe(s, kirschbluete(x, y, r, i * 31 % 72, neig(*m) if m else None))


def pflaumen(s, blueten, knospen=()):
    aeste(s, [((x, y), 18, 12) for x, y, *_ in blueten] + [((x - r * .7 * math.cos(math.radians(w)), y - r * .7 * math.sin(math.radians(w))), 15, 9) for x, y, r, w in knospen])
    for q in knospen:
        naehe(s, knospe(*q))
    for i, (x, y, r, *m) in enumerate(blueten):
        naehe(s, pflaumenbluete(x, y, r, i * 29 % 72, neig(*m) if m else None))


def polsterwald(s, *q):
    aeste(s, [((x, y + b * .12), 34, 18) for x, y, b in q])
    for x, y, b in q:
        naehe(s, polster(x, y, b, b * .55))


def halme(s, *q):
    for x, y, w, l, b, *r in q:
        naehe(s, schwert(x, y, w, l, b, *r))


ROT = {"ahorn": GARN["ahorn"][0]}
GELB = {"ahorn": ["#c87a1c", "#f0b434", "#fbe07c"], "stiel": "#b08c3c"}
GRUEN = {"ahorn": ["#2f6a3c", "#6ea04c", "#c0c860"], "stiel": "#7f9a44"}
ORANGE = {"ahorn": ["#c04a14", "#ee8428", "#fbbc4c"], "stiel": "#b06a2c"}


def ahorne(s, *q):
    if s.holz:  # Die Stiele wachsen an den Zweigen
        aeste(s, [((x - .60 * r * math.cos(math.radians(w)), y - .60 * r * math.sin(math.radians(w))), 13, 7) for x, y, r, w, f in q], 170)
    for x, y, r, w, f in q:
        naehe(s, ahornblatt(x, y, r, w), f)


def huegel(s, hoehe, grün=True):
    """Kuppe mit Grasnarbe, darauf Schilf"""
    x = np.linspace(-20, W + 20, 60)
    for k, (h, t) in enumerate(((hoehe + 70, ["#35506a", "#22385a", "#182a48"]), (hoehe, ["#4c7068", "#2f5550", "#1c3a3c"]), (hoehe - 210, ["#6a8a66", "#44684f", "#284a3c"]))):
        m = (300, 720, 380)[k]
        y = H - h * np.exp(-((x - m) / (620 + 60 * k)) ** 2)
        s.sticke([(np.concatenate([np.stack([x, y], 1), [(W + 20, H + 20), (-20, H + 20)]]), (18, -16, 12)[k])], t, 64, 3.8, lambda a, b, h=h: min(1, max(0, (b - (H - h)) / 520)))
        s.kordel(np.stack([x, y], 1), "#c9a050", 4)


def szene(s, k):
    m, art = int(k[:2]), k[3:]
    if m == 1:
        stamm = lambda p, w: s.holz.append((p, w))
        if art == "hikari":
            sonne(s, 645, 455, 268)
            goldwolken(s, (-60, 1010, 360), (60, 1052, 420), (560, 250, 520), (700, 208, 360), (620, 1090, 420))
            stamm([(1010, 1660), (900, 1520), (760, 1450), (640, 1420), (500, 1470), (330, 1440), (190, 1470)], [120, 84, 66, 54, 46, 34, 18])
            polsterwald(s, (830, 1330, 210), (560, 1345, 175), (300, 1385, 190), (95, 1500, 150), (700, 1530, 170))
            naehe(s, setze(kranichflug(), 478, 770, .86, 2, um=(490, 740)))
        elif art == "kasu-1":
            goldwolken(s, (520, 210, 520), (640, 252, 420), (-60, 560, 330), (40, 602, 300))
            stamm([(300, 1660), (360, 1420), (520, 1180), (470, 960), (560, 760), (540, 600)], [150, 118, 92, 74, 52, 24])
            stamm([(505, 1210), (660, 1120), (800, 1130)], [60, 44, 18])
            stamm([(480, 1000), (330, 900), (210, 910)], [52, 36, 16])
            stamm([(400, 1390), (240, 1300), (140, 1320)], [56, 38, 16])
            polsterwald(s, (540, 580, 220), (210, 860, 180), (740, 830, 185), (800, 1090, 190), (150, 1270, 165), (560, 1390, 170), (850, 1440, 170), (300, 1530, 190))
        elif art == "kasu-2":
            goldwolken(s, (-60, 300, 420), (60, 342, 380), (560, 700, 460), (480, 1500, 500))
            stamm([(-30, 420), (180, 470), (380, 420), (580, 520), (760, 480), (880, 540)], [130, 104, 80, 58, 40, 18])
            stamm([(300, 430), (420, 640), (380, 860), (520, 1060), (500, 1180)], [76, 60, 48, 34, 16])
            stamm([(410, 900), (250, 1020), (170, 1150)], [44, 30, 14])
            polsterwald(s, (170, 370, 200), (480, 330, 180), (800, 420, 195), (640, 680, 185), (200, 730, 170), (620, 1000, 190), (180, 1130, 180), (470, 1250, 200), (800, 1280, 175))
        else:
            goldwolken(s, (-60, 330, 330), (700, 1240, 420), (620, 1282, 420))
            stamm([(1000, 700), (820, 640), (640, 700), (420, 620), (240, 660)], [110, 80, 58, 38, 18])
            stamm([(-30, 1440), (200, 1400), (430, 1450), (640, 1400)], [100, 76, 50, 20])
            polsterwald(s, (800, 560, 190), (240, 610, 185), (790, 890, 170), (180, 1040, 165), (210, 1340, 190), (680, 1350, 200), (440, 1500, 190))
            band(s, 500, 800, 6, "rot", "akayoroshi")
    elif m == 2:
        A = lambda p, w: s.holz.append((p, w))
        if art == "tane":
            goldwolken(s, (-60, 220, 420), (50, 262, 380), (640, 130, 400))
            A([(1000, 1330), (820, 1230), (640, 1150), (420, 1160), (240, 1080), (150, 1110)], [130, 96, 72, 52, 34, 14])
            A([(700, 1180), (780, 960), (760, 700), (840, 430), (820, 260)], [62, 48, 38, 26, 10])
            A([(330, 1130), (260, 1330), (300, 1490)], [40, 28, 12])
            pflaumen(s, [(790, 640, 100), (860, 900, 88, 30, .7), (690, 1270, 112), (300, 1330, 104), (150, 1080, 80, -40, .7), (830, 1440, 92)], [(834, 330, 30, -70), (802, 440, 26, 200), (560, 1400, 28, 100), (470, 1290, 30, 60), (900, 700, 26, 10)])
            naehe(s, setze(haltungen.grasmuecke("singt"), 118, 590, 1.24))
        elif art == "kasu-1":
            A([(250, 1660), (300, 1480), (460, 1300), (420, 1080), (540, 860), (500, 620), (600, 330), (590, 200)], [150, 120, 96, 78, 60, 44, 28, 10])
            A([(440, 1300), (640, 1240), (760, 1060), (740, 800), (800, 600)], [66, 52, 40, 28, 10])
            A([(430, 1090), (270, 980), (230, 760), (260, 560)], [50, 36, 26, 10])
            pflaumen(s, [(470, 1300, 128), (700, 1130, 116), (330, 1010, 112, 20, .8), (560, 800, 118), (240, 720, 90, -30, .7), (760, 760, 98), (640, 1440, 96, 10, .75), (230, 1430, 104)], [(592, 290, 32, -80), (560, 450, 28, 200), (640, 480, 30, -10), (262, 540, 28, -80), (802, 560, 30, -70), (840, 960, 28, 10), (180, 900, 26, 180), (830, 1290, 28, 30)])
        elif art == "kasu-2":
            A([(1010, 1500), (820, 1420), (640, 1260), (660, 1040), (480, 900), (440, 660), (320, 520), (290, 330)], [150, 118, 92, 74, 58, 42, 28, 10])
            A([(650, 1080), (800, 940), (780, 700), (860, 480), (850, 330)], [58, 44, 34, 24, 10])
            A([(620, 1270), (420, 1290), (250, 1180), (180, 1020)], [56, 40, 28, 10])
            pflaumen(s, [(640, 1230, 132), (470, 880, 118), (790, 890, 112), (380, 560, 100, -30, .75), (300, 1230, 116), (850, 1330, 108), (450, 1470, 100, 0, .75), (800, 600, 86, 40, .7)], [(292, 380, 32, -90), (260, 470, 28, 200), (848, 380, 30, -90), (180, 1060, 30, -80), (560, 700, 28, 10), (180, 1420, 28, 180), (700, 1500, 26, 60)])
        else:
            A([(120, 1660), (200, 1440), (170, 1200), (260, 960), (220, 700), (300, 420), (290, 200)], [130, 104, 84, 66, 48, 30, 10])
            A([(190, 1380), (420, 1340), (640, 1420), (840, 1330)], [60, 48, 34, 12])
            A([(1000, 900), (860, 780), (830, 560), (760, 360), (780, 180)], [90, 64, 46, 30, 10])
            pflaumen(s, [(190, 1180, 112), (270, 720, 96, -20, .8), (820, 700, 116), (760, 380, 92, 30, .75), (690, 1390, 124), (290, 1450, 104), (860, 1090, 90)], [(290, 260, 30, -90), (340, 380, 28, -10), (782, 230, 30, -80), (850, 1280, 28, -30), (150, 880, 28, 180)])
            band(s, 520, 800, -6, "rot", "akayoroshi")
    elif m == 3:
        A = lambda p, w: s.holz.append((p, w))
        if art == "hikari":
            A([(-30, 520), (180, 440), (420, 460), (640, 330), (860, 230), (1010, 210)], [70, 56, 46, 36, 26, 20])
            A([(420, 455), (560, 600), (780, 680), (900, 700)], [36, 28, 20, 8])
            maerz(s, [(150, 150, 118), (420, 120, 112), (690, 160, 124), (900, 330, 116), (300, 340, 126), (560, 380, 120), (800, 560, 112), (110, 480, 116), (400, 580, 112), (640, 640, 108), (180, 700, 108), (870, 780, 96)],
                  [(250, 230, 200, 110, 44), (520, 250, -20, 110, 44), (820, 210, -40, 110, 44), (690, 440, 30, 110, 44), (230, 560, 120, 110, 44), (510, 700, 60, 110, 44)], [(560, 230, 24, 100), (240, 460, 22, 90), (720, 760, 24, 80)])
            # Vorhang mit Falten, an Kordeln aufgehängt
            x = np.linspace(40, 940, 90)
            oben = 850 + 44 * np.sin((x - 40) / 900 * math.pi) + 7 * np.sin(x / 34)
            for i, (t0, t1, f) in enumerate(((0, 210, ["#6a50b8", "#4a3496", "#332070"]), (210, 330, ["#fbf4e2", "#eee0bc", "#d8c490"]), (330, 760, ["#e44034", "#c4222a", "#941424"]))):
                p = np.concatenate([np.stack([x, oben + t0], 1), np.stack([x, oben + t1 + (0 if i < 2 else 0)], 1)[::-1]])
                s.sticke([(p, 90)], f, 80, 3.4, lambda a, b: .5 + .5 * math.sin(a / 34 + 1.2 + .4 * math.sin(b / 160)), 6)
                s.kordel(p, "#d8a048", 4.4, zu=True)
            for i in range(5):
                cx = 130 + i * 180
                cy = 1000 + 44 * math.sin((cx - 40) / 900 * math.pi) - 44
                naehe(s, chrysantheme(cx, cy + 2, 62, 0), kontur={f"kiku{i}": None for i in range(4)})
            s.kordel(np.stack([x, oben - 2], 1), "#e8b858", 13, 12)
            for i in range(6):
                cx = 70 + i * 167
                cy = 850 + 44 * math.sin((cx - 40) / 900 * math.pi)
                s.sticke([(np.array([(cx - 15, cy - 26), (cx + 15, cy - 26), (cx + 15, cy + 60), (cx - 15, cy + 60)]), 0)], ["#fbe8b0", "#d8a848"], 40)
                s.kordel([(cx - 15, cy - 26), (cx + 15, cy - 26), (cx + 15, cy + 60), (cx - 15, cy + 60)], "#a8742c", 3, zu=True)
            goldwolken(s, (-60, 1500, 480), (560, 1470, 480))
        elif art == "kasu-1":
            A([(1000, 1660), (860, 1440), (900, 1160), (780, 900), (820, 620), (700, 380), (720, 180)], [170, 136, 108, 84, 60, 38, 12])
            A([(880, 1180), (640, 1120), (440, 1180), (240, 1120)], [70, 54, 38, 12])
            A([(790, 900), (580, 800), (400, 660), (260, 640)], [56, 44, 30, 10])
            maerz(s, [(270, 1090, 130), (520, 1170, 122), (420, 690, 128), (640, 830, 112, 30, .8), (700, 420, 122), (240, 560, 100, -30, .8), (560, 1410, 126), (290, 1390, 104), (850, 640, 100), (470, 400, 96, 10, .75)],
                  [(350, 960, -120, 120, 46), (620, 640, -100, 120, 46), (760, 260, -30, 130, 48), (180, 1250, 150, 110, 44), (700, 1280, 60, 120, 46)], [(330, 520, 24, 210), (590, 330, 26, 200), (830, 330, 26, -40), (150, 960, 24, 200), (420, 1300, 24, 100)])
        elif art == "kasu-2":
            A([(-30, 1240), (180, 1180), (380, 1240), (560, 1080), (760, 1060), (880, 900)], [160, 126, 96, 72, 48, 12])
            A([(330, 1220), (420, 960), (360, 700), (460, 460), (430, 260)], [82, 62, 46, 30, 10])
            A([(640, 1080), (700, 820), (820, 620), (800, 420)], [50, 38, 26, 10])
            maerz(s, [(380, 1000, 130), (620, 1130, 122), (180, 1130, 116), (340, 640, 124), (800, 940, 118), (740, 660, 120), (470, 370, 112, 20, .8), (820, 380, 98, -30, .8), (500, 1400, 126), (800, 1370, 112), (220, 1420, 108), (180, 820, 96, 40, .75)],
                  [(560, 860, -70, 120, 46), (260, 460, 200, 120, 46), (640, 420, -60, 120, 46), (660, 1290, 40, 110, 44), (90, 960, 160, 110, 44)], [(430, 240, 26, -90), (610, 560, 24, 200), (900, 760, 24, -30), (340, 1250, 24, 100)])
        else:
            A([(1000, 500), (800, 440), (600, 330), (380, 340), (200, 240)], [110, 82, 58, 36, 12])
            A([(-30, 1340), (190, 1290), (400, 1390), (640, 1340), (840, 1420)], [120, 92, 66, 42, 12])
            maerz(s, [(790, 430, 120), (560, 270, 108), (250, 290, 116), (170, 620, 106), (820, 770, 112), (160, 1010, 112), (230, 1330, 126), (840, 1130, 116), (620, 1400, 122), (430, 1480, 100)],
                  [(690, 560, 100, 120, 46), (330, 420, 80, 110, 44), (80, 800, 130, 100, 40), (870, 950, 50, 110, 44), (340, 1180, -60, 110, 44)], [(400, 220, 24, -70), (900, 610, 24, 10), (90, 470, 24, 190), (730, 1260, 24, -50)])
            band(s, 500, 830, 7, "rot", "miyoshino")
    elif m == 4:
        G = {"stiel": "#8a7a3c"}

        def laube(p, w, fiedern, trauben):
            """Ranke quer über die Karte; jede Traube hängt mit ihrem Stiel daran, die vorderen verdecken die langen Stiele der hinteren"""
            c = spline(p, 40)
            def an(x):
                i = int(np.argmin(np.abs(c[:, 0] - x)))
                return c[i]
            for x, y, l, r, n in sorted(trauben, key=lambda t: -t[1]):
                a = an(x)
                s.kordel(spline([a, (x + 6, (a[1] + y) / 2), (x, y + 8)], 12), "#7f8a44", 4.2, 6)
            s.holz.append((p, w))
            aeste(s, farben=("#8a6a44", "#6a4c30", "#4a3220"))
            for x, w_, l, *b in fiedern:
                naehe(s, fieder(*an(x), w_, l, bieg=b[0] if b else .18), G)
            for x, y, l, r, n in sorted(trauben, key=lambda t: -t[1]):
                naehe(s, glyzinie(x, y, l, r, n), G)
        if art == "tane":
            sonne(s, 560, 640, 262, ("#fbf0c8", "#f2dc9a", "#e0bc6a"))
            goldwolken(s, (-60, 1330, 420), (40, 1372, 380), (640, 1420, 420))
            laube([(1010, 150), (800, 190), (560, 120), (330, 180), (120, 120)], [90, 66, 48, 30, 10],
                  [(800, 70, 200), (560, 110, 180, -.18), (320, 120, 170, -.18), (150, 60, 150), (900, 110, 190, -.16), (680, 100, 180)],
                  [(870, 270, 700, 46, -.03), (120, 260, 760, 46, .03), (250, 270, 430, 40, 0), (745, 270, 330, 38, 0)])
            naehe(s, setze(haltungen.kuckuck(), 500, 960, .94, 24), {"koerper": ["#8a7460", "#6a5444", "#4c3a30"], "hand": ["#4c3a30", "#7a6450"], "arm": ["#5a463a", "#8a7460"], "deck0": ["#6a5444", "#a08a70"], "deck1": ["#8a7460", "#c0a888"], "bug": ["#a08a70", "#6a5444"], "schwanz": ["#5a463a", "#3a2a24", "#e8dcc4"], "bauch": ["#fffaf0", "#eadfca"]})
        elif art == "kasu-1":
            laube([(1010, 130), (780, 200), (520, 140), (280, 220), (60, 160)], [110, 80, 58, 40, 20],
                  [(860, 80, 230), (640, 110, 220, -.18), (400, 70, 230), (190, 110, 210, -.18), (740, 140, 200, -.16), (300, 160, 190, -.16)],
                  [(170, 310, 880, 50, .03), (480, 270, 1150, 56, -.02), (770, 300, 930, 50, .02), (890, 260, 560, 42, 0), (330, 300, 540, 42, 0), (630, 270, 620, 42, 0)])
        elif art == "kasu-2":
            laube([(-30, 110), (200, 200), (430, 130), (680, 210), (930, 150)], [110, 84, 60, 40, 18],
                  [(150, 110, 230, -.18), (420, 60, 240), (640, 110, 220, -.18), (820, 70, 210), (540, 150, 200, -.14)],
                  [(130, 290, 700, 46, .03), (360, 280, 1000, 54, .02), (640, 300, 1140, 54, -.02), (870, 270, 800, 46, 0), (245, 290, 420, 40, 0), (500, 270, 560, 42, 0), (765, 290, 470, 40, 0)])
        else:
            laube([(1010, 170), (760, 110), (500, 190), (260, 130), (40, 200)], [100, 74, 54, 36, 16],
                  [(830, 100, 220, -.16), (640, 60, 200), (340, 110, 220, -.18), (150, 70, 200)],
                  [(160, 300, 940, 48, .03), (840, 280, 1060, 52, -.02), (330, 270, 640, 42, 0), (690, 270, 560, 40, 0)])
            band(s, 500, 810, -5, "rot")
    elif m == 5:
        def iriden(*q):
            for x, y, r, w in q:
                naehe(s, [Teil("schwert", rohr([(x + (x - 488) * -.10, 1640 if art != 'tane' else 1290), (x, y + 60)], [22, 18]), -90)])
                naehe(s, irisbluete(x, y, r, w), {"ast": ["#174a34"]})
        def knosp(x, y, w):
            naehe(s, [Teil("schwert", rohr([(x + 20, 1640 if art != 'tane' else 1290), (x, y + 60)], [20, 16]), -90), Teil("dom", feder(x, y + 90, w, 170, 60), w), Teil("schwert2", feder(x, y + 150, w, 150, 50), w)])
        if art == "tane":
            goldwolken(s, (-60, 180, 420), (60, 222, 380), (650, 300, 420))
            halme(s, (120, 1290, -84, 870, 58, .05), (260, 1290, -92, 970, 60, -.03), (420, 1290, -80, 870, 56, .08), (640, 1290, -98, 990, 60, -.05), (780, 1290, -86, 910, 58, .04), (880, 1290, -78, 730, 54, .10), (540, 1290, -90, 750, 54, .02))
            iriden((300, 560, 142, -4), (680, 440, 150, 5))
            knosp(500, 640, -88)
            halme(s, (180, 1290, -100, 670, 54, -.12, .7), (720, 1290, -82, 650, 54, .1, .72))
            # Wasser und die Bretterbrücke im Zickzack
            for i in range(5):
                y = 1240 + i * 72
                x = np.linspace(30, 950, 60)
                p = np.stack([x, y + 11 * np.sin(x / 62 + i * 1.7)], 1)
                s.sticke([(np.concatenate([p, p[::-1] + [0, 104]]), 0)], ["#2f7f9c", "#6fb8c8", "#2a6a90"], 60, 3.6, lambda a, b: .5 + .5 * math.sin(b / 11 + a / 130), 2)
                s.kordel(p, "#eaf4ee", 3)
            def brett(p, w):
                a, b = np.array(p[0], float), np.array(p[1], float)
                n = senkrecht(np.array([a, b]))[0] * w / 2
                ri = math.degrees(math.atan2(*(b - a)[::-1]))
                q = np.array([a + n, b + n, b - n, a - n])
                s.sticke([(q, ri)], ["#b87a48", "#8a5430", "#a86a3c"], 80, 3.4, lambda x, y: .5 + .5 * math.sin(((np.array([x, y]) - a) @ n) / w * 1.1), 7)
                s.kordel(q, "#e0b050", 4.4, zu=True)
                s.kordel([a, b], "#5a341c", 2.4)
            def pfosten(x, y, h):
                q = np.array([(x - 28, y), (x + 28, y), (x + 28, y + h), (x - 28, y + h)])
                s.sticke([(q, 90)], ["#8a5430", "#5a341c"], 60)
                s.kordel(q, "#e0b050", 4, zu=True)
                e = kreis(x, y, 28, 30, .42)
                s.sticke([(e, 0)], ["#e0a868", "#c08848"], 40)
                s.kordel(e, "#e0b050", 3.4, zu=True)
            pfosten(610, 1150, 330)
            brett([(1000, 1110), (420, 1290)], 104)
            pfosten(360, 1200, 330)
            pfosten(800, 1190, 300)
            brett([(-40, 1270), (640, 1452)], 112)
            pfosten(170, 1240, 260)
            pfosten(560, 1360, 240)
        elif art == "kasu-1":
            halme(s, (120, 1640, -88, 1050, 66, .04), (240, 1640, -80, 900, 62, .08), (360, 1640, -94, 1200, 68, -.03), (640, 1640, -86, 1220, 68, .05), (780, 1640, -98, 1000, 64, -.06), (880, 1640, -92, 820, 60, .02))
            iriden((330, 520, 160, -5), (660, 720, 156, 6))
            knosp(560, 330, -86)
            halme(s, (180, 1640, -100, 760, 60, -.10, .72), (500, 1640, -88, 800, 64, .04), (620, 1640, -80, 700, 60, .10, .70), (840, 1640, -84, 640, 56, .06), (320, 1640, -92, 620, 58, -.05), (720, 1640, -90, 560, 56, 0))
        elif art == "kasu-2":
            halme(s, (100, 1640, -84, 900, 62, .06), (260, 1640, -96, 1150, 66, -.04), (440, 1640, -86, 1300, 70, .03), (700, 1640, -94, 1180, 66, -.05), (860, 1640, -86, 1000, 64, .05))
            iriden((660, 480, 162, 4), (300, 700, 158, -6), (620, 1010, 140, 3))
            halme(s, (160, 1640, -90, 700, 60, 0), (380, 1640, -82, 760, 62, .08, .74), (520, 1640, -94, 560, 58, -.04), (760, 1640, -88, 660, 58, .04), (880, 1640, -100, 560, 54, -.1, .7))
        else:
            goldwolken(s, (560, 180, 480), (660, 222, 380))
            halme(s, (100, 1640, -86, 1060, 64, .04), (240, 1640, -92, 900, 62, -.03), (640, 1640, -86, 1000, 64, .05), (780, 1640, -92, 1200, 66, -.03), (880, 1640, -84, 860, 60, .05))
            iriden((230, 470, 146, -4), (750, 620, 150, 5))
            halme(s, (170, 1640, -96, 640, 58, -.07, .72), (330, 1640, -88, 620, 58, .03), (560, 1640, -92, 520, 56, 0), (700, 1640, -82, 600, 58, .08, .72), (840, 1640, -90, 520, 54, 0))
            band(s, 490, 860, 6, "rot")
    elif m == 6:
        def rosen(*q):
            for i, (x, y, r, *n) in enumerate(q):
                naehe(s, pfingstrose(x, y, r, i * 25 + 10, neig(*n) if n else None, 3 + i))
        def blaetter(*q):
            for x, y, w, l in q:
                naehe(s, rosenlaub(x, y, w, l))
        stiel = lambda p, w=(22, 16): naehe(s, [Teil("schwert", rohr(p, w), -90)])
        if art == "tane":
            goldwolken(s, (-60, 200, 380), (60, 242, 340), (620, 720, 420), (520, 762, 330))
            stiel([(420, 1660), (440, 1400), (420, 1200)])
            blaetter((430, 1400, 170, 330), (440, 1420, 20, 330), (420, 1200, -170, 330), (430, 1180, -10, 360), (430, 1050, -120, 300), (450, 1040, -55, 300), (440, 1480, 100, 260))
            rosen((440, 1130, 268))
            f = lambda x, y, k, w, o: naehe(s, setze([Teil(a.art, a.p * k, a.ri, a.breite and a.breite * k) for a in falter(o)], x, y, 1, w))
            f(300, 500, 172, -32, 1.0)
            f(690, 420, 150, 28, .62)
        elif art == "kasu-1":
            stiel([(500, 1660), (520, 1300), (460, 1000), (500, 760), (560, 520)], (30, 26, 20, 16, 12))
            blaetter((510, 1420, 175, 330), (520, 1440, 10, 330), (470, 1010, -160, 340), (500, 800, -20, 320), (520, 660, 200, 260), (550, 540, -40, 250), (500, 1500, 95, 260), (540, 560, 215, 230))
            rosen((470, 1130, 262), (590, 420, 170, -80, .82))
        elif art == "kasu-2":
            stiel([(460, 1660), (430, 1350), (540, 1050), (450, 700)], (30, 26, 20, 14))
            blaetter((440, 1400, 190, 330), (450, 1420, -5, 330), (520, 1080, 5, 330), (470, 760, 185, 320), (480, 780, -40, 300), (440, 1520, 80, 250), (400, 560, 215, 260), (520, 560, -35, 250))
            rosen((580, 1190, 222, 20, .9), (440, 620, 256))
        else:
            stiel([(300, 1660), (280, 1360), (360, 1150)], (26, 22, 16))
            stiel([(720, 1660), (760, 1200), (700, 700)], (26, 22, 14))
            blaetter((280, 1400, 200, 300), (300, 1440, -10, 320), (740, 1180, -10, 280), (760, 960, 190, 280), (720, 700, -30, 280), (680, 600, 200, 260), (300, 1100, 210, 260), (760, 1400, 60, 260))
            rosen((290, 1230, 212), (710, 440, 206))
            band(s, 520, 830, -6, "blau")
    elif m == 7:
        def straeucher(*q):
            for p, n, r, b, t in q:
                naehe(s, klee(p, n, r, b, t))
        if art == "tane":
            goldwolken(s, (-60, 220, 420), (60, 262, 380), (640, 640, 420))
            straeucher(([(1000, 1200), (860, 860), (640, 560), (380, 420)], 17, 30, .55, 1), ([(1000, 900), (880, 620), (740, 380), (600, 180)], 14, 28, .55, -1), ([(-20, 980), (120, 720), (300, 560)], 9, 27, .6, 1))
            naehe(s, setze(haltungen.eber("ruht"), 54, 800, .92))
            straeucher(([(-30, 1560), (240, 1460), (520, 1470), (800, 1400)], 17, 29, .5, 1), ([(1000, 1580), (860, 1470), (700, 1520), (520, 1540)], 11, 27, .5, -1))
        elif art == "kasu-1":
            straeucher(([(80, 1620), (200, 1200), (430, 780), (760, 540)], 23, 33, .55, 1), ([(160, 1620), (380, 1280), (640, 1100), (880, 1040)], 17, 32, .55, -1), ([(100, 1580), (110, 1100), (200, 680), (380, 300)], 23, 33, .55, 1), ([(200, 1620), (500, 1480), (760, 1420), (900, 1300)], 14, 30, .5, 1))
        elif art == "kasu-2":
            straeucher(([(900, 1620), (820, 1180), (600, 780), (240, 560)], 23, 33, .55, 1), ([(860, 1620), (600, 1300), (340, 1140), (90, 1120)], 17, 32, .55, -1), ([(920, 1580), (900, 1050), (800, 640), (590, 260)], 23, 33, .55, -1), ([(820, 1620), (520, 1500), (300, 1460), (110, 1350)], 14, 30, .5, 1))
        else:
            straeucher(([(60, 1620), (110, 1180), (160, 760), (330, 340)], 24, 32, .55, 1), ([(940, 1620), (900, 1150), (840, 720), (660, 270)], 25, 32, .55, -1), ([(120, 1620), (380, 1430), (640, 1390), (840, 1300)], 15, 30, .5, 1))
            band(s, 500, 820, 6, "rot")
    elif m == 8:
        rispen = lambda *q: [naehe(s, susuki(x, y, h, n, w, t), {"halm": "#c0a05c"}) for x, y, h, n, w, t in q]
        if art == "hikari":
            sonne(s, 520, 560, 330, ("#fffbe6", "#fbeebc", "#ecd28a"))
            goldwolken(s, (-60, 640, 420), (50, 682, 380), (640, 420, 420), (700, 462, 360))
            huegel(s, 420)
            rispen((250, 1600, 760, .30, 9, 1), (420, 1600, 900, -.18, 9, 1), (150, 1600, 560, -.2, 8, 1), (700, 1600, 820, .22, 9, 1), (860, 1600, 620, -.25, 8, 1), (580, 1600, 640, .28, 8, 1))
        elif art == "tane":
            huegel(s, 420)
            goldwolken(s, (-60, 1000, 380), (640, 940, 420))
            rispen((230, 1600, 560, .28, 8, 1), (760, 1600, 600, -.22, 8, 1), (600, 1600, 480, .25, 8, 1), (100, 1600, 420, -.2, 7, 1))
            G = {"koerper": ["#b09070", "#8a6a4c", "#6a4c34"], "hand": ["#4a3426", "#7a5c44"], "arm": ["#6a4c34", "#98765a"], "deck0": ["#8a6a4c", "#c0a080"], "deck1": ["#a88868", "#dcc4a0"], "bug": ["#d8c0a0", "#a08060"], "schwanz": ["#6a4c34", "#efe6d4"], "bauch": ["#fffaf0", "#e4d8c4"], "schnabel": ["#f0a030", "#d87820"]}
            for x, y in ((235, 235), (530, 270), (820, 330), (290, 525), (350, 815)):  # im Keil, von oben gesehen
                naehe(s, setze(haltungen.gans("segelt"), x, y, .37, -45), G)
        elif art == "kasu-1":
            goldwolken(s, (-60, 260, 480), (80, 302, 420), (560, 560, 480))
            huegel(s, 560)
            rispen((200, 1600, 980, .22, 10, 1), (380, 1600, 1120, .20, 10, 1), (560, 1600, 900, .25, 9, 1), (760, 1600, 1040, -.2, 10, 1), (90, 1600, 700, .2, 8, 1), (680, 1600, 660, -.25, 8, 1), (880, 1600, 760, -.15, 8, 1))
        else:
            goldwolken(s, (560, 300, 480), (460, 342, 420), (-60, 620, 420))
            huegel(s, 520)
            rispen((780, 1600, 1080, -.22, 10, 1), (600, 1600, 960, -.24, 10, 1), (420, 1600, 1100, -.16, 10, 1), (240, 1600, 860, .22, 9, 1), (880, 1600, 760, -.2, 8, 1), (120, 1600, 720, .18, 8, 1), (520, 1600, 640, .25, 8, 1))
    elif m == 9:
        ROTE = {"kiku0": ["#8c1420", "#cf2c2c", "#f06a48"], "kiku1": ["#a01c24", "#dc4434", "#f88c60"], "kiku2": ["#b83028", "#ee6a44", "#ffb084"], "kiku3": ["#d05030", "#fb9860", "#ffd8b0"]}
        WEISS = {"kiku0": ["#d8c8b0", "#fbf4e6", "#ffffff"], "kiku1": ["#dccdb4", "#fdf8ec", "#ffffff"], "kiku2": ["#e4d4b4", "#fffaf0", "#ffffff"], "kiku3": ["#ecdcb0", "#fffbf0", "#ffffff"]}
        def kikus(*q):
            for x, y, r, f, *n in q:
                naehe(s, chrysantheme(x, y, r, x % 18, neig(*n) if n else None), f)
        blaetter = lambda *q: [naehe(s, kikulaub(x, y, w, l)) for x, y, w, l in q]
        stiel = lambda p, w=(24, 18): naehe(s, [Teil("schwert", rohr(p, w), -90)])
        if art == "tane":
            goldwolken(s, (-60, 200, 400), (60, 242, 360), (600, 560, 440))
            stiel([(250, 1660), (300, 1300), (260, 900), (330, 480)], (28, 24, 20, 12))
            blaetter((290, 1250, 200, 260), (300, 1200, -20, 260), (270, 1000, 190, 240), (300, 1420, 10, 260), (300, 720, -20, 240), (290, 640, 200, 230), (280, 1460, 170, 230))
            kikus((300, 910, 218, {}), )
            naehe(s, kikuprofil(350, 430, 200, -80))
            naehe(s, schale(610, 1240, 300, -9), kontur={"sake": "#d8a048"})
            naehe(s, schrift("kotobuki", 612, 1260, 96, 190, -9), {"schrift": ["#c8281c", "#8c1420"]})
        elif art == "kasu-1":
            stiel([(480, 1660), (520, 1280), (440, 960), (520, 520)], (30, 26, 22, 14))
            blaetter((500, 1380, 190, 300), (510, 1400, -5, 300), (450, 1000, 200, 280), (470, 960, -30, 300), (500, 660, 200, 260), (510, 640, -20, 280), (500, 1470, 22, 250), (470, 1490, 160, 240))
            kikus((470, 1100, 262, {}), (560, 430, 200, ROTE, -70, .88))
        elif art == "kasu-2":
            stiel([(520, 1660), (460, 1300), (560, 900), (420, 560)], (30, 26, 22, 14))
            blaetter((480, 1340, 185, 300), (490, 1360, -10, 300), (540, 960, 0, 300), (540, 900, 200, 280), (460, 620, 195, 270), (470, 640, -25, 280), (500, 1480, 165, 240), (505, 1500, 14, 240))
            kikus((600, 1210, 226, ROTE), (420, 560, 256, {}, -60, .92))
        else:
            stiel([(260, 1660), (230, 1300), (330, 900), (280, 520)], (26, 22, 18, 12))
            stiel([(760, 1660), (780, 1300), (720, 1000)], (26, 22, 14))
            blaetter((240, 1360, 200, 260), (250, 1380, -10, 280), (300, 960, 190, 260), (290, 640, 200, 240), (300, 620, -20, 260), (760, 1300, -10, 260), (740, 900, -30, 260), (770, 1450, 190, 260), (780, 760, -40, 240))
            kikus((280, 430, 196, ROTE), (740, 1120, 226, {}), (230, 1200, 156, WEISS))
            band(s, 510, 800, -6, "blau")
    elif m == 10:
        if art == "tane":
            s.holz.append(([(1000, 1660), (900, 1300), (930, 900), (820, 560), (850, 260), (760, 60)], [190, 150, 120, 96, 72, 50]))
            s.holz.append(([(850, 620), (660, 460), (440, 400), (260, 300)], [66, 48, 32, 10]))
            goldwolken(s, (-60, 1380, 520), (60, 1422, 560))
            ahorne(s, (190, 170, 140, -100, ROT), (430, 250, 130, 60, ORANGE), (650, 170, 144, -70, ROT), (880, 210, 132, -20, GELB), (120, 420, 116, 160, ORANGE), (850, 470, 130, 30, ROT), (640, 480, 110, 110, GELB), (880, 760, 118, 60, ORANGE), (860, 1060, 110, 20, ROT))
            naehe(s, setze(haltungen.hirsch("ruht"), 40, 510, .98))
            ahorne(s, (150, 1480, 110, -30, ROT), (560, 1510, 100, -140, GELB), (840, 1440, 116, 200, ROT))
        elif art == "kasu-1":
            ahorne(s, (240, 230, 190, -80, ROT), (690, 270, 200, -110, ORANGE), (480, 560, 180, 40, GELB), (170, 760, 180, 150, GRUEN), (780, 740, 190, -20, ROT), (420, 980, 200, -60, ROT), (800, 1140, 176, 70, GELB), (180, 1260, 186, 10, ORANGE), (560, 1400, 196, -120, ROT), (840, 1470, 130, 160, GRUEN))
        elif art == "kasu-2":
            s.holz.append(([(-30, 180), (200, 260), (460, 210), (700, 330), (900, 290)], [80, 60, 42, 26, 8]))
            s.holz.append(([(420, 220), (520, 470), (440, 700), (540, 900), (500, 1120)], [44, 36, 28, 18, 8]))
            s.holz.append(([(505, 520), (640, 620), (800, 680), (900, 800)], [28, 20, 14, 7]))
            s.holz.append(([(455, 680), (300, 700), (180, 860), (150, 1040)], [26, 20, 14, 7]))
            s.holz.append(([(520, 860), (680, 1000), (780, 1130)], [18, 13, 7]))
            ahorne(s, (180, 400, 184, 90, ROT), (440, 420, 150, 70, GRUEN), (720, 480, 196, 100, ORANGE), (300, 780, 180, 120, GELB), (620, 830, 190, 60, ROT), (860, 860, 140, 30, GELB), (170, 1130, 176, 70, ROT), (480, 1200, 196, 100, ORANGE), (810, 1230, 180, 80, ROT), (280, 1440, 140, 30, GRUEN), (650, 1470, 150, 140, GELB))
        else:
            s.holz.append(([(1010, 200), (780, 150), (520, 220), (260, 170), (90, 220)], [80, 58, 42, 26, 8]))
            s.holz.append(([(800, 160), (900, 400), (860, 680), (900, 980), (840, 1100)], [44, 34, 26, 16, 7]))
            s.holz.append(([(250, 180), (110, 420), (130, 700), (90, 940), (150, 1080)], [36, 28, 20, 13, 7]))
            ahorne(s, (200, 390, 178, 90, ROT), (770, 370, 184, 80, ORANGE), (150, 780, 166, 130, GELB), (830, 790, 176, 50, ROT), (190, 1160, 186, 70, ORANGE), (800, 1190, 176, 110, GELB), (330, 1440, 160, 30, ROT), (680, 1460, 166, -120, GRUEN))
            band(s, 500, 820, 6, "blau")
    elif m == 11:
        def weiden(*q):
            if s.holz:
                aeste(s, [((x, y), 12, 6) for x, y, l, n in q], farben=("#7a684c", "#5a4a34", "#3c3022"))
            for x, y, l, n in q:
                naehe(s, weide(x, y, l, n, 74))
        stamm = lambda p, w: s.holz.append((p, w))
        if art == "hikari":
            stamm([(1000, 1000), (900, 640), (930, 300), (820, 40)], [150, 120, 90, 70])
            stamm([(920, 320), (640, 150), (320, 110), (60, 50)], [64, 46, 30, 12])
            aeste(s, farben=("#7a684c", "#5a4a34", "#3c3022"))
            # Bach und Ufer
            for i in range(5):
                x = np.linspace(30, 950, 50)
                p = np.stack([x, 1080 + i * 48 + 16 * np.sin(x / 90 + i)], 1)
                s.sticke([(np.concatenate([p, p[::-1] + [0, 74]]), 0)], ["#3f8fa8", "#9ad0d4", "#3a7a9c"], 60, 3.6, lambda a, b: .5 + .5 * math.sin(b / 9 + a / 110), 2)
                s.kordel(p, "#eef6ee", 3)
            x = np.linspace(-20, 1000, 40)
            u = np.stack([x, 1290 + 26 * np.sin(x / 170 + 1)], 1)
            s.sticke([(np.concatenate([u, [(1000, 1640), (-20, 1640)]]), 6)], ["#7a9a54", "#4c7040", "#2c4c30"], 60, 3.6, lambda a, b: (b - 1270) / 300)
            s.kordel(u, "#c9a050", 4)
            naehe(s, setze(haltungen.dichter("beugt", -12), 300, 470, .92))
            naehe(s, setze(haltungen.frosch(), 60, 1230, .80))
            weiden((140, 80, 640, -.05), (250, 100, 420, .05), (390, 130, 380, -.05), (520, 150, 300, .05), (640, 170, 240, 0), (870, 240, 760, .05), (760, 200, 260, .04))
            halme(s, (120, 1590, -70, 210, 24, .1), (90, 1590, -100, 240, 24, -.1), (850, 1590, -100, 230, 24, -.1), (890, 1590, -80, 260, 24, .1))
        elif art == "tane":
            goldwolken(s, (-60, 1330, 440), (60, 1372, 420), (600, 1240, 440))
            stamm([(1000, 1660), (880, 1300), (920, 900), (830, 500), (870, 40)], [180, 146, 116, 92, 80])
            stamm([(860, 460), (620, 210), (320, 150), (60, 60)], [66, 48, 32, 12])
            weiden((150, 110, 900, -.02), (300, 150, 640, .02), (440, 170, 420, -.02), (700, 290, 330, 0), (840, 420, 1000, .02), (570, 200, 330, .04))
            for x, y, g, w in ((640, 1180, .52, 62), (380, 800, .80, -38)):
                naehe(s, setze(haltungen.schwalbe(), x, y, g, w), {"koerper": ["#3a4c98", "#24306c", "#161c48"], "hand": ["#161c48", "#34448c"], "arm": ["#1c2458", "#4a5cac"], "deck0": ["#24306c", "#5c70c4"], "deck1": ["#34448c", "#7c90dc"], "bug": ["#4a5cac", "#24306c"], "schwanz": ["#24306c", "#161c48"], "bauch": ["#fffaf0", "#eee4d0"]})
        elif art == "kasu":
            s.b *= np.clip(.42 + .30 * rausch(260, 77, okt=3), 0, 1)[..., None] * np.array([.86, .88, 1.05])
            r = np.random.default_rng(4)
            for _ in range(150):  # Regen
                x, y, l = r.uniform(40, 1000), r.uniform(40, 1540), r.uniform(60, 170)
                s.kordel([(x, y), (x - l * .30, y + l)], "#8a9cc0", 2)
            for x0, y0, b in ((180, 200, 230), (520, 150, 270), (820, 230, 220), (350, 290, 210), (660, 320, 220)):  # Wolken als Spiralen
                p = [(x0 + b * (1 if not i % 2 else .92) * math.cos(a), y0 + b * .52 * (1 + .10 * math.sin(a * 5)) * math.sin(a)) for i, a in enumerate(np.linspace(0, math.tau, 40, endpoint=False))]
                p = spline(p, 4, True)
                s.sticke([(p, 14)], ["#8a90ac", "#5a6084", "#34385c"], 56, 3.5, lambda a, c, y0=y0, b=b: (c - y0 + b * .5) / b)
                s.kordel(p, "#c9a050", 4, zu=True)
                a = np.linspace(.4, 11, 70)
                s.kordel(np.stack([x0 + b * .042 * a * np.cos(a), y0 + b * .026 * a * np.sin(a)], 1), "#d8c08c", 3)
            blitz = np.array([(560, 380), (760, 380), (610, 700), (760, 690), (470, 1080), (620, 1070), (290, 1530), (420, 1160), (270, 1175), (480, 800), (330, 812)], float)
            s.sticke([(blitz, 112)], ["#fff0a0", "#fbc42c", "#f0541c", "#c8201c"], 60, 3.2, lambda a, b: (b - 380) / 1150, 9)
            s.kordel(blitz, "#fff4c0", 4.6, zu=True)
            # Trommel des Donnergotts
            for r0, f, w in ((168, ["#8a2024", "#5a1018"], 0), (138, ["#fbf0d4", "#e4cc98"], 20)):
                s.sticke([(kreis(730, 1240, r0), w)], f, 50, 3.3, None, 8)
                s.kordel(kreis(730, 1240, r0), "#e0b050", 5, zu=True)
            for i in range(14):
                a = i * math.tau / 14
                s.knoten(730 + 153 * math.cos(a), 1240 + 153 * math.sin(a), 8, "#e8b850")
            naehe(s, tomoe(730, 1240, 116), {"tomoe": ["#d8302c", "#a81c24"]})
        else:
            stamm([(-30, 1660), (110, 1300), (60, 900), (150, 500), (110, 40)], [170, 136, 108, 86, 74])
            stamm([(130, 420), (360, 200), (640, 160), (920, 80)], [62, 46, 30, 12])
            weiden((240, 300, 1080, -.01), (350, 210, 1240, .01), (640, 170, 1080, .02), (760, 150, 1280, -.01), (880, 110, 980, 0), (500, 190, 420, .02))
            band(s, 520, 850, -5, "rot")
    else:
        rispen = lambda *q: [naehe(s, rispe(x, y, h, n, r, t), {"stiel": "#8a7a44"}) for x, y, h, n, r, t in q]
        blaetter = lambda *q: [naehe(s, paulownienblatt(x, y, r, w)) for x, y, r, w in q]
        if art == "hikari":
            goldwolken(s, (-60, 1000, 330), (600, 1090, 460))
            naehe(s, setze(haltungen.phoenix("faellt"), 60, 250, .80), {"hand": ["#5a3aa8", "#9a78e0", "#d8c4fb"], "arm": ["#c0242c", "#f0603c"], "deck0": ["#e08a24", "#fbc454"], "deck1": ["#f0b434", "#fff0a8"], "bug": ["#e84838", "#b81c28"], "koerper": ["#e84838", "#b81c28"], "hals": ["#fbd05c", "#f09a2c"], "kopf": ["#f0603c", "#c0242c"], "schweif": ["#3a9a6a", "#8adca0"], "schweif2": ["#7a58c8", "#c4a8f8"], "kiel": "#fbe08c"}, {"schweif": None})
            blaetter((250, 1300, 190, 120), (720, 1330, 200, 60), (480, 1290, 230, 92))
            rispen((270, 1330, 220, 2, 28, -.12), (485, 1340, 210, 2, 29, 0), (690, 1330, 200, 2, 28, .12))
        elif art == "kasu-1":
            blaetter((250, 1000, 270, 130), (720, 1000, 270, 50), (486, 1010, 330, 90))
            rispen((300, 1010, 480, 3, 46, -.10), (680, 1010, 480, 3, 46, .10), (488, 1020, 720, 4, 54, 0))
        elif art == "kasu-2":
            blaetter((640, 900, 300, 40), (330, 1060, 290, 140), (560, 1130, 300, 85))
            rispen((400, 1080, 640, 4, 50, -.10), (640, 940, 640, 4, 50, .08), (780, 1010, 400, 2, 42, .16))
        else:
            blaetter((300, 880, 250, 160), (690, 860, 260, 30), (330, 1220, 260, 120), (680, 1200, 270, 60), (500, 1040, 270, 90))
            rispen((330, 890, 520, 3, 46, -.12), (510, 1040, 780, 4, 52, 0), (680, 870, 500, 3, 46, .12))
            if art == "kasu-3":
                x = np.linspace(40, 940, 50)
                p = np.stack([x, 1450 + 14 * np.sin(x / 120)], 1)
                s.sticke([(np.concatenate([p, [(940, 1560), (40, 1560)]]), 0)], ["#fbe08c", "#e0b04a"], 80, 3.6)
                s.kordel(p, "#fff0b0", 4)


def glanz(s, seed):
    """Gold spiegelt, statt nur hell zu sein: In breiten Bändern liegt der Raum darin, einzelne Windungen blitzen fast weiß auf, die
    dazwischen sind tiefbraun, und an den hellsten Stellen steht ein kleiner Stern"""
    r = np.random.default_rng(seed + 5)
    g = np.clip(s.gold, 0, 1)
    hell = s.b @ np.array([.35, .5, .15], np.float32)
    a = (XX * .62 + YY * .78) / 330 + 1.1 * rausch(300, seed + 60)
    band = .5 + .5 * np.sin(a * math.tau)
    b = s.b * (.74 + .62 * band ** 2)[..., None]
    b = np.clip(b, 0, 1.2) ** np.array([1.0, 1.04, 1.16], np.float32)  # in den Tiefen satter
    # Facetten von der Größe einer Windung
    f = np.asarray(Image.fromarray(r.random((H // 5 + 2, W // 5 + 2)).astype(np.float32)).resize((W + 10, H + 10), Image.BILINEAR))[:H, :W]
    blitz = np.clip((f - .66 + .16 * band) / .22, 0, 1) ** 1.5 * np.clip((hell - .30) / .35, 0, 1)
    blitz *= 1 - .8 * np.clip((nd.uniform_filter(g, 23) - .72) / .2, 0, 1)  # große Flächen schimmern ruhig, sonst sehen sie fleckig aus
    b = misch(b, np.array([1, .95, .78], np.float32), blitz * .92)
    s.b = misch(s.b, b, g)
    # Sterne: auf gleichmäßig verteilten Stellen, nur wo das Gold hell ist
    wert = nd.gaussian_filter(g * (hell > .42), 1.2) * (.35 + band) * r.random((H, W)).astype(np.float32) ** .2
    n = 0
    for _ in range(70):
        y, x = np.unravel_index(int(np.argmax(wert)), wert.shape)
        if wert[y, x] < .5 or n >= 34:
            break
        wert[max(0, y - 88):y + 88, max(0, x - 88):x + 88] = 0
        l = r.uniform(7, 19)
        k = 34
        o = (slice(max(0, y - k), y + k), slice(max(0, x - k), x + k))
        dx, dy = np.abs(XX[o] - x), np.abs(YY[o] - y)
        d = np.hypot(dx, dy)
        st = np.exp(-(d / 2.4) ** 2) + np.exp(-dx / l * 2.2 - (dy / 1.15) ** 2) * .95 + np.exp(-dy / l * 2.2 - (dx / 1.15) ** 2) * .95 + .20 * np.exp(-(d / 9) ** 2)
        s.b[o] = misch(s.b[o], np.array([1, .98, .88], np.float32), np.clip(st, 0, 1))
        n += 1


def male(k):
    s = Stoff(seide(int(k[:2])))
    szene(s, k)
    borte(s)
    glanz(s, int(k[:2]) * 7 + len(k))
    aus = bild(s.b)
    gold = nd.gaussian_filter(s.gold, 1.0) > .42
    aus.putalpha(Image.fromarray(np.where(gold, SPUR, 255).astype(np.uint8)))
    return aus


QUELLEN = """Kartendesign „Stickerei“: 48 WebP-Dateien (dazu klein/), Seidenfäden und Goldkordel auf gewebter Seide

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/stickerei.py
"""

if __name__ == "__main__":
    aufruf("stickerei", male, QUELLEN, 48)  # Fäden vertragen das ohne sichtbaren Verlust, sonst wäre das Deck doppelt so groß
