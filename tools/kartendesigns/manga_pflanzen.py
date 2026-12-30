"""Die zwölf Pflanzen des Kartendesigns „Manga“. Schwarz sind Blätter und Holz, weiß die Blüten: So stehen sie auch klein noch klar da."""
import math
import numpy as np
from linien import leg, pol, rund, spline
from rasterfolie import FEIN, PUNKTE, Figur, Verlauf


def ast(b, p, dick, rng, dorn=0, saum=0.):
    """Knorriger Ast aus geraden Stücken, schwarz mit weißen Rissen; dick: Stärken über die Länge"""
    q = np.array(p, float)
    if saum:
        b.strich(q, np.array(dick) + saum * 2, 0.)
    b.strich(q, dick)
    for a, c, d0, d1 in zip(q, q[1:], np.interp(np.linspace(0, 1, len(q))[:-1], np.linspace(0, 1, len(dick)), dick), np.interp(np.linspace(0, 1, len(q))[1:], np.linspace(0, 1, len(dick)), dick)):
        l = math.dist(a, c)
        u = (c - a) / l
        n = np.array([-u[1], u[0]])
        if d0 > 22:
            for _ in range(int(l / 46)):
                t, v, w = rng.uniform(.05, .8), rng.uniform(-.34, .34), rng.uniform(26, 74)
                m = a + u * l * t + n * v * (d0 + (d1 - d0) * t)
                b.strich([m, m + u * w * .5 + n * rng.uniform(-3, 3), m + u * w], [1, d0 * .055 + 1.5, 1], 0.)
        for _ in range(dorn):
            t, s = rng.uniform(.1, .9), rng.choice([-1, 1])
            m = a + u * l * t
            b.strich([m, m + (n * s + u * .5) * (d0 * .5 + rng.uniform(16, 34))], [d0 * .4, 2])


# ---------------------------------------------------------------- Januar: Kiefer
def kiefernfaecher(b, x, y, r, dreh=0., weit=200, rng=None, ton=1.):
    """Büschel aus Nadeln, die von einem Punkt ausgehen; schwarz, die Nadeln darin weiß"""
    rng = rng or np.random.default_rng(int(x * 7 + y))
    n = int(weit / 5.2)
    p = [(x, y)]
    for i in range(n + 1):
        w = dreh - 90 - weit / 2 + weit * i / n
        l = r * rng.uniform(.9, 1.06) * (1 - .1 * abs(2 * i / n - 1) ** 3)
        p += [pol(l * .74, w - weit / n * .42, x, y), pol(l, w, x, y), pol(l * .74, w + weit / n * .42, x, y)]
    b.umriss(p, 9, 0.)
    b.flaeche(p, ton)
    aus = []
    for i in range(int(n * .9)):
        w = dreh - 90 - weit / 2 + weit * (i + .5) / (n * .9)
        a, c = pol(r * rng.uniform(.2, .34), w, x, y), pol(r * rng.uniform(.62, .86), w, x, y)
        aus.append((*a, *c, r * .006, r * .024))
    b.striche(aus, 0.)
    b.flaeche(rund(x, y, r * .1, 20), 0, rand=r * .03)


# ---------------------------------------------------------------- Februar: Pflaume
def pflaumenbluete(b, x, y, r, dreh=0., offen=1., ton=0., seite=False):
    F = Figur(b, x, y, r, dreh)
    if seite:  # von der Seite, drei Blätter und der Kelch
        for u, v, k in ((-.52, -.3, .46), (.52, -.3, .46), (0, -.5, .5)):
            F.kreis(u, v, k, ton, .06)
        F.form([(-.42, .0), (0, -.16), (.42, .0), (.2, .32), (-.2, .32)], 1)
        return
    for i in range(5):
        w = i * 72 - 90
        px, py = pol(.56, w)
        F.kreis(px, py, .47, F.verlauf((0, 0), (px * 1.6, py * 1.6), .42 + ton, -.25 + ton), .06)
    for i in range(5):  # Kerben zwischen den Blättern
        F.zug([pol(.2, i * 72 - 54), pol(.52, i * 72 - 54)], [.05, .015], 1, False)
    F.kreis(0, 0, .2, 0)
    for i in range(15):
        w, l = i * 24 + 6, .42 if i % 2 else .56
        F.zug([pol(.1, w), pol(l, w)], [.028, .02], 1, False)
        F.kreis(*pol(l, w), .05, 1)
    F.kreis(0, 0, .1, 0, .045)


