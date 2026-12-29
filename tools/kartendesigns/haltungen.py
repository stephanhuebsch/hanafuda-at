"""Andere Haltungen der Tiere und des Dichters aus natur.py, damit nicht in jedem Kartendesign dasselbe Bild steht.

Welches Design welche nimmt, steht dort im Skript; ein neues Design sucht sich eine, die noch keines hat. Maße und Ursprung wie in natur.py:
gleiche Größe, gleicher Bezugspunkt (Hufe, Füße, Mitte des Körpers), nur die Haltung ist anders. Alle blicken nach links, wenn nichts anderes
dabeisteht; setze(..., spiegel=True) dreht sie um.

    python tools/kartendesigns/haltungen.py ORDNER   zeichnet alle zur Ansicht
"""
import math
import numpy as np
import natur as N
from natur import Teil, drehe, feder, kreis, rohr, schwinge, setze, spline


def biege(teile, um, w, richtung, laenge, nur=None):
    """Biegt alles, was von um aus in Richtung `richtung` (Grad) liegt, um w Grad; auf der Strecke laenge nimmt die Drehung weich zu"""
    r = math.radians(richtung)
    u, um = np.array([math.cos(r), math.sin(r)]), np.array(um, float)
    aus = []
    for t in teile:
        if nur and t.art not in nur:
            aus.append(t)
            continue
        p = np.asarray(t.p, float) - um
        s = np.clip(p @ u / laenge, 0, 1)
        g = s * s * (3 - 2 * s) * math.radians(w)
        c, d = np.cos(g), np.sin(g)
        aus.append(Teil(t.art, np.stack([p[:, 0] * c - p[:, 1] * d, p[:, 0] * d + p[:, 1] * c], 1) + um, t.ri + math.degrees(g.mean()), t.breite))
    return aus


def _teile(alle, arten):
    return [t for t in alle if t.art in arten], [t for t in alle if t.art not in arten]


# ---------------------------------------------------------------- Vögel
def _auge(x, y, r):
    return [Teil("auge", kreis(x, y, r, 20), 0), Teil("glanz", kreis(x - r * .35, y - r * .35, r * .33, 12), 0)]


def grasmuecke(wie="singt"):
    """singt: Kopf gehoben, Schnabel offen · blick: schaut über die Schulter zurück · flug: flattert mit offenen Flügeln, Mitte etwa (260, 250)"""
    alle = N.grasmuecke()
    kopf, rest = _teile(alle, ("schnabel", "auge", "glanz", "braue"))
    if wie == "singt":
        offen = [Teil("rachen", np.array([(74, 128), (30, 138), (72, 154)]), 180), Teil("schnabel", np.array([(80, 116), (10, 112), (72, 136)]), 180), Teil("schnabel", np.array([(70, 142), (22, 176), (82, 164)]), 150)]
        return biege(rest + offen + [t for t in kopf if t.art != "schnabel"], (214, 236), 24, 232, 110)
    if wie == "blick":
        return biege(rest, (190, 210), 5, 240, 120) + [Teil(t.art, t.p * [-1, 1] + [268, -8], 180 - t.ri, t.breite) for t in kopf]
    # flug
    T = schwinge((262, 190), (300, 60), (440, -40), (24, -40, 62), -1, masse=(190, 34, 130, 40, 86, 34, 56, 28), bug=(36, 28, 9), zahl=(7, 6, 7, 8))
    T += [t for t in rest if t.art in ("schwanz", "koerper", "bauch")]
    T += [Teil("bein", rohr([(300 + d, 380), (330 + d, 408), (356 + d, 404)], [11, 8, 6]), 40) for d in (0, 34)]
    T += schwinge((212, 214), (196, 60), (290, -70), (-24, -84, 26), -1, masse=(200, 34, 140, 40, 90, 34, 58, 28), bug=(40, 30, 9), zahl=(7, 6, 8, 9))
    return T + kopf


def _segler(rechts, koerper, schwanz, kopf):
    """Vogel im Gleitflug, von oben gesehen, Kopf nach oben, Mitte (0, 0): ein Flügel wird gespiegelt"""
    return setze(rechts, spiegel=True) + schwanz + rechts + koerper + kopf


