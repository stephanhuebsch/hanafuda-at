"""Tatebanko, Entwurf 3 „Laterne“: In Edo hießen diese Bühnen kirikumi-dōrō, zusammengesetzte Laternen. Hier geht
die erste Sonne des Jahres auf, und sie ist die Lampe: Das Papier davor leuchtet durch, jede Lage darüber macht es dunkler. Vorn ein Gitter aus Holzstäben
(kumiko) im Hanfblattmuster, unten Wasser, in dem sich alles spiegelt."""
from bogen import *

TIEFE, BREIT, UNTEN, STEIL = 1.20, .452, .768, .17
boden = lambda d: H / 2 + (UNTEN - STEIL * d / TIEFE) * W / weit(d)
wand = lambda d: BREIT * W / weit(d)


def fasern(b, seed, st=1.):
    """Japanpapier: lange Fasern, wolkig"""
    z = b.feld()
    r = np.random.default_rng(seed)
    f = cairo.ImageSurface(cairo.FORMAT_A8, b.w, b.h)
    c = cairo.Context(f)
    for _ in range(int(b.w * b.h / 9000)):
        x, y, w, l = r.uniform(0, b.w), r.uniform(0, b.h), r.uniform(0, math.pi), r.uniform(25, 90) * b.k
        c.move_to(x, y)
        c.curve_to(x + math.cos(w) * l * .3, y + math.sin(w) * l * .3, x + math.cos(w + .5) * l * .6, y + math.sin(w + .5) * l * .6, x + math.cos(w + r.uniform(-.6, .9)) * l, y + math.sin(w + r.uniform(-.6, .9)) * l)
        c.set_line_width(r.uniform(.5, 1.6) * b.k)
        c.set_source_rgba(0, 0, 0, r.uniform(.2, .7))
        c.stroke()
    f.flush()
    m = np.ndarray((b.h, b.w), np.uint8, f.get_data(), strides=(f.get_stride(), 1)).astype(np.float32) / 255
    n = rauschen(b.w, b.h, 46 * b.k, seed, okt=3) - .5
    z[..., :3] = np.clip(z[..., :3] * (1 + st * (.13 * n + .10 * (m - .15)))[..., None], 0, 1)
    b.lege(z)


def rahmen(s):
    b = Bogen(0, 0, 0, W, H, 1.3)
    r, band = 42, 236
    holz = ["#5a4030", "#3d2a20", "#4c3527"]
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], holz)
    for x0, x1 in ((0, r), (W - r, W)):
        for i in range(5):
            x = x0 + (i + .5) * r / 5
            y = np.linspace(0, H, 80)
            b.lin(np.stack([x + 2.4 * np.sin(y / 130 + i), y], 1), 1.3, "#7d5c44", .6, False)
    for y0 in (0, H - r):
        for i in range(5):
            x = np.linspace(0, W, 60)
            b.lin(np.stack([x, y0 + (i + .5) * r / 5 + 2.2 * np.sin(x / 120 + i)], 1), 1.3, "#7d5c44", .6, False)
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        b.lin([(x, y), (x + (r if x == 0 else -r), y + (r if y == 0 else -r))], 2.4, "#120c0a", .9, False)
    c = b.c
    innen = [(r, r), (W - r, r), (W - r, H - r), (r, H - r)]
    c.set_operator(cairo.OPERATOR_CLEAR)
    b.fl(innen, "#000000")
    c.set_operator(cairo.OPERATOR_OVER)
    # Das Gitter: gleichseitige Dreiecke, jedes von den Ecken zur Mitte geteilt
    seite = (W - 2 * r) / 9
    hoch = seite * math.sqrt(3) / 2
    band = r + hoch * 2
    with b.nur([(r, r), (W - r, r), (W - r, band), (r, band)]):
        def stab(a, z, w):
            b.lin([a, z], w, "#241813", 1, False)
            a, z = np.array(a, float), np.array(z, float)
            b.lin([a - [.8, 1.2], z - [.8, 1.2]], w * .34, "#6a4c39", .9, False)
        dreiecke = []
        for j in range(2):
            for i in range(-1, 11):
                x0, y0 = r + (i + .5 * (j % 2)) * seite, r + j * hoch
                x1 = r + (i + .5 * ((j + 1) % 2)) * seite
                dreiecke.append(((x0, y0), (x0 + seite, y0), (x0 + seite / 2, y0 + hoch)))
                dreiecke.append(((x1, y0 + hoch), (x1 + seite, y0 + hoch), (x1 + seite / 2, y0)))
        for d in dreiecke:
            m = np.mean(d, 0)
            for q in d:
                stab(q, m, 4.4)
        for d in dreiecke:
            for i in range(3):
                stab(d[i], d[(i + 1) % 3], 6.4)
    b.lin([(r, band), (W - r, band)], 15, "#2a1d17", 1, False)
    b.lin([(r, band - 4), (W - r, band - 4)], 2.4, "#6a4c39", .9, False)
    b.lin([(r + 2, r), (r + 2, H - r), (W - r - 2, H - r), (W - r - 2, r)], 3, "#5a4030", .9, False)
    b.korn(1, 4)
    s.dazu(b, dick=.040)


