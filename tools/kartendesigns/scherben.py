"""Kartendesign „Scherben“: die klassischen Karten aus zerbrochenen, glasierten Kacheln in weißem Mörtel (Trencadís), wie bei Antoni Gaudí in Barcelona.

    python tools/kartendesigns/scherben.py                 schreibt vendor/cards-scherben
    python tools/kartendesigns/scherben.py ORDNER [KARTE oder MONAT …]  zeichnet zur Probe nur dorthin; mit Z=1 davor viel schneller

Große Stücke, wenige klare Farben auf Sonnengelb. Um jede Figur läuft eine kräftige Kontur aus schmalen, dunkelblauen Stücken, überall gleich breit und dicht gesetzt: An ihr
erkennt man die Formen auch klein am Tisch, darum nie dünner machen. Linien der Vorlage, die nur füllen (Nadeln, Adern, Rinde), sind hier die weißen Fugen zwischen den Scherben;
was eine Figur ausmacht (Gesichter, Blütenblätter, Schrift), bleibt dunkelblau. Gelbes ist weiß oder orange, sonst verschwände es im Grund. Der Grund ist gebrochen wie
Kacheln: immer gerade durch. Zeichnungen und Werkzeug in legen.py.
Nach den Karten von Louie Mantia, bearbeitet von すけじょ (CC BY-SA 4.0). Braucht numpy, scipy, pillow und playwright (Python).
"""
from legen import *
from werkstoff import aufruf

INNEN = (30, 30, 946, 1570)
BLAU, MOERTEL = ["#14285f", "#1a3272", "#102152"], "#f4f0e6"
GRUEN = ["#0d6f5c", "#128a6c", "#1da684", "#35b897", "#0f7c74"]
# Stoff → Farben der Scherben
STOFF = {
    "grund": ["#f7c02c", "#fbcf45", "#f4b01f", "#ffd75e", "#f6b933", "#f9c838"], "nadel": GRUEN, "blatt": ["#1a9a5a", "#27b36c", "#128049", "#4cc585"], "weide": ["#4f9e2f", "#6db83c", "#3c8730", "#8fce55"],
    "huegel": ["#0f7c74", "#16938a", "#0b6660", "#2cae9f"], "holz": ["#a4562c", "#8a4322", "#bd6c3a", "#96502e"], "stiel": ["#a8d86a", "#bfe388"], "knospe": ["#ee7a1c", "#f28f2c"],
    "sonne": ["#d92a1c", "#e63b22", "#c81f1c", "#ee5228"], "himmel": ["#d92a1c", "#e63b22", "#c81f1c", "#ee5228"], "mond": ["#ffffff", "#f7f9fb", "#eef3f8", "#fffdf4"], "wolke": ["#d92a1c", "#e63b22", "#ee5228"], "band": ["#d3202a", "#e02f2c", "#c41a26"],
    "rot": ["#e0281f", "#ee4a2c", "#d01f22"], "kopf": ["#d92a1c", "#e63b22"], "gelb": ["#ffffff", "#fdf6e0"], "rosa": ["#ff9cc0", "#ffb6d0", "#f985ae"], "lila": ["#7a4fc8", "#9068d8", "#6a40b6"], "orange": ["#f0781a", "#f58c2a", "#e8690f"],
    "wasser": ["#7fd6ea", "#a8e6f2", "#5cc4de"], "gruen": ["#2fae62", "#47c27a", "#22964f"], "feder": ["#ffffff", "#fbfcfc", "#f6fafc", "#a9cdea", "#d3e6f5", "#ffffff", "#bfdaf0"], "gefieder": ["#1f58b8", "#2d6fd0", "#1a479c", "#4a90dc"],
    "schnabel": ["#ee7a1c", "#f28f2c"], "vorhang": ["#6a40b6", "#7a4fc8", "#8a60d4"], "seil": ["#d9a05a", "#c88a44"], "tuch": ["#ffffff", "#f6fafc"], "haut": ["#ffe9d2", "#fff3e4"], "schirm": ["#ffffff", "#f3e4c4"], "stein": ["#6f86a8", "#8aa0be", "#5a7092"],
    "gras": ["#f0902c", "#f5a548"], "boden": ["#f0902c", "#f5a548", "#e87f20"], "schale": ["#c41a26", "#d3202a", "#e02f2c"], "planke": ["#e8c9a0", "#f2dcbc", "#dcb888"], "sturm": ["#1f4a9c", "#2d62b8", "#183c84"], "glut": ["#e0281f", "#ee4a2c", "#d01f22"],
    "strahl": ["#ffffff", "#ffe9b0"],
}
LILA = ["#6a40b6", "#7a4fc8", "#5c34a6"]
RAND = ["#1b86a8", "#25a0bd", "#16708f", "#3fb6c9"]
FUELLT = ("nadel", "blatt", "weide", "huegel", "holz", "feder", "gefieder", "kopf", "schnabel", "planke", "seil", "schirm")  # Linien darin werden zu Fugen
GROB = ("grund", "sonne", "himmel", "mond", "band", "boden", "vorhang", "glut", "sturm")  # gebrochen wie Kacheln, alles andere in Stücken entlang der Form
KONTUR, ZUG, SCHRIFT, PUNKT, RAND_, HALM, BLITZ = 200, 201, 202, 203, 204, 205, 206
BREIT, SCHMAL = 23, 15  # Kontur um große und um kleine Formen, in Punkten bei 976