def kuckuck(wie="segelt"):
    """segelt: von unten gesehen, Kopf nach oben, Mitte (0, 0) · ruft: beide Flügel erhoben, Schnabel offen, Mitte etwa (420, 400)"""
    if wie == "segelt":
        fl = schwinge((34, -78), (180, -196), (430, -150), (78, 22, 96), 1, masse=(270, 46, 190, 54, 128, 48, 84, 40), bug=(56, 40, 12), zahl=(8, 7, 9, 10))
        schw = [Teil("schwanz", feder(0, 116, 90 + d, 280 - abs(d) * 1.6, 52, 0, .85), 90 + d) for d in (-22, 22, -11, 11, 0)]
        k = [Teil("koerper", spline([(0, -222), (40, -206), (52, -160), (66, -70), (62, 30), (36, 120), (0, 156), (-36, 120), (-62, 30), (-66, -70), (-52, -160), (-40, -206)], 12, True), 90),
             Teil("bauch", spline([(0, -118), (40, -92), (46, 10), (26, 100), (0, 132), (-26, 100), (-46, 10), (-40, -92)], 12, True), 90)]
        k += [Teil("streif", spline([(-b, y), (0, y + 12), (b, y)], 6), 0, 5) for y, b in ((-76, 32), (-46, 38), (-16, 40), (14, 38), (44, 34), (74, 26))]
        # der Kopf blickt zur Seite
        return _segler(fl, k, schw, [Teil("schnabel", np.array([(-34, -196), (-98, -214), (-30, -176)]), 195)] + _auge(-14, -190, 9.5))
    T = schwinge((440, 372), (520, 170), (720, 40), (16, -52, 60), -1, masse=(290, 46, 190, 54, 128, 48, 84, 40), bug=(52, 40, 12), zahl=(8, 7, 9, 10))
    T += [t for t in N.kuckuck() if t.art in ("schwanz", "koerper", "bauch", "streif")]
    T += schwinge((372, 392), (330, 190), (430, 10), (-30, -92, 22), -1, masse=(300, 46, 200, 54, 132, 48, 88, 40), bug=(56, 42, 12), zahl=(8, 7, 9, 10))
    T += [Teil("rachen", np.array([(146, 456), (92, 486), (150, 494)]), 150), Teil("schnabel", np.array([(140, 444), (62, 462), (150, 468)]), 160), Teil("schnabel", np.array([(146, 480), (88, 528), (172, 500)]), 130)] + _auge(184, 442, 10)
    return biege(T, (260, 450), 10, 180, 120, ("schnabel", "rachen", "auge", "glanz", "koerper"))


