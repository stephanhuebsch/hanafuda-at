"""Tatebanko, Entwurf 2 „Goldwolken“: Blick von oben durch Löcher in goldenen Wolken, wie auf den Stellschirmen der Rinpa- und Kanō-Schule. Kein Kasten:
Der Raum ist nach allen Seiten offen und tief. Der Kranich fliegt auf den Betrachter zu; Rumpf und Flügel sind einzelne Bögen, die schräg im Raum
stehen und langsam schlagen. Unter ihm die Sonne, Kieferninseln und ganz unten das Meer mit Wasserlinien nach Ogata Kōrin."""
from bogen import *

GOLD, GOLD2, RAND = "#efc565", "#dca947", "#7d5220"


def wolke(b, streifen, seed, innen=True, blatt=74):
    """Genji-Wolke: waagrechte Bänder mit runden Enden, zusammengewachsen. Blattgold in Quadraten, am Rand eine erhabene Linie"""
    b.neu()
    for x0, x1, y, h in streifen:
        b.lin([(x0 + h / 2, y), (x1 - h / 2, y)], h, "#ffffff", 1, False)
    z = b.feld()
    m = z[..., 3]
    r = 17 * b.k
    m = nd.gaussian_filter(m, r, mode="nearest")
    m = np.clip((m - .5) * r * 2.4 + .5, 0, 1)
    x, y = b.ort()
    rz = np.random.default_rng(seed)
    # Blattgold: Quadrate, jedes ein wenig anders, an den Stößen doppelt und darum satter
    n = rz.random((60, 60)).astype(np.float32)
    bx, by = x + 2000, y + 2000
    i, j = (by // blatt).astype(int) % 60, (bx // blatt).astype(int) % 60
    t = .55 * n[i, j] + .45 * rauschen(b.w, b.h, 210 * b.k, seed + 2, okt=2)
    f = hexf(GOLD) * (1 - t[..., None]) + hexf(GOLD2) * t[..., None]
    stoss = np.minimum(bx % blatt, by % blatt)
    f = f * (1 - .13 * np.clip(3.2 - stoss, 0, 1))[..., None] + .05 * (np.clip(1.6 - np.abs(stoss - 5), 0, 1))[..., None]
    fl = rauschen(b.w, b.h, 5 * b.k, seed + 4) * rauschen(b.w, b.h, 60 * b.k, seed + 5)
    f = f * (1 - .16 * glatt(.50, .62, fl))[..., None]
    if innen:  # moriage: eine aufgesetzte Linie, oben hell, unten dunkel, und außen die Schnittkante
        tief = nd.distance_transform_edt(m > .5) / b.k
        for o, w, c, a in ((14.5, 1.5, "#8a5a20", .70), (12, 1.6, "#fff3c4", .85), (21, .9, "#9a6a2a", .55)):
            l = np.clip((w - np.abs(tief - o)) * b.k + .5, 0, 1)[..., None] * a
            f = f * (1 - l) + hexf(c) * l
        k = np.clip((3.2 - tief) * b.k, 0, 1)[..., None] * .7
        f = f * (1 - k) + hexf(RAND) * k
    b.lege(np.dstack([f, m]))


def rahmen(s):
    """Vorn sind die Wolken der Rahmen der Karte"""
    b = Bogen(0, 0, 0, W, H, 1.3)
    q = [(-200, 1200, 10, 74), (-200, 1200, 1592, 76), (-300, 38, 800, 1900), (938, 1300, 800, 1900)]
    q += [(-200, 640, 62, 70), (-200, 350, 122, 70), (-200, 210, 182, 66), (760, 1200, 66, 60)]
    q += [(420, 1200, 1530, 74), (640, 1200, 1470, 70), (800, 1200, 1412, 62), (-200, 250, 1540, 66)]
    q += [(-200, 110, 640, 58), (880, 1200, 930, 56)]
    wolke(b, q[:2] + q[4:] + [(-100, 36, y, 60) for y in range(0, 1620, 30)] + [(940, 1100, y, 60) for y in range(0, 1620, 30)], 3)
    z = b.feld()  # außen eine feine dunkle Kante, damit man die Karte auf jedem Tisch erkennt
    x, y = b.ort()
    k = np.clip(7 - np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)), 0, 1)[..., None]
    z[..., :3] = z[..., :3] * (1 - k) + hexf("#3a2413") * k
    z[..., 3] = np.maximum(z[..., 3], k[..., 0])
    b.lege(z)
    s.dazu(b, art=2, dick=.022)


