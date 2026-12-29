"""Kartendesign „Laterne“: In Edo hießen diese Bühnen kirikumi-dōrō, zusammengesetzte Laternen. Das Licht steht hinten im Kasten: Papier davor leuchtet durch,
jede Lage darüber macht es dunkler. Im Januar ist die Lampe die erste Sonne des Jahres, im April die Mondsichel, im August der volle Mond, beim Gewitter der Blitz,
sonst ein Schein über dem Wasser. Jeder Monat hat seine eigene Stimmung (LICHT). Vorn ein Gitter aus Holzstäben (kumiko), unten Wasser, in dem sich alles spiegelt.

karte(monat, art) nennt die Teile von vorn nach hinten."""
from bogen import *
import haltungen

stil(kirsche="gefuellt", kiku="spinne", rose="schale", ahorn="fein")
fuss = lambda t: ((min(q.p[:, 0].min() for q in t) + max(q.p[:, 0].max() for q in t)) / 2, max(q.p[:, 1].max() for q in t))  # Mitte unten: der Punkt, auf dem ein Tier steht

LOOK = "lantern"
TIEFE, BREIT, UNTEN, STEIL = 1.20, .452, .768, .17
boden = lambda d: H / 2 + (UNTEN - STEIL * d / TIEFE) * W / weit(d)  # hier steht im Bild, was in der Tiefe d am Wasser steht
wand = lambda d: BREIT * W / weit(d)  # so weit ist es dort von der Mitte bis zur Seitenwand
DUNKEL = "#171330"

# Je Stimmung: Licht der Lampe, Dunkel im Kasten, Himmel von oben nach unten, Scherenschnitte ganz vorn, nah, fern und ganz fern, Erde am Ufer
LICHT = {
    "1": ((1.55, .84, .42), (.20, .25, .42), ("#8fa0cf", "#a5b0d6", "#d6c9d2", "#f0dcc8"), ("#1d2440", "#39446e", "#5a6898", "#4a3040"), ("#7a9482", "#33485a")),
    "2": ((1.08, .90, .70), (.28, .36, .54), ("#3f6aa0", "#6f98c4", "#b8ccd8", "#ffeccc"), ("#14264a", "#345480", "#6488ac", "#4c7096"), ("#74886c", "#2c4660")),
    "3": ((1.25, .80, .72), (.38, .34, .52), ("#8d8fd0", "#c2a6d8", "#f3c4d2", "#ffe6d2"), ("#3a2348", "#6f5488", "#a884b0", "#80608f"), ("#7f9a6a", "#4a5a5e")),
    "4": ((.86, .90, 1.10), (.26, .26, .52), ("#3a4496", "#5058ae", "#7a74c4", "#a89cd8"), ("#14143a", "#2f2f6c", "#4c4a90", "#3a3a7a"), ("#4a5a7a", "#232a56")),
    "5": ((1.05, 1.00, .74), (.30, .44, .54), ("#4f9cc0", "#84c4d0", "#cfe6cc", "#fff6d0"), ("#0d3440", "#256872", "#4f9a94", "#3a8288"), ("#5a8f5c", "#1f5250")),
    "6": ((1.12, .88, .64), (.44, .42, .48), ("#8fb0ea", "#ccc4ee", "#ffd2cc", "#fff0da"), ("#16302c", "#3a5f50", "#6d8f6c", "#55785e"), ("#7a9a56", "#2f5644")),
    "7": ((1.16, .94, .56), (.36, .35, .40), ("#6fa4b4", "#b4ccac", "#f6e09c", "#fff4c8"), ("#2a1c2c", "#6a4640", "#a06c4c", "#855646"), ("#a0904a", "#5a5238")),
    "8": ((1.02, .94, .66), (.17, .20, .42), ("#243070", "#34428a", "#4c5ca4", "#7484bc"), ("#0b0f2a", "#1f2a5a", "#34437c", "#2a3668"), ("#3a4668", "#161e42")),
    "9": ((1.18, .96, .52), (.36, .42, .58), ("#6f94c4", "#9cb8d2", "#e4dcb8", "#fff0c0"), ("#1c2c4a", "#46608a", "#7c96b4", "#6080a4"), ("#74925a", "#34565a")),
    "10": ((1.22, .90, .56), (.40, .32, .44), ("#8468a0", "#dc9684", "#ffcf8c", "#ffeeb8"), ("#2c1426", "#6c2c3c", "#a84c44", "#8a3c40"), ("#a07a40", "#5c4034")),
    "11": ((.80, .92, .72), (.38, .46, .52), ("#5c7a88", "#80a09f", "#b0c6b0", "#e2ead0"), ("#152a34", "#3a5f68", "#6a908e", "#527a7c"), ("#6a9058", "#2f5650")),
    "sturm": ((1.30, 1.00, .86), (.32, .16, .28), ("#3a1a36", "#7a2434", "#c4402e", "#f27a3c"), ("#160a1c", "#381426", "#6c2030", "#50182a"), ("#50303c", "#241426")),
    "12": ((1.32, .92, .46), (.30, .24, .46), ("#4e3c84", "#8a5c9c", "#d48c94", "#ffd49a"), ("#1c1436", "#483468", "#7c5a88", "#644878"), ("#6a7a56", "#383a56")),
    "12b": ((1.10, 1.00, .56), (.28, .36, .44), ("#2f6a70", "#5f9c88", "#b4c88c", "#fbeeb0"), ("#0f2a34", "#2c5a5c", "#588a7c", "#44746c"), ("#6a8a56", "#28504c")),
    "12c": ((1.18, .96, .58), (.42, .36, .46), ("#8c78b8", "#dca490", "#ffd88c", "#fff2c0"), ("#24102e", "#5a2850", "#94486a", "#78385e"), ("#7a6a50", "#46304c")),
}
FARBEN = {
    "stiel": ("#8aa85c", "#5a7a48"), "blatt": ("#7fb27a", "#2f6e5a"), "rippe": "#c9e0a0", "ader": "#a9c98a", "kelch": ("#8a9a5c", "#4c6a44"), "kern": "#f2b84a", "staub": "#ffd86a", "faden": "#ffe9c0",
    "pflaume": ("#ff6a5a", "#d03448"), "knospe": ("#a88ae0", "#6c4cb0"), "kirsche": ("#ffeef0", "#ffb4c4"), "herz": "#e8688a", "glyzinie": ("#e2d4ff", "#a888e6"), "glyzinie2": ("#9a74dc", "#6448b0"),
    "iris": ("#7a80ee", "#3c40b4"), "dom": ("#a4acff", "#5a62d0"), "irisader": "#c4ccff", "irisherz": ("#8a92f4", "#4a50c0"), "mal": "#ffe070", "schwert": ("#7cc88a", "#2f7a68"), "schwert2": ("#b4e08c", "#5a9a68"),
    "rose0": ("#e44a62", "#b02844"), "rose1": ("#f07284", "#cc3e58"), "rose2": ("#fa9ca6", "#e26478"), "rose3": ("#ffd0c8", "#f48c94"), "falter": ("#ffd860", "#f4a03c"), "falter2": ("#ff9c4c", "#e0682c"), "falterfleck": "#2c2040", "falterauge": "#5a8ae0", "fuehler": "#2c2040", "leib": ("#4a3c58", "#2a2038"),
    "kleeblatt": ("#94c87c", "#4a8a60"), "klee": ("#ff84b8", "#d84888"), "klee2": ("#c8408a", "#943060"), "halm": "#e0c078", "wedel": ("#fff4d4", "#ecd298"), "gras": ("#a8c478", "#5a8c5c"),
    "kiku0": ("#fff8ec", "#f0dcc4"), "kiku1": ("#fffaf0", "#f6e6d0"), "kiku2": ("#ffffff", "#fbf0e0"), "kiku3": ("#fff6d4", "#f8e2a0"), "ahorn": ("#ff6a3a", "#d43a2a"), "weide": ("#c0dc80", "#68a064"),
    "glocke": ("#c8acff", "#8c68d8"), "glocke2": ("#6c4cb8", "#48307c"),
    "auge": "#1a1528", "glanz": "#ffffff", "schnabel": ("#e8c05a", "#a87c3c"), "bein": ("#6a5648", "#463630"), "braue": "#fff6d8", "koerper": ("#b0c464", "#74944a"), "bauch": ("#fff8e0", "#f0deb0"), "schwinge": ("#a0b45c", "#648444"), "schwanz": ("#90a450", "#54743c"), "deck0": ("#b8c86c", "#84a450"), "deck1": ("#ccd880", "#9cb45c"), "hand": ("#5a688c", "#333e5c"), "arm": ("#7080a4", "#414e70"), "bug": ("#98a6c8", "#64749a"), "streif": "#4a5674",
    "fell": ("#a8683f", "#683a24"), "fell2": ("#7c4a2e", "#482a1c"), "huf": "#2c1e24", "borste": ("#6c4634", "#3a2620"), "ruessel": ("#f0b49c", "#cc8874"), "rachen": "#e0503c", "nase": "#3a2224", "maul": "#3a2224", "hauer": ("#fffdf4", "#f0e4c8"), "ohr": ("#a86c44", "#744a2c"), "ohrinnen": ("#f6bca4", "#d8947c"), "strich": "#5c3826",
    "latz": ("#fff4dc", "#f0dcb4"), "schnauze": ("#fbe8c4", "#e6c898"), "geweih": ("#eccca0", "#a88054"), "tupfen": "#fffaea", "wedelw": ("#ffffff", "#f4ead4"), "wedelr": ("#d4905c", "#a86c3c"),
    "frosch": ("#a8dc6c", "#5c9c4c"), "frosch2": ("#84b85c", "#4a8040"), "froschbauch": ("#fffadc", "#ececb4"), "froschfleck": "#4a7c38", "kehle": ("#ff6a48", "#cc3c30"),
    "schirm": ("#f04c3a", "#bc3028"), "schirm2": ("#fff2d8", "#f2dcb0"), "knauf": "#2c2430", "fuss": "#fffaf0", "geta": ("#a87450", "#70483a"), "hose": ("#8a7cd4", "#5448a0"), "falte": "#3c3470", "gewand": ("#5aa4c0", "#2f6c94"), "gewand2": ("#4488a8", "#24587c"), "guertel": ("#f4b850", "#d08c3a"), "kragen": ("#ffffff", "#f4eadc"), "saum": ("#f4b850", "#d08c3a"), "haut": ("#ffeed8", "#f8d8b8"), "haar": "#241e2c", "ohr2": "#f8d8b8", "hut": ("#443c50", "#201a28"), "hutband": "#5a5064", "braue2": "#241e2c", "lid": "#241e2c", "mund": "#d84840", "bart": "#241e2c", "stock": "#845a40",
    "schweif": ("#48bca8", "#247c88"), "schweif2": ("#f45c40", "#bc302c"), "kiel": "#ffe494", "augenring": ("#ffe494", "#e8b850"), "augenkern": ("#5468cc", "#3044a0"), "schuppe": ("#ffb850", "#e87434"), "hals": ("#f86044", "#c83428"), "mantel": ("#ffe494", "#f4a040"), "kamm": ("#f86044", "#c83428"), "kopf": ("#ffe494", "#f4a040"), "lappen": ("#f04c48", "#b42828"),
}


def papier(b, teile, farben=None, linie=2.2, alles=None):
    """Zeichnet Formen aus natur.py wie aus Buntpapier geschnitten: ein Verlauf, der Rand in einem dunkleren Ton derselben Farbe. alles: ein einziger Ton, Scherenschnitt"""
    farben = FARBEN | (farben or {})
    for t in teile:
        c, p = alles or farben[t.art], np.asarray(t.p, float)
        erste = c if isinstance(c, str) else c[0]
        if t.breite:
            b.lin(p, max(t.breite * .8, 1.3), erste, 1, False)
            continue
        gross = math.sqrt(np.ptp(p[:, 0]) ** 2 + np.ptp(p[:, 1]) ** 2)
        b.fl(p, erste if isinstance(c, str) else list(c), ri=t.ri)
        letzte = c if isinstance(c, str) else c[-1]
        if t.art in ("deck0", "deck1", "schweif", "schwinge", "hand", "arm") and gross > 40 and not alles:
            n = len(p) // 2
            b.zug(((p[:n] + p[::-1][:n]) / 2)[1:int(n * .86)][::3], [2.2, 1.6, .8], ton(letzte, DUNKEL, .35), .7)
        b.lin(p, linie * min(1, .45 + gross / 300), ton(letzte, "#ffffff", .22) if alles else ton(letzte, DUNKEL, .40), .55 if alles else .85, zu=True)


def ufer(b, g, x0, x1, h, c, seed, halme=1.):
    """Land am Wasser: flache Kuppe mit Gras darauf"""
    r = np.random.default_rng(seed)
    u = np.linspace(0, 1, 120)
    o = g - h * np.clip(np.sin(np.pi * u), 0, 1) ** .55 * (1 + .12 * np.sin(u * 9 + seed)) + nd.gaussian_filter1d(r.normal(size=120), 2) * 2.4
    x = x0 + (x1 - x0) * u
    p = np.concatenate([np.stack([x, o], 1), [(x1, g + 8), (x0, g + 8)]])
    for _ in range(int((x1 - x0) / 7 * halme)):
        i = r.integers(4, 116)
        w = r.uniform(-26, 26)
        b.fl(schwert(x[i], o[i] + 7, -90 + w, r.uniform(20, 58), r.uniform(4, 8), w * .008)[0].p, ton(c[0], c[1], r.random()))
    b.fl(p, list(c))
    b.lin(p[:120], 1.6, ton(c[0], "#ffffff", .3), .7, False)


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


