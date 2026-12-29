"""Pflanzen, Tiere und Dinge für die Kartendesigns aus echten Stoffen: Stickerei, Buntglas, Porzellan und Panorama.

Eigene Zeichnungen, nicht nach den klassischen Karten. Alles besteht aus Teilen in der Reihenfolge, in der sie übereinanderliegen:
art sagt, was es ist (daraus macht jedes Design seine Farbe), p sind die Punkte, ri die Wuchsrichtung in Grad (0 nach rechts,
90 nach unten), der ein Faden, ein Pinsel oder eine Maserung folgt. Mit breite ist es eine Linie, sonst eine Fläche.
Wie ein Teil aussieht, entscheidet allein das Design; hier stehen nur Formen. Maße in Bildpunkten der Karte, 976 × 1600.
Damit sich die Designs unterscheiden, gibt es viele Blüten in mehreren Formen: stil(pflaume="gefuellt", …) am Anfang eines Skripts wählt sie aus (s. STIL).
Andere Haltungen der Tiere stehen in haltungen.py.

    python tools/kartendesigns/natur.py ORDNER   zeichnet alle Formen zur Ansicht
"""
import math
from collections import namedtuple
import numpy as np

W, H = 976, 1600
Teil = namedtuple("Teil", "art p ri breite", defaults=(0, None))


# ---------------------------------------------------------------- Kurven
def spline(p, n=16, zu=False):
    p = np.array(p, float)
    m = len(p)
    idx = (lambda i: p[i % m]) if zu else (lambda i: p[min(max(i, 0), m - 1)])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(m if zu else m - 1):
        a, b, c, d = idx(i - 1), idx(i), idx(i + 1), idx(i + 2)
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not zu:
        out.append(p[-1:])
    return np.concatenate(out)


def senkrecht(c):
    t = np.gradient(c, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return np.stack([-t[:, 1], t[:, 0]], 1)


def rohr(p, w, n=16, rund=False):
    """Band entlang einer Kurve; w: Breiten an den Stützpunkten; rund: mit runden Enden"""
    c = spline(p, n)
    k = np.interp(np.linspace(0, len(p) - 1, len(c)), np.linspace(0, len(p) - 1, len(w)), w)
    s = senkrecht(c)
    q = s * k[:, None] / 2
    if not rund:
        return np.concatenate([c + q, (c - q)[::-1]])
    a = np.linspace(0, math.pi, 9)[1:-1, None]
    vor = lambda i: np.array([-s[i][1], s[i][0]]) * -1  # Richtung der Kurve
    ende = c[-1] + (s[-1] * np.cos(a) + vor(-1) * np.sin(a)) * k[-1] / 2
    anfang = c[0] + (-s[0] * np.cos(a) - vor(0) * np.sin(a)) * k[0] / 2
    return np.concatenate([c + q, ende, (c - q)[::-1], anfang])


def drehe(p, w, um=(0, 0)):
    a = math.radians(w)
    return (np.asarray(p, float) - um) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + um


def feder(x, y, w, l, b, bieg=0, spitz=.62, n=22):
    """Schlankes Blatt oder Feder ab (x, y) in Richtung w"""
    t = np.linspace(0, 1, n)
    m = np.stack([l * t, bieg * l * t * t], 1)
    k = b / 2 * np.sin(np.pi * t ** spitz) ** .75
    q = senkrecht(m) * k[:, None]
    return drehe(np.concatenate([m + q, (m - q)[::-1]]), w) + [x, y]


def rund(x, y, w, l, b, kerbe=0, grund=.10):
    """Blütenblatt ab (x, y): am Grund schmal, vorn rund, auf Wunsch eingekerbt"""
    s = [(0, -grund / 2), (.30, -.34), (.66, -.50), (.93, -.30), (1 - kerbe * .15 if kerbe else 1.0, -.10 if kerbe else 0)]
    p = s + ([(1 - kerbe, 0)] if kerbe else []) + [(u, -v) for u, v in reversed(s[:-1] if not kerbe else s)]
    return drehe(spline(np.array(p) * [l, b], 7, True), w) + [x, y]


def kreis(x, y, r, n=40, flach=1.0, w=0):
    a = np.linspace(0, math.tau, n, endpoint=False)
    return drehe(np.stack([r * np.cos(a), r * flach * np.sin(a)], 1), w) + [x, y]


def setze(teile, x=0, y=0, k=1.0, dreh=0, spiegel=False, um=(0, 0)):
    """Verschiebt, vergrößert, dreht und spiegelt eine Gruppe von Teilen"""
    out = []
    for t in teile:
        p = np.asarray(t.p, float) - um
        ri = t.ri
        if spiegel:
            p = p * [-1, 1]
            ri = 180 - ri
        out.append(Teil(t.art, drehe(p * k, dreh) + [x, y], ri + dreh, t.breite and t.breite * k))
    return out


def schief(teile, m, um=(0, 0)):
    """Verzerrt eine Gruppe mit der Matrix m, etwa eine Blüte schräg von der Seite"""
    m = np.asarray(m, float)
    out = []
    for t in teile:
        r = m @ [math.cos(math.radians(t.ri)), math.sin(math.radians(t.ri))]
        out.append(Teil(t.art, (np.asarray(t.p, float) - um) @ m.T + um, math.degrees(math.atan2(r[1], r[0])), t.breite))
    return out


def neig(w, f):
    """Matrix: um f flacher in Richtung w, so sieht man eine Blüte von der Seite"""
    a = math.radians(w)
    u = np.array([math.cos(a), math.sin(a)])
    return np.eye(2) - (1 - f) * np.outer(u, u)


# ---------------------------------------------------------------- Pflanzen
STIL = {  # gewählte Form je Pflanze und was es sonst noch gibt
    "pflaume": "rund",  # gefuellt: zwei Kränze · korin: fünf Scheiben mit wenigen Staubfäden, nach Ogata Kōrin
    "kirsche": "kerbe",  # gefuellt: drei Kränze · schmal: schlanke, tief gekerbte Blätter
    "rose": "rosette",  # schale: von der Seite, die vorderen Blätter bilden einen Kelch
    "kiku": "loeffel",  # strahl: zwei Kränze schmaler Blätter um eine große Mitte · ball: dichte, eingerollte Kugel · spinne: lange, geschwungene Fäden · korin: runde Scheiben mit Wellenrand
    "iris": "breit",  # schmal: die schlankere Sumpf-Schwertlilie mit hohen Domblättern
    "ahorn": "zahn",  # glatt: fünf breite Lappen ohne Zähne · fein: neun schmale, tief geschlitzte Lappen
}


def stil(**k):
    assert set(k) <= set(STIL)
    STIL.update(k)


def polster(x, y, b, h, n=11, bogen=5):
    """Kiefernpolster: oben bucklig wie eine Wolke, unten flach, darin die Nadeln als Strahlen"""
    p = []
    for u in np.linspace(0, 1, 16 * bogen):
        a = math.pi * (1 + u)
        z = .86 + .20 * abs(math.sin(bogen * math.pi * u)) ** .6
        p.append((x + b * z * math.cos(a), y + h * .25 + h * 1.15 * z * math.sin(a)))
    p += [(x + b * .80, y + h * .42), (x + b * .4, y + h * .36), (x, y + h * .44), (x - b * .4, y + h * .36), (x - b * .80, y + h * .42)]
    out = [Teil("kiefer", np.array(p), -90)]
    for w in np.linspace(-162, -18, n):
        c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
        out.append(Teil("nadel", np.array([(x + b * .12 * c, y + h * .30 + h * .1 * s), (x + b * .62 * c, y + h * .30 + h * 1.0 * s)]), w, 2.4))
    return out


def pflaumenbluete(x, y, r, dreh=0, sicht=None):
    w0 = math.radians(dreh - 90)
    if STIL["pflaume"] == "korin":
        out = [Teil("pflaume", kreis(x + r * .54 * math.cos(w0 + i * math.tau / 5), y + r * .54 * math.sin(w0 + i * math.tau / 5), r * .45, 26), dreh + i * 72 - 90) for i in (1, 3, 0, 2, 4)]
        for i in range(5):
            a = w0 + (i + .5) * math.tau / 5
            e = np.array([x + r * .40 * math.cos(a), y + r * .40 * math.sin(a)])
            out += [Teil("faden", np.array([(x, y), e]), math.degrees(a), max(r * .05, 2.2)), Teil("staub", kreis(*e, r * .085, 14), 0)]
        out.append(Teil("kern", kreis(x, y, r * .15, 20), 0))
        return schief(out, sicht, (x, y)) if sicht is not None else out
    if STIL["pflaume"] == "gefuellt":
        out = [Teil("pflaume", rund(x, y, w, r * l, r * b, grund=.3), w) for l, b, d in ((1, .98, 0), (.70, .72, 36)) for w in (dreh + d + i * 72 - 90 for i in (1, 3, 0, 2, 4))]
        for i in range(10):
            w = dreh + i * 36
            e = np.array([x + r * .36 * math.cos(math.radians(w)), y + r * .36 * math.sin(math.radians(w))])
            out += [Teil("faden", np.array([(x, y), e]), w, max(r * .022, 1.6)), Teil("staub", kreis(*e, r * .050, 12), w)]
        out.append(Teil("kern", kreis(x, y, r * .12, 20), 0))
        return schief(out, sicht, (x, y)) if sicht is not None else out
    out = [Teil("pflaume", rund(x, y, dreh + i * 72 - 90, r, r * 1.08, grund=.3), dreh + i * 72 - 90) for i in (1, 3, 0, 2, 4)]
    for i in range(15):
        w = dreh + i * 24 + 6
        l = r * (.52 if i % 2 else .62)
        e = np.array([x + l * math.cos(math.radians(w)), y + l * math.sin(math.radians(w))])
        out.append(Teil("faden", np.array([(x, y), e]), w, max(r * .022, 1.6)))
        out.append(Teil("staub", kreis(*e, r * .050, 12), w))
    out.append(Teil("kern", kreis(x, y, r * .13, 20), 0))
    return schief(out, sicht, (x, y)) if sicht is not None else out


def knospe(x, y, r, w, art="pflaume"):
    """Runde Knospe mit Kelch; w: wohin sie zeigt"""
    c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    out = [Teil(art, kreis(x + r * .25 * c, y + r * .25 * s, r, 26), w)]
    for d in (-52, 52, 0):
        out.append(Teil("kelch", feder(x - r * .82 * c, y - r * .82 * s, w + d, r * 1.05, r * .72), w + d))
    return out


def kirschbluete(x, y, r, dreh=0, sicht=None):
    kraenze = {"kerbe": ((1, .98, .17, 0),), "schmal": ((1, .72, .25, 0),), "gefuellt": ((1, .92, .16, 0), (.76, .78, .15, 36), (.53, .60, .14, 4))}[STIL["kirsche"]]
    out = [Teil("kirsche", rund(x, y, w, r * l, r * b, k, .12), w) for l, b, k, d in kraenze for w in (dreh + d + i * 72 - 90 for i in (1, 3, 0, 2, 4))]
    if STIL["kirsche"] == "gefuellt":
        for i in range(8):
            w = dreh + i * 45
            e = np.array([x + r * .22 * math.cos(math.radians(w)), y + r * .22 * math.sin(math.radians(w))])
            out += [Teil("faden", np.array([(x, y), e]), w, max(r * .02, 1.5)), Teil("staub", kreis(*e, r * .040, 12), w)]
        out.append(Teil("kern", kreis(x, y, r * .085, 16), 0))
        return schief(out, sicht, (x, y)) if sicht is not None else out
    out.append(Teil("herz", stern(x, y, r * .34, r * .13, 5, dreh - 90), 0))
    for i in range(10):
        w = dreh + i * 36 + 18 - 90
        l = r * (.44 if i % 2 else .34)
        e = np.array([x + l * math.cos(math.radians(w)), y + l * math.sin(math.radians(w))])
        out.append(Teil("faden", np.array([(x, y), e]), w, max(r * .02, 1.5)))
        out.append(Teil("staub", kreis(*e, r * .042, 12), w))
    out.append(Teil("kern", kreis(x, y, r * .075, 16), 0))
    return schief(out, sicht, (x, y)) if sicht is not None else out


def stern(x, y, r, r2, n, w=0):
    a = np.radians(w + np.arange(2 * n) * 180 / n)
    k = np.where(np.arange(2 * n) % 2, r2, r)
    return np.stack([x + k * np.cos(a), y + k * np.sin(a)], 1)


def laub(x, y, w, l, b, art="blatt", bieg=.08, adern=4):
    """Einfaches Blatt mit Mittelrippe und Adern"""
    p = feder(x, y, w, l, b, bieg, .72)
    out = [Teil(art, p, w)]
    t = np.linspace(0, .9, 9)
    m = np.stack([l * t, bieg * l * t * t], 1)
    out.append(Teil("rippe", drehe(m, w) + [x, y], w, max(l * .018, 1.8)))
    for i in range(adern):
        u = .16 + .50 * i / max(adern - 1, 1)
        g = b / 2 * math.sin(math.pi * (u + .16) ** .72) ** .75
        for s in (-1, 1):
            q = np.array([(l * u, bieg * l * u * u), (l * (u + .16), bieg * l * u * u + s * g * .74)])
            out.append(Teil("ader", drehe(q, w) + [x, y], w + s * 40, max(l * .012, 1.4)))
    return out


def ast(p, w, art="ast"):
    c = np.array(p, float)
    d = c[-1] - c[0]
    return [Teil(art, rohr(p, w), math.degrees(math.atan2(d[1], d[0])))]


def zweig_zu(q, aeste, b0, b1, bogen=.12, weit=9999):
    """Kleiner Zweig vom nächsten Ast zum Punkt q; aeste: [(Stützpunkte, Breiten)]. None, wenn q schon am Ast sitzt oder weiter als weit weg ist"""
    q = np.asarray(q, float)
    best = None
    for p, w in aeste:
        c = spline(p, 12)
        k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w)
        # Zweige wachsen zur Spitze hin: lieber ein Stück weiter unten ansetzen als im rechten Winkel
        d = np.hypot(*(c - q).T)
        i = int(np.argmin(d))
        if best is None or d[i] < best[0]:
            j = max(0, i - int(d[i] / 26))
            best = (d[i], c[j], k[j])
    if best is None or best[0] < best[2] * .5 or best[0] > weit:
        return None
    a = best[1]
    v = q - a
    m = (a + q) / 2 + np.array([-v[1], v[0]]) * bogen * (1 if v[0] * v[1] < 0 else -1)
    return [tuple(a), tuple(m), tuple(q)], [min(b0, best[2] * .8), (b0 + b1) / 2.2, b1]


