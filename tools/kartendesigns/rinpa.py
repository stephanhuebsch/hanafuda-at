"""Kartendesign „Rinpa“: flache Farben auf Blattgold, nach der Schule von Sōtatsu, Kōrin und Sekka

    python tools/kartendesigns/rinpa.py                    schreibt vendor/cards-rinpa
    python tools/kartendesigns/rinpa.py ORDNER [MONAT …]   zeichnet nur einen Probebogen dorthin

Regeln: Kein Umriss, kein Verlauf, kein Schatten. In jedem Monat läuft ein Ding durch alle vier Karten: ein Ast, ein Bach, Hügel, eine Ranke, ein Steg. Der Grund ist
Gold, nur im August Silber. Die Farben sind die der alten Schirme: Malachit, Azurit, Muschelweiß, Zinnober und Tusche. Streifen hängen an einer Schnur.
"""
from linien import *
from natur import schrift as pinselschrift

GOLD, FUGE, SILBER, FUGE2 = "#dcb768", "#d3ab59", "#b4bcc0", "#a9b1b6"
GRUEN, HELLG, HOLZ, ROT, WEISS, TUSCHE = "#23563f", "#4d8257", "#3a2a25", "#c8372a", "#fbf6ea", "#201c1c"
BLAU, HELLB, ROSA, TIEFROT, STREIFEN = "#263f86", "#4a6cb8", "#e59a94", "#8f1f1a", "#2f5bb5"


class Rinpa(Blatt):
    def __init__(self, m):
        super().__init__(SILBER if m == 8 else GOLD)
        f = FUGE2 if m == 8 else FUGE
        for x in range(0, B, 488):   # Blattgold: kaum sichtbare Stöße der quadratischen Blätter
            self.rechteck(x, 0, 5, H, f)
        for y in range(200, H, 488):
            self.rechteck(0, y, B, 5, f)

    def band(self, x, ast, f, schrift=None, oben=470, b=246, h=830):
        self.zug([(x, ast), (x, oben)], HOLZ, 9)
        self.rechteck(x - b / 2, oben, b, h, f)
        if schrift:
            for t in pinselschrift(schrift, x, oben + h / 2, h * .86, b * .74):
                self.flaeche(t.p, TUSCHE)

    def r(self, p, b, f, n=30, extra=""):
        self.flaeche(rohr(spline(p, n), b), f, extra)


def januar(s):
    """Kiefer: ein Ast vom rechten Rand bis zum Kranich"""
    def polster(x, y, w, h, f, n):
        r1 = h * .40
        s.rechteck(x - w / 2 + r1, y - r1 * 1.2, w - 2 * r1, r1 * 1.2, f)
        for i in range(n):
            u = 2 * i / (n - 1) - 1
            hoch = (h - r1) * (1 - abs(u) ** 1.7)
            a, b, r = x + (w / 2 - r1) * u, y - r1 - hoch * .78, r1 + hoch * .22
            s.kreis(a, b, r, f); s.rechteck(a - r * .8, b, r * 1.6, y - b - r1 * .9, f)
    s.kreis(420, 470, 300, ROT)
    s.r([(4040, 1360), (3740, 1240), (3440, 1100), (3180, 1010), (2940, 850), (2700, 640), (2440, 560), (2180, 600), (1960, 500), (1740, 320), (1480, 260), (1240, 290), (1040, 250)], [200, 178, 158, 138, 118, 98, 80, 64, 50, 38, 27, 16], HOLZ, 40)
    for p, b in (([(3210, 1030), (3260, 860), (3400, 700), (3540, 560)], [96, 58, 40, 26]), ([(2690, 650), (2650, 860), (2500, 1000), (2330, 1050)], [70, 46, 34, 22]), ([(2450, 570), (2480, 440), (2570, 330)], [56, 38, 26])):
        s.r(p, b, HOLZ)
    for q in ((3470, 590, 800, 236, GRUEN, 7), (2620, 356, 800, 226, GRUEN, 7), (2290, 1096, 560, 168, GRUEN, 6), (1090, 300, 660, 186, GRUEN, 6)):
        polster(*q)
    s.band(1560, 270, ROT, "akayoroshi")
    for p in ([(520, 1080), (528, 1300), (520, 1640)], [(596, 1080), (612, 1300), (608, 1640)]):
        s.zug(spline(p), TUSCHE, 15)
    for p, k in (([(640, 900), (790, 980), (872, 1110), (900, 1260)], 118), ([(600, 940), (730, 1030), (796, 1150), (806, 1290)], 118), ([(560, 980), (660, 1070), (706, 1170), (706, 1280)], 108)):
        s.r(p, [20, k, k * .9, k * .55, 3], TUSCHE)
    s.flaeche(spline([(316, 900), (352, 806), (450, 776), (580, 812), (700, 896), (770, 984), (690, 1010), (600, 1076), (470, 1100), (366, 1030)], 30, True), WEISS)
    s.r([(470, 900), (380, 800), (372, 680), (430, 560), (414, 440), (330, 404)], [3, 74, 78, 62, 54, 52, 50], TUSCHE, 40)
    s.r([(438, 520), (426, 450), (376, 404), (318, 402)], [3, 34, 44, 50], WEISS, 40)
    s.flaeche(rohr(np.linspace((330, 402), (120, 452), 30), [50, 26, 14, 3]), TUSCHE)
    s.r([(404, 402), (366, 376), (312, 376)], [6, 26, 10], TIEFROT, 20)


def februar(s):
    """Pflaume: links rot, rechts weiß, dazwischen ein dunkler Bach mit Wirbeln wie auf Kōrins Schirm"""
    links = spline([(2700, -40), (2560, 260), (2700, 560), (2560, 900), (2100, 1240), (1960, 1640)], 40)
    rechts = spline([(2960, -40), (2900, 220), (3130, 520), (3180, 880), (3420, 1200), (3440, 1640)], 40)
    s.flaeche(np.concatenate([links, rechts[::-1]]), "#2b3a4c")
    k = s.ausschnitt(np.concatenate([links, rechts[::-1]]))
    silber = "#a9b8bd"
    for u in np.linspace(.09, .91, 7):
        m = links * (1 - u) + rechts * u
        s.zug(m + senkrecht(m) * (24 * np.sin(np.arange(len(m)) / 13 + u * 5))[:, None], silber, 9, k)
    def wirbel(x, y, r, v):
        t = np.linspace(0, 2.6 * math.tau, 120)
        s.kreis(x, y, r * 1.12, "#2b3a4c", k)
        s.zug(np.stack([x + v * r * (1 - t / t[-1]) * np.cos(t), y + r * (1 - t / t[-1]) * np.sin(t)], 1), silber, 9, k)
    for q in ((2810, 430, 96, 1), (2960, 900, 130, -1), (2560, 1210, 150, 1), (3130, 1350, 140, -1), (2230, 1500, 120, -1)):
        wirbel(*q)
    # Äste: links aufsteigend, rechts aus dem Bild herein
    for p, b in (([(-80, 1330), (240, 1180), (520, 1110), (860, 960), (1080, 640), (1330, 330), (1700, 250), (2120, 420)], [150, 120, 100, 84, 64, 48, 34, 10]), ([(980, 800), (1100, 960), (1180, 1200)], [50, 34, 8]), ([(1240, 420), (1180, 240), (1210, 90)], [40, 26, 8]), ([(1840, 280), (2000, 160), (2230, 130)], [28, 20, 6]), ([(1960, 340), (2080, 560), (2240, 700)], [26, 18, 5]),
                 ([(4000, 1180), (3840, 960), (3700, 640), (3560, 400), (3340, 250)], [150, 110, 76, 48, 10]), ([(3780, 830), (3620, 860), (3500, 990)], [54, 34, 8]), ([(3640, 520), (3740, 330), (3730, 130)], [44, 28, 8]), ([(3560, 400), (3420, 440), (3320, 560)], [36, 22, 6])):
        s.r(p, b, HOLZ)
    def ume(x, y, g, f, kern, w):
        for i in range(5):
            s.kreis(*pol(g * .56, w + 72 * i, x, y), g * .47, f)
        s.kreis(x, y, g * .5, f)
        for i in range(7):
            a = w + 36 + 360 / 7 * i
            s.zug([pol(g * .12, a, x, y), pol(g * .50, a, x, y)], kern, g * .045); s.kreis(*pol(g * .54, a, x, y), g * .075, kern)
        s.kreis(x, y, g * .13, kern)
    r = np.random.default_rng(4)
    for x, y, g in ((1130, 560, 96), (1050, 400, 70), (1210, 120, 82), (1330, 250, 104), (1180, 1190, 88), (1070, 960, 62), (1800, 190, 96), (2190, 130, 92), (2010, 300, 70), (2140, 460, 108), (2240, 690, 96), (2060, 610, 66), (170, 1270, 96), (30, 1180, 70), (860, 1080, 60)):
        s.kreis(x, y, 0, ROT); ume(x, y, g, ROT, "#f3cf7c", r.uniform(0, 72))
    for x, y, g in ((3340, 250, 110), (3500, 330, 74), (3730, 140, 100), (3790, 330, 72), (3320, 570, 92), (3610, 560, 104), (3500, 990, 104), (3640, 860, 76), (3830, 760, 98), (3700, 1080, 58), (3860, 1000, 70)):
        ume(x, y, g, WEISS, "#c8932e", r.uniform(0, 72))
    s.band(1530, 280, ROT, "akayoroshi")
    # Buschsänger beugt sich kopfüber zur Blüte
    oliv, dunkel, hell = "#77803a", "#4b5426", "#f2e6c3"
    s.r([(610, 640), (740, 470), (820, 250)], [120, 66, 34], dunkel)
    s.flaeche(spline([(300, 960), (290, 860), (350, 780), (450, 650), (580, 560), (690, 580), (700, 700), (610, 850), (480, 960), (380, 1010)], 24, True), oliv)
    s.flaeche(spline([(300, 960), (350, 900), (470, 850), (600, 720), (700, 640), (700, 700), (610, 850), (480, 960), (380, 1010)], 24, True), hell)
    s.flaeche(spline([(450, 700), (560, 590), (700, 480), (680, 620), (570, 760), (480, 790)], 24, True), dunkel)
    s.flaeche([(306, 910), (236, 1030), (344, 990)], TUSCHE); s.kreis(362, 878, 17, TUSCHE); s.zug(spline([(322, 850), (370, 822), (430, 800)]), hell, 12)
    for x in (560, 630):
        s.zug([(x, 850 - (x - 560) * .5), (x + 26, 1070 - (x - 560) * .3)], TUSCHE, 12)