def knospe(b, x, y, r, dreh=0., ton=0.):
    F = Figur(b, x, y, r, dreh)
    F.kreis(0, -.1, .8, F.verlauf((-.5, -.6), (.6, .7), -.2 + ton, .5 + ton), .12)
    F.zug([(-.05, -.86), (.12, -.4), (.02, .1)], [.03, .1, .03])
    F.form([(-.6, .28), (0, .02), (.6, .28), (.34, .82), (0, 1.0), (-.34, .82)], 1)


# ---------------------------------------------------------------- März: Kirsche
def kirschblatt(b, x, y, r, dreh=0., ton=0., rand=.07, schmal=1.):
    """einzelnes fallendes Blütenblatt"""
    F = Figur(b, x, y, r, dreh)
    F.eck(np.concatenate([spline(np.array([(0, .9), (-.5, .35), (-.6, -.3), (-.2, -.95)]) * [schmal, 1], 10), [(0, -.62)], spline(np.array([(.2, -.95), (.6, -.3), (.5, .35), (0, .9)]) * [schmal, 1], 10)]), ton, rand)


def kirschbluete(b, x, y, r, dreh=0., ton=0., platt=1.):
    F = Figur(b, x, y, r, dreh)
    P = lambda q, w: leg(np.array(q), 0, 0, 1, w) * [1, platt]
    for i in (1, 4, 2, 3, 0):
        w = i * 72
        q = np.concatenate([spline([(0, -.06), (-.3, -.34), (-.42, -.7), (-.15, -1.0)], 9), [(0, -.84)], spline([(.15, -1.0), (.42, -.7), (.3, -.34), (0, -.06)], 9)])
        F.eck(P(q, w), F.verlauf((0, 0), tuple(P([(0, -1)], w)[0]), .5 + ton, -.18 + ton), .05)
        for v in (-.16, 0, .16):
            F.zug(P([(v * .5, -.4), (v * 1.2, -.72)], w), [.004, .018, .004], 1, False)
    for i in range(10):
        l = .3 if i % 2 else .42
        e = P([pol(l, i * 36 + 12)], 0)[0]
        F.zug([(0, 0), e], [.03, .02], 1, False)
        F.kreis(*e, .042, 1)
    F.kreis(0, 0, .07, 1)


# ---------------------------------------------------------------- April: Glyzinie
def traube(b, x, y, l, g=46, dreh=0., rng=None, ton=.0):
    """hängende Traube: oben offene Blüten rings um die Achse, nach unten immer kleinere Knospen"""
    rng = rng or np.random.default_rng(int(x + l))
    c, s = math.cos(math.radians(dreh)), math.sin(math.radians(dreh))
    achse = lambda t: np.array((x + s * l * t + 22 * math.sin(t * 3.4 + x), y + c * l * t))
    alle, t, i = [], .03, 0
    while t < 1:
        k = g * (1.06 - .72 * t)
        w = math.radians(i * 137.5)
        alle.append((math.cos(w), t, k, math.sin(w)))
        t += k * .4 / l
        i += 1
    b.strich([achse(t) for t in np.linspace(-.04, 1, 24)], [7, 5, 2])
    for tief, t, k, v in sorted(alle, key=lambda a: (a[0] > -.2, -a[1])):
        m = achse(t) + [v * k * 1.35 * (1 - .3 * t), abs(v) * -k * .1]
        F = Figur(b, *m, k, -v * 34 + rng.uniform(-10, 10) + dreh * .3)
        F.b.umriss(F(rund(0, 0, .8, 16)), 5, 0.) if t < .6 else None
        if t < .64:  # Schmetterlingsblüte: Fahne oben, dunkles Schiffchen darunter
            F.form([(0, -.66), (-.5, -.86), (-.98, -.4), (-.86, .14), (-.3, .3), (0, .2), (.3, .3), (.86, .14), (.98, -.4), (.5, -.86)], ton if tief > -.2 else .45, .075)
            F.zug([(0, -.5), (0, .0)], [.06, .02], 1, False)
            F.form([(-.4, .06), (0, .16), (.4, .06), (.34, .56), (0, 1.02), (-.34, .56)], 1)
            F.zug([(-.14, .32), (-.05, .66)], [.02, .08, .02], 0., False)
        else:
            F.form([(0, -.8), (-.5, -.3), (-.4, .4), (0, 1.0), (.4, .4), (.5, -.3)], 1 if i % 2 else .4, .07)
            i += 1