def glyzinie(x, y, l, r=30, neigung=0, n=None):
    """Blütentraube, die von (x, y) hängt: oben offen, unten Knospen"""
    n = n or int(l / (r * .92))
    out = [Teil("stiel", np.array([(x + neigung * l * u * u, y + l * u) for u in np.linspace(0, 1, 14)]), 90, max(r * .13, 2.5))]
    for i in reversed(range(n)):
        u = (i + .5) / n
        g = r * (1.12 - .82 * u ** 1.25) * (.72 + .28 * min(1, u / .14))
        cx, cy = x + neigung * l * u * u, y + l * u
        for s in ((-1, 1) if i % 2 else (1, -1)):
            f = g * (1.45 - .55 * u)
            px, py = cx + s * f * .82, cy + g * .18
            if u > .80:
                out.append(Teil("glyzinie", feder(cx, cy - g * .2, 90 - s * 48, g * 1.7, g * .95), 90 - s * 48))
                continue
            out.append(Teil("glyzinie", kreis(px, py, g * .78, 22, .86, s * -24), 90 - s * 50))  # Fahne
            out.append(Teil("glyzinie2", feder(px - s * g * .48, py - g * .10, 90 - s * 34, g * 1.25, g * .74, s * -.12), 90 - s * 34))  # Schiffchen
        if u <= .80 and i % 2 == 0:
            out.append(Teil("glyzinie2", kreis(cx, cy + g * .1, g * .50, 18), 90))
    return out


def fieder(x, y, w, l, paare=5, b=.36, bieg=.18, art="blatt"):
    """Gefiedertes Blatt: Stiel mit Blättchen zu beiden Seiten"""
    t = np.linspace(0, 1, 16)
    m = np.stack([l * t, bieg * l * t * t], 1)
    out = [Teil("stiel", drehe(m, w) + [x, y], w, max(l * .016, 2))]
    for i in range(paare):
        u = .16 + .72 * i / max(paare - 1, 1)
        q = drehe(np.array([[l * u, bieg * l * u * u]]), w)[0] + [x, y]
        ww = w + math.degrees(math.atan(2 * bieg * u))
        g = l * b * (1 - .30 * abs(u - .45) * 2)
        for s in (-1, 1):
            out.append(Teil(art, feder(*q, ww + s * 56, g, g * .40, s * -.10), ww + s * 56))
    q = drehe(np.array([[l, bieg * l]]), w)[0] + [x, y]
    ww = w + math.degrees(math.atan(2 * bieg))
    out.append(Teil(art, feder(*q, ww, l * b * .95, l * b * .38), ww))
    return out


def irisbluete(x, y, r, dreh=0, k=1.0):
    """Schwertlilie von vorn: drei Hängeblätter mit gelbem Mal, drei aufrechte Domblätter"""
    def bl(p, art, ri):
        return Teil(art, spline(np.array(p) * r, 8, True), ri)
    q = lambda p: [(-a, b) for a, b in p]
    seit = [(0, -.10), (.34, -.34), (.74, -.36), (1.06, -.10), (1.16, .32), (.98, .66), (.74, .60), (.55, .30), (.22, .08)]
    mitte = [(-.09, -.06), (-.32, .24), (-.48, .62), (-.28, .98), (0, 1.10), (.28, .98), (.48, .62), (.32, .24), (.09, -.06)]
    dom = [(-.07, .02), (-.25, -.46), (-.21, -.94), (0, -1.18), (.21, -.94), (.25, -.46), (.07, .02)]
    if STIL["iris"] == "schmal":
        seit = [(0, -.08), (.24, -.30), (.52, -.34), (.80, -.10), (.96, .40), (.90, .92), (.70, .94), (.56, .46), (.20, .08)]
        mitte = [(-.07, -.06), (-.20, .26), (-.36, .72), (-.24, 1.18), (0, 1.32), (.24, 1.18), (.36, .72), (.20, .26), (.07, -.06)]
        dom = [(-.06, .02), (-.17, -.50), (-.19, -1.05), (0, -1.42), (.19, -1.05), (.17, -.50), (.06, .02)]
        out = [Teil("dom", drehe(spline(np.array(dom) * r * [1, .94], 8, True), s * 24), -90 + s * 24) for s in (-1, 1)]
        out += [bl(dom, "dom", -90), bl(q(seit), "iris", 130), bl(seit, "iris", 50), bl(mitte, "iris", 90)]
        for s in (-1, 1):
            out.append(Teil("mal", spline(np.array([(s * .12, -.08), (s * .34, -.18), (s * .60, -.06), (s * .74, .36), (s * .60, .10), (s * .32, -.05)]) * r, 6, True), 90 - s * 40))
            out.append(Teil("irisader", spline(np.array([(s * .62, .02), (s * .80, .36), (s * .82, .74)]) * r, 6), 90 - s * 30, max(r * .016, 1.5)))
            out.append(Teil("irisader", spline(np.array([(s * .10, .52), (s * .19, .80), (s * .13, 1.08)]) * r, 6), 90, max(r * .016, 1.5)))
        out.append(Teil("mal", spline(np.array([(-.05, .0), (-.07, .34), (0, .78), (.07, .34), (.05, .0)]) * r, 6, True), 90))
        out.append(Teil("irisherz", spline(np.array([(-.13, -.02), (-.12, -.24), (0, -.32), (.12, -.24), (.13, -.02), (0, .07)]) * r, 6, True), 90))
        return setze(out, x, y, k, dreh)
    out = [Teil("dom", drehe(spline(np.array(dom) * r * [.86, .92], 8, True), s * 36), -90 + s * 36) for s in (-1, 1)]
    out.append(bl(dom, "dom", -90))
    out += [bl(q(seit), "iris", 160), bl(seit, "iris", 20), bl(mitte, "iris", 90)]
    for s in (-1, 1):
        for d, l in ((-.10, .52), (.02, .62), (.14, .50)):
            c = spline(np.array([(s * .44, -.14 + d * .6), (s * .74, -.10 + d), (s * (.82 + l * .32), .22 + d * 1.2)]) * r, 6)
            out.append(Teil("irisader", c, 90 - s * 60, max(r * .016, 1.5)))
        out.append(Teil("mal", spline(np.array([(s * .10, -.09), (s * .30, -.20), (s * .56, -.16), (s * .68, -.02), (s * .46, -.05), (s * .24, -.03)]) * r, 6, True), 90 - s * 80))
    for d in (-.22, -.08, .08, .22):
        out.append(Teil("irisader", spline(np.array([(d * .5, .34), (d * 1.05, .62), (d * 1.25, .88)]) * r, 6), 90, max(r * .016, 1.5)))
    out.append(Teil("mal", spline(np.array([(-.06, .0), (-.10, .24), (0, .50), (.10, .24), (.06, .0)]) * r, 6, True), 90))
    out.append(Teil("irisherz", spline(np.array([(-.16, -.02), (-.13, -.20), (0, -.27), (.13, -.20), (.16, -.02), (0, .07)]) * r, 6, True), 90))
    return setze(out, x, y, k, dreh)


def schwert(x, y, w, l, b, bieg=0, knick=None):
    """Schwertblatt, wächst von unten nach oben; knick: ab diesem Anteil hängt die Spitze über"""
    if knick:
        a = math.radians(w)
        u = np.array([math.cos(a), math.sin(a)])
        s = 1 if bieg >= 0 else -1
        p1 = np.array([x, y]) + u * l * knick
        r = l * (1 - knick)
        c = spline([p1 + [-s * b * .30, b * .25], p1 + [s * r * .22, -r * .10], p1 + [s * r * .55, r * .16], p1 + [s * r * .78, r * .62]], 10)
        k = b * np.interp(np.linspace(0, 1, len(c)), [0, .25, .7, 1], [.55, .95, .62, .02]) / 2
        q = senkrecht(c) * k[:, None]
        halm = rohr([(x, y), ((x + p1[0]) / 2 - s * b * .12, (y + p1[1]) / 2), p1], [b * .75, b, b * .92])
        return [Teil("schwert", halm, w), Teil("schwert2", np.concatenate([c + q, (c - q)[::-1]]), 40 if s > 0 else 140)]
    t = np.linspace(0, 1, 26)
    m = np.stack([l * t, bieg * l * t ** 2.2], 1)
    k = b / 2 * np.minimum(1, (1 - t) * 2.6) ** .8 * (.72 + .28 * np.minimum(1, t * 5))
    q = senkrecht(m) * k[:, None]
    return [Teil("schwert", drehe(np.concatenate([m + q, (m - q)[::-1]]), w) + [x, y], w + math.degrees(bieg))]