def wolke1(s):
    b = Bogen(.20, -170, -170, 1146, 1770, 1.1)
    wolke(b, [(560, 1400, 172, 66), (700, 1400, 232, 72), (840, 1400, 292, 60), (-400, 250, 1330, 66), (-400, 380, 1392, 76), (-400, 210, 1454, 66), (-400, 90, 300, 60), (-400, -20, 360, 60), (930, 1400, 1180, 56)], 13)
    s.dazu(b, art=2, dick=.008)


def wolke2(s):
    b = Bogen(.78, -330, -330, 1306, 1930, 1.0)
    wolke(b, [(-700, 130, 470, 60), (-700, 260, 528, 70), (-700, 120, 588, 60), (690, 1700, 1010, 62), (560, 1700, 1070, 76), (760, 1700, 1132, 62), (250, 640, 1300, 54), (180, 520, 1350, 60)], 23)
    s.dazu(b, art=2, dick=.010)


def wolke3(s):
    b = Bogen(1.30, -430, -430, 1406, 2030, .95)
    wolke(b, [(-900, 330, 860, 56), (-900, 470, 915, 66), (-900, 300, 972, 56), (600, 1700, 470, 52), (690, 1900, 420, 52), (380, 860, 1500, 60), (-600, 160, 190, 60), (-600, 250, 240, 60)], 33)
    s.dazu(b, art=2, dick=.010)


# ---------------------------------------------------------------- Kranich von oben, Mitte des Rumpfs bei 0, 0, fliegt nach oben
WEISS, SCHATTEN, TINTE, KIEL = "#fffdf5", "#ddd6c6", "#20242f", "#b98f3f"
FARBE = {"hand": ("#ffffff", "#ece6d8"), "arm": ("#3a4150", "#1b1e27"), "deck0": ("#ffffff", "#e4ddcd"), "deck1": ("#fffef9", "#ebe5d6"), "bug": ("#ffffff", "#f3eee2")}


def federn(b, teile):
    for t in teile:
        p = np.asarray(t.p)
        b.c.save()  # jede Feder wirft einen Hauch Schatten auf die nächste
        b.c.translate(2.5, 4)
        b.fl(p, "#2a2018", .16)
        b.c.restore()
        b.fl(p, list(FARBE[t.art]), ri=t.ri)
        b.lin(p, 1.7, KIEL if t.art != "arm" else "#8d7443", .85, zu=True)
        n = len(p) // 2
        if t.art != "bug":
            m = (p[:n] + p[::-1][:n]) / 2
            b.zug(m[1:-2][::3], [2.4, 1.8, .8], KIEL, .8)
            for v in (1, -1):
                for j in range(3, n - 3):
                    r = (p if v > 0 else p[::-1])[min(j + 2, n - 1)]
                    b.lin([m[j], m[j] * .15 + r * .85], .8, "#8f8672" if t.art != "arm" else "#6b7284", .5, False)


def fluegel(seite):
    """Rechter Flügel ab der Schulter bei 0, 0 nach rechts; seite −1 spiegelt"""
    t = schwinge((14, -38), (196, -128), (392, -56), (66, 6, 100), 1, masse=(268, 50, 214, 56, 138, 46, 84, 38), bug=(44, 40, 15), zahl=(9, 9, 11, 13))
    return setze(t, spiegel=seite < 0)


def neigung(ort, kasten, w, um):
    """Bogen, der um die Achse der Schulter hochgeklappt ist: Platz im Raum. kasten in Punkten um 0, 0; w: Winkel; um: Drehung des Vogels in der Ebene"""
    x0, y0, x1, y1 = kasten
    k = weit(-ort[2]) / W
    a, r = math.radians(w), math.radians(um)
    e1 = np.array([math.cos(a) * math.cos(r), math.cos(a) * math.sin(r), math.sin(a)])
    e2 = np.array([-math.sin(r), math.cos(r), 0])
    m = np.array(ort) + e1 * (x0 + x1) / 2 * k + e2 * (y0 + y1) / 2 * k
    return m.tolist(), (e1 * (x1 - x0) * k).tolist(), (e2 * (y1 - y0) * k).tolist()


FLUG = 14  # Grad, um die er nach rechts fliegt
D = .50
ORT = np.array([(500 - W / 2) / W * weit(D), (800 - H / 2) / W * weit(D), -D])


