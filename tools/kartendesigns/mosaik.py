"""Kartendesign „Mosaik“: die klassischen Karten, gelegt aus farbigem Glas und Blattgold wie in den Kirchen von Ravenna.

    python tools/kartendesigns/mosaik.py                 schreibt vendor/cards-mosaik
    python tools/kartendesigns/mosaik.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin; mit Z=1 davor viel schneller

Wie ein echtes Mosaik besteht jede Karte aus rund 10 000 einzelnen Steinen: Jede Linie ist eine eigene Reihe, und die Flächen füllen sich in Reihen, die dem Umriss
folgen, auch der Grund. Darum fließt das Blau wie Wellen um die Figuren, am hellsten gleich neben ihnen. Jeder Stein liegt ein wenig anders geneigt und hat seinen
eigenen Ton. Gold ist Blattgold unter Glas: hell, wo es das Licht spiegelt, sonst braun. Zeichnungen und Werkzeug in legen.py.
Nach den Karten von Louie Mantia, bearbeitet von すけじょ (CC BY-SA 4.0). Braucht numpy, scipy, pillow und playwright (Python).
"""
from legen import *
from werkstoff import aufruf

INNEN = (50, 50, 926, 1550)
GOLD = None
GRUEN = ["#7fc46a", "#b7da6c"]
# Stoff → Farben vom Rand zur Mitte, über wie viele Reihen, Farben seiner Linien. GOLD: Blattgold
STOFF = {
    "nadel": (["#0d5a4c", "#14806a", "#2aa583"], 2.2, GRUEN), "knospe": (GOLD, 1, GRUEN), "blatt": (["#0e6648", "#1a8f5e", "#45b676"], 2.6, ["#8fcf62", "#c0e072"]), "weide": (["#1f6a3e", "#3f9648", "#7fbd50"], 2.2, ["#c4dc5e", "#e4ec86"]),
    "huegel": (["#0c4f52", "#137a74", "#2aa08e", "#3fb79c"], 4, ["#cfd46a", "#ece79a"]), "holz": (["#5e2f1c", "#8f5430", "#bd7c48"], 2.4, ["#1d0e12", "#33191a"]), "stiel": (["#8ac65c", "#c0e084"], 1.5, ["#0e3a2c", "#14503a"]),
    "sonne": (["#8e0f1c", "#c21820", "#e02a22", "#f0502a", "#f58a34", "#fbb040"], 30, GOLD), "mond": (["#eec56a", "#fbe6ac", "#fff6dc", "#fffdf6"], 9, GOLD), "himmel": (["#f79a3a", "#ea4c28", "#cf2220", "#b2161f", "#98101e"], 9, GOLD),
    "wolke": (["#b3121f", "#dc2c26", "#f2622e"], 3.5, GOLD), "band": (["#8f0f1c", "#b5161f", "#cf2224"], 5, GOLD), "schale": (["#8a0e1a", "#b5161f", "#dc3128"], 5, GOLD),
    "rot": (["#cf1622", "#ee2f2c", "#ff6a3c"], 2.2, ["#3a0612", "#520a1a"]), "kopf": (["#c2161f", "#ea2f26", "#f6602f"], 2.5, ["#0b1233", "#16204f"]), "rosa": (["#f0719f", "#ffa3c2", "#ffd9e6"], 2.2, ["#5a0f38", "#741747"]),
    "lila": (["#7044c4", "#9a74e2", "#c8adf6"], 2.4, ["#1b0f45", "#2a1a62"]), "gelb": (["#f8ae20", "#ffd23c", "#fff09a"], 2.2, ["#4a2208", "#66300c"]), "orange": (["#ec7a18", "#ff9f2e", "#ffc868"], 3.4, ["#431605", "#5e240a"]),
    "gruen": (["#23884a", "#4fb862", "#a4de82"], 3, ["#08301f", "#0e4229"]), "wasser": (["#54c4dc", "#a8ecf2", "#e6fbfa"], 2.4, ["#1a559c", "#236bb4"]), "feder": (["#f0f5f7", "#fdfbf4", "#fffef8"], 1.4, ["#0b1233", "#16204f"]),
    "gefieder": (["#26387a", "#3f58a6", "#6f8fd0"], 2.2, ["#0b1233", "#16204f"]), "schnabel": (GOLD, 1, GOLD), "haut": (["#f6d6b4", "#ffeeda"], 1.5, ["#2a1020", "#3a1828"]), "schirm": (["#8a5a1c", "#d89a34", "#f6cf70"], 2, ["#1c1030", "#2c1a48"]),
    "vorhang": (["#4a2b90", "#6a48b8", "#8a68d4"], 5, GOLD), "tuch": (["#e6ebf2", "#fdfbf4"], 1.5, GOLD), "seil": (["#8a5a20", "#c48a38"], 1.5, ["#2a1408", "#3a1c0c"]), "stein": (["#4a4c74", "#74779e", "#a9acc8"], 4, ["#171a3a", "#22264c"]),
    "gras": (GOLD, 1, ["#e0b84a", "#f4da80"]), "boden": (GOLD, 1, GRUEN), "planke": (GOLD, 1, ["#3a1a08", "#52260c"]), "strahl": (GOLD, 1, ["#a01620", "#c42626"]),
    "sturm": (["#131a46", "#1e2c6c", "#33498f"], 2.6, GOLD), "glut": (["#a81420", "#cc2420", "#e2402a"], 6, GOLD),
}
BANDLILA = ["#3b1f80", "#5532a6", "#6f49c4"]
FREI, FREIGRUEN, SCHRIFT, PUNKT, ZART, RAND1, RAND2, RAND3, LINIE = 200, 201, 202, 203, 204, 205, 206, 207, 64  # was es außer Stoffen gibt; LINIE + Stoff: seine Linien
WEIT = {"nadel": 34, "knospe": 34, "weide": 34, "himmel": 99, "mond": 99, "sturm": 99, "glut": 99, "gefieder": 34}  # so weit weg gehört eine Linie noch zum Stoff
BREIT = {"band": 12, "sonne": 14, "mond": 13, "himmel": 13, "vorhang": 12, "glut": 12, "knospe": 11, "schnabel": 12, "boden": 13, "huegel": 11, "planke": 12}


