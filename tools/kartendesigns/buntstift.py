"""Kartendesign „Buntstift“: wie ein Kind mit Wachsmalstiften malt.

    python tools/kartendesigns/buntstift.py                 schreibt vendor/cards-buntstift
    python tools/kartendesigns/buntstift.py ORDNER [MONAT …]  zeichnet zur Probe nur einen Bogen dorthin

Dicke Umrisse, schräg ausgemalt und nie ganz genau bis zum Rand, lachende Gesichter, rote Backen, Wiese aus Zickzack. Die Farben kommen aus
einer einzigen Schachtel mit vierzehn Stiften, gemischt wird nicht. Dahinter steckt wachs.py: Jeder Strich bleibt an den Höhen des Papiers
hängen. Die vier Karten eines Monats sind eine einzige breite Zeichnung, in der Reihenfolge der Sammlung (REIHE in linien.py). Was den Wert
einer Karte zeigt, steht ganz auf ihr. Alles ist für dieses Deck gezeichnet, ohne Vorlage. Die Bänder sind Geschenkbänder mit Schleife. Braucht numpy, scipy und pillow.
"""
from functools import lru_cache
from schreiben import SPRUCH, striche
from wachs import *

ROT, ORANGE, GELB, GRUEN, TANNE, BLAU, NACHT, BRAUN, SCHWARZ, ROSA, GRAU, PINK = "#e23a2a", "#ef8622", "#f6c021", "#58a83c", "#1f7d4c", "#3d95d4", "#2b438f", "#85502a", "#2c2624", "#f2899c", "#a3b4c4", "#dd4f92"
LILA, VIOLETT, HAUT, DUNKELROT, KAKAO, HIMMEL = "#a583cf", "#6f479f", "#f6cfae", "#a81f22", "#4c2a12", "#8cc4ea"
PAPIER = "#fcf1df"


# ---------------------------------------------------------------- Handgriffe
def fl(B, p, farbe, rand=SCHWARZ, winkel=-38, d=19, b=20, druck=.74, dick=15, leer=True, ecken=False, ueber=5, zweit=None, schritt=34, kreuz=12):
    """Eine Form ausmalen und umranden; zweit: eine zweite Farbe schräg darüber"""
    p = np.asarray(p, float)
    if leer:
        B.frei(p)
    if farbe:
        B.schraffur(p, farbe, winkel, d, b, druck, streu=.3, ueber=ueber)
    if zweit:
        B.schraffur(p, zweit, winkel + kreuz, d * 1.9, b * .9, druck * .8, streu=.4)
    if rand:
        q = p if ecken else gleich(np.concatenate([p, p[:1]]), schritt)[:-1]
        B.umriss(q, rand, dick, .96, glatt=not ecken, zitter=min(2.2, dick * .14))


def rd(p, n=10):
    return spline(p, n, True)


def oval(x, y, a, b, w=0, n=40):
    return leg(rund(0, 0, 1, n) * [a, b], x, y, 1, w)


def blatt(B, x, y, L, w, b=.42, farbe=GRUEN, rand=TANNE, ader=True, dick=10):
    """Einfaches Blatt, das bei x, y am Stiel sitzt"""
    p = leg(rd([(0, 0), (L * .28, -L * b * .46), (L * .66, -L * b * .42), (L, 0), (L * .66, L * b * .42), (L * .28, L * b * .46)], 6), x, y, 1, w)
    fl(B, p, farbe, rand, w + 52, 14, 16, .8, dick, schritt=24)
    if ader:
        B.zug([pol(L * .08, w, x, y), pol(L * .8, w, x, y)], rand, dick * .7, .85, 1)


def sonne(B, x, y, R, farbe=GELB, rand=ORANGE, strahlen=10, w0=8):
    r = B.r
    s = rund(x, y, R, 40)
    fl(B, s, farbe, rand, -40, 20, 20, .8, 21, schritt=60)
    for i in range(strahlen):
        w = w0 + 360 * i / strahlen
        B.zug([pol(R * 1.36 + r.uniform(-8, 8), w, x, y), pol(R * 1.36 + r.uniform(50, 78), w + r.uniform(-4, 4), x, y)], rand, 21, .95)


def wolke(B, x, y, g=1., farbe=BLAU, innen=BLAU, druck=.46):
    """Wolke aus ein paar Bögen, Mitte x, y"""
    f = lambda p: np.array(p, float) * g + [x, y]
    kern = [(-165, 48), (-180, 6), (-140, -38), (-85, -30), (-48, -88), (22, -92), (58, -44), (120, -42), (150, 12), (112, 58), (40, 52), (-18, 78), (-86, 54)]
    B.frei(spline(f(kern), 8, True))
    B.schraffur(spline(f(kern), 8, True), innen, -42, 25, 16, druck, streu=.35)
    for q in ([(-150, 56), (-190, 22), (-172, -30), (-112, -40), (-90, -14)], [(-106, -22), (-74, -90), (2, -106), (48, -74), (50, -38)], [(44, -50), (104, -64), (160, -18), (140, 44), (86, 56)], [(104, 42), (58, 88), (-12, 78), (-24, 52)], [(-10, 66), (-62, 92), (-122, 84), (-154, 50)]):
        B.zug(f(q), farbe, 17, .95, 1.6)


def gesicht(B, x, y, g=1., mund=True, blick=(0, 0), backen=True, zu=False):
    """Zwei Punktaugen, Lächeln, rote Backen"""
    for s in (-1, 1):
        if zu:  # schläft
            B.zug([(x + s * 34 * g - 15 * g, y - 4 * g), (x + s * 34 * g, y + 8 * g), (x + s * 34 * g + 15 * g, y - 4 * g)], SCHWARZ, 9 * g + 2, .97, .5)
        else:
            B.punkt(x + s * 32 * g + blick[0], y + blick[1], 10 * g, SCHWARZ)
        if backen:
            B.schraffur(rund(x + s * 62 * g, y + 34 * g, 20 * g), ROSA, -40, 10, 12 * g + 2, .85)
    if mund:
        B.zug([(x - 26 * g, y + 34 * g), (x, y + 52 * g), (x + 26 * g, y + 33 * g)], SCHWARZ, 9 * g + 1, .97, .6)


def band(B, x, farbe, dunkel, monat=0, y0=330, y1=1290, b=170, neig=0., schleife=True):
    """Geschenkband mit Schleife, hängt bei x; im Januar, Februar und März steht darauf ein Gruß"""
    r = B.r
    q = np.array([(x - b / 2, y0), (x + b / 2, y0), (x + b / 2 + neig * .5 + 7, (y0 + y1) / 2), (x + b / 2 + neig, y1), (x + neig, y1 - b * .44), (x - b / 2 + neig, y1 + 8), (x - b / 2 + neig * .5 - 6, (y0 + y1) / 2)], float)
    B.frei(q)
    B.schraffur(q, farbe, -32, 19, 24, .92, streu=.25, ueber=4); B.schraffur(q, farbe, 52, 44, 20, .6, streu=.3)
    B.umriss(q, dunkel, 17, .97, glatt=False, zitter=2.4)
    if schleife:
        for s in (-1, 1):
            p = np.array([(x + s * 14, y0 - 6), (x + s * 74, y0 - 84), (x + s * 148, y0 - 78), (x + s * 158, y0 - 8), (x + s * 96, y0 + 40)])
            fl(B, rd(p), farbe, dunkel, -32 if s > 0 else -62, 18, 23, .95, 16, schritt=44)
            B.zug([(x + s * 42, y0 - 16), (x + s * 96, y0 - 30)], dunkel, 12, .85, 1)
        fl(B, rund(x, y0 - 4, 32, 30), farbe, dunkel, 20, 15, 20, 1.0, 15)
    if monat in SPRUCH:
        t = SPRUCH[monat]
        h = (y1 - b * .5 - y0 - 50) / len(t)
        for i, z in enumerate(t):
            yy = y0 + 62 + h * (i + .5)
            for s in striche(z, x + neig * (yy - y0) / (y1 - y0), yy, min(b * .72, h * .9), r.normal(0, 3)):
                B.zug(s, SCHWARZ, 15, 1.12, 1, an=0, ab=.06, deck=1)


# ---------------------------------------------------------------- Pflanzen
def polster(B, x, y, R):
    """Nadelpolster einer Kiefer"""
    r = B.r
    q = rd([(x - R, y + 18), (x - R * .72, y - R * .24), (x - R * .2, y - R * .46), (x + R * .4, y - R * .42), (x + R * .86, y - R * .14), (x + R, y + 20), (x + R * .3, y + 32), (x - R * .5, y + 32)], 8)
    B.frei(q)
    B.schraffur(q, TANNE, -18, 18, 21, .84, streu=.3, ueber=6, zitter=2.5); B.schraffur(q, GRUEN, 40, 44, 15, .6, streu=.4)
    n = int(R / 8)
    for i in range(n + 1):
        w = -168 + 156 * i / n
        px, py = x + R * .96 * math.cos(math.radians(w)), y + 14 + R * .56 * math.sin(math.radians(w))
        B.zug([(px, py), pol(r.uniform(24, 38) * (R / 100) ** .5, w * .6 - 36 + r.normal(0, 6), px, py)], GRUEN if i % 2 else TANNE, 14, .97, .8)
    B.umriss(gleich(np.concatenate([q, q[:1]]), 44)[:-1], TANNE, 16, .95, zitter=2)


def kiefer(B, x, y, g=1., spiegel=1, polst=None, oben=()):
    """Krumme Kiefer, Fuß bei x, y"""
    f = lambda p: np.array(p, float) * [spiegel * g, g] + [x, y]
    B.zug(f([(0, 0), (-18, -120), (36, -230), (2, -350), (42, -460), (30, -580), *oben]), BRAUN, 42 * g, 1.05, 3, breiten=(1.25, 1.05, .9, .8, .55)); B.zug(f([(14, 0), (2, -120), (54, -230), (20, -350), (54, -450)]), "#5f3517", 15 * g, .8, 2)
    B.zug(f([(30, -220), (110, -260), (130, -290)]), BRAUN, 22 * g, .98, 2); B.zug(f([(6, -320), (-54, -360), (-74, -390)]), BRAUN, 20 * g, .98, 2)
    for px, py, R in polst or ((110, -300, 104), (-68, -400, 100), (98, -490, 100), (20, -610, 96)):
        polster(B, *f([(px, py)])[0], R * g)


def zapfen(B, x, y, g=1.):
    p = rd(np.array([(-26, -36), (26, -36), (38, 0), (22, 42), (0, 56), (-22, 42), (-38, 0)]) * g + [x, y])
    fl(B, p, BRAUN, KAKAO, 20, 15, 18, .95, 11, schritt=26)
    for i in (-14, 10, 32):
        B.zug([(x - 26 * g, y + i * g), (x, y + (i + 12) * g), (x + 26 * g, y + i * g)], KAKAO, 9, .95, .6)


def ast(B, p, b, farbe=BRAUN, schatten=KAKAO, breiten=(1.2, 1, .8, .45)):
    B.zug(p, farbe, b, 1.08, 3, breiten=breiten)
    B.zug(np.array(p, float) + [b * .22, b * .2], schatten, b * .34, .8, 2, breiten=breiten)


def pflaume(B, x, y, R=62, farbe=ROT, rand=DUNKELROT, w0=None):
    """Fünf runde Blätter, wie mit dem Finger gestempelt"""
    w0 = B.r.uniform(0, 72) if w0 is None else w0
    for i in range(5):
        px, py = pol(R * .56, w0 + i * 72, x, y)
        fl(B, rund(px, py, R * .47, 22), farbe, rand, w0 + i * 72, 13, 18, .96, max(R * .15, 7), ueber=2, schritt=18)
    for i in range(5):
        a = pol(R * .44, w0 + 36 + i * 72, x, y); B.zug([(x, y), a], GELB, max(R * .11, 6), 1.1, .4)
    B.punkt(x, y, R * .20, GELB, 1.2)


def knospe(B, x, y, R=20, farbe=ROT, rand=DUNKELROT):
    fl(B, rund(x, y, R, 18), farbe, rand, 20, 11, 15, 1.0, 8, ueber=1, schritt=14)


def kirsche(B, x, y, R=70, farbe=ROSA, rand=PINK, w0=None):
    """Fünf Blätter mit Kerbe, rosa"""
    w0 = B.r.uniform(0, 72) if w0 is None else w0
    t = np.linspace(0, math.tau, 120, endpoint=False); u = (np.degrees(t) % 72) - 36
    rr = R * (.46 + .54 * np.cos(np.radians(u) * 2.5) ** .55) - R * .22 * np.exp(-(u / 6.5) ** 2)
    p = np.stack([x + rr * np.cos(t + math.radians(w0)), y + rr * np.sin(t + math.radians(w0))], 1)
    fl(B, p, farbe, rand, w0 - 30, 15, 18, .72, max(R * .14, 7), ueber=2, schritt=R * .2)
    for i in range(5):
        a = pol(R * .48, w0 + i * 72, x, y); B.zug([(x, y), a], PINK, max(R * .09, 5), 1.0, .4); B.punkt(*a, R * .075, GELB, 1.2)
    B.punkt(x, y, R * .14, PINK, 1.2)