# ---------------------------------------------------------------- Der Kasten: Rahmen, Wände, Wasser, Himmel, Lampe
def gitter(art, r, band):
    """Muster aus Holzstäben für das Oberlicht: Stäbe als (von, bis, dick?)"""
    s, breit = [], W - 2 * r
    if art == "asanoha":  # Hanfblatt: gleichseitige Dreiecke, jedes von den Ecken zur Mitte geteilt
        a = breit / 12
        h = (band - r) / 2
        for j in range(2):
            for i in range(-1, 14):
                x0, x1, y0 = r + (i + .5 * (j % 2)) * a, r + (i + .5 * ((j + 1) % 2)) * a, r + j * h
                for d in (((x0, y0), (x0 + a, y0), (x0 + a / 2, y0 + h)), ((x1, y0 + h), (x1 + a, y0 + h), (x1 + a / 2, y0))):
                    m = np.mean(d, 0)
                    s += [(q, m, 3.6) for q in d] + [(d[k], d[(k + 1) % 3], 5.4) for k in range(3)]
    elif art == "kikko":  # Schildpatt: Sechsecke, in jedem ein kleineres
        a = (band - r) / math.sqrt(3) / 1.0
        for i in range(-1, int(breit / a / 1.5) + 3):
            for j in (-1, 0, 1):
                m = np.array([r + i * a * 1.5, r + (band - r) * (j + .5 + .5 * (i % 2))])
                for q, w in ((a, 5.4), (a * .56, 3.6)):
                    e = [m + q * np.array([math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))]) for k in range(7)]
                    s += [(e[k], e[k + 1], w) for k in range(6)]
                s += [(m + a * .56 * np.array([math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))]), m + a * np.array([math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))]), 3) for k in range(6)]
    else:  # hishi: Rauten, in jeder ein Kreuz
        a, h = breit / 10, (band - r) / 2
        for j in range(-1, 3):
            for i in range(-1, 12):
                m = np.array([r + (i + .5 * (j % 2)) * a, r + j * h])
                e = [m + q for q in ((-a / 2, 0), (0, -h), (a / 2, 0), (0, h), (-a / 2, 0))]
                s += [(e[k], e[k + 1], 5.4) for k in range(4)] + [((e[k] + e[k + 1]) / 2, (e[(k + 2) % 4] + e[(k + 3) % 4]) / 2, 3.4) for k in range(2)]
    return s


@teil
def rahmen(s, art):
    b = Bogen(0, 0, 0, W, H, 1.3)
    r, band = 40, 168
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], ["#6a4a38", "#4a3226", "#5a3e30"])
    for x0 in (0, W - r):
        for i in range(5):
            y = np.linspace(0, H, 80)
            b.lin(np.stack([x0 + (i + .5) * r / 5 + 2.4 * np.sin(y / 130 + i), y], 1), 1.3, "#8f6a50", .6, False)
    for y0 in (0, H - r):
        for i in range(5):
            x = np.linspace(0, W, 60)
            b.lin(np.stack([x, y0 + (i + .5) * r / 5 + 2.2 * np.sin(x / 120 + i)], 1), 1.3, "#8f6a50", .6, False)
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        b.lin([(x, y), (x + (r if x == 0 else -r), y + (r if y == 0 else -r))], 2.4, "#1a100c", .9, False)
    b.lin([(4, 4), (W - 4, 4), (W - 4, H - 4), (4, H - 4)], 3, "#ffdca8", .9, zu=True)  # helle Kante: So erkennt man die Karte auch auf schwarzem Tisch
    b.c.set_operator(cairo.OPERATOR_CLEAR)
    b.fl([(r, r), (W - r, r), (W - r, H - r), (r, H - r)], "#000000")
    b.c.set_operator(cairo.OPERATOR_OVER)
    with b.nur([(r, r), (W - r, r), (W - r, band), (r, band)]):
        staebe = sorted(gitter(art, r, band), key=lambda q: q[2])
        for a, z, w in staebe:
            a, z = np.array(a, float), np.array(z, float)
            b.lin([a, z], w, "#2c1e18", 1, False)
            b.lin([a - [.8, 1.2], z - [.8, 1.2]], w * .34, "#7a5842", .9, False)
    b.lin([(r, band), (W - r, band)], 15, "#33231b", 1, False)
    b.lin([(r, band - 4), (W - r, band - 4)], 2.4, "#7a5842", .9, False)
    b.lin([(r + 2, r), (r + 2, H - r), (W - r - 2, H - r), (W - r - 2, r)], 3, "#6a4c38", .9, False)
    b.korn(1, 4)
    s.dazu(b, dick=.040, ganz=True, licht=-1.05)


@teil
def kasten(s, t):
    """Wasser, dazu Wände und Decke: Papier hinter einem Gitter. Alles hinter den stehenden Bögen"""
    himmel = LICHT[t][2]
    b = Bogen(0, 0, 0, 100, 100)
    b.fl([(0, 0), (100, 0), (100, 100), (0, 100)], "#16244a")
    g = (UNTEN + UNTEN - STEIL) / 2
    s.dazu(b, ([0, g, -TIEFE / 2], [BREIT * 2 + .0014, 0, 0], [0, STEIL, TIEFE]), art=4, wirft=0, ganz=True)
    b = Bogen(0, 0, 0, 1200, 1500, .7)
    b.fl([(0, 0), (1200, 0), (1200, 1500), (0, 1500)], [(0, ton(himmel[0], "#a0a0c0", .25)), (.6, ton(himmel[1], "#b0b0c8", .25)), (1, ton(himmel[2], "#c0b8c0", .25))])
    fasern(b, 61, 1.2)
    for i in range(1, 4):
        b.lin([(i * 300, 0), (i * 300, 1500)], 26 if i == 2 else 16, "#33241d", 1, False)
        b.lin([(i * 300 - 6, 0), (i * 300 - 6, 1500)], 2.4, "#6a4c39", .8, False)
    for i in range(1, 6):
        b.lin([(0, i * 250), (1200, i * 250)], 12, "#33241d", 1, False)
        b.lin([(0, i * 250 - 4), (1200, i * 250 - 4)], 1.8, "#6a4c39", .8, False)
    h = UNTEN * 2
    n = s.dazu(b, ([-BREIT, 0, -TIEFE / 2], [0, 0, -TIEFE], [0, h, 0]), art=1, wirft=0, ganz=True, fein=.7)
    s.dazu(None, ([BREIT, 0, -TIEFE / 2], [0, 0, TIEFE], [0, h, 0]), art=1, wirft=0, bild=n)
    s.dazu(None, ([0, -UNTEN, -TIEFE / 2], [0, 0, -TIEFE], [BREIT * 2 + .0014, 0, 0]), art=1, wirft=0, bild=n)


@teil
def himmel(s, t, sterne=False):
    d = TIEFE
    w, o, u = wand(d) + 4, H / 2 - UNTEN * W / weit(d), boden(d)
    b = Bogen(d, W / 2 - w, o - 4, W / 2 + w, u + 4, 1.1)
    c = LICHT[t][2]
    b.fl([(0, 0), (W, 0), (W, H), (0, H)], [(0, c[0]), (.35, c[1]), (.62, c[2]), (.8, c[3]), (1, c[3])])
    seed = sum(map(ord, t))
    r = np.random.default_rng(seed)
    if t == "sturm":  # der Himmel brennt
        for i in range(9):
            nebelband(b, r.uniform(330, 1150), r.uniform(40, 80), *sorted(r.uniform(60, 920, 2) + [-160, 160]), ("#1c0c20", "#5c1828")[i % 2], .55, 70 + i)
    else:
        for i in range(5):  # Wolken aus gerissenem Papier
            x0 = r.uniform(40, 520)
            nebelband(b, 330 + i * 150 + r.uniform(-30, 30), r.uniform(30, 58), x0, x0 + r.uniform(300, 620), "#ffffff", r.uniform(.16, .34) * (.6 if sterne else 1), seed + i)
    if sterne:  # mit der Nadel gestochen, das Licht fällt durch
        for _ in range(80):
            x, y = r.uniform(W / 2 - w, W / 2 + w), o + (r.random() ** 1.5) * 560
            b.fl(kreis(x, y, r.choice([1.5, 2, 2.8, 3.6], p=[.4, .3, .2, .1]), 14), "#ffffff")
    fasern(b, 51, 1.1)
    s.dazu(b, art=5, wirft=0, ganz=True)


@teil
def schein(s, t, x, y, q):
    """Die Lampe hinter dem Dunst: kein Rund, nur Licht über dem Wasser"""
    d = .96
    b = Bogen(d, x - q, y - q, x + q, min(y + q, boden(d) + 5), 1)
    c = LICHT[t][2][3]
    g = cairo.RadialGradient(x, y, 0, x, y, q)
    for u, a in ((0, .95), (.25, .72), (.55, .28), (.8, .07), (1, 0)):
        g.add_color_stop_rgba(u, *map(float, hexf(ton(c, "#ffffff", .35))), a)
    b.c.set_source(g)
    b.c.paint()
    s.dazu(b, art=3, wirft=0, ganz=True, fein=.5)


@teil
def sonne1(s):
    d = .96
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), 420, W / 2 + wand(d), g)
    b.fl(kreis(606, 1012, 232, 220), ["#ff6a30", "#f8472a", "#e43322"])
    fasern(b, 41, 1.3)
    s.dazu(b, art=3, wirft=0)


@teil
def sichel4(s):
    b = Bogen(.96, 280, 290, 660, 670, 1.5)
    m, r1 = np.array([470, 480]), 136
    a = np.linspace(-1.9, 1.9, 80) + math.radians(140)
    aussen = m + r1 * np.stack([np.cos(a), np.sin(a)], 1)
    n = m - 58 * np.array([math.cos(math.radians(140)), math.sin(math.radians(140))])
    r2 = np.linalg.norm(aussen[0] - n)
    w = [math.atan2(*(q - n)[::-1]) % math.tau for q in (aussen[-1], aussen[0])]
    i = np.linspace(w[0], w[1] - (math.tau if w[1] > w[0] else 0), 80)
    b.fl(np.concatenate([aussen, n + r2 * np.stack([np.cos(i), np.sin(i)], 1)]), ["#ffffff", "#fff6d0"])
    fasern(b, 42, 1)
    s.dazu(b, art=3, wirft=0)


@teil
def mond8(s):
    b = Bogen(.96, 230, 470, 850, 1090, 1.3)
    k = kreis(540, 780, 262, 220)
    b.fl(k, ["#fffbe8", "#fff0bc", "#ffe08c"])
    with b.nur(k):
        for x, y, w, h in ((440, 700, 80, 58), (620, 640, 60, 46), (600, 860, 100, 66), (430, 860, 52, 40), (690, 760, 40, 50)):
            nebelband(b, y, h, x - w, x + w, "#e4bc64", .42, int(x))
    fasern(b, 41, 1.6)
    s.dazu(b, art=3, wirft=0)


@teil
def nebel(s, seed=1, hell="#ffffff"):
    d = .54
    b = Bogen(d, W / 2 - wand(d), 640, W / 2 + wand(d), 1260)
    r = np.random.default_rng(seed)
    nebelband(b, r.uniform(1090, 1130), 54, *((470, 1100) if seed % 2 else (-120, 520)), hell, .46, seed)
    nebelband(b, r.uniform(1150, 1180), 40, *((-120, 430) if seed % 2 else (520, 1100)), hell, .40, seed + 1)
    nebelband(b, r.uniform(760, 860), 36, *((560, 1130) if seed % 2 else (-150, 360)), hell, .28, seed + 4)
    fasern(b, 21, 1.4)
    s.dazu(b, wirft=.5)


# ---------------------------------------------------------------- Ferne Landschaften als Scherenschnitt
def bergzug(b, g, hoch, seed, c, zacken=3., breit=1.):
    x = np.linspace(-40, W + 40, 260)
    r = np.random.default_rng(seed)
    p = r.uniform(0, 6, 4)
    o = .5 + .28 * np.sin(x / W * zacken * 2 + p[0]) + .14 * np.sin(x / W * zacken * 5 + p[1]) + .05 * np.sin(x / W * zacken * 13 + p[2])
    o = g - hoch * np.clip(o, .06, 2) + nd.gaussian_filter1d(r.normal(size=260), 2) * 2
    b.fl(np.concatenate([np.stack([x, o], 1), [(W + 40, g + 8), (-40, g + 8)]]), c)
    return x, o


def laubbaum(b, x, g, h, c, seed, krone=None):
    r = np.random.default_rng(seed)
    b.zug([(x, g + 4), (x + r.uniform(-.06, .06) * h, g - h * .4), (x + r.uniform(-.1, .1) * h, g - h * .8)], [h * .07, h * .05, h * .02], c, n=6)
    for _ in range(9):
        w, q = r.uniform(0, math.tau), h * r.uniform(.14, .24)
        a = np.linspace(0, math.tau, 50, endpoint=False)
        b.fl(np.stack([x + .25 * h * math.cos(w) + q * np.cos(a) * (1 + .07 * np.sin(a * 9)), g - h * .74 + .19 * h * math.sin(w) + q * .8 * np.sin(a) * (1 + .07 * np.sin(a * 7))], 1), krone or c, 1 if not krone else .9)


def huette(b, x, g, k, c, licht="#ffe08a"):
    """Hütte mit Strohdach, im Fenster brennt Licht"""
    q = lambda *p: np.array(p) * k + [x, g]
    b.fl(q((-70, 4), (-70, -78), (70, -78), (70, 4)), c)
    b.fl(spline(q((-108, -66), (-60, -120), (-34, -166), (34, -166), (60, -120), (108, -66), (0, -76)), 6, True), c)
    b.fl(q((-42, -166), (42, -166), (36, -182), (-36, -182)), c)
    for u in (-50, 8):
        b.fl(q((u, -58), (u + 40, -58), (u + 40, -20), (u, -20)), licht)
        b.lin(q((u + 20, -58), (u + 20, -20)), 3 * k, c, 1, False)
        b.lin(q((u, -39), (u + 40, -39)), 3 * k, c, 1, False)


