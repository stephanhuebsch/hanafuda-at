# Kartendesign „Gold“ aus den Karten von Louie Mantia (vendor/cards-mantia, CC BY-SA 4.0): python3 tools/gold/gold.py [ORDNER karte…]
#
# Goldschmiedearbeit mit durchscheinendem Email (Cloisonné, shippō): Alles Dunkle ist getriebenes Gold mit echtem Licht auf jeder Wölbung, jede Linie ein Steg
# aus Golddraht. Dazwischen liegt farbiges Glas über einem gravierten Grund (Guilloche). Große gelbe Flächen sind mit Blattgold belegt, Weißes am
# Kranich und am Dichter ist Perlmutt.
#
#  - Ohne Ordner entsteht das ganze Deck in vendor/cards-gold (groß, klein/, Vorschaustreifen, rueckseite.webp, glitzer.svg), mit Ordner nur die genannten Karten.
#  - Das Papier bleibt durchsichtig. Darunter legt die App eine holografische Folie (.design-gold in style.css), die in der Großansicht mit dem Neigen
#    der Karte schillert. Ein dunkler Saum hält alles Gold davon ab, auch die feinsten Nadeln.
# Braucht numpy, scipy, pillow und playwright.
import functools, io, math, pathlib, random, re, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw

APP = pathlib.Path(__file__).resolve().parents[2]
SRC, OUT = APP / "vendor/cards-mantia", APP / "vendor/cards-gold"
W, H, F, RAHMEN = 976, 1600, 2, 54  # gerechnet wird in doppelter Größe
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255

# Email: Farbe im Original → tief am Rand der Zelle, satt, im Glanz
EMAIL = {
    "#d81e1e": ("#6e0512", "#d31422", "#ff9a84"),
    "#5d4e8c": ("#1c0e5c", "#5634c8", "#c4b4ff"),
    "#ff970d": ("#7a2c00", "#ef7a08", "#ffc864"),
    "#ff8db6": ("#c23c78", "#fb84b0", "#ffe6f0"),
    "#ffeb5c": ("#c07a00", "#ffd630", "#fffac8"),
    "#ffb85a": ("#7a3e08", "#f4a23c", "#ffe0a0"),
    "#80e3ed": ("#044a66", "#22b0cc", "#b8f6ff"),
    "#50b271": ("#03402c", "#189458", "#8ef0b0"),
}
GOLD = ((0, "#2a1502"), (.16, "#5e3508"), (.34, "#a46a16"), (.52, "#d79f36"), (.68, "#f0c65c"), (.84, "#ffe9a0"), (1, "#fffbe8"))
WEISS = {"01-hikari": 9e9, "11-hikari": 20000}  # Hier ist, was Papier umschließt, Perlmutt: alles außer der größten Fläche, bis zu dieser Größe


def rampe(t, stufen=GOLD):
    x = np.array([a for a, _ in stufen])
    f = np.stack([hexa(c) for _, c in stufen])
    return np.stack([np.interp(t, x, f[:, i]) for i in range(3)], -1).astype(np.float32)


@functools.lru_cache(16)
def rausch(form, z, seed, okt=4):
    """Weiches Rauschen von 0 bis 1, größte Wolken z Pixel groß"""
    r, a, g = np.random.default_rng(seed), np.zeros(form, np.float32), 1.
    for i in range(okt):
        n = [int(math.ceil(q / z * 2 ** i)) + 3 for q in form]
        k = nd.zoom(r.random(n, np.float32), [q / (m - 2) for q, m in zip(form, n)], order=3)[:form[0], :form[1]]
        a += k * g
        g *= .5
    a -= a.min()
    return a / a.max()


