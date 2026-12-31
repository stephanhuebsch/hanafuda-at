# Mit Freunden spielen: per Link einladen, auch ohne Konto annehmen, nach eigenen Regeln; und die Revanche
from tests.helfer import *

HOUSE = """const { GAMES } = await import('./js/games.js'), { rules } = GAMES.find((g) => g.id === given);
  rules.setRules({ ...rules.rules(), ...(given === "koikoi" ? { rain: "poet", instant: false } : { values: "kan" }) }); rules.setRounds(3);"""


def invite(page, game="koikoi", house=True):
    """Lädt ein und liefert den Link"""
    if house: run(page, HOUSE, game)
    choose_people(page, game)
    page.click("#opponentGo .btn.friends")
    page.wait_for_selector("#duelDialog[open]")
    shot(page, f"einladen-{game}-{page.name}")
    answer(page, 0)
    link = page.wait_for_selector(".invite-link").inner_text()
    until(page, "() => location.hash.startsWith('#freund/') && document.documentElement.dataset.view === 'home'")
    return link
def follow(page, link, name=None):
    """Öffnet den Link und spielt mit"""
    page.goto("about:blank")
    page.goto(link)
    page.wait_for_selector("#duelDialog[open] .house")
    shot(page, f"annehmen-{page.name}")
    if name is not None: page.fill("#duelBody input", name)
    answer(page, 0)
def again(page): page.click("#againBtn")
def finished(*pages):
    for page in pages: page.wait_for_selector("#winDialog[open]", timeout=20000)
def at_new_table(*pages):
    """Nach der Revanche: Bis der neue Tisch steht, liegt der alte noch da, darum genügt at_table() nicht"""
    for page in pages: until(page, "async () => { const duel = (await import('./js/duel.js')).currentDuel(); return !!duel?.on.step && !duel.over && !document.querySelector('#winDialog').open; }")
    at_table(*pages)
RULES = "return (await import('./js/duel.js')).currentDuel().first.rules"


class Freunde(Browser):
    def test_gast_mit_hausregeln(self):
        a, b = self.world.player("Anna"), self.world.device("Gast", 6, **PHONE)
        link = invite(a)
        shot(a, "warten-Anna")
        self.assertIn("Regen", text(a, "#duelBody .house")) # was anders ist, steht dabei
        follow(b, link, "Berta")
        at_table(a, b)
        for p in (a, b): self.assertEqual([run(p, RULES)[k] for k in ("rain", "instant", "extra")], ["poet", False, True])
        play([a, b], 6)
        same_table(self, a, b)
        shot(b, "tisch-Gast")
        # Neu geladen, ist auch der Gast gleich wieder da
        b.reload()
        at_table(b)
        same_table(self, a, b)
        play([a, b])
        for p in (a, b): p.wait_for_selector("#winDialog[open] #againBtn:not([hidden])")
        until(a, "() => document.querySelector('#againBtn').innerText === 'Revanche'")
        self.assertFalse(a.locator("#otherBtn").is_visible()) # unter Freunden
        self.assertEqual(run(b, "return Object.values(store.get('stats')).length && store.gameStats('koikoi').played"), 1) # auch beim Gast zählt es
        self.assertTrue(run(a, "return !!store.get('marks').hausregeln || !!store.get('reached')?.hausregeln || JSON.stringify(store.exportable?.() || localStorage.hanafuda).includes('hausregeln')"))
        # Revanche: Einer fragt, der andere sagt zu
        again(a)
        until(b, "() => document.querySelector('#winAgain').innerText.includes('Anna möchte')")
        shot(b, "revanche-Gast")
        shot(a, "revanche-Anna")
        again(b)
        at_new_table(a, b)
        play([a, b], 4)
        same_table(self, a, b)
        self.assertTrue(run(b, RULES)["rain"])

    def test_zu_dritt_und_mit_figur(self):
        a, b, c = self.world.player("Anna", **DESKTOP), self.world.player("Bernd"), self.world.device("Gast", 6, **SMALL)
        link = invite(a, "hachihachi")
        follow(b, link)
        until(a, "() => document.querySelector('#duelActions button').innerText.includes('Figur')")
        shot(a, "warten-dritt-Anna")
        shot(b, "warten-dritt-Bernd")
        follow(c, link, "")
        at_table(a, b, c)
        self.assertEqual(run(c, RULES)["values"], "kan")
        play([a, b, c], 6)
        same_table(self, a, b, c)
        # Zu zweit beginnt der Einladende mit einer Figur
        for p in (a, b, c): run(p, "const { currentDuel } = await import('./js/duel.js'); await currentDuel().resign();")
        finished(a, b)
        a.click("#homeBtn"); b.click("#homeBtn")
        until(a, "() => !location.hash")
        link = invite(a, "hachihachi", False)
        follow(b, link)
        until(a, "() => document.querySelector('#duelActions button').innerText.includes('Figur')")
        answer(a, 0)
        at_table(a, b)

    def test_warten_zurueckziehen_und_code(self):
        a, b = self.world.player("Anna"), self.world.device("Gast", 6, **SMALL)
        link = invite(a)
        code = link[-6:]
        # Die App lud neu, während man den Link verschickte: Es geht einfach weiter
        a.reload()
        a.wait_for_selector(".invite-link")
        # Zurück zieht die Einladung zurück
        a.go_back()
        until(a, "() => !location.hash && !document.querySelector('dialog[open]')")
        follow_gone = f"{self.world.url}#freund/{code}"
        b.goto("about:blank"); b.goto(follow_gone)
        until(b, "() => document.querySelector('#duelTitle').innerText === 'Einladung abgelaufen'")
        shot(b, "abgelaufen")
        answer(b, 0)
        until(b, "() => !location.hash")
        # Mit dem Code, den jemand vorliest; dazu braucht der andere kein Konto
        link = invite(a)
        choose_people(b)
        shot(b, "wahl-ohne-konto")
        b.click("#opponentGo .btn.friends")
        b.wait_for_selector("#duelDialog[open]")
        shot(b, "einladen-ohne-konto")
        answer(b, 1)
        b.fill("#duelBody input", "falsch!")
        answer(b, 0)
        until(b, "() => document.querySelector('.problem').innerText.includes('kein Code')")
        b.fill("#duelBody input", link[-6:].lower())
        b.press("#duelBody input", "Enter")
        b.wait_for_selector("#duelDialog[open] .house")
        # Ein Name, der nicht geht
        b.fill("#duelBody input", "<b>")
        answer(b, 0)
        until(b, "() => document.querySelector('.problem').innerText.includes('Name geht nicht')")
        # Der Einladende ist auf der Startseite, der Gast wartet: Er wird gerufen, sobald er zurückkommt
        a.goto("about:blank")
        b.fill("#duelBody input", "Berta")
        answer(b, 0)
        until(b, "() => document.querySelector('#duelBody').innerText.includes('nicht offen')")
        shot(b, "gast-wartet")
        a.goto(self.world.url)
        until(a, "() => document.querySelector('#duelTitle').innerText === 'Du wirst erwartet'")
        shot(a, "erwartet")
        answer(a, 0)
        at_table(a, b)

    def test_beginnen_ohne_verbindung(self):
        a, b = self.world.player("Anna"), self.world.player("Bernd")
        link = invite(a, "hachihachi", False)
        follow(b, link)
        until(a, "() => document.querySelector('#duelActions button').innerText.includes('Figur')")
        # Der Druck auf „Mit einer Figur beginnen“ kommt nicht an: Man erfährt es, und der Knopf geht danach noch
        a.route("**/api/play/room/start", lambda route: route.abort())
        answer(a, 0)
        until(a, "() => document.querySelector('#duelBody').innerText.includes('nicht zu erreichen')")
        a.unroute("**/api/play/room/start")
        answer(a, 0)
        at_table(a, b)

    def test_regeln_aendern_vor_dem_einladen(self):
        a = self.world.player("Anna")
        choose_people(a)
        a.click("#opponentGo .btn.friends")
        a.wait_for_selector("#duelDialog[open] .house")
        self.assertIn("Nintendo", text(a, ".house"))
        a.click("#duelBody > .text-btn")
        a.wait_for_selector("#settingsDialog[open]")
        run(a, HOUSE, "koikoi")
        a.keyboard.press("Escape")
        until(a, "() => !document.querySelector('#settingsDialog').open")
        self.assertIn("Eigene", text(a, ".house"))
        answer(a, 0)
        a.wait_for_selector(".invite-link")
        self.assertIn("Eigene", text(a, ".house"))