def pagode(b, x, g, k, c, licht="#ffe08a"):
    for i in range(5):
        y, w = g - (30 + i * 62) * k, (92 - i * 11) * k
        b.fl([(x - w * .52, y + 34 * k), (x - w * .52, y - 32 * k), (x + w * .52, y - 32 * k), (x + w * .52, y + 34 * k)], c)
        b.fl(spline([(x - w * 1.25, y - 14 * k), (x - w * .7, y - 28 * k), (x - w * .36, y - 50 * k), (x + w * .36, y - 50 * k), (x + w * .7, y - 28 * k), (x + w * 1.25, y - 14 * k), (x, y - 20 * k)], 6, True), c)
        b.fl([(x - 7 * k, y + 14 * k), (x - 7 * k, y - 10 * k), (x + 7 * k, y - 10 * k), (x + 7 * k, y + 14 * k)], licht)
    b.lin([(x, g - 310 * k), (x, g - 420 * k)], 6 * k, c, 1, False)
    for j in range(5):
        b.lin([(x - 10 * k, g - (330 + j * 14) * k), (x + 10 * k, g - (330 + j * 14) * k)], 4 * k, c, 1, False)


def palast(b, x, g, k, c, licht="#ffe08a"):
    """Halle mit geschwungenem Dach, hinter den Läden Licht"""
    q = lambda *p: np.array(p) * k + [x, g]
    b.fl(q((-230, 4), (-230, -26), (230, -26), (230, 4)), c)
    b.fl(q((-190, -20), (-190, -130), (190, -130), (190, -20)), licht)
    for u in range(-190, 200, 38):
        b.lin(q((u, -24), (u, -130)), 9 * k, c, 1, False)
    for v in (-52, -78, -104):
        b.lin(q((-190, v), (190, v)), 3 * k, c, 1, False)
    b.fl(np.concatenate([spline(q((-290, -118), (-220, -142), (-150, -196), (-126, -246)), 12), spline(q((126, -246), (150, -196), (220, -142), (290, -118)), 12)]), c)
    b.fl(q((-140, -238), (140, -238), (146, -262), (-146, -262)), c)
    for v in (-1, 1):
        b.fl(spline(q((v * 146, -240), (v * 162, -286), (v * 140, -276), (v * 128, -256)), 6, True), c)


@teil
def ferne(s, t, m):
    """Zwei Lagen Landschaft, die hintere heller"""
    vorn_, nah, fern, ganz = LICHT[t][3]
    for d, c in ((.64, nah), (.80, fern)):
        g, hinten = boden(d), d > .7
        b = Bogen(d, W / 2 - wand(d), 380, W / 2 + wand(d), g + 6, 1.4)
        L = LICHT[t][2][3]
        licht = ton(L, "#ffd060", .5)
        if m == 1:
            for i, (x0, x1, h, hoch) in enumerate(((-160, 430, 26, 130), (560, 1140, 34, 160)) if hinten else ((-160, 250, 40, 250), (690, 1140, 52, 300))):
                u = np.linspace(0, 1, 120)
                x, land = x0 + (x1 - x0) * u, g - h * np.sin(np.pi * u) ** .7 * (1 + .16 * np.sin(u * 9 + i))
                b.fl(np.concatenate([np.stack([x, land], 1), [(x1, g + 20), (x0, g + 20)]]), c)
                kiefernreihe(b, g - h * .75, x0 + (x1 - x0) * .10, x0 + (x1 - x0) * .92, hoch, c, 30 + i + int(d * 100), 40 if hinten else 58)
        elif m == 2:
            if hinten:
                bergzug(b, g, 230, 3, c, 2)
            else:
                ufer(b, g, -60, 470, 40, (c, c), 4)
                huette(b, 260, g - 34, .92, c, licht)
                for i, x in enumerate((150, 380)):
                    baumkahl(b, x, g - 30, 190 + i * 40, c, i)
                ufer(b, g, 690, 1100, 26, (c, c), 5)
        elif m == 3:
            if hinten:
                x, o = bergzug(b, g, 330, 8, c, 1.6)
                for i in range(0, 260, 9):
                    laubbaum(b, x[i], min(o[i] + 40, g), 90, c, i, ton(c, "#ffd0dc", .55))
            else:
                ufer(b, g, 560, 1120, 44, (c, c), 6)
                pagode(b, 750, g - 36, 1.0, c, licht)
                for i, x in enumerate((620, 680, 850)):
                    laubbaum(b, x, g - 30, 130 + 20 * (i % 2), c, i + 3, ton(c, "#ffc4d4", .5))
                ufer(b, g, -60, 330, 26, (c, c), 7)
        elif m == 4:
            if hinten:
                bergzug(b, g, 150, 5, c, 2)
                for i, x in enumerate((200, 300, 700, 780)):
                    laubbaum(b, x, g - 20, 170 + 30 * (i % 3), c, i)
            else:  # die Trommelbrücke von Kameido
                x = np.linspace(170, 806, 80)
                u = (x - 488) / 318
                o = g - 6 - 190 * np.sqrt(np.clip(1 - u ** 2 * .98, 0, 1))
                b.lin(np.stack([x, o], 1), 22, c, 1, False)
                b.lin(np.stack([x, o - 58], 1), 9, c, 1, False)
                b.lin(np.stack([x, o - 34], 1), 4, c, 1, False)
                for i in range(4, 80, 9):
                    b.lin([(x[i], o[i]), (x[i], o[i] - 68)], 9, c, 1, False)
                    b.fl(kreis(x[i], o[i] - 74, 7, 16), c)
                for i in (16, 28, 40, 52, 64):
                    b.lin([(x[i], o[i]), (x[i], g + 6)], 12, c, 1, False)
                ufer(b, g, -60, 230, 30, (c, c), 5)
                ufer(b, g, 750, 1100, 30, (c, c), 6)
        elif m == 5:
            if hinten:
                bergzug(b, g, 170, 12, c, 2)
                kiefernreihe(b, g - 30, 560, 1000, 160, c, 4, 50)
            else:
                r = np.random.default_rng(5)
                for i in range(90):
                    x = r.uniform(80, 330) if i % 2 else r.uniform(640, 900)
                    b.fl(schwert(x, g + 4, -90 + r.uniform(-9, 9), r.uniform(110, 300), 11, r.uniform(-.08, .08))[0].p, c)
        elif m == 6:
            if hinten:
                bergzug(b, g, 200, 21, c, 1.7)
                kiefernreihe(b, g - 30, 100, 480, 170, c, 9, 60)
            else:  # Steinlaterne am Teich, sie brennt
                ufer(b, g, -60, 420, 34, (c, c), 8)
                x, y = 250, g - 26
                for p in ([(-58, 0), (-44, -24), (44, -24), (58, 0)], [(-17, -20), (-13, -150), (13, -150), (17, -20)], [(-54, -148), (-34, -172), (34, -172), (54, -148)], [(-36, -170), (-36, -236), (36, -236), (36, -170)], [(-88, -228), (-40, -262), (-20, -290), (20, -290), (40, -262), (88, -228), (74, -222), (-74, -222)], [(-12, -288), (-16, -306), (0, -330), (16, -306), (12, -288)]):
                    b.fl(np.array(p) + [x, y], c)
                b.fl(np.array([(-22, -182), (-22, -226), (22, -226), (22, -182)]) + [x, y], licht)
                b.lin([(x, y - 180), (x, y - 228)], 4, c, 1, False)
                ufer(b, g, 640, 1100, 30, (c, c), 9)
                for i, (u, h) in enumerate(((700, 74), (770, 116), (850, 86))):
                    b.fl(spline([(u - h * .62, g), (u - h * .5, g - h * .6), (u - h * .1, g - h), (u + h * .4, g - h * .72), (u + h * .66, g)], 10), c)
        elif m == 7:
            x, o = bergzug(b, g, 260 if hinten else 120, 31 if hinten else 14, c, 1.4 if hinten else 2.4)
            if hinten:
                for i in range(20, 250, 17):
                    laubbaum(b, x[i], o[i] + 16, 60, c, i)
            else:
                huette(b, 300, float(np.interp(300, x, o)) + 14, .8, c, licht)
                laubbaum(b, 420, float(np.interp(420, x, o)) + 10, 150, c, 2)
        elif m == 8:
            bergzug(b, g, 210 if hinten else 130, 41 if hinten else 45, c, 1.1 if hinten else 1.8)
            if not hinten:
                r = np.random.default_rng(8)
                for _ in range(24):
                    papier(b, susuki(r.uniform(90, 890), g, r.uniform(120, 220), r.uniform(.1, .3), 6, r.choice([-1, 1])), alles=c)
        elif m == 9:
            if hinten:
                bergzug(b, g, 220, 52, c, 1.8)
            else:  # Bambushain
                r = np.random.default_rng(9)
                ufer(b, g, -60, 1100, 26, (c, c), 10)
                for x in list(r.uniform(100, 330, 7)) + list(r.uniform(690, 880, 7)):
                    h, n = r.uniform(460, 740), r.uniform(-20, 20)
                    for j in range(int(h / 74)):
                        u0, u1 = j * 74 / h, min(1, (j * 74 + 70) / h)
                        b.lin([(x + n * u0, g - 10 - h * u0), (x + n * u1, g - 10 - h * u1)], 13, c, 1, False)
                        if j > 2:
                            for w in r.uniform(-60, 240, 3):
                                b.fl(feder(x + n * u1, g - 10 - h * u1, w, r.uniform(44, 74), 11, .1), c)
        elif m == 10:
            x, o = bergzug(b, g, 420 if hinten else 150, 61 if hinten else 66, c, 1.5 if hinten else 2.2)
            for i in range(4, 256, 8 if hinten else 14):
                laubbaum(b, x[i], min(o[i] + 30, g), 84 if hinten else 150, c, i, ton(c, "#ffb060", .30))
        elif m == 11:
            if hinten:
                bergzug(b, g, 190, 71, c, 1.8)
            else:
                ufer(b, g, 610, 1100, 34, (c, c), 11)
                huette(b, 770, g - 28, 1.0, c, licht)
                ufer(b, g, -60, 300, 24, (c, c), 12)
                x = np.linspace(80, 330, 30)  # Steg
                b.lin(np.stack([x, np.full(30, g - 60)], 1), 10, c, 1, False)
                for u in range(100, 340, 46):
                    b.lin([(u, g + 4), (u, g - 82)], 8, c, 1, False)
        elif m == 12:
            if hinten:
                bergzug(b, g, 180, 81, c, 1.7)
                kiefernreihe(b, g - 30, 90, 420, 210, c, 12, 64)
            else:
                palast(b, 610, g - 8, 1.0, c, licht)
                kiefernreihe(b, g, 90, 300, 190, c, 14, 60)
                ufer(b, g, -60, 1100, 18, (c, c), 13)
        fasern(b, 31, 1)
        s.dazu(b, dick=.005 if not hinten else .004, wirft=.8)


def baumkahl(b, x, g, h, c, seed):
    """Kahler Baum im Winter"""
    r = np.random.default_rng(seed)

    def zweigt(p, w, l, k):
        e = p + l * np.array([math.cos(w), math.sin(w)])
        b.zug([p, (p + e) / 2 + r.uniform(-.06, .06, 2) * l, e], [k, k * .8, k * .6], c, n=5)
        if k > 1.6:
            for v in (-1, 1):
                zweigt(e, w + v * r.uniform(.28, .62), l * r.uniform(.62, .82), k * .62)
    zweigt(np.array([x, g + 4.]), -math.pi / 2 + r.uniform(-.1, .1), h * .34, h * .055)


# ---------------------------------------------------------------- Gedichtstreifen
BAND = {"rot": ("#ff5a40", "#e23a2c", "#c02a24"), "blau": ("#6a94f0", "#3f64cc", "#2a469c")}


@teil
def band(s, farbe, gedicht, x=400, y=770, h=900, b_=208, dreh=4, d=.26):
    """Der Streifen hängt vom Oberlicht und dreht sich sacht. In den ersten drei Monaten mit Gedicht"""
    b = Bogen(d, x - b_ * .95, 60, x + b_ * .95, y + h / 2 + 50)
    p = streifen(x, y, h, b_, dreh, .035)
    si, co = math.sin(math.radians(dreh)), math.cos(math.radians(dreh))
    kopf = np.array([x + si * h / 2, y - h / 2 * co])
    b.lin([(kopf[0], 60), kopf + [0, 26]], 5, "#ffe4a8", 1, False)
    b.fl(p, list(BAND[farbe]), ri=80)
    with b.nur(p):  # Wasserzeichen: Wellen, durch die mehr Licht kommt
        for j, v in enumerate(np.linspace(-.44, .44, 23)):
            for i in range(-3, 4):
                m = np.array([x - v * h * si + (i + .5 * (j % 2)) * 46, y + v * h])
                for q in (22, 15, 8):
                    a = np.linspace(math.pi, math.tau, 16)
                    b.lin(np.stack([m[0] + q * np.cos(a), m[1] + q * np.sin(a)], 1), 1.7, "#ffe0b0" if farbe == "rot" else "#d4e4ff", .20 if gedicht else .42, False)
    k = np.asarray(p)
    n = len(k) // 2
    l, r_ = k[:n], k[n:][::-1]
    u = (r_ - l) / np.linalg.norm(r_ - l, axis=1)[:, None]
    b.lin(np.concatenate([(l + u * 11)[1:n - 1], (r_ - u * 11)[1:n - 1][::-1]]), 3, "#ffe4a8", .9, zu=True)
    for t in schrift(gedicht, x, y + 6, h * .80, b_ * .76, dreh * .7) if gedicht else ():
        b.fl(t.p, "#1c1426")
    b.lin(p, 2.4, ton(BAND[farbe][2], DUNKEL, .45), zu=True)
    for v in (-1, 1):  # Schleife
        o = kopf + [0, 24]
        for c in (spline([o, o + [v * 40, -34], o + [v * 74, -14], o + [v * 48, 16], o], 12), spline([o, o + [v * 22, 34], o + [v * 40, 84]], 10)):
            b.lin(c, 6, "#ffe4a8", 1, False)
    b.fl(kreis(*(kopf + [0, 24]), 10, 20), "#ffe4a8")
    fasern(b, 24, .8)
    s.dazu(b, dick=.006, wirft=.8, licht=.82, gelenk=([(x - W / 2) * weit(d) / W, 0, -d], (0, 1, 0), 8, .9, 0))