def traube(B, x, y, L=420, b=62, w=0.):
    """Glyzinie: lauter Kringel, unten spitz"""
    r = B.r
    n = int(L / 42)
    B.zug([(x, y - 46), (x, y)], TANNE, 11, .95, 1)
    for i in range(n):
        t = i / (n - 1); yy = y + 20 + (L - 30) * t; m = max(1, round((1 - t ** 1.5) * b / 20)); xx = x + w * t * t
        for j in range(m + 1 if t < .8 else 1):
            px = xx + (j - (m if t < .8 else 0) / 2) * 39 + r.normal(0, 4)
            fl(B, rund(px, yy + r.normal(0, 6), 23 - 7 * t, 16), LILA if (i + j) % 3 else VIOLETT, VIOLETT, r.uniform(0, 90), 11, 14, .92, 8, ueber=1, schritt=13)


def fieder(B, x, y, L, w, n=5, farbe=GRUEN):
    """Gefiedertes Blatt der Glyzinie"""
    e = pol(L, w, x, y); B.zug([(x, y), pol(L * .5, w - 6, x, y), e], TANNE, 9, .95, 1)
    for i in range(n):
        p = pol(L * (.25 + .7 * i / n), w - 4, x, y)
        for s in (-1, 1):
            blatt(B, *p, L * .34, w + s * 58, .5, farbe, TANNE, False, 8)
    blatt(B, *e, L * .34, w, .5, farbe, TANNE, False, 8)


def halm(B, x, y, h, neig, b=36, farbe=GRUEN):
    """Schwertblatt"""
    q = rd([(x - b / 2, y), (x - b * .42 + neig * .3, y - h * .55), (x + neig, y - h), (x + b * .42 + neig * .34, y - h * .5), (x + b / 2, y)], 6)
    fl(B, q, farbe, TANNE, 82, 15, 17, .85, 11, schritt=50)


def iris(B, x, y, g=1., farbe=VIOLETT, hell=LILA, stiel=None):
    """Schwertlilie: drei Blätter stehen, drei hängen, mit gelber Zunge"""
    if stiel:
        B.zug([(x, y + 40 * g), ((x + stiel[0]) / 2 + 6, (y + stiel[1]) / 2), stiel], TANNE, 20 * g, 1.0, 2); B.zug([(x - 4, y + 60 * g), ((x + stiel[0]) / 2, (y + stiel[1]) / 2)], GRUEN, 9 * g, .9, 1)
    f = lambda p: np.array(p, float) * g + [x, y]
    for s in (-1, 1):
        fl(B, rd(f([(0, -4), (s * 24, -74), (s * 62, -128), (s * 78, -96), (s * 54, -30)])), hell, VIOLETT, 60 * s, 14, 17, .88, 11, schritt=26)
    fl(B, rd(f([(-22, -10), (-34, -84), (0, -148), (34, -84), (22, -10)])), hell, VIOLETT, 84, 14, 17, .9, 11, schritt=26)
    for s in (-1, 1):
        fl(B, rd(f([(0, 0), (s * 62, -26), (s * 136, 6), (s * 152, 74), (s * 104, 98), (s * 62, 50)])), farbe, NACHT, 30 * s, 14, 18, .92, 12, schritt=28)
        B.zug(f([(s * 22, 2), (s * 78, 18), (s * 104, 48)]), GELB, 15 * g, 1.1, 1)
    fl(B, rd(f([(-28, 6), (-56, 70), (-30, 136), (0, 150), (30, 136), (56, 70), (28, 6)])), farbe, NACHT, 80, 14, 18, .92, 12, schritt=28)
    B.zug(f([(0, 18), (2, 60), (0, 96)]), GELB, 17 * g, 1.1, 1)


def bogenrand(x, y, R, n, tief=.16, platt=1., w0=0.):
    """Kreis mit n runden Bögen am Rand"""
    t = np.linspace(0, math.tau, n * 10, endpoint=False)
    rr = R * (1 - tief + tief * np.abs(np.sin(t * n / 2)) ** .7)
    return np.stack([x + rr * np.cos(t + w0), y + rr * platt * np.sin(t + w0)], 1)


def pfingstrose(B, x, y, R=200, farbe=ROT, hell=ROSA, rand=DUNKELROT, blaetter=True):
    """Pfingstrose: Ringe aus Bögen, innen eine Schnecke"""
    if blaetter:
        for w in (18, 66, 114, 162, 205, -25):
            blatt(B, *pol(R * .78, w, x, y), R * .72, w + B.r.normal(0, 7), .52, GRUEN, TANNE, True, 12)
    fl(B, bogenrand(x, y, R, 11), farbe, rand, -36, 20, 24, .9, 16, schritt=R * .11)
    fl(B, bogenrand(x, y, R * .71, 9, w0=.3), hell, rand, 42, 19, 22, .86, 14, schritt=R * .1)
    fl(B, bogenrand(x, y, R * .44, 7, w0=.1), farbe, rand, -30, 17, 20, .95, 13, schritt=R * .08)
    t = np.linspace(0, 9, 24); B.zug(np.stack([x + R * .028 * t * np.cos(t), y + R * .028 * t * np.sin(t)], 1), GELB, 15, 1.15, 1)


def klee(B, st, ab=130, blueten=.56, g=1.):
    """Buschklee: Zweig mit Blättern in Paaren, oben runde rosa Blüten"""
    r = B.r
    c = spline(st, 20); B.zug(st, TANNE, 15, .95, 2.5); l = laenge(c)
    for q in np.arange(ab, l[-1], 78 * g):
        j = min(np.searchsorted(l, q), len(c) - 2); p = c[j]; t = c[j + 1] - c[j - 1]; w = math.degrees(math.atan2(t[1], t[0]))
        for se in (-1, 1):
            if q < l[-1] * blueten:
                blatt(B, *p, (64 + r.uniform(-6, 8)) * g, w + se * 58, .62, GRUEN, TANNE, False, 9)
            else:
                x, y = pol(36 * g, w + se * 72, *p); B.frei(rund(x, y, 24 * g, 14))
                B.schraffur(rund(x, y, 26 * g, 12), PINK, r.uniform(0, 180), 12, 17, .95, ueber=3); B.punkt(x, y, 8 * g, GELB, 1.15)


def susuki(B, x, y, h, neig, farbe=(ORANGE, GELB, BRAUN)):
    """Silbergras: Stängel mit einem Besen obendrauf"""
    r = B.r
    st = [(x, y), (x + neig * .2, y - h * .55), (x + neig, y - h)]
    c = spline(st, 20); B.zug(st, GRUEN, 11, .95, 1.5)
    n = senkrecht(c); k = int(len(c) * .58); t = c[-1] - c[k]; w = math.degrees(math.atan2(t[1], t[0])); s = 1 if neig >= 0 else -1
    for i in range(15):
        p = c[int(k + (len(c) - 1 - k) * i / 14)]
        for a in (s * 34, s * 66, -s * 18):
            L = (78 - 36 * i / 14) * r.uniform(.8, 1.1)
            B.zug([p, pol(L * .55, w + a * .8, *p), pol(L, w + a * 1.25, *p)], farbe[r.integers(len(farbe))], 9.5, .95, .6, ab=.3)


def chrysantheme(B, x, y, R=150, farbe=GELB, rand=ORANGE, n=17, kern=ORANGE):
    """Chrysantheme: lange Blätter rundherum"""
    w0 = B.r.uniform(0, 30)
    for ring, (a, b, m) in enumerate(((.34, 1.0, n), (.16, .68, n - 5))):
        for i in range(m):
            w = w0 + ring * 11 + 360 * i / m; L = R * (b - a); br = R * math.tau * (b if ring else .8) / m * .42
            p = leg(rd([(0, -br * .28), (L * .55, -br * .52), (L * .92, -br * .42), (L, 0), (L * .92, br * .42), (L * .55, br * .52), (0, br * .28)], 5), *pol(R * a, w, x, y), 1, w)
            fl(B, p, farbe, rand, w, 12, 17, .95, 9, ueber=1, schritt=26)
    fl(B, rund(x, y, R * .2, 20), kern, KAKAO, 30, 13, 17, 1.0, 9, schritt=20)


def kikublatt(B, x, y, L, w):
    """Gelapptes Blatt der Chrysantheme"""
    p = [(0, 0), (.16, -.20), (.30, -.14), (.42, -.40), (.58, -.24), (.74, -.34), (.84, -.14), (1, 0), (.84, .14), (.74, .34), (.58, .24), (.42, .40), (.30, .14), (.16, .20)]
    fl(B, leg(spline(np.array(p) * L, 4, True), x, y, 1, w), GRUEN, TANNE, w + 50, 15, 17, .84, 11, schritt=22)
    B.zug([(x, y), pol(L * .8, w, x, y)], TANNE, 8, .9, 1)


def ahornblatt(B, x, y, R, w, farbe=ROT, rand=DUNKELROT, stiel=True):
    """Ahornblatt mit sieben Spitzen, w: wohin es zeigt"""
    p = []
    for a, L in ((-150, .46), (-104, .78), (-52, .95), (0, 1.1), (52, .95), (104, .78), (150, .46)):
        p += [pol(R * .34, a - 25), pol(R * L * .74, a - 8), pol(R * L, a), pol(R * L * .74, a + 8)]
    p = leg(np.array(p), x, y, 1, w)
    if stiel:
        B.zug([(x, y), pol(R * .7, w + 180, x, y), pol(R * .95, w + 168, x, y)], rand, 10, .95, 1)
    fl(B, p, farbe, rand, w + 40, 14, 18, .9, max(R * .09, 8), ecken=True, ueber=2)
    for a in (-52, 0, 52):
        B.zug([(x, y), pol(R * .62, w + a, x, y)], rand, 7, .8, .6)


def weide(B, x, y, L, neig=0., ab=.1, n=None):
    """Hängender Weidenzweig"""
    r = B.r
    st = [(x, y), (x + neig * .2, y + L * .5), (x + neig, y + L)]; c = spline(st, 24); B.zug(st, TANNE, 10, .95, 2); l = laenge(c)
    for i, q in enumerate(np.arange(L * ab, L * .99, 44)):
        j = min(np.searchsorted(l, q), len(c) - 2); t = c[j + 1] - c[j]; w = math.degrees(math.atan2(t[1], t[0]))
        for s in (-1, 1):
            a = pol(58 * r.uniform(.85, 1.15), w + s * r.uniform(28, 44), *c[j]); B.zug([c[j], a], GRUEN if (i + s) % 3 else TANNE, 17, .97, .8, breiten=(.5, 1, .9, .4))


def kiri(B, x, y, R, w=90, farbe=GRUEN):
    """Großes Blatt der Paulownie, drei Zipfel; w: wohin die Spitze zeigt"""
    p = leg(rd(np.array([(0, 0), (-.16, -.34), (.06, -.72), (.34, -.94), (.50, -.60), (.78, -.48), (1.14, 0), (.78, .48), (.50, .60), (.34, .94), (.06, .72), (-.16, .34)]) * R, 6), x, y, 1, w)
    fl(B, p, farbe, TANNE, w - 48, 20, 23, .84, 15, schritt=R * .16)
    for a, L in ((0, .96), (-62, .78), (62, .78)):
        B.zug([(x, y), pol(R * L * .9, w + a, x, y)], TANNE, 12, .92, 1.5)
        for t in (.4, .62):
            q = pol(R * L * t, w + a, x, y)
            for s in (-1, 1):
                B.zug([q, pol(R * .17, w + a + s * 46, *q)], TANNE, 8, .85, .8)


def rispe(B, x, y, h, neig=0., g=1.):
    """Blütenrispe der Paulownie, steht auf x, y"""
    B.zug([(x, y), (x + neig * .4, y - h * .5), (x + neig, y - h)], BRAUN, 14 * g, 1.0, 1.5)
    n = max(3, int(h / (88 * g)))
    for i in range(1, n):
        t = .22 + .72 * i / n; px, py = x + neig * t, y - h * t; s = (1.1 - .45 * t) * g
        for q in (-1, 1):
            a = np.array([px + q * 42 * s, py - 30 * s]); B.zug([(px, py), a], BRAUN, 9 * g, .95, .8)
            fl(B, leg(rd([(-8, 0), (14, -17), (46, -19), (66, 0), (46, 19), (14, 17)], 6), *a, s, -38 if q > 0 else -142), LILA if i % 2 else VIOLETT, VIOLETT, 40 * q, 12, 17, .95, 10, ueber=2, schritt=20)
    fl(B, leg(rd([(-8, 0), (14, -17), (46, -19), (66, 0), (46, 19), (14, 17)], 6), x + neig, y - h, g * .8, -86), LILA, VIOLETT, 20, 12, 16, .95, 10, schritt=20)
    for q in (-1, 1):
        stern(B, x + neig * .1 + q * 52 * g, y - h * .1 - 20 * g + (q + 1) * 12 * g, 76 * g, -90 + q * 14)


def stern(B, x, y, R, w):
    """Blüte der Paulownie: Glocke mit fünf Spitzen"""
    p = np.array([pol(R * (1 if i % 2 == 0 else .52), w + i * 36, x, y) for i in range(10)])
    fl(B, p, VIOLETT, NACHT, w, 13, 18, .92, max(R * .15, 9), ecken=True, ueber=1)
    for a in (-24, 0, 24):
        B.zug([pol(R * .1, w + 180, x, y), pol(R * .56, w + a, x, y)], GELB, R * .09 + 3, 1.15, .6)


