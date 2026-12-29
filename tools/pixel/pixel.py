# Zeichnet das Kartendesign „8-bit“: Pixel für Pixel von Hand gesetzt, wie die Figuren eines Spiels für eine Konsole der achtziger Jahre.
#
#   python tools/pixel/pixel.py                      schreibt vendor/cards-pixel
#   python tools/pixel/pixel.py ORDNER karte…        nur diese Karten, zur Probe
#
# Eine Karte hat 40 × 66 Pixel und eine feste Palette (FARBEN, je Farbe ein Buchstabe). Figuren stehen als Text in FIGUREN, Zeile für Zeile, ein Punkt
# ist durchsichtig. Damit man sie auf jedem Himmel erkennt, bekommt jede ringsum eine dunkle Linie. Verläufe gibt es nur als Raster aus zwei Farben.
# Nichts stammt aus einer Vorlage. Braucht Pillow und numpy.
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "vendor", "cards-pixel"))
W, H, R = 40, 66, 2  # Breite, Höhe, Rahmen
ABOUT = """Kartendesign „8-bit“: 48 WebP-Dateien (klein/: dieselben mit 400 px Breite)

Urheber:  Stephan Hübsch, für diese App gezeichnet, ohne Vorlage
Lizenz:   Apache License 2.0, wie die App selbst (LICENSE)
Erzeugt:  mit hanafuda/tools/pixel/pixel.py, 40 × 66 Pixel je Karte
"""
FARBEN = {
    "k": "#1c1428", "w": "#ffffff", "g": "#c0c8d8", "d": "#6a7490", "D": "#38405e",
    "r": "#e8343c", "R": "#98182f", "o": "#f88a30", "O": "#c0501c", "y": "#ffd63c", "Y": "#fff2b0",
    "p": "#ffa8c4", "P": "#e8588c", "m": "#e848a0", "M": "#902068", "v": "#8c5ce0", "V": "#4a2c9c", "l": "#ccacff",
    "b": "#3c80f0", "B": "#1c3c9c", "c": "#74d4f8", "C": "#2c9cd0", "h": "#a8e058", "e": "#48b050", "E": "#176048",
    "n": "#a8642c", "N": "#603418", "t": "#ecb878", "s": "#ffd8b0",
}
RGB = {k: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for k, c in FARBEN.items()}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32