def male(k):
    a = Karte(k, INNEN)
    stoff = a.stoff.copy()
    linie = a.linie
    fuellt, figur = np.isin(a.nah, [S[n] for n in FUELLT if (n, a.monat) != ("blatt", 10)]), stoff > S["grund"]

    # Linien zwischen zwei verschiedenen Stoffen trennen sie, die übrigen werden zu Fugen oder bleiben als Zug in der Figur
    n = a.nah
    grenze = np.zeros((T, B), bool)
    grenze[:, 1:] |= n[:, 1:] != n[:, :-1]
    grenze[1:] |= n[1:] != n[:-1]
    trennt = linie & (weite(~(grenze & linie)) < 11)
    am_grund = weite(stoff != S["grund"]) < 1.5
    frei = linie & (a.weg > (34 if a.monat in (1, 11) else 15))
    if k == "01-hikari":
        beine = a.vieleck([(3.45, 10.35), (3.55, 11.9), (2.6, 13.1), (2.6, 14), (4.0, 13.6), (3.95, 14.4), (4.4, 15.1), (5.6, 14.4), (5.3, 13.9), (5.2, 11), (4.45, 10.4)])
        spitze = a.vieleck([(2.55, 3.4), (4.9, 2.9), (4.9, 3.5), (2.55, 4.7)])
        frei = linie & beine
        stoff[linie & spitze] = S["schnabel"]
        linie = linie & ~spitze
        trennt &= ~spitze

    # Nummerierte Flächen; was Fuge wird, wächst der nächsten zu
    flaeche, anzahl = np.zeros((T, B), np.int32), 0
    for i in np.unique(stoff[figur]):
        if STOFFE[i] not in GROB:
            l, c = nd.label(weite(stoff == i) > 1.5)
            l[(np.bincount(l.ravel()) < 90 * Z * Z)[l]] = 0
            flaeche = np.where(l > 0, l + anzahl, flaeche)
            anzahl += c
    # Wo zwei große Blätter aneinanderstoßen, bleibt die Linie, sonst verschmelzen sie
    gross = np.bincount(flaeche.ravel()) > 1500 * Z * Z
    gross[0] = False
    ix = naechster(flaeche > 0)
    n = np.where(gross[flaeche[ix]] & (stoff[ix] == S["blatt"]), flaeche[ix], 0)
    grenze[:] = False
    grenze[:, 1:] |= (n[:, 1:] != n[:, :-1]) & (n[:, 1:] > 0) & (n[:, :-1] > 0)
    grenze[1:] |= (n[1:] != n[:-1]) & (n[1:] > 0) & (n[:-1] > 0)
    blattrand = linie & (weite(~(grenze & linie)) < 8)
    weg = linie & fuellt & ~trennt & ~frei & ~blattrand & (a.nah != S["huegel"])
    if a.monat in (1, 11):  # Nadeln ragen über den Zweig hinaus: Er bekommt einen ruhigen Umriss
        zweig = (a.ist("nadel", "knospe", "weide")) | (linie & np.isin(a.nah, [S["nadel"], S["weide"], S["knospe"]]))
        kern = weite(zweig) >= 8
        zweig &= weite(~kern) < 8.5
        weg &= zweig | ~np.isin(a.nah, [S["nadel"], S["weide"], S["knospe"]])
        rest = a.ist("nadel", "weide") & ~zweig
        stoff[rest] = S["grund"]
        linie = linie & ~(np.isin(a.nah, [S["nadel"], S["weide"]]) & ~zweig & ~frei)
    ix = naechster(flaeche > 0)
    zu = (weg | ((stoff > S["grund"]) & (flaeche == 0) & ~np.isin(stoff, [S[x] for x in GROB])))
    stoff[zu], flaeche[zu] = stoff[ix][zu], flaeche[ix][zu]

    art = np.where(stoff > 0, stoff, S["grund"]).astype(np.uint8)
    art[linie & (stoff == 0) & ~frei] = ZUG
    art[linie & trennt & (stoff == 0)] = KONTUR
    halm = linie & (a.nah == S["huegel"]) & ~trennt & ~am_grund & (weite(stoff != S["grund"]) > 14)
    art[halm] = HALM
    art[linie & (a.nah == S["sturm"]) & ~trennt] = BLITZ
    # Die Kontur: ein Band um jede Figur, in den Grund hinein. Kleine Formen bekommen ein schmaleres, sonst bliebe zwischen ihnen nichts übrig
    innen = (stoff > S["grund"]) & a.drin
    d, ix = nd.distance_transform_edt(~innen, return_indices=True)
    l, c = nd.label(innen | (linie & ~frei & ~am_grund))
    dick = np.asarray(nd.maximum(weite(innen), l, range(c + 1)))
    breite = np.where(dick < 19, SCHMAL, BREIT)[l[tuple(ix)]]
    aussen = (art == S["grund"]) | (linie & (stoff == 0) & am_grund)
    art[aussen & (d / Z < breite) & a.drin] = KONTUR
    art[frei & (stoff == 0)] = KONTUR
    duenn = weite(~(frei & a.drin)) < (4.5 if k == "01-hikari" else 2.5)
    art[duenn & (art == S["grund"])] = KONTUR
    art[a.schrift | (a.ist("band") & (weite(~a.schrift) < 3))] = SCHRIFT
    art[a.punkt | ((art == S["grund"]) & (weite(~a.punkt) < 2.5))] = PUNKT
    if k == "01-hikari":
        x, y = a.punktauf(1.95, 4.62)
        art[np.hypot(XX / Z - x, YY / Z - y) < 11] = ZUG
    art[~a.drin] = RAND_

    p = Plan()
    for n, lang in ((KONTUR, 44), (ZUG, 34), (SCHRIFT, 40), (PUNKT, 99), (HALM, 44), (BLITZ, 44)):
        p.lege(art == n, None, lang)
    klein = np.bincount(flaeche.ravel(), minlength=anzahl + 1) < 3400 * Z * Z  # bleibt ein Stück
    for i in np.unique(art[art < 64]):
        if STOFFE[i] not in GROB:
            for welche, lang in ((klein, 999), (~klein, 46)):
                p.stuecke((art == i) & (flaeche > 0) & welche[flaeche], flaeche, lang)
    p.rahmen(0, 30, 46)
    k_ = p.teile(3, 4, 2.)
    for n, g in (("grund", 82), ("sonne", 66), ("himmel", 70), ("mond", 74), ("band", 84), ("boden", 70), ("vorhang", 60), ("glut", 76), ("sturm", 76)):
        m = brich(art == S[n], g, 5 + S[n])
        k_ = np.where(m > 0, m + k_.max() + 1, k_)
    st = Steine(raeume(trenne(dichte(k_)), art, 150), art, p.reihe)
    eng, getoent = np.isin(st.art, [KONTUR, ZUG, SCHRIFT]), np.isin(st.art, [S["band"], S["glut"], S["sturm"], SCHRIFT, BLITZ])
    d = fugen(st.karte, np.where(eng | (st.art == BLITZ), 2.6, 5.0 * (.8 + .4 * np.random.default_rng(12).random(st.n))))

    F, ton = np.zeros((st.n, 3), np.float32), np.random.default_rng(31).random(anzahl + 1)[flaeche.ravel()[st.erst]] * .7 + st.z[:, 0] * .3  # jedes Blatt, jede Feder in einem Ton
    for n, farben in (STOFF | ({"orange": STOFF["feder"]} if k == "08-tane" else {})).items():  # Gänse in Orange verschwänden im Gelb
        m = st.art == S[n]
        F[m] = aus(LILA if n == "band" and a.monat in (6, 9, 10) else farben, st.z[:, 0] if n in GROB else ton)[m]
    F[eng] = aus(BLAU, st.z[:, 0])[eng]
    F[st.art == PUNKT] = hexf("#ffffff")
    for n, farben in ((HALM, ["#ffe9a8", "#fff4cf", "#f7dc8a"]), (BLITZ, ["#fbcf45", "#ffd75e", "#f7c02c"])):
        F[st.art == n] = aus(farben, st.z[:, 0])[st.art == n]
    F[st.art == RAND_] = aus(RAND, st.z[:, 0])[st.art == RAND_]
    F *= (1 + st.g[:, 3] * .03)[:, None]
    return fertig(licht(st, d, F, eng, getoent, (st.art == RAND_) & (st.z[:, 1] < .24)))