def pfingstrose(x, y, r, dreh=0, sicht=None, seed=1):
    """Gefüllte Blüte: vier Kränze gewellter Blätter, innen Staubgefäße"""
    g = np.random.default_rng(seed)
    out = []

    def blatt(w, l, b, art):
        """Breiter Fächer, der Rand in zwei bis drei weichen Wellen"""
        m, h, ph = 2 if b < 70 else 3, math.radians(b / 2), g.uniform(-.5, .5)
        p = [(.02, -.4)]
        p += [(.40, -.62), (.74, -.98)]
        for u in np.linspace(-1, 1, 6 * m + 1):
            p.append((1 - .15 * abs(u) ** 3 + .030 * math.cos(u * math.pi * m + ph), u))
        p += [(.74, .98), (.40, .62), (.02, .4)]
        q = np.array([(a * l * math.cos(u * h), a * l * math.sin(u * h)) for a, u in p])
        return Teil(art, drehe(spline(q, 5, True), w) + [x, y], w)

    if STIL["rose"] == "schale":
        def lege(px, py, w, l, b, art):
            t = blatt(w, l * r, b, art)
            out.append(Teil(art, t.p + [px * r, py * r], w))
        for w, l in ((-90, 1.0), (-128, .96), (-52, .96), (-166, .88), (-14, .88)):  # hinten
            lege(0, .16, dreh + w, l, 62, "rose1")
        for w, l in ((-108, .80), (-72, .80)):
            lege(0, .16, dreh + w, l, 60, "rose2")
        for i in range(9):
            w = math.radians(dreh - 90 + (i - 4) * 15)
            e = (x + r * (.40 + .05 * (i % 2)) * math.cos(w), y + r * .16 + r * (.40 + .05 * (i % 2)) * math.sin(w))
            out.append(Teil("staub", kreis(*e, r * .034, 12), 0))
        for w, l in ((158, .92), (22, .92), (122, .80), (58, .80), (90, .74)):  # unten hängend
            lege(0, .06, dreh + w, l, 58, "rose0")
        for px, py, w, l, b, a in ((-.02, .60, -128, .78, 60, "rose1"), (.02, .60, -52, .78, 60, "rose1"), (0, .64, -90, .70, 72, "rose2"), (0, .62, -100, .44, 64, "rose3")):  # der Kelch vorn
            lege(px, py, dreh + w, l, b, a)
        return schief(out, sicht, (x, y)) if sicht is not None else out
    herz = Teil("rose3", kreis(x, y, r * .2, 24), 0)
    for ring, (n, l, b) in enumerate(((7, 1.0, 70), (6, .79, 78), (5, .57, 90), (4, .36, 112))):
        reihe = list(range(0, n, 2)) + list(range(1, n, 2))
        for i in reihe:
            w = dreh + (i + ring * .5) * 360 / n + g.uniform(-5, 5)
            out.append(blatt(w, r * l * g.uniform(.95, 1.03), b, f"rose{ring}"))
    out.append(herz)
    for i in range(11):
        w = dreh + i * 360 / 11
        l = r * (.10 if i % 2 else .16)
        e = (x + l * math.cos(math.radians(w)), y + l * math.sin(math.radians(w)))
        out.append(Teil("staub", kreis(*e, r * .030, 12), w))
    out.append(Teil("kern", kreis(x, y, r * .060, 16), 0))
    return schief(out, sicht, (x, y)) if sicht is not None else out


def rosenlaub(x, y, w, l, bieg=.05):
    """Dreiteiliges Blatt der Pfingstrose, die Blättchen vorn gelappt"""
    def lappen(ww, k):
        p = [(0, -.02), (.22, -.17), (.46, -.27), (.68, -.30), (.62, -.17), (.80, -.12), (1.0, 0), (.80, .12), (.62, .17), (.68, .30), (.46, .27), (.22, .17), (0, .02)]
        q = drehe(spline(np.array(p) * l * k, 5, True), ww)
        a = [Teil("blatt", q + [x, y], ww), Teil("rippe", drehe(np.array([(0, 0), (.45, 0), (.90, 0)]) * l * k, ww) + [x, y], ww, max(l * .017, 2))]
        for s in (-1, 1):
            a.append(Teil("ader", drehe(np.array([(.30, 0), (.48, s * .12), (.61, s * .235)]) * l * k, ww) + [x, y], ww + s * 32, max(l * .012, 1.6)))
        return a
    return lappen(w - 52, .70) + lappen(w + 52, .70) + lappen(w, 1.0)


def klee(p, blaetter=9, r=19, blueten=.5, seite=1):
    """Buschklee: ein gebogener Zweig mit dreizähligen Blättern unten und kleinen Schmetterlingsblüten zur Spitze hin"""
    c = spline(p, 22)
    out = [Teil("stiel", c, 90, 4.2)]
    n = len(c)
    q = senkrecht(c)
    for i in range(blaetter):
        u = (i + .6) / blaetter
        j = min(int(u * n), n - 1)
        s = seite if i % 2 else -seite
        t = math.degrees(math.atan2(-q[j][0], q[j][1]))
        w = t + s * 58
        a, b = c[j]
        g = r * (1.25 - .45 * u)
        ex, ey = a + 1.5 * g * math.cos(math.radians(w)), b + 1.5 * g * math.sin(math.radians(w))
        out.append(Teil("stiel", np.array([(a, b), (ex, ey)]), w, 2.6))
        if u < 1 - blueten:
            for d, k in ((-68, .92), (68, .92), (0, 1.12)):
                out.append(Teil("kleeblatt", feder(ex, ey, w + d, g * 2.0 * k, g * 1.18 * k, 0, .80), w + d))
        else:
            for m in range(3):
                v = w - s * (m - 1) * 52
                fx, fy = ex + g * .95 * math.cos(math.radians(v)), ey + g * .95 * math.sin(math.radians(v))
                out += kleebluete(fx, fy, g * .86, v)
    a, b = c[-1]
    t = math.degrees(math.atan2(*(c[-1] - c[-6])[::-1]))
    for d in (-42, 42, 0):
        out += kleebluete(a + r * .7 * math.cos(math.radians(t + d)), b + r * .7 * math.sin(math.radians(t + d)), r * .62, t + d)
    return out


def kleebluete(x, y, r, w):
    return [Teil("klee", kreis(x, y, r * .82, 18, .84, w + 90), w), Teil("klee2", feder(x - r * .55 * math.cos(math.radians(w)), y - r * .55 * math.sin(math.radians(w)), w, r * 1.75, r * .84, .10), w)]


def susuki(x, y, h, neigung=.25, wedel=8, seite=1):
    """Chinaschilf: hoher Halm mit einem Wedel aus feinen Rispen, die zu einer Seite überhängen"""
    s = seite
    halm = spline([(x, y), (x + s * h * neigung * .15, y - h * .5), (x + s * h * neigung * .55, y - h * .86), (x + s * h * neigung, y - h)], 14)
    out = [Teil("halm", halm, -90, max(h * .008, 3))]
    n = len(halm)
    for i in range(wedel):
        u = i / max(wedel - 1, 1)
        a = halm[int(n * (.80 + .195 * u))]
        l = h * (.30 - .10 * u)
        w = -64 + 40 * u + (0 if i % 2 else 9)
        e = [(0, 0), (l * .45 * math.cos(math.radians(w)), l * .45 * math.sin(math.radians(w))), (l * .86 * math.cos(math.radians(w + 24)), l * .80 * math.sin(math.radians(w + 24)) + l * .07), (l * 1.06, l * (.12 + .32 * u))]
        out.append(Teil("wedel", rohr([(a[0] + s * p, a[1] + q) for p, q in e], [2, h * .017, h * .020, 1.5], 9), w if s > 0 else 180 - w))
    return out


def gras(x, y, w, l, b, bieg=.3):
    return [Teil("gras", schwert(x, y, w, l, b, bieg)[0].p, w)]


def chrysantheme(x, y, r, dreh=0, sicht=None):
    out = []
    art = STIL["kiku"]
    if art != "loeffel":
        lage = lambda n: list(range(0, n, 2)) + list(range(1, n, 2))
        if art == "strahl":
            for ring, (n, l, b) in enumerate(((16, 1.0, .25), (16, .70, .19))):
                out += [Teil(f"kiku{ring * 2}", rund(x, y, w, r * l, r * b, grund=.22), w) for w in (dreh + (i + ring * .5) * 360 / n for i in lage(n))]
            out.append(Teil("kern", kreis(x, y, r * .23, 30), 0))
            out += [Teil("staub", kreis(x + r * .15 * math.cos(i * math.tau / 9), y + r * .15 * math.sin(i * math.tau / 9), r * .030, 10), 0) for i in range(9)] + [Teil("staub", kreis(x, y, r * .05, 12), 0)]
        elif art == "ball":
            for ring, (n, l, b, v) in enumerate(((13, 1.0, .46, .0), (11, .82, .44, .06), (9, .63, .40, .10), (6, .45, .36, .10), (3, .28, .30, .06))):
                for i in range(n):
                    w = dreh + (i + ring * .5) * 360 / n
                    c = math.radians(w)
                    out.append(Teil(f"kiku{min(ring, 3)}", rund(x + r * v * math.cos(c), y + r * v * math.sin(c), w + 9, r * l - r * v, r * b, grund=.5), w))
        elif art == "spinne":
            for ring, (n, l, b, g) in enumerate(((15, 1.0, .13, .34), (13, .82, .13, .30), (10, .60, .13, .24), (7, .38, .13, .16))):
                out += [Teil(f"kiku{ring}", feder(x, y, w - 16, r * l, r * b, g, 1.15), w) for w in (dreh + (i + ring * .4) * 360 / n for i in lage(n))]
            out.append(Teil("kern", kreis(x, y, r * .10, 20), 0))
        else:  # korin
            for ring, (n, l) in enumerate(((18, 1.0), (14, .74), (10, .47))):
                a = np.linspace(0, math.tau, n * 12, endpoint=False)
                k = r * l * (.90 + .10 * np.abs(np.sin(a * n / 2)) ** .7)
                out.append(Teil(f"kiku{ring}", np.stack([x + k * np.cos(a + math.radians(dreh)), y + k * np.sin(a + math.radians(dreh))], 1), 0))
            out.append(Teil("kern", kreis(x, y, r * .17, 24), 0))
        return schief(out, sicht, (x, y)) if sicht is not None else out
    for ring, (n, l, b) in enumerate(((20, 1.0, .215), (17, .80, .20), (13, .59, .18), (9, .38, .16))):
        for i in list(range(0, n, 2)) + list(range(1, n, 2)):
            w = dreh + (i + ring * .5) * 360 / n
            out.append(Teil(f"kiku{ring}", rund(x + r * .08 * math.cos(math.radians(w)), y + r * .08 * math.sin(math.radians(w)), w, r * l * .92, r * b * 1.12, grund=.35), w))
    out.append(Teil("kern", kreis(x, y, r * .135, 26), 0))
    for i in range(7):
        a = math.radians(i * 60)
        z = 0 if i == 6 else r * .078
        out.append(Teil("staub", kreis(x + z * math.cos(a), y + z * math.sin(a), r * .030, 10), 0))
    return schief(out, sicht, (x, y)) if sicht is not None else out


def kikuprofil(x, y, r, w=-90):
    """Chrysantheme von der Seite: ein Fächer langer Blätter über dem Kelch"""
    out = []
    for ring, (n, l, sp) in enumerate(((9, 1.0, 78), (8, .84, 62), (6, .66, 42))):
        for i in sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2)):
            d = -sp + 2 * sp * i / (n - 1)
            out.append(Teil(f"kiku{ring}", rund(x, y, w + d, r * l * (1 - .10 * abs(d) / 90), r * .25, grund=.4), w + d))
    out.append(Teil("kelch", drehe(spline([(-.30, .02), (-.16, .20), (0, .26), (.16, .20), (.30, .02), (0, -.12)], 6, True) * r, w + 90) + [x, y], w))
    return out


def kikulaub(x, y, w, l):
    """Tief gelapptes Blatt der Chrysantheme"""
    p = [(0, -.03), (.16, -.10), (.18, -.26), (.32, -.33), (.42, -.22), (.52, -.36), (.68, -.34), (.72, -.18), (.88, -.15), (1.0, 0)]
    p = p + [(a, -b) for a, b in reversed(p[:-1])]
    out = [Teil("blatt", drehe(spline(np.array(p) * l, 6, True), w) + [x, y], w)]
    out.append(Teil("rippe", drehe(np.array([(0, 0), (.5, .01), (.90, 0)]) * l, w) + [x, y], w, max(l * .018, 2)))
    for u, e, f in ((.16, .30, .24), (.40, .60, .26), (.66, .82, .10)):
        for s in (-1, 1):
            out.append(Teil("ader", drehe(np.array([(u, 0), (e, s * f)]) * l, w) + [x, y], w + s * 42, max(l * .013, 1.6)))
    return out