def vogel(s):
    r = math.radians(FLUG)
    e1, e2 = np.array([math.cos(r), math.sin(r), 0]), np.array([-math.sin(r), math.cos(r), 0])
    # Rumpf, Hals, Kopf: ein Bogen, vorn etwas näher
    kasten = (-150, -430, 150, 480)
    b = Bogen(0, *kasten, 1.7)
    for x, w in ((-17, 94), (15, 86)):
        b.zug([(x, 200), (x * .9, 320), (x * .6 + (w - 90) * -.4, 440)], [13, 9, 7], TINTE)
        b.fl(feder(x * .6, 432, 90 + (w - 90) * 2, 44, 10), TINTE)
    for w in (58, 122, 72, 108, 90):
        p = feder(0, 120, w, 150, 50)
        b.fl(p, ["#ffffff", "#e6dfcf"], ri=w, linie=KIEL, b=1.7)
        b.zug([(math.cos(math.radians(w)) * v, 120 + math.sin(math.radians(w)) * v) for v in (20, 70, 136)], [2.2, 1.6, .8], KIEL, .8)
    rumpf = spline([(0, -172), (34, -140), (62, -60), (64, 30), (42, 130), (0, 196), (-42, 130), (-64, 30), (-62, -60), (-34, -140)], 14, True)
    b.fl(rumpf, ["#ffffff", "#f1eadb"], linie=KIEL, b=2)
    with b.nur(rumpf):
        for j in range(15):
            for i in range(-3, 4):
                a = np.linspace(.3, math.pi - .3, 9)
                x, y = i * 24 + (j % 2) * 12, -130 + j * 21
                b.lin(np.stack([x + 12 * np.cos(a), y + 12 * np.sin(a)], 1), 1.2, KIEL, .55, False)
        b.fl(rohr([(0, -170), (0, 0), (0, 180)], [6, 26, 6]), "#ffffff", .55)
    hals = [(0, -120), (-3, -200), (5, -280), (2, -345)]
    b.fl(rohr(hals, [66, 45, 36, 38], 14, rund=True), [TINTE, "#3b4254", TINTE], ri=0)
    b.fl(rohr([(0, -130), (-3, -205), (5, -285), (2, -340)], [40, 17, 13, 20], 14, rund=True), ["#ffffff", "#f3eee2"])
    b.fl(spline([(-7, -372), (0, -428), (7, -372)], 6), ["#c9b36a", "#7f7a52"], linie="#4b4630", b=1.3)
    b.fl(kreis(2, -354, 21, 40, 1.25), TINTE)
    b.fl(kreis(2, -360, 15, 30, 1.15), ["#e2402c", "#b92a1e"])
    for v in (-1, 1):
        b.fl(kreis(2 + v * 16, -366, 3.2, 14), "#f3d98a")
    b.korn(.6, 41)
    k = weit(D) / W
    vor = math.radians(10)
    e3 = np.array([e2[0] * math.cos(vor), e2[1] * math.cos(vor), -math.sin(vor)])
    x0, y0, x1, y1 = kasten
    rumpf_platz = ((ORT + [0, 0, .015] + e3 * (y0 + y1) / 2 * k).tolist(), (e1 * (x1 - x0) * k).tolist(), (e3 * (y1 - y0) * k).tolist())
    s.dazu(b, rumpf_platz, dick=.006)
    for v in (1, -1):
        t = fluegel(v)
        kasten = (-20, -200, 480, 260) if v > 0 else (-480, -200, 20, 260)
        b = Bogen(0, *kasten, 1.7)
        reihe = {"hand": 0, "arm": 1, "deck0": 2, "deck1": 3, "bug": 4}
        federn(b, sorted(t, key=lambda q: reihe[q.art]))
        b.korn(.6, 42 + v)
        schulter = ORT + e1 * v * 24 * k + e2 * -52 * k
        s.dazu(b, neigung(schulter, kasten, 24 * v, FLUG), dick=.005, gelenk=(schulter, e2, -9 * v))


# ---------------------------------------------------------------- Unten
def sonne(s):
    b = Bogen(1.02, 300, 210, 900, 810)
    k = kreis(610, 500, 236, 200)
    b.fl(k, ["#c8281c", "#d83622", "#c42a1d"])
    b.lin(kreis(610, 500, 230, 200), 2.4, "#e9bf62", .9, zu=True)
    b.korn(1.3, 51)
    s.dazu(b, dick=.012)


