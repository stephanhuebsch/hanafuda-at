"""Kartendesign „Goldwolken“: Blick von oben durch Löcher in goldenen Wolken, wie auf den Stellschirmen der Rinpa-Schule. Kein Kasten, der Raum ist nach allen
Seiten offen und tief: vorn Wolken aus Blattgold als Rahmen, darunter in mehreren Lagen Pflanzen, Tiere und weitere Wolken, ganz unten Meer, Fluss oder Feld.
Gemalt wie bei Kōrin und Hōitsu: ohne schwarze Umrisse, mit feinen Goldlinien, in kräftigen Steinfarben; in große Flächen ist nasse Farbe getropft
(tarashikomi). Große Vögel und Schmetterlinge haben bewegliche Flügel.

karte(monat, art) nennt die Teile von vorn nach hinten."""
from bogen import *
import haltungen

stil(pflaume="korin", kiku="korin")

LOOK = "gold"
fuss = lambda t: ((min(q.p[:, 0].min() for q in t) + max(q.p[:, 0].max() for q in t)) / 2, max(q.p[:, 1].max() for q in t))  # Mitte unten: der Punkt, auf dem ein Tier steht
GOLD, GOLD2, RAND = "#efc565", "#dca947", "#7d5220"
LINIE, KIEL, TINTE = "#e0bb66", "#a9803a", "#20242f"  # Goldlinie auf Dunklem, auf Hellem; Tusche
UNTEN = 1790  # so tief reichen Stängel und Stämme, damit man beim Neigen nie ihr Ende sieht

FARBEN = {
    "stiel": ("#7f9a4c", "#4c6b36"), "blatt": ("#5f9a68", "#1f5a4a"), "rippe": "#d9c077", "ader": "#b9a55c", "kelch": ("#6f8a48", "#3f5f38"), "kern": "#d9a83a", "staub": "#f2c64a", "faden": "#f7dfa0",
    "pflaume": ("#e0432f", "#b02a20"), "knospe": ("#8f6fd0", "#5a3f9a"), "kirsche": ("#fff6f0", "#f7c3c6"), "herz": "#d9657a", "glyzinie": ("#cbb8f0", "#8a68c8"), "glyzinie2": ("#7a52b8", "#4a2f8c"),
    "iris": ("#4a56c0", "#1f2a80"), "dom": ("#6f7fd8", "#2f3c98"), "irisader": "#9fb0f0", "irisherz": ("#5a68cc", "#2a3690"), "mal": "#f4cf5a", "schwert": ("#4f9a68", "#1c5c4c"), "schwert2": ("#8fbf78", "#3f7f58"),
    "rose0": ("#d23a4a", "#96202e"), "rose1": ("#e05a62", "#b02c3a"), "rose2": ("#ec8288", "#c8444e"), "rose3": ("#f7b4b0", "#dc6a6e"), "falter": ("#f6c84a", "#e0902c"), "falter2": ("#ee8a34", "#c8541f"), "falterfleck": "#20202a", "falterauge": "#3f6fb8", "fuehler": "#20202a", "leib": ("#3a3440", "#1a171f"),
    "kleeblatt": ("#7fae62", "#33704a"), "klee": ("#e8649c", "#b52f6c"), "klee2": ("#a8286a", "#741a4a"), "halm": "#c9a858", "wedel": ("#fff8e0", "#e0cb94"), "gras": ("#9ab062", "#4f7a48"),
    "kiku0": ("#fffdf4", "#e9dfc6"), "kiku1": ("#fffdf6", "#efe7d2"), "kiku2": ("#ffffff", "#f6f0de"), "kiku3": ("#fff9e2", "#f3e2ae"), "ahorn": ("#e2492c", "#a8231c"), "weide": ("#a9c46c", "#4f8850"),
    "glocke": ("#a98fe0", "#6a48b0"), "glocke2": ("#4f3490", "#33205f"),
    "auge": "#17151b", "glanz": "#ffffff", "schnabel": ("#d8b04a", "#8f6a2a"), "bein": ("#5a4a3a", "#3a2e26"), "braue": "#f6f0d0", "koerper": ("#9aa850", "#5f7a38"), "bauch": ("#fbf4d8", "#e6d8a4"), "schwinge": ("#8a9a48", "#4f6a32"), "schwanz": ("#7a8a40", "#465f2c"), "deck0": ("#a4b058", "#6f8a40"), "deck1": ("#b4bc68", "#839a4c"), "hand": ("#3f4a66", "#20283c"), "arm": ("#55627f", "#2c364e"), "bug": ("#7f8ba6", "#4c5a78"), "streif": "#3a4358",
    "fell": ("#a4683a", "#6a3c20"), "fell2": ("#7c4826", "#4a2816"), "huf": "#231a17", "borste": ("#5a3822", "#2c1a12"), "ruessel": ("#dba088", "#b87260"), "rachen": "#c8402c", "nase": "#2a1a14", "maul": "#2a1812", "hauer": ("#fffdf0", "#eadfbf"), "ohr": ("#8a5430", "#5a341e"), "ohrinnen": ("#e2a890", "#c08068"), "strich": "#4a2a18",
    "latz": ("#fbeed0", "#e6d0a4"), "schnauze": ("#f3dfb8", "#d9b888"), "geweih": ("#d9b888", "#8f6a42"), "tupfen": "#fff6dc", "wedelw": ("#ffffff", "#eadfc4"), "wedelr": ("#b87844", "#8f5228"),
    "frosch": ("#8fbf5a", "#4a823a"), "frosch2": ("#6a9a48", "#386832"), "froschbauch": ("#fbf6d0", "#e0dca0"), "froschfleck": "#3a642a", "kehle": ("#e4532f", "#ac2a1c"),
    "schirm": ("#d23a28", "#a0241a"), "schirm2": ("#fbeecb", "#e6cf9c"), "knauf": "#231d20", "fuss": "#fbf6ea", "geta": ("#8f5f40", "#5a3829"), "hose": ("#6f62b8", "#3f3478"), "falte": "#2a2450", "gewand": ("#3f7f9a", "#1f4f72"), "gewand2": ("#2c6484", "#173f5e"), "guertel": ("#e0a03c", "#b8742a"), "kragen": ("#ffffff", "#ece2cc"), "saum": ("#e0a03c", "#b8742a"), "haut": ("#fbe6cc", "#f0cda8"), "haar": "#1c1a1e", "ohr2": "#f0cda8", "hut": ("#38323c", "#17141a"), "hutband": "#4a4450", "braue2": "#1c1a1e", "lid": "#1c1a1e", "mund": "#c23a30", "bart": "#1c1a1e", "stock": "#6b4630",
    "schweif": ("#2f9a8a", "#1a5a6a"), "schweif2": ("#d8452e", "#981f1a"), "kiel": "#f3d480", "augenring": ("#f3d480", "#d0a040"), "augenkern": ("#3f50a8", "#223070"), "schuppe": ("#f0a23c", "#cc5824"), "hals": ("#e04a30", "#a82218"), "mantel": ("#f3d480", "#dc8a34"), "kamm": ("#e04a30", "#a82218"), "kopf": ("#f3d480", "#dc8a34"), "lappen": ("#d83a34", "#981a1a"),
}
NASS = {"blatt": ("#a9b85c", "#123f38"), "schwert": ("#7fb070", "#103f3c"), "kleeblatt": ("#b0bf60", "#1f5038"), "fell": ("#c98a4c", "#5a3018"), "schirm": ("#e8604a", "#7a1810")}  # was in die Fläche getropft wird: hell und dunkel


def tropfen(b, x, y, r, c, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for u, v in ((0, a), (.55, a * .8), (.86, a * .5), (1, 0)):
        g.add_color_stop_rgba(u, *map(float, hexf(c)), v)
    b.c.set_source(g)
    b.c.new_path()
    b.c.arc(x, y, r, 0, math.tau)
    b.c.fill()


def goldrand(c):
    return KIEL if sum(hexf(c if isinstance(c, str) else c[0])) > 1.95 else LINIE


def male(b, teile, farben=None, linie=2.6):
    """Zeichnet Formen aus natur.py: Steinfarbe, hineingetropfte Farbe, feine Goldlinie"""
    farben = FARBEN | (farben or {})
    for i, t in enumerate(teile):
        c, p = farben[t.art], np.asarray(t.p, float)
        if t.breite:
            b.lin(p, max(t.breite * .8, 1.2), c if isinstance(c, str) else c[0], 1, False)
            continue
        gross = math.sqrt(np.ptp(p[:, 0]) ** 2 + np.ptp(p[:, 1]) ** 2)
        b.fl(p, c if isinstance(c, str) else list(c), ri=t.ri)
        if t.art in NASS and gross > 60:
            r = np.random.default_rng(i + int(gross))
            with b.nur(p):
                for j in range(2 + int(gross / 90)):
                    q = p[r.integers(len(p))] * .55 + p.mean(0) * .45
                    tropfen(b, *q, gross * r.uniform(.12, .24), NASS[t.art][j % 2], .5)
        if t.art in ("deck0", "deck1", "schweif", "schwinge", "hand", "arm") and gross > 40:
            n = len(p) // 2
            m = (p[:n] + p[::-1][:n]) / 2
            b.zug(m[1:int(n * .86)][::3], [2.4, 1.8, .8], goldrand(c), .8)
        b.lin(p, linie * min(1, .5 + gross / 300), goldrand(c), .95, zu=True)


def baum(b, aeste, farbe=("#6b5646", "#4a3a34", "#2f2628"), fuss=False):
    """Stamm wie bei Kōrin: dunkel, mit moosgrünen Flecken, die im Nassen verlaufen sind"""
    geaest(b, aeste, list(farbe), LINIE, fuss, 1.7)
    r = np.random.default_rng(len(aeste) + 2)
    for p, w in aeste:
        if max(w) < 30:
            continue
        with b.nur(rohr(p, w, 16, rund=True)):
            c = spline(p, 26)
            for i in range(3, len(c), 7):
                k = np.interp(i / len(c) * (len(w) - 1), range(len(w)), w)
                tropfen(b, *(c[i] + r.uniform(-.4, .4, 2) * k), k * r.uniform(.3, .7), ("#8fae6a", "#5f8f68", "#1d1a20")[r.integers(3)], .62)


# ---------------------------------------------------------------- Wolken
def wolke(b, streifen_, seed, blatt=74):
    """Genji-Wolke: waagrechte Bänder mit runden Enden, zusammengewachsen. Blattgold in Quadraten, am Rand eine erhabene Linie"""
    b.neu()
    for x0, x1, y, h in streifen_:
        b.lin([(x0 + h / 2, y), (x1 - h / 2, y)], h, "#ffffff", 1, False)
    z = b.feld()
    r = 17 * b.k
    m = nd.gaussian_filter(z[..., 3], r, mode="nearest")
    m = np.clip((m - .5) * r * 2.4 + .5, 0, 1)
    x, y = b.ort()
    rz = np.random.default_rng(seed)
    n = rz.random((60, 60)).astype(np.float32)  # Quadrate, jedes ein wenig anders, an den Stößen doppelt und darum satter
    bx, by = x + 2000, y + 2000
    i, j = (by // blatt).astype(int) % 60, (bx // blatt).astype(int) % 60
    t = .55 * n[i, j] + .45 * rauschen(b.w, b.h, 210 * b.k, seed + 2, okt=2)
    f = hexf(GOLD) * (1 - t[..., None]) + hexf(GOLD2) * t[..., None]
    stoss = np.minimum(bx % blatt, by % blatt)
    f = f * (1 - .13 * np.clip(3.2 - stoss, 0, 1))[..., None] + .05 * (np.clip(1.6 - np.abs(stoss - 5), 0, 1))[..., None]
    fl = rauschen(b.w, b.h, 5 * b.k, seed + 4) * rauschen(b.w, b.h, 60 * b.k, seed + 5)
    f = f * (1 - .16 * glatt(.50, .62, fl))[..., None]
    tief = nd.distance_transform_edt(m > .5) / b.k  # moriage: eine aufgesetzte Linie, oben hell, unten dunkel, und außen die Schnittkante
    for o, w, c, a in ((14.5, 1.5, "#8a5a20", .70), (12, 1.6, "#fff3c4", .85), (21, .9, "#9a6a2a", .55)):
        l = np.clip((w - np.abs(tief - o)) * b.k + .5, 0, 1)[..., None] * a
        f = f * (1 - l) + hexf(c) * l
    k = np.clip((3.2 - tief) * b.k, 0, 1)[..., None] * .7
    f = f * (1 - k) + hexf(RAND) * k
    b.lege(np.dstack([f, m]))


RINGS = [(-200, 1200, 10, 74), (-200, 1200, 1592, 76)] + [(-100, 36, y, 60) for y in range(0, 1620, 30)] + [(940, 1100, y, 60) for y in range(0, 1620, 30)]
WOLKEN = {  # Name: (Tiefe, Bänder [x0, x1, y, Höhe], gespiegelt)
    "rahmen0": (0, [(-200, 640, 62, 70), (-200, 350, 122, 70), (-200, 210, 182, 66), (760, 1200, 66, 60), (420, 1200, 1530, 74), (640, 1200, 1470, 70), (800, 1200, 1412, 62), (-200, 250, 1540, 66), (-200, 110, 640, 58), (880, 1200, 930, 56)]),
    "rahmen1": (0, [(-200, 540, 1530, 74), (-200, 330, 1470, 70), (-200, 190, 1410, 62), (420, 1200, 62, 70), (640, 1200, 122, 70), (800, 1200, 180, 62), (-200, 200, 66, 60), (720, 1200, 1542, 64), (-200, 104, 860, 56), (884, 1200, 560, 56)]),
    "rahmen2": (0, [(-200, 420, 62, 70), (-200, 220, 124, 66), (560, 1200, 62, 66), (780, 1200, 122, 66), (-200, 480, 1534, 72), (-200, 280, 1472, 66), (620, 1200, 1534, 72), (800, 1200, 1472, 66), (-200, 100, 960, 56), (886, 1200, 760, 56)]),
    "nah0": (.20, [(560, 1400, 172, 66), (700, 1400, 232, 72), (840, 1400, 292, 60), (-400, 250, 1330, 66), (-400, 380, 1392, 76), (-400, 210, 1454, 66), (-400, 90, 300, 60), (930, 1400, 1180, 56)]),
    "nah1": (.20, [(-400, 330, 172, 66), (-400, 190, 236, 70), (640, 1400, 1384, 74), (780, 1400, 1322, 64), (560, 1400, 1448, 66), (-400, 60, 1120, 56), (900, 1400, 360, 56)]),
    "nah2": (.20, [(-400, 360, 1404, 74), (-400, 220, 1340, 64), (700, 1400, 1418, 70), (840, 1400, 1354, 60), (-400, 150, 200, 60), (820, 1400, 190, 60)]),
    "mitte0": (.80, [(-700, 130, 470, 60), (-700, 260, 528, 70), (-700, 120, 588, 60), (690, 1700, 1010, 62), (560, 1700, 1070, 76), (760, 1700, 1132, 62), (250, 640, 1300, 54), (180, 520, 1350, 60)]),
    "mitte1": (.80, [(720, 1700, 420, 60), (600, 1700, 480, 70), (780, 1700, 542, 60), (-700, 270, 1060, 62), (-700, 400, 1122, 76), (-700, 230, 1186, 62), (430, 760, 1330, 56), (520, 900, 1382, 56)]),
    "fern0": (1.32, [(-900, 330, 860, 56), (-900, 470, 915, 66), (-900, 300, 972, 56), (600, 1700, 470, 52), (690, 1900, 420, 52), (380, 860, 1500, 60), (-600, 160, 190, 60), (-600, 250, 240, 60)]),
    "fern1": (1.32, [(560, 1900, 800, 56), (440, 1900, 856, 66), (640, 1900, 914, 56), (-900, 260, 440, 54), (-900, 380, 494, 60), (120, 560, 1420, 56), (30, 440, 1474, 60), (760, 1700, 1300, 56)]),
}


@teil
def wolken(s, name):
    d, streifen_ = WOLKEN[name]
    seed = sum(map(ord, name))
    if d == 0:  # vorn sind die Wolken der Rahmen der Karte
        b = Bogen(0, 0, 0, W, H, 1.3)
        wolke(b, RINGS + streifen_, seed)
        z = b.feld()  # außen eine feine dunkle Kante, damit man die Karte auf jedem Tisch erkennt
        x, y = b.ort()
        k = np.clip(7 - np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)), 0, 1)[..., None]
        z[..., :3] = z[..., :3] * (1 - k) + hexf("#3a2413") * k
        z[..., 3] = np.maximum(z[..., 3], k[..., 0])
        b.lege(z)
        return s.dazu(b, art=2, dick=.022, ganz=True)
    r = 330 * d
    b = Bogen(d, -120 - r, -120 - r, W + 120 + r, H + 120 + r, 1.1 if d < 1 else .95)
    wolke(b, streifen_, seed)
    s.dazu(b, art=2, dick=.010)