def male(k):
    a = Karte(k, INNEN)
    art = a.stoff.copy()
    grenze = np.full(len(STOFFE), 15.)
    for n, w in WEIT.items():
        grenze[S[n]] = w
    frei = a.linie & (a.weg > grenze[a.nah])
    art[a.linie] = a.nah[a.linie] + LINIE
    pflanze = a.monat in (2, 3, 4, 5, 7, 9, 10, 12)
    art[frei] = FREIGRUEN if pflanze else FREI
    if k == "01-hikari":
        beine = a.vieleck([(3.45, 10.35), (3.55, 11.9), (2.6, 13.1), (2.6, 14), (4.0, 13.6), (3.95, 14.4), (4.4, 15.1), (5.6, 14.4), (5.3, 13.9), (5.2, 11), (4.45, 10.4)])
        spitze = a.vieleck([(2.55, 3.4), (4.9, 2.9), (4.9, 3.5), (2.55, 4.7)])
        art[a.linie & beine] = FREI
        art[a.linie & spitze] = S["schnabel"]
        art[frei & ~beine & ~spitze] = S["nadel"] + LINIE
        fein = weite(a.ist("feder") | a.linie) > 13  # Linien mitten im Gefieder sind heller als der Umriss
        art[(art == S["feder"] + LINIE) & fein] = ZART
    if k == "07-tane":
        art[frei & a.vieleck(FIGUREN["eber"][1])] = FREI
    if k == "11-hikari":
        art[frei & a.vieleck([(4.4, 5.3), (5.6, 5.3), (5.7, 7.2), (4.4, 7.2)])] = S["schirm"] + LINIE  # der Hut des Dichters
    art[a.schrift], art[a.punkt] = SCHRIFT, PUNKT
    grund = art == S["grund"]
    for n in (FREI, FREIGRUEN, PUNKT):  # dünne Linien bekommen Platz für einen Stein
        art[grund & (weite(art != n) < 2.2)] = n
    art[a.ist("band") & (weite(~a.schrift) < 1.2)] = SCHRIFT
    for von_, bis, n in ((0, 20, RAND1), (20, 38, RAND2), (38, 51, RAND3)):
        art[(RANDNAH >= von_) & (RANDNAH < bis)] = n
    art[~a.drin & (RANDNAH >= 38)] = RAND3

    p, aussen = Plan(), ~a.drin | (RANDNAH < 51)
    for n in np.unique(art):
        wo = art == n
        if n == S["grund"]:
            p.lege(wo, 12.5, 13, weite(wo | aussen))
        elif n < LINIE:
            b = BREIT.get(STOFFE[n], 10)
            p.lege(wo, b, b + 1.5, weite(wo | aussen) if STOFFE[n] in ("sonne", "himmel", "boden") else None)
        elif n not in (RAND1, RAND2, RAND3):
            p.lege(wo, None, 11 if n in (FREI, FREIGRUEN, SCHRIFT) else 12)
    p.rahmen(0, 20, 19), p.rahmen(20, 38, 18), p.rahmen(38, 51, 13)
    st = Steine(raeume(p.teile(), art, 34), art, p.reihe)
    d = fugen(st.karte, 2.3 * (.8 + .5 * np.random.default_rng(2).random(st.n)), 1.1)

    F, au, hell = np.zeros((st.n, 3), np.float32), np.zeros(st.n, bool), np.full(st.n, .26, np.float32)
    R, g, z = st.reihe, st.g[:, 2], st.z[:, 0]
    def setze(n, farben, t):
        m = st.art == n
        if farben is GOLD:
            au[m] = True
        else:
            F[m] = von(farben, t)[m]
    for n, (farben, tief, linie) in STOFF.items():
        setze(S[n], BANDLILA if n == "band" and a.monat in (6, 9, 10) else farben, R / tief + g * (.05 if tief > 20 else .16))
        setze(S[n] + LINIE, linie, z)
    setze(S["grund"], ["#37c0ca", "#2291c2", "#1b5aa8", "#173f8c", "#132f74", "#102563"], (R + g * .7) / 9)
    setze(ZART, ["#4b6cb0", "#6f93cc"], z), setze(RAND2, ["#a3141f", "#c8242a"], z), setze(FREIGRUEN, ["#8fcf62", "#c0e072"], z)
    au |= np.isin(st.art, [FREI, SCHRIFT, PUNKT, RAND1, RAND3]) | ((st.art == S["grund"]) & (st.z[:, 1] < .028) & (R > 2) & (a.art != "tanzaku"))
    F *= (1 + st.g[:, 3] * .07)[:, None]
    F[au] = hexf("#f8c44c")
    hell[np.isin(st.art, [S[n] for n in ("rot", "gelb", "orange", "rosa", "lila")])] = .36
    hell[np.isin(st.art, [S["feder"], ZART, FREI, FREIGRUEN, SCHRIFT, S["haut"], S["tuch"]])] = .42
    st.g[np.isin(st.art, [RAND1, RAND3]), :2] *= .55
    return fertig(np.clip(licht(st, d, F, au, hell), 0, 1) ** .86)  # etwas heller, sonst wirkt es klein am Tisch düster


