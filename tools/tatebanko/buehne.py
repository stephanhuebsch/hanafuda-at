"""Tatebanko, Entwurf 1 „Bühne“: Kabuki-Bühne als Farbholzschnitt zum Ausschneiden. Kräftige Umrisse, Farbverläufe vom Druckstock, um jede Figur ein
Rand Papier. Der Kasten hat Boden, Wände und Decke; darin stehen Kulissen hintereinander wie auf der echten Bühne: Vorhang in den drei Farben des
Kabuki, hängende Kiefernzweige (tsurieda), Kiefer, Wellenbretter (nami-ita), Sonne, Prospekt mit Fuji."""
from bogen import *

TUSCHE, PAPIER = "#1b1820", "#f4e9cf"
TIEFE, BREIT, UNTEN, STEIL = .95, .458, .772, .15  # Kasten: Tiefe, halbe Breite, Boden vorn; um so viel steigt der Boden nach hinten an
boden = lambda d: H / 2 + (UNTEN - STEIL * d / TIEFE) * W / weit(d)  # so hoch sieht man den Boden in der Tiefe d
wand = lambda d: BREIT * W / weit(d)  # halbe Breite des Kastens dort


def zittern(p, seed, st=1.1):
    """Von Hand geschnitten: Linien sind nie ganz glatt"""
    p = np.asarray(p, float)
    r = np.random.default_rng(seed)
    n = nd.gaussian_filter1d(r.normal(size=(len(p), 2)), 3, axis=0, mode="wrap") * 3.4 * st
    return p + n


KRANICH = {"bein": ("#3d4148", "#23252c"), "schenkel": ("#ffffff", "#e6dcc6"), "rumpf": ("#fffdf6", "#efe5cf"), "schweif": ("#3c4356", "#15161d"), "deck0": ("#ffffff", "#e9dfc9"), "deck1": ("#ffffff", "#f1e8d5"),
           "hals": ("#fffdf6", "#f1e7d2"), "halsschwarz": ("#33394a", "#191a22"), "schnabel": ("#8d8a5c", "#c9b36a"), "kopf": ("#22242e", "#22242e"), "krone": ("#d63a29", "#b82a20"), "auge": ("#f7e9b8", "#f7e9b8")}


def drucke(b, teile, farben, linie=4.6):
    for i, t in enumerate(teile):
        p = zittern(t.p, i, .7) if len(t.p) > 12 else np.asarray(t.p)
        b.fl(p, list(farben[t.art]), ri=t.ri)
        if t.art in ("deck0", "deck1", "schweif"):  # Kiel und ein paar Fahnen
            n = len(p) // 2
            m = (p[:n] + p[::-1][:n]) / 2
            hell = t.art != "schweif"
            b.zug(m[1:int(n * .86)][::3], [3.2, 2.4, 1], TUSCHE if hell else "#7d8499", .75)
            for s in (1, -1):
                for j in range(4, n - 4, 2):
                    a, z = m[j], (p if s > 0 else p[::-1])[min(j + 3, n - 1)]
                    b.lin([a, a * .25 + z * .75], 1.1, TUSCHE if hell else "#8d94a8", .38 if hell else .45, False)
        b.lin(p, linie * (.62 if t.art in ("auge", "krone") else 1), TUSCHE, zu=True)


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


def stamm(b, p, w, seed=0):
    f = rohr(p, w, 16, rund=True)
    f = zittern(f, seed, 2.4)
    b.fl(f, ["#a5744a", "#7a4c31", "#4d2f25"], ri=20)
    c = spline(p, 26)
    r = np.random.default_rng(seed)
    with b.nur(f):
        for i in range(8, len(c) - 4, 5):
            k = np.interp(i / len(c) * (len(w) - 1), range(len(w)), w)
            for s in (-.24, .10, .32):  # Borke wie Schuppen
                q = c[i] + [s * k + r.uniform(-6, 6), r.uniform(-6, 6)]
                a = np.linspace(.2, math.pi - .2, 9)
                b.lin(np.stack([q[0] + k * .15 * np.cos(a), q[1] + k * .13 * np.sin(a)], 1), 2.2, TUSCHE, .62, False)
    b.lin(f, 4.8, TUSCHE, zu=True)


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
    s.dazu(b, dick=.035)