# ---------------------------------------------------------------- Der Grund, ganz unten
def linien(b, farben, linie, wirbel, dichte=.0150, staerke=1.):
    """Wasser nach Kōrin: Linien, die um Wirbel laufen"""
    x, y = b.ort()
    f = y * dichte + 1.5 * np.sin(x / 260 + y / 500) + .55 * np.sin(x / 118 - y / 300 + 1.3)
    for cx, cy, r in wirbel:
        l = np.hypot(x - cx, (y - cy) * 1.7) / r
        g = np.exp(-l ** 2 * 1.2)
        f = f * (1 - g) + g * (cy * dichte + l * 5.5)
    gy, gx = np.gradient(f)
    steil = np.hypot(gx, gy) + 1e-5
    weg = np.abs(f - np.round(f)) / steil  # Abstand zur nächsten Linie in Bildpunkten
    dicke = (1.3 + 1.5 * (.5 + .5 * np.sin(x / 90 + y / 70 + 2 * np.sin(y / 130)))) * b.k * staerke
    l = np.clip(dicke - weg + .5, 0, 1) * glatt(.13, .07, steil * b.k)
    t = (.5 + .25 * np.sin(x / 310 + 1.2 * np.sin(y / 270)) + .25 * np.sin(y / 230 + np.sin(x / 190)))[..., None]
    c = hexf(farben[0]) * (1 - t) + hexf(farben[1]) * t
    c = c * (1 + .10 * (rauschen(b.w, b.h, 6 * b.k, 8, okt=2)[..., None] - .5))
    return c * (1 - l[..., None]) + hexf(linie) * l[..., None]


WIRBEL = ((120, 420, 190), (760, 800, 210), (270, 1130, 220), (880, 1480, 220), (-190, 800, 200), (1200, 1150, 220), (1080, 330, 200), (330, 1660, 210), (-220, 1440, 200), (480, 60, 190), (-150, 100, 190), (1150, 1800, 200))


def fluten(b, farben, linie, wirbel=WIRBEL, dichte=.0150, staerke=1.):
    c = linien(b, farben, linie, wirbel, dichte, staerke)
    b.lege(np.dstack([c, np.ones(c.shape[:2], np.float32)]))


def boden(b, farben, seed, flecken=()):
    """Feld oder Moos: ruhige Fläche, in die andere Farben verlaufen sind"""
    x, y = b.ort()
    welle = lambda a, c, p: .5 + .25 * np.sin(x / a + 1.4 * np.sin(y / c + p) + p) + .25 * np.sin(y / (a * .8) + 1.3 * np.sin(x / c - p) + p * 2)
    t = welle(250, 210, seed)[..., None]
    c = hexf(farben[0]) * (1 - t) + hexf(farben[1]) * t
    for i, (f, a) in enumerate(flecken):
        m = glatt(.60, .74, welle(120 + 37 * i, 96 + 21 * i, seed * 3 + i * 1.7))[..., None] * a
        c = c * (1 - m) + hexf(f) * m
    c = c * (1 + .12 * (rauschen(b.w, b.h, 5 * b.k, 8, okt=2)[..., None] - .5))
    b.lege(np.dstack([c, np.ones(c.shape[:2], np.float32)]).astype(np.float32))


def bueschel(b, seed, n, c, h=30):
    """Kleine Grasbüschel mit Goldstrichen über das Feld verstreut"""
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, k = r.uniform(-330, 1306), r.uniform(-560, 2160), r.uniform(.7, 1.2)
        for w in (-.75, -.38, 0, .38, .75):
            b.zug([(x + w * 4, y), (x + w * h * .3 * k, y - h * .55 * k), (x + w * h * k, y - h * (1 - .3 * abs(w)) * k)], [2.6, 2, .7], c, .9, n=4)


def kuppe(b, x, y, w, h, seed, farben=("#6fa06b", "#3d7a5b", "#1f5548"), dunkel="#174438", strich="#d9bd6a"):
    """Weiche Kuppe mit Goldrand, wie Kōrin Kiefernlaub und Hügel malt; strich: Nadeln darauf, None: keine"""
    r = np.random.default_rng(seed)
    a = np.linspace(0, math.tau, 200, endpoint=False)
    n = 3 + int(w / 70)
    p = np.stack([x + w * (.93 + .10 * np.abs(np.sin(a * n / 2 + seed))) * np.cos(a), y + h * (.90 + .13 * np.abs(np.sin(a * n / 2 + seed))) * np.sin(a) * np.where(np.sin(a) < 0, 1, .55)], 1)
    b.fl(p, list(farben))
    with b.nur(p):
        for _ in range(max(3, int(w * h / 900))):
            tropfen(b, x + r.uniform(-1, 1) * w, y + r.uniform(-1, .5) * h, r.uniform(.16, .36) * h + 8, dunkel, .38)
        for i in range(int(w / 15) if strich else 0):
            for j in range(3):
                u, v = x + (i + .5 * (j % 2)) * 32 - w, y - h * .62 + j * h * .46
                for g in np.linspace(-1.25, 1.25, 7):
                    b.lin([(u, v), (u + 13 * math.sin(g), v - 13 * math.cos(g))], 1.2, strich, .8, False)
    b.lin(p, 2.6, "#d8b257", 1, zu=True)
    return p


def wolkenbluete(b, x, y, w, h, seed, farben=("#fffaf4", "#f7ccd0"), punkte=("#ffffff", "#fde4e4", "#f3a9b2")):
    """Blühender Baum von oben: eine Wolke aus runden Tupfen"""
    r = np.random.default_rng(seed)
    a = np.linspace(0, math.tau, 160, endpoint=False)
    k = max(6, int(w / 15))
    p = np.stack([x + w * (.88 + .12 * np.abs(np.sin(a * k / 2 + seed))) * np.cos(a), y + h * (.86 + .14 * np.abs(np.sin(a * k / 2 + seed))) * np.sin(a)], 1)
    b.fl(p, list(farben), linie="#d8a860", b=2.2)
    with b.nur(p):
        for _ in range(int(w * h / 150)):
            b.fl(kreis(x + r.uniform(-1, 1) * w, y + r.uniform(-1, 1) * h, r.uniform(3, 7), 10), punkte[r.integers(len(punkte))], .85)


def kirschhuegel(b):
    """Yoshino im März: Hügel hinter Hügeln, dazwischen blühende Bäume und ein Bach"""
    boden(b, ("#7fa86a", "#5a8a5c"), 3)
    r = np.random.default_rng(33)
    for y in range(-620, 2300, 120):
        for x in sorted(r.uniform(-400, 1380, 5)):
            kuppe(b, x, y + r.uniform(-30, 30), r.uniform(150, 260), r.uniform(80, 120), int(x) % 90 + 3, (("#a9c680", "#6f9f66", "#4a7d58"), ("#8fb870", "#5f9460", "#3f7252"))[r.integers(2)], "#4a7a50", None)
        for x in r.uniform(-380, 1360, 4):
            for j in range(3):
                wolkenbluete(b, x + (j - 1) * 72, y + r.uniform(-10, 50) + 16 * (j == 1), r.uniform(62, 96), r.uniform(42, 60), int(x) % 97 + 1 + j)


def palast(b):
    """Dächer und Höfe des Palasts von schräg oben, wie auf den Schirmen mit Ansichten von Kyōto"""
    boden(b, ("#efe2b8", "#e3d09a"), 5)
    q = lambda x, y: np.array([x * .94 + y * .30, -x * .30 + y * .74])  # alle Kanten laufen gleich schräg
    for i, (x, y, w, t) in enumerate(((-560, -420, 620, 250), (330, -330, 760, 280), (-700, 360, 560, 260), (180, 420, 700, 300), (1080, 520, 700, 280), (-520, 1160, 700, 290), (470, 1240, 640, 270), (1240, 1330, 600, 260), (-420, 1960, 760, 300), (560, 2050, 700, 280))):
        e = lambda u, v: q(x + u * w, y + v * t)
        b.fl([e(-.02, 1.0), e(1.02, 1.0), e(1.02, 1.0) + [0, 96], e(-.02, 1.0) + [0, 96]], ["#fffaf0", "#e9dcc0"], linie="#8a6a3a", b=2.4)
        for k in np.linspace(0, 1, 9):
            p = e(k, 1.0)
            b.fl([p + [-6, 0], p + [6, 0], p + [6, 98], p + [-6, 98]], ["#d8452e", "#a82a1e"], ri=0)
        for k in np.linspace(0, 1, 9)[:-1]:
            p0, p1 = e(k + .03, 1.0) + [0, 40], e(k + .095, 1.0) + [0, 40]
            b.fl([p0, p1, p1 + [0, 34], p0 + [0, 34]], "#3f7f68")
        vorn_, hinten = [e(-.05, 1.06), e(1.05, 1.06), e(1.0, .36), e(0, .36)], [e(0, .36), e(1.0, .36), e(1.03, -.04), e(-.03, -.04)]
        b.fl(hinten, ["#4f3a30", "#6b5040"], linie=LINIE, b=2.4)
        b.fl(vorn_, ["#9a7458", "#6f5040", "#54392e"], linie=LINIE, b=2.8)
        for k in np.linspace(0, 1, 46):
            b.lin([e(k, .37), e(-.05 + 1.1 * k, 1.05)], 1.5, "#3a2820", .55, False)
        b.fl([e(-.03, .30), e(1.03, .30), e(1.03, .40), e(-.03, .40)], ["#5a4a48", "#2f282c"], linie=LINIE, b=2.4)
        kuppe(b, *(e(1.16, 1.3)), 76, 46, i + 4)


GRUND = {
    "meer": lambda b: fluten(b, ("#0e2a5c", "#1f5b90"), "#e6c06a"),
    "teich": lambda b: fluten(b, ("#1d2a66", "#3f5a9c"), "#b9b4dc", ((-60, 300, 230), (900, 640, 240), (200, 1000, 240), (1040, 1300, 230), (360, 1700, 230)), .0125, .85),
    "blau": lambda b: fluten(b, ("#2f7f9a", "#69b0b4"), "#f3e3ae", ((820, 420, 200), (80, 760, 220), (900, 1200, 230), (250, 1560, 220), (-240, 1200, 210), (1220, 800, 210)), .0125, .9),
    "bach": lambda b: fluten(b, ("#17508a", "#3f8ab8"), "#f3dc9c"),
    "tatsuta": lambda b: fluten(b, ("#123f86", "#2f78ac"), "#f3dc9c", ((700, 380, 220), (120, 900, 230), (900, 1250, 230), (300, 1640, 220), (-250, 460, 210), (1240, 900, 210)), .0140, 1.1),
    "regen": lambda b: fluten(b, ("#5f7a7c", "#8aa39c"), "#dfe6d4", ((200, 600, 210), (860, 980, 220), (180, 1420, 220), (1120, 420, 200)), .0125, .8),
    "moos": lambda b: (boden(b, ("#7fa05c", "#4f7d50"), 6, (("#c3b85c", .55), ("#2f6048", .5))), bueschel(b, 6, 240, "#d9bd6a")),
    "silber": lambda b: silber(b),
    "rot": lambda b: (boden(b, ("#a8261c", "#7c1a1c"), 8, (("#c8402a", .5), ("#5a1218", .55))), bueschel(b, 8, 260, "#dca24a", 46)),
    "sturm": lambda b: fluten(b, ("#191a2c", "#3a3654"), "#8f88ae", ((300, 500, 260), (900, 900, 260), (150, 1250, 250), (820, 1600, 250), (-200, 900, 240), (1200, 350, 240)), .0120, 1.),
    "lila": lambda b: (boden(b, ("#4a3478", "#33235c"), 9, (("#6a4a98", .5), ("#241a44", .5))), sand(b)),
    "huegel": kirschhuegel, "palast": palast,
}