def maerz(s):
    """Kirsche: runde Hügel wie in Yoshino, darauf Blüten in Büscheln; der Vorhang ist zur Seite gerafft"""
    def huegel(x, y, r, f, platt=.8):
        s.flaeche(rund(x, y, r, 120, platt), f)
    def sakura(x, y, g, f, kern, w):
        for i in range(5):
            s.flaeche(leg(np.concatenate([spline([(0, .04), (-.40, -.30), (-.46, -.78), (-.20, -1.0)], 7), [(0, -.84)], spline([(.20, -1.0), (.46, -.78), (.40, -.30), (0, .04)], 7)]), x, y, g, w + 72 * i), f)
        for i in range(5):
            s.zug([(x, y), pol(g * .48, w - 54 + 72 * i, x, y)], kern, g * .05)
        s.kreis(x, y, g * .11, kern)
    def busch(x, y, r, seed, f, f2):
        """Krone aus Kreisen, darauf einzelne Blüten"""
        q = np.random.default_rng(seed)
        for i in range(8):
            s.kreis(*pol(r * .60, 45 * i + 10, x, y), r * .44, f)
        s.kreis(x, y, r * .8, f)
        for i in range(11):
            a, l = 137.5 * i, r * .92 * math.sqrt((i + .4) / 11)
            sakura(*pol(l, a, x, y), r * q.uniform(.17, .22), f2, TIEFROT, q.uniform(0, 72))
    huegel(1150, 1560, 620, HELLG); huegel(2900, 1500, 760, HELLG); huegel(3900, 1500, 520, HELLG)
    for x, y in ((1130, 860), (2620, 760), (3180, 740), (3830, 900)):
        s.r([(x, y + 420), (x - 16, y + 200), (x, y)], [40, 30, 20], HOLZ)
    busch(2560, 700, 250, 1, WEISS, ROSA); busch(3230, 640, 280, 2, ROSA, WEISS); busch(3830, 830, 230, 3, WEISS, ROSA)
    huegel(2060, 1720, 840, GRUEN); huegel(3420, 1830, 860, GRUEN)
    for x, y in ((1950, 860), (2800, 1130), (3560, 1040)):
        s.r([(x + 10, y + 360), (x - 10, y + 180), (x, y)], [46, 34, 22], HOLZ)
    busch(2080, 800, 270, 4, ROSA, WEISS); busch(2850, 1090, 220, 5, WEISS, ROSA); busch(3600, 1190, 230, 6, ROSA, WEISS); busch(1130, 740, 190, 7, WEISS, ROSA)
    # Vorhang: drei Bahnen, zur linken Seite hochgebunden
    oben = lambda x: 500 + 50 * math.sin(x / 976 * math.pi)
    violett = "#4a2a63"
    for i, (x0, x1, f) in enumerate(((760, 990, violett), (505, 775, WEISS), (250, 520, violett), (-20, 265, WEISS))):
        a = np.array([(x, oben(x)) for x in np.linspace(x0, x1, 12)])
        re = spline([a[-1], (x1 - 60, 840 + i * -40), (x1 - 330 + 70 * i, 1170 - 40 * i), (120 + 26 * (3 - i), 1330)], 20)
        li = spline([a[0], (x0 - 60, 800 - 40 * i), (x0 - 300 + 70 * i, 1090 - 40 * i), (90 + 26 * (3 - i), 1330)], 20)
        s.flaeche(np.concatenate([a, re, li[::-1]]), f)
    s.flaeche(spline([(60, 1310), (190, 1310), (280, 1470), (330, 1640), (-60, 1640), (0, 1470)], 14, True), violett)
    s.flaeche(spline([(110, 1330), (160, 1330), (190, 1480), (210, 1640), (80, 1640), (90, 1480)], 14, True), WEISS)
    s.r([(20, 1330), (120, 1352), (230, 1322)], [40, 48, 40], ROT); s.r([(200, 1330), (290, 1420), (300, 1540)], [26, 22, 24], ROT); s.r([(190, 1330), (240, 1450), (220, 1560)], [26, 22, 24], ROT)
    s.zug([(x, oben(x) - 4) for x in np.linspace(-20, 1000, 40)], HOLZ, 26)
    for x, y in ((645, 720), (850, 690), (390, 720)):
        sakura(x, y, 84, "#e8c062" if x != 645 else violett, violett if x != 645 else WEISS, 0)
    for x, y, g, w, f in ((90, 190, 150, 10, WEISS), (330, 300, 130, 40, ROSA), (560, 130, 160, 60, WEISS), (800, 270, 120, 20, ROSA), (300, 40, 110, 0, ROSA), (900, 60, 120, 50, WEISS)):
        sakura(x, y, g, f, TIEFROT, w)
    s.r([(980, 60), (1240, 150), (1500, 130), (1760, 210)], [46, 34, 24, 8], HOLZ)
    for x, y, g, w, f in ((1230, 130, 96, 10, WEISS), (1370, 210, 80, 40, ROSA), (1740, 210, 100, 5, WEISS), (1640, 120, 76, 30, ROSA)):
        sakura(x, y, g, f, TIEFROT, w)
    s.band(1530, 140, ROT, "miyoshino", 450)