def nadeln(b, x, y, g, c, a=1., n=15, w0=-90, breit=170):
    """Kiefernbüschel als Scherenschnitt"""
    r = np.random.default_rng(int(x * 7 + y * 3) % 99991)
    for i in range(n):
        w = math.radians(w0 + (i / (n - 1) - .5) * breit + r.uniform(-4, 4))
        l = g * (1 - .30 * abs(i / (n - 1) - .5) * 2) * r.uniform(.80, 1.10)
        b.zug([(x, y), (x + math.cos(w) * l * .55, y + math.sin(w) * l * .55), (x + math.cos(w) * l, y + math.sin(w) * l)], [g * .046, g * .036, g * .008], c, a, n=4)


def zweig(b, p, w, c, seed, g=74, von=.12, dicht=9):
    b.zug(p, w, c)
    k = spline(p, 30)
    r = np.random.default_rng(seed)
    for i, u in enumerate(np.linspace(von, 1, dicht)):
        q = k[int(u * (len(k) - 1))]
        t = k[min(int(u * (len(k) - 1)) + 4, len(k) - 1)] - k[max(int(u * (len(k) - 1)) - 4, 0)]
        ri = math.degrees(math.atan2(t[1], t[0]))
        s = -1 if i % 2 else 1
        l = g * r.uniform(.55, 1.0) if u < .98 else 0
        e = q + l * np.array([math.cos(math.radians(ri + s * 52)), math.sin(math.radians(ri + s * 52))])
        b.zug([q, (q + e) / 2 + [0, -4], e], [w[-1] * 1.2, w[-1], w[-1] * .7], c, n=6)
        nadeln(b, *e, g * r.uniform(.78, 1.0), c, 1, 19, ri + s * 24, 158)
        nadeln(b, *(q * .4 + e * .6), g * .62, c, 1, 13, ri + s * 60, 126)


def vorn(s):
    """Kiefernzweige ganz vorn, fast schwarz"""
    c = "#1d2440"
    b = Bogen(.13, 480, 190, W / 2 + wand(.13), 830)
    zweig(b, [(1050, 290), (930, 335), (810, 325), (680, 392)], [24, 18, 12, 6], c, 3, 82, .1, 10)
    zweig(b, [(960, 325), (890, 430), (846, 560)], [14, 10, 5], c, 5, 74, .35, 6)
    b.saum(1.5, c)
    fasern(b, 3, .8)
    s.dazu(b, dick=.006)
    g = boden(.20)
    b = Bogen(.20, W / 2 - wand(.20), g - 420, 460, g)
    zweig(b, [(-30, g + 20), (60, g - 60), (140, g - 160), (166, g - 270)], [28, 20, 12, 6], c, 8, 78, .15, 9)
    zweig(b, [(40, g - 40), (160, g - 56), (270, g - 104)], [15, 11, 5], c, 9, 66, .3, 6)
    b.saum(1.5, c)
    fasern(b, 4, .8)
    s.dazu(b, dick=.006)