# ---------------------------------------------------------------- Pflanzen: vorn als Scherenschnitt, dahinter in Farbe
HOLZ = ("#8a6858", "#644a4a", "#3c2e3c")
FORM = {2: (pflaumenbluete, "pflaume"), 3: (kirschbluete, "kirsche")}


def baum(b, aeste, farbe=HOLZ):
    alle = [rohr(p, w, 16, rund=True) for p, w in aeste]
    for f in alle:
        b.lin(f, 3, ton(farbe[-1], DUNKEL, .5), .9, zu=True)
    voll = np.concatenate(alle)
    for f in alle:
        b.pfad(f)
        b.farbe(list(farbe), 1, voll, 78)
        b.c.fill()
    r = np.random.default_rng(len(aeste))
    for p, w in aeste:  # Schlitze in der Rinde, durch die Licht kommt
        if max(w) < 30 or farbe[0] == farbe[-1]:
            continue
        c = spline(p, 26)
        q = senkrecht(c)
        for i in range(3, len(c) - 14, 5):
            k = np.interp(i / len(c) * (len(w) - 1), range(len(w)), w)
            if k > 20:
                v = r.uniform(-.34, .34)
                b.zug([c[j] + q[j] * k * v for j in range(i, i + int(r.integers(7, 13)), 3)], [.8, k * .045, .8], ton(farbe[0], "#ffd8a0", .34), .8, n=5)


def wurzeln(b, g, x, k, t, seed, x0=90, x1=890, farbe=HOLZ):
    """Der Fuß des Baums wird breiter, davor wächst Gras: So endet der Stamm am Ufer und geht nicht ins Spiegelbild über"""
    b.fl(spline([(x - k * 1.0, g + 2), (x - k * .66, g - k * .22), (x - k * .47, g - k * .8), (x - k * .42, g - k * 1.3), (x + k * .42, g - k * 1.3), (x + k * .48, g - k * .75), (x + k * .72, g - k * .2), (x + k * 1.05, g + 2)], 10), [(0, farbe[-1], 0), (.55, farbe[-1], 1), (1, farbe[-1], 1)])
    ufer(b, g + 8, x0, x1, 34, LICHT[t][4], seed, 1.5)


def bluetenast(b, m, aeste, bl, kn, seed, farben=None, alles=None):
    r = np.random.default_rng(seed)
    baum(b, aeste + [z for z in (zweig_zu(q[:2], aeste, 10, 5, .10, 280) for q in bl + kn) if z], (alles,) * 3 if alles else HOLZ)
    form, art = FORM[m]
    for x, y, w in kn:
        papier(b, knospe(x, y, r.uniform(14, 18), w, "pflaume"), (farben or {}) if m == 2 else {"pflaume": ("#ffc0cc", "#f07c94")}, 1.8, alles and ton(alles, "#ffffff", .12))
    for x, y, g in bl:
        papier(b, form(x, y, g, r.uniform(0, 72), neig(r.uniform(0, 180), r.uniform(.82, 1))), farben, 2, alles and ton(alles, "#ffffff", .12))


def tafel(d, y0=150, ueber=8):
    return Bogen(d, W / 2 - wand(d), y0, W / 2 + wand(d), boden(d) + ueber)


def P(d, *p, spiegel=False, kx=.84, ky=.80):
    """Punkte aus dem Feld 0 bis 976 × 380 bis 1790 in den Kasten: unten ist das Ufer"""
    g = boden(d) - 14
    return [((488 + ((W - q[0] if spiegel else q[0]) - 488) * kx), g + (q[1] - 1790) * ky, *q[2:]) for q in p]


@teil
def vorn(s, t, m, wo):
    """Scherenschnitt ganz vorn, damit man die Tiefe spürt. 0: Zweig oben rechts · 1: Busch unten links"""
    c = LICHT[t][3][0]
    d = (.13, .20)[wo]
    g = boden(d)
    b = Bogen(d, 440, 150, W / 2 + wand(d), 860) if wo == 0 else Bogen(d, W / 2 - wand(d), g - 470, 500, g + 6)
    r = np.random.default_rng(m * 2 + wo)
    hell = ton(c, "#ffffff", .12)
    if m == 1:
        if wo == 0:
            zweig(b, [(1050, 270), (930, 315), (810, 305), (690, 372)], [24, 18, 12, 6], c, 3, 82, .1, 10)
            zweig(b, [(960, 305), (890, 410), (846, 540)], [14, 10, 5], c, 5, 74, .35, 6)
        else:
            zweig(b, [(-30, g + 20), (60, g - 60), (140, g - 160), (166, g - 270)], [28, 20, 12, 6], c, 8, 78, .15, 9)
            zweig(b, [(40, g - 40), (160, g - 56), (270, g - 104)], [15, 11, 5], c, 9, 66, .3, 6)
    elif m in (2, 3):
        if wo == 0:
            bluetenast(b, m, [([(1050, 210), (930, 290), (800, 300), (680, 370)], [34, 24, 15, 6]), ([(900, 290), (880, 420), (800, 520)], [18, 12, 5])], [(680, 370, 44), (760, 300, 40), (840, 340, 42), (880, 440, 44), (800, 530, 42), (720, 440, 34)], [(640, 440, 130), (860, 560, 90)], m, None, c)
        else:
            bluetenast(b, m, [([(-20, g), (80, g - 120), (180, g - 210), (300, g - 230)], [40, 28, 16, 6]), ([(90, g - 130), (110, g - 260), (190, g - 350)], [20, 13, 5])], [(300, g - 230, 44), (220, g - 200, 40), (190, g - 350, 44), (120, g - 270, 40), (150, g - 150, 38), (260, g - 310, 34)], [(360, g - 190, 10), (240, g - 420, -70)], m + 5, None, c)
        ufer(b, g, -60, 330, 26, (c, c), m) if wo else None
    elif m == 4:
        for x, l in ((890, 420), (820, 560), (740, 330)):
            for w in (150, 30, 95):
                papier(b, fieder(x, 160, w + r.uniform(-12, 12), 130, 4, .40), alles=c)
            papier(b, glyzinie(x, 170, l, 34, r.uniform(-.04, .04)), alles=hell)
    elif m == 5:
        for i in range(34):
            papier(b, schwert(r.uniform(60, 420), g + 4, -90 + r.uniform(-14, 14), r.uniform(150, 420) * (1 - .3 * (i % 2)), 26, r.uniform(-.12, .12)), alles=(c, ton(c, "#ffffff", .06))[i % 2])
    elif m == 6:
        for x, y in ((90, 60), (190, 120), (280, 70), (130, 210), (250, 190), (360, 50)):
            for w in r.uniform(200, 340, 3):
                papier(b, rosenlaub(x, g - y, w, 140), alles=c)
        papier(b, pfingstrose(170, g - 300, 78, 20, None, 5), alles=hell)
        ufer(b, g, -60, 420, 30, (c, c), 6)
    elif m == 7:
        for p, n in (([(100, g), (120, g - 200), (220, g - 340), (350, g - 360)], 14), ([(60, g), (60, g - 240), (120, g - 400)], 13), ([(150, g), (230, g - 110), (380, g - 170)], 11)):
            papier(b, klee(p, n, 23, .5, -1), alles=c)
        ufer(b, g, -60, 420, 26, (c, c), 7)
    elif m == 8:
        for x, h, n in ((130, 430, .24), (190, 330, .30), (90, 340, .16), (240, 240, .30)):
            papier(b, susuki(x, g, h, n, 9, 1), alles=c)
        for i in range(16):
            papier(b, gras(r.uniform(60, 360), g + 4, -90 + r.uniform(-24, 24), r.uniform(130, 280), 15, r.uniform(-.3, .3)), alles=c)
        ufer(b, g, -60, 420, 22, (c, c), 8)
    elif m == 9:
        for x, y in ((90, 80), (160, 150), (240, 90), (110, 230), (320, 60), (210, 230)):
            for w in r.uniform(190, 350, 3):
                papier(b, kikulaub(x, g - y, w, 120), alles=c)
        for x, y, q in ((130, 320, 76), (260, 220, 64)):
            papier(b, chrysantheme(x, g - y, q, 8), alles=hell)
        ufer(b, g, -60, 420, 28, (c, c), 9)
    elif m == 10:
        if wo == 0:
            aeste = [([(1050, 210), (930, 280), (800, 290), (680, 360)], [34, 24, 15, 6]), ([(890, 290), (870, 420), (790, 520)], [18, 12, 5])]
            bl = [(680, 360), (740, 310), (800, 300), (860, 360), (880, 450), (790, 520), (840, 540), (720, 420)]
        else:
            aeste = [([(-20, g), (80, g - 120), (180, g - 210), (300, g - 230)], [40, 28, 16, 6]), ([(90, g - 130), (110, g - 260), (190, g - 350)], [20, 13, 5])]
            bl = [(300, g - 230), (230, g - 210), (190, g - 350), (120, g - 280), (150, g - 160), (260, g - 300), (90, g - 200)]
            ufer(b, g, -60, 330, 26, (c, c), 10)
        baum(b, aeste, (c,) * 3)
        for x, y in bl:
            for k in range(2):
                papier(b, ahornblatt(x + k * r.uniform(-30, 30), y + k * r.uniform(-10, 40), 58, r.uniform(20, 160)), alles=(c, hell)[k])
    elif m == 11:
        for x, l in ((890, 640), (820, 420), (740, 560), (640, 300)):
            papier(b, weide(x, 150, l, r.uniform(-.04, .04), 62), alles=c)
    elif m == 12:
        if wo == 0:
            for x, y, q, w in ((860, 300, 170, 120), (740, 230, 130, 70)):
                papier(b, paulownienblatt(x, y, q, w), alles=c)
        else:
            for x, y, q, w in ((110, 190, 170, 80), (260, 110, 150, 120), (350, 40, 110, 60)):
                papier(b, paulownienblatt(x, g - y, q, w), alles=c)
            ufer(b, g, -60, 420, 24, (c, c), 12)
    fasern(b, 3 + wo, .8)
    s.dazu(b, dick=.006, licht=-.9)


@teil
def treiben(s, t, d, was, n, seed):
    """Blütenblätter und Blätter, die durch den Kasten fallen"""
    b = Bogen(d, W / 2 - wand(d), 200, W / 2 + wand(d), boden(d) - 40)
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = b.kasten
    for i in range(n):
        x, y, w = r.uniform(x0 + 30, x1 - 30), r.uniform(y0 + 30, y1 - 30), r.uniform(0, 360)
        if was == "kirsche":
            b.fl(rund(x, y, w, r.uniform(20, 28), r.uniform(16, 22), .17, .12), ["#ffeef0", "#ffb4c4"], linie="#c8607c", b=1.2)
        else:
            papier(b, ahornblatt(x, y, r.uniform(34, 52), w), LAUB[("rot", "hell", "gold")[i % 3]], 1.6)
    s.dazu(b, wirft=.8, licht=.62)


def kiefer(b, aeste, lappen, seed):
    """Kiefer: Stamm und Fächer aus Nadeln, in drei Tönen Grün übereinander"""
    baum(b, aeste)
    r = np.random.default_rng(seed)
    for x, y, w, h in lappen:
        n = max(3, int(w / 26))
        for reihe, (c, dy) in enumerate((("#2c6a5c", .55), ("#4a9270", .2), ("#8cc484", -.15))):
            k = n - (reihe == 2)
            for i in range(k):
                u = (i + .5) / k * 2 - 1
                nadeln(b, x + u * w * .86, y + dy * h + h * .42 * u * u, h * r.uniform(.92, 1.12), c, 1, 15, -90 + u * 44, 150)


@teil
def kiefer1(s, v):
    d = (.30, .40, .40)[v]
    g = boden(d)
    b = tafel(d)
    if v == 0:  # Zweig von rechts oben
        kiefer(b, [([(850, 90), (820, 280), (720, 370), (600, 450)], [54, 42, 26, 8]), ([(790, 320), (780, 500), (700, 600)], [26, 18, 7]), ([(820, 270), (850, 560), (800, 780)], [30, 22, 7])],
               [(800, 330, 130, 72), (620, 440, 110, 62), (800, 520, 110, 62), (690, 610, 96, 56), (800, 760, 110, 62)], 5)
    else:
        sp = v == 1
        ufer(b, g + 8, 90, 890, 66, LICHT["1"][4], 3 + v)
        kiefer(b, [(P(d, (250, 1790), (300, 1430), (420, 1180), (380, 930), (520, 700), (640, 480), spiegel=sp), [120, 92, 76, 60, 42, 14]), (P(d, (410, 1160), (590, 1060), (760, 1080), (860, 1010), spiegel=sp), [48, 34, 22, 7]), (P(d, (388, 920), (270, 800), (200, 690), spiegel=sp), [34, 24, 7]), (P(d, (500, 730), (660, 720), (780, 640), spiegel=sp), [30, 20, 7])],
               P(d, (222, 660, 118, 74), (420, 560, 116, 70), (790, 600, 134, 78), (640, 430, 170, 96), (250, 950, 106, 64), (806, 970, 130, 76), (660, 1050, 110, 62), (560, 780, 96, 56), spiegel=sp), 7)
        wurzeln(b, g, P(d, (250, 0), spiegel=sp)[0][0], 116, "1", 6 + v)
    fasern(b, 13, .7)
    s.dazu(b, dick=.006, wirft=.86, licht=.52)


