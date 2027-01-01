"""Werkzeug für die Mosaike (mosaik.py, scherben.py): liest eine klassische Karte als Flächen und Linien ein, schneidet sie in Steine und weiß zu jedem,
was er zeigt. Gerechnet wird in doppelter Größe; mit Z=1 in der Umgebung in einfacher, zur Probe viel schneller.

Aus den Farben der klassischen Karte allein sieht man nicht alles: Dunkelgrau sind dort Nadeln, Laub, Holz und Hügel, Weiß ist Grund und Gefieder. Was wo gilt,
steht in DUNKEL (je Monat) und in MEINT (je Karte). Maße dort in Hundertsteln der Kartenbreite von 976, wie in figuren.py.
"""
import functools
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from figuren import BILDER, FIGUREN
from werkstoff import H, W, hexf, rausch as _rausch

Z = int(os.environ.get("Z", 2))
B, T = W * Z, H * Z
YY, XX = np.mgrid[0:T, 0:B].astype(np.float32)
RANDNAH = np.minimum(np.minimum(XX, B - 1 - XX), np.minimum(YY, T - 1 - YY)) / Z
FARBEN = {"schwarz": (0, 0, 0), "dunkel": (51, 51, 51), "weiss": (255, 255, 255), "rot": (216, 30, 30), "gelb": (255, 235, 92), "lila": (93, 78, 140), "orange": (255, 151, 13),
          "rosa": (255, 141, 182), "blau": (128, 227, 237), "gruen": (80, 178, 113), "hell": (255, 184, 90)}
NR = {n: i for i, n in enumerate(FARBEN)}

# ---- Was die Farben heißen
STOFFE = ["", "grund", "nadel", "knospe", "blatt", "holz", "huegel", "weide", "sonne", "mond", "himmel", "wolke", "band", "rot", "gelb", "lila", "orange", "rosa", "wasser", "gruen", "feder", "gefieder", "kopf",
          "schnabel", "stiel", "vorhang", "seil", "tuch", "haut", "schirm", "stein", "gras", "boden", "schale", "planke", "sturm", "glut", "strahl"]