def kranichbild(s):
    """Der Kranich ruft zur Sonne, ein Bein angezogen. Jede Feder ist ein eigenes Stück Papier: Wo sie sich überdecken, kommt weniger Licht durch"""
    d = .36
    g = boden(d)
    um, k = (560, 1405), .80
    ort = lambda p: (np.asarray(p, float) - um) * k + [440, g + 3]
    alle = kranich()
    lage = lambda b, p, c, a=1.: (b.c.set_operator(cairo.OPERATOR_MULTIPLY), b.fl(p, c, a), b.c.set_operator(cairo.OPERATOR_OVER), b.lin(p, 1.5, "#8d93a8", .55, zu=True))
    dunkel, papier = "#2a2f49", "#f3eee6"
    for name in ("fluegel", "rumpf"):
        b = Bogen(d if name == "rumpf" else d - .04, *((150, 300, 690, g) if name == "rumpf" else (300, 700, 690, 1200)))
        if name == "rumpf":
            b.zug([ort(q) for q in ((545, 960), (552, 1070), (556, 1180), (544, 1290), (538, 1440))], [24, 16, 17, 11, 12], dunkel)
            b.zug([ort(q) for q in ((590, 940), (606, 1030), (622, 1112))], [26, 17, 17], dunkel)  # angezogen
            b.zug([ort(q) for q in ((622, 1112), (566, 1150), (500, 1196))], [17, 11, 12], dunkel)
            for w, l, v in ((92, 74, .18), (112, 82, .20), (136, 66, .22)):  # Zehen hängen
                b.fl(feder(*ort((502, 1192)), w, l * k, 15 * k, v), dunkel)
            for t in alle:
                if t.art == "schenkel":
                    lage(b, ort(t.p), "#dcd7d2")
            rumpf = ort(next(t.p for t in alle if t.art == "rumpf"))
            b.fl(rumpf, papier)
            b.lin(rumpf, 1.5, "#8d93a8", .55, zu=True)
            hals = rohr([(600, 860), (420, 815), (366, 690), (392, 560), (428, 450), (436, 352)], [20, 170, 100, 66, 54, 52])
            b.fl(ort(hals), "#efe9e0")
            b.fl(ort(rohr([(362, 676), (392, 585), (424, 470), (434, 375), (436, 330)], [8, 46, 50, 48, 50], rund=True)), dunkel)
            b.fl(ort(spline([(408, 340), (404, 296), (424, 262), (452, 264), (468, 298), (464, 342), (436, 360)], 12, True)), dunkel)
            b.fl(ort(spline([(446, 262), (470, 280), (476, 318), (462, 330), (454, 296)], 12, True)), "#ff5a3c")
            b.fl(ort([(408, 304), (382, 88), (432, 262)]), "#8f8868")  # offener Schnabel
            b.fl(ort([(428, 270), (410, 104), (452, 266)]), "#b5ad84")
            b.fl(ort(kreis(432, 304, 6, 18)), "#fff0c0")
            with b.nur(ort(next(t.p for t in alle if t.art == "rumpf"))):
                for j in range(8):
                    for i in range(9):
                        a = np.linspace(.3, math.pi - .3, 9)
                        x, y = 350 + i * 34 + (j % 2) * 17, 800 + j * 30
                        b.lin(ort(np.stack([x + 17 * np.cos(a), y + 13 * np.sin(a)], 1)), 1.4, "#9ba0b4", .55, False)
        else:
            for t in alle:
                if t.art == "schweif":
                    b.fl(ort(t.p), ["#3a4164", "#1f2338"], ri=t.ri)
                    b.lin(ort(t.p), 1.6, "#6d7496", .7, zu=True)
            for t in alle:  # eine Lage Papier unter allen Federn, sonst sähe man hindurch
                if t.art in ("deck0", "deck1"):
                    b.fl(ort(t.p), "#fbf8f2")
            for t in alle:
                if t.art in ("deck0", "deck1"):
                    lage(b, ort(t.p), "#f8f5f0" if t.art == "deck0" else "#fbf9f5")
                    n = len(t.p) // 2
                    m = ort((np.asarray(t.p)[:n] + np.asarray(t.p)[::-1][:n]) / 2)
                    b.lin(m[1:-2], 1.8, "#7d84a0", .8, False)
                    b.lin(ort(t.p), 1.8, "#8d93a8", .8, zu=True)
        fasern(b, 11, .6)
        s.dazu(b, dick=.006, wirft=.86)