FIGUREN = dict(
kranich="""
.......rrr
......rrrrk
....kkkwkkk
tttttkkkkkk
.......kkkk
........kkk
........kkw
........kww
.......kkww
.......kwww
.......www
......wwww
......wwwwwww
.....wwwwwwwwwww
.....wwwwwwwwwwwww
.....wwwgwwwwwwwwwk
.....wwwwggwwwwwwkkk
......wwwwwgggwwwkkkk
......wwwgwwwwwwkkkkkk
.......wwwggwwwkkkkkkk
........wwwwgwkkkkkkkk
.........wwwwwkkkkkkk
...........wwwwkk.kkk
...........d..d....kk
...........d..d.....k
...........d..d
...........d..d
...........d..d
...........d..d
...........d..d
..........dd.dd
.........d.dd.d""",
grasmuecke="""
......hhhh
.....hhhhhh
....hhhhhhhh
...hYYYYhhhhh
...hhkwhhhhhhh
ooohhkkhhhhhhhh
.oohhhhhhheehhhh
...YYhhhheeeehhhh
...YYYYhheeeeeehhe
...YYYYYhheeeeeeEEE
....YYYYYYheeeeeEEEE
.....YYYYYYhheeEEEEEE
......YYYYYYYhh..EEEEE
........YYYY.......EEE
.........n..n""",
kuckuck="""
.............DD
............DDD
...........DDDD
..........DDdDD
.........DDddDD....DD
........DDdddD...DDDD
.......DDdddDD.DDDDD
..ggg.DDdddDDDDDDDD
.ggkggDdddDDDDdDD
yyggggggddDDddDD
..ggggggggddddd
...wwwwwggggggggggg
....wwkwwkwwgggddddDD
......wwwwwkwg..dDwDwD
.........www......DDwDD""",
schwalbe="""
.........B.....B
.........B....BB
..BB......B...B
..BBB.....BB.BB
..bBBBB....BBB
...bbBBBB..BBB
....bbBBBBBBB
.....bbbBBBBBBBBBB
.......bBBBBBBBBBBBBB
......BBBBBbbbbbbBBBBB
.....BBBBww.....bbbbBB
....BBBwww.........bbb
...rrBwww
..rrBBww
.kwBBr
kkrrr
.k""",
eber="""
...........N..N..N..N
........N.NNNNNNNNNNNN.N
....NN.NNNNNNNNNNNNNNNNN
...NpnNNNnnnnnnnnnnnnNNNN
...NnnnnnnnnnnnnnnnnnnnNNN
..nnnnnnnnnnnNnnnnNnnnnnNN
.nnnknnnnnnnnnnNnnnnnnnnnNN
.nnnnnnnnnnNnnnnnnNnnnnnnnNN
ppnnnnnnnnnnnnnnnnnnnnnnnnnN
pknnwnnnnnnnnnnnnnnnnnnnnnnn
ppnnwwnnnnnnnnnnnnnnnnnnnnnn
..tttnnnnnnnnnnnnnnnnnnnnnn
....ttt.nnnnnnnnnnnnnnnnnnn
........nnnnnttttttttnnnnnn
........nnn.NNN....NNN.nnn
........nnn.NNN....NNN.nnn
........NNN.NNN....NNN.NNN""",
gans="""
...........DD
..........DDD
.........DDDD
........DDDD....DD
..tt...DDDDD..DDDD
ooktttDDdddDDDDDD
...ttttttdddttDD
.....wwwttttttwww
........DDDD
.........DDDD
...........DDD""",
hirsch="""
t...t......t...t
t...t......t...t
.t.tt......tt.t
..ttt......ttt
....tt....tt
.nn..tooootnn
..nnooooooon
....okkooooo
...ooooooooo
.kkoooooooo
.kkoooooooo
...wwwooooo
.....wwoooo
......woooo
......wooooo
......woooooo
......wooooooooooooo
.....wwoooyooyooyooooo
.....woooooooooooooooow
.....wooyooyooyooyooooww
.....ooooooooooooooooow
......oooooyooyooyoooo
......ooooooooooooooo
.......ooowwwwwwooooo
.......ooo.OO...ooooo
.......ooo.OO..OOoooo
.......oo..OO..OO.ooo
.......oo..OO..OO..oo
.......oo..OO..OO..oo
.......oo..OO..OO..oo
.......kk..kk..kk..kk""",
dichter="""
.............k
..........rrrkrrr
.......rrrrwrkrwrrrr
.....rrrwwrrwkwrrwwrrr
....rrwwwrrwwkwwrrwwwrr
...rrwwwrrwwwkwwwrrwwwrr
...w..rrr....k....rrr..w
.........kkk.n
.........kkk.n
........kkkkkn
........kkkkkn
........sssskn
.......sksskkn
........sssskn
........ssss.n
.........kk..n
.......bbwwbbn
......bbbbwbbnbb
.....bbbbbwbbsbbb
....bbbbbbbbbssbbb
...bbbBbbbbbbnBbbbb
...bbBbbbbbbbnbBbbbb
..bbbByyyyyyyyybBbbb
..bbBbbbbbbbbbbbBbbb
..bbBbbbbbbbbbbbbBbb
..yyBvvvvvvvvvvvvByy
.....vvvvVvvvVvvv
.....vvvvVvvvVvvv
.....vvvv.vvvvvvv
.....vvvv...vvvv
......kkk...kkk""",
frosch="""
..ww
.hkwh
.hhhhh
YYYhhhh
.YYYhhhhe
..YYhheehh
.h.YhhhhEhh
hh..hhhEEhhh
.h.hhh.hhhh.h""",
phoenix="""
..................oo
.........oo.......ooo
........ooo......oooy
..rr...oooy.....oooyy
.rrr..oooyy....oooyyr
rrr..oooyyr...oooyyrr
yyy..ooyyrr..oooyyrr
kyyy.ooyrrr.oooyyrrr
yyyy.oyyrrrooooyrrr
.ryyyoyrrroooyyrrr
.rroyyyrryyooyrrr
...ooyyyoooyyyrr
...oyooyoooooyrr
....ooyooyoooooo
.....oyooyooyooo
......ooyooyoooee
........ooooooebeee
.........yy.ebeebbee
.........yy.ebe.eebbee
...........eebe..eebbbe
...........ebbe...eebbe.ee
...........ebe.....eebbeebe
..........eebe......eebbebbe
..........ebbe.......ebbeebbe
..........ebe........eebbeebbe
.........eebe........eyyybeebbe
.........ebbe.......eyybyye.eyye
........eyyye.......eybrbye.ybby
.......eyybyye......eyybyye.ybry
.......eybrbye.......eyyye..eyye
.......eyybyye........eee....ee
........eyyye
.........eee""",
falter="""
.k........k
..k......k
...k....k
oyyyk..kyyyo
oyyoykkyoyyo
oykoykkyokyo
.oyyykkyyyo
...oyRRyo
..orrkkrro
..rrr..rrr
...r....r""",
schale="""
....yyyyyyyyyyyyyyyy
..yyrrrrrrrrrrrrrrrryy
.yrrrwwwwwwwwwwwwwwrrry
yrrwwwwwwwkkwwwwwwwwwrry
yrrwwwwwkkkkkkwwwwwwwrry
yrrwwwwwwwkkwwwwwwwwwrry
.yrrrwwwwkkkkkwwwwwrrry
.RyyrrrwwwwkwwwwrrryyR
..RRyyyyyyyyyyyyyyyyRR
...RRrrrrrrrrrrrrrrRR
.....RRRrrrrrrrrRRR
........RRRRRRRR
.........RRRRRR
........RrrrrrrR""",
pflaume="""
...rrr
.rrrrrrr
.rrrrrrr
rrryryrrr
rrrrYrrrr
rrryryrrr
.rrrrrrr
.rrr.rrr
..r...r""",
kirsche="""
...p.p
..ppppp
.pppppp.p
ppppPpppp
pppPyPppp
.pppPppp
.ppppppp
.ppp.ppp
..p...p""",
iris="""
.....l
....lll
...lllll
....lll.
.vv.lll.vv
vvvvvlvvvvv
vvvyyvyyvvv
VvvvyyyvvvV
.VvVvyvVvV
....vyv
...vvyvv
...VvvvV
....VVV""",
rose="""
.....ppPPpp
...pprrrrrrpp
..prrrpprrrrrp
.prrpprrrpprrrp
.prrprrrrrrprrp
prrrprryyrrprrrp
prrprrryyrrrprrp
prrrprrrrrrprrrp
.rrrrpprrpprrrr
.Rrrrrrpprrrrrr
..RrrrrrrrrrrR
...RRrrrrrrRR
.....RRRRRR""",
kiku="""
....y.y.y
..y.yyyyy.y
..yyyyyyyyy
.yyyoyyyoyyy
..yyyoyoyyy
yyyyyoOoyyyyy
..yyyoyoyyy
.yyyoyyyoyyy
..yyyyyyyyy
..y.yyyyy.y
....y.y.y""",
ahorn="""
......r
.....rrr
.r...rrr...r
.rr.rrrrr.rr
..rrrrRrrrr
r..rrrRrrr..r
rrrrrRRRrrrrr
.rrrrrRrrrrr
...rrrRrrr
..rrrrRrrrr
..rr..R..rr
......R""",
paulownie="""
....ee...ee
..eeeee.eeeee
.eeeeeeeeeeeee
.eehheeheeehhee
eeeehheheehheeee
eeeeehhhhheeeeee
eehhhheheehhhhee
eeeeeehhheeeeeee
.eeeehehehheeee
.eehheeheeehhee
..eeeeeheeeeee
...eeeeheeeee
.....eeheee
......eee
.......e""",
rispe="""
.....y
....yyy
.....n
..y..n..y
.yyy.n.yyy
..y.nnn.y
.....n
..v..n..v
.vlv.n.vlv
.vvvnnnvvv
..V..n..V
.vlv.n.vlv
vvvvvnvvvvv
.VVnnnnnVV
.vlv.n.vlv
vvvvvnvvvvv
.VVV.n.VVV""",
klee="""
.m.m
mmmmm
.MmM
..M""",
kleeblatt="""
..e
.eee
eeEee
.E.E""",
kiefer="""
.......hh..hh
....hhhhhhhhhhh
..hhheehheehheehh
.hheeeeeeeeeeeeehh
hheeEeeeEeeeEeeeehh
heeEEEeEEEeEEEeeEee
.EEEEEEEEEEEEEEEEE
...EE.EEE.EEE.EE""",
wedel="""
...wwww
.wwYYYYww
wYYttYYYYw
YYt.wYtttYw
Yt.wYt.wYtYw
t..Yt.wYt.tY
t.wY..Yt.w.Y
..Yt..t.wY.t
..t.....Yt
........t""",
boot="""
....w
...ww.w
..www.ww
.wwww.www
wwwww.wwww
.....n
nnnnnnnnnnn
.nnnnnnnnn""",
knospe="""
.x
xxx
.x""",
)