def ahornblatt(x, y, r, dreh=-90, art="ahorn", stiel=True):
    """Fächerahorn: sieben spitze Lappen mit feinen Zähnen, dreh: wohin der mittlere zeigt"""
    lappen = ((-126, .46), (-83, .74), (-41, .94), (0, 1.0), (41, .94), (83, .74), (126, .46))
    if STIL["ahorn"] != "zahn":
        glatt = STIL["ahorn"] == "glatt"
        lappen = ((-104, .66), (-50, .92), (0, 1.0), (50, .92), (104, .66)) if glatt else ((-142, .38), (-106, .62), (-70, .82), (-34, .95), (0, 1.0), (34, .95), (70, .82), (106, .62), (142, .38))
        tief, dick = (.34, .150) if glatt else (.17, .078)
        p = [(-.10, -.02)]
        for i, (w, l) in enumerate(lappen):
            a = math.radians(w)
            q = lambda u, v: (l * u * math.cos(a) - v * math.sin(a), l * u * math.sin(a) + v * math.cos(a))
            p += [q(.42, -dick * .92), q(.60, -dick), q(.80, -dick * .60), q(.93, -dick * .18), q(1.0, 0), q(.93, dick * .18), q(.80, dick * .60), q(.60, dick), q(.42, dick * .92)]
            if i < len(lappen) - 1:
                v = math.radians((w + lappen[i + 1][0]) / 2)
                p.append((tief * math.cos(v), tief * math.sin(v)))
        p.append((-.10, .02))
        out = [Teil("stiel", drehe(spline([(0, 0), (-.30, .03), (-.62, .14)], 8) * r, dreh) + [x, y], dreh, max(r * .035, 2.5))] if stiel else []
        out.append(Teil(art, drehe(np.array(p) * r, dreh) + [x, y], dreh))
        for w, l in lappen:
            a = math.radians(w)
            out.append(Teil("rippe", drehe(np.array([(0, 0), (l * .84 * math.cos(a), l * .84 * math.sin(a))]) * r, dreh) + [x, y], dreh + w, max(r * .016, 1.5)))
        return out
    p = [(-.10, -.015)]
    for i, (w, l) in enumerate(lappen):
        def q(u, s):
            a = math.radians(w)
            return (l * u * math.cos(a) - s * math.sin(a), l * u * math.sin(a) + s * math.cos(a))
        b = .135 * (.70 + .30 * l)
        p += [q(.40, -b * .92), q(.63, -b), q(.60, -b * .70), q(.81, -b * .58), q(.785, -b * .36), q(1.0, 0), q(.785, b * .36), q(.81, b * .58), q(.60, b * .70), q(.63, b), q(.40, b * .92)]
        if i < 6:
            v = math.radians((w + lappen[i + 1][0]) / 2)
            p.append((.30 * math.cos(v), .30 * math.sin(v)))
    p.append((-.10, .015))
    out = []
    if stiel:
        out.append(Teil("stiel", drehe(spline([(0, 0), (-.30, .03), (-.62, .14)], 8) * r, dreh) + [x, y], dreh, max(r * .035, 2.5)))
    out.append(Teil(art, drehe(np.array(p) * r, dreh) + [x, y], dreh))
    for w, l in lappen:
        a = math.radians(w)
        out.append(Teil("rippe", drehe(np.array([(0, 0), (l * .84 * math.cos(a), l * .84 * math.sin(a))]) * r, dreh) + [x, y], dreh + w, max(r * .018, 1.6)))
    return out


def weide(x, y, l, neigung=.10, r=62, dicht=1.0):
    """Hängender Weidenzweig mit schmalen Blättern, wechselständig"""
    c = spline([(x, y), (x + neigung * l * .25, y + l * .30), (x + neigung * l * .75, y + l * .68), (x + neigung * l, y + l)], 16)
    out = [Teil("stiel", c, 90, 4)]
    n = int(l / (r * .50) * dicht)
    for i in range(n):
        u = (i + .4) / n
        a = c[min(int(u * len(c)), len(c) - 1)]
        s = 1 if i % 2 else -1
        g = r * (1.05 - .30 * u)
        w = 90 - s * (34 - 8 * u)
        out.append(Teil("weide", feder(*a, w, g * 1.35, g * .27, s * .10), w))
    out.append(Teil("weide", feder(*c[-1], 90, r, r * .24), 90))
    return out


def paulownienblatt(x, y, r, dreh=90):
    """Großes Blatt der Paulownie: herzförmig mit fünf Ecken, (x, y) ist der Stielansatz, dreh: wohin die Spitze zeigt"""
    halb = [(.02, 0), (-.20, .20), (-.24, .48), (-.10, .74), (.12, .92), (.24, .84), (.40, .66), (.62, .70), (.74, .60), (.78, .42), (.96, .26), (1.16, 0)]
    p = [(a, b) for a, b in halb] + [(a, -b) for a, b in reversed(halb[1:-1])]
    out = [Teil("blatt", drehe(spline(np.array(p) * r, 6, True), dreh) + [x, y], dreh)]
    out.append(Teil("rippe", drehe(np.array([(0, 0), (.5, 0), (1.04, 0)]) * r, dreh) + [x, y], dreh, max(r * .020, 2.4)))
    for s in (-1, 1):
        for q in ([(0, 0), (.06, .44), (.12, .80)], [(.16, 0), (.42, .32), (.66, .60)], [(.55, 0), (.72, .16), (.85, .26)], [(.0, 0), (-.10, .24), (-.12, .46)]):
            out.append(Teil("rippe", drehe(spline([(a, s * b) for a, b in q], 6) * r, dreh) + [x, y], dreh + s * 45, max(r * .014, 1.8)))
        for q in ([(.075, .52), (.24, .74)], [(.05, .40), (-.10, .62)], [(.33, .24), (.38, .50)], [(.46, .36), (.62, .42)], [(.24, .11), (.42, .12)]):
            out.append(Teil("ader", drehe(np.array([(a, s * b) for a, b in q]) * r, dreh) + [x, y], dreh + s * 45, max(r * .009, 1.4)))
    return out


def glocke(x, y, r, w):
    """Blüte der Paulownie: eine Glocke mit weitem, gelapptem Saum; w: wohin sie sich öffnet"""
    f = lambda p: drehe(spline(np.array(p) * r, 6, True), w) + [x, y]
    out = [Teil("kelch", f([(-.95, -.10), (-.78, -.25), (-.50, -.24), (-.42, 0), (-.50, .24), (-.78, .25), (-.95, .10)]), w)]
    out.insert(0, Teil("glocke", f([(-.72, -.20), (-.20, -.34), (.18, -.46), (.42, -.76), (.62, -.66), (.66, -.40), (.92, -.24), (.92, .0), (.92, .24), (.66, .40), (.62, .66), (.42, .76), (.18, .46), (-.20, .34), (-.72, .20)]), w))
    out.insert(1, Teil("glocke2", f([(.36, -.34), (.56, -.24), (.62, 0), (.56, .24), (.36, .34), (.30, 0)]), w))
    return out


def rispe(x, y, h, n=3, r=34, neigung=0):
    """Aufrechte Rispe der Paulownie: unten offene Glocken, oben Knospen"""
    c = spline([(x, y), (x + neigung * h * .4, y - h * .5), (x + neigung * h, y - h)], 14)
    out = [Teil("stiel", c, -90, max(r * .15, 3))]
    for i in reversed(range(n * 2 + 1)):
        u = .14 + .78 * i / (n * 2)
        a = c[int(u * (len(c) - 1))]
        g = r * (1.16 - .55 * u)
        s = 1 if i % 2 else -1
        for t in ((s, -s) if u < .60 else (s, -s)):
            if u > .60:
                out.append(Teil("stiel", np.array([a, a + [t * g * 1.05, -g * .35]]), 0, max(r * .09, 2)))
                out.append(Teil("knospe", kreis(a[0] + t * g * 1.12, a[1] - g * .42, g * .42, 18, 1.25), -90))
            else:
                w = -90 + t * 72
                out += glocke(a[0] + t * g * 1.15, a[1] - g * .28, g * 1.04, w)
    out.append(Teil("knospe", kreis(*c[-1], r * .30, 18, 1.35), -90))
    return out


# ---------------------------------------------------------------- Tiere, Menschen, Dinge
def schwinge(basis, arm, ende, sinn, seite, arten=("hand", "arm", "deck0", "deck1", "bug"), masse=(330, 56, 260, 62, 168, 54, 104, 46), bug=(64, 46, 16), zahl=(9, 9, 11, 13)):
    """Flügel vom Rumpf (basis) über das Handgelenk (arm) zur Spitze (ende); sinn: Richtung der Federn an Handgelenk, Spitze und Rumpf.
    masse: Länge und Breite von Handschwingen, Armschwingen und den beiden Reihen Deckfedern"""
    T = []
    c = spline([basis, arm, ende], 30)
    n = len(c)
    hl, hb, al, ab, dl, db, el, eb = masse
    for i in range(zahl[0]):
        u = i / (zahl[0] - 1)
        q, w = c[int(n * (.62 + .37 * u))], sinn[0] + (sinn[1] - sinn[0]) * u ** .9
        T.append(Teil(arten[0], feder(*q, w, hl * (1 - .10 * abs(u - .55) * 2 - .12 * u), hb, .10 * seite), w))
    for i in range(zahl[1]):
        u = i / (zahl[1] - 1)
        q, w = c[int(n * (.03 + .60 * u))], sinn[2] + (sinn[0] - sinn[2]) * u
        T.append(Teil(arten[1], feder(*q, w, al * (.90 + .21 * u + .09 * math.sin(u * 3.1)), ab, .10 * seite), w))
    for r, (l, b, z) in enumerate(((dl, db, zahl[2]), (el, eb, zahl[3]))):
        for i in range(z):
            u = i / (z - 1)
            q, w = c[int((n - 1) * (.02 + .93 * u))], sinn[2] + (sinn[1] - sinn[2]) * u ** 1.15
            T.append(Teil(arten[2 + r], feder(*q, w, l * (1 - .25 * u), b, .08 * seite), w))
    T.append(Teil(arten[4], rohr([basis, arm, ende], bug, rund=True), math.degrees(math.atan2(arm[1] - basis[1], arm[0] - basis[0]))))
    return T


def kranichflug():
    """Mandschurenkranich im Flug nach rechts oben, Mitte bei (490, 740). Armschwingen schwarz, Handschwingen weiß wie in der Natur"""
    T = []
    for d, l in ((0, 1), (16, .95)):
        T.append(Teil("bein", rohr([(300 + d, 985 + d * 1.2), (215 + d, 1075 + d), (120 + d * 1.6, 1160 + d)], [17, 12, 9]), 135))
        T.append(Teil("bein", feder(122 + d * 1.6, 1158 + d, 138 + d * .6, 80 * l, 12), 138))
    T += schwinge((455, 770), (300, 520), (395, 215), (-160, -88, -182), 1)
    for w in (128, 142, 156):
        T.append(Teil("schwanz", feder(345, 925, w, 150, 50), w))
    T.append(Teil("rumpf", spline([(300, 975), (345, 880), (470, 770), (600, 690), (640, 690), (630, 745), (540, 860), (420, 960), (330, 1000)], 16, True), -38))
    T += schwinge((520, 800), (730, 905), (880, 1180), (118, 62, 168), -1)
    T.append(Teil("hals", rohr([(430, 880), (548, 782), (660, 665), (720, 570), (765, 470), (800, 395)], [14, 108, 78, 52, 44, 42]), -55))
    T.append(Teil("halsschwarz", rohr([(690, 628), (730, 555), (766, 470), (797, 400)], [6, 34, 38, 38]), -60))
    T.append(Teil("schnabel", np.array([(812, 362), (905, 262), (838, 388)]), -45))
    T.append(Teil("kopf", spline([(772, 410), (778, 360), (812, 338), (842, 352), (838, 392), (808, 420)], 12, True), -50))
    T.append(Teil("krone", spline([(786, 364), (806, 335), (838, 342), (842, 356), (816, 362)], 12, True), -20))
    T.append(Teil("auge", kreis(822, 368, 5.5, 16), 0))
    return T


