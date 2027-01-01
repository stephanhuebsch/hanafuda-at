# Konto: anlegen, auf einem zweiten Gerät anmelden, Spielstände abgleichen und vergleichen, abmelden, löschen. Alles über die Seite in den Einstellungen.
from tests.helfer import *


def account(page):
    page.click("#homeSettingsBtn")
    page.click("#settingsDialog [data-goto=konto]")
    page.wait_for_selector("#accountPage:not([hidden])")
def sign(page, mode, name, password=PASSWORD):
    """mode: 0 anmelden, 1 anlegen"""
    page.locator("#accountModes button").nth(mode).click()
    page.fill("#accountName", name)
    page.fill("#accountPassword", password)
    page.click("#accountGo")
def close(page): page.click("#settingsDialog [data-close]")
def coins(page): return run(page, "return store.get('coins')")
def coins_are(page, n, seconds=12): until(page, "async (n) => (await import('./js/store.js')).get('coins') === n", n, seconds)
SYNCED = "async () => { const store = await import('./js/store.js'), { same } = await import('./js/merge.js'), i = JSON.parse(localStorage.getItem('hanafuda-konto')); return !i.pending && same(store.shared(), i.base); }"
def says(page, words): until(page, "(words) => document.querySelector('#accountStatus').innerText.includes(words)", words)


