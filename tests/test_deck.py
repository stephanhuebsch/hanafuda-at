# Ein eigenes Deck teilen, als Link und als Bild, und ein solches Deck bekommen
import re
from tests.helfer import *

# Mischt ein Deck aus den Designs in given, gibt sie dem Spieler und öffnet es in der Kartensammlung. Erst wenn die App
# ganz da ist, sonst schließt sie es beim Laden wieder
OPEN = """await import('./js/app.js'); const { DECK } = await import('./js/cards.js'), { openViewer } = await import('./js/viewer.js');
  store.set('owned', given.map((id) => `design:${id}`));
  store.set('decks', [{ id: 'eigen-1', name: 'Über „Alles“ / 花 😀', cards: Object.fromEntries(DECK.map((c, i) => [c.id, given[i % given.length]])) }]);
  openViewer(DECK, { build: store.get('decks')[0] });"""


class Deck(Browser):
    def share(self, page, *designs):
        run(page, OPEN, list(designs))
        page.wait_for_selector("#viewer[open] #deckShare")
        page.wait_for_timeout(600)
        shot(page, f"werkbank-{page.name}")
        page.click("#deckShare")
        page.wait_for_selector("#duelDialog[open] .deck-spread")
        page.wait_for_timeout(400)
        shot(page, f"teilen-{page.name}")
        return text(page, "#duelDialog .invite-link")

    def test_link_und_bild(self):
        a, b = self.world.device("Absender", **DESKTOP), self.world.device("Empfänger", **PHONE)
        link = self.share(a, "mantia", "ukiyoe", "schrift", "minimal", "gold", "neon")
        self.assertRegex(link, r"#deck/[^/]+/mantia\.ukiyoe\.schrift\.minimal\.gold\.neon/[0-9A-Za-z]{48}$")
        with a.expect_download(timeout=30000) as got: a.locator(".invite-ways .btn").last.click()
        self.assertEqual(got.value.suggested_filename, "Über „Alles“ - 花 😀.jpg")
        size = os.path.getsize(got.value.path())
        self.assertTrue(100_000 < size < 1_500_000, size)
        if os.environ.get("BILDER"): shutil.copy(got.value.path(), os.path.join(os.environ["BILDER"], "deck.jpg"))
        # Der andere hat noch keines der Designs außer dem ersten
        b.goto("about:blank"); b.goto(link)
        b.wait_for_selector("#duelDialog[open] .deck-spread")
        b.wait_for_timeout(600)
        shot(b, "bekommen")
        self.assertIn("Über „Alles“ / 花 😀", text(b, "#duelBody"))
        self.assertRegex(text(b, "#duelBody"), "fehlen dafür noch Ukiyo-e")
        answer(b, 0)
        b.wait_for_selector("#viewer[open] .workbench")
        self.assertEqual(run(b, "return location.hash"), "")
        self.assertEqual(run(b, "return store.get('decks').map((d) => [d.name, Object.keys(d.cards).length, new Set(Object.values(d.cards)).size])"), [["Über „Alles“ / 花 😀", 48, 6]])
        self.assertIn("8 von 48", text(b, ".deck-count"))
        shot(b, "uebernommen")
        b.keyboard.press("Escape")
        until(b, "() => !document.querySelector('#viewer').open")
        # Sobald er alle hat, kann er damit spielen; noch einmal übernehmen geht nicht
        run(b, "store.set('owned', ['ukiyoe', 'schrift', 'minimal', 'gold', 'neon'].map((id) => `design:${id}`))")
        b.goto("about:blank"); b.goto(link)
        until(b, "() => document.querySelector('#duelBody').innerText.includes('hast du schon')")
        answer(b, 0)
        b.wait_for_selector("#viewer[open] #deckUse")
        b.click("#deckUse")
        until(b, "() => !document.querySelector('#viewer').open")
        self.assertEqual(run(b, "return [store.get('design'), store.get('decks').length]"), ["eigen-1", 1])

    def test_fremde_und_kaputte_links(self):
        page = self.world.device("Empfänger", **SMALL)
        def visit(rest):
            page.goto("about:blank"); page.goto(f"{self.world.url}#deck/{rest}")
            page.wait_for_selector("#duelDialog[open]")
        for rest in ("", "Name", "Name/mantia/000", "Name/mantia/" + "1" * 48, "Name/gibtesnicht/" + "0" * 48, "Name/mantia/" + "0" * 49):
            visit(rest)
            self.assertIn("unvollständig", text(page, "#duelBody"), rest)
        answer(page, 0)
        until(page, "() => !location.hash && !document.querySelector('dialog[open]')")
        # Der Name kommt von irgendwem: Er ist nur Text, und nie länger als ein eigener
        visit("%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E%E2%80%AE/mantia/" + "0" * 48)
        self.assertEqual(text(page, "#duelBody strong"), "<img src=x onerror=alert")
        answer(page, 1)
        until(page, "() => !location.hash && !document.querySelector('dialog[open]')")
        visit("%E0%A4/mantia/" + "0" * 48) # kein gültiger Name
        self.assertEqual(text(page, "#duelBody strong"), "Mein Deck 1")
        answer(page, 0)
        page.wait_for_selector("#viewer[open] #deckShare")

    def test_weggefallene_designs(self):
        """Schiefer und Nachtblau gibt es nicht mehr: Überall gilt dafür Tiefschwarz, und niemand verliert Münzen"""
        page = self.world.device("Alter Stand", **DESKTOP)
        def after(**state):
            """Lädt die App mit diesem Spielstand"""
            page.evaluate("(state) => localStorage.setItem('hanafuda', JSON.stringify({ rev: 2, ...state }))", state)
            page.reload(); ready(page)
            return run(page, "return [store.get('design'), store.get('owned'), store.get('coins')]")
        self.assertEqual(after(design="schiefer", owned=["design:schiefer"], coins=30), ["schwarz", ["design:schwarz"], 30])
        self.assertEqual(after(design="nachtblau", owned=["design:nachtblau", "design:gold", "design:schwarz", "design:schiefer"], coins=30), ["schwarz", ["design:schwarz", "design:gold"], 430])
        page.reload(); ready(page) # und nur einmal
        self.assertEqual(run(page, "return store.get('coins')"), 430)
        after(owned=["design:nachtblau"], decks=[dict(id="eigen-1", name="Nacht", cards={"01-hikari": "nachtblau", "01-tanzaku": "schiefer", "01-kasu-1": "mantia"})])
        self.assertEqual(run(page, "return store.get('decks')[0].cards"), {"01-hikari": "schwarz", "01-tanzaku": "schwarz", "01-kasu-1": "mantia"})
        # „Animiert“ zeigte die Bilder von „Klassisch“, und das hat jeder: Der Preis kommt ganz zurück, und auch das nur einmal
        self.assertEqual(after(design="animiert", owned=["design:animiert", "design:gold"], coins=30), ["mantia", ["design:gold"], 230])
        page.reload(); ready(page)
        self.assertEqual(run(page, "return store.get('coins')"), 230)
        # Geteilte Links gelten weiter
        page.goto("about:blank"); page.goto(f"{self.world.url}#deck/Nacht/schiefer.nachtblau.mantia/" + "012" * 16)
        page.wait_for_selector("#duelDialog[open] .deck-spread")
        self.assertEqual(page.locator("#duelDialog .deck-spread img").evaluate_all("(all) => all.slice(0, 3).map((i) => i.src.split('/').at(-2))"), ["cards-schwarz", "cards-schwarz", "cards-mantia"])