S = {n: i for i, n in enumerate(STOFFE)}
DUNKEL = [None, "nadel", "holz", "blatt", "blatt", "blatt", "blatt", "blatt", "huegel", "blatt", "blatt", "weide", "blatt"]
_wolke = lambda *p: ("wolke", "rot", p)
_alles = [(.4, .4), (9.4, .4), (9.4, 15.6), (.4, 15.6)]
_von = lambda k: FIGUREN[k][1]
# Stoff, Farbe auf der klassischen Karte, Vieleck: gilt für jede Fläche dieser Farbe, die zum größeren Teil darin liegt
MEINT = {
    "01-hikari": [("sonne", "rot", _alles), ("kopf", "rot", _von("kranich")), ("feder", "weiss", _von("kranich")), ("gefieder", "dunkel", _von("kranich")), ("schnabel", "weiss", [(2.35, 3.6), (4.9, 2.9), (4.9, 3.5), (2.5, 4.7), (2.45, 4.2)])],
    "02-tane": [_wolke((.4, .4), (4.0, .4), (4.0, 3.3), (3.0, 4.6), (3.0, 6.3), (.4, 6.3)), _wolke((5.6, .4), (9.4, .4), (9.4, 4.4), (7.4, 4.3), (5.6, 3.0))],
    "03-hikari": [("vorhang", "lila", _alles), ("tuch", "weiss", _von("vorhang")), ("glut", "rot", [(.4, 10), (9.4, 11.5), (9.4, 15.6), (.4, 15.6)]), ("seil", "dunkel", [(.4, 7.0), (4, 8.6), (9.4, 8.6), (9.4, 10), (4, 9.8), (.4, 8.6)]), ("holz", "dunkel", [(.4, 13.2), (9.4, 14.8), (9.4, 15.6), (.4, 15.6)])],
    "03-kasu-1": [("holz", "dunkel", [(5.5, 12.0), (6.1, 8.0), (7.1, 6.4), (7.3, 4.6), (9.4, 1.6), (9.4, 15.6), (7, 15.6)])],
    "03-kasu-2": [("holz", "dunkel", [(3.1, 6.0), (6.4, 6.0), (6.2, 10.0), (4.0, 10.0)]), ("holz", "dunkel", [(.4, 13.3), (2.3, 12.9), (3.5, 12.0), (4.2, 11.4), (4.6, 12.5), (4.5, 15.6), (.4, 15.6)])],
    "05-kasu-1": [("stiel", "weiss", [(4.1, 8.8), (5.3, 8.8), (5.1, 15.6), (4.0, 15.6)])],
    "05-kasu-2": [("stiel", "weiss", [(4.0, 11.0), (5.0, 11.0), (5.0, 15.6), (4.0, 15.6)])],
    "05-tanzaku": [("stiel", "weiss", [(1.4, 9.4), (2.6, 9.4), (2.9, 12.6), (1.7, 12.6)]), ("stiel", "weiss", [(5.6, 9.4), (7.2, 9.4), (7.0, 15.6), (5.6, 15.6)])],
    "05-tane": [_wolke((.4, .4), (9.4, .4), (9.4, 4.8), (.4, 4.8)), ("planke", "gelb", [(.4, 9.6), (4, 11.4), (6.3, 10.4), (9.4, 11.6), (9.4, 15.6), (.4, 15.6)])],
    "06-tane": [_wolke((.4, .4), (9.4, .4), (9.4, 4.8), (7.2, 3.7), (6.8, 2.7), (4.5, 2.6), (3.7, 1.5), (.4, 1.6)), ("feder", "weiss", _von("falter1")), ("feder", "weiss", _von("falter2"))],
    "07-tane": [_wolke((.4, .4), (9.4, .4), (9.4, 1.5), (6.8, 2.4), (4.5, 2.2), (2.6, 2.5), (1.7, 3.6), (.4, 4.3)), ("feder", "weiss", _von("eber"))],
    "08-hikari": [("mond", "weiss", _alles), ("himmel", "rot", _alles)],
    "09-tane": [_wolke((1.3, .4), (9.4, .4), (9.4, 4.8), (8.3, 4.7), (8.0, 3.1), (6.3, 2.9), (5.9, 2.0), (1.3, 2.0)), ("schale", "rot", _von("schale")), ("stein", "dunkel", [(.4, 13.9), (2.5, 13.1), (5.5, 13.1), (9.4, 15.6), (.4, 15.6)]), ("gras", "gelb", [(2.9, 12.6), (9.4, 12.6), (9.4, 15.6), (2.9, 15.6)])],
    "10-tane": [("huegel", "dunkel", [(.4, 14.2), (6.4, 14.2), (6.4, 15.6), (.4, 15.6)]), ("holz", "orange", [(8.0, .4), (9.4, .4), (9.4, 15.6), (6.0, 15.6), (6.4, 14.4), (7.6, 11.5), (8.7, 8.4)])],
    "11-hikari": [("holz", "orange", [(.4, .4), (4.2, .4), (3.6, 2.6), (.4, 4.6)]), ("holz", "orange", [(5.6, 12.8), (9.4, 12.8), (9.4, 15.6), (5.6, 15.6)]), ("huegel", "dunkel", [(.4, 14.0), (4, 14.0), (7.5, 12.9), (9.4, 12.9), (9.4, 15.6), (.4, 15.6)]), ("haut", "weiss", _von("dichter")), ("schirm", "dunkel", _von("dichter")), ("schirm", "gelb", [(3.8, 4.1), (8.2, 4.1), (8.2, 6.2), (3.8, 6.2)])],
    "11-kasu": [("sturm", "dunkel", _alles), ("glut", "rot", _alles)],
    "11-tane": [("holz", "dunkel", [(8.4, 8.0), (9.4, 7.4), (9.4, 15.6), (7.5, 15.6), (7.9, 11)])],
    "11-tanzaku": [("holz", "dunkel", [(.4, 6.2), (1.3, 8.4), (1.8, 11.2), (3.0, 11.6), (3.2, 13), (4.6, 15.6), (.4, 15.6)])],
    "12-hikari": [("boden", "gelb", [(.4, 11), (9.4, 11), (9.4, 15.6), (.4, 15.6)]), ("strahl", "gelb", [(.4, .4), (9.4, .4), (9.4, 4), (.4, 4)])],
    "12-kasu-2": [("boden", "gelb", _alles)],
}