def kranich():
    """Stehender Kranich, blickt nach links, Füße bei y = 1400"""
    T = []
    for x, kn, f in ((610, (640, 1165), (612, 1395)), (540, (548, 1180), (505, 1405))):
        T.append(Teil("bein", rohr([(x, 960), ((x + kn[0]) / 2 + 2, 1070), kn, ((kn[0] + f[0]) / 2 - 3, (kn[1] + f[1]) / 2), f], [28, 18, 19, 13, 14]), 90))
        for w, l in ((172, 92), (150, 60), (28, 70)):
            T.append(Teil("bein", feder(f[0], f[1] - 2, w, l, 17), w))
    T += [Teil("schenkel", feder(520, 900, 82, 175, 96), 82), Teil("schenkel", feder(610, 890, 80, 160, 86), 80)]
    T.append(Teil("rumpf", spline([(338, 800), (372, 700), (470, 655), (590, 690), (700, 770), (752, 868), (700, 960), (590, 1005), (455, 985), (372, 915)], 16, True), 30))
    for w, l, b in ((58, 330, 64), (70, 325, 70), (82, 300, 70), (94, 265, 66), (106, 225, 60)):
        T.append(Teil("schweif", feder(668 + (w - 82) * -.9, 800 + (w - 58) * .7, w, l, b, .16), w))
    for x, y, w, l, b in ((470, 868, 16, 250, 72), (455, 826, 21, 280, 76), (452, 782, 27, 298, 80), (462, 738, 34, 290, 78)):
        T.append(Teil("deck0", feder(x, y, w, l, b, .10), w))
    for x, y, w, l, b in ((440, 850, 18, 150, 60), (428, 812, 24, 160, 66), (430, 772, 31, 162, 68), (448, 732, 39, 150, 62)):
        T.append(Teil("deck1", feder(x, y, w, l, b, .08), w))
    T.append(Teil("hals", rohr([(560, 850), (385, 800), (395, 640), (452, 560), (470, 470), (440, 385), (405, 330)], [20, 150, 84, 62, 54, 50, 54]), -80))
    T.append(Teil("halsschwarz", rohr([(388, 655), (440, 570), (458, 475), (430, 390), (402, 325)], [8, 44, 46, 48, 56]), -80))
    T.append(Teil("schnabel", np.array([(382, 300), (205, 352), (380, 336)]), 165))
    T.append(Teil("kopf", spline([(368, 318), (386, 284), (422, 276), (448, 302), (440, 340), (404, 352), (376, 340)], 12, True), 0))
    T.append(Teil("krone", spline([(376, 300), (392, 276), (424, 268), (440, 284), (410, 298)], 12, True), 0))
    T.append(Teil("auge", kreis(400, 313, 6, 16), 0))
    return T


def grasmuecke():
    """Japanbuschsänger auf einem Zweig, blickt nach links; sitzt bei (300, 420)"""
    T = []
    for w, l in ((40, 210), (34, 225), (28, 205)):
        T.append(Teil("schwanz", feder(405, 322, w, l, 44, -.04, .8), w))
    for x in (252, 306):
        T.append(Teil("bein", rohr([(x + 14, 372), (x + 4, 402), (x, 424)], [14, 9, 9]), 100))
        for w in (196, 168, 12):
            T.append(Teil("bein", feder(x, 422, w, 32, 9), w))
    T.append(Teil("koerper", spline([(66, 146), (84, 96), (134, 62), (192, 68), (242, 112), (318, 170), (392, 246), (440, 330), (420, 372), (352, 392), (262, 388), (182, 354), (128, 292), (98, 226), (74, 178)], 14, True), 45))
    T.append(Teil("bauch", spline([(74, 168), (112, 178), (150, 206), (186, 270), (250, 330), (340, 362), (412, 368), (352, 392), (262, 388), (182, 354), (128, 292), (98, 226)], 14, True), 48))
    for x, y, w, l, b in ((300, 292, 24, 190, 44), (296, 272, 28, 200, 46), (290, 250, 32, 205, 48), (284, 228, 36, 200, 48)):
        T.append(Teil("schwinge", feder(x, y, w, l, b, .05), w))
    for x, y, w, l, b in ((214, 282, 22, 150, 50), (208, 256, 27, 165, 54), (206, 228, 33, 170, 56), (214, 200, 40, 160, 52)):
        T.append(Teil("deck0", feder(x, y, w, l, b, .06), w))
    for x, y, w, l, b in ((190, 250, 26, 96, 46), (188, 222, 32, 102, 48), (196, 194, 40, 98, 46)):
        T.append(Teil("deck1", feder(x, y, w, l, b, .05), w))
    T.append(Teil("braue", spline([(92, 118), (128, 100), (176, 108), (206, 130), (170, 122), (128, 116)], 8, True), 10))
    T.append(Teil("schnabel", np.array([(72, 128), (14, 148), (68, 156)]), 170))
    T.append(Teil("auge", kreis(124, 132, 11, 20), 0))
    T.append(Teil("glanz", kreis(120, 128, 3.6, 12), 0))
    return T


def kuckuck():
    """Kuckuck im Flug nach links unten, Mitte etwa (420, 400)"""
    T = []
    T += schwinge((430, 372), (470, 190), (690, 80), (22, -46, 62), -1, masse=(300, 46, 190, 54, 128, 48, 84, 40), bug=(52, 40, 12), zahl=(8, 7, 9, 10))
    for w, l in ((8, 250), (18, 280), (28, 290), (38, 270)):
        T.append(Teil("schwanz", feder(545, 398, w - 6, l, 50, .03, .85), w - 6))
    T.append(Teil("koerper", spline([(128, 470), (150, 420), (208, 392), (286, 382), (380, 350), (480, 352), (566, 392), (600, 430), (540, 470), (440, 502), (330, 520), (230, 516), (160, 502)], 14, True), 8))
    T.append(Teil("bauch", spline([(236, 470), (330, 462), (440, 440), (540, 420), (598, 432), (540, 470), (440, 502), (330, 520), (240, 514)], 12, True), -6))
    for x, y, h in ((290, 474, 32), (326, 470, 36), (362, 464, 38), (398, 457, 38), (434, 450, 38), (470, 443, 34), (506, 436, 28)):
        T.append(Teil("streif", spline([(x, y), (x + 9, y + h * .5), (x + 4, y + h)], 6), 80, 5))
    T += schwinge((350, 400), (330, 590), (500, 740), (30, 92, 2), 1, masse=(290, 46, 190, 54, 128, 48, 84, 40), bug=(56, 42, 12), zahl=(8, 7, 9, 10))
    T.append(Teil("schnabel", np.array([(140, 452), (72, 502), (150, 484)]), 145))
    T.append(Teil("auge", kreis(184, 442, 10, 18), 0))
    T.append(Teil("glanz", kreis(181, 438, 3.4, 10), 0))
    return T


def gans(schlag=0):
    """Wildgans im Flug nach links, Mitte etwa (420, 330); schlag 0: Flügel oben, 1: unten"""
    T = []
    T += schwinge((430, 318), (500, 160), (660, 74), (22, -46, 58), -1, masse=(250, 46, 180, 56, 118, 48, 78, 40), bug=(48, 38, 12), zahl=(8, 7, 8, 9))
    for w in (-6, 6, 18):
        T.append(Teil("schwanz", feder(590, 342, w, 108, 44, 0, .85), w))
    T.append(Teil("koerper", spline([(36, 392), (58, 366), (100, 364), (180, 376), (270, 348), (360, 304), (470, 292), (570, 318), (640, 348), (560, 392), (450, 424), (350, 430), (270, 416), (180, 412), (92, 414), (50, 410)], 12, True), 0))
    T.append(Teil("bauch", spline([(300, 392), (400, 396), (520, 374), (632, 350), (560, 392), (450, 424), (350, 430)], 12, True), -8))
    if schlag:
        T += schwinge((380, 350), (400, 520), (560, 625), (14, 80, 4), 1, masse=(240, 46, 176, 56, 118, 48, 78, 40), bug=(52, 40, 12), zahl=(8, 7, 8, 9))
    else:
        T += schwinge((400, 340), (360, 160), (450, 0), (-28, -92, 24), -1, masse=(260, 46, 190, 56, 122, 48, 82, 40), bug=(54, 40, 12), zahl=(8, 7, 9, 10))
    T.append(Teil("schnabel", np.array([(48, 378), (-16, 402), (46, 406)]), 170))
    T.append(Teil("auge", kreis(76, 384, 7.5, 16), 0))
    return T


def schwalbe():
    """Schwalbe im Sturzflug nach links unten mit langem Gabelschwanz, Mitte etwa (420, 400)"""
    T = []
    T += schwinge((430, 380), (560, 250), (780, 262), (34, -8, 72), -1, masse=(270, 36, 150, 48, 104, 42, 70, 34), bug=(46, 32, 9), zahl=(8, 7, 8, 9))
    T.append(Teil("schwanz", rohr([(500, 330), (640, 170), (720, 20), (742, -130)], [44, 26, 13, 3]), -60))
    T.append(Teil("schwanz", rohr([(486, 316), (560, 130), (580, -30), (556, -170)], [44, 26, 13, 3]), -75))
    T.append(Teil("koerper", spline([(166, 566), (176, 512), (222, 470), (300, 424), (390, 352), (480, 288), (536, 270), (536, 326), (486, 404), (400, 480), (310, 548), (240, 588), (190, 592)], 14, True), -40))
    T.append(Teil("bauch", spline([(262, 560), (330, 500), (420, 420), (500, 340), (534, 322), (486, 404), (400, 480), (310, 548), (256, 582)], 12, True), -40))
    T.append(Teil("kehle", spline([(170, 560), (196, 540), (244, 530), (282, 540), (258, 578), (208, 596), (178, 590)], 10, True), -20))
    T += schwinge((350, 420), (250, 300), (280, 90), (-46, -92, 0), -1, masse=(280, 36, 160, 48, 108, 42, 72, 34), bug=(50, 34, 9), zahl=(8, 7, 8, 9))
    T.append(Teil("schnabel", np.array([(170, 556), (128, 606), (184, 588)]), 135))
    T.append(Teil("auge", kreis(206, 520, 9, 18), 0))
    T.append(Teil("glanz", kreis(203, 517, 3.2, 10), 0))
    return T


def falter(offen=1.0):
    """Schwalbenschwanz von oben, Kopf nach oben, Mitte (0, 0), Spannweite 2; offen kleiner als 1: Flügel halb geschlossen"""
    T = []
    for s in (-1, 1):
        q = lambda p, n=8, zu=True: spline(np.array([(s * a * (offen if s > 0 else 1), b) for a, b in p]), n, zu)
        T.append(Teil("falter2", q([(.05, .02), (.40, .06), (.66, .28), (.70, .54), (.60, .66), (.56, .96), (.47, .98), (.42, .74), (.24, .66), (.10, .42)]), 90 - s * 45))
        T.append(Teil("falterfleck", q([(.20, .22), (.42, .24), (.50, .42), (.36, .54), (.20, .44)]), 90 - s * 45))
        T.append(Teil("falterauge", kreis(s * .50 * (offen if s > 0 else 1), .58, .062, 16), 0))
        T.append(Teil("falter", q([(.04, .06), (.10, -.18), (.42, -.58), (.82, -.80), (1.0, -.74), (.96, -.44), (.82, -.10), (.60, .12), (.30, .14)]), -90 + s * 55))
        for p in ([(.22, -.20), (.46, -.48), (.60, -.50), (.50, -.24), (.28, -.08)], [(.56, -.20), (.66, -.44), (.82, -.56), (.84, -.40), (.72, -.14)], [(.36, .02), (.50, -.14), (.66, -.08), (.56, .06)]):
            T.append(Teil("falterfleck", q(p, 6), -90 + s * 50))
        T.append(Teil("fuehler", spline([(s * .015, -.28), (s * .10, -.52), (s * .26, -.72)], 8), -70, .016))
        T.append(Teil("staub", kreis(s * .27, -.735, .026, 12), 0))
    T.append(Teil("leib", spline([(0, -.32), (.06, -.22), (.075, 0), (.05, .30), (0, .44), (-.05, .30), (-.075, 0), (-.06, -.22)], 8, True), 90))
    return T


