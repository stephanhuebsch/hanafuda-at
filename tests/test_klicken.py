# Wild herumklicken: Karten greifen, wenn es gar nicht passt, Knöpfe mehrmals drücken, Maus und Tastatur zugleich. Nichts davon darf eine Partie stehen lassen oder kosten.
from tests.helfer import *

HAND = """() => [...document.querySelectorAll("#table .card[aria-pressed]")].map((c) => { const r = c.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height * .3]; }).sort((a, b) => a[0] - b[0])"""
# Der gespeicherte Stand: Phase, wer dran ist, Karten je Hand, und ob sich damit weiterspielen lässt
STATE = "const s = store.match(given), E = await import(`./js/${given}-engine.js`); return s && { phase: s.phase, turn: s.turn, hands: s.hands.map((h) => h.length), valid: E.valid(s) }"
# Eine Partie, die mit einem beliebigen Zug nach dem anderen bis zum Ende der Runde given kommt; wer eine Kombination hat, hört auf
UNTIL_END = """const E = await import('./js/koikoi-engine.js'), C = await import('./js/capture.js');
  let s;
  do {
    s = Object.assign(E.newMatch(E.NINTENDO, 3, 0), { foes: ['leicht'] });
    for (;;) {
      if (s.phase === 'play') { const c = s.hands[s.turn][0]; C.play(s, c, C.matches(s.field, c)[0] ?? null); }
      else if (s.phase === 'draw') E.draw(s);
      else if (s.phase === 'pick') E.pick(s, C.matches(s.field, s.drawn)[0]);
      else if (s.phase === 'decide') E.decide(s, false);
      else if (s.round < given) E.nextRound(s);
      else break;
    }
  } while (s.result.instant || s.hands[0].length < 2);
  store.setMatch('koikoi', s);"""


def table(page, game="koikoi"):
    """Von der Startseite an den Tisch, gegen den zuletzt gewählten Gegner"""
    page.evaluate("(hash) => { history.pushState({ fromHome: true }, '', hash); dispatchEvent(new PopStateEvent('popstate')); }", "#koi-koi" if game == "koikoi" else "#hachi-hachi")
def lots(page):
    page.wait_for_selector(".card.lot")
    page.locator(".card.lot").first.click()
def my_turn(page): until(page, "() => document.querySelector('#statusText').textContent === 'Du bist am Zug'", seconds=30)
def cards(page): return page.locator("#table .card[aria-pressed]").count()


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
        x, y = page.evaluate(HAND)[-1]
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