def brich(wo, groesse, seed):
    """Bricht eine Fläche wie Kacheln: erst grobe Stücke, von denen die meisten noch einmal durchbrechen, immer gerade"""
    aus_ = np.zeros((T, B), np.int64)
    if not wo.any():
        return aus_
    r = np.random.default_rng(seed)
    q = r.random((4 * int(W * H / groesse ** 2), 2)) * [W, H]
    baum, tot, behalten = cKDTree(q), np.zeros(len(q), bool), []
    for i in range(len(q)):
        if not tot[i]:
            behalten.append(i)
            tot[baum.query_ball_point(q[i], groesse * .78)] = True
    q = q[behalten]
    yy, xx = np.nonzero(wo)
    y, x = yy / Z, xx / Z
    z = cKDTree(q).query(np.stack([x, y], 1))[1]
    w, bricht, noch = r.random(len(q)) * np.pi, r.random(len(q)) < .88, r.random(len(q)) < .4
    w2 = w + np.pi / 2 + r.normal(0, .35, len(q))
    seite = lambda w: (x - q[z, 0]) * np.cos(w[z]) + (y - q[z, 1]) * np.sin(w[z]) > 0
    eins = seite(w) & bricht[z]
    aus_[yy, xx] = z * 4 + eins + 2 * (seite(w2) & eins & noch[z]) + 1
    return aus_