def licht(h, steil):
    """Normale einer Höhenkarte; Licht von links oben, dazu ein schwaches von rechts unten"""
    gy, gx = np.gradient(h)
    n = np.stack([-gx * steil, -gy * steil, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    l = np.array([-.50, -.62, .60])
    l /= np.linalg.norm(l)
    return n, n @ l, n @ np.array([.55, .60, .58])


def wellen(yy, xx):
    """Guilloche: feine Wellenlinien, die sich überlagern, wie mit der Maschine in den Grund graviert"""
    a = np.hypot(xx - 488, yy + 260)
    w = np.arctan2(xx - 488, yy + 260)
    return .5 + .5 * np.sin((a + 7 * np.sin(w * 90)) * math.tau / 13)


def karte(auftrag):
    name, png, papier = auftrag
    a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.int32)
    code = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    form = code.shape
    innen = np.asarray(Image.open(io.BytesIO(papier)).convert("L")) > 127
    yy, xx = np.mgrid[0:form[0], 0:form[1]].astype(np.float32) / F
    gau = lambda m, s: nd.gaussian_filter(m.astype(np.float32), s * F)
    aussen = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy))  # Abstand vom Kartenrand
    rahmen = ~innen | ((aussen < RAHMEN) & (code == 0))
    innen &= ~rahmen
    grau, schwarz, weiss = (code == 0x333333) & innen, (code == 0) & innen, (code == 0xffffff) & innen
    perle = np.zeros(form, bool)
    if name in WEISS:
        l, n = nd.label(weiss)
        g = np.bincount(l.ravel(), minlength=n + 1)
        g[0] = 0
        ja = (g < WEISS[name]) & (g > 0) & (np.arange(n + 1) != g.argmax())
        if name == "11-hikari":
            ja &= np.array(nd.center_of_mass(weiss, l, range(n + 1)))[:, 0] > 300 * F  # nicht die Lücken in der Weide
        perle = ja[l]
    offen = weiss & ~perle
    # Linien auf Gold sind graviert, Linien zwischen Farben und Papier sind Stege
    nah, fern = gau(grau, 7), gau(innen & ~grau & ~schwarz, 7)
    grav = schwarz * np.clip((nah / (nah + fern + 1e-4) - .55) * 5, 0, 1)
    steg = schwarz * (1 - grav)
    gold = grau | schwarz | rahmen
    # ---- Höhe: jede Fläche zwischen zwei Linien wölbt sich, Drähte sind rund
    d = lambda m: nd.distance_transform_edt(m).astype(np.float32) / F
    blech = d(grau)
    draht = d(schwarz)
    hoch = np.where(grau, 5.5 * (1 - np.exp(-blech / 7)) + 2.2 * (1 - np.exp(-blech / 26)) + 1.2, 0)
    hoch += steg * (1.2 + 3.4 * np.sqrt(np.clip(draht / 3.4, 0, 1)))
    stab = lambda von, bis, h: h * np.sqrt(np.clip(1 - ((aussen - (von + bis) / 2) / ((bis - von) / 2)) ** 2, 0, 1))  # Rundstab entlang des Rahmens, an den Ecken auf Gehrung
    hoch = np.where(rahmen, np.maximum(np.maximum(stab(-7, 25, 9), stab(28, 40, 4)), stab(43, RAHMEN + 1, 5)), hoch)
    knitter = rausch(form, 46 * F, 5, 5) * .55 + rausch(form, 9 * F, 6, 2) * .12
    hoch = gau(hoch, .8) * F + knitter * gold * F
    n, l1, l2 = licht(hoch, 1.0)
    # Goldton: Licht, Umgebung (heller Himmel oben, dunkler Boden) und ein breiter, weicher Schein über die ganze Karte
    schein = np.exp(-((xx * .62 + yy * .52 - 620) / 300) ** 2)
    t = .17 + .64 * np.clip(l1, 0, 1) ** 1.35 + .10 * np.clip(l2, 0, 1) ** 3 - .16 * n[..., 1] + .13 * schein - .06 + .07 * (rausch(form, 260 * F, 8, 3) - .5)
    t = np.where(steg > .5, t + .10, t)
    t -= .40 * grav
    t += .55 * np.clip(l1 - .86, 0, 1) / .14 * np.where(blech < 9, 1, .25)  # Glanzkante
    bild = rampe(np.clip(t, 0, 1))
    rauh = np.random.default_rng(3).random(form, np.float32)
    bild *= (.985 + .03 * gau(rauh, .5)[..., None])
    alpha = gold.astype(np.float32)
    # ---- Email
    muster = wellen(yy, xx)
    for c, (tief, satt, glanz) in EMAIL.items():
        m = (code == int(c[1:], 16)) & innen
        if not m.any():
            continue
        z = d(m)
        l, k = nd.label(m)
        gross = np.bincount(l.ravel(), minlength=k + 1)
        gross[0] = 0
        blatt = (gross > 60000 * F * F)[l] if c == "#ffeb5c" else np.zeros(form, bool)
        dom = 1 - np.exp(-z / 11)
        kuppe = gau(26 * (1 - np.exp(-z / 16)), 2.0) * F
        _, e1, _ = licht(kuppe, .85)
        f = hexa(tief) + (hexa(satt) - hexa(tief)) * (.22 + .78 * dom)[..., None]
        f = f * (1 + (.17 * (muster - .5) + .10 * (schein - .4))[..., None])
        s = np.clip((e1 - .78) / .20, 0, 1) ** 2 * np.clip(z / 3 - .3, 0, 1)
        spiegel = np.clip(1 - np.abs(((xx * .8 + yy * .6) % 640) - 330) / 60, 0, 1) ** 1.5 * np.clip(z / 14 - .5, 0, 1)  # breite Lichtstreifen auf großen Flächen, wie auf poliertem Glas
        f = f + (hexa(glanz) - f) * np.clip(.80 * s + .20 * spiegel, 0, 1)[..., None]
        u = np.clip((.60 - e1) / .4, 0, 1) * .30  # untere Kante liegt im Schatten
        f *= (1 - u)[..., None]
        if blatt.any():  # Blattgold in Quadraten, mit feinen Nähten und Knittern
            q = 118.
            xi, yi = xx + 5 * rausch(form, 80 * F, 11, 2), yy + 5 * rausch(form, 80 * F, 12, 2)
            nr = (np.floor(xi / q) * 7 + np.floor((yi + 30) / q) * 13).astype(int) % 11
            ton = np.random.default_rng(9).uniform(-.05, .05, 11)[nr]
            rand = np.minimum(np.minimum(xi % q, q - xi % q), np.minimum((yi + 30) % q, q - (yi + 30) % q))
            _, k1, _ = licht((rausch(form, 30 * F, 14, 5) * 5 + rausch(form, 7 * F, 15, 2) * .9) * F, 1.0)
            g = .72 + ton + .9 * (k1 - .66) + .12 * schein - .20 * np.exp(-(rand / 1.1) ** 2) - .22 * np.exp(-z / 7)
            f = np.where(blatt[..., None], rampe(np.clip(g, 0, 1)) * [1.0, .99, .90], f)
        bild[m] = f[m]
        alpha[m] = 1
    if perle.any():
        z = d(perle)
        irr = rausch(form, 120 * F, 21, 3) * 5 + xx / 160
        f = np.stack([.965 + .035 * np.sin(irr * math.tau / 2 + p) for p in (0, 2.1, 4.2)], -1) * hexa("#fffaf0")
        f *= (.80 + .20 * (1 - np.exp(-z / 9)))[..., None]
        bild[perle] = f[perle]
        alpha[perle] = 1
    # ---- Saum und Schlagschatten auf der Folie
    fest = ~offen
    weg = nd.distance_transform_edt(offen).astype(np.float32) / F
    saum = np.clip(2.6 - weg, 0, 1) * .92
    schatten = nd.shift(gau(fest, 5), (5 * F, 4 * F), order=1) * .50
    ab = np.maximum(saum, schatten) * offen
    bild[offen] = hexa("#2c1503")
    alpha = np.where(offen, ab, alpha)
    # Schatten der Stege auf dem Email
    farbe = innen & ~gold & ~offen
    wurf = nd.shift(gau(gold, 1.6), (2.2 * F, 1.8 * F), order=1)
    bild *= np.where(farbe, 1 - .30 * wurf, 1)[..., None]
    v = np.dstack([np.clip(bild, 0, 1) * alpha[..., None], alpha])
    v = v.reshape(H, F, W, F, 4).mean((1, 3))
    al = v[..., 3:]
    rgb = np.where(al > 1e-3, v[..., :3] / np.maximum(al, 1e-3), hexa("#2c1503"))
    return name, Image.fromarray((np.dstack([rgb, al]) * 255 + .5).clip(0, 255).astype(np.uint8), "RGBA")


