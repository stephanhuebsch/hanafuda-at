"""Kartendesign „Origami“: gefaltetes Papier auf Washi, von oben fotografiert, in einem Passepartout.

    python tools/kartendesigns/origami.py                 schreibt vendor/cards-origami
    python tools/kartendesigns/origami.py ORDNER [KARTE …]  zeichnet zur Probe nur dorthin

Jedes Motiv steht, wo es auf der klassischen Karte steht. Vorbild sind echte Faltungen: Kranich, Becher, Frosch, Schmetterling und
Iris gibt es so, Pflaume und Kirsche sind die üblichen fünfeckigen Blüten, Hügel, Chrysantheme und Vorhang sind gefächert (jabara), Kiefer
und Päonie aus vielen Blättern gesteckt. Stängel sind gedrehtes Papier, die Sprenkel auf den Schleifenkarten Blattgold (sunago).
Wie Papier fällt, leuchtet und Schatten wirft, steht in papier.py, die Pflanzen in origami_teile.py, die Figuren in origami_figuren.py.
"""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from ausgabe import SCHLEIFEN, schreibe, teile, KARTEN
from origami_figuren import *

#       Washi, je Monat ein Hauch anders
GRUND = [None, "#eee7d6", "#f1e6da", "#f3e8e2", "#ebe8e4", "#e8ebe2", "#f2e8d8", "#efe9d6", "#e9e8e6", "#f2ead2", "#f3e6d2", "#e6e9e4", "#ece8ea"]