def fiederblatt(b, x, y, l, dreh=0., paare=6, breit=.2, ton=1., rand=0.):
    """Blatt der Glyzinie: viele Blättchen an einer Rippe"""
    F = Figur(b, x, y, l, dreh)
    F.zug([(0, 0), (.02, .5), (0, .95)], [.03, .022, .01])
    for i in range(paare):
        t = .16 + .7 * i / paare
        k = .36 * (1 - .4 * abs(t - .4))
        for s in (-1, 1):
            p = np.array([(0, 0), (breit * .42, .32), (breit * .3, .72), (0, 1.0), (-breit * .34, .68), (-breit * .4, .3)]) * [1.5, 1]
            q = leg(p, 0, t, k, -s * 62)
            F.form(q, ton, rand or .01, farbe=1. if rand else 0.)
            F.zug(leg([(0, .12), (0, .85)], 0, t, k, -s * 62), [.004, .012, .003], 1 - round(ton), False)
    F.form(leg(np.array([(0, 0), (.13, .32), (.1, .7), (0, 1.0), (-.1, .7), (-.13, .32)]), 0, .84, .36), ton, rand or .01, farbe=1. if rand else 0.)


# ---------------------------------------------------------------- Mai: Schwertlilie
def schwertblatt(b, x, y, l, bieg=0., breit=52, knick=False):
    """Blatt von unten (x, y) nach oben, schwarz mit weißer Mittelrippe"""
    p = [(x, y), (x + bieg * .18, y - l * .5), (x + bieg, y - l)]
    if knick:
        p = [(x, y), (x + bieg * .3, y - l * .72), (x + bieg * .62, y - l * .86), (x + bieg * 1.25, y - l * .6)]
    q = spline(p, 20)
    t = np.linspace(0, 1, 9)
    k = breit * np.array([.8, .95, 1, 1, .95, .85, .66, .38, 0])
    b.strich(q, k + 9, 0.)
    b.strich(q, k)
    b.strich(q[:int(len(q) * .84)], [breit * .05, breit * .12, breit * .02], 0.)


def iris(b, x, y, r, dreh=0., rng=None):
    """Blüte: drei hängende Blätter mit weißem Mal, die mittlere vorn, drei schmale stehen auf"""
    F = Figur(b, x, y, r, dreh)
    dunkel = lambda a, c: F.verlauf(a, c, .3, 1.15)
    for s in (-1, 1):  # aufrechte Domblätter hinten
        F.form([(0, .05), (s * .16, -.35), (s * .46, -.8), (s * .5, -1.08), (s * .22, -1.0), (s * .04, -.5)], .18, .034, FEIN)
        F.zug([(s * .06, -.1), (s * .2, -.6), (s * .4, -.98)], [.004, .02, .004])
    F.form([(0, .1), (-.2, -.4), (-.2, -.95), (0, -1.22), (.2, -.95), (.2, -.4)], 0, .036)
    for v in (-.09, 0, .09):
        F.zug([(v * .5, -.1), (v * 1.4, -.6), (v, -1.0)], [.004, .018, .004])
    for s in (-1, 1):  # seitliche Hängeblätter
        q = [(0, -.06), (s * .5, -.32), (s * 1.0, -.22), (s * 1.3, .22), (s * 1.24, .66), (s * .92, .78), (s * .62, .44), (s * .28, .18)]
        F.form(q, dunkel((s * .2, 0), (s * 1.0, .4)), .04)
        F.form([(s * .16, -.02), (s * .52, -.1), (s * .84, .14), (s * .5, .14)], 0, .02)
        for v in (-.1, .04, .18):
            F.zug([(s * .72, .02 + v * .6), (s * 1.0, .16 + v), (s * 1.1, .46 + v * .6)], [.006, .024, .004], 0.)
    q = [(0, -.1), (-.24, .1), (-.56, .52), (-.62, .98), (-.3, 1.3), (0, 1.36), (.3, 1.3), (.62, .98), (.56, .52), (.24, .1)]
    F.form(q, dunkel((0, .05), (0, .95)), .04)
    F.form([(0, .04), (-.13, .3), (-.08, .62), (0, .82), (.08, .62), (.13, .3)], 0, .022)
    for v in (-.34, -.18, .18, .34):
        F.zug([(v * .7, .5), (v * 1.1, .8), (v * 1.0, 1.08)], [.006, .026, .004], 0.)
    F.zug([(0, .12), (0, .5)], [.03, .008], 1, False)