ZEICHEN = {
    "a": "...x... .xxxxx. ...x... ..xxxx. .x.x..x .xx...x ..x.xx.",
    "yo": "...x... ...xxx. ...x... .xxx... x..xxx. .xx....",
    "ro": ".xxxx.. ...x... ..xxx.. .x...x. ....x.. ..xx...",
    "si": "..x.... ..x.... ..x.... ..x...x ...xxx.",
    "mi": "xxxx... ...x..x .xxxxx. x.x..x. .x..x..",
    "no": "..xxx.. .x.x.x. x..x..x x.x...x .x...x.",
}


def figur(name, tausch=None, spiegel=False):
    zeilen = FIGUREN[name].strip("\n").split("\n")
    b = max(map(len, zeilen))
    f = [z.ljust(b, ".") for z in zeilen]
    if tausch:
        f = [z.translate(str.maketrans(tausch)) for z in f]
    return [z[::-1] for z in f] if spiegel else f


class Karte:
    def __init__(self, himmel, seed=0):
        """himmel: Farben von oben nach unten, dazwischen gerastert"""
        self.p = np.zeros((H, W, 3), np.uint8)
        self.r = np.random.default_rng(seed)
        n = len(himmel) - 1
        for y in range(H):
            t = (y - R) / (H - 2 * R) * n
            i = min(max(int(t), 0), n - 1) if n else 0
            for x in range(W):
                self.p[y, x] = RGB[himmel[i + (n > 0 and np.clip(t - i, 0, 1) * 1.6 - .3 > BAYER[y % 4, x % 4])]]

    def punkt(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.p[y, x] = RGB[c]

    def setze(self, name, x, y, tausch=None, spiegel=False, rand="k", mitte=True):
        """Figur mit der Mitte auf x, y und einer Linie ringsum"""
        f = figur(name, tausch, spiegel)
        h, b = len(f), len(f[0])
        x0, y0 = (round(x - b / 2), round(y - h / 2)) if mitte else (x, y)
        voll = {(i, j) for j in range(h) for i in range(b) if f[j][i] != "."}
        if rand:
            for i, j in voll:
                for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if q not in voll:
                        self.punkt(x0 + q[0], y0 + q[1], rand)
        for i, j in voll:
            self.punkt(x0 + i, y0 + j, f[j][i])

    def flaeche(self, form, farbe, farbe2=None, art="polygon", rand=None):
        """Vieleck oder Scheibe ohne weiche Kanten; mit farbe2 nach unten gerastert"""
        m = Image.new("L", (W, H))
        g = ImageDraw.Draw(m)
        g.ellipse(form, fill=255) if art == "scheibe" else g.polygon([tuple(q) for q in form], fill=255)
        m = np.asarray(m) > 127
        if rand:
            aus = np.zeros_like(m)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                aus |= np.roll(m, (dy, dx), (0, 1))
            self.p[aus & ~m] = RGB[rand]
        ys = np.where(m)[0]
        for y, x in zip(*np.where(m)):
            t = (y - ys.min()) / max(1, ys.max() - ys.min())
            self.p[y, x] = RGB[farbe2 if farbe2 and t * 1.4 - .2 > BAYER[y % 4, x % 4] else farbe]

    def linie(self, *q, c="n", b=1, rand="k", licht=None):
        """Ast oder Halm: gerade Stücke, b Pixel breit"""
        pkt = []
        for (x0, y0), (x1, y1) in zip(q, q[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
            pkt += [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]
        steil = abs(q[-1][1] - q[0][1]) > abs(q[-1][0] - q[0][0])
        voll = {(x + (i if steil else 0), y + (0 if steil else i)) for x, y in pkt for i in range(b)}
        if rand:
            for x, y in voll:
                for z in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if z not in voll:
                        self.punkt(*z, rand)
        for x, y in voll:
            self.punkt(x, y, c)
        if licht:
            for x, y in pkt:
                self.punkt(x, y, licht)

    def boden(self, y, c="e", hell="h", tief="E"):
        """Wiese wie in einem Hüpfspiel: helle Halme, darunter Erde im Raster"""
        for x in range(W):
            o = y - (x * 7 % 5 == 0) - (x * 3 % 7 == 1)
            for j in range(o, H):
                self.punkt(x, j, hell if j == o else tief if (j - y) / (H - y) * 1.3 - .25 > BAYER[j % 4, x % 4] else c)

    def wasser(self, y, c="C", hell="c", tief="B"):
        for x in range(W):
            for j in range(y, H):
                self.punkt(x, j, tief if (j - y) / (H - y) * 1.2 - .2 > BAYER[j % 4, x % 4] else c)
        for i, j in enumerate(range(y, H - R, 4)):
            for x in range(-3 + i * 5 % 9, W, 9):
                for q in range(4):
                    self.punkt(x + q, j + (q in (0, 3)), hell)

    def wolke(self, x, y, l, c="w", tief="g"):
        for dx, dy, n in ((2, 0, l - 5), (0, 1, l), (1, 2, l + 1), (4, 3, l - 6)):
            for i in range(max(n, 0)):
                self.punkt(x + dx + i, y + dy, tief if dy == 3 else c)

    def huegel(self, *q):
        for mx, y, b, h, c, c2 in q:
            self.flaeche([(x, y - h * math.exp(-((x - mx) / b) ** 2)) for x in range(-1, W + 1)] + [(W, H), (-1, H)], c, c2)

    def band(self, x, y, c, gedicht=False):
        """Schleife: drei Stücke, das mittlere versetzt; blau oder rot, mit Schnur"""
        hell, tief = {"r": ("r", "R"), "b": ("b", "B")}[c]
        form = {(x + i + (2 if j < 8 else 1 if j < 17 else 0 if j < 27 else -1), y + j) for j in range(36) for i in range(11)}
        for u, v in form:
            for z in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)):
                if z not in form:
                    self.punkt(*z, "k")
        for u, v in form:
            links, rechts = (u - 1, v) not in form, (u + 1, v) not in form
            self.punkt(u, v, "y" if links or rechts or v in (y, y + 35) else tief if (u + 2, v) not in form else hell)
        if gedicht:  # Schriftzeichen, so gut es in sieben Pixeln Breite geht
            v = y + (36 - sum(len(ZEICHEN[z].split()) + 1 for z in gedicht) + 1) // 2
            for z in gedicht:
                for zeile in ZEICHEN[z].split():
                    j = v - y
                    for q, t in enumerate(zeile):
                        if t == "x":
                            self.punkt(x + 2 + q + (2 if j < 8 else 1 if j < 17 else 0 if j < 27 else -1), v, "Y")
                    v += 1
                v += 1

    def bild(self):
        p = self.p.copy()
        p[:R] = p[-R:] = RGB["k"]
        p[:, :R] = p[:, -R:] = RGB["k"]
        return Image.fromarray(p, "RGB")


# ---------------------------------------------------------------- Pflanzen aus mehreren Teilen
def glyzinie(k, x, y, l, c=("l", "v", "V")):
    """Hängende Traube: oben breit, unten eine Spitze"""
    zeilen = [(j, max(0, round(4.2 * (1 - j / l) ** .8 + .3 * math.sin(j * 2.1)))) for j in range(l)]
    voll = {(x + i, y + j) for j, b in zeilen for i in range(-b, b + 1)}
    for u, v in voll:
        for z in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)):
            if z not in voll:
                k.punkt(*z, "k")
    for u, v in voll:
        a = (u - x + (v - y) // 3 % 2) % 3 + (v - y) % 3
        k.punkt(u, v, c[0] if a == 0 else c[2] if a == 4 or (a == 3 and u > x) else c[1])


def laube(k, *trauben):
    for x, l in trauben:
        glyzinie(k, x, 9, l)
    k.linie((0, 5), (12, 7), (24, 5), (40, 7), c="n", b=2, licht="t")
    for x in range(3, 38, 6):
        for i, (dx, dy) in enumerate(((0, 0), (1, 1), (2, 1), (-1, 1), (-2, 2), (0, 2), (3, 2), (1, 3))):
            k.punkt(x + dx, 7 + dy + x % 2, "h" if i % 3 == 0 else "e")


def schilf(k, x, y, h, n=1):
    """Susuki: gebogener Halm mit überhängendem Wedel, n = 1 nach rechts"""
    p = [(x + n * (i / h) ** 2 * h * .22, y - i) for i in range(h)]
    a, b = p[-1]
    k.linie(*p[::4], p[-1], c="t")
    k.setze("wedel", round(a) if n > 0 else round(a) - 11, round(b) - 3, None, n < 0, mitte=False)


def horst(k, y, *xs):
    """Halme am Boden, schmal und gebogen"""
    for i, x in enumerate(xs):
        h, n = 9 + i * 5 % 7, (-1, 1, 1, -1, 1)[i % 5]
        for j in range(h):
            k.punkt(x + n * (j / h) ** 2 * 4, y - j, "t" if j > h - 4 else "n")


def klee(k, *ranken):
    """Buschklee: Ranke mit Blättern unten, zur Spitze hin Blüten auf beiden Seiten"""
    for (x0, y0), (x1, y1), (x2, y2) in ranken:
        p = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2) for t in np.linspace(0, 1, 90)]
        l = [0]
        for a, b in zip(p, p[1:]):
            l.append(l[-1] + math.dist(a, b))
        k.linie(*p[::6], p[-1], c="E", rand=None)
        n = int(l[-1] / 4.6)
        for i in range(1, n + 1):
            q = min(range(90), key=lambda u: abs(l[u] - i * l[-1] / n))
            (x, y), v = p[q], 3.4 * (-1) ** i
            k.setze("kleeblatt" if i < n * .42 else "klee", x + (v if i < n else 0), y - 1)


