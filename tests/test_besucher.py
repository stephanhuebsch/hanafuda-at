# Besucherstatistik: Nur das Konto Admin kommt hin, und sie zeigt, wer da war. Was im Einzelnen zählt, prüft server/konten/besucher.test.mjs.
import urllib.request
from tests.helfer import *

# Ohne eigene Kennung wäre es ein Browser ohne Fenster, und Programme zählen nicht
REAL = dict(user_agent="Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36")
ENTRY = "#visitorsEntry"


class Besucher(Browser):
    def admin(self, **options):
        made = subprocess.run(["node", os.path.join(ROOT, "server/konten/konten.mjs"), "--tester", "Admin"], env={**os.environ, "STATE_DIRECTORY": self.world.data}, stdout=subprocess.PIPE, text=True, check=True)
        page = self.world.device("Admin", **{**DESKTOP, **options})
        run(page, "await (await import('./js/account.js')).login('Admin', given)", made.stdout.split()[-1])
        return page

    def fetch(self, agent, path):
        """Ein Programm holt eine Seite"""
        urllib.request.urlopen(urllib.request.Request(self.world.url + path, headers={"User-Agent": agent})).close()

    def test_nur_admin(self):
        """Wer kein Konto hat oder ein anderes, sieht den Eintrag nicht und bekommt auch vom Server nichts"""
        guest, other = self.world.device("Gast", **DESKTOP), self.world.player("Ayame", **DESKTOP)
        for page, status in ((guest, 401), (other, 403)):
            page.click("#homeSettingsBtn")
            page.wait_for_selector("#settingsDialog [data-goto=konto]")
            self.assertFalse(page.locator(ENTRY).is_visible())
            self.assertEqual(page.evaluate("async () => (await fetch('api/visitors')).status"), status)
        # Auch nicht, wer sich selbst dafür hält
        run(other, "store.setTester(true); const i = JSON.parse(localStorage.getItem('hanafuda-konto')); localStorage.setItem('hanafuda-konto', JSON.stringify({ ...i, name: 'Admin' }))")
        self.assertEqual(other.evaluate("async () => (await fetch('api/visitors')).status"), 403)

    def test_zahlen(self):
        """Ein Handy schaut vorbei, und der Betreiber sieht es"""
        with_phone = self.world.device("Handy", **PHONE, **REAL)
        until(with_phone, "() => !document.querySelector('#online').hidden")
        for agent, path in (("ChatGPT-User/1.0", "en/koi-koi-rules.html"), ("GPTBot/1.4", "llms.txt"), ("curl/8", "llms.txt")): self.fetch(agent, path)
        page = self.admin() # ohne eigene Kennung: Vor dem Anmelden zählte er sonst manchmal als Gast
        page.click("#homeSettingsBtn")
        page.click(ENTRY)
        page.wait_for_selector("#visitors .chart svg")
        tiles = page.locator("#visitors .tiles dd").all_inner_texts()
        self.assertEqual(tiles[1:3], ["1", "1"]) # Besucher, Besuche
        everything = text(page, "#visitors")
        for word in ("Android", "Chrome", "Handy", "Das Spiel selbst", "Deutsch", "Unter 1 Minute", "Unbekannt"): self.assertIn(word, everything)
        self.assertNotIn("Computer 1", everything) # das wäre er selbst
        # KIs stehen für sich, Programme ohne bekannten Namen nirgends
        for word in ("weil jemand sie fragt: 1", "für ihre Suche: 1", "Suchmaschinen: 0", "ChatGPT", "en/koi-koi-rules.html", "GPTBot (OpenAI)", "llms.txt"): self.assertIn(word, everything)
        self.assertNotIn("curl", everything)
        shot(page, "besucher")
        # Mit der Maus und mit den Tasten zu jedem Wert
        self.assertFalse(page.locator("#visitors .tip").first.is_visible())
        page.locator("#visitors .chart").first.hover()
        self.assertIn("1 Besucher", text(page, "#visitors .tip >> nth=0"))
        page.mouse.move(5, 5)
        page.locator("#visitors .chart").first.focus()
        page.keyboard.press("ArrowRight")
        self.assertIn("1 Besucher", text(page, "#visitors .tip >> nth=0"))
        # Ein anderer Zeitraum: heute nach Stunden
        page.locator("#visitorRanges button").first.click()
        until(page, "() => document.querySelectorAll('#visitors .chart .bar').length === 24 && !document.querySelector('#visitors.waits')")
        page.locator("#visitors .visit-table summary").first.click()
        self.assertEqual(page.locator("#visitors .visit-table").first.locator("tbody tr").count(), 24)
        # Zurück zur Übersicht; abgemeldet ist der Eintrag weg
        page.click("#settingsDialog [data-back]")
        self.assertTrue(page.locator(ENTRY).is_visible())
        run(page, "await (await import('./js/account.js')).logout()")
        until(page, "() => document.querySelector('#visitorsEntry').hidden")

    def test_ohne_verbindung(self):
        """Dann steht da, woran es liegt"""
        page = self.admin()
        page.route("**/api/visitors*", lambda route: route.abort())
        page.click("#homeSettingsBtn")
        page.click(ENTRY)
        until(page, "() => document.querySelector('#visitorStatus').innerText.includes('nicht zu erreichen')")
        self.assertEqual(page.locator("#visitors section").count(), 0)

    def test_schmal(self):
        """Auf kleinen Handys ragt nichts über den Rand, auch japanisch"""
        for agent, path in (("ChatGPT-User", "en/play-hanafuda-online.html"), ("Google-CloudVertexBot", "regeln/hachi-hachi-de.pdf"), ("Googlebot", "")): self.fetch(agent, path)
        for device in (SMALL, WIDE_PHONE):
            page = self.admin(**device, locale="ja-JP")
            page.click("#homeSettingsBtn")
            page.click(ENTRY)
            page.wait_for_selector("#visitors .chart svg")
            self.assertEqual(page.evaluate("() => { const body = document.querySelector('#settingsDialog .sheet-body'); return body.scrollWidth - body.clientWidth; }"), 0)