def rausch(g, seed, okt=2): return _rausch(g * Z, seed, B, T, okt=okt)
def stufe(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
weite = lambda m: nd.distance_transform_edt(m) / Z  # Abstand zum nächsten Bildpunkt, für den m nicht gilt
naechster = lambda m: tuple(nd.distance_transform_edt(~m, return_distances=False, return_indices=True))  # wo liegt der nächste, für den m gilt?


class Karte:
    """stoff: je Bildpunkt, was dort ist (Nummer in STOFFE), 0 auf Linien und außerhalb · linie, schrift, punkt: wo diese schwarzen Teile liegen · nah: der Stoff neben einer Linie, weg: wie weit entfernt"""

    def __init__(s, k, innen):
        s.k, s.innen, s.monat, s.art = k, innen, int(k[:2]), k.split("-")[1]
        x0, y0, x1, y1 = (round(v * Z) for v in innen)
        im = Image.open(BILDER / f"{k}.png").convert("RGB").resize((x1 - x0, y1 - y0), Image.NEAREST, (110, 108, 1842, 3090))
        im = np.asarray(im, np.int16)
        nah, f = np.full(im.shape[:2], 999, np.int16), np.zeros(im.shape[:2], np.uint8)
        for n, c in enumerate(FARBEN.values()):
            d = np.abs(im - np.array(c, np.int16)).sum(2, dtype=np.int16)
            f[d < nah], nah = n, np.minimum(d, nah)
        f = f[naechster(nah < 24)]  # geglättete Kanten gehören zur nächsten reinen Farbe
        ganz = np.full((T, B), 255, np.uint8)
        ganz[y0:y1, x0:x1] = f
        s.drin = ganz < 255
        farbe = {n: ganz == i for n, i in NR.items()}
        s.linie = farbe["schwarz"]
        dick = nd.distance_transform_edt(~(weite(farbe["dunkel"]) >= 2.5)) < 2.75 * Z  # um manche Flächen läuft ein dunkelgrauer Haarstrich
        s.linie |= farbe["dunkel"] & ~dick
        farbe["dunkel"] &= dick
        s.stoff = np.zeros((T, B), np.uint8)
        ort = {n: nd.label(m) for n, m in farbe.items() if n != "schwarz" and m.any()}
        for n, (l, _) in ort.items():
            s.stoff[l > 0] = S[{"dunkel": DUNKEL[s.monat], "weiss": "grund", "blau": "wasser", "hell": "gelb"}.get(n, n)]
        if s.monat == 1:
            s.stoff[farbe["gelb"]] = S["knospe"]
        if k == "01-hikari":  # die Schenkel sind unten offen
            bauch = s.vieleck([(3.05, 9.25), (3.55, 10.2), (4.62, 10.45), (5.05, 9.9), (4.6, 9.3)]) & farbe["weiss"]
            ort["weiss"] = nd.label(farbe["weiss"] & ~bauch)
        for stoff, n, p in MEINT.get(k, []):
            l, anzahl = ort[n]
            innen_ = np.bincount(l[s.vieleck(p)], minlength=anzahl + 1) > .5 * np.bincount(l.ravel(), minlength=anzahl + 1)
            innen_[0] = False
            s.stoff[innen_[l]] = S[stoff]
        if k == "01-hikari":
            s.stoff[bauch] = S["feder"]
        s.schrift = np.zeros((T, B), bool)
        if s.art == "tanzaku":
            l, n = ort["lila" if s.monat in (6, 9, 10) else "rot"]
            gross = np.bincount(l.ravel())
            gross[0] = 0
            band = nd.binary_fill_holes(l == gross.argmax())
            s.schrift = band & s.linie
            s.stoff[band & ~s.linie] = S["band"]
        l, n = nd.label(s.linie)  # die Tupfen auf den Karten mit Streifen
        figur = (s.stoff > S["grund"]) & s.drin
        fern = nd.minimum(weite(~figur) if figur.any() else np.full((T, B), 99.), l, range(1, n + 1)) if n else np.zeros(0)
        klein = np.concatenate([[False], (np.bincount(l.ravel(), minlength=n + 1)[1:] < 800 * Z * Z) & (np.asarray(fern) > 2.5)])
        s.punkt = klein[l] & s.drin if s.art == "tanzaku" else np.zeros((T, B), bool)
        s.linie &= ~s.schrift & ~s.punkt
        d, ix = nd.distance_transform_edt(~figur, return_indices=True)
        s.weg, s.nah = d / Z, s.stoff[tuple(ix)]

    def punktauf(s, x, y):
        """Maße der klassischen Karte → Punkt auf dieser, bei 976"""
        a = s.innen
        return a[0] + (x * 100 - 55) / 866 * (a[2] - a[0]), a[1] + (y * 100 - 54) / 1491 * (a[3] - a[1])

    def vieleck(s, p):
        q = np.stack(s.punktauf(*np.asarray(p, float).T), 1) * Z
        im = Image.new("L", (B, T))
        ImageDraw.Draw(im).polygon([tuple(x) for x in q], fill=1)
        return np.asarray(im, bool)

    def ist(s, *n): return np.isin(s.stoff, [S[i] for i in n])


# ---- In Steine schneiden
class Plan:
    """Sammelt, welche Fläche in Reihen welcher Breite liegt und wie lang ihre Steine sind"""

    def __init__(s): s.reihe, s.streifen, s.lang = np.zeros((T, B), np.int32), np.zeros((T, B), np.int32), [1.]

    def lege(s, wo, breite, laenge, d=None):
        """d: Abstand, nach dem die Reihen laufen; ohne ihn vom Rand der Fläche aus. breite None: eine einzige Reihe"""
        if wo.any():
            r = np.zeros((T, B), np.int32) if breite is None else np.floor((weite(wo) if d is None else d) / breite).astype(np.int32)
            s.reihe[wo] = r[wo]
            s.streifen[wo] = r[wo] + len(s.lang)
            s.lang += [laenge] * (int(r[wo].max()) + 1)

    def stuecke(s, wo, nummer, laenge):
        """Jedes Stück mit eigener Nummer für sich"""
        s.streifen[wo] = nummer[wo] + len(s.lang)
        s.lang += [laenge] * (int(nummer.max()) + 1)

    def rahmen(s, innen, aussen, laenge):
        """Ein Ring rund um die Karte: vier Seiten und in jeder Ecke ein Stein"""
        m, x, y = (RANDNAH >= innen) & (RANDNAH < aussen), XX / Z, YY / Z
        quer, hoch = (x < aussen, x >= W - aussen), (y < aussen, y >= H - aussen)
        for a in quer:
            s.lege(m & a & ~hoch[0] & ~hoch[1], None, laenge)
            for b in hoch:
                s.lege(m & a & b, None, 999)
        for b in hoch:
            s.lege(m & b & ~quer[0] & ~quer[1], None, laenge)

    def teile(s, runden=4, seed=0, streu=0.): return teile(s.streifen, np.array(s.lang, np.float32), runden, seed, streu)


def teile(streifen, laenge, runden, seed, streu):
    """Schneidet jede Reihe quer in Steine der Länge laenge[Reihe]. Liefert je Bildpunkt die Nummer seines Steins, 0: keiner.
    Entlang jeder Reihe wird der Weg gemessen und in gleiche Stücke geteilt, danach rücken die Steine noch ein paar Mal zurecht."""
    k = streifen[::Z, ::Z]
    nr = np.arange(k.size).reshape(k.shape)
    i, j, w = [], [], []
    for dy, dx, l in ((0, 1, 1.), (1, 0, 1.), (1, 1, 2 ** .5), (1, -1, 2 ** .5)):
        a = (slice(0, k.shape[0] - dy), slice(max(-dx, 0), k.shape[1] - max(dx, 0)))
        b = (slice(dy, None), slice(max(dx, 0), k.shape[1] - max(-dx, 0)))
        g = (k[a] == k[b]) & (k[a] > 0)
        i.append(nr[a][g]), j.append(nr[b][g]), w.append(np.full(g.sum(), l))
    netz = coo_matrix((np.concatenate(w), (np.concatenate(i), np.concatenate(j))), (k.size, k.size)).tocsr()
    stueck = connected_components(netz, False)[1]
    belegt = np.flatnonzero(k.ravel() > 0)
    erst = np.unique(stueck[belegt], return_index=True)[1]
    weg = dijkstra(netz, False, belegt[erst], min_only=True)
    r = np.random.default_rng(seed)
    versatz = r.random(stueck.max() + 1)[stueck[belegt]]
    schnitt = np.floor(weg[belegt] / laenge[k.ravel()[belegt]] + versatz * .5).astype(np.int64)
    voll = np.zeros(k.size, np.int64)
    voll[belegt] = np.unique(stueck[belegt].astype(np.int64) * 100000 + schnitt, return_inverse=True)[1] + 1
    z = trenne(voll.reshape(k.shape)).ravel()[belegt] - 1  # gleich weit, aber auf zwei Armen
    y, x = np.divmod(belegt, k.shape[1])
    q = np.stack([x, y, stueck[belegt] * 1e5], 1).astype(np.float64)  # die dritte Achse hält die Stücke auseinander
    wenige = (x + y) % 2 == 0  # zum Zurechtrücken genügt die Hälfte der Bildpunkte
    q2, z2 = q[wenige], z[wenige]
    for runde in range(runden):
        n = np.bincount(z2)
        da = n > 0
        m = np.stack([np.bincount(z2, q2[:, c]) for c in range(3)], 1)[da] / n[da][:, None]
        m[:, 2] = np.round(m[:, 2] / 1e5) * 1e5
        if streu and runde == runden - 1:
            m[:, :2] += r.normal(0, streu, (len(m), 2))
        baum = cKDTree(m)
        if runde < runden - 1:
            z2 = baum.query(q2)[1]
    voll[belegt] = baum.query(q)[1] + 1
    if Z == 1:
        return trenne(voll.reshape(k.shape))
    # Fein: Im Inneren eines Steins ist schon alles klar, nur entlang der Kanten sucht jeder Bildpunkt der großen Karte noch einmal selbst
    voll = voll.reshape(k.shape).astype(np.int32)
    klar = (nd.maximum_filter(voll, 3) == nd.minimum_filter(voll, 3)) & (voll > 0)
    gross = lambda a: np.repeat(np.repeat(a, Z, 0), Z, 1)
    aus = np.where(gross(klar), gross(voll), 0).ravel()
    stk = np.full(k.size, -1, np.int64)
    stk[belegt] = stueck[belegt]
    stk = gross(stk.reshape(k.shape))
    stk[gross(k) != streifen] = -1
    offen = (stk < 0) & (streifen > 0)
    ix = naechster(stk >= 0)
    ersatz = stk[ix]
    gut = offen & (streifen[ix] == streifen)
    stk[gut] = ersatz[gut]
    p = np.flatnonzero((stk.ravel() >= 0) & (aus == 0))
    yy, xx = np.divmod(p, B)
    aus[p] = baum.query(np.stack([xx / Z, yy / Z, stk.ravel()[p] * 1e5], 1))[1] + 1
    return trenne(aus.reshape(T, B))


def trenne(a):
    """Gibt jedem zusammenhängenden Stück gleicher Nummer eine eigene; 0 bleibt"""
    nr = np.arange(a.size).reshape(a.shape)
    i, j = [], []
    for u, v in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1], np.s_[1:])):
        g = (a[u] == a[v]) & (a[u] > 0)
        i.append(nr[u][g]), j.append(nr[v][g])
    i, j = np.concatenate(i), np.concatenate(j)
    s = connected_components(coo_matrix((np.ones(len(i), np.int8), (i, j)), (a.size, a.size)), False)[1].reshape(a.shape)
    s[a == 0] = -1
    return dichte(s + 1)


