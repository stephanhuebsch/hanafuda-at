# Gemeinsames für die Tests im Browser (test_*.py): ein eigener Server mit leerer Datenbank, Geräte und Spieler, die sich durch die App tippen.
# Braucht Playwright: pip install playwright && playwright install chromium. Alle Tests startet tests/alle.py, einen einzelnen etwa
#     python3 -m unittest -v tests.test_duell.Koikoi.test_neu_laden
# BILDER=<ordner> legt dort Bildschirmfotos ab (shot()), auch von allen Geräten, wenn etwas schiefging.
import json, os, shutil, subprocess, tempfile, time, unittest
from playwright.sync_api import Error, sync_playwright

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PASSWORD = "drei rote Schleifen"
PHONE = dict(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True)
SMALL = dict(viewport=dict(width=320, height=568), has_touch=True, is_mobile=True)
WIDE_PHONE = dict(viewport=dict(width=812, height=375), has_touch=True, is_mobile=True)
DESKTOP = dict(viewport=dict(width=1200, height=760))

# Alle Pausen der App laufen n-mal so schnell. 700 ms sind ihr Abstand beim nochmaligen Schicken, und lange Fristen prüft mancher Test selbst
HURRY = "(() => { const wait = window.setTimeout; window.setTimeout = (f, ms, ...rest) => wait(f, ms > 40 && ms < 6000 && ms !== 700 ? ms / %d : ms, ...rest); })()"
# Was der Browser zum Schutz vor fremdem Code abweist (server/schutz.mjs), gilt als Fehler: Die App braucht es offenbar
WATCH = "addEventListener('securitypolicyviolation', (e) => setTimeout(() => { throw new Error(`Abgewiesen (${e.violatedDirective}): ${e.blockedURI} ${e.sourceFile || ''}:${e.lineNumber || ''} ${e.sample || ''}`); }))"
# Eine Kleinigkeit am Tisch tun, die keine Überlegung braucht. Liefert, was es war, sonst die Kopfzeile
STEP = """() => {
  const open = document.querySelector("#gameDialog[open]"), lots = document.querySelectorAll(".card.lot");
  if (document.querySelector("#winDialog[open]")) return "over";
  const button = open?.querySelector("#gameButtons button");
  if (button) { button.click(); return "dialog"; }
  if (lots.length) { lots[3]?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); return "lots"; }
  return document.querySelector("#statusText").textContent;
}"""
TURN = ("Du bist am Zug", "Your turn", "あなたの番")


class World:
    """Server und Browser. pace: So viel schneller geht die Uhr des Servers"""

    def __init__(self, pace=1):
        self.pace, self.devices, self.errors = pace, [], []
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch()

    def fresh(self):
        """Ein neuer Server mit leerer Datenbank"""
        self.data, self.port = tempfile.mkdtemp(), 0
        self.start()

    def clear(self):
        self.stop()
        shutil.rmtree(self.data)

    def start(self, version=""):
        """version: unter dieser Nummer gibt der Server die App aus, wie bei einem Update"""
        self.server = subprocess.Popen(["node", os.path.join(ROOT, "tools/lokal/lokal.mjs"), str(self.port)], env={**os.environ, "DATEN": self.data, "TEMPO": str(self.pace), "FASSUNG": str(version)}, stdout=subprocess.PIPE, text=True)
        self.url = self.server.stdout.readline().strip()
        assert self.url, "Der Server startet nicht"
        self.port = int(self.url.rstrip("/").rsplit(":", 1)[1])

    def stop(self):
        self.server.terminate()
        self.server.wait()
        self.server.stdout.close()

    def device(self, name="Gerät", hurry=0, workers="block", **options):
        """Ein Browser mit eigenem Speicher, auf der Startseite. hurry: So viel schneller ist die App"""
        context = self.browser.new_context(service_workers=workers, locale=options.pop("locale", "de-AT"), **options)
        context.add_init_script(WATCH)
        if hurry: context.add_init_script(HURRY % hurry)
        page = context.new_page()
        page.set_default_timeout(10000)
        page.name = name
        page.on("pageerror", lambda e: self.errors.append(f"{name}: {e}"))
        if hurry: # auch die Bewegungen
            page.fast = context.new_cdp_session(page)
            page.fast.send("Animation.enable")
            page.fast.send("Animation.setPlaybackRate", dict(playbackRate=hurry))
        self.devices.append(page)
        page.goto(self.url)
        ready(page)
        return page

    def player(self, name, hurry=6, **options):
        """Ein Gerät, das eben ein Konto angelegt hat"""
        page = self.device(name, hurry, **{**PHONE, **options})
        assert run(page, "await (await import('./js/account.js')).create(...given)", [name, PASSWORD]) is None
        until(page, "() => document.documentElement.dataset.view === 'home'")
        return page

    def close(self):
        self.browser.close()
        self.playwright.stop()


