# Hachi-Hachi gegen Menschen: zu dritt mit Zuschauer, zu zweit mit einer Figur, aufgeben, während andere weiterspielen, mit der Hälfte aufhören.
import json, sqlite3
from tests.helfer import *


class HachiHachi(Browser):
    pace = 3 # sonst wartet man lange, ob noch ein dritter kommt

    def test_zu_dritt(self):
        """Drei spielen, jemand sieht zu, und einer gibt auf: Die anderen spielen weiter"""
        a, b, c = [self.world.player(n, 8, **o) for n, o in (("Aiko", PHONE), ("Bertram", DESKTOP), ("Chiyo", WIDE_PHONE))]
        meet(a, b, c, game="hachihachi")
        play((a, b, c), 6)
        same_table(self, a, b, c)
        while "Runde 1" in text(a, "#statusRound") or "Zug" not in text(a, "#statusRound"): play((a, b, c), 3)
        guest = self.world.device("Gast", 8, **DESKTOP)
        run(guest, "history.pushState({ fromHome: true, game: 'hachihachi' }, '', '#zuschauen'); dispatchEvent(new PopStateEvent('popstate'))")
        until(guest, "() => document.querySelectorAll('#table .card').length === 48", seconds=20)
        for name in ("Aiko", "Bertram", "Chiyo"): until(guest, "(name) => document.querySelector('#table').innerText.includes(name)", name)
        until(guest, "() => document.querySelectorAll('.card.placed').length > 0", seconds=20)
        shot(guest, "zuschauen")
        c.click("#backBtn")
        c.wait_for_selector("#duelDialog[open]")
        answer(c, 0)
        c.wait_for_selector("#winDialog[open]")
        self.assertEqual(text(c, "#winTitle"), "Verloren")
        play((a, b), 4)
        same_table(self, a, b)
        for p in (a, b): self.assertFalse(is_open(p, "#winDialog"))

    def test_zu_zweit(self):
        """Findet sich kein dritter, setzt sich eine Figur dazu. Geht der eine, gewinnt der andere"""
        a, b = self.world.player("Dieter"), self.world.player("Emi", locale="ja-JP")
        for p in (a, b): seek(p, "hachihachi")
        until(a, "() => /Jemand ist schon da/.test(document.querySelector('#duelBody').innerText)")
        at_table(a, b)
        play((a, b), 4)
        same_table(self, a, b)
        b.reload()
        at_table(b)
        play((a, b), 3)
        same_table(self, a, b)
        a.click("#backBtn")
        a.wait_for_selector("#duelDialog[open]")
        answer(a, 0)
        for p in (a, b): p.wait_for_selector("#winDialog[open]")
        self.assertRegex(text(b, "#winText"), "Dieterが投了しました")

    def test_mit_der_haelfte_aufhoeren(self):
        people = [self.world.player(n, 8, **DESKTOP) for n in ("Franz", "Gerda", "Hans")]
        meet(*people, game="hachihachi")
        play(people, 5)
        # In der gespeicherten Partie haben alle schon einmal weitergespielt
        for p in people: p.goto("about:blank")
        self.world.stop()
        db = sqlite3.connect(os.path.join(self.world.data, "konten.db"))
        (game, data), = db.execute("SELECT id, data FROM games").fetchall()
        match = json.loads(data)
        match["rounds"][-1]["start"]["goneOn"] = match["s"]["goneOn"] = [1, 1, 1]
        db.execute("UPDATE games SET data = ? WHERE id = ?", (json.dumps(match), game))
        db.commit()
        db.close()
        self.world.start()
        for p in people: p.goto(self.world.url + "#duell")
        at_table(*people)
        end, mover = time.time() + 20, None
        while not mover:
            assert time.time() < end, "niemand ist am Zug"
            for p in people:
                if text(p, "#statusText") == "Du bist am Zug": mover = p; break
                move(p) # eine offene Auswahl zu Ende bringen
            people[0].wait_for_timeout(100)
        mover.locator(".plate").first.click()
        mover.locator("#gameButtons button", has_text="Runde beenden").click()
        for p in people: until(p, "() => /Hälfte|hört vorzeitig/.test(document.querySelector('#gameDialog[open]')?.innerText)")
        self.assertGreaterEqual(play(people, 4), 4)
        same_table(self, *people)