# ---------------------------------------------------------------- Figuren
def kranich(B):
    r = B.r
    for p in ([(300, 905), (190, 835), (92, 838)], [(290, 930), (170, 895), (66, 922)], [(300, 958), (180, 965), (88, 1010)], [(325, 985), (225, 1032), (150, 1092)]):
        B.zug(p, SCHWARZ, 40, .98, 2, breiten=(.9, 1.1, .6))
    k = rd([(262, 870), (318, 770), (440, 730), (560, 778), (598, 880), (545, 985), (410, 1030), (295, 985)])
    B.schraffur(k, GRAU, -32, 31, 15, .40, streu=.35); B.umriss(k[::10], SCHWARZ, 17, .97, zitter=2.4)
    B.zug([(330, 845), (420, 815), (520, 850), (528, 905), (480, 918), (452, 896), (440, 948), (392, 950), (374, 914), (350, 958), (308, 930)], SCHWARZ, 13, .9, 1.6)
    B.zug([(405, 1030), (416, 1190), (400, 1390)], SCHWARZ, 17, .98, 2)
    for t in ((322, 1412), (395, 1432), (474, 1408)):
        B.zug([(400, 1388), t], SCHWARZ, 15, .98)
    B.zug([(478, 1016), (592, 1120), (486, 1210)], SCHWARZ, 16, .98, 2, glatt=False)
    for t in ((430, 1188), (432, 1232), (478, 1268)):
        B.zug([(488, 1208), t], SCHWARZ, 14, .98)
    h = rohr(spline([(600, 440), (548, 540), (568, 650), (500, 770)], 10), (52, 56, 60, 84))
    B.schraffur(h, SCHWARZ, 62, 14, 19, .88, ueber=4); B.umriss(h[::6], SCHWARZ, 15, .95)
    B.frei(rund(628, 420, 70))
    B.schraffur([(560, 404), (584, 352), (636, 336), (686, 358), (698, 392), (630, 384)], ROT, 20, 11, 19, 1.1, ueber=4); B.umriss(rund(628, 420, 72, 12, .92), SCHWARZ, 15, .97, zitter=1.8)
    sch = [(694, 398), (842, 440), (690, 458)]
    B.schraffur(sch, GELB, 12, 14, 17, .95); B.zug([(692, 396), (846, 438)], ORANGE, 15, .95); B.zug([(846, 440), (690, 460)], ORANGE, 15, .95)
    B.punkt(654, 414, 12.5, SCHWARZ); B.zug([(630, 450), (652, 466), (680, 458)], SCHWARZ, 10, .95, .6); B.schraffur(rund(604, 440, 20), ROSA, -40, 10, 12, .8)


def note(B, x, y, g=1., doppelt=False):
    for dx in ((0, 62 * g) if doppelt else (0,)):
        B.schraffur(oval(x + dx, y, 24 * g, 18 * g, -18), SCHWARZ, 20, 9, 14, 1.1, ueber=1); B.zug([(x + dx + 18 * g, y - 6), (x + dx + 20 * g, y - 92 * g)], SCHWARZ, 11 * g, 1.0, .8)
    if doppelt:
        B.zug([(x + 18 * g, y - 92 * g), (x + 84 * g, y - 98 * g)], SCHWARZ, 20 * g, 1.1, .8)
    else:
        B.zug([(x + 20 * g, y - 92 * g), (x + 52 * g, y - 70 * g), (x + 48 * g, y - 42 * g)], SCHWARZ, 11 * g, 1.0, .8)


def grasmuecke(B, x, y, g=1.):
    """Dick und grün, singt aus vollem Hals, den Schnabel nach oben"""
    f = lambda p: np.array(p, float) * g + [x, y]
    for p in ([(-130, 40), (-230, 74), (-300, 130)], [(-120, 70), (-206, 124), (-262, 192)]):
        B.zug(f(p), TANNE, 36 * g, 1.0, 2, breiten=(.8, 1.1, .8))
    for s in (-20, 44):
        B.zug(f([(s, 130), (s + 4, 208)]), KAKAO, 12, 1.0, 1)
        for d in (-26, 0, 26):
            B.zug(f([(s + 4, 206), (s + 4 + d, 224)]), KAKAO, 11, 1.0, .6)
    k = rd(f([(-166, 30), (-130, -66), (-40, -128), (20, -206), (96, -218), (150, -160), (152, -70), (140, 30), (80, 116), (-20, 146), (-112, 110)]))
    fl(B, k, "#9db53a", TANNE, -40, 21, 24, .86, 17, zweit=GRUEN)
    fl(B, rd(f([(128, -30), (132, 30), (76, 104), (-10, 126), (20, 50), (70, -20)])), "#f7e9a8", None, 30, 18, 20, .9)
    fl(B, rd(f([(-120, 20), (-60, -56), (40, -40), (50, 10), (6, 24), (0, 54), (-44, 50), (-60, 76), (-104, 62)])), GRUEN, TANNE, -24, 18, 20, .92, 14)
    for p in ([(132, -190), (214, -262), (158, -150)], [(152, -150), (232, -166), (148, -110)]):
        fl(B, f(p), ORANGE, KAKAO, 30, 12, 16, 1.0, 10, ecken=True, ueber=1)
    B.frei(rund(*f([(78, -152)])[0], 21 * g, 20)); B.punkt(*f([(82, -154)])[0], 13 * g, SCHWARZ); B.zug(f([(44, -184), (78, -198), (110, -186)]), TANNE, 9, .9, .6)
    B.schraffur(rund(*f([(62, -100)])[0], 22 * g), ROSA, -40, 10, 13, .95)


def kuckuck(B, x, y, g=1.):
    """Fliegt nach links und ruft; Flügel hoch, Bauch gestreift"""
    f = lambda p: np.array(p, float) * g + [x, y]
    for p in ([(190, 30), (320, 40), (420, 86)], [(186, 52), (300, 92), (388, 158)], [(170, 70), (268, 138), (330, 220)]):
        B.zug(f(p), NACHT, 42 * g, 1.0, 2, breiten=(.8, 1.1, .9)); B.zug(f([p[1], p[2]]), HIMMEL, 10, .9, 1)
    fl(B, rd(f([(40, -40), (30, -170), (80, -300), (176, -372), (196, -300), (262, -290), (236, -214), (276, -170), (214, -120), (190, -30)])), BLAU, NACHT, -62, 22, 24, .82, 17)
    k = rd(f([(-236, -10), (-200, -76), (-120, -86), (-20, -66), (110, -46), (210, 10), (190, 74), (80, 112), (-60, 106), (-170, 70)]))
    fl(B, k, BLAU, NACHT, -30, 21, 23, .85, 17)
    fl(B, rd(f([(-150, 40), (-40, 30), (90, 34), (176, 50), (80, 100), (-60, 98)])), "#fff8ec", None, 0, 30, 18, .5)
    for i in range(6):
        q = -112 + i * 46; B.zug(f([(q, 40), (q + 10, 66), (q + 4, 92)]), NACHT, 12 * g, .97, .8)
    fl(B, rd(f([(30, 0), (70, -50), (150, -24), (170, 40), (120, 30), (104, 62), (62, 40)])), NACHT, NACHT, -20, 17, 19, .9, 13)
    for p in ([(-222, -40), (-312, -64), (-232, -2)], [(-234, -6), (-300, 30), (-206, 24)]):
        fl(B, f(p), GELB, ORANGE, 20, 12, 16, 1.0, 11, ecken=True, ueber=1)
    B.frei(rund(*f([(-168, -28)])[0], 24 * g, 20)); B.umriss(rund(*f([(-168, -28)])[0], 24 * g, 9), SCHWARZ, 8, .95, zitter=.6); B.punkt(*f([(-172, -28)])[0], 11 * g, SCHWARZ)
    B.schraffur(rund(*f([(-128, 20)])[0], 22 * g), ROSA, -40, 10, 13, .95)


def falter(B, x, y, g, w, a, b, punkt):
    """Schmetterling von vorn, mit Gesicht"""
    f = lambda p: leg(np.array(p, float), x, y, g, w)
    for s in (-1, 1):
        fl(B, rd(f([(s * 18, -20), (s * 70, -150), (s * 190, -214), (s * 276, -150), (s * 250, -40), (s * 120, 6)])), a, SCHWARZ, 40 * s + w, 20, 23, .9, 15, schritt=40)
        fl(B, rd(f([(s * 18, 10), (s * 130, 16), (s * 214, 76), (s * 196, 176), (s * 110, 206), (s * 44, 110)])), b, SCHWARZ, -40 * s + w, 20, 23, .9, 15, schritt=40)
        for px, py, R in ((178, -126, 40), (126, 112, 34)):
            fl(B, rund(*f([(s * px, py)])[0], R * g, 24), punkt, SCHWARZ, 20, 13, 17, .98, 9, schritt=26)
        B.zug(f([(s * 10, -74), (s * 34, -140), (s * 74, -176), (s * 96, -150), (s * 74, -136)]), SCHWARZ, 10 * g + 2, .97, .8)
    fl(B, rd(f([(-20, -40), (20, -40), (24, 60), (0, 176), (-24, 60)])), BRAUN, SCHWARZ, 10, 14, 18, .95, 12, schritt=34)
    k = rund(*f([(0, -66)])[0], 42 * g, 26); fl(B, k, HAUT, SCHWARZ, 30, 15, 18, .8, 12, schritt=30)
    m = f([(0, -72)])[0]; gesicht(B, *m, .46 * g, backen=False)


def eber(B):
    r = B.r
    for x, x2 in ((372, 360), (468, 474), (640, 632), (734, 748)):
        q = [(x - 34, 1060), (x + 34, 1060), (x2 + 28, 1290), (x2 - 28, 1290)]
        B.schraffur(q, BRAUN, 80, 17, 20, .8); B.umriss(q, KAKAO, 15, .95, glatt=False)
        h = [(x2 - 32, 1292), (x2 + 32, 1292), (x2 + 36, 1346), (x2 - 38, 1346)]
        B.schraffur(h, SCHWARZ, 5, 15, 19, .95); B.zug([(x2, 1346), (x2, 1312)], PAPIER, 8, 1.0)
    k = rd([(176, 985), (190, 905), (268, 868), (330, 770), (455, 700), (610, 694), (752, 760), (826, 890), (806, 1020), (700, 1100), (520, 1120), (350, 1104), (240, 1062)])
    B.schraffur(k, ORANGE, -38, 30, 22, .55, streu=.3); B.schraffur(k, BRAUN, -32, 21, 22, .70, streu=.3, ueber=6); B.umriss(k[::10], KAKAO, 20, .97, zitter=3)
    for t in np.linspace(.0, 1, 15):  # Borsten
        c = spline([(372, 738), (455, 700), (610, 694), (752, 760), (824, 880)], 20); j = int(t * (len(c) - 2)); n = senkrecht(c)[j]
        B.zug([c[j], c[j] - n * r.uniform(58, 86) + [14, 0]], SCHWARZ, 15, .98, 1)
    for x, y in ((560, 800), (640, 850), (560, 905), (700, 940), (620, 985), (740, 850)):
        B.zug([(x - 22, y + 4), (x + 24, y - 6)], GELB, 17, 1.05, 1)
    B.zug([(822, 905), (868, 880), (892, 912), (862, 936), (846, 904), (884, 862), (926, 872)], KAKAO, 15, .95, 1)
    for o in ([(318, 778), (300, 660), (392, 722)], [(412, 716), (428, 604), (494, 694)]):
        fl(B, o, BRAUN, KAKAO, 70, 15, 18, .85, 16, ecken=True); m = np.mean(o, 0) + [0, 12]; B.zug([m, m + [2, -34]], ROSA, 16, 1.0)
    fl(B, rund(176, 975, 62, 30, 1.18), ROSA, KAKAO, -40, 15, 19, .86, 16)
    for x in (156, 194):
        B.punkt(x, 972, 9, KAKAO, platt=1.4)
    B.frei(rund(330, 880, 33)); B.umriss(rund(330, 880, 33, 10), SCHWARZ, 11, .97); B.punkt(321, 886, 15, SCHWARZ)
    B.zug([(228, 1030), (290, 1064), (360, 1030)], "#3a1f0e", 14, .98, 1)
    z = [(262, 1050), (272, 976), (308, 1052)]; B.frei(z); B.umriss(z, SCHWARZ, 9, .97, glatt=False); B.schraffur(rund(402, 972, 34), ROSA, -40, 14, 17, .9)