def april(s):
    """Glyzinie: Ranken wie mit einem Zug geschrieben, die Trauben daran weiß und blau"""
    for p, b in (([(4020, 520), (3700, 330), (3380, 420), (3200, 250), (3400, 90), (3620, 210), (3360, 380), (2960, 240), (2600, 130), (2280, 300), (2420, 470), (2560, 320), (2300, 130), (1900, 190), (1500, 130), (1180, 230), (960, 130)], [90, 78, 66, 58, 54, 50, 46, 44, 40, 38, 34, 32, 30, 28, 24, 18, 6]), ([(4020, 160), (3800, 120), (3660, 300), (3480, 330)], [60, 44, 30, 8]), ([(1840, 180), (1980, 340), (2160, 300)], [24, 18, 5]), ([(2900, 220), (2800, 400), (2900, 520)], [30, 20, 5])):
        s.r(p, b, HOLZ)
    def blattpaar(x, y, g, w, f):
        c = spline([(0, 0), (.06, .5), (0, 1)], 14)
        s.zug(leg(c, x, y, g, w), f, g * .02)
        for i in range(5):
            u = .16 + .17 * i
            for v in (-1, 1):
                s.flaeche(leg(np.concatenate([bogen((0, 0), (0, 1), .17), bogen((0, 1), (0, 0), .17)]), *leg([(.05, u)], x, y, g, w)[0], g * (.34 - .02 * i), w - v * 56), f)
        s.flaeche(leg(np.concatenate([bogen((0, 0), (0, 1), .17), bogen((0, 1), (0, 0), .17)]), *leg([(0, .96)], x, y, g, w)[0], g * .32, w), f)
    for q in ((1120, 220, 270, 40, HELLG), (1840, 190, 260, -40, GRUEN), (2300, 160, 290, 70, GRUEN), (2680, 150, 270, -60, HELLG), (3160, 300, 300, 30, GRUEN), (3560, 230, 280, -66, HELLG), (3830, 260, 300, 20, GRUEN), (3050, 260, 260, 80, HELLG)):
        blattpaar(*q)
    def traube(x, y, l, b, f1, f2, bieg=0.):
        """Zwei Reihen Blüten an einem Stiel, unten Knospen"""
        c = spline([(x, y), (x + bieg * .3, y + l * .5), (x + bieg, y + l)], 40)
        s.zug(c, HELLG, 9)
        n = int(l / 46)
        for i in range(n):
            u = i / (n - 1)
            q, k = c[int((len(c) - 1) * u)], b * (1 - .78 * u ** 1.3)
            if u > .84:
                s.flaeche(rund(*q, k * .42, 20, 1.2), f1); continue
            for v in (-1, 1):
                m = q + [v * k * .60, 0]
                s.flaeche(leg(rund(0, 0, .56, 30, .66), *m, k, v * 24), f1)
                s.flaeche(leg(rund(0, 0, .30, 24, .60), *(m + [v * k * .06, k * .16]), k, v * 24), f2)
    for q in ((1260, 250, 760, 104, WEISS, HELLB, -30), (1810, 230, 880, 110, BLAU, "#8ea4da", 30), (2150, 330, 700, 104, WEISS, HELLB, -20), (2470, 420, 960, 126, BLAU, "#8ea4da", -30), (2800, 420, 680, 108, WEISS, HELLB, 20), (3230, 400, 1010, 128, WEISS, HELLB, 30), (3560, 340, 820, 116, BLAU, "#8ea4da", -20), (3810, 470, 700, 108, WEISS, HELLB, 0)):
        traube(*q)
    s.band(1530, 140, ROT)
    # Kuckuck stürzt nach rechts unten, die Flügel weit offen
    z = lambda p: leg(np.array(p, float) - [480, 800], 470, 820, 1, 0)
    grau, dunkel = "#5a6470", "#2f3842"
    for d in (-60, 0, 60):
        s.flaeche(z(rohr(spline([(370, 640), (270 + d * .8, 480 - d * .3), (190 + d * 1.5, 320 - d * .7)], 12), [54, 58, 40])), TUSCHE); s.kreis(*z([(196 + d * 1.46, 336 - d * .68)])[0], 14, WEISS)
    s.flaeche(z(spline([(440, 660), (600, 560), (790, 470), (900, 330), (890, 560), (780, 740), (600, 840)], 24, True)), dunkel)
    s.flaeche(z(spline([(400, 720), (300, 860), (120, 960), (50, 1130), (260, 1120), (430, 1020), (530, 880)], 24, True)), dunkel)
    s.flaeche(z(spline([(500, 640), (640, 580), (780, 510), (740, 640), (600, 740)], 24, True)), grau); s.flaeche(z(spline([(400, 780), (340, 900), (210, 1000), (330, 1020), (460, 900)], 24, True)), grau)
    s.flaeche(z(spline([(330, 600), (420, 620), (560, 720), (690, 880), (740, 990), (690, 1040), (590, 1000), (450, 880), (350, 720)], 24, True)), grau)
    k = s.ausschnitt(z(spline([(400, 740), (560, 860), (640, 960), (600, 1010), (450, 890), (350, 730)], 24, True)))
    s.flaeche(z([(300, 600), (800, 600), (800, 1100), (300, 1100)]), WEISS, k)
    for i in range(7):
        s.zug(z([(380 + 36 * i, 830 + 30 * i), (450 + 36 * i, 730 + 30 * i)]), TUSCHE, 11, k)
    s.flaeche(z([(700, 1030), (790, 1090), (742, 980)]), "#d98a2b"); s.kreis(*z([(684, 962)])[0], 24, "#e8c062"); s.kreis(*z([(684, 962)])[0], 12, TUSCHE)


def mai(s):
    """Iris: Kōrins Gruppen auf Gold, davor der Steg aus versetzten Bohlen"""
    def iris(x, y, g, f, f2):
        for v in (-1, 1):
            s.flaeche(leg(spline([(0, 0), (v * .20, -.30), (v * .50, -.62), (v * .34, -.98), (v * .06, -.74)], 9, True), x, y, g), f)
        s.flaeche(leg(spline([(0, .06), (-.24, -.34), (-.20, -.86), (.02, -1.10), (.22, -.86), (.24, -.34)], 9, True), x, y, g), f2)
        for v in (-1, 1):
            s.flaeche(leg(spline([(0, -.10), (v * .44, -.28), (v * .94, -.10), (v * 1.04, .34), (v * .70, .60), (v * .30, .36)], 9, True), x, y, g), f)
        s.flaeche(leg(spline([(0, -.14), (-.32, .16), (-.46, .62), (-.20, .98), (.18, .98), (.46, .62), (.32, .16)], 9, True), x, y, g), f2)
        s.flaeche(leg(np.concatenate([bogen((0, .02), (0, .56), .07), bogen((0, .56), (0, .02), .07)]), x, y, g), "#e8c062")
    def gruppe(x, y, n, h, seed, bl):
        r = np.random.default_rng(seed)
        for i in range(n):
            a = x + (i - (n - 1) / 2) * 62
            nei = (i - (n - 1) / 2) * 26 + r.normal(0, 26)
            s.flaeche(rohr(spline([(a, y + r.uniform(-40, 50)), (a + nei * .35, y - h * .5), (a + nei, y - h * r.uniform(.72, 1.05))], 20), [6, 62, 74, 70, 50, 4]), GRUEN if i % 3 else HELLG)
        for dx, b, g in bl:
            s.zug(spline([(x + dx * .4, y), (x + dx * .8, (y + b) / 2), (x + dx, b)]), GRUEN, 26)
        for dx, b, g in bl:
            iris(x + dx, b, g, BLAU, HELLB)
    gruppe(560, 860, 6, 600, 1, [(-150, 420, 140), (70, 250, 150), (230, 470, 130)])
    gruppe(1180, 1000, 4, 560, 2, [(-20, 420, 140)])
    gruppe(1900, 1130, 5, 640, 3, [(-60, 640, 136), (90, 420, 150)])
    gruppe(2460, 1260, 7, 800, 4, [(-170, 700, 160), (40, 400, 176), (190, 800, 150)])
    gruppe(3080, 1080, 6, 740, 5, [(-120, 540, 164), (90, 330, 160)])
    gruppe(3660, 1270, 7, 860, 6, [(-190, 660, 170), (30, 430, 172), (190, 740, 160)])
    # Steg: versetzte Bohlenpaare, von oben gesehen, mit Moos auf dem Holz
    def bohlen(x, y, l, st):
        for i in (0, 1):
            o = y + i * 152
            s.flaeche([(x, o), (x + l, o + st), (x + l, o + st + 136), (x, o + 136)], HOLZ if i else "#5b4336")
    for x, y in ((40, 1130), (480, 1240), (800, 1420), (1180, 1500)):
        s.rechteck(x, y, 54, 500, TUSCHE)
    bohlen(-40, 780, 640, 190); bohlen(420, 1080, 700, 200); bohlen(980, 1390, 900, 250)
    for x, y, r in ((130, 880, 76), (330, 1090, 60), (640, 1190, 84), (900, 1390, 66), (1270, 1540, 70)):
        s.flaeche(rund(x, y, r, 30, .34), HELLG)
    gruppe(250, 1720, 4, 420, 8, [(-20, 1330, 126)])
    gruppe(3080, 1700, 5, 480, 9, [(-30, 1280, 140)])
    s.zug([(1470, -20), (1470, 300)], HOLZ, 9)
    s.band(1470, -20, ROT, oben=300)