def vorhang(s):
    """Der Kabuki-Vorhang, zur linken Seite gezogen, in Falten; oben ein kurzes Tuch mit Kiefernwappen"""
    d = .05
    b = Bogen(d, 0, 0, W, 260)
    x = np.linspace(-10, W + 10, 400)
    falte = 7 * np.sin(x / 27) + 4 * np.sin(x / 11.3 + 1)
    unten = 158 + 30 * np.abs(np.sin((x - 30) / 292 * math.pi)) ** 1.6 + falte * .7
    p = np.concatenate([[(-10, 0)], np.stack([x, unten], 1)[::1], [(W + 10, 0)]])
    b.fl(p, ["#3d2c63", "#54407f", "#33245a"])
    with b.nur(p):
        for i, u in enumerate(np.arange(8, W, 42)):  # Falten
            b.fl([(u - 10, 0), (u + 8, 0), (u + 16, 240), (u - 16, 240)], [(0, "#1c1236", 0), (.5, "#1c1236", .42), (1, "#1c1236", 0)], ri=0)
        for u in (176, 488, 800):
            y = 108
            b.fl(kreis(u, y, 43, 60), PAPIER)
            for dy, w_, h_ in ((21, 34, 15), (3, 27, 15), (-15, 18, 14)):
                a = np.linspace(math.pi, math.tau, 40)
                q = np.stack([u + w_ * np.cos(a) * (1 + .05 * np.sin(a * 9)), y + dy + h_ * np.sin(a) * (1 + .10 * np.abs(np.sin(a * 4.5)))], 1)
                b.fl(np.concatenate([q, [(u + w_ * .4, y + dy + 5), (u - w_ * .4, y + dy + 5)]]), "#3d2c63")
        b.lin(np.stack([x, unten - 13], 1), 3, "#d9b25f", .95, False)
        b.lin(np.stack([x, unten - 21], 1), 1.4, "#d9b25f", .8, False)
    b.lin(np.stack([x, unten], 1), 4.6, TUSCHE, 1, False)
    b.saum(4, PAPIER)
    b.korn(1, 7)
    s.dazu(b, dick=.006)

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


def tsurieda(s):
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


def vorn(s):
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


def kranichbild(s):
    d = .42
    g = boden(d)
    teile = setze(kranich(), 505, g + 4, .80, 0, False, um=(560, 1405))
    fluegel = [t for t in teile if t.art in ("deck0", "deck1", "schweif")]
    rest = [t for t in teile if t.art not in ("deck0", "deck1", "schweif")]
    b = Bogen(d - .035, 330, 740, 830, 1290)
    drucke(b, fluegel, KRANICH)
    b.saum(5, PAPIER)
    b.korn(.9, 22)
    s.dazu(b, dick=.006)
    b = Bogen(d, 150, 460, 790, g + 24)
    drucke(b, rest, KRANICH)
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


def kiefer(s):
    d = .60
    g = boden(d)
    b = Bogen(d, 420, 300, W / 2 + wand(d), g + 12)
    stamm(b, [(782, g + 4), (764, g - 150), (806, g - 330), (752, g - 520), (796, g - 690), (760, g - 800)], [108, 80, 68, 56, 42, 24], 3)
    stamm(b, [(790, g - 350), (850, g - 420), (930, g - 430)], [40, 30, 20], 4)
    stamm(b, [(758, g - 520), (690, g - 600), (620, g - 590)], [38, 28, 16], 5)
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


def wellen(s):
    satz = (("#a9cbd0", "#6fa3b8", "#3f7ba0", "#275a87", "#1c4068"), ("#bcd6d4", "#8db9c4", "#5b93b0", "#386f98", "#28527d"), ("#cfe0d8", "#a9cbce", "#7fadc0", "#578ba9", "#3f7096"))
    for i, (d, l, h, ph) in enumerate(((.68, 232, 92, .6), (.755, 190, 74, 2.9), (.83, 154, 58, 5.0))):
        g, w = boden(d), wand(d)
        b = Bogen(d, W / 2 - w, g - 270 + i * 8, W / 2 + w, g)
        welle(b, g - 118 - i * 10, l, h, ph, i + 1, satz[i])
        b.korn(1.1, 50 + i, .8)
        s.dazu(b, dick=.007)


