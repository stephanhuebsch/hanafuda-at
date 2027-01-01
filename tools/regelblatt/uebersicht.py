"""Druckt die Übersicht für den Spieltisch: regeln/uebersicht-<sprache>.pdf, zwei Seiten A4 quer, gedacht für ein Blatt, vorn und hinten bedruckt.
Vorn alle 48 Karten, je Monat eine Spalte, mit Pflanze und Art; hinten alle Kombinationen mit ihren Punkten in beiden Spielen.

    python tools/regelblatt/uebersicht.py            alle Sprachen
    python tools/regelblatt/uebersicht.py de         nur diese

Namen, Texte und Punkte holt es wie regelblatt.py aus der App, mit den voreingestellten Regeln; was nur auf dem Papier steht, steht unten in PAPIER.
Ändern sich Regeln, Punkte oder ihre Texte, neu ausführen. Passt etwas nicht mehr auf die Seite, sagt es das. Braucht dasselbe wie regelblatt.py.
"""
import re, sys
from regelblatt import ADRESSE, CSS as SCHRIFTEN, KARTEN, PAPIER as BLATT, app, bild, drucken, holen, zeigen

PAPIER = {
    "de": dict(titel="Die 48 Karten", titel2="Kombinationen und Punkte", schleifen=dict(poem="mit Schrift", red="", blue="blau"),
               hand="Auf der Hand", vier="Vier Karten eines Monats", paare="Vier Paare", sofort="Zählt sofort und beendet die Runde.", kartenpunkte="Kartenpunkte", besonderes="Besonderes",
               nachNintendo="Die Punkte beider Spiele folgen den Regeln von Nintendo. Anderswo zählt manches anders.",
               beide="Bei Hachi-Hachi bekommst du alle Punkte von jedem der beiden anderen.", nurHoechste="Auf der Hand gilt nur die höchste Kombination. Alle vier Karten der Weide zählen dort als Kasu."),
    "en": dict(titel="The 48 cards", titel2="Combinations and points", schleifen=dict(poem="with writing", red="", blue="blue"),
               hand="In your hand", vier="Four cards of one month", paare="Four pairs", sofort="Scores right away and ends the round.", kartenpunkte="Card points", besonderes="Special",
               nachNintendo="The points in both games follow the rules by Nintendo. Elsewhere some of them differ.",
               beide="In Hachi-Hachi, each of the other two pays you all of the points.", nurHoechste="In your hand only the highest combination counts. All four willow cards count as kasu there."),
    "ja": dict(titel="花札48枚", titel2="役と得点", schleifen=dict(poem="文字入り", red="", blue="青"),
               hand="手札の役", vier="手四（同じ月の札4枚）", paare="くっつき（2枚組が4組）", sofort="すぐに得点になり、局が終わります。", kartenpunkte="札の点", besonderes="特別役",
               nachNintendo="どちらの得点も任天堂のルールに沿っています。ほかのルールでは違うこともあります。",
               beide="八八では、ほかの二人がそれぞれその得点を支払います。", nurHoechste="手役は、いちばん高いものだけを数えます。手役では、柳の札は4枚ともカス札として数えます。"),
}
RANG = ["hikari", "tane", "tanzaku", "kasu"]
ART = {"hikari": "kindBright", "tane": "kindTane", "tanzaku": "kindRibbon", "kasu": "kindKasu"}
# Farbe und Zeichen sagen dasselbe: Das Blatt soll auch schwarz-weiß gedruckt stimmen
FORMEN = {
    "hikari": '<path d="M5 0 6.5 3.4 10 3.8 7.4 6.2 8.1 10 5 8 1.9 10 2.6 6.2 0 3.8 3.5 3.4Z"/>',
    "tane": '<circle cx="5" cy="5" r="4.2"/>',
    "tanzaku": '<path d="M2.8 0h4.4v10H2.8Z"/>',
    "kasu": '<circle cx="5" cy="5" r="3.4" fill="none" stroke="currentColor" stroke-width="1.5"/>',
}
zeichen = lambda a: f'<svg viewBox="0 0 10 10" fill="currentColor">{FORMEN[a]}</svg>'
# Auf der Rückseite, links und rechts: id des Namens in der App. Was es nur in einem Spiel gibt, bekommt im anderen einen Strich
LINKS = ["fiveBrights", "fourBrights", "rainyBrights", "threeBrights", "flowerViewing", "moonViewing", "boarDeer"]
RECHTS = ["poetry", "blues", "poetryBlue", "sevenRibbons", "fiveRibbons", "fiveTane", "tenKasu"]
SECHS = ["01-tanzaku", "02-tanzaku", "03-tanzaku", "06-tanzaku", "09-tanzaku", "10-tanzaku"]
ZEHN = ["01-kasu-1", "02-kasu-1", "03-kasu-1", "04-kasu-1", "05-kasu-1", "06-kasu-1", "07-kasu-1", "08-kasu-1", "10-kasu-1", "12-kasu-1"] # wo die App keine Karten zeigt