def juni(s):
    """Pfingstrose: eine Reihe Blüten in Weiß, Rosa und Rot, jedes Blatt eine flache Fläche"""
    def rose(x, y, g, f, f2, f3, w):
        herz = np.concatenate([spline([(0, .10), (-.40, -.34), (-.50, -.70), (-.40, -.95), (-.20, -1.03), (-.05, -.97)], 7), [(0, -.91)], spline([(.05, -.97), (.20, -1.03), (.40, -.95), (.50, -.70), (.40, -.34), (0, .10)], 7)])
        for q, n, c, d in ((1, 8, f2, 0), (.88, 8, f, 22), (.62, 6, f2, 10), (.52, 6, f, 40), (.30, 5, f3, 0)):
            for i in range(n):
                s.flaeche(leg(herz, x, y, g * q, w + d + 360 * i / n), c)
        s.kreis(x, y, g * .10, "#e8c062")
        for i in range(9):
            s.kreis(*pol(g * .17, 40 * i, x, y), g * .034, "#e8c062")
    def laub(x, y, g, w, f):
        for a, l in ((-52, .82), (52, .82), (0, 1.1)):
            h = np.concatenate([bogen((0, 0), (0, -1), .20), bogen((0, -1), (0, 0), .20)])
            s.flaeche(leg(h, x, y, g * l, w + a), f); s.zug(leg([(0, -.08), (0, -.86)], x, y, g * l, w + a), GOLD, 7)
    rosen = ((1240, 1140, 230, WEISS, "#ead9c0", ROSA, 10), (2080, 960, 330, ROT, TIEFROT, ROSA, 0), (2760, 640, 360, WEISS, "#ead9c0", ROSA, 14), (3380, 1010, 380, ROSA, "#d2706c", WEISS, 6), (3850, 470, 260, ROT, TIEFROT, ROSA, 20), (2620, 1290, 200, ROSA, "#d2706c", WEISS, 0))
    for x, y, g, *_ in rosen:
        s.r([(x + 20, y), (x - 30, (y + 1700) / 2), (x + 10, 1720)], [26, 30, 40], GRUEN)
    for q in ((1160, 1420, 330, -60, GRUEN), (1330, 1430, 300, 56, HELLG), (1880, 1330, 380, -74, GRUEN), (2250, 1330, 360, 60, HELLG), (2450, 480, 300, -60, HELLG), (3050, 420, 330, 40, GRUEN), (2820, 1120, 360, 110, HELLG), (3130, 1420, 380, -80, GRUEN), (3650, 1430, 400, 72, GRUEN), (3560, 540, 330, -50, HELLG), (3820, 860, 340, 170, GRUEN), (2380, 1440, 300, -70, GRUEN)):
        laub(*q)
    for q in rosen:
        rose(*q)
    s.r([(1290, 1500), (1240, 900), (1300, 420), (1460, 210), (1560, 300)], [30, 24, 20, 14, 8], GRUEN)
    laub(1290, 480, 250, -50, HELLG); rose(1240, 1140, 230, WEISS, "#ead9c0", ROSA, 10)
    s.band(1558, 290, STREIFEN, oben=400)
    # Schwalbenschwanz im Gleitflug nach links oben
    def falter(x, y, g, w, f, f2, f3):
        z = lambda p: leg(p, x, y, g, w)
        for v in (-1, 1):
            m = lambda p: z(np.array(p, float) * [v, 1])
            s.flaeche(m(spline([(.02, .10), (.34, .06), (.62, .34), (.60, .66), (.74, 1.16), (.56, 1.20), (.42, .84), (.16, .62)], 12, True)), f2)
            s.flaeche(m(spline([(.02, -.16), (.40, -.58), (.98, -.78), (1.16, -.62), (.94, -.14), (.52, .16), (.04, .14)], 12, True)), f)
            for a, b in (((.30, -.36), (.44, .06)), ((.52, -.52), (.68, -.02)), ((.74, -.62), (.88, -.18))):
                s.flaeche(m(rohr(np.array([a, ((a[0] + b[0]) / 2 + .05, (a[1] + b[1]) / 2), b]), [.03, .085, .05])), f3)
            s.kreis(*m([(.40, .46)])[0], g * .10, ROT); s.kreis(*m([(.40, .46)])[0], g * .045, f3)
            t = np.linspace(0, 1, 20)
            s.zug(m(np.concatenate([spline([(.03, -.30), (.14, -.62), (.30, -.80)], 10), np.stack([.30 + .07 * np.sin(t * 5), -.80 - .07 * (1 - np.cos(t * 5))], 1)])), TUSCHE, g * .03)
        s.flaeche(z(rohr([(0, -.34), (0, -.10), (0, .30), (0, .62)], [.10, .15, .12, .03])), TUSCHE)
    falter(470, 620, 380, -32, BLAU, TUSCHE, WEISS)
    laub(180, 1650, 380, -10, GRUEN); laub(560, 1680, 360, 24, HELLG); rose(360, 1420, 220, ROT, TIEFROT, ROSA, 0)


def juli(s):
    """Buschklee: Ruten in gleichen Bögen über einem grünen Hügel; das Wildschwein schläft darin"""
    def zweig(p, g, f, seed, blueten, ab=.36):
        r = np.random.default_rng(seed)
        c = spline(p, 40)
        s.flaeche(rohr(c, [g * .22, g * .16, g * .08]), HOLZ)
        no, n = senkrecht(c), int(np.linalg.norm(np.diff(c, axis=0), axis=1).sum() / (g * .92))
        for i in range(max(2, int(n * ab)), n + 1):
            j = min(len(c) - 1, int((len(c) - 1) * i / n)); v = 1 if i % 2 else -1
            t = math.degrees(math.atan2(-no[j][0], no[j][1]))
            for a in (-48, 0, 48):
                s.flaeche(leg(rund(0, -.62, .42, 22, 1.0) * [.66, 1], *c[j], g, t + 90 + v * 62 + a), f)
            if i > n * ab + 2:
                for k in range(3):
                    q = c[j] - no[j] * v * g * (.42 + .40 * k) + r.normal(0, g * .10, 2)
                    s.kreis(*q, g * (.20 - .03 * k), blueten[(i + k) % 2])
    s.flaeche(rund(2700, 2350, 1700, 160, .72), GRUEN); s.flaeche(rund(480, 1850, 760, 160, .66), GRUEN)
    for i, p in enumerate(([(2350, 1700), (2230, 1050), (1840, 520), (1330, 330), (1060, 480)], [(2440, 1700), (2400, 1100), (2130, 700), (1760, 610)], [(2700, 1700), (2720, 900), (2480, 400), (2130, 230)], [(2860, 1700), (2900, 1000), (3180, 480), (3600, 330), (3960, 480)], [(3060, 1700), (3120, 1150), (3380, 790), (3760, 730), (4000, 860)], [(3300, 1700), (3380, 1380), (3620, 1130), (3960, 1130)], [(2560, 1700), (2620, 1250), (2800, 760), (2960, 330)], [(2000, 1700), (1980, 1330), (2060, 1080)])):
        zweig(p, 84, HELLG if i % 2 else "#7fa06a", i, (WEISS, "#c23a6d") if i % 2 else ("#c23a6d", "#e58fb0"))
    s.band(1530, 380, ROT, oben=520, h=800)
    # Wildschwein, zusammengerollt
    fell, tief, hell = "#5a4234", TUSCHE, "#a78667"
    r = np.random.default_rng(3)
    ruecken = spline([(110, 1090), (150, 860), (320, 690), (540, 660), (740, 760), (850, 940), (880, 1110)], 40)
    no = senkrecht(ruecken)
    for i in range(6, len(ruecken) - 14, 7):
        s.flaeche(leg([(-22, 20), (0, -r.uniform(70, 104)), (22, 20)], *ruecken[i], 1, math.degrees(math.atan2(no[i][1], no[i][0])) + 270 + 14), tief)
    s.flaeche(np.concatenate([ruecken, spline([(880, 1110), (800, 1220), (560, 1260), (300, 1250), (150, 1200), (110, 1090)], 20)]), fell)
    for i in range(16):
        x, y = r.uniform(330, 780), r.uniform(770, 1060)
        s.flaeche(rohr(spline([(x, y), (x + 34, y + 10), (x + 72, y + 40)], 8), [3, 13, 2]), hell)
    s.flaeche(spline([(60, 1180), (110, 1080), (230, 990), (370, 980), (450, 1070), (430, 1190), (300, 1250), (150, 1250)], 20, True), "#6d5241")
    s.flaeche(spline([(330, 1010), (350, 880), (430, 830), (450, 950), (420, 1030)], 14, True), tief)
    s.flaeche(rund(88, 1200, 46, 40, 1.12), "#c98f78"); s.kreis(76, 1186, 9, tief); s.kreis(80, 1216, 9, tief)
    s.zug(spline([(228, 1090), (262, 1112), (300, 1092)]), tief, 13)
    s.flaeche(rohr(spline([(150, 1240), (176, 1190), (166, 1150)], 10), [24, 18, 3]), WEISS)
    s.r([(520, 1250), (660, 1250), (800, 1210)], [60, 66, 40], "#6d5241")
    s.flaeche(rund(480, 1850, 760, 160, .72) + [0, 60], GRUEN)
    for p, i in (([(-60, 1420), (160, 1330), (420, 1400)], 21), ([(1000, 1400), (780, 1330), (560, 1420)], 22)):
        zweig(p, 70, HELLG, i, (WEISS, "#c23a6d"), 0)
    zweig([(1210, 1700), (1130, 900), (900, 420), (560, 250), (200, 330)], 74, "#7fa06a", 23, ("#c23a6d", "#e58fb0"))


