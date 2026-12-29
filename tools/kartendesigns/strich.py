"""Kartendesign „Ein Strich“: Eine einzige Linie läuft ohne abzusetzen durch die vier Karten eines Monats und weiter in den nächsten.

    python tools/kartendesigns/strich.py                    schreibt vendor/cards-strich
    python tools/kartendesigns/strich.py ORDNER [MONAT …]   zeichnet nur einen Probebogen dorthin

Regeln, damit es ein Strich bleibt: Die Linie ist überall gleich dick und kommt links wie rechts auf der Höhe BO an, vom Januar bis in den Dezember
und wieder in den Januar. Alles hängt an ihr; wo sie umkehrt, läuft sie auf sich selbst zurück. Farbe gibt es nur als Kreis und als Streifen.
Auch die Schrift auf den Gedichtstreifen ist diese Linie. Jeder Monat hat sein eigenes Papier, daran erkennt man ihn auch klein.
"""
from linien import *

TINTE, HELL, ROT, BLAU = "#17302f", "#fdfbf5", "#e2412f", "#2f5fb3"
BO, D = 1330, 19   # Höhe des Bodens, Strichstärke
PAPIER = [None, "#dde6e2", "#f5e8d6", "#d3e3ef", "#e4dcef", "#dbe9cb", "#f8dedd", "#cfe8dd", "#c5d0e2", "#f6e8b0", "#f6d9c0", "#cfd5da", "#dbdec6"]
# Kreise hinter den Blüten
FARBE = [None, ROT, "#e4506c", "#f2a0b6", "#9a78cc", "#5c70cf", "#e0567c", "#cd4c8c", "#fff3cc", "#efab2a", "#ea6a35", "#e2412f", "#8a5fc0"]


class Strich(Blatt):
    def __init__(self, m):
        super().__init__(PAPIER[m])
        self.f = FARBE[m]

    def linie(self, *p, f=TINTE, b=D):
        self.zug(p, f, b)

    def kurve(self, *p, f=TINTE, b=D, n=24):
        self.zug(spline(p, n), f, b)

    def pfad(self, p, x=0, y=0, g=1., dreh=0., spiegel=False, b=D):
        self.zug(leg(p, x, y, g, dreh, spiegel), TINTE, b)

    def fleck(self, x, y, r, f=None):
        self.kreis(x, y, r, f or self.f)

    # ------------------------------------------------ Streifen
    def band(self, x, oben, unten, f, schrift=None, b=252):
        """Streifen; mit Schrift läuft die Linie als Pinselzug hindurch"""
        self.rechteck(x - b / 2, oben, b, unten - oben, f)
        if schrift:
            e = (unten - oben - 60) / len(schrift)
            p = [(x, oben)]
            for i, z in enumerate(schrift):
                p += [(x + (u - 50) / 100 * 160, oben + 34 + (i + v / 100 * .86) * e) for u, v in ZEICHEN[z]]
            self.zug(spline(p + [(x, unten)]), HELL, D * .62)

    # ------------------------------------------------ Blüten und Blätter aus einem Zug
    def fuenf(self, x, y, r, w=-90, kerbe=False, farbe=True, dx=.16, dy=.12):
        """Fünf Blütenblätter in einem Zug; kerbe: mit dem Einschnitt der Kirsche"""
        if farbe:
            self.fleck(x + r * dx, y + r * dy, r * .86)
        p = []
        for k in range(5):
            a = w + 72 * k
            if kerbe:
                p.append(spline([pol(r * .30, a - 36, x, y), pol(r * .80, a - 33, x, y), pol(r * 1.06, a - 13, x, y)], 10))
                p.append(np.array([pol(r * .84, a, x, y)]))
                p.append(spline([pol(r * 1.06, a + 13, x, y), pol(r * .80, a + 33, x, y), pol(r * .30, a + 36, x, y)], 10))
            else:
                p.append(bogen(pol(r * .56, a - 36, x, y), pol(r * .56, a + 36, x, y), r * .52))
        p = np.concatenate(p)
        self.zug(np.concatenate([p, p[:1]]), TINTE, D)
        for k in range(5):  # Staubfäden
            self.linie((x, y), pol(r * (.26 if not kerbe else .20), w + 36 * (not kerbe) + 72 * k, x, y))

    def spirale(self, x, y, r, w0=0., zahl=30, farbe=True):
        """Pfingstrose: Bogen an Bogen, von innen nach außen"""
        if farbe:
            self.fleck(x + r * .10, y + r * .12, r * .92)
        p, w = [(x, y)], w0
        while True:
            q = min(1, .13 + (w - w0) / (360 * 3.1))
            p.append(pol(r * q * .92, w, x, y))
            if q >= 1 and w - w0 > 360 * 3.75:
                break
            w += 118 - 62 * min(1, q * 1.15)
        self.zug(np.concatenate([bogen(a, b, .26 * math.dist(a, b)) for a, b in zip(p, p[1:])]), TINTE, D)


# Schrift aus einem Zug, die Zeichen gehen ineinander über
ZEICHEN = {"a": [(20, 24), (52, 24), (80, 16), (62, 4), (46, 10), (45, 40), (48, 74), (60, 50), (66, 34), (44, 72), (22, 72), (30, 50), (62, 44), (80, 64), (58, 94)],
           "ka": [(24, 22), (52, 18), (80, 16), (58, 36), (28, 74), (20, 58), (40, 42), (66, 42), (78, 60), (52, 94)],
           "yo": [(50, 8), (53, 40), (80, 30), (54, 40), (54, 74), (38, 88), (24, 78), (42, 68), (80, 86)],
           "ro": [(24, 14), (70, 12), (24, 58), (52, 46), (78, 58), (72, 80), (40, 96)],
           "shi": [(36, 8), (34, 44), (36, 78), (54, 92), (82, 74)],
           "mi": [(22, 20), (56, 15), (44, 46), (26, 78), (16, 68), (34, 56), (64, 66), (86, 74), (74, 44), (68, 72), (46, 96)],
           "no": [(56, 22), (48, 56), (28, 76), (18, 54), (38, 24), (66, 20), (84, 44), (76, 74), (54, 92)]}