CSS = re.search(r"(?s)@font-face.*?(?=@page)", SCHRIFTEN)[0] + """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { font: 400 8pt/1.3 "Bricolage Grotesque", "Noto Sans CJK JP", sans-serif; color: #221d19; -webkit-print-color-adjust: exact; text-rendering: geometricPrecision; }
.seite { width: 297mm; height: 210mm; padding: 5mm; display: flex; flex-direction: column; overflow: hidden; break-after: page; }
.seite:last-child { break-after: auto; }
/* Kartenbreiten und Spalten: von Hand eingestellt, damit alles gerade noch auf die Seite passt */
.vorn { --k: 22.4mm; --pflanze: 9pt; }
.hinten { --k: 11.1mm; --eng: -3.5mm; --teilung: 123mm 158mm; --links: 36.5mm; --rechts: 48mm; --unten: 50mm 1fr 68mm; --kasu: 63mm; }
img { display: block; width: var(--k); height: calc(var(--k) * 1.6393); border-radius: 4%; }
h1 { font-weight: 700; font-size: 20pt; line-height: 1; letter-spacing: -.01em; white-space: nowrap; }
header { display: flex; align-items: center; gap: 7mm; }
.siegel { margin-left: auto; font: 400 20pt/1 "Yuji Syuku"; color: #c5301f; white-space: nowrap; }
svg { width: 1em; height: 1em; flex: none; }
.art { display: flex; align-items: center; justify-content: center; gap: .4em; font-weight: 700; border-radius: .8mm; }
.art span, .kopf span, .unten h2 span { text-box: trim-both cap alphabetic; } /* sonst sitzt die Schrift zu hoch */
.art svg { width: .85em; height: .85em; }
.hikari { background: #f6bd35; color: #221d19; }
.tane { background: #17503d; color: #fff; }
.tanzaku { background: #d8432f; color: #fff; }
.kasu { background: #fff; color: #221d19; box-shadow: inset 0 0 0 .25mm #8d8378; }

.legende { display: flex; gap: 7mm; margin: 0 auto; }
.legende div { display: flex; align-items: center; gap: 1.8mm; }
.legende .art { font-size: 9.5pt; line-height: 1; height: 5.4mm; padding: 0 2mm; }
.legende p { max-width: 31mm; font-size: 7.6pt; line-height: 1.2; color: #453d36; text-wrap: balance; }
.monate { flex: 1; display: grid; grid-template-columns: repeat(12, var(--k)); justify-content: space-between; margin-top: 2mm; }
.monat { display: flex; flex-direction: column; justify-content: space-between; }
.monat h2 { display: grid; grid-template-columns: 100%; justify-items: center; gap: .8mm; padding-top: 1.2mm; border-top: .8mm solid #221d19; white-space: nowrap; font-weight: 700; font-size: 9.8pt; line-height: 1; }
.monat h2 span { font-weight: 400; font-size: var(--pflanze); color: #221d19; }
.monat h2 b { color: #c5301f; }
.karte .art { font-size: 8.8pt; line-height: 1; height: 4.3mm; margin-top: .6mm; }
.karte p { height: 3.1mm; margin-top: .5mm; font-size: 7.2pt; line-height: 3.2mm; text-align: center; white-space: nowrap; }

.zwei { display: grid; grid-template-columns: var(--teilung); gap: 0 6mm; }
.kombis { display: grid; grid-template-columns: var(--links) 1fr 14mm 14mm; grid-template-rows: 9.5mm repeat(7, calc(var(--k) * 1.6393 + 1.3mm)); }
.kombis + .kombis { grid-template-columns: var(--rechts) 1fr 14mm 14mm; }
.kombis > * { border-top: .2mm solid #cfc4b5; }
.kombis > .kopf { border: 0; }
.kombis > :is(h1, .hinweis) { grid-column: 1 / 3; border: 0; align-self: center; display: flex; align-items: center; }
.hinweis { font-size: 7.6pt; line-height: 1.3; color: #453d36; padding-right: 4mm; }
.kopf { font-weight: 700; font-size: 6.5pt; line-height: 1; display: grid; align-content: end; justify-items: center; padding-bottom: 1.5mm; white-space: nowrap; }
.kk { background: #fbe6e1; color: #b3261e; }
.hh { background: #ece7df; }
.name { align-self: stretch; display: flex; flex-direction: column; justify-content: center; padding-right: 3mm; }
.name strong { font-size: 9.6pt; line-height: 1.15; }
.name p b { font-weight: 600; white-space: nowrap; }
.name p { font-size: 7pt; line-height: 1.25; color: #453d36; margin-top: .4mm; }
.bilder { display: flex; align-items: center; gap: .55mm; }
.bilder.eng { gap: 0; } .bilder.eng img + img { margin-left: var(--eng); }
.punkte { display: grid; place-items: center; font-weight: 700; font-size: 17pt; line-height: 1; }
.punkte.keine { font-weight: 400; color: #a79c8f; font-size: 11pt; }

.unten { margin-bottom: auto; display: grid; grid-template-columns: var(--unten); gap: 0 6mm; margin-top: 2.5mm; align-content: start; }
.gruppen { display: grid; grid-template-columns: 1fr var(--kasu); gap: 0 5mm; }
.unten h2 { font-size: 9.6pt; line-height: 1; font-weight: 700; height: 5.2mm; display: flex; align-items: center; padding: 0 2mm; border-radius: .8mm; white-space: nowrap; margin-bottom: .6mm; }
.unten h3 { font-size: 7.4pt; line-height: 1.2; font-weight: 700; color: #6b6157; padding: .3mm 0; }
.unten p + p { margin-top: .5mm; }
.unten .nach { margin-top: 2.5mm; }
.unten ul { list-style: none; }
.unten li { display: grid; grid-template-columns: 1fr auto; gap: 0 2mm; align-items: baseline; padding: .55mm 0; border-top: .2mm solid #cfc4b5; font-size: 7.4pt; line-height: 1.25; }
.unten li:first-child { border: 0; }
.unten li strong { font-size: 8.2pt; } .unten li span { color: #453d36; }
.unten li b { font-size: 10pt; line-height: 1; }
.wert { display: flex; align-items: center; gap: 1.2mm; }
.wert .art { height: 4mm; padding: 0 1.4mm; font-size: 7.6pt; }
.unten p { font-size: 7.1pt; line-height: 1.3; margin-top: 1mm; color: #453d36; }
footer { display: flex; justify-content: space-between; gap: 6mm; font-size: 6pt; line-height: 1.2; color: #655c53; }
footer b { color: #221d19; }
"""
MASSE = { # wo eine Sprache andere Spalten oder Schriftgrößen braucht als oben in .vorn und .hinten
    "de": "", "ja": "",
    "en": "--pflanze:8.1pt;--unten:48mm 1fr 61mm;--kasu:71mm",
}


