"""Kartendesign „Nebel“: Fast alles ist leer. Was nah ist, steht dunkel und scharf da, was fern ist, blass und weich, und nach unten löst sich alles auf.

    python tools/kartendesigns/nebel.py                    schreibt vendor/cards-nebel
    python tools/kartendesigns/nebel.py ORDNER [MONAT …]   zeichnet nur einen Probebogen dorthin

Vorbild ist der Stellschirm „Kiefernwald“ von Hasegawa Tōhaku (um 1595). Jede Form ist eine Maske in einer Farbe; Tiefe entsteht nur daraus, wie deckend und wie
weich sie aufgetragen wird (ebene). Umrisse gibt es nicht. Die Bilder stehen über den Rändern der Karten hinweg, Zufall hängt nie vom Ausschnitt ab.
Braucht numpy, scipy, pillow und pycairo.
"""
import cairo
import scipy.ndimage as nd
from linien import *
from natur import schrift as pinselschrift

ROT, BLAU, TUSCHE, WEISS = "#cf3a2c", "#34589c", "#1c2827", "#fdfdfa"
PAPIER = [None, "#e8ebe7", "#efe9e3", "#f4e8e8", "#eae7f1", "#e2ece9", "#f3e9e6", "#ecebdb", "#c6cedb", "#f3ecd6", "#f1e4d6", "#ced5d9", "#ebe5e0"]
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
Y, X = np.mgrid[0:H, 0:B].astype(np.float32)