def irisknospe(b, x, y, r, dreh=0.):
    F = Figur(b, x, y, r, dreh)
    F.form([(0, -1.5), (-.24, -.9), (-.28, -.3), (0, .1), (.28, -.3), (.24, -.9)], F.verlauf((0, -1.4), (0, 0), 1.1, .3), .05)
    F.zug([(.05, -1.3), (-.1, -.8), (.02, -.2)], [.01, .05, .01], 0.)
    F.form([(-.3, .5), (-.32, -.1), (0, -.42), (.32, -.1), (.3, .5)], 1, .03, farbe=0.)


# ---------------------------------------------------------------- Juni: Pfingstrose
def pfingstrose(b, x, y, r, dreh=0., rng=None, platt=.92):
    """dicke, runde Blüte: breite Blätter mit welligem Rand, die Schalen ineinander"""
    rng = rng or np.random.default_rng(int(x + y))
    F = Figur(b, x, y, r, dreh)
    F.kreis(0, 0, .8, 1, 0, platt)
    for ring, (n, k, hoch) in enumerate(((6, 1.0, 0), (6, .86, -.03), (5, .7, -.07), (5, .54, -.1), (4, .38, -.13))):
        v = 30 * ring + rng.uniform(-8, 8)
        for i in sorted(range(n), key=lambda i: math.sin(math.radians(v + 360 * i / n))):
            w, k1 = v + 360 * i / n, k * rng.uniform(.95, 1.04)
            t = np.linspace(-1, 1, 44)
            halb = 236 / n
            form = (1 - np.abs(t) ** 3.2) ** .5
            welle = .022 * np.sin(t * 8.5 + rng.uniform(0, 6)) + .016 * np.sin(t * 15 + rng.uniform(0, 6)) - .07 * np.exp(-((t - rng.uniform(-.25, .25)) / .1) ** 2)
            rr = k1 * (.42 + .58 * form) * (1 + welle * form)
            ww = np.radians(w + t * halb * (.62 + .38 * form))
            q = np.concatenate([np.stack([np.cos(ww) * rr, np.sin(ww) * rr * platt + hoch], 1), [(0, hoch)]])
            a = pol(k1, w)
            F.eck(q, F.verlauf((0, hoch), (a[0], a[1] * platt + hoch), 1.15, -.5), .034 if ring < 3 else .028, FEIN if ring > 2 else PUNKTE)
            for u in np.linspace(-.62, .62, 6):  # feine Falten vom Rand nach innen
                z = math.radians(w + u * halb)
                r0, r1 = k1 * (.93 - .08 * abs(u)), k1 * rng.uniform(.6, .76)
                F.zug([(math.cos(z) * r0, math.sin(z) * r0 * platt + hoch), (math.cos(z) * r1, math.sin(z) * r1 * platt + hoch)], [.004, .015, .004], 1, False)
    F.kreis(0, -.13, .17, 1, 0, .8)
    for i in range(15):
        e = pol(.045 + .125 * (i % 3) / 2, i * 137.5)
        F.kreis(e[0], e[1] * .8 - .13, .034, 0, .014)


def pfingstblatt(b, x, y, l, dreh=0.):
    """dreiteiliges Blatt, schwarz mit weißen Adern"""
    F = Figur(b, x, y, l, dreh)
    for w, k in ((-46, .74), (46, .74), (0, 1.)):
        p = [(0, 0), (.16, -.2), (.3, -.5), (.23, -.62), (.2, -.76), (0, -1.05), (-.2, -.76), (-.23, -.62), (-.3, -.5), (-.16, -.2)]
        F.form(leg(p, 0, 0, k, w), 1, .024, farbe=0.)
        L = lambda q: leg(q, 0, 0, k, w)
        F.zug(L([(0, -.08), (0, -.92)]), [.03, .008], 0., False)
        for t in (.28, .46, .64):
            for s in (-1, 1):
                F.zug(L([(0, -t), (s * .13, -t - .12), (s * .2 * (1.2 - t * .5), -t - .16)]), [.016, .012, .004], 0.)


