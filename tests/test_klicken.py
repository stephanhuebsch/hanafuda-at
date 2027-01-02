# Wild herumklicken: Karten greifen, wenn es gar nicht passt, Knöpfe mehrmals drücken, Maus und Tastatur zugleich. Nichts davon darf eine Partie stehen lassen oder kosten.
from tests.helfer import *

HAND = """() => [...document.querySelectorAll("#table .card[aria-pressed]")].map((c) => { const r = c.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height * .3]; }).sort((a, b) => a[0] - b[0])"""
# Der gespeicherte Stand: Phase, wer dran ist, Karten je Hand, und ob sich damit weiterspielen lässt
STATE = "const s = store.match(given), E = await import(`./js/${given}-engine.js`); return s && { phase: s.phase, turn: s.turn, hands: s.hands.map((h) => h.length), valid: E.valid(s) }"
# Eine Partie, die mit einem beliebigen Zug nach dem anderen bis zum Ende der Runde given kommt; wer eine Kombination hat, hört auf
UNTIL_END = """const E = await import('./js/koikoi-engine.js'), C = await import('./js/capture.js');
  let s;
  do {
    s = Object.assign(E.newMatch({ ...E.NINTENDO, instant: false }, 3, 0), { foes: ['leicht'] });
    for (;;) {
      if (s.phase === 'play') { const c = s.hands[s.turn][0]; C.play(s, c, C.matches(s.field, c)[0] ?? null); }
      else if (s.phase === 'draw') E.draw(s);
      else if (s.phase === 'pick') E.pick(s, C.matches(s.field, s.drawn)[0]);
      else if (s.phase === 'decide') E.decide(s, false);
      else if (s.round < given) E.nextRound(s);
      else break;
    }
  } while (s.hands[0].length < 2);
  store.setMatch('koikoi', s);"""


def table(page, game="koikoi"):
    """Von der Startseite an den Tisch, gegen den zuletzt gewählten Gegner. Ohne Sofortpunkte: Damit wäre jede hundertste Runde nach dem Austeilen zu Ende, und niemand käme an den Zug"""
    run(page, "store.set('koikoi', { ...store.get('koikoi'), rules: { ...store.get('koikoi')?.rules, instant: false } })")
    page.evaluate("(hash) => { history.pushState({ fromHome: true }, '', hash); dispatchEvent(new PopStateEvent('popstate')); }", "#koi-koi" if game == "koikoi" else "#hachi-hachi")
def lots(page):
    page.wait_for_selector(".card.lot")
    page.locator(".card.lot").first.click()
def my_turn(page): until(page, "() => document.querySelector('#statusText').textContent === 'Du bist am Zug'", seconds=30)
def cards(page): return page.locator("#table .card[aria-pressed]").count()
def at_rest(page):
    """Wartet, bis am Tisch keine Karte mehr fliegt. Vorher trifft ein Tipp nicht die Karte, die man meint"""
    until(page, """async () => {
      const places = () => [...document.querySelectorAll("#table .card")].map((c) => { const r = c.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; }).join(), before = places();
      await new Promise((done) => setTimeout(done, 150));
      return before === places();
    }""")


