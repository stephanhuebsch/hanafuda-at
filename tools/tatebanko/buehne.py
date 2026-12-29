"""Kartendesign „Bühne“: das Kabuki-Theater als Farbholzschnitt zum Ausschneiden. Kräftige Umrisse, Farbverläufe vom Druckstock, um jede Figur ein Rand Papier.
Der Kasten hat Boden, Wände und Decke; darin stehen Kulissen hintereinander wie auf der echten Bühne: der Vorhang in den drei Farben des Kabuki-za (von
links Schwarz, Persimone, Grün), darüber ein kurzes Tuch mit dem Wappen des Monats, hängende Blütenzweige (tsurieda), Kulissen, Prospekt. Schmetterlinge
und Schwalben führt ein Helfer an einer dünnen schwarzen Rute (sashigane).

karte(monat, art) nennt die Teile von vorn nach hinten. Bögen, die mehrere Karten gemeinsam haben, stehen nur einmal in den Dateien."""
from bogen import *
import haltungen

stil(kirsche="schmal", rose="schale")

LOOK = "stage"
TUSCHE, PAPIER = "#1b1820", "#f4e9cf"
TIEFE, BREIT, UNTEN, STEIL = .95, .458, .772, .15  # Kasten: Tiefe, halbe Breite, Boden vorn; um so viel steigt der Boden nach hinten an
boden = lambda d: H / 2 + (UNTEN - STEIL * d / TIEFE) * W / weit(d)  # so hoch sieht man den Boden in der Tiefe d
wand = lambda d: BREIT * W / weit(d)  # halbe Breite des Kastens dort
quer = lambda d, y0, y1=None, x0=0, x1=W: Bogen(d, max(x0, W / 2 - wand(d)), y0, min(x1, W / 2 + wand(d)), boden(d) if y1 is None else y1)  # an den Wänden endet jede Kulisse

# Jede Art aus natur.py: eine Farbe oder ein Verlauf
FARBEN = {
    "bein": ("#3d4148", "#23252c"), "schenkel": ("#ffffff", "#e6dcc6"), "rumpf": ("#fffdf6", "#efe5cf"), "hals": ("#fffdf6", "#f1e7d2"), "halsschwarz": ("#33394a", "#191a22"), "schnabel": ("#8d8a5c", "#c9b36a"),
    "kopf": ("#22242e", "#22242e"), "krone": ("#d63a29", "#b82a20"), "auge": "#17151b", "glanz": "#ffffff", "schweif": ("#3c4356", "#15161d"), "deck0": ("#ffffff", "#e9dfc9"), "deck1": ("#ffffff", "#f1e8d5"),
    "pflaume": ("#ef5a44", "#c4262a"), "faden": "#ffe9b0", "staub": "#f6c944", "kern": "#e9b22c", "kelch": ("#7f9a4c", "#46683a"), "knospe": "#a48ad8",
    "kirsche": ("#fff0ee", "#f6b3bd"), "herz": "#d9566f", "blatt": ("#6f9f5c", "#2c6247"), "rippe": "#d9e2b0", "ader": "#a9c48a", "ast": ("#8a5a3a", "#4d2f25"), "stiel": "#4d6b36",
    "glyzinie": ("#d3c3f0", "#9474cd"), "glyzinie2": ("#8a63c2", "#5a3a99"), "schwinge": ("#7f9a4a", "#4d6a34"), "bauch": ("#fbf2d6", "#e9d9a8"), "koerper": ("#6d7f9a", "#35435f"), "hand": ("#4a5670", "#232c42"), "arm": ("#5d6b88", "#2e3a56"), "bug": ("#7d8ba6", "#4a5877"),
    "schwanz": ("#4a5670", "#232c42"), "streif": "#3a4358", "iris": ("#7a68cf", "#3b2f96"), "dom": ("#b9aef0", "#6f5fc8"), "irisader": "#2a2170", "mal": "#f6cf4a", "irisherz": ("#a596ea", "#7a6ad4"), "schwert": ("#6fa85c", "#1f5a45"), "schwert2": ("#a4cc78", "#4d8a50"),
    "rose0": ("#e8536a", "#b8233e"), "rose1": ("#ef7488", "#cf3a54"), "rose2": ("#f59aa8", "#dd5a70"), "rose3": ("#fbc4cb", "#ea8494"), "falter": ("#fbd65c", "#ee9f2c"), "falter2": ("#f5a53a", "#dd6a22"), "falterfleck": "#1f1a20", "falterauge": "#3f78c8", "fuehler": "#1f1a20", "leib": ("#3a3038", "#17131a"),
    "kleeblatt": ("#8bbb68", "#3a7a4c"), "klee": ("#f07ab0", "#c93480"), "klee2": ("#c02f78", "#861a54"), "halm": "#8f7a3c", "wedel": ("#fff6d8", "#d9bf86"), "gras": ("#8fb55c", "#3f7848"),
    "fell": ("#a86c40", "#6e3f24"), "fell2": ("#7c4a2a", "#4c2a1a"), "huf": "#231a17", "borste": ("#5e3a24", "#2e1b14"), "ruessel": ("#e3a990", "#c07a66"), "nase": "#2a1a14", "rachen": "#d9483a", "maul": "#2a1812", "hauer": ("#fffdf0", "#eadfbf"), "ohr": ("#8f5832", "#5e3620"), "ohrinnen": ("#e8b098", "#c98670"), "strich": "#4f2d1a",
}


def faecher(b, x, y, r, n, c, breit=.9, d=2.2):
    """Kiefernnadeln: ein Fächer kurzer Striche nach oben"""
    for i in range(n):
        w = -math.pi / 2 + (i / (n - 1) - .5) * math.pi * breit
        l = r * (1 - .16 * abs(i / (n - 1) - .5) * 2)
        b.zug([(x + math.cos(w) * r * .12, y + math.sin(w) * r * .12), (x + math.cos(w) * l * .6, y + math.sin(w) * l * .6), (x + math.cos(w) * l, y + math.sin(w) * l)], [d, d * .8, d * .3], c, n=4)


def nadelkissen(b, x, y, w, h, seed=0, farben=("#5d8f57", "#2f6147", "#173a34")):
    """Laub der Kiefer: oben bucklig, unten flach, darauf Fächer aus Nadeln"""
    r = np.random.default_rng(seed)
    n = max(3, int(w / 62))
    a = np.linspace(0, math.tau, 240, endpoint=False)
    oben = np.sin(a) < 0
    z = .88 + np.where(oben, .22, .06) * np.abs(np.sin(a * (n + .5) + seed)) ** .75
    p = np.stack([x + w * z * np.cos(a), y + h * z * np.sin(a) * np.where(oben, 1, .40)], 1)
    b.fl(p, list(farben))
    with b.nur(p):
        for reihe, (v, s, c) in enumerate(((-.42, .78, "#a9c585"), (.02, .98, "#8fb57a"), (.42, 1.0, "#6f9f69"))):
            m = max(2, int(w * s / 46))
            for i in range(m + 1):
                u = (i / m - .5) * 2 * s + (reihe % 2) * .5 / m
                faecher(b, x + w * u, y + h * (v + .34 * u * u + .24), h * .56, 13, c, .92, 2.1)
    b.lin(p, 4.6, TUSCHE, zu=True)


def grasbueschel(b, x, y, n=7, h=46, seed=0, farben=("#8fb55c", "#3f7848"), breit=60):
    r = np.random.default_rng(seed)
    for i in range(n):
        u = (i / max(n - 1, 1) - .5) * 2
        b.fl(schwert(x + u * breit * .5, y, -90 + u * 34 + r.uniform(-6, 6), h * r.uniform(.7, 1.1), 9, u * .25)[0].p, list(farben), linie=TUSCHE, b=2.4)


def drucke(b, teile, farben=None, linie=4.2, umriss=TUSCHE):
    """Zeichnet Formen aus natur.py: Verlauf, darüber die Linie. Kleines bekommt eine feinere Linie"""
    farben = FARBEN | (farben or {})
    for i, t in enumerate(teile):
        c, p = farben[t.art], np.asarray(t.p, float)
        if t.breite:
            b.lin(p, max(t.breite, 1.4), c if isinstance(c, str) else c[0], 1, False)
            continue
        gross = math.sqrt(np.ptp(p[:, 0]) ** 2 + np.ptp(p[:, 1]) ** 2)
        if len(p) > 12 and gross > 60:
            p = zittern(p, i, .7)
        b.fl(p, c if isinstance(c, str) else list(c), ri=t.ri)
        if t.art in ("deck0", "deck1", "schweif", "schwinge", "hand", "arm") and gross > 40:  # Kiel und ein paar Fahnen
            n = len(p) // 2
            m = (p[:n] + p[::-1][:n]) / 2
            hell = sum(hexf(c if isinstance(c, str) else c[0])) > 1.7
            b.zug(m[1:int(n * .86)][::3], [3.2, 2.4, 1], umriss if hell else "#9aa0b2", .7)
            for s in (1, -1):
                for j in range(4, n - 4, 2):
                    a, z = m[j], (p if s > 0 else p[::-1])[min(j + 3, n - 1)]
                    b.lin([a, a * .25 + z * .75], 1.1, umriss if hell else "#9aa0b2", .38 if hell else .42, False)
        if umriss:
            b.lin(p, linie * min(1, .42 + gross / 260), umriss, zu=True)


# ---------------------------------------------------------------- Der Rahmen und das Haus: auf allen Karten gleich
@teil
def rahmen(s):
    """Schwarzer Lack mit goldener Leiste, an den Ecken Beschläge"""
    b = Bogen(0, 0, 0, W, H, 1.3)
    r = 41
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], ["#2a2126", "#141015", "#1f181c"])
    for i, (x, y) in enumerate(((0, 0), (W, 0), (W, H), (0, H))):
        sx, sy = (1 if x == 0 else -1), (1 if y == 0 else -1)
        q = np.array([(0, 0), (150, 0), (138, 10), (142, 22), (120, 41), (96, 30), (72, 41), (56, 41), (52, 52), (41, 56), (41, 72), (30, 96), (41, 120), (22, 142), (10, 138), (0, 150)]) * [sx, sy] + [x, y]
        b.fl(q, ["#e9c878", "#b98a3c", "#8a5f26"], linie="#5b3d18", b=2)
        for u, v in ((20, 20), (62, 16), (16, 62), (112, 19), (19, 112)):
            b.fl(kreis(x + sx * u, y + sy * v, 5.2 if u != v else 8, 20), ["#fff0bd", "#9c7030"], linie="#6b4a1e", b=1.4)
    for o, dicke, c in ((r - 5, 4, "#c99a49"), (r - 11, 1.6, "#8b6630")):
        b.lin([(o, o), (W - o, o), (W - o, H - o), (o, H - o)], dicke, c, zu=True)
    b.c.set_operator(cairo.OPERATOR_CLEAR)
    b.fl([(r, r), (W - r, r), (W - r, H - r), (r, H - r)], "#000000")
    b.c.set_operator(cairo.OPERATOR_OVER)
    b.korn(.5, 4)
    s.dazu(b, dick=.035, wirft=.8)


@teil
def seitenvorhang(s):
    """Der Kabuki-Vorhang, zur linken Seite gezogen, in Falten"""
    d = .10
    b = Bogen(d, -40, 40, 260, 1640)
    farben = ("#201d22", "#c35f2c", "#4c6444")
    kante = lambda u: (4 + 128 * u ** .92)
    for i in range(8):
        u0, u1 = i / 8, (i + 1) / 8
        t = np.linspace(0, 1, 60)
        y = 40 + (boden(d) - 46) * t
        w0 = 34 + kante(u0) * (1 + .22 * np.cos(t * 3.0 - .3)) + 4 * np.sin(t * 9 + i)
        w1 = 34 + kante(u1) * (1 + .22 * np.cos(t * 3.0 - .3)) + 4 * np.sin(t * 9 + i + 1)
        e = boden(d) - 4
        p = np.concatenate([np.stack([w0, y], 1), [(w0[-1] + 2, e), ((w0[-1] + w1[-1]) / 2, e + 3), (w1[-1] - 1, e)], np.stack([w1, y], 1)[::-1]])
        f = farben[i % 3]
        b.fl(p, [ton(f, "#000000", .42), f, ton(f, "#ffffff", .13), f, ton(f, "#000000", .34)], ri=0)
        b.lin(np.stack([(w0 * .45 + w1 * .55), y], 1), 1.5, TUSCHE, .5, False)
        b.lin(p, 3.8, TUSCHE, zu=True)
    b.saum(4, PAPIER)
    b.korn(1.1, 9)
    s.dazu(b, dick=.006)


TUCH = {1: "#4a3873", 2: "#7d2436", 3: "#2f7f86", 4: "#3f5f3c", 5: "#31508f", 6: "#7b2f5d", 7: "#5a4a2a", 8: "#26355e", 9: "#8a5a1e", 10: "#2e5a4a", 11: "#37475a", 12: "#5b2c6c"}


def wappen(m, x, y, r):
    """Die Pflanze des Monats als einfaches Zeichen, wie auf den Tüchern im Theater"""
    k = r * .80
    if m == 1:
        out = []
        for dy, w, h in ((.50, .80, .36), (.08, .64, .36), (-.34, .42, .33)):
            a = np.linspace(math.pi, math.tau, 40)
            q = np.stack([x + k * w * np.cos(a) * (1 + .05 * np.sin(a * 9)), y + k * dy + k * h * np.sin(a) * (1 + .10 * np.abs(np.sin(a * 4.5)))], 1)
            out.append(np.concatenate([q, [(x + k * w * .5, y + k * dy + k * .12), (x - k * w * .5, y + k * dy + k * .12)]]))
        return out, []
    if m == 2:
        return [kreis(x + k * .56 * math.cos(math.radians(w)), y + k * .56 * math.sin(math.radians(w)), k * .33, 30) for w in range(-90, 270, 72)] + [kreis(x, y, k * .17, 20)], []
    if m == 3:
        return [rund(x + k * .10 * math.cos(math.radians(w)), y + k * .10 * math.sin(math.radians(w)), w, k * .92, k * .78, .17, .12) for w in range(-90, 270, 72)], []
    if m == 4:
        out = []
        for s in (-1, 1):
            for i in range(9):
                a = math.radians(-78 + i * 20)
                q = x + s * k * .80 * math.cos(a), y + k * .80 * math.sin(a)
                g = k * (.24 - .017 * i)
                out += [kreis(q[0] - s * g * .55 * math.cos(a), q[1] - g * .55 * math.sin(a), g * .74, 16), kreis(q[0] + s * g * .55 * math.cos(a), q[1] + g * .55 * math.sin(a), g * .74, 16)]
        return out + [feder(x, y + k * .30, -90 + w, k * .62, k * .24) for w in (-36, 0, 36)], []
    if m == 5:
        t = irisbluete(x, y - k * .06, k * .80)
        return [q.p for q in t if q.art in ("dom", "iris")], [q.p for q in t if q.art in ("mal", "irisherz")]
    if m == 6:
        t = pfingstrose(x, y, k * .98, seed=4)
        return [q.p for q in t if q.art == "rose0"], [q.p for q in t if q.art in ("rose1", "rose2", "rose3")]
    if m == 7:
        return [feder(x + k * .06 * math.cos(math.radians(w)), y + k * .06 * math.sin(math.radians(w)), w, k * .94, k * .66, 0, .80) for w in (-90, 30, 150)], []
    if m == 8:
        return [kreis(x, y, k * .84, 50)], [kreis(x + k * .26, y - k * .16, k * .66, 50)]
    if m == 9:
        return [rund(x + k * .12 * math.cos(w), y + k * .12 * math.sin(w), math.degrees(w), k * .84, k * .34, grund=.35) for w in np.arange(12) * math.tau / 12] + [kreis(x, y, k * .14, 20)], []
    if m == 10:
        return [q.p for q in ahornblatt(x, y + k * .16, k * .98) if q.art == "ahorn"], []
    if m == 11:
        return [feder(x + u * k, y - k * .82 + abs(u) * k * .2, 90 + u * 14, k * (1.55 - abs(u) * .5), k * .20) for u in (-.56, -.28, 0, .28, .56)], []
    out = [q.p for w in (90, 205, -25) for q in paulownienblatt(x, y + k * .06, k * (.62 if w == 90 else .56), w) if q.art == "blatt"]
    return out + [kreis(x + dx * k, y - k * (.30 + i * .19) - (0 if dx else k * .10), k * .085, 14) for dx in (-.42, 0, .42) for i in range(3 if dx else 4)], []


@teil
def tuch(s, m):
    """Oben quer das kurze Tuch mit dem Wappen des Monats"""
    d, c = .05, TUCH[m]
    b = Bogen(d, 0, 0, W, 260)
    x = np.linspace(-10, W + 10, 400)
    falte = 7 * np.sin(x / 27) + 4 * np.sin(x / 11.3 + 1)
    unten = 158 + 30 * np.abs(np.sin((x - 30) / 292 * math.pi)) ** 1.6 + falte * .7
    p = np.concatenate([[(-10, 0)], np.stack([x, unten], 1)[::1], [(W + 10, 0)]])
    b.fl(p, [ton(c, "#000000", .16), ton(c, "#ffffff", .12), ton(c, "#000000", .22)])
    with b.nur(p):
        dunkel = ton(c, "#000000", .55)
        for i, u in enumerate(np.arange(8, W, 42)):  # Falten
            b.fl([(u - 10, 0), (u + 8, 0), (u + 16, 240), (u - 16, 240)], [(0, dunkel, 0), (.5, dunkel, .42), (1, dunkel, 0)], ri=0)
        for u in (176, 488, 800):
            y = 108
            b.fl(kreis(u, y, 45, 60), PAPIER)
            zeichen, aus = wappen(m, u, y, 45)
            with b.nur(kreis(u, y, 45, 60)):
                for q in zeichen:
                    b.fl(q, ton(c, "#000000", .12), linie=PAPIER, b=1.6)
                for q in aus:
                    b.fl(q, PAPIER, linie=ton(c, "#000000", .12), b=1.2)
        b.lin(np.stack([x, unten - 13], 1), 3, "#d9b25f", .95, False)
        b.lin(np.stack([x, unten - 21], 1), 1.4, "#d9b25f", .8, False)
    b.lin(np.stack([x, unten], 1), 4.6, TUSCHE, 1, False)
    b.saum(4, PAPIER)
    b.korn(1, 7)
    s.dazu(b, dick=.006, fein=.85)


@teil
def boden_(s, art):
    """Der Bühnenboden: Bretter aus Hinoki, darüber je nach Stück ein Tuch: Wasser, Schnee, Wiese"""
    b = Bogen(0, 0, 0, 900, 900)
    r = np.random.default_rng(5)
    g = (UNTEN + UNTEN - STEIL) / 2
    platz = ([0, g, -TIEFE / 2], [BREIT * 2, 0, 0], [0, STEIL, TIEFE])
    if art == "holz":
        for i in range(9):
            f = ton("#d9ab6d", "#c08a4e", r.uniform(0, 1))
            b.fl([(i * 100, 0), (i * 100 + 100, 0), (i * 100 + 100, 900), (i * 100, 900)], f)
            for j in range(7):
                x = i * 100 + r.uniform(8, 92)
                y = np.linspace(0, 900, 60)
                b.lin(np.stack([x + 6 * np.sin(y / 170 + r.uniform(0, 6)), y], 1), r.uniform(1, 2.4), "#8a5a30", .34, False)
            b.lin([(i * 100, 0), (i * 100, 900)], 4.5, "#3b2415", .9, False)
            y = r.uniform(200, 800)
            b.lin([(i * 100, y), (i * 100 + 100, y)], 3.5, "#3b2415", .85, False)
    else:
        c, l = {"wasser": (["#1f4f86", "#4d8fb4", "#9cc4c8"], "#eaf3ee"), "nacht": (["#16284e", "#27406f", "#4a6690"], "#b9c8dc"), "schnee": (["#ffffff", "#eef0ee", "#d5dfe6"], "#a9bccb"), "wiese": (["#4c7a45", "#7da05a", "#b4bf77"], "#2f5a3a"), "herbst": (["#8d6a2e", "#c09a4a", "#dcc079"], "#6b4a20"), "acker": (["#5a4a3a", "#84705a", "#a8967a"], "#3d3026")}[art]
        b.fl([(0, 0), (900, 0), (900, 900), (0, 900)], c[::-1])
        x = np.linspace(0, 900, 160)
        for i in range(15 if art in ("wasser", "nacht") else 9):  # je weiter vorn, desto weiter auseinander
            y = 900 * ((i + .5) / 15) ** 1.0 if art in ("wasser", "nacht") else 900 * (i + .5) / 9
            if art in ("wasser", "nacht"):
                w = 13 * np.sin(x / 46 + i * 1.9) + 7 * np.sin(x / 21 + i)
                b.lin(np.stack([x, y + w], 1), 5, l, .75, False)
                b.lin(np.stack([x, y + w + 9], 1), 2.4, TUSCHE, .42, False)
            else:
                w = 20 * np.sin(x / 150 + i * 1.7)
                b.lin(np.stack([x, y + w], 1), 3, l, .5, False)
        if art in ("wiese", "herbst"):
            for _ in range(170):
                u, v = r.uniform(0, 900), r.uniform(20, 900)
                for w in (-24, 0, 24):
                    b.zug([(u, v), (u + w * .35, v - 15), (u + w * .8, v - 27)], [4, 3, 1], l, .75, n=4)
    b.korn(1, 80)
    s.dazu(b, platz, art=1, wirft=0, fein=.75)


@teil
def waende(s, *farben):
    """Seitenwände in den Farben des Prospekts, so läuft der Himmel um die Ecke, und die Decke mit ihren Balken"""
    b = Bogen(0, 0, 0, 900, 1500)
    b.fl([(0, 0), (900, 0), (900, 1500), (0, 1500)], list(farben))
    for i in range(1, 6):
        b.lin([(i * 150, 0), (i * 150, 1500)], 5, TUSCHE, .55, False)
        b.lin([(i * 150 + 5, 0), (i * 150 + 5, 1500)], 2, "#ffffff", .16, False)
    b.korn(1.2, 81, .6)
    h = UNTEN * 2
    n = s.dazu(b, ([-BREIT, 0, -TIEFE / 2], [0, 0, -TIEFE], [0, h, 0]), art=1, wirft=0, fein=.45)
    s.dazu(None, ([BREIT, 0, -TIEFE / 2], [0, 0, TIEFE], [0, h, 0]), art=1, wirft=0, bild=n)


