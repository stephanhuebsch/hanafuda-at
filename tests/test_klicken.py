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