def weide(k, *q):
    """Weidenzweige: hängende Ruten, abwechselnd links und rechts ein schmales Blatt"""
    for x, y, l in q:
        rute = [(x + round(math.sin(j / 8 + x) * 1.2), y + j) for j in range(l)]
        blatt = {}
        for i, (u, v) in enumerate(rute[2::3]):
            n = 1 if i % 2 else -1
            for a, b, c in ((1, 0, "h"), (2, 1, "h"), (2, 2, "e"), (3, 3, "e")):
                blatt[u + n * a, v + b] = c
        for a in (*rute, *blatt):
            for z in ((a[0] + 1, a[1]), (a[0] - 1, a[1]), (a[0], a[1] + 1)):
                if z not in blatt and z not in rute:
                    k.punkt(*z, "k")
        for a in rute:
            k.punkt(*a, "e")
        for a, c in blatt.items():
            k.punkt(*a, c)


def schwerter(k, *q):
    """Irisblätter: unten breit, oben spitz und zur Seite geneigt"""
    for x, y, h, n in q:
        form = {}
        for j in range(h):
            u, b = round(x + n * 2 * (j / h) ** 2.2), 3 if j < h * .35 else 2 if j < h * .8 else 1
            for i in range(b):
                form[u + i, y - j] = "h" if i == 0 else "E" if i == b - 1 else "e"
        for u, v in form:
            for z in ((u + 1, v), (u - 1, v), (u, v - 1)):
                if z not in form:
                    k.punkt(*z, "k")
        for z, c in form.items():
            k.punkt(*z, c)