@teil
def decke(s):
    b = Bogen(0, 0, 0, 900, 900)
    b.fl([(0, 0), (900, 0), (900, 900), (0, 900)], "#2a2026")
    for i in range(6):
        b.fl([(0, i * 150 + 30), (900, i * 150 + 30), (900, i * 150 + 74), (0, i * 150 + 74)], ["#6b4a36", "#3f2a22"], linie=TUSCHE, b=4)
    b.korn(1, 82)
    s.dazu(b, ([0, -UNTEN, -TIEFE / 2], [BREIT * 2, 0, 0], [0, 0, -TIEFE]), art=1, wirft=0, fein=.4)


def himmel(d=TIEFE):
    """Leerer Prospekt, etwas größer als die Rückwand"""
    w, o, u = wand(d) + 3, H / 2 - UNTEN * W / weit(d), boden(d)
    return Bogen(d, W / 2 - w, o, W / 2 + w, u + 4)


def haus(m, art, *farben):
    return [boden_(art), waende(*farben), decke()]


TANZAKU = {"rot": ("#e2442f", "#b8231f", "#f0705a"), "blau": ("#3a5fb0", "#22367e", "#6f92d6")}


@teil
def streifen_(s, farbe, gedicht, x, y=770, h=860, b_=214, dreh=4, d=.27):
    """Gedichtstreifen, der an einer Kordel vom Schnürboden hängt und sich sacht dreht. In den ersten drei Monaten mit Gedicht, sonst mit Muster"""
    hell, dunkel, muster = TANZAKU[farbe]
    b = Bogen(d, x - b_ * .9, 60, x + b_ * .9, y + h / 2 + 60)
    p = streifen(x, y, h, b_, dreh, .035)
    co, si = math.cos(math.radians(dreh)), math.sin(math.radians(dreh))
    kopf = np.array([x + math.sin(math.radians(dreh)) * h / 2, y - h / 2 * co])
    b.lin([(kopf[0], 40), kopf + [0, 26]], 7, TUSCHE, 1, False)
    b.lin([(kopf[0], 40), kopf + [0, 26]], 3.4, "#e7c678", 1, False)
    b.fl(p, [ton(hell, "#ffffff", .06), hell, dunkel], ri=80)
    with b.nur(p):
        if gedicht:
            r = np.random.default_rng(3)
            for _ in range(130):  # Goldflocken, oben und unten dichter
                v = r.beta(.55, .55) * h - h / 2
                q = np.array([x, y]) + [r.uniform(-b_ / 2, b_ / 2) - v * si, v]
                g = r.uniform(3, 9)
                b.fl(drehe(np.array([(-g, -g * .6), (g * .8, -g), (g, g * .7), (-g * .7, g)]), r.uniform(0, 90)) + q, "#f0cb6a", .95)
        elif farbe == "rot":  # Hanfblatt
            e = 62
            for j in range(-1, int(h / e / .866) + 2):
                for i in range(-3, 4):
                    m = np.array([x + (i + .5 * (j % 2)) * e, y - h / 2 + j * e * .866])
                    for w in range(0, 360, 60):
                        z = m + e * np.array([math.cos(math.radians(w)), math.sin(math.radians(w))])
                        z2 = m + e / math.sqrt(3) * np.array([math.cos(math.radians(w + 30)), math.sin(math.radians(w + 30))])
                        b.lin([m, z], 2.2, muster, .9, False)
                        b.lin([m, z2], 2.2, muster, .9, False)
        else:  # Wellen (seigaiha)
            e = 40
            for j in range(int(h / e * 2) + 3):
                for i in range(-4, 5):
                    m = np.array([x + (i + .5 * (j % 2)) * e * 2, y - h / 2 + j * e * .52])
                    b.fl(kreis(*m, e, 40), dunkel)
                    for k in (1, .72, .44):
                        b.lin(kreis(*m, e * k, 40), 2.6, muster, 1, zu=True)
        for q, c, w in ((13, "#f0d083", 4.5), (21, "#f0d083", 1.6)):
            k = np.asarray(p)
            m = k.mean(0)
            n = len(k) // 2
            l, r_ = k[:n], k[n:][::-1]
            u = (r_ - l) / np.linalg.norm(r_ - l, axis=1)[:, None]
            i0, i1 = 1, n - 2
            innen = np.concatenate([(l + u * q)[i0:i1 + 1], (r_ - u * q)[i0:i1 + 1][::-1]])
            b.lin(innen, w, c, .95, zu=True)
    if gedicht:
        b.farbe(TUSCHE)
        for t in schrift(gedicht, x, y + 6, h * .80, b_ * .74, dreh * .7):
            b.fl(t.p, TUSCHE)
    b.lin(p, 5, TUSCHE, zu=True)
    # Schleife aus Goldkordel
    for v in (-1, 1):
        o = kopf + [0, 24]
        c = spline([o, o + [v * 40, -34], o + [v * 74, -14], o + [v * 48, 16], o], 12)
        b.lin(c, 11, TUSCHE, 1, False)
        b.lin(c, 6, "#edcb78", 1, False)
        c = spline([o, o + [v * 22, 34], o + [v * 40, 84]], 10)
        b.lin(c, 11, TUSCHE, 1, False)
        b.lin(c, 6, "#edcb78", 1, False)
    b.fl(kreis(*(kopf + [0, 24]), 11, 20), "#edcb78", linie=TUSCHE, b=3)
    b.saum(5, PAPIER)
    b.korn(.9, 23)
    m = [(x - W / 2) * weit(d) / W, 0, -d]
    s.dazu(b, dick=.006, gelenk=(m, (0, 1, 0), 7, .9))


# ---------------------------------------------------------------- 1 Januar: Kiefer
@teil
def zweige1(s):
    b = Bogen(.17, 380, 40, W / 2 + wand(.17), 640)  # an den Wänden endet jede Kulisse
    for i, (x, l, w) in enumerate(((560, 170, 74), (690, 250, 92), (838, 360, 110), (1000, 300, 104))):
        c = [(x + 26, 40), (x + 14, 40 + l * .4), (x, 40 + l * .75), (x - 6, 40 + l)]
        b.fl(rohr(c, [13, 11, 9, 6], 12, rund=True), ["#8a5a3a", "#5a3829"], linie=TUSCHE, b=3.6)
        for k, (u, v) in enumerate(((.42, -1), (.62, 1), (.82, -1), (1.02, .1))):
            if l < 200 and k == 0:
                continue
            nadelkissen(b, x + 10 + v * w * .52, 52 + l * u, w * (.72 if k < 3 else .8), w * .40, i * 7 + k)
    b.saum(6, PAPIER)
    b.korn(1.1, 12)
    s.dazu(b, dick=.007)


@teil
def stein1(s):
    """Junge Kiefern und ein Stein am Bühnenrand"""
    d = .22
    g = boden(d)
    b = Bogen(d, 500, g - 320, W / 2 + wand(d), g)
    fels = zittern(spline([(690, g), (716, g - 70), (778, g - 122), (842, g - 104), (900, g - 150), (970, g - 128), (1040, g - 60), (1060, g)], 16), 3, 2)
    fels = np.concatenate([fels, [(1060, g + 30), (690, g + 30)]])
    b.fl(fels, ["#a9adb4", "#6f7887", "#434b5c"])
    with b.nur(fels):
        for q in (((778, g - 122), (770, g - 70), (800, g - 30), (790, g)), ((900, g - 150), (884, g - 90), (916, g - 48), (900, g)), ((842, g - 104), (850, g - 60), (838, g - 34))):
            b.zug(q, [6, 5, 3, 1.5], TUSCHE, .85)
        for i in range(16):
            x = 706 + i * 21
            b.zug([(x, g - 26 - 16 * math.sin(i)), (x + 14, g - 8)], [2.4, 1], TUSCHE, .5)
        for x, y, w_ in ((764, g - 112, 40), (896, g - 140, 52), (960, g - 120, 38)):  # Moos
            b.fl(kreis(x, y, w_, 40, .42), ["#87a65a", "#4e7446"], .95)
    b.lin(fels, 4.8, TUSCHE, zu=True)
    for i, (x, y, w_, h_) in enumerate(((742, g - 22, 74, 40), (646, g - 14, 52, 30), (850, g - 30, 60, 34))):
        nadelkissen(b, x, y, w_, h_, 40 + i, ("#7fae62", "#3f7850", "#1d463a"))
    b.saum(6, PAPIER)
    b.korn(1.1, 14)
    s.dazu(b, dick=.007)


@teil
def kranich1(s):
    d = .42
    g = boden(d)
    teile = setze(kranich(), 505, g + 4, .80, 0, False, um=(560, 1405))
    fluegel = [t for t in teile if t.art in ("deck0", "deck1", "schweif")]
    rest = [t for t in teile if t.art not in ("deck0", "deck1", "schweif")]
    b = Bogen(d - .035, 330, 740, 830, 1290)
    drucke(b, fluegel, dict(auge="#f7e9b8"), 4.6)
    b.saum(5, PAPIER)
    b.korn(.9, 22)
    s.dazu(b, dick=.006)
    b = Bogen(d, 150, 460, 790, g + 24)
    drucke(b, rest, dict(auge="#f7e9b8"), 4.6)
    r = next(t for t in rest if t.art == "rumpf")
    with b.nur(r.p):  # Schuppen auf der Brust
        for j in range(9):
            for i in range(9):
                a = np.linspace(.35, math.pi - .35, 8)
                x, y = 330 + i * 27 + (j % 2) * 13, 900 + j * 24
                b.lin(np.stack([x + 12 * np.cos(a), y + 9 * np.sin(a)], 1), 1.5, TUSCHE, .42, False)
    b.saum(6, PAPIER)
    b.korn(.9, 21)
    s.dazu(b, dick=.008)


@teil
def kiefer1(s):
    d = .60
    g = boden(d)
    b = Bogen(d, 420, 300, W / 2 + wand(d), g + 12)
    geaest(b, [([(782, g + 4), (764, g - 150), (806, g - 330), (752, g - 520), (796, g - 690), (760, g - 800)], [92, 78, 68, 56, 42, 24]), ([(790, g - 350), (850, g - 420), (930, g - 430)], [40, 30, 20]), ([(758, g - 520), (690, g - 600), (620, g - 590)], [38, 28, 16])])
    for i, (x, y, w, h) in enumerate(((880, g - 470, 112, 60), (790, g - 545, 86, 46), (614, g - 612, 116, 60), (836, g - 690, 118, 62), (702, g - 756, 108, 58), (776, g - 862, 104, 60))):
        nadelkissen(b, x, y, w, h, i)
    b.saum(6, PAPIER)
    b.korn(1.1, 32, .7)
    s.dazu(b, dick=.009)


def welle(b, y, l, h, ph, seed, farben):
    """Wellenbrett: spitze Kämme, die nach links überkippen, darunter gleichlaufende Linien"""
    x0, y0, x1, y1 = b.kasten
    t = np.linspace(-2, (x1 - x0) / l + 2, 900) * math.tau + ph
    f = 1 + .22 * np.sin(t / math.tau * 2.1 + seed)
    kamm = (.5 + .5 * np.cos(t))
    x = x0 + (t - ph) / math.tau * l - .10 * l * np.sin(t) - .34 * l * kamm ** 3  # die Spitze hängt nach links über
    o = y - h * f * kamm ** 1.15 + h * .16 * kamm ** 9
    k = np.stack([x, o], 1)
    unten = [(x1 + 400, y1 + 20), (x0 - 400, y1 + 20)]
    p = np.concatenate([k, unten])
    b.fl(p, "#fbf5e4")
    with b.nur(p):
        for i, (dy, c) in enumerate(zip((12, 25, 40, 60, 86), farben)):  # nach unten hin läuft die Welle flach aus
            v = 1 - .17 * i
            z = np.stack([x + (x0 + (t - ph) / math.tau * l - x) * (i * .16) + 4 + i * 5, y + dy + (o - y) * v], 1)
            b.fl(np.concatenate([z, unten]), c)
            b.lin(z, 3.4 - i * .35, TUSCHE, .85, False)
    b.lin(k, 4.6, TUSCHE, 1, False)
    r = np.random.default_rng(seed)
    for i in range(int((x1 - x0) / l) + 3):  # Gischt
        j = np.argmin(np.abs(t - ph - math.tau * i))
        for _ in range(5):
            q = k[j] + [r.uniform(-40, -6), r.uniform(-20, 16)]
            b.fl(kreis(*q, r.uniform(2.5, 5.5), 18), "#fbf5e4", linie=TUSCHE, b=1.8)


@teil
def wellen(s):
    satz = (("#a9cbd0", "#6fa3b8", "#3f7ba0", "#275a87", "#1c4068"), ("#bcd6d4", "#8db9c4", "#5b93b0", "#386f98", "#28527d"), ("#cfe0d8", "#a9cbce", "#7fadc0", "#578ba9", "#3f7096"))
    for i, (d, l, h, ph) in enumerate(((.68, 232, 92, .6), (.755, 190, 74, 2.9), (.83, 154, 58, 5.0))):
        g, w = boden(d), wand(d)
        b = Bogen(d, W / 2 - w, g - 270 + i * 8, W / 2 + w, g)
        welle(b, g - 118 - i * 10, l, h, ph, i + 1, satz[i])
        b.korn(1.1, 50 + i, .8)
        s.dazu(b, dick=.007)


@teil
def nebel1(s):
    d = .79  # Nebelbänder vor der Sonne
    b = Bogen(d, W / 2 - wand(d), 380, W / 2 + wand(d), 780)
    for x0, x1, y, h in ((60, 520, 600, 44), (60, 640, 655, 40), (420, 900, 470, 36), (520, 1000, 430, 30)):
        p = np.concatenate([[(x0, y - h / 2)], [(x1 - h / 2, y - h / 2)], drehe(np.stack([h / 2 * np.cos(a := np.linspace(-math.pi / 2, math.pi / 2, 20)), h / 2 * np.sin(a)], 1), 0) + [x1 - h / 2, y], [(x0 + h / 2, y + h / 2)], np.stack([h / 2 * np.cos(a := np.linspace(math.pi / 2, math.pi * 1.5, 20)), h / 2 * np.sin(a)], 1) + [x0 + h / 2, y]])
        b.fl(p, ["#fbeed2", "#f3d9b6"], linie=TUSCHE, b=3.6)
    b.saum(3, PAPIER)
    b.korn(1, 63)
    s.dazu(b, dick=.005)


@teil
def sonne1(s):
    d = .87
    b = Bogen(d, 120, 230, 700, 810)
    k = kreis(410, 520, 222, 200)
    b.fl(k, ["#d2301f", "#e0432b", "#ee7350"])
    b.lin(k, 4.4, TUSCHE, zu=True)
    b.saum(6, PAPIER)
    b.korn(1.2, 61, .8)
    s.dazu(b, dick=.006)


@teil
def prospekt1(s):
    d = TIEFE
    w, o, u = wand(d) + 3, H / 2 - UNTEN * W / weit(d), boden(d)
    b = Bogen(d, W / 2 - w, o, W / 2 + w, u + 4)
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#173a66"), (.20, "#2d5f8f"), (.34, "#8fb6bf"), (.50, "#f0e2bd"), (.62, "#f3c793"), (.72, "#ea9f74"), (1, "#ea9f74")])
    f = np.concatenate([spline([(200, 1130), (420, 1000), (545, 890), (628, 800), (660, 786), (690, 792), (716, 786), (748, 802), (820, 890), (930, 990), (1100, 1110)], 24), [(1100, 1300), (200, 1300)]])
    b.fl(f, ["#3b5f86", "#5c86a0", "#a7bcae", "#e9cfa6"])
    with b.nur(f):
        z = zittern([(480, 700), (900, 700), (900, 962), (846, 918), (838, 950), (806, 896), (790, 958), (764, 900), (744, 930), (726, 884), (704, 972), (684, 898), (664, 934), (648, 890), (622, 962), (606, 912), (584, 938), (566, 902), (480, 962)], 5, .6)
        b.fl(z, "#fdf8ea", linie=TUSCHE, b=2.6)
        for q in (((676, 800), (668, 850), (676, 880)), ((706, 800), (716, 846), (712, 872)), ((640, 812), (622, 850), (612, 880)), ((736, 812), (758, 850), (764, 876))):
            b.zug(q, [1, 3, 1], "#8ea7b8", .9)
    b.lin(f, 4, TUSCHE, zu=True)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0)


@teil
def torii1(s):
    """Das Tor im Meer, davor kleine Wellen"""
    d = .72
    g = boden(d) - 60
    b = quer(d, 560, g + 60)
    x, h, w = 400, 470, 168
    rot, sch = ["#e8573a", "#b52f22"], ["#3c3a45", "#201e26"]
    for v in (-1, 1):
        b.fl([(x + v * w * .86 - 17, g - h * .62), (x + v * w * .86 + 17, g - h * .62), (x + v * (w * .92) + 16, g + 40), (x + v * (w * .92) - 16, g + 40)], rot, ri=0, linie=TUSCHE, b=3.4)
        b.fl([(x + v * w - 26, g - h * .34), (x + v * w * .78, g - h * .34), (x + v * w * .78, g - h * .30), (x + v * w - 26, g - h * .30)], rot, linie=TUSCHE, b=2.6)
        q = x + v * (w + 34)
        b.fl([(q - 10, g - h * .36), (q + 10, g - h * .36), (q + 11, g + 40), (q - 11, g + 40)], rot, ri=0, linie=TUSCHE, b=3)
        b.fl([(q - 17, g - h * .375), (q + 17, g - h * .375), (q + 14, g - h * .35), (q - 14, g - h * .35)], sch, linie=TUSCHE, b=2.4)
        b.fl([(x + v * (w + 2) - 15, g + 4), (x + v * (w + 34) + 15, g + 4), (x + v * (w + 34) + 15, g + 16), (x + v * (w + 2) - 15, g + 16)], rot, linie=TUSCHE, b=2.4)
    b.fl([(x - w * 1.05, g - h * .56), (x + w * 1.05, g - h * .56), (x + w * 1.05, g - h * .50), (x - w * 1.05, g - h * .50)], rot, linie=TUSCHE, b=3)
    b.fl([(x - 20, g - h * .64), (x + 20, g - h * .64), (x + 20, g - h * .55), (x - 20, g - h * .55)], ["#2f4f86", "#22386a"], linie="#e0b85e", b=4)
    a = np.linspace(-1, 1, 40)
    for dy, dick, ww, f in ((-.655, 26, 1.22, rot), (-.715, 24, 1.34, sch)):
        o = g + h * dy - 22 * np.abs(a) ** 2.4
        b.fl(np.concatenate([np.stack([x + a * w * ww, o], 1), np.stack([x + a * w * (ww - .03), o + dick], 1)[::-1]]), f, linie=TUSCHE, b=3.2)
    b.saum(5, PAPIER)
    b.korn(1, 36)
    s.dazu(b, dick=.012)


@teil
def ast1(s):
    """Ein alter Kiefernstamm ganz vorn, der sich über die Karte neigt"""
    d = .34
    g = boden(d)
    b = quer(d, 330, g + 4)
    geaest(b, [([(700, g + 4), (724, g - 170), (640, g - 360), (690, g - 560), (610, g - 740)], [118, 98, 82, 66, 38]), ([(664, g - 420), (560, g - 480), (430, g - 470)], [54, 40, 20]), ([(690, g - 300), (780, g - 370), (850, g - 380)], [46, 34, 20]), ([(672, g - 600), (760, g - 690), (830, g - 720)], [40, 30, 18])])
    for i, (x, y, w, h) in enumerate(((812, g - 420, 120, 66), (420, g - 505, 142, 76), (540, g - 560, 112, 60), (800, g - 750, 128, 70), (640, g - 660, 92, 50), (560, g - 800, 138, 72), (690, g - 868, 116, 62))):
        nadelkissen(b, x, y, w, h, 60 + i)
    b.saum(6, PAPIER)
    b.korn(1.1, 33, .7)
    s.dazu(b, dick=.009)


# ---------------------------------------------------------------- Blütenzweige für alle Monate
def zweigwerk(b, aeste, blueten, blume, knospen=(), linie=3.6, farben=None, dick=(9, 5), fuss=True, holz=HOLZ):
    """Äste [(Punkte, Breiten)], daran Blüten [(x, y, Radius, Drehung, …)] mit kleinen Zweigen; blume(x, y, r, dreh, …) liefert die Formen"""
    zweige = [z for z in (zweig_zu(q[:2], aeste, dick[0], dick[1], .10, 260) for q in [*blueten, *knospen]) if z]
    geaest(b, aeste + zweige, holz, fuss=fuss)
    for x, y, g, w in knospen:
        drucke(b, knospe(x, y, g, w, blume.__name__ if blume.__name__ in ("pflaume", "kirsche") else "pflaume"), farben, linie)
    for q in blueten:
        drucke(b, blume(*q), farben, linie)


def pflaume(x, y, r, dreh=0, sicht=None):
    return pflaumenbluete(x, y, r, dreh, sicht)


def kirsche(x, y, r, dreh=0, sicht=None):
    return kirschbluete(x, y, r, dreh, sicht)


WEISS = {"pflaume": ("#ffffff", "#f3dcd2"), "faden": "#d8a03c", "staub": "#e0a030", "kern": "#9fb060"}


def vorhangzweige(b, blume, stangen, r, seed, farben=None, dicht=1., hell=None, oben=40):
    """Hängende Zweige (tsurieda): Ruten von der Decke, dicht mit Blüten besetzt; hell: jede wievielte Rute die zweite Farbe trägt"""
    z = np.random.default_rng(seed)
    for i, (x, l) in enumerate(stangen):
        c = spline([(x + z.uniform(-14, 14), oben), (x + z.uniform(-12, 12), oben + l * .5), (x + z.uniform(-10, 10), oben + l)], 20)
        b.fl(rohr(c[::6], [9, 7, 6, 4][:len(c[::6])] + [4] * max(0, len(c[::6]) - 4), 8, rund=True), ["#8f5f40", "#5a3829"], linie=TUSCHE, b=2.8)
        f = hell if hell and i % 3 == 1 else farben
        n = max(2, int(l * dicht / (r * 1.05)))
        for j in range(n):
            u = (j + .55) / n
            q = c[min(int(u * len(c)), len(c) - 1)] + [(-1) ** (i + j) * r * z.uniform(.35, .85), 0]
            g = r * z.uniform(.72, 1.05) * (1 - .22 * u)
            if j == n - 1 or z.random() < .16:
                drucke(b, knospe(*(c[min(int(u * len(c)) + 3, len(c) - 1)]), g * .42, 80 + z.uniform(-30, 30), blume.__name__), f, 3.2)
            else:
                drucke(b, blume(*q, g, z.uniform(0, 72)), f, 3.4)