class Browser(unittest.TestCase):
    """Jede Klasse hat ihren Browser, jeder Test seinen eigenen Server und seine eigenen Geräte. Ein Fehler in der Konsole lässt den Test scheitern"""
    pace = 1

    @classmethod
    def setUpClass(cls): cls.world = World(cls.pace)
    @classmethod
    def tearDownClass(cls): cls.world.close()

    def setUp(self): self.world.fresh()
    def tearDown(self):
        failed = any(error for _, error in getattr(self._outcome, "errors", [])) or getattr(self._outcome.result, "failures", []) or getattr(self._outcome.result, "errors", [])
        errors, self.world.errors[:] = list(self.world.errors), []
        for page in self.world.devices:
            if failed: shot(page, f"{self.id().rsplit('.', 1)[1]}-{page.name}")
            page.context.close()
        self.world.devices.clear()
        self.world.clear()
        self.assertEqual(errors, [])


def ready(page): page.wait_for_selector("#homeHand .card", state="attached")
def until(page, js, given=None, seconds=12):
    """Wartet, bis js etwas Wahres liefert"""
    if not js.startswith("async"): return page.wait_for_function(js, arg=given, timeout=seconds * 1000)
    end = time.time() + seconds # für wait_for_function() wäre schon das Promise wahr
    while True:
        try:
            if page.evaluate(js, given): return
        except Error as e:
            if "context was destroyed" not in str(e): raise # die Seite lädt gerade neu
        assert time.time() < end, f"{page.name}: nach {seconds} s noch nicht: {js}"
        page.wait_for_timeout(50)
def run(page, js, given=None):
    """Führt js in der Seite aus, mit store und given; der Wert steht hinter dem letzten return"""
    return page.evaluate("async (given) => { const store = await import('./js/store.js'); %s }" % js, given)
def style(page, css):
    """Zusätzliche Regeln für die Seite. Ein <style> darin wiese ihr Schutz vor fremdem Code ab"""
    page.evaluate("(css) => { const sheet = new CSSStyleSheet(); sheet.replaceSync(css); document.adoptedStyleSheets.push(sheet); }", css)
def text(page, selector): return page.locator(selector).evaluate("(e) => e.innerText").replace("\n", " ").strip()
def is_open(page, dialog): return page.locator(dialog).evaluate("(d) => d.open")
def shot(page, name):
    folder = os.environ.get("BILDER")
    if folder: page.screenshot(path=os.path.join(folder, f"{name}.png"))
def spread(page):
    """Was offen am Tisch liegt, für den Vergleich zwischen den Spielern, auch wenn sie verschiedene Sprachen haben"""
    return page.evaluate("""async () => {
      const { DECK, cardLabel } = await import("./js/cards.js"), names = DECK.map(cardLabel);
      return [...document.querySelectorAll(".card.placed")].map((c) => names.indexOf(c.getAttribute("aria-label"))).sort((a, b) => a - b).join();
    }""")


# ---------- Gegen Menschen ----------
def choose_people(page, game="koikoi"):
    """Bis zum Knopf „Gegner suchen“"""
    page.click(f"#{game}Btn")
    page.wait_for_selector("#opponentDialog[open]:not(.behind)")
    until(page, "() => !document.querySelector('.doors')")
    page.click(".tile[data-id=mensch]")
    page.wait_for_selector(".tile[data-id=mensch][aria-pressed=true]")
def seek(page, game="koikoi"):
    choose_people(page, game)
    with page.expect_response("**/api/play/seek"): page.locator("#opponentGo .btn.primary").click()
def answer(page, index):
    """Drückt den Knopf mit dieser Nummer im Fenster rund ums Duell"""
    page.locator("#duelDialog:not([data-unseen]) #duelActions button").nth(index).click()
def at_table(*pages):
    for page in pages:
        until(page, "() => location.hash === '#duell' && document.querySelectorAll('#table .card').length === 48", seconds=20)
def meet(*pages, game="koikoi"):
    for page in pages: seek(page, game)
    at_table(*pages)

def move(page):
    """Tut etwas, wenn man an der Reihe ist: „turn“ heißt, eine Karte ist gelegt. Mit der Tastatur: Eine Ziffer wählt, Enter legt ab"""
    said = page.evaluate(STEP)
    if said in ("over", "dialog", "lots"): return said
    mine = said.startswith(TURN)
    if mine: page.keyboard.press("1"); page.keyboard.press("1")
    elif page.evaluate("() => !document.querySelector('.card.match, .slot:not([hidden])')"): return "waits"
    else: page.keyboard.press("ArrowUp")
    page.wait_for_timeout(30)
    if page.evaluate("() => !!document.activeElement?.matches('.card.match, .slot')"): page.keyboard.press("Enter")
    return "turn" if mine else "picks"
def play(pages, turns=10**6, seconds=60):
    """Alle spielen, bis so viele Karten gelegt sind oder bei jedem das Ergebnis steht. Liefert die Zahl der Karten"""
    end, done = time.time() + seconds, 0
    while done < turns:
        assert time.time() < end, f"nach {seconds} s erst {done} Karten: " + "; ".join(f"{p.name}: {text(p, '#statusText')}, {text(p, '#statusRound')}" for p in pages)
        said = [move(p) for p in pages]
        if all(s == "over" for s in said): break
        done += said.count("turn")
    return done
def same_table(test, *pages):
    """Alle sehen dieselben offenen Karten, sobald keiner mehr zieht"""
    end = time.time() + 8
    while time.time() < end:
        tables = [spread(p) for p in pages]
        if len(set(tables)) == 1 and tables[0]: return
        pages[0].wait_for_timeout(200)
    test.assertEqual(*tables[:2])