def nebel(s):
    d = .79  # Nebelbänder vor der Sonne
    b = Bogen(d, W / 2 - wand(d), 380, W / 2 + wand(d), 780)
    for x0, x1, y, h in ((60, 520, 600, 44), (60, 640, 655, 40), (420, 900, 470, 36), (520, 1000, 430, 30)):
        p = np.concatenate([[(x0, y - h / 2)], [(x1 - h / 2, y - h / 2)], drehe(np.stack([h / 2 * np.cos(a := np.linspace(-math.pi / 2, math.pi / 2, 20)), h / 2 * np.sin(a)], 1), 0) + [x1 - h / 2, y], [(x0 + h / 2, y + h / 2)], np.stack([h / 2 * np.cos(a := np.linspace(math.pi / 2, math.pi * 1.5, 20)), h / 2 * np.sin(a)], 1) + [x0 + h / 2, y]])
        b.fl(p, ["#fbeed2", "#f3d9b6"], linie=TUSCHE, b=3.6)
    b.saum(3, PAPIER)
    b.korn(1, 63)
    s.dazu(b, dick=.005)


def sonne(s):
    d = .87
    b = Bogen(d, 120, 230, 700, 810)
    k = kreis(410, 520, 222, 200)
    b.fl(k, ["#d2301f", "#e0432b", "#ee7350"])
    b.lin(k, 4.4, TUSCHE, zu=True)
    b.saum(6, PAPIER)
    b.korn(1.2, 61, .8)
    s.dazu(b, dick=.006)


def prospekt(s):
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


def kasten(s):
    """Boden aus Hinokibrettern, Wände, Decke: Textur längs in die Tiefe"""
    b = Bogen(0, 0, 0, 900, 900)
    r = np.random.default_rng(5)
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
    b.korn(1, 80)
    g = (UNTEN + UNTEN - STEIL) / 2
    s.dazu(b, ([0, g, -TIEFE / 2], [BREIT * 2, 0, 0], [0, STEIL, TIEFE]), art=1, wirft=0)
    # Wände: dieselben Farben wie der Prospekt, so läuft der Himmel um die Ecke
    b = Bogen(0, 0, 0, 900, 1500)
    b.fl([(0, 0), (900, 0), (900, 1500), (0, 1500)], [(0, "#102b4e"), (.22, "#234e7a"), (.40, "#6f9aa8"), (.56, "#cfc6a4"), (.70, "#d8a67c"), (1, "#a9674c")])
    for i in range(1, 6):
        b.lin([(i * 150, 0), (i * 150, 1500)], 5, TUSCHE, .55, False)
        b.lin([(i * 150 + 5, 0), (i * 150 + 5, 1500)], 2, "#ffffff", .16, False)
    b.korn(1.2, 81, .6)
    h = UNTEN * 2
    n = s.dazu(b, ([-BREIT, 0, -TIEFE / 2], [0, 0, -TIEFE], [0, h, 0]), art=1, wirft=0)
    s.dazu(None, ([BREIT, 0, -TIEFE / 2], [0, 0, TIEFE], [0, h, 0]), art=1, wirft=0, bild=n)
    b = Bogen(0, 0, 0, 900, 900)
    b.fl([(0, 0), (900, 0), (900, 900), (0, 900)], "#2a2026")
    for i in range(6):
        b.fl([(0, i * 150 + 30), (900, i * 150 + 30), (900, i * 150 + 74), (0, i * 150 + 74)], ["#6b4a36", "#3f2a22"], linie=TUSCHE, b=4)
    b.korn(1, 82)
    s.dazu(b, ([0, -UNTEN, -TIEFE / 2], [BREIT * 2, 0, 0], [0, 0, -TIEFE]), art=1, wirft=0)


TEILE = ("rahmen", "vorhang", "tsurieda", "vorn", "kranichbild", "kiefer", "wellen", "nebel", "sonne", "prospekt", "kasten")  # von vorn nach hinten