REIHE1 = lambda x0, x1, n, l0, l1, seed: [(x, l0 + (l1 - l0) * ((i * 7 + seed * 3) % 5) / 4 + 30 * (x / W)) for i, x in enumerate(np.linspace(x0, x1, n))]


# ---------------------------------------------------------------- 2 Februar: Pflaume
@teil
def zweige2(s, reihe):
    d = (.14, .27)[reihe]
    b = quer(d, 40, 560)
    if reihe == 0:
        vorhangzweige(b, pflaume, [(214, 170), (330, 230), (446, 190), (566, 250), (690, 220), (806, 330), (902, 290)], 44, 5, hell=WEISS)
    else:
        vorhangzweige(b, pflaume, [(268, 250), (386, 300), (506, 270), (628, 330), (748, 390), (850, 360)], 34, 8, hell=WEISS)
    b.saum(5, PAPIER)
    b.korn(1, 101)
    s.dazu(b, dick=.006)


def schneekappe(b, p, w, seed=0):
    """Schnee auf einem Ast: folgt der Oberseite"""
    c = spline(p, 20)
    r = np.random.default_rng(seed)
    k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w)
    u = np.linspace(0, 1, len(c))
    d = 13 * np.sin(np.pi * u) ** .5 * (1 + .35 * np.sin(u * 17 + seed))
    o = c - np.stack([0 * k, k * .5 + d], 1)
    v = c - np.stack([0 * k, k * .5 - 5 - 6 * np.abs(np.sin(u * 13 + seed))], 1)
    b.fl(np.concatenate([o, v[::-1]]), ["#ffffff", "#dfe8ee"], linie=TUSCHE, b=2.6)