def licht(st, d, F, au, hell):
    """Glas ist ein wenig gewölbt und voller Schlieren, Gold spiegelt das Fenster, und die Fugen nehmen etwas von der Farbe daneben an"""
    k, kipp = st.karte, st.g[:, :2] * .16
    gx, gy = neigung(1 - np.exp(-np.maximum(d, 0) / 3.2), 1.5)
    ux, uy = neigung((rausch(9, 5) - .5) * 5, .5)
    nx, ny, nz = normale(-gx + ux + kipp[:, 0][k], -gy + uy + kipp[:, 1][k])
    schein = np.clip(-.42 * nx - .58 * ny + .70 * nz, 0, 1) / .70
    blitz = np.clip(-.30 * nx - .42 * ny + .857 * nz, 0, 1) ** 60
    f = F[k] * (.45 + .55 * schein)[..., None] * (1 + .10 * (rausch(4, 6) - .5))[..., None]
    w = .6 * nx + .8 * ny
    s = .34 + .62 * stufe(.10, -.38, w) + .55 * np.exp(-((w + .27) / .10) ** 2)
    gold = 1 - np.exp(-np.array([1, .74, .30], np.float32) ** (1 + .9 * np.exp(-s * 2.2))[..., None] * s[..., None] * 1.75)
    m = au[k][..., None]
    f = np.where(m, gold, f) + blitz[..., None] * np.where(m, .5, .30) * np.array([1, .97, .9], np.float32)
    fuge = (hexf("#15162a") * .72 + F[k] * hell[k][..., None]) * (.8 + .5 * rausch(3, 9))[..., None]
    fuge *= (1 - .45 * nd.gaussian_filter(np.roll((d > 0).astype(np.float32), (2 * Z, Z), (0, 1)), Z))[..., None]
    return fuge + (f - fuge) * stufe(-.35, .35, d)[..., None]


QUELLEN = """Kartendesign „Mosaik“: 48 WebP-Dateien (dazu klein/), Glassteine und Blattgold wie in den Kirchen von Ravenna

Urheber:  Louie Mantia; bearbeitet von すけじょ (Fassungen "Alt"); für diese App Stein für Stein als Mosaik nachgelegt und neu gefärbt
Lizenz:   Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0), wie die Vorlage
          https://creativecommons.org/licenses/by-sa/4.0/
Vorlagen: vendor/cards-mantia, Quellen dort in SOURCES.txt
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/mosaik.py
"""
if __name__ == "__main__":
    aufruf("mosaik", male, QUELLEN, 66, guete_klein=45)
