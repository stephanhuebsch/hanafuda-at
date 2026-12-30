"""Gesichter für das Kartendesign „Manga“: große Augen, Brauen, Münder, verlegene Wangen. Menschen gibt es auf den Karten keine; die Gesichter
gehören Tieren, Geistern und den Schleifen. Maße: Das Gesicht ist etwa 2 breit, die Augen liegen bei x = ±0,45 und y = 0,2.
"""
import math
import numpy as np
from linien import spline
from rasterfolie import FEIN, funkeln


class Gesicht:
    """F: Figur, auf der gezeichnet wird; linie: Strichstärke; farbe: 0 für weiße Linien auf Schwarz"""

    def __init__(self, F, linie=.034, farbe=1.):
        self.F, self.l, self.f = F, linie, farbe

    def _form(self, s, x, y, b, h, schraeg, offen, art):
        c, sn = math.cos(schraeg), math.sin(schraeg)
        e = lambda p: np.array([(s * (x + u * b / 2 * c), y + v * h / 2 - u * b / 2 * sn) for u, v in p])
        o = offen
        oben = [(-1, .2), (-.8, -.42 * o), (-.35, -.93 * o), (.2, -1.0 * o), (.7, -.72 * o), (1.02, -.1)]
        if art == "hart":  # flacheres Oberlid, wie bei Helden
            oben = [(-1, .22), (-.7, -.3 * o), (-.2, -.7 * o), (.35, -.86 * o), (.8, -.72 * o), (1.05, -.3)]
        unten = [(.86, .42), (.45, .88), (-.1, .98), (-.62, .74)]
        return e, oben, unten

    def auge(self, s, x=.45, y=.2, b=.62, h=.66, blick=(0., 0.), art="gross", ton=.45, wimpern=3, lid=.13, offen=1., schraeg=0., stern=False, pupille=1., nass=False):
        """s: −1 linkes, 1 rechtes Auge im Bild; schraeg > 0: äußerer Winkel höher; offen: 0 bis 1; nass: Tränen am Unterlid"""
        F = self.F
        e, oben, unten = self._form(s, x, y, b, h, schraeg, offen, art)
        weiss = np.concatenate([spline(e(oben), 12), spline(e([oben[-1]] + unten + [oben[0]]), 12)[1:-1]])
        if not self.f:  # auf Schwarz ein heller Saum, sonst verschwimmen Lid und Grund
            F.b.umriss(F(weiss), lid * 1.6 * F.g, 0.)
        F.eck(weiss, 0)
        with F.innen(weiss, False):
            F.zug(e([(u, v + .16) for u, v in oben]), lid, .3)  # Schatten des Lids auf dem Augapfel
            rx, ry = b * .335, h * .53
            m = e([(blick[0] * .5, blick[1] + .02)])[0]
            F.kreis(*m, rx, F.verlauf((m[0], m[1] - ry), (m[0], m[1] + ry), 1.25, ton - .28), self.l * 1.1, ry / rx, FEIN)
            F.kreis(m[0], m[1] - ry * .04, rx * .5 * pupille, 1, 0, ry / rx * .95)
            for i in range(-4, 5):  # Speichen der Iris
                w = math.radians(90 + i * 15)
                F.zug([(m[0] + math.cos(w) * rx * .62, m[1] + math.sin(w) * ry * .62), (m[0] + math.cos(w) * rx * .94, m[1] + math.sin(w) * ry * .94)], [b * .01, b * .038], 1, False)
            if stern:  # Mädchenmanga der Siebziger: Sterne statt Lichtpunkten
                funkeln(F.b, *F.punkt(m[0] - rx * .3, m[1] - ry * .34), rx * 1.0 * F.g, 0, 0, .24)
                funkeln(F.b, *F.punkt(m[0] + rx * .4, m[1] + ry * .38), rx * .6 * F.g, 0, 0, .24)
                F.kreis(m[0] + rx * .36, m[1] - ry * .4, rx * .13, 0)
                F.kreis(m[0] - rx * .36, m[1] + ry * .42, rx * .16, 0)
            else:  # das Licht kommt immer von links oben
                F.kreis(m[0] - rx * .34, m[1] - ry * .4, rx * .4, 0, 0, 1.25, dreh=15)
                F.kreis(m[0] + rx * .42, m[1] + ry * .4, rx * .2, 0, 0, 1.15)
            if nass:
                F.form(e([(-1, .5), (-.5, .42), (0, .56), (.5, .42), (1, .4), (.8, 1.2), (-.8, 1.2)]), 0, self.l * .7)
                F.kreis(*e([(-.3, .74)])[0], b * .05, 0, self.l * .5)
        F.zug(e(oben), [lid * .28, lid * .75, lid, lid * 1.05, lid * .95, lid * .5])
        q = spline(np.array(oben), 12)
        for i in range(wimpern):  # die äußerste ist die längste, nach innen hin werden sie kürzer
            t, l = q[-2 - i * 8], 1 - i * .2
            p = e([t - [.06, 0], (t[0] + .2 * l, t[1] - (.03 + i * .07)), (t[0] + .46 * l - i * .05, t[1] - .24 - i * .05)])
            F.zug(p, [lid * .95, lid * .55, .003] if self.f else [lid * .5, lid * .32, .003], self.f)
        F.zug(e([(1.0, .1), (.86, .42), (.45, .88), (.0, .98)]), [.01, self.l * .9, self.l * .7, .004])
        F.zug(e([(-.45, -1.2 * offen - .02), (.15, -1.33 * offen), (.7, -1.08 * offen)]), [.004, self.l * .8, .006], self.f)  # Lidfalte
        if nass:
            t = e([(.55, 1.0)])[0]
            F.form([(t[0], t[1] - .14), (t[0] + .1, t[1] + .06), (t[0], t[1] + .17), (t[0] - .1, t[1] + .06)], 0, self.l * .8)

    def zu(self, s, x=.45, y=.26, b=.6, h=.2, lid=.085, froh=True, wimpern=2):
        """geschlossenes Auge: froh als Bogen nach oben, sonst gesenkte Lider"""
        k = -1 if froh else 1
        q = [(-1, -.5 * k), (-.45, .45 * k), (.1, .7 * k), (.6, .4 * k), (1.05, -.5 * k)]
        e = lambda p: [(s * (x + u * b / 2), y + v * h) for u, v in p]
        self.F.zug(e(q), [.01, lid, lid * 1.1, lid, lid * .4], self.f)
        for i in range(wimpern):
            t = spline(np.array(q), 10)[-3 - i * 8]
            self.F.zug(e([t, (t[0] + .2, t[1] + (.7 if not froh else .55))]), [lid * .6, .005], self.f)

    def schreck(self, s, x=.45, y=.2, r=.34, iris=.1, ringe=False):
        """weit aufgerissen, die Pupille winzig; ringe: Schwindel, eine Spirale statt der Pupille"""
        F = self.F
        F.kreis(s * x, y, r, 0, self.l * 1.7, 1.12)
        if ringe:
            t = np.linspace(.4, 3.1 * math.tau, 90)
            F.zug(np.stack([s * x + s * np.cos(t) * r * .044 * t, y + np.sin(t) * r * .046 * t], 1), [self.l * 1.5] * 2, 1, False)
        else:
            F.kreis(s * x, y + .02, iris, 1)
            F.kreis(s * x - iris * .34, y - iris * .1, iris * .34, 0)

    def braue(self, s, x=.46, y=-.34, b=.6, neig=0., dick=.05, wuchs=.1):
        """neig > 0: innen tiefer, zornig; < 0: innen höher, besorgt"""
        self.F.zug([(s * (x - b / 2), y + neig), (s * (x + .02), y - wuchs - neig * .1), (s * (x + b / 2), y - neig * .55 + .03)], [dick * .8, dick * 1.3, .006], self.f)

    def mund(self, art="laecheln", y=.82, b=.3, x=0.):
        F, l = self.F, self.l
        if art == "laecheln":
            F.zug([(x - b / 2, y - .035), (x, y + .035), (x + b / 2, y - .045)], [.008, l, .008], self.f)
        elif art == "strich":
            F.zug([(x - b / 2, y), (x + b / 2, y - .01)], [.01, l * 1.1, .01], self.f)
        elif art == "traurig":
            F.zug([(x - b / 2, y + .03), (x, y - .03), (x + b / 2, y + .03)], [.008, l, .008], self.f)
        elif art == "wellig":  # ihm ist nicht gut
            t = np.linspace(0, 1, 40)
            F.zug(np.stack([x - b / 2 + b * t, y + .045 * np.sin(t * 5 * math.pi)], 1), [l * .8, l * 1.2, l * .8], self.f, False)
        elif art == "o":
            F.kreis(x, y, b / 2, 1, l * (0 if self.f else 1.4), 1.3, farbe=self.f)
            F.kreis(x, y + b * .3, b * .3, .3, 0, .7, FEIN)
        else:  # offen, lachen oder zahn: oben gerade
            h = b * (.8 if art == "lachen" else .62)
            q = np.concatenate([spline([(x - b / 2, y - .05), (x, y - .02), (x + b / 2, y - .06)], 10), spline([(x + b / 2, y - .06), (x + b * .34, y + h * .72), (x, y + h), (x - b * .32, y + h * .72), (x - b / 2, y - .05)], 10)[1:-1]])
            F.eck(q, 1, l * 1.2, farbe=self.f)
            with F.innen(q, False):
                F.kreis(x + .01, y + h * 1.02, b * .34, .22, 0, .75, FEIN)
                if art == "zahn":  # der kleine Eckzahn, 八重歯
                    F.eck([(x + b * .1, y - .06), (x + b * .36, y - .07), (x + b * .25, y + .09)], 0)
                else:
                    F.eck([(x - b * .42, y - .08), (x + b * .42, y - .08), (x + b * .36, y + .015), (x - b * .36, y + .025)], 0)

    def roete(self, x=.56, y=.6, n=3, b=.24):
        """verlegene Wangen: kurze schräge Striche"""
        for s in (-1, 1):
            if self.f:
                self.F.kreis(s * x, y, b * .66, .2, 0, .55, FEIN)
            for i in range(n):
                u = (i - (n - 1) / 2) * b / n
                self.F.zug([(s * x + u + .035, y - .055), (s * x + u - .035, y + .055)], [.024, .009], self.f, False)