def rueckseite(s):
    """Seigaiha (Wellen aus Halbkreisen) ins Gold graviert, in der Mitte ein Medaillon aus rotem Email; das Muster ist oben wie unten gleich"""
    r, wellen_ = 62, []
    for reihe in range(int(H / 2 / (r / 2)) + 2, -1, -1):  # von oben nach unten: jede Reihe verdeckt die Hälfte der vorigen
        for x in range(-r, W + 2 * r, 2 * r):
            x0, y0 = x + r * (reihe % 2) - 8, H / 2 - r / 2 * reihe + r / 2
            wellen_ += [f'<circle cx="{x0}" cy="{y0}" r="{r * k}"/>' for k in (1, .68, .36)]
    halb = f'<g fill="#333333" stroke="#000" stroke-width="6" clip-path="url(#h)">{"".join(wellen_)}</g>'
    ring = "".join(f'<circle cx="{W / 2}" cy="{H / 2}" r="{q}" fill="{c}" stroke="#000" stroke-width="7"/>' for q, c in ((196, "#333333"), (172, "#d81e1e"), (96, "#333333")))
    blatt = "".join(f'<path d="M0,0C-34,-26 -34,-66 0,-84C34,-66 34,-26 0,0Z" transform="translate({W / 2} {H / 2}) rotate({i * 45})" fill="#d81e1e" stroke="#000" stroke-width="5"/>' for i in range(8))
    stil = f"<style>*{{margin:0;shape-rendering:crispEdges}}svg{{width:{W * F}px;height:{H * F}px;display:block}}</style>"
    bilder = []
    for inhalt in (f'<defs><clipPath id="h"><rect width="{W}" height="{H / 2}"/></clipPath></defs><rect width="{W}" height="{H}" fill="#333333"/>{halb}<g transform="rotate(180 {W / 2} {H / 2})">{halb}</g>{ring}{blatt}'
                   f'<path fill-rule="evenodd" d="M0,0H{W}V{H}H0ZM{RAHMEN},{RAHMEN}V{H - RAHMEN}H{W - RAHMEN}V{RAHMEN}Z"/>',
                   f'<rect width="{W}" height="{H}"/><rect x="16" y="16" width="{W - 32}" height="{H - 32}" fill="#fff"/>'):
        s.set_content(f'{stil}<svg viewBox="0 0 {W} {H}">{inhalt}</svg>')
        bilder.append(s.screenshot())
    return bilder