def schwalbe(wie="segelt"):
    """segelt: von oben, Kopf nach oben, Mitte (0, 0) · sitzt: auf einem Zweig, Füße bei (300, 420)"""
    if wie == "segelt":
        fl = schwinge((30, -84), (190, -190), (470, -30), (74, 34, 98), 1, masse=(250, 34, 150, 46, 104, 42, 70, 34), bug=(48, 32, 8), zahl=(8, 7, 9, 10))
        schw = [Teil("schwanz", rohr([(s * 14, 90), (s * 34, 230), (s * 96, 380), (s * 176, 520)], [46, 30, 13, 3]), 90 - s * 16) for s in (-1, 1)]
        k = [Teil("koerper", spline([(0, -210), (42, -192), (54, -146), (60, -60), (48, 40), (22, 130), (0, 156), (-22, 130), (-48, 40), (-60, -60), (-54, -146), (-42, -192)], 12, True), 90)]
        kopf = [Teil("kehle", spline([(-46, -178), (-22, -206), (-2, -196), (-10, -160), (-40, -148)], 8, True), 90), Teil("schnabel", np.array([(-32, -198), (-74, -226), (-22, -210)]), 210)] + _auge(-6, -184, 8)
        return _segler(fl, k, schw, kopf)
    T = [Teil("schwanz", rohr([(392, 330), (452, 440), (500, 560), (560, 700)], [40, 26, 13, 3]), 60), Teil("schwanz", rohr([(376, 336), (416, 450), (440, 580), (456, 720)], [40, 26, 13, 3]), 70)]
    for x in (262, 304):
        T.append(Teil("bein", rohr([(x + 10, 384), (x, 422)], [13, 10]), 100))
        T += [Teil("bein", feder(x, 422, w, 30, 9), w) for w in (196, 168, 12)]
    T.append(Teil("koerper", spline([(110, 150), (126, 96), (178, 70), (236, 88), (272, 138), (330, 210), (386, 290), (410, 350), (380, 388), (300, 396), (222, 366), (168, 300), (136, 226)], 14, True), 48))
    T.append(Teil("bauch", spline([(142, 224), (190, 214), (232, 270), (300, 340), (392, 372), (376, 390), (300, 396), (222, 366), (168, 300)], 12, True), 48))
    T.append(Teil("kehle", spline([(112, 154), (142, 150), (186, 178), (190, 212), (142, 224), (120, 190)], 10, True), 60))
    for i, (l, b) in enumerate(((330, 34), (318, 36), (296, 38), (268, 38), (236, 36))):
        T.append(Teil("hand", feder(300 - i * 9, 232 - i * 13, 54 - i * 1.5, l, b, .02), 54))
    for x, y, w, l in ((232, 208, 44, 170), (226, 184, 47, 176), (222, 160, 50, 170)):
        T.append(Teil("deck0", feder(x, y, w, l, 46, .04), w))
    for x, y, w, l in ((214, 186, 46, 106), (212, 162, 50, 104)):
        T.append(Teil("deck1", feder(x, y, w, l, 42, .04), w))
    return T + [Teil("schnabel", np.array([(116, 132), (70, 144), (114, 154)]), 170)] + _auge(160, 126, 10)


def gans(wie="faellt"):
    """faellt: landet mit gebremstem Flügelschlag, Hals gesenkt, Füße voraus, Mitte etwa (420, 330) · segelt: von oben, Kopf nach oben, Mitte (0, 0)"""
    if wie == "segelt":
        fl = schwinge((34, -40), (170, -150), (400, -80), (80, 26, 96), 1, masse=(240, 46, 176, 56, 118, 48, 78, 40), bug=(52, 38, 12), zahl=(8, 7, 8, 9))
        schw = [Teil("schwanz", feder(0, 170, 90 + d, 110, 44, 0, .85), 90 + d) for d in (-20, 20, 0)]
        k = [Teil("koerper", spline([(0, -330), (22, -318), (28, -280), (24, -220), (40, -130), (62, -40), (60, 60), (34, 160), (0, 204), (-34, 160), (-60, 60), (-62, -40), (-40, -130), (-24, -220), (-28, -280), (-22, -318)], 12, True), 90)]
        return _segler(fl, k, schw, [Teil("schnabel", np.array([(-15, -324), (0, -388), (15, -324)]), 270)] + [Teil("auge", kreis(s * 15, -300, 6, 14), 0) for s in (-1, 1)])
    alle = N.gans(0)
    T = schwinge((440, 316), (560, 150), (730, 110), (40, -18, 66), -1, masse=(250, 46, 180, 56, 118, 48, 78, 40), bug=(48, 38, 12), zahl=(8, 7, 8, 9))
    T += [Teil("schwanz", feder(590, 342, w, 124, 50, 0, .85), w) for w in (-30, -14, 2, 18)]
    for d in (0, 40):
        T.append(Teil("bein", rohr([(440 + d, 410), (400 + d, 470), (352 + d, 496)], [18, 13, 11]), 150))
        T += [Teil("bein", feder(354 + d, 494, w, 48, 18), w) for w in (150, 180, 208)]
    T += [t for t in alle if t.art in ("koerper", "bauch")]
    T += schwinge((392, 340), (420, 130), (560, 0), (2, -62, 40), -1, masse=(260, 46, 190, 56, 122, 48, 82, 40), bug=(54, 40, 12), zahl=(8, 7, 9, 10))
    T += [t for t in alle if t.art in ("schnabel", "auge")]
    return biege(T, (300, 380), -26, 180, 200, ("koerper", "schnabel", "auge"))