def dichte(a):
    """Nummern ohne Lücken, 0 bleibt 0"""
    da = np.zeros(a.max() + 1, bool)
    da[a.ravel()] = True
    da[0] = False
    return np.where(da, np.cumsum(da), 0)[a]


def raeume(stein, flaeche, klein):
    """Krümel mit weniger als klein Bildpunkten (bei 976) gehen im Nachbarn derselben Fläche auf"""
    weg = (np.bincount(stein.ravel()) < klein * Z * Z)[stein] & (stein > 0)
    ix = naechster(~weg & (stein > 0))
    neu = stein.copy()
    neu[weg] = np.where(flaeche[ix] == flaeche, stein[ix], 0)[weg]
    return dichte(neu)


class Steine:
    """Was man je Stein wissen muss: was er zeigt (art), in welcher Reihe er liegt, seine Mitte und ein paar Zufallszahlen"""

    def __init__(s, stein, art, reihe, seed=3):
        f = stein.ravel()
        s.karte, s.n = stein, int(stein.max()) + 1
        n = np.maximum(np.bincount(f, minlength=s.n), 1)
        s.erst = np.zeros(s.n, np.int64)
        s.erst[f[::-1]] = np.arange(f.size)[::-1]
        s.art, s.reihe = art.ravel()[s.erst], reihe.ravel()[s.erst]
        s.x, s.y = (np.bincount(f, a.ravel(), s.n) / n / Z for a in (XX, YY))
        r = np.random.default_rng(seed)
        s.z, s.g = r.random((s.n, 6)).astype(np.float32), r.normal(0, 1, (s.n, 6)).astype(np.float32)