def nebelband(b, y, h, x0, x1, c, a, seed):
    """Gerissenes Papier, halb durchsichtig"""
    r = np.random.default_rng(seed)
    x = np.linspace(x0, x1, 260)
    u = np.linspace(0, 1, 260)
    n = lambda st, g: nd.gaussian_filter1d(r.normal(size=260), g) * st * g ** .5
    huelle = np.sin(np.pi * u) ** .45
    o = y - h * huelle * (.55 + .25 * np.sin(u * 7 + seed)) + n(6, 6) + n(1.8, 1)
    v = y + h * .42 * huelle + n(4, 6) + n(1.8, 1)
    b.fl(np.concatenate([np.stack([x, o], 1), np.stack([x, v], 1)[::-1]]), c, a)


def nebel(s):
    d = .52
    b = Bogen(d, W / 2 - wand(d), 640, W / 2 + wand(d), 1260)
    nebelband(b, 1105, 58, 470, 1100, "#dfe3ee", .62, 1)
    nebelband(b, 1150, 44, -120, 420, "#dfe3ee", .55, 2)
    nebelband(b, 760, 40, 560, 1130, "#dfe3ee", .42, 5)
    fasern(b, 21, 1.4)
    s.dazu(b, dick=.0, wirft=.6)


def kiefernreihe(b, g, von, bis, hoch, c, seed, abstand=44):
    r = np.random.default_rng(seed)
    for x in np.arange(von, bis, abstand):
        h, q = hoch * r.uniform(.62, 1.1), r.uniform(-.12, .12)
        b.zug([(x, g + 6), (x + q * h * .5, g - h * .5), (x + q * h * .4, g - h)], [h * .055, h * .04, h * .02], c, n=6)
        for j in range(5):
            w, y = h * (.32 - .038 * j) * r.uniform(.8, 1.15), g - h * (.42 + .145 * j)
            v = x + q * h * .45 + r.uniform(-.10, .10) * h
            a = np.linspace(0, math.tau, 60, endpoint=False)
            b.fl(np.stack([v + w * np.cos(a) * (1 + .06 * np.sin(a * 11)), y + h * .075 * np.sin(a) * np.where(np.sin(a) < 0, 1.25, .6) * (1 + .12 * np.sin(a * 9))], 1), c)


def inseln(s):
    for d, lagen, c in ((.62, ((-160, 250, 40, 250), (690, 1140, 52, 300)), "#39446e"), (.78, ((-160, 430, 26, 130), (560, 1140, 34, 160)), "#5a6898")):
        g = boden(d)
        b = Bogen(d, W / 2 - wand(d), g - 460, W / 2 + wand(d), g)
        for i, (x0, x1, h, hoch) in enumerate(lagen):
            u = np.linspace(0, 1, 120)
            land = g - h * np.sin(np.pi * u) ** .7 * (1 + .16 * np.sin(u * 9 + i))
            x = x0 + (x1 - x0) * u
            b.fl(np.concatenate([np.stack([x, land], 1), [(x1, g + 20), (x0, g + 20)]]), c)
            kiefernreihe(b, g - h * .75, x0 + (x1 - x0) * .10, x0 + (x1 - x0) * .92, hoch, c, 30 + i + int(d * 100), 58 if d < .7 else 40)
        fasern(b, 31, 1)
        s.dazu(b, dick=.005 if d < .7 else .004, wirft=.8)