@teil
def kranich1(s):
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
        s.dazu(b, dick=.006, wirft=.86, licht=.62 if name == "rumpf" else .97)


@teil
def boote1(s):
    """Fischerboote kommen im ersten Licht heim"""
    d = .72
    g = boden(d)
    b = Bogen(d, 130, g - 330, 850, g + 4)
    c = LICHT["1"][3][1]
    for x, k in ((770, 1.0), (600, .66), (480, .5)):
        q = lambda *p: np.array(p) * k + [x, g]
        b.fl(np.concatenate([spline(q((-110, -34), (-60, 2), (60, 2), (128, -44)), 12), q((70, -22), (-70, -20))]), c)
        b.lin(q((4, -14), (4, -250)), 7 * k, c, 1, False)
        b.fl(np.concatenate([spline(q((-62, -240), (-84, -140), (-60, -48)), 10), spline(q((66, -48), (50, -140), (68, -240)), 10)]), ["#fff0dc", "#f4c8a8"], linie=c, b=3)
        for u in (-30, 4, 36):
            b.lin(q((u, -238), (u - 4, -48)), 1.8, c, .7, False)
        b.fl(q((84, -30), (84, -62), (96, -72), (106, -60), (106, -34)), c)  # einer sitzt am Ruder
        b.fl(kreis(*q((95, -80))[0], 11 * k, 16), c)
    fasern(b, 14, 1)
    s.dazu(b, dick=.004, wirft=.6)


@teil
def zug1(s):
    """Kraniche weit draußen, vor der Sonne"""
    d = .88
    b = Bogen(d, 380, 560, 900, 900)
    for x, y, k, w in ((640, 700, .125, 8), (742, 762, .100, 12), (560, 778, .088, 4)):
        for t in setze(kranichflug(), x, y, k, w + 18, um=(490, 740)):
            b.fl(t.p, "#4a3040")
    b.saum(.8, "#4a3040")
    s.dazu(b, wirft=.5)


# ---------------------------------------------------------------- 2 und 3: Pflaume und Kirsche
WEISSPFLAUME = {"pflaume": ("#fffaf0", "#f0d8d0"), "faden": "#d8a850", "staub": "#eab84c"}


@teil
def zweig23(s, m, v):
    """v 0: großer Baum von links · 1: großer Baum von rechts · 2: Zweig von rechts oben, neben dem Streifen · 3: Zweig mit Vogel (Februar)"""
    d = (.40, .40, .34, .38)[v]
    g = boden(d)
    b = tafel(d)
    farben = WEISSPFLAUME if (m, v) == (2, 1) else None
    if v < 2:
        sp = v == 0
        ufer(b, g + 8, 90, 890, 62, LICHT[str(m)][4], m + v)
        if m == 2:
            aeste = [((830, 1790), (800, 1420), (680, 1180), (760, 940), (640, 720), (470, 560)), ((700, 1190), (520, 1090), (330, 1120), (210, 1040)), ((740, 900), (850, 740), (820, 540), (880, 400)), ((660, 740), (560, 800), (420, 800), (320, 720)), ((620, 690), (660, 540), (600, 380))]
            w = [[104, 84, 70, 54, 36, 12], [44, 32, 20, 7], [34, 24, 16, 6], [26, 19, 12, 5], [22, 15, 6]]
            bl = [(460, 540, 54), (560, 620, 48), (600, 380, 52), (670, 500, 46), (890, 410, 50), (820, 570, 48), (310, 710, 52), (420, 820, 48), (520, 780, 42), (210, 1030, 52), (330, 1110, 48), (450, 1060, 46), (590, 1140, 44), (830, 720, 46), (720, 700, 42), (790, 1080, 44), (660, 950, 46), (380, 580, 44)]
            kn = [(520, 470, -120), (740, 420, -70), (260, 620, -110), (250, 1170, 160), (520, 990, -90), (930, 520, -40), (720, 320, -90), (400, 690, 200)]
        elif v == 0:
            aeste = [((820, 1790), (740, 1400), (600, 1160), (650, 930), (510, 720), (300, 620)), ((600, 1140), (420, 1060), (260, 1090), (130, 1000)), ((640, 900), (750, 760), (740, 560), (800, 430)), ((530, 750), (540, 560), (440, 400)), ((420, 660), (300, 800), (160, 800))]
            w = [[110, 86, 72, 56, 36, 10], [42, 30, 18, 6], [34, 24, 16, 6], [26, 17, 6], [20, 14, 6]]
            bl = [(290, 610, 50), (380, 640, 46), (200, 700, 48), (150, 800, 50), (280, 810, 48), (130, 990, 50), (240, 1080, 48), (360, 1060, 44), (440, 390, 50), (530, 470, 48), (480, 560, 44), (800, 430, 50), (730, 540, 48), (780, 680, 44), (670, 800, 42), (420, 520, 46), (640, 620, 48), (540, 860, 42), (410, 900, 44), (160, 1120, 44), (340, 730, 42), (660, 460, 42), (880, 560, 44), (580, 1000, 40)]
            kn = [(360, 330, -100), (230, 540, -130), (60, 900, -140), (850, 340, -60), (70, 720, -150), (560, 350, -80)]
        else:
            aeste = [((160, 1790), (260, 1440), (220, 1180), (360, 980), (330, 760), (420, 560)), ((230, 1160), (100, 1030), (60, 880)), ((350, 960), (520, 880), (680, 910), (820, 830)), ((340, 760), (200, 640), (190, 480)), ((390, 640), (540, 560), (640, 420))]
            w = [[104, 82, 68, 52, 36, 12], [34, 24, 8], [40, 28, 18, 6], [26, 18, 6], [26, 17, 6]]
            bl = [(420, 550, 50), (480, 480, 44), (640, 410, 50), (560, 540, 46), (190, 470, 50), (240, 600, 46), (130, 620, 44), (300, 520, 44), (60, 870, 48), (120, 990, 44), (820, 820, 50), (740, 890, 46), (640, 900, 46), (540, 850, 44), (450, 940, 42), (680, 780, 44), (420, 760, 44), (300, 880, 42), (640, 620, 44), (880, 920, 44), (520, 1000, 44), (330, 1080, 40), (760, 1000, 42)]
            kn = [(700, 330, -60), (360, 400, -110), (120, 380, -120), (900, 740, -30), (740, 560, -30), (30, 780, -120)]
        k = lambda q: P(d, *q, spiegel=sp and m == 3 and False)
        bluetenast(b, m, [(k(a), q) for a, q in zip(aeste, w)] if not (m == 2 and v == 1) else [(P(d, *a, spiegel=True), q) for a, q in zip(aeste, w)], P(d, *bl, spiegel=m == 2 and v == 1), P(d, *kn, spiegel=m == 2 and v == 1) if m == 3 or v == 0 else [(x, y, 180 - q) for x, y, q in P(d, *kn, spiegel=True)], 20 + m + v, farben)
        wurzeln(b, g, P(d, (aeste[0][0][0], 0), spiegel=m == 2 and v == 1)[0][0], w[0][0], str(m), 8 + v)
    elif v == 2:
        aeste = [([(860, 90), (830, 270), (730, 350), (600, 430)], [48, 38, 24, 8]), ([(800, 300), (800, 480), (710, 590)], [24, 16, 6]), ([(832, 260), (860, 520), (800, 760), (820, 900)], [28, 20, 12, 5])]
        bl = [(600, 430, 50), (670, 370, 44), (750, 350, 48), (720, 460, 44), (800, 480, 48), (710, 600, 50), (830, 400, 44), (860, 560, 48), (800, 690, 46), (780, 790, 48), (820, 910, 46), (640, 520, 42), (840, 640, 40)]
        bluetenast(b, m, aeste, bl, [(560, 500, 130), (660, 680, 120), (750, 880, 110), (640, 310, -110)], 30 + m)
    else:
        ufer(b, g + 8, 560, 930, 60, LICHT["2"][4], 12)
        aeste = [([(790, g), (770, 1230), (800, 1040), (830, 900)], [74, 60, 46, 34]), ([(796, 1070), (740, 1030), (620, 1010), (420, 1040), (230, 960)], [38, 33, 28, 19, 7]), ([(760, 1030), (690, 1140), (570, 1200), (460, 1190)], [24, 17, 12, 6]), ([(430, 1040), (340, 1130), (250, 1160)], [15, 11, 5]), ([(830, 1050), (820, 860), (760, 700), (780, 560)], [28, 20, 13, 5])]
        bl = [(230, 950, 50), (330, 1000, 46), (245, 1165, 48), (350, 1120, 42), (460, 1190, 50), (570, 1200, 44), (670, 1150, 46), (780, 560, 50), (740, 660, 44), (800, 760, 46), (840, 880, 42), (440, 980, 40), (700, 560, 42), (760, 930, 42)]
        bluetenast(b, m, aeste, bl, [(180, 880, -100), (530, 1280, 100), (700, 480, -120), (840, 480, -60), (390, 1250, 120)], 33)
        wurzeln(b, g, 790, 74, "2", 13, 560, 930)
        papier(b, setze(haltungen.grasmuecke("blick"), 470, 1022, 1.06, 0, True, um=(300, 420)), None, 2.6)
    fasern(b, 15, .7)
    s.dazu(b, dick=.006, wirft=.86, licht=.70)


@teil
def tuch3(s):
    """Der Vorhang des Blütenfests. Das Licht steht dahinter, und wer dort feiert, ist als Schatten darauf zu sehen"""
    d = .44
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), g - 640, W / 2 + wand(d), g + 6)
    ufer(b, g + 6, 60, 916, 30, LICHT["3"][4], 5)
    stangen = (134, 488, 842)
    o, h, n = g - 520, 440, 5
    for a, z in zip(stangen[:-1], stangen[1:]):
        for i in range(n):
            t = np.linspace(i / n, (i + 1) / n, 9)
            x, durch = a + (z - a) * t, 30 * 4 * t * (1 - t)
            unten = o + h + 7 * np.sin(x / 19) + durch * .3
            f = ("#ff6450", "#d83a34") if (i + (a != stangen[0])) % 2 == 0 else ("#fffaf2", "#f4e2d4")
            b.fl(np.concatenate([np.stack([x, o + durch], 1), np.stack([x, unten], 1)[::-1]]), list(f), linie=ton(f[1], DUNKEL, .4), b=1.8)
            b.fl(np.concatenate([np.stack([x, o + durch], 1), np.stack([x, o + durch + 100], 1)[::-1]]), ["#5a78d8", "#3a54ac"], linie="#26346c", b=1.8)
            if i % 2 == 0:
                m = (x[4], o + durch[4] + 50)
                for w in range(-90, 270, 72):
                    b.fl(rund(m[0] + 4 * math.cos(math.radians(w)), m[1] + 4 * math.sin(math.radians(w)), w, 34, 28, .17, .12), "#fff4ec")
    for x in stangen:
        b.lin([(x, o - 40), (x, g)], 13, "#4a3440", 1, False)
        b.fl(kreis(x, o - 48, 14, 24), "#ffd884")
    fasern(b, 16, .8)
    s.dazu(b, dick=.005, wirft=.86, licht=.42)
    d = .462  # die Feiernden: nur als Schatten zu sehen, und wenn man von oben hineinschaut
    g = boden(d)
    b = Bogen(d, 120, g - 400, 860, g + 6)
    c = "#3a2348"
    for x, k, v in ((300, 1.0, 1), (640, .94, -1), (760, .8, -1)):
        q = lambda *p: np.array(p) * [k * v, k] + [x, g]
        b.fl(spline(q((-96, 6), (-88, -60), (-50, -110), (-40, -190), (0, -222), (40, -196), (52, -120), (96, -58), (104, 6)), 10, True), c)
        b.fl(kreis(*q((6, -250))[0], 37 * k, 40, 1.12), c)
        b.fl(spline(q((-34, -262), (-40, -300), (-6, -312), (30, -290), (10, -270)), 8, True), c)
        b.fl(kreis(*q((-6, -318))[0], 17 * k, 24), c)
        b.zug(q((36, -170), (92, -150), (128, -188)), [26 * k, 20 * k, 13 * k], c)
        b.fl(q((108, -196), (152, -196), (142, -174), (118, -174)), c)  # Schale
    b.fl(spline([(470, g + 6), (462, g - 70), (478, g - 92), (478, g - 128), (498, g - 128), (498, g - 92), (514, g - 70), (506, g + 6)], 8, True), c)  # Flasche
    s.dazu(b, wirft=.95)


# ---------------------------------------------------------------- 4 April: Glyzinie
WEISSGLYZ = {"glyzinie": ("#ffffff", "#e4dcf8"), "glyzinie2": ("#d8ccf0", "#b0a0d8")}


@teil
def trauben4(s, v):
    d = (.24, .38, .56, .38)[v]
    b = Bogen(d, W / 2 - wand(d), 100, W / 2 + wand(d), 1290)
    r = np.random.default_rng(40 + v)
    tr = (((160, 520, 33), (255, 330, 30), (800, 620, 34), (705, 380, 30)), ((170, 640, 34), (290, 840, 36), (420, 600, 33), (550, 920, 37), (680, 700, 35), (800, 860, 36)),
          ((200, 600, 28), (310, 780, 30), (430, 640, 29), (560, 820, 31), (680, 640, 29), (790, 740, 30)), ((180, 880, 36), (310, 660, 34), (430, 780, 35), (560, 560, 33), (680, 860, 36), (800, 640, 34)))[v]
    y0 = 176
    b.fl(rohr([(40, y0 - 20), (300, y0 + 6), (560, y0 - 18), (950, y0 + 4)], [26, 30, 26, 30], 14), list(HOLZ))
    for i, (x, l, g) in enumerate(tr):
        for w, k in ((150 + r.uniform(-14, 14), 1.1), (32 + r.uniform(-14, 14), 1.0), (92 + r.uniform(-16, 16), .8)):
            papier(b, fieder(x, y0 + 6, w, 108 * k * g / 34, 4, .40), None, 2)
        papier(b, glyzinie(x, y0 + 20, l, g, r.uniform(-.05, .05)), WEISSGLYZ if (v == 3 and i % 2) else None, 1.8)
    fasern(b, 17, .6)
    s.dazu(b, dick=.005, wirft=.8, licht=(.62, .62, .34, .62)[v])