# ---------------------------------------------------------------- Juli: Buschklee
def kleezweig(b, p, rng, g=40, blueten=.55, dick=(10, 3), ton=1.):
    """überhängender Zweig: dreizählige Blättchen, zur Spitze hin kleine Blüten"""
    q = spline(p, 24)
    b.strich(q, np.array(dick) + 7, 0.)
    b.strich(q, dick)
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    n = int(l[-1] / (g * 1.55))
    for i in range(1, n + 1):
        t = i / n
        j = min(len(q) - 2, int(np.searchsorted(l, l[-1] * t)))
        d = q[j + 1] - q[j]
        w = math.degrees(math.atan2(d[1], d[0]))
        s = 1 if i % 2 else -1
        k = g * (1.12 - .45 * t)
        if t < blueten or i % 3 == 0:
            F = Figur(b, *q[j], k, w + s * 62 + 90)
            F.zug([(0, 0), (0, -.55)], [.09, .06], 1, False)
            for dw in (-68, 68, 0):
                L = lambda r: leg(r, 0, -.5, 1, dw)
                F.form(L([(0, .02), (-.36, -.34), (-.38, -.8), (0, -1.16), (.38, -.8), (.36, -.34)]), ton, .05, farbe=0. if ton > .8 else 1.)
                F.zug(L([(0, -.14), (0, -.98)]), [.05, .02], 0. if ton > .8 else 1., False)
        else:
            for v in (0, 1):
                e = q[j] + np.array(pol(k * (.5 + v * .62), w + s * (50 + v * 14)))
                b.strich([q[j], e], [3, 2])
                F = Figur(b, *e, k * .56, w + s * 60 + 90)
                F.form([(0, .3), (-.55, .1), (-.62, -.55), (-.1, -.78), (0, -.55), (.1, -.78), (.62, -.55), (.55, .1)], 0, .12)
                F.form([(0, .62), (-.34, .3), (-.2, -.12), (.2, -.12), (.34, .3)], .62, .1)


# ---------------------------------------------------------------- August: Chinaschilf
def huegel(b, hoch, rng, neig=0., gras=True, unten=1600):
    """schwarze Kuppe mit weißen Halmen"""
    x = np.linspace(-20, 996, 80)
    y = hoch + 150 * ((x - 488 - neig) / 560) ** 2
    b.flaeche(np.concatenate([np.stack([x, y], 1), [(996, unten + 9), (-20, unten + 9)]]), 1)
    if gras:
        for _ in range(34):  # Büschel am Rand der Kuppe stehen ab
            x = rng.uniform(20, 956)
            y0 = hoch + 150 * ((x - 488 - neig) / 560) ** 2
            for _ in range(rng.integers(2, 5)):
                b.strich([(x, y0 + 12), (x + rng.uniform(4, 18), y0 - 22), (x + rng.uniform(22, 62), y0 - rng.uniform(30, 64))], [9, 6, 1])
        for _ in range(15):
            x, y = rng.uniform(-60, 900), rng.uniform(hoch + 110, unten)
            if y < hoch + 90 + 150 * ((x - 488 - neig) / 560) ** 2:
                continue
            for _ in range(rng.integers(4, 7)):
                l, h = rng.uniform(110, 300), rng.uniform(40, 130)
                b.strich(spline([(x, y), (x + l * .4, y - h * .8), (x + l, y - h + l * .16)], 9), [5, 4, 1], 0.)


def schilf(b, x, y, l, bieg, rng, farbe=0., g=1.):
    """Halm mit Wedel, im Wind gebeugt; farbe 0: weiß vor Schwarz"""
    p = spline([(x, y), (x + bieg * .1, y - l * .55), (x + bieg * .5, y - l * .92), (x + bieg, y - l)], 16)
    b.strich(p, [9 * g + 7, 4 * g + 7], 1 - farbe)
    b.strich(p, [9 * g, 6 * g, 4 * g], farbe)
    s = 1 if bieg > 0 else -1
    for i in range(30):
        q = p[int(len(p) * (.62 + .37 * i / 30)) - 1]
        k = (1 - .45 * i / 30) * g
        for v in (-1, 1):
            u = (q[0] + s * rng.uniform(60, 120) * k, q[1] + (rng.uniform(26, 90) if v > 0 else -rng.uniform(-6, 34)) * k)
            m = ((q[0] + u[0]) / 2, (q[1] + u[1]) / 2 - 16 * k)
            b.strich(spline([q, m, u], 6), [6.5 * g, 5 * g, 1.4], farbe)