class Revanche(Browser):
    def test_gegen_unbekannte(self):
        a, b = self.world.player("Anna"), self.world.player("Bernd")
        meet(a, b)
        play([a, b], 2)
        run(b, "const { currentDuel } = await import('./js/duel.js'); await currentDuel().resign();")
        finished(a, b)
        until(a, "() => document.querySelector('#againBtn').innerText === 'Revanche'")
        self.assertTrue(a.locator("#otherBtn").is_visible())
        again(a)
        until(a, "() => document.querySelector('#winAgain').innerText.startsWith('Warte auf Bernd')")
        again(a) # doch nicht
        until(a, "() => document.querySelector('#winAgain').innerText === ''")
        again(a)
        until(b, "() => document.querySelector('#winAgain').innerText.includes('Anna möchte')")
        again(b)
        at_new_table(a, b)
        play([a, b], 2)
        same_table(self, a, b)
        # Wer zur Startseite geht, ist nicht mehr da; dann gibt es nur noch jemand anderen
        run(b, "const { currentDuel } = await import('./js/duel.js'); await currentDuel().resign();")
        finished(a, b)
        until(a, "() => document.querySelector('#againBtn').innerText === 'Revanche'")
        b.click("#homeBtn")
        until(a, "() => document.querySelector('#winAgain').innerText === 'Bernd ist nicht mehr da.'")
        shot(a, "gegangen")
        self.assertEqual(text(a, "#againBtn"), "Anderen Gegner suchen")
        again(a)
        until(a, "() => document.querySelector('#duelTitle').innerText === 'Gegner suchen'")

    def test_aufgegeben_bevor_der_tisch_steht(self):
        a, b = self.world.player("Anna"), self.world.player("Bernd")
        meet(a, b)
        run(b, "const { currentDuel } = await import('./js/duel.js'); await currentDuel().resign();")
        finished(a, b)
        # Bei Anna ist das Ergebnis erst weg, als Bernd schon wieder aufgegeben hat
        run(a, "const { on } = (await import('./js/duel.js')).currentDuel(), { next } = on; on.next = async (rematch) => { await rematch.result; next(rematch); };")
        until(a, "() => document.querySelector('#againBtn').innerText === 'Revanche'")
        again(a)
        until(b, "() => document.querySelector('#winAgain').innerText.includes('Anna möchte')")
        again(b)
        at_new_table(b)
        run(b, "const { currentDuel } = await import('./js/duel.js'); await currentDuel().resign();")
        until(a, "async () => { const duel = (await import('./js/duel.js')).currentDuel(); return !!duel?.shown && duel.over.reason === 'resigned' && document.querySelector('#winDialog').open; }")
        self.assertIn("aufgegeben", text(a, "#winText"))