def vorderseite(d, p):
    t = d["texte"]
    def karte(reihe, c):
        # Kasu und gewöhnliche rote Schleifen haben keinen Untertitel. Darum reicht der Platz dafür unter den oberen beiden Reihen
        titel = p["schleifen"][c["ribbon"]] if c["ribbon"] else "" if c["type"] == "kasu" else d["motive"][c["motif"]]
        return f'<div class="karte"><img src="/vendor/cards-mantia/{c["id"]}.svg"><div class="art {c["type"]}">{zeichen(c["type"])}<span>{d["arten"][c["type"]]}</span></div>{f"<p>{titel}</p>" if reihe < 2 else ""}</div>'
    spalten = ""
    for m in range(12):
        vier = sorted((c for c in d["deck"] if c["month"] == m), key=lambda c: RANG.index(c["type"]))
        name = d["lange"][m] if d["lang"] == "ja" else f'<div><b>{m + 1}</b> {d["lange"][m]}</div>'
        spalten += f'<div class="monat"><h2>{name}<span>{d["pflanzen"][m]}</span></h2>{"".join(karte(i, c) for i, c in enumerate(vier))}</div>'
    legende = ""
    for a in RANG:
        name, text = t[ART[a]].split("<br>")
        legende += f'<div><span class="art {a}">{zeichen(a)}<span>{re.sub("<.*?>", "", name)}</span></span><p>{text}</p></div>'
    return f'<header><h1>{p["titel"]}</h1><div class="legende">{legende}</div><b class="siegel" lang="ja">花札</b></header><div class="monate">{spalten}</div>'


