# Der Service Worker (sw.js): Nach dem ersten Besuch geht alles ohne Server, und bei einem Update lädt er nur, was sich geändert hat.
from playwright.sync_api import TimeoutError
from tests.helfer import *

# Was gespeichert ist: { Speicher: [Dateien] }, die Bilder ohne Prüfsumme
STORED = """async () => Object.fromEntries(await Promise.all((await caches.keys()).map(async (name) =>
  [name, (await (await caches.open(name)).keys()).map((r) => new URL(r.url)).map((u) => name === "hanafuda-pictures" ? u.pathname.slice(1) : u.pathname.slice(1) + u.search)])))"""


class Offline(Browser):
    def visit(self, name, **options):
        """Ein Gerät mit Service Worker, der fertig gespeichert hat"""
        page = self.world.device(name, workers="allow", **options)
        until(page, "async () => (await (await caches.open('hanafuda-pictures')).keys()).some((r) => r.url.includes('/shoji/')) && !!navigator.serviceWorker.controller", seconds=40)
        page.wait_for_timeout(500)
        return page

    def reopen(self, page):
        """Nach einem Update schließen und wieder öffnen; dazwischen übernimmt der neue Worker.
        Playwright hängt sich an die Worker, und dann geht der Aufruf, der die Übergabe auslöst, manchmal verloren: Die Seite kommt nie. Ohne Werkzeug, das sich so anhängt,
        geschieht das nicht, auch wenn man es darauf anlegt. Darum löst sie hier ein anderes Fenster aus, und die App geht erst auf, wenn der neue Worker aktiv ist"""
        page.goto("about:blank")
        browser, states = page.context.new_cdp_session(page), {}
        browser.on("ServiceWorker.workerVersionUpdated", lambda e: states.update({v["versionId"]: v["status"] for v in e["versions"]}))
        browser.send("ServiceWorker.enable")
        other = page.context.new_page()
        try: other.goto(f"{self.world.url}llms.txt", wait_until="commit", timeout=2000)
        except TimeoutError: pass # eben der verlorene
        end = time.time() + 20
        while not states or {"installed", "activating"} & set(states.values()):
            self.assertLess(time.time(), end, f"Der neue Worker übernimmt nicht: {states}")
            page.wait_for_timeout(100)
        other.close()
        browser.detach()
        page.goto(self.world.url)
        ready(page)

    def test_ohne_server(self):
        """Am Handy: nur die eigenen Türen gespeichert, und ohne Server spielen, die Sprache wechseln, alles öffnen"""
        page = self.visit("Handy", **PHONE)
        pictures = page.evaluate(STORED)["hanafuda-pictures"]
        doors = [p for p in pictures if "/shoji/" in p]
        self.assertEqual(len(doors), 4, doors) # hoch und quer, bei Tag und bei Nacht
        self.assertFalse([p for p in pictures if "/abgenutzt/" in p])
        self.assertGreater(len(pictures), 200)
        self.world.stop()
        page.reload()
        ready(page)
        page.click("#homeSettingsBtn")
        page.click("#settingsDialog [data-goto=sprache]")
        page.click("#languages >> text=English")
        until(page, "() => document.documentElement.lang === 'en'")
        page.click("#settingsDialog [data-close]")
        page.click("#achievementsBtn")
        page.wait_for_selector("#achievementsDialog[open]")
        page.wait_for_timeout(350)
        page.keyboard.press("Escape")
        page.click("#koikoiBtn")
        page.wait_for_selector("#opponentDialog[open] .doors", state="attached") # die Türen sind da
        until(page, "() => !document.querySelector('.doors')")
        page.locator("#opponentGo .btn.primary").click()
        until(page, "() => document.querySelectorAll('#table .card').length === 48")
        play((page,), 1, seconds=60)
        self.world.start()

    def test_update(self):
        """Eine neue Version ersetzt das Programm, behält aber die Bilder, die sich nicht geändert haben, und räumt alte weg"""
        page = self.visit("Update", **DESKTOP)
        before = page.evaluate(STORED)
        page.evaluate("""async () => {
          const cache = await caches.open("hanafuda-pictures"), one = (await cache.keys()).find((r) => r.url.includes("huellen/karte.svg"));
          const svg = await (await cache.match(one)).text();
          await cache.put(one, new Response(svg + "<!-- noch da -->", { headers: { "Content-Type": "image/svg+xml" } }));
          await cache.put("backgrounds/huellen/hang.svg?h=00000000", new Response("alt"));
        }""")
        self.world.stop()
        self.world.start(version=9999)
        page.reload()
        # Die alte Seite steht noch da, während der neue Worker übernimmt: Lädt sie jetzt erst eine Sprache, bekommt sie die alte dazu
        old = page.locator("script[type=module]").get_attribute("src").split("=")[1]
        until(page, "async () => { const r = await navigator.serviceWorker.getRegistration(); return (await caches.keys()).includes('hanafuda-app-v9999') && !r.installing; }", seconds=40)
        self.world.stop()
        self.assertEqual(page.evaluate("async (v) => (await fetch(`js/lang/ja.js?v=${v}`)).status", old), 200)
        self.world.start(version=9999)
        # Schließen und wieder öffnen. Neu laden reichte meistens auch, aber manchmal übergibt der Browser erst, wenn keine Seite mehr offen ist
        self.reopen(page)
        until(page, "async () => (await caches.keys()).filter((n) => n.startsWith('hanafuda-app')).join() === 'hanafuda-app-v9999'")
        page.wait_for_timeout(300)
        self.assertIn("?v=9999", page.locator("script[type=module]").get_attribute("src"))
        after = page.evaluate(STORED)
        self.assertEqual(sorted(after["hanafuda-pictures"]), sorted(before["hanafuda-pictures"])) # auch „hang“ nur einmal
        self.assertEqual(len(after["hanafuda-app-v9999"]), len([v for k, v in before.items() if k.startswith("hanafuda-app")][0]))
        self.assertIn("noch da", page.evaluate("async () => (await fetch('backgrounds/huellen/karte.svg')).text()"))

    def test_update_kartendesigns(self):
        """Von den Karten lädt eine neue Version nur Designs, deren Bilder sich geändert haben. Alles andere behält sie, auch aus Versionen, die dafür noch keine Prüfsummen hatten"""
        page = self.visit("Karten", **DESKTOP)
        page.evaluate("""async () => { // so sah es bis Version 367 aus
          const [name] = (await caches.keys()).filter((n) => n.startsWith("hanafuda-vendor")), now = await caches.open(name), all = await Promise.all((await now.keys()).map(async (r) => [r.url.split("?")[0], await now.match(r)]));
          await caches.delete(name);
          const old = await caches.open("hanafuda-vendor-v32");
          for (const [url, res] of all) await old.put(url, /cards-(gold|nebuta)\\/lichter|sounds\\/auf/.test(url) ? new Response("von früher") : res);
        }""")
        self.world.stop()
        self.world.start(version=9999)
        page.reload()
        until(page, "async () => { const r = await navigator.serviceWorker.getRegistration(); return (await caches.keys()).includes('hanafuda-app-v9999') && !r.installing; }", seconds=40)
        self.reopen(page)
        until(page, "async () => (await caches.keys()).filter((n) => /-(app|vendor)-/.test(n)).length === 2")
        page.wait_for_timeout(300)
        text = lambda file: page.evaluate("async (file) => (await fetch(file)).text()", f"vendor/{file}")
        self.assertEqual(text("cards-gold/lichter.webp"), "von früher")
        self.assertEqual(text("sounds/auf.wav"), "von früher")
        self.assertNotEqual(text("cards-nebuta/lichter.webp"), "von früher")
        stored = [f.split("?")[0] for name, files in page.evaluate(STORED).items() if "vendor" in name for f in files]
        self.assertEqual(len(stored), len(set(stored))) # vom Alten bleibt nichts liegen

    def test_update_offene_seite(self):
        """Eine Seite, die beim Update offen ist, behält alle Bilder, mit denen sie begonnen hat: Sonst mischen sich auf ihr alte Karten, die sie schon zeigt, mit neuen. Erst der nächste Start zeigt die neuen"""
        page = self.visit("Offen", **DESKTOP)
        card, sleeve = "vendor/cards-nebuta/lichter.webp", "backgrounds/huellen/hang.svg"
        page.evaluate("""async ([card, sleeve]) => {
          const vendor = await caches.open((await caches.keys()).find((n) => n.startsWith("hanafuda-vendor"))), pictures = await caches.open("hanafuda-pictures");
          await vendor.delete(card, { ignoreSearch: true });
          await vendor.put(card, new Response("von früher"));
          await pictures.delete(sleeve, { ignoreSearch: true });
          await pictures.put(`${sleeve}?h=00000000`, new Response("von früher"));
        }""", [card, sleeve])
        self.world.stop()
        self.world.start(version=9999)
        page.reload()
        ready(page)
        old = page.locator("script[type=module]").get_attribute("src").split("=")[1]
        self.assertNotEqual(old, "9999")
        until(page, "async () => { const r = await navigator.serviceWorker.getRegistration(); return (await caches.keys()).includes('hanafuda-app-v9999') && !r.installing && !r.waiting && r.active.state === 'activated'; }", seconds=40)
        text = lambda file: page.evaluate("async (file) => (await fetch(file)).text()", file)
        # js/unpack.js holt die großen Bilder in einem Worker, den die Seite auch erst jetzt starten kann
        unpacked = lambda version: page.evaluate("""([src, v]) => new Promise((done) => {
          const worker = new Worker(`js/unpack.js?v=${v}`);
          worker.onmessage = ({ data }) => { worker.terminate(); done(!!data.pixels); };
          worker.postMessage({ src, w: 4, h: 4, paper: null });
        })""", [f"{self.world.url}{card}", version])
        self.assertEqual([text(card), text(sleeve)], ["von früher"] * 2)
        self.assertFalse(unpacked(old)) # „von früher“ ist kein Bild
        self.reopen(page)
        until(page, "async () => (await caches.keys()).filter((n) => n.startsWith('hanafuda-app')).join() === 'hanafuda-app-v9999'")
        self.assertNotIn("von früher", [text(card), text(sleeve)])
        self.assertTrue(unpacked("9999"))

    def test_abgenutzt(self):
        """Die Bilder für abgenutzte Karten kommen erst, wenn man sie einschaltet"""
        page = self.visit("Alt", **DESKTOP)
        page.click("#homeSettingsBtn")
        page.click("#settingsDialog [data-goto=design]")
        page.locator("label", has=page.locator("#worn")).click()
        until(page, "() => document.documentElement.hasAttribute('data-worn')")
        until(page, "async () => (await (await caches.open('hanafuda-pictures')).keys()).filter((r) => r.url.includes('/abgenutzt/')).length === 60", seconds=20)
        self.world.stop()
        page.reload()
        ready(page)
        until(page, "() => document.documentElement.hasAttribute('data-worn')")
        shot(page, "abgenutzt")
        self.world.start()