def eber():
    """Wildschwein, trabt nach links; Hufe bei y = 640, 60 bis 900 breit"""
    T = []
    def lauf(p, w, art, huf):
        T.append(Teil(art, rohr(p, w, rund=True), 95))
        x, y = p[-1]
        T.append(Teil("huf", np.array([(x - huf, y - 6), (x + huf * .8, y - 10), (x + huf * .9, y + 24), (x - huf * 1.5, y + 26)]), 90))
    lauf([(352, 450), (318, 540), (344, 606)], [96, 46, 32], "fell2", 18)
    lauf([(700, 440), (764, 520), (742, 610)], [130, 58, 34], "fell2", 18)
    T.append(Teil("schwanz", rohr([(850, 330), (894, 356), (890, 420)], [24, 13, 8]), 90))
    # Borstenkamm vom Nacken bis zum Rücken
    ruecken = spline([(196, 208), (300, 132), (430, 100), (580, 116), (720, 166), (820, 246)], 20)
    for i in range(30):
        a = ruecken[int((len(ruecken) - 1) * i / 29)]
        w = -112 + 50 * i / 29 + (6 if i % 2 else -6)
        l = 74 * math.sin(math.pi * (.16 + .74 * i / 29)) ** .8
        T.append(Teil("borste", feder(a[0], a[1] + 14, w, l + 14, 20, .12), w))
    T.append(Teil("fell", spline([(150, 290), (210, 196), (310, 132), (440, 104), (590, 120), (730, 174), (836, 264), (868, 366), (820, 452), (700, 486), (560, 480), (430, 500), (320, 494), (220, 450), (166, 376)], 16, True), 8))
    lauf([(300, 440), (232, 528), (206, 604)], [122, 52, 33], "fell", 18)
    lauf([(770, 400), (832, 508), (850, 606)], [160, 60, 34], "fell", 18)
    T.append(Teil("fell", spline([(330, 180), (240, 176), (176, 220), (118, 300), (66, 372), (44, 412), (62, 446), (112, 452), (180, 456), (262, 446), (330, 400), (368, 300)], 14, True), 130))
    T.append(Teil("ruessel", spline([(68, 372), (40, 392), (30, 426), (46, 454), (74, 448), (84, 412)], 10, True), 100))
    T.append(Teil("nase", kreis(50, 424, 5.5, 12, 1.4), 0))
    T.append(Teil("maul", spline([(70, 446), (120, 436), (178, 440), (216, 424)], 10), 0, 5))
    T.append(Teil("hauer", spline([(120, 440), (112, 408), (128, 380), (142, 384), (138, 412), (148, 438)], 8, True), -90))
    T.append(Teil("ohr", spline([(268, 226), (246, 170), (262, 110), (312, 140), (338, 200), (322, 244)], 10, True), -80))
    T.append(Teil("ohrinnen", spline([(280, 214), (264, 172), (272, 136), (302, 164), (314, 208)], 10, True), -80))
    T.append(Teil("auge", kreis(192, 308, 11, 18), 0))
    T.append(Teil("glanz", kreis(188, 304, 3.6, 10), 0))
    for x, y, w in ((430, 220, 12), (520, 200, 16), (610, 226, 22), (700, 270, 30), (470, 300, 8), (570, 304, 12), (660, 344, 20), (760, 350, 40), (420, 392, 4), (520, 400, 4), (620, 420, 6)):
        T.append(Teil("strich", spline(drehe(np.array([(0, 0), (34, -5), (70, 0)]), w) + [x, y], 8), w, 6))
    return T


def hirsch():
    """Sikahirsch, steht nach links und blickt sich um; Hufe bei y = 1000, 100 bis 760 breit"""
    T = []
    def lauf(p, w, art):
        T.append(Teil(art, rohr(p, w, rund=True), 90))
        x, y = p[-1]
        T.append(Teil("huf", np.array([(x - 14, y - 6), (x + 14, y - 6), (x + 17, y + 30), (x - 22, y + 30)]), 90))
    lauf([(286, 640), (296, 770), (290, 860), (296, 970)], [92, 40, 34, 24], "fell2")
    lauf([(600, 600), (650, 730), (622, 830), (632, 970)], [130, 54, 34, 25], "fell2")
    T.append(Teil("wedelw", feder(706, 470, 66, 128, 58, .12), 66))
    T.append(Teil("wedelr", feder(700, 462, 60, 116, 38, .12), 60))
    T.append(Teil("fell", spline([(168, 560), (196, 470), (262, 416), (380, 424), (500, 416), (610, 408), (694, 444), (722, 530), (706, 626), (620, 676), (500, 668), (400, 690), (300, 698), (214, 664)], 16, True), 4))
    T.append(Teil("bauch", spline([(276, 690), (380, 660), (500, 640), (612, 658), (500, 672), (400, 692), (310, 702)], 12, True), -4))
    lauf([(232, 610), (212, 750), (222, 860), (206, 970)], [120, 46, 36, 25], "fell")
    lauf([(664, 560), (716, 720), (690, 830), (706, 970)], [150, 60, 36, 26], "fell")
    # Hals steigt links auf, der Kopf schaut nach rechts zurück
    T.append(Teil("fell", rohr([(300, 580), (226, 500), (212, 380), (244, 270), (282, 214)], [60, 176, 118, 84, 76], rund=True), -80))
    T.append(Teil("latz", spline([(248, 300), (290, 306), (290, 380), (300, 440), (262, 420), (252, 360)], 10, True), 85))
    for s, p in ((0, [(262, 178), (214, 118), (196, 40), (226, -40)]), (1, [(296, 172), (330, 112), (336, 30), (384, -40)])):
        T.append(Teil("geweih", rohr(p, [20, 16, 13, 4]), -90))
        a, b = p[1], p[2]
        r = 1 if s else -1
        T.append(Teil("geweih", rohr([a, (a[0] + r * 40, a[1] - 30), (a[0] + r * 56, a[1] - 78)], [14, 11, 3]), -60))
        T.append(Teil("geweih", rohr([b, (b[0] - r * 26, b[1] - 26), (b[0] - r * 32, b[1] - 66)], [12, 10, 3]), -110))
    T.append(Teil("ohr", feder(248, 208, -158, 104, 48, -.08), -158))
    T.append(Teil("ohrinnen", feder(238, 206, -158, 74, 24, -.08), -158))
    T.append(Teil("fell", spline([(240, 214), (258, 172), (306, 164), (350, 192), (404, 226), (430, 248), (424, 274), (384, 282), (330, 282), (282, 284), (250, 262)], 14, True), 18))
    T.append(Teil("schnauze", spline([(392, 226), (432, 246), (430, 272), (396, 280), (376, 262)], 10, True), 20))
    T.append(Teil("nase", spline([(414, 232), (438, 244), (434, 258), (418, 252)], 8, True), 20))
    T.append(Teil("maul", spline([(424, 268), (398, 268), (374, 262)], 8), 0, 3.5))
    T.append(Teil("ohr", feder(290, 184, -28, 96, 46, -.10), -28))
    T.append(Teil("ohrinnen", feder(300, 180, -28, 70, 23, -.10), -28))
    T.append(Teil("auge", kreis(334, 220, 9.5, 18, .85, 20), 0))
    T.append(Teil("glanz", kreis(331, 216, 3.2, 10), 0))
    for x, y in ((300, 470), (356, 462), (414, 466), (470, 458), (528, 456), (586, 452), (642, 470), (328, 510), (386, 508), (444, 506), (502, 500), (560, 498), (618, 506), (668, 520), (362, 552), (424, 550), (486, 546), (548, 542), (608, 552), (656, 566)):
        T.append(Teil("tupfen", kreis(x, y, 11, 16, .72, -10), 0))
    return T


def frosch():
    """Frosch, springt nach rechts oben, Mitte etwa (200, 200)"""
    T = []
    T.append(Teil("frosch2", rohr([(120, 262), (40, 292), (70, 360), (10, 402)], [58, 34, 22, 14]), 140))
    for w in (120, 150, 180):
        T.append(Teil("frosch2", feder(14, 400, w, 52, 14), w))
    T.append(Teil("frosch", rohr([(152, 288), (110, 350), (160, 392), (120, 446)], [62, 36, 22, 14]), 120))
    for w in (80, 112, 144):
        T.append(Teil("frosch", feder(122, 442, w, 52, 14), w))
    T.append(Teil("frosch2", rohr([(270, 196), (330, 212), (356, 170)], [36, 22, 13]), -20))
    for w in (-100, -66, -30):
        T.append(Teil("frosch2", feder(354, 174, w, 42, 11), w))
    T.append(Teil("frosch", spline([(92, 250), (120, 190), (180, 140), (230, 96), (276, 66), (326, 70), (346, 104), (332, 146), (292, 190), (240, 244), (180, 296), (120, 306)], 14, True), -42))
    T.append(Teil("froschbauch", spline([(346, 104), (332, 146), (292, 190), (240, 244), (180, 296), (150, 304), (210, 236), (264, 172), (306, 128)], 12, True), -42))
    T.append(Teil("frosch", rohr([(236, 226), (290, 268), (344, 250)], [38, 24, 14]), 10))
    for w in (-50, -14, 22):
        T.append(Teil("frosch", feder(342, 252, w, 44, 11), w))
    T.append(Teil("frosch", kreis(282, 74, 22, 24), 0))
    T.append(Teil("auge", kreis(286, 72, 11, 18), 0))
    T.append(Teil("maul", spline([(342, 106), (312, 116), (286, 112)], 8), 0, 4))
    for x, y, r in ((160, 200, 11), (200, 168, 12), (150, 246, 10), (240, 134, 9), (200, 214, 8)):
        T.append(Teil("froschfleck", kreis(x, y, r, 16, .7, -40), 0))
    return T


def dichter():
    """Ono no Michikaze mit Schirm, geht nach links; Füße bei y = 1000, 0 bis 640 breit"""
    T = []
    # Schirm: neun Felder, dahinter der Stock
    k = np.array([396, 40.])
    rand = [k + [330 * math.cos(a), 118 * math.sin(a) + 128] for a in np.linspace(math.pi * 1.04, -math.pi * .04, 10)]
    for i in range(9):
        a, b = rand[i], rand[i + 1]
        m = (a + b) / 2 + (np.array([0, -13]) if 1 < i < 7 else np.array([0, -8]))
        ka, kb = k + (a - k) * .5 + [(-10 if i < 4 else 10) * abs(i - 4) * .28, -14], k + (b - k) * .5 + [(-10 if i < 4 else 10) * abs(i - 4) * .28, -14]
        p = np.concatenate([spline([k, ka, a], 8), spline([a, m, b], 8), spline([b, kb, k], 8)])
        T.append(Teil("schirm" if i % 2 else "schirm2", p, math.degrees(math.atan2(*(m - k)[::-1]))))
    T.append(Teil("knauf", spline([(384, 46), (388, 14), (396, 2), (404, 14), (408, 46)], 8, True), -90))
    # Getas und Hosen
    for x, y in ((222, 985), (392, 992)):
        T.append(Teil("fuss", spline([(x - 46, y - 8), (x - 14, y - 30), (x + 34, y - 26), (x + 38, y - 2), (x - 10, y + 2)], 8, True), 0))
        T.append(Teil("geta", np.array([(x - 56, y), (x + 46, y), (x + 44, y + 13), (x - 56, y + 13)]), 0))
        for d in (-32, 18):
            T.append(Teil("geta", np.array([(x + d, y + 12), (x + d + 15, y + 12), (x + d + 13, y + 34), (x + d + 2, y + 34)]), 90))
    T.append(Teil("hose", spline([(330, 720), (440, 740), (470, 860), (446, 968), (372, 980), (330, 950), (318, 850)], 10, True), 88))
    T.append(Teil("hose", spline([(200, 730), (320, 730), (338, 850), (320, 960), (250, 978), (176, 962), (170, 850)], 10, True), 92))
    for p in ([(250, 780), (246, 870), (236, 960)], [(292, 780), (294, 870), (288, 962)], [(388, 790), (400, 880), (402, 966)]):
        T.append(Teil("falte", spline(p, 8), 90, 4))
    # Gewand, hinterer Ärmel, Rumpf, vorderer Ärmel
    T.append(Teil("gewand2", spline([(396, 420), (470, 470), (560, 610), (596, 730), (520, 762), (440, 700), (400, 600)], 12, True), 62))
    T.append(Teil("gewand", spline([(230, 392), (300, 372), (390, 396), (440, 480), (470, 620), (492, 770), (420, 800), (300, 806), (176, 792), (170, 660), (190, 510)], 12, True), 90))
    T.append(Teil("guertel", spline([(182, 588), (300, 602), (452, 580), (460, 622), (300, 646), (178, 630)], 10, True), 0))
    T.append(Teil("kragen", spline([(262, 382), (300, 440), (338, 516), (358, 506), (330, 430), (300, 372)], 8, True), 60))
    T.append(Teil("kragen", spline([(372, 384), (340, 440), (300, 520), (282, 508), (312, 430), (338, 376)], 8, True), 120))
    T.append(Teil("gewand", spline([(236, 410), (180, 440), (150, 520), (90, 620), (40, 730), (30, 780), (120, 800), (214, 770), (262, 660), (300, 560), (290, 460)], 12, True), 112))
    T.append(Teil("saum", spline([(40, 730), (30, 780), (120, 800), (214, 770), (222, 742), (122, 768), (52, 750)], 8, True), 10))
    for p in ([(230, 460), (190, 560), (130, 690)], [(262, 500), (232, 600), (190, 720)], [(330, 660), (340, 730), (346, 798)], [(410, 660), (430, 720), (440, 790)], [(250, 660), (246, 740), (250, 800)]):
        T.append(Teil("falte", spline(p, 8), 100, 4))
    # Vor dem Gewand der Stock, darum die Hand aus dem erhobenen Ärmel
    T.append(Teil("gewand2", spline([(352, 470), (400, 452), (452, 500), (466, 560), (440, 612), (384, 600), (350, 540)], 10, True), 20))
    T.append(Teil("stock", np.array([(400, 146), (424, 660)]), 90, 12))
    T.append(Teil("haut", spline([(396, 530), (420, 516), (444, 528), (446, 556), (424, 570), (398, 562)], 8, True), 0))
    # Kopf und Eboshi
    T.append(Teil("haut", spline([(262, 290), (276, 260), (330, 252), (374, 272), (376, 330), (352, 372), (316, 388), (280, 368), (258, 328)], 10, True), 90))
    T.append(Teil("haar", spline([(362, 262), (384, 280), (388, 340), (372, 356), (366, 318), (346, 290)], 8, True), 90))
    T.append(Teil("ohr2", kreis(362, 326, 11, 14, 1.4), 0))
    T.append(Teil("hut", spline([(262, 276), (270, 240), (290, 170), (330, 142), (384, 156), (404, 200), (392, 256), (388, 286), (330, 268)], 10, True), -80))
    T.append(Teil("hutband", spline([(260, 280), (262, 262), (326, 250), (390, 268), (388, 288), (326, 272)], 8, True), 0))
    T.append(Teil("braue2", spline([(270, 292), (282, 286), (294, 290)], 6), 0, 4))
    T.append(Teil("braue2", spline([(310, 290), (324, 286), (338, 292)], 6), 0, 4))
    T.append(Teil("lid", spline([(272, 308), (282, 304), (292, 308)], 6), 0, 4))
    T.append(Teil("lid", spline([(312, 308), (324, 304), (336, 309)], 6), 0, 4))
    T.append(Teil("falte", spline([(298, 306), (290, 332), (302, 336)], 6), 90, 3))
    T.append(Teil("mund", spline([(288, 354), (300, 350), (314, 354), (300, 359)], 6, True), 0))
    T.append(Teil("bart", spline([(290, 372), (300, 366), (314, 370), (306, 404), (300, 414), (294, 398)], 6, True), 90))
    return T