def august(s):
    """Silber statt Gold: Der Mond steht zwischen den Gräsern der Ebene von Musashi, die Gänse fallen ein"""
    s.kreis(488, 640, 380, "#e3bd63")
    s.flaeche(np.concatenate([spline([(-60, 1300), (700, 1180), (1500, 1300), (2300, 1140), (3100, 1260), (3980, 1120)], 40), [(3980, 1700), (-60, 1700)]]), BLAU)
    s.flaeche(np.concatenate([spline([(-60, 1450), (900, 1390), (1900, 1450), (2900, 1340), (3980, 1420)], 40), [(3980, 1700), (-60, 1700)]]), GRUEN)
    r = np.random.default_rng(9)
    def halm(x, l, w, f, b, rispe=None):
        c = spline([(x, 1640), (x + w * .16, 1640 - l * .62), (x + w * .56, 1640 - l * .95), (x + w, 1640 - l * (.98 if rispe else .74))], 30)
        s.flaeche(rohr(c, [b, b * .9, b * .6, 2]), f)
        if rispe:
            for i in range(13):
                q = c[int((len(c) - 1) * (.58 + .42 * i / 12))]
                v = 1 if w > 0 else -1
                for a in (0, 1):
                    k = 190 - 7 * i - 40 * a
                    s.flaeche(rohr(spline([q, q + [v * k * .5, -k * .16 + a * 40], q + [v * k, k * .24 + a * 54]], 8), [4, 15, 11, 2]), rispe)
    for x in np.linspace(1980, 3900, 22):
        halm(x + r.normal(0, 30), r.uniform(560, 1080), r.choice((-1, 1)) * r.uniform(200, 460), HELLG if r.random() < .45 else GRUEN, 22)
    for x, l, w in ((2120, 980, 250), (2360, 1330, -260), (2620, 1130, 280), (2900, 1420, 300), (3260, 1180, -250), (3440, 1390, 270), (3720, 1080, -240), (3780, 1300, 230)):
        halm(x, l, w, GRUEN, 20, WEISS if int(x) % 3 else "#e8c878")
    for x, l, w in ((60, 620, 200), (190, 860, 260), (330, 560, -230), (640, 700, 260), (820, 900, -240), (900, 600, 200), (1120, 420, 180), (1330, 360, -170), (1700, 440, 200)):
        halm(x, l, w, GRUEN if int(x) % 20 else HELLG, 20)
    def gans(x, y, g, w):
        """Von vorn im Sinkflug: Flügel wie ein weiter Bogen, Hals nach unten gestreckt"""
        z = lambda p: leg(p, x, y, g, w)
        for v in (-1, 1):
            m = lambda p: z(np.array(p, float) * [v, 1])
            s.flaeche(m(spline([(.06, -.10), (.34, -.40), (.74, -.46), (1.16, -.10), (.80, -.16), (.46, .02), (.10, .22)], 14, True)), "#4b4038")
            s.flaeche(m(spline([(.60, -.44), (.86, -.40), (1.16, -.10), (.86, -.20)], 14, True)), TUSCHE)
            s.zug(m(spline([(.12, .06), (.42, -.12), (.74, -.24)], 10)), WEISS, g * .035)
        s.flaeche(z([(-.16, -.34), (0, -.12), (.16, -.34), (.06, -.44), (-.06, -.44)]), WEISS)
        s.flaeche(z(spline([(0, -.36), (.19, -.06), (.15, .26), (0, .38), (-.15, .26), (-.19, -.06)], 14, True)), "#cbb99a")
        for i in range(3):
            s.zug(z(bogen((-.11, .02 + .09 * i), (.11, .02 + .09 * i), -.03)), "#4b4038", g * .03)
        s.flaeche(z(rohr(spline([(0, .26), (.05, .50), (.0, .72)], 10), [.16, .10, .12])), "#4b4038"); s.flaeche(z([(-.055, .74), (.0, .95), (.055, .74)]), "#d98a2b")
    gans(1430, 380, 370, 14); gans(1290, 880, 270, -10); gans(1760, 790, 200, 20)


