# Einen Menschen als Gegner suchen, abbrechen, ihn nicht mehr treffen wollen.
from tests.helfer import *


class Suche(Browser):
    pace = 5

    def test_finden_und_abbrechen(self):
        a, b = self.world.player("Aiko"), self.world.player("Bertram", **DESKTOP)
        seek(a)
        answer(a, 0)
        until(a, "() => !document.querySelector('#duelDialog').open")
        self.assertEqual(a.evaluate("location.hash"), "")
        a.keyboard.press("Escape")
        until(a, "() => !document.querySelector('#opponentDialog').open")
        meet(a, b)
        self.assertIn("Bertram", a.locator(".plate-name").all_inner_texts())

    def test_wie_viele_suchen(self):
        """Beim Suchen steht da, wie viele andere das auch tun, für dieses Spiel und für das andere"""
        a, b, c = self.world.player("Karin"), self.world.player("Leo", locale="en-GB"), self.world.player("Mai", **{**SMALL, "locale": "ja-JP"})
        says = lambda page, words: until(page, "(words) => document.querySelector('.seek-others')?.innerText === words", words)
        seek(a, "hachihachi")
        says(a, "Außer dir sucht gerade niemand.")
        seek(b)
        says(a, "Außer dir sucht gerade 1 Person eine Partie Koi-Koi.")
        says(b, "1 other person is looking for a game of Hachi-Hachi.")
        shot(a, "suchen-de")
        shot(b, "suchen-en")
        seek(c, "hachihachi")
        says(a, "Außer dir suchen gerade 2 Personen: 1 für Koi-Koi, 1 für Hachi-Hachi.")
        says(b, "2 other people are looking for a game of Hachi-Hachi.")
        says(c, "今、ほかに2人が相手を探しています。こいこい1人、八八1人。")
        shot(a, "suchen-de-2")
        shot(c, "suchen-ja")

    def test_abbrechen_im_selben_augenblick(self):
        """Bricht jemand gerade ab, wenn sich jemand findet, sitzen beide am Tisch, statt dass einer unbemerkt verliert"""
        a, b = self.world.player("Chiyo", hurry=0), self.world.player("Dieter")
        choose_people(b)
        seek(a)
        # Das Abbrechen kommt erst an, wenn die Partie schon steht
        a.evaluate("() => { const ask = window.fetch; window.fetch = (url, o) => (o?.method === 'DELETE' ? new Promise((go) => { window.release = () => go(ask(url, o)); }) : ask(url, o)); }")
        answer(a, 0)
        b.locator("#opponentGo .btn.primary").click()
        at_table(b)
        a.evaluate("() => window.release()")
        at_table(a)

    def test_abbrechen_bei_langsamem_netz(self):
        """Die Absage kommt erst an, wenn man längst gegen einen Bot spielt: Dann fragt die App, ob man zu dem will, der wartet"""
        a, b = self.world.player("Ida"), self.world.player("Jonas")
        # Auch der Kanal ist langsam: Was der Server sagt, kommt nicht mehr an, und er merkt erst später, dass a weg ist
        a.context.add_init_script("""window.EventSource = class extends EventSource {
          set onmessage(f) { super.onmessage = (e) => { if (!window.slow) f(e); }; }
          close() { if (window.slow) setTimeout(() => super.close(), 6000); else super.close(); }
        }""")
        a.reload()
        ready(a)
        choose_people(b)
        seek(a)
        a.evaluate("() => { window.slow = true; const ask = window.fetch; window.fetch = (url, o) => (o?.method === 'DELETE' && /seek/.test(url) ? new Promise((go) => { window.release = () => go(ask(url, o)); }) : ask(url, o)); }")
        answer(a, 0)
        b.locator("#opponentGo .btn.primary").click()
        at_table(b)
        until(a, "() => !document.querySelector('#duelDialog').open")
        until(a, "() => !document.querySelector('.doors')")
        a.click(".tile[data-id=leicht]")
        a.locator("#opponentGo .btn.primary").click()
        until(a, "() => location.hash === '#koi-koi' && document.querySelectorAll('#table .card').length === 48")
        a.evaluate("() => { window.slow = false; window.release(); }")
        a.wait_for_selector("#duelDialog[open]")
        self.assertRegex(text(a, "#duelBody"), "Jonas wartet auf dich")
        shot(a, "wartet")
        answer(a, 0)
        at_table(a)
        play((a, b), 2)
        same_table(self, a, b)

    def test_nicht_mehr_treffen(self):
        a, b = self.world.player("Emi"), self.world.player("Franz")
        meet(a, b)
        play((a, b), 2)
        b.click("#backBtn")
        b.wait_for_selector("#duelDialog[open]")
        answer(b, 0)
        for p in (a, b): p.wait_for_selector("#winDialog[open]")
        a.click("#winBelow .text-btn")
        until(a, "() => /triffst du nicht mehr/.test(document.querySelector('#winBelow').innerText)")
        shot(a, "meiden")
        # Beide suchen noch einmal, und keiner findet den anderen
        # Eine Revanche gibt es damit auch nicht mehr. Franz merkt davon nichts: Er kann danach fragen, nur antwortet niemand
        self.assertEqual(text(a, "#againBtn"), "Anderen Gegner suchen")
        b.click("#againBtn")
        until(b, "() => document.querySelector('#winAgain').innerText.startsWith('Warte auf Emi')")
        a.wait_for_timeout(300)
        self.assertEqual(text(a, "#winAgain"), "")
        b.click("#otherBtn") # zuerst: Ist Emi fort, heißt der andere Knopf so, und diesen gibt es nicht mehr
        a.click("#againBtn")
        a.wait_for_timeout(2500)
        for p in (a, b): self.assertTrue(is_open(p, "#duelDialog"))
        for p in (a, b): p.locator("#duelActions button").last.click()
        # In der Statistik geht es rückgängig
        ready(a)
        until(a, "() => location.hash === '' && !document.querySelector('dialog[open]')")
        a.click("#homeSettingsBtn")
        a.click("[data-page=''] [data-goto=fortschritt]")
        a.click(".page:not([hidden]) [data-goto=statistik]")
        until(a, "() => /Franz/.test(document.querySelector('#avoided').innerText)")
        shot(a, "meiden-statistik")
        a.click("#avoided .text-btn")
        until(a, "() => !document.querySelector('#avoided').children.length")

    def test_hinweis_bei_verdecktem_fenster(self):
        """Ein anderer Tab liegt davor: Der Titel sagt es, und wer es erlaubt hat, bekommt eine Benachrichtigung"""
        a, b = self.world.player("Gerda", **DESKTOP), self.world.player("Hans")
        a.context.grant_permissions(["notifications"])
        a.evaluate("""() => { // Playwright kann nichts verdecken
          window.shown = [];
          window.Notification = Object.assign(class { constructor(title, { body }) { window.shown.push(body); } }, { permission: "granted" });
          window.hide = (on) => { Object.defineProperty(document, "hidden", { value: on, configurable: true }); document.dispatchEvent(new Event("visibilitychange")); };
        }""")
        title = a.title()
        seek(a)
        self.assertRegex(text(a, "#duelBody"), "bekommst eine Benachrichtigung")
        a.evaluate("() => window.hide(true)")
        seek(b)
        until(a, "() => /Gegen Hans/.test(document.title)")
        self.assertEqual(a.evaluate("() => window.shown.length"), 1)
        at_table(b)
        a.evaluate("() => window.hide(false)")
        self.assertEqual(a.title(), title)
        at_table(a)