# ---------------------------------------------------------------- Säugetiere
def eber(wie="galopp"):
    """galopp: gestreckter Lauf · wuehlt: Rüssel am Boden · ruht: liegt, die Läufe untergeschlagen"""
    alle = N.eber()
    KOPF = ("ruessel", "nase", "maul", "hauer", "ohr", "ohrinnen", "auge", "glanz")
    fell = [t for t in alle if t.art == "fell"]
    rumpf, haupt = fell[0], fell[-1]
    kopf = [haupt] + [t for t in alle if t.art in KOPF]
    beiwerk = [t for t in alle if t.art in ("borste", "strich")]
    schwanz = [t for t in alle if t.art == "schwanz"]
    def lauf(p, w, art, dreh=0, huf=18):
        x, y = p[-1]
        h = drehe(np.array([(-huf, -6), (huf * .8, -10), (huf * .9, 24), (-huf * 1.5, 26)]), dreh) + [x, y]
        return [Teil(art, rohr(p, w, rund=True), 95), Teil("huf", h, 90 + dreh)]
    if wie == "galopp":
        T = lauf([(300, 440), (196, 494), (86, 520)], [100, 48, 30], "fell2", 62) + lauf([(720, 430), (830, 494), (944, 512)], [134, 60, 32], "fell2", -66)
        T += schwanz + [t for t in beiwerk if t.art == "borste"] + [rumpf]
        T += lauf([(350, 440), (286, 530), (176, 580)], [124, 54, 32], "fell", 58) + lauf([(780, 400), (880, 448), (964, 560)], [160, 64, 33], "fell", -40)
        T += setze(kopf, 330, 300, 1, -7, um=(330, 300)) + [t for t in beiwerk if t.art == "strich"]
        return setze(T, 0, 40)
    if wie == "wuehlt":
        vorn = [t for t in alle if t.art in ("fell2",)] + [t for t in alle if t.art == "huf"]
        T = vorn + schwanz + [t for t in beiwerk if t.art == "borste"] + [rumpf] + fell[1:-1] + [t for t in beiwerk if t.art == "strich"]
        return T + setze(kopf, 318, 322, 1, -34, um=(330, 300))
    T = schwanz + [t for t in beiwerk if t.art == "borste"] + [rumpf]
    vorn = [Teil("fell2", rohr([(330, 460), (240, 500), (150, 494)], [84, 46, 30], rund=True), 170), Teil("huf", drehe(np.array([(-18, -6), (14, -10), (16, 24), (-27, 26)]), 88) + [142, 492], 180)]
    hint = [Teil("fell", spline([(640, 330), (740, 300), (850, 350), (880, 440), (820, 512), (700, 520), (620, 470)], 12, True), 20),
            Teil("fell", rohr([(760, 494), (680, 512), (600, 508)], [54, 40, 28], rund=True), 180), Teil("huf", drehe(np.array([(-18, -6), (14, -10), (16, 24), (-27, 26)]), 90) + [592, 506], 180)]
    T += vorn + hint + setze(kopf, 330, 310, 1, 4, um=(330, 300)) + [t for t in beiwerk if t.art == "strich" and t.p[:, 0].max() < 720]
    return setze(T, 0, 134)


def frischling():
    """Ferkel des Wildschweins mit hellen Streifen im Fell; Hufe bei y = 640 wie beim großen, gleich gezeichnet und viel kleiner zu verwenden"""
    T = [t for t in N.eber() if t.art not in ("hauer", "borste", "strich")]
    for y, a, b in ((196, 330, 740), (262, 350, 822), (330, 380, 846), (398, 420, 800)):
        T.append(Teil("streifhell", rohr([(a, y + 6), ((a + b) / 2, y - 22), (b, y + 26)], [7, 24, 6]), 6))
    return T