def september(s):
    """Chrysantheme: Blüten treiben auf einem Bach, der sich durch alle Karten windet"""
    oben = spline([(-60, 1050), (420, 1130), (900, 1010), (1500, 1100), (2100, 760), (2700, 700), (3240, 980), (3980, 640)], 40)
    unten = spline([(-60, 1500), (420, 1640), (900, 1560), (1500, 1560), (2100, 1420), (2700, 1220), (3240, 1500), (3980, 1240)], 40)
    s.flaeche(np.concatenate([oben, unten[::-1]]), BLAU)
    k = s.ausschnitt(np.concatenate([oben, unten[::-1]]))
    for u in np.linspace(.10, .90, 6):
        m = oben * (1 - u) + unten * u
        s.zug(m + [0, 0] + np.stack([np.zeros(len(m)), 22 * np.sin(np.arange(len(m)) / 11 + 7 * u)], 1), "#8ea4da" if int(u * 20) % 2 else WEISS, 10, k)
    def kiku(x, y, g, f, f2, w=0):
        """Wie aus Muschelweiß aufgesetzt: runde Zungen, eine zweite Reihe innen"""
        for q, n, c, d in ((1, 18, f2, 0), (.96, 18, f, 10), (.60, 14, f2, 4), (.55, 14, f, 17)):
            for i in range(n):
                a = w + d + 360 * i / n
                s.flaeche(rohr(np.array([pol(0, a, x, y), pol(g * q * .5, a, x, y), pol(g * q * .86, a, x, y)]), [g * .02, g * q * .15, g * q * .235]), c)
                s.kreis(*pol(g * q * .86, a, x, y), g * q * .1175, c)
        s.kreis(x, y, g * .15, "#c8832a"); s.kreis(x, y, g * .07, "#f3d68c")
    def blatt(x, y, g, w, f):
        h = np.concatenate([[(0, 0)], bogen((-.10, -.06), (-.34, -.30), .16), bogen((-.34, -.30), (-.32, -.66), .18), bogen((-.30, -.66), (0, -1), .20)])
        s.flaeche(np.concatenate([leg(h, x, y, g, w), leg(h, x, y, g, w, True)[::-1]]), f)
        for e in ((0, -.84), (-.26, -.46), (.26, -.46)):
            s.zug(leg([(0, -.10), e], x, y, g, w), GOLD, 7)
    gelb, tief, creme = "#f0b93a", "#cf8a1e", "#dccfae"
    for q in ((1790, 1290, 300, 66, GRUEN), (2010, 900, 330, 150, HELLG), (2350, 330, 330, -60, GRUEN), (2990, 390, 340, 70, GRUEN), (2960, 860, 300, 130, HELLG), (3260, 1290, 330, -70, GRUEN), (3730, 1160, 320, 100, HELLG), (3560, 420, 330, -40, GRUEN), (2500, 1330, 280, 60, GRUEN), (1150, 1290, 260, -70, HELLG)):
        blatt(*q)
    s.r([(2600, 560), (2140, 270), (1760, 170), (1440, 160), (1260, 260)], [34, 28, 24, 18, 6], GRUEN)
    for q in ((2090, 1160, 250, WEISS, creme, 0), (2660, 560, 370, gelb, tief, 6), (2280, 660, 180, WEISS, creme, 4), (3040, 1130, 230, WEISS, creme, 9), (3500, 880, 340, WEISS, creme, 3), (3860, 420, 220, gelb, tief, 0), (3600, 1390, 170, gelb, tief, 4), (2690, 1290, 170, gelb, tief, 0), (1180, 1330, 170, gelb, tief, 0), (3240, 260, 170, WEISS, creme, 5)):
        kiku(*q)
    blatt(1800, 170, 230, -150, HELLG); blatt(1990, 240, 230, 30, GRUEN); kiku(1210, 290, 170, WEISS, creme, 0)
    s.band(1530, 160, STREIFEN, oben=360)
    # Lackschale, schwarz mit Goldrand, gekippt; der Sake fließt in den Bach
    z = lambda p: leg(p, 500, 560, 1, -24)
    s.r([(170, 700), (120, 860), (150, 1040), (120, 1200)], [70, 46, 42, 70], WEISS)
    s.flaeche(z(np.concatenate([bogen((-420, 0), (420, 0), -330, 60), [(420, -10), (-420, -10)]])), TUSCHE)
    s.flaeche(z([(-120, 300), (120, 300), (150, 400), (-150, 400)]), TUSCHE); s.flaeche(z([(-150, 382), (150, 382), (154, 408), (-154, 408)]), "#e8c062")
    s.flaeche(z(rund(0, 0, 420, 100, .36)), "#e8c062"); s.flaeche(z(rund(0, 4, 392, 100, .335)), ROT)
    k = s.ausschnitt(z(rund(0, 4, 392, 100, .335)))
    s.flaeche(rund(270, 760, 330, 100, .42), WEISS, k)
    for i in range(16):
        s.flaeche(rohr(z([(120, -10), (120 + 112 * math.cos(math.tau * i / 16), -10 + 40 * math.sin(math.tau * i / 16))]), [3, 20]), "#e8c062", k)
    for x, y, v in ((-190, 150, 60), (30, 210, 80), (220, 130, 54)):
        for i in range(12):
            s.flaeche(rohr(z([(x, y), (x + v * math.cos(math.tau * i / 12), y + v * math.sin(math.tau * i / 12))]), [2, v * .34]), "#e8c062")


def oktober(s):
    """Ahorn: Blätter treiben auf dem Fluss Tatsuta; der Hirsch ruht am Ufer"""
    oben = spline([(-60, 1420), (500, 1450), (1060, 1330), (1560, 1200), (2060, 960), (2600, 1000), (3140, 760), (3560, 500), (3980, 480)], 40)
    unten = spline([(-60, 1700), (500, 1720), (1060, 1720), (1560, 1700), (2060, 1640), (2600, 1700), (3140, 1480), (3560, 1230), (3980, 1160)], 40)
    ufer = np.concatenate([oben, unten[::-1]])
    s.flaeche(ufer, "#2a3950"); k = s.ausschnitt(ufer)
    for u in np.linspace(.08, .94, 9):
        m = oben * (1 - u) + unten * u
        s.zug(m + np.stack([np.zeros(len(m)), 30 * np.sin(np.arange(len(m)) / 12 + 9 * u)], 1), "#d9b765", 9, k)
    def momiji(x, y, g, w, f):
        p = []
        for a, l in ((-128, .50), (-86, .80), (-42, .96), (0, 1.06), (42, .96), (86, .80), (128, .50)):
            p += [pol(.27, a - 90 - 21), pol(l * .62, a - 90 - 9), pol(l, a - 90), pol(l * .62, a - 90 + 9)]
        p += [pol(.27, 128 - 90 + 21)]
        s.zug(leg([(0, 0), (.06, .40), (.02, .74)], x, y, g, w), f, g * .055)
        s.flaeche(leg(p, x, y, g, w), f)
    s.r([(4020, 60), (3600, 150), (3100, 130), (2560, 250), (2060, 210), (1640, 270), (1180, 170)], [84, 70, 56, 44, 34, 22, 6], HOLZ)
    for p, b in (([(3240, 150), (3060, 330), (2820, 460)], [44, 28, 6]), ([(2300, 230), (2180, 400), (2200, 570)], [30, 20, 5]), ([(3640, 140), (3560, 330), (3420, 420)], [44, 28, 6])):
        s.r(p, b, HOLZ)
    orange, gelb = "#de7a2c", "#f0c25a"
    for x, y, g, w, f in ((1160, 190, 120, -140, ROT), (1290, 90, 100, 150, orange), (1330, 300, 96, 200, TIEFROT), (1790, 160, 120, 20, orange), (1860, 360, 130, 170, ROT), (2060, 100, 110, 0, ROT), (2230, 620, 150, 180, ROT), (2050, 480, 110, 210, orange), (2340, 400, 120, 140, TIEFROT), (2520, 130, 130, 10, orange), (2600, 380, 140, 190, ROT), (2800, 520, 160, 200, orange), (2990, 420, 120, 140, ROT), (2860, 170, 120, -20, TIEFROT), (3180, 270, 130, 170, orange), (3400, 450, 140, 200, TIEFROT), (3420, 90, 130, 30, ROT), (3640, 330, 150, 160, ROT), (3820, 230, 130, 190, orange),
                          (2060, 1180, 170, 40, ROT), (2330, 1390, 150, -70, gelb), (2560, 1130, 170, 120, orange), (2820, 1400, 190, -20, ROT), (3010, 1070, 160, 80, gelb), (3260, 1190, 180, -110, TIEFROT), (3450, 800, 170, 30, ROT), (3700, 1010, 190, 150, orange), (3830, 680, 150, -60, gelb), (3130, 860, 110, 0, ROT), (1230, 1470, 150, 60, ROT), (1640, 1440, 140, -40, orange), (1930, 1470, 110, 100, ROT), (1010, 1540, 110, 10, gelb)):
        momiji(x, y, g, w, f)
    s.band(1580, 270, STREIFEN, oben=430, h=780)
    # Hirsch, liegend, der Kopf blickt zurück
    s.flaeche(rund(420, 1760, 760, 120, .62), GRUEN)
    fell, tief, hell = "#a8622f", "#5d3218", "#f4e3bf"
    s.r([(560, 760), (610, 600), (560, 430), (440, 300), (420, 160)], [36, 32, 28, 22, 5], tief); s.r([(596, 560), (700, 500), (740, 380)], [26, 20, 4], tief); s.r([(520, 380), (600, 290), (610, 170)], [22, 16, 4], tief)
    s.r([(630, 770), (730, 660), (850, 560), (870, 400), (820, 260)], [36, 32, 28, 22, 5], tief); s.r([(800, 600), (910, 570), (960, 470)], [24, 18, 4], tief); s.r([(866, 460), (940, 370), (930, 260)], [22, 16, 4], tief)
    s.flaeche(spline([(70, 1240), (60, 1080), (160, 960), (340, 930), (480, 960), (640, 1010), (760, 1140), (740, 1290), (560, 1340), (260, 1340)], 24, True), fell)
    s.r([(620, 1240), (600, 1060), (560, 930), (590, 830)], [330, 230, 160, 140], fell)
    s.flaeche(spline([(500, 830), (560, 750), (660, 760), (760, 840), (850, 900), (870, 940), (830, 970), (740, 950), (620, 940), (530, 910)], 18, True), fell)
    s.flaeche(spline([(850, 890), (890, 916), (884, 950), (850, 946)], 10, True), TUSCHE); s.kreis(690, 836, 21, TUSCHE); s.kreis(697, 829, 6, WEISS)
    s.r([(560, 800), (450, 760), (360, 790)], [40, 62, 4], tief)
    s.r([(120, 1290), (300, 1360), (520, 1340), (640, 1360)], [90, 80, 56, 40], fell); s.r([(700, 1230), (820, 1310), (720, 1370), (600, 1376)], [110, 70, 48, 36], fell)
    s.kreis(640, 1362, 22, TUSCHE); s.kreis(594, 1378, 20, TUSCHE)
    s.r([(72, 1130), (20, 1190), (40, 1260)], [50, 56, 6], hell)
    for i, (x, y) in enumerate(((180, 1020), (270, 990), (360, 1000), (450, 1030), (220, 1090), (320, 1080), (420, 1100), (160, 1160), (270, 1170), (380, 1180), (500, 1130), (470, 1210))):
        s.flaeche(rund(x, y, 21, 20, .8), hell)