# ---------------------------------------------------------------- September: Chrysantheme
def chrysantheme(b, x, y, r, dreh=0., rng=None, ringe=4, ton=0., platt=1., spitz=False):
    """viele schmale Zungen in Ringen, dazwischen Schwarz; spitz: die wilde Sorte mit spitzen Blättern"""
    F = Figur(b, x, y, r, dreh)
    F.kreis(0, 0, .8, 1, 0, platt)
    for ring in range(ringe):
        k = (1, .8, .6, .41, .25)[ring]
        n = (24, 22, 17, 12, 8)[ring]
        innen = max(0, k - .52)
        for i in range(n):
            w = 360 * i / n + ring * 7.5
            br = math.pi * k / n * (.86 if ring else .9)
            zunge = [(-br * .4, -innen), (-br * .82, -k * .6), (-br, -k * .86), (-br * .66, -k * .985), (0, -k * (1.1 if spitz else 1.02)), (br * .66, -k * .985), (br, -k * .86), (br * .82, -k * .6), (br * .4, -innen)]
            if spitz:
                zunge = [(-br * .4, -innen), (-br * .95, -k * .7), (0, -k * 1.08), (br * .95, -k * .7), (br * .4, -innen)]
            q = leg(zunge, 0, 0, 1, w) * [1, platt]
            a, c = leg([(0, -innen), (0, -k)], 0, 0, 1, w) * [1, platt]
            F.form(q, F.verlauf(tuple(a), tuple(c), 1.0 + ton, -.4 + ton), .026, FEIN if ring > 1 else PUNKTE)
            F.zug(leg([(0, -k + (k - innen) * .5), (0, -k * .9)], 0, 0, 1, w) * [1, platt], [.004, .018, .004], 1, False)
    F.kreis(0, 0, .11, .3, .03, platt, FEIN)


def chrysanthemenblatt(b, x, y, l, dreh=0.):
    """tief gebuchtetes Blatt"""
    F = Figur(b, x, y, l, dreh)
    halb = [(.05, 0), (.1, -.14), (.36, -.12), (.42, -.26), (.3, -.36), (.5, -.44), (.54, -.62), (.32, -.66), (.36, -.84), (.2, -.98), (0, -1.06)]
    F.form(halb + [(-x, y) for x, y in halb[-2::-1]], 1, .024, farbe=0.)
    F.zug([(0, .0), (0, -.9)], [.04, .01], 0., False)
    for s in (-1, 1):
        for a, c in (((0, -.18), (.3, -.24)), ((0, -.4), (.42, -.54)), ((0, -.64), (.24, -.84))):
            F.zug([a, (s * c[0] * .5, (a[1] + c[1]) / 2 - .01), (s * c[0], c[1])], [.026, .018, .005], 0.)


# ---------------------------------------------------------------- Oktober: Ahorn
def ahornblatt(b, x, y, r, dreh=0., art="s", stiel=True, schmal=1., rand=.036):
    """Fächerahorn mit sieben Fingern; art: s schwarz, w weiß, sonst Deckung des Rasters"""
    F = Figur(b, x, y, r, dreh)
    p = []
    finger = [(-128, .52), (-84, .82), (-42, .98), (0, 1.1), (42, .98), (84, .82), (128, .52)]
    for i, (w, l) in enumerate(finger):
        L = lambda u, v: leg([(u, v)], 0, 0, 1, w)[0]
        for u, v in ((-.075, -.3), (-.15, -.5), (-.11, -.56), (-.12, -.7), (-.07, -.76)):
            p.append(L(u * (.7 + .3 * l), v * l))
        p.append(L(0, -l))
        for u, v in ((.07, -.76), (.12, -.7), (.11, -.56), (.15, -.5), (.075, -.3)):
            p.append(L(u * (.7 + .3 * l), v * l))
        if i < 6:
            p.append(pol(.22, (w + finger[i + 1][0]) / 2 - 90))
    p = np.array(p) * [schmal, 1]
    if stiel:
        F.zug([(0, 0), (.04 * schmal, .4), (-.06 * schmal, .74)], [.05, .036, .05])
    ton = {"s": 1., "w": 0.}.get(art, art)
    F.eck(p, ton, rand, farbe=0. if art == "s" else 1.)
    for w, l in finger:
        e = np.array(pol(l * .8, w - 90)) * [schmal, 1]
        F.zug([(0, 0), e], [.03, .008], 0. if art == "s" else 1., False)