def stufe(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pfad(c, p, zu=True):
    c.move_to(*p[0])
    for q in p[1:]:
        c.line_to(*q)
    if zu:
        c.close_path()


def maske(malen):
    f = cairo.ImageSurface(cairo.FORMAT_A8, B, H)
    c = cairo.Context(f); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(0, 0, 0, 1)
    malen(c); f.flush()
    return np.ndarray((H, f.get_stride()), np.uint8, f.get_data())[:, :B].astype(np.float32) / 255


def formen(*p, a=1.):
    """Maske aus gefüllten Umrissen; a < 1: wo sie sich überlagern, wird es dichter"""
    def malen(c):
        c.set_source_rgba(0, 0, 0, a)
        for q in p:
            pfad(c, q); c.fill()
    return maske(malen)


def linien(*p, b=6.):
    def malen(c):
        for q in p:
            c.set_line_width(b); pfad(c, q, False); c.stroke()
    return maske(malen)


wogen = 46 * np.sin(X / 330) + 30 * np.sin(X / 141 + 2)
senke = lambda oben, unten: 1 - stufe(oben, unten, Y + wogen)   # so weit reicht eine Form in den Nebel hinein


class Nebel:
    def __init__(self, m):
        self.b = np.ones((H, B, 3), np.float32) * rgb(PAPIER[m])

    def auf(self, m, f):
        self.b = self.b * (1 - m[..., None]) + rgb(f) * m[..., None]

    def ebene(self, m, f, deckt=1., oben=700, unten=1500, weich=0.):
        """deckt und weich machen die Ferne, zwischen oben und unten verschwindet sie im Nebel"""
        self.auf((nd.gaussian_filter(m, weich) if weich else m) * deckt * senke(oben, unten), f)

    def band(self, x, f, schrift=None, y=760, b=236, h=860):
        self.auf(formen([(x - b / 2, y - h / 2), (x + b / 2, y - h / 2), (x + b / 2, y + h / 2), (x - b / 2, y + h / 2)]), f)
        if schrift:
            self.auf(formen(*[t.p for t in pinselschrift(schrift, x, y, h * .86, b * .74)]), TUSCHE)

    def dunst(self, y, h, deckt, m, seed=0):
        """Ein Nebelstreifen"""
        g = np.exp(-((Y - y - 40 * np.sin(X / 420 + seed) - 22 * np.sin(X / 170 + 2 * seed)) / h) ** 2)
        self.auf(g * deckt * (.8 + .2 * np.sin(X / 610 + 3 * seed)), PAPIER[m])

    def bild(self, i):
        return Image.fromarray((np.clip(self.b[:, i * W:i * W + W], 0, 1) * 255 + .5).astype(np.uint8))


# ---------------------------------------------------------------- Die zwölf Monate
def januar(s):
    """Kiefern, gesetzt wie mit einem Strohpinsel; der Kranich ruft zur Sonne, seine Beine stehen schon im Nebel"""
    def kiefer(x, unten, oben, neig, seed, breit=1.1):
        r = np.random.default_rng(seed)
        h = unten - oben
        st = spline([(x, unten), (x + (neig * .2 - .03) * h, unten - h * .35), (x + (neig * .75 + .02) * h, unten - h * .7), (x + neig * h, oben + h * .05)], 40)

        def malen(c):
            pfad(c, rohr(st, [h * .020, h * .015, h * .010, h * .003])); c.fill()
            for i in range(17):
                u = 1 - .60 * (i / 16) ** .95
                q = st[int(u * (len(st) - 1))]
                v = 1 if i % 2 else -1
                aus = h * breit * (.012 + .135 * (1 - u) ** .8) * r.uniform(.2, 1.1) * v
                m = q + [aus, h * .03]
                l = h * (.115 + .07 * (1 - u)) * r.uniform(.85, 1.15)
                for a, dx, k in zip(r.normal(0, 15, 46), r.normal(0, .017 * h, 46), r.uniform(.45, 1.08, 46)):
                    a = math.radians(max(-24, min(24, a)) + v * 7 * min(1, abs(aus) / h * 8) + dx / h * 420)
                    p0 = m + [dx, h * .012 * math.cos(dx * 40) - abs(dx) * .75]
                    e = p0 + np.array([math.sin(a), -math.cos(a)]) * l * k
                    pfad(c, rohr(np.linspace(p0, e, 10), [h * .0004, h * .0048, h * .0044, h * .0006])); c.fill()
        return maske(malen)
    r = np.hypot(X - 452, Y - 480)
    s.auf(np.clip(316 - r, 0, 1) * (1 - .86 * stufe(400, 830, Y)), "#d9412f")
    fern = "#8fa8a5"
    for x, u, o, ne, sd, br, a, u0, u1, w, f in ((1020, 1500, 560, .03, 11, 1.1, .42, 640, 1120, 3.4, fern), (1200, 1500, 690, -.05, 4, 1., .30, 700, 1100, 4.2, fern), (1800, 1500, 600, .05, 5, 1., .34, 680, 1130, 3.8, fern),
                                                 (3690, 1540, 520, -.05, 8, 1.1, .56, 640, 1180, 3.2, fern), (3500, 1500, 640, .04, 9, 1., .36, 700, 1130, 4.0, fern), (2020, 1640, 400, -.05, 21, 1.1, .74, 700, 1360, 1.5, "#567672"),
                                                 (3010, 1660, 330, .05, 17, 1.1, .92, 700, 1420, 1.1, "#365653"), (2560, 1800, 110, -.06, 3, 1.1, 1, 760, 1540, 0, "#1f3b3a")):
        s.ebene(kiefer(x, u, o, ne, sd, br), f, a, u0, u1, w)
    q = lambda p: np.array(p, float) * .84 + [430, 900]
    s.auf(linien(q([(-20, 210), (-36, 380), (-30, 620)]), q([(34, 214), (40, 390), (30, 640)]), b=10) * (1 - stufe(1080, 1330, Y)), TUSCHE)
    s.auf(formen(*[q(rohr(spline(p, 24), [30, 92, 84, 6])) for p in ([(-150, 60), (-262, 118), (-342, 236), (-372, 344)], [(-140, 90), (-232, 170), (-290, 290), (-300, 404)], [(-110, 120), (-186, 206), (-226, 316), (-226, 420)], [(-70, 150), (-126, 226), (-152, 312), (-154, 384)])]), TUSCHE)
    s.auf(formen(q(spline([(-196, 170), (-190, 84), (-110, 18), (40, -40), (130, -110), (176, -120), (196, -60), (176, 60), (110, 170), (10, 226), (-110, 232)], 30, True))), WEISS)
    s.auf(formen(q(rohr(spline([(96, 10), (160, -100), (190, -220), (170, -340), (182, -430), (222, -492)], 40), [3, 50, 66, 54, 47, 45, 43, 40]))), TUSCHE)
    s.auf(formen(q(rohr(spline([(176, -400), (188, -450), (222, -494)], 30), [4, 26, 30]))), WEISS)
    s.auf(formen(q(rohr(np.linspace((214, -486), (330, -606), 20), [40, 22, 14, 3]))), TUSCHE)
    s.auf(formen(q(rohr(spline([(182, -468), (200, -506), (232, -520)], 20), [8, 24, 6]))), "#d9412f")
    s.band(1500, ROT, "akayoroshi")


def februar(s):
    """Pflaume: ein alter Ast von links oben, rote Blüten als Tupfen; dahinter Bäume, von denen nur ein Schimmer bleibt"""
    def ast(p, b, seed, triebe, l):
        """Knorriger Ast mit aufrechten Trieben; liefert Umrisse und die Stellen für Blüten"""
        r = np.random.default_rng(seed)
        c = spline(p, 26)
        no = senkrecht(c)
        c = c + no * (np.sin(np.arange(len(c)) * .55) * b * .10)[:, None]
        aus, bl = [rohr(c, [b, b * .86, b * .78, b * .56, b * .44, b * .20, b * .06])], []
        for i in range(triebe):
            q = c[int((len(c) - 1) * (.10 + .86 * (i + r.uniform(0, .5)) / triebe))]
            k, a = l * r.uniform(.45, 1.1), math.radians(-90 + r.normal(0, 24) + (180 if r.random() < .22 else 0))
            e = q + np.array([math.cos(a), math.sin(a)]) * k
            t = spline([q, (q + e) / 2 + r.normal(0, k * .05, 2), e], 14)
            aus.append(rohr(t, [b * .24, b * .13, b * .04]))
            bl += [tuple(t[int(u * (len(t) - 1))] + r.normal(0, 7, 2)) for u in r.uniform(.25, 1, max(2, int(k / 85)))]
        return aus, bl

    def blueten(pt, g, seed):
        r = np.random.default_rng(seed)
        f, kern = [], []
        for x, y in pt:
            w, k = r.uniform(0, 72), g * r.uniform(.72, 1.12)
            platt = r.uniform(.62, 1)
            f.append([rund(x + k * .55 * math.cos(math.radians(w + 72 * j)), y + k * .55 * platt * math.sin(math.radians(w + 72 * j)), k * .47, 20, platt) for j in range(5)])
            kern.append((x, y, k))
        return f, kern
    fern = [([(4100, 1300), (3700, 900), (3300, 760), (2900, 800)], 46, 3, 13, 300, .34, 5), ([(1500, 1500), (1720, 1000), (2060, 780), (2380, 760)], 44, 5, 12, 300, .30, 5.5), ([(4100, 700), (3700, 480), (3420, 330)], 34, 6, 8, 240, .26, 6)]
    for p, b, sd, n, l, a, w in fern:
        z, bl = ast(p, b, sd, n, l)
        s.ebene(formen(*z), "#8d8587", a, 760, 1380, w)
        s.ebene(formen(*[q for f in blueten(bl, 44, sd)[0] for q in f]), "#d98a96", a * 1.9, 760, 1380, w * .8)
    z, bl = ast([(2500, 1700), (2620, 1250), (2900, 960), (3200, 900), (3560, 640), (3700, 420)], 74, 12, 13, 330)
    s.ebene(formen(*z), "#6a5e62", .8, 820, 1500, 1.4)
    s.ebene(formen(*[q for f in blueten(bl, 52, 2)[0] for q in f]), "#d2566a", .9, 900, 1600, 1.0)
    z, bl = ast([(-160, 1420), (120, 1130), (420, 1010), (760, 760), (1180, 660), (1620, 420), (2060, 400), (2480, 560), (2760, 500)], 104, 8, 22, 360)
    s.ebene(formen(*z), "#2b2629", 1, 1000, 1500)
    bl = [q for q in bl if not (1360 < q[0] < 1700 and q[1] > 300) and not (240 < q[0] < 800 and 380 < q[1] < 900)] + [(2500, 520), (2560, 640), (2220, 470), (1080, 640), (1000, 760), (2700, 460), (1300, 560)]
    f, kern = blueten(bl, 62, 4)
    s.ebene(formen(*[q for g in f for q in g]), "#c42a45", 1, 1100, 1600)
    s.auf(formen(*[rund(x, y, k * .13, 14) for x, y, k in kern]), "#f6d59a")
    s.auf(linien(*[[(x, y), pol(k * .56, 40 * j + x, x, y)] for x, y, k in kern for j in range(9)], b=2.6) * .75, "#f6d59a")
    # Buschsänger, aufgeplustert, blickt zurück
    s.auf(formen(rohr(spline([(560, 760), (700, 850), (842, 968)], 20), [120, 62, 40])), "#565a35")
    s.auf(formen(spline([(300, 700), (330, 560), (420, 480), (530, 500), (610, 600), (640, 740), (580, 860), (460, 900), (350, 850)], 24, True)), "#7f8250")
    s.auf(formen(spline([(300, 700), (344, 640), (420, 700), (470, 800), (470, 896), (380, 870), (320, 800)], 24, True)) * .75, "#eee6cf")
    s.auf(formen(spline([(520, 610), (620, 690), (690, 830), (600, 800), (520, 720)], 24, True)), "#565a35")
    s.auf(formen([(322, 566), (246, 548), (330, 604)]), TUSCHE); s.auf(formen(rund(384, 566, 13)), TUSCHE)
    s.auf(linien(spline([(338, 540), (390, 526), (440, 540)]), b=9), "#eee6cf")
    s.auf(linien([(430, 890), (420, 1000)], [(490, 890), (496, 950)], b=10), TUSCHE)
    s.band(1530, ROT, "akayoroshi", 790)


def maerz(s):
    """Kirsche: Hügel aus Blüten, einer hinter dem anderen; der Vorhang löst sich nach unten auf"""
    def krone(x, y, b, h, seed, n=120, g=46):
        r = np.random.default_rng(seed)
        w, k = r.uniform(0, math.tau, n), np.sqrt(r.uniform(0, 1, n))
        return [rund(x + b * k_ * math.cos(a), y + h * k_ * math.sin(a) * (1 if math.sin(a) < 0 else .55), g * r.uniform(.6, 1.5), 22) for a, k_ in zip(w, k)]
    for reihe, f, a, w, u0, u1 in (([(300, 900, 420, 230, 1), (1000, 840, 460, 260, 2), (1750, 900, 420, 230, 3), (2450, 820, 460, 280, 4), (3150, 880, 460, 250, 5), (3800, 800, 420, 280, 6)], "#edc3cd", .62, 9, 760, 1180),
                                   ([(1180, 1010, 300, 190, 7), (2120, 960, 420, 260, 8), (3500, 940, 460, 290, 10)], "#e6a3b4", .74, 4, 860, 1330)):
        for x, y, br, h, sd in reihe:
            s.ebene(formen(*krone(x, y, br, h, sd), a=.55), f, a, u0, u1, w)
    s.ebene(formen(rohr(spline([(3480, 1500), (3510, 1200), (3480, 960)]), [46, 30, 16]), rohr(spline([(2120, 1500), (2090, 1240), (2130, 980)]), [42, 28, 14])), "#9a7a84", .55, 1050, 1420, 3)
    # Naher Baum: Stamm und Äste, Blüten in Wolken darüber
    st = spline([(2740, 1760), (2700, 1300), (2780, 980), (2700, 700), (2760, 420)], 40)
    aeste = [spline(p, 30) for p in ([(2760, 960), (2560, 740), (2280, 620), (1960, 600), (1720, 470)], [(2710, 760), (2940, 560), (3220, 480), (3520, 300)], [(2730, 620), (2540, 420), (2300, 330)], [(2760, 520), (2900, 330), (3060, 200)])]
    s.ebene(formen(rohr(st, [120, 92, 70, 52, 26]), *[rohr(c, [52, 34, 22, 8]) for c in aeste]), "#3a2b32", 1, 1050, 1580)
    r = np.random.default_rng(31)
    tupfen, hell = [], []
    for c in [st[90:]] + aeste:
        for _ in range(170):
            q = c[int(len(c) * r.uniform(.22, 1)) - 1] + r.normal(0, 1, 2) * [74, 58]
            if 1310 < q[0] < 1640:
                continue
            (hell if r.random() < .5 else tupfen).append(q)
    def bluete(q, g):
        w = r.uniform(0, 72)
        return [leg(np.concatenate([spline([(0, 0), (-.30, -.40), (-.34, -.86), (-.12, -1.02)], 5), [(0, -.88)], spline([(.12, -1.02), (.34, -.86), (.30, -.40), (0, 0)], 5)]), *q, g, w + 72 * j) for j in range(5)]
    s.auf(formen(*[p for q in tupfen for p in bluete(q, r.uniform(26, 40))]) * .95, "#e58ca4")
    s.auf(formen(*[p for q in hell for p in bluete(q, r.uniform(28, 44))]), "#fbe2e8")
    s.auf(formen(*[rund(*q, 6, 10) for q in hell]), "#cf4f74")
    s.auf(formen(*[leg(rund(0, 0, 13, 14, .6), r.uniform(980, B), r.uniform(700, 1420), 1, r.uniform(0, 180)) for _ in range(34)]) * .8, "#e58ca4")
    # Vorhang: ein einziges rotes Tuch mit weißen Kirschblüten
    oben = lambda x: 520 + 40 * np.sin(x / 976 * math.pi)
    tuch = formen(np.concatenate([[(x, oben(x)) for x in np.linspace(-20, 940, 40)], [(940, 1600), (-20, 1600)]]))
    falten = .84 + .16 * np.cos((X - 40) / 976 * math.tau * 4.0 + .9 * np.sin(Y / 300))
    s.auf(tuch * (1 - stufe(900, 1420, Y + wogen)), "#c8323a")
    s.auf(tuch * (1 - stufe(900, 1420, Y + wogen)) * (1 - falten) * 1.5, "#7d1626")
    s.auf(linien([(x, oben(x) - 6) for x in np.linspace(-20, 960, 50)], b=17), "#3a2b32")
    for x in (190, 460, 730):
        p = bluete((x, 800), 104)
        s.auf(formen(*p), WEISS)
        s.auf(formen(rund(x, 800, 17)), "#c8323a"); s.auf(linien(*[[(x, 800), pol(50, 36 * j + 18, x, 800)] for j in range(10)], b=4), "#c8323a")
    s.band(1476, ROT, "miyoshino", 790)


def april(s):
    """Glyzinie: Trauben hängen aus dem Weiß herab; der Kuckuck fliegt vor der Mondsichel vorbei"""
    def traube(x, y0, l, b, seed):
        r = np.random.default_rng(seed)
        aus = []
        n = int(l / 9)
        for i in range(n):
            u = i / n
            br = b * (1 - u) ** .8 * min(1, .35 + u * 7) + 5
            for _ in range(3):
                q = (x + r.uniform(-1, 1) * br + 12 * math.sin(u * 3 + seed), y0 + l * u + r.uniform(-8, 8))
                g = (27 * (1 - u) + 12) * r.uniform(.8, 1.2)
                aus.append(leg(spline([(0, -.5), (-.55, .1), (-.3, .8), (.3, .8), (.55, .1)], 5, True), *q, g, r.uniform(-50, 50) - (q[0] - x) / br * 30))
        return aus
    for x, y, l, b, sd, f, a, w in ((1120, -60, 760, 90, 1, "#b8aed6", .6, 5), (1700, -60, 900, 96, 2, "#b8aed6", .6, 5), (2160, -60, 700, 86, 3, "#b8aed6", .55, 6), (2900, -60, 980, 100, 4, "#b8aed6", .6, 5), (3420, -60, 760, 90, 5, "#b8aed6", .55, 6),
                                    (1830, -80, 700, 96, 6, "#8f7cc0", .85, 1.8), (2700, -80, 860, 104, 7, "#8f7cc0", .85, 1.8), (3680, -80, 1060, 110, 8, "#8f7cc0", .85, 1.8)):
        s.ebene(formen(*traube(x, y, l, b, sd), a=.62), f, a, 760, 1300, w)
    for x, l, b, sd in ((2380, 1300, 124, 9), (3150, 1160, 118, 10), (1120, 900, 96, 11)):
        t = traube(x, -80, l, b, sd)
        s.ebene(formen(*t, a=.75), "#5a4496", 1, 1000, 1600)
        s.ebene(formen(*t[::3]), "#a795d8", .85, 900, 1500)
        s.ebene(formen(*t[1::7]), "#ddd3f3", .9, 800, 1400)
    r = np.random.default_rng(5)
    s.auf(formen(*[leg(np.concatenate([bogen((0, 0), (0, 1), .16), bogen((0, 1), (0, 0), .16)]), x, r.uniform(-60, 30), r.uniform(150, 260), r.uniform(-70, 70)) for x in np.linspace(980, 3900, 46)]) * .92, "#50694f")
    # Mondsichel und Kuckuck
    mond = np.clip(300 - np.hypot(X - 470, Y - 560), 0, 1) * (1 - np.clip(278 - np.hypot(X - 540, Y - 500), 0, 1))
    s.auf(mond * (1 - .55 * stufe(560, 860, Y)), "#e08a5c")
    f = "#2a2c40"
    s.auf(formen(spline([(178, 640), (240, 596), (330, 610), (450, 640), (600, 700), (560, 740), (430, 744), (300, 716), (214, 674)], 20, True)), f)
    s.auf(formen(spline([(330, 620), (380, 480), (520, 330), (700, 268), (640, 400), (560, 540), (480, 660)], 20, True)), f)
    s.auf(formen(spline([(400, 690), (440, 800), (400, 930), (330, 1040), (310, 900), (310, 780), (330, 700)], 20, True)) * .88, f)
    s.auf(formen(*[rohr(spline([(560, 700), (700, 740 + d), (850, 780 + 2.2 * d)], 12), [40, 50, 36]) for d in (-14, 6, 28)]), f)
    s.auf(formen(*[rund(842, 770 + 2.2 * d, 10, 14) for d in (-14, 8, 30)]), "#eae7f1")
    s.auf(linien(*[[(300 + 34 * i, 716 + 3 * i), (306 + 34 * i, 688 + 3 * i)] for i in range(7)], b=8), "#eae7f1")
    s.auf(formen([(196, 622), (112, 640), (196, 662)]), "#e0a34e"); s.auf(formen(rund(240, 632, 9)), "#f4d58a")
    s.band(1476, ROT, y=770)


def mai(s):
    """Iris: Der Steg führt geradeaus ins Weiß, die Blüten stehen links und rechts davon im Wasser"""
    def iris(x, y, g, w=0):
        steht = [spline([(0, 0), (v * .10, -.34), (v * .40, -.62), (v * .34, -1.0), (v * .06, -.86), (-v * .06, -.40)], 10, True) for v in (-1, 1)] + [spline([(0, 0), (-.20, -.40), (-.14, -.92), (0, -1.12), (.14, -.92), (.20, -.40)], 10, True)]
        faellt = [spline([(0, -.02), (v * .36, -.16), (v * .82, .02), (v * 1.04, .46), (v * .92, .82), (v * .62, .62), (v * .34, .24)], 10, True) for v in (-1, 1)] + [spline([(0, -.04), (-.26, .26), (-.40, .74), (-.18, 1.10), (.16, 1.12), (.40, .74), (.26, .26)], 10, True)]
        strich = [rohr(spline(p, 8), [.05, .09, .01]) for p in ([(0, .10), (0, .34), (.01, .62)], [(-.26, .02), (-.54, .10), (-.76, .36)], [(.26, .02), (.54, .10), (.76, .36)])]
        return [[leg(p, x, y, g, w) for p in q] for q in (steht, faellt, strich)]

    def blaetter(x, y, h, seed, n=7):
        r = np.random.default_rng(seed)
        aus = []
        for i in range(n):
            nx, l = x + (i - n / 2) * h * .055, h * r.uniform(.62, 1.12)
            nei = (i - n / 2 + .5) * h * .05 + r.normal(0, h * .02)
            aus.append(rohr(spline([(nx, y), (nx + nei * .4, y - l * .55), (nx + nei * 1.5, y - l)], 20), [h * .040, h * .046, h * .034, h * .003]))
        return aus

    def stock(x, y, h, seed, bl, g, farben, deckt, u0, u1, weich):
        s.ebene(formen(*blaetter(x, y, h, seed), *[rohr(spline([(x + a * .3, y), (x + a * .7, y - (y - b) * .5), (x + a, b)], 16), [g * .10, g * .08]) for a, b in bl]), farben[0], deckt, u0, u1, weich)
        t = [iris(x + a, b, g, w) for (a, b), w in zip(bl, (4, -6, 8))]
        for j, f in ((0, farben[1]), (1, farben[2]), (2, farben[3])):
            s.ebene(formen(*[p for q in t for p in q[j]]), f, deckt, 1300, 1700, weich)
    fern, mitte, nah = ("#a3bbb2", "#b4badd", "#a5acd8", "#d9d3b4"), ("#6f978a", "#8089c9", "#6d78c0", "#dcc98a"), ("#2c5a4c", "#5059b4", "#363f98", "#f0c758")
    for x, y, h, sd, bl, g in ((1160, 1180, 420, 1, [(-30, 760), (60, 830)], 84), (1800, 1200, 440, 2, [(0, 760), (90, 850)], 86), (2300, 1160, 400, 3, [(-20, 770)], 80), (3100, 1200, 460, 4, [(-60, 740), (50, 810)], 88), (3560, 1160, 400, 5, [(30, 770)], 80)):
        stock(x, y, h, sd, bl, g, fern, .62, 860, 1150, 4.5)
    for x, y, h, sd, bl, g in ((1230, 1420, 620, 6, [(-20, 790)], 150), (2080, 1420, 640, 7, [(-70, 720), (90, 860)], 146), (3420, 1440, 660, 8, [(-60, 700), (110, 830)], 150)):
        stock(x, y, h, sd, bl, g, mitte, .84, 960, 1360, 1.6)
    # Steg
    flucht, breite = 560, lambda y: 40 + (y - 560) * .36
    def bretter(c):
        y, d = 640., 13.
        while y < 1640:
            m = lambda v: 430 + (v - 560) * .06
            pfad(c, [(m(y) - breite(y), y), (m(y) + breite(y), y), (m(y + d * .80) + breite(y + d * .80), y + d * .80), (m(y + d * .80) - breite(y + d * .80), y + d * .80)]); c.fill()
            y += d; d *= 1.13
    s.auf(maske(bretter) * stufe(640, 1240, Y) * .96, "#5b4a40")
    pf = [(v, y) for y in (760, 900, 1110, 1400) for v in (-1, 1)]
    for v, y in pf:
        k = (y - 560) / 840
        x = 430 + (y - 560) * .06 + v * (breite(y) + 16 * k)
        s.auf(formen([(x - 17 * k, y - 170 * k), (x + 17 * k, y - 170 * k), (x + 17 * k, y + 130 * k), (x - 17 * k, y + 130 * k)]) * stufe(600, 1240, np.float32(y)) * (1 - stufe(y + 40 * k, y + 130 * k, Y)), "#3f322b")
    stock(150, 1500, 560, 12, [(-10, 700)], 128, mitte, .9, 1000, 1420, 1.2)
    stock(880, 1620, 760, 9, [(-40, 640)], 170, nah, 1, 1120, 1560, 0)
    stock(2680, 1700, 980, 10, [(-150, 760), (70, 440)], 232, nah, 1, 1080, 1580, 0)
    stock(3780, 1700, 860, 11, [(-60, 600)], 214, nah, 1, 1080, 1580, 0)
    s.band(1530, ROT, y=770)


def juni(s):
    """Pfingstrose: weiche Schichten aus Blütenblättern, zwei Falter kommen aus dem Nebel"""
    def rose(x, y, g, seed, farben, deckt=1., weich=0., u0=1200, u1=1700):
        r = np.random.default_rng(seed)
        ringe = ((1.0, 9), (.86, 9), (.70, 8), (.54, 7), (.38, 6), (.24, 5))
        for i, (q, n) in enumerate(ringe):
            p = []
            for k in range(n):
                w = 360 * k / n + i * 23 + r.uniform(-8, 8)
                b, l = r.uniform(.40, .50), r.uniform(.92, 1.06)
                p.append(leg(spline([(0, 0), (-b * .7, -.42 * l), (-b, -.80 * l), (-b * .62, -1.0 * l), (-.10, -.93 * l), (.12, -1.02 * l), (b * .66, -.97 * l), (b, -.76 * l), (b * .66, -.40 * l)], 8, True) * [1, 1], x, y, g * q, w))
            m = formen(*p)
            if i and not weich:
                s.ebene(m, farben[0], .34 * deckt, u0, u1, g * .035)
            f = np.clip(i / 5, 0, 1)
            s.ebene(m, "#%02x%02x%02x" % tuple(int(255 * v) for v in rgb(farben[1]) * (1 - f) + rgb(farben[2]) * f), deckt, u0, u1, weich)
            s.ebene(linien(*[np.concatenate([t[18:52]]) for t in p], b=max(2., g * .008)), farben[3], .55 * deckt, u0, u1, weich)
        if not weich:
            s.auf(formen(*[rund(*pol(g * .10 * math.sqrt(k / 9), 137 * k, x, y), g * .022, 10) for k in range(16)]), "#f3cf6a")

    def laub(x, y, g, w):
        return [leg(spline([(0, 0), (-.20, -.35), (-.16, -.75), (0, -1.05), (.16, -.75), (.20, -.35)], 10, True), x, y, g * k, w + a) for a, k in ((0, 1), (-46, .80), (46, .80))]
    fern, mitte, nah = ("#e2b3b6", "#ecc6c8", "#e0a3aa", "#f3dcdb"), ("#c97a88", "#e6a4ae", "#cf6f82", "#f5d3d6"), ("#7d1836", "#dd6f86", "#a8234a", "#f7c9d0")
    for x, y, g in ((1130, 850, 150), (1800, 760, 170), (3560, 520, 170), (2060, 1130, 150)):
        rose(x, y, g, int(x), fern, .72, 5.5, 900, 1500)
    s.ebene(formen(*laub(3820, 620, 300, 60), *laub(1880, 960, 280, -40), *laub(3300, 420, 260, 20)), "#a9bcae", .6, 700, 1250, 5)
    s.ebene(formen(*laub(3480, 1150, 420, 100), *laub(2100, 1000, 420, -70), *laub(3300, 1300, 420, 150), *laub(1260, 1290, 330, 60)), "#5f8574", .86, 900, 1500, 1.4)
    rose(3560, 1020, 270, 5, mitte, .92, 1.3, 1080, 1620)
    s.ebene(formen(*laub(2260, 1090, 520, -110), *laub(2960, 1120, 520, 118), *laub(2500, 1260, 470, 176), *laub(2860, 420, 420, 40)), "#2f5a49", 1, 1000, 1560)
    rose(2640, 800, 470, 3, nah)
    rose(620, 1330, 330, 8, mitte, .95, .8, 1160, 1560)
    # Zwei Falter
    def falter(x, y, g, w, f, tupf, weich=0., deckt=1.):
        """Von der Seite: beide Flügelpaare hochgeklappt, eines etwas dahinter"""
        z = lambda p: leg(p, x, y, g, w)
        ober = [(0, 0), (-.30, -.52), (-.24, -1.02), (.16, -1.20), (.52, -.98), (.50, -.52), (.26, -.14)]
        unter = [(0, 0), (.30, -.22), (.70, -.26), (.86, .02), (.66, .34), (.44, .30), (.22, .16)]
        s.auf(nd.gaussian_filter(formen(leg(spline(ober, 12, True), *z([(.10, .02)])[0], g * .94, w + 24)), weich or .1) * .62 * deckt, f)
        m = formen(z(spline(ober, 12, True)), z(spline(unter, 12, True)))
        s.auf((nd.gaussian_filter(m, weich) if weich else m) * deckt, f)
        s.auf(formen(z(rund(.22, -.80, .13)), z(rund(.02, -.92, .08)), z(rund(.34, -.52, .08)), z(rund(.56, .02, .10))) * deckt, tupf)
        s.auf(formen(z(rohr(spline([(-.20, -.10), (0, .02), (.26, .16), (.46, .30)], 10), [.09, .11, .08, .03]))) * deckt, TUSCHE)
        s.auf(linien(z(spline([(-.20, -.10), (-.36, -.30), (-.56, -.36)], 10)), z(spline([(-.20, -.10), (-.42, -.18), (-.60, -.16)], 10)), b=g * .024) * deckt, TUSCHE)
    falter(690, 400, 210, 16, "#8a93b8", "#f3e9e6", 2.2, .74)
    falter(380, 700, 350, -8, "#2d3a72", "#f0c065")
    s.band(1476, BLAU, y=760)


def juli(s):
    """Buschklee: Ruten im Dunst; die Bache tritt heraus, die Frischlinge folgen"""
    def rute(p, seed, g, dichte=1.):
        r = np.random.default_rng(seed)
        c = spline(p, 40)
        laub, bl = [rohr(c, [g * .22, g * .16, g * .08])], []
        for i in range(int(len(c) * .30 * dichte)):
            q = c[int(len(c) * r.uniform(.22, .995))]
            k, w = g * r.uniform(.62, 1.05), r.uniform(0, 360)
            if r.random() < .52:
                m = pol(k * .7, w, *q)
                laub += [leg(spline([(0, 0), (-.34, -.45), (-.22, -.95), (.22, -.95), (.34, -.45)], 5, True), *m, k, w + a) for a in (-62, 0, 62)]
            else:
                m = np.array(pol(k * r.uniform(.5, 1.3), w, *q))
                bl += [rund(*(m + r.normal(0, k * .3, 2)), k * r.uniform(.20, .32), 12, .8) for _ in range(3)]
        return laub, bl
    ebenen = (([[(1000, 1500), (1060, 1000), (1360, 700), (1720, 860)], [(2300, 1500), (2200, 950), (1880, 640), (1560, 700)], [(3000, 1500), (3080, 900), (3400, 620), (3800, 800)], [(2700, 1500), (2620, 900), (2300, 560), (2000, 620)]], 34, "#a9b79c", "#d9a9c0", .62, 5, 820, 1260),
              ([[(1160, 1600), (1180, 1100), (1420, 640), (1800, 520), (2060, 700)], [(3260, 1600), (3180, 1100), (2900, 760), (2600, 820)], [(3300, 1600), (3420, 1000), (3720, 720), (4000, 860)]], 44, "#6f8a66", "#c8608f", .86, 1.6, 940, 1420),
              ([[(2380, 1750), (2440, 1100), (2700, 520), (3100, 300), (3520, 480), (3700, 760)], [(2340, 1750), (2300, 1150), (2160, 700), (2010, 560)], [(3560, 1750), (3600, 1300), (3780, 1040), (3980, 1010)]], 58, "#2f5238", "#b2246a", 1, 0, 1060, 1580))
    for reihe, g, f1, f2, a, w, u0, u1 in ebenen:
        t = [rute(p, 7 * i + int(g), g) for i, p in enumerate(reihe)]
        s.ebene(formen(*[q for l, _ in t for q in l]), f1, a, u0, u1, w)
        s.ebene(formen(*[q for _, b in t for q in b]), f2, a, u0, u1, w * .8)
    def schwein(x, y, g, f, deckt, weich=0., klein=False):
        z = lambda p: np.array(p, float) * g + [x, y]
        r = np.random.default_rng(4)
        rumpf = spline([(-.98, .20), (-.86, .02), (-.66, -.18), (-.46, -.34), (-.10, -.50), (.34, -.44), (.74, -.22), (.86, .10), (.72, .36), (.20, .42), (-.30, .40), (-.56, .30), (-.82, .32), (-.97, .30)], 14, True)
        beine = [rohr(spline(p, 10), [.20, .13, .075, .085]) for p in ([(-.42, .30), (-.50, .58), (-.60, .84)], [(-.20, .34), (-.16, .62), (-.12, .92)], [(.48, .30), (.58, .60), (.50, .90)], [(.66, .20), (.80, .54), (.86, .84)])]
        teil = [z(rumpf)] + [z(b) for b in beine] + [z([(-.62, -.16), (-.50, -.50), (-.38, -.24)]), z(rohr(spline([(.82, -.06), (.96, .06), (.94, .24)], 8), [.05, .035, .05]))]
        if not klein:
            c = spline([(-.62, -.20), (-.46, -.34), (-.10, -.50), (.34, -.44), (.74, -.22)], 60)
            for _ in range(330):
                q = c[r.integers(0, len(c))] + r.normal(0, .012, 2)
                k = r.uniform(.07, .17) * (1.25 if q[0] < .2 else .7)
                teil.append(z(rohr(np.array([q + [0, .05], q + [k * .35, -k * .55], q + [k * .95, -k * .95]]), [.016, .012, .001])))
        m = formen(*teil)
        hinten = 1 - .74 * stufe(x + g * .05, x + g * .95, X)
        s.ebene(m * hinten, f, deckt, y + g * .30, y + g * .98, weich)
        if klein:
            s.auf(linien(*[z(spline([(-.40, a - .02), (.10, a - .10), (.66, a + .04)], 10)) for a in (-.24, -.08, .08)], b=g * .055) * .8 * deckt * hinten, "#ecd9b4")
        else:
            s.auf(formen(z(rohr(spline([(-.76, .26), (-.84, .16), (-.82, .04)], 8), [.055, .04, .004]))), "#f7f1df")
            s.auf(formen(z(rund(-.99, .25, .055, 20, 1.3))), "#6d5a50")
        s.auf(formen(z(rund(-.62, -.02, .026 if not klein else .035))), "#ecebdb" if not klein else TUSCHE)
    schwein(1040, 1010, 130, "#8a7a68", .62, 1.6, True)
    schwein(500, 830, 410, "#352a26", 1)
    schwein(690, 1300, 150, "#7a5a42", .95, 0, True)
    s.band(1530, ROT, y=770)


def august(s):
    """Mond über Hügeln, die nach hinten immer blasser werden; die Gänse ziehen in einer Reihe"""
    d = np.hypot(X - 488, Y - 560)
    s.auf(np.exp(-(np.maximum(d - 300, 0) / 330) ** 1.2) * .62, "#fdf6dc")
    s.auf(np.clip(318 - d, 0, 1), "#fffbea")
    s.auf(nd.gaussian_filter((np.sin(X / 61 + 1.3 * np.sin(Y / 83)) * np.sin(Y / 71 + X / 190) > .45).astype(np.float32), 22) * np.clip(318 - d, 0, 1) * .20, "#d9c793")
    def huegel(p, f, deckt, tief, weich):
        """Rücken durch die Punkte p, darunter verblasst er wieder"""
        c = spline(p, 60)
        k = np.interp(np.arange(B), c[:, 0], c[:, 1]).astype(np.float32)
        s.auf(stufe(-weich, weich, Y - k) * (1 - .94 * stufe(0, tief, Y - k)) * deckt, f)
        return lambda x: np.interp(x, c[:, 0], c[:, 1])
    huegel([(-60, 1010), (600, 930), (1300, 980), (2000, 840), (2700, 930), (3300, 800), (3980, 890)], "#93a1b8", .62, 330, 5)
    huegel([(-60, 1180), (500, 1120), (1100, 1060), (1800, 1130), (2500, 1010), (3200, 1090), (3980, 980)], "#6d7f9c", .78, 320, 3)
    r = np.random.default_rng(6)
    def halm(x, y, l, neig, g):
        """Pampasgras: feine Rispe, vom Wind nach rechts gelegt"""
        c = spline([(x, y), (x + neig * .10, y - l * .5), (x + neig * .42, y - l * .86), (x + neig, y - l)], 24)
        aus = [rohr(c, [g * .10, g * .08, g * .05, g * .02])]
        for i in range(30):
            u = i / 30
            q = c[int((len(c) - 1) * (.66 + .34 * u))]
            k = g * (1.5 - .8 * u) * r.uniform(.8, 1.15)
            for v in (-1, 1):
                aus.append(rohr(spline([q, q + [k * .45, -k * (.28 if v < 0 else -.02)], q + [k * 1.05, k * (.02 if v < 0 else .42)]], 6), [g * .025, g * .075, g * .008]))
        return aus
    grund = huegel([(-60, 1400), (500, 1330), (1200, 1290), (1900, 1360), (2700, 1180), (3300, 1230), (3980, 1130)], "#3c4a66", .96, 420, 1.2)
    halme = lambda st, g: [p for x, l, n in st for p in halm(x, grund(x) + 26, l, n, g)]
    s.ebene(formen(*halme([(2120, 420, 150), (2260, 560, 190), (2980, 520, 170), (3120, 400, 150), (3800, 520, 170)], 66)), "#74839f", .85, 1500, 1700, 1.6)
    s.ebene(formen(*halme([(2400, 780, 260), (2520, 560, 210), (2630, 900, 290), (2790, 640, 220), (3330, 880, 290), (3440, 620, 210), (3570, 780, 260), (3690, 480, 190), (1090, 250, 90), (1180, 330, 110), (60, 230, 80)], 104)), "#f2eede", .97, 1500, 1700)
    # Gänse, die vorderste am größten
    def gans(x, y, g, w, auf):
        z = lambda p: leg(p, x, y, g, w)
        rumpf = z(rohr(spline([(-1.0, -.10), (-.66, -.06), (-.30, .02), (.20, .04), (.62, .02)], 10), [.10, .10, .30, .34, .05]))
        a = z(spline([(-.22, -.02), (-.10, -.44 * auf), (.24, -.96 * auf), (.70, -1.16 * auf), (.50, -.62 * auf), (.34, -.04)], 12, True))
        b = z(spline([(-.24, 0), (-.34, -.40 * auf), (-.26, -.84 * auf), (.02, -1.10 * auf), (.02, -.50 * auf), (.06, 0)], 12, True))
        return [rumpf, a, b]
    s.auf(formen(*[p for q in ((1240, 640, 178, 6, 1), (1500, 480, 142, 4, -.62), (1690, 372, 112, 6, .9), (1836, 296, 88, 4, 1), (1950, 240, 68, 4, -.6), (2040, 200, 54, 4, .9)) for p in gans(*q)]), "#2b3650")


def september(s):
    """Chrysantheme: gefüllte Bälle, die Blätter nach innen gebogen; die Schale treibt vorbei"""
    def kiku(x, y, g, farben, deckt=1., weich=0., u0=1200, u1=1700, seed=1):
        r = np.random.default_rng(seed)
        for i in range(8):
            q, n = 1 - .115 * i, max(6, int(26 - 2.6 * i))
            bl = [leg(spline([(0, -.18), (-.075, -.50), (-.095, -.86), (0, -1.0), (.085, -.90), (.080, -.50)], 6, True), x, y - i * g * .012, g * q * r.uniform(.94, 1.05), 360 * k / n + i * 9 + r.uniform(-3, 3)) for k in range(n)]
            m = formen(*bl)
            if i and not weich:
                s.ebene(m, farben[0], .42 * deckt, u0, u1, g * .03)
            f = i / 7
            s.ebene(m, "#%02x%02x%02x" % tuple(int(255 * v) for v in rgb(farben[1]) * (1 - f) + rgb(farben[2]) * f), deckt, u0, u1, weich)
            if not weich or weich < 2:
                s.ebene(linien(*[np.concatenate([b, b[:1]]) for b in bl], b=max(1.6, g * .010)), farben[0], .50 * deckt, u0, u1, weich)
        s.ebene(formen(rund(x, y - g * .09, g * .15)), farben[0], .75 * deckt, u0, u1, weich)

    def blatt(x, y, g, w):
        h = [(0, 0), (-.16, -.16), (-.44, -.18), (-.36, -.40), (-.48, -.62), (-.24, -.66), (-.20, -.90), (0, -1.0)]
        return leg(np.concatenate([spline(h, 7), spline([(-a, b) for a, b in h[::-1]], 7)]), x, y, g, w)
    fern, mitte, weiss, gold = ("#dcc58a", "#efdfae", "#e6cd86"), ("#c08a34", "#f0cd72", "#dfa63c"), ("#b9a47a", "#fffdf4", "#f6e3a8"), ("#a85f12", "#f3bb3c", "#dd8a1e")
    stiele = lambda *p: [rohr(spline(q, 14), [b, b * .8, b * .6]) for q, b in p]
    for x, y, g in ((1140, 780, 130), (1760, 640, 140), (3130, 560, 140), (3800, 640, 150), (2060, 1000, 120)):
        s.ebene(formen(*stiele(([(x + 20, 1500), (x - 10, 1150), (x, y)], 13)), blatt(x, y + 260, 150, 110), blatt(x, y + 330, 150, -110)), "#aeb99a", .6, 800, 1250, 5)
        kiku(x, y, g, fern, .74, 5, 1000, 1500, int(x))
    s.ebene(formen(*stiele(([(3480, 1700), (3420, 1300), (3480, 900)], 22), ([(1960, 1700), (2020, 1200), (1990, 760)], 20)), blatt(3440, 1290, 260, 100), blatt(3450, 1180, 250, -96), blatt(2010, 1130, 250, 104), blatt(2010, 1230, 240, -100)), "#7c9270", .88, 980, 1480, 1.5)
    kiku(1990, 700, 206, mitte, .92, 1.4, 1100, 1600, 2); kiku(3500, 820, 250, mitte, .94, 1.2, 1100, 1600, 3)
    s.ebene(formen(*stiele(([(2700, 1750), (2640, 1300), (2560, 820)], 30), ([(2720, 1750), (2860, 1300), (3020, 1000)], 26)), blatt(2630, 1240, 340, 104), blatt(2620, 1180, 330, -92), blatt(2830, 1370, 320, 96), blatt(2700, 1420, 300, -120)), "#3d5a3c", 1, 1040, 1580)
    kiku(3010, 1040, 232, gold, seed=4); kiku(2520, 620, 380, weiss, seed=5)
    # Flache Schale, von oben gesehen; ihre Ringe im Wasser
    for i in range(1, 4):
        s.auf(nd.gaussian_filter(linien(np.concatenate([rund(480, 960 + 14 * i, 350 + 74 * i, 90, .34)] * 1), b=7 - i), 1.6) * (.55 - .13 * i), "#a9a07c")
    s.auf(nd.gaussian_filter(formen(rund(480, 1010, 350, 90, .36)), 26) * .42, "#8a7a4e")
    s.auf(formen(rund(480, 900, 384, 120, .40), spline([(110, 930), (230, 1050), (480, 1092), (730, 1050), (850, 930)], 20)), "#8d1f18")
    s.auf(formen(rund(480, 890, 384, 120, .40)), "#d23a2b"); s.auf(formen(rund(480, 896, 346, 120, .37)), "#a82a20")
    s.auf(formen(rund(480, 916, 306, 120, .34)), "#f8ecc6")
    s.auf(formen(*[np.array([[1, 0], [0, .46]]).dot(leg(spline([(0, -.18), (-.085, -.50), (-.10, -.86), (0, -1.0), (.10, -.86), (.085, -.50)], 6, True), 0, 0, 150 * q, 360 * k / n + 11 * j).T).T + [500, 905 - 9 * j] for j, (q, n) in enumerate(((1, 18),))for k in range(n)]), "#dd8a1e")
    s.auf(formen(*[np.array([[1, 0], [0, .46]]).dot(leg(spline([(0, -.18), (-.085, -.50), (-.10, -.86), (0, -1.0), (.10, -.86), (.085, -.50)], 6, True), 0, 0, 112, 360 * k / 15 + 9).T).T + [500, 895] for k in range(15)]), "#f3bb3c")
    s.auf(formen(rund(500, 890, 30, 30, .6)), "#a85f12")
    # Blütenblätter fallen in die Schale
    s.auf(formen(*[leg(spline([(0, -.5), (-.16, 0), (0, .5), (.16, 0)], 8, True), x, y, 74, w) for x, y, w in ((300, 330, 40), (560, 220, 110), (690, 520, 20), (420, 610, 75), (180, 620, 130))]) * .92, "#e8a62e")
    s.band(1476, BLAU, y=740)


def oktober(s):
    """Ahorn: Wald in Rot, der verblasst; der Hirsch ruft vom Hügel"""
    def laub(x, y, g, w, aus=None):
        t = np.linspace(-math.pi, math.pi, 127)
        r = np.full(127, .20)
        for a, l, b in ((0, 1, .17), (46, .92, .17), (-46, .92, .17), (92, .74, .16), (-92, .74, .16), (138, .46, .16), (-138, .46, .16)):
            r = np.maximum(r, .20 + (l - .20) * np.clip(1 - np.abs(t - math.radians(a)) / (b * 1.75), 0, 1) ** 1.35)
        return leg(np.stack([r * np.sin(t), -r * np.cos(t)], 1), x, y, g, w)
    def wolke(x, y, b, h, n, g, seed):
        r = np.random.default_rng(seed)
        w, k = r.uniform(0, math.tau, n), np.sqrt(r.uniform(0, 1, n))
        return [laub(x + b * q * math.cos(a), y + h * q * math.sin(a), g * r.uniform(.7, 1.2), r.uniform(0, 360)) for a, q in zip(w, k)]
    for x, y, b, h, sd in ((1100, 760, 240, 170, 1), (1760, 700, 300, 200, 2), (2300, 820, 260, 170, 3), (3000, 760, 320, 210, 4), (3700, 720, 300, 220, 5)):
        s.ebene(formen(rohr(spline([(x + 20, 1500), (x - 14, 1150), (x, y)], 16), [26, 20, 10])), "#b79a8e", .5, 900, 1240, 5)
        s.ebene(formen(*wolke(x, y, b, h, 150, 46, sd), a=.6), "#e2a27f", .66, 840, 1200, 6)
    for x, y, b, h, sd in ((2060, 720, 280, 230, 6), (3420, 860, 330, 260, 7)):
        s.ebene(formen(rohr(spline([(x + 40, 1600), (x - 20, 1200), (x, y)], 16), [40, 30, 14]), rohr(spline([(x - 14, 1100), (x - 110, 930), (x - 170, 800)], 12), [20, 14, 6])), "#7d5a50", .84, 1060, 1460, 1.8)
        s.ebene(formen(*wolke(x, y, b, h, 170, 60, sd), a=.8), "#d9713f", .86, 960, 1360, 1.7)
    # Naher Zweig von rechts oben
    r = np.random.default_rng(17)
    aeste = [spline(p, 24) for p in ([(4000, 120), (3600, 190), (3200, 180), (2800, 300), (2420, 330)], [(3300, 180), (3120, 380), (2900, 520), (2760, 700)], [(3700, 170), (3600, 360), (3420, 470)], [(2860, 280), (2640, 460), (2500, 640)])]
    s.auf(formen(*[rohr(c, b) for c, b in zip(aeste, ([46, 36, 26, 16, 5], [20, 15, 10, 4], [18, 12, 4], [14, 10, 4]))]), "#3a2521")
    nah = [(c[int((len(c) - 1) * r.uniform(.14, 1))] + r.normal(0, 56, 2), r.uniform(74, 124), 180 + r.normal(0, 46)) for c, n in zip(aeste, (30, 15, 10, 11)) for _ in range(n)]
    for f, j in (("#a32419", 0), ("#d43c22", 1), ("#e8692c", 2)):
        s.auf(formen(*[laub(*q, g, w) for q, g, w in nah[j::3]]), f)
    s.auf(formen(*[laub(r.uniform(960, B), r.uniform(880, 1420), r.uniform(34, 58), r.uniform(0, 360)) for _ in range(13)]) * .9, "#d43c22")
    # Hügel und Hirsch
    k = 1150 + 190 * stufe(500, 1500, X) + 60 * stufe(300, -200, X)
    s.auf(stufe(-3, 3, Y - k) * (1 - stufe(0, 300, Y - k)) * (1 - stufe(1100, 1560, X)) * .85, "#8a6a58")
    z = lambda p: np.array(p, float) * [1.0, 1.0] + [44, 0]
    f = "#3b2620"
    beine = [([(420, 860), (400, 990), (414, 1070), (396, 1180)], [96, 42, 30, 26]), ([(500, 860), (506, 1000), (496, 1080), (512, 1190)], [90, 40, 28, 26]), ([(700, 830), (742, 960), (716, 1050), (742, 1186)], [130, 60, 34, 26]), ([(770, 810), (820, 950), (806, 1040), (840, 1170)], [110, 54, 32, 24])]
    s.auf(formen(*[z(rohr(spline(p, 12), b)) for p, b in beine]) * (1 - stufe(1080, 1200, Y)), f)
    s.auf(formen(z(spline([(330, 700), (450, 668), (640, 700), (800, 690), (850, 770), (800, 880), (660, 900), (470, 930), (360, 860)], 16, True)),
                 z(rohr(spline([(450, 830), (380, 700), (318, 570), (280, 500)], 20), [230, 170, 104, 76])), z(rohr(spline([(306, 500), (236, 452), (160, 404)], 12), [96, 68, 34])),
                 z(rohr(spline([(286, 536), (240, 510), (196, 486)], 8), [40, 26, 14])), z(leg(np.concatenate([bogen((0, 0), (0, -1), .22), bogen((0, -1), (0, 0), .22)]), 330, 486, 110, 74)), z(leg(np.concatenate([bogen((0, 0), (0, -1), .25), bogen((0, -1), (0, 0), .25)]), 842, 724, 84, 140))), f)
    for d, a in ((0, 1.), (34, .72)):
        g = lambda p, b: z(rohr(spline(p, 16) + [d, -d * .5], b))
        s.auf(formen(g([(300, 462), (400, 420), (500, 330), (540, 210), (512, 90)], [30, 27, 24, 18, 5]), g([(356, 444), (366, 370), (330, 290)], [20, 17, 4]), g([(470, 366), (440, 270), (396, 200)], [20, 16, 4]), g([(536, 240), (600, 190), (640, 110)], [18, 14, 4])) * a, f)
    s.auf(formen(z(rund(262, 462, 9))), "#f1e4d6")
    s.auf(formen(*[z(rund(x, y, q)) for x, y, q in ((520, 730, 13), (590, 760, 11), (650, 736, 13), (710, 766, 11), (560, 800, 11), (640, 806, 12), (760, 740, 11))]) * .8, "#d9b79a")
    s.band(1530, BLAU, y=770)


def november(s):
    """Regen: Weidenruten im Wind, der Dichter geht davon; weit rechts zuckt ein Blitz in der Wolke"""
    # Wolke
    r = np.random.default_rng(12)
    w = formen(*[rund(r.uniform(2900, 4000), r.uniform(-120, 330) - 150 * (x < 4), r.uniform(150, 290), 40) for x in range(26)], a=.5)
    s.auf(nd.gaussian_filter(w, 46) * .92, "#4a5669")
    d = np.hypot((X - 3500) / 1.25, Y - 420)
    s.auf(np.exp(-(d / 300) ** 2) * .85, "#f6ecc0")
    blitz = [(3470, 150), (3560, 330), (3440, 480), (3580, 690), (3480, 860), (3590, 1090), (3540, 1250)]
    zweig = [[(3560, 330), (3680, 430), (3700, 560), (3800, 660)], [(3580, 690), (3700, 800), (3690, 920)], [(3440, 480), (3330, 560), (3320, 660)]]
    alle = [rohr(np.array(blitz, float), [26, 34, 32, 30, 26, 18, 2])] + [rohr(np.array(q, float), [18, 14, 8, 1]) for q in zweig]
    s.auf(nd.gaussian_filter(formen(*alle), 22) * 1.0, "#e9b93c"); s.auf(formen(*alle), "#fff6cf")
    # Weide
    def rute(x, l, wind, g, seed):
        q = np.random.default_rng(seed)
        c = spline([(x, -30), (x + wind * .06, l * .35), (x - wind * .30, l * .72), (x - wind, l)], 24)
        aus = [rohr(c, [g * .10, g * .07, g * .02])]
        for i in range(int(l / (g * .42))):
            u = q.uniform(.05, 1)
            p, v = c[int((len(c) - 1) * u)], q.choice((-1, 1))
            aus.append(leg(np.concatenate([bogen((0, 0), (0, 1), .09), bogen((0, 1), (0, 0), .09)]), *p, g * q.uniform(.7, 1.1), wind / l * 60 + v * q.uniform(8, 34)))
        return aus
    for xs, l, g, f, a, we, u0, u1 in (((1120, 1330, 1580, 1760, 2100, 2330, 2760, 2950, 3180), 900, 88, "#9fb1ad", .7, 5, 500, 1000), ((1660, 1900, 2210, 2700, 3010), 1050, 116, "#64857b", .88, 1.6, 700, 1200), ((1830, 2060, 2300, 2620, 2800), 1240, 146, "#27493f", 1, 0, 900, 1400)):
        s.ebene(formen(*[p for i, x in enumerate(xs) for p in rute(x, l * r.uniform(.72, 1.08), 210, g, i + int(g))]), f, a, u0, u1, we)
    # Schwalben
    def schwalbe(x, y, g, w):
        z = lambda p: leg(p, x, y, g, w)
        koerper = z(rohr(spline([(-.56, 0), (-.40, 0), (-.05, .02), (.34, .02)], 14), [.02, .20, .24, .06]))
        fluegel = [z(spline([(-.26, v * .04), (-.20, v * .42), (.10, v * .86), (.66, v * 1.18), (.34, v * .66), (.12, v * .30), (.06, v * .06)], 14, True)) for v in (-1, 1)]
        gabel = [z(rohr(spline([(.26, .02), (.62, v * .06 + .02), (1.02, v * .28)], 10), [.09, .07, .006])) for v in (-1, 1)]
        return [koerper, *fluegel, *gabel]
    s.auf(nd.gaussian_filter(formen(*schwalbe(1240, 1060, 190, 24)), 2.4) * .55, "#4a5a78")
    s.auf(formen(*schwalbe(1430, 620, 400, 34)), "#1d2746")
    s.auf(formen(leg(rund(-.36, .02, .066, 24, .9), 1430, 620, 400, 34)), "#c8402e")
    s.auf(formen(leg(spline([(-.16, .02), (.02, .09), (.24, .03), (.02, -.05)], 10, True), 1430, 620, 400, 34)), "#e9ecec")
    # Dichter von hinten, unter dem großen Schirm
    z = lambda p: np.array(p, float) + [10, 40]
    f = "#28344e"
    spiegel = lambda m: np.concatenate([np.zeros((2 * 1250 - H, B), np.float32), m[::-1][:H - (2 * 1250 - H)]])[:H] if 2 * 1250 >= H else m
    mantel = [z(spline([(400, 640), (330, 800), (300, 1000), (280, 1160), (420, 1180), (560, 1176), (680, 1150), (650, 960), (610, 780), (560, 640)], 16, True)), z(spline([(580, 700), (690, 800), (760, 900), (700, 980), (620, 930), (560, 800)], 12, True))]
    fuss = [z(rohr([(400, 1150), (392, 1206)], [40, 34])), z(rohr([(560, 1150), (580, 1196)], [40, 34]))]
    dach = z(spline([(60, 640), (150, 480), (320, 360), (470, 318), (640, 330), (800, 420), (900, 590)], 24))
    dach = np.concatenate([dach, z(spline([(900, 590), (700, 660), (480, 690), (260, 690), (60, 640)], 24))])
    alles = formen(*mantel, *fuss)
    s.auf(nd.gaussian_filter(spiegel(np.maximum(alles, formen(dach))), (14, 3)) * (1 - stufe(1250, 1480, Y)) * stufe(1238, 1262, Y) * .34, f)
    s.auf(alles, f)
    s.auf(formen(z(spline([(420, 830), (400, 1000), (470, 1010), (540, 1000), (530, 830)], 12, True))) * .55, "#50618a")
    s.auf(formen(dach), "#c23a2b")
    s.auf(linien(*[z(spline([(474, 316), (474 + (x - 474) * .62, 430 + abs(x - 474) * .10), (x, yy)], 12)) for x, yy in ((60, 640), (180, 676), (320, 690), (470, 692), (620, 676), (770, 640), (900, 590))], b=6) * .7, "#7d1c14")
    s.auf(formen(z(rohr([(470, 326), (462, 270)], [24, 16]))), "#3a2521")
    # Regen, fein und schräg
    q = np.random.default_rng(2)
    tropf = [np.array([(x, y), (x - l * .17, y + l)]) for x, y, l in zip(q.uniform(-50, B + 300, 250), q.uniform(-200, 1500, 250), q.uniform(110, 330, 250))]
    s.auf(linien(*tropf, b=3.4) * .62 * (1 - .5 * stufe(1200, 1600, Y)), "#f7fafa")
    s.band(2440, ROT, y=760)


def dezember(s):
    """Paulownie: große Blätter und aufrechte Rispen im Dunst; der Phönix gleitet mit langem Schweif darüber"""
    def glocke(x, y, g, w):
        return leg(np.concatenate([spline([(-.10, 0), (-.24, .30), (-.28, .72), (-.46, 1.0)], 6), spline([(-.46, 1.0), (-.22, .94), (0, 1.08), (.22, .94), (.46, 1.0)], 5), spline([(.46, 1.0), (.28, .72), (.24, .30), (.10, 0)], 6)]), x, y, g, w)
    def rispe(x, y, h, seed, nei=0.):
        r = np.random.default_rng(seed)
        c = spline([(x, y), (x + nei * .3, y - h * .5), (x + nei, y - h)], 24)
        stiel, bl = [rohr(c, [h * .026, h * .018, h * .006])], []
        for i in range(8):
            u = i / 8
            q, g = c[int((len(c) - 1) * (.20 + .74 * u))], h * (.24 - .15 * u)
            for v in (-1, 1):
                e = q + [v * g * .34, -g * .10]
                stiel.append(rohr(np.array([q, e]), [h * .010, h * .010]))
                bl.append(glocke(*e, g, -v * r.uniform(28, 58)))
            bl.append(glocke(*q, g * .92, r.uniform(-14, 14)))
        return stiel, bl
    def blatt(x, y, g, w):
        h = [(0, 0), (-.26, .12), (-.54, -.02), (-.66, -.34), (-.74, -.66), (-.46, -.64), (-.30, -.82), (-.14, -1.08), (0, -1.36)]
        return leg(np.concatenate([spline(h, 7), spline([(-a, b) for a, b in h[::-1]], 7)]), x, y, g, w)
    adern = lambda x, y, g, w: [leg(p, x, y, g, w) for p in ([(0, 0), (0, -1.2)], [(0, -.06), (-.60, -.54)], [(0, -.06), (.60, -.54)], [(0, -.46), (-.24, -.78)], [(0, -.46), (.24, -.78)])]
    def zweig(x, y, h, blaetter, f1, f2, f3, deckt, weich, u0, u1, seed):
        t = [rispe(x + a * h, y, h * k, seed + i, a * h * .5) for i, (a, k) in enumerate(((0, 1), (-.30, .74), (.30, .74)))]
        s.ebene(formen(*[p for q, _ in t for p in q]), f1, deckt, u0, u1, weich)
        s.ebene(formen(*[p for _, b in t for p in b]), f2, deckt, u0, u1, weich)
        s.ebene(formen(*[p for _, b in t for p in b[2::3]]), f3, deckt * .9, u0, u1, weich)
        for a, b, g, w in blaetter:
            q = (x + a * h, y + b * h, g * h, w)
            if weich < 1:
                s.ebene(formen(blatt(*q)), "#16302a", .42, u0, u1, 16)
            s.ebene(formen(blatt(*q)), f1, deckt, u0, u1, weich)
            s.ebene(linien(*adern(*q), b=max(3, h * .007)), PAPIER[12], deckt * .55, u0, u1, weich)
    drei = [(0, -.02, .44, -112), (0, -.02, .44, 112), (0, 0, .46, 180)]
    for x, y, h, sd in ((1180, 960, 380, 1), (1960, 900, 400, 2), (3160, 860, 400, 3), (3860, 960, 380, 4)):
        zweig(x, y, h, drei, "#a9b8ad", "#c3b3d6", "#d5c9e2", .62, 5.5, 960, 1300, sd)
    zweig(1640, 1130, 520, drei, "#6c8a7c", "#9a80c0", "#bda9d8", .88, 1.7, 1080, 1480, 5)
    zweig(3480, 1010, 600, drei, "#5d7f70", "#8b6fb6", "#b49cd4", .92, 1.3, 1080, 1500, 6)
    zweig(2540, 1010, 760, [(0, -.02, .50, -108), (0, -.02, .50, 108), (0, .02, .50, 180)], "#24483c", "#5e3d98", "#9a7fd0", 1, 0, 1180, 1600, 7)
    # Phönix
    rot, gold, tief = "#c8392b", "#dfa032", "#7a1d1c"
    schweif = [([(520, 640), (800, 760), (1080, 700), (1330, 480), (1620, 420), (1900, 520)], 40, gold), ([(520, 620), (800, 680), (1060, 560), (1280, 330), (1560, 230), (1820, 270)], 40, rot), ([(520, 660), (780, 840), (1060, 860), (1320, 700), (1500, 640)], 34, tief)]
    for p, b, f in schweif:
        c = spline(p, 40)
        no = senkrecht(c)
        m = [rohr(c, [b * .5, b * .34, b * .26, b * .20, b * .12])]
        for i in range(14, len(c), 5):
            u = i / len(c)
            for v in (-1, 1):
                t = c[min(i + 1, len(c) - 1)] - c[i - 1]; t = t / np.linalg.norm(t)
                k = b * (1.0 + 1.0 * math.sin(math.pi * min(1, u * 1.02)))
                m.append(rohr(np.array([c[i], c[i] + t * k * .6 + no[i] * v * k * .46, c[i] + t * k * 1.3 + no[i] * v * k * .62]), [b * .16, b * .12, 1]))
        s.auf(formen(*m) * (1 - .72 * stufe(1000, 1850, X)), f)
    z = lambda p: np.array(p, float)
    def schwinge(wurzel, spitzen, f, g):
        s.auf(formen(*[rohr(spline([wurzel, ((wurzel[0] + x) / 2 - 40, (wurzel[1] + y) / 2 - 10), (x, y)], 14), [34, 62, 46, 5]) for x, y in spitzen]), f)
        s.auf(formen(*[rohr(spline([wurzel, ((wurzel[0] + x) / 2 - 40, (wurzel[1] + y) / 2 - 10), (wurzel[0] * .26 + x * .74 - 14, wurzel[1] * .26 + y * .74)], 14), [26, 40, 3]) for x, y in spitzen]), g)
    schwinge((420, 560), [(760, 110), (680, 90), (590, 100), (500, 130), (836, 170), (880, 250), (890, 340)], tief, gold)
    schwinge((400, 610), [(330, 1080), (420, 1090), (510, 1060), (590, 1010), (650, 940), (250, 1040)], tief, gold)
    s.auf(formen(rohr(spline([(560, 640), (440, 590), (320, 560), (230, 500), (170, 440)], 30), [30, 150, 118, 66, 58])), rot)
    s.auf(formen(rund(176, 436, 40)), rot); s.auf(formen(z([(160, 402), (66, 446), (160, 466)])), gold)
    s.auf(formen(*[rohr(spline(p, 10), [12, 9, 3]) for p in ([(190, 410), (250, 350), (330, 340)], [(186, 404), (226, 320), (300, 290)], [(180, 400), (196, 300), (250, 240)])], rund(334, 340, 15), rund(304, 288, 15), rund(254, 236, 15)), gold)
    s.auf(formen(rund(166, 430, 8)), "#fdf6e6")
    s.auf(linien(*[bogen((300 + 46 * i, 528 + 12 * i), (292 + 46 * i, 604 + 10 * i), 18) for i in range(5)], b=8), gold)


MONATE = [januar, februar, maerz, april, mai, juni, juli, august, september, oktober, november, dezember]


@lru_cache(1)
def monat(m):
    s = Nebel(m)
    MONATE[m - 1](s)
    return s


def male(k):
    m = teile(k)[0]
    return monat(m).bild(REIHE[m].index(k[3:]))


QUELLEN = """Kartendesign „Nebel“: 48 WebP-Dateien (dazu klein/), je vier Karten ergeben ein Bild im Nebel

Urheber:  Stephan Hübsch, für diese App gezeichnet, nach der Idee des Stellschirms „Kiefernwald“ von Hasegawa Tōhaku (gemeinfrei)
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/nebel.py
"""

if __name__ == "__main__":
    los("nebel", male, QUELLEN)