def rueckseite(kk, hh, p):
    zahl = lambda y: re.search(r"\d+", y["punkte"])[0]
    ja = kk["lang"] == "ja"
    luecke, namen = "" if ja else " ", [NAMEN[s][kk["lang"]] for s in ("koi-koi", "hachi-hachi")]
    beide = [{y["id"]: y for liste in d["yaku"] for y in liste} for d in (kk, hh)]
    genommen = {y["id"] for y in hh["yaku"][2]}
    assert set(beide[0]) | genommen == set(LINKS + RECHTS), "LINKS und RECHTS: Kombinationen fehlen oder sind zu viel"
    def zeile(i):
        k, h = beide[0].get(i), beide[1].get(i) if i in genommen else None
        text = (k or h)["text"]
        if k and h and k["text"] != h["text"]: # Zusätze, die nur in einem Spiel gelten, sagen das
            kurz = re.sub("<.*?>", "", h["text"])
            voll = re.sub("<.*?>", "", k["text"])
            assert voll.startswith(kurz), i
            text = f'{kurz}{luecke}<b>{namen[0]}{"：" if ja else ":"}</b>{luecke}{voll[len(kurz):].strip()}'
        if i == "tenKasu":
            text += luecke + kk["texte"]["specialSake"]
        karten = (k or h)["karten"] or {"poetryBlue": SECHS, "tenKasu": ZEHN}[i]
        punkte = "".join(f'<div class="punkte {art}">{zahl(y)}</div>' if y else f'<div class="punkte keine {art}">–</div>' for y, art in ((k, "kk"), (h, "hh")))
        return f'<div class="name"><strong>{(k or h)["name"]}</strong><p>{text}</p></div><div class="bilder{" eng" if len(karten) > 7 else ""}">{"".join(map(bild, karten))}</div>{punkte}'
    kopf = f'<div class="kopf kk"><span>{namen[0]}</span></div><div class="kopf hh"><span>{namen[1]}</span></div>'
    block = lambda oben, ids: f'<div class="kombis">{oben}{kopf}{"".join(map(zeile, ids))}</div>'
    liste = lambda ys: "<ul>" + "".join(f'<li><div><strong>{y["name"]}</strong> <span>{y["text"]}</span></div><b>{zahl(y)}</b></li>' for y in ys) + "</ul>"
    sofort = re.search(r"(\d+)(?! ?枚)(?: Punkte| points|文)", kk["texte"]["specialInstant"])[1]
    hand = [dict(name=p[i], text="", punkte=sofort) for i in ("vier", "paare")]
    t, u = kk["texte"], hh["texte"]
    gleich, kasu, _, besonders = hh["yaku"]
    wert = "".join(f'<b class="art {a}">{zeichen(a)}<span>{re.search(r"[0-9]+", u[k])[0]}</span></b>' for a, k in zip(RANG, ("hhKindBright", "hhKindTane", "hhKindRibbon", "hhKindKasu")))
    doppelt = re.sub("<span.*</span>", "", t["double7Text"])
    return f"""<div class="zwei">{block(f'<h1>{p["titel2"]}</h1>', LINKS)}{block(f'<p class="hinweis">{BLATT[kk["lang"]]["zaehlt"]}<br>{p["beide"]}</p>', RECHTS)}</div>
<div class="unten"><section><h2 class="kk"><span>{namen[0]}: {p["hand"]}</span></h2>{liste(hand)}<p>{p["sofort"]}</p><p>{doppelt}</p><p class="nach">{p["nachNintendo"]}</p></section>
<section><h2 class="hh"><span>{namen[1]}: {p["hand"]}</span></h2><div class="gruppen"><div><h3>{u["hhSameMonth"]}</h3>{liste(gleich)}</div><div><h3>{u["hhManyKasu"]}</h3>{liste(kasu)}<p>{p["nurHoechste"]}</p></div></div></section>
<section><h2 class="hh"><span>{namen[1]}: {p["besonderes"]}</span></h2>{liste(besonders)}<p class="wert">{p["kartenpunkte"]}: {wert}</p></section></div>"""