AKAYOROSHI, MIYOSHINO = ("a", "ka", "yo", "ro", "shi"), ("mi", "yo", "shi", "no")


# ---------------------------------------------------------------- Die zwölf Monate
def januar(s):
    """Kiefer: Nadelbüschel aus Strahlen; der Kranich steht vor der Sonne"""
    def nadeln(x, y, r, von=180, bis=360, n=9, ohne=()):
        p = []
        for i, a in enumerate(np.linspace(von, bis, n)):
            if i not in ohne:
                p += [(x, y), pol(r * (1 - .14 * abs(2 * i / (n - 1) - 1) ** 2), a, x, y)]
        s.linie(*p, (x, y))

    s.fleck(588, 440, 292)
    s.linie((0, BO), (392, BO))
    s.kurve((392, BO), (396, 1170), (404, 1000))
    s.kurve((404, 1000), (300, 1012), (176, 1104))
    s.kurve((176, 1104), (176, 1040), (232, 976))
    s.kurve((232, 976), (150, 994), (116, 944), (180, 892))
    u = rohr(spline([(420, 800), (548, 690), (622, 560), (608, 430), (590, 330), (632, 258), (684, 246)]), [200, 132, 78, 56, 50, 58, 52])
    n = len(u) // 2
    vorn, hinten = u[:n], u[n:][::-1]
    if hinten[n // 2][0] > vorn[n // 2][0]:
        hinten, vorn = vorn, hinten
    s.kurve((180, 892), (118, 868), (150, 806), (240, 766), *map(tuple, hinten[22::16]), (884, 300))
    s.kurve((884, 300), *map(tuple, vorn[::-16][1:-2]), (590, 840), (536, 940), (478, 998))
    s.kurve((478, 998), (490, 1170), (496, BO))
    x, o, u = 1500, 540, 1240
    s.kurve((2386, 930), (2290, 800), (2130, 730), (1952, 690), (1800, 590), (1640, 480), (x, 452), (1370, 440), (1240, 366), n=40)
    nadeln(1240, 366, 226, 176, 356)
    nadeln(1952, 690, 226, 190, 370, ohne=(1,))
    s.linie((x, 452), (x, o))
    s.band(x, o, u, ROT, AKAYOROSHI)
    s.kurve((x, u), (x + 10, 1280), (x + 60, BO - 10), (x + 150, BO))
    s.linie((496, BO), (B, BO))
    s.kurve((2300, BO), (2420, 1290), (2440, 1150), (2380, 1020), (2386, 930), (2460, 800), (2470, 680), (2420, 560))
    nadeln(2420, 560, 290, 180, 360, 11)
    s.kurve((2440, 850), (2620, 760), (2800, 790), (3000, 850), (3220, 800), (3440, 690))
    nadeln(2730, 774, 208, 190, 350, 8)
    nadeln(3440, 690, 284, 186, 366, 11)
    s.kurve((3060, 846), (3200, 900), (3400, 960), (3610, 944))
    nadeln(3610, 944, 206, 190, 366, 8)


def februar(s):
    """Pflaume: Der Boden selbst wird zum kantigen Ast, der sich über alle vier Karten spannt"""
    ast = [(0, BO), (168, BO), (250, 1120), (190, 985), (420, 860), (700, 838), (860, 700), (1140, 610), (1290, 430), (1500, 392), (1790, 470), (1960, 640), (2250, 660), (2470, 520), (2760, 560), (2960, 740), (3230, 760), (3420, 930), (3600, 980), (3660, 1180), (3740, BO), (B, BO)]
    for p in ([(2250, 660), (2180, 440), (2230, 300)], [(2760, 560), (2850, 380), (2820, 230)], [(1140, 610), (1090, 400), (1130, 250)], [(2250, 660), (2330, 860), (2300, 1000)], [(3230, 760), (3330, 540), (3300, 400)],
              [(2960, 740), (2900, 960), (2960, 1090)], [(3420, 930), (3640, 760), (3680, 600)], [(3600, 980), (3470, 1140), (3440, 1210)]):
        s.linie(*p)
    s.linie(*ast)
    for x, y, r, w in ((1130, 236, 132, -80), (1830, 520, 118, -60), (2234, 270, 150, -100), (2490, 520, 140, -76), (2296, 1040, 130, 70), (2818, 206, 128, -90), (2972, 1130, 148, 100), (3296, 372, 150, -86), (3684, 566, 138, -70), (3432, 1226, 96, 90)):
        s.fuenf(x, y, r, w)
    # Buschsänger: singt mit gerecktem Hals
    s.kurve((420, 860), (404, 800), (330, 742), (288, 640), (306, 520), (330, 440), (300, 392), (204, 372))
    s.linie((204, 372), (306, 348), (222, 268))
    s.kurve((222, 268), (330, 292), (410, 316), (468, 392), (520, 480), (640, 600), (760, 742), (850, 872), (820, 896), (706, 800), (600, 770), (500, 800), (478, 852))
    s.kurve((420, 470), (470, 590), (590, 690), (706, 800))
    s.linie((388, 372), (390, 374), b=D * 1.7)
    x, o, u = 1500, 520, 1230
    s.linie((x, 392), (x, o))
    s.band(x, o, u, ROT, AKAYOROSHI)


def maerz(s):
    """Hängekirsche: Zweige fallen wie Regen; davor steht der Vorhang als Zug hinauf, hinüber und hinunter"""
    s.linie((0, BO), (84, BO), (84, 480))
    n, x0, br = 4, 84, 202
    for i in range(3):
        s.fleck(x0 + br * (i + 1), 890, 88, ROT)
    s.zug(np.concatenate([[(84, 480)]] + [bogen((x0 + br * i, 590), (x0 + br * (i + 1), 590), -62) for i in range(n)] + [[(892, 480), (892, BO), (976, BO)]]), TINTE, D)
    p = [(x0, 1190)]
    for i in range(n):  # Bahn für Bahn hinunter und wieder hinauf
        a = x0 + br * i
        p += list(bogen((a, 1190), (a + br, 1190), (30, -30, 34, -28)[i])) + ([(a + br, 590), (a + br, 1190)] if i < n - 1 else [])
    s.linie(*p)
    s.linie((976, BO), (B, BO))
    # Stamm auf der dritten Karte, die Zweige steigen auf und fallen
    s.kurve((2480, BO), (2540, 1240), (2520, 1060), (2590, 860), (2560, 640), (2620, 420))
    zweige = [[(2620, 420), (2500, 220), (2290, 190), (2140, 330), (2090, 560), (2100, 840)], [(2590, 800), (2440, 560), (2330, 620), (2300, 860), (2310, 1080)], [(2620, 420), (2380, 110), (2000, 110), (1800, 290), (1770, 560), (1780, 820)],
              [(2380, 118), (1900, 60), (1480, 104)], [(1480, 104), (1200, 90), (900, 40), (640, 90), (470, 230)], [(1190, 90), (1110, 240), (1080, 460), (1090, 700)], [(900, 40), (820, 120), (800, 250)],
              [(2620, 420), (2720, 200), (2900, 190), (3010, 340), (3040, 600), (3030, 880)], [(2572, 760), (2700, 560), (2790, 640), (2810, 860), (2800, 1060)], [(2720, 204), (3000, 70), (3260, 130), (3370, 330), (3390, 640), (3380, 940)], [(3000, 78), (3400, 40), (3640, 180), (3710, 420), (3720, 700)]]
    for z in zweige:
        s.kurve(*z, n=30)
    for x, y, r, w in ((2098, 440, 92, -80), (2100, 860, 112, 90), (2310, 1100, 108, 84), (1770, 600, 100, -70), (1782, 850, 114, 94), (1078, 440, 92, -100), (1094, 740, 112, 88), (450, 270, 128, 100), (800, 270, 110, 96), (640, 90, 84, -90), (2470, 200, 104, -90), (3040, 520, 100, -84), (3030, 910, 116, 92), (2800, 1080, 104, 96), (3384, 600, 104, -76), (3378, 970, 118, 86), (3680, 300, 106, -90), (3722, 730, 118, 90)):
        s.fuenf(x, y, r, w, True)
    x, o, u = 1440, 420, 1180
    s.linie((x, 116), (x, o))
    s.band(x, o, u, ROT, MIYOSHINO)


def april(s):
    """Glyzinie: Die Linie steigt zum Spalier hinauf und hängt sich in Schlingen herunter"""
    # Kuckuck am Ende einer Flugschleife
    s.linie((0, BO), (90, BO))
    s.kurve((90, BO), (300, BO - 6), (520, 1230), (560, 1060), (430, 990), (330, 1090), (420, 1240), (640, 1230), (760, 1060), (700, 880), (600, 790), n=40)
    vogel = [(600, 790), (560, 830), (430, 900), (300, 960), (226, 1000), (210, 976), (280, 900), (300, 860), (228, 868), (220, 840), (330, 780), (400, 700)]
    s.kurve(*vogel)
    s.kurve((400, 700), (330, 560), (250, 440), (232, 330), (300, 372), (420, 470), (500, 590), (536, 640))
    s.kurve((536, 640), (640, 560), (716, 470), (766, 452), (816, 478), (884, 520), (812, 540), (770, 580), (716, 690), (600, 790))
    s.linie((772, 504), (774, 506), b=D * 1.7)
    s.kurve((400, 700), (470, 690), (536, 640))
    s.kurve((560, 700), (590, 720), (610, 760))
    s.kurve((620, 640), (650, 664), (668, 700))
    s.kurve((884, 520), (930, 420), (900, 250), (1020, 150), (1300, 170), (1650, 120), (2000, 176), (2400, 128), (2800, 180), (3200, 120), (3560, 190), (3760, 420), (3700, 800), (3790, 1180), (3830, BO), n=40)
    s.linie((3830, BO), (B, BO))
    for x, l, a in ((1130, 700, 86), (1826, 900, 92), (2120, 560, 80), (2440, 980, 104), (2760, 640, 84), (3060, 860, 96), (3390, 1010, 104)):
        y0 = 150
        n = int(l / 88)
        t = np.linspace(0, 1, n * 26)
        w = t * n * math.tau
        br = a * (1 - t) ** .75 * np.minimum(1, .45 + t * 6) + 12
        for k in range(n):
            u = (k + .55) / n
            s.fleck(x + 14, y0 + 130 + (l - 60) * u, (a * (1 - u) ** .75 + 12) * .82)
        s.linie((x, y0), (x, y0 + 90))
        s.zug(np.stack([x + br * np.sin(w), y0 + 90 + (l - 60) * t + br * .62 * (1 - np.cos(w)) * .8], 1), TINTE, D)
    x, o, u = 1480, 330, 1090
    s.linie((x, 140), (x, o))
    s.band(x, o, u, ROT)


def mai(s):
    """Iris: Halme und Blüten aus dem Wasser; die Brücke läuft im Zickzack ins Weite"""
    def halm(x, h, neig, b=62):
        s.kurve((x - b / 2, BO), (x - b * .42 + neig * .25, BO - h * .55), (x + neig, BO - h))
        s.kurve((x + neig, BO - h), (x + b * .50 + neig * .35, BO - h * .5), (x + b / 2, BO))

    def iris(x, y, r, fuss, dreh=0):
        s.kurve((fuss, BO), ((x + fuss) / 2 + 14, (y + BO) / 2), (x, y + r * .2))
        s.fleck(x + r * .12, y + r * .16, r * .80)
        for sp in (0, 1):
            s.zug(leg(spline([(0, .1), (-.36, -.30), (-.40, -.86), (-.10, -1.02), (.02, -.55), (0, .1)], 14), x, y, r, dreh, sp), TINTE, D)
            s.zug(leg(spline([(0, .1), (-.55, -.10), (-1.02, .22), (-.98, .74), (-.62, .70), (-.30, .32), (0, .1)], 14), x, y, r, dreh, sp), TINTE, D)
        s.zug(leg(spline([(0, .1), (-.36, .50), (-.30, 1.02), (0, 1.16), (.30, 1.02), (.36, .50), (0, .1)], 14), x, y, r, dreh), TINTE, D)
        s.zug(leg([(0, .1), (0, .62)], x, y, r, dreh), TINTE, D)

    # Brücke: ein Rand hinauf, der andere zurück; an jedem Knick beginnt ein neues Brett
    mitte = np.array([(-60, 1286), (330, 1210), (470, 960), (800, 900), (890, 690), (1010, 668)], float)
    br = np.array([150, 140, 122, 106, 90, 86]) / 2
    ri = np.diff(mitte, axis=0); ri /= np.linalg.norm(ri, axis=1)[:, None]
    no = np.stack([ri[:, 1], -ri[:, 0]], 1)
    no = np.concatenate([no[:1], (no[:-1] + no[1:]) / (1 + (no[:-1] * no[1:]).sum(1))[:, None], no[-1:]])
    l, r = mitte + no * br[:, None], mitte - no * br[:, None]
    s.linie(*l); s.linie(*r)
    for i in range(1, 5):
        s.linie(l[i], r[i])
        s.linie(r[i], r[i] + [0, 96 - 10 * i])
    s.linie((0, BO), (976, BO))
    halm(700, 330, 60, 56); halm(790, 250, 70, 50)
    iris(300, 560, 176, 210, -6)
    halm(110, 560, -40, 58)
    t = np.linspace(976, B, 500)
    s.zug(np.stack([t, BO + 13 * np.sin((t - 976) / (B - 976) * math.tau * 9)], 1), TINTE, D)
    for x, h, n, b in ((1120, 980, -60, 66), (1210, 760, 50, 60), (1870, 700, 60, 62), (1960, 1150, -30, 72), (2060, 820, 90, 62), (2470, 1010, -70, 66), (2560, 760, 60, 60), (2860, 880, -80, 64), (2950, 1190, 20, 74), (3060, 930, 90, 64), (3540, 1060, -60, 68), (3640, 820, 80, 62), (3780, 620, 40, 56)):
        halm(x, h, n, b)
    for x, y, r, f, d in ((1780, 640, 128, 1740, 6), (2250, 520, 190, 2130, 4), (2700, 400, 176, 2700, -6), (2720, 860, 130, 2780, 8), (3300, 470, 206, 3230, 0), (3700, 330, 160, 3700, 8), (3440, 930, 124, 3420, -8)):
        iris(x, y, r, f, d)
    x, o, u = 1440, 380, 1120
    s.kurve((1200, 900), (1190, 500), (1240, 230), (1360, 180), (x, 260), (x, o), n=30)
    s.band(x, o, u, ROT)


def juni(s):
    """Pfingstrose: ein Knäuel aus Bögen; der Schmetterling zieht den Faden hinter sich her"""
    s.kurve((0, BO), (180, BO), (330, 1250), (300, 1120), (180, 1150), (240, 1290), (480, 1270), (640, 1130), (560, 960), (470, 800), n=36)
    s.linie((180, BO), (B, BO))
    x, y = 470, 700  # Falter, schräg von oben
    for sp in (0, 1):
        g = lambda p, n=16: s.zug(leg(spline(p, n), x, y, 1, -18, sp), TINTE, D)
        g([(0, -20), (-90, -170), (-230, -300), (-350, -300), (-372, -190), (-300, -60), (-150, 0), (0, 20)])
        g([(0, 20), (-130, 30), (-260, 90), (-270, 200), (-180, 270), (-90, 200), (-30, 110), (0, 60)])
        g([(0, -110), (-20, -190), (-70, -250), (-100, -240)])
        s.fleck(*leg([(-250, -190)], x, y, 1, -18, sp)[0], 54)
        s.fleck(*leg([(-176, 160)], x, y, 1, -18, sp)[0], 34)
        g([(-60, -60), (-190, -110)], 4)
    s.zug(leg(spline([(0, -110), (-22, -40), (-14, 60), (0, 150), (14, 60), (22, -40), (0, -110)]), x, y, 1, -18), TINTE, D)
    x, o, u = 1326, 420, 1170
    s.kurve((1070, BO), (1040, 1000), (1050, 560), (1130, 250), (1250, 210), (x, 300), (x, o), n=30)
    s.band(x, o, u, BLAU)

    def blatt(x, y, g, dreh):
        """Ein Blatt aus drei spitzen Fingern"""
        for a, l in ((-46, .86), (0, 1.1), (46, .86)):
            s.zug(leg(spline([(0, 0), (-46, -110), (-34, -210), (0, -290)], 12), x, y, g * l, dreh + a), TINTE, D)
            s.zug(leg(spline([(0, -290), (34, -210), (46, -110), (0, 0)], 12), x, y, g * l, dreh + a), TINTE, D)

    s.kurve((2130, BO), (2110, 1200), (2030, 1050))
    s.kurve((2750, BO), (2800, 1160), (2920, 860))
    s.kurve((3440, BO), (3520, 1290), (3570, 1190))
    s.kurve((2800, 1160), (3080, 1080), (3440, 720), (3600, 480))
    for q in ((2120, 1240, .86, 74), (2110, 1190, .72, -92), (2790, 1190, .86, -74), (3190, 1010, .84, 118), (3240, 960, .70, -20)):
        blatt(*q)
    s.spirale(1990, 640, 420, 20)
    s.spirale(2960, 540, 330, 200)
    s.spirale(3610, 1000, 240, 90)
    s.spirale(3650, 350, 176, 300)


def juli(s):
    """Buschklee: Ruten im Bogen, drei Blättchen an jedem Knoten; das Wildschwein ist die Bodenlinie selbst"""
    s.linie((0, BO), (300, BO))
    s.kurve((300, BO), (312, 1240), (296, 1180), (220, 1190), (120, 1176), (84, 1130), (106, 1080), (190, 1030), (270, 930), (300, 880))
    s.kurve((300, 880), (300, 800), (330, 770), (372, 830), (392, 872))
    borsten = [(392, 872)]
    ruecken = spline([(392, 872), (520, 812), (660, 826), (790, 900), (880, 1030)], 12)
    no = senkrecht(ruecken)
    for i in range(2, len(ruecken) - 3, 4):
        borsten += [tuple(ruecken[i] - no[i] * 62 + (ruecken[i + 1] - ruecken[i]) * 1.6), tuple(ruecken[min(i + 3, len(ruecken) - 1)])]
    s.linie(*borsten)
    s.kurve(borsten[-1], (892, 1020), (926, 1000), (944, 956), (912, 940), (900, 980), (900, 1060), (880, 1180), (872, BO))
    s.kurve((384, BO), (388, 1236), (470, 1226), (620, 1244), (740, 1226), (782, 1240), (790, BO))
    s.linie((300, BO), (384, BO)); s.linie((790, BO), (976, BO))
    s.linie((230, 1040), (232, 1042), b=D * 1.7)
    s.kurve((150, 1172), (176, 1130), (160, 1090))   # Hauer
    for x in (520, 610, 700):
        s.kurve((x, 960), (x + 26, 1010), (x + 20, 1070))
    s.linie((976, BO), (B, BO))

    def drei(x, y, g, w):
        for a in (-62, 0, 62):
            s.zug(leg(spline([(0, 0), (-.30, -.42), (-.24, -.88), (0, -1.06), (.24, -.88), (.30, -.42), (0, 0)], 8), x, y, g * (1 if a else 1.12), w + a), TINTE, D)

    def rute(*p, n=6, g=104, blueten=()):
        c = spline(p, 40)
        s.zug(c, TINTE, D)
        for i in range(n):
            j = int(len(c) * (.24 + .70 * i / (n - 1)))
            d = c[min(j + 3, len(c) - 1)] - c[j - 3]
            w = math.degrees(math.atan2(d[1], d[0])) + 90
            seite = 1 if i % 2 else -1
            q = c[j] + senkrecht(c)[j] * 24 * -seite
            drei(*c[j], g * (1 - .06 * i), w + seite * 62)
            for k in range(3):
                e = c[max(0, j - 6 - 9 * k)] + senkrecht(c)[max(0, j - 6 - 9 * k)] * (44 + 8 * k) * seite
                s.fleck(*e, 29 - 5 * k)
    rute((1800, BO), (1760, 900), (1640, 480), (1400, 230), (1150, 260), (1060, 440), n=7)
    rute((1960, BO), (1950, 900), (2060, 520), (2300, 330), (2560, 470), (2620, 760), n=7)
    rute((2080, BO), (2180, 1100), (2380, 900), (2600, 980), (2680, 1160), n=5)
    rute((3060, BO), (3010, 900), (2900, 480), (2740, 260), (2560, 220), n=5)
    rute((3180, BO), (3230, 860), (3400, 420), (3620, 330), (3790, 500), (3830, 780), n=7)
    rute((3240, BO), (3340, 1110), (3520, 960), (3690, 1040), (3740, 1190), n=5)
    x, o, u = 1420, 470, 1170
    s.linie((x, 246), (x, o))
    s.band(x, o, u, ROT)


def august(s):
    """Der Boden wölbt sich zum Hügel vor dem Mond; aus einem langen Halm fliegen die Gänse davon"""
    huegel = spline([(-300, BO + 60), (0, BO), (330, 1100), (700, 1010), (1100, 1080), (1560, 1240), (2000, 1210), (2500, 1060), (3000, 1040), (3480, 1200), (B, BO), (4200, BO + 60)], 50)
    s.fleck(500, 690, 372)
    s.flaeche(np.concatenate([huegel, [(4200, H + 50), (-300, H + 50)]]), s.grund)
    s.zug(huegel, TINTE, D)
    boden = lambda x: float(np.interp(x, huegel[:, 0], huegel[:, 1]))

    def gras(x, h, neig, wedel=True, l=1.):
        c = spline([(x, boden(x)), (x + neig * .12, boden(x) - h * .5), (x + neig * .5, boden(x) - h * .88), (x + neig, boden(x) - h)], 30)
        s.zug(c, TINTE, D)
        if not wedel:
            return
        v = 1 if neig > 0 else -1
        for i in range(7):  # Rispe: Zweiglein für Zweiglein, alle fallen zur selben Seite
            e = c[int((len(c) - 1) * (.76 + .04 * i))]
            k = l * (150 + 34 * i)
            s.kurve(e, e + [v * k * .34, -k * .20], e + [v * k * .74, -k * .06], e + [v * k * 1.04, k * .34])


    for q in ((2070, 620, 120, True, .8), (2290, 900, 130, True, 1.05), (2590, 500, 130, True, .8), (3020, 880, 130, True, 1.), (3330, 500, 140, True, .8), (3500, 800, 90, True, .95), (890, 150, 60, False)):
        gras(*q)

    def gans(x, y, g, dreh=0):
        teile = [spline([(-222, -30), (-172, -62), (-90, -36), (-34, -52)], 10), spline([(-34, -52), (30, -190), (160, -300)], 10), spline([(160, -300), (150, -196), (116, -110), (70, -40)], 10),
                 spline([(70, -40), (140, -30), (244, -34)], 10), spline([(244, -34), (190, 14), (80, 48), (-20, 42), (-100, 0), (-222, -30)], 10)]
        s.zug(leg(np.concatenate(teile), x, y, g, dreh), TINTE, D)
        return tuple(leg([(-222, -30), (244, -34)], x, y, g, dreh).ravel())
    a = gans(1190, 400, .72, 4); b = gans(1476, 640, .72, 4); c = gans(1750, 890, .72, 4)
    s.kurve(a[2:], (1420, 420), (1390, 530), (1290, 560), b[:2])
    s.kurve(b[2:], (1706, 660), (1676, 770), (1570, 800), c[:2])
    s.kurve(c[2:], (1984, 920), (1980, 1040), (1900, 1120), (1880, boden(1880)))


def september(s):
    """Chrysantheme: ein Kranz von Schlaufen; die Sakeschale steht auf der Linie"""
    def kiku(x, y, r, n=15, dreh=0):
        s.fleck(x + r * .12, y + r * .14, r * .88)
        p, d = [], 360 / n
        for k in range(n):
            a = dreh + k * d
            q = [pol(r * .36, a - d * .40, x, y), pol(r * .84, a - d * .36, x, y)]
            z = [pol(r * .84, a + d * .36, x, y), pol(r * .36, a + d * .40, x, y)]
            p += q + list(bogen(q[1], z[0], math.dist(q[1], z[0]) * .5, 14)) + z
        s.linie(*p, p[0])
        s.kurve(pol(r * .36, dreh - d * .4, x, y), *[pol(r * .22 * (1 - i / 9), dreh + 80 * i, x, y) for i in range(9)])

    def blatt(x, y, g, dreh, sp=False):
        s.zug(leg(spline([(0, 0), (-50, -30), (-110, -20), (-120, -80), (-70, -110), (-130, -140), (-120, -200), (-60, -196), (-40, -250), (0, -290), (40, -250), (60, -196), (120, -200), (130, -140), (70, -110), (120, -80), (110, -20), (50, -30), (0, 0)], 8), x, y, g, dreh, sp), TINTE, D)
        s.zug(leg([(0, 0), (0, -190)], x, y, g, dreh, sp), TINTE, D)

    # Schale
    s.linie((0, BO), (B, BO))
    s.linie((330, BO), (356, 1232)); s.linie((646, BO), (620, 1232))
    s.kurve((104, 930), (150, 1080), (250, 1186), (380, 1236), (488, 1244), (596, 1236), (726, 1186), (826, 1080), (872, 930), n=30)
    s.zug(np.concatenate([rund(488, 930, 384, 90, .17), [(872, 930)]]), TINTE, D)
    s.fleck(488, 1112, 74, ROT)
    kiku(488, 520, 262, 15, 6)
    s.kurve((560, 780), (600, 880), (560, 936), (470, 926), (440, 940))
    x, o, u = 1470, 400, 1140
    s.kurve((1160, BO), (1120, 900), (1150, 420), (1260, 200), (1390, 180), (x, 270), (x, o), n=30)
    s.band(x, o, u, BLAU)
    for p in ([(1770, BO), (1740, 1140), (1800, 960)], [(2380, BO), (2330, 1000), (2190, 700)], [(2360, 1140), (2500, 900), (2560, 520)], [(3080, BO), (3130, 1000), (3010, 700)], [(3110, 1120), (3330, 960), (3440, 560)], [(3560, BO), (3590, 1260), (3640, 1180)]):
        s.kurve(*p)
    for q in ((1136, 900, .72, -64), (2350, 1060, .92, -66), (2372, 1240, .84, 70), (2530, 760, .74, 76), (3112, 860, .72, 62), (3090, 1240, .86, -70), (3410, 720, .78, 74)):
        blatt(*q)
    for q in ((1840, 830, 232, 14, 4), (2150, 470, 268, 16, 0), (2590, 340, 214, 14, 8), (2960, 530, 246, 15, 3), (3470, 380, 270, 16, 6), (3660, 1010, 210, 14, 0), (2690, 1000, 170, 13, 0)):
        kiku(*q)
    s.kurve((2430, BO), (2560, 1240), (2660, 1170))


def oktober(s):
    """Ahorn: Der Wind ist die Linie, die Blätter hängen in seinen Schleifen"""
    s.linie((0, BO), (196, BO))
    s.kurve((196, BO), (232, 1190), (190, 1080), (176, 960), (206, 860))
    s.kurve((206, 860), (150, 872), (130, 930)); s.kurve((130, 930), (150, 850), (230, 806), (400, 820), (540, 806), (614, 700), (640, 560), (650, 476))
    s.kurve((650, 476), (590, 470), (548, 420)); s.kurve((548, 420), (620, 400), (674, 426))
    s.kurve((674, 426), (612, 330), (500, 280), (420, 180), n=30); s.kurve((562, 304), (600, 230), (590, 150)); s.linie((476, 250), (390, 268))
    s.kurve((700, 420), (720, 300), (800, 200), (790, 90), n=30); s.kurve((736, 266), (680, 180), (690, 110)); s.kurve((782, 228), (860, 180), (890, 110))
    s.linie((674, 426), (700, 420))
    s.kurve((700, 420), (770, 450), (850, 530), (866, 572)); s.kurve((866, 572), (850, 606), (790, 606), (736, 620), (724, 740), (752, 880), (720, 990), (706, 1140), (716, BO))
    s.kurve((280, BO), (310, 1190), (290, 1090), (340, 1000), (480, 990), (600, 1010), (640, 1130), (648, BO))
    s.linie((196, BO), (280, BO)); s.linie((648, BO), (976, BO))
    s.linie((750, 494), (752, 496), b=D * 1.7)
    for x, y, r in ((270, 880, 24), (360, 900, 28), (450, 876, 24), (540, 900, 26), (320, 950, 20), (420, 956, 22), (610, 830, 20)):
        s.fleck(x, y, r)
    wind = spline([(976, BO), (1130, 1290), (1220, 1130), (1110, 960), (1090, 640), (1210, 330), (1460, 200), (1760, 220), (1960, 420), (1920, 680), (1760, 700), (1740, 540), (1930, 430), (2280, 480), (2480, 760), (2430, 1040), (2240, 1080), (2200, 920), (2380, 820), (2700, 900), (2920, 1160), (3140, 1200), (3300, 1000), (3200, 700),
                   (3050, 540), (3130, 330), (3400, 230), (3640, 350), (3660, 600), (3500, 680), (3420, 560), (3560, 450), (3790, 640), (3800, 1000), (3740, 1240), (3830, BO), (B, BO)], 30)
    s.zug(wind, TINTE, D)

    def blatt(x, y, r, dreh, an):
        """Siebenlappig, nur gerade Striche; an: Stelle auf dem Wind"""
        w = [(0, 1), (24, .46), (44, .96), (68, .42), (86, .80), (112, .34), (132, .52), (180, .20)]
        p = [pol(r * q, a - 90 + dreh, x, y) for a, q in w] + [pol(r * q, -a - 90 + dreh, x, y) for a, q in w[::-1][1:]]
        s.fleck(x + r * .10, y + r * .04, r * .66)
        s.linie(*p)
        f = pol(r * .20, 90 + dreh, x, y)
        s.linie((x, y), f)
        ziel = wind[np.argmin(np.linalg.norm(wind - an, axis=1))]
        s.kurve(f, ((f[0] + ziel[0]) / 2 + 16, (f[1] + ziel[1]) / 2), tuple(ziel))
        for a, q in ((0, .6), (46, .54), (-46, .54)):
            s.linie((x, y), pol(r * q, a - 90 + dreh, x, y))
    for q in ((1190, 760, 170, 24, (1096, 860)), (1840, 960, 200, -20, (1840, 710)), (2150, 220, 210, 18, (2060, 430)), (2620, 480, 226, 30, (2440, 640)), (2560, 1190, 190, 160, (2420, 1050)), (2900, 830, 196, -16, (2780, 960)),
              (3390, 890, 190, 40, (3296, 1000)), (2820, 300, 170, -30, (3080, 420)), (3460, 1190, 180, 130, (3230, 1130)), (3790, 230, 180, 24, (3640, 350))):
        blatt(*q)
    x, o, u = 1500, 420, 1150
    s.linie((x, 200), (x, o))
    s.band(x, o, u, BLAU)


def november(s):
    """Weide im Regen: Oben laufen die Zweige entlang, unten geht der Dichter, zuletzt fällt die Linie als Blitz zu Boden"""
    s.fleck(476, 520, 344, ROT)
    s.zug(np.concatenate([rund(476, 520, 344, 100), [(820, 520)]]), TINTE, D)
    for k in range(14):
        s.linie((476, 520), pol(344, k * 360 / 14 + 6, 476, 520))
    s.zug(np.concatenate([rund(476, 520, 150, 60), [(626, 520)]]), TINTE, D)
    s.linie((0, BO), (376, BO))
    s.linie((376, BO), (376, 1240)); s.kurve((376, 1240), (300, 1244), (236, 1226)); s.kurve((236, 1226), (290, 1060), (316, 826))
    s.kurve((636, 826), (662, 1060), (716, 1226)); s.kurve((716, 1226), (650, 1244), (576, 1240)); s.linie((576, 1240), (576, BO), (976, BO))
    s.linie((450, BO), (450, 1244)); s.linie((502, BO), (502, 1244)); s.linie((376, BO), (450, BO)); s.linie((502, BO), (576, BO)); s.kurve((376, 1240), (476, 1250), (576, 1240))
    s.kurve((476, 864), (486, 1040), (476, 1240))
    # Frosch
    s.kurve((760, BO), (746, 1270), (800, 1200), (850, 1176)); s.kurve((850, 1176), (862, 1140), (890, 1150), (896, 1180)); s.kurve((896, 1180), (936, 1200), (910, 1236), (870, 1250), (880, BO))
    s.kurve((800, BO), (850, 1290), (812, 1250), (770, 1290))
    # Schwalbe, dann hinauf zu den Zweigen
    s.kurve((976, BO), (1300, BO - 20), (1560, 1230), (1500, 1080), (1300, 1120), (1330, 1260), (1600, 1250), (1790, 1050), (1700, 850), n=36)
    x, y, g, w = 1420, 700, 1.12, 24
    z = lambda *p, n=12: s.zug(leg(spline(p, n), x, y, g, w), TINTE, D)
    s.fleck(*leg([(-118, 14)], x, y, g, w)[0], 42, ROT)
    z((-196, -16), (-140, -62), (-60, -50)); z((-60, -50), (20, -230), (190, -380)); z((190, -380), (130, -200), (80, -30)); z((80, -30), (200, -40), (400, -120)); z((400, -120), (270, 0), (230, 30)); z((230, 30), (300, 70), (400, 150)); z((400, 150), (200, 90), (70, 66))
    z((70, 66), (120, 200), (120, 400)); z((120, 400), (0, 260), (-60, 60)); z((-60, 60), (-130, 40), (-196, -16))
    s.zug(leg([(-128, -26), (-126, -24)], x, y, g, w), TINTE, D * 1.7)
    p = leg([(230, 30)], x, y, g, w)[0]
    s.kurve((1700, 850), tuple(p))
    p = leg([(190, -380)], x, y, g, w)[0]
    s.kurve(tuple(p), (1790, 250), (1840, 130), (2000, 110), (2300, 150), (2600, 100), (2900, 150), (3240, 110), (3480, 150), n=36)

    def zweig(x, l, neig, n):
        c = spline([(x, 124), (x + neig * .15, 124 + l * .4), (x + neig, 124 + l)], 40)
        s.zug(c, TINTE, D)
        for i in range(n):
            q = c[int(len(c) * (.22 + .74 * i / (n - 1)))]
            v = 1 if i % 2 else -1
            s.zug(np.concatenate([bogen(q, q + [v * 62, 150], 26), bogen(q + [v * 62, 150], q, 26)]), TINTE, D)
    for q in ((1890, 760, -20, 5), (2060, 1000, -30, 7), (2210, 640, -10, 4), (2700, 980, 30, 7), (2850, 700, 20, 5), (3010, 1060, 24, 7), (3190, 800, 10, 5)):
        zweig(*q)
    x, o, u = 2452, 400, 1130
    s.linie((x, 124), (x, o))
    s.band(x, o, u, ROT)
    # Donnertrommel und Blitz
    s.linie((3480, 150), (3800, 210), (3560, 560), (3760, 590), (3480, 1000), (3650, 1030), (3420, BO), (B, BO))
    s.fleck(3390, 440, 118, "#f2b632")
    s.zug(np.concatenate([rund(3390, 440, 118, 60), [(3508, 440)]]), TINTE, D)
    for k in range(3):
        a = 120 * k
        s.kurve(pol(118, a, 3390, 440), pol(74, a + 40, 3390, 440), pol(30, a + 20, 3390, 440), pol(6, a, 3390, 440))
    s.linie((3480, 150), (3420, 326))


def dezember(s):
    """Paulownie: Rispen über großen Blättern; der Schweif des Phönix reicht über den Rand der Karte"""
    gold = "#f0b43a"
    s.fleck(356, 420, 300, gold)
    s.linie((0, BO), (B, BO))
    s.linie((430, BO), (440, 1190), (420, 1070)); s.linie((516, BO), (516, 1190), (500, 1064))
    c = spline([(262, 372), (330, 380), (356, 470), (322, 590), (330, 720), (420, 820)], 20)
    u = rohr(c, [58, 74, 62, 60, 84, 170]); n = len(c)
    l, r = u[:n], u[n:][::-1]
    if l[n // 2][0] > r[n // 2][0]:
        l, r = r, l
    s.kurve((150, 420), tuple(l[2]), *map(tuple, l[12:-6:14]), (300, 900), (350, 1020), (470, 1080), (600, 1020), (690, 900), n=14)
    s.kurve((150, 420), (214, 360), tuple(r[2]), *map(tuple, r[12:-6:14]), (500, 760), n=14)
    s.linie((282, 372), (284, 374), b=D * 1.7)
    for p in ([(300, 346), (330, 250), (420, 200), (500, 224)], [(322, 350), (380, 290), (470, 286), (536, 326)], [(338, 366), (400, 350), (470, 372), (506, 420)]):   # Kamm
        s.kurve(*p); s.fleck(*p[-1], 26, TINTE)
    # Schwinge: Feder für Feder hinaus und zurück
    for i, (w, k) in enumerate(((-66, 500), (-52, 560), (-38, 560), (-24, 480))):
        a = np.array([500 + 34 * i, 790 + 34 * i]); q = np.array(pol(k, w, *a))
        s.zug(np.concatenate([bogen(a, q, k * .13), bogen(q, a + [34, 34], k * .07)]), TINTE, D)
    for p, k in (([(690, 900), (880, 930), (1060, 840), (1180, 620), (1210, 360), (1120, 220), (1000, 250), (1010, 370), (1090, 380)], 66), ([(660, 950), (860, 1010), (1100, 960), (1260, 800), (1300, 620), (1220, 540), (1140, 600), (1180, 690)], 54), ([(610, 1010), (740, 1130), (920, 1210), (1130, 1190), (1250, 1080), (1210, 980), (1110, 1000), (1120, 1090)], 46)):
        s.fleck(*np.mean(p[-4:], 0), k, gold)
        s.kurve(*p, n=30)

    def blatt(x, y, g, dreh):
        for sp in (False, True):
            s.zug(leg(np.concatenate([spline([(0, 0), (-.20, .18), (-.56, .12), (-.82, -.12), (-1.06, -.46)], 12), spline([(-1.06, -.46), (-.72, -.44), (-.46, -.60), (-.34, -.92), (0, -1.40)], 12)]), x, y, g, dreh, sp), TINTE, D)
            s.zug(leg([(0, 0), (-.60, -.24)], x, y, g, dreh, sp), TINTE, D)
        s.zug(leg([(0, 0), (0, -1.0)], x, y, g, dreh), TINTE, D)

    def rispe(x, y, h, dreh, n):
        c = leg(spline([(0, 0), (6, -h * .5), (0, -h)], 20), x, y, 1, dreh)
        s.zug(c, TINTE, D)
        for i in range(n):  # Glocken, zur Spitze hin kleiner
            t = i / n
            q = c[int((.34 + .56 * t) * (len(c) - 1))]
            k = 120 * (1 - .42 * t)
            for v in (-1, 1):
                w = dreh + v * 58
                s.fleck(*leg([(6, -k * .66)], *q, 1, w)[0], k * .32)
                s.zug(leg(spline([(0, 0), (-k * .30, -k * .5), (-k * .30, -k * .92), (0, -k * 1.02), (k * .30, -k * .92), (k * .30, -k * .5), (0, 0)], 8), *q, 1, w), TINTE, D)
        k = c[-1] + [0, -30]
        s.fleck(k[0] + 4, k[1] + 6, 30); s.zug(np.concatenate([rund(*k, 32, 24, 1), rund(*k, 32, 24, 1)[:1]]), TINTE, D)
    for x, y, g, h in ((1652, 960, 270, 660), (2440, 900, 300, 700), (3240, 960, 290, 600), (3740, 700, 200, 470)):
        s.linie((x, BO), (x, y))
        rispe(x, y, h, 0, 4); rispe(x, y, h * .74, -34, 3); rispe(x, y, h * .74, 34, 3)
        s.flaeche(leg(np.concatenate([[(0, 0)], bogen((-.9, -.1), (.9, -.1), -.3)]), x, y, g, 0), s.grund)
        blatt(x, y, g, -98); blatt(x, y, g, 98)


MONATE = [januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember]


@lru_cache(2)
def monat(m):
    s = Strich(m)
    MONATE[m - 1](s)
    return s


def male(k):
    m = teile(k)[0]
    return monat(m).bild(REIHE[m].index(k[3:]))


QUELLEN = """Kartendesign „Ein Strich“: 48 WebP-Dateien (dazu klein/), eine Linie läuft durch alle Karten

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/strich.py
"""

if __name__ == "__main__":
    los("strich", male, QUELLEN, flach=True)