def gans(B, x, y, g=1., w=-8):
    """Wildgans, fliegt nach rechts, Hals lang"""
    f = lambda p: leg(np.array(p, float), x, y, g, w)
    fl(B, rd(f([(10, -40), (40, -150), (110, -260), (190, -320), (196, -250), (176, -170), (140, -90), (100, -40)])), GRAU, SCHWARZ, 62 + w, 20, 22, .85, 14)
    fl(B, rd(f([(-190, -16), (-236, -44), (-226, 4), (-250, 34), (-176, 30)])), SCHWARZ, SCHWARZ, 10, 16, 19, .9, 11)
    fl(B, rd(f([(-196, 8), (-120, -46), (20, -56), (120, -30), (210, -52), (262, -52), (262, -14), (212, -2), (130, 40), (10, 70), (-120, 54)])), BRAUN, SCHWARZ, -30 + w, 20, 22, .78, 15)
    B.schraffur(rd(f([(-130, 28), (0, 22), (110, 20), (20, 62), (-100, 50)])), "#fbe9cc", w, 15, 18, 1.0)
    fl(B, rund(*f([(262, -36)])[0], 42 * g, 24), BRAUN, SCHWARZ, 20, 17, 20, .9, 13, schritt=28)
    fl(B, f([(298, -54), (364, -30), (296, -14)]), ORANGE, KAKAO, 10, 12, 16, 1.0, 10, ecken=True, ueber=1)
    fl(B, rd(f([(-96, -10), (-116, -60), (-150, -86), (-130, -126), (-170, -160), (-142, -196), (-180, -240), (-150, -270), (-176, -330), (-90, -300), (0, -210), (60, -110), (78, -10)])), "#d8b98c", SCHWARZ, 70 + w, 20, 22, .9, 15)
    m = f([(272, -44)])[0]; B.frei(rund(*m, 13 * g, 14)); B.punkt(*m, 8.5 * g, SCHWARZ)
    B.zug(f([(250, -14), (268, -6), (288, -12)]), SCHWARZ, 7, .95, .4)


def hirsch(B, x=480, y=1400):
    """Steht da und schaut her: Leib von der Seite, Gesicht von vorn"""
    f = lambda p: np.array(p, float) + [x, y]
    for a, b in ((-150, -166), (-74, -62), (118, 108), (196, 214)):
        q = f([(a - 26, -330), (a + 26, -330), (b + 18, -36), (b - 18, -36)]); fl(B, q, BRAUN, KAKAO, 82, 15, 18, .85, 13, ecken=True)
        h = f([(b - 21, -38), (b + 21, -38), (b + 24, 4), (b - 24, 4)]); fl(B, h, SCHWARZ, SCHWARZ, 5, 14, 18, .95, 9, ecken=True)
    fl(B, rd(f([(228, -496), (290, -540), (300, -486), (256, -450)])), "#fff8ec", KAKAO, 20, 30, 16, .4, 13)
    fl(B, rd(f([(-196, -430), (-150, -540), (-20, -536), (140, -560), (246, -500), (256, -380), (190, -296), (20, -280), (-130, -290), (-192, -350)])), ORANGE, KAKAO, -34, 23, 24, .68, 19, zweit=BRAUN)
    q = rd(f([(-188, -330), (-216, -430), (-212, -570), (-196, -720), (-88, -720), (-66, -620), (-10, -540), (30, -470), (-30, -380), (-110, -320)])); B.frei(q)
    B.schraffur(q, ORANGE, -46, 22, 24, .68, streu=.3); B.schraffur(q, BRAUN, -32, 42, 21, .55, streu=.4)
    B.schraffur(rd(f([(-204, -400), (-200, -560), (-170, -690), (-130, -600), (-120, -470), (-150, -370)])), "#fff6e4", 76, 17, 21, 1.15, ueber=3)
    B.zug(f([(-196, -730), (-212, -570), (-216, -430), (-180, -310)]), KAKAO, 18, .97, 2); B.zug(f([(-88, -720), (-62, -620), (-4, -544), (60, -538)]), KAKAO, 18, .97, 2)
    for px, py in ((0, -478), (78, -498), (160, -480), (40, -420), (122, -424), (200, -420), (4, -366), (84, -362), (164, -364)):
        fl(B, rund(*f([(px, py)])[0], 17, 14), "#fff8ec", None, 20, 12, 15, 1.1, ueber=2)
    # Geweih
    for s in (-1, 1):
        for p, b in (([(s * 34, -872), (s * 92, -960), (s * 110, -1080), (s * 80, -1190)], 26), ([(s * 82, -948), (s * 160, -1000), (s * 186, -1080)], 20), ([(s * 108, -1060), (s * 176, -1110), (s * 190, -1180)], 18), ([(s * 62, -916), (s * 34, -990), (s * 30, -1040)], 17)):
            B.zug(f(np.array(p) + [-140, 0]), KAKAO, b + 5, 1.0, 1.6, breiten=(1.1, 1, .8)); B.zug(f(np.array(p) + [-140, 0]), BRAUN, b * .5, .9, 1)
    # Kopf von vorn
    for s in (-1, 1):
        fl(B, rd(f(np.array([(s * 66, -830), (s * 176, -886), (s * 212, -850), (s * 156, -782), (s * 76, -776)]) + [-140, 0])), ORANGE, KAKAO, 30 * s, 17, 20, .85, 14); B.zug(f(np.array([(s * 100, -814), (s * 168, -846)]) + [-140, 0]), ROSA, 18, 1.0, 1)
    fl(B, rd(f(np.array([(-92, -830), (-60, -888), (0, -900), (60, -888), (92, -830), (76, -740), (46, -664), (0, -646), (-46, -664), (-76, -740)]) + [-140, 0])), ORANGE, KAKAO, -40, 20, 22, .74, 17, zweit=BRAUN)
    fl(B, rd(f(np.array([(-46, -716), (0, -740), (46, -716), (40, -668), (0, -652), (-40, -668)]) + [-140, 0])), "#fff3de", None, 20, 15, 18, 1.05, ueber=1)
    fl(B, rd(f(np.array([(-24, -718), (0, -726), (24, -718), (0, -690)]) + [-140, 0]), 6), SCHWARZ, None, 20, 10, 14, 1.1, ueber=1)
    gesicht(B, x - 140, y - 796, 1.15, mund=False); B.zug(f([(-168, -676), (-140, -664), (-112, -676)]), KAKAO, 9, .95, .5)


def dichter(B, x=560, y=1410):
    """Der Dichter unter dem Schirm, wie Kinder Menschen malen"""
    f = lambda p: np.array(p, float) + [x, y]
    for s in (-1, 1):  # Holzschuhe
        B.zug(f([(s * 52, -130), (s * 56, -26)]), HAUT, 24, 1.05, 1); fl(B, f([(s * 56 - 44, -26), (s * 56 + 44, -26), (s * 56 + 44, -6), (s * 56 - 44, -6)]), BRAUN, KAKAO, 4, 11, 15, 1.0, 10, ecken=True)
        for d in (-24, 24):
            B.zug(f([(s * 56 + d, -6), (s * 56 + d, 14)]), KAKAO, 14, 1.0, .5)
    # Kimono
    fl(B, rd(f([(-60, -540), (60, -540), (104, -420), (150, -140), (0, -112), (-150, -140), (-104, -420)]), 8), VIOLETT, NACHT, -38, 21, 24, .86, 18, zweit=BLAU, kreuz=78)
    for px, py in ((-70, -230), (20, -190), (84, -260), (-20, -290)):
        for w in range(0, 360, 72):
            B.punkt(*pol(13, w, *f([(px, py)])[0]), 7.5, GELB, 1.15)
    fl(B, f([(-96, -400), (96, -400), (102, -346), (-102, -346)]), ROT, DUNKELROT, 8, 15, 20, .98, 13, ecken=True)
    B.zug(f([(-34, -540), (6, -470), (40, -404)]), "#fff8ec", 20, 1.1, 1); B.zug(f([(34, -540), (-2, -470)]), "#fff8ec", 20, 1.1, 1)
    # Schirm
    B.zug(f([(150, -1010), (146, -700), (150, -360)]), KAKAO, 18, 1.0, 1.5)
    dach = [(-250, -792), (-226, -900), (-130, -1006), (0, -1050), (140, -1060), (290, -1010), (376, -910), (400, -800)]
    rand = [(400, -800), (320, -828), (240, -796), (160, -826), (76, -794), (-6, -824), (-88, -792), (-170, -822), (-250, -792)]
    p = np.concatenate([spline(f(dach), 8), spline(f(rand), 6)[1:-1]]); B.frei(p)
    sp = f([(104, -1076)])[0]; rr = f(rand)
    da = spline(f(dach), 12); k = int(np.argmin(abs(da[:, 0] - sp[0]))); aussen = {0: da[k:], 7: da[k::-1]}
    for i in range(8):
        u, v = rr[i], rr[i + 1]; w = lambda q: (sp + q) / 2 + [(q[0] - sp[0]) * .07, -16]
        q = np.concatenate([aussen[i], [v, w(v), sp]]) if i == 0 else np.concatenate([aussen[i], [u, w(u), sp]]) if i == 7 else [sp, w(u), u, v, w(v)]
        B.schraffur(q, (ROT, GELB)[i % 2], math.degrees(math.atan2(*((u + v) / 2 - sp)[::-1])), 15, 20, .95, ueber=2)
    for q in rr[1:-1]:
        B.zug([sp, (sp + q) / 2 + [(q[0] - sp[0]) * .07, -16], q], DUNKELROT, 11, .95, 1)
    B.zug(f(dach), SCHWARZ, 17, .97, 2); B.zug(spline(f(rand), 6)[::3], SCHWARZ, 15, .97, 1.2); B.zug([sp, sp - [0, 44]], SCHWARZ, 18, 1.0, .8)
    # Ärmel und Hand
    fl(B, rd(f([(72, -520), (150, -470), (196, -430), (176, -330), (104, -356), (62, -420)])), VIOLETT, NACHT, 40, 20, 22, .88, 15); B.punkt(*f([(160, -446)])[0], 22, HAUT, 1.2); B.umriss(rund(*f([(160, -446)])[0], 23, 10), SCHWARZ, 9, .95, zitter=.6)
    fl(B, rd(f([(-72, -520), (-150, -450), (-206, -350), (-160, -310), (-90, -380)])), VIOLETT, NACHT, -40, 20, 22, .88, 15); B.punkt(*f([(-200, -322)])[0], 20, HAUT, 1.2); B.umriss(rund(*f([(-200, -322)])[0], 21, 10), SCHWARZ, 9, .95, zitter=.6)
    # Kopf mit hohem Hut
    fl(B, rund(x, y - 634, 108, 50, .94), HAUT, SCHWARZ, -40, 21, 22, .74, 16, schritt=50)
    B.schraffur(f([(-108, -648), (-96, -712), (-40, -742), (40, -742), (96, -712), (108, -648), (70, -690), (0, -700), (-70, -690)]), SCHWARZ, 30, 14, 19, 1.05, ueber=3)
    fl(B, rd(f([(-50, -728), (-44, -806), (-10, -842), (34, -834), (50, -790), (46, -728)])), SCHWARZ, SCHWARZ, 60, 14, 19, 1.0, 12)
    gesicht(B, x, y - 634, 1.05)


def frosch(B, x, y, g=1.):
    """Springt mit ausgestreckten Beinen nach oben"""
    f = lambda p: np.array(p, float) * g + [x, y]
    for s, p in ((-1, [(-44, 40), (-120, 84), (-70, 140), (-130, 196)]), (1, [(44, 50), (110, 106), (54, 150), (100, 214)])):
        B.zug(f(p), TANNE, 30 * g, 1.0, 1.6, glatt=False); B.zug(f(p), GRUEN, 17 * g, .98, 1, glatt=False)
        for d in (-26, 0, 26):
            B.zug(f([p[-1], (p[-1][0] + d, p[-1][1] + 22)]), TANNE, 12 * g, 1.0, .5)
    for p in ([(-40, -20), (-110, -70), (-130, -120)], [(44, -20), (104, -84), (96, -140)]):
        B.zug(f(p), TANNE, 24 * g, 1.0, 1.2); B.zug(f(p), GRUEN, 13 * g, .98, 1)
        for d in (-20, 0, 20):
            B.zug(f([p[-1], (p[-1][0] + d, p[-1][1] - 20)]), TANNE, 10 * g, 1.0, .5)
    fl(B, oval(*f([(0, 20)])[0], 70 * g, 84 * g), GRUEN, TANNE, -40, 18, 21, .9, 14, schritt=34); B.schraffur(oval(*f([(0, 40)])[0], 40 * g, 52 * g), "#dbe88a", 20, 15, 18, 1.0)
    fl(B, oval(*f([(0, -62)])[0], 82 * g, 52 * g), GRUEN, TANNE, -30, 17, 20, .9, 14, schritt=34)
    for s in (-1, 1):
        m = f([(s * 44, -108)])[0]; fl(B, rund(*m, 27 * g, 20), "#fffaf0", TANNE, 0, 40, 14, .3, 12, schritt=18); B.punkt(m[0], m[1] - 3, 11 * g, SCHWARZ)
        B.schraffur(rund(*f([(s * 54, -54)])[0], 13 * g), ROSA, -40, 8, 11, 1.0)
    B.zug(f([(-44, -52), (0, -32), (44, -52)]), KAKAO, 10, .97, .6)