@teil
def prospekt2(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#2f5a74"), (.22, "#6f9aa4"), (.38, "#cfd9c8"), (.52, "#f6dcc0"), (.62, "#f2b9a0"), (.74, "#e8a08c"), (1, "#e8a08c")])
    for i, (p, c) in enumerate((([(140, 960), (260, 860), (350, 905), (470, 800), (590, 890), (690, 830), (850, 940)], ["#a9b9c6", "#d9c4bd"]), ([(140, 1040), (240, 985), (380, 1010), (520, 950), (660, 1000), (850, 965)], ["#e6ecec", "#f4e6da"]))):
        k = np.concatenate([zittern(spline(p, 22), i, 1.4), [(860, 1300), (130, 1300)]])
        b.fl(k, c, linie=TUSCHE, b=3)
    r = np.random.default_rng(4)
    for i in range(46):  # ein Pflaumenhain im Tal
        x, y = r.uniform(150, 830), 1060 + r.uniform(-16, 26)
        b.fl(kreis(x, y, r.uniform(15, 27), 18, .8), "#e79a94" if i % 3 else "#fbeee6", linie=TUSCHE, b=1.6)
    b.fl(np.concatenate([spline([(130, 1110), (300, 1086), (480, 1110), (680, 1080), (860, 1104)], 20), [(860, 1300), (130, 1300)]]), ["#ffffff", "#dbe4ea"], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def huegel2(s):
    """Verschneite Hügel mit Bauernhaus und Pflaumenbäumen"""
    for i, (d, y, h) in enumerate(((.60, 160, 46), (.77, 200, 40))):
        g = boden(d)
        b = quer(d, g - 460)
        x = np.linspace(100, 900, 120)
        o = g - y + 40 + h * np.sin(x / (170 - 40 * i) + i * 2.4) + 14 * np.sin(x / 60)
        if i:
            for x0, k in ((300, 1.0),):  # Bauernhaus
                y0 = float(np.interp(x0, x, o)) + 16
                b.fl([(x0 - 62 * k, y0 - 66 * k), (x0 + 62 * k, y0 - 66 * k), (x0 + 62 * k, y0), (x0 - 62 * k, y0)], ["#c9a572", "#9c7a50"], linie=TUSCHE, b=3)
                for v in (-40, -8, 24):
                    b.fl([(x0 + v * k, y0 - 50 * k), (x0 + (v + 22) * k, y0 - 50 * k), (x0 + (v + 22) * k, y0 - 12 * k), (x0 + v * k, y0 - 12 * k)], "#f8d98a", linie=TUSCHE, b=2.2)
                b.fl([(x0 - 100 * k, y0 - 58 * k), (x0 - 44 * k, y0 - 146 * k), (x0 + 44 * k, y0 - 146 * k), (x0 + 100 * k, y0 - 58 * k)], ["#ffffff", "#dce5ea"], linie=TUSCHE, b=3.4)
                b.lin([(x0 - 96 * k, y0 - 58 * k), (x0 + 96 * k, y0 - 58 * k)], 9, "#8a6a48", 1, False)
        for x0, k in (((250, .8), (520, .9), (600, .7)) if i else ((740, 1.0), (330, .8))):
            y0 = float(np.interp(x0, x, o)) + 12
            b.fl(rohr([(x0, y0), (x0 + 8, y0 - 60 * k), (x0 - 6, y0 - 110 * k)], [15 * k, 11 * k, 6 * k], 8), ["#7a4c31", "#4d2f25"], linie=TUSCHE, b=2.6)
            r = np.random.default_rng(int(x0))
            for _ in range(16):
                b.fl(kreis(x0 + r.normal() * 44 * k, y0 - 118 * k + r.normal() * 26 * k, r.uniform(13, 22) * k, 16), "#e4655a" if r.random() < .7 else "#fdf0ea", linie=TUSCHE, b=2)
        b.fl(np.concatenate([np.stack([x, zittern(np.stack([x, o], 1), i, 1)[:, 1]], 1), [(960, g + 30), (40, g + 30)]]), ["#ffffff", "#eef2f3", "#cddae3"], linie=TUSCHE, b=4)
        for j in range(5):
            u = 180 + j * 150 + i * 60
            b.zug([(u, g - 50 - 22 * (j % 2)), (u + 50, g - 62 - 22 * (j % 2)), (u + 110, g - 50 - 22 * (j % 2))], [1, 4, 1], "#9fb6c6", .9)
        b.saum(5, PAPIER)
        b.korn(1.1, 111 + i, .6)
        s.dazu(b, dick=.007)


@teil
def baum2(s):
    """Alter Pflaumenbaum rechts, mit Schnee auf den Ästen"""
    d = .50
    g = boden(d)
    b = quer(d, 330, g + 6)
    aeste = [([(770, g + 6), (742, g - 150), (800, g - 290), (736, g - 440), (790, g - 640), (770, g - 800)], [98, 76, 62, 48, 30, 14]), ([(772, g - 330), (690, g - 430), (590, g - 450), (520, g - 540)], [40, 28, 18, 8]), ([(750, g - 470), (690, g - 600), (640, g - 740)], [30, 20, 9]), ([(790, g - 250), (850, g - 350), (850, g - 470)], [32, 22, 10])]
    zweigwerk(b, aeste, [(520, g - 560, 42, 10), (600, g - 480, 46, 40), (668, g - 404, 38, 60), (700, g - 520, 40, 20), (630, g - 650, 42, 5), (640, g - 760, 38, 30), (712, g - 690, 36, 50), (820, g - 640, 46, 12), (774, g - 780, 40, 48), (846, g - 480, 44, 26), (830, g - 330, 40, 70), (860, g - 760, 36, 8)], pflaume, [(556, g - 620, 16, -80), (700, g - 800, 15, -60), (850, g - 560, 15, -100)])
    schneekappe(b, [(772, g - 336), (700, g - 424), (600, g - 446)], [30, 24, 16], 2)
    b.saum(5, PAPIER)
    b.korn(1.1, 121, .6)
    s.dazu(b, dick=.009)


@teil
def vogel2(s):
    """Buschsänger auf einem blühenden Zweig"""
    d = .33
    b = quer(d, 560, 1330)
    ast_ = ([(960, 1150), (800, 1096), (620, 1094), (430, 1072), (250, 1110)], [52, 40, 31, 22, 8])
    zwei = ([(690, 1100), (600, 1190), (500, 1220)], [22, 15, 7])
    drei = ([(840, 1108), (860, 1010), (820, 910)], [22, 15, 7])
    zweigwerk(b, [ast_, zwei, drei], [(262, 1130, 54, 10), (356, 1040, 46, 40), (484, 1240, 56, 24), (586, 1200, 46, 60), (822, 900, 52, 15), (872, 1000, 46, 44), (760, 1180, 52, 30)], pflaume, [(214, 1080, 19, 200), (420, 1180, 18, 120), (780, 850, 18, -90), (660, 1236, 18, 90)], dick=(11, 7), fuss=False)
    vogel = setze(haltungen.grasmuecke("singt"), 560, 1086, 1.08, 4, True, um=(290, 424))
    gruen = {"koerper": ("#a3b75c", "#6d8a3e"), "bauch": ("#fbf2d6", "#e9d9a8"), "schwinge": ("#7f9a4a", "#4d6a34"), "deck0": ("#a9bc66", "#7a9446"), "deck1": ("#bfcd80", "#8fa556"), "schwanz": ("#7f9a4a", "#4d6a34"), "braue": "#fbf2d6", "schnabel": ("#c79a4a", "#8a6428"), "bein": ("#8a5a3a", "#5a3a28")}
    drucke(b, vogel, gruen, 4.6)
    b.saum(6, PAPIER)
    b.korn(1, 131)
    s.dazu(b, dick=.009)


@teil
def stamm2(s):
    """Ein knorriger alter Stamm quer durchs Bild, wie im berühmten Pflaumengarten von Kameido"""
    d = .33
    g = boden(d)
    b = quer(d, 380, g + 6)
    aeste = [([(560, g + 6), (590, g - 190), (500, g - 380), (580, g - 560), (720, g - 660), (900, g - 680)], [130, 104, 88, 74, 56, 40]), ([(520, g - 330), (420, g - 450), (300, g - 480), (210, g - 600)], [50, 34, 22, 9]), ([(560, g - 540), (500, g - 690), (520, g - 850)], [36, 24, 10]), ([(700, g - 650), (720, g - 520), (800, g - 420)], [34, 22, 9]), ([(760, g - 670), (790, g - 800), (760, g - 920)], [30, 20, 9])]
    zweigwerk(b, aeste, [(214, g - 630, 56, 10), (300, g - 520, 62, 34), (400, g - 420, 54, 60), (330, g - 640, 48, 14), (512, g - 870, 58, 24), (470, g - 740, 56, 50), (590, g - 760, 50, 8), (806, g - 400, 62, 30), (716, g - 470, 54, 4), (868, g - 520, 52, 48), (764, g - 940, 56, 16), (842, g - 830, 54, 40), (690, g - 820, 48, 60), (410, g - 270, 52, 22)], pflaume, [(250, g - 560, 20, 160), (440, g - 850, 20, -120), (850, g - 930, 19, -50), (740, g - 380, 19, 90), (360, g - 330, 18, 150)], dick=(11, 7))
    b.saum(6, PAPIER)
    b.korn(1.1, 141, .6)
    s.dazu(b, dick=.010)


@teil
def zaun2(s):
    """Niedriger Bambuszaun am Bühnenrand, mit Schnee darauf, davor blühende Zweige"""
    d = .24
    g = boden(d)
    b = quer(d, g - 420, g + 4, x0=170)
    bambus = ["#d9c77c", "#a9a052", "#6f7a3a"]
    for y in (g - 62, g - 196):
        b.fl([(160, y - 11), (940, y - 11), (940, y + 11), (160, y + 11)], bambus, linie=TUSCHE, b=3.6)
    for i, x in enumerate(range(196, 940, 47)):
        o = g - 240 + 10 * math.sin(i * 1.9)
        b.fl([(x - 12, o), (x + 12, o - 5), (x + 12, g + 8), (x - 12, g + 8)], bambus[::1], ri=0, linie=TUSCHE, b=3.6)
        for y in (g - 40, g - 128, g - 216):
            b.lin([(x - 12, y + (i % 3) * 9), (x + 12, y + (i % 3) * 9)], 3, TUSCHE, .8, False)
        b.fl(np.concatenate([kreis(x, o - 4, 17, 24, .7)[12:], [(x + 15, o + 4), (x - 15, o + 4)]]), ["#ffffff", "#dfe8ee"], linie=TUSCHE, b=2.8)
        for y in (g - 62, g - 196):
            b.lin([(x - 9, y - 12), (x + 9, y + 12)], 5, "#3a2a22", 1, False)
            b.lin([(x + 9, y - 12), (x - 9, y + 12)], 5, "#3a2a22", 1, False)
    zweigwerk(b, [([(930, g - 120), (800, g - 250), (660, g - 300), (560, g - 380)], [34, 24, 15, 7]), ([(790, g - 255), (780, g - 340), (720, g - 400)], [16, 11, 6])], [(560, g - 372, 50, 20), (660, g - 262, 54, 44), (752, g - 344, 46, 10), (846, g - 226, 56, 60), (700, g - 180, 44, 30)], pflaume, [(610, g - 330, 17, -80), (876, g - 320, 18, -70)], fuss=False)
    b.saum(5, PAPIER)
    b.korn(1.1, 151)
    s.dazu(b, dick=.008)


# ---------------------------------------------------------------- 3 März: Kirsche
@teil
def zweige3(s, reihe):
    d = (.14, .27)[reihe]
    b = quer(d, 40, 600)
    if reihe == 0:
        vorhangzweige(b, kirsche, [(204, 190), (306, 250), (412, 200), (520, 270), (632, 230), (742, 330), (846, 300), (922, 360)], 48, 15)
    else:
        vorhangzweige(b, kirsche, [(252, 270), (366, 330), (478, 290), (594, 360), (704, 410), (812, 390), (880, 440)], 38, 18, farben={"kirsche": ("#fbd3d6", "#ee98a8")})
    b.saum(5, PAPIER)
    b.korn(1, 201)
    s.dazu(b, dick=.006)


def kirschwolke(b, x, y, w, h, seed, farben=("#fff4f0", "#f7bcc4"), n=None):
    """Blühender Baum aus der Ferne: eine Wolke aus runden Tupfen"""
    r = np.random.default_rng(seed)
    a = np.linspace(0, math.tau, 220, endpoint=False)
    k = max(6, int(w / 16))
    p = np.stack([x + w * (.90 + .10 * np.abs(np.sin(a * k / 2 + seed))) * np.cos(a), y + h * (.86 + .14 * np.abs(np.sin(a * k / 2 + seed))) * np.sin(a) * np.where(np.sin(a) < 0, 1, .62)], 1)
    b.fl(p, list(farben))
    with b.nur(p):
        for _ in range(int(w * h / 190) if n is None else n):
            q = x + r.uniform(-1, 1) * w, y + r.uniform(-1, .7) * h
            b.fl(kreis(*q, r.uniform(4, 8), 10), ("#ffffff", "#f19fae", "#e98a9c")[r.integers(3)], .85)
    b.lin(p, 3, TUSCHE, zu=True)


@teil
def prospekt3(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#1f6f8f"), (.2, "#5fa6b4"), (.36, "#bfdccb"), (.50, "#f7edcf"), (.62, "#fad9c0"), (1, "#f6c3b0")])
    for i, (p, c) in enumerate((([(140, 900), (270, 760), (380, 830), (520, 700), (650, 800), (760, 750), (850, 860)], ["#5b87a0", "#a9c6b8"]), ([(140, 1010), (300, 900), (420, 950), (560, 880), (700, 950), (850, 900)], ["#4d8a72", "#a9c78a"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    r = np.random.default_rng(9)
    for x, y, w in sorted([(r.uniform(150, 830), r.uniform(880, 1080), r.uniform(44, 80)) for _ in range(26)], key=lambda q: q[1]):
        kirschwolke(b, x, y, w, w * .52, int(x))
    b.fl(np.concatenate([spline([(130, 1130), (300, 1100), (480, 1124), (680, 1096), (860, 1120)], 20), [(860, 1300), (130, 1300)]]), ["#a8c474", "#6b9c5a"], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def huegel3(s):
    """Die Hügel von Yoshino voller Kirschbäume"""
    for i, (d, y) in enumerate(((.62, 120), (.78, 170))):
        g = boden(d)
        b = quer(d, g - 430)
        x = np.linspace(100, 900, 120)
        o = g - y + 34 * np.sin(x / (160 - 30 * i) + 1 + i * 2) + 10 * np.sin(x / 50)
        for x0, k in ((290, 1.0), (640, .85), (770, 1.05)) if i else ((230, .8), (560, 1.0), (850, .9)):
            y0 = float(np.interp(x0, x, o)) + 14
            b.fl(rohr([(x0, y0), (x0 + 8, y0 - 70 * k), (x0 - 4, y0 - 120 * k)], [20 * k, 14 * k, 8 * k], 8), ["#7a4c31", "#4d2f25"], linie=TUSCHE, b=2.8)
            kirschwolke(b, x0, y0 - 140 * k, 104 * k, 74 * k, int(x0) + i)
            kirschwolke(b, x0 + 46 * k, y0 - 100 * k, 70 * k, 44 * k, int(x0) + 5)
        b.fl(np.concatenate([zittern(np.stack([x, o], 1), i, 1), [(960, g + 30), (40, g + 30)]]), ["#a9c86e", "#6d9f58", "#3f7850"], linie=TUSCHE, b=4)
        for j in range(26):
            u, v = 120 + j * 31, g - 30 - 44 * ((j * 7) % 5) / 4
            for w in (-10, 0, 10):
                b.zug([(u, v), (u + w * .5, v - 12), (u + w, v - 20)], [3, 2.4, 1], "#2c5a3e", .8, n=4)
        b.saum(5, PAPIER)
        b.korn(1.1, 211 + i, .6)
        s.dazu(b, dick=.007)


@teil
def tuch3(s):
    """Der rot-weiße Vorhang (kōhaku-maku), der bei der Kirschblüte den Platz fürs Fest umgibt, oben ein blauer Streifen mit Blütenwappen"""
    d = .40
    g = boden(d)
    b = quer(d, 760, g + 2, x0=60)
    x0, x1, o = 150, W / 2 + wand(d) + 4, 890
    n = 9
    welle_ = lambda x: 9 * np.sin(x / 31) + 5 * np.sin(x / 13)
    kopf_ = lambda x: o + 34 * np.sin((np.asarray(x) - x0) / (x1 - x0) * math.pi * 2.0 % math.pi)
    for i in range(n):  # Streifen
        a, e = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        t = np.linspace(0, 1, 40)
        y = o + 120 + (g - 26 - o - 120) * t
        l, r = a + 5 * np.sin(t * 6 + i) * t, e + 5 * np.sin(t * 6 + i + 1) * t
        p = np.concatenate([np.stack([l, y], 1), np.stack([r, y], 1)[::-1]])
        f = "#d4322a" if i % 2 == 0 else "#fbf3e2"
        b.fl(p, [ton(f, "#3a1010", .30), f, ton(f, "#ffffff", .16), f, ton(f, "#3a1010", .24)], ri=0)
        b.lin(p, 3.6, TUSCHE, zu=True)
    x = np.linspace(x0, x1, 200)
    band = np.concatenate([np.stack([x, kopf_(x)], 1), np.stack([x, kopf_(x) * .25 + (o + 150) * .75 + 6 * np.sin(x / 40)], 1)[::-1]])
    b.fl(band, ["#3c5fa6", "#233f7e"], linie=TUSCHE, b=4.2)
    with b.nur(band):
        for q in np.arange(x0 + 20, x1, 44):
            b.fl([(q - 9, o - 20), (q + 9, o - 20), (q + 14, o + 200), (q - 14, o + 200)], [(0, "#101c40", 0), (.5, "#101c40", .42), (1, "#101c40", 0)], ri=0)
        for q in np.linspace(x0 + 92, x1 - 96, 4):
            y = float(kopf_(q)) * .5 + (o + 150) * .5
            for w in range(-90, 270, 72):
                b.fl(rund(q, y, w, 46, 40, .17, .12), PAPIER, linie=TUSCHE, b=2)
            b.fl(kreis(q, y, 8, 16), "#e3b04a", linie=TUSCHE, b=1.6)
    b.lin(np.stack([x, kopf_(x) + 7], 1), 9, "#e9cf96", 1, False)
    b.lin(np.stack([x, kopf_(x) + 7], 1), 2, TUSCHE, .6, False)
    for q in (x0 + 4, (x0 + x1) / 2, x1 - 14):  # Pfosten mit Knauf
        y = float(kopf_(q))
        b.fl([(q - 9, y - 64), (q + 9, y - 64), (q + 9, y + 30), (q - 9, y + 30)], ["#a9713f", "#6b4228"], ri=0, linie=TUSCHE, b=3.4)
        b.fl(kreis(q, y - 72, 15, 24), ["#f3d48a", "#b9862f"], linie=TUSCHE, b=3)
    b.saum(5, PAPIER)
    b.korn(1, 221)
    s.dazu(b, dick=.008)


@teil
def baum3(s, art):
    """Kirschbaum: rechts hinten oder groß im Vordergrund"""
    d = (.52, .33)[art]
    g = boden(d)
    b = quer(d, 330, g + 6)
    if art == 0:
        aeste = [([(780, g + 6), (760, g - 200), (800, g - 420), (760, g - 640)], [92, 70, 52, 26]), ([(780, g - 380), (690, g - 520), (560, g - 580)], [40, 26, 10]), ([(790, g - 430), (850, g - 560), (850, g - 700)], [34, 22, 9])]
        bl = [(560, g - 590, 50, 10), (650, g - 540, 46, 30), (610, g - 660, 44, 50), (720, g - 600, 48, 0), (700, g - 700, 46, 20), (770, g - 680, 50, 44), (850, g - 700, 48, 10), (840, g - 590, 46, 60), (720, g - 480, 42, 35), (800, g - 790, 44, 12), (650, g - 760, 40, 70)]
    else:
        aeste = [([(330, g + 6), (360, g - 210), (460, g - 400), (430, g - 620), (520, g - 800)], [128, 98, 76, 54, 22]), ([(450, g - 380), (600, g - 500), (740, g - 500), (860, g - 580)], [56, 38, 24, 9]), ([(440, g - 600), (330, g - 700), (240, g - 700)], [38, 24, 9]), ([(640, g - 510), (700, g - 640), (680, g - 780)], [30, 20, 9]), ([(400, g - 300), (290, g - 390), (220, g - 400)], [34, 20, 9])]
        bl = [(866, g - 590, 62, 10), (770, g - 540, 58, 40), (800, g - 440, 54, 0), (680, g - 420, 56, 24), (676, g - 800, 62, 30), (740, g - 690, 56, 56), (610, g - 680, 54, 12), (540, g - 830, 62, 44), (440, g - 760, 56, 8), (236, g - 710, 60, 20), (320, g - 790, 54, 50), (330, g - 600, 52, 34), (214, g - 410, 58, 10), (300, g - 320, 52, 60), (560, g - 560, 50, 0), (850, g - 720, 50, 28)]
    zweigwerk(b, aeste, bl, kirsche, [(bl[0][0] - 40, bl[0][1] - 62, 17, -110), (bl[4][0] + 70, bl[4][1] - 30, 17, -40), (bl[2][0] - 60, bl[2][1] + 40, 16, 150)], dick=(11, 7))
    b.saum(6, PAPIER)
    b.korn(1.1, 231 + art, .6)
    s.dazu(b, dick=.009)


@teil
def pagode3(s):
    """Fünfstöckige Pagode zwischen Kirschbäumen"""
    d = .70
    g = boden(d)
    b = quer(d, 420, g)
    x, y = 480, g - 150
    for i in range(5):
        w, h = 104 - i * 12, 74 - i * 4
        b.fl([(x - w * .55, y - h), (x + w * .55, y - h), (x + w * .55, y), (x - w * .55, y)], ["#e2553a", "#b23327"], ri=0, linie=TUSCHE, b=3)
        b.fl([(x - w * .16, y - h * .8), (x + w * .16, y - h * .8), (x + w * .16, y), (x - w * .16, y)], "#fbe6b4", linie=TUSCHE, b=2.2)
        b.lin([(x - w * .6, y - 8), (x + w * .6, y - 8)], 7, "#3a2a22", 1, False)
        a = np.linspace(-1, 1, 40)
        o = y - h - 30 + 14 * (1 - a ** 2) - 20 * np.abs(a) ** 4
        b.fl(np.concatenate([np.stack([x + a * w * .62, y - h - 40 + 0 * a], 1), np.stack([x + a[::-1] * w * 1.12, o[::-1] + 24], 1)]), ["#4d5d72", "#2b3648"], linie=TUSCHE, b=3)
        for q in np.linspace(-.9, .9, 9):
            b.lin([(x + q * w * .6, y - h - 38), (x + q * w * 1.05, float(np.interp(q, a, o)) + 20)], 1.6, "#8fa0b4", .8, False)
        y -= h + 34
    b.lin([(x, y + 4), (x, y - 96)], 7, TUSCHE, 1, False)
    b.lin([(x, y + 4), (x, y - 94)], 3, "#e0b85e", 1, False)
    for i in range(6):
        b.lin([(x - 15 + i, y - 12 - i * 12), (x + 15 - i, y - 12 - i * 12)], 4.5, "#c9963e", 1, False)
    for x0, y0, w, h, q in ((400, g - 130, 130, 84, 5), (560, g - 112, 142, 88, 6), (300, g - 96, 110, 70, 7), (690, g - 104, 120, 78, 8), (470, g - 74, 150, 70, 9)):
        kirschwolke(b, x0, y0, w, h, q)
    x = np.linspace(150, 830, 80)
    b.fl(np.concatenate([zittern(np.stack([x, g - 58 + 16 * np.sin(x / 110)], 1), 2, 1), [(840, g + 20), (140, g + 20)]]), ["#a9c86e", "#6d9f58"], linie=TUSCHE, b=4)
    b.saum(5, PAPIER)
    b.korn(1.1, 241)
    s.dazu(b, dick=.010)


# ---------------------------------------------------------------- 4 April: Glyzinie
@teil
def zweige4(s, reihe):
    """Blühende Trauben am Spalier aus Bambus, vorn groß, dahinter kleiner"""
    d = (.15, .30)[reihe]
    b = quer(d, 40, 900)
    x1 = b.kasten[2]
    if reihe == 0:
        trauben = [(212, 330, 30), (316, 250, 27), (424, 370, 31), (540, 280, 28), (652, 400, 32), (770, 520, 34), (880, 610, 34)]
        y0 = 150
    else:
        trauben = [(262, 420, 24), (372, 500, 25), (486, 440, 24), (598, 540, 26), (712, 640, 27), (820, 700, 27)]
        y0 = 176
    for x in np.linspace(230, 860, 5) if reihe else (270, 480, 700, 900):
        b.fl([(x - 9, 40), (x + 9, 40), (x + 9, y0 + 20), (x - 9, y0 + 20)], ["#d3bd74", "#8d8440"], ri=0, linie=TUSCHE, b=3)
    b.fl([(0, y0 - 13), (x1 + 20, y0 - 13), (x1 + 20, y0 + 13), (0, y0 + 13)], ["#d9c77c", "#a9a052", "#6f7a3a"], linie=TUSCHE, b=3.6)
    for x in range(180, 960, 118):
        b.lin([(x, y0 - 13), (x, y0 + 13)], 3, TUSCHE, .8, False)
    b.fl(rohr([(150, y0 - 6), (330, y0 - 24), (520, y0 + 4), (700, y0 - 22), (960, y0 - 2)], [14, 18, 16, 18, 14], 14), ["#8f5f40", "#5a3829"], linie=TUSCHE, b=3.4)
    r = np.random.default_rng(4 + reihe)
    for i, (x, l, g) in enumerate(trauben):
        for w, k in ((150 + r.uniform(-14, 14), 1), (32 + r.uniform(-14, 14), .92), (96 + r.uniform(-20, 20), .72)):
            drucke(b, fieder(x, y0 + 2, w, 104 * k * g / 30, 4, .40), linie=3.2)
        drucke(b, glyzinie(x, y0 + 16, l, g, r.uniform(-.04, .04)), linie=2.9)
    b.saum(5, PAPIER)
    b.korn(1, 301 + reihe)
    s.dazu(b, dick=.006)


@teil
def prospekt4(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#2b2f68"), (.2, "#5a62a0"), (.36, "#a99cc6"), (.50, "#e6c4cc"), (.60, "#f6d9b8"), (1, "#f6d9b8")])
    for i, (p, c) in enumerate((([(140, 950), (280, 870), (400, 910), (540, 820), (680, 900), (850, 850)], ["#6f74a4", "#b5a5c2"]), ([(140, 1040), (300, 990), (460, 1020), (620, 960), (850, 1010)], ["#3f5f74", "#7f9f8f"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    for i in range(16):
        x = 150 + i * 44
        kirschwolke(b, x, 1046 + 9 * math.sin(i * 2.1), 34, 25, i, ("#7fa06a", "#3f6a58"), 0)
    b.fl([(130, 1070), (860, 1070), (860, 1300), (130, 1300)], ["#7f8fc0", "#4a6aa4"], linie=TUSCHE, b=3)
    for i in range(7):
        x = np.linspace(130, 860, 60)
        b.lin(np.stack([x, 1090 + i * 24 + 5 * np.sin(x / 30 + i * 2)], 1), 2.6, "#e4dcee", .8, False)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def steine4(s):
    """Moosige Steine und Gräser am Teichrand"""
    d = .24
    g = boden(d)
    b = quer(d, g - 260, g + 4)
    for x, w, h, q in ((820, 120, 118, 1), (700, 74, 62, 2), (262, 82, 70, 3)):
        f = zittern(np.concatenate([spline([(x - w, g + 6), (x - w * .86, g - h * .5), (x - w * .42, g - h * .92), (x + w * .1, g - h), (x + w * .6, g - h * .76), (x + w * .94, g - h * .3), (x + w, g + 6)], 14)]), q, 1.6)
        b.fl(f, ["#a9adb4", "#6f7887", "#434b5c"], linie=TUSCHE, b=4.6)
        with b.nur(f):
            b.zug([(x - w * .1, g - h), (x - w * .02, g - h * .5), (x + w * .16, g)], [5, 4, 2], TUSCHE, .8)
            b.fl(kreis(x - w * .15, g - h * .95, w * .62, 40, .34), ["#87a65a", "#4e7446"], .95)
    for x, q in ((620, 1), (930, 2), (190, 3), (360, 4)):
        grasbueschel(b, x, g + 4, 8, 104, q, breit=66)
    b.saum(3, PAPIER)
    b.korn(1.1, 311)
    s.dazu(b, dick=.007)


@teil
def bruecke4(s):
    """Die Trommelbrücke von Kameido, berühmt für ihre Glyzinien"""
    d = .62
    g = boden(d)
    b = quer(d, g - 460, g)
    x = np.linspace(-1, 1, 80)
    mx, w, h = 500, 350, 262
    bog = lambda dy, k=1.: np.stack([mx + x * w * k, g + 14 - h * np.sqrt(np.maximum(1 - (x * .985) ** 2, 0)) + dy], 1)
    rot = ["#ef6a4a", "#b8301f"]
    for i in (-.72, -.36, 0, .36, .72):  # Pfeiler
        y = g + 14 - h * math.sqrt(1 - i * i)
        b.fl([(mx + i * w - 11, y + 30), (mx + i * w + 11, y + 30), (mx + i * w + 11, g + 14), (mx + i * w - 11, g + 14)], ["#8f5f40", "#5a3829"], ri=0, linie=TUSCHE, b=3)
    b.fl(np.concatenate([bog(-4), bog(38, .93)[::-1]]), ["#8f5f40", "#5a3829"], linie=TUSCHE, b=3.6)
    b.fl(np.concatenate([bog(-20), bog(4)[::-1]]), rot, linie=TUSCHE, b=3.4)
    for i in np.linspace(-.92, .92, 13):  # Geländer
        y = g + 14 - h * math.sqrt(max(1 - (i * .985) ** 2, 0))
        gross = abs(round(i / .92 * 6)) % 3 == 0
        b.fl([(mx + i * w - (8 if gross else 5), y - (112 if gross else 84)), (mx + i * w + (8 if gross else 5), y - (112 if gross else 84)), (mx + i * w + (8 if gross else 5), y - 8), (mx + i * w - (8 if gross else 5), y - 8)], rot, ri=0, linie=TUSCHE, b=2.6)
        if gross:
            b.fl(rund(mx + i * w, y - 106, -90, 30, 24, grund=.5), ["#e9c06a", "#a9782e"], linie=TUSCHE, b=2.4)
    for dy in (-90, -52):
        b.fl(np.concatenate([bog(dy), bog(dy + 13)[::-1]]), rot, linie=TUSCHE, b=2.8)
    b.saum(5, PAPIER)
    b.korn(1.1, 321)
    s.dazu(b, dick=.012)


@teil
def laterne4(s):
    """Schneelaterne aus Stein (yukimi-dōrō) auf einer kleinen Insel im Teich"""
    d = .56
    g = boden(d)
    b = quer(d, g - 520, g + 4)
    x, y = 420, g - 46
    stein = ["#c3c8c8", "#8b98a4", "#5a6880"]
    for v in (-1, 1):  # gespreizte Füße
        b.fl(rohr([(x + v * 46, y - 128), (x + v * 104, y - 96), (x + v * 122, y + 6)], [30, 28, 24], 12), stein, ri=0, linie=TUSCHE, b=4)
    b.fl(rohr([(x, y - 130), (x, y + 4)], [28, 24], 8), stein, ri=0, linie=TUSCHE, b=4)
    b.fl([(x - 104, y - 160), (x + 104, y - 160), (x + 88, y - 118), (x - 88, y - 118)], stein, linie=TUSCHE, b=4)
    b.fl([(x - 66, y - 246), (x + 66, y - 246), (x + 66, y - 158), (x - 66, y - 158)], stein, linie=TUSCHE, b=4)
    for v in (-40, 8):
        b.fl([(x + v, y - 234), (x + v + 32, y - 234), (x + v + 32, y - 172), (x + v, y - 172)], ["#fff0b0", "#f6c050"], linie=TUSCHE, b=3)
    a = np.linspace(math.pi, math.tau, 40)
    dach = np.concatenate([np.stack([x + 186 * np.cos(a), y - 244 + 104 * np.sin(a) * np.abs(np.sin(a)) ** .15], 1), [(x + 168, y - 222), (x - 168, y - 222)]])
    b.fl(dach, stein, linie=TUSCHE, b=4.4)
    with b.nur(dach):
        b.fl(kreis(x - 30, y - 344, 120, 40, .30), ["#9ab86a", "#547a48"], .95)
    b.fl(spline([(x - 24, y - 344), (x - 30, y - 366), (x, y - 402), (x + 30, y - 366), (x + 24, y - 344)], 10, True), stein, linie=TUSCHE, b=4)
    f = zittern(spline([(150, g + 8), (210, g - 34), (330, g - 66), (450, g - 58), (590, g - 62), (700, g - 28), (760, g + 8)], 16), 3, 1.6)
    b.fl(f, ["#8fb562", "#5a8050", "#3a5a50"], linie=TUSCHE, b=4.4)
    for q, u in enumerate((190, 560, 680)):
        grasbueschel(b, u, g + 2 - 14 * (q == 1), 8, 76, q, breit=70)
    b.saum(4, PAPIER)
    b.korn(1.1, 325)
    s.dazu(b, dick=.012)


@teil
def mond4(s):
    d = .88
    b = quer(d, 330, 860)
    a, m = kreis(610, 640, 128, 120), kreis(662, 608, 112, 120)
    from_ = [q for q in a if np.hypot(*(q - [662, 608])) > 112]
    innen = [q for q in m if np.hypot(*(q - [610, 640])) < 128]
    a0 = sorted(from_, key=lambda q: math.atan2(q[1] - 640, q[0] - 610) % math.tau if True else 0)
    i0 = max(range(len(a0)), key=lambda i: np.hypot(*(a0[i] - a0[i - 1])))
    aussen = a0[i0:] + a0[:i0]
    i1 = sorted(innen, key=lambda q: math.atan2(q[1] - 608, q[0] - 662) % math.tau)
    k0 = max(range(len(i1)), key=lambda i: np.hypot(*(i1[i] - i1[i - 1])))
    i1 = i1[k0:] + i1[:k0]
    if np.hypot(*(aussen[-1] - i1[0])) > np.hypot(*(aussen[-1] - i1[-1])):
        i1 = i1[::-1]
    k = np.array(aussen + i1)
    b.fl(k, ["#fff3c4", "#f6cf6a"], linie=TUSCHE, b=3.6)
    for x0, x1, y, h in ((470, 710, 720, 30), (440, 620, 680, 24)):
        b.fl(wolkenband(x0, x1, y, h), ["#f3e6ee", "#cdbfe0"], linie=TUSCHE, b=3)
    b.saum(4, PAPIER)
    b.korn(1, 331)
    s.dazu(b, dick=.005, licht=.25)


def wolkenband(x0, x1, y, h):
    a = np.linspace(-math.pi / 2, math.pi / 2, 20)
    k = np.stack([np.cos(a), np.sin(a)], 1) * h / 2
    return np.concatenate([[(x0 + h / 2, y - h / 2), (x1 - h / 2, y - h / 2)], k + [x1 - h / 2, y], [(x0 + h / 2, y + h / 2)], -k + [x0 + h / 2, y]])


def rute(b, *p):
    c = spline(p, 24)
    b.lin(c, 6.5, PAPIER, .55, False)
    b.lin(c, 3.4, "#17131a", 1, False)


@teil
def fuehrung(s, d, *p):
    """Sashigane: die dünne schwarze Rute, an der ein Helfer Vögel und Falter führt; ein Bogen knapp hinter dem Tier"""
    q = np.array(p)
    b = Bogen(d, q[:, 0].min() - 20, q[:, 1].min() - 20, min(q[:, 0].max(), W / 2 + wand(d)), q[:, 1].max() + 20)
    rute(b, *p)
    s.dazu(b, wirft=.6, ganz=True)


@teil
def kuckuck4(s):
    d = .38
    b = quer(d, 260, 1390)
    v = setze(haltungen.kuckuck("ruft"), 500, 900, .72, -6, True, um=(420, 400))
    drucke(b, v, {"koerper": ("#8b9ab4", "#4a5a7c"), "bauch": ("#fbf6e8", "#e6dcc6"), "schnabel": ("#d8b04a", "#8a6a28"), "auge": "#f6cf4a", "deck0": ("#8b9ab4", "#5a6a8c"), "deck1": ("#a4b1c8", "#7484a4")}, 4.4)
    b.saum(6, PAPIER)
    b.korn(.9, 341)
    s.dazu(b, dick=.008)


# ---------------------------------------------------------------- 5 Mai: Schwertlilie
WEISSIRIS = {"iris": ("#ffffff", "#d8d2f0"), "dom": ("#ffffff", "#e9e4f8"), "irisader": "#8f84c8", "irisherz": ("#f4f0ff", "#d0c8ee")}


def irisstaude(b, blueten, g, blaetter, seed, kn=(), linie=4.):
    """blueten: [(x, y, r, weiß)], blaetter: [(x, Höhe)]"""
    r = np.random.default_rng(seed)
    hinten = [q for i, q in enumerate(blaetter) if i % 2]
    vorn_ = [q for i, q in enumerate(blaetter) if not i % 2]
    blatt = lambda x, l: drucke(b, schwert(x, g + 8, -90 + r.uniform(-9, 9), l, 31 * r.uniform(.8, 1.1), r.uniform(-.10, .10), .80 if r.random() < .22 else None), linie=linie)
    for x, l in hinten:
        blatt(x, l)
    for x, y, q, _ in blueten:
        b.fl(rohr([(x + r.uniform(-14, 14), g + 8), (x + 4, (y + g) / 2), (x, y + q * .3)], [15, 13, 11], 10), ["#7fae5c", "#3f7848"], ri=0, linie=TUSCHE, b=3.2)
    for x, y, l in kn:
        b.fl(rohr([(x, g + 8), (x, y)], [12, 9], 6), ["#7fae5c", "#3f7848"], ri=0, linie=TUSCHE, b=3)
        b.fl(feder(x, y + 14, -90, l, l * .32, 0, .8), ["#8f7fe0", "#4a3aa8"], linie=TUSCHE, b=3)
        b.fl(feder(x + 3, y + 24, -86, l * .62, l * .22, .1, .8), ["#8fbf68", "#3f7848"], linie=TUSCHE, b=3)
    for x, l in vorn_:
        blatt(x, l)
    for x, y, q, w in blueten:
        drucke(b, irisbluete(x, y, q, 0), WEISSIRIS if w else None, linie)


@teil
def iris5(s, v):
    """Schwertlilien in vier Gruppen: 0 vorn rechts und links, 1 dahinter, 2 große Gruppe, 3 mit weißen Blüten"""
    d = (.20, .52, .36, .34, .17, .60)[v]
    g = boden(d)
    if v == 4:  # neben dem Steg
        b = quer(d, g - 800, g + 4)
        irisstaude(b, [(830, g - 650, 96, 0), (700, g - 430, 86, 0)], g, [(910, 420), (860, 520), (800, 340), (750, 440), (650, 250), (700, 330), (930, 300)], 3, [(908, g - 560, 90)])
    elif v == 5:
        b = quer(d, g - 720, g + 4)
        irisstaude(b, [(300, g - 520, 74, 0), (430, g - 380, 66, 0), (560, g - 560, 76, 0)], g, [(230, 340), (280, 260), (350, 380), (400, 280), (480, 340), (540, 260), (590, 380), (640, 300), (700, 240)], 5, [(380, g - 590, 74), (650, g - 500, 74)])
    elif v == 0:
        b = quer(d, g - 640, g + 4)
        irisstaude(b, [(800, g - 510, 94, 0), (640, g - 300, 78, 0)], g, [(900, 420), (850, 330), (760, 380), (700, 250), (600, 210), (660, 180), (560, 130), (930, 300), (230, 250), (196, 330), (270, 180)], 3, [(908, g - 470, 88)])
    elif v == 1:
        b = quer(d, g - 720, g + 4)
        irisstaude(b, [(300, g - 560, 72, 0), (450, g - 420, 66, 0), (610, g - 600, 74, 0), (770, g - 470, 68, 0)], g, [(210, 420), (250, 330), (330, 440), (390, 300), (440, 260), (500, 380), (560, 330), (640, 460), (700, 320), (740, 280), (800, 400), (840, 300)], 5, [(380, g - 610, 74), (700, g - 640, 74)])
    elif v == 2:
        b = quer(d, g - 1010, g + 4)
        irisstaude(b, [(480, g - 860, 112, 0), (300, g - 600, 100, 0), (690, g - 640, 106, 0), (500, g - 420, 92, 0)], g, [(210, 480), (260, 360), (330, 520), (390, 620), (430, 440), (520, 640), (570, 420), (610, 560), (650, 380), (730, 560), (790, 470), (850, 380), (560, 250), (370, 240)], 7, [(630, g - 850, 100), (836, g - 560, 92)])
    else:
        b = quer(d, g - 1010, g + 4)
        irisstaude(b, [(330, g - 780, 106, 1), (620, g - 830, 104, 0), (770, g - 540, 98, 1), (470, g - 520, 98, 0)], g, [(230, 420), (280, 560), (350, 460), (410, 330), (450, 440), (540, 600), (590, 480), (660, 560), (710, 420), (760, 340), (830, 480), (870, 340), (500, 240)], 9, [(500, g - 790, 96), (220, g - 560, 86)])
    b.saum(6, PAPIER)
    with b.nur([(b.kasten[0], g - 14), (b.kasten[2], g - 14), (b.kasten[2], g + 4), (b.kasten[0], g + 4)]):  # das Wasser steht den Stängeln bis zu den Knöcheln
        x = np.linspace(b.kasten[0], b.kasten[2], 300)
        z = b.feld()
        voll = np.interp(x, np.linspace(b.kasten[0], b.kasten[2], b.w), nd.maximum_filter1d(z[int(b.h * .985), :, 3], int(34 * b.k)))
        for lauf in np.split(np.arange(300), np.nonzero(np.diff((voll > .5).astype(int)))[0] + 1):
            if len(lauf) > 4 and voll[lauf[len(lauf) // 2]] > .5:
                u = x[lauf]
                b.fl(np.concatenate([np.stack([u, g - 5 + 4 * np.sin(u / 11 + v)], 1), [(u[-1], g + 8), (u[0], g + 8)]]), "#8fbfd0")
                b.lin(np.stack([u, g - 5 + 4 * np.sin(u / 11 + v)], 1), 3.4, "#f3f8f4", 1, False)
    b.korn(1, 401 + v)
    s.dazu(b, dick=.008)


@teil
def prospekt5(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#2f7a78"), (.2, "#76b0a0"), (.38, "#d5dfb0"), (.52, "#f8ecb4"), (.62, "#f3d890"), (1, "#f3d890")])
    for x0, x1, y, h in ((150, 480, 470, 40), (400, 830, 540, 46), (240, 620, 610, 34)):
        b.fl(wolkenband(x0, x1, y, h), ["#fdf6d8", "#f0dfa4"], linie=TUSCHE, b=3)
    for i, (p, c) in enumerate((([(140, 940), (300, 880), (470, 920), (640, 850), (850, 910)], ["#5f9a88", "#a9c89a"]), ([(140, 1010), (340, 975), (560, 1004), (850, 965)], ["#4a8260", "#9cbf74"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    for i in range(22):  # Schilf am anderen Ufer
        x = 146 + i * 32
        for w in (-14, 0, 13):
            b.fl(feder(x, 1048, -90 + w, 60 + 12 * math.sin(i * 1.7), 11), ["#8fb95c", "#3a7450"], linie=TUSCHE, b=1.8)
    b.fl([(130, 1040), (860, 1040), (860, 1300), (130, 1300)], ["#a9cfc0", "#5f9fae"], linie=TUSCHE, b=3)
    for i in range(8):
        x = np.linspace(130, 860, 60)
        b.lin(np.stack([x, 1062 + i * 23 + 5 * np.sin(x / 30 + i * 2)], 1), 2.6, "#f3f5e4", .85, False)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


def liegend(b, x0, x1, d0, d1, hoch, drehung=0):
    """Platz für ein Brett, das flach über dem Boden liegt: von der Tiefe d0 bis d1, x in Kartenbreiten, hoch: Höhe über dem Boden"""
    y = lambda d: UNTEN - STEIL * d / TIEFE - hoch
    m = [(x0 + x1) / 2, (y(d0) + y(d1)) / 2, -(d0 + d1) / 2]
    return m, [x1 - x0, 0, drehung * (x1 - x0)], [0, y(d0) - y(d1), d1 - d0]


@teil
def steg5(s, i):
    """Yatsuhashi: Bohlen im Zickzack knapp über dem Wasser, abwechselnd quer und in die Tiefe. Jede liegt wirklich flach im Raum, vorn ihre Kante; an den Stößen stehen Pfosten heraus"""
    x0, x1, d0, d1, hoch, tief, pfosten = ((-.448, .10, .27, .42, .062, 0, (-.36, .02)), (-.03, .16, .33, .66, .050, 1, ()), (.04, .452, .60, .72, .062, 0, (.13, .36)), (.25, .41, .66, .92, .050, 1, ()))[i]
    r = np.random.default_rng(i)
    y = UNTEN - STEIL * d0 / TIEFE - hoch
    k = W / weit(d0)
    px = lambda x: W / 2 + x * k
    py = H / 2 + y * k
    g = boden(d0)
    b = Bogen(d0, px(x0) - 4, py - 110, px(x1) + 4, g + 12)
    b.fl([(px(x0), py), (px(x1), py), (px(x1), py + 24), (px(x0), py + 24)], ["#c99a62", "#8a5c38"], linie=TUSCHE, b=3.6)
    b.lin([(px(x0), py + 12), (px(x1), py + 12)], 1.6, TUSCHE, .5, False)
    for x in map(px, pfosten):
        b.fl([(x - 14, py - 78), (x + 14, py - 78), (x + 14, g + 6), (x - 14, g + 6)], ["#a9774a", "#5f3d28"], ri=0, linie=TUSCHE, b=3.4)
        b.fl(kreis(x, py - 78, 15, 24, .42), ["#e8c890", "#c99a62"], linie=TUSCHE, b=3)
        for j, v in enumerate((-1, 1)):
            b.lin([(x + v * 16, g + 2), (x + v * (36 + 8 * j), g + 5)], 3, "#eef4ee", .9, False)
    b.korn(1, 420 + i)
    s.dazu(b, dick=.006)
    b = Bogen(0, 0, 0, (x1 - x0) * 1400, (d1 - d0) * 1400, 1)
    w, h = b.kasten[2:]
    for j in range(3):  # drei Bretter je Bohle, in ihrer Richtung gemasert
        o, u = j / 3, (j + 1) / 3
        ecke = lambda a, c: (c * w, a * h) if tief else (a * w, c * h)
        b.fl([ecke(0, o), ecke(1, o), ecke(1, u), ecke(0, u)], [ton("#e0b67c", "#c9975c", r.random()), ton("#d5a86c", "#b98450", r.random())], linie=TUSCHE, b=4.6)
        for _ in range(6):
            q, m, z = np.linspace(0, 1, 50), o + r.uniform(.12, .88) * (u - o), r.uniform(0, 6)
            b.lin([ecke(t, m + .006 * math.sin(t * 9 + z)) for t in q], 1.7, "#8a5a34", .5, False)
        for q in (.05, .95):
            b.fl(kreis(*ecke(q, (o + u) / 2), 5, 12), TUSCHE)
    b.korn(1, 430 + i)
    s.dazu(b, liegend(b, x0, x1, d0, d1, hoch), art=1, fein=.7)


# ---------------------------------------------------------------- 6 Juni: Pfingstrose
WEISSROSE = {"rose0": ("#f6dbe0", "#e8b0bc"), "rose1": ("#fbeaec", "#f0c4cc"), "rose2": ("#fffafa", "#f6d8dc"), "rose3": ("#fff6dc", "#f3dca4")}
ROSAROSE = {"rose0": ("#f29ab0", "#dc6484"), "rose1": ("#f6b2c2", "#e47e98"), "rose2": ("#fbccd6", "#ee9cb0"), "rose3": ("#ffe6e8", "#f6bcc8")}


def rosenbusch(b, blueten, laub_, g, seed, linie=4.):
    """blueten: [(x, y, r, Farbe 0 rot 1 weiß 2 rosa)], laub_: [(x, y, Richtung, Länge)]"""
    r = np.random.default_rng(seed)
    for x, y, q, _ in blueten:
        b.fl(rohr([(x * .7 + b.mitte * .3, g + 8), (x * .9 + b.mitte * .1, (y + g) / 2 + 30), (x, y)], [17, 14, 11], 12), ["#8a9a54", "#4f6a38"], ri=0, linie=TUSCHE, b=3.2)
    for x, y, w, l in laub_:
        drucke(b, rosenlaub(x, y, w, l), linie=linie)
    for i, (x, y, q, f) in enumerate(blueten):
        drucke(b, pfingstrose(x, y, q, r.uniform(0, 60), ((1, 0), (0, .90)), seed + i), (None, WEISSROSE, ROSAROSE)[f], linie * .92)


@teil
def rosen6(s, v):
    d = (.22, .46, .34, .33)[v]
    g = boden(d)
    if v == 0:  # vorn unten
        b = quer(d, g - 520, g + 4)
        b.mitte = 640
        rosenbusch(b, [(770, g - 320, 128, 0), (560, g - 190, 104, 1), (254, g - 150, 92, 2)], [(690, g - 150, 200, 150), (850, g - 170, -10, 140), (770, g - 110, 84, 130), (664, g - 350, 215, 120), (862, g - 360, -40, 110), (470, g - 100, 190, 130), (600, g - 70, 60, 110), (200, g - 60, 170, 110), (330, g - 70, 30, 120)], g, 3)
    elif v == 1:  # dahinter
        b = quer(d, g - 640, g + 4)
        b.mitte = 480
        rosenbusch(b, [(290, g - 390, 90, 0), (470, g - 260, 84, 2), (720, g - 420, 92, 1)], [(230, g - 250, 190, 120), (360, g - 230, 160, 120), (380, g - 400, -30, 100), (560, g - 190, 10, 120), (640, g - 290, 200, 120), (800, g - 270, 20, 120), (720, g - 200, 92, 120), (470, g - 120, 90, 100), (290, g - 160, 100, 120), (780, g - 466, -50, 90), (236, g - 444, 230, 90)], g, 6)
    elif v == 2:  # große Gruppe
        b = quer(d, g - 1000, g + 4)
        b.mitte = 520
        rosenbusch(b, [(300, g - 680, 120, 1), (530, g - 830, 116, 2), (520, g - 470, 156, 0), (260, g - 330, 104, 2), (760, g - 250, 108, 1)], [(230, g - 530, 200, 130), (390, g - 590, 150, 110), (420, g - 760, 190, 110), (640, g - 730, 30, 120), (640, g - 620, -20, 110), (370, g - 420, 190, 120), (640, g - 330, 40, 130), (400, g - 250, 120, 140), (190, g - 230, 160, 110), (330, g - 170, 60, 130), (840, g - 150, 40, 110), (650, g - 180, 110, 130), (244, g - 748, 230, 100), (596, g - 868, -40, 96)], g, 9)
    else:
        b = quer(d, g - 900, g + 4)
        b.mitte = 520
        rosenbusch(b, [(276, g - 430, 116, 0), (780, g - 470, 122, 0), (440, g - 230, 122, 2), (650, g - 200, 112, 1)], [(200, g - 300, 190, 120), (370, g - 380, -20, 110), (240, g - 505, 230, 90), (700, g - 370, 200, 120), (860, g - 340, 50, 120), (810, g - 545, -60, 100), (330, g - 160, 170, 130), (540, g - 120, 90, 130), (550, g - 300, -80, 110), (770, g - 130, 40, 130), (400, g - 90, 120, 110)], g, 12)
    b.saum(6, PAPIER)
    b.korn(1, 501 + v)
    s.dazu(b, dick=.008)


@teil
def prospekt6(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#3f6f9a"), (.2, "#86aebc"), (.36, "#d7e2cc"), (.50, "#fbf0cc"), (.62, "#f6dcae"), (1, "#e6cf94")])
    for i, (p, c) in enumerate((([(140, 930), (260, 790), (380, 850), (500, 740), (630, 840), (740, 800), (850, 880)], ["#6f98a4", "#b9cdb4"]), ([(140, 1010), (300, 940), (480, 985), (640, 920), (850, 970)], ["#5a8f6a", "#a9c67e"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    b.fl([(130, 1060), (860, 1060), (860, 1300), (130, 1300)], ["#b7ca78", "#7da05a"], linie=TUSCHE, b=3)
    gold = ["#f7dc8c", "#dcae4a"]
    for x0, x1, y, h in ((130, 560, 520, 52), (130, 420, 470, 44), (420, 860, 660, 50), (560, 860, 612, 44), (130, 480, 1050, 50), (300, 640, 1092, 42), (620, 860, 1020, 48)):
        b.fl(wolkenband(x0, x1, y, h), gold, linie=TUSCHE, b=3)
        b.lin([(x0 + h * .5, y - h * .28), (x1 - h * .5, y - h * .28)], 2, "#fff3c0", .8, False)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def felsen6(s):
    """Zerklüfteter Gartenstein (taikoseki), das alte Gegenstück zur Pfingstrose"""
    d = .58
    g = boden(d)
    b = quer(d, g - 820, g + 4)
    f = zittern(spline([(560, g + 8), (520, g - 90), (566, g - 170), (530, g - 260), (600, g - 340), (570, g - 440), (650, g - 520), (640, g - 640), (720, g - 740), (790, g - 700), (780, g - 600), (850, g - 520), (820, g - 420), (870, g - 330), (830, g - 230), (880, g - 120), (860, g + 8)], 12, False), 5, 2)
    b.fl(f, ["#9fc0c4", "#5f8fa4", "#33566f"], linie=TUSCHE, b=4.8)
    with b.nur(f):
        for x, y, w, h, dr in ((690, g - 580, 30, 52, 12), (640, g - 300, 34, 50, -20), (770, g - 400, 32, 60, 18), (720, g - 160, 42, 40, 0), (800, g - 180, 20, 34, 30)):
            q = zittern(kreis(x, y, h, 60, w / h, 90 + dr), int(x), 1.6)
            b.fl(q, ["#1f3a50", "#4a7488"], linie=TUSCHE, b=4)
        for p in (((720, g - 730), (706, g - 660), (740, g - 610)), ((610, g - 420), (680, g - 440), (720, g - 500)), ((850, g - 320), (800, g - 290), (790, g - 240)), ((540, g - 240), (590, g - 210), (590, g - 120)), ((640, g - 80), (700, g - 70), (740, g - 20)), ((830, g - 500), (780, g - 500), (760, g - 470))):
            b.zug(p, [6, 5, 1.5], TUSCHE, .85)
    for i, x in enumerate((540, 640, 760, 870)):
        grasbueschel(b, x, g + 6, 8, 70, i, breit=70)
    b.saum(6, PAPIER)
    b.korn(1.1, 511)
    s.dazu(b, dick=.010)


@teil
def bruecke6(s):
    """Die Steinbrücke aus dem Löwentanz „Shakkyō“: ein schmaler Bogen über Wolken"""
    d = .60
    g = boden(d)
    b = quer(d, g - 640, g + 4)
    x = np.linspace(0, 1, 80)
    bog = lambda dy: np.stack([150 + 700 * x, g - 390 - 230 * np.sin(np.pi * x) + dy], 1)
    p = np.concatenate([bog(0), bog(74)[::-1]])
    b.fl(p, ["#c3c8c4", "#8b98a0", "#5a6878"], linie=TUSCHE, b=4.6)
    with b.nur(p):
        for i in range(1, 12):
            u = i / 12
            q = np.array([150 + 700 * u, g - 390 - 230 * math.sin(math.pi * u)])
            t = np.array([700, -230 * math.pi * math.cos(math.pi * u)])
            t = t / np.linalg.norm(t)
            n = np.array([-t[1], t[0]])
            b.lin([q - n * 6, q + n * 90], 3.4, TUSCHE, .8, False)
        b.lin(bog(22), 2.4, TUSCHE, .5, False)
    for i in range(9):
        q = bog(0)[4 + i * 9]
        b.fl(kreis(q[0], q[1] + 2, 22, 24, .5), ["#9ab86a", "#547a48"], linie=TUSCHE, b=2.4)
    for x0, x1, y, h in ((60, 360, g - 250, 58), (60, 470, g - 194, 58), (640, 940, g - 262, 52), (560, 940, g - 206, 58), (60, 940, g - 138, 62), (60, 940, g - 78, 62), (60, 940, g - 22, 60)):
        b.fl(wolkenband(x0, x1, y, h), ["#ffffff", "#d7e2e6"], linie=TUSCHE, b=3.6)
        b.lin([(x0 + h, y + h * .22), (x1 - h, y + h * .22)], 2, "#8fa6b4", .7, False)
    b.saum(5, PAPIER)
    b.korn(1.1, 521)
    s.dazu(b, dick=.012)


@teil
def falter6(s, i):
    """Schmetterling an der Rute: zwei Flügelhälften, die im Raum schräg stehen und langsam schlagen, davor der Leib"""
    d, x, y, k, dreh, p = ((.34, 380, 760, 132, 24, ((380, 770), (560, 900), (760, 930), (960, 900))), (.50, 660, 590, 104, -20, ((660, 600), (770, 700), (870, 720), (980, 690))))[i]
    f = WEISSFALTER if i else {}
    ort = np.array([(x - W / 2) / W * weit(d), (y - H / 2) / W * weit(d), -d])
    a = math.radians(dreh)
    achse = np.array([-math.sin(a), math.cos(a), 0])  # Länge des Leibs
    rechts = np.array([math.cos(a), math.sin(a), 0])
    g = weit(d) / W
    b = Bogen(d, min(q[0] for q in p) - 90, y - 160, min(980, W / 2 + wand(d)), max(q[1] for q in p) + 40)
    rute(b, *p)
    teile = setze(falter(), x, y, k, dreh)
    drucke(b, [t for t in teile if t.art in ("leib", "fuehler", "staub")], f, 3.2)
    b.korn(.6, 531)
    pl = b.platz()
    pl[0][2] += .012
    s.dazu(b, pl, wirft=.5)
    for v in (-1, 1):
        t = [q for q in setze(falter(), 0, 0, k) if q.art in ("falter", "falter2", "falterfleck", "falterauge") and np.sign(np.mean(np.asarray(q.p)[:, 0])) == v]
        kasten = (-4, -k * 1.02, k * 1.1, k * 1.1) if v > 0 else (-k * 1.1, -k * 1.02, 4, k * 1.1)
        b = Bogen(0, *kasten, 1.7)
        drucke(b, t, f, 3.8)
        b.saum(3, PAPIER)
        b.korn(.6, 532 + v)
        w = math.radians(30 * v)
        e1 = rechts * math.cos(w) + np.array([0, 0, 1]) * math.sin(w)  # außen näher am Auge
        m = ort + e1 * (kasten[0] + kasten[2]) / 2 * g + achse * (kasten[1] + kasten[3]) / 2 * g
        s.dazu(b, (m, e1 * (kasten[2] - kasten[0]) * g, achse * (kasten[3] - kasten[1]) * g), dick=.004, gelenk=(ort, achse, -20 * v, 2.6 + i * .5, i * 1.3), ganz=True)


WEISSFALTER = {"falter": ("#ffffff", "#d9e6f4"), "falter2": ("#cfe0f2", "#86aede"), "falterauge": "#e0503a"}


# ---------------------------------------------------------------- 7 Juli: Buschklee
def kleebusch(b, ruten, linie=3.):
    for p, n, r, bl, v in ruten:
        drucke(b, klee(p, n, r, bl, v), linie=linie)


@teil
def klee7(s, v):
    d = (.18, .50, .33, .33, .20)[v]
    g = boden(d)
    b = quer(d, 330 if v in (2, 3) else 420, g + 4)
    if v == 4:  # rechts, lässt das Wildschwein frei
        kleebusch(b, [([(930, g + 4), (910, g - 330), (800, g - 560), (620, g - 640)], 15, 23, .55, 1), ([(900, g + 4), (850, g - 90), (740, g - 130)], 7, 20, .3, 1), ([(935, g + 4), (930, g - 220), (900, g - 380)], 8, 21, .5, 1)])
    elif v == 0:
        kleebusch(b, [([(930, g + 4), (900, g - 260), (780, g - 440), (600, g - 470)], 13, 22, .55, 1), ([(900, g + 4), (820, g - 170), (680, g - 260), (520, g - 240)], 12, 21, .5, -1), ([(200, g + 4), (210, g - 180), (290, g - 300), (420, g - 330)], 10, 20, .5, 1), ([(860, g + 4), (760, g - 90), (640, g - 110)], 8, 19, .3, 1)])
    elif v == 1:
        kleebusch(b, [([(760, g + 4), (800, g - 320), (720, g - 560), (540, g - 640)], 15, 20, .55, 1), ([(230, g + 4), (210, g - 260), (300, g - 480), (460, g - 560)], 14, 20, .5, -1), ([(840, g + 4), (850, g - 260), (800, g - 420)], 9, 19, .4, 1)])
    elif v == 2:  # große Sträucher
        kleebusch(b, [([(520, g + 4), (470, g - 380), (330, g - 660), (190, g - 700)], 17, 25, .55, 1), ([(560, g + 4), (570, g - 420), (650, g - 740), (800, g - 860)], 18, 25, .55, -1), ([(600, g + 4), (680, g - 300), (780, g - 500), (870, g - 520)], 13, 24, .5, 1), ([(490, g + 4), (390, g - 240), (270, g - 380), (190, g - 370)], 12, 24, .5, -1), ([(545, g + 4), (500, g - 460), (480, g - 760), (400, g - 930)], 17, 23, .55, 1)])
    else:  # von rechts herüber
        kleebusch(b, [([(840, g + 4), (850, g - 460), (720, g - 800), (460, g - 880)], 20, 25, .55, 1), ([(800, g + 4), (780, g - 360), (620, g - 590), (400, g - 600)], 17, 25, .55, -1), ([(870, g + 4), (870, g - 300), (840, g - 620), (770, g - 960)], 16, 23, .5, 1), ([(760, g + 4), (680, g - 200), (540, g - 330), (380, g - 330)], 13, 24, .5, 1)])
    for i, x in enumerate(((880, 930) if v == 4 else (880, 220, 720) if v == 0 else (240, 780, 850) if v == 1 else (470, 560, 650) if v == 2 else (740, 830))):
        grasbueschel(b, x, g + 6, 8, 74, i + v * 5, breit=80)
    b.saum(4, PAPIER)
    b.korn(1, 601 + v)
    s.dazu(b, dick=.006)


@teil
def prospekt7(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#1f4f8a"), (.2, "#4f8cb4"), (.38, "#a9d0c8"), (.52, "#f3ecc0"), (.60, "#f8dca0"), (1, "#d9c47a")])
    for x, y, w, h in ((300, 820, 150, 120), (470, 770, 170, 170), (640, 830, 150, 110), (760, 860, 110, 80), (200, 870, 110, 70)):  # Sommerwolke
        kirschwolke(b, x, y, w, h, x, ("#ffffff", "#d3e3e2"), 0)
    for i, (p, c) in enumerate((([(140, 960), (300, 890), (440, 930), (600, 860), (740, 920), (850, 890)], ["#5f94a0", "#9fc4a8"]), ([(140, 1030), (320, 975), (520, 1010), (700, 955), (850, 990)], ["#4f8a5c", "#a3c374"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def wiesen(s, d, y, farbe, seed, x=None):
    """Hügelkulisse mit Gräsern; farbe: Name in WIESEN"""
    c, l = WIESEN[farbe]
    g = boden(d)
    b = quer(d, g - y - 160)
    r = np.random.default_rng(seed)
    x = np.linspace(90, 910, 120)
    o = g - y + 26 * np.sin(x / 130 + seed) + 12 * np.sin(x / 47 + seed * 2)
    for i in range(34):
        u = r.uniform(110, 890)
        v = float(np.interp(u, x, o)) + 8
        for w in (-16, 0, 15):
            b.fl(feder(u, v, -90 + w + r.uniform(-5, 5), r.uniform(34, 60), 9), [c[0], c[1]], linie=TUSCHE, b=1.8)
    b.fl(np.concatenate([zittern(np.stack([x, o], 1), seed, 1), [(960, g + 30), (40, g + 30)]]), list(c), linie=TUSCHE, b=4)
    for _ in range(int(y / 5)):
        u, v = r.uniform(110, 890), g - r.uniform(12, y - 24)
        for w in (-12, 0, 12):
            b.zug([(u, v), (u + w * .5, v - 13), (u + w, v - 23)], [3.2, 2.4, 1], l, .85, n=4)
    b.saum(5, PAPIER)
    b.korn(1.1, 611 + seed, .6)
    s.dazu(b, dick=.007)


WIESEN = {"gruen": (("#a9c86e", "#6d9f58", "#3f7850"), "#2c5a3e"), "sommer": (("#bcd070", "#7fae58", "#4a8450"), "#2f6440"), "herbst": (("#e6c878", "#c39a4c", "#8d6a2e"), "#6b4a20"), "nacht": (("#3c4a48", "#232c36", "#141a24"), "#0c1018"), "regen": (("#8fa888", "#5c8074", "#34564f"), "#24443f"), "abend": (("#6f9a78", "#3f6f66", "#244a54"), "#1c3a44")}


@teil
def eber7(s):
    d = .40
    g = boden(d)
    b = quer(d, g - 640, g + 10)
    drucke(b, setze(eber(), 540, g + 4, .74, 0, True, um=(470, 664)), linie=4.8)
    for i, x in enumerate((240, 420, 610, 800)):
        grasbueschel(b, x, g + 8, 8, 58, i + 3, breit=90)
    b.saum(6, PAPIER)
    b.korn(1, 621)
    s.dazu(b, dick=.010)


@teil
def zaun7(s):
    """Zaun aus gebündeltem Reisig (shibagaki)"""
    d = .50
    g = boden(d)
    b = quer(d, g - 420, g + 4)
    r = np.random.default_rng(3)
    for i, x in enumerate(range(150, 860, 37)):
        o = g - 300 + 20 * math.sin(i * 1.7)
        for _ in range(9):
            u = x + r.uniform(-20, 20)
            b.zug([(u, g + 6), (u + r.uniform(-7, 7), (g + o) / 2), (u + r.uniform(-14, 14), o + r.uniform(-34, 30))], [7, 5.5, 2], TUSCHE, 1, n=6)
            b.zug([(u, g + 6), (u + r.uniform(-5, 5), (g + o) / 2), (u + r.uniform(-10, 10), o + r.uniform(-24, 30))], [4.4, 3.6, 1.2], ("#b98450", "#9a6a40", "#7f5434")[r.integers(3)], 1, n=6)
    for y in (g - 80, g - 210):
        b.fl([(100, y - 14), (900, y - 14), (900, y + 14), (100, y + 14)], ["#d9c77c", "#a9a052", "#6f7a3a"], linie=TUSCHE, b=3.6)
        for x in range(170, 880, 74):
            b.lin([(x - 10, y - 17), (x + 10, y + 17)], 6, "#3a2a22", 1, False)
            b.lin([(x + 10, y - 17), (x - 10, y + 17)], 6, "#3a2a22", 1, False)
    b.saum(4, PAPIER)
    b.korn(1.1, 631)
    s.dazu(b, dick=.010)


@teil
def huette(s, d, x, k, dach, licht):
    """Strohgedecktes Bauernhaus auf einem kleinen Hügel"""
    g = boden(d)
    b = quer(d, g - 420 * k - 60, g + 4)
    y = g - 62
    b.fl([(x - 108 * k, y - 122 * k), (x + 108 * k, y - 122 * k), (x + 108 * k, y + 10), (x - 108 * k, y + 10)], ["#d9b680", "#a9804e"], linie=TUSCHE, b=3.6)
    for v in (-88, -36, 16, 58):
        b.fl([(x + v * k, y - 96 * k), (x + (v + 34) * k, y - 96 * k), (x + (v + 34) * k, y - 20 * k), (x + v * k, y - 20 * k)], licht, linie=TUSCHE, b=2.8)
        b.lin([(x + (v + 17) * k, y - 96 * k), (x + (v + 17) * k, y - 20 * k)], 1.8, TUSCHE, .8, False)
        b.lin([(x + v * k, y - 58 * k), (x + (v + 34) * k, y - 58 * k)], 1.8, TUSCHE, .8, False)
    f = zittern(np.concatenate([spline([(x - 176 * k, y - 96 * k), (x - 120 * k, y - 170 * k), (x - 72 * k, y - 262 * k)], 10), spline([(x + 72 * k, y - 262 * k), (x + 120 * k, y - 170 * k), (x + 176 * k, y - 96 * k)], 10), [(x + 150 * k, y - 84 * k), (x - 150 * k, y - 84 * k)]]), 4, .8)
    b.fl(f, list(dach), linie=TUSCHE, b=4.2)
    with b.nur(f):
        for i in range(34):
            u = -1 + i / 16.5
            b.lin([(x + u * 74 * k, y - 262 * k), (x + u * 170 * k, y - 84 * k)], 1.8, TUSCHE, .42, False)
    b.fl([(x - 88 * k, y - 282 * k), (x + 88 * k, y - 282 * k), (x + 80 * k, y - 250 * k), (x - 80 * k, y - 250 * k)], [dach[-1], "#3b2a22"], linie=TUSCHE, b=3.6)
    for v in (-60, -20, 20, 60):
        b.fl([(x + (v - 6) * k, y - 296 * k), (x + (v + 6) * k, y - 296 * k), (x + (v + 10) * k, y - 240 * k), (x + (v - 10) * k, y - 240 * k)], ["#a9804e", "#6b4a30"], ri=0, linie=TUSCHE, b=2.6)
    u = np.linspace(90, 910, 100)
    b.fl(np.concatenate([zittern(np.stack([u, g - 34 - 34 * np.exp(-((u - x) / 260) ** 2)], 1), 3, 1), [(960, g + 30), (40, g + 30)]]), ["#a9c86e", "#6d9f58"] if dach[0] == "#e0bf7c" else ["#4a5450", "#232c36"], linie=TUSCHE, b=4)
    b.saum(5, PAPIER)
    b.korn(1.1, 641)
    s.dazu(b, dick=.010)


# ---------------------------------------------------------------- 8 August: Chinaschilf
@teil
def gras8(s, v):
    d = (.18, .44, .32, .32)[v]
    g = boden(d)
    b = quer(d, 330, g + 4)
    r = np.random.default_rng(v + 2)
    halme = (((880, 640, -.30), (820, 520, -.36), (930, 480, -.26), (760, 380, -.44), (220, 440, .34), (280, 340, .42)),
             ((250, 560, .30), (340, 660, .24), (440, 520, .34), (560, 480, -.30), (680, 640, -.26), (790, 560, -.30), (850, 440, -.3)),
             ((300, 700, .26), (380, 860, .20), (470, 960, .16), (540, 800, .12), (690, 620, -.24), (770, 760, -.22), (820, 560, -.30), (230, 500, .3)),
             ((820, 900, -.26), (760, 760, -.34), (690, 620, -.40), (850, 700, -.22), (640, 480, -.3), (240, 420, .34)))[v]
    for i in range(26 if v else 18):  # lange Blätter
        x = r.uniform(190, 850) if v in (1, 2) else r.uniform(560, 850) if v == 3 else (r.uniform(700, 910) if i % 3 else r.uniform(180, 320))
        drucke(b, gras(x, g + 6, -90 + r.uniform(-24, 24), r.uniform(180, 420), 15, r.uniform(-.34, .34)), {"gras": ("#b9b468", "#4f6a3c")}, 3)
    for x, h, n in halme:
        drucke(b, susuki(x, g + 6, h, abs(n), 9, 1 if n > 0 else -1), linie=3.2)
        grasbueschel(b, x, g + 6, 7, 64, int(x), ("#c9bd70", "#6b7a3c"), 70)
    b.saum(4, PAPIER)
    b.korn(1, 701 + v)
    s.dazu(b, dick=.006)


@teil
def prospekt8(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#4a1626"), (.18, "#8f2430"), (.36, "#cf4630"), (.52, "#ea7c3e"), (.64, "#f3b060"), (1, "#f3b060")])
    for x0, x1, y, h in ((140, 420, 900, 34), (520, 860, 960, 40), (260, 640, 1010, 34)):
        b.fl(wolkenband(x0, x1, y, h), ["#f8c98a", "#ec9a58"], linie=TUSCHE, b=3)
    b.fl(np.concatenate([zittern(spline([(130, 1080), (300, 1010), (460, 1050), (640, 980), (860, 1040)], 22), 2, 1.4), [(860, 1300), (130, 1300)]]), ["#7a2c34", "#b5563c"], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def huegel8(s, v):
    """Der runde dunkle Hügel, über dem der Mond steht"""
    d = (.66, .78)[v]
    g = boden(d)
    b = quer(d, g - 460, g + 4)
    x = np.linspace(80, 920, 160)
    mx, h = ((560, 250), (330, 330))[v]
    o = g - 30 - h * np.exp(-((x - mx) / 300) ** 2)
    r = np.random.default_rng(v)
    p = np.concatenate([np.stack([x, o], 1), [(960, g + 30), (40, g + 30)]])
    for i in range(70):
        u = 110 + i * 11.4
        w = float(np.interp(u, x, o)) + 6
        b.fl(feder(u, w, -90 + r.uniform(-20, 20), r.uniform(16, 34), 7), ["#4f5a48", "#26313a"], linie=TUSCHE, b=1.6)
    b.fl(p, ["#46524a", "#28323a", "#171d28"] if v == 0 else ["#5c4a48", "#3a3038"], linie=TUSCHE, b=4)
    with b.nur(p):
        for i in range(150):
            u, w = r.uniform(110, 880), g - r.uniform(10, 300)
            for q in (-9, 0, 9):
                b.zug([(u, w), (u + q * .5, w - 11), (u + q, w - 19)], [2.6, 2, .8], "#8f9a78", .5, n=4)
    b.saum(5, PAPIER)
    b.korn(1.1, 711 + v, .6)
    s.dazu(b, dick=.008)


@teil
def mond8(s):
    d = .87
    b = quer(d, 300, 900)
    k = kreis(520, 610, 250, 200)
    b.fl(k, ["#ffffff", "#fff6d6", "#f8dfa0"], linie=TUSCHE, b=4.4)
    with b.nur(k):
        for x, y, r_ in ((440, 560, 70), (590, 520, 50), (560, 690, 84), (430, 720, 40), (650, 640, 34)):
            b.fl(zittern(kreis(x, y, r_, 60, .8), int(x), 2), "#f0d490", .34)
    b.saum(6, PAPIER)
    b.korn(1.1, 721, .5)
    s.dazu(b, dick=.006, licht=.35)


@teil
def gans8(s, i):
    d, x, y, k, dr, sch = ((.36, 420, 900, .44, 4, 0), (.50, 590, 640, .37, 0, 1), (.64, 700, 400, .30, -4, 1))[i]
    b = quer(d, y - 330, y + 330)
    drucke(b, setze(haltungen.gans() if sch else gans(0), x, y, k, dr, False, um=(420, 330)), {"koerper": ("#a98a68", "#6e533c"), "bauch": ("#fbf2dc", "#e4d2ae"), "hand": ("#5e4a3c", "#2f2420"), "arm": ("#7d6350", "#48362c"), "deck0": ("#a98f74", "#7d6350"), "deck1": ("#c4ac8c", "#9a7f64"), "bug": ("#cdb595", "#a1866a"), "schwanz": ("#7d6350", "#48362c"), "schnabel": ("#f0b04a", "#c8772a"), "bein": ("#f0b04a", "#c8772a"), "streif": "#4a382c"}, 4.2)
    b.saum(5, PAPIER)
    b.korn(.9, 731 + i)
    s.dazu(b, dick=.007)


# ---------------------------------------------------------------- 9 September: Chrysantheme
KIKU = {"gelb": {"kiku0": ("#fbd04a", "#e09a20"), "kiku1": ("#fddb6a", "#eaad34"), "kiku2": ("#ffe794", "#f3c450"), "kiku3": ("#fff0b4", "#f8d67a")},
        "weiss": {"kiku0": ("#ffffff", "#e6dccb"), "kiku1": ("#ffffff", "#efe6d6"), "kiku2": ("#ffffff", "#f6efe2"), "kiku3": ("#fffbe8", "#f6e6b8")},
        "rot": {"kiku0": ("#d8432f", "#9c2320"), "kiku1": ("#e4573c", "#b32c24"), "kiku2": ("#ee7450", "#c93e2c"), "kiku3": ("#f7a06a", "#dc5c38")}}


def kikustaude(b, blueten, laub_, g, seed, linie=3.8):
    """blueten: [(x, y, r, Farbe)], laub_: [(x, y, Richtung, Länge)]; die Blätter sitzen an den Stängeln"""
    r = np.random.default_rng(seed)
    for x, y, q, _ in blueten:
        b.fl(rohr([(x * .8 + b.mitte * .2, g + 8), (x * .95 + b.mitte * .05, (y + g) / 2 + 30), (x, y)], [15, 13, 10], 12), ["#8a9a54", "#4f6a38"], ri=0, linie=TUSCHE, b=3.2)
    for x, y, w, l in laub_:
        drucke(b, kikulaub(x, y, w, l), linie=linie)
    for x, y, q, f in blueten:
        drucke(b, chrysantheme(x, y, q, r.uniform(0, 18), ((1, 0), (0, .92))), KIKU[f], linie * .9)


def kikublaetter(blueten, g, mitte, seed, l=112):
    """Blätter links und rechts an jedem Stängel"""
    r, aus = np.random.default_rng(seed), []
    for x, y, q, _ in blueten:
        n = max(2, int((g - y - q) / 74))
        for i in range(n):
            v = y + q + (g - y - q) * (i + .5) / n
            u = (x * .95 + mitte * .05) + (x * .8 + mitte * .2 - x * .95 - mitte * .05) * max(0, (v - (y + g) / 2) / ((g - y) / 2))
            s_ = 1 if i % 2 else -1
            for t in (s_, -s_)[:2 if i > 0 else 1]:
                aus.append((u, v, (90 - t * r.uniform(62, 100)), l * r.uniform(.8, 1.12)))
    return aus


@teil
def kiku9(s, v):
    d = (.20, .50, .34, .33, .20)[v]
    g = boden(d)
    bl = ([(790, g - 390, 116, "gelb"), (620, g - 210, 96, "weiss"), (890, g - 190, 84, "rot"), (230, g - 170, 86, "rot")],
          [(270, g - 500, 82, "weiss"), (420, g - 360, 78, "gelb"), (700, g - 560, 86, "rot"), (800, g - 420, 76, "weiss")],
          [(330, g - 780, 124, "gelb"), (650, g - 840, 118, "weiss"), (520, g - 540, 138, "rot"), (790, g - 560, 104, "gelb"), (270, g - 460, 100, "weiss")],
          [(270, g - 620, 116, "rot"), (520, g - 760, 126, "weiss"), (780, g - 640, 118, "gelb"), (640, g - 420, 112, "rot"), (380, g - 370, 104, "gelb")],
          [(820, g - 470, 110, "gelb"), (900, g - 250, 88, "weiss"), (720, g - 230, 84, "rot")])[v]
    b = quer(d, g - 1010 if v in (2, 3) else g - 700, g + 4)
    b.mitte = (640, 520, 520, 520, 800)[v]
    kikustaude(b, bl, kikublaetter(bl, g, b.mitte, v), g, v)
    for i in range(4 if v != 4 else 2):
        grasbueschel(b, (240 + i * 190) if v != 4 else 760 + i * 120, g + 6, 8, 60, i + v * 7, breit=90)
    b.saum(6, PAPIER)
    b.korn(1, 801 + v)
    s.dazu(b, dick=.008)


@teil
def prospekt9(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#3a5a6a"), (.2, "#8a9a86"), (.36, "#dcc988"), (.50, "#f8e6a8"), (.62, "#f3cf86"), (1, "#dcae5a")])
    for x0, x1, y, h in ((130, 470, 440, 46), (360, 860, 500, 52), (130, 330, 560, 38), (600, 860, 610, 40)):
        b.fl(wolkenband(x0, x1, y, h), ["#fdf3cf", "#efd796"], linie=TUSCHE, b=3)
    for i, (p, c) in enumerate((([(140, 910), (280, 800), (400, 850), (540, 730), (680, 840), (850, 780)], ["#8a9470", "#d3c488"]), ([(140, 1010), (320, 940), (520, 985), (700, 920), (850, 960)], ["#a37a3c", "#d9ae5c"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    for i in range(18):
        x = 146 + i * 40
        kirschwolke(b, x, 1030 + 10 * math.sin(i * 2.3), 32, 26, i, (("#d98a3c", "#a8582a") if i % 3 == 0 else ("#c9a848", "#8a7430")), 0)
    b.fl([(130, 1052), (860, 1052), (860, 1300), (130, 1300)], ["#d9c47a", "#b5964c"], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


@teil
def zaun9(s):
    """Gittertor aus gespaltenem Bambus, über Kreuz gebunden (yotsume-gaki)"""
    d = .60
    g = boden(d)
    b = quer(d, g - 560, g + 4)
    bambus = ["#d9c77c", "#a9a052", "#6f7a3a"]
    for i, x in enumerate(range(150, 880, 88)):
        b.fl([(x - 11, g - 480), (x + 11, g - 486), (x + 11, g + 6), (x - 11, g + 6)], bambus, ri=0, linie=TUSCHE, b=3.4)
        for y in (g - 390, g - 250, g - 110):
            b.lin([(x - 11, y + i % 3 * 16), (x + 11, y + i % 3 * 16)], 2.8, TUSCHE, .8, False)
    for y in (g - 420, g - 300, g - 180, g - 60):
        b.fl([(90, y - 10), (900, y - 10), (900, y + 10), (90, y + 10)], bambus, linie=TUSCHE, b=3.2)
        for x in range(150, 880, 88):
            b.lin([(x - 10, y - 13), (x + 10, y + 13)], 5.4, "#3a2a22", 1, False)
            b.lin([(x + 10, y - 13), (x - 10, y + 13)], 5.4, "#3a2a22", 1, False)
    b.saum(4, PAPIER)
    b.korn(1.1, 811)
    s.dazu(b, dick=.010)


@teil
def schale9(s):
    """Rote Lackschale mit dem Zeichen für langes Leben auf einem Opfertischchen (sanbō)"""
    d = .36
    g = boden(d)
    b = quer(d, g - 660, g + 4)
    x = 440
    holz = ["#f3dcae", "#d9b67c"]
    b.fl([(x - 150, g - 250), (x + 150, g - 250), (x + 128, g + 4), (x - 128, g + 4)], holz, ri=0, linie=TUSCHE, b=4.6)
    for i in range(7):
        y = g - 226 + i * 34
        b.lin([(x - 140 + i * 2, y), (x + 140 - i * 2, y)], 1.6, "#a9804e", .55, False)
    b.fl(np.concatenate([kreis(x, g - 130, 50, 40, 1.0), ]), ["#6b4a30", "#8a6240"], linie=TUSCHE, b=4)
    b.fl(spline([(x - 30, g - 120), (x - 8, g - 176), (x + 30, g - 150), (x + 34, g - 110), (x, g - 96)], 8, True), ["#4a3020", "#5e4028"])
    b.fl([(x - 236, g - 300), (x + 236, g - 300), (x + 216, g - 246), (x - 216, g - 246)], holz, linie=TUSCHE, b=4.6)
    b.fl([(x - 250, g - 322), (x + 250, g - 322), (x + 236, g - 296), (x - 236, g - 296)], ["#fbeccb", "#e6c890"], linie=TUSCHE, b=4)
    T = schale(x, g - 474, 212, 0)
    drucke(b, T, {"schale": ("#e4432f", "#b3241c"), "schale2": ("#c22c20", "#7a120e"), "fussring": ("#a8221a", "#6a100c"), "schaleinnen": ("#c22c20", "#ea5a40"), "sake": ("#fff6dc", "#f0dca8")}, 5)
    for t in schrift("kotobuki", x, g - 460, 124, 128):
        q = np.asarray(t.p) * [1, .56] + [0, (g - 460) * .44]
        b.fl(q, "#a8221a")
    b.lin(spline([(x - 182, g - 494), (x - 90, g - 540), (x + 20, g - 552)], 14), 5, "#ffffff", .75, False)
    b.saum(6, PAPIER)
    b.korn(.9, 821)
    s.dazu(b, dick=.012)


@teil
def bach(s, d, hoehe, satz, seed):
    """Ein Bach zwischen den Kulissen: flaches Wellenbrett mit gleichlaufenden Linien"""
    g = boden(d)
    b = quer(d, g - hoehe - 40, g + 4)
    c, l = {"blau": (["#4d8fb4", "#2f6a9a", "#1f4a7a"], "#eaf3ee"), "grau": (["#6f8a9c", "#4a6680", "#304860"], "#d9e4ea"), "herbst": (["#5f9ab0", "#3a7294", "#25506f"], "#f3ead0")}[satz]
    x = np.linspace(60, 920, 240)
    o = g - hoehe + 12 * np.sin(x / 70 + seed) + 7 * np.sin(x / 31)
    p = np.concatenate([np.stack([x, o], 1), [(960, g + 30), (20, g + 30)]])
    b.fl(p, c, linie=TUSCHE, b=4)
    with b.nur(p):
        for i in range(1, int(hoehe / 15) + 2):
            y = o + i * 15 + 6 * np.sin(x / (44 + i * 3) + i * 1.3 + seed)
            b.lin(np.stack([x, y], 1), 3.4, l, .9, False)
            if i % 2:
                b.lin(np.stack([x, y + 6], 1), 1.7, TUSCHE, .4, False)
        for cx, cy, q in ((280, .5, 40), (620, .35, 46), (790, .7, 34)):  # Wirbel
            t = np.linspace(0, 1, 90)
            r_ = q * t
            m = np.stack([cx + r_ * np.cos(t * 13) * 1.5, g - hoehe * cy + r_ * np.sin(t * 13) * .62], 1)
            b.fl(kreis(cx, g - hoehe * cy, q * 1.05, 40, .62 / 1.5 * 1.5) * [1.0, 1.0], c[1])
            b.lin(m, 3.4, l, 1, False)
    b.saum(4, PAPIER)
    b.korn(1.1, 831 + seed, .7)
    s.dazu(b, dick=.007)


# ---------------------------------------------------------------- 10 Oktober: Ahorn
LAUBROT = {"ahorn": ("#f0593a", "#b8231f"), "rippe": "#ffd9a0", "stiel": "#7a2a20"}
LAUBGOLD = {"ahorn": ("#fbc04a", "#dd7a22"), "rippe": "#fff0c0", "stiel": "#8a4a20"}
LAUBGRUEN = {"ahorn": ("#c9bc50", "#7f8a34"), "rippe": "#f6f0c0", "stiel": "#5a6a30"}


def ahorn(x, y, r, dreh=0, farbe=0):
    return ahornblatt(x, y, r * 1.12, 90 + dreh)


@teil
def zweige10(s, reihe):
    d = (.14, .27)[reihe]
    b = quer(d, 40, 640)
    r = np.random.default_rng(10 + reihe)
    stangen = ([(212, 180), (322, 250), (440, 200), (556, 270), (676, 230), (790, 350), (896, 320)], [(262, 270), (384, 330), (506, 290), (630, 370), (748, 420), (842, 400)])[reihe]
    for i, (x, l) in enumerate(stangen):
        c = spline([(x, 40), (x + r.uniform(-14, 14), 40 + l * .5), (x + r.uniform(-14, 14), 40 + l)], 20)
        b.fl(rohr(c[::7], [9, 7, 5][:len(c[::7])] + [4] * max(0, len(c[::7]) - 3), 8, rund=True), ["#8f5f40", "#5a3829"], linie=TUSCHE, b=2.8)
        n = max(3, int(l / 44))
        for j in range(n):
            q = c[min(int((j + .6) / n * len(c)), len(c) - 1)]
            v = (-1) ** (i + j)
            g = (62, 48)[reihe] * r.uniform(.8, 1.1)
            drucke(b, ahornblatt(q[0] + v * g * .5, q[1] + g * .2, g, 90 - v * r.uniform(20, 60)), (LAUBROT, LAUBROT, LAUBGOLD, LAUBROT, LAUBGRUEN)[r.integers(5)], 3)
    b.saum(4, PAPIER)
    b.korn(1, 901 + reihe)
    s.dazu(b, dick=.006)


@teil
def prospekt10(s):
    b = himmel()
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#1f4a62"), (.2, "#5a8a94"), (.36, "#c3cfae"), (.50, "#f6e4b4"), (.62, "#f3c58c"), (1, "#e09a5c")])
    for i, (p, c) in enumerate((([(140, 860), (270, 720), (380, 800), (520, 650), (640, 780), (740, 700), (850, 800)], ["#5f7f94", "#b3bca0"]), ([(140, 980), (300, 860), (440, 920), (600, 820), (760, 900), (850, 860)], ["#8a4a34", "#d08a4c"]))):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), c, linie=TUSCHE, b=3)
    r = np.random.default_rng(9)
    for x, y, w in sorted([(r.uniform(150, 830), r.uniform(910, 1080), r.uniform(40, 70)) for _ in range(28)], key=lambda q: q[1]):
        kirschwolke(b, x, y, w, w * .6, int(x), (("#e8603c", "#a82a22"), ("#f3a040", "#c4642a"), ("#c9b04c", "#8a7a34"), ("#e8603c", "#a82a22"))[int(x) % 4], 0)
    b.fl(np.concatenate([spline([(130, 1120), (300, 1092), (480, 1116), (680, 1088), (860, 1112)], 20), [(860, 1300), (130, 1300)]]), ["#d9b45c", "#a87c38"], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.8)


def ahornzweige(b, aeste, blaetter, seed, fuss=True):
    r = np.random.default_rng(seed)
    zweige = [z for z in (zweig_zu(q[:2], aeste, 10, 5, .10, 260) for q in blaetter) if z]
    geaest(b, aeste + zweige, fuss=fuss)
    for i, (x, y, g) in enumerate(blaetter):
        for k in range(2):
            w = r.uniform(30, 150) if k == 0 else r.uniform(-20, 200)
            drucke(b, ahornblatt(x + k * r.uniform(-30, 30), y + k * r.uniform(-10, 40), g * (1 - .2 * k), w), (LAUBROT, LAUBROT, LAUBGOLD, LAUBROT)[(i + k * 2) % 4], 3.2)


@teil
def baum10(s, v):
    """Ahorn: 0 rechts hinten, 1 groß vorn, 2 von rechts vorn übers Wasser"""
    d = (.56, .33, .33)[v]
    g = boden(d)
    b = quer(d, 330, g + 6)
    if v == 0:
        ahornzweige(b, [([(790, g + 6), (764, g - 210), (806, g - 430), (770, g - 650)], [90, 68, 48, 20]), ([(780, g - 390), (690, g - 520), (570, g - 570)], [38, 24, 8]), ([(790, g - 470), (840, g - 600), (836, g - 740)], [30, 20, 8])], [(560, g - 570, 66), (640, g - 540, 62), (620, g - 660, 60), (710, g - 590, 64), (690, g - 720, 62), (770, g - 700, 66), (836, g - 750, 60), (830, g - 620, 60), (720, g - 460, 54), (780, g - 820, 58), (650, g - 440, 50)], 3)
    elif v == 1:
        ahornzweige(b, [([(300, g + 6), (340, g - 220), (440, g - 400), (420, g - 640), (520, g - 830)], [126, 96, 74, 50, 18]), ([(430, g - 390), (590, g - 520), (740, g - 520), (850, g - 600)], [54, 36, 22, 8]), ([(430, g - 620), (320, g - 720), (240, g - 730)], [34, 22, 8]), ([(630, g - 530), (690, g - 660), (680, g - 800)], [28, 18, 8])], [(850, g - 610, 82), (760, g - 560, 78), (790, g - 450, 74), (660, g - 450, 78), (680, g - 810, 80), (740, g - 700, 76), (600, g - 690, 72), (530, g - 850, 80), (430, g - 790, 76), (236, g - 740, 78), (320, g - 820, 74), (320, g - 620, 70), (560, g - 580, 68), (840, g - 760, 70)], 5)
    else:
        ahornzweige(b, [([(900, g - 300), (780, g - 440), (640, g - 480), (480, g - 560), (330, g - 540)], [74, 56, 40, 24, 8]), ([(760, g - 450), (700, g - 600), (600, g - 720), (560, g - 850)], [40, 28, 18, 7]), ([(860, g - 350), (840, g - 560), (800, g - 760)], [44, 28, 9])], [(320, g - 540, 82), (410, g - 600, 78), (440, g - 480, 74), (540, g - 610, 76), (560, g - 860, 80), (640, g - 770, 76), (500, g - 740, 72), (700, g - 660, 72), (620, g - 420, 70), (800, g - 780, 80), (840, g - 650, 74), (740, g - 860, 70), (760, g - 540, 66), (720, g - 370, 72), (850, g - 460, 68)], 8, False)
    b.saum(5, PAPIER)
    b.korn(1.1, 911 + v, .6)
    s.dazu(b, dick=.009)


@teil
def hirsch10(s):
    d = .40
    g = boden(d)
    b = quer(d, g - 900, g + 10)
    drucke(b, setze(hirsch(), 470, g + 4, .76, 0, False, um=(440, 1030)), {"fell": ("#c98a4c", "#8f5228"), "fell2": ("#9a6236", "#63391f"), "bauch": ("#fbeed0", "#e0c698"), "latz": ("#fbeed0", "#e6d0a4"), "schnauze": ("#f3dfb8", "#d9b888"), "geweih": ("#d9b888", "#8f6a42"), "tupfen": "#fff6dc", "wedelw": ("#ffffff", "#eadfc4"), "wedelr": ("#b87844", "#8f5228")}, 4.8)
    for i, x in enumerate((220, 380, 560, 720)):
        grasbueschel(b, x, g + 8, 7, 48, i + 3, ("#e0c070", "#94702e"), 80)
    b.saum(6, PAPIER)
    b.korn(1, 921)
    s.dazu(b, dick=.010)


@teil
def fall10(s):
    """Wasserfall zwischen Felsen"""
    d = .74
    g = boden(d)
    b = quer(d, 400, g + 4)
    fels = ["#8f9aa0", "#5a6878", "#36445a"]
    x = 520
    b.fl([(x - 74, 470), (x + 74, 470), (x + 92, g + 6), (x - 92, g + 6)], ["#dbeaf0", "#8fbcd4", "#5a94b8"], linie=TUSCHE, b=4)
    r = np.random.default_rng(2)
    for i in range(17):
        u = -1 + i / 8
        y = np.linspace(470, g, 40)
        b.lin(np.stack([x + u * (72 + 18 * (y - 470) / (g - 470)) + 2 * np.sin(y / 40 + i), y], 1), 3.4 if i % 3 else 5.4, "#ffffff" if i % 2 == 0 else "#2f5f8a", .95 if i % 2 == 0 else .6, False)
    for v in (-1, 1):
        k = spline([(x + v * 64, 440), (x + v * 90, 520), (x + v * 62, 640), (x + v * 104, 760), (x + v * 76, 900), (x + v * 120, 1030), (x + v * 84, 1140), (x + v * 110, g + 10)], 14)
        a = spline([(x + v * 520, g + 10), (x + v * 470, 700), (x + v * 330, 560), (x + v * 240, 470), (x + v * 130, 420), (x + v * 64, 440)], 14)
        f = zittern(np.concatenate([k, a]), 5 + v, 2)
        b.fl(f, fels, linie=TUSCHE, b=4.6)
        with b.nur(f):
            for j in range(9):
                p = np.array([x + v * r.uniform(120, 330), r.uniform(560, g - 60)])
                b.zug([p, p + [v * r.uniform(-30, 40), r.uniform(50, 80)], p + [v * r.uniform(-10, 60), r.uniform(110, 170)]], [6, 4, 1.5], TUSCHE, .8)
            for j in range(8):
                b.fl(kreis(x + v * r.uniform(110, 330), r.uniform(560, g - 60), r.uniform(26, 48), 30, .4), ["#9aab60", "#5a7a48"], .85)
    for i in range(9):  # Gischt
        kx = x - 150 + i * 38
        b.fl(kreis(kx, g - 6 - 10 * math.sin(i * 1.9), 34, 30), ["#ffffff", "#cfe2ec"], linie=TUSCHE, b=3)
    b.saum(5, PAPIER)
    b.korn(1.1, 931)
    s.dazu(b, dick=.012)


@teil
def treiblaub(s):
    """Ahornblätter, die auf dem Wasser treiben, wie im Gedicht vom Fluss Tatsuta"""
    b = Bogen(0, 0, 0, 1200, 1100, 1)
    r = np.random.default_rng(6)
    for i in range(34):
        x, y = r.uniform(90, 1110), r.uniform(70, 1030)
        c, l = np.array([x, y]), 78 * r.uniform(.8, 1.15)
        drucke(b, ahornblatt(x, y, l, r.uniform(0, 360)), (LAUBROT, LAUBGOLD, LAUBROT)[i % 3], 3.6)
    b.korn(1, 941)
    s.dazu(b, liegend(b, -.45, .45, .06, .93, .006), wirft=.7, dick=.0)


# ---------------------------------------------------------------- 11 November: Weide
@teil
def zweige11(s, reihe):
    d = (.13, .28)[reihe]
    b = quer(d, 40, 980)
    r = np.random.default_rng(11 + reihe)
    if reihe == 0:
        zw = [(206, 380), (262, 250), (330, 330), (560, 210), (660, 300), (742, 430), (806, 620), (862, 760), (916, 700)]
    else:
        zw = [(240, 480), (320, 420), (420, 330), (530, 360), (640, 470), (724, 640), (790, 820), (850, 700)]
    for x, l in zw:
        drucke(b, weide(x, 40, l, r.uniform(-.05, .05), 62 if reihe == 0 else 52), {"weide": ("#b9cf74", "#5a8a48"), "stiel": "#5a6a38"}, 2.9)
    b.saum(3, PAPIER)
    b.korn(1, 1001 + reihe)
    s.dazu(b, dick=.005)


@teil
def baum11(s):
    """Stamm der Weide rechts hinten"""
    d = .55
    g = boden(d)
    b = quer(d, 330, g + 6)
    geaest(b, [([(800, g + 6), (776, g - 200), (820, g - 420), (780, g - 640), (800, g - 900)], [110, 84, 70, 54, 40]), ([(806, g - 480), (730, g - 640), (640, g - 760), (560, g - 780)], [46, 34, 24, 10])], ["#8a7458", "#6b5844", "#453a34"])
    r = np.random.default_rng(4)
    for x, y, l in ((566, g - 782, 420), (620, g - 772, 520), (680, g - 720, 420), (740, g - 640, 440), (810, g - 860, 640), (850, g - 860, 560), (770, g - 800, 380)):
        drucke(b, weide(x, y, l, r.uniform(-.05, .05), 50), {"weide": ("#a9c06a", "#4f7f48"), "stiel": "#5a6a38"}, 2.7)
    b.saum(4, PAPIER)
    b.korn(1.1, 1011, .6)
    s.dazu(b, dick=.008)


@teil
def prospekt11(s, nacht):
    b = himmel()
    if nacht:
        b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#12141f"), (.25, "#2a2740"), (.45, "#4a3c5e"), (.60, "#6b5270"), (1, "#3a3348")])
    else:
        b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#3a4a5e"), (.2, "#6f8494"), (.38, "#a9b9ba"), (.54, "#d3d6c8"), (.64, "#c3c8b8"), (1, "#8f9f98")])
    berge = ((["#2a2a40", "#4a4260"], ["#1f2434", "#353550"]) if nacht else (["#7f94a4", "#b9c4c2"], ["#5a7a7a", "#93a898"]))
    for i, p in enumerate(([(140, 940), (300, 850), (440, 900), (600, 810), (740, 890), (850, 850)], [(140, 1040), (320, 980), (520, 1015), (700, 955), (850, 990)])):
        b.fl(np.concatenate([zittern(spline(p, 22), i + 3, 1.4), [(860, 1300), (130, 1300)]]), berge[i], linie=TUSCHE, b=3)
    b.korn(1.2, 70, .55)
    s.dazu(b, wirft=0, fein=.7)


@teil
def regen(s, d, farbe, dicht, schraeg=.10):
    """Regen aus feinen Strichen; zieht in der Großansicht nach unten. Oben und unten passt der Bogen an sich selbst"""
    b = quer(d, 60, 1500, 40)
    r = np.random.default_rng(int(d * 100))
    x0, y0, x1, y1 = b.kasten
    for _ in range(dicht):
        x, y, l = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(70, 190)
        for v in (0, y0 - y1):
            b.lin([(x, y + v), (x - l * schraeg, y + v + l)], r.uniform(1.6, 2.8), farbe, .62, False)
    s.dazu(b, art=6, wirft=0, licht=.55 / d ** .3, ganz=True, fein=.8)


DICHTER = {"schirm": ("#d8402c", "#a8261e"), "schirm2": ("#fbeecb", "#e6cf9c"), "knauf": "#231d20", "fuss": "#fbf6ea", "geta": ("#8f5f40", "#5a3829"), "hose": ("#7a6ac0", "#43377e"), "falte": "#2a2450", "gewand": ("#f0a63c", "#c8702a"), "gewand2": ("#cf7c30", "#9a4f20"), "guertel": ("#3f7f6a", "#245a4c"), "kragen": ("#ffffff", "#ece2cc"),
           "saum": ("#3f7f6a", "#245a4c"), "haut": ("#fbe6cc", "#f0cda8"), "haar": "#1c1a1e", "ohr2": "#f0cda8", "hut": ("#38323c", "#17141a"), "hutband": "#4a4450", "braue2": "#1c1a1e", "lid": "#1c1a1e", "mund": "#c23a30", "bart": "#1c1a1e", "stock": "#6b4630"}


@teil
def dichter11(s):
    """Ono no Michikaze unter dem Schirm"""
    d = .42
    g = boden(d)
    b = quer(d, g - 900, g + 8)
    drucke(b, setze(dichter(), 480, g + 2, .77, 0, True, um=(330, 1026)), DICHTER, 4.4)
    b.saum(6, PAPIER)
    b.korn(.9, 1021)
    s.dazu(b, dick=.010)


@teil
def frosch11(s):
    """Der Frosch, der nach dem Weidenzweig springt, bis er ihn erwischt; davor ein Stein im Bach"""
    d = .28
    g = boden(d)
    b = quer(d, g - 480, g + 4)
    f = zittern(spline([(640, g + 6), (660, g - 28), (730, g - 66), (820, g - 76), (890, g - 44), (910, g + 6)], 14), 2, 1.6)
    b.fl(f, ["#a9b0b4", "#66768a", "#3c485c"], linie=TUSCHE, b=4.4)
    b.fl(kreis(770, g - 66, 74, 40, .24), ["#8fae5c", "#547a48"], .95)
    drucke(b, setze(frosch(), 752, g - 236, .58, 0, True, um=(200, 220)), {"frosch": ("#94c45c", "#4f8a3c"), "frosch2": ("#6fa04a", "#3a6e34"), "froschbauch": ("#fbf6d0", "#e0dca0"), "froschfleck": "#3f6a2c", "auge": "#17151b", "maul": "#2a3a1c"}, 4)
    for x, q in ((330, 1), (420, 2)):
        grasbueschel(b, x, g + 4, 8, 90, q, ("#9ab46a", "#4a6f50"), 80)
    b.saum(5, PAPIER)
    b.korn(1, 1031)
    s.dazu(b, dick=.008)


@teil
def schwalbe11(s):
    d = .36
    b = quer(d, 380, 1330)
    drucke(b, setze(schwalbe(), 512, 900, .74, 0, False, um=(440, 380)), {"hand": ("#3a4a86", "#1a2350"), "arm": ("#44569a", "#232e64"), "deck0": ("#5a70b4", "#34448a"), "deck1": ("#7088c8", "#44569a"), "bug": ("#5a70b4", "#2c3a78"), "schwanz": ("#2f3e78", "#161d40"), "koerper": ("#3a4a86", "#1a2350"), "bauch": ("#fffaf0", "#ecdcc0"), "kehle": ("#ee5a3a", "#b82a20"), "schnabel": ("#4a4450", "#231d20")}, 4.4)
    b.saum(6, PAPIER)
    b.korn(.9, 1041)
    s.dazu(b, dick=.008)


@teil
def wolken11(s, i):
    """Gewitterwolken mit gerollten Rändern"""
    d, y, h = ((.20, 330, 190), (.46, 470, 210))[i]
    b = quer(d, 40, y + h + 60)
    x = np.linspace(40, 940, 300)
    farben = (["#5a4c74", "#3a3250", "#221f34"], ["#463c60", "#2e2a46", "#1c1a2e"])[i]
    knollen = [(150 + j * 116 + (i * 50), y + 46 * math.sin(j * 1.9 + i) + (60 if j > 4 else 0), 96 + 18 * math.sin(j * 2.7)) for j in range(8)]
    b.fl([(20, 40), (960, 40), (960, y + 40), (20, y + 30)], farben)
    for u, v, q in sorted(knollen, key=lambda k: -k[1]):
        b.fl(kreis(u, v, q, 70), farben, linie=TUSCHE, b=4.4)
        t = np.linspace(0, 1, 60)
        for k, a in ((1, 0), (.8, 1.2)):
            m = np.stack([u + q * .74 * k * (1 - t * .8) * np.cos(t * 7 + a), v + q * .74 * k * (1 - t * .8) * np.sin(t * 7 + a)], 1)
        b.lin(m, 4, "#8f82ac", .9, False)
    b.fl([(20, 40), (960, 40), (960, y - 50), (20, y - 60)], farben[0])
    b.saum(5, "#cfc4dc")
    b.korn(1.1, 1051 + i, .6)
    s.dazu(b, dick=.008)


@teil
def blitz11(s):
    d = .60
    g = boden(d)
    b = quer(d, 380, g + 8)
    p = [(600, 380), (460, 730), (560, 712), (400, 1010), (500, 990), (330, g + 4), (640, 900), (534, 922), (700, 640), (590, 662), (740, 380)]
    b.fl(p, ["#fffbe0", "#ffe26a", "#f6b22c"], linie=TUSCHE, b=5)
    b.fl([(640, 400), (520, 690), (610, 672), (470, 950), (560, 930), (420, g - 170), (600, 880), (500, 902), (650, 620), (560, 640), (700, 400)], "#fffef2", .9)
    b.saum(6, "#fff3c0")
    s.dazu(b, dick=.010, licht=.92)


@teil
def trommel11(s):
    """Die Trommel des Donnergotts mit dem Zeichen der drei Wirbel"""
    d = .34
    g = boden(d)
    b = quer(d, g - 470, g + 4)
    x, y, q = 690, g - 226, 196
    b.fl(kreis(x, y, q, 90), ["#d8402c", "#9a2018"], linie=TUSCHE, b=5)
    for i in range(20):
        w = i * math.tau / 20
        b.fl(kreis(x + (q - 21) * math.cos(w), y + (q - 21) * math.sin(w), 10, 18), ["#fbe6a0", "#c9943c"], linie=TUSCHE, b=2.4)
    b.fl(kreis(x, y, q - 44, 80), ["#fffaf0", "#ecdcc0"], linie=TUSCHE, b=4.4)
    for t in tomoe(x, y, q - 58, 3, 20):
        b.fl(t.p, ["#2a2630", "#17131a"])
    for v in (-1, 1):  # Ständer
        b.fl(rohr([(x + v * 90, y + q - 26), (x + v * 150, g + 4)], [26, 30], 8), ["#3a3038", "#17131a"], ri=0, linie=TUSCHE, b=4)
    b.fl([(x - 190, g - 24), (x + 190, g - 24), (x + 190, g + 4), (x - 190, g + 4)], ["#3a3038", "#17131a"], linie=TUSCHE, b=4)
    b.saum(6, PAPIER)
    b.korn(1, 1061)
    s.dazu(b, dick=.016)


# ---------------------------------------------------------------- 12 Dezember: Paulownie
KIRI = {"glocke": ("#b9a0ea", "#7452b8"), "glocke2": ("#5a3a99", "#3a2470"), "kelch": ("#b98a4a", "#7a5428"), "knospe": ("#e0b86a", "#a97a34"), "stiel": "#7a5428", "blatt": ("#7fb068", "#1f5a45"), "rippe": "#e3e6b4", "ader": "#b4cc90"}


def kiristaude(b, rispen, blaetter, aeste, linie=4.):
    """rispen: [(x, y, Höhe, r)] mit dem Fuß bei y, blaetter: [(x, y, r, Richtung)]"""
    geaest(b, aeste)
    for x, y, h, r in rispen:
        drucke(b, rispe(x, y, h, 3, r), KIRI, linie * .8)
    for x, y, r, w in blaetter:
        drucke(b, paulownienblatt(x, y, r, w), KIRI, linie)


@teil
def kiri12(s, v):
    d = (.22, .34, .33, .33, .52)[v]
    g = boden(d)
    b = quer(d, 190 if v else g - 640, g + 6)
    if v == 0:  # vorn unten, unter dem Phönix
        kiristaude(b, [(790, g - 190, 250, 32), (530, g - 120, 200, 27), (250, g - 170, 240, 31)], [(700, g - 140, 104, 160), (870, g - 160, 104, 40), (790, g - 150, 126, 92), (470, g - 96, 84, 150), (580, g - 90, 84, 40), (250, g - 130, 110, 96), (180, g - 150, 80, 190), (330, g - 140, 84, 10)], [([(790, g + 6), (786, g - 90), (790, g - 180)], [52, 36, 24]), ([(530, g + 6), (526, g - 60), (530, g - 120)], [36, 26, 18]), ([(250, g + 6), (252, g - 100), (250, g - 180)], [40, 28, 18])])
    elif v == 1:
        kiristaude(b, [(500, g - 560, 470, 50), (280, g - 460, 350, 42), (740, g - 470, 370, 43)], [(330, g - 330, 170, 175), (690, g - 340, 170, 5), (400, g - 440, 150, 140), (610, g - 440, 150, 40), (500, g - 380, 210, 90), (240, g - 410, 110, 200), (800, g - 420, 110, -20)], [([(500, g + 6), (510, g - 200), (500, g - 540)], [96, 66, 30]), ([(506, g - 230), (380, g - 350), (280, g - 460)], [40, 28, 16]), ([(508, g - 240), (640, g - 350), (740, g - 460)], [40, 28, 16])])
    elif v == 2:
        kiristaude(b, [(290, g - 560, 390, 45), (545, g - 330, 270, 36), (800, g - 560, 390, 45)], [(290, g - 390, 180, 96), (215, g - 480, 110, 170), (375, g - 470, 110, 10), (545, g - 210, 160, 90), (800, g - 390, 180, 84), (715, g - 470, 110, 170), (860, g - 480, 90, 10), (420, g - 290, 100, 150), (670, g - 290, 100, 30)], [([(550, g + 6), (548, g - 130), (545, g - 320)], [96, 64, 24]), ([(545, g - 90), (400, g - 230), (290, g - 560)], [52, 40, 20]), ([(552, g - 100), (700, g - 240), (800, g - 560)], [52, 40, 20])])
    elif v == 3:
        kiristaude(b, [(420, g - 660, 440, 48), (690, g - 540, 420, 46), (240, g - 400, 300, 38)], [(420, g - 470, 200, 94), (320, g - 580, 130, 175), (520, g - 590, 130, 5), (700, g - 370, 190, 88), (610, g - 470, 120, 165), (800, g - 460, 130, 15), (240, g - 260, 140, 100), (350, g - 300, 110, 30), (560, g - 250, 120, 120)], [([(400, g + 6), (430, g - 220), (420, g - 640)], [98, 70, 26]), ([(426, g - 190), (600, g - 320), (690, g - 540)], [48, 36, 20]), ([(420, g - 150), (300, g - 260), (240, g - 400)], [40, 28, 16])])
    else:
        kiristaude(b, [(250, g - 460, 330, 38), (800, g - 520, 360, 40)], [(250, g - 330, 140, 96), (330, g - 380, 100, 20), (190, g - 390, 90, 180), (800, g - 370, 150, 92), (710, g - 430, 100, 165), (860, g - 440, 80, 10), (300, g - 190, 110, 60), (740, g - 200, 120, 120)], [([(270, g + 6), (262, g - 200), (250, g - 450)], [60, 42, 20]), ([(780, g + 6), (790, g - 220), (800, g - 510)], [60, 42, 20])])
    for i, x in enumerate(((790, 610, 250), (460, 560), (560, 650), (350, 450), (270, 780))[v]):
        grasbueschel(b, x, g + 8, 8, 56, i + v * 3, breit=90)
    b.saum(6, PAPIER)
    b.korn(1, 1101 + v)
    s.dazu(b, dick=.009)


@teil
def prospekt12(s, v):
    """Goldener Stellschirm: 0 mit Wolken, 1 mit Palastdächern, 2 vor Abendhimmel mit gestreutem Blattgold"""
    b = himmel()
    x0, y0, x1, y1 = b.kasten
    if v < 2:
        b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#b8862c"), (.3, "#e3b850"), (.55, "#f6dc8c"), (.8, "#e6b850"), (1, "#c08a34")])
        r = np.random.default_rng(3)
        for i in range(12):
            for j in range(18):  # Blattgold in Quadraten
                x, y = x0 + i * 62, y0 + j * 62
                b.fl([(x, y), (x + 62, y), (x + 62, y + 62), (x, y + 62)], "#fff0b0" if r.random() < .5 else "#a8741f", r.uniform(.02, .16))
        wolke_, rand = ["#fff3c4", "#f0cf78"], TUSCHE
    else:
        b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#15244a"), (.3, "#2f4f86"), (.52, "#7f9ac0"), (.64, "#c9d3dc"), (1, "#c9d3dc")])
        r = np.random.default_rng(8)
        for _ in range(190):  # gestreutes Blattgold
            x, y, q = r.uniform(x0, x1), y0 + (y1 - y0) * r.random() ** 1.4, r.uniform(3, 9)
            b.fl(kreis(x, y, q, 4, r.uniform(.7, 1.3), r.uniform(0, 90)), "#f3cf74", .9, ri=0)
        wolke_, rand = ["#f7dc8c", "#dcae4a"], TUSCHE
    for a, e, y, h in (((150, 520, 420, 52), (360, 860, 474, 58), (130, 400, 640, 48), (560, 860, 700, 50), (130, 860, 1080, 60), (300, 700, 1024, 50)) if v != 1 else ((130, 460, 400, 50), (520, 860, 460, 54), (130, 860, 1080, 60), (130, 420, 1026, 46), (560, 860, 1030, 46))):
        b.fl(wolkenband(a, e, y, h), wolke_, linie=rand, b=3)
    if v == 1:  # Kaiserpalast mit zwei Dächern, in Wolken
        for y, w, h, t in ((560, 170, 96, 92), (800, 286, 130, 230)):
            x = 488
            u = np.linspace(-1, 1, 60)
            first = lambda q, w=w, h=h, y=y: y - h * (1 - np.abs(q)) ** 1.6 - 22 * np.abs(q) ** 9
            b.fl([(x - w * .72, y + 10), (x + w * .72, y + 10), (x + w * .72, y + 24 + t), (x - w * .72, y + 24 + t)], ["#fbeecb", "#e6cf9c"], linie=TUSCHE, b=3)
            for q in np.linspace(-.72, .72, 6 if w > 200 else 4):
                b.fl([(x + q * w - 8, y + 10), (x + q * w + 8, y + 10), (x + q * w + 8, y + 24 + t), (x + q * w - 8, y + 24 + t)], ["#e4573c", "#b02c22"], ri=0, linie=TUSCHE, b=2.6)
            b.fl(np.concatenate([np.stack([x + u * w, first(u)], 1), [(x + w * .92, y + 24), (x - w * .92, y + 24)]]), ["#7d6a5e", "#3f3438"], linie=TUSCHE, b=3.8)
            for q in np.linspace(-.88, .88, 17):
                b.lin([(x + q * w * .22, float(first(q * .22)) + 4), (x + q * w, y + 18)], 1.8, "#c4b0a0", .7, False)
            b.fl([(x - w * .24, y - h - 12), (x + w * .24, y - h - 12), (x + w * .19, y - h * .80), (x - w * .19, y - h * .80)], ["#8f7a6c", "#3f3438"], linie=TUSCHE, b=3.2)
        for a_, e_, y, h in ((130, 470, 960, 56), (430, 860, 1000, 58), (130, 860, 1062, 60)):
            b.fl(wolkenband(a_, e_, y, h), wolke_, linie=TUSCHE, b=3)
    b.korn(1.2, 70, .45)
    s.dazu(b, wirft=0, fein=.8)


@teil
def misu12(s):
    """Halb aufgerollter Palastvorhang aus Bambus mit Quasten"""
    d = .15
    b = quer(d, 40, 520)
    x0, x1 = b.kasten[0], b.kasten[2]
    b.fl([(x0, 40), (x1, 40), (x1, 330), (x0, 330)], ["#c9bc6a", "#94a052"], linie=TUSCHE, b=4)
    for i in range(24):
        b.lin([(x0, 52 + i * 12), (x1, 52 + i * 12)], 2, "#5a6a34", .8, False)
    for x in np.linspace(x0 + 110, x1 - 60, 5):
        b.fl([(x - 15, 40), (x + 15, 40), (x + 15, 330), (x - 15, 330)], ["#a8322c", "#7a1f20"], ri=0, linie=TUSCHE, b=3)
        for i in range(4):
            b.fl(kreis(x, 96 + i * 66, 9, 16), "#f0cb6a", linie=TUSCHE, b=1.6)
    b.fl([(x0, 316), (x1, 316), (x1, 356), (x0, 356)], ["#e3d48a", "#a9a052", "#6f7a3a"], linie=TUSCHE, b=4)
    for x in (x0 + 210, x1 - 160):
        b.lin([(x, 250), (x, 372)], 9, TUSCHE, 1, False)
        b.lin([(x, 250), (x, 372)], 5, "#c8322c", 1, False)
        b.fl(kreis(x, 372, 15, 20), ["#ee5a44", "#a8261e"], linie=TUSCHE, b=3)
        b.fl([(x - 13, 380), (x + 13, 380), (x + 22, 478), (x - 22, 478)], ["#e2442f", "#a8261e"], linie=TUSCHE, b=3.4)
        for q in (-9, 0, 9):
            b.lin([(x + q * .7, 392), (x + q * 1.5, 474)], 1.8, TUSCHE, .5, False)
    b.saum(4, PAPIER)
    b.korn(1, 1111)
    s.dazu(b, dick=.008)


@teil
def schein12(s):
    """Die goldene Scheibe hinter dem Phönix, rundum Strahlen"""
    d = .80
    b = quer(d, 260, 1010)
    for i in range(24):
        w = i * math.tau / 24
        b.fl(feder(488 + 196 * math.cos(w), 640 + 196 * math.sin(w), math.degrees(w), 104, 34, 0, .8), ["#f7dc8c", "#dc8a34"], linie=TUSCHE, b=2.8)
    b.fl(kreis(488, 640, 216, 160), ["#ef6a44", "#c42a22"], linie=TUSCHE, b=4.4)
    b.lin(kreis(488, 640, 194, 160), 4, "#f7dc8c", 1, zu=True)
    b.saum(5, PAPIER)
    b.korn(1.1, 1121, .6)
    s.dazu(b, dick=.007)


PHOENIX = {"schweif": ("#3fae9a", "#1f6a7a"), "schweif2": ("#e8563c", "#a8261e"), "kiel": "#f7dc8c", "augenring": ("#f7dc8c", "#dcae4a"), "augenkern": ("#4a5ab0", "#28347a"), "hand": ("#5a6ac0", "#2c357e"), "arm": ("#3fae9a", "#1f6a6e"), "deck0": ("#f7c84e", "#dc8a2a"), "deck1": ("#f0693f", "#b8281e"), "bug": ("#f7dc8c", "#dcae4a"), "koerper": ("#f7c84e", "#dc8a2a"),
           "schuppe": ("#f7b04a", "#d8642a"), "hals": ("#ee5a3a", "#b8281e"), "mantel": ("#f7dc8c", "#e8963a"), "kamm": ("#ee5a3a", "#b8281e"), "kopf": ("#f7dc8c", "#e8963a"), "lappen": ("#e8443a", "#a81e1e"), "schnabel": ("#fbe6a0", "#c9943c"), "auge": "#17151b"}


@teil
def phoenix12(s):
    """Der Phönix kommt nur unter einem guten Herrscher und lässt sich nur auf Paulownien nieder"""
    d = .40
    b = quer(d, 200, 1290)
    drucke(b, setze(phoenix(), 552, 730, .63, 0, True, um=(480, 430)), PHOENIX, 3.8)
    b.saum(5, PAPIER)
    b.korn(.8, 1131)
    s.dazu(b, dick=.009)


# ---------------------------------------------------------------- Welche Teile auf welcher Karte
def karte(m, art):
    vorn_ = [rahmen(), tuch(m), seitenvorhang()]
    band = lambda f, g=None, x=500: streifen_(f, g, x)
    if m == 1:
        h = haus(1, "holz", *WAND1)
        t = {"hikari": [zweige1(), stein1(), kranich1(), kiefer1(), wellen(), nebel1(), sonne1()],
             "tanzaku": [zweige1(), band("rot", "akayoroshi", 500), stein1(), kiefer1(), wellen()],
             "kasu-1": [zweige1(), ast1(), wellen()],
             "kasu-2": [zweige1(), stein1(), kiefer1(), torii1(), wellen()]}[art] + [prospekt1()]
    elif m == 2:
        h = haus(2, "schnee", *WAND2)
        t = {"tane": [zweige2(0), zweige2(1), vogel2(), huegel2()],
             "tanzaku": [zweige2(0), band("rot", "akayoroshi", 470), baum2(), huegel2()],
             "kasu-1": [zweige2(0), stamm2(), huegel2()],
             "kasu-2": [zweige2(0), zaun2(), zweige2(1), baum2(), huegel2()]}[art] + [prospekt2()]
    elif m == 3:
        h = haus(3, "wiese", *WAND3)
        t = {"hikari": [zweige3(0), zweige3(1), tuch3(), baum3(0), huegel3()],
             "tanzaku": [zweige3(0), band("rot", "miyoshino", 470), baum3(0), huegel3()],
             "kasu-1": [zweige3(0), baum3(1), huegel3()],
             "kasu-2": [zweige3(0), zweige3(1), baum3(0), pagode3(), huegel3()]}[art] + [prospekt3()]
    elif m == 4:
        h = haus(4, "nacht", *WAND4)
        t = {"tane": [zweige4(0), steine4(), kuckuck4(), fuehrung(.40, (520, 900), (640, 1040), (800, 1130), (960, 1170)), mond4()],
             "tanzaku": [streifen_("rot", None, 470, 800, 820, 206, 4, .11), zweige4(0), steine4(), zweige4(1)],
             "kasu-1": [zweige4(0), steine4(), zweige4(1), bruecke4()],
             "kasu-2": [zweige4(0), steine4(), zweige4(1), laterne4()]}[art] + [prospekt4()]
    elif m == 5:
        h = haus(5, "wasser", *WAND5)
        t = {"tane": [iris5(4), steg5(0), steg5(1), iris5(5), steg5(2), steg5(3)],
             "tanzaku": [iris5(0), band("rot", None, 440), iris5(1)],
             "kasu-1": [iris5(2)],
             "kasu-2": [iris5(3)]}[art] + [prospekt5()]
    elif m == 6:
        h = haus(6, "wiese", *WAND6)
        t = {"tane": [rosen6(0), falter6(0), rosen6(1), falter6(1)],
             "tanzaku": [rosen6(0), band("blau", None, 470), rosen6(1)],
             "kasu-1": [rosen6(2), felsen6()],
             "kasu-2": [rosen6(3), bruecke6()]}[art] + [prospekt6()]
    elif m == 7:
        h = haus(7, "wiese", *WAND7)
        t = {"tane": [klee7(4), eber7(), klee7(1), wiesen(.72, 130, "sommer", 3)],
             "tanzaku": [klee7(0), band("rot", None, 470), klee7(1), wiesen(.72, 130, "sommer", 3)],
             "kasu-1": [klee7(2), zaun7(), wiesen(.72, 130, "sommer", 3)],
             "kasu-2": [klee7(3), huette(.62, 400, 1.0, ("#e0bf7c", "#a9804e", "#7a5a38"), "#fdf0cc"), wiesen(.76, 190, "gruen", 5)]}[art] + [prospekt7()]
    elif m == 8:
        h = haus(8, "herbst", *WAND8)
        t = {"hikari": [gras8(0), gras8(1), huegel8(0), mond8()],
             "tane": [gras8(0), gans8(0), gans8(1), gans8(2), huegel8(0)],
             "kasu-1": [gras8(2), huegel8(0)],
             "kasu-2": [gras8(3), huette(.62, 370, .84, ("#8d7a5c", "#5c4c40", "#3a3030"), "#ffdf8c"), huegel8(1)]}[art] + [prospekt8()]
    elif m == 9:
        h = haus(9, "holz" if art == "tane" else "herbst", *WAND9)
        t = {"tane": [kiku9(4), schale9(), kiku9(1), wiesen(.76, 150, "herbst", 3)],
             "tanzaku": [kiku9(0), band("blau", None, 470), kiku9(1), wiesen(.76, 150, "herbst", 3)],
             "kasu-1": [kiku9(2), zaun9(), wiesen(.76, 150, "herbst", 3)],
             "kasu-2": [kiku9(3), bach(.58, 120, "herbst", 2), wiesen(.76, 150, "herbst", 3)]}[art] + [prospekt9()]
    elif m == 10:
        h = haus(10, "wasser" if art == "kasu-2" else "herbst", *WAND10)
        t = {"tane": [zweige10(0), hirsch10(), baum10(0), wiesen(.72, 130, "herbst", 6)],
             "tanzaku": [zweige10(0), band("blau", None, 470), baum10(0), wiesen(.72, 130, "herbst", 6)],
             "kasu-1": [zweige10(0), zweige10(1), baum10(1), fall10()],
             "kasu-2": [zweige10(0), baum10(2), treiblaub(), wiesen(.80, 90, "herbst", 4)]}[art] + [prospekt10()]
    elif m == 11:
        h = haus(11, "acker" if art == "kasu" else "wiese", *(WAND11B if art == "kasu" else WAND11))
        t = {"hikari": [regen(.09, "#eef4f6", 70), zweige11(0), frosch11(), dichter11(), baum11(), bach(.66, 110, "grau", 1), wiesen(.78, 130, "regen", 4)],
             "tane": [regen(.09, "#eef4f6", 70), zweige11(0), schwalbe11(), fuehrung(.38, (560, 900), (680, 1050), (810, 1120), (960, 1150)), baum11(), bach(.66, 110, "grau", 1), wiesen(.78, 130, "regen", 4)],
             "tanzaku": [regen(.09, "#eef4f6", 70), zweige11(0), band("rot", None, 470), zweige11(1), bach(.66, 110, "grau", 1), wiesen(.78, 130, "regen", 4)],
             "kasu": [regen(.09, "#cfd3ee", 110, .22), wolken11(0), trommel11(), wolken11(1), blitz11(), regen(.70, "#9a9cc4", 130, .22), wiesen(.78, 130, "nacht", 4)]}[art] + [prospekt11(art == "kasu")]
    else:
        h = haus(12, "herbst" if art == "kasu-1" else "wiese", *(WAND12B if art == "kasu-3" else WAND12))
        t = {"hikari": [kiri12(0), phoenix12(), schein12()],
             "kasu-1": [kiri12(1)],
             "kasu-2": [misu12(), kiri12(2)],
             "kasu-3": [kiri12(3), wiesen(.76, 120, "abend", 3)]}[art] + [prospekt12({"hikari": 0, "kasu-1": 0, "kasu-2": 1, "kasu-3": 2}[art])]
    licht = dict(warm=(1.0, .99, 1.02), nacht=(.50, .50, .62)) if m == 11 else dict(warm=(1.06, 1.03, .98), nacht=(.60, .55, .64))
    return dict(teile=vorn_ + t + h, **licht)


WAND1 = ((0, "#102b4e"), (.22, "#234e7a"), (.40, "#6f9aa8"), (.56, "#cfc6a4"), (.70, "#d8a67c"), (1, "#a9674c"))
WAND2 = ((0, "#234a62"), (.24, "#5a8894"), (.42, "#b3c4b8"), (.58, "#e4c2a8"), (.72, "#d99c88"), (1, "#a8685c"))
WAND3 = ((0, "#17586f"), (.24, "#4a93a4"), (.42, "#a5cdbd"), (.58, "#e6dcb8"), (.72, "#a9c07a"), (1, "#5a8a50"))
WAND4 = ((0, "#22254f"), (.24, "#4a5188"), (.42, "#9488b2"), (.58, "#d2aeb8"), (.72, "#6f7fae"), (1, "#3a5488"))
WAND5 = ((0, "#235e5e"), (.24, "#5f9c8e"), (.42, "#bccb98"), (.58, "#e8d290"), (.72, "#7fb0a4"), (1, "#3f7f94"))
WAND6 = ((0, "#30587e"), (.24, "#6f98a8"), (.42, "#c2d0b4"), (.58, "#ecd8a4"), (.72, "#a9bc70"), (1, "#5f8a4c"))
WAND7 = ((0, "#183f70"), (.24, "#4078a0"), (.42, "#94bcb4"), (.58, "#e6d8a4"), (.72, "#9fb868"), (1, "#4f8048"))
WAND8 = ((0, "#3a1220"), (.24, "#7f222c"), (.42, "#bb4230"), (.58, "#dc7c40"), (.72, "#c08a48"), (1, "#7a5228"))
WAND9 = ((0, "#2f4a58"), (.24, "#768670"), (.42, "#c9b87c"), (.58, "#ecd494"), (.72, "#d0a850"), (1, "#94702e"))
WAND10 = ((0, "#1a3f54"), (.24, "#4f7f88"), (.42, "#adbc9c"), (.58, "#ead2a0"), (.72, "#d0944c"), (1, "#94602c"))
WAND11 = ((0, "#2f3d4e"), (.24, "#5f7484"), (.42, "#95a6a8"), (.58, "#bcc2b4"), (.72, "#7f9484"), (1, "#4a6658"))
WAND11B = ((0, "#0f111a"), (.24, "#232136"), (.42, "#3c3250"), (.58, "#54425c"), (.72, "#3a3040"), (1, "#231d28"))
WAND12 = ((0, "#8a6420"), (.24, "#b8903c"), (.42, "#dcb860"), (.58, "#e8cc80"), (.72, "#c89c48"), (1, "#8a6028"))
WAND12B = ((0, "#101c3c"), (.24, "#27426f"), (.42, "#5f7aa4"), (.58, "#a9b8c8"), (.72, "#b4c0cc"), (1, "#8a98ac"))