def schuppen(p, w, reihen, art, n, l):
    """Schuppen in versetzten Reihen auf einem Körper mit der Mittellinie p und der Breite w; p läuft vom Schwanz zum Kopf"""
    c = gleichmaessig(spline(p, 14), 60)
    q = senkrecht(c)
    b = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(w)), w)
    T = []
    for r in range(reihen):
        i = int(2 + (r + .5) / reihen * 56)
        t = math.degrees(math.atan2(-q[i][0], q[i][1])) + 180
        m = n - r % 2
        for j in range(m):
            v = (j - (m - 1) / 2) / n * .94
            d = b[i] / n
            T.append(Teil(art, feder(*(c[i] + q[i] * b[i] * v), t - v * 34, l * (.7 + .3 * b[i] / max(w)), d * 1.16, 0, .85), t))
    return T


def gleichmaessig(c, n):
    """Kurve mit n Punkten in gleichen Abständen"""
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    return np.stack([np.interp(np.linspace(0, l[-1], n), l, c[:, k]) for k in (0, 1)], 1)


def phoenix():
    """Phönix im Bogen: Kopf links, Flügel erhoben, der Schweif fließt nach rechts unten; etwa 0 bis 900 breit und hoch"""
    T = []
    # Schweif: fünf lange Federn mit Augen
    for p, k in (([(520, 470), (700, 560), (800, 700), (720, 860), (560, 900)], 1.0), ([(530, 450), (740, 500), (880, 640), (868, 820), (760, 930)], 1.1), ([(500, 480), (620, 600), (640, 720), (540, 800), (420, 790)], .9), ([(540, 430), (780, 420), (930, 520), (960, 660), (930, 790)], 1.0)):
        c = spline(p, 22)
        q = senkrecht(c)
        n = len(c)
        for i in range(2, n - 5, 2):
            u = i / n
            for s in (-1, 1):
                t = math.degrees(math.atan2(-q[i][0], q[i][1]))
                l = 66 * k * math.sin(math.pi * (.10 + .74 * u)) ** .8
                T.append(Teil("schweif" if i % 4 else "schweif2", feder(*c[i], t + s * 30, l, l * .20, s * .20), t + s * 30))
        T.append(Teil("kiel", c, 60, 6 * k))
        e, t = c[-1], math.degrees(math.atan2(*(c[-1] - c[-8])[::-1]))
        for j, (r, a) in enumerate(((58, "schweif"), (41, "augenring"), (24, "augenkern"))):
            T.append(Teil(a, feder(e[0] - r * k * math.cos(math.radians(t)) * (1.0 - .08 * j), e[1] - r * k * math.sin(math.radians(t)) * (1.0 - .08 * j), t, r * 2.3 * k, r * 1.45 * k, 0, .8), t))
    T += schwinge((470, 330), (610, 170), (830, 80), (24, -44, 62), -1, masse=(300, 52, 210, 60, 140, 52, 92, 44), bug=(60, 44, 14), zahl=(9, 8, 10, 11))
    T.append(Teil("koerper", spline([(296, 330), (340, 290), (430, 290), (520, 350), (570, 430), (556, 490), (480, 510), (390, 480), (320, 420)], 14, True), 30))
    T += schuppen([(560, 466), (480, 430), (400, 384), (330, 350)], [60, 150, 170, 120], 6, "schuppe", 4, 54)
    T += schwinge((380, 330), (300, 130), (400, -50), (-42, -96, 4), -1, masse=(330, 52, 230, 62, 150, 54, 98, 46), bug=(66, 48, 14), zahl=(9, 8, 10, 11))
    T.append(Teil("hals", rohr([(440, 420), (330, 390), (236, 330), (210, 240), (196, 170)], [80, 118, 86, 62, 60], rund=True), -100))
    T += schuppen([(430, 418), (330, 390), (236, 330), (210, 240), (198, 190)], [70, 112, 84, 60, 54], 9, "mantel", 3, 50)
    for w, l in ((-40, 118), (-58, 140), (-76, 130), (-94, 104)):
        T.append(Teil("kamm", feder(196, 128, w, l, 26, .22), w))
    T.append(Teil("kopf", spline([(146, 178), (150, 138), (182, 112), (222, 122), (236, 160), (222, 200), (186, 214), (156, 204)], 12, True), 0))
    T.append(Teil("lappen", spline([(160, 196), (184, 204), (186, 246), (170, 262), (156, 236)], 8, True), 90))
    T.append(Teil("schnabel", spline([(156, 148), (112, 156), (84, 186), (90, 200), (116, 186), (150, 188)], 8, True), 165))
    T.append(Teil("auge", spline([(164, 158), (184, 148), (204, 160), (184, 166)], 8, True), 0))
    return T


def schale(x, y, r, dreh=0):
    """Flache Sakeschale, von schräg oben"""
    T = [Teil("schale2", spline([(-.96, .10), (-.62, .46), (-.24, .60), (.24, .60), (.62, .46), (.96, .10), (0, .30)], 10, True) * r, 0),
         Teil("fussring", spline([(-.27, .58), (-.24, .72), (0, .77), (.24, .72), (.27, .58), (0, .64)], 8, True) * r, 0),
         Teil("schale", kreis(0, 0, r, 60, .40), 0), Teil("schaleinnen", kreis(0, r * .015, r * .88, 60, .37), 0), Teil("sake", kreis(0, r * .075, r * .68, 50, .33), 0)]
    return setze(T, x, y, 1, dreh)


def tomoe(x, y, r, n=3, dreh=0):
    """Drei Wirbel, das Zeichen auf der Trommel des Donnergotts"""
    out = []
    for i in range(n):
        w = math.radians(dreh + i * 360 / n)
        t = np.linspace(0, 1, 9)
        a = w + t * 2.45
        q = np.stack([x + r * (.44 + .42 * t ** .7) * np.cos(a), y + r * (.44 + .42 * t ** .7) * np.sin(a)], 1)
        out.append(Teil("tomoe", rohr(q, r * .60 * (1 - t) ** .75 + 1, 8, True), math.degrees(w) + 110))
    return out


def streifen(x, y, h, b, dreh=0, bieg=.05):
    """Gedichtstreifen: ein leicht geschwungenes Band, Mitte bei (x, y)"""
    c = spline([(-bieg * h, -h / 2), (bieg * h * .55, -h / 6), (-bieg * h * .35, h / 6), (bieg * h, h / 2)], 14)
    return drehe(np.concatenate([c - [b / 2, 0], (c + [b / 2, 0])[::-1]]), dreh) + [x, y]


SCHRIFT = {  # Pinselzüge der Gedichtstreifen in einem Feld von 100 × 100, frei nach alten Handschriften; Punkte (x, y, Breite)
    "a": [[(24, 24, 8), (48, 23, 7), (74, 17, 9)], [(46, 6, 9), (45, 34, 8), (44, 62, 7), (50, 78, 5)], [(66, 34, 7), (54, 60, 8), (34, 76, 8), (22, 68, 7), (30, 50, 6), (54, 42, 6), (76, 52, 8), (76, 74, 8), (58, 90, 6)]],
    "ka": [[(26, 22, 8), (50, 17, 8), (76, 17, 9)], [(58, 32, 7), (46, 56, 8), (28, 72, 9), (21, 58, 8), (38, 42, 7), (64, 40, 8), (78, 56, 9), (68, 78, 8), (46, 92, 5)]],
    "yo": [[(54, 30, 9), (76, 24, 7)], [(52, 6, 9), (54, 36, 8), (53, 66, 8), (44, 84, 8), (28, 82, 8), (28, 68, 7), (46, 66, 7), (74, 82, 8)]],
    "ro": [[(28, 16, 8), (66, 13, 9), (50, 34, 6), (26, 56, 7), (48, 46, 6), (74, 52, 9), (74, 76, 8), (46, 93, 6)]],
    "shi": [[(38, 4, 9), (36, 40, 9), (37, 70, 9), (50, 90, 8), (76, 78, 5)]],
    "mi": [[(24, 20, 7), (54, 17, 8), (44, 44, 7), (28, 74, 8), (18, 70, 7), (24, 56, 6), (52, 58, 7), (84, 74, 7)], [(74, 42, 8), (70, 68, 8), (54, 92, 5)]],
    "kotobuki": [[(22, 17, 6), (50, 15, 6), (80, 13, 7)], [(28, 33, 6), (50, 31, 5), (74, 30, 7)], [(8, 50, 7), (48, 47, 6), (94, 45, 8)], [(49, 3, 7), (47, 34, 7), (38, 62, 7), (12, 94, 3)], [(36, 66, 6), (64, 63, 6), (90, 61, 7)], [(68, 52, 7), (69, 74, 7), (67, 95, 7), (55, 88, 3)], [(46, 74, 5), (55, 85, 7)]],
    "no": [[(56, 22, 7), (50, 52, 9), (30, 74, 9), (20, 56, 8), (34, 28, 7), (60, 18, 8), (82, 40, 9), (76, 70, 8), (56, 88, 5)]],
}
GEDICHTE = {"akayoroshi": ["a", "ka", "yo", "ro", "shi"], "miyoshino": ["mi", "yo", "shi", "no"], "kotobuki": ["kotobuki"]}