def november(s):
    """Weide an der Brücke von Uji; der Dichter im Hofgewand, und der Donner schlägt seine Trommeln"""
    # Brücke: ein flacher Bogen von Karte 2 bis zum rechten Rand
    bo = lambda x: 1330 - 230 * math.sin((x - 900) / 3100 * math.pi)
    for x in range(1200, 3990, 330):
        s.rechteck(x, bo(x), 46, 500, HOLZ)
    x = np.linspace(960, 3990, 60)
    s.flaeche(np.concatenate([[(a, bo(a) - 30) for a in x], [(a, bo(a) + 70) for a in x[::-1]]]), HOLZ)
    s.flaeche(np.concatenate([[(a, bo(a) - 172) for a in x], [(a, bo(a) - 138) for a in x[::-1]]]), HOLZ)
    for a in range(1110, 3990, 220):
        s.rechteck(a, bo(a) - 200, 30, 190, HOLZ); s.kreis(a + 15, bo(a) - 206, 24, "#6f8f5a")
    for i, y in enumerate((1500, 1546, 1592)):
        s.zug([(a, y + 13 * math.sin(a / 70 + i)) for a in range(900, 3990, 12)], "#8d9a97", 10)
    # Weide
    def rute(x, l, w, f, g):
        c = spline([(x, -40), (x + w * .2, l * .5), (x + w, l)], 40)
        s.flaeche(rohr(c, [16, 11, 5]), f)
        n = int(l / 92)
        for i in range(1, n + 1):
            q = c[int((len(c) - 1) * i / n)]
            for v in ((-1, 1) if i < n else (0,)):
                s.flaeche(leg(np.concatenate([bogen((0, 0), (0, 1), .09), bogen((0, 1), (0, 0), .09)]), *q, g, -v * 26), f)
    s.r([(2060, -60), (2140, 60), (2380, 90), (2700, 40), (3060, -50)], [150, 120, 90, 70, 60], HOLZ)
    for i, (x, l) in enumerate(((1880, 820), (2010, 1060), (2130, 700), (2240, 980), (2330, 600), (2580, 640), (2690, 1010), (2800, 760), (2910, 1120), (3040, 640), (1780, 460), (3140, 420))):
        rute(x, l, 24 * (1 if i % 2 else -1), GRUEN if i % 2 else HELLG, 120)
    s.band(2440, 80, ROT, oben=330)
    # Donnertrommeln im Kranz um eine schwarze Wolke
    mx, my, R = 3500, 560, 330
    for q in ((3180, 80, 150), (3400, 20, 190), (3660, 40, 200), (3880, 110, 170), (3960, 330, 130)):
        s.kreis(*q, TUSCHE)
    s.zug(rund(mx, my, R, 90)[[*range(90), 0]], WEISS, 26); s.zug(rund(mx, my, R, 90)[[*range(90), 0]], TUSCHE, 10)
    for i in range(7):
        x, y = pol(R, 360 / 7 * i - 64, mx, my)
        s.kreis(x, y, 106, TUSCHE); s.kreis(x, y, 94, "#e8c062"); s.kreis(x, y, 80, WEISS)
        for j in range(3):
            a = 120 * j + 20 * i
            t = np.linspace(0, 1, 16)
            s.flaeche(rohr(np.stack([x + 52 * (1 - .62 * t ** 1.4 * 0) * np.cos(np.radians(a + 150 * t)) * (.62 + .38 * t), y + 52 * np.sin(np.radians(a + 150 * t)) * (.62 + .38 * t)], 1), [38, 26, 3]), ROT); s.kreis(x + 32 * math.cos(math.radians(a)), y + 32 * math.sin(math.radians(a)), 19, ROT)
    p = np.array([(3480, 330), (3640, 330), (3530, 560), (3680, 560), (3380, 1010), (3460, 670), (3340, 670)])
    s.flaeche(p, ROT)
    # Schwalbe, waagrecht nach rechts
    z = lambda p: leg(p, 1400, 560, 1, -8)
    blau = "#1f2c52"
    s.flaeche(z(rohr(spline([(-60, 0), (-260, 0), (-430, 70)], 14), [60, 34, 4])), blau); s.flaeche(z(rohr(spline([(-60, 0), (-260, -40), (-440, -70)], 14), [60, 34, 4])), blau)
    s.flaeche(z(spline([(110, -30), (40, -170), (-80, -300), (-280, -390), (-190, -230), (-130, -100), (-60, 0)], 18, True)), blau)
    s.flaeche(z(spline([(110, 20), (90, 180), (10, 330), (-150, 460), (-120, 280), (-100, 130), (-60, 0)], 18, True)), blau)
    s.flaeche(z(spline([(-120, 0), (0, -62), (150, -72), (250, -44), (282, 0), (230, 40), (120, 62), (-20, 50)], 18, True)), blau)
    s.flaeche(z(spline([(-60, 20), (40, 22), (170, 28), (120, 62), (10, 58)], 14, True)), WEISS)
    s.flaeche(z(spline([(196, 34), (210, -6), (270, -4), (274, 18), (238, 40)], 10, True)), ROT); s.flaeche(z([(272, -14), (340, 8), (270, 20)]), TUSCHE); s.kreis(*z([(236, -20)])[0], 9, WEISS)
    # Dichter: das Gewand eine einzige große Form, wie bei Kōrins Dichterbildnissen
    for x in (300, 700):
        s.flaeche(rund(x + 30, 1504, 96, 30, .40), TUSCHE)
    s.flaeche([(60, 1500), (250, 760), (470, 690), (640, 760), (800, 1000), (930, 1500)], TUSCHE)
    s.flaeche([(60, 1500), (150, 1150), (420, 1230), (520, 1500)], WEISS); s.flaeche([(520, 1500), (560, 1330), (930, 1500)], "#c8662f")
    s.flaeche([(520, 830), (930, 960), (880, 1190), (610, 1120)], "#3b3535"); s.flaeche([(930, 960), (880, 1190), (846, 1180), (896, 950)], ROT)
    s.flaeche([(420, 700), (500, 800), (570, 712)], WEISS)
    s.kreis(500, 610, 96, "#f6dfc4"); s.flaeche([(585, 590), (616, 640), (580, 652)], "#f6dfc4")
    s.flaeche(spline([(396, 620), (420, 540), (520, 516), (590, 548), (560, 580), (470, 590), (440, 660)], 14, True), TUSCHE); s.flaeche(spline([(430, 540), (400, 440), (470, 380), (560, 420), (580, 550)], 14, True), TUSCHE)
    s.zug([(530, 610), (560, 606)], TUSCHE, 10); s.zug([(560, 668), (580, 664)], ROT, 11)
    s.zug([(716, 1090), (560, 150)], HOLZ, 20)
    schirm = lambda p: leg(p, 520, 150, 1, -9)
    d = schirm(np.concatenate([bogen((-480, 290), (480, 290), 330, 60), bogen((480, 290), (-480, 290), -40, 40)]))
    s.flaeche(d, ROT); k = s.ausschnitt(d)
    s.flaeche(schirm(np.concatenate([bogen((-480, 230), (480, 230), 330, 60), bogen((480, 190), (-480, 190), -276, 60)])), WEISS, k)
    for a in np.linspace(-430, 430, 8):
        s.zug(schirm([(0, -46), (a * 1.05, 320)]), TIEFROT, 8, k)
    s.kreis(*schirm([(0, -50)])[0], 28, TUSCHE)
    r = np.random.default_rng(1)
    for _ in range(64):
        x, y, l = r.uniform(0, B), r.uniform(-100, 1500), r.uniform(140, 340)
        s.zug([(x, y), (x + l * .10, y + l)], "#f4e6c0", 5)