def schwalbe(B, x, y, g=1., w=0.):
    """Im Sturzflug nach links unten"""
    f = lambda p: leg(np.array(p, float), x, y, g, w)
    for s in (-1, 1):  # Gabelschwanz
        B.zug(f([(120, s * 14), (230, s * 40), (360, s * 104)]), NACHT, 30 * g, 1.05, 1.5, breiten=(1.2, .9, .3))
    fl(B, rd(f([(20, -40), (80, -170), (200, -300), (330, -380), (270, -250), (190, -120), (110, -30)])), NACHT, SCHWARZ, 54 + w, 20, 23, .92, 15)
    fl(B, rd(f([(-170, 0), (-120, -62), (-20, -66), (80, -46), (150, 0), (80, 50), (-30, 76), (-120, 56)])), NACHT, SCHWARZ, -34 + w, 19, 22, .92, 16)
    fl(B, rd(f([(-120, 30), (-20, 16), (100, 12), (60, 46), (-30, 68), (-100, 54)])), "#fff8ec", None, w, 30, 18, .5)
    fl(B, rd(f([(-166, 6), (-130, -10), (-90, 16), (-104, 50), (-140, 40)])), ROT, DUNKELROT, 30, 13, 18, 1.0, 9)
    fl(B, rd(f([(0, 0), (40, 130), (150, 270), (290, 360), (240, 220), (170, 90), (110, -6)])), NACHT, SCHWARZ, -54 + w, 20, 23, .95, 15); B.zug(f([(50, 60), (120, 170), (200, 260)]), BLAU, 13, .95, 1)
    fl(B, f([(-166, -12), (-232, 14), (-164, 18)]), GELB, KAKAO, 10, 11, 15, 1.0, 9, ecken=True, ueber=1)
    m = f([(-122, -26)])[0]; B.frei(rund(*m, 18 * g, 18)); B.punkt(*m, 10.5 * g, SCHWARZ)


def phoenix(B):
    """Der bunteste Vogel, den die Schachtel hergibt"""
    r = B.r
    # lange Schwanzfedern
    for p, a, b in (([(470, 640), (700, 640), (868, 800), (884, 1010)], ROT, GELB), ([(450, 680), (640, 760), (756, 940), (742, 1130)], ORANGE, BLAU), ([(420, 700), (540, 840), (600, 1010), (560, 1180)], GELB, ROT), ([(380, 710), (424, 860), (430, 1010), (376, 1150)], GRUEN, GELB), ([(480, 600), (730, 530), (900, 620), (936, 770)], VIOLETT, ORANGE)):
        B.zug(p, KAKAO, 46, .9, 2.4, breiten=(.7, .9, .9, .8)); B.zug(p, a, 35, 1.1, 2, breiten=(.7, .9, .9, .8))
        c = spline(p, 20)
        for j in range(14, len(c) - 8, 7):
            t = c[j + 1] - c[j]; w = math.degrees(math.atan2(t[1], t[0]))
            for s in (-1, 1):
                B.zug([pol(16, w + s * 90, *c[j]), pol(44, w + s * 130, *c[j])], a, 12, 1.0, .8)
        e = c[-1]; fl(B, oval(e[0], e[1] + 14, 48, 58), a, KAKAO, 30, 16, 20, 1.0, 13, schritt=32); fl(B, rund(e[0], e[1] + 20, 25, 20), b, KAKAO, 20, 12, 16, 1.05, 9, schritt=20); B.punkt(e[0], e[1] + 22, 9, NACHT)
    # Leib
    fl(B, rd([(222, 470), (290, 420), (400, 450), (500, 560), (510, 660), (420, 730), (300, 720), (220, 630), (196, 540)]), ROT, DUNKELROT, -36, 22, 25, .95, 19, zweit=ORANGE)
    for px, py in ((280, 600), (340, 640), (400, 660), (300, 670), (360, 590), (250, 560), (316, 540)):
        B.zug([(px - 20, py - 8), (px, py + 12), (px + 20, py - 8)], GELB, 11, 1.05, .6)
    # vorderer Flügel in Streifen
    fa = [ORANGE, GELB, GRUEN, BLAU, VIOLETT]
    sp = [(560, 90), (676, 130), (760, 210), (800, 310), (790, 410), (700, 470)]
    for i in range(5):
        a, b = np.array(sp[i]), np.array(sp[i + 1]); m = (a + b) / 2; d = m - [380, 540]; d = m + d / np.linalg.norm(d) * 50
        fl(B, rd([(370 + i * 18, 500 + i * 16), (a * .5 + np.array([390, 520]) * .5), a, d, b, (b * .5 + np.array([410, 560]) * .5)], 8), fa[i], KAKAO, math.degrees(math.atan2(*(m - [380, 540])[::-1])), 19, 23, .97, 15)
    fl(B, rd([(350, 480), (430, 430), (520, 450), (540, 530), (480, 590), (390, 580)]), ROT, DUNKELROT, 20, 18, 22, 1.0, 15)
    # Hals, Kopf
    fl(B, rd([(210, 560), (170, 440), (196, 330), (290, 320), (310, 420), (330, 500)]), ORANGE, DUNKELROT, 74, 19, 22, .95, 16)
    for p, c_ in (([(250, 250), (260, 160), (222, 96)], ROT), ([(276, 254), (310, 176), (300, 100)], GELB), ([(296, 270), (352, 210), (370, 140)], BLAU)):
        B.zug(p, KAKAO, 13, 1.0, 1); B.punkt(*p[-1], 23, c_, 1.2); B.umriss(rund(*p[-1], 23, 9), KAKAO, 9, .95, zitter=.6)
    fl(B, rund(246, 312, 78, 30), ROT, DUNKELROT, -40, 19, 22, .95, 17, schritt=44)
    fl(B, rd([(182, 296), (110, 300), (86, 350), (128, 340), (178, 342)]), GELB, KAKAO, 10, 14, 18, 1.05, 12)
    B.frei(rund(226, 298, 23, 20)); B.umriss(rund(226, 298, 23, 9), KAKAO, 8, .95, zitter=.5); B.punkt(222, 298, 12, SCHWARZ); B.schraffur(rund(262, 346, 21), ROSA, -40, 10, 13, 1.15)
    fl(B, rd([(196, 370), (220, 376), (224, 420), (204, 440), (184, 412)]), DUNKELROT, None, 60, 11, 15, 1.1)
    for a in (300, 372):
        B.zug([(a, 724), (a - 4, 800)], ORANGE, 15, 1.1, 1); [B.zug([(a - 4, 796), (a - 4 + d, 826)], ORANGE, 12, 1.1, .5) for d in (-30, 0, 28)]


# ---------------------------------------------------------------- die zwölf Bilder. Karte i beginnt bei i * 976
K1, K2, K3 = 976, 1952, 2928


def regen(B, n, y0, y1, farbe=BLAU, frei=(), x0=20, x1=BREIT - 20, dichter=0.):
    """Regentropfen; dichter: um so viel mehr werden es nach rechts"""
    r = B.r
    for _ in range(n):
        x, y = x0 + (x1 - x0) * r.uniform(0, 1) ** (1 / (1 + dichter)), r.uniform(y0, y1)
        if not any(a < x < c and b < y < d for a, b, c, d in frei):
            B.zug([(x, y), (x - 15, y + r.uniform(44, 70))], farbe, 11, .9, .8)


def stuecke(r, x0, x1, laeng=(700, 1300)):
    """Eine lange Linie in Zügen, wie ein Arm sie schafft; sie greifen ein wenig übereinander"""
    while x0 < x1:
        l = r.uniform(*laeng)
        yield x0, min(x0 + l, x1)
        x0 += l - r.uniform(10, 40)


def wellen(B, y, n=5, x0=-30, x1=BREIT + 30, farbe=BLAU, d=40):
    """Wasser; x1 darf eine Funktion der Zeile sein"""
    r = B.r
    for i in range(n):
        for a, b in stuecke(r, x0, x1(i) if callable(x1) else x1):
            m = max(int((b - a) / 56), 2)
            B.zug([(a + (b - a) * j / m, y + i * d + (-13 if j % 2 else 13)) for j in range(m + 1)], farbe if i % 2 else HIMMEL, 21, .9, 2)


def wiese(B, p, farbe=GRUEN, dunkel=TANNE, zeilen=4, halme=True, ohne=()):
    """Gras in Zickzacklinien, das auf und ab durch alle vier Karten läuft; p: seine Oberkante"""
    r = B.r
    c = spline(p, 24)
    h = lambda x: np.interp(x, c[:, 0], c[:, 1])
    for i in range(zeilen):
        for a, b in stuecke(r, -40 - r.uniform(0, 300), BREIT + 40):
            m = max(int((b - a) / 96), 2)
            B.zug([(x, h(x) + i * 33 + (-15 if j % 2 else 13) + r.normal(0, 7)) for j, x in enumerate(np.linspace(a, b, m + 1))], farbe, 28, .88, 3)
    if halme:
        for x in np.arange(10, BREIT, 45):
            x += r.normal(0, 10)
            if not any(a < x < b for a, b in ohne):
                B.zug([(x, h(x) + 10), (x + r.normal(0, 10), h(x) + 10 - r.uniform(36, 68))], r.choice([farbe, dunkel]), 15, .95, 1)


def huegel(B, p, farbe, rand, winkel=-20, zweit=None):
    q = np.concatenate([spline(p, 14), [(BREIT + 30, 1630), (-30, 1630)]]); B.frei(q)
    B.schraffur(q, farbe, winkel, 24, 27, .84, streu=.25, ueber=8); B.zug(p, rand, 23, .97, 3)
    if zweit:
        B.schraffur(q, zweit, winkel + 66, 52, 20, .6, streu=.4)


def bluetenblaetter(B, n, farbe, rand, kasten_, L=36):
    r = B.r
    for _ in range(n):
        x, y = r.uniform(kasten_[0], kasten_[2]), r.uniform(kasten_[1], kasten_[3]); w = r.uniform(0, 360)
        blatt(B, x, y, L, w, .7, farbe, rand, False, 7)


def m01(B):
    """Kiefern unter dem Fuji"""
    f = [(2330, 1400), (2600, 1080), (2820, 760), (2950, 540), (3016, 556), (3080, 536), (3220, 780), (3420, 1090), (3720, 1400)]
    B.schraffur(spline(f, 8), HIMMEL, -42, 26, 24, .60, streu=.3, ueber=8); B.zug(f, BLAU, 20, .95, 2.4)
    kappe = [(2836, 736), (2950, 540), (3016, 556), (3080, 536), (3196, 738), (3140, 800), (3080, 740), (3020, 826), (2960, 748), (2900, 812)]; B.frei(kappe); B.umriss(kappe, BLAU, 18, .95, glatt=False)
    sonne(B, 225, 265, 118, ROT, ROT); wolke(B, 745, 185); wolke(B, 1900, 190, 1.05); wolke(B, 3560, 250, .9)
    wiese(B, [(-60, 1420), (500, 1418), (976, 1400), (1400, 1425), (1952, 1385), (2450, 1425), (2928, 1400), (3400, 1370), (3960, 1420)], ohne=((790, 870), (1230, 1330), (2310, 2420)))
    kiefer(B, 830, 1420, .95); kiefer(B, 1290, 1430, 1.36, 1, ((-96, -330, 104), (112, -430, 112), (-90, -560, 104), (30, -690, 104)), [(34, -690)])
    kiefer(B, 2366, 1430, 1.62, 1, ((140, -300, 120), (-130, -410, 118), (120, -500, 110), (-70, -620, 100), (34, -740, 92)), [(8, -650), (34, -740)])
    ast(B, [(3960, 1300), (3720, 1210), (3490, 1080), (3270, 1030), (3070, 890)], 46); ast(B, [(3510, 1090), (3490, 880), (3380, 690)], 30); ast(B, [(3720, 1216), (3704, 1020), (3750, 840)], 28)
    for x, y, R in ((3752, 800, 142), (3360, 640, 156), (3084, 870, 140), (3310, 1160, 132), (3664, 1330, 142)):
        polster(B, x, y, R)
    for x, y, g in ((3520, 1210, 1.35), (3170, 1060, 1.1), (3510, 800, 1.2), (3430, 1230, 1.15)):
        B.zug([(x, y - 70 * g), (x, y - 30 * g)], KAKAO, 13, 1.0, .8); zapfen(B, x, y, g)
    kranich(B); band(B, K1 + 738, ROT, DUNKELROT, 1, 330, 1330, 186, 10)


