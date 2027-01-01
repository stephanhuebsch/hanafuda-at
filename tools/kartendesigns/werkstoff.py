"""Werkzeug für Kartendesigns, die einen echten Stoff nachbilden (stickerei, buntglas, porzellan, tusche, panorama): Bilder als Felder aus
Gleitkommazahlen, Masken aus Vielecken, weiches Rauschen. Karte 976 × 1600."""
import glob
import pathlib
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

W, H = 976, 1600
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RAND = np.minimum(np.minimum(XX, W - 1 - XX), np.minimum(YY, H - 1 - YY))  # Abstand zum Rand der Karte


def hexf(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def misch(bild, farbe, m):
    m = m[..., None] if m.ndim == 2 else m
    return bild * (1 - m) + np.asarray(farbe, np.float32) * m


def maske(poly, s=2, w=W, h=H):
    im = Image.new("L", (w * s, h * s))
    ImageDraw.Draw(im).polygon([tuple(q) for q in np.asarray(poly) * s], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255


def kasten(p, rand, w=W, h=H):
    """Ausschnitt der Karte um die Punkte p: x0, y0, x1, y1; None, wenn nichts davon auf der Karte liegt"""
    p = np.asarray(p)
    x0, y0 = np.floor(p.min(0) - rand).astype(int)
    x1, y1 = np.ceil(p.max(0) + rand).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    return (x0, y0, x1, y1) if x1 - x0 > 2 and y1 - y0 > 2 else None


def maske_in(poly, k, s=2):
    """Maske nur im Ausschnitt k, viel schneller als die ganze Karte"""
    x0, y0, x1, y1 = k
    im = Image.new("L", ((x1 - x0) * s, (y1 - y0) * s))
    ImageDraw.Draw(im).polygon([tuple(q) for q in (np.asarray(poly) - [x0, y0]) * s], fill=255)
    return np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255


def rausch(stufe, seed=0, w=W, h=H, sx=1, sy=1, okt=1):
    """Weiches Rauschen, etwa 0 bis 1; stufe: Größe der Flecken"""
    r = np.random.default_rng(seed)
    out, amp, ges = 0, 1, 0
    for o in range(okt):
        k = stufe / 2 ** o
        a = r.random((int(h / (k * sy)) + 4, int(w / (k * sx)) + 4)).astype(np.float32)
        z = Image.fromarray(a).resize((-(-w * a.shape[1] // (a.shape[1] - 3)), -(-h * a.shape[0] // (a.shape[0] - 3))), Image.BICUBIC)
        out = out + amp * np.asarray(z, np.float32)[z.height - h:, z.width - w:]
        ges += amp
        amp *= .5
    return out / ges


def laenge(p):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])


def gleich(p, schritt):
    """Punkte in gleichen Abständen entlang der Linie"""
    p = np.asarray(p, float)
    l = laenge(p)
    s = np.arange(0, max(l[-1], schritt), schritt)
    return np.stack([np.interp(s, l, p[:, i]) for i in (0, 1)], 1)


def bild(f):
    return Image.fromarray((np.clip(np.nan_to_num(f), 0, 1) * 255 + .5).astype(np.uint8))


def _probe(auftrag):
    male, k, ziel = auftrag
    male(k).convert("RGB").save(ziel, compress_level=1)


def aufruf(id, male, quellen, guete=84, **mehr):
    """Ohne Angaben das ganze Deck; mit ORDNER [KARTE oder MONAT …] nur zur Probe dorthin, dazu ein Bogen mit allen gezeichneten"""
    from ausgabe import KARTEN, schreibe
    if len(sys.argv) < 2:
        return schreibe(id, male, quellen, guete, **mehr)
    from concurrent.futures import ProcessPoolExecutor
    ordner = pathlib.Path(sys.argv[1])
    ordner.mkdir(parents=True, exist_ok=True)
    wahl = [k for k in KARTEN if not sys.argv[2:] or any(k == a or k.split("-")[0] == a or k.split("-")[1] == a for a in sys.argv[2:])]
    with ProcessPoolExecutor(7) as p:
        list(p.map(_probe, [(male, k, ordner / f"{k}.png") for k in wahl]))
    bogen(ordner, wahl).save(ordner / "bogen.png")


def bogen(ordner, karten, breite=300, spalten=None):
    n = spalten or min(max(4, int(len(karten) ** .5 * 1.6)), 12)
    h = round(breite * H / W)
    aus = Image.new("RGB", (n * (breite + 8), -(-len(karten) // n) * (h + 8)), "#1c4a38")
    for i, k in enumerate(karten):
        aus.paste(Image.open(ordner / f"{k}.png").convert("RGB").resize((breite, h), Image.LANCZOS), (i % n * (breite + 8) + 4, i // n * (h + 8) + 4))
    return aus


def schriftart(groesse, dick=900):
    from PIL import ImageFont
    f = ImageFont.truetype(glob.glob("/usr/share/fonts/google-noto-serif-cjk-vf-fonts/*")[0], groesse)
    f.set_variation_by_axes([dick])
    return f