def hirsch(wie="ruft"):
    """vor: schaut geradeaus · ruft: Haupt erhoben, Äser offen, wie im alten Gedicht vom rufenden Hirsch · aest: Haupt am Boden
    · sprung: gestreckter Sprung · ruht: liegt im Laub, blickt sich um"""
    alle = N.hirsch()
    i_hals = next(i for i, t in enumerate(alle) if t.art == "latz") - 1
    KOPF = ("geweih", "ohr", "ohrinnen", "schnauze", "nase", "maul", "auge", "glanz")
    hinter = alle[:i_hals]
    haupt = [t for t in alle[i_hals + 2:] if t.art in KOPF or t.art == "fell"]
    tupfen = [t for t in alle if t.art == "tupfen"]
    rumpf = [t for t in hinter if t.art in ("wedelw", "wedelr", "bauch")] + [next(t for t in hinter if t.art == "fell")]
    rumpf = [t for t in rumpf if t.art.startswith("wedel")] + [rumpf[-1]] + [t for t in rumpf if t.art == "bauch"]
    def kopf(x, y, w, spiegel=True, offen=False):
        k = [t for t in haupt if not (offen and t.art == "maul")]
        if offen:
            k.append(Teil("rachen", spline([(434, 262), (398, 262), (372, 268), (396, 284), (426, 292)], 8, True), 0))
        return setze(k, x, y, 1, w, spiegel, um=(282, 214))
    def lauf(p, w, art, dreh=0):
        x, y = p[-1]
        return [Teil(art, rohr(p, w, rund=True), 90), Teil("huf", drehe(np.array([(-14, -6), (14, -6), (17, 30), (-22, 30)]), dreh) + [x, y], 90 + dreh)]
    if wie in ("vor", "ruft"):
        q = [(300, 580), (214, 500), (168, 390), (150, 290), (140, 214)] if wie == "vor" else [(300, 580), (214, 500), (160, 400), (118, 300), (98, 226)]
        T = hinter + [Teil("fell", rohr(q, [60, 180, 120, 86, 74], rund=True), -100)]
        T.append(Teil("latz", spline([(q[3][0] - 34, 300), (q[3][0] - 8, 310), (q[2][0] - 6, 390), (q[1][0] - 20, 470), (q[1][0] - 60, 450), (q[2][0] - 46, 380)], 10, True), 95))
        return T + kopf(*q[4], 0 if wie == "vor" else 26, offen=wie == "ruft") + tupfen
    if wie == "aest":
        q = [(320, 560), (196, 540), (104, 620), (48, 730), (20, 812)]
        return hinter + [Teil("fell", rohr(q, [60, 190, 122, 86, 72], rund=True), 130)] + kopf(*q[4], -58) + tupfen
    if wie == "sprung":
        T = lauf([(630, 560), (770, 640), (880, 640), (992, 706)], [120, 54, 32, 23], "fell2", -58)
        T += lauf([(280, 620), (180, 690), (170, 780), (92, 812)], [96, 42, 33, 24], "fell2", 60)
        T += rumpf + lauf([(664, 540), (800, 590), (914, 570), (1030, 620)], [150, 60, 35, 25], "fell", -62)
        T += lauf([(232, 600), (112, 640), (74, 730), (-10, 742)], [120, 46, 35, 25], "fell", 78)
        q = [(300, 580), (200, 486), (132, 390), (84, 300), (60, 236)]
        T += [Teil("fell", rohr(q, [60, 180, 118, 84, 74], rund=True), -120)] + kopf(*q[4], 4) + tupfen
        return setze(T, 400, 560, 1, 8, um=(400, 560))
    # ruht: Läufe untergeschlagen, Rumpf 250 tiefer
    T = lauf([(620, 640), (560, 716), (430, 716)], [110, 52, 26], "fell2", 88) + rumpf
    T += [Teil("fell", spline([(560, 560), (660, 480), (738, 540), (742, 660), (660, 724), (540, 716), (516, 640)], 12, True), 20)]
    T += lauf([(700, 690), (600, 734), (500, 736)], [70, 40, 25], "fell", 88) + lauf([(300, 640), (180, 700), (96, 716), (204, 742)], [110, 50, 34, 24], "fell", -88)
    T += alle[i_hals:i_hals + 2] + haupt + tupfen
    return setze(T, 0, 260)