def m02(B):
    """Ein Garten im letzten Schnee, und ein Vogel singt schon"""
    r = B.r
    p = [(-60, 1440), (500, 1470), (976, 1425), (1500, 1455), (2000, 1410), (2450, 1440), (2928, 1400), (3400, 1450), (3960, 1410)]; c = spline(p, 20)
    B.zug(p, BLAU, 21, .9, 3)
    for i in range(1, 4):
        for a, b in stuecke(r, -40 - 200 * i, BREIT + 40, (300, 760)):
            if r.random() < .72:
                x = np.linspace(a + 60, b - 20, 5); B.zug(np.stack([x, np.interp(x, c[:, 0], c[:, 1]) + i * 42 + r.normal(0, 5, 5)], 1), HIMMEL, 20, .85, 2)
    wolke(B, 220, 260, .85); wolke(B, 1290, 150, .8); wolke(B, 2960, 190, .9)
    # Baum auf der zweiten Karte, sein Ast trägt den Vogel
    ast(B, [(1096, 1450), (1076, 1260), (1120, 1060), (1060, 850), (1110, 620), (1080, 420)], 62); ast(B, [(1100, 1140), (900, 1190), (660, 1160), (430, 1134), (220, 1180), (60, 1090)], 46); ast(B, [(930, 1186), (930, 960), (870, 780)], 28); ast(B, [(300, 1164), (380, 1290), (520, 1350)], 24); ast(B, [(1076, 830), (1190, 720), (1230, 590)], 26); ast(B, [(1080, 1290), (1140, 1260), (1180, 1216)], 20); ast(B, [(1100, 980), (1150, 920), (1180, 856)], 20)
    # der große auf der dritten
    ast(B, [(2422, 1450), (2382, 1250), (2472, 1090), (2402, 920), (2472, 740), (2432, 560)], 76); ast(B, [(2410, 940), (2180, 840), (1960, 700), (1830, 470)], 42); ast(B, [(2452, 1100), (2632, 1000), (2752, 840)], 40); ast(B, [(2466, 760), (2632, 640), (2672, 470)], 32); ast(B, [(2442, 620), (2302, 520), (2272, 380)], 28); ast(B, [(1990, 724), (1850, 830), (1830, 990)], 24); ast(B, [(2190, 846), (2150, 740), (2112, 650)], 22); ast(B, [(2450, 660), (2530, 480), (2552, 310)], 24)
    # und einer, der von rechts hereinragt
    ast(B, [(3960, 300), (3720, 400), (3500, 620), (3300, 760), (3130, 1010), (3060, 1230)], 54); ast(B, [(3500, 620), (3530, 860), (3690, 1060)], 32); ast(B, [(3700, 406), (3530, 300), (3360, 290)], 30); ast(B, [(3530, 860), (3510, 1030), (3430, 1180)], 24); ast(B, [(3620, 500), (3690, 560)], 22); ast(B, [(3300, 764), (3090, 640), (2900, 560), (2800, 420)], 30)
    grasmuecke(B, 420, 894, 1.06)
    for x, y, R in ((84, 1050, 78), (210, 1230, 66), (880, 720, 84), (790, 900, 62), (560, 1370, 78), (370, 1290, 60), (690, 1230, 72), (860, 1290, 66), (1084, 370, 84), (1230, 540, 78), (1060, 690, 66), (1180, 850, 64), (1050, 1010, 70), (1180, 1210, 66),
                    (1830, 430, 82), (1880, 620, 66), (1826, 1020, 78), (1840, 820, 60), (2050, 800, 72), (2110, 640, 76), (2240, 900, 66), (2282, 350, 82), (2432, 500, 84), (2682, 430, 84), (2612, 640, 70), (2772, 800, 84), (2642, 980, 74), (2512, 860, 62), (2552, 290, 72), (2352, 690, 66), (2790, 380, 78)):
        pflaume(B, x, y, R)
    for x, y, R in ((3328, 290, 122), (3688, 560, 96), (3468, 780, 126), (3070, 610, 104), (3718, 1100, 134), (3178, 940, 100), (3078, 1270, 112), (3808, 300, 88), (3428, 1190, 92)):
        pflaume(B, x, y, R)
    for x, y in ((130, 1180), (760, 1170), (460, 1330), (1130, 500), (1010, 1160), (1870, 540), (1880, 740), (2168, 740), (2712, 920), (2292, 450), (2542, 1050), (2880, 540)):
        knospe(B, x, y)
    for x, y in ((3550, 262), (3228, 720), (3514, 1000), (3118, 1090), (3628, 1010)):
        knospe(B, x, y, 27)
    for _ in range(150):  # Flocken, aber nicht auf die Blüten
        x, y = r.uniform(20, BREIT - 20), r.uniform(60, 1380)
        if B.dick[int(y) - 24:int(y) + 24, int(x) - 24 if x > 24 else 0:int(x) + 24].max() < .05:
            B.punkt(x, y, r.uniform(7, 12), HIMMEL, .95)
    note(B, 700, 500, 1.2); note(B, 560, 330, 1.05, True); note(B, 820, 290, 1.1); band(B, K1 + 560, ROT, DUNKELROT, 2, 330, 1330, 186, -8)


def krone(B, x, y, R, blueten):
    """Runder Kirschbaum, ganz voller Blüten"""
    q = bogenrand(x, y, R, max(9, int(R / 30)), .125); B.frei(q); B.schraffur(q, ROSA, -37, 25, 24, .62, streu=.3, ueber=6)
    B.schraffur(q, PINK, 40, 60, 18, .38, streu=.4); B.umriss(gleich(q, 42), PINK, 20, .95, zitter=2.6)
    for a, b, g in blueten:
        kirsche(B, x + a * R, y + b * R, g, "#fff0ea", PINK)


def m03(B):
    """Eine Allee blühender Kirschbäume, davor links der Vorhang"""
    wiese(B, [(-60, 1462), (700, 1460), (1200, 1420), (1900, 1440), (2450, 1410), (3100, 1440), (3960, 1400)], ohne=((0, 976),))
    wolke(B, 1480, 130, .7); wolke(B, 2760, 120, .6)
    for x, y, b in ((230, 480, 58), (500, 480, 58), (770, 480, 58), (1130, 500, 62), (1900, 470, 56), (3040, 470, 56)):
        ast(B, [(x + 4, 1440 if x > 900 else 860), (x + 14, 1100 if x > 900 else 700), (x - 8, 800 if x > 900 else 600), (x, y)], b)
    ast(B, [(2422, 1440), (2440, 1260), (2412, 1090), (2432, 870)], 84); ast(B, [(2422, 1120), (2272, 970), (2202, 830)], 44); ast(B, [(2430, 1070), (2592, 950), (2662, 810)], 44)
    krone(B, 210, 360, 210, ((-.3, -.45, 74), (-.15, .5, 78))); krone(B, 790, 350, 214, ((.2, -.45, 78), (.45, .35, 70), (-.3, .45, 66)))
    krone(B, 500, 290, 260, ((-.42, -.4, 78), (.22, .2, 96), (.38, -.6, 66), (-.38, .5, 74)))
    krone(B, 1900, 360, 200, ((-.4, -.3, 64), (.4, -.1, 70), (-.1, .5, 66), (.05, -.62, 52))); krone(B, 1150, 420, 250, ((-.42, -.42, 76), (.3, -.5, 70), (0, .05, 84), (-.5, .35, 66), (.5, .3, 72), (.02, .62, 66)))
    krone(B, 2990, 370, 210, ((-.45, -.3, 66), (.35, -.45, 64), (.4, .35, 68), (-.2, .45, 70)))
    krone(B, 2440, 600, 400, ((-.47, -.42, 76), (.08, -.7, 84), (.58, -.35, 76), (-.14, -.07, 88), (.38, .17, 84), (-.6, .17, 76), (-.12, .52, 80), (.7, .2, 60), (.3, .68, 66), (-.4, -.78, 54), (.5, -.72, 56)))
    ast(B, [(3960, 1230), (3728, 1090), (3548, 900), (3390, 800), (3290, 720)], 52); ast(B, [(3548, 900), (3568, 680), (3708, 470), (3728, 290)], 34); ast(B, [(3718, 1085), (3808, 950), (3798, 830)], 24); ast(B, [(3548, 1150), (3408, 1100), (3318, 1070)], 24); ast(B, [(3628, 1120), (3718, 1200), (3698, 1270)], 24); ast(B, [(3728, 1090), (3548, 1150), (3398, 1290)], 30); ast(B, [(3566, 690), (3500, 520), (3490, 350)], 24)
    for x, y, R in ((3290, 700, 110), (3728, 250, 132), (3548, 620, 112), (3788, 800, 124), (3300, 1050, 122), (3398, 1310, 128), (3720, 1300, 108), (3490, 330, 92)):
        kirsche(B, x, y, R)
    ob, un = [(40, 760), (260, 800), (488, 770), (720, 802), (940, 758)], [(40, 1390), (150, 1340), (262, 1400), (376, 1344), (488, 1404), (600, 1344), (712, 1400), (826, 1340), (940, 1392)]
    a, b = spline(ob, 20), spline(un, 10); B.frei(np.concatenate([a, b[::-1]])); m = 9
    for i in range(m):
        u = lambda c, t: c[int(t * (len(c) - 1))]
        q = np.concatenate([[u(a, i / m), u(a, (i + 1) / m)], b[int((i + 1) / m * (len(b) - 1)):int(i / m * (len(b) - 1)):-4], [u(b, i / m)]])
        B.schraffur(q, (ROT, "#fff8ec", VIOLETT, "#fff8ec")[i % 4], 84, 17, 23, .95 if i % 2 == 0 else .35, ueber=3); B.zug([q[0], q[-1]], KAKAO, 12, .9, 2)
    B.zug(ob, KAKAO, 19, 1.0, 2); B.zug(un, KAKAO, 17, .97, 2)
    q = np.concatenate([a, a[::-1] + [0, 92]]); fl(B, q, VIOLETT, NACHT, 12, 19, 24, .95, 14, schritt=60)
    for i in range(7):
        p = a[int((i + .5) / 7 * (len(a) - 1))] + [0, 47]; kirsche(B, *p, 37, "#fff3ea", ROSA)
    for x in (34, 942):
        B.zug([(x, 690), (x + 2, 1450)], KAKAO, 34, 1.05, 2); B.zug([(x - 3, 700), (x, 1440)], BRAUN, 15, .95, 1); B.punkt(x, 684, 28, GELB, 1.2); B.umriss(rund(x, 684, 28, 10), KAKAO, 10, .95)
    bluetenblaetter(B, 10, ROSA, PINK, (1020, 860, 1440, 1400)); bluetenblaetter(B, 5, ROSA, PINK, (1740, 760, 1930, 1380)); bluetenblaetter(B, 14, ROSA, PINK, (2010, 1060, 2900, 1390)); bluetenblaetter(B, 6, ROSA, PINK, (3000, 1180, 3240, 1400))
    band(B, K1 + 640, ROT, DUNKELROT, 3, 400, 1350, 186, 8)


def m04(B):
    """Eine lange Laube voller Glyzinien; sie fängt beim Kuckuck an, am anderen Ende klettert der Stamm hinauf"""
    wiese(B, [(-60, 1450), (700, 1470), (1400, 1440), (2100, 1465), (2900, 1435), (3960, 1455)], zeilen=4)
    for x in (1020, 1990, 2890):
        B.zug([(x, 190), (x + 4, 800), (x, 1450)], KAKAO, 42, 1.05, 2); B.zug([(x - 4, 190), (x, 1450)], BRAUN, 22, .95, 2)
    for y, x0 in ((110, 380), (190, 420)):
        B.zug([(x0, y)] + [(x, y + (6 if i % 2 else -4)) for i, x in enumerate(range(900, 3900, 500))] + [(3950, y)], KAKAO, 42, 1.05, 2); B.zug([(x0 + 12, y - 4)] + [(x, y + (2 if i % 2 else -8)) for i, x in enumerate(range(900, 3900, 500))] + [(3950, y - 4)], BRAUN, 22, .95, 2)
    ast(B, [(3820, 1450), (3880, 1230), (3790, 980), (3884, 720), (3800, 460), (3860, 200)], 60, breiten=(1.3, 1.1, 1, .9, .8))
    m = rd([(300, 190), (190, 250), (150, 380), (210, 500), (330, 530), (250, 450), (230, 350), (262, 262)]); fl(B, m, GELB, ORANGE, -40, 18, 22, .95, 17)
    B.zug([(192, 372), (208, 382), (226, 372)], KAKAO, 9, .97, .4); B.zug([(206, 430), (226, 444), (244, 436)], KAKAO, 9, .97, .4)
    for x, L, b in ((500, 260, 52), (640, 400, 66), (780, 300, 56), (900, 560, 66), (1130, 660, 62), (1590, 780, 72), (1726, 560, 66), (1850, 860, 66), (2110, 560, 66), (2240, 820, 72), (2380, 620, 66), (2510, 960, 76), (2640, 640, 66), (2770, 800, 62), (3030, 500, 64), (3160, 760, 72), (3300, 940, 80), (3440, 640, 68), (3580, 820, 74), (3708, 480, 58)):
        traube(B, x, 250, L, b)
    for i, x in enumerate((470, 590, 730, 870, 1080, 1230, 1480, 1670, 1800, 1930, 2070, 2200, 2330, 2460, 2590, 2720, 2960, 3110, 3250, 3390, 3530, 3670, 3800)):
        fieder(B, x, 170, 122, (200, 165, 18, 172, 14)[i % 5], 4)
    fieder(B, 3800, 560, 130, 170, 4); fieder(B, 3800, 960, 130, 200, 4); fieder(B, 3846, 1160, 130, 190, 4)
    kuckuck(B, 470, 1010, 1.12); note(B, 120, 760, 1.15); note(B, 210, 1290, 1.0)
    band(B, K1 + 384, ROT, DUNKELROT, 0, 360, 1330, 186, 6)