def zug(s):
    """Kraniche weit draußen, vor der Sonne"""
    d = .88
    b = Bogen(d, 380, 560, 900, 900)
    for x, y, k, w in ((640, 700, .125, 8), (742, 762, .100, 12), (560, 778, .088, 4)):
        for t in setze(kranichflug(), x, y, k, w + 18, um=(490, 740)):
            b.fl(t.p, "#4a3040")
    b.saum(.8, "#4a3040")
    s.dazu(b, wirft=.5)


def sonne(s):
    d = .96
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), 420, W / 2 + wand(d), g)
    k = kreis(606, 1012, 232, 220)
    b.fl(k, ["#ff6a30", "#f8472a", "#e43322"])
    fasern(b, 41, 1.3)
    s.dazu(b, art=3, wirft=0)


def hinten(s):
    d = TIEFE
    w, o, u = wand(d) + 4, H / 2 - UNTEN * W / weit(d), boden(d)
    b = Bogen(d, W / 2 - w, o - 4, W / 2 + w, u + 4)
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, "#8fa0cf"), (.35, "#a5b0d6"), (.62, "#d6c9d2"), (.8, "#f0dcc8"), (1, "#f0dcc8")])
    for i, (y, h, x0, x1, a) in enumerate(((560, 50, 120, 760, .30), (700, 60, 330, 1000, .34), (850, 46, 60, 560, .36), (455, 34, 420, 940, .22))):
        nebelband(b, y, h, x0, x1, "#ffffff", a, 50 + i)
    r = np.random.default_rng(12)
    for _ in range(64):  # Sterne: mit der Nadel gestochen, das Licht fällt durch
        x, y = r.uniform(W / 2 - w, W / 2 + w), o + (r.random() ** 1.7) * 420
        b.fl(kreis(x, y, r.choice([1.5, 2, 2.8, 3.6], p=[.4, .3, .2, .1]), 14), "#ffffff")
    fasern(b, 51, 1.1)
    s.dazu(b, art=5, wirft=0)


def kasten(s):
    b = Bogen(0, 0, 0, 100, 100)
    b.fl([(0, 0), (100, 0), (100, 100), (0, 100)], "#16244a")
    g = (UNTEN + UNTEN - STEIL) / 2
    s.dazu(b, ([0, g, -TIEFE / 2], [BREIT * 2, 0, 0], [0, STEIL, TIEFE]), art=4, wirft=0)
    b = Bogen(0, 0, 0, 1200, 1500, 1)  # Wand: Papier hinter einem Gitter
    b.fl([(0, 0), (1200, 0), (1200, 1500), (0, 1500)], [(0, "#8794c4"), (.6, "#b9bbd4"), (1, "#d8c8c4")])
    fasern(b, 61, 1.2)
    for i in range(1, 4):
        b.lin([(i * 300, 0), (i * 300, 1500)], 26 if i == 2 else 16, "#33241d", 1, False)
        b.lin([(i * 300 - 6, 0), (i * 300 - 6, 1500)], 2.4, "#6a4c39", .8, False)
    for i in range(1, 6):
        b.lin([(0, i * 250), (1200, i * 250)], 12, "#33241d", 1, False)
        b.lin([(0, i * 250 - 4), (1200, i * 250 - 4)], 1.8, "#6a4c39", .8, False)
    h = UNTEN * 2
    n = s.dazu(b, ([-BREIT, 0, -TIEFE / 2], [0, 0, -TIEFE], [0, h, 0]), art=1, wirft=0)
    s.dazu(None, ([BREIT, 0, -TIEFE / 2], [0, 0, TIEFE], [0, h, 0]), art=1, wirft=0, bild=n)
    s.dazu(None, ([0, -UNTEN, -TIEFE / 2], [0, 0, -TIEFE], [BREIT * 2, 0, 0]), art=1, wirft=0, bild=n)


TEILE = ("rahmen", "vorn", "kranichbild", "nebel", "inseln", "zug", "sonne", "hinten", "kasten")