@teil
def flieger(s, d, y0, wer):
    """Kuckuck und Schwalbe: hängen an einem Faden und schwingen ein wenig"""
    b = Bogen(d, W / 2 - wand(d), y0, W / 2 + wand(d), y0 + 980)
    if wer == "kuckuck":
        papier(b, setze(haltungen.kuckuck(), 480, 830, .66, 16), {"koerper": ("#98a8cc", "#54648c"), "bauch": ("#fffaf0", "#eee4d4"), "auge": "#ffd850", "deck0": ("#a4b4d4", "#6c7ca4"), "deck1": ("#c0cce4", "#8c9cc0"), "schwanz": ("#66749c", "#3a4668")}, 2.6)
    else:
        papier(b, setze(schwalbe(), 470, 830, .80, 74, False, um=(440, 380)), {"hand": ("#4a5cac", "#26326c"), "arm": ("#566cc0", "#2f3f82"), "deck0": ("#6c84d4", "#4458a8"), "deck1": ("#8ca4ec", "#5a74c4"), "bug": ("#6c88d8", "#3c529c"), "schwanz": ("#3c4c98", "#222c60"), "koerper": ("#4a5cac", "#26326c"), "bauch": ("#fffaf2", "#f4e6cc"), "schnabel": ("#5a5060", "#2c2430")}, 2.6)
    fasern(b, 18, .6)
    s.dazu(b, dick=.005, wirft=.8, licht=.88, gelenk=([0, 0, -d], (0, 1, 0), 6, .8, 0))


# ---------------------------------------------------------------- 5 Mai: Schwertlilie
WEISSIRIS = {"iris": ("#ffffff", "#e4e4fc"), "dom": ("#ffffff", "#eef0ff"), "irisader": "#b8b4e8", "irisherz": ("#fafaff", "#dadcf8")}


@teil
def iris5(s, v):
    d = (.38, .38, .38, .60, .30)[v]
    g = boden(d)
    b = tafel(d)
    bl = (((560, 560, 100, 0), (740, 700, 96, 0), (400, 740, 98, 0), (260, 900, 92, 0), (640, 900, 92, 0)), ((420, 580, 100, 1), (250, 760, 96, 0), (590, 740, 96, 0), (760, 880, 94, 0), (440, 930, 90, 1)),
          ((250, 820, 92, 0), (380, 960, 86, 0), (700, 900, 94, 0), (820, 1010, 84, 0)), ((400, 560, 80, 0), (560, 640, 78, 0), (270, 660, 76, 0)), ((710, 800, 94, 0), (788, 940, 82, 0)))[v]
    r = np.random.default_rng(50 + v)
    xs = [q[0] for q in bl]
    x0, x1 = (min(xs) - 90, max(xs) + 90) if v != 4 else (745, 880)
    oben = min(q[1] for q in bl)
    for i in range(26 if v != 4 else 9):
        x = x0 + (x1 - x0) * (i + .5) / (26 if v != 4 else 9) + r.uniform(-10, 10)
        o = oben + 130 + r.uniform(0, 240)
        papier(b, schwert(x, g + 6, -90 + r.uniform(-5, 5), g - o, 38 * r.uniform(.8, 1.1), r.uniform(-.06, .06), .86 if r.random() < .16 else None), {"schwert": (("#7cc88a", "#2f7a68"), ("#a4d88c", "#4a9470"), ("#5cb0a4", "#24686c"))[i % 3]}, 2)
    for x, y, q, w in bl:
        b.fl(rohr([(x + r.uniform(-12, 12), g + 6), (x + 4, (y + g) / 2), (x, y + q * .3)], [13, 11, 9], 10), ["#a4d884", "#5a9a64"], ri=0, linie="#2f6050", b=1.6)
        papier(b, irisbluete(x, y, q, r.uniform(-6, 6)), WEISSIRIS if w else None, 2.2)
    if v < 2:
        x, y = bl[1][0] + 100, bl[1][1] - 20
        b.fl(rohr([(x - 6, g + 6), (x, y)], [11, 8], 6), ["#a4d884", "#5a9a64"], ri=0, linie="#2f6050", b=1.6)
        b.fl(feder(x, y + 14, -90, 92, 28, 0, .8), ["#8a92f4", "#4a50c0"], linie="#2a2e74", b=1.8)
        b.fl(feder(x + 3, y + 24, -86, 54, 20, .1, .8), ["#b4e08c", "#5a9a68"], linie="#2f6050", b=1.6)
    fasern(b, 19, .6)
    s.dazu(b, dick=.006, wirft=.84, licht=.44 if v == 3 else .64)


@teil
def bruecke5(s):
    """Yatsuhashi: drei Bohlen knapp über dem Wasser, die im Zickzack nach hinten führen; ihre Pfähle ragen heraus"""
    c = ("#c8a07c", "#8a6450", "#5a4244")
    for i, (d, x0, x1, hoch) in enumerate(((.34, 90, 470, 56), (.45, 390, 740, 62), (.56, 660, 900, 68))):
        g = boden(d)
        b = Bogen(d, max(x0 - 20, W / 2 - wand(d)), g - hoch - 170, min(x1 + 20, W / 2 + wand(d)), g + 6)
        for j in range(2):
            y = g - hoch - 34 + j * 26
            b.fl([(x0, y), (x1, y), (x1, y + 25), (x0, y + 25)], list(c[j:j + 2]), linie="#33262e", b=2)
            for k in range(3):
                b.lin([(x0 + 12 + 40 * k, y + 7 + k * 5), (x1 - 50 + 14 * k, y + 7 + k * 5)], 1.2, "#5a4244", .6, False)
        for x in (x0 + 46, x1 - 46):
            b.fl([(x - 12, g - hoch - 116), (x + 12, g - hoch - 116), (x + 12, g + 6), (x - 12, g + 6)], [c[0], c[1], c[2]], ri=0, linie="#33262e", b=1.8)
            b.fl(kreis(x, g - hoch - 116, 12.5, 24, .4), "#e4c49c", linie="#33262e", b=1.6)
        fasern(b, 20 + i, .8)
        s.dazu(b, dick=.016, wirft=.86, licht=.40)


# ---------------------------------------------------------------- 6 Juni: Pfingstrose
WEISSROSE = {"rose0": ("#ffe4dc", "#eab8b0"), "rose1": ("#fff0ea", "#f6d0c8"), "rose2": ("#fffaf4", "#fae4da"), "rose3": ("#fff8dc", "#fbe8b0")}
ROSAROSE = {"rose0": ("#fa9cb8", "#e0688c"), "rose1": ("#ffb4c8", "#ee84a4"), "rose2": ("#ffd0dc", "#f8a8bc"), "rose3": ("#ffecec", "#ffc8d0")}


@teil
def rosen6(s, v):
    d = (.40, .40, .34, .48)[v]
    g = boden(d)
    b = tafel(d)
    bl = (((420, 520, 150, 0), (680, 660, 128, 2), (270, 800, 122, 1), (560, 900, 134, 0), (770, 990, 104, 1)), ((580, 510, 150, 1), (320, 640, 130, 2), (730, 780, 130, 0), (440, 890, 126, 1), (240, 1000, 106, 0)),
          ((720, 940, 130, 0), (520, 1100, 112, 1), (270, 1110, 104, 2)), ((290, 760, 96, 0), (560, 820, 92, 2), (752, 700, 92, 1)))[v]
    r = np.random.default_rng(60 + v)
    ufer(b, g + 8, 90, 890, 56, LICHT["6"][4], v)
    for x, y, q, _ in bl:
        mx = 488 + (x - 488) * .7
        b.fl(rohr([(mx, g), ((x + mx) / 2, (y + g) / 2), (x, y)], [18, 15, 11], 12), ["#94ac64", "#5c7c48"], ri=0, linie="#33503c", b=1.6)
        for w in (28, 92, 154, 205, -24):
            a = math.radians(w + r.uniform(-14, 14))
            papier(b, rosenlaub(x + q * .55 * math.cos(a), y + q * .55 * math.sin(a), math.degrees(a), q * r.uniform(1.0, 1.2)), None, 2)
        for j in range(3):
            u = .28 + j * .24
            for w in (18, 162):
                papier(b, rosenlaub(x + (mx - x) * u, y + (g - y) * u, w + r.uniform(-18, 18), 124 * r.uniform(.85, 1.1)), None, 2)
    for i, (x, y, q, f) in enumerate(bl):
        papier(b, pfingstrose(x, y, q, r.uniform(0, 60), ((1, 0), (0, .92)), 60 + v * 5 + i), (None, WEISSROSE, ROSAROSE)[f], 2)
    ufer(b, g + 8, 90, 890, 34, LICHT["6"][4], v + 5, 1.4)
    fasern(b, 22, .6)
    s.dazu(b, dick=.006, wirft=.86, licht=.42 if v == 3 else .64)


HELLFALTER = {"falter": ("#ffffff", "#e4ecfa"), "falter2": ("#cce0fa", "#8cb0ec"), "falterauge": "#f05a3c"}


@teil
def schmetterling(s, x, y, d, k, dreh, hell, spaeter):
    """Zwei Flügelhälften, die schräg im Raum stehen und langsam schlagen, davor der Leib"""
    f = HELLFALTER if hell else {}
    g = weit(d) / W
    ort = np.array([(x - W / 2) * g, (y - H / 2) * g, -d])
    a = math.radians(dreh)
    achse, rechts = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
    b = Bogen(d, x - k * 1.2, y - k * 1.2, x + k * 1.2, y + k * 1.2)
    papier(b, [t for t in setze(falter(), x, y, k, dreh) if t.art in ("leib", "fuehler", "staub")], f, 1.8)
    pl = [np.array(q, float) for q in b.platz()]
    pl[0][2] += .012
    s.dazu(b, pl, wirft=.5, licht=.6)
    for v in (-1, 1):
        t = [q for q in setze(falter(), 0, 0, k) if q.art in ("falter", "falter2", "falterfleck", "falterauge") and np.sign(np.mean(np.asarray(q.p)[:, 0])) == v]
        kasten_ = (-4, -k * 1.02, k * 1.1, k * 1.1) if v > 0 else (-k * 1.1, -k * 1.02, 4, k * 1.1)
        b = Bogen(0, *kasten_, 1.7)
        papier(b, t, f, 2.2)
        w = math.radians(30 * v)
        e1 = rechts * math.cos(w) + np.array([0, 0, 1]) * math.sin(w)
        s.dazu(b, (ort + e1 * (kasten_[0] + kasten_[2]) / 2 * g + achse * (kasten_[1] + kasten_[3]) / 2 * g, e1 * (kasten_[2] - kasten_[0]) * g, achse * (kasten_[3] - kasten_[1]) * g), dick=.004, wirft=.7, gelenk=(ort, achse, -20 * v, 2.6 + spaeter * .3, spaeter), ganz=True, licht=.78)


# ---------------------------------------------------------------- 7 Juli: Buschklee
@teil
def klee7(s, v):
    d = (.40, .40, .34, .52)[v]
    g = boden(d)
    b = tafel(d)
    ufer(b, g + 8, 90, 890, 28, LICHT["7"][4], v + 2)
    ruten = (([(300, g), (260, 1010), (400, 640), (600, 520)], 24, 1), ([(340, g), (420, 1080), (600, 820), (800, 800)], 21, 1), ([(270, g), (190, 900), (230, 560), (330, 360)], 21, -1), ([(390, g), (500, 1200), (660, 1060), (820, 1060)], 16, 1), ([(250, g), (180, 1150), (130, 980)], 12, 1)), \
            (([(690, g), (720, 1000), (580, 640), (370, 540)], 24, -1), ([(640, g), (570, 1080), (390, 840), (190, 830)], 21, -1), ([(720, g), (800, 900), (770, 560), (650, 350)], 21, 1), ([(600, g), (480, 1210), (320, 1070), (160, 1080)], 16, -1), ([(740, g), (820, 1150), (850, 980)], 12, -1)), \
            (([(850, g), (830, 1080), (700, 900), (540, 900)], 15, -1), ([(790, g), (720, 1240), (600, 1180), (480, 1210)], 12, -1), ([(870, g), (870, 1000), (800, 700)], 14, 1)), (([(200, g), (180, 1000), (300, 740), (500, 700)], 17, 1), ([(780, g), (820, 980), (730, 700), (560, 600)], 17, -1))
    for p, n, seite in ruten[v]:
        papier(b, klee(p, n, 26 if v < 2 else 23, .5, seite), None, 1.8)
    r = np.random.default_rng(70 + v)
    for x in ((196, 260, 340, 430, 540, 650, 740, 786), (190, 250, 330, 440, 560, 650, 740, 786), (806,), (210, 770))[v]:  # unten ist er dicht belaubt
        for w in (-40, 4, 44):
            papier(b, klee([(x, g), (x + w * .4, g - 90), (x + w * 1.8, g - r.uniform(110, 230))], 8, 24, .12, 1 if w > 0 else -1), None, 1.8)
    ufer(b, g + 8, 90, 890, 34, LICHT["7"][4], v + 5, 1.4)
    fasern(b, 23, .6)
    s.dazu(b, dick=.005, wirft=.84, licht=.40 if v == 3 else .62)