# ---------------------------------------------------------------- Dichter und Frosch
def dichter(wie="beugt", schirm=0):
    """beugt: neigt sich zum Frosch vor · steht: aufrecht wie in natur.py; schirm: Neigung des Schirms in Grad, negativ nach vorn"""
    T = N.dichter()
    if schirm:
        T = [t for a in T for t in (setze([a], 422, 545, 1, schirm, um=(422, 545)) if a.art in ("schirm", "schirm2", "knauf", "stock") else [a])]
    return biege(T, (330, 720), -13, -90, 330) if wie == "beugt" else T


def frosch():
    """Frosch, hockt und schaut nach rechts oben; sitzt bei (200, 360)"""
    T = [Teil("frosch2", rohr([(240, 250), (276, 312), (262, 356)], [44, 28, 18]), 80)] + [Teil("frosch2", feder(262, 354, w, 46, 12), w) for w in (-12, 14, 40)]
    T.append(Teil("frosch", spline([(70, 318), (76, 250), (128, 180), (190, 128), (228, 88), (284, 78), (322, 104), (326, 138), (296, 176), (284, 236), (252, 300), (190, 342), (110, 350)], 14, True), -50))
    T.append(Teil("froschbauch", spline([(326, 138), (296, 176), (284, 236), (252, 300), (206, 334), (222, 260), (244, 190), (288, 150)], 12, True), -60))
    T.append(Teil("frosch", spline([(64, 346), (54, 290), (96, 246), (160, 250), (196, 296), (182, 344), (120, 364)], 12, True), 10))
    T.append(Teil("frosch", rohr([(110, 346), (176, 358), (214, 358)], [30, 22, 15]), 0))
    T += [Teil("frosch", feder(210, 358, w, 52, 13), w) for w in (-18, 6, 30)]
    T.append(Teil("frosch", rohr([(222, 262), (232, 322), (218, 356)], [46, 28, 17]), 95))
    T += [Teil("frosch", feder(218, 354, w, 40, 11), w) for w in (4, 34, 62)]
    T += [Teil("frosch", kreis(276, 82, 23, 24), 0), Teil("auge", kreis(282, 79, 11.5, 18), 0), Teil("maul", spline([(324, 128), (292, 138), (262, 128)], 8), 0, 4)]
    return T + [Teil("froschfleck", kreis(x, y, r, 16, .7, -40), 0) for x, y, r in ((150, 208, 12), (194, 170, 11), (118, 286, 12), (150, 300, 9), (212, 216, 9))]


# ---------------------------------------------------------------- Phönix
SCHWEIF = {  # Kurven der Schweiffedern: vom Körper weg
    "hoch": [([(520, 470), (690, 500), (820, 400), (850, 230), (770, 110)], 1.0), ([(530, 480), (740, 560), (920, 470), (980, 290), (940, 130)], 1.1), ([(510, 490), (680, 620), (860, 640), (990, 540), (1040, 400)], 1.0), ([(500, 490), (600, 640), (740, 730), (880, 720), (960, 650)], .9)],
    "kreis": [([(520, 470), (700, 540), (790, 700), (700, 860), (500, 900)], 1.0), ([(530, 450), (770, 500), (900, 690), (820, 900), (600, 1000)], 1.1), ([(500, 480), (610, 590), (620, 710), (500, 790), (340, 770)], .9), ([(490, 490), (540, 580), (500, 660), (390, 690), (270, 640)], .8)],
    "faellt": [([(510, 480), (570, 640), (560, 800), (600, 960), (560, 1080)], 1.0), ([(530, 470), (640, 620), (660, 800), (730, 940), (720, 1070)], 1.1), ([(490, 490), (500, 640), (450, 800), (460, 950), (400, 1040)], 1.0), ([(545, 460), (720, 580), (770, 740), (860, 840), (880, 950)], .9)],
}


