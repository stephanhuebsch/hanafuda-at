# Koi-Koi gegen einen Menschen: ganze Partie, Unterbrechungen aller Art, Aufgeben, Meldungen am Ende.
from tests.helfer import *

COUNTED = "return [store.gameStats('koikoi').played, store.gameStats('koikoi').won, store.get('coins')]"


def resign(page):
    page.click("#backBtn")
    page.wait_for_selector("#duelDialog[open]")
    answer(page, 0)


class Koikoi(Browser):
    def test_ganze_partie(self):
        """Beide spielen bis zum Ende: gleicher Tisch, passendes Ergebnis, Bilanz, Aufzeichnung"""
        a, b = self.world.player("Aiko", 10), self.world.player("Bertram", 10, **DESKTOP)
        meet(a, b)
        play((a, b), 4)
        same_table(self, a, b)
        play((a, b), seconds=90)
        titles = [text(p, "#winTitle") for p in (a, b)]
        self.assertIn(titles, [["Gewonnen!", "Verloren"], ["Verloren", "Gewonnen!"], ["Unentschieden", "Unentschieden"]])
        winner = b if titles[1] == "Gewonnen!" else a
        shot(winner, "gewonnen")
        self.assertRegex(text(winner, "#winSpeech"), "Du gegen .*: 1 zu 0" if titles[0] != titles[1] else "unentschieden")
        played, won, coins = run(winner, COUNTED)
        self.assertEqual((played, won), (1, int(titles[0] != titles[1])))
        self.assertGreater(coins, 250)
        winner.click("#reviewBtn")
        until(winner, "() => location.hash.startsWith('#partie/') && document.querySelectorAll('#table .card').length === 48")

    def test_unterbrechungen(self):
        """Neu laden, Neustart des Servers, „Zurück“: Danach sehen beide denselben Tisch und spielen weiter"""
        a, b = self.world.player("Chiyo"), self.world.player("Dieter", **WIDE_PHONE)
        meet(a, b)
        play((a, b), 3)
        a.reload()
        at_table(a)
        play((a, b), 3)
        same_table(self, a, b)
        self.world.stop()
        until(a, "() => /unterbrochen/.test(document.querySelector('#statusRound').textContent)")
        self.world.start()
        until(a, "() => !/unterbrochen/.test(document.querySelector('#statusRound').textContent)", seconds=20)
        play((a, b), 3)
        same_table(self, a, b)
        a.go_back()
        a.wait_for_selector("#duelDialog[open]")
        self.assertRegex(text(a, "#duelBody"), "Gegen Dieter, Runde 1 von 6")
        answer(a, 0)
        at_table(a)
        play((a, b), 2)
        same_table(self, a, b)

    def test_frueh_aufgegeben(self):
        """Der Sieg zählt in der Bilanz, bringt aber weder Münzen noch Erfolge. Und wer noch gefragt wird, ob er gehen will, wird es nicht mehr"""
        a, b = self.world.player("Emi"), self.world.player("Franz")
        meet(a, b)
        play((a, b), 1)
        a.click("#backBtn")
        a.wait_for_selector("#duelDialog[open]")
        resign(b)
        for p in (a, b): p.wait_for_selector("#winDialog[open]")
        until(a, "() => !document.querySelector('#duelDialog').open")
        if "0 zu 0" not in text(a, "#winText"): self.skipTest("Wer vier Karten eines Monats bekommt, gewinnt schon beim Austeilen. Dann war eine Runde zu Ende, und es gibt Münzen")
        self.assertRegex(text(a, "#winText"), "Franz hat aufgegeben.*keine Münzen und keine Erfolge")
        self.assertRegex(text(a, "#winSpeech"), "Du gegen Franz: 1 zu 0")
        self.assertEqual(run(a, COUNTED), [0, 0, 250]) # die 250 gibt es zur Begrüßung
        self.assertEqual(run(a, "return (store.get('marks').duelsWon || []).length"), 0)
        self.assertEqual(run(b, COUNTED), [1, 0, 250])

    def test_abgemeldet(self):
        """Mitten in der Partie auf einem anderen Gerät überall abgemeldet: Das steht dann auch da, und nach dem Anmelden geht es zurück"""
        a, b, other = self.world.player("Gerda"), self.world.player("Hans"), self.world.device("Zweitgerät")
        meet(a, b)
        run(other, "const c = await import('./js/account.js'); await c.login(...given); await c.logout(true)", ["Gerda", PASSWORD])
        a.wait_for_selector("#winDialog[open]", timeout=20000)
        self.assertEqual(text(a, "#winTitle"), "Nicht mehr angemeldet")
        shot(a, "abgemeldet")
        a.click("#homeBtn")
        until(a, "() => location.hash === '' && !document.querySelector('dialog[open]')")
        a.click("#homeSettingsBtn")
        a.click("[data-page=''] [data-goto=konto]")
        a.fill("#accountPassword", PASSWORD)
        a.press("#accountPassword", "Enter")
        a.wait_for_selector("#accountIn:not([hidden])")
        a.click("#settingsDialog [data-close]")
        a.wait_for_selector("#duelDialog[open]")
        answer(a, 0)
        at_table(a)
        play((a, b), 1)
        same_table(self, a, b)

    def test_schon_gezaehlt(self):
        """Ein anderes Gerät hat das Ergebnis schon abgeholt, und der Server wurde neu gestartet"""
        a, b = self.world.player("Ida"), self.world.player("Jonas")
        a.context.add_init_script("window.EventSource = class extends EventSource { constructor(...x) { super(...x); window.channel = this; } }")
        a.reload()
        ready(a)
        meet(a, b)
        a.evaluate("async () => { window.duel = (await import('./js/duel.js')).currentDuel(); window.channel.close(); }") # hört nichts mehr
        resign(b)
        b.wait_for_selector("#winDialog[open]")
        run(b, "const c = await import('./js/account.js'); await c.logout(); await c.login(...given); for (const r of (await c.request('GET', 'play')).results) await c.request('POST', 'play/claim', { match: r.id })", ["Ida", PASSWORD])
        self.world.stop()
        self.world.start()
        a.evaluate("() => window.duel.finished()")
        a.wait_for_selector("#winDialog[open]")
        self.assertEqual(text(a, "#winTitle"), "Partie schon beendet")