NAMEN = {"koi-koi": dict(de="Koi-Koi", en="Koi-Koi", ja="こいこい"), "hachi-hachi": dict(de="Hachi-Hachi", en="Hachi-Hachi", ja="八八")}
HOLEN = """async () => {
  const map = JSON.parse(document.querySelector("script[type=importmap]").textContent).imports, hole = (f) => import(new URL(map[f], location.href).href);
  const { t } = await hole("./js/i18n.js"), { DECK } = await hole("./js/deck.js");
  return { deck: DECK, lange: t("months"), motive: Object.fromEntries(DECK.map((c) => [c.motif, t(`motif.${c.motif}`)])), arten: Object.fromEntries(DECK.map((c) => [c.type, t(`type.${c.type}`)])) };
}"""


# Was über sein Feld hinausragt: Texte über ihre Spalte oder Zeile, der Inhalt über die Seite. Und wie viel hinten über der Fußzeile frei bleibt
PRUEFEN = """() => {
  const mm = 297 / document.querySelector(".seite").getBoundingClientRect().width, zuviel = [], kasten = (n) => n.getBoundingClientRect();
  for (const feld of document.querySelectorAll(".monat h2, .karte, .kopf, .name, .bilder, .legende p, .kombis > h1, .hinweis, .unten section, .unten li > div, .seite")) {
    const text = document.createRange(), a = kasten(feld);
    text.selectNodeContents(feld);
    const b = text.getBoundingClientRect(), hoch = feld.matches(".name, .seite") ? [a.top - b.top, b.bottom - a.bottom] : [], raus = Math.max(a.left - b.left, b.right - a.right, ...hoch) * mm;
    if (raus > .3) zuviel.push(`${raus.toFixed(1)} mm: ${feld.textContent.trim().slice(0, 50) || feld.className}`);
  }
  const unten = Math.max(...[...document.querySelectorAll(".unten section > *, .gruppen > div > *")].map((n) => kasten(n).bottom));
  return [zuviel, Math.round((kasten(document.querySelector("footer")).top - unten) * mm)];
}"""


def main(sprachen):
    with app() as oeffnen:
        for lang in sprachen:
            s, p = oeffnen(lang), PAPIER[lang]
            kk, hh = holen(s, "koi-koi", lang), holen(s, "hachi-hachi", lang)
            kk |= s.evaluate(HOLEN)
            kk["deck"] = [c | {"ribbon": c.get("ribbon")} for c in kk["deck"]]
            assert sorted(c["id"] for c in kk["deck"]) == KARTEN
            zeigen(s, f"""<!DOCTYPE html><html lang="{lang}"><meta charset="utf-8"><title>Hanafuda: {p["titel"]}, {p["titel2"]}</title><style>{CSS}</style>
<div class="seite vorn" style="{MASSE[lang]}">{vorderseite(kk, p)}</div>
<div class="seite hinten" style="{MASSE[lang]}">{rueckseite(kk, hh, p)}<footer><span>{BLATT[lang]["karten"]}</span><b>{ADRESSE}</b></footer></div></html>""")
            zuviel, frei = s.evaluate(PRUEFEN)
            seiten = drucken(s, f"uebersicht-{lang}")
            print(f", unten {frei} mm frei")
            if zuviel or frei < 1 or seiten != 2:
                print("  passt nicht: MASSE oder Texte anpassen", *zuviel, sep="\n    ")
            s.context.close()


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a in PAPIER] or list(PAPIER))