def sand(b):
    """Gestreutes Blattgold (sunago)"""
    r = np.random.default_rng(12)
    for _ in range(900):
        x, y, q = r.uniform(-330, 1306), r.uniform(-560, 2160), r.uniform(2, 8)
        b.fl(kreis(x, y, q, 4, r.uniform(.6, 1.4), r.uniform(0, 90)), "#e9c06a", .9, ri=0)


def silber(b):
    """Blattsilber wie auf Hōitsus Schirm mit den Sommer- und Herbstgräsern: Quadrate, an den Stößen doppelt, da und dort angelaufen"""
    x, y = b.ort()
    q = 118
    bx, by = x + 2000, y + 2000
    n = np.random.default_rng(77).random((50, 50)).astype(np.float32)[(by // q).astype(int) % 50, (bx // q).astype(int) % 50]
    welle = .5 + .25 * np.sin(x / 270 + 1.5 * np.sin(y / 240)) + .25 * np.sin(y / 210 + 1.3 * np.sin(x / 180 + 2))
    t = (.6 * n + .4 * welle)[..., None]
    c = hexf("#c3c4bc") * (1 - t) + hexf("#9fa39f") * t
    c = c * (1 - .20 * glatt(.60, .86, welle)[..., None] * (1 - hexf("#b08a5a") * .6))
    stoss = np.minimum(bx % q, by % q)
    c = c * (1 - .10 * np.clip(3.4 - stoss, 0, 1))[..., None] + .05 * np.clip(1.6 - np.abs(stoss - 5), 0, 1)[..., None]
    c = c * (1 + .10 * (rauschen(b.w, b.h, 6 * b.k, 8, okt=2)[..., None] - .5))
    b.lege(np.dstack([c, np.ones(c.shape[:2], np.float32)]).astype(np.float32))
    bueschel(b, 7, 150, "#6f7a62", 44)


def rotfluss(b):
    """Der Fluss aus Kōrins Schirm mit den Pflaumenbäumen: dunkel, mit silbernen Wirbeln, die Ufer aus Moos"""
    boden(b, ("#8f9a50", "#5c7a48"), 2, (("#c9b25a", .55), ("#3f6048", .5)))
    bueschel(b, 2, 160, "#d9bd6a")
    z = b.feld()[..., :3]
    x, y = b.ort()
    mitte, breit = 500 + 190 * np.sin(y / 420 + .6), 250 + 150 * glatt(300, 1700, y) + 40 * np.sin(y / 230)
    tief = breit - np.abs(x - mitte)
    c = linien(b, ("#23222e", "#454255"), "#c9c3ae", ((520, 260, 190), (330, 620, 200), (660, 900, 210), (350, 1240, 220), (640, 1580, 220), (420, 1900, 210), (470, -120, 190)), .0160, 1.05)
    m = np.clip(tief * b.k + .5, 0, 1)[..., None]
    k = np.clip((3.4 - np.abs(tief - 7)) * b.k, 0, 1)[..., None]
    z = z * (1 - m) + c * m
    b.lege(np.dstack([z * (1 - k) + hexf("#e6c06a") * k, np.ones_like(x)]).astype(np.float32))


GRUND["fluss"] = rotfluss


@teil
def grund(s, art):
    """Vier Bögen nebeneinander, sonst wären die Linien unscharf"""
    x, y = (-330, 488, 1306), (-560, 800, 2160)
    for i in range(4):
        u, v = i % 2, i // 2
        b = Bogen(1.95, x[u] - (0 if u == 0 else .5), y[v] - (0 if v == 0 else .5), x[u + 1], y[v + 1], 1.1)
        GRUND[art](b)
        s.dazu(b, wirft=0, ganz=True, guete=74, licht=-.01 if art in ("silber", "moos", "fluss", "huegel", "palast") else 0)


# ---------------------------------------------------------------- Gedichtstreifen
BAND = {"rot": ("#d8402a", "#b52a1e", "#961f18"), "blau": ("#3a5cae", "#23408c", "#182c6a")}


@teil
def band(s, farbe, gedicht, x=488, y=770, h=900, b_=214, dreh=5, d=.38):
    """Der Streifen hängt an einer Goldkordel und dreht sich sacht. In den ersten drei Monaten mit Gedicht"""
    b = Bogen(d, x - b_ * .95, -420, x + b_ * .95, y + h / 2 + 50)
    p = streifen(x, y, h, b_, dreh, .035)
    si, co = math.sin(math.radians(dreh)), math.cos(math.radians(dreh))
    kopf = np.array([x + si * h / 2, y - h / 2 * co])
    b.lin([(kopf[0], -420), kopf + [0, 26]], 7, "#8a5f22", 1, False)
    b.lin([(kopf[0], -420), kopf + [0, 26]], 4, "#f3d684", 1, False)
    b.fl(p, list(BAND[farbe]), ri=80)
    r = np.random.default_rng(3 if gedicht else 5)
    with b.nur(p):
        for _ in range(150):  # Blattgold, oben und unten dichter
            v = r.beta(.5, .5) * h - h / 2
            q = np.array([x, y]) + [r.uniform(-b_ / 2, b_ / 2) - v * si, v]
            g = r.uniform(3, 11)
            b.fl(drehe(np.array([(-g, -g * .6), (g * .8, -g), (g, g * .7), (-g * .7, g)]), r.uniform(0, 90)) + q, "#f3cf74", .95)
        if not gedicht:  # Wolkenlinien in Gold
            for j, v in enumerate(np.linspace(-.27, .27, 5)):
                u = np.linspace(-1, 1, 60)
                for o in (0, 9):
                    b.lin(np.stack([x + u * b_ * .6 - v * h * si, y + v * h + 20 * np.sin(u * 3 + j * 1.9) + o], 1), 2.6, "#f0cb70", .95, False)
    k = np.asarray(p)
    n = len(k) // 2
    l, r_ = k[:n], k[n:][::-1]
    u = (r_ - l) / np.linalg.norm(r_ - l, axis=1)[:, None]
    for q, w in ((11, 3.6), (19, 1.4)):
        b.lin(np.concatenate([(l + u * q)[1:n - 1], (r_ - u * q)[1:n - 1][::-1]]), w, "#f3d684", .95, zu=True)
    for t in schrift(gedicht, x, y + 6, h * .78, b_ * .74, dreh * .7) if gedicht else ():
        b.fl(t.p, TINTE)
    b.lin(p, 2.6, "#7a2a18" if farbe == "rot" else "#121f4a", zu=True)
    for v in (-1, 1):  # Schleife
        o = kopf + [0, 24]
        for c in (spline([o, o + [v * 40, -34], o + [v * 74, -14], o + [v * 48, 16], o], 12), spline([o, o + [v * 22, 34], o + [v * 40, 84]], 10)):
            b.lin(c, 9, "#8a5f22", 1, False)
            b.lin(c, 5.6, "#f3d684", 1, False)
    b.fl(kreis(*(kopf + [0, 24]), 11, 20), "#f3d684", linie="#8a5f22", b=2)
    b.korn(.8, 23)
    m = [(x - W / 2) * weit(d) / W, 0, -d]
    s.dazu(b, dick=.006, gelenk=(m, (0, 1, 0), 9, .9, 0))


# ---------------------------------------------------------------- Vögel und Falter mit beweglichen Flügeln
VOGEL = {
    "kranich": dict(hand=("#ffffff", "#ece6d8"), arm=("#3a4150", "#1b1e27"), deck0=("#ffffff", "#e4ddcd"), deck1=("#fffef9", "#ebe5d6"), bug=("#ffffff", "#f3eee2"), rumpf=("#ffffff", "#f1eadb"), schwanz=("#ffffff", "#e6dfcf"), linie=KIEL),
    "gans": dict(hand=("#5a4a40", "#2f2622"), arm=("#7a6454", "#4a3a30"), deck0=("#a8907a", "#7d6654"), deck1=("#c4ae96", "#9a8068"), bug=("#d9c6ae", "#b39a80"), rumpf=("#b59c84", "#85705c"), schwanz=("#6a5648", "#3a2e28"), linie="#e6cd96"),
}


def geneigt(ort, kasten, w, um, k):
    """Bogen, der um die Achse der Schulter hochgeklappt ist. kasten in Punkten um 0, 0; w: Winkel; um: Drehung des Vogels in der Ebene; k: Größe"""
    x0, y0, x1, y1 = kasten
    a, r = math.radians(w), math.radians(um)
    e1 = np.array([math.cos(a) * math.cos(r), math.cos(a) * math.sin(r), math.sin(a)])
    e2 = np.array([-math.sin(r), math.cos(r), 0])
    return np.array(ort) + e1 * (x0 + x1) / 2 * k + e2 * (y0 + y1) / 2 * k, e1 * (x1 - x0) * k, e2 * (y1 - y0) * k


def rumpf_(b, art):
    f, kran = VOGEL[art], art == "kranich"
    l = f["linie"]
    if kran:
        for x, w in ((-17, 94), (15, 86)):
            b.zug([(x, 200), (x * .9, 320), (x * .6 + (w - 90) * -.4, 440)], [13, 9, 7], TINTE)
            b.fl(feder(x * .6, 432, 90 + (w - 90) * 2, 44, 10), TINTE)
    for w in (58, 122, 72, 108, 90):
        p = feder(0, 120, w, 150 if kran else 128, 50)
        b.fl(p, list(f["schwanz"]), ri=w, linie=l, b=1.7)
        b.zug([(math.cos(math.radians(w)) * v, 120 + math.sin(math.radians(w)) * v) for v in (20, 70, 120)], [2.2, 1.6, .8], l, .8)
    if not kran:  # weißes Band über dem Schwanz
        b.fl(spline([(-46, 150), (0, 178), (46, 150), (40, 128), (0, 152), (-40, 128)], 8, True), "#fbf4e2", linie=l, b=1.2)
    rumpf = spline([(0, -172), (34, -140), (62, -60), (64, 30), (42, 130), (0, 196 if kran else 160), (-42, 130), (-64, 30), (-62, -60), (-34, -140)], 14, True)
    b.fl(rumpf, list(f["rumpf"]), linie=l, b=2)
    with b.nur(rumpf):
        for j in range(15):
            for i in range(-3, 4):
                a = np.linspace(.3, math.pi - .3, 9)
                x, y = i * 24 + (j % 2) * 12, -130 + j * 21
                b.lin(np.stack([x + 12 * np.cos(a), y + 12 * np.sin(a)], 1), 1.2, l, .6, False)
        b.fl(rohr([(0, -170), (0, 0), (0, 180)], [6, 26, 6]), "#ffffff", .55 if kran else .2)
    if kran:
        b.fl(rohr([(0, -120), (-3, -200), (5, -280), (2, -345)], [66, 45, 36, 38], 14, rund=True), [TINTE, "#3b4254", TINTE], ri=0)
        b.fl(rohr([(0, -130), (-3, -205), (5, -285), (2, -340)], [40, 17, 13, 20], 14, rund=True), ["#ffffff", "#f3eee2"])
        b.fl(spline([(-7, -372), (0, -428), (7, -372)], 6), ["#c9b36a", "#7f7a52"], linie="#4b4630", b=1.3)
        b.fl(kreis(2, -354, 21, 40, 1.25), TINTE)
        b.fl(kreis(2, -360, 15, 30, 1.15), ["#e2402c", "#b92a1e"])
        augen = -366
    else:
        b.fl(rohr([(0, -110), (-3, -180), (4, -250), (2, -300)], [84, 50, 38, 40], 14, rund=True), ["#8a7260", "#6a5446", "#5a463a"], linie=l, b=1.6)
        b.fl(spline([(-11, -322), (-8, -352), (2, -372), (12, -352), (15, -322)], 6), ["#f0a83c", "#c8702a"], linie="#6a3a1a", b=1.4)
        b.fl(kreis(2, -312, 23, 40, 1.2), ["#6a5446", "#4a382e"], linie=l, b=1.4)
        augen = -322
    for v in (-1, 1):
        b.fl(kreis(2 + v * 16, augen, 3.4, 14), "#f3d98a" if kran else "#17151b")
    b.korn(.6, 41)


@teil
def vogel(s, art, *orte):
    """Von oben gesehen, fliegt nach oben: Rumpf und Flügel sind drei Bögen, die schräg im Raum stehen und langsam schlagen. orte: (x, y, Tiefe, Größe, Richtung)"""
    f, erste, bilder = VOGEL[art], True, []
    federn = [setze(schwinge((14, -38), (196, -128), (392, -56), (66, 6, 100), 1, masse=(268, 50, 214, 56, 138, 46, 84, 38), bug=(44, 40, 15), zahl=(9, 9, 11, 13)), spiegel=links) for links in (False, True)]
    # So groß, dass jede Feder ganz darauf ist: Ragt eine hinaus, endet der Flügel an einer geraden Kante
    kasten = [(-150, -440, 150, 490)] + [(*np.floor(np.min([np.min(q.p, 0) for q in t], 0) - 8), *np.ceil(np.max([np.max(q.p, 0) for q in t], 0) + 8)) for t in federn]
    for nr, (x, y, d, gross, flug) in enumerate(orte):
        ort = np.array([(x - W / 2) / W * weit(d), (y - H / 2) / W * weit(d), -d])
        k = gross * weit(d) / W
        r, vor = math.radians(flug), math.radians(10)
        e1, e2 = np.array([math.cos(r), math.sin(r), 0]), np.array([-math.sin(r), math.cos(r), 0])
        e3 = np.array([e2[0] * math.cos(vor), e2[1] * math.cos(vor), -math.sin(vor)])
        x0, y0, x1, y1 = kasten[0]
        plaetze = [(ort + [0, 0, .015] + e3 * (y0 + y1) / 2 * k, e1 * (x1 - x0) * k, e3 * (y1 - y0) * k)]
        gelenke = [None]
        for v in (1, -1):
            schulter = ort + e1 * v * 24 * k + e2 * -52 * k
            plaetze.append(geneigt(schulter, kasten[1 if v > 0 else 2], 24 * v, flug, k))
            gelenke.append((schulter, e2, -9 * v, 1.5 if art == "kranich" else 2.3, nr * 1.1))
        for i in range(3):
            if erste:
                b = Bogen(0, *kasten[i], 1.7 if gross > .8 else 1.3)
                if i == 0:
                    rumpf_(b, art)
                else:
                    reihe = {"hand": 0, "arm": 1, "deck0": 2, "deck1": 3, "bug": 4}
                    for q in sorted(federn[i - 1], key=lambda q: reihe[q.art]):
                        p = np.asarray(q.p)
                        b.c.save()  # jede Feder wirft einen Hauch Schatten auf die nächste
                        b.c.translate(2.5, 4)
                        b.fl(p, "#2a2018", .16)
                        b.c.restore()
                        b.fl(p, list(f[q.art]), ri=q.ri)
                        b.lin(p, 1.7, f["linie"] if q.art != "arm" or art == "gans" else "#8d7443", .85, zu=True)
                        n = len(p) // 2
                        if q.art != "bug":
                            m = (p[:n] + p[::-1][:n]) / 2
                            b.zug(m[1:-2][::3], [2.4, 1.8, .8], f["linie"], .8)
                            for v in (1, -1):
                                for j in range(3, n - 3):
                                    z = (p if v > 0 else p[::-1])[min(j + 2, n - 1)]
                                    b.lin([m[j], m[j] * .15 + z * .85], .8, "#8f8672" if art == "kranich" and q.art != "arm" else "#6b6474", .5, False)
                    b.korn(.6, 42 + i)
                bilder.append(s.dazu(b, plaetze[i], dick=.006 - .001 * (i > 0), gelenk=gelenke[i], ganz=True))
            else:
                s.dazu(None, plaetze[i], dick=.005, gelenk=gelenke[i], bild=bilder[i])
        erste = False


HELLFALTER = {"falter": ("#ffffff", "#d6e2f2"), "falter2": ("#bcd2ee", "#6f98d4"), "falterauge": "#d8452e"}


@teil
def schmetterling(s, x, y, d, k, dreh, hell, spaeter):
    """Zwei Flügelhälften, die schräg im Raum stehen und langsam schlagen, davor der Leib"""
    f = HELLFALTER if hell else {}
    g = weit(d) / W
    ort = np.array([(x - W / 2) * g, (y - H / 2) * g, -d])
    a = math.radians(dreh)
    achse, rechts = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
    b = Bogen(d, x - k * 1.2, y - k * 1.2, x + k * 1.2, y + k * 1.2)
    male(b, [t for t in setze(falter(), x, y, k, dreh) if t.art in ("leib", "fuehler", "staub")], f, 2)
    pl = [np.array(q, float) for q in b.platz()]
    pl[0][2] += .012
    s.dazu(b, pl, wirft=.5)
    for v in (-1, 1):
        t = [q for q in setze(falter(), 0, 0, k) if q.art in ("falter", "falter2", "falterfleck", "falterauge") and np.sign(np.mean(np.asarray(q.p)[:, 0])) == v]
        kasten = (-4, -k * 1.02, k * 1.1, k * 1.1) if v > 0 else (-k * 1.1, -k * 1.02, 4, k * 1.1)
        b = Bogen(0, *kasten, 1.7)
        male(b, t, f, 2.6)
        b.korn(.5, 532 + v)
        w = math.radians(30 * v)
        e1 = rechts * math.cos(w) + np.array([0, 0, 1]) * math.sin(w)
        s.dazu(b, (ort + e1 * (kasten[0] + kasten[2]) / 2 * g + achse * (kasten[1] + kasten[3]) / 2 * g, e1 * (kasten[2] - kasten[0]) * g, achse * (kasten[3] - kasten[1]) * g), dick=.004, gelenk=(ort, achse, -20 * v, 2.6 + spaeter * .3, spaeter), ganz=True, licht=-.01)


def tafel(d, y0=-260, y1=UNTEN, x0=-160, x1=W + 160):
    return Bogen(d, x0, y0, x1, y1)


# ---------------------------------------------------------------- 1 Januar: Kiefer
@teil
def sonne1(s):
    b = Bogen(1.02, 300, 210, 900, 810)
    k = kreis(610, 500, 236, 200)
    b.fl(k, ["#c8281c", "#d83622", "#c42a1d"])
    b.lin(kreis(610, 500, 230, 200), 2.4, "#e9bf62", .9, zu=True)
    b.korn(1.3, 51)
    s.dazu(b, dick=.012)


@teil
def inseln1(s, v):
    """Kieferninseln wie auf Kōrins Schirm von Matsushima"""
    b = Bogen(1.12, -380, 560, 1356, 1940, 1.0)
    for i, (x, y, w, h) in enumerate((((60, 1210, 150, 74), (190, 1262, 170, 82), (-90, 1270, 190, 90), (840, 1330, 170, 80), (980, 1290, 160, 84), (700, 1385, 120, 58), (1160, 1350, 170, 90), (420, 1660, 230, 90), (90, 1690, 220, 90)), ((760, 980, 130, 62), (880, 1020, 170, 82), (1040, 1010, 170, 90), (330, 1380, 170, 80), (170, 1340, 160, 84), (480, 1420, 110, 54), (0, 1390, 170, 90), (620, 1700, 230, 90), (960, 1690, 220, 90)))[v]):
        b.fl(np.array([(x - w * .16, y), (x - w * .05, y + h * 1.1), (x + w * .10, y + h * 1.1), (x + w * .06, y)]), ["#8a5b36", "#5c3a24"], linie="#d8b257", b=2)
        a = np.linspace(0, math.tau, 40)  # Sandbank, auf der die Kiefer steht
        b.fl(np.stack([x + w * .62 * np.cos(a), y + h * 1.14 + h * (.20 + .06 * np.sin(3 * a + x)) * np.sin(a)], 1), ["#d9b45a", "#8f8a48", "#5f7038"], linie="#d8b257", b=2)
        kuppe(b, x, y, w, h, i + 60)
    b.korn(1.2, 61)
    s.dazu(b, dick=.012)


@teil
def kiefer1(s, v):
    """0: Zweig von rechts oben · 1: großer Baum, der sich von links nach rechts neigt"""
    d = (.26, .42, .40)[v]
    b = tafel(d)
    if v == 2:
        baum(b, [([(760, UNTEN), (720, 1440), (600, 1230), (660, 1000), (520, 800), (400, 640)], [160, 124, 100, 80, 54, 18]), ([(612, 1230), (440, 1150), (300, 1180)], [58, 40, 14]), ([(655, 1010), (800, 900), (860, 800)], [46, 30, 10])])
        lappen = ((400, 600, 200, 96), (260, 760, 150, 70), (600, 740, 150, 68), (850, 760, 160, 76), (290, 1150, 180, 84), (490, 1080, 130, 58), (790, 1010, 130, 60))
    elif v == 0:
        baum(b, [([(1080, 330), (930, 420), (800, 470), (690, 560)], [70, 54, 34, 14]), ([(900, 430), (860, 600), (780, 700)], [36, 24, 10])])
        lappen = ((860, 330, 200, 94), (660, 540, 168, 80), (980, 560, 170, 84), (770, 720, 170, 78), (900, 880, 180, 84))
    else:
        baum(b, [([(250, UNTEN), (300, 1430), (420, 1180), (380, 930), (520, 700), (640, 480)], [170, 128, 104, 84, 58, 20]), ([(410, 1160), (590, 1060), (760, 1080), (860, 1010)], [66, 46, 30, 10]), ([(388, 920), (270, 800), (200, 690)], [48, 32, 10]), ([(500, 730), (660, 720), (780, 640)], [40, 28, 10])])
        lappen = ((210, 680, 130, 64), (780, 610, 150, 70), (630, 420, 180, 84), (420, 560, 120, 56), (860, 980, 160, 74), (650, 1060, 120, 52), (250, 960, 120, 52))
    for i, (x, y, w, h) in enumerate(lappen):
        kuppe(b, x, y, w, h, i + 20 + v * 10)
    b.korn(1, 71 + v)
    s.dazu(b, dick=.010)


@teil
def segel1(s):
    """Segelboote weit unten auf dem Meer"""
    b = Bogen(1.7, -300, 200, 1280, 1500, 1.0)
    for x, y, k in ((800, 470, 1.15), (250, 520, .9), (820, 1130, 1.2), (180, 930, 1.0)):
        q = lambda *p: np.array(p) * k + [x, y]
        b.fl(np.concatenate([spline(q((-86, 40), (-40, 70), (40, 70), (96, 28)), 12), q((60, 46), (-50, 48))]), ["#a9774a", "#5f3d28"], linie=LINIE, b=2.2)
        b.lin(q((4, 50), (4, -150)), 5, "#5f3d28", 1, False)
        b.fl(np.concatenate([spline(q((-46, -138), (-64, -50), (-44, 34)), 10), spline(q((52, 34), (40, -50), (52, -138)), 10)]), ["#fffaf0", "#e6d8b8"], linie=KIEL, b=2.4)
        for u in (-20, 6, 30):
            b.lin(q((u, -136), (u - 4, 34)), 1.6, KIEL, .8, False)
    b.korn(1.1, 81)
    s.dazu(b, dick=.010, licht=.35)


# ---------------------------------------------------------------- 2 Februar: Pflaume
def bluetenast(b, aeste, blueten, knospen, art, seed, weiss=False, gruen=True):
    """Blüten auf kurzen Zweigen, die vom nächsten Ast kommen"""
    r = np.random.default_rng(seed)
    baum(b, aeste + [z for z in (zweig_zu(q[:2], aeste, 11, 6, .10, 280) for q in blueten + knospen) if z])
    form, f = {"pflaume": (pflaumenbluete, {"pflaume": ("#fffdf4", "#ecdfc8"), "faden": "#c9a24a", "staub": "#d9a83a"} if weiss else {}), "kirsche": (kirschbluete, {})}[art]
    for x, y, w in knospen:
        male(b, knospe(x, y, r.uniform(15, 20), w, "pflaume"), f if art == "pflaume" else {"pflaume": ("#f7c3c6", "#e08a98")})
    for x, y, g in blueten:
        male(b, form(x, y, g, r.uniform(0, 72), neig(r.uniform(0, 180), r.uniform(.82, 1))), f)


@teil
def pflaume2(s, seite, weiss):
    """Kōrins Schirm: links der Baum mit weißen, rechts der mit roten Blüten"""
    b = tafel(.42)
    m = lambda p: [(W - x, *q) if seite < 0 else (x, *q) for x, *q in p]
    aeste = [(m([(830, UNTEN), (800, 1420), (680, 1180), (760, 940), (640, 720), (470, 560)]), [150, 120, 100, 78, 52, 16]), (m([(700, 1190), (520, 1090), (330, 1120), (210, 1040)]), [62, 44, 28, 9]), (m([(740, 900), (850, 740), (820, 540), (880, 400)]), [48, 34, 22, 8]), (m([(660, 740), (560, 800), (420, 800), (320, 720)]), [36, 26, 16, 7]), (m([(620, 690), (660, 540), (600, 380)]), [30, 20, 8])]
    bl = m([(460, 540, 62), (560, 620, 54), (600, 380, 60), (670, 500, 52), (890, 410, 58), (820, 570, 54), (310, 710, 60), (420, 820, 56), (520, 780, 48), (210, 1030, 60), (330, 1110, 56), (450, 1060, 52), (590, 1140, 50), (830, 720, 52), (720, 700, 46), (790, 1080, 50), (660, 950, 52), (380, 580, 50)])
    kn = m([(520, 470, -120), (740, 420, -70), (260, 620, -110), (250, 1170, 160), (520, 990, -90), (930, 520, -40), (720, 320, -90), (400, 690, 200)])
    bluetenast(b, aeste, bl, kn, "pflaume", 21, weiss)
    b.korn(1, 201)
    s.dazu(b, dick=.010)


@teil
def zweig2(s, vogel_):
    """Zweig von rechts, darauf der Buschsänger"""
    d = (.24, .46)[vogel_]
    b = tafel(d)
    if vogel_:
        aeste = [([(1130, 1160), (900, 1080), (640, 1050), (400, 1080), (180, 1000)], [70, 50, 38, 24, 9]), ([(820, 1070), (740, 1200), (600, 1270), (480, 1260)], [30, 22, 15, 7]), ([(420, 1080), (330, 1190), (220, 1230)], [20, 14, 6]), ([(900, 1080), (880, 900), (800, 780)], [32, 22, 8])]
        bl = [(180, 990, 58), (300, 1050, 54), (215, 1230, 56), (350, 1180, 50), (480, 1265, 58), (600, 1270, 52), (720, 1210, 54), (790, 770, 58), (880, 880, 54), (900, 1000, 48), (420, 1010, 44)]
        bluetenast(b, aeste, bl, [(130, 910, -100), (560, 1360, 100), (700, 740, -120), (840, 700, -60)], "pflaume", 22)
        male(b, setze(haltungen.grasmuecke("flug"), 400, 960, 1.0, 0, True, um=(300, 420)), None, 3)
    else:
        aeste = [([(1130, 200), (930, 330), (760, 380), (600, 500)], [64, 46, 28, 9]), ([(880, 350), (840, 520), (740, 640)], [30, 20, 7])]
        bluetenast(b, aeste, [(600, 500, 62), (690, 420, 54), (780, 390, 56), (740, 640, 60), (840, 540, 54), (880, 420, 48), (900, 690, 56), (930, 300, 54)], [(520, 590, 130), (680, 740, 120), (640, 370, -110)], "pflaume", 23)
    b.korn(1, 211 + vogel_)
    s.dazu(b, dick=.010)


# ---------------------------------------------------------------- 3 März: Kirsche
@teil
def kirsche3(s, v):
    """0: Zweige von oben rechts, vorn · 1: Baum von links · 2: Baum von rechts, klein"""
    d = (.24, .42, .62)[v]
    b = tafel(d)
    if v == 0:
        aeste = [([(1130, 160), (900, 300), (700, 330), (520, 440)], [64, 46, 28, 9]), ([(860, 310), (840, 480), (720, 590)], [30, 20, 7]), ([(980, 260), (960, 460), (900, 640), (920, 780)], [34, 24, 14, 6])]
        bl = [(510, 450, 56), (590, 390, 50), (680, 350, 56), (640, 460, 48), (720, 600, 56), (800, 520, 52), (850, 420, 54), (770, 400, 46), (900, 650, 56), (950, 540, 50), (920, 790, 54), (900, 260, 54), (780, 270, 48), (860, 740, 46)]
        kn = [(440, 520, 130), (650, 680, 120), (560, 340, -110), (880, 880, 90)]
    elif v == 1:
        aeste = [([(180, UNTEN), (250, 1400), (380, 1160), (330, 930), (470, 720), (680, 620)], [160, 124, 104, 80, 52, 14]), ([(380, 1140), (560, 1060), (720, 1090), (850, 1000)], [60, 42, 26, 8]), ([(340, 900), (230, 760), (240, 560), (180, 430)], [50, 34, 22, 8]), ([(450, 750), (440, 560), (540, 400)], [36, 24, 8]), ([(560, 660), (680, 800), (820, 800)], [28, 20, 8])]
        bl = [(690, 610, 58), (600, 640, 52), (780, 700, 54), (830, 800, 58), (700, 810, 54), (850, 990, 58), (740, 1080, 54), (620, 1060, 50), (540, 390, 58), (450, 470, 54), (500, 560, 50), (180, 430, 56), (250, 540, 54), (200, 680, 50), (310, 800, 48), (560, 520, 52), (340, 620, 54), (440, 860, 46), (570, 900, 50), (820, 1120, 50), (640, 730, 46), (320, 460, 46)]
        kn = [(620, 330, -80), (750, 540, -50), (920, 900, -40), (130, 340, -120), (910, 720, -30), (420, 350, -100)]
    else:
        aeste = [([(860, UNTEN), (820, 1420), (880, 1180), (780, 980), (800, 800)], [100, 80, 64, 46, 16]), ([(850, 1160), (700, 1040), (600, 1030)], [38, 26, 8]), ([(800, 1000), (900, 860), (900, 740)], [34, 22, 8])]
        bl = [(600, 1030, 48), (680, 1000, 46), (740, 1070, 44), (800, 790, 50), (730, 860, 48), (850, 880, 46), (900, 730, 50), (960, 830, 46), (900, 980, 46), (660, 920, 44), (780, 940, 42), (940, 1080, 44), (820, 690, 46)]
        kn = [(560, 950, -120), (760, 700, -100)]
    bluetenast(b, aeste, bl, kn, "kirsche", 31 + v)
    b.korn(1, 301 + v)
    s.dazu(b, dick=.010)


@teil
def maku3(s):
    """Der Vorhang des Blütenfests, zwischen Stangen gespannt, von schräg oben: ein Winkel, in dem Picknickmatten liegen"""
    b = Bogen(.70, -320, 480, 1300, 1700, 1.1)
    e = [np.array(p, float) for p in ((60, 820), (560, 1010), (960, 760), (1200, 860))]
    hoch = 330
    b.fl([(300, 800), (560, 690), (830, 790), (560, 940)], ["#d8402a", "#b02a1e"], linie=LINIE, b=3)  # Filzmatte, darauf Lackkasten und Schalen
    b.lin([(330, 800), (560, 706), (800, 790), (560, 920)], 2, LINIE, .9, True)
    b.fl([(500, 760), (560, 736), (620, 760), (560, 786)], ["#3a3038", "#231d22"], linie=LINIE, b=2)
    b.fl([(500, 760), (560, 786), (560, 836), (500, 808)], ["#2c252b", "#17131a"], linie=LINIE, b=2)
    b.fl([(620, 760), (560, 786), (560, 836), (620, 808)], ["#4a3f48", "#2c252b"], linie=LINIE, b=2)
    for x, y in ((420, 800), (690, 800), (450, 770)):
        b.fl(kreis(x, y, 21, 30, .6), ["#f3d684", "#c9943c"], linie=KIEL, b=1.6)
        b.fl(kreis(x, y - 1, 14, 30, .6), "#fff8e2")
    for a, z in zip(e[:-1], e[1:]):
        n = 7
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            t = np.linspace(u0, u1, 9)
            durch = 34 * 4 * t * (1 - t)
            oben = np.stack([a + (z - a) * q + [0, h] for q, h in zip(t, durch)])
            unten = oben + [0, hoch - 60] + np.stack([[7 * math.sin(q * 40), 9 * math.sin(q * 31)] for q in t])
            c = ("#fffaf0", "#e9dcc6") if i % 2 else ("#e0432f", "#b02a1e")
            b.fl(np.concatenate([oben, unten[::-1]]), list(c), linie=KIEL if i % 2 else LINIE, b=2)
            tuch = np.concatenate([oben, oben[::-1] + [0, 86]])
            b.fl(tuch, ["#35509a", "#1f3370"], linie=LINIE, b=2)
            if i % 2:
                m = oben.mean(0) + [0, 43]
                for w in range(-90, 270, 72):
                    b.fl(rund(*(m + 4 * np.array([math.cos(math.radians(w)), math.sin(math.radians(w))])), w, 31, 26, .17, .12), "#fff6e6")
    for p in e:
        b.fl([p + [-9, -60], p + [9, -60], p + [9, hoch], p + [-9, hoch]], ["#3a3038", "#5a4a50", "#231d22"], ri=0, linie=LINIE, b=2)
        b.fl(kreis(*(p + [0, -66]), 15, 24), ["#f7dc8c", "#c08a34"], linie=KIEL, b=2)
    b.korn(1, 311)
    s.dazu(b, dick=.012)


@teil
def treiben3(s):
    """Blütenblätter im Wind, in drei Tiefen"""
    b = Bogen(.16, -80, -80, 1056, 1680)
    r = np.random.default_rng(5)
    for _ in range(26):
        x, y, w = r.uniform(120, 860), r.uniform(200, 1400), r.uniform(0, 360)
        b.fl(rund(x, y, w, r.uniform(22, 30), r.uniform(18, 24), .17, .12), ["#fff4f0", "#f5b9c0"], linie=KIEL, b=1.4)
    n = s.dazu(b, wirft=.8, ganz=True)
    for d, k in ((.52, 1.0), (1.1, .9)):
        g = weit(d) / W * k
        s.dazu(None, ([.03 * d, -.05 * d, -d], [-1136 * g, 0, 0], [0, 1760 * g, 0]), wirft=.8, bild=n)


# ---------------------------------------------------------------- 4 April: Glyzinie
WEISSGLYZ = {"glyzinie": ("#ffffff", "#dcd3ee"), "glyzinie2": ("#cbbfe4", "#a292cc")}


@teil
def trauben4(s, v):
    d = (.16, .36, .70, .36)[v]
    b = tafel(d, -300, 1500)
    r = np.random.default_rng(40 + v)
    tr = (((150, 420, 34), (270, 560, 36), (400, 380, 33), (720, 460, 35), (840, 700, 38), (960, 560, 36)),
          ((180, 760, 38), (320, 620, 36), (470, 820, 40), (620, 640, 37), (760, 900, 41), (890, 740, 38)),
          ((80, 620, 34), (230, 820, 36), (380, 700, 35), (540, 900, 37), (690, 760, 36), (850, 980, 38), (980, 800, 36)),
          ((170, 900, 40), (300, 720, 37), (430, 560, 35), (560, 700, 37), (700, 540, 35), (830, 640, 36), (930, 860, 39)))[v]
    y0 = (90, 150, 190, 150)[v]
    b.fl(rohr([(-200, y0 - 40), (150, y0 + 10), (460, y0 - 34), (760, y0 + 14), (1160, y0 - 30)], [30, 36, 30, 34, 28], 14), ["#7d6450", "#4a3a34"], linie=LINIE, b=2)
    for i, (x, l, g) in enumerate(tr):
        for w, k in ((150 + r.uniform(-14, 14), 1.1), (32 + r.uniform(-14, 14), 1.0), (92 + r.uniform(-16, 16), .8)):
            male(b, fieder(x, y0 + 10, w, 118 * k * g / 34, 4, .40), None, 2.4)
        male(b, glyzinie(x, y0 + 26, l, g, r.uniform(-.05, .05)), WEISSGLYZ if (v == 3 and i in (1, 3, 5)) else None, 2.2)
    b.korn(.9, 401 + v)
    s.dazu(b, dick=.007)


@teil
def mond4(s):
    """Schmale Sichel, tief unten im dunklen Teich gespiegelt"""
    b = Bogen(1.45, -100, 280, 580, 960, 1.2)
    a = np.linspace(-1.95, 1.95, 80) + math.radians(118)
    aussen = np.stack([230 + 190 * np.cos(a), 640 + 190 * np.sin(a)], 1)
    m, r2 = np.array([230 - 74 * math.cos(math.radians(118)), 640 - 74 * math.sin(math.radians(118))]), 0
    r2 = np.linalg.norm(aussen[0] - m)
    w0, w1 = math.atan2(*(aussen[-1] - m)[::-1]), math.atan2(*(aussen[0] - m)[::-1])
    w0, w1 = [w % math.tau for w in (w0, w1)]
    i = np.linspace(w0, w1, 80)
    k = np.concatenate([aussen, np.stack([m[0] + r2 * np.cos(i), m[1] + r2 * np.sin(i)], 1)])
    b.fl(k, ["#fffbe6", "#f6e2a0"], linie="#c9973c", b=2.6)
    b.korn(.8, 411)
    s.dazu(b, dick=.006, licht=.35)


@teil
def kuckuck4(s):
    b = Bogen(.50, 60, 380, 1120, 1620)
    male(b, setze(kuckuck(), 500, 930, 1.0, 0, False, um=(420, 400)), {"koerper": ("#7f8fae", "#3f4f74"), "bauch": ("#fffaf0", "#e6dcc6"), "auge": "#f6cf4a", "deck0": ("#8b9ab8", "#56678c"), "deck1": ("#a9b6ce", "#7484a6"), "schwanz": ("#4f5d80", "#28324c")}, 3)
    b.korn(.8, 421)
    s.dazu(b, dick=.008)


# ---------------------------------------------------------------- 5 Mai: Schwertlilie
WEISSIRIS = {"iris": ("#ffffff", "#dcdcf4"), "dom": ("#ffffff", "#e6e8f8"), "irisader": "#a9a4d8", "irisherz": ("#f4f4ff", "#ccd0ee")}


@teil
def iris5(s, v):
    d = (.24, .50, .84, .26, .50, .24, .26, .48, 1.22)[v]
    b = tafel(d, 100)
    bl = (((800, 760, 112, 0), (640, 960, 100, 0), (900, 1000, 96, 0)),
          ((280, 620, 104, 0), (430, 800, 98, 0), (170, 860, 94, 0)),
          ((640, 420, 96, 0), (790, 530, 92, 0), (520, 580, 90, 0)),
          ((330, 1000, 118, 0), (180, 1180, 100, 0), (520, 1180, 104, 0)),
          ((560, 560, 112, 0), (760, 700, 106, 0), (400, 760, 104, 0), (640, 900, 98, 0)),
          ((280, 660, 112, 1), (480, 840, 108, 0), (180, 960, 98, 0)),
          ((800, 900, 116, 0), (640, 1090, 104, 0), (900, 1120, 98, 0)), ((200, 930, 104, 0), (360, 1060, 100, 0), (500, 940, 96, 0)), ((560, 340, 92, 0), (700, 440, 88, 0), (430, 430, 86, 0)))[v]
    r = np.random.default_rng(50 + v)
    x0, x1 = min(q[0] for q in bl) - 90, max(q[0] for q in bl) + 90
    ya = min(q[1] for q in bl)
    for i in range(18):
        x = x0 + (x1 - x0) * (i + .5) / 18 + r.uniform(-12, 12)
        o = ya + 150 + r.uniform(0, 260)
        male(b, schwert(x, UNTEN, -90 + r.uniform(-4, 4), UNTEN - o, 46 * r.uniform(.8, 1.1), r.uniform(-.06, .06), .86 if r.random() < .16 else None), {"schwert": (("#4f9a68", "#1c5c4c"), ("#6fae70", "#2f7454"), ("#3f8a80", "#1a5058"))[i % 3]}, 2.6)
    for x, y, q, w in bl:
        b.fl(rohr([(x + r.uniform(-12, 12), UNTEN), (x + 4, (y + UNTEN) / 2), (x, y + q * .3)], [16, 14, 11], 10), ["#7fae5c", "#3f7848"], ri=0, linie=LINIE, b=2)
        male(b, irisbluete(x, y, q, r.uniform(-6, 6)), WEISSIRIS if w else None, 2.8)
    if v in (1, 4, 5, 7):
        x, y = bl[0][0] + 130, bl[0][1] + 40
        b.fl(rohr([(x - 6, UNTEN), (x, y)], [13, 9], 6), ["#7fae5c", "#3f7848"], ri=0, linie=LINIE, b=2)
        b.fl(feder(x, y + 14, -90, 104, 32, 0, .8), ["#5a68cc", "#2a3690"], linie=LINIE, b=2.2)
        b.fl(feder(x + 3, y + 24, -86, 62, 23, .1, .8), ["#8fbf68", "#3f7848"], linie=LINIE, b=2)
    b.korn(.9, 501 + v)
    s.dazu(b, dick=.009)


@teil
def bruecke5(s):
    """Yatsuhashi: breite Bohlen im Zickzack, dunkel vom Wasser, mit Moos"""
    b = Bogen(1.05, -420, 380, 1400, 1300, 1.1)
    q = lambda x, y: np.array([x, y], float)
    for i, (a, z) in enumerate(((q(-420, 830), q(200, 660)), (q(110, 690), q(540, 880)), (q(430, 880), q(840, 640)), (q(740, 670), q(1400, 900)))):
        n = np.array([.24, 1.]) * 62
        for j in range(2):
            p = [a + n * (j - 1), z + n * (j - 1), z + n * j, a + n * j]
            u = (z - a) / np.linalg.norm(z - a)
            b.fl(np.array(p) + [0, 26], "#2a2420")
            b.fl(p, ["#8f7a62", "#6b5848", "#4f4038"], linie=LINIE, b=2.6)
            with b.nur(p):
                r = np.random.default_rng(i * 3 + j)
                for _ in range(9):
                    o = a + (z - a) * r.random() + n * (j - 1 + r.random())
                    tropfen(b, *o, r.uniform(30, 70), ("#7f9a5a", "#3a3230", "#a9977a")[r.integers(3)], .5)
                for v in np.linspace(.15, .85, 5):
                    b.lin([a + n * (j - 1 + v), z + n * (j - 1 + v)], 1.4, "#3a2e28", .6, False)
        for v in (.12, .88):
            o = a + (z - a) * v + n * 1.0
            b.fl([o + [-14, 0], o + [14, 0], o + [12, 110], o + [-12, 110]], ["#5a4a3e", "#2f2622"], ri=0, linie=LINIE, b=2)
    b.korn(1.1, 511)
    s.dazu(b, dick=.012)


# ---------------------------------------------------------------- 6 Juni: Pfingstrose
WEISSROSE = {"rose0": ("#f3dcdc", "#dcaeb0"), "rose1": ("#faeaea", "#ecc6c6"), "rose2": ("#fffaf8", "#f6dcd8"), "rose3": ("#fff8e4", "#f3e0b0")}
ROSAROSE = {"rose0": ("#ea8fa8", "#cc5c7c"), "rose1": ("#f2aabc", "#dc7892"), "rose2": ("#fac8d2", "#ea9cae"), "rose3": ("#ffe4e6", "#f6bcc6")}


@teil
def rosen6(s, v):
    d = (.26, .56, .36, .36, .84)[v]
    b = tafel(d, 60)
    bl = (((800, 1050, 150, 0), (580, 1230, 124, 1), (230, 1250, 118, 2)), ((270, 830, 112, 0), (470, 960, 104, 2), (850, 760, 114, 1)),
          ((400, 620, 168, 0), (720, 800, 140, 0), (300, 1000, 132, 0), (620, 1130, 138, 2)), ((580, 600, 168, 1), (290, 780, 138, 2), (760, 940, 146, 1), (450, 1100, 134, 0)), ((330, 520, 100, 2), (700, 460, 104, 0), (520, 700, 96, 1)))[v]
    r = np.random.default_rng(60 + v)
    for x, y, q, _ in bl:
        mx = 500 + (x - 500) * .7
        b.fl(rohr([(mx, UNTEN), ((x + mx) / 2, (y + UNTEN) / 2), (x, y)], [22, 18, 13], 12), ["#8a9a54", "#4f6a38"], ri=0, linie=LINIE, b=2)
        for w in (28, 92, 154, 205, -24):
            a = math.radians(w + r.uniform(-14, 14))
            male(b, rosenlaub(x + q * .55 * math.cos(a), y + q * .55 * math.sin(a), math.degrees(a), q * r.uniform(1.0, 1.25)), None, 2.6)
        for j in range(3):
            u = .28 + j * .24
            px, py = x + (mx - x) * u, y + (UNTEN - y) * u
            for w in (18, 162):
                male(b, rosenlaub(px, py, w + r.uniform(-18, 18), 150 * r.uniform(.85, 1.1)), None, 2.6)
    for i, (x, y, q, f) in enumerate(bl):
        male(b, pfingstrose(x, y, q, r.uniform(0, 60), ((1, 0), (0, .92)), 60 + v * 5 + i), (None, WEISSROSE, ROSAROSE)[f], 2.6)
    b.korn(.9, 601 + v)
    s.dazu(b, dick=.009, licht=-.01)


# ---------------------------------------------------------------- 7 Juli: Buschklee
@teil
def klee7(s, v):
    d = (.24, .72, .36, .36, .62)[v]
    b = tafel(d, 60)
    ruten = (([(980, UNTEN), (940, 1150), (780, 880), (560, 840)], 16, 1), ([(900, UNTEN), (840, 1300), (680, 1130), (480, 1130)], 14, -1), ([(1020, UNTEN), (1000, 1000), (920, 760)], 13, 1)), (([(200, UNTEN), (190, 1100), (300, 780), (520, 700)], 18, -1), ([(820, UNTEN), (860, 1050), (770, 700), (560, 560)], 19, 1)), \
            (([(160, UNTEN), (180, 980), (360, 620), (640, 540)], 22, -1), ([(260, UNTEN), (330, 1120), (520, 860), (780, 800)], 19, -1), ([(120, UNTEN), (110, 900), (200, 520), (380, 330)], 20, -1), ([(330, UNTEN), (450, 1320), (640, 1140), (850, 1130)], 16, -1)), \
            (([(860, UNTEN), (850, 980), (680, 620), (400, 540)], 22, 1), ([(760, UNTEN), (700, 1120), (500, 870), (250, 830)], 19, 1), ([(920, UNTEN), (930, 900), (850, 500), (680, 310)], 20, 1), ([(690, UNTEN), (580, 1330), (400, 1150), (200, 1150)], 16, 1)), \
            (([(140, UNTEN), (160, 1150), (300, 900), (470, 880)], 15, -1), ([(930, UNTEN), (900, 1100), (760, 820), (600, 780)], 15, 1))
    for p, n, seite in ruten[v]:
        male(b, klee(p, n, (28, 25, 30, 30, 25)[v], .46, seite), None, 2.2)
    r = np.random.default_rng(70 + v)
    for x, y in {0: ((760, 1330), (900, 1250)), 1: ((240, 1280), (780, 1240)), 2: ((180, 1160), (330, 1260), (500, 1330), (700, 1340)), 3: ((820, 1160), (680, 1270), (520, 1340), (300, 1350)), 4: ((170, 1260), (860, 1240))}[v]:  # unten ist er dicht belaubt
        for w in (-34, 6, 40):
            p = [(x - w * .4, y + 330), (x, y + 130), (x + w * 2.2, y + r.uniform(-10, 40))]
            male(b, klee(p, 9, 27, .04 if w == 6 else .2, 1 if w > 0 else -1), None, 2.2)
    b.korn(.9, 701 + v)
    s.dazu(b, dick=.007)


def huegelchen(b, x, y, w, farben, dunkel, strich=None):
    """Boden unter einem Tier: eine flache Kuppe, die nach unten in den Wolken verschwindet"""
    a = np.linspace(-1, 1, 90)
    p = np.concatenate([np.stack([x + a * w, y - 6 + 150 * np.abs(a) ** 2.6], 1), [(x + w, UNTEN), (x - w, UNTEN)]])
    b.fl(p, list(farben))
    r = np.random.default_rng(int(x))
    with b.nur(p):
        for _ in range(16):
            tropfen(b, x + r.uniform(-1, 1) * w, y + r.uniform(10, 420), r.uniform(50, 130), dunkel, .4)
        for _ in range(26):
            u, v = x + r.uniform(-1, 1) * w, y + r.uniform(40, 400)
            for g in (-.7, -.3, .1, .5):
                b.zug([(u, v), (u + g * 10, v - 20), (u + g * 30, v - 36)], [2.8, 2.2, .8], strich or "#e6c878", .9, n=4)
    b.lin(p[:90], 3, LINIE, 1, False)


@teil
def eber7(s):
    b = tafel(.46, 380)
    huegelchen(b, 520, 1130, 760, ("#b9a04a", "#8a8a42", "#5f7038"), "#4f6a38")
    e = haltungen.eber("wuehlt")
    male(b, setze(e, 460, 1150, .92, 0, False, um=fuss(e)), None, 3.2)
    for i, x in enumerate((130, 330, 640, 900)):
        for w in (-20, -7, 6, 19):
            b.fl(schwert(x + w * 1.6, 1160, -90 + w, 74 - abs(w), 9, w * .01)[0].p, ["#c9b45c", "#6f7a3a"], linie=LINIE, b=1.5)
    b.korn(.9, 711)
    s.dazu(b, dick=.010)


# ---------------------------------------------------------------- 8 August: Chinaschilf
@teil
def schilf8(s, v):
    d = (.22, .52, .36, .36, .24)[v]
    b = tafel(d, 60)
    r = np.random.default_rng(80 + v)
    halme = (((900, 900, .30), (980, 740, .26), (820, 700, .34), (130, 640, -.30), (60, 800, -.24)), ((180, 760, -.26), (300, 960, -.20), (560, 700, .24), (760, 1000, .26), (880, 820, .30)),
             ((200, 1080, -.28), (300, 1320, -.24), (420, 1150, -.20), (560, 1400, -.16), (700, 1020, .18), (820, 1240, .22)), ((820, 1340, .28), (720, 1140, .30), (920, 1080, .24), (600, 1280, .22), (260, 860, -.26), (160, 1020, -.2)), ((900, 600, .26), (800, 470, .30), (140, 520, -.26), (60, 640, -.2)))[v]
    for i in range(30):
        x = (r.uniform(760, 1020) if i % 3 else r.uniform(-20, 230)) if v in (0, 4) else r.uniform(80, 930)
        male(b, gras(x, UNTEN, -90 + r.uniform(-16, 16), r.uniform(420, 820) * (.8 if v == 4 else 1), 21, r.uniform(-.26, .26)), {"gras": (("#c9b45c", "#6f7a3a"), ("#8fa85c", "#3f6a48"), ("#d9b05a", "#8a6a34"))[i % 3]}, 2)
    for x, h, n in halme:
        male(b, susuki(x, UNTEN, h, abs(n), 10, -1 if n > 0 else 1), None, 2.2)
    b.korn(.9, 801 + v)
    s.dazu(b, dick=.007, licht=-.01)


@teil
def mond8(s):
    """Voller Mond in Silber, darunter der dunkle Hügel"""
    b = Bogen(1.15, 60, 200, 960, 1100, 1.2)
    k = kreis(520, 620, 330, 220)
    b.fl(k, ["#ffffff", "#f3f0e6", "#dcd8cc"])
    with b.nur(k):
        for x, y, q in ((420, 540, 100), (620, 500, 76), (580, 740, 120), (400, 770, 70), (700, 660, 56)):
            tropfen(b, x, y, q, "#c4c0b8", .5)
    b.lin(kreis(520, 620, 323, 220), 3, "#c9973c", .9, zu=True)
    b.korn(1, 811)
    s.dazu(b, dick=.010, licht=.25)


@teil
def huegel8(s, v):
    b = Bogen((1.0, 1.1)[v], -460, 300, 1420, 2000, 1.0)
    for i, (x, y, w, h) in enumerate((((180, 1480, 520, 330), (860, 1560, 520, 300)), ((760, 1250, 470, 330), (120, 1480, 460, 280)))[v]):
        kuppe(b, x, y, w, h, i + 80 + v, ("#4f5f5a", "#2f3f48", "#1f2a38"), "#121a28", None)
        r = np.random.default_rng(i)
        for _ in range(80):
            u, t = r.uniform(-.8, .8), r.uniform(-.6, .4)
            px, py = x + u * w, y + (t * (1 - u * u) - .1) * h
            for g in (-.6, 0, .6):
                b.zug([(px, py), (px + g * 8, py - 14), (px + g * 22, py - 24)], [2.2, 1.6, .6], "#c9a45a", .8, n=4)
    b.korn(1, 821)
    s.dazu(b, dick=.012)


# ---------------------------------------------------------------- 9 September: Chrysantheme
KIKU = {"gelb": {"kiku0": ("#f6c43c", "#d8921c"), "kiku1": ("#fbd458", "#e4a62c"), "kiku2": ("#fee07c", "#f0bc44"), "kiku3": ("#fff0ae", "#f6d06c")}, "weiss": {},
        "rot": {"kiku0": ("#cf3a28", "#931e1a"), "kiku1": ("#dc4c34", "#aa2820"), "kiku2": ("#e86a48", "#c03828"), "kiku3": ("#f39a68", "#d45434")}}


@teil
def kiku9(s, v):
    d = (.24, .54, .36, .36)[v]
    b = tafel(d, 60)
    bl = (((820, 900, 140, "weiss"), (640, 1120, 118, "gelb"), (900, 1190, 108, "rot")), ((250, 780, 116, "rot"), (420, 940, 104, "weiss"), (150, 1010, 104, "gelb")),
          ((560, 540, 156, "gelb"), (300, 740, 136, "weiss"), (770, 780, 132, "rot"), (520, 960, 140, "weiss"), (260, 1100, 118, "gelb")), ((400, 520, 152, "rot"), (700, 680, 144, "weiss"), (240, 840, 130, "gelb"), (520, 930, 128, "rot"), (780, 1050, 124, "gelb")))[v]
    r = np.random.default_rng(90 + v)
    for x, y, q, _ in bl:
        mx = 500 + (x - 500) * .8
        b.fl(rohr([(mx, UNTEN), ((x + mx) / 2, (y + UNTEN) / 2), (x, y)], [19, 16, 12], 12), ["#8a9a54", "#4f6a38"], ri=0, linie=LINIE, b=2)
        n = int((UNTEN - y - q) / 105)
        for i in range(n):
            u = (q * .9 + 105 * (i + .5)) / (UNTEN - y)
            for t in (1, -1):
                male(b, kikulaub(x + (mx - x) * u, y + (UNTEN - y) * u, 90 - t * r.uniform(58, 98), 158 * r.uniform(.85, 1.1)), None, 2.4)
    for x, y, q, f in bl:
        male(b, chrysantheme(x, y, q, r.uniform(0, 18), ((1, 0), (0, .94))), KIKU[f], 2.4)
    b.korn(.9, 901 + v)
    s.dazu(b, dick=.009, licht=-.01)


@teil
def treiben9(s):
    """Blüten, die der Bach mitnimmt"""
    b = Bogen(1.55, -350, 60, 1330, 1800, 1.0)
    r = np.random.default_rng(3)
    for x, y, q, f in ((330, 420, 84, "weiss"), (690, 330, 70, "gelb"), (800, 640, 90, "rot"), (560, 760, 74, "weiss"), (120, 700, 76, "gelb"), (720, 1010, 84, "weiss"), (420, 1050, 80, "rot"), (180, 1120, 72, "weiss"), (900, 1280, 82, "gelb"), (560, 1340, 78, "weiss"), (1060, 860, 74, "weiss"), (-90, 960, 80, "rot")):
        male(b, chrysantheme(x, y, q, r.uniform(0, 18), neig(r.uniform(0, 180), .9)), KIKU[f], 2)
    b.korn(.9, 911)
    s.dazu(b, dick=.006, licht=-.01)


@teil
def schale9(s):
    """Die rote Lackschale treibt auf dem Bach wie beim Dichterfest am gewundenen Wasser"""
    b = Bogen(.90, 20, 560, 860, 1360)
    x, y = 430, 940
    for q, a in ((390, .5), (345, .7)):  # Ringe im Wasser
        b.lin(kreis(x, y + 40, q, 120, .80), 5, "#f3e6bc", a, zu=True)
    male(b, schale(x, y, 270), {"schale": ("#dc3c2a", "#a8221a"), "schale2": ("#b32a1e", "#6e120e"), "fussring": ("#a8221a", "#5a0e0a"), "schaleinnen": ("#b8281c", "#e45038"), "sake": ("#fff8e2", "#efdcaa")}, 4)
    b.lin(schale(x, y, 262)[2].p if False else kreis(x, y - 10, 1, 8), 1, "#f3d684", 0, zu=True)
    for t in schrift("kotobuki", x, y + 18, 164, 172):
        q = np.asarray(t.p) * [1, .60] + [0, (y + 18) * .40]
        b.fl(q, "#c9912c")
    b.korn(.8, 921)
    s.dazu(b, dick=.016)


# ---------------------------------------------------------------- 10 Oktober: Ahorn
LAUB = {"rot": {}, "hell": {"ahorn": ("#f0803c", "#cc4a22")}, "gold": {"ahorn": ("#f4c050", "#d98a24"), "rippe": "#fff0c0"}, "gruen": {"ahorn": ("#a9b450", "#6f8434")}}


@teil
def ahorn10(s, v):
    d = (.22, .42, .42, .66)[v]
    b = tafel(d)
    if v == 0:  # Zweige von rechts oben
        aeste = [([(1140, 180), (920, 320), (720, 360), (540, 480)], [66, 48, 28, 9]), ([(860, 330), (820, 510), (700, 620)], [30, 20, 7]), ([(990, 270), (960, 500), (920, 700)], [34, 22, 8])]
        bl = [(540, 480, 96), (640, 400, 88), (740, 370, 92), (700, 620, 96), (800, 540, 86), (830, 430, 84), (920, 710, 92), (960, 560, 86), (900, 330, 90), (620, 540, 78), (860, 840, 80)]
    elif v == 1:  # großer Baum von links
        aeste = [([(200, UNTEN), (260, 1420), (400, 1180), (350, 950), (500, 740), (700, 620)], [170, 132, 110, 84, 54, 15]), ([(400, 1150), (590, 1060), (760, 1080), (860, 1000)], [62, 44, 28, 9]), ([(360, 920), (240, 790), (250, 600), (190, 470)], [50, 34, 22, 8]), ([(480, 770), (470, 580), (570, 420)], [36, 24, 8])]
        bl = [(700, 610, 98), (600, 700, 90), (790, 760, 94), (860, 990, 98), (740, 1070, 92), (620, 1060, 86), (570, 420, 98), (470, 520, 90), (190, 460, 96), (260, 600, 90), (220, 780, 88), (350, 700, 86), (690, 480, 90), (820, 880, 84), (560, 890, 88), (340, 420, 88), (870, 640, 86), (520, 1190, 82), (120, 640, 84)]
    elif v == 2:  # von rechts
        aeste = [([(1000, UNTEN), (900, 1380), (780, 1120), (840, 880), (680, 680), (480, 540)], [170, 130, 106, 82, 52, 14]), ([(790, 1140), (600, 1080), (420, 1130), (260, 1050)], [60, 44, 28, 9]), ([(830, 900), (900, 700), (860, 480)], [44, 30, 9]), ([(700, 710), (660, 520), (720, 360)], [34, 22, 8])]
        bl = [(480, 530, 98), (600, 600, 90), (380, 650, 92), (260, 1040, 98), (380, 1120, 90), (520, 1080, 88), (720, 350, 96), (650, 470, 88), (860, 460, 94), (890, 640, 88), (780, 620, 84), (480, 780, 90), (620, 840, 88), (320, 860, 86), (680, 1180, 82), (560, 390, 88), (180, 900, 84)]
    else:  # dahinter
        aeste = [([(120, UNTEN), (160, 1300), (100, 1050), (190, 830)], [100, 78, 54, 16]), ([(140, 1200), (300, 1080), (400, 1080)], [38, 26, 8]), ([(110, 1040), (20, 900), (30, 760)], [34, 22, 8])]
        bl = [(190, 820, 80), (260, 920, 74), (110, 740, 76), (400, 1070, 80), (300, 1050, 74), (30, 760, 78), (90, 900, 72), (330, 800, 70), (200, 1000, 72), (470, 960, 68), (20, 1020, 74)]
    r = np.random.default_rng(100 + v)
    baum(b, aeste + [z for z in (zweig_zu(q[:2], aeste, 11, 5, .10, 300) for q in bl) if z])
    for i, (x, y, g) in enumerate(bl):
        for k in range(4 if v in (1, 2) else 3):
            w = r.uniform(30, 150) if k == 0 else r.uniform(-30, 210)
            male(b, ahornblatt(x + (k > 0) * r.uniform(-66, 66), y + (k > 0) * r.uniform(-40, 70), g * (1.16 - .14 * k), w), LAUB[("rot", "hell", "rot", "gold", "rot", "gruen", "hell")[(i * 3 + k) % 7]], 2)
    b.korn(.9, 1001 + v)
    s.dazu(b, dick=.009, licht=-.01)


@teil
def treiben10(s, voll):
    """Blätter auf dem Fluss Tatsuta: „Brokat“ nennen ihn die Gedichte"""
    b = Bogen(1.60, -360, -120, 1340, 1900, 1.0)
    r = np.random.default_rng(6)
    for i in range(64 if voll else 34):
        x, y = r.uniform(-330, 1310), r.uniform(-90, 1870)
        male(b, ahornblatt(x, y, 70 * r.uniform(.8, 1.2), r.uniform(0, 360)), LAUB[("rot", "gold", "rot", "hell")[i % 4]], 1.8)
    b.korn(.9, 1011)
    s.dazu(b, dick=.005, licht=-.01)


@teil
def hirsch10(s):
    b = tafel(.46, 100)
    huegelchen(b, 480, 1210, 740, ("#d9b45a", "#a8823c", "#7a6a34"), "#8a6a30", "#f3dc98")
    male(b, setze(haltungen.hirsch("vor"), 520, 1222, .96, 0, False, um=(440, 1030)), {"fell": ("#c0803f", "#824a22"), "fell2": ("#94602f", "#5a341c"), "ohr": ("#a86c38", "#6e4020")}, 3.2)
    b.korn(.9, 1021)
    s.dazu(b, dick=.010)


# ---------------------------------------------------------------- 11 November: Weide im Regen
@teil
def weide11(s, v):
    d = (.18, .40, .72, .18)[v]
    b = tafel(d, -300, 1560)
    r = np.random.default_rng(110 + v)
    zw = (((640, 520), (740, 760), (840, 980), (930, 1160), (1010, 900), (150, 420), (60, 640)), ((180, 640), (300, 520), (430, 420), (560, 560), (680, 760), (800, 1000), (900, 1200)), ((90, 820), (230, 700), (380, 600), (520, 720), (660, 900), (790, 1100), (930, 960)), ((900, 820), (980, 1120), (1050, 900), (90, 560), (20, 760)))[v]
    b.fl(rohr([(1200, 60), (900, 130), (600, 90), (300, 140), (-200, 80)], [90, 66, 48, 34, 20], 16, rund=True), ["#7d6a54", "#4a3e36"], linie=LINIE, b=2)
    for x, l in zw:
        male(b, weide(x, 100, l, r.uniform(-.05, .05), (80, 70, 62, 76)[v]), {"stiel": "#6a7a40"}, 2)
    b.korn(.8, 1101 + v)
    s.dazu(b, dick=.006)


@teil
def regen11(s, d, farbe, dicht, schraeg=.10):
    """Regen aus feinen Strichen, zieht in der Großansicht nach unten; oben und unten passt der Bogen an sich selbst"""
    b = Bogen(d, -80, -100, W + 80, 1740)
    r = np.random.default_rng(int(d * 100))
    x0, y0, x1, y1 = b.kasten
    for _ in range(dicht):
        x, y, l = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(90, 220)
        for v in (0, y0 - y1):
            b.lin([(x, y + v), (x - l * schraeg, y + v + l)], r.uniform(1.6, 2.8), farbe, .62, False)
    s.dazu(b, art=6, wirft=0, licht=.55 / d ** .3, ganz=True, fein=.8)


@teil
def dichter11(s):
    b = tafel(.48, 200)
    huegelchen(b, 430, 1280, 700, ("#8fae62", "#5a8656", "#355f4e"), "#2f5a48")
    male(b, setze(haltungen.dichter("beugt"), 400, 1292, .94, 0, True, um=(330, 1026)), None, 3)
    b.korn(.8, 1121)
    s.dazu(b, dick=.010)


@teil
def frosch11(s):
    b = Bogen(.32, W - 560, 860, W + 60, UNTEN)
    m = lambda p: [(W - x, y) for x, y in p]
    f = np.array(m(spline([(-60, UNTEN), (0, 1470), (90, 1392), (240, 1372), (360, 1420), (420, 1530), (440, UNTEN)], 14)))
    b.fl(f, ["#6f9ab0", "#3f6c8c", "#274a6a"], linie=LINIE, b=2.8)
    with b.nur(f):
        for x, y, q, c in ((120, 1430, 80, "#7fae6a"), (300, 1410, 70, "#7fae6a"), (200, 1580, 110, "#1f3f60")):
            tropfen(b, W - x, y, q, c, .6)
        for p in (((90, 1392), (130, 1470), (100, 1560), (150, 1700)), ((240, 1372), (262, 1450), (340, 1500), (352, 1640)), ((130, 1470), (200, 1500), (262, 1450))):
            b.zug(m(p), [4.5, 3.5, 1.4], LINIE, .85)
    male(b, setze(frosch(), W - 225, 1256, .74, 0, True, um=(200, 220)), None, 2.8)
    b.korn(.8, 1131)
    s.dazu(b, dick=.009)


@teil
def schwalbe11(s):
    b = Bogen(.44, -60, 380, 1060, 1400)
    male(b, setze(haltungen.schwalbe(), 640, 1130, .50, 148) + setze(haltungen.schwalbe(), 440, 780, .92, -38), {"hand": ("#2f3f86", "#151d4a"), "arm": ("#3a4c98", "#1c265c"), "deck0": ("#4f66b4", "#2c3c84"), "deck1": ("#6a82cc", "#3c5098"), "bug": ("#5068b4", "#26347a"), "schwanz": ("#26357a", "#121a42"), "koerper": ("#33448a", "#182050"), "bauch": ("#fffaf0", "#ecdcc0"), "schnabel": ("#4a4450", "#231d20")}, 3)
    b.korn(.8, 1141)
    s.dazu(b, dick=.008)


@teil
def sturm11(s, i):
    """Schwarze Wolken wie um den Donnergott auf Sōtatsus Schirm"""
    d = (.26, .86)[i]
    b = Bogen(d, -330, -300, 1300, 1900, 1.0)
    r = np.random.default_rng(i + 4)
    for k, (x, y, w, h) in enumerate((((160, 330, 330, 120), (690, 250, 330, 120), (930, 400, 250, 110), (40, 480, 220, 90), (900, 1440, 340, 110), (620, 1510, 260, 90)), ((820, 620, 320, 120), (1020, 760, 280, 120), (140, 1120, 330, 130), (-20, 1270, 300, 130), (330, 1290, 240, 90)))[i]):
        a = np.linspace(0, math.tau, 200, endpoint=False)
        n = 4 + int(w / 60)
        p = np.stack([x + w * (.86 + .16 * np.abs(np.sin(a * n / 2 + k))) * np.cos(a), y + h * (.84 + .22 * np.abs(np.sin(a * n / 2 + k))) * np.sin(a)], 1)
        b.fl(p, [("#4a4468", "#2a2642", "#17152a"), ("#3a3658", "#221f38", "#121020")][i], linie="#b9a36a", b=2.6)
        with b.nur(p):
            for _ in range(9):
                tropfen(b, x + r.uniform(-1, 1) * w, y + r.uniform(-1, 1) * h, r.uniform(40, 90), ("#7a6f9c", "#0c0a18")[r.integers(2)], .5)
            for j in range(3):
                t = np.linspace(0, 1, 60)
                cx, cy, q = x + (j - 1) * w * .52, y + 8 * (j % 2), h * .52
                b.lin(np.stack([cx + q * t * np.cos(t * 8 + j), cy + q * t * np.sin(t * 8 + j)], 1), 3, "#c9b27a", .85, False)
    b.korn(1, 1151 + i)
    s.dazu(b, dick=.010)


@teil
def trommeln11(s):
    """Der Kranz aus Trommeln, mit dem der Donnergott den Donner macht"""
    b = Bogen(.56, 40, 420, 940, 1400)
    x, y, q = 488, 900, 330
    b.lin(kreis(x, y, q, 160), 34, "#7a1a14", 1, zu=True)
    b.lin(kreis(x, y, q, 160), 26, "#d8402a", 1, zu=True)
    b.lin(kreis(x, y, q + 7, 160), 3, "#f3c86a", .9, zu=True)
    for i in range(8):
        w = math.radians(-90 + i * 45)
        m = np.array([x + q * math.cos(w), y + q * math.sin(w)])
        b.fl(kreis(*m, 86, 60), ["#d8402a", "#96201a"], linie=LINIE, b=3)
        for j in range(16):
            a = j * math.tau / 16
            b.fl(kreis(m[0] + 77 * math.cos(a), m[1] + 77 * math.sin(a), 4.6, 12), "#f3d684")
        b.fl(kreis(*m, 66, 50), ["#fffaf0", "#eadcc0"], linie=KIEL, b=2.4)
        for t in tomoe(*m, 54, 3, 20 + i * 45):
            b.fl(t.p, TINTE)
    b.korn(.8, 1161)
    s.dazu(b, dick=.016)


@teil
def blitz11(s):
    b = Bogen(.74, 160, -20, 960, 1700, 1.1)
    p = np.array([(616, 250), (430, 700), (560, 680), (350, 1090), (480, 1066), (290, 1560), (690, 960), (560, 984), (770, 590), (640, 612), (850, 250)], float)
    b.fl(p, ["#fff8d0", "#ffe070", "#f2a82c"], linie="#8a4a1a", b=3.4)
    m = p.mean(0)
    b.fl(m + (p - m) * [.62, .90], "#fffdf0", .92)
    s.dazu(b, dick=.012, licht=.92)


# ---------------------------------------------------------------- 12 Dezember: Paulownie
@teil
def kiri12(s, v):
    d = (.26, .38, .38, .38, .64)[v]
    b = tafel(d, 60)
    if v == 0:
        r_, bl, st = [(800, 1130, 380, 42), (620, 1270, 290, 36)], [(720, 1240, 180, 160), (900, 1230, 190, 40), (800, 1290, 200, 92), (560, 1370, 160, 150), (680, 1400, 160, 60)], [([(800, UNTEN), (796, 1400), (800, 1130)], [70, 50, 26]), ([(640, UNTEN), (626, 1500), (620, 1270)], [50, 36, 20])]
    elif v == 1:
        r_, bl, st = [(500, 850, 540, 56), (260, 960, 420, 47), (750, 940, 440, 48)], [(300, 1110, 220, 172), (720, 1100, 220, 8), (390, 990, 180, 142), (620, 980, 180, 38), (505, 1060, 270, 90), (180, 1030, 140, 200), (860, 1010, 140, -20)], [([(500, UNTEN), (512, 1300), (500, 850)], [130, 90, 36]), ([(508, 1260), (380, 1110), (260, 960)], [50, 36, 20]), ([(512, 1250), (640, 1100), (750, 940)], [50, 36, 20])]
    elif v == 2:
        r_, bl, st = [(300, 760, 460, 50), (720, 900, 440, 48)], [(300, 950, 240, 96), (200, 850, 160, 175), (420, 840, 160, 5), (720, 1090, 240, 88), (610, 1000, 160, 168), (840, 990, 160, 12), (480, 1170, 170, 60), (330, 1210, 150, 140)], [([(430, UNTEN), (420, 1300), (300, 760)], [124, 88, 34]), ([(424, 1290), (580, 1140), (720, 900)], [60, 44, 24])]
    elif v == 3:
        r_, bl, st = [(660, 740, 450, 50), (260, 900, 420, 47), (860, 1000, 350, 42)], [(660, 930, 240, 90), (550, 830, 160, 172), (780, 820, 160, 8), (260, 1080, 230, 96), (160, 990, 150, 178), (370, 980, 150, 0), (860, 1160, 190, 80), (480, 1160, 160, 130), (640, 1200, 170, 60)], [([(560, UNTEN), (590, 1280), (660, 740)], [130, 92, 34]), ([(580, 1300), (410, 1140), (260, 900)], [60, 44, 24]), ([(600, 1220), (760, 1180), (860, 1000)], [50, 36, 20])]
    else:
        r_, bl, st = [(170, 1010, 330, 38)], [(170, 1140, 170, 96), (270, 1080, 120, 20), (90, 1070, 110, 180), (240, 1290, 140, 70)], [([(190, UNTEN), (182, 1340), (170, 1010)], [70, 50, 22])]
    baum(b, st)
    for x, y, h, r in r_:
        male(b, rispe(x, y, h, 3, r), {"kelch": ("#a8803c", "#6e4c24"), "knospe": ("#d9b060", "#9a7030"), "stiel": "#7a5c2c"}, 2.2)
    for x, y, r, w in bl:
        male(b, paulownienblatt(x, y, r, w), None, 3)
    b.korn(.9, 1201 + v)
    s.dazu(b, dick=.010)


@teil
def phoenix12(s):
    b = Bogen(.46, -60, 0, 1080, 1500)
    male(b, setze(haltungen.phoenix(), 480, 790, .90, 0, True, um=(480, 430)), None, 2.8)
    b.korn(.8, 1211)
    s.dazu(b, dick=.010, licht=-.01)


# ---------------------------------------------------------------- Welche Teile auf welcher Karte
def karte(m, art):
    i = {"hikari": 0, "tane": 0, "tanzaku": 1, "kasu-1": 2, "kasu-2": 3, "kasu": 3, "kasu-3": 1}[art]
    if (m, art) == (8, "tane"):
        i = 1
    r, n, mi, f = (("rahmen0", "nah0", "mitte0", "fern0"), ("rahmen1", "nah1", "mitte1", "fern1"), ("rahmen2", "nah2", "mitte1", "fern0"), ("rahmen0", "nah0", "mitte0", "fern1"))[i]
    # Teile nach Tiefe: bis .20 vor der nahen Wolke, bis .80 vor der mittleren, bis 1.3 vor der fernen, dann der Grund
    def lagen(vorn_, davor, dahinter, tief, unten, wolken_=(n, mi, f)):
        a, z, q = (w and [wolken(w)] or [] for w in wolken_)
        return [wolken(r)] + vorn_ + a + davor + z + dahinter + q + tief + [grund(unten)]
    t = {
        1: lambda: {"hikari": lagen([], [vogel("kranich", (468, 800, .50, .81, 22))], [sonne1(), inseln1(0)], [], "meer"),
                    "tanzaku": lagen([], [kiefer1(0), band("rot", "akayoroshi", 350)], [inseln1(0)], [], "meer"),
                    "kasu-1": lagen([], [kiefer1(1)], [inseln1(1)], [], "meer"),
                    "kasu-2": lagen([], [kiefer1(2)], [], [segel1()], "meer")},
        2: lambda: {"tane": lagen([], [zweig2(0), zweig2(1)], [], [], "fluss"),
                    "tanzaku": lagen([], [zweig2(0), band("rot", "akayoroshi", 370)], [], [], "fluss"),
                    "kasu-1": lagen([], [pflaume2(1, False)], [], [], "fluss"),
                    "kasu-2": lagen([], [pflaume2(-1, True)], [], [], "fluss")},
        3: lambda: {"hikari": lagen([], [kirsche3(0), maku3()], [], [], "huegel"),
                    "tanzaku": lagen([], [kirsche3(0), band("rot", "miyoshino", 330)], [], [], "huegel"),
                    "kasu-1": lagen([], [kirsche3(1)], [], [], "huegel"),
                    "kasu-2": lagen([treiben3()], [kirsche3(0), kirsche3(2)], [], [], "huegel", (None, mi, f))},
        4: lambda: {"tane": lagen([trauben4(0)], [kuckuck4()], [], [mond4()], "teich", (n, "mitte1", "fern0")),
                    "tanzaku": lagen([trauben4(0)], [band("rot", None, 470), trauben4(2)], [], [], "teich"),
                    "kasu-1": lagen([], [trauben4(1), trauben4(2)], [], [], "teich"),
                    "kasu-2": lagen([], [trauben4(3), trauben4(2)], [], [], "teich")},
        5: lambda: {"tane": lagen([], [iris5(6), iris5(7)], [bruecke5(), iris5(8)], [], "blau", (n, None, f)),
                    "tanzaku": lagen([], [iris5(0), band("rot", None, 440), iris5(1)], [iris5(2)], [], "blau"),
                    "kasu-1": lagen([], [iris5(3), iris5(4)], [iris5(2)], [], "blau"),
                    "kasu-2": lagen([], [iris5(5), iris5(4)], [iris5(2)], [], "blau")},
        6: lambda: {"tane": lagen([], [rosen6(0), schmetterling(350, 610, .38, 178, 24, False, 0), schmetterling(700, 420, .52, 142, -20, True, 1.3), rosen6(1)], [], [], "moos"),
                    "tanzaku": lagen([], [rosen6(0), band("blau", None, 450), rosen6(1)], [], [], "moos"),
                    "kasu-1": lagen([], [rosen6(2)], [rosen6(4)], [], "moos"),
                    "kasu-2": lagen([], [rosen6(3)], [rosen6(4)], [], "moos")},
        7: lambda: {"tane": lagen([], [klee7(0), eber7(), klee7(1)], [], [], "silber"),
                    "tanzaku": lagen([], [klee7(0), band("rot", None, 450), klee7(1)], [], [], "silber"),
                    "kasu-1": lagen([], [klee7(2), klee7(1)], [], [], "silber"),
                    "kasu-2": lagen([], [klee7(3), klee7(4)], [], [], "silber")},
        8: lambda: {"hikari": lagen([], [schilf8(0), schilf8(1)], [huegel8(0), mond8()], [], "rot"),
                    "tane": lagen([], [schilf8(4), vogel("gans", (425, 1030, .42, .58, 18), (590, 695, .56, .54, 24), (400, 415, .70, .50, 20))], [huegel8(0)], [], "rot"),
                    "kasu-1": lagen([], [schilf8(2)], [huegel8(0)], [], "rot"),
                    "kasu-2": lagen([], [schilf8(3)], [huegel8(1)], [], "rot")},
        9: lambda: {"tane": lagen([], [kiku9(0)], [schale9()], [treiben9()], "bach"),
                    "tanzaku": lagen([], [kiku9(0), band("blau", None, 440), kiku9(1)], [], [treiben9()], "bach"),
                    "kasu-1": lagen([], [kiku9(2)], [], [treiben9()], "bach"),
                    "kasu-2": lagen([], [kiku9(3)], [], [treiben9()], "bach")},
        10: lambda: {"tane": lagen([], [ahorn10(0), hirsch10(), ahorn10(3)], [], [treiben10(False)], "tatsuta"),
                     "tanzaku": lagen([], [ahorn10(0), band("blau", None, 430), ahorn10(3)], [], [treiben10(False)], "tatsuta"),
                     "kasu-1": lagen([], [ahorn10(1)], [], [treiben10(False)], "tatsuta"),
                     "kasu-2": lagen([], [ahorn10(2)], [], [treiben10(True)], "tatsuta")},
        11: lambda: {"hikari": lagen([regen11(.10, "#f4f6f0", 80), weide11(3)], [frosch11(), dichter11(), weide11(2)], [], [], "regen", ("nah1", "mitte1", f)),
                     "tane": lagen([regen11(.10, "#f4f6f0", 80), weide11(0)], [schwalbe11(), weide11(2)], [], [], "regen"),
                     "tanzaku": lagen([regen11(.10, "#f4f6f0", 80), weide11(0)], [band("rot", None, 440), weide11(2)], [], [], "regen"),
                     "kasu": lagen([regen11(.10, "#d9dcf0", 120, .22)], [sturm11(0), trommeln11(), blitz11()], [sturm11(1)], [regen11(1.4, "#a9a6cc", 150, .22)], "sturm", (None, None, f))},
        12: lambda: {"hikari": lagen([], [kiri12(0), phoenix12(), kiri12(4)], [], [], "palast"),
                     "kasu-1": lagen([], [kiri12(1)], [], [], "moos"),
                     "kasu-2": lagen([], [kiri12(2)], [], [], "palast"),
                     "kasu-3": lagen([], [kiri12(3)], [], [], "lila")},
    }[m]()[art]
    if (m, art) == (11, "kasu"):
        return dict(teile=t, warm=(1.0, .99, 1.04), nacht=(.46, .46, .62))
    return dict(teile=t, warm=(1.05, 1.02, .97), nacht=(.62, .59, .64))