def huegel(b, x, y, w, h, seed):
    """Kieferninsel nach Kōrin: weiche grüne Kuppen mit Goldrand, in die nasse Farbe getropftes Dunkel"""
    r = np.random.default_rng(seed)
    a = np.linspace(0, math.tau, 200, endpoint=False)
    n = 3 + int(w / 70)
    p = np.stack([x + w * (.93 + .10 * np.abs(np.sin(a * n / 2 + seed))) * np.cos(a), y + h * (.90 + .13 * np.abs(np.sin(a * n / 2 + seed))) * np.sin(a) * np.where(np.sin(a) < 0, 1, .55)], 1)
    b.fl(p, ["#6fa06b", "#3d7a5b", "#1f5548"])
    with b.nur(p):
        for _ in range(int(w * h / 420)):
            q = [x + r.uniform(-1, 1) * w, y + r.uniform(-1, .5) * h]
            b.fl(kreis(*q, r.uniform(5, 17), 20, .7), "#174438", .20)
        for i in range(int(w / 15)):
            for j in range(3):
                u, v = x + (i + .5 * (j % 2)) * 32 - w, y - h * .62 + j * h * .46
                for g in np.linspace(-1.25, 1.25, 7):
                    b.lin([(u, v), (u + 13 * math.sin(g), v - 13 * math.cos(g))], 1.1, "#d9bd6a", .75, False)
    b.lin(p, 2.6, "#d8b257", 1, zu=True)


def inseln(s):
    b = Bogen(1.12, -380, 700, 1356, 1940, 1.0)
    for i, (x, y, w, h) in enumerate(((60, 1210, 150, 74), (190, 1262, 170, 82), (-90, 1270, 190, 90), (840, 1330, 170, 80), (980, 1290, 160, 84), (700, 1385, 120, 58), (1160, 1350, 170, 90), (420, 1660, 230, 90), (90, 1690, 220, 90))):
        p = np.array([(x - w * .16, y), (x - w * .05, y + h * 1.1), (x + w * .10, y + h * 1.1), (x + w * .06, y)])
        b.fl(p, ["#8a5b36", "#5c3a24"], linie="#d8b257", b=2)
        huegel(b, x, y, w, h, i + 60)
    b.korn(1.2, 61)
    s.dazu(b, dick=.012)


def wasser(b):
    """Lapisblau, darauf goldene Wasserlinien mit Wirbeln"""
    x, y = b.ort()
    f = y * .0150 + 1.5 * np.sin(x / 260 + y / 500) + .55 * np.sin(x / 118 - y / 300 + 1.3)
    steil = np.hypot(np.cos(x / 260 + y / 500) * 1.5 / 260 + np.cos(x / 118 - y / 300 + 1.3) * .55 / 118, .0150)
    for cx, cy, r in ((120, 420, 190), (760, 800, 210), (270, 1130, 220), (880, 1480, 220), (-190, 800, 200), (1200, 1150, 220), (1080, 330, 200), (330, 1660, 210), (-220, 1440, 200), (480, 60, 190), (-150, 100, 190), (1150, 1800, 200)):
        l = np.hypot(x - cx, (y - cy) * 1.7) / r
        g = np.exp(-l ** 2 * 1.2)
        f = f * (1 - g) + g * (cy * .0150 + l * 5.5)
        steil = steil * (1 - g) + g * 5.5 / r
    gy, gx = np.gradient(f)
    steil = np.hypot(gx, gy) + 1e-5
    weg = np.abs(f - np.round(f)) / steil  # Abstand zur nächsten Linie in Bildpunkten
    dicke = (1.3 + 1.5 * (.5 + .5 * np.sin(x / 90 + y / 70 + 2 * np.sin(y / 130)))) * b.k
    l = np.clip(dicke - weg + .5, 0, 1) * glatt(.13, .07, steil * b.k)
    t = (.5 + .25 * np.sin(x / 310 + 1.2 * np.sin(y / 270)) + .25 * np.sin(y / 230 + np.sin(x / 190)))[..., None]
    c = hexf("#0e2a5c") * (1 - t) + hexf("#1f5b90") * t
    c = c * (1 + .10 * (rauschen(b.w, b.h, 6 * b.k, 8, okt=2)[..., None] - .5))
    c = c * (1 - l[..., None]) + hexf("#e6c06a") * l[..., None]
    b.lege(np.dstack([c, np.ones_like(l)]))


def meer(s):
    """Vier Bögen nebeneinander, sonst wären die Linien unscharf"""
    x, y = (-330, 488, 1306), (-560, 800, 2160)
    for i in range(4):
        u, v = i % 2, i // 2
        b = Bogen(1.95, x[u] - (0 if u == 0 else .5), y[v] - (0 if v == 0 else .5), x[u + 1], y[v + 1], 1.1)
        wasser(b)
        s.dazu(b, wirft=0)


TEILE = ("rahmen", "wolke1", "vogel", "wolke2", "sonne", "inseln", "wolke3", "meer")