class Konto(Browser):
    def test_zwei_geraete(self):
        """Was auf dem einen Gerät geschieht, ist auf dem anderen auch da; ein neues Gerät mit eigenem Stand fragt nach"""
        a = self.world.device("Handy", **PHONE)
        run(a, "store.set('coins', 4321)")
        account(a)
        sign(a, 1, "Kiku")
        a.wait_for_selector("#accountIn:not([hidden])")
        self.assertIn("Kiku", text(a, "#accountWho"))
        shot(a, "konto")

        b = self.world.device("Rechner", **DESKTOP)
        account(b)
        sign(b, 0, "Kiku", "ganz falsches Passwort")
        until(b, "() => document.querySelector('#accountStatus').innerText.length > 10")
        self.assertTrue(b.locator("#accountOut").is_visible())
        sign(b, 0, "kiku ")
        coins_are(b, 4321)

        # Hin und zurück, ohne dass jemand etwas antippt
        run(b, "store.set('coins', 5000); store.set('theme', 'dunkel')")
        coins_are(a, 5000, seconds=30)
        until(a, "() => document.documentElement.dataset.theme === 'dark'") # auch das Aussehen, ohne neu zu laden

        # Ein drittes Gerät, auf dem schon gespielt wurde: Es hat mehr Münzen als zur Begrüßung
        c = self.world.device("Tablet", **WIDE_PHONE)
        run(c, "store.set('coins', 407)")
        account(c)
        sign(c, 0, "Kiku")
        c.wait_for_selector("#accountUseCloud:not([disabled])")
        self.assertIn("5000", text(c, "#accountThere").replace(".", "").replace("\u202f", ""))
        self.assertIn("407", text(c, "#accountHere"))
        shot(c, "konto-wahl")
        c.click("#accountUseCloud") # lädt die Seite neu
        coins_are(c, 5000)
        c.wait_for_selector("#accountIn:not([hidden])")
        coins_are(a, 5000)

    def test_gutschrift_nur_einmal(self):
        """Ein Kartendesign fällt weg, und zwei Geräte mit demselben Konto aktualisieren sich: Die Münzen dafür gibt es trotzdem nur einmal"""
        a, b = self.world.device("Handy", **PHONE), self.world.device("Rechner", **DESKTOP)
        account(a); sign(a, 1, "Yanagi")
        a.wait_for_selector("#accountIn:not([hidden])")
        account(b); sign(b, 0, "Yanagi")
        b.wait_for_selector("#accountIn:not([hidden])")
        old = dict(rev=2, coins=100, owned=["design:schiefer", "design:nachtblau", "design:animiert"])
        for page, won in ((a, 0), (b, 10)): # der Stand vor dem Update, auch der gemeinsame; am Rechner kamen danach noch zehn Münzen dazu
            page.context.set_offline(True)
            page.evaluate("""([old, won]) => { const info = JSON.parse(localStorage.getItem("hanafuda-konto")), change = (s, more) => Object.assign(s, old, { coins: old.coins + more }); change(info.base, 0);
              localStorage.setItem("hanafuda-konto", JSON.stringify(info)); localStorage.setItem("hanafuda", JSON.stringify(change(JSON.parse(localStorage.getItem("hanafuda")), won))); }""", [old, won])
        def update(page, n):
            page.context.set_offline(False)
            page.reload(); ready(page)
            coins_are(page, n)
            until(page, "async () => { const { coins } = JSON.parse(localStorage.getItem('hanafuda-konto')).base; return coins === (await import('./js/store.js')).get('coins'); }") # abgeglichen
        update(a, 500)
        update(b, 510)
        update(a, 510)
        self.assertEqual(run(a, "return store.get('owned')"), ["design:schwarz"])

    def pair(self, name, start):
        """Zwei Geräte mit demselben Konto und Stand, beide ohne Netz"""
        a, b = self.world.device("Handy", **PHONE), self.world.device("Rechner", **DESKTOP)
        run(a, start)
        account(a); sign(a, 1, name)
        a.wait_for_selector("#accountIn:not([hidden])")
        account(b); sign(b, 0, name)
        b.wait_for_selector("#accountIn:not([hidden])")
        coins_are(b, coins(a))
        for page in (a, b):
            until(page, SYNCED)
            close(page)
            page.context.set_offline(True)
        return a, b
    def online(self, page, n):
        """Wieder am Netz: Nach dem Abgleich sind es n Münzen"""
        page.context.set_offline(False)
        page.reload(); ready(page)
        until(page, SYNCED)
        coins_are(page, n)

    def test_kauf_auf_zwei_geraeten(self):
        """Ohne Netz auf zwei Geräten dasselbe gekauft: Es kostet nur einmal"""
        a, b = self.pair("Momiji", "store.set('coins', 1000)")
        price = [run(page, "const { DESIGNS, buy } = await import('./js/designs.js'), item = DESIGNS.find((d) => d.id === 'neon'); buy(item); return item.price") for page in (a, b)][0]
        self.assertGreater(price, 0)
        run(b, "store.earn(7)")
        self.online(a, 1000 - price)
        self.online(b, 1007 - price)
        self.online(a, 1007 - price)
        self.assertEqual(run(a, "return store.get('owned')"), ["design:neon"])

    def test_sicherung_auf_zwei_geraeten(self):
        """Ohne Netz auf zwei Geräten dieselbe Sicherung eingelesen: Was darin steht, zählt nur einmal, und was danach dazukam, von beiden"""
        a, b = self.pair("Yuki", "store.set('coins', 300); store.set('plays', { '01-hikari': 4 })")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "alt.hanafuda")
            data = run(a, "store.set('coins', 5000); store.set('plays', { '01-hikari': 90 }); const file = await (await import('./js/backup.js')).pack(); store.set('coins', 300); store.set('plays', { '01-hikari': 4 }); return [...new Uint8Array(await file.arrayBuffer())]")
            with open(path, "wb") as f: f.write(bytes(data))
            for page, more in ((a, 10), (b, 25)):
                page.context.set_offline(False)
                page.route("**/api/**", lambda route: route.abort()) # Nach dem Einlesen lädt die Seite neu, dafür braucht sie das Netz, nur das Konto ist nicht zu erreichen
                page.click("#homeSettingsBtn")
                page.click("#settingsDialog [data-goto=fortschritt]")
                page.set_input_files("#importFile", path)
                page.click("#importConfirm:not([hidden]) [data-yes]")
                coins_are(page, 5000)
                until(page, "() => JSON.parse(localStorage.getItem('hanafuda-konto')).origin") # die App ist nach dem Neuladen fertig
                self.assertEqual(page.evaluate("() => JSON.parse(localStorage.getItem('hanafuda-konto')).origin.coins"), 5000)
                run(page, "store.earn(given)", more)
        def online(page, n):
            page.unroute("**/api/**")
            self.online(page, n)
        online(a, 5010)
        online(b, 5035)
        self.online(a, 5035)
        self.assertEqual(run(a, "return store.get('plays')"), {"01-hikari": 90})

    def test_name_und_passwort(self):
        """Was nicht geht, wird erklärt, und es entsteht kein Konto"""
        page = self.world.device("Neu", **SMALL)
        account(page)
        sign(page, 1, "Bo", "kurz")
        until(page, "() => document.querySelector('#accountStatus').innerText.length > 10")
        sign(page, 1, "Admin", PASSWORD)
        page.wait_for_timeout(300)
        self.assertTrue(page.locator("#accountOut").is_visible())
        shot(page, "konto-klein")
        sign(page, 1, "Boru")
        page.wait_for_selector("#accountIn:not([hidden])")
        other = self.world.device("Zweiter", locale="en-US", **PHONE)
        account(other)
        sign(other, 1, "BORU")
        until(other, "() => document.querySelector('#accountStatus').innerText.length > 10")
        self.assertTrue(other.locator("#accountOut").is_visible())

    def test_abmelden_und_loeschen(self):
        """Abgemeldet bleibt der Spielstand am Gerät; gelöscht ist das Konto wirklich weg"""
        page = self.world.device("Ende", **PHONE)
        run(page, "store.set('coins', 999)")
        account(page)
        sign(page, 1, "Matsu")
        page.wait_for_selector("#accountIn:not([hidden])")
        page.click("#accountLogout")
        page.wait_for_selector("#accountOut:not([hidden])")
        self.assertEqual(coins(page), 999)
        sign(page, 0, "Matsu")
        page.wait_for_selector("#accountIn:not([hidden])")
        page.click("#accountRemove")
        page.click("#accountRemoveConfirm:not([data-unseen]) [data-yes]")
        page.wait_for_selector("#accountOut:not([hidden])")
        sign(page, 0, "Matsu")
        until(page, "() => document.querySelector('#accountStatus').innerText.length > 10")
        self.assertTrue(page.locator("#accountOut").is_visible())
        self.assertEqual(coins(page), 999)