@teil
def tier(s, wer):
    """Wildschwein und Hirsch am Ufer"""
    d = .44
    g = boden(d)
    b = tafel(d)
    t = {"eber": "7", "hirsch": "10"}[wer]
    ufer(b, g + 8, 60, 916, 56, LICHT[t][4], 9, 1.4)
    if wer == "eber":
        e, f = haltungen.eber("ruht"), haltungen.frischling()
        papier(b, setze(e, 460, g - 30, .76, 0, False, um=fuss(e)), None, 2.6)
        for x, y, k in ((400, g - 10, .25), (600, g - 2, .27)):  # die Frischlinge davor
            papier(b, setze(f, x, y, k, 0, x < 500, um=fuss(f)), {"streifhell": "#ffdca0"}, 1.8)
    else:
        papier(b, setze(haltungen.hirsch("aest"), 548, g - 34, .74, 0, False, um=(440, 1030)), None, 2.6)
    fasern(b, 24, .6)
    s.dazu(b, dick=.007, wirft=.88, licht=.62)


# ---------------------------------------------------------------- 8 August: Chinaschilf
@teil
def schilf8(s, v):
    d = (.34, .34, .34)[v]
    g = boden(d)
    b = tafel(d)
    r = np.random.default_rng(80 + v)
    ufer(b, g + 8, 90, 890, 62, LICHT["8"][4], v + 3)
    halme = (((250, 380, .30), (330, 520, .26), (640, 330, -.20), (760, 470, -.28), (820, 330, -.2), (180, 520, .16)), ((230, 780, .28), (330, 560, .24), (430, 900, .22), (560, 680, .16), (680, 480, -.18), (300, 980, .20)), ((760, 800, -.28), (660, 960, -.22), (560, 720, -.2), (440, 560, -.18), (810, 560, -.26), (300, 420, .2)))[v]
    for i in range(34):
        x = r.uniform(110, 880)
        papier(b, gras(x, g + 4, -90 + r.uniform(-18, 18), r.uniform(200, 460) * (.7 if v == 0 else 1), 17, r.uniform(-.26, .26)), {"gras": (("#c8c078", "#7c8448"), ("#90b484", "#447860"), ("#e0c070", "#987844"))[i % 3]}, 1.6)
    for x, h, n in halme:
        papier(b, susuki(x, g, h, abs(n), 9, 1 if n > 0 else -1), None, 1.8)
    ufer(b, g + 8, 90, 890, 36, LICHT["8"][4], v + 6, 1.4)
    fasern(b, 25, .6)
    s.dazu(b, dick=.005, wirft=.8, licht=.78)


@teil
def gaense8(s):
    """Drei Wildgänse ziehen über den See"""
    for i, (x, y, d, k) in enumerate(((330, 880, .42, .62), (610, 640, .50, .54), (290, 430, .58, .40))):
        b = Bogen(d, W / 2 - wand(d), y - 460, W / 2 + wand(d), y + 400, 1.5)
        papier(b, setze(gans(i % 2), x, y, k, 0, True, um=(440, 380)), {"hand": ("#7c6c74", "#4a4050"), "arm": ("#988890", "#5c5060"), "deck0": ("#c0b0a8", "#94848c"), "deck1": ("#dccec0", "#b0a0a0"), "bug": ("#f0e4d4", "#ccbcb4"), "koerper": ("#c4b0a0", "#907c80"), "bauch": ("#fff4e4", "#e4d4c4"), "schwanz": ("#7c6c74", "#4a4050"), "hals": ("#a08c84", "#6c5c64"), "kopf": ("#907c78", "#5c4e58"), "schnabel": ("#ffb84c", "#e0863c")}, 2.2)
        fasern(b, 26 + i, .6)
        s.dazu(b, dick=.005, wirft=.8, licht=.70, gelenk=([(x - W / 2) * weit(d) / W, 0, -d], (0, 1, 0), 5, .7, i * 1.3))


# ---------------------------------------------------------------- 9 September: Chrysantheme
KIKU = {"gelb": {"kiku0": ("#ffd050", "#eca42c"), "kiku1": ("#ffde6c", "#f6b83c"), "kiku2": ("#ffe890", "#fccc58"), "kiku3": ("#fff4c0", "#ffdc80")}, "weiss": {},
        "rot": {"kiku0": ("#f05a48", "#b83034"), "kiku1": ("#f8705a", "#cc3e3a"), "kiku2": ("#ff9070", "#e25448"), "kiku3": ("#ffbc8c", "#f07450")}}


@teil
def kiku9(s, v):
    d = (.38, .38, .32, .48)[v]
    g = boden(d)
    b = tafel(d)
    bl = (((440, 510, 140, "weiss"), (680, 660, 122, "gelb"), (260, 730, 120, "rot"), (500, 850, 126, "gelb"), (740, 940, 108, "weiss")), ((560, 510, 140, "rot"), (310, 640, 124, "gelb"), (740, 730, 120, "weiss"), (460, 860, 124, "weiss"), (250, 960, 108, "rot")),
          ((770, 880, 112, "gelb"), (690, 1070, 96, "weiss"), (830, 1150, 84, "rot")), ((250, 800, 92, "rot"), (560, 860, 88, "gelb"), (760, 760, 90, "weiss")))[v]
    r = np.random.default_rng(90 + v)
    ufer(b, g + 8, 600 if v == 2 else 90, 930 if v == 2 else 890, 56, LICHT["9"][4], v)
    for x, y, q, _ in bl:
        mx = 488 + (x - 488) * (.9 if v == 2 else .75)
        b.fl(rohr([(mx, g), ((x + mx) / 2, (y + g) / 2), (x, y)], [16, 13, 10], 12), ["#94ac64", "#5c7c48"], ri=0, linie="#33503c", b=1.6)
        n = max(1, int((g - y - q) / 88))
        for i in range(n):
            u = (q * .9 + 88 * (i + .5)) / (g - y)
            for t in (1, -1):
                papier(b, kikulaub(x + (mx - x) * u, y + (g - y) * u, 90 - t * r.uniform(58, 98), 132 * r.uniform(.85, 1.1)), None, 2)
    for x, y, q, f in bl:
        papier(b, chrysantheme(x, y, q, r.uniform(0, 18), ((1, 0), (0, .94))), KIKU[f], 2)
    ufer(b, g + 8, 600 if v == 2 else 90, 930 if v == 2 else 890, 34, LICHT["9"][4], v + 5, 1.4)
    fasern(b, 27, .6)
    s.dazu(b, dick=.006, wirft=.86, licht=.42 if v == 3 else .66)


@teil
def schale9(s):
    """Die rote Lackschale treibt auf dem Wasser"""
    d = .46
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), g - 360, W / 2 + wand(d), g + 6)
    x, y = 356, g - 140
    papier(b, schale(x, y, 238), {"schale": ("#ff5a44", "#c02c2c"), "schale2": ("#d03a30", "#841c20"), "fussring": ("#c83430", "#701618"), "schaleinnen": ("#d83c30", "#ff7054"), "sake": ("#fffcf0", "#f8e8bc")}, 3)
    for t in schrift("kotobuki", x, y + 16, 146, 154):
        b.fl(np.asarray(t.p) * [1, .60] + [0, (y + 16) * .40], "#d08c24")
    fasern(b, 28, .5)
    s.dazu(b, dick=.012, wirft=.9, licht=.78)


# ---------------------------------------------------------------- 10 Oktober: Ahorn
LAUB = {"rot": {}, "hell": {"ahorn": ("#ff9c50", "#ec6830")}, "gold": {"ahorn": ("#ffd868", "#f0a83c"), "rippe": "#fff6d0"}, "gruen": {"ahorn": ("#c4cc68", "#8c9c48")}}


@teil
def ahorn10(s, v):
    d = (.40, .40, .34, .52)[v]
    g = boden(d)
    b = tafel(d)
    if v < 2:
        sp = v == 0
        aeste = [((200, 1790), (260, 1420), (400, 1180), (350, 950), (500, 740), (700, 620)), ((400, 1150), (590, 1060), (760, 1080), (860, 1000)), ((360, 920), (240, 790), (250, 600), (190, 470)), ((480, 770), (470, 580), (570, 420))]
        w = [[112, 88, 74, 58, 38, 11], [44, 31, 20, 7], [36, 25, 16, 6], [26, 17, 6]]
        bl = [(700, 610, 80), (600, 700, 74), (790, 760, 78), (860, 990, 80), (740, 1070, 76), (620, 1060, 70), (570, 420, 80), (470, 520, 74), (190, 460, 78), (260, 600, 74), (220, 780, 72), (350, 700, 70), (690, 480, 74), (820, 880, 70), (560, 890, 72), (340, 420, 72), (870, 640, 70), (520, 1190, 68), (120, 640, 70), (440, 660, 66), (640, 820, 66)]
        aeste, bl = [(P(d, *a, spiegel=sp), q) for a, q in zip(aeste, w)], P(d, *bl, spiegel=sp)
        ufer(b, g + 8, 90, 890, 62, LICHT["10"][4], v)
    elif v == 2:
        aeste = [([(860, 90), (830, 270), (730, 350), (600, 430)], [48, 38, 24, 8]), ([(800, 300), (800, 480), (710, 590)], [24, 16, 6]), ([(832, 260), (860, 520), (800, 760), (820, 900)], [28, 20, 12, 5])]
        bl = [(600, 430, 78), (680, 370, 72), (760, 350, 74), (720, 460, 70), (800, 490, 74), (710, 600, 78), (830, 400, 70), (860, 570, 72), (800, 690, 74), (780, 800, 72), (820, 910, 72)]
    else:
        aeste = [([(810, g), (780, 1050), (820, 850), (740, 660)], [66, 50, 36, 11]), ([(790, 960), (660, 860), (580, 860)], [26, 17, 6])]
        bl = [(740, 650, 60), (680, 730, 56), (800, 720, 58), (830, 840, 56), (580, 860, 58), (660, 850, 54), (770, 860, 52), (700, 600, 54), (620, 780, 52), (840, 600, 54)]
        ufer(b, g + 8, 500, 930, 54, LICHT["10"][4], v)
    r = np.random.default_rng(100 + v)
    baum(b, aeste + [z for z in (zweig_zu(q[:2], aeste, 9, 4, .10, 280) for q in bl) if z])
    if v != 2:
        wurzeln(b, g, aeste[0][0][0][0], aeste[0][1][0], "10", 6 + v, *((90, 890) if v < 2 else (500, 930)))
    for i, (x, y, q) in enumerate(bl):
        for k in range(4 if v < 2 else 3):
            w = r.uniform(30, 150) if k == 0 else r.uniform(-30, 210)
            papier(b, ahornblatt(x + (k > 0) * r.uniform(-56, 56), y + (k > 0) * r.uniform(-34, 60), q * (1.14 - .13 * k), w), LAUB[("rot", "hell", "rot", "gold", "rot", "gruen", "hell")[(i * 3 + k) % 7]], 1.8)
    fasern(b, 29, .6)
    s.dazu(b, dick=.006, wirft=.4 if v == 3 else .86, licht=.40 if v == 3 else .62)


# ---------------------------------------------------------------- 11 November: Weide im Regen
@teil
def weide11(s, v):
    """0: ringsum · 1: der ganze Baum am rechten Ufer · 2: nur links und rechts, dahinter"""
    d = (.36, .42, .56)[v]
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), 100, W / 2 + wand(d), g + 8)
    r = np.random.default_rng(110 + v)
    zw = (((130, 760), (210, 560), (300, 420), (600, 420), (700, 640), (780, 900), (850, 760)), ((160, 620), (260, 820), (360, 660), (460, 940), (560, 760), (850, 700)), ((150, 700), (240, 560), (760, 620), (830, 820)))[v]
    if v == 1:
        ufer(b, g + 8, 430, 930, 66, LICHT["11"][4], 2)
        baum(b, [([(720, g), (700, 1100), (740, 800), (660, 500), (500, 260), (200, 170)], [96, 74, 60, 46, 28, 10]), ([(690, 560), (800, 360), (860, 190)], [32, 22, 9])])
        wurzeln(b, g, 720, 96, "11", 5, 430, 930)
    else:
        b.fl(rohr([(40, 160), (300, 178), (640, 150), (960, 180)], [14, 22, 30, 44], 14), list(HOLZ))
    for x, l in zw:
        papier(b, weide(x, 170, l, r.uniform(-.05, .05), (70, 68, 56)[v]), None, 1.6)
    fasern(b, 30, .6)
    s.dazu(b, dick=.005, wirft=.8, licht=(.56, .56, .28)[v])


@teil
def regen11(s, d, farbe, dicht, schraeg=.08):
    """Regen aus feinen Strichen, zieht nach unten; oben und unten passt der Bogen an sich selbst"""
    b = Bogen(d, W / 2 - wand(d), 40, W / 2 + wand(d), boden(d))
    r = np.random.default_rng(int(d * 100))
    x0, y0, x1, y1 = b.kasten
    for _ in range(dicht):
        x, y, l = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(80, 200)
        for v in (0, y0 - y1):
            b.lin([(x, y + v), (x - l * schraeg, y + v + l)], r.uniform(1.4, 2.4), farbe, .55, False)
    s.dazu(b, art=6, wirft=0, licht=.55, ganz=True, fein=.8)


@teil
def dichter11(s):
    d = .44
    g = boden(d)
    b = tafel(d)
    ufer(b, g + 8, 280, 930, 48, LICHT["11"][4], 4, 1.3)
    papier(b, setze(haltungen.dichter("steht", 14), 540, g - 30, .84, 0, False, um=(330, 1026)), None, 2.6)
    fasern(b, 31, .5)
    s.dazu(b, dick=.007, wirft=.88, licht=.72)


