"""Drei Entwürfe für ein Kartendesign „Tatebanko“, jeweils der Kranich, samt einer Seite zum Neigen.

    python tools/tatebanko/zeichnen.py ORDNER [buehne wolken laterne]

Schreibt ORDNER/<id>/*.webp und <id>.json (die Bögen und ihren Platz im Kasten) und daraus ORDNER/tatebanko.html: eine einzige Datei, die ohne Server
läuft. Wie der Raum gerechnet wird, steht in raum.js, die Seite selbst in seite.html. Werkzeug: bogen.py.
"""
import base64
import hashlib
import importlib
import inspect
import io
import json
import pathlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

HIER = pathlib.Path(__file__).parent
ALLE = ("buehne", "wolken", "laterne")


def runde(x):
    return [runde(v) for v in x] if isinstance(x, (list, tuple)) else round(float(x), 5)


def kennung(id, name):
    """Ändert sich nur, wenn sich am Code dieses Teils etwas ändert; die anderen Teile derselben Szene zählen nicht"""
    m = importlib.import_module(id)
    text = pathlib.Path(m.__file__).read_text()
    for n in m.TEILE:
        if n != name:
            text = text.replace(inspect.getsource(getattr(m, n)), "")
    return hashlib.sha1((name + text.split("TEILE = ")[0] + (HIER / "bogen.py").read_text()).encode()).hexdigest()[:16]


def teil(auftrag):
    """Ein Teil einer Szene für sich, damit alle Teile gleichzeitig entstehen; was sich nicht geändert hat, kommt aus dem Zwischenspeicher"""
    from bogen import Szene
    id, name, lager = auftrag
    datei = lager / f"{id}-{name}-{kennung(id, name)}.pickle"
    if datei.exists():
        return pickle.loads(datei.read_bytes())
    s = Szene(id)
    getattr(importlib.import_module(id), name)(s)
    bilder = []
    for b in s.bilder:
        f = io.BytesIO()
        b.save(f, "WEBP", quality=86, method=4, alpha_quality=92)
        bilder.append(f.getvalue())
    for alt in lager.glob(f"{id}-{name}-*.pickle"):
        alt.unlink()
    datei.write_bytes(pickle.dumps((s.boegen, bilder)))
    return s.boegen, bilder


def zeichne(ids, ordner):
    lager = ordner / "lager"
    lager.mkdir(parents=True, exist_ok=True)
    auftraege = [(id, name, lager) for id in ids for name in importlib.import_module(id).TEILE]
    with ProcessPoolExecutor(6) as p:
        fertig = list(p.map(teil, auftraege))
    for id in ids:
        boegen, bilder = [], []
        for (i, *_), (g, f) in zip(auftraege, fertig):
            if i == id:
                boegen += [{**{k: runde(v) for k, v in q.items()}, "m": runde(q["m"][:3] + [q["m"][3] + len(bilder)])} for q in g]
                bilder += f
        (ordner / id).mkdir(parents=True, exist_ok=True)
        for f in (ordner / id).glob("[0-9][0-9].webp"):
            f.unlink()
        for i, f in enumerate(bilder):
            (ordner / id / f"{i:02}.webp").write_bytes(f)
        (ordner / f"{id}.json").write_text(json.dumps(dict(id=id, bilder=len(bilder), boegen=boegen)))
        print(id, len(boegen), "Bögen", round(sum(map(len, bilder)) / 1024), "KiB")


def seite(ordner):
    daten = {}
    for id in ALLE:
        j = ordner / f"{id}.json"
        if j.exists():
            daten[id] = json.loads(j.read_text())
            daten[id]["bilder"] = ["data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode() for f in sorted((ordner / id).glob("*.webp"))]
    text = (HIER / "seite.html").read_text().replace("/*RAUM*/", (HIER / "raum.js").read_text()).replace("/*DATEN*/null", json.dumps(daten))
    (ordner / "tatebanko.html").write_text(text)
    print(ordner / "tatebanko.html", round(len(text) / 1024), "KiB")


if __name__ == "__main__":
    ordner = pathlib.Path(sys.argv[1])
    zeichne([id for id in sys.argv[2:] or ALLE if id != "seite"], ordner)  # „seite“: nur die Seite neu zusammensetzen
    seite(ordner)