def m05(B):
    """Ein Teich voller Schwertlilien; links geht er weit hinauf, dort führt der Steg ans Ufer"""
    wolke(B, 250, 180, .8); wolke(B, 2010, 190, .9); sonne(B, 3778, 190, 84)
    wellen(B, 860, 13, x1=lambda i: 905 + 46 * i + 30 * math.sin(i * 2), d=42); wellen(B, 1400, 5)
    B.zug([(880, 842), (1010, 900), (1120, 1010), (1230, 1130), (1380, 1280), (1560, 1368), (1900, 1385), (2400, 1372), (2900, 1388), (3400, 1370), (3940, 1384)], GRUEN, 27, .9, 3); B.zug([(820, 836), (700, 850), (560, 838), (380, 850), (200, 836), (-30, 846)], GRUEN, 27, .9, 3)
    for x, y, g, st in ((640, 380, 1.05, (650, 900)), (830, 530, .9, (820, 940)), (450, 560, .8, (470, 900))):
        iris(B, x, y, g, stiel=st)
    for x, h, d in ((560, 420, -50), (720, 520, 30), (760, 360, 60), (890, 420, 20), (400, 300, -50)):
        halm(B, x, 930, h, d, 40)
    # Zickzacksteg
    ecken = [(900, 960), (620, 1010), (760, 1180), (250, 1230), (400, 1420), (-40, 1500)]
    for (a, b), (c, d) in zip(ecken, ecken[1:]):
        u = np.array([c - a, d - b], float); L = np.hypot(*u); u /= L; nn = np.array([-u[1], u[0]]); hoch = 62
        for t in (.12, .88):
            q = np.array([a, b]) + u * L * t; B.zug([q + [0, 20], q + [0, 120]], KAKAO, 26, 1.0, 1)
        k = int(L / 74)
        for i in range(k):
            p0, p1 = np.array([a, b]) + u * L * i / k, np.array([a, b]) + u * L * (i + 1) / k
            fl(B, [p0 - [0, hoch], p1 - [0, hoch], p1 + [0, hoch], p0 + [0, hoch]], ORANGE if i % 2 else GELB, KAKAO, 86, 17, 21, .85, 13, ecken=True, ueber=2)
    for x, y, g, st in ((1546, 400, 1.25, (1560, 1400)), (1792, 660, 1.0, (1776, 1400)), (2192, 620, 1.15, (2222, 1400)), (2452, 340, 1.35, (2442, 1400)), (2712, 570, 1.2, (2672, 1400))):
        iris(B, x, y, g, stiel=st)
    iris(B, 3368, 470, 1.95, stiel=(3398, 1410)); iris(B, 3748, 1010, .9, LILA, "#d9c4ea", stiel=(3708, 1410)); iris(B, 3050, 940, .7, LILA, "#d9c4ea", stiel=(3070, 1410))
    for x, h, d, b in ((1466, 620, -60, 50), (1640, 840, 20, 50), (1700, 540, 10, 50), (1846, 700, 30, 50), (1900, 420, 30, 46), (2040, 520, -40, 54), (2092, 640, -20, 54), (2322, 800, -10, 54), (2562, 900, 20, 54), (2790, 640, 40, 54), (2372, 460, -40, 54), (2512, 420, 20, 54), (2152, 380, -50, 54), (2850, 420, 40, 50), (2990, 380, -30, 50), (3228, 640, -90, 60), (3518, 720, 70, 60), (3148, 420, -50, 56), (3808, 460, 50, 56), (3328, 440, -20, 60), (3578, 420, -10, 60)):
        halm(B, x, 1412, h, d, b)
    wellen(B, 1440, 2); band(B, K1 + 262, ROT, DUNKELROT, 0, 330, 1310, 186, -8)


def m06(B):
    """Ein Regenbogen von der ersten bis zur letzten Karte, darunter die Pfingstrosen"""
    for i, f in enumerate((ROT, ORANGE, GELB, GRUEN, BLAU, VIOLETT)):
        R = 1570 - i * 36; B.zug([pol(R, w, 2330, 1700) for w in range(186, 356, 5)], f, 34, .80, 3)
    wiese(B, [(-60, 1500), (700, 1480), (1400, 1420), (1952, 1440), (2450, 1420), (3000, 1440), (3960, 1400)], ohne=((180, 700), (740, 920)))
    wolke(B, 1120, 180, .85); wolke(B, 3560, 190, .95)
    pfingstrose(B, 420, 1200, 250); pfingstrose(B, 830, 1330, 126, ROSA, "#fbd9d6", PINK); falter(B, 400, 460, 1.14, -10, ORANGE, GELB, BLAU); falter(B, 744, 850, .68, 16, BLAU, ROSA, GELB)
    for p in ([(1686, 1440), (1656, 1180), (1686, 900)], [(1686, 900), (1726, 620), (1686, 430)], [(3228, 1440), (3218, 1200), (3198, 1000)], [(3588, 1420), (3618, 1250), (3628, 1120)]):
        B.zug(p, TANNE, 28, 1.0, 2)
    B.zug([(2442, 1440), (2422, 1200), (2442, 900)], TANNE, 36, 1.0, 2)
    for x, y, L, w in ((1666, 1290, 220, -30), (1660, 1330, 210, 205), (1706, 720, 180, -20), (1702, 680, 170, 200), (3224, 1330, 190, 205), (3618, 1370, 190, -28), (3228, 1340, 170, -40)):
        blatt(B, x, y, L, w, .5)
    for L, w, y in ((330, -28, 1290), (330, 206, 1330)):
        blatt(B, 2434, y, L, w, .5, dick=14)
    pfingstrose(B, 1686, 980, 222); pfingstrose(B, 1696, 430, 166, ROSA, "#fbd9d6", PINK); pfingstrose(B, 2440, 640, 400); pfingstrose(B, 3218, 930, 224, PINK, "#fbc4d2", DUNKELROT); pfingstrose(B, 3634, 1120, 200); pfingstrose(B, 1150, 1330, 110, PINK, "#fbc4d2", DUNKELROT)
    band(B, K1 + 300, BLAU, NACHT, 0, 330, 1210, 186, 8)


def m07(B):
    """Die Sonne scheint auf eine Wiese voller Buschklee, und die Zweige hängen über die Ränder der Karten"""
    r = B.r
    fl(B, rund(985, 20, 168, 50), GELB, ORANGE, -44, 22, 22, .84, 20, schritt=60)
    for w in range(6, 180, 17):
        B.zug([pol(214, w, 985, 20), pol(214 + r.uniform(56, 86), w + 2, 985, 20)], ORANGE, 21, .95)
    wolke(B, 2010, 170, .95); wolke(B, 3700, 190, .8)
    klee(B, [(70, 1430), (52, 1060), (96, 720), (210, 430), (396, 262)]); klee(B, [(1070, 1440), (1060, 1120), (1010, 820), (880, 580), (700, 480)])
    for st in ([(1690, 1440), (1700, 1080), (1720, 720), (1850, 480), (2060, 430)], [(1650, 1440), (1600, 1180), (1590, 860), (1620, 520), (1700, 330)], [(1760, 1440), (1810, 1200), (1910, 1020), (2060, 960)], [(1130, 1440), (1170, 1280), (1250, 1160)]):
        klee(B, st, 90)
    for st in ([(2432, 1440), (2432, 1060), (2422, 640), (2452, 220)], [(2402, 1440), (2332, 1080), (2252, 780), (2160, 620)], [(2462, 1440), (2542, 1060), (2640, 680), (2800, 400), (3030, 360)], [(2382, 1440), (2242, 1210), (2130, 1120)], [(2482, 1440), (2632, 1200), (2780, 1020), (2960, 980)]):
        klee(B, st, 110, .5, 1.1)
    for st in ([(3090, 1440), (3060, 1060), (3130, 720), (3330, 470), (3580, 390), (3740, 520), (3780, 720)], [(3250, 1440), (3270, 1200), (3380, 980), (3570, 900), (3700, 1000), (3730, 1160)], [(3860, 1440), (3880, 1180), (3840, 900)]):
        klee(B, st, 100, .46, 1.35)
    wiese(B, [(-60, 1410), (600, 1400), (1200, 1430), (1952, 1405), (2450, 1425), (3000, 1400), (3960, 1425)]); eber(B)
    bluetenblaetter(B, 7, PINK, DUNKELROT, (3420, 1200, 3800, 1380), 30); band(B, K1 + 400, ROT, DUNKELROT, 0, 350, 1330, 186, -6)


def m08(B):
    """Links ist es schon Nacht, rechts noch Abend"""
    r = B.r
    t = rund(488, 520, 318, 60); q = np.array([(-20, -20), (1130, -20), (900, 1330), (-20, 1330)]); q = np.concatenate([q, q[:1], t[::-1], t[-1:], q[:1]])
    B.schraffur(q, NACHT, -32, 25, 29, .84, streu=.22, ueber=14, zitter=3, einzug=4); B.schraffur(q, BLAU, 44, 64, 22, .5, streu=.4)
    for a, b, f, d, w, ab in ((1080, 1620, VIOLETT, .62, -32, 31), (1480, 2120, PINK, .50, -32, 33), (1960, 2640, ORANGE, .50, -32, 33), (2480, 3300, ORANGE, .30, 44, 60), (2460, 3960, GELB, .62, -32, 33)):
        B.schraffur([(a, -30), (b, -30), (b - (230 if b < 3900 else 0), 1330), (a - 230, 1330)], f, w, ab, 28, d, streu=.3, ueber=45, zitter=3)
    for x, y in ((120, 180), (860, 160), (90, 700), (900, 800), (250, 90), (700, 90), (930, 430), (1060, 230), (1130, 620), (1290, 110)):
        s = np.array([pol((34 if i % 2 == 0 else 14), -90 + i * 36, x, y) for i in range(10)]); B.frei(s); B.schraffur(s, GELB, 20, 11, 16, 1.1, ueber=1); B.umriss(s, ORANGE, 7, .95, glatt=False, zitter=.6)
    fl(B, rund(488, 520, 306, 60), "#fbe39a", ORANGE, -36, 30, 24, .62, 21, schritt=70)
    for px, py, R in ((340, 380, 42), (620, 340, 30), (604, 742, 36)):
        B.umriss(rund(px, py, R, 11), ORANGE, 9, .6)
    gesicht(B, 488, 530, 2.1, zu=True)
    huegel(B, [(-40, 1330), (600, 1320), (1200, 1180), (1750, 1160), (2300, 1000), (2800, 830), (3250, 800), (3600, 890), (3960, 1040)], GRUEN, TANNE, -24)
    huegel(B, [(-40, 1290), (200, 1200), (440, 1150), (760, 1200), (1100, 1290), (1500, 1350), (1900, 1290), (2400, 1130), (2750, 1140), (3100, 1260), (3500, 1160), (3960, 1140)], TANNE, SCHWARZ, -14, GRUEN)
    for x, h, d in ((110, 420, 70), (210, 340, 90), (800, 380, -80), (900, 460, -70), (660, 250, -50), (350, 240, 50)):
        susuki(B, x, 1420, h, d, (GELB, "#fbe39a", ORANGE))
    for x, y, h, d in ((1040, 1440, 330, 60), (1130, 1450, 260, 70), (1240, 1440, 300, 60), (1900, 1400, 420, 60),
                       (2082, 1340, 620, 90), (2222, 1260, 820, 110), (2372, 1300, 640, 70), (2492, 1230, 900, -60), (2632, 1290, 700, -110), (2772, 1280, 830, -90), (2860, 1380, 540, -60), (2152, 1440, 520, 60), (2572, 1460, 560, 50),
                       (3090, 960, 330, 60), (3190, 900, 400, 70), (3330, 960, 300, -50), (3490, 1340, 540, -60), (3620, 1300, 620, 90), (3750, 1270, 780, 60), (3840, 1360, 480, 30), (3040, 1420, 460, -60)):
        susuki(B, x, y, h, d, (ORANGE, GELB, BRAUN) if x < 2900 else (ORANGE, BRAUN, "#f3b54a"))
    gans(B, K1 + 590, 350, .90); gans(B, K1 + 350, 750, .98, -12); gans(B, K1 + 650, 1090, .74, -4)