def stiel(k, *q, c="e"):
    k.linie(*q, c=c, b=1, rand="k")


def blueten(k, art, *q, tausch=None):
    for x, y in q:
        k.setze(art, x, y, tausch)


def knospen(k, c, *q):
    for x, y in q:
        k.setze("knospe", x, y, {"x": c})


def paulownie(k, blaetter, rispen):
    for x, y in rispen:
        k.setze("rispe", x, y)
    for i, (x, y) in enumerate(blaetter):
        k.setze("paulownie", x, y, {"e": "E", "h": "e"} if i % 2 == 0 and len(blaetter) > 1 else None)


# ---------------------------------------------------------------- Die Karten
def karte(name):
    m, art = int(name[:2]), name[3:]
    if m == 1:
        k = Karte("Cccw" if art != "hikari" else "Ccw", 1)
        if art == "hikari":
            k.flaeche((14, 5, 35, 26), "r", "o", "scheibe")
            k.boden(57, "e")
            k.setze("kiefer", 34, 50), k.setze("kiefer", 3, 55)
            k.setze("kranich", 18, 36)
        elif art == "tanzaku":
            k.boden(58), k.wolke(4, 8, 10)
            k.linie((40, 34), (30, 30), (26, 24), c="n", b=2, licht="t")
            k.setze("kiefer", 30, 16), k.setze("kiefer", 34, 30), k.setze("kiefer", 9, 54), k.setze("kiefer", 31, 51)
            k.band(12, 12, "r", ("a", "no", "yo", "ro", "si"))
        elif art == "kasu-1":
            k.boden(57), k.wolke(4, 9, 11)
            k.linie((21, 58), (18, 46), (23, 34), (20, 18), c="n", b=4, licht="t"), k.linie((22, 38), (32, 32), c="n", b=2), k.linie((19, 46), (9, 40), c="n", b=2)
            k.setze("kiefer", 20, 15), k.setze("kiefer", 30, 28), k.setze("kiefer", 9, 37), k.setze("kiefer", 29, 45)
        else:
            k.wasser(50), k.setze("boot", 11, 45), k.wolke(24, 7, 10), k.wolke(4, 15, 9)
            k.linie((40, 40), (28, 32), (16, 31), (8, 26), c="n", b=3, licht="t")
            k.setze("kiefer", 11, 23), k.setze("kiefer", 26, 26), k.setze("kiefer", 34, 38)
    elif m == 2:
        k = Karte("BbcY", 2)
        if art == "tane":
            k.boden(60, "w", "w", "g")
            k.linie((40, 44), (26, 47), (12, 45), (3, 49), c="N", b=3, licht="n"), k.linie((34, 44), (33, 28), (28, 12), c="N", b=2, licht="n"), k.linie((22, 47), (15, 55), c="N", b=2)
            blueten(k, "pflaume", (28, 11), (34, 24), (7, 50), (15, 56), (30, 55)), knospen(k, "r", (22, 17), (37, 14), (3, 43))
            k.setze("grasmuecke", 17, 34)
        elif art == "tanzaku":
            k.boden(60, "w", "w", "g")
            k.linie((40, 50), (33, 38), (34, 22), (27, 8), c="N", b=3, licht="n"), k.linie((33, 40), (24, 52), c="N", b=2), k.linie((0, 50), (6, 44), (5, 33), c="N", b=2)
            blueten(k, "pflaume", (31, 9), (33, 24), (34, 40), (25, 54), (6, 32), (6, 48)), knospen(k, "r", (5, 22), (37, 15))
            k.band(12, 11, "r", ("a", "no", "yo", "ro", "si"))
        elif art == "kasu-1":
            k.boden(59, "w", "w", "g")
            k.linie((14, 60), (17, 46), (24, 36), (20, 20), (23, 8), c="N", b=4, licht="n"), k.linie((23, 38), (33, 30), (34, 20), c="N", b=2), k.linie((17, 46), (7, 38), (8, 26), c="N", b=2)
            blueten(k, "pflaume", (23, 10), (33, 18), (8, 25), (21, 27), (30, 34), (10, 40), (22, 46)), knospen(k, "r", (14, 14), (35, 27), (32, 45))
        else:
            k.boden(59, "w", "w", "g")
            k.linie((40, 6), (28, 14), (18, 26), (10, 42), c="N", b=4, licht="n"), k.linie((30, 13), (32, 28), (27, 40), c="N", b=2), k.linie((22, 21), (10, 16), c="N", b=2)
            blueten(k, "pflaume", (28, 13), (10, 15), (18, 28), (32, 28), (10, 42), (26, 41), (17, 51), tausch={"r": "w", "y": "o", "Y": "y"}), knospen(k, "w", (16, 9), (35, 38), (5, 31))
    elif m == 3:
        k = Karte("Cccp", 3)
        if art == "hikari":
            k.boden(59)
            k.linie((0, 12), (14, 15), (28, 12), (40, 15), c="N", b=2, licht="n")
            blueten(k, "kirsche", (7, 9), (18, 8), (31, 8), (12, 19), (25, 19), (35, 20))
            for x in range(R, W - R):  # Vorhang mit Streifen
                o = 32 + round(2 * math.sin((x - 2) / 35 * math.pi))
                for y in range(o - 1, 58):
                    k.punkt(x, y, "k" if y in (o - 1, o + 9, 57) else ("V" if x % 12 == 0 else "v") if y < o + 9 else ("R" if x % 6 == 2 else "r") if (x - 2) // 6 % 2 == 0 else ("g" if x % 6 == 2 else "w"))
            for x in (8, 20, 32):
                k.setze("knospe", x, 38, {"x": "Y"}, rand=None), k.punkt(x, 38, "o")
        elif art == "tanzaku":
            k.boden(59)
            k.linie((40, 12), (28, 10), (10, 13), (0, 9), c="N", b=2, licht="n"), k.linie((34, 12), (35, 32), (32, 48), c="N", b=2), k.linie((5, 11), (5, 30), c="N", b=2)
            blueten(k, "kirsche", (6, 10), (33, 11), (35, 27), (5, 29), (32, 47), (6, 46)), knospen(k, "P", (36, 38), (5, 20))
            k.band(12, 14, "r", ("mi", "yo", "si", "no"))
        elif art == "kasu-1":
            k.boden(58), k.wolke(3, 6, 9)
            k.linie((26, 59), (24, 44), (17, 34), (21, 18), c="N", b=4, licht="n"), k.linie((25, 44), (34, 34), (32, 22), c="N", b=2), k.linie((18, 34), (8, 28), c="N", b=2)
            blueten(k, "kirsche", (20, 13), (32, 20), (8, 26), (21, 27), (32, 35), (11, 38), (21, 41)), knospen(k, "P", (12, 17), (27, 11), (4, 35))
        else:
            k.wasser(54), k.wolke(26, 7, 9)
            k.linie((0, 8), (12, 14), (22, 26), (32, 32), (36, 42), c="N", b=3, licht="n"), k.linie((14, 16), (12, 32), (8, 42), c="N", b=2), k.linie((22, 25), (22, 40), c="N", b=2)
            blueten(k, "kirsche", (12, 13), (24, 24), (12, 29), (34, 35), (8, 43), (22, 42))
            for x, y in ((29, 13), (32, 22), (4, 25), (29, 47), (15, 51), (34, 51), (10, 57), (25, 59)):
                k.punkt(x, y, "p"), k.punkt(x + 1, y, "P")
    elif m == 4:
        k = Karte("hcYw" if art != "tane" else "BVvp", 4)
        if art == "tane":
            k.flaeche((5, 16, 21, 32), "Y", "y", "scheibe"), k.wasser(57)
            laube(k, (6, 13), (20, 9), (34, 22), (27, 13))
            k.setze("kuckuck", 21, 40)
        elif art == "tanzaku":
            laube(k, (5, 30), (34, 38), (28, 18), (12, 14)), k.boden(60)
            k.band(12, 16, "r")
        elif art == "kasu-1":
            laube(k, (8, 32), (20, 44), (32, 28)), k.boden(60)
        else:
            laube(k, (6, 24), (15, 36), (26, 22), (34, 42)), k.wasser(58)
    elif m == 5:
        k = Karte("YYcc" if art != "tane" else "oyYc", 5)
        if art == "tane":
            k.wasser(44), schwerter(k, (8, 48, 26, -3), (13, 48, 20, 2), (31, 44, 24, 2), (27, 44, 20, -2), (35, 44, 16, 3))
            stiel(k, (10, 46), (10, 24)), stiel(k, (29, 44), (29, 16))
            blueten(k, "iris", (10, 20), (29, 14))
            for x0, x1, y in ((0, 24, 50), (16, 40, 43)):  # zwei Stege, der vordere tiefer
                k.flaeche([(x0, y), (x1, y), (x1, y + 3), (x0, y + 3)], "t", rand="k")
                for x in range(x0, x1):
                    k.punkt(x, y + 3, "n"), k.punkt(x, y + 1, "n" if x % 7 == 3 else "t")
                for x in (x0 + 4, x1 - 5):
                    k.linie((x, y - 2), (x, y + 9), c="n", b=2, licht="t")
        elif art == "tanzaku":
            k.wasser(56), schwerter(k, (5, 58, 30, -2), (9, 58, 40, 2), (33, 58, 28, 3), (29, 58, 36, -1), (36, 58, 18, 1))
            stiel(k, (7, 56), (7, 22)), stiel(k, (32, 56), (32, 34))
            blueten(k, "iris", (7, 20), (32, 32))
            k.band(13, 14, "r")
        elif art == "kasu-1":
            k.wasser(56), schwerter(k, (6, 58, 34, -2), (12, 58, 40, 2), (18, 58, 24, -1), (24, 58, 38, 2), (31, 58, 30, 3), (35, 58, 18, 1))
            stiel(k, (11, 56), (11, 20)), stiel(k, (28, 56), (28, 30))
            blueten(k, "iris", (11, 15), (28, 30))
        else:
            k.wasser(56), schwerter(k, (5, 58, 20, -2), (10, 58, 34, -2), (17, 58, 26, 2), (24, 58, 42, 1), (30, 58, 32, 3), (35, 58, 38, 1))
            stiel(k, (28, 56), (28, 18)), stiel(k, (10, 56), (10, 36)), stiel(k, (19, 56), (19, 28))
            blueten(k, "iris", (28, 13), (10, 40)), blueten(k, "iris", (17, 25), tausch={"l": "w", "v": "w", "V": "g"})
    elif m == 6:
        k = Karte("ehYY", 6)
        def busch(*q):
            for x, y, n in q:
                k.setze("ahorn", x, y, {"r": "E", "R": "e"} if n else {"r": "e", "R": "E"})
        if art == "tane":
            k.boden(60), stiel(k, (20, 60), (20, 48)), busch((8, 53, 0), (32, 53, 1), (12, 40, 1), (29, 40, 0)), k.setze("rose", 20, 46)
            k.setze("falter", 13, 14), k.setze("falter", 29, 26, {"y": "w", "o": "c", "r": "b"}, True)
        elif art == "tanzaku":
            k.boden(60), stiel(k, (32, 60), (31, 20)), stiel(k, (8, 60), (8, 50)), busch((34, 34, 1), (34, 46, 0), (30, 7, 1), (5, 56, 0)), k.setze("rose", 31, 18), k.setze("rose", 9, 47)
            k.band(12, 10, "b")
        elif art == "kasu-1":
            k.boden(60), stiel(k, (18, 60), (20, 40), (26, 18)), busch((8, 54, 0), (30, 54, 1), (32, 32, 0), (12, 27, 1)), k.setze("rose", 26, 16), k.setze("rose", 16, 41)
        else:
            k.boden(60), stiel(k, (24, 60), (22, 40), (13, 20)), busch((32, 55, 0), (11, 54, 1), (6, 34, 0), (28, 27, 1)), k.setze("rose", 13, 17), k.setze("rose", 25, 42, {"r": "p", "p": "w", "R": "P"})
    elif m == 7:
        k = Karte("ccYY", 7)
        k.boden(58)
        if art == "tane":
            klee(k, ((3, 58), (2, 16), (20, 9)), ((38, 58), (40, 20), (25, 18)))
            k.setze("eber", 20, 47), k.setze("klee", 7, 60), k.setze("kleeblatt", 13, 61), k.setze("klee", 31, 60)
        elif art == "tanzaku":
            klee(k, ((5, 60), (2, 30), (8, 6)), ((36, 60), (40, 34), (32, 8)))
            k.band(14, 14, "r")
        elif art == "kasu-1":
            klee(k, ((8, 60), (2, 18), (25, 7)), ((18, 60), (18, 30), (35, 20)), ((26, 60), (28, 44), (36, 42)))
        else:
            klee(k, ((31, 60), (39, 18), (14, 7)), ((21, 60), (22, 28), (5, 22)), ((12, 60), (12, 48), (4, 42)))
    elif m == 8:
        k = Karte("RRro", 8)
        if art == "hikari":
            k.flaeche((7, 6, 32, 31), "w", "Y", "scheibe", "k")
            for x, y in ((14, 14), (15, 14), (14, 15), (24, 20), (25, 20), (24, 21), (25, 21), (18, 25), (19, 25), (22, 11)):
                k.punkt(x, y, "t")
            k.huegel((20, 62, 22, 20, "D", "k")), horst(k, 63, 4, 9, 13, 18, 23, 29, 33, 36)
            schilf(k, 5, 63, 19, 1), schilf(k, 34, 63, 24, -1)
        elif art == "tane":
            k.huegel((30, 58, 16, 10, "R", "V"), (10, 62, 18, 12, "D", "k")), horst(k, 63, 4, 9, 14, 20, 26, 36)
            k.setze("gans", 13, 12), k.setze("gans", 28, 24), k.setze("gans", 13, 36)
            schilf(k, 33, 63, 20, -1)
        elif art == "kasu-1":
            k.huegel((8, 60, 16, 14, "R", "V"), (30, 62, 18, 12, "D", "k")), horst(k, 63, 4, 10, 17, 24, 30, 35)
            for x, h in ((14, 52), (6, 38), (22, 33)):
                schilf(k, x, 63, h, 1)
        else:
            k.huegel((32, 58, 14, 18, "V", "D"), (10, 63, 20, 12, "D", "k")), horst(k, 63, 5, 11, 16, 22, 29, 35)
            for x, h in ((27, 44), (35, 30), (17, 27)):
                schilf(k, x, 63, h, -1)
    elif m == 9:
        k = Karte("Vvlp" if art != "tane" else "Vvlp", 9)
        blatt = lambda *q: [k.setze("ahorn", x, y, {"r": "E", "R": "e"}) for x, y in q]
        rot, weiss = {"y": "r", "o": "R", "O": "y"}, {"y": "w", "o": "g", "O": "y"}
        k.boden(60)
        if art == "tane":
            stiel(k, (10, 60), (12, 14)), blatt((6, 44), (17, 46), (6, 25)), blueten(k, "kiku", (13, 12)), blueten(k, "kiku", (11, 33), tausch=rot)
            stiel(k, (32, 46), (30, 38), (31, 28)), blueten(k, "kiku", (31, 25), tausch=weiss)
            k.setze("schale", 25, 51)
        elif art == "tanzaku":
            stiel(k, (7, 60), (7, 14)), stiel(k, (33, 60), (33, 38)), blatt((7, 30), (6, 56), (33, 52)), blueten(k, "kiku", (8, 14)), blueten(k, "kiku", (7, 44), tausch=weiss), blueten(k, "kiku", (32, 38), tausch=rot)
            k.band(13, 11, "b")
        elif art == "kasu-1":
            stiel(k, (18, 60), (18, 40), (26, 16)), blatt((8, 54), (29, 55), (13, 27), (32, 33)), blueten(k, "kiku", (26, 15), tausch=rot), blueten(k, "kiku", (17, 41))
        else:
            stiel(k, (22, 60), (22, 38), (12, 18)), blatt((31, 55), (12, 54), (25, 26), (7, 33)), blueten(k, "kiku", (12, 16), tausch=weiss), blueten(k, "kiku", (24, 41), tausch=rot)
    elif m == 10:
        k = Karte("Ccyo", 10)
        T = ({}, {"r": "o", "R": "O"}, {"r": "y", "R": "o"}, {"r": "R", "R": "r"})
        blatt = lambda *q: [k.setze("ahorn", x, y, T[c]) for x, y, c in q]
        if art == "tane":
            k.boden(60, "o", "y", "O")
            k.linie((40, 60), (35, 40), (37, 20), (34, 0), c="N", b=4, licht="n"), k.linie((36, 14), (22, 7), c="N", b=2)
            blatt((9, 9, 0), (23, 9, 1), (34, 20, 2), (34, 34, 0), (33, 7, 3))
            k.setze("hirsch", 17, 45)
        elif art == "tanzaku":
            k.wasser(56), blatt((7, 12, 0), (33, 11, 1), (6, 32, 2), (34, 31, 0), (8, 52, 1), (32, 51, 3))
            k.band(14, 14, "b")
        elif art == "kasu-1":
            k.wasser(47), k.linie((0, 6), (16, 9), (30, 5), c="N", b=2, licht="n"), blatt((10, 13, 0), (27, 11, 1), (18, 27, 2), (32, 32, 0), (8, 40, 3), (24, 52, 0), (9, 58, 1))
        else:
            k.boden(59, "o", "y", "O"), k.linie((40, 10), (26, 12), (16, 20), c="N", b=3, licht="n"), k.linie((30, 12), (32, 30), c="N", b=2), blatt((13, 22, 1), (26, 11, 0), (32, 30, 2), (10, 41, 0), (25, 45, 3), (32, 58, 0), (9, 58, 2))
    elif m == 11:
        k = Karte("DdgY" if art != "kasu" else "kVVR", 11)
        if art == "kasu":
            for x, y, l in ((-2, 6, 16), (18, 4, 24), (8, 11, 20), (26, 13, 16)):
                k.wolke(x, y, l, "d", "D")
            for x in range(3, 38, 5):
                for y in range(18 + x * 7 % 9, 60, 11):
                    k.punkt(x, y, "l"), k.punkt(x, y + 1, "l"), k.punkt(x - 1, y + 2, "v")
            k.flaeche([(22, 14), (30, 14), (23, 28), (29, 28), (12, 52), (17, 34), (11, 34)], "y", "o", rand="k")
            k.flaeche([(24, 16), (27, 16), (20, 30), (24, 30), (16, 43), (19, 32), (14, 32)], "Y")
            k.flaeche((21, 44, 36, 59), "r", None, "scheibe", "k"), k.flaeche((23, 46, 34, 57), "w", None, "scheibe", "R")
            for a in range(3):  # drei Wirbel
                for q in range(5):
                    w = a * math.tau / 3 + q * .32
                    k.punkt(28.5 + (1.4 + q * .75) * math.cos(w), 51.5 + (1.4 + q * .75) * math.sin(w), "k")
        else:
            for x in range(4, 38, 6):
                for y in range(12 + x * 5 % 11, 58, 13):
                    k.punkt(x, y, "w"), k.punkt(x - 1, y + 1, "w")
            if art == "hikari":
                k.boden(58), k.linie((40, 5), (24, 3), (0, 5), c="N", b=2, licht="n"), weide(k, (5, 6, 24), (13, 6, 10), (34, 6, 14))
                k.setze("dichter", 23, 40), k.setze("frosch", 8, 54, None, True)
            elif art == "tane":
                k.wasser(56), k.linie((40, 5), (24, 3), (0, 5), c="N", b=2, licht="n"), weide(k, (6, 6, 44), (15, 6, 14), (25, 6, 11), (34, 6, 38))
                k.setze("schwalbe", 20, 37)
            else:
                k.boden(59), k.linie((0, 5), (18, 3), (40, 6), c="N", b=2, licht="n"), weide(k, (6, 6, 38), (15, 6, 9), (34, 6, 46))
                k.band(14, 14, "r")
    else:
        k = Karte({"hikari": "VPoy", "kasu-1": "vlpY", "kasu-2": "Yyyo", "kasu-3": "BCcw"}[art], 12)
        if art == "hikari":
            paulownie(k, [(6, 60), (34, 60), (20, 62)], [(5, 47), (20, 52), (35, 49)])
            k.setze("phoenix", 20, 24)
        elif art == "kasu-1":
            paulownie(k, [(8, 49), (32, 49), (20, 55)], [(9, 33), (31, 33), (20, 29)])
        elif art == "kasu-2":
            paulownie(k, [(29, 36), (10, 50), (28, 56)], [(29, 18), (11, 32)])
        else:
            k.boden(62, "w", "w", "g"), paulownie(k, [(9, 40), (31, 36), (20, 52)], [(9, 23), (31, 19), (20, 35)])
            for x, y in ((5, 8), (14, 12), (22, 6), (35, 9), (18, 19), (4, 30), (37, 47), (5, 55), (34, 57)):
                k.punkt(x, y, "w")
    return k.bild()


ARTEN = {1: ("hikari", "tanzaku", "kasu-1", "kasu-2"), 3: ("hikari", "tanzaku", "kasu-1", "kasu-2"), 8: ("hikari", "tane", "kasu-1", "kasu-2"), 11: ("hikari", "tane", "tanzaku", "kasu"), 12: ("hikari", "kasu-1", "kasu-2", "kasu-3")}
NAMEN = sorted(f"{m:02}-{a}" for m in range(1, 13) for a in ARTEN.get(m, ("tane", "tanzaku", "kasu-1", "kasu-2")))


def strip(cards, name):
    # Vorschau: Karten nebeneinander, in dreifacher Größe von .lights in style.css (39 von 43 px breit, 64 hoch), Ecken rund
    mask = Image.new("L", (117 * 4, 192 * 4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 117 * 4 - 1, 192 * 4 - 1), 6 * 4, fill=255)
    mask = mask.resize((117, 192), Image.LANCZOS)
    out = Image.new("RGBA", (129 * len(cards), 192))
    for i, card in enumerate(cards):
        big = card.resize((W * 12, H * 12), Image.NEAREST).resize((117, 192), Image.LANCZOS)
        out.paste(big, (129 * i + 6, 0), mask)
    out.save(os.path.join(OUT, f"{name}.webp"), "WEBP", quality=90, method=6)


if __name__ == "__main__":
    ordner, namen = (sys.argv[1], sys.argv[2:] or NAMEN) if len(sys.argv) > 1 else (OUT, NAMEN)
    os.makedirs(os.path.join(ordner, "klein"), exist_ok=True)
    karten = {n: karte(n) for n in namen}
    for n, k in karten.items():
        # Ganze Vielfache, damit alle Pixel gleich groß sind; klein/ für Tisch und Raster, s. imageFace() in js/designs.js
        k.resize((W * 24, H * 24), Image.NEAREST).save(os.path.join(ordner, f"{n}.webp"), "WEBP", lossless=True, method=6)
        k.resize((W * 10, H * 10), Image.NEAREST).save(os.path.join(ordner, "klein", f"{n}.webp"), "WEBP", lossless=True, method=6)
    if ordner == OUT:
        strip([karten[n] for n in NAMEN if n.endswith("hikari")], "lichter")
        strip([karten[n] for n in NAMEN if n.endswith("tane")], "tane")
        with open(os.path.join(OUT, "SOURCES.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ABOUT)