def licht(st, d, F, eng, getoent, bemalt):
    """Glasur: glatt, glänzend, an der Bruchkante sieht man den Ton darunter"""
    k = st.karte
    gx, gy = neigung(1 - np.exp(-np.maximum(d, 0) / 2.2), 1.1)
    ux, uy = neigung(rausch(46, 3) * 26, .30)
    nx, ny, nz = normale(-gx + ux + (st.g[:, 0] * .035)[k], -gy + uy + (st.g[:, 1] * .035)[k])
    schein = (.62 + .38 * np.clip(-.42 * nx - .58 * ny + .70 * nz, 0, 1) / .70)[..., None]
    w = -(.6 * nx + .8 * ny)
    spiegel = (stufe(.10, .17, w) * (1 - stufe(.27, .36, w)))[..., None] * np.where(eng, .12, .30)[k][..., None]
    f = F[k] * schein * (1 + .07 * (rausch(20, 14, 3) - .5))[..., None]
    f += (1 - f) * spiegel
    bruch = ((1 - stufe(.5, 1.5, d)) * np.where(eng, 0, .55)[k])[..., None]
    f = f * (1 - bruch) + hexf("#efe2cb") * bruch
    qx, qy = XX / Z - st.x[k], YY / Z - st.y[k]  # kleine blaue Blüten auf manchen Kacheln im Rand
    r, winkel = np.hypot(qx, qy), np.arctan2(qy, qx)
    bluete = (r < 11 * np.abs(np.cos(2 * winkel)) ** .6) & (r > 2.5)
    f = np.where(bemalt[k][..., None], np.where(bluete[..., None], hexf("#1c4fb0"), hexf("#fbfaf4")) * schein, f)
    fuge = hexf(MOERTEL) * (.93 + .12 * rausch(3, 9))[..., None]
    fuge *= (1 - .30 * nd.gaussian_filter(np.roll((d > 0).astype(np.float32), (round(1.8 * Z), round(1.2 * Z)), (0, 1)), 1.1 * Z))[..., None]
    fuge = np.where(getoent[k][..., None], fuge * .22 + F[k] * .55, fuge)  # unter Schrift und Blitzen ist er getönt, sonst sähe man sie nicht
    fuge = np.where(eng[k][..., None], fuge * .35 + hexf(BLAU[0]) * .5, fuge)  # zwischen den Stücken der Kontur steht kaum Mörtel
    return fuge + (f - fuge) * stufe(-.35, .35, d)[..., None]


QUELLEN = """Kartendesign „Scherben“: 48 WebP-Dateien (dazu klein/), zerbrochene Kacheln in weißem Mörtel wie bei Antoni Gaudí

Urheber:  Louie Mantia; bearbeitet von すけじょ (Fassungen "Alt"); für diese App Stück für Stück als Mosaik nachgelegt und neu gefärbt
Lizenz:   Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0), wie die Vorlage
          https://creativecommons.org/licenses/by-sa/4.0/
Vorlagen: vendor/cards-mantia, Quellen dort in SOURCES.txt
Quelle:   erzeugt mit hanafuda/tools/kartendesigns/scherben.py
"""
if __name__ == "__main__":
    aufruf("scherben", male, QUELLEN, 76, guete_klein=62)