def rastern(namen):
    """Jede Karte in doppelter Größe ohne Kantenglättung, dazu die Fläche innerhalb des Rahmens"""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        s = b.new_page(viewport={"width": W * F, "height": H * F})
        for n in namen:
            if n == "rueckseite":
                yield n, *rueckseite(s)
                continue
            svg = (SRC / f"{n}.svg").read_text(encoding="utf-8")
            svg = svg[svg.index("<svg"):]
            papier = (re.search(r'<path[^>]*class="st0"[^>]*\bd="([^"]+)"', svg, re.S) or re.search(r'<path[^>]*\bd="([^"]+)"[^>]*class="st0"', svg, re.S))[1]
            stil = f"<style>*{{margin:0;shape-rendering:crispEdges}}svg{{width:{W * F}px;height:{H * F}px;display:block}}</style>"
            s.set_content(stil + svg)
            bild = s.screenshot()
            s.set_content(f'{stil}<svg viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}"/><path fill="#fff" d="{papier}"/></svg>')
            yield n, bild, s.screenshot()
        b.close()



def glitter(seed=7, size=240):
    # Funken in allen Farben, dazwischen ein paar vierzackige Sterne; nahtlos kachelbar
    rnd = random.Random(seed)
    out = []
    def at(x, y, draw):
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                if -8 < x + dx < size + 8 and -8 < y + dy < size + 8:
                    out.append(draw(x + dx, y + dy))
    for _ in range(130):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        r, hue = rnd.uniform(.8, 2.1), rnd.randrange(360)
        col = f"hsl({hue} 95% {rnd.randrange(52, 72)}%)"
        op = rnd.uniform(.35, .85)
        at(x, y, lambda x, y: f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{col}" opacity="{op:.2f}"/>')
    for _ in range(16):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        s, hue = rnd.uniform(3.5, 7), rnd.randrange(360)
        col = f"hsl({hue} 90% 70%)"
        def star(x, y, s=s, col=col):
            k = s * .22
            d = f"M{x:.1f},{y - s:.1f}Q{x + k:.1f},{y - k:.1f} {x + s:.1f},{y:.1f}Q{x + k:.1f},{y + k:.1f} {x:.1f},{y + s:.1f}Q{x - k:.1f},{y + k:.1f} {x - s:.1f},{y:.1f}Q{x - k:.1f},{y - k:.1f} {x:.1f},{y - s:.1f}Z"
            return f'<path d="{d}" fill="{col}" opacity=".9"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .18:.2f}" fill="#fff"/>'
        at(x, y, star)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{"".join(out)}</svg>\n'


def folie():
    """Die Folie, die die App unter die Karten legt, für die Vorschaustreifen"""
    from playwright.sync_api import sync_playwright
    regel = re.search(r"\.design-gold \{.*?\n\}", (APP / "style.css").read_text(encoding="utf-8"), re.S)[0].replace('url("vendor', f'url("file://{APP}/vendor')
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as t:
        seite = pathlib.Path(t) / "folie.html"
        seite.write_text(f"<style>body{{margin:0}} {regel} .design-gold{{--w:{W}px;--drift:0%;width:{W}px;height:{H}px}}</style><div class='design-gold'></div>", encoding="utf-8")
        b = pw.chromium.launch(args=["--allow-file-access-from-files"])
        s = b.new_page(viewport={"width": W, "height": H})
        s.goto(f"file://{seite}")
        bild = s.screenshot()
        b.close()
    return Image.open(io.BytesIO(bild)).convert("RGBA")


def main():
    ordner, namen = (pathlib.Path(sys.argv[1]), sys.argv[2:]) if len(sys.argv) > 1 else (OUT, [])
    karten = sorted(f.stem for f in SRC.glob("*.svg"))
    assert len(karten) == 48, len(karten)
    (ordner / "klein").mkdir(parents=True, exist_ok=True)
    fertig = {}
    with ProcessPoolExecutor(6) as p:
        for n, im in p.map(karte, rastern(namen or [*karten, "rueckseite"])):
            if n == "rueckseite":
                im.convert("RGB").save(ordner / f"{n}.webp", "WEBP", quality=88, method=6)
                continue
            im.save(ordner / f"{n}.webp", "WEBP", quality=86, method=6, alpha_quality=90)
            im.resize((400, 656), Image.LANCZOS).save(ordner / "klein" / f"{n}.webp", "WEBP", quality=88, method=6, alpha_quality=90)
            if n.endswith(("hikari", "tane")):
                fertig[n] = im
    if namen:
        return
    (ordner / "glitzer.svg").write_text(glitter(), encoding="utf-8")
    grund = folie()
    for ziel, ende in (("lichter", "hikari"), ("tane", "tane")):  # wie _streifen() in tools/kartendesigns/ausgabe.py, aber mit der Folie darunter
        auswahl = [n for n in karten if n.endswith(ende)]
        maske = Image.new("L", (117 * 4, 192 * 4))
        ImageDraw.Draw(maske).rounded_rectangle((0, 0, 117 * 4 - 1, 192 * 4 - 1), 6 * 4, fill=255)
        maske = maske.resize((117, 192), Image.LANCZOS)
        aus = Image.new("RGBA", (129 * len(auswahl), 192))
        for i, n in enumerate(auswahl):
            aus.paste(Image.alpha_composite(grund, fertig[n]).convert("RGB").resize((117, 192), Image.LANCZOS), (129 * i + 6, 0), maske)
        aus.save(ordner / f"{ziel}.webp", "WEBP", quality=90, method=6)
    print("gold", round(sum(f.stat().st_size for f in ordner.rglob("*.webp")) / 1024), "KiB")


if __name__ == "__main__":
    main()