@teil
def frosch11(s):
    d = .32
    g = boden(d)
    b = Bogen(d, W / 2 - wand(d), g - 420, 560, g + 6)
    c = LICHT["11"][3]
    f = spline([(90, g + 8), (110, g - 60), (190, g - 96), (300, g - 88), (370, g - 40), (390, g + 8)], 12)
    b.fl(f, ["#8cacb0", "#547880", "#34525c"], linie="#24404a", b=2)
    for p in (((190, g - 96), (210, g - 50), (190, g)), ((300, g - 88), (290, g - 40), (330, g)), ((210, g - 50), (250, g - 36), (290, g - 40))):
        b.zug(p, [4, 3, 1.4], "#24404a", .7)
    f = haltungen.frosch()
    papier(b, setze(f, 236, g - 84, .62, 0, False, um=fuss(f)), None, 2.4)
    fasern(b, 32, .5)
    s.dazu(b, dick=.007, wirft=.88, licht=.76)


@teil
def blitz11(s):
    """Der Blitz ist die Lampe"""
    b = Bogen(.96, 200, 330, 800, 1240, 1.2)
    p = np.array([(610, 350), (400, 760), (520, 744), (330, 1080), (450, 1062), (280, 1236), (640, 980), (520, 1000), (710, 690), (590, 706), (770, 350)], float)
    b.fl(p, ["#ffffff", "#fff2b8", "#ffd45c"])
    s.dazu(b, art=3, wirft=0)


@teil
def wolken11(s, i):
    d = (.30, .70)[i]
    b = Bogen(d, W / 2 - wand(d), 120, W / 2 + wand(d), 700)
    c = (("#4a2440", "#241026"), ("#6c2c40", "#381830"))[i]
    r = np.random.default_rng(i + 4)
    for k, (x, y, w, h) in enumerate((((200, 250, 260, 96), (520, 220, 260, 84), (790, 290, 220, 100), (120, 380, 150, 70)), ((300, 420, 260, 90), (680, 400, 260, 100), (840, 520, 170, 80)))[i]):
        a = np.linspace(0, math.tau, 200, endpoint=False)
        n = 4 + int(w / 56)
        p = np.stack([x + w * (.86 + .16 * np.abs(np.sin(a * n / 2 + k))) * np.cos(a), y + h * (.84 + .22 * np.abs(np.sin(a * n / 2 + k))) * np.sin(a)], 1)
        b.fl(p, list(c), linie="#c87850", b=2)
        with b.nur(p):
            for j in range(3):
                t = np.linspace(0, 1, 60)
                cx, cy, q = x + (j - 1) * w * .52, y + 8 * (j % 2), h * .52
                b.lin(np.stack([cx + q * t * np.cos(t * 8 + j), cy + q * t * np.sin(t * 8 + j)], 1), 2.6, "#c87850", .8, False)
    fasern(b, 33 + i, 1)
    s.dazu(b, dick=.006, wirft=.8, licht=(.30, .16)[i])


@teil
def trommeln11(s):
    """Fünf Trommeln am Bogen, mit denen der Donnergott den Donner macht: Sie hängen unter den Wolken, der Blitz fährt zwischen ihnen hinunter"""
    d = .50
    b = Bogen(d, W / 2 - wand(d), 480, W / 2 + wand(d), 1290)
    x, y, q = 488, 850, 292
    ring = [(x + q * math.cos(a), y + q * math.sin(a)) for a in np.radians(np.linspace(-32, 212, 120))]
    b.lin(ring, 28, "#741a20", 1, False)
    b.lin(ring, 21, "#f0523c", 1, False)
    for i in range(5):
        w = math.radians(-22 + i * 56)
        m = np.array([x + q * math.cos(w), y + q * math.sin(w)])
        b.fl(kreis(*m, 74, 60), ["#ff6048", "#b42c2c"], linie="#5c1218", b=2.4)
        for j in range(16):
            a = j * math.tau / 16
            b.fl(kreis(m[0] + 66 * math.cos(a), m[1] + 66 * math.sin(a), 4, 12), "#ffe094")
        b.fl(kreis(*m, 57, 50), ["#fffaf0", "#f4e4cc"], linie="#a86c4c", b=2)
        for t in tomoe(*m, 46, 3, 20 + i * 56):
            b.fl(t.p, "#241428")
    fasern(b, 34, .5)
    s.dazu(b, dick=.012, wirft=.9, licht=.66)


# ---------------------------------------------------------------- 12 Dezember: Paulownie
@teil
def kiri12(s, v, t):
    d = (.40, .40, .40, .34)[v]
    g = boden(d)
    b = tafel(d)
    r_, bl, st = (([(488, 800, 460, 48), (290, 900, 350, 40), (690, 880, 370, 41)], [(326, 1010, 172, 172), (656, 1000, 172, 8), (400, 930, 146, 142), (590, 920, 146, 38), (488, 990, 224, 90), (246, 950, 108, 200), (736, 930, 108, -20)], [([(488, g), (498, 1180), (488, 800)], [100, 70, 28]), ([(494, 1160), (400, 1020), (290, 900)], [40, 28, 16]), ([(498, 1150), (600, 1010), (690, 880)], [40, 28, 16])]),
                  ([(330, 720, 390, 43), (664, 850, 370, 41)], [(330, 880, 200, 96), (240, 800, 136, 175), (430, 790, 136, 5), (664, 1010, 190, 88), (590, 930, 136, 168), (752, 920, 124, 12), (490, 1080, 146, 60), (350, 1110, 130, 140)], [([(440, g), (430, 1180), (330, 720)], [96, 68, 26]), ([(432, 1170), (560, 1050), (664, 850)], [46, 34, 18])]),
                  ([(630, 700, 380, 43), (300, 850, 350, 40), (752, 940, 290, 35)], [(630, 860, 200, 90), (540, 770, 136, 172), (718, 760, 130, 8), (300, 1000, 194, 96), (210, 920, 126, 178), (390, 910, 126, 0), (750, 1070, 144, 80), (480, 1070, 136, 130), (610, 1110, 146, 60)], [([(550, g), (570, 1160), (630, 700)], [100, 70, 26]), ([(562, 1170), (420, 1040), (300, 850)], [46, 34, 18]), ([(580, 1110), (680, 1070), (752, 940)], [38, 27, 15])]),
                  ([(770, 1090, 330, 38), (190, 1180, 250, 32)], [(770, 1190, 160, 100), (690, 1130, 120, 165), (850, 1130, 110, 20), (600, 1260, 130, 130), (190, 1270, 140, 90), (290, 1240, 110, 30), (130, 1240, 90, 170)], [([(770, g), (766, 1280), (770, 1090)], [56, 40, 20]), ([(190, g), (190, 1180)], [40, 18])]))[v]
    ufer(b, g + 8, 90, 890, 60, LICHT[t][4], v)
    baum(b, st)
    for p, w in st:
        if p[0][1] == g:
            wurzeln(b, g, p[0][0], w[0], t, 7 + v)
    for x, y, h, r in r_:
        papier(b, rispe(x, y, h, 3, r), {"kelch": ("#c89c50", "#906434"), "knospe": ("#f0c878", "#b88840"), "stiel": "#a07c40"}, 1.8)
    for x, y, r, w in bl:
        papier(b, paulownienblatt(x, y, r, w), {"blatt": ("#8cc480", "#3a7c64")}, 2.4)
    fasern(b, 35 + v, .6)
    s.dazu(b, dick=.006, wirft=.86, licht=.62)


@teil
def phoenix12(s):
    d = .46
    b = Bogen(d, W / 2 - wand(d), 100, W / 2 + wand(d), 1330)
    papier(b, setze(haltungen.phoenix("faellt"), 500, 690, .70, 0, True, um=(480, 430)), None, 2.4)
    fasern(b, 39, .5)
    s.dazu(b, dick=.007, wirft=.86, licht=.74)


# ---------------------------------------------------------------- Welche Teile auf welcher Karte
GITTER = {1: "asanoha", 2: "asanoha", 3: "asanoha", 4: "hishi", 5: "hishi", 6: "hishi", 7: "kikko", 8: "kikko", 9: "kikko", 10: "asanoha", 11: "hishi", 12: "kikko"}


def karte(m, art):
    t = {(11, "kasu"): "sturm", (12, "kasu-2"): "12b", (12, "kasu-3"): "12c"}.get((m, art), str(m))
    lampe = schein(t, *{1: (520, 1120, 420), 2: (600, 1060, 430), 3: (420, 1000, 460), 5: (540, 1060, 460), 6: (520, 1000, 470), 7: (560, 1040, 450), 8: (480, 980, 380), 9: (480, 1020, 460), 10: (500, 1040, 460), 11: (440, 1020, 440), 12: (500, 1060, 450)}.get(m, (500, 1040, 440)))
    o, u = vorn(t, m, 0), vorn(t, m, 1)
    fall = (treiben("3", .24, "kirsche", 16, 4), treiben("3", .58, "kirsche", 22, 5)) if m == 3 else ()
    teile, sterne, ringe = {
        1: lambda: {"hikari": ([o, u, kranich1(), nebel(1), zug1()], True, (.04, -.36, 1)), "tanzaku": ([band("rot", "akayoroshi", 330), kiefer1(0), nebel(2)], True, None),
                    "kasu-1": ([u, kiefer1(1), nebel(1)], True, None), "kasu-2": ([o, kiefer1(2), nebel(3), boote1()], True, None)},
        2: lambda: {"tane": ([zweig23(2, 3), nebel(1)], True, None), "tanzaku": ([band("rot", "akayoroshi", 330), zweig23(2, 2), nebel(2)], True, None), "kasu-1": ([u, zweig23(2, 0), nebel(1)], True, None), "kasu-2": ([o, zweig23(2, 1), nebel(3)], True, None)},
        3: lambda: {"hikari": ([zweig23(3, 2), tuch3(), fall[1]], False, None), "tanzaku": ([fall[0], band("rot", "miyoshino", 330), zweig23(3, 2), nebel(2)], False, None), "kasu-1": ([fall[0], u, zweig23(3, 0), nebel(1)], False, None), "kasu-2": ([o, zweig23(3, 1), fall[1]], False, None)},
        4: lambda: {"tane": ([trauben4(0), flieger(.42, 380, "kuckuck"), nebel(2)], True, None), "tanzaku": ([band("rot", None, 420), trauben4(1), trauben4(2)], True, None), "kasu-1": ([o, trauben4(1), trauben4(2)], True, None), "kasu-2": ([trauben4(3), trauben4(2)], True, None)},
        5: lambda: {"tane": ([iris5(4), bruecke5(), iris5(3)], False, None), "tanzaku": ([band("rot", None, 420), iris5(2), iris5(3)], False, None), "kasu-1": ([u, iris5(0), iris5(3)], False, None), "kasu-2": ([iris5(1), iris5(3)], False, None)},
        6: lambda: {"tane": ([schmetterling(350, 560, .28, 158, 24, False, 0), rosen6(2), schmetterling(660, 420, .44, 128, -20, True, 1.3), rosen6(3)], False, None), "tanzaku": ([band("blau", None, 420), rosen6(2), rosen6(3)], False, None), "kasu-1": ([rosen6(0), nebel(1)], False, None), "kasu-2": ([rosen6(1), nebel(3)], False, None)},
        7: lambda: {"tane": ([klee7(2), tier("eber"), klee7(3)], False, None), "tanzaku": ([band("rot", None, 380), klee7(2), klee7(3)], False, None), "kasu-1": ([klee7(0), nebel(1)], False, None), "kasu-2": ([u, klee7(1), nebel(3)], False, None)},
        8: lambda: {"hikari": ([schilf8(0)], True, None), "tane": ([u, gaense8(), nebel(2)], True, None), "kasu-1": ([schilf8(1), nebel(1)], True, None), "kasu-2": ([schilf8(2), nebel(3)], True, None)},
        9: lambda: {"tane": ([kiku9(2), schale9(), nebel(1)], False, (-.14, -.46, 1.2)), "tanzaku": ([band("blau", None, 380), kiku9(2), kiku9(3)], False, None), "kasu-1": ([u, kiku9(0), nebel(1)], False, None), "kasu-2": ([kiku9(1), nebel(3)], False, None)},
        10: lambda: {"tane": ([ahorn10(2), tier("hirsch"), ahorn10(3)], False, None), "tanzaku": ([band("blau", None, 330), ahorn10(2), ahorn10(3)], False, None), "kasu-1": ([treiben("10", .24, "ahorn", 7, 4), ahorn10(0), nebel(1, "#ffe0c0")], False, None), "kasu-2": ([u, ahorn10(1), treiben("10", .58, "ahorn", 10, 5)], False, None)},
        11: lambda: {"hikari": ([regen11(.10, "#f4faf0", 60), frosch11(), dichter11(), weide11(2)], False, None), "tane": ([regen11(.10, "#f4faf0", 60), weide11(0), flieger(.44, 300, "schwalbe")], False, None), "tanzaku": ([regen11(.10, "#f4faf0", 60), band("rot", None, 440), weide11(0), weide11(2)], False, None),
                     "kasu": ([regen11(.10, "#ffd8c0", 80, .2), wolken11(0), trommeln11(), wolken11(1)], False, None)},
        12: lambda: {"hikari": ([kiri12(3, t), phoenix12(), nebel(1)], True, None), "kasu-1": ([kiri12(0, t), nebel(1)], True, None), "kasu-2": ([kiri12(1, t), nebel(2)], False, None), "kasu-3": ([kiri12(2, t), nebel(3)], False, None)},
    }[m]()[art]
    lampe = {(1, "hikari"): sonne1, (4, "tane"): sichel4, (8, "hikari"): mond8, (11, "kasu"): blitz11}.get((m, art), lambda: lampe)()
    aus = dict(teile=[rahmen(GITTER[m])] + teile + [ferne(t, m)] + [lampe, himmel(t, sterne), kasten(t)], warm=LICHT[t][0], nacht=LICHT[t][1])
    if m == 4 and art != "tane":
        aus["teile"][-3] = schein(t, 500, 900, 420)
    return aus | (dict(ringe=ringe) if ringe else {})