def dezember(s):
    """Paulownie: ein Zweig mit goldgeäderten Blättern; der Phönix als runde Wappenfigur"""
    s.r([(4020, 1330), (3560, 1190), (3080, 1230), (2560, 1080), (2080, 1130), (1640, 1010), (1240, 1090)], [120, 100, 84, 70, 54, 40, 10], HOLZ)
    def blatt(x, y, g, w, f):
        h = np.concatenate([bogen((0, 0), (-.62, -.04), -.16), bogen((-.62, -.04), (-.80, -.62), .10), bogen((-.80, -.62), (-.34, -.78), -.09), bogen((-.34, -.78), (0, -1.42), .07)])
        s.flaeche(np.concatenate([leg(h, x, y, g, w), leg(h, x, y, g, w, True)[::-1]]), f)
        for p in ([(0, -.03), (0, -1.24)], [(0, -.03), (-.68, -.54)], [(0, -.03), (.68, -.54)], [(0, -.42), (-.24, -.74)], [(0, -.42), (.24, -.74)], [(-.26, -.24), (-.50, -.12)], [(.26, -.24), (.50, -.12)], [(0, -.76), (-.14, -.96)], [(0, -.76), (.14, -.96)]):
            s.zug(leg(p, x, y, g, w), "#e8c062", g * .024)
    def rispe(x, y, h, nei):
        """Glocken in Stockwerken, jede ein Trichter mit rundem hellem Saum"""
        c = spline([(x, y), (x + nei * .3, y - h * .5), (x + nei, y - h)], 30)
        s.flaeche(rohr(c, [22, 16, 8]), HOLZ)
        for i in range(6):
            q, g = c[int((len(c) - 1) * (.30 + .135 * i))], h * (.215 - .024 * i)
            for v in (-1, 1):
                w = v * (58 - 5 * i) + nei / h * 40
                s.flaeche(leg(spline([(0, 0), (-.15, -.24), (-.19, -.60), (-.33, -.92), (.33, -.92), (.19, -.60), (.15, -.24)], 7, True), *q, g, w), violett)
                for d in (-.27, 0, .27):
                    s.kreis(*leg([(d, -.96 - (.07 if d == 0 else 0))], *q, g, w)[0], g * .165, WEISS)
        for d, k in ((0, .036), (.055, .026)):
            s.kreis(*leg([(0, -d * h)], *c[-1], 1, nei / h * 40)[0], h * k, violett)
    violett = "#5b3a8e"
    for x, y, h in ((1700, 1010, 640), (2560, 1080, 880), (3440, 1190, 940)):
        for a, l in ((-.30, .78), (.30, .78), (0, 1)):
            rispe(x + a * h * .4, y, h * l, a * h * .80)
    for q in ((1440, 1040, 330, -104, HELLG), (1960, 1100, 330, 108, HELLG), (1700, 1010, 340, 178, GRUEN), (2250, 1090, 430, -112, GRUEN), (2880, 1160, 420, 112, GRUEN), (2560, 1070, 360, 184, HELLG), (3150, 1210, 420, -106, HELLG), (3760, 1230, 430, 104, HELLG), (3450, 1170, 330, 178, GRUEN)):
        blatt(*q)
    # Phönix von vorn, beide Schwingen erhoben; der Schweif reicht bis zur nächsten Karte
    for p, f, g in (([(470, 900), (560, 1130), (760, 1270), (1010, 1290), (1180, 1420)], BLAU, WEISS), ([(450, 900), (400, 1120), (250, 1290), (110, 1330)], GRUEN, "#e8c062"), ([(470, 900), (490, 1130), (440, 1340), (520, 1480)], ROT, "#e8c062")):
        c = spline(p, 40)
        s.flaeche(rohr(c, [40, 58, 64, 58, 44]), f)
        no = senkrecht(c)
        for i in range(24, len(c) - 14, 13):
            w = math.degrees(math.atan2(no[i][1], no[i][0]))
            s.flaeche(leg([(0, -20), (12, 0), (0, 20), (-12, 0)], *c[i], 1.1, w), g)
        s.kreis(*c[-1], 74, f); s.kreis(*c[-1], 44, g); s.kreis(*c[-1], 20, TUSCHE)
    for v in (-1, 1):
        x0 = 470 + v * 62
        for l, b, w0, w1, n, f, spitze in ((456, 78, 24, 100, 8, BLAU, WEISS), (346, 72, 28, 104, 7, GRUEN, "#e8c062"), (240, 68, 32, 108, 6, ROT, None)):
            for i in range(n):
                w = v * (w0 + (w1 - w0) * i / (n - 1))
                k = l * (1 - .30 * i / (n - 1)) * (1 if v < 0 else .96)
                q = lambda u, d=0.: leg([(d * v, -k * u)], x0, 800, 1, w)[0]
                c = spline([(x0, 800), q(.5, -k * .10), q(1)], 16)
                s.flaeche(rohr(c, [20, b * .8, b, b * .8]), f); s.kreis(*c[-1], b * .40, f)
                if spitze:
                    s.kreis(*c[-1], b * .21, spitze)
    s.flaeche(spline([(470, 660), (570, 740), (580, 850), (470, 1000), (360, 850), (370, 740)], 20, True), ROT)
    for j, (y, n) in enumerate(((770, 3), (826, 4), (882, 3), (934, 2))):
        for i in range(n):
            a = 470 + (i - (n - 1) / 2) * 50
            s.flaeche(np.concatenate([bogen((a + 22, y), (a - 22, y), 26), [(a - 22, y)]]), "#e8c062")
    s.r([(470, 780), (468, 640), (520, 530), (470, 430)], [150, 96, 70, 66], ROT, 30)
    s.r([(430, 700), (500, 676), (560, 700)], [6, 26, 6], "#e8c062")
    s.kreis(462, 420, 56, ROT); s.flaeche(spline([(420, 392), (470, 388), (500, 430), (460, 462), (420, 450)], 12, True), WEISS)
    s.flaeche(np.concatenate([bogen((424, 396), (318, 452), 14), [(400, 448)]]), "#e8a93a"); s.flaeche([(420, 446), (350, 474), (430, 468)], "#c07a22"); s.kreis(452, 420, 13, TUSCHE)
    for p, f in (([(470, 380), (520, 320), (600, 310)], GRUEN), ([(460, 376), (478, 290), (548, 240)], ROT), ([(446, 376), (430, 290), (470, 210)], BLAU)):
        s.r(p, [16, 28, 8], f); s.kreis(*p[-1], 20, "#e8c062")


MONATE = [januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember]


@lru_cache(2)
def monat(m):
    s = Rinpa(m)
    MONATE[m - 1](s)
    return s


def male(k):
    m = teile(k)[0]
    return monat(m).bild(REIHE[m].index(k[3:]))


QUELLEN = """Kartendesign „Rinpa“: 48 WebP-Dateien (dazu klein/), je vier Karten ergeben ein Bild auf Blattgold

Urheber:  Stephan Hübsch, für diese App gezeichnet, in der Art der Rinpa-Schule (Tawaraya Sōtatsu, Ogata Kōrin, Kamisaka Sekka)
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/rinpa.py
"""

if __name__ == "__main__":
    los("rinpa", male, QUELLEN, flach=True)