class Klicken(Browser):
    def test_beim_austeilen_sortieren(self):
        """Wer schon Karten umsteckt, während noch ausgeteilt wird, bekommt trotzdem alle"""
        page = self.world.device("Sortierer", **DESKTOP)
        table(page)
        lots(page)
        until(page, "() => { const n = document.querySelectorAll('#table .card[aria-pressed]').length; return n > 2 && n < 8; }", seconds=20)
        first, *_, last = page.evaluate(HAND)
        page.mouse.move(*first)
        page.mouse.down()
        page.mouse.move(first[0] + 12, first[1])
        page.mouse.move(last[0] + 60, last[1], steps=6)
        page.wait_for_timeout(120)
        page.mouse.up()
        until(page, "() => /Zug$/.test(document.querySelector('#statusText').textContent)", seconds=20)
        state = run(page, STATE, "koikoi")
        self.assertTrue(state["valid"], state)
        self.assertEqual(state["hands"][0], 8)

    def test_karte_halten_bis_zur_naechsten_runde(self):
        """Hält man eine Karte fest, während die nächste Runde beginnt, fällt sie aus der Hand"""
        page = self.world.device("Halter", **DESKTOP)
        run(page, UNTIL_END, 1)
        table(page)
        page.wait_for_selector("#gameDialog[open]")
        x, y = page.evaluate(HAND)[-1][0], DESKTOP["viewport"]["height"] - 10 # ganz unten: Mit zwei Kombinationen reicht das Ergebnis bis über die Mitte der Karte
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 20, y - 10, steps=3)
        until(page, "() => !!document.querySelector('.card.held')")
        page.locator("#gameButtons button").first.focus()
        page.wait_for_timeout(500)
        page.keyboard.press("Enter")
        until(page, "() => !document.querySelector('.card.held')")
        for i in range(30):
            page.mouse.move(x - i * 8, y)
            page.wait_for_timeout(60)
        page.mouse.up()
        until(page, "() => /Zug$/.test(document.querySelector('#statusText').textContent)", seconds=20)
        state = run(page, STATE, "koikoi")
        self.assertTrue(state["valid"], state)
        # Der Tisch hört wieder auf die Maus
        my_turn(page)
        page.mouse.move(*page.evaluate(HAND)[0])
        page.mouse.down()
        page.mouse.move(600, 300, steps=4)
        until(page, "() => !!document.querySelector('.card.held')")
        page.mouse.up()

    def test_maus_und_tastatur_zugleich(self):
        """Solange die Maus eine Karte hält, spielt die Tastatur keine"""
        page = self.world.device("Beides", **DESKTOP)
        table(page)
        lots(page)
        my_turn(page)
        page.wait_for_timeout(300)
        x, y = page.evaluate(HAND)[0]
        page.mouse.move(x, y)
        page.mouse.down()
        until(page, "() => !!document.querySelector('.card.held')")
        for key in ("1", "1", "Enter", "2", "2", "Enter"): page.keyboard.press(key)
        page.wait_for_timeout(300)
        self.assertEqual([run(page, STATE, "koikoi")["hands"][0], cards(page)], [8, 8])
        page.mouse.up()
        for key in ("1", "1"): page.keyboard.press(key)
        if page.evaluate("() => !!document.activeElement?.matches('.card.match, .slot')"): page.keyboard.press("Enter")
        until(page, "() => document.querySelectorAll('#table .card[aria-pressed]').length === 7")

    def test_kopfzeile_nach_dem_zuruecklegen(self):
        """Wer eine Karte wählt und dann doch wieder in die Hand zurücklegt, dem sagt die Kopfzeile nicht mehr, er solle eine markierte nehmen"""
        page = self.world.device("Zögerer", **DESKTOP)
        table(page)
        lots(page)
        my_turn(page)
        page.wait_for_timeout(300)
        x, y = page.evaluate(HAND)[2]
        page.mouse.click(x, y)
        until(page, "() => document.querySelector('#statusText').textContent !== 'Du bist am Zug'")
        page.mouse.down()
        page.mouse.move(x + 30, y + 5, steps=4)
        page.wait_for_timeout(100)
        page.mouse.up()
        page.wait_for_timeout(200)
        self.assertEqual([page.locator(".card[aria-pressed=true]").count(), text(page, "#statusText")], [0, "Du bist am Zug"])

    def test_neben_dem_tisch_losgelassen(self):
        """Drückt man auf eine Karte am Tisch und lässt erst über der Kopfzeile los, klebt die nächste Handkarte nicht am Zeiger"""
        page = self.world.device("Abrutscher", **DESKTOP)
        table(page)
        lots(page)
        my_turn(page)
        page.wait_for_timeout(300)
        r = page.locator("#table .card.placed").first.bounding_box()
        page.mouse.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        page.mouse.down()
        page.mouse.move(600, 4, steps=5)
        page.mouse.up()
        page.mouse.click(*page.evaluate(HAND)[0])
        page.wait_for_timeout(400)
        self.assertEqual(page.locator(".card.held").count(), 0)
        self.assertEqual(page.locator(".card[aria-pressed=true]").count(), 1)

    def test_mehrmals_zurueck(self):
        """Wer den Pfeil mehrmals drückt, landet auf der Startseite und nicht auf der Seite, von der er kam"""
        page = self.world.device("Ungeduldig", **DESKTOP)
        for press in (lambda: [page.mouse.click(x, y) for _ in range(4)], lambda: page.evaluate("() => { for (let i = 0; i < 4; i++) document.querySelector('#backBtn').click(); }")):
            table(page)
            page.wait_for_selector(".card.lot")
            r = page.locator("#backBtn").bounding_box()
            x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
            press()
            page.wait_for_timeout(700)
            self.assertEqual(page.url, self.world.url)
            self.assertEqual(page.evaluate("document.documentElement.dataset.view"), "home")
            page.keyboard.press("Escape")

    def test_doppelt_richtig_spielen(self):
        """Ein Doppelklick nach dem Lernspiel öffnet die Gegnerwahl, und nur sie"""
        page = self.world.device("Doppelt", **DESKTOP)
        run(page, UNTIL_END, 3)
        table(page)
        page.wait_for_selector("#gameDialog[open]")
        page.wait_for_timeout(500)
        page.locator("#gameButtons button").first.click()
        page.wait_for_selector("#winDialog[open]")
        page.wait_for_timeout(500)
        page.evaluate("document.querySelector('#realBtn').hidden = false") # sonst nur nach dem Lernspiel
        page.locator("#realBtn").dblclick()
        page.wait_for_selector("#opponentDialog[open]:not(.behind)")
        page.wait_for_timeout(1200)
        self.assertFalse(is_open(page, "#winDialog"))

    def test_verirrte_klicks_antworten_nicht(self):
        """Geht unter dem Zeiger ein Fenster auf, zählt ein Klick erst, wenn man es gesehen haben kann: weder für „Aufhören“ noch für die Knöpfe unter dem Ergebnis"""
        page = self.world.device("Eilig", **DESKTOP)
        run(page, UNTIL_END, 3)
        table(page)
        page.wait_for_selector("#gameDialog[open]")
        page.wait_for_timeout(600)
        page.locator("#gameButtons button").first.dblclick()
        page.wait_for_timeout(900)
        self.assertEqual([is_open(page, "#winDialog"), run(page, "return store.gameStats('koikoi').played")], [True, 1])
        # Eine Frage am Tisch, und schon im selben Augenblick ein Druck auf ihren ersten Knopf; später zählt er
        for wait, there in ((0, True), (150, True), (600, False)):
            page.evaluate("""async (wait) => {
              const { ask } = await import("./js/dialogs.js");
              ask({ title: "?", body: [], buttons: [{ label: "Aufhören", value: false }, { label: "Koi-Koi", value: true }] });
              setTimeout(() => document.querySelector("#gameButtons button").click(), wait);
            }""", wait)
            page.wait_for_timeout(wait + 250)
            self.assertEqual(is_open(page, "#gameDialog"), there, wait)

    def test_fenster_mit_folgen(self):
        """Ein Doppelklick kauft nichts und verwirft keine angefangene Partie, in anderen Fenstern zählt dagegen jeder Klick sofort"""
        page = self.world.device("Hastig", **DESKTOP)
        run(page, "store.set('coins', 100000)")
        page.click("#shopBtn")
        page.wait_for_selector("#shopDialog[open]")
        press = "async ([open, then]) => { const { t } = await import('./js/i18n.js'); document.querySelector(open).click(); await new Promise((r) => setTimeout(r, 100)); [...document.querySelectorAll(then)].at(-1).click(); }"
        page.evaluate(press, ["#shopDialog .choice", "#buyBtn"])
        page.wait_for_timeout(700)
        self.assertEqual([is_open(page, "#buyDialog"), run(page, "return store.get('coins')")], [True, 100000])
        page.click("#buyBtn")
        until(page, "() => !document.querySelector('#buyDialog').open")
        self.assertLess(run(page, "return store.get('coins')"), 100000)
        page.evaluate("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
        run(page, UNTIL_END, 3)
        page.evaluate(press, ["#koikoiBtn", "#gameButtons button"]) # der letzte Knopf verwirft sie
        page.wait_for_timeout(700)
        self.assertEqual([is_open(page, "#gameDialog"), run(page, "return !!store.match('koikoi')")], [True, True])
        page.keyboard.press("Escape")
        page.evaluate(press.replace("100", "0"), ["#homeSettingsBtn", "#settingsDialog [data-goto=spiel]"])
        page.wait_for_selector("#settingsDialog [data-page=spiel]:not([hidden])")

    def test_doppelt_loeschen(self):
        """Wer doppelt auf „Zurücksetzen“ oder „Löschen“ drückt, hat die Rückfrage noch nicht beantwortet"""
        page = self.world.device("Löscher", **SMALL)
        run(page, "store.count('koikoi', 'won')")
        page.click("#homeSettingsBtn")
        page.click("#settingsDialog [data-goto=fortschritt]")
        page.wait_for_selector("#resetWins")
        page.evaluate("() => { document.querySelector('#resetWins').click(); document.querySelector('#resetWinsConfirm [data-yes]').click(); }")
        page.wait_for_timeout(100)
        self.assertEqual([page.locator("#resetWinsConfirm").is_visible(), run(page, "return store.gameStats('koikoi').won")], [True, 1])
        page.locator("#resetWinsConfirm:not([data-unseen]) [data-yes]").click()
        until(page, "async () => !(await import('./js/store.js')).gameStats('koikoi').won")

    def test_doppelt_anderen_gegner(self):
        """„Anderen Gegner suchen“ sucht auch nach einem Doppelklick, statt auf die Startseite zu führen"""
        a, b = [self.world.player(n, **DESKTOP) for n in ("Ida", "Jan")]
        meet(a, b)
        a.click("#backBtn")
        a.wait_for_selector("#duelDialog[open]")
        answer(a, 0)
        b.wait_for_selector("#winDialog[open]")
        until(b, "() => !document.querySelector('#otherBtn').hidden")
        b.wait_for_timeout(300)
        b.locator("#otherBtn").dblclick()
        b.wait_for_timeout(1500)
        self.assertEqual([b.evaluate("location.hash"), is_open(b, "#duelDialog")], ["#duell", True])

    def test_doppelt_auf_die_tischkarte(self):
        """Wer die passende Karte am Tisch doppelt antippt, spielt sie, und sie geht nicht auch noch groß auf. Später zeigt ein Tipp sie wieder groß"""
        page = self.world.device("Doppeltipper", **PHONE)
        # Die erste Karte passt zu genau einer; danach gibt es nichts zu wählen, und ohne die Schale, die man selbst hat, kann noch niemand gewinnen
        card = run(page, """const E = await import('./js/koikoi-engine.js'), { matches } = await import('./js/capture.js'), { DECK, cardLabel } = await import('./js/cards.js'), cup = DECK.findIndex((c) => c.id === '09-tane');
          const good = (s, c) => { const [take, ...more] = matches(s.field, c); return c !== cup && take !== undefined && !more.length && matches(s.field.filter((x) => x !== take), s.deck.at(-1)).length !== 2; };
          let s, c; do { s = Object.assign(E.newMatch({ ...E.NINTENDO, instant: false }, 3, 0), { foes: ['leicht'] }); c = s.hands[0].find((x) => good(s, x)); } while (s.phase !== 'play' || !s.hands[0].includes(cup) || c === undefined);
          store.setMatch('koikoi', s); return cardLabel(DECK[c]);""")
        table(page)
        my_turn(page)
        at_rest(page)
        r = page.locator(f"#table .card[aria-pressed][aria-label='{card}']").first.bounding_box()
        page.touchscreen.tap(r["x"] + 14, r["y"] + r["height"] * .4) # nur links ist sie nicht verdeckt
        page.wait_for_selector(".card.match")
        r = page.locator(".card.match").bounding_box()
        spot = (r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        page.touchscreen.tap(*spot)
        page.touchscreen.tap(*spot)
        page.wait_for_timeout(900)
        self.assertEqual([page.locator("#table .card[aria-pressed]").count(), is_open(page, "#viewer")], [7, False])
        until(page, "() => document.querySelector('#statusRound').textContent.includes('Zug 2')", seconds=30) # erst dann ist auch der Gegner fertig
        my_turn(page)
        at_rest(page)
        # Eine Karte im Feld, die sind am größten. Auf einem Stoß gewonnener Karten zeigte der erste Tipp nur das Schild
        page.touchscreen.tap(*page.evaluate("""() => {
          const r = [...document.querySelectorAll("#table .card.placed")].map((c) => c.getBoundingClientRect()).sort((a, b) => b.width - a.width)[0];
          return [r.x + r.width / 2, r.y + r.height / 2];
        }"""))
        page.wait_for_selector("#viewer[open]")

    def piles(self, page, game, taken):
        """An den Tisch, an dem jeder schon so viele Karten gewonnen hat. Liefert sie, je Spieler. Die zuletzt gewonnene liegt obenauf und ist kein Kasu: Von denen heißen manche gleich"""
        won = run(page, """const [game, taken] = given, E = await import(`./js/${game}-engine.js`), R = await import(`./js/${game}-rules.js`), { DECK } = await import('./js/cards.js');
          const s = E.newMatch({ ...R[game].rules(), instant: false }, 3, 0);
          s.foes = ['leicht', 'mittel'].slice(0, s.hands.length - 1);
          if (s.phase === 'hands') E.begin(s);
          s.phase = 'play'; s.turn = 0; s.result = null;
          taken.forEach((n, who) => s.taken[who].push(...s.deck.splice(0, n).sort((a, b) => (DECK[b].type === 'kasu') - (DECK[a].type === 'kasu'))));
          store.setMatch(game, s); return s.taken;""", [game, taken])
        table(page, game)
        my_turn(page)
        at_rest(page)
        return won
    def middle(self, page, card):
        return page.evaluate("""async (c) => {
          const { DECK, cardLabel } = await import("./js/cards.js");
          const r = [...document.querySelectorAll("#table .card.placed[aria-hidden=true]")].find((e) => e.getAttribute("aria-label") === cardLabel(DECK[c])).getBoundingClientRect();
          return [r.x + r.width / 2, r.y + r.height / 2];
        }""", card)
    def sections(self, page):
        """Was im Raster liegt: je Abschnitt die Namen der Karten"""
        return page.evaluate("[...document.querySelectorAll('#viewerGrid section')].map((s) => [...s.querySelectorAll('.mini')].map((m) => m.getAttribute('aria-label')))")
    def expected(self, page, cards):
        return run(page, """const { DECK, cardLabel } = await import('./js/cards.js'), { t } = await import('./js/i18n.js');
          return ['hikari', 'tane', 'tanzaku', 'kasu'].map((type) => given.filter((c) => DECK[c].type === type).sort((a, b) => a - b).map((c) => t('viewLarge', cardLabel(DECK[c]))));""", cards)

    def test_gewonnene_karten(self):
        """Ein Klick auf einen Stoß gewonnener Karten zeigt alle, nach Arten geordnet, von jedem Spieler. Von dort geht es zu einer Karte und wieder zurück"""
        page = self.world.device("Sammler", **DESKTOP)
        won = self.piles(page, "hachihachi", [9, 0, 5])
        at = self.middle(page, won[0][-1])
        page.mouse.move(*at)
        page.wait_for_selector(".pile-sign.on")
        page.mouse.click(*at)
        page.wait_for_selector("#viewer[open].as-grid.as-piles")
        self.assertEqual(self.sections(page), self.expected(page, won[0]))
        for who in (2, 1, 0):
            page.locator("#pilesBar button").nth(who).click()
            self.assertEqual([self.sections(page), page.locator("#pilesBar [aria-pressed=true]").count(), page.locator("#pilesBar button").nth(who).get_attribute("aria-pressed")], [self.expected(page, won[who]), 1, "true"])
        page.locator("#viewerGrid .mini").nth(3).click()
        page.wait_for_selector("#viewer:not(.as-grid) .slide.near .big-card > *")
        self.assertEqual(page.locator("#viewerCount").text_content(), "4 von 9")
        page.keyboard.press("Escape")
        page.wait_for_selector("#viewer.as-grid.as-piles")
        until(page, "() => !document.querySelector('.viewer-fly')")
        self.assertEqual(self.sections(page), self.expected(page, won[0]))
        page.keyboard.press("Escape")
        until(page, "() => !document.querySelector('#viewer').open")
        # Danach ist die Sammlung wieder wie immer
        run(page, "const { openViewer } = await import('./js/viewer.js'), { DECK } = await import('./js/cards.js'); openViewer(DECK, { browse: true });")
        self.assertEqual([page.locator("#viewerGrid .mini").count(), page.locator("#viewerModes").is_visible(), page.locator("#pilesBar").is_visible()], [48, True, False])

    def test_gewonnene_karten_am_handy(self):
        """Am Handy zeigt der erste Tipp nur, wie viele es sind, erst der zweite öffnet sie. Was der Gegner inzwischen gewinnt, kommt dazu"""
        page = self.world.device("Tipper", **PHONE)
        won = self.piles(page, "koikoi", [7, 4])
        at = self.middle(page, won[1][-1])
        page.touchscreen.tap(*at)
        page.wait_for_selector(".pile-sign.on")
        self.assertFalse(is_open(page, "#viewer"))
        page.touchscreen.tap(*at)
        page.wait_for_selector("#viewer[open].as-grid.as-piles")
        self.assertEqual(self.sections(page), self.expected(page, won[1]))
        page.tap("#viewerClose")
        until(page, "() => !document.querySelector('#viewer').open")
        # Jemand gewinnt eine Karte, während das Raster offen ist
        run(page, """const { DECK } = await import('./js/cards.js'), { openPiles, refreshPiles } = await import('./js/viewer.js'), [a, b] = given;
          window.now = [a, b]; openPiles({ who: 1, owners: () => window.now.map((cards, i) => ({ name: `${i}`, cards: cards.map((c) => DECK[c]) })), place: (card) => document.querySelectorAll('#table .card')[DECK.indexOf(card)] });
          window.now = [a.slice(1), [...b, a[0]]]; refreshPiles();""", won)
        self.assertEqual(self.sections(page), self.expected(page, [*won[1], won[0][0]]))
        self.assertEqual([x.split("\n")[-1] for x in page.locator("#pilesBar button").all_inner_texts()], ["6 Karten", "5 Karten"])