# ---------------------------------------------------------------- November: Weide
def weidenrute(b, x, y, l, bieg, rng, g=30, farbe=1., saum=0.):
    """hängende Rute mit schmalen Blättern, vom Wind zur Seite gezogen"""
    p = spline([(x, y), (x + bieg * .12, y + l * .4), (x + bieg * .5, y + l * .78), (x + bieg, y + l)], 20)
    b.strich(p, [6, 4, 2], farbe)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = int(s[-1] / (g * 1.0))
    for i in range(1, n + 1):
        j = min(len(p) - 2, int(np.searchsorted(s, s[-1] * i / n)))
        d = p[j + 1] - p[j]
        w = math.degrees(math.atan2(d[1], d[0])) - 90
        v = 1 if i % 2 else -1
        k = g * 2.5 * (1.05 - .4 * i / n)
        q = spline(leg([(0, 0), (.1, .4), (.03, 1.0), (-.08, .45)], *p[j], k, w - v * rng.uniform(22, 36)), 6, True)
        if saum:
            b.umriss(q, saum * 2, 1 - farbe)
        b.flaeche(q, farbe)


# ---------------------------------------------------------------- Dezember: Paulownie
def kiriblatt(b, x, y, r, dreh=0., spiegel=False, rand=.024):
    """großes, herzförmiges Blatt mit drei Spitzen, schwarz mit weißen Adern"""
    F = Figur(b, x, y, r, dreh, spiegel)
    halb = [(0, -.34), (.3, -.52), (.62, -.44), (.86, -.2), (1.04, .02), (.8, .2), (.62, .42), (.36, .78), (0, 1.1)]
    F.form(halb + [(-u, v) for u, v in halb[-2:0:-1]], 1, rand, farbe=0.)
    adern = [((0, -.3), (0, .96)), ((0, -.28), (.86, .0)), ((0, -.28), (-.86, .0)), ((0, -.28), (.5, .44)), ((0, -.28), (-.5, .44)), ((0, -.28), (.44, -.42)), ((0, -.28), (-.44, -.42))]
    for a, c in adern:
        F.zug([a, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2 - abs(c[0]) * .06), c], [.036, .024, .006], 0.)
        d = np.array(c) - a
        for t in (.4, .62, .8):
            for s in (-1, 1):
                m = np.array(a) + d * t
                e = m + leg([d / math.hypot(*d) * .2 * (1.1 - t * .6)], 0, 0, 1, s * 42)[0]
                F.zug([m, e], [.014, .004], 0., False)


def kiribluete(b, x, y, l, g=40, reihen=5, dreh=0.):
    """aufrechte Rispe aus Glocken"""
    F = Figur(b, x, y, 1, dreh)
    F.zug([(0, 0), (0, -l)], [9, 5], 1, False)
    for i in range(reihen):
        t = i / reihen
        k, yy = g * (1.1 - .55 * t), -l * (.1 + .86 * t)
        for s in (-1, 1):
            w = s * (64 - 26 * t)
            L = lambda q: leg(q, s * 4, yy, k, w)
            if i < reihen - 2:  # offene Glocke
                F.form(L([(0, .0), (-.26, -.5), (-.4, -1.1), (-.72, -1.46), (-.34, -1.5), (0, -1.68), (.34, -1.5), (.72, -1.46), (.4, -1.1), (.26, -.5)]), Verlauf(F.punkt(*L([(0, -.3)])[0]), F.punkt(*L([(0, -1.6)])[0]), .75, -.1), 4.5)
                F.form(L([(-.36, -1.3), (0, -1.14), (.36, -1.3), (0, -1.44)]), 1)
                F.form(L([(0, .1), (-.3, -.14), (-.2, -.5), (0, -.34), (.2, -.5), (.3, -.14)]), 1)
            else:
                F.form(L([(0, 0), (-.34, -.4), (-.26, -.86), (0, -1.05), (.26, -.86), (.34, -.4)]), .5, 4, FEIN)
    F.form(leg([(0, .2), (-.3, -.3), (0, -.9), (.3, -.3)], 0, -l, g * .7), .5, 4, FEIN)
