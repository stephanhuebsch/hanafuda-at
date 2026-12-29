"""Kartendesign „Plakat“: Jeder Monat ist ein Plakat mit einer einzigen Pflanze in Übergröße, die über alle vier Karten reicht.

    python tools/kartendesigns/plakat.py                    schreibt vendor/cards-plakat
    python tools/kartendesigns/plakat.py ORDNER [MONAT …]   zeichnet nur einen Probebogen dorthin

Regeln: Flache Farben ohne Umriss und ohne Verlauf, höchstens sechs je Monat, jeder Monat hat seine eigene Grundfarbe. Die Pflanze ist so groß, dass keine Karte
sie ganz zeigt. Tiere bestehen aus Eiformen und Sicheln (ei, sichel). Die Streifen hängen vom oberen Rand herab.
"""
from linien import *
from natur import SCHRIFT

SCHWARZ, WEISS, ROT, BLAU = "#16211f", "#fffaf0", "#e23d28", "#2f6fd6"
GRUND = [None, "#f7cfb9", "#f8e4b4", "#86c0e6", "#cfe08f", "#f1f0e8", "#1f6e58", "#dcd3f0", "#d9382b", "#4d2c56", "#b8dedb", "#94a8b9", "#ebb54e"]


def huelle(p):
    """Konvexe Hülle"""
    p = sorted(map(tuple, np.round(p, 2)))
    def halb(q):
        h = []
        for a in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (a[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (a[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(a)
        return h[:-1]
    return np.array(halb(p) + halb(p[::-1]))


ei = lambda x, y, r, u, v, q: huelle(np.concatenate([rund(x, y, r), rund(u, v, q)]))
sichel = lambda a, b, h1, h2: np.concatenate([bogen(a, b, h1, 40), bogen(b, a, -h2, 40)])


class Plakat(Blatt):
    def __init__(self, m):
        super().__init__(GRUND[m])

    def band(self, x, unten, f, schrift=(), b=270, rand=None):
        self.rechteck(x - b / 2, -10, b, unten + 10, f)
        if schrift:
            e = (unten - 190) / len(schrift)
            for i, z in enumerate(schrift):
                for zug in SCHRIFT[z]:
                    self.zug(spline([(x + (u - 50) / 100 * 176, 130 + (i + v / 100 * .88) * e) for u, v, _ in zug]), WEISS, 17)

    def schwinge(self, wurzel1, wurzel2, spitze, h1, h2, ab, f, g):
        """Flügel zwischen zwei Punkten am Leib und der Spitze; ab dem Anteil ab in der Farbe g"""
        v, h = bogen(wurzel1, spitze, h1, 40), bogen(wurzel2, spitze, h2, 40)
        self.flaeche(np.concatenate([v, h[::-1]]), f)
        k = int(40 * ab)
        self.flaeche(np.concatenate([v[k:], h[max(0, k - 5):][::-1]]), g)

    def blume(self, blatt, x, y, r, n, w, f, luft=None, breit=12):
        """n gleiche Blütenblätter im Kreis; luft: Farbe der Fuge zwischen ihnen"""
        for k in range(n):
            self.flaeche(leg(blatt, x, y, r, w + 360 * k / n), f, f'stroke="{luft or self.grund}" stroke-width="{breit}" stroke-linejoin="round"')


AKAYOROSHI, MIYOSHINO = ("a", "ka", "yo", "ro", "shi"), ("mi", "yo", "shi", "no")


def januar(s):
    """Kiefer: ein Zweig, dessen Nadeln bis zur ersten Karte strahlen"""
    gruen = "#0e4a44"

    def nadel(x, y, w, l, b, bieg):
        t = np.linspace(0, 1, 90)
        a, r = np.radians(w + bieg * t), l * t
        s.flaeche(rohr(np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), b * np.minimum(.55 + t * .9, 1) * (1 - np.clip((t - .74) / .26, 0, 1) ** 2.3) + .5), gruen)
    zweig = spline([(4000, 1560), (3800, 1500), (3600, 1470), (3400, 1440), (3240, 1390)])
    s.flaeche(rohr(zweig, [104, 92, 80, 70, 46]), gruen)
    for i in range(29):
        u = i / 28
        x, y = zweig[int((len(zweig) - 1) * (1 - .62 * u))]
        nadel(x, y, 174 + 116 * u, (2330 - 900 * u + (0, 560, 330, 60)[min(i, 3)] * (i < 4)) * (1 - .10 * (i % 2) - .05 * (i % 3 == 1)), 40, 3 - 6 * u)
    s.band(1376, 1060, ROT, AKAYOROSHI)
    s.kreis(440, 520, 318, ROT)
    for dx in (0, 26):
        s.zug([(330 + dx, 742 + dx * .6), (128 + dx, 934 + dx * .3)], SCHWARZ, 13)
    s.schwinge((560, 560), (372, 730), (150, 236), -58, -96, .60, WEISS, SCHWARZ)
    s.schwinge((600, 600), (420, 740), (730, 1130), 70, 40, .62, WEISS, SCHWARZ)
    s.flaeche(rohr(spline([(240, 830), (380, 722), (500, 620), (620, 528), (740, 420)]), [2, 92, 134, 100, 10]), WEISS)
    s.flaeche(rohr(spline([(628, 520), (724, 416), (790, 360), (824, 332)]), [4, 44, 40, 34]), SCHWARZ)
    s.kreis(822, 330, 27, WEISS)
    s.flaeche(rohr(np.linspace((826, 326), (930, 262), 8), [34, 4]), SCHWARZ)


def februar(s):
    """Pflaume: eine Blüte aus fünf Scheiben, größer als eine Karte; der Ast ist eckig wie bei alten Pflaumenbäumen"""
    rot, gelb, holz = "#c9203f", "#ffd873", "#3a2624"
    for p, b in (([(-60, 1420), (330, 1250), (820, 1270), (1180, 1430), (1700, 1330), (2300, 1100)], [150, 128, 110, 92, 80, 70]), ([(1180, 1430), (1090, 1180), (1190, 960)], [70, 48, 34]), ([(3300, 1150), (3560, 1500), (3700, 1700)], [90, 110, 130]), ([(3440, 1330), (3760, 1180), (3800, 1000)], [60, 44, 30])):
        for a, c, u, v in zip(p, p[1:], b, b[1:]):
            s.flaeche(ei(*a, u / 2, *c, v / 2), holz)
    s.kreis(1190, 900, 118, rot)
    for x, y, r, w in ((2700, 760, 500, -90), (3830, 860, 210, -60)):
        s.blume(rund(0, -.98, .92, 90), x, y, r, 5, w + 90, rot, breit=r * .035)
        for k in range(15):
            a, l = w + 24 * k + 12, r * (.92 if k % 2 else .72)
            s.zug([(x, y), pol(l, a, x, y)], gelb, r * .032)
            s.kreis(*pol(l, a, x, y), r * .058, gelb)
        s.kreis(x, y, r * .24, gelb)
    s.band(1530, 1010, ROT, AKAYOROSHI)
    # Buschsänger: ein Ei auf dem Ast, der Schwanz steil nach oben
    oliv, dunkel, hell = "#7f8c33", "#525f22", "#fff6dc"
    for dx in (0, 76):
        s.zug([(430 + dx, 1090), (450 + dx, 1215)], holz, 17)
    s.flaeche(ei(700, 830, 74, 868, 420, 34), dunkel)
    s.flaeche(ei(560, 850, 250, 330, 640, 168), oliv)
    k = s.ausschnitt(ei(560, 850, 250, 330, 640, 168))
    s.kreis(330, 1010, 330, hell, k)
    s.flaeche(sichel((520, 620), (800, 900), 40, -190), dunkel)
    s.flaeche([(178, 560), (60, 640), (190, 672)], holz)
    s.zug([(214, 566), (400, 560)], hell, 20)
    s.kreis(292, 620, 27, holz); s.kreis(284, 611, 8, hell)


def maerz(s):
    """Kirsche: Blütenblätter mit Kerbe; der Vorhang füllt die halbe Karte"""
    rosa, zart, tief = "#fbd9e2", "#fff1f3", "#d9487a"
    kirsch = np.concatenate([spline([(0, -.10), (-.30, -.42), (-.52, -.95), (-.40, -1.50), (-.16, -1.74)], 16), [(0, -1.52)], spline([(.16, -1.74), (.40, -1.50), (.52, -.95), (.30, -.42), (0, -.10)], 16)])

    def bluete(x, y, r, w, f):
        s.blume(kirsch, x, y, r, 5, w, f, breit=r * .035)
        for k in range(20):
            l = r * (.62 if k % 2 else .46)
            s.zug([(x, y), pol(l, 18 * k + w, x, y)], tief, r * .02); s.kreis(*pol(l, 18 * k + w, x, y), r * .040, tief)
        s.kreis(x, y, r * .13, tief)
    bluete(1960, 1500, 440, 10, rosa)
    bluete(2960, 640, 620, -14, zart)
    bluete(3930, 1530, 400, 30, rosa)
    bluete(520, 230, 300, 20, zart)
    for x, y, r, w in ((1130, 620, 170, 40), (2080, 330, 150, -60), (3830, 420, 160, 110), (2330, 1260, 120, 200)):   # fallende Blütenblätter
        s.flaeche(leg(kirsch, x, y, r, w), rosa)
    s.band(1530, 1040, ROT, MIYOSHINO)
    # Vorhang: rote und weiße Bahnen, unten von einer Schnur gerafft
    n = 8
    kante = lambda x: 1330 + 90 * math.cos((x - 488) / 976 * math.tau)
    for i in range(n):
        x0, x1 = 976 * i / n, 976 * (i + 1) / n
        u = np.linspace(x0, x1, 12)
        s.flaeche([(x0, 740 + 30 * math.sin(x0 / 976 * math.pi)), (x1, 740 + 30 * math.sin(x1 / 976 * math.pi))] + [(a, kante(a) + 26 * math.sin((a - x0) / (x1 - x0) * math.pi)) for a in u[::-1]], WEISS if i % 2 else ROT)
    s.flaeche([(x, y + 30 * math.sin(max(0, min(976, x)) / 976 * math.pi)) for x, y in [(a, 704) for a in range(0, 977, 61)] + [(a, 768) for a in range(976, -1, -61)]], "#5b2a6e")
    for x in (122, 366, 610, 854):
        s.kreis(x, 736 + 30 * math.sin(x / 976 * math.pi), 15, "#ffd873")


def april(s):
    """Glyzinie: Trauben aus großen Tropfen, vom oberen Rand bis fast zum unteren"""
    lila, tief, zart, blatt = "#7a4fc0", "#4d2f8c", "#c8b0ef", "#3f7a35"
    tropf = np.concatenate([spline([(0, 0), (-.36, .34), (-.42, .74), (0, 1.06)], 14), spline([(0, 1.06), (.42, .74), (.36, .34), (0, 0)], 14)])

    def traube(x, l, b, w0=0):
        n = int(l / (b * .40))
        for i in range(n):
            u = i / n
            y, g = -60 + l * u ** .94, b * (1 - u) ** .62 + 46
            for v, f in ((-1, tief if i % 2 else lila), (1, lila if i % 2 else tief)):
                s.flaeche(leg(tropf, x + v * g * .05, y, g * .98, -v * (74 - 26 * u)), f)
            s.flaeche(leg(tropf, x, y + g * .05, g * .92, (12 if i % 2 else -12)), zart if i % 2 else lila)
        s.flaeche(leg(tropf, x, l - 70, 110, 0), zart)
    for x, y, g, w in ((960, -30, 330, 40), (2000, -60, 380, -30), (2130, -40, 340, 48), (3050, -50, 400, -52), (3140, -40, 360, 36), (3800, -40, 330, 60)):
        s.flaeche(leg(np.concatenate([bogen((0, 0), (0, 1), .20), bogen((0, 1), (0, 0), .20)]), x, y, g, w), blatt)
    traube(1190, 980, 250); traube(1800, 760, 210); traube(2480, 1480, 330); traube(3330, 1180, 300); traube(3860, 1420, 240)
    s.band(1500, 1080, ROT)
    # Kuckuck: von der Seite, beide Flügel hoch, der Schwanz ein Fächer mit weißen Punkten
    grau, nacht = "#3c4a63", "#1d2538"
    for w in (-14, 0, 14):
        q = pol(330, 38 + w, 560, 860)
        s.flaeche(ei(560, 860, 40, *q, 34), nacht); s.kreis(*pol(326, 38 + w, 560, 860), 15, WEISS)
    s.flaeche(sichel((520, 770), (900, 250), 150, -10), nacht)
    s.flaeche(ei(560, 850, 118, 300, 640, 92), WEISS)
    k = s.ausschnitt(ei(560, 850, 118, 300, 640, 92))
    for i in range(7):
        s.zug([(300 + 46 * i, 900 + 14 * i), (440 + 46 * i, 700 + 30 * i)], grau, 15, k)
    s.flaeche(huelle(np.concatenate([rund(300, 634, 92), rund(560, 812, 92), rund(420, 700, 70)])), grau, k)
    s.flaeche(sichel((380, 700), (560, 130), -30, -190), grau); s.flaeche(sichel((560, 790), (560, 130), 170, 66), nacht)
    s.flaeche([(226, 580), (92, 640), (216, 676)], "#f0a63a")
    s.kreis(270, 618, 25, "#ffd873"); s.kreis(270, 618, 13, nacht)


def mai(s):
    """Iris: Schwertblätter kreuzen über alle Karten, eine Blüte füllt die dritte"""
    blau, hell, gelb, gruen, licht = "#3a3fa8", "#7a83de", "#f7c63c", "#12594a", "#46a077"

    def schwert(x, oben, neig, b, f):
        m = spline([(x, 1700), (x + neig * .28, 1700 - (1700 - oben) * .5), (x + neig, oben)], 40)
        s.flaeche(rohr(m, [b, b * 1.04, b * .96, b * .74, b * .42, 2]), f)
    for q in ((1120, 120, 120, 150, licht), (1760, 260, -260, 160, licht), (1980, -140, 170, 190, gruen), (2900, 40, -190, 170, licht), (3040, -200, 160, 200, gruen), (3300, 330, 330, 150, licht), (3760, 60, -240, 180, gruen), (1240, 700, -330, 130, gruen), (3900, 520, 150, 150, licht)):
        schwert(*q)
    fall = np.concatenate([spline([(0, 0), (-.30, .20), (-.56, .70), (-.42, 1.16), (0, 1.30)], 16), spline([(0, 1.30), (.42, 1.16), (.56, .70), (.30, .20), (0, 0)], 16)])
    steht = np.concatenate([spline([(0, 0), (-.34, -.34), (-.40, -.84), (0, -1.26)], 16), spline([(0, -1.26), (.40, -.84), (.34, -.34), (0, 0)], 16)])

    def iris(x, y, r):
        s.zug([(x, y), (x + 40, 1700)], gruen, r * .11)
        for w in (-26, 26):
            s.flaeche(leg(steht, x, y, r * .92, w), hell)
        s.flaeche(leg(steht, x, y, r * .98, 0), blau)
        for w in (66, -66, 0):
            s.flaeche(leg(fall, x, y, r, w), blau if w else hell)
            s.flaeche(leg(np.concatenate([bogen((0, .12), (0, .78), .10), bogen((0, .78), (0, .12), .10)]), x, y, r, w), gelb)
        s.kreis(x, y, r * .12, gelb)
    iris(2430, 620, 620); iris(3560, 900, 440); iris(1220, 1240, 230)
    s.band(1500, 1090, ROT)
    # Brücke: drei Bretter im Zickzack, jedes mit dunkler Kante
    holz, kante = "#c97f43", "#6e3f22"
    for x, y in ((90, 700), (330, 860), (620, 1000), (900, 1130), (640, 260)):
        s.rechteck(x, y, 56, 1000 if y > 300 else 330, kante)
    for p in ([(650, 100), (1010, 188), (1010, 338), (570, 236)], [(570, 236), (820, 296), (430, 700), (120, 620)], [(120, 620), (430, 700), (1060, 1010), (1060, 1330), (-20, 800)]):
        s.flaeche([(x, y + 58) for x, y in p], kante); s.flaeche(p, holz)
    for a, b in (((650, 290), (270, 660)), ((280, 712), (1000, 1100)), ((610, 168), (976, 256))):
        s.zug([a, b], kante, 9)
    for q in ((60, 980, -90, 110, gruen), (330, 1080, 90, 100, licht), (-20, 1180, 170, 90, licht)):
        schwert(*q)


def juni(s):
    """Pfingstrose: Kränze aus Bögen ineinander, außen dunkel, innen hell"""
    toene = ["#9c1238", "#c92c54", "#e65f7e", "#f59bae", "#fcd3d8"]

    def rose(x, y, r, w=0):
        for i, f in enumerate(toene):
            q, n = r * (1 - .19 * i), 12 - i
            p = [pol(q * .84, w * (i + 1) + 360 * k / n, x, y) for k in range(n + 1)]
            s.flaeche(np.concatenate([bogen(a, b, .30 * math.dist(a, b)) for a, b in zip(p, p[1:])]), f)
        for k in range(9):
            s.kreis(*pol(r * .11, 40 * k, x, y), r * .034, "#ffce5a")
        s.kreis(x, y, r * .06, "#ffce5a")

    def blatt(x, y, g, w, f):
        for a, l in ((-40, .82), (40, .82), (0, 1.1)):
            s.flaeche(leg(np.concatenate([bogen((0, 0), (0, -1), .19), bogen((0, -1), (0, 0), .19)]), x, y, g * l, w + a), f)
            s.zug(leg([(0, -.06), (0, -.86)], x, y, g * l, w + a), s.grund, 9)
    dunkel, licht = "#0c4034", "#69b48c"
    for q in ((1700, 1290, 560, -70, dunkel), (1880, 330, 480, -52, licht), (3230, 1330, 520, 140, licht), (3330, 420, 600, 36, dunkel), (3260, 900, 460, 88, licht), (2200, 1540, 420, -150, dunkel)):
        blatt(*q)
    rose(2520, 800, 820, 9)
    rose(3860, 1330, 420, 14)
    rose(1060, 1440, 330, 20)
    s.band(1440, 1040, "#3d82ea")
    # Schmetterling: Viertelkreise, die Flügel offen
    gelb, tief, tupf = "#f7c63c", "#15201d", "#3d82ea"
    x, y, w, gr = 470, 640, 12, .94
    for v in (-1, 1):
        g = lambda p: leg(np.array(p) * [v, 1], x, y, gr, w)
        fl = np.concatenate([bogen((0, 0), (330, -430), 110), bogen((330, -430), (420, -60), 120), bogen((420, -60), (0, 40), 50)])
        s.flaeche(g(fl), tief)
        s.flaeche(g((fl - [190, -150]) * .74 + [178, -140]), gelb)
        hi = np.concatenate([bogen((0, 20), (300, 60), 30), bogen((300, 60), (120, 400), 150), bogen((120, 400), (0, 20), 20)])
        s.flaeche(g(hi), tief); s.flaeche(g((hi - [150, 170]) * .70 + [146, 160]), gelb)
        s.kreis(*g([(300, -220)])[0], 48, tief); s.kreis(*g([(300, -220)])[0], 24, tupf); s.kreis(*g([(170, 210)])[0], 34, tupf)
        s.zug(g(spline([(6, -130), (40, -250), (110, -330)])), tief, 11); s.kreis(*g([(110, -330)])[0], 17, tief)
    s.flaeche(leg(ei(0, -110, 30, 0, 210, 13), x, y, 1, w), tief)


def juli(s):
    """Buschklee: dreizählige Blätter, jedes so lang wie eine halbe Karte, dazwischen die Blüten"""
    dunkel, licht, rot, rosa, stiel = "#1f5a45", "#56a274", "#b8246f", "#ef7fb4", "#6e3f58"
    oval = np.concatenate([spline([(0, 0), (-.25, -.22), (-.30, -.62), (0, -1)], 16), spline([(0, -1), (.30, -.62), (.25, -.22), (0, 0)], 16)])

    def drei(x, y, g, w, f):
        for a in (-64, 64, 0):
            q = leg([(0, -.10 if a else -.20)], x, y, g, w + a)[0]
            s.flaeche(leg(oval, *q, g, w + a), f)
            s.zug(leg([(0, -.06), (0, -.80)], *q, g, w + a), s.grund, 9)

    def bluete(x, y, g, w):
        s.flaeche(leg(rund(0, -.52, .50, 60, .92), x, y, g, w), rosa)
        s.flaeche(leg(np.concatenate([bogen((-.34, -.60), (.06, .12), -.22), bogen((.06, .12), (-.34, -.60), -.05)]), x, y, g, w), rot)
        s.flaeche(leg(np.concatenate([bogen((.34, -.60), (-.06, .12), .22), bogen((-.06, .12), (.34, -.60), .05)]), x, y, g, w), rot)
        s.kreis(*leg([(0, .06)], x, y, g, w)[0], g * .10, stiel)
    ruten = [spline(p, 40) for p in ([(2700, 1750), (2560, 1100), (2160, 480), (1500, 190), (900, 330)], [(3050, 1750), (3060, 1100), (3320, 480), (3960, 160)], [(1500, 1750), (1360, 1300), (1040, 1120)])]
    for c, b in zip(ruten, (40, 40, 28)):
        s.flaeche(rohr(c, [b, b * .8, b * .5, b * .3]), stiel)
    for q in ((2420, 900, 520, 62, dunkel), (2000, 400, 460, 160, licht), (2230, 560, 430, -30, dunkel), (1330, 230, 370, -160, dunkel), (3070, 1060, 520, -72, licht), (3230, 640, 480, 118, dunkel), (3560, 330, 420, 160, licht), (3340, 480, 400, -30, licht), (2640, 1330, 400, -96, licht), (1330, 1260, 330, 60, dunkel), (3060, 1420, 440, 74, dunkel)):
        drei(*q)
    for q in ((1760, 270, 210, 190), (1160, 300, 170, 200), (2560, 1130, 230, -60), (2340, 700, 190, 30), (3130, 830, 220, 60), (3440, 400, 200, 200), (3790, 230, 190, 180), (1230, 1190, 170, -20), (1420, 1500, 200, -40), (3800, 1180, 210, 20), (3680, 1420, 180, -70)):
        bluete(*q)
    s.flaeche(rohr(spline([(3060, 1560), (3420, 1240), (3900, 1140)], 30), [30, 20, 10]), stiel)
    for q in ((3800, 1180, 210, 20), (3680, 1420, 180, -70)):
        bluete(*q)
    s.band(1500, 1080, ROT)
    # Wildschwein im Lauf: ein großes Ei, ein kleines, dazwischen kein Hals
    fell, dunkel, licht = "#5a3a2e", "#2b1b17", "#d99a80"
    s.flaeche(rohr(spline([(120, 900), (40, 840), (50, 760), (110, 770)]), [16, 14, 12, 8]), dunkel)
    for a, b in (((250, 1080), (110, 1330)), ((640, 1120), (760, 1340))):
        s.flaeche(ei(*a, 90, *b, 30), dunkel)
    for a, b in (((330, 1120), (330, 1390)), ((560, 1150), (590, 1400))):
        s.flaeche(ei(*a, 90, *b, 32), fell)
    c = np.array([pol(262, a, 330, 900) for a in np.linspace(186, 277, 22)] + [(362 + 285 * u, 640 + 86 * u) for u in np.linspace(.08, .92, 10)] + [pol(208, a, 610, 930) for a in np.linspace(283, 312, 8)])
    for i in range(1, 37, 3):
        t = c[i + 1] - c[i - 1]; t /= np.linalg.norm(t)
        s.flaeche([c[i] - t * 46, c[i] + np.array([t[1], -t[0]]) * 120 - t * 60, c[i] + t * 46], dunkel)
    s.flaeche(huelle(np.concatenate([rund(330, 900, 270), rund(610, 930, 215)])), fell)
    s.flaeche(ei(640, 930, 190, 880, 1060, 58), fell)
    s.flaeche(leg(rund(0, 0, 62, 40, 1.12), 900, 1066, 1, 20), licht)
    for v in (-20, 20):
        s.kreis(906, 1066 + v, 11, dunkel)
    s.flaeche(sichel((800, 1130), (860, 980), 40, 12), WEISS)
    s.flaeche([(560, 800), (590, 600), (690, 780)], dunkel); s.kreis(716, 910, 21, dunkel); s.kreis(723, 903, 7, WEISS)


def august(s):
    """Pampasgras: eine Rispe neigt sich über den schwarzen Hügel, der alle vier Karten verbindet"""
    creme, gold, erde = "#fdf1d2", "#f0b95a", "#1b1414"
    s.kreis(488, 610, 400, creme)

    def rispe(p, l, b, f, n=26):
        c = spline(p, 50)
        s.flaeche(rohr(c, [b, b * .8, b * .5, b * .3]), f)
        for i in range(n):
            u = i / (n - 1)
            j = int((len(c) - 1) * (.52 + .48 * u))
            t = c[min(j + 1, len(c) - 1)] - c[max(j - 1, 0)]; t = t / np.linalg.norm(t)
            v = 1 if t[0] > 0 else -1
            for w in (1, -1):
                k = l * (1 - .50 * abs(u - .35)) * (1 if w > 0 else .62)
                no = np.array([-t[1], t[0]]) * v * w
                e = [c[j], c[j] + t * k * .42 + no * k * .16, c[j] + t * k * .80 + no * k * .40 + [0, k * .10], c[j] + t * k * .96 + no * k * .60 + [0, k * .34]]
                s.flaeche(rohr(spline(e, 12), [2, b * .52, b * .60, b * .30, 1]), f)
    rispe([(3620, 1800), (3420, 900), (3060, 380), (2560, 250), (2140, 420)], 420, 34, gold)
    rispe([(2160, 1500), (2240, 1050), (2440, 800), (2760, 760), (2980, 880)], 300, 26, creme, 20)
    rispe([(3240, 1500), (3340, 1080), (3560, 760), (3800, 700), (4040, 800)], 330, 28, creme, 20)

    s.kreis(1952, 6260, 5000, erde)

    def gans(x, y, g, w):
        z = lambda p, f: s.flaeche(leg(p, x, y, g, w), f)
        z(sichel((-40, -30), (250, -420), 70, -40), "#3a2a28"); z(ei(-150, -20, 34, 190, 30, 20), erde)
        z(ei(0, 6, 78, 190, 34, 12), erde); z(ei(-150, -20, 30, -330, -60, 26), erde); z(sichel((-90, 0), (170, 70), -46, -8), creme)
        z([(-344, -84), (-440, -44), (-338, -36)], gold); s.kreis(*leg([(-336, -68)], x, y, g, w)[0], 7 * g, creme)
        z(sichel((60, 0), (430, -330), 90, -20), erde); z(sichel((130, -58), (430, -330), 44, -4), creme)
    gans(1500, 560, 1.12, 12); gans(1250, 1010, .58, 12); gans(1690, 960, .50, 12)


def september(s):
    """Chrysantheme: drei Kränze langer Zungen um eine Mitte"""
    tief, gold, hell = "#d97a1c", "#f7b52e", "#ffe08a"
    zunge = np.concatenate([[(0, 0)], spline([(-.050, -.40), (-.085, -.80), (-.070, -.96), (0, -1.02), (.070, -.96), (.085, -.80), (.050, -.40)], 12)])

    def kiku(x, y, r):
        for q, f, n, w in ((1, tief, 24, 0), (.92, gold, 24, 7.5), (.70, hell, 20, 0), (.46, gold, 16, 5)):
            for k in range(n):
                p = zunge * [24 / n * (1.35 if q < .8 else 1.12), 1]
                s.flaeche(leg(p, x, y, r * q, w + 360 * k / n), f, f'stroke="{tief if f == gold else gold}" stroke-width="{r * .007:.1f}"' if f != tief else "")
        s.kreis(x, y, r * .15, tief)
        for k in range(8):
            s.kreis(*pol(r * .085, 45 * k, x, y), r * .026, hell)
    laub, licht = "#3f7a56", "#7bb27c"
    def blatt(x, y, g, w, f):
        p = [(0, 0), (-.20, -.10), (-.44, -.06), (-.36, -.26), (-.54, -.44), (-.32, -.50), (-.36, -.76), (-.14, -.74), (0, -1.05)]
        s.flaeche(leg(np.concatenate([spline(p, 8), spline([(-a, b) for a, b in p[::-1]], 8)]), x, y, g, w), f)
        s.zug(leg([(0, -.04), (0, -.84)], x, y, g, w), s.grund, 10)
    for q in ((1830, 1240, 560, -96, laub), (3560, 1130, 620, 160, licht), (3480, 260, 520, 40, laub), (1880, 300, 480, -50, licht)):
        blatt(*q)
    kiku(2600, 830, 850)
    kiku(3960, 760, 420)
    kiku(1130, 1500, 350)
    s.band(1530, 1010, "#4b8bf0")
    # Sakeschale: ein halber Kreis, darin schwimmt ein Blütenblatt
    s.rechteck(330, 1090, 316, 150, "#a3231a"); s.rechteck(300, 1220, 376, 40, gold)
    t = np.linspace(0, math.pi, 60)
    s.flaeche(np.stack([488 + 400 * np.cos(t), 700 + 440 * np.sin(t)], 1), ROT)
    s.flaeche(rund(488, 700, 400, 80, .22), gold); s.flaeche(rund(488, 704, 366, 80, .19), "#fff3d6")
    s.flaeche(leg(zunge * [1.5, 1], 330, 720, 270, 82), gold)
    s.kreis(488, 960, 104, gold)
    for k in range(8):
        s.flaeche(leg(zunge * [2.3, 1], 488, 960, 86, 45 * k), ROT)
    s.kreis(488, 960, 20, gold)


def oktober(s):
    """Ahorn: ein einziges Blatt mit sieben Fingern, dahinter der Rest des Baums"""
    rot, orange, wein = "#dd4422", "#f39a2f", "#a3252c"
    finger = [(0, 1, .15), (36, .95, .145), (-36, .95, .145), (74, .80, .125), (-74, .80, .125), (114, .50, .09), (-114, .50, .09)]

    def blatt(x, y, r, w, f):
        s.flaeche(leg(rohr(spline([(0, 0), (.05, .30), (.02, .66)], 20), [.030, .024, .030]), x, y, r, w), f)
        for a, l, b in finger:
            s.flaeche(leg(np.concatenate([bogen((0, .06), (0, -l), b), bogen((0, -l), (0, .06), b)]), x, y, r, w + a), f)
        for a, l, b in finger:
            s.zug(leg([(0, 0), (0, -l * .80)], x, y, r, w + a), s.grund, r * .013)
    blatt(1900, 1500, 620, -34, orange)
    blatt(3760, 330, 640, 150, wein)
    blatt(3800, 1480, 560, -20, orange)
    blatt(2720, 880, 960, 14, rot)
    blatt(1200, 330, 300, -120, wein)
    s.band(1530, 1060, BLAU)
    # Hirsch: nur Kopf und Hals, das Geweih ragt aus dem Bild
    fell, dunkel, hell = "#b4642c", "#5f2f17", "#ffeccb"
    for v, x0 in ((-1, 470), (1, 560)):
        stange = spline([(x0, 640), (x0 + v * 120, 520), (x0 + v * 300, 400), (x0 + v * 330, 180), (x0 + v * 230, -40)], 30)
        s.flaeche(rohr(stange, [52, 44, 38, 32, 24]), dunkel)
        for a, e in ((.26, (x0 + v * 50, 330)), (.50, (x0 + v * 160, 180)), (.68, (x0 + v * 440, 60))):
            p = stange[int(len(stange) * a)]
            s.flaeche(rohr(spline([p, (p + np.array(e)) / 2 + [v * 26, 0], e], 14), [36, 28, 6]), dunkel)
    s.flaeche(ei(230, 1720, 330, 500, 860, 130), fell)
    s.flaeche(sichel((470, 720), (150, 640), 90, 34), dunkel); s.flaeche(sichel((430, 706), (190, 646), 44, 10), hell)
    s.flaeche(ei(520, 760, 142, 820, 920, 66), fell)
    s.flaeche(ei(700, 940, 50, 830, 946, 40), hell)
    s.flaeche(sichel((560, 660), (700, 480), 56, 10), dunkel)
    s.flaeche(leg(rund(0, 0, 40, 40, .8), 868, 896, 1, 24), dunkel)
    s.kreis(620, 770, 29, dunkel); s.kreis(630, 761, 9, hell)
    for x, y, r in ((330, 1130, 34), (230, 1240, 30), (380, 1290, 38), (140, 1370, 34), (290, 1420, 30), (440, 1460, 30), (190, 1530, 36), (370, 1560, 32)):
        s.kreis(x, y, r, hell)


def november(s):
    """Weide: Blätter wie Klingen hängen vom oberen Rand, der Regen fällt schräg durch alle vier Karten"""
    dunkel, licht, regen, nacht = "#1d5145", "#4d9072", "#c9d5de", "#232d5e"
    r = np.random.default_rng(7)
    def giessen(n, b):
        for _ in range(n):
            x, y, l = r.uniform(-300, B), r.uniform(-200, H), r.uniform(150, 420)
            s.zug([(x, y), (x + l * .30, y + l)], regen, b)
    giessen(70, 8)

    def zweig(x, l, neig, g, f, n):
        c = spline([(x, -40), (x + neig * .2, l * .45), (x + neig, l)], 40)
        s.flaeche(rohr(c, [18, 12, 6]), f)
        for i in range(n):
            q = c[int((len(c) - 1) * (.06 + .94 * i / (n - 1)))]
            k = g * (1 - .30 * i / n)
            v = 1 if i % 2 else -1
            w = v * (34 - 16 * i / n) * (i < n - 1)
            s.flaeche(leg(np.concatenate([bogen((0, 0), (0, 1), .10), bogen((0, 1), (0, 0), .10)]), *q, k, -w), f)
    for q in ((1840, 620, -40, 330, licht, 5), (2080, 1080, 60, 430, dunkel, 7), (2330, 700, -20, 360, licht, 5), (2860, 1140, -70, 440, dunkel, 7), (2660, 640, 30, 340, licht, 5), (3130, 760, 40, 380, licht, 5)):
        zweig(*q)
    s.band(2440, 1010, ROT)
    # Dichter mit Schirm, davor der Frosch
    for x in (400, 520):
        s.rechteck(x, 1390, 74, 60, SCHWARZ); s.rechteck(x - 20, 1420, 114, 20, "#8b5a34")
    s.flaeche(huelle(np.concatenate([rund(490, 900, 110), rund(250, 1370, 40), rund(740, 1370, 40)])), nacht)
    s.flaeche(ei(400, 930, 80, 300, 1120, 86), "#3b4a8f"); s.flaeche(ei(580, 930, 80, 660, 1090, 80), "#3b4a8f")
    s.flaeche([(430, 830), (490, 1000), (560, 830)], WEISS)
    s.rechteck(690, 330, 18, 820, "#8b5a34")
    s.kreis(490, 760, 98, "#fbe3cc"); s.flaeche(ei(500, 640, 74, 540, 520, 46), SCHWARZ); s.rechteck(402, 664, 178, 34, SCHWARZ)
    s.zug([(436, 768), (462, 768)], SCHWARZ, 9); s.zug([(506, 768), (532, 768)], SCHWARZ, 9); s.zug([(470, 814), (496, 814)], ROT, 9)
    t = np.linspace(math.pi, math.tau, 60)
    dach = np.stack([540 + 430 * np.cos(t), 590 + 470 * np.sin(t)], 1)
    rand = [(970 - 860 / 6 * i, 590) for i in range(7)]
    s.flaeche(np.concatenate([dach] + [bogen(a, b, -34) for a, b in zip(rand, rand[1:])]), ROT)
    for i in range(1, 6):
        x = 110 + 860 / 6 * i
        s.zug(bogen((540, 120), (x, 590), (x - 540) * .10 or .01), "#a3231a", 9)
    s.kreis(540, 116, 26, SCHWARZ)
    s.flaeche(ei(870, 1390, 66, 800, 1330, 44), "#6fae3d"); s.flaeche(ei(880, 1410, 40, 760, 1440, 16), "#4d8a2a"); s.kreis(788, 1290, 20, "#6fae3d"); s.kreis(784, 1288, 9, SCHWARZ)
    # Schwalbe im Sturzflug
    blau, hell = "#1a2450", "#4a63b8"
    z = lambda p, f: s.flaeche(leg(p, 1440, 760, 1, 0), f)
    for e in ((-420, -420), (-250, -520)):
        z(np.concatenate([bogen((-110, -140), e, 26), bogen(e, (-60, -180), 14)]), blau)
    z(sichel((40, -90), (440, -480), -70, -190), hell); z(sichel((-110, -20), (-330, 480), -60, -200), hell)
    z(sichel((70, -40), (440, -480), -110, -210), blau); z(sichel((-70, 60), (-330, 480), -110, -220), blau)
    z(ei(60, 60, 104, -110, -150, 40), blau); z(ei(100, 120, 70, 170, 190, 66), blau)
    z(sichel((-90, -40), (150, 210), 14, 96), WEISS); z(ei(150, 220, 34, 196, 236, 22), ROT)
    z([(212, 172), (292, 296), (160, 240)], SCHWARZ); s.kreis(1440 + 196, 760 + 160, 12, WEISS)
    # Gewitter
    for x, y, q in ((3420, 40, 230), (3680, 90, 260), (3920, 20, 230), (3250, -20, 170)):
        s.kreis(x, y, q, nacht)
    p = np.array([(3560, 230), (3830, 230), (3650, 640), (3830, 640), (3350, 1560), (3490, 900), (3290, 900)])
    s.flaeche(p + [34, 20], "#e8852c"); s.flaeche(p, "#ffd84a")
    giessen(26, 5)


def dezember(s):
    """Paulownie: Blätter wie Wappenschilde, darüber die Glocken"""
    tief, blatt_, hell, zart, gruen = "#43266f", "#5d3a94", "#f3e9ff", "#bfa1e6", "#1c6b62"

    def blatt(x, y, g, w, f, ader):
        h = np.concatenate([spline([(0, 0), (-.20, .16), (-.56, .10), (-.80, -.12), (-1.0, -.50)], 14), spline([(-1.0, -.50), (-.70, -.50), (-.48, -.64), (-.34, -.94), (0, -1.36)], 14)])
        s.flaeche(np.concatenate([leg(h, x, y, g, w), leg(h, x, y, g, w, True)[::-1]]), f)
        for e in ((0, -1.12), (-.72, -.36), (.72, -.36), (-.40, .04), (.40, .04)):
            s.zug(leg([(0, 0), e], x, y, g, w), ader, g * .022)
        for v in (-1, 1):
            for a, e in (((0, -.40), (v * .26, -.72)), ((v * .34, -.17), (v * .42, -.46))):
                s.zug(leg([a, e], x, y, g, w), ader, g * .015)

    def rispe(x, y, h, w, n, g):
        s.zug(leg([(0, 0), (0, -h)], x, y, 1, w), tief, g * .07)
        for i in range(n):
            u = i / n
            q = leg([(0, -h * (.24 + .72 * u))], x, y, 1, w)[0]
            k = g * (1 - .40 * u)
            for v in (-1, 1):
                a = w + v * 66
                s.flaeche(leg(np.concatenate([spline([(-.10, 0), (-.26, -.34), (-.30, -.80), (-.46, -1.06)], 10), bogen((-.46, -1.06), (0, -1.02), .14), bogen((0, -1.02), (.46, -1.06), .14), spline([(.46, -1.06), (.30, -.80), (.26, -.34), (.10, 0)], 10)]), *q, k, a), hell if (i + (v > 0)) % 2 else zart)
                s.kreis(*q, k * .16, tief)
        s.kreis(*leg([(0, -h)], x, y, 1, w)[0], g * .20, hell)
    for x, y, g in ((3560, 980, 560), (1580, 1130, 420), (2540, 1010, 600)):
        for q in ((x, y, g * 1.60, 0, 5, g * .38), (x, y, g * 1.22, -38, 4, g * .34), (x, y, g * 1.22, 38, 4, g * .34)):
            rispe(*q)
        blatt(x, y, g * .90, -128, blatt_, zart); blatt(x, y, g * .90, 128, blatt_, zart); blatt(x, y + g * .10, g * .74, 180, tief, zart)
    # Phönix: Bänder statt Federn
    for p, b, f in (([(420, 1000), (640, 1230), (960, 1260), (1180, 1080), (1130, 900)], 92, gruen), ([(420, 960), (680, 1090), (960, 1020), (1120, 760), (1040, 560)], 84, ROT), ([(430, 920), (680, 940), (880, 800), (960, 560), (850, 400)], 74, hell)):
        s.flaeche(rohr(spline(p, 30), [40, b, b, b * .8, b * .5]), f)
        s.kreis(*p[-1], b * .86, f); s.kreis(*p[-1], b * .54, tief); s.kreis(*p[-1], b * .26, "#ffd873")
    for (a, b, h1, h2, f) in (((420, 800), (770, 150), 180, -30, gruen), ((400, 850), (680, 220), 170, -20, hell), ((390, 900), (590, 330), 150, -10, ROT)):
        s.flaeche(sichel(a, b, h1, h2), f)
    s.flaeche(ei(400, 940, 168, 330, 760, 84), ROT)
    s.flaeche(rohr(spline([(340, 820), (270, 650), (330, 500), (296, 380)], 30), [180, 110, 78, 86]), ROT)
    for i, y in enumerate((900, 960, 1020)):
        s.flaeche(sichel((290 + 16 * i, y), (520, y - 20), -70, -34), "#ffd873")
    for w, l in ((-64, 210), (-36, 230), (-8, 200)):
        q = pol(l, w, 300, 350); s.flaeche(np.concatenate([bogen((300, 350), q, l * .14), bogen(q, (300, 350), 2)]), gruen); s.kreis(*q, 23, "#ffd873")
    s.kreis(286, 374, 66, ROT); s.flaeche([(240, 330), (92, 420), (246, 420)], "#ffd873"); s.kreis(276, 366, 17, WEISS); s.kreis(272, 366, 9, SCHWARZ)
    for x in (380, 450):
        s.flaeche(rohr([(x, 1080), (x - 10, 1230), (x - 60, 1330)], [22, 18, 12]), tief)


MONATE = [januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember]


@lru_cache(2)
def monat(m):
    s = Plakat(m)
    MONATE[m - 1](s)
    return s


def male(k):
    m = teile(k)[0]
    return monat(m).bild(REIHE[m].index(k[3:]))


QUELLEN = """Kartendesign „Plakat“: 48 WebP-Dateien (dazu klein/), jeder Monat eine Pflanze in Übergröße über vier Karten

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/plakat.py
"""

if __name__ == "__main__":
    los("plakat", male, QUELLEN, flach=True)
