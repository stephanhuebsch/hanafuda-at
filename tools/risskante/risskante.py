# Zeichnet die gerissene Papierkante über der Gegnerwahl, zu sehen, wenn man sie am Handy nach unten wischt (.arena::before in style.css).
#
#   python tools/risskante/risskante.py            schreibt backgrounds/risskante.webp
#
# Braucht numpy, scipy und Pillow. Vorbild ist Washi, von Hand gerissen wie für ein Chigiri-e: Unter der bedruckten Oberfläche kommt das helle
# Papier hervor, wird nach außen dünner und endet in feinen Fasern statt in einer Linie. Das Bild wiederholt sich alle W Pixel ohne Naht.
# Die gerade Oberkante des Blatts liegt bei EDGE; was darunter kommt, liegt schon auf dem Bild der Figur und macht auch dessen Rand unregelmäßig.
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

APP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
W, H, EDGE = 640, 44, 30 # in Pixeln der Seite, wie in style.css
S = 3 # so viel feiner ist das Bild
PAPER, THIN, FIBRE = (250, 242, 224), (238, 224, 196), (196, 170, 126) # Papier, sein dünner Rand, einzelne dunklere Fasern
rng = np.random.default_rng(12)

def line(*octaves):
    """Eine wellige Linie über die ganze Breite, deren Ende an den Anfang passt. octaves: (Wellen auf der Breite von, bis, Ausschlag in Pixeln)"""
    x, y = np.arange(W * S) / (W * S) * 2 * np.pi, 0
    for low, high, size in octaves:
        waves = rng.uniform(low, high, 9).round()
        y = y + sum(np.sin(k * x + rng.uniform(0, 7)) for k in waves) * size / 3
    return y

def soft(low, high, x): return np.clip((x - low) / (high - low), 0, 1)

def grain(sigma):
    """Rauschen um 0 mit Streuung 1; seitlich ohne Naht"""
    n = gaussian_filter(rng.normal(size=(H * S, W * S)), sigma, mode=("nearest", "wrap"))
    return n / n.std()

def fibres(count, length, middle, spread, turn, width):
    """Fasern als Graustufen: gebogene, zarte Striche rund um die Höhe middle (je Spalte), turn: wie steil sie höchstens stehen"""
    image = Image.new("L", (W * S * 2, H * S * 2))
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, angle, bend, n = rng.uniform(0, W * S), rng.uniform(-turn, turn), rng.normal(0, .5), 14
        y, step = middle[int(x)] + rng.normal(0, spread) * S, rng.uniform(*length) * S / n
        points = []
        for i in range(n):
            points.append((x, y))
            x, y = x + np.cos(angle + bend * i / n) * step, y + np.sin(angle + bend * i / n) * step
        shade = int(rng.uniform(70, 230))
        for shift in (-W * S, 0, W * S): draw.line([((px + shift) * 2, py * 2) for px, py in points], fill=shade, width=width)
    return np.asarray(image.resize((W * S, H * S), Image.LANCZOS)) / 255

y = np.mgrid[0:H * S, 0:W * S][0]
top = (17 + line((2, 7, 2.2), (11, 30, 1.1), (45, 110, .5))) * S # hier hört das feste Papier auf
low = np.maximum(EDGE + 1.2, EDGE + 4 + line((3, 9, 1.4), (14, 40, .8), (70, 150, .35))) * S # und hier beginnt die bedruckte Oberfläche

body = soft(-1.6, 2.4, (y - top) / S + grain((1.2, 2.6)) * .8 + grain((4, 7)) * .5) # der Riss: weich und körnig
veil = soft(-7, 3, (y - top) / S + grain((2, 5)) * 1.1) ** 1.8 * .5 # davor ein Hauch, durch den man noch sieht
loose = gaussian_filter(fibres(520, (4, 11), top - 1.2 * S, 1.5, .9, 2), .5) * .75 # herausgezogene Fasern
above = 1 - (1 - body) * (1 - veil) * (1 - loose)
print_edge = soft(-.35, .35, (low - y) / S + grain(1) * .12) # die Oberfläche selbst bricht scharf
alpha = above * print_edge

thick = soft(0, 9, (y - top) / S)[..., None]
colour = np.array(THIN) * (1 - thick) + np.array(PAPER) * thick
colour = colour + (grain(1.1) * 2.2 + grain((2, 9)) * 2.6)[..., None]
strands = fibres(170, (6, 18), (top + low) / 2, 3.4, .5, 2)[..., None] * .5
colour = colour * (1 - strands) + np.array(FIBRE) * strands
colour = colour * (1 - .3 * np.exp(-np.clip(low - y, 0, None) / S / 1.3))[..., None] # Schatten der Oberfläche auf dem Papier darunter

pixels = np.dstack([np.clip(colour, 0, 255), alpha * 255]).round().astype(np.uint8)
path = os.path.join(APP, "backgrounds", "risskante.webp")
Image.fromarray(pixels, "RGBA").save(path, quality=80, alpha_quality=85, method=6)
print(f"{path}: {os.path.getsize(path) / 1024:.0f} KB")