def monat1(b, art, n):
    if art == "hikari":
        b.lege(vieleck(ROT, 440, 28, 7).bei(900, 40), 7)
        b.lege(kranich().bei(452, 610, 1.06, -4), 16)
        for x, h, w, s in ((860, 1000, 300, 1), (90, 660, 230, 2), (640, 430, 200, 4)):
            b.lege(kiefer(h, w, max(6, h // 95), s).bei(x, 1590), 9)
    elif art == "tanzaku":
        for x, h, w, s in ((560, 1200, 330, 1), (110, 900, 250, 2), (860, 660, 250, 3), (330, 520, 210, 4)):
            b.lege(kiefer(h, w, max(6, h // 95), s).bei(x, 1590), 9)
    else:
        for x, h, w, s in (((200, 1230, 330, 1), (820, 900, 300, 2), (420, 700, 240, 3), (620, 480, 220, 4)) if n == 1 else ((690, 1300, 350, 1), (170, 860, 290, 3), (420, 480, 230, 4), (890, 600, 220, 5))):
            b.lege(kiefer(h, w, max(6, h // 95), s).bei(x, 1590), 9)


def bluete(b, x, y, r, w=0, papier=ROT, kerbe=0.0):
    b.lege(fuenf(papier, r, kerbe).bei(x, y, 1, w), 9)


def baum(b, aeste, ziele, dick=9):
    """Äste (Punkte, Breite unten, oben) und zu jedem Ziel, das nicht auf einem davon sitzt, ein Zweiglein. Liefert je Ziel, wohin es wächst (0 nach oben)"""
    if not aeste:
        return []
    linien = [kurve(p, 24) if len(p) > 2 else np.linspace(*np.array(p, float), 48) for p, *_ in aeste]
    punkte_ = np.concatenate(linien)
    aus = []
    for x, y in ziele:
        d = np.hypot(punkte_[:, 0] - x, punkte_[:, 1] - y)
        spaeter = d + np.maximum(0, y + 60 - punkte_[:, 1]) * .9  # Zweige wachsen nach oben: Der Ansatz liegt lieber etwas tiefer
        q = punkte_[int(np.argmin(spaeter))]
        e = np.array((x, y), float)
        if np.hypot(*(e - q)) > 34:
            m = (q + e) / 2 + np.array([-(e - q)[1], (e - q)[0]]) * (.10 if x > q[0] else -.10)
            b.faden(kurve([q, m, e]), dick, "#5d4532", 4)
            aus.append(math.degrees(math.atan2(e[0] - m[0], m[1] - e[1])))
        else:
            aus.append((x * 7) % 40 - 20)
    for p, von, bis in aeste:
        ast(b, p, von, bis)
    return aus


def monat2(b, art, n):
    def pflaume(aeste, fl, kn):
        w = baum(b, aeste, [q[:2] for q in kn])
        for x, y, r, d in fl:
            bluete(b, x, y, r, d)
        for (x, y, r), d in zip(kn, w):
            b.lege(knospe(ROT, r).bei(x, y, 1, d), 7)
    if art == "tane":
        for x, y, r, v, e in ((0, 0, 400, 90, 180), (976, 0, 330, 180, 270)):
            wolke(b, x, y, r, v, e)
        pflaume([([(1010, 1230), (770, 1110), (430, 1010), (180, 840), (110, 590)], 120, 26), ([(560, 1060), (420, 1300), (230, 1470)], 64, 30), ([(760, 1110), (850, 900), (860, 640)], 64, 24)],
                (), ((110, 550, 48), (590, 1490, 42), (240, 640, 40), (640, 1330, 44), (930, 890, 42)))
        b.lege(grasmuecke(), 11)
        return pflaume((), ((850, 640, 150, 10), (850, 1160, 160, 40), (300, 1430, 185, 20)), ())
    if art == "tanzaku":
        return pflaume([([(300, 1590), (620, 1160), (500, 780), (860, 420), (900, 60)], 110, 34), ([(620, 1160), (900, 1060)], 60, 30), ([(430, 1420), (250, 1240), (130, 960), (120, 760)], 50, 20), ([(620, 660), (420, 470), (190, 300)], 44, 20)],
                       ((770, 660, 170, 10), (200, 1180, 170, 30), (800, 1240, 150, 50), (160, 240, 140, 0)), ((690, 330, 46), (910, 960, 42), (120, 690, 44), (640, 1440, 44)))
    if n == 1:
        return pflaume([([(560, 1590), (430, 1180), (150, 940), (120, 420)], 100, 28), ([(470, 1300), (760, 960), (800, 380)], 80, 26)],
                       ((250, 900, 175, 5), (210, 1290, 205, 25), (640, 1260, 185, 50), (800, 960, 125, 12)), ((120, 400, 50), (270, 590, 44), (800, 360, 50), (670, 620, 44), (905, 660, 42), (880, 1440, 46), (380, 1490, 44)))
    pflaume([([(150, 1590), (400, 1330), (930, 1370)], 90, 34), ([(400, 1330), (190, 900), (190, 330)], 80, 26), ([(560, 1340), (700, 900), (660, 480)], 70, 24)],
            ((330, 1190, 205, 8), (690, 1130, 180, 32), (190, 860, 135, 20)), ((190, 310, 50), (80, 560, 42), (310, 540, 44), (660, 440, 50), (800, 640, 44), (540, 700, 40), (890, 930, 42), (890, 1290, 46)))


def monat3(b, art, n):
    def viele(liste, aeste=()):
        if aeste:
            baum(b, aeste, [q[:2] for q in liste], 11)
        for i, (x, y, r) in enumerate(liste):
            if i % 3 == 0:
                b.lege(blatt(HELL, r * 1.5, r * .5).bei(x, y, 1, i * 77), 5)
                b.lege(blatt(GRUEN, r * 1.35, r * .45).bei(x, y, 1, i * 77 + 48), 5)
            bluete(b, x, y, r, i * 31, (ROSA, ROT, ALTROSA)[i % 3], .16)
    if art == "hikari":
        viele([(150, 150, 150), (400, 110, 130), (660, 160, 150), (880, 330, 140), (290, 370, 150), (540, 400, 140), (100, 560, 130), (760, 560, 140), (420, 640, 140), (900, 80, 110), (180, 740, 110), (620, 730, 110)])
        return vorhang(b)
    if art == "tanzaku":
        return viele([(200, 260, 150), (640, 200, 165), (830, 520, 150), (160, 700, 145), (790, 960, 165), (180, 1150, 150), (640, 1380, 170), (240, 1450, 120)],
                     [([(880, 1590), (780, 1100), (420, 760), (160, 330)], 90, 26), ([(840, 1330), (520, 1330), (230, 1400)], 46, 22), ([(700, 980), (440, 1080), (210, 1130)], 40, 20), ([(560, 860), (700, 560), (640, 250)], 44, 20)])
    if n == 1:
        return viele([(650, 270, 165), (220, 560, 150), (480, 720, 170), (760, 700, 140), (190, 1210, 175), (520, 1310, 155), (360, 1010, 135), (880, 130, 120), (700, 1070, 130)],
                     [([(900, 1590), (850, 1000), (830, 520), (700, 60)], 150, 50), ([(860, 860), (560, 640), (240, 560)], 60, 22), ([(880, 1300), (560, 1200), (180, 1260)], 60, 22)])
    viele([(250, 250, 165), (560, 200, 150), (820, 330, 160), (330, 620, 165), (660, 620, 150), (860, 870, 150), (600, 1270, 170), (850, 1330, 130), (160, 930, 130)],
          [([(160, 1590), (520, 1180), (420, 760), (640, 380)], 140, 40), ([(480, 1000), (780, 820), (890, 640)], 60, 24), ([(430, 800), (270, 560), (240, 300)], 54, 22), ([(390, 1330), (240, 1130), (160, 950)], 50, 22), ([(350, 1390), (620, 1370), (840, 1340)], 54, 24)])


def monat4(b, art, n):
    def traube(x, y, l, k=1.0, s=1, bieg=20):
        fieder(b, [(x, y), (x + bieg, y + l * .5), (x + bieg * .4, y + l)], lambda t: Papier("#a998d6", "#ece5f6") if t < .3 else FLIEDER if t < .62 else LILA, int(l / 62), 118 * k, 62 * k, None, .10, 62, 4, .42, s)
    def gruen(p, k=1.0, s=1):
        fieder(b, p, lambda t: TANNE if s % 2 else GRUEN, int(4 * k + 2), 120 * k, 52 * k, None, .1, 58, 4, .6, s)
    if art == "tane":
        mondsichel(b)
        gruen([(190, 30), (240, 210), (270, 390)], .9, 1)
        gruen([(960, 60), (870, 120), (800, 250)], .8, 2)
        traube(840, 760, 640, 1.0, 3, -30)
        traube(560, 1080, 420, .85, 5, 20)
        gruen([(950, 520), (850, 800), (640, 1040), (330, 1070), (120, 1130)], 1.0, 4)
        return b.lege(kuckuck(), 13)
    if art == "tanzaku":
        gruen([(40, 60), (330, 150), (640, 90)], 1.1, 1)
        gruen([(950, 60), (760, 150), (560, 260)], 1.0, 2)
        traube(150, 180, 1080, 1.05, 3)
        traube(840, 200, 840, 1.0, 4, -20)
        return traube(500, 140, 1300, 1.0, 5)
    if n == 1:
        traube(480, 210, 1220, 1.15, 1)
        traube(180, 170, 800, 1.05, 2)
        traube(800, 170, 640, 1.0, 3, -20)
        gruen([(30, 90), (260, 190), (520, 110)], 1.25, 1)
        gruen([(950, 70), (740, 170), (500, 90)], 1.25, 2)
        return gruen([(60, 40), (90, 260), (60, 470)], .9, 3)
    # Kasu 2: ein alter, gewundener Stamm, die Trauben wehen im Wind
    ast(b, [(1000, 640), (860, 420), (560, 330), (300, 190), (-20, 230)], 130, 60)
    ast(b, [(560, 330), (420, 460), (190, 500)], 54, 24)
    for x, y, l, k, s, w in ((200, 500, 860, 1.05, 4, 90), (470, 330, 1020, 1.12, 5, 120), (730, 400, 760, 1.0, 6, 80), (90, 240, 420, .8, 7, 40)):
        traube(x, y, l, k, s, w)
    gruen([(330, 200), (540, 90), (800, 110)], 1.1, 1)
    gruen([(860, 420), (930, 250), (900, 60)], 1.0, 2)
    gruen([(200, 490), (330, 610), (360, 760)], .85, 4)


def monat5(b, art, n):
    g = (TANNE, GRUEN, HELL)
    def horst(x, liste, y=1595):
        for i, (dx, sx, sy, br, kn) in enumerate(liste):
            b.lege(halm(g[(i * 2 + (i > 3)) % 3], (x + dx, y), (sx, sy), br, kn), 8)
    if art == "tane":
        wolke(b, 976, 0, 400, 180, 270)
        for i in range(5):
            y = 1330 + i * 62
            b.lege(streifen(BLAU, [(-20, y), (330, y + 26), (660, y - 14), (1000, y + 20)], 50, None, 9), 4)
        horst(560, [(-240, 60, 700, 62, None), (220, 900, 640, 62, None), (-120, 230, 480, 66, None), (150, 800, 240, 66, .72), (0, 560, 380, 66, None), (-300, 130, 1010, 56, None), (260, 930, 900, 56, None)], 1330)
        b.faden([(420, 1280), (410, 900), (400, 700)], 8, "#5d7a44", 4)
        b.lege(iris(190).bei(390, 640, 1, -4), 13)
        for x, y in ((180, 1250), (560, 1340), (820, 1130)):
            b.lege(Modell([Lage([[(x - 34, y, 0), (x, y, 16), (x, y + 280, 16), (x - 34, y + 280, 0)], [(x + 34, y, 0), (x, y, 16), (x, y + 280, 16), (x + 34, y + 280, 0)]], ORANGE)]), 6)
        for p in ([(-60, 1170), (520, 1440)], [(260, 1590), (1040, 1110)]):
            q = np.array(p, float)
            d = (q[1] - q[0]) / np.hypot(*(q[1] - q[0]))
            e = np.array([-d[1], d[0]])
            f = [[(*(q[0] + e * a), za), (*(q[1] + e * a), za), (*(q[1] + e * c), zc), (*(q[0] + e * c), zc)] for a, c, za, zc in ((-62, -30, 0, 6), (-30, 30, 6, 6), (30, 62, 6, 0))]
            b.lege(Modell([Lage(f, GELB)]), 12)
        return
    if art == "tanzaku":
        horst(520, [(-330, 60, 520, 70, None), (300, 930, 480, 70, None), (-220, 250, 330, 74, None), (180, 640, 300, 74, None), (-60, 420, 620, 70, None), (380, 900, 800, 66, .7), (60, 800, 900, 66, None)])
        for x, y, w in ((690, 480, 6), (230, 860, -8)):
            b.faden([(x, y + 80), (x - 20, y + 500), (x - 60, 1595)], 8, "#5d7a44", 4)
            b.lege(iris(175).bei(x, y, 1, w), 13)
        return
    if n == 1:
        horst(488, [(-330, 60, 560, 74, None), (330, 930, 330, 78, .74), (-240, 170, 330, 76, None), (230, 800, 620, 74, None), (-110, 330, 760, 74, None), (110, 690, 800, 74, None), (-30, 470, 900, 70, None), (400, 930, 940, 66, None), (-400, 60, 990, 66, None)])
        bl = ((490, 560, 215, 2),)
    else:
        horst(488, [(-330, 90, 760, 74, None), (330, 900, 430, 78, None), (-200, 220, 520, 76, .76), (200, 760, 700, 74, None), (-80, 380, 860, 74, None), (110, 620, 960, 74, None), (400, 930, 900, 66, None), (-400, 60, 1080, 66, None)])
        bl = ((620, 640, 200, 6), (300, 890, 165, -8))
    for x, y, r, w in bl:
        b.faden([(x, y + 80), (x - 6, y + 500), (x - 30, 1595)], 9, "#5d7a44", 4)
        b.lege(iris(r).bei(x, y, 1, w), 13)


def monat6(b, art, n):
    def gross(x, y, r, s=0):
        for i, w in enumerate((40, 105, 165, 225, 290, 340)):
            b.lege(laub(TANNE if i % 2 else GRUEN, r * 1.0, r * .52).bei(*(np.array((x, y)) + pol(w + s * 17, r * .72)), 1, w + s * 17), 7)
        b.lege(paeonie(r, s).bei(x, y), 12)
    def klein(x, y, r, s=5):
        for w in (-60, 60, 180):
            b.lege(laub(GRUEN if w > 0 else TANNE, r * 1.0, r * .5).bei(*(np.array((x, y)) + pol(w, r * .6)), 1, w), 6)
        b.lege(paeonie(r, s).bei(x, y), 10)
    def stiel(*p):
        b.faden(kurve(list(p)), 11, "#5a5b36", 4)
    if art == "tane":
        wolke(b, 976, 0, 420, 180, 270)
        stiel((360, 1100), (260, 1500), (230, 1600))
        gross(400, 1130, 285, 1)
        b.lege(laub(TANNE, 300, 160).bei(740, 1500, 1, 30), 7)
        b.lege(falter(GELB).bei(280, 330, 1.35, -14), 16)
        return b.lege(falter(GELB).bei(690, 560, 1.15, 24), 16)
    if art == "tanzaku":
        stiel((700, 1150), (520, 700), (260, 280))
        klein(260, 260, 165)
        b.lege(laub(GRUEN, 300, 160).bei(620, 760, 1, 60), 7)
        b.lege(laub(TANNE, 290, 150).bei(430, 640, 1, -80), 7)
        return gross(690, 1170, 270, 2)
    if n == 1:
        stiel((470, 1160), (690, 700), (560, 330))
        klein(570, 340, 210)
        b.lege(laub(GRUEN, 300, 160).bei(640, 740, 1, 70), 7)
        return gross(470, 1130, 330, 3)
    stiel((500, 1180), (330, 760), (560, 260))
    b.lege(laub(TANNE, 320, 170).bei(400, 640, 1, 74), 7)
    b.lege(laub(GRUEN, 310, 160).bei(380, 760, 1, -66), 7)
    klein(560, 240, 140, 8)
    gross(490, 1130, 330, 4)


def monat7(b, art, n):
    def zweig(p, k=1.0, s=1):
        rot = Papier("#b8325a", "#f1c3cf")
        fieder(b, p, lambda t: (GRUEN if s % 2 else TANNE) if t < .52 else (rot if s % 2 else ROT), int(6 * k + 1), 112 * k, 54 * k, None, .06, 50, 5, .72, s)
    if art == "tane":
        wolke(b, 0, 0, 380, 90, 180)
        zweig([(950, 800), (640, 520), (330, 210)], 1.1, 1)
        zweig([(880, 700), (850, 420), (830, 120)], 1.0, 2)
        zweig([(950, 1500), (500, 1460), (60, 1430)], 1.1, 3)
        return eber(b)
    if art == "tanzaku":
        zweig([(60, 1560), (230, 1000), (120, 420)], 1.3, 1)
        zweig([(960, 1540), (800, 900), (870, 160)], 1.4, 2)
        return zweig([(300, 1560), (560, 1400), (900, 1370)], 1.0, 3)
    if n == 1:
        zweig([(120, 1560), (330, 900), (300, 170)], 1.5, 1)
        zweig([(180, 1420), (560, 980), (870, 440)], 1.35, 2)
        return zweig([(150, 1530), (480, 1400), (880, 1330)], 1.05, 3)
    zweig([(900, 1560), (640, 900), (560, 150)], 1.5, 2)
    zweig([(820, 1300), (440, 900), (160, 330)], 1.35, 1)
    zweig([(870, 1480), (500, 1330), (130, 1260)], 1.05, 4)


def monat8(b, art, n):
    if art == "hikari":
        b.lege(vieleck(Papier("#f7f0dc"), 370, 24).bei(420, 520), 12)
        q = Papier("#f7f0dc")
        m = Modell([Lage([[(0, 0, 9), pol(360 * i / 24, 370), pol(360 * (i + 1) / 24, 370)] for i in range(24)], q)])
        b.lege(m.bei(420, 520), 2)
        return huegel(b, 690, seed=1)
    if art == "tane":
        huegel(b, 700, seed=2)
        for x, y, g, w in ((700, 230, 1.0, 8), (270, 420, 1.12, -4), (680, 560, 1.02, 5)):
            b.lege(gans().bei(x, y, g, w), 14)
        return
    huegel(b, 760 if n == 1 else 880, seed=2 + n, mitte=488 if n == 1 else 420)


def monat9(b, art, n):
    def stiel(*p):
        b.faden(kurve(list(p)), 10, "#5a5b36", 4)
    def blaetter(liste):
        for i, (x, y, l, w) in enumerate(liste):
            b.lege(laub(TANNE if i % 2 else GRUEN, l, l * .60).bei(x, y, 1, w), 7)
    if art == "tane":
        wolke(b, 976, 0, 380, 180, 270)
        stiel((250, 1610), (330, 900), (560, 380))
        blaetter([(380, 760, 260, 70), (330, 780, 250, -60), (300, 1080, 270, -130), (420, 1180, 260, 140)])
        b.lege(kiku(190, 2, True).bei(560, 400, 1, 10), 11)
        b.lege(kiku(270, 1).bei(290, 830), 12)
        b.lege(becher().bei(670, 1130, 1.45, 12), 14)
        return glueckszeichen(b, 664, 1165, 170, -22)
    if art == "tanzaku":
        stiel((560, 1590), (640, 900), (420, 300))
        blaetter([(560, 700, 260, 80), (520, 560, 250, -80), (560, 1400, 280, -70), (760, 1420, 280, 120), (780, 900, 250, 50)])
        b.lege(kiku(210, 3, True).bei(420, 330, 1, -6), 11)
        return b.lege(kiku(270, 4).bei(680, 1150), 12)
    if n == 1:
        stiel((330, 1590), (440, 1000), (600, 330))
        blaetter([(520, 640, 280, 74), (500, 700, 270, -74), (400, 1360, 300, -100), (520, 1370, 300, 118), (250, 980, 260, -60)])
        b.lege(kiku(230, 5, True).bei(600, 350, 1, 6), 11)
        return b.lege(kiku(330, 6).bei(470, 1010), 12)
    stiel((620, 1590), (520, 1000), (440, 420))
    blaetter([(470, 660, 270, 70), (460, 740, 280, -70), (450, 1340, 300, -120), (620, 1330, 300, 100), (740, 980, 250, 60)])
    b.lege(kiku(225, 7, True).bei(440, 440, 1, -6), 11)
    b.lege(kiku(320, 8, n=20).bei(530, 1030), 12)


def glueckszeichen(b, x, y, h, drehen):
    z = glueck()
    im = Image.fromarray((z * 255).clip(0, 255).astype(np.uint8))
    f = h * S / im.height
    im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS).rotate(-drehen, Image.BICUBIC, expand=True)
    m = np.asarray(im, np.float32)[..., None] / 255 * .95
    x0, y0 = round(x * S - im.width / 2), round(y * S - im.height / 2)
    q = b.a[y0:y0 + im.height, x0:x0 + im.width]
    q[:] = q * (1 - m) + rgb("#f3dc9a").astype(np.float32) * m


def monat10(b, art, n):
    rot2, orange = Papier("#b3282a", "#f0b9ab"), Papier("#dd7a2c", "#f7dcb4")
    farben = {"r": ROT, "d": rot2, "o": orange, "g": GELB, "t": TANNE, "h": HELL}
    def viele(liste):
        for i, (x, y, r, w, f) in enumerate(liste):
            b.lege(ahorn(farben[f], r).bei(x, y, 1, w), 6 + 3 * (i % 3))
    if art == "tane":
        ast(b, [(960, 40), (900, 520), (930, 1000), (900, 1590)], 90, 130)
        viele([(260, 180, 170, -20, "t"), (520, 170, 190, 30, "g"), (790, 130, 170, 100, "r"), (560, 440, 190, -10, "r"), (800, 400, 180, 60, "o"), (690, 660, 150, 160, "t"), (890, 700, 170, 20, "r"), (870, 1420, 180, 40, "o")])
        return hirsch(b)
    if art == "tanzaku":
        return viele([(180, 220, 200, 20, "r"), (820, 260, 190, 90, "t"), (780, 620, 210, -30, "r"), (150, 640, 180, 140, "o"), (180, 1330, 220, 30, "r"), (800, 1040, 200, 170, "g"), (780, 1400, 210, -20, "d"), (460, 1480, 150, 80, "t")])
    if n == 1:
        return viele([(260, 250, 230, 10, "t"), (560, 190, 240, -30, "r"), (860, 480, 200, 60, "o"), (230, 660, 210, 120, "h"), (760, 820, 240, -10, "d"), (330, 1020, 260, 35, "r"), (640, 1200, 190, 160, "g"), (240, 1390, 230, -50, "t"), (800, 1420, 220, 80, "r")])
    viele([(330, 330, 260, -10, "g"), (770, 250, 230, 50, "t"), (820, 700, 250, 20, "r"), (180, 700, 180, 100, "o"), (560, 980, 220, 160, "h"), (840, 1130, 200, -40, "d"), (220, 1110, 240, 30, "r"), (520, 1420, 230, -20, "g"), (850, 1470, 190, 70, "r"), (140, 1470, 190, 130, "t")])


def monat11(b, art, n):
    if art == "kasu":
        return blitz(b)
    if art == "hikari":
        ast(b, [(20, 330), (180, 130), (330, 10)], 120, 70, Papier("#8a6540"))
        for y in (0, 1):
            b.lege(streifen(BLAU, [(20, 1010 + y * 46), (230, 960 + y * 46), (420, 1010 + y * 40)], 44, None, 9), 4)
            b.lege(streifen(BLAU, [(600, 1050 + y * 46), (760, 1000 + y * 46), (960, 1090 + y * 46)], 44, None, 9), 4)
        for x, y, l, s in ((130, 60, 760, 1), (290, 40, 560, 2), (560, 20, 420, 3), (720, 20, 330, 4), (900, 20, 760, 5)):
            weide(b, x, y, l, s, 18 if x < 500 else -18, .9)
        b.lege(Modell([faecher(Papier("#4c5a44"), 900, -62, 62, 34, .5, 16, mitte=(620, 2218))]), 8)
        for x, w in ((760, -10), (890, 8)):
            b.lege(Modell([Lage([[(-34, 0, 0), (0, 0, 16), (0, 260, 16), (-34, 260, 0)], [(34, 0, 0), (0, 0, 16), (0, 260, 16), (34, 260, 0)]], ORANGE)]).bei(x, 1400, 1, w), 8)
        dichter(b)
        return b.lege(frosch().bei(200, 1300, 1.08, 24), 10)
    ast(b, [(930, 1590), (860, 1000), (900, 500), (760, 30)], 150, 90)
    if art == "tane":
        for x, y, l, s in ((60, 20, 1150, 1), (230, 20, 640, 2), (420, 20, 460, 3), (600, 30, 560, 4), (760, 60, 940, 5), (900, 30, 700, 6)):
            weide(b, x, y, l, s, 20 if x < 400 else -20)
        return schwalbe(b)
    for x, y, l, s in ((70, 20, 1000, 1), (240, 20, 1250, 2), (430, 20, 800, 3), (620, 30, 1150, 4), (780, 60, 1300, 5), (910, 30, 800, 6)):
        weide(b, x, y, l, s, 20 if x < 400 else -20)


def monat12(b, art, n):
    def blaetter(liste):
        for i, (x, y, r, w) in enumerate(liste):
            b.lege(paulownie(r, (TANNE, GRUEN)[i % 2]).bei(x, y, 1, w), 10)
    if art == "hikari":
        b.lege(Modell([faecher(GELB, 1300, 170, 250, 20, .0, 26, mitte=(976, 0))]), 5)
        phoenix(b)
        for x, y, h, s in ((330, 1290, 330, 1), (560, 1330, 280, 2), (150, 1330, 250, 3)):
            rispe(b, x, y, h, s, -10 + 10 * s)
        return blaetter([(210, 1290, 270, 14), (800, 1230, 290, -14), (500, 1300, 310, 0)])
    if n == 2:
        b.lege(Modell([Lage([[(0, 1200, 0), (488, 1150, 14), (488, 1600, 14), (0, 1600, 0)], [(976, 1200, 0), (488, 1150, 14), (488, 1600, 14), (976, 1600, 0)]], GELB)]), 5)
    for x, y, h, s, q in (((490, 880, 640, 1, 10), (250, 860, 440, 2, -30), (740, 860, 420, 3, 30)), ((540, 860, 600, 4, -10), (270, 860, 420, 5, -26), (780, 860, 520, 6, 26)), ((330, 860, 600, 7, -10), (610, 860, 480, 8, 10), (840, 880, 360, 9, 26)))[n - 1]:
        rispe(b, x, y + 110, h + 110, s, q, .22 if 480 < x < 550 else .34 if h > 400 else .46)
    blaetter({1: [(250, 900, 300, 16), (740, 900, 300, -16), (490, 980, 350, 0)], 2: [(240, 930, 320, 24), (760, 910, 280, -8), (520, 1000, 330, -8)], 3: [(760, 920, 330, -20), (250, 930, 280, 6), (460, 1000, 330, 12)]}[n])


def male(k):
    m, art, n, _ = teile(k)
    muster, druck = None, None
    grund = Papier(GRUND[m], art="washi")
    if k == "08-hikari":
        grund = Papier("#b8332d", "#f0b9ab", wellen(64, 3.0), rgb("#cf5a45"), "washi")
    if k == "11-kasu":
        grund = Papier("#6d6875", art="washi")
    b = Bild(grund)
    if art == "tanzaku":
        blattgold(b, m)
    globals()[f"monat{m}"](b, art, n)
    if art == "tanzaku":
        s = SCHLEIFEN[m]
        links = m in (1, 2, 4, 5, 10, 11)
        schleife(b, "blau" if s == "blau" else "rot", 470, 800, -8 if links else 8, k if s == "gedicht" else None)
    return b.rahmen(RAHMEN, 32).fertig()


def _probe(auftrag):
    k, ordner = auftrag
    male(k).save(pathlib.Path(ordner) / f"{k}.png")


QUELLEN = """Kartendesign „Origami“: 48 WebP-Dateien (dazu klein/), gefaltetes Papier auf Washi

Urheber:  für diese App gezeichnet; Motive, Anordnung und die Schrift auf Schleifen und Becher nach Louie Mantia, bearbeitet von すけじょ (Fassungen "Alt")
Lizenz:   Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0), wie die Vorlage
          https://creativecommons.org/licenses/by-sa/4.0/
Vorlagen: vendor/cards-mantia, Quellen dort in SOURCES.txt
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/origami.py
"""

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with ProcessPoolExecutor(7) as p:
            list(p.map(_probe, [(k, sys.argv[1]) for k in sys.argv[2:] or KARTEN]))
    else:
        schreibe("origami", male, QUELLEN, 86)