def schleife(c):
    """Kreuzt sich eine Kurve selbst: die Mitte der Schleife, sonst None"""
    for i in range(len(c) - 3):
        a, r, q, s = c[i], c[i + 1] - c[i], c[i + 2:-1], np.diff(c[i + 2:], axis=0)
        k = r[0] * s[:, 1] - r[1] * s[:, 0]
        gerade = np.abs(k) < 1e-3
        k = np.where(gerade, 1, k)
        d = q - a
        t, u = (d[:, 0] * s[:, 1] - d[:, 1] * s[:, 0]) / k, (d[:, 0] * r[1] - d[:, 1] * r[0]) / k
        w = np.nonzero(~gerade & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))[0]
        if len(w):
            return i + (int(w[-1]) + 2) // 2
    return None


def schrift(gedicht, x, y, h, b, dreh=0):
    """Pinselzüge untereinander als Bänder; h: Höhe der Zeile, b: Breite eines Zeichens"""
    zeichen = GEDICHTE[gedicht]
    e = h / len(zeichen)
    out = []
    for i, z in enumerate(zeichen):
        for zug in SCHRIFT[z]:
            q = np.array(zug, float)
            p = np.stack([(q[:, 0] - 50) / 100 * b, (i + .5) * e - h / 2 + (q[:, 1] - 50) / 100 * e * 1.02], 1)
            w = q[:, 2] / 100 * b * 1.28
            c = spline(p, 12)
            k = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(w)), w) * np.minimum(1, np.minimum(np.arange(len(c)) + 4, (len(c) - np.arange(len(c))) * .55 + 1) / 8)
            n = senkrecht(c) * k[:, None] / 2
            # Wo der Zug sich kreuzt oder spitz umkehrt, bliebe im Umriss ein Loch: dort wird er in Stücke geteilt, die sich überlappen
            t = np.diff(c, axis=0)
            spitz = np.nonzero(np.minimum((np.diff(c + n, axis=0) * t).sum(1), (np.diff(c - n, axis=0) * t).sum(1)) < 0)[0]
            teilen = [int(np.median(g)) for g in np.split(spitz, np.nonzero(np.diff(spitz) > 3)[0] + 1) if len(g)] + [j for j in [schleife(c)] if j]
            teilen = [0] + sorted(j for j in teilen if 4 < j < len(c) - 5) + [len(c)]
            for u, v in zip(teilen, teilen[1:]):
                u, v = max(u - 2, 0), v + 2
                out.append(Teil("schrift", np.concatenate([c[u:v] + n[u:v], (c[u:v] - n[u:v])[::-1]]), 90))
    return setze(out, x, y, 1, dreh)


# ---------------------------------------------------------------- Zur Ansicht
ANSICHT = {"kiefer": "#2b7547", "nadel": "#d6b050", "pflaume": "#d8262c", "faden": "#ffe9a8", "staub": "#f2c230", "kern": "#e8b020", "kelch": "#5a7a3a", "kirsche": "#f3a9c0", "herz": "#d8507a",
           "blatt": "#2f7a4c", "blatt2": "#4f9a5a", "rippe": "#a9cf9a", "ader": "#8ab987", "ast": "#6b4630", "stiel": "#5d7a3a", "glyzinie": "#a68fd8", "glyzinie2": "#6a4fb0", "iris": "#4a45b0", "dom": "#7a74d8",
           "irisader": "#2a2570", "mal": "#f2c840", "irisherz": "#8f88e4", "schwert": "#2f7a4c", "schwert2": "#6ab06a", "rose0": "#c81e34", "rose1": "#d8364a", "rose2": "#e45a68", "rose3": "#ef8a90",
           "kleeblatt": "#4a8a52", "klee": "#c83a78", "klee2": "#8a1e50", "halm": "#8a7a3a", "wedel": "#f0e2b0", "gras": "#5a8a4a", "kiku0": "#e8a020", "kiku1": "#f0b83a", "kiku2": "#f6ce60", "kiku3": "#fae08a",
           "ahorn": "#d83a20", "weide": "#4f8a48", "glocke": "#7a5cc0", "glocke2": "#4a2f8a", "knospe": "#9a80d8",
           "bein": "#4a443e", "hand": "#f4f2ea", "arm": "#20242e", "deck0": "#dfe3e8", "deck1": "#f6f2e6", "bug": "#ffffff", "schwanz": "#e8e4da", "rumpf": "#fbf9f2", "hals": "#fbf9f2", "halsschwarz": "#20242e", "schnabel": "#d8a83a", "kopf": "#20242e",
           "krone": "#e0302a", "auge": "#101014", "glanz": "#ffffff", "schenkel": "#efece2", "schweif": "#20242e", "koerper": "#7f9a4a", "bauch": "#efe6c4", "schwinge": "#5a7438", "braue": "#f2ecd0", "streif": "#6a7078",
           "falter": "#f2c23a", "falter2": "#e8962a", "falterfleck": "#2a2420", "falterauge": "#3a6ac0", "fuehler": "#2a2420", "leib": "#2a2420", "fell": "#a86a38", "fell2": "#7c4a26", "huf": "#2a2018", "borste": "#5a3218", "ruessel": "#c89078",
           "nase": "#2a1a14", "maul": "#3a2014", "hauer": "#fffbe8", "ohr": "#8a5228", "ohrinnen": "#d8a080", "strich": "#7c4a26", "wedelw": "#ffffff", "wedelr": "#a86a38", "kehle": "#d2402c", "latz": "#f6ead2", "geweih": "#c8a878", "schnauze": "#e8cfa8", "tupfen": "#fff6e0",
           "frosch": "#6aa04a", "frosch2": "#4f8038", "froschbauch": "#e8e8b8", "froschfleck": "#3f6a2c", "stock": "#6b4630", "schirm": "#c8402c", "schirm2": "#f0e2c0", "knauf": "#2a2420", "fuss": "#fbf6ea", "geta": "#6b4630", "hose": "#6a5aa8", "falte": "#3a2a3a",
           "gewand": "#c22a30", "gewand2": "#9a1e26", "guertel": "#e0b040", "kragen": "#fbf6ea", "saum": "#e0b040", "haut": "#f6dcc0", "haar": "#1c1a1e", "ohr2": "#ecc8a4", "hut": "#1c1a1e", "hutband": "#3a3640", "braue2": "#1c1a1e", "lid": "#1c1a1e", "mund": "#b83a34", "bart": "#1c1a1e",
           "schweif2": "#3a9a6a", "kiel": "#e0b040", "augenring": "#e0b040", "augenkern": "#d2402c", "schuppe": "#e8963a", "mantel": "#e0b040", "kamm": "#d2402c", "lappen": "#d2402c",
           "schale": "#c2281e", "schale2": "#7a120e", "fussring": "#7a120e", "schaleinnen": "#d83a28", "sake": "#f0d8b0", "schrift": "#101014"}


def male_flach(teile, w=W, h=H, grund="#f4efe4", s=2, farben=None, umriss="#20242c"):
    from PIL import Image, ImageDraw
    f = {**ANSICHT, **(farben or {})}
    im = Image.new("RGB", (w * s, h * s), grund)
    d = ImageDraw.Draw(im)
    for t in teile:
        p = [tuple(q * s) for q in np.asarray(t.p, float)]
        c = f.get(t.art, "#ff00ff")
        if t.breite:
            d.line(p, fill=c, width=max(1, round(t.breite * s)), joint="curve")
        else:
            d.polygon(p, fill=c)
            if umriss:
                d.line(p + p[:1], fill=umriss, width=s, joint="curve")
    return im.resize((w, h), Image.LANCZOS)


def tafel_pflanzen():
    t = polster(170, 150, 150, 90) + pflaumenbluete(460, 130, 110, 8) + pflaumenbluete(640, 130, 90, 10, neig(-60, .5)) + knospe(760, 120, 26, -60) + knospe(820, 160, 22, 20)
    t += kirschbluete(1000, 130, 110, 6) + kirschbluete(1200, 130, 90, 20, neig(20, .55)) + laub(1320, 200, -60, 150, 60)
    t += glyzinie(120, 340, 520, 34, .06) + fieder(260, 360, 30, 230) + irisbluete(620, 480, 130) + schwert(560, 900, -96, 420, 34, .1) + schwert(700, 900, -80, 380, 34, .12, .7)
    t += pfingstrose(960, 520, 170, 10) + pfingstrose(1230, 470, 130, 10, neig(-90, .6)) + rosenlaub(1120, 720, 40, 190) + rosenlaub(880, 720, 140, 190)
    t += klee([(60, 1300), (150, 1100), (300, 980), (470, 960)], 11, 20) + susuki(560, 1330, 360) + susuki(700, 1330, 300, -.2, seite=1) + chrysantheme(960, 1100, 150) + kikuprofil(1200, 1080, 140) + kikulaub(1120, 1180, 30, 190)
    t += ahornblatt(200, 1560, 170, -80) + ahornblatt(450, 1520, 120, 40) + weide(640, 1380, 330, .1) + weide(740, 1380, 300, -.1) + paulownienblatt(980, 1420, 190) + rispe(1240, 1700, 330, 3, 38) + glocke(1360, 1500, 70, -30)
    return male_flach(t, 1420, 1760)


def tafel_tiere():
    vogel = {"koerper": "#8a6a4a", "hand": "#5a4430", "arm": "#6e543c", "deck0": "#8a6a4a", "deck1": "#a8845c", "bug": "#b8946a", "schwanz": "#5a4430", "bauch": "#f0e6d0"}
    ph = {"schweif": "#7a3aa0", "hand": "#7a3aa0", "arm": "#c8302c", "deck0": "#e8963a", "deck1": "#f2c23a", "bug": "#c8302c", "koerper": "#c8302c", "hals": "#f2c23a", "kopf": "#c8302c"}
    b = []
    for t, x, y, k, f in ((kranichflug(), 0, -100, .60, {}), (kranich(), 520, -120, .60, {}), (grasmuecke(), 1010, 40, .8, {}), (kuckuck(), 1000, 420, .70, vogel), (gans(0), 20, 780, .70, vogel), (gans(1), 560, 760, .70, vogel), (schwalbe(), 1040, 940, .66, {**vogel, "koerper": "#22305a", "hand": "#22305a", "arm": "#2c3c6e", "deck0": "#3a4c86", "deck1": "#22305a", "bug": "#22305a", "schwanz": "#22305a"}),
                          (eber(), 20, 1240, .78, {}), (hirsch(), 780, 1320, .74, {}), (frosch(), 60, 1800, .9, {}), (dichter(), 420, 1800, .80, {}), (phoenix(), 960, 2130, .62, ph), ([Teil(a.art, a.p * 130, a.ri, a.breite and a.breite * 130) for a in falter()], 240, 2440, 1, {}), (schale(0, 0, 180), 1300, 2000, 1, {})):
        b.append((setze(t, x, y, k), f))
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (3200, 5400), "#c9d6cf")
    d = ImageDraw.Draw(im)
    for t, f in b:
        f = {**ANSICHT, **f}
        for q in t:
            p = [tuple(z * 2) for z in q.p]
            if q.breite:
                d.line(p, fill=f[q.art], width=max(1, round(q.breite * 2)), joint="curve")
            else:
                d.polygon(p, fill=f[q.art])
                d.line(p + p[:1], fill="#20242c", width=2, joint="curve")
    return im.resize((1600, 2700), Image.LANCZOS)


if __name__ == "__main__":
    import pathlib, sys
    z = pathlib.Path(sys.argv[1])
    tafel_tiere().save(z / "natur-tiere.png")
    tafel_pflanzen().save(z / "natur-pflanzen.png")
    formen = []
    for j, (k, w, f) in enumerate((("pflaume", ("rund", "gefuellt", "korin"), pflaumenbluete), ("kirsche", ("kerbe", "gefuellt", "schmal"), kirschbluete), ("rose", ("rosette", "schale"), pfingstrose),
                                   ("kiku", ("loeffel", "strahl", "ball", "spinne", "korin"), chrysantheme), ("iris", ("breit", "schmal"), irisbluete), ("ahorn", ("zahn", "glatt", "fein"), ahornblatt))):
        for i, a in enumerate(w):
            stil(**{k: a})
            formen += f(150 + i * 270, 150 + j * 270, 110)
    male_flach(formen, 1400, 1650).save(z / "natur-formen.png")