def fugen(stein, breite, rund=1.2):
    """Abstand jedes Bildpunkts von der Kante seines Steins, in Punkten bei 976, negativ in der Fuge; breite je Stein"""
    k = np.zeros(stein.shape, bool)
    a = stein[:, 1:] != stein[:, :-1]
    k[:, 1:] |= a
    k[:, :-1] |= a
    a = stein[1:] != stein[:-1]
    k[1:] |= a
    k[:-1] |= a
    m = nd.gaussian_filter(((weite(~k) > breite[stein] / 2) & (stein > 0)).astype(np.float32), rund * Z) > .5
    return (weite(m) - weite(~m)).astype(np.float32)


# ---- Farben
@functools.cache
def _reihe(liste): return np.stack([hexf(c) for c in liste])


def von(liste, t):
    """Farben entlang einer Reihe, t von 0 bis 1"""
    p = _reihe(tuple(liste))
    if len(p) == 1:
        return np.repeat(p, len(t), 0)
    t = np.clip(t, 0, 1) * (len(p) - 1)
    i = np.minimum(t.astype(int), len(p) - 2)
    return p[i] + (p[i + 1] - p[i]) * (t - i)[:, None]


def aus(liste, z):
    """Je Stein eine der Farben, z von 0 bis 1 sagt, welche"""
    p = _reihe(tuple(liste))
    return p[np.minimum((z * len(p)).astype(int), len(p) - 1)]


def neigung(h, kraft):
    """Höhe in Punkten bei 976 → wie schräg die Fläche liegt"""
    gy, gx = np.gradient(h)
    return gx * Z * kraft, gy * Z * kraft


def normale(nx, ny):
    l = 1 / np.sqrt(nx * nx + ny * ny + 1)
    return nx * l, ny * l, l


def fertig(f): return Image.fromarray((np.clip(f, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