def phoenix(wie="hoch"):
    """hoch: der Schweif schwingt sich über den Rücken auf · kreis: er legt sich im Rund unter den Vogel · faellt: er hängt wie Bänder herab"""
    alle = N.phoenix()
    i = next(i for i, t in enumerate(alle) if t.art == "hand")
    T = []
    for p, k in SCHWEIF[wie]:
        c = N.gleichmaessig(spline(p, 22), 90)
        q = N.senkrecht(c)
        for j in range(2, len(c) - 5, 2):
            u = j / len(c)
            t = math.degrees(math.atan2(-q[j][0], q[j][1]))
            for s in (-1, 1):
                l = 66 * k * math.sin(math.pi * (.10 + .74 * u)) ** .8
                T.append(Teil("schweif" if j % 4 else "schweif2", feder(*c[j], t + s * 30, l, l * .20, s * .20), t + s * 30))
        T.append(Teil("kiel", c, 60, 6 * k))
        e, t = c[-1], math.degrees(math.atan2(*(c[-1] - c[-8])[::-1]))
        for j, (r, a) in enumerate(((58, "schweif"), (41, "augenring"), (24, "augenkern"))):
            T.append(Teil(a, feder(e[0] - r * k * math.cos(math.radians(t)) * (1.0 - .08 * j), e[1] - r * k * math.sin(math.radians(t)) * (1.0 - .08 * j), t, r * 2.3 * k, r * 1.45 * k, 0, .8), t))
    return T + alle[i:]


if __name__ == "__main__":
    import pathlib, sys
    from PIL import Image, ImageDraw
    vogel = {"koerper": "#8a6a4a", "hand": "#5a4430", "arm": "#6e543c", "deck0": "#8a6a4a", "deck1": "#a8845c", "bug": "#b8946a", "schwanz": "#5a4430", "bauch": "#f0e6d0"}
    ph = {"schweif": "#7a3aa0", "hand": "#7a3aa0", "arm": "#c8302c", "deck0": "#e8963a", "deck1": "#f2c23a", "bug": "#c8302c", "koerper": "#c8302c", "hals": "#f2c23a", "kopf": "#c8302c"}
    im = Image.new("RGB", (2000, 2560), "#c9d6cf")
    d = ImageDraw.Draw(im)
    for t, x, y, k, f in ((grasmuecke("singt"), 20, 60, .7, {}), (grasmuecke("blick"), 400, 60, .7, {}), (grasmuecke("flug"), 800, 90, .7, {}), (kuckuck("segelt"), 1420, 220, .62, vogel), (kuckuck("ruft"), 1700 - 100, 440, .5, vogel),
                          (schwalbe("segelt"), 250, 580, .5, vogel), (schwalbe("sitzt"), 480, 420, .7, vogel), (gans("faellt"), 860, 470, .6, vogel), (gans("segelt"), 1480, 700, .55, vogel),
                          (eber("galopp"), 20, 840, .62, {}), (eber("wuehlt"), 680, 840, .62, {}), (eber("ruht"), 1340, 840, .62, {}), (frischling(), 1700, 1260, .28, {}),
                          (hirsch("vor"), 40, 1330, .5, {}), (hirsch("ruft"), 500, 1330, .5, {}), (hirsch("aest"), 940, 1330, .5, {}), (hirsch("sprung"), 1400, 1500, .5, {}), (hirsch("ruht"), 40, 1760, .5, {}),
                          (dichter("beugt"), 520, 1950, .5, {}), (dichter("steht", -16), 880, 1950, .5, {}), (frosch(), 1200, 2300, .6, {}), (phoenix("hoch"), 20, 2320 - 100, .34, ph), (phoenix("kreis"), 1300, 2080, .34, ph), (phoenix("faellt"), 1660, 2080, .4, ph)):
        f = {**N.ANSICHT, "rachen": "#a02020", "streifhell": "#e8c890", **f}
        for q in setze(t, x, y, k):
            p = [tuple(z) for z in q.p]
            if q.breite:
                d.line(p, fill=f[q.art], width=max(1, round(q.breite)), joint="curve")
            else:
                d.polygon(p, fill=f[q.art])
                d.line(p + p[:1], fill="#20242c", width=1, joint="curve")
    im.save(pathlib.Path(sys.argv[1]) / "haltungen.png")