def m09(B):
    """Ein Hügel, auf dem die Chrysanthemen verschieden hoch stehen; die Schale steht an seinem Fuß"""
    p = [(-40, 1420), (600, 1410), (1150, 1350), (1700, 1220), (2250, 1170), (2750, 1210), (3250, 1320), (3700, 1390), (3960, 1380)]
    wolke(B, 1010, 170, .85); wolke(B, 2930, 180, 1.0); huegel(B, p, GRUEN, TANNE, -16, "#9db53a")

    def stiel(x, y, x1, y1, bl=()):
        B.zug([(x, y), ((x + x1) / 2 + 14, (y + y1) / 2), (x1, y1)], TANNE, 24, 1.0, 2)
        for t, L, w in bl:
            kikublatt(B, x + (x1 - x) * t, y + (y1 - y) * t, L, w)
    stiel(330, 380, 400, 1060, ((.5, 190, 20), (.66, 190, 170))); stiel(700, 620, 640, 1100, ((.5, 170, -20),)); chrysantheme(B, 330, 350, 232); chrysantheme(B, 730, 590, 176, ROT, DUNKELROT, 15, GELB)
    # Sakeschale mit Wunsch
    q = np.concatenate([spline([(160, 1040), (230, 1210), (380, 1310), (488, 1326), (596, 1310), (746, 1210), (816, 1040)], 10)]); B.frei(q); fl(B, q, ROT, DUNKELROT, -36, 21, 26, .97, 20, ecken=False, schritt=60)
    fl(B, oval(488, 1040, 330, 62), "#fff4e0", DUNKELROT, 10, 40, 18, .35, 19, schritt=60); fl(B, oval(488, 1052, 250, 34), HIMMEL, BLAU, 4, 18, 18, .8, 10)
    fl(B, [(400, 1322), (576, 1322), (600, 1440), (376, 1440)], ROT, DUNKELROT, 10, 18, 24, .97, 17, ecken=True)
    for s in striche("寿", 488, 1206, 205):
        B.zug(s, GELB, 18, 1.3, 1, an=0, ab=.05, deck=1)
    stiel(1640, 420, 1676, 1420, ((.34, 180, 20), (.62, 180, 165), (.8, 170, 15))); stiel(1800, 850, 1746, 1420, ((.5, 150, -20),)); chrysantheme(B, 1630, 390, 210); chrysantheme(B, 1786, 820, 150, ORANGE, ROT, 15, GELB)
    stiel(2440, 560, 2452, 1440, ((.52, 300, 24), (.62, 300, 160), (.82, 240, 20), (.88, 220, 165))); chrysantheme(B, 2440, 530, 400, GELB, ORANGE, 21)
    stiel(3188, 560, 3348, 1480, ((.6, 180, 160),)); stiel(3628, 420, 3488, 1480, ((.4, 190, 10), (.66, 190, 20))); stiel(3408, 960, 3418, 1480, ((.5, 150, 170),)); chrysantheme(B, 3188, 520, 206, PINK, DUNKELROT, 16, GELB); chrysantheme(B, 3628, 390, 226); chrysantheme(B, 3418, 930, 214, ROT, DUNKELROT, 17, GELB)
    for x, y, y1, R, f, k in ((1060, 1130, 1480, 74, PINK, DUNKELROT), (2030, 1130, 1420, 78, ROT, DUNKELROT), (2860, 1060, 1440, 84, ORANGE, ROT), (3770, 1130, 1480, 90, PINK, DUNKELROT)):  # kleine dazwischen
        stiel(x, y, x + 10, y1, ((.55, 96, 20), (.7, 96, 165))); chrysantheme(B, x, y, R, f, k, 13, GELB)
    for i, (x, w) in enumerate(((120, -80), (250, -100), (800, -85), (1500, -95), (2180, -80), (2700, -95), (3100, -85), (3600, -95))):
        for d in (-22, 0, 24):
            B.zug([(x + d, 1540), pol(70, w + d, x + d, 1540)], TANNE, 15, .95, 1)
    band(B, K1 + 300, BLAU, NACHT, 0, 330, 1290, 186, 8)


def m10(B):
    """Ein riesiger Ahorn; sein linker Ast reicht bis über den Hirsch"""
    fa = ((ROT, DUNKELROT), (ORANGE, ROT), (GELB, ORANGE))
    wiese(B, [(-60, 1400), (600, 1410), (1200, 1440), (1952, 1400), (2450, 1430), (3000, 1400), (3960, 1420)], "#c98a35", BRAUN)
    ast(B, [(2432, 1440), (2460, 1200), (2400, 980), (2440, 760), (2430, 420)], 104); ast(B, [(2410, 1010), (2180, 820), (1900, 560), (1560, 300), (1200, 180), (860, 200), (640, 180), (480, 260)], 64, breiten=(1.2, 1, .9, .85, .75, .65, .5, .35)); ast(B, [(2430, 900), (2680, 700), (2960, 540), (3300, 400), (3600, 400), (3830, 520)], 56)
    ast(B, [(1880, 540), (1860, 760), (1790, 960)], 30); ast(B, [(2200, 836), (2140, 1010), (2160, 1160)], 30); ast(B, [(2640, 730), (2700, 900), (2780, 1020)], 30); ast(B, [(820, 200), (850, 380), (800, 520)], 24); ast(B, [(2440, 760), (2280, 560), (2240, 330)], 34); ast(B, [(2432, 640), (2600, 420), (2640, 240)], 32); ast(B, [(3060, 500), (3090, 680), (3060, 800)], 26); ast(B, [(1620, 340), (1700, 200), (1810, 130)], 24)
    bl = [(500, 180, 96, 100), (660, 290, 100, 80), (880, 130, 104, 120), (800, 560, 104, 95), (900, 360, 96, 60), (760, 120, 80, 250), (120, 1180, 76, 30), (880, 1180, 84, 150)]
    bl += [(1090, 250, 100, 120), (1380, 140, 104, -60), (1560, 420, 100, 120), (1620, 620, 108, 100), (1830, 130, 104, -40), (1720, 300, 92, 60), (1900, 420, 96, 20), (1780, 1000, 120, 110), (1870, 780, 96, 40), (1600, 1180, 110, 150), (1500, 870, 92, 30), (1850, 1290, 90, 60), (1130, 1280, 84, 130)]
    bl += [(2060, 620, 112, 190), (2240, 290, 122, -110), (2400, 380, 124, -80), (2640, 200, 126, -60), (2800, 420, 118, -20), (2290, 560, 112, 160), (2570, 540, 112, -40), (2170, 1160, 112, 100), (2040, 900, 100, 150), (2270, 900, 92, 60), (2800, 1040, 120, 60), (2620, 860, 104, 30), (2790, 750, 96, 110), (2440, 180, 92, -90), (2080, 380, 88, 200)]
    bl += [(3060, 860, 150, 100), (3050, 330, 130, -60), (3330, 330, 130, -100), (3600, 320, 146, -50), (3830, 560, 128, 40), (3280, 620, 170, 110), (3590, 700, 196, 80), (3330, 1080, 210, 60), (3720, 1110, 190, 130), (3060, 1200, 104, 20), (3530, 1390, 96, 120), (3180, 1420, 84, 60), (2260, 1390, 70, 40), (2640, 1420, 72, 120)]
    for i, (x, y, R, w) in enumerate(bl):
        ahornblatt(B, x, y, R, w, *fa[i * (2 if i % 5 == 0 else 1) % 3], stiel=R < 100 or R > 145)
    hirsch(B, 470, 1400); band(B, K1 + 280, BLAU, NACHT, 0, 340, 1330, 186, -6)


def m11(B):
    """Ein Regentag: Von rechts kommt das Gewitter, und der Wind biegt die Weide immer stärker"""
    r = B.r
    B.schraffur([(2330, -20), (BREIT + 20, -20), (BREIT + 20, 1470), (2100, 1470)], GRAU, -28, 46, 24, .34, streu=.3, ueber=40); B.schraffur([(3000, -20), (BREIT + 20, -20), (BREIT + 20, 1470), (2820, 1470)], GRAU, -28, 40, 26, .5, streu=.3, ueber=40)
    wiese(B, [(-60, 1462), (700, 1470), (1300, 1450), (1952, 1465), (2600, 1440), (3200, 1460), (3960, 1440)], ohne=((0, 420),))
    wolke(B, 200, 130, .8, NACHT, GRAU, .6); wolke(B, 800, 110, .62, NACHT, GRAU, .6); wolke(B, K1 + 430, 170, .85, NACHT, GRAU, .7); wolke(B, K2 + 140, 130, .8, NACHT, GRAU, .8)
    for x, L, d in ((40, 820, -10), (130, 640, -12), (225, 480, -14), (900, 300, -14), (1060, 680, -20), (1170, 480, -20), (1290, 260, -16), (1700, 320, -24), (1800, 540, -30), (1900, 900, -40), (2060, 1150, -44), (2180, 820, -40), (2300, 560, -40), (2640, 1080, -70), (2750, 1240, -84), (2860, 960, -80), (3010, 1040, -110), (3130, 720, -90), (3720, 820, -120), (3860, 1060, -140)):
        weide(B, x, -10, L, d)
    regen(B, 150, 60, 1390, frei=((290, 300, 976, 690), (390, 690, 750, 1470), (20, 1010, 310, 1470), (0, 0, 250, 800), (600, 0, 940, 200), (1030, 420, 1900, 1240), (970, 0, 1200, 700), (1850, 0, 2120, 1200), (2250, 180, 2570, 1390), (2560, 0, 2930, 1250), (3180, 380, 3720, 1440), (3000, 0, 3904, 480)), dichter=.5)
    regen(B, 46, 480, 1400, NACHT, ((3190, 400, 3700, 1440),), 2950)
    B.frei(oval(210, 1462, 210, 54)); B.schraffur(oval(210, 1462, 200, 44), BLAU, -6, 20, 22, .84); B.umriss(oval(210, 1462, 200, 44, 0, 14), NACHT, 13, .9)
    dichter(B, 556, 1430); frosch(B, 158, 1180, 1.0)
    schwalbe(B, K1 + 430, 850, 1.36, -14)
    bl = np.array([(560, 430), (350, 860), (500, 850), (330, 1330), (740, 740), (580, 750), (740, 430)]) + [K3, 0]; B.frei(bl); B.schraffur(bl, GELB, 62, 18, 24, 1.05, ueber=3); B.umriss(bl, ROT, 25, 1.05, glatt=False, zitter=2)
    for x, y, g in ((K3 - 40, 190, 1.0), (K3 + 210, 260, 1.15), (K3 + 790, 250, 1.2), (K3 + 490, 300, 1.45)):
        k = spline(np.array([(-165, 48), (-180, 6), (-140, -38), (-85, -30), (-48, -88), (22, -92), (58, -44), (120, -42), (150, 12), (112, 58), (40, 52), (-18, 78), (-86, 54)], float) * g + [x, y], 8, True)
        fl(B, k, NACHT, SCHWARZ, -36, 21, 26, .92, 21, schritt=54, zweit=GRAU)
    x = K3 + 490
    for s in (-1, 1):  # schaut grimmig
        B.frei(rund(x + s * 62, 300, 30, 20)); B.punkt(x + s * 56, 308, 13, SCHWARZ); B.zug([(x + s * 100, 244), (x + s * 34, 276)], SCHWARZ, 15, 1.1, .8)
    B.zug([(x - 50, 376), (x, 352), (x + 50, 376)], PAPIER, 13, 1.2, .8, deck=1)
    band(B, K2 + 460, ROT, DUNKELROT, 0, 360, 1330, 186, 6)


def m12(B):
    """Eine Paulownie auf einem goldenen Hügel; ihr linker Ast reicht bis unter den Phönix"""
    h = [(1560, 1630), (1800, 1420), (2080, 1290), (2440, 1240), (2800, 1290), (3080, 1420), (3320, 1630)]
    wiese(B, [(-60, 1500), (900, 1480), (1600, 1500), (2400, 1470), (3200, 1500), (3960, 1470)], zeilen=3)
    q = spline(h, 12); B.frei(q); B.schraffur(q, GELB, -8, 25, 30, .96, streu=.2, ueber=6); B.zug(h[1:-1], ORANGE, 22, .97, 3)
    ast(B, [(2432, 1400), (2460, 1180), (2436, 980), (2442, 800)], 76); ast(B, [(2440, 1120), (2180, 1190), (1860, 1120), (1500, 1190), (1120, 1150), (800, 1290), (420, 1330)], 56, breiten=(1.2, 1, .95, .85, .75, .6, .4)); ast(B, [(2450, 1060), (2720, 1160), (3040, 1110), (3420, 1170), (3760, 1100)], 54)
    for x, y, h_, d, g in ((1216, 950, 600, -50, 1.3), (1466, 920, 800, 0, 1.35), (1706, 950, 600, 50, 1.3), (2172, 760, 440, -40, 1.1), (2442, 720, 600, 0, 1.15), (2712, 760, 440, 40, 1.1), (3060, 980, 440, -30, 1.1), (3418, 980, 860, 20, 1.9), (3790, 980, 460, 30, 1.1)):
        rispe(B, x, y, h_, d, g)
    for x, y, R, w in ((1010, 1120, 210, 110), (1950, 1020, 220, 88), (2920, 1060, 220, 92), (3800, 1060, 250, 60), (1276, 990, 320, 146), (1656, 990, 320, 34), (1466, 1010, 390, 90), (2222, 780, 250, 160), (2662, 780, 250, 20), (2442, 800, 310, 90), (3278, 1010, 340, 138), (3558, 1010, 340, 42)):
        kiri(B, x, y, R, w)
    kiri(B, 300, 1290, 250, 120); kiri(B, 690, 1300, 250, 62); rispe(B, 190, 1260, 260, -20, .9); rispe(B, 500, 1290, 250, 0, .9); kiri(B, 500, 1330, 240, 90); phoenix(B)
    wolke(B, 3060, 200, .8); wolke(B, 1960, 190, .7)


MONATE = (m01, m02, m03, m04, m05, m06, m07, m08, m09, m10, m11, m12)
SAAT = {1: 11, 7: 17}


@lru_cache(1)
def monat(m):
    """Das ganze Bild eines Monats, vier Karten breit"""
    B = Blatt(PAPIER, 1.15, SAAT.get(m, m * 100))
    MONATE[m - 1](B)
    return B.fertig()


def male(k):
    i = REIHE[int(k[:2])].index(k[3:])
    return monat(int(k[:2])).crop((i * 976, 0, (i + 1) * 976, H))


QUELLEN = """Kartendesign „Buntstift“: 48 WebP-Dateien (dazu klein/), wie mit Wachsmalstiften gemalt

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/buntstift.py
"""

if __name__ == "__main__":
    los("buntstift", male, QUELLEN, guete=74)  # das Korn der Kreide braucht viel Platz
