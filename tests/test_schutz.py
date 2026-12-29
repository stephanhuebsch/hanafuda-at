# Schutz vor fremdem Code (server/schutz.mjs): Selbst wenn jemand etwas in die Seite schmuggelt, führt der Browser es nicht aus und schickt nichts an andere Server.
# Dass die App selbst nirgends daran scheitert, merkt jeder Test: Was der Browser abweist, gilt als Fehler (WATCH in helfer.py)
import glob
from tests.helfer import *

INTRUDE = """async (other) => {
  window.hits = [];
  const box = document.body.appendChild(document.createElement("div")), wait = (ms) => new Promise((r) => setTimeout(r, ms));
  box.innerHTML = '<img src="nichts.png" onerror="hits.push(\\'onerror\\')"><a href="javascript:hits.push(\\'Link\\')">x</a>';
  box.append(Object.assign(document.createElement("script"), { textContent: "hits.push('inline')" }));
  box.append(Object.assign(document.createElement("script"), { src: `${other}js/online.js`, onload: () => hits.push("fremd") }));
  await fetch(`${other}robots.txt`, { mode: "no-cors" }).then(() => hits.push("fetch"), () => {});
  await new Promise((r) => { const i = Object.assign(new Image(), { src: `${other}icons/gras/192.png`, onload: () => { hits.push("Bild"); r(); }, onerror: r }); });
  box.querySelector("a").click();
  await wait(500);
  return hits;
}"""


class Schutz(Browser):
    def test_eingeschleustes(self):
        """Nichts davon läuft, und die App geht danach wie vorher"""
        page = self.world.device("Ziel", **DESKTOP)
        self.assertEqual(page.evaluate(INTRUDE, self.world.url.replace("localhost", "127.0.0.1")), [])
        self.assertGreaterEqual(len(self.world.errors), 5) # jedes davon abgewiesen
        self.world.errors.clear()
        page.click("#homeSettingsBtn")
        page.wait_for_selector("#settingsDialog[open]")

    def test_seiten_zum_nachlesen(self):
        """Auch die fertigen Seiten sind geschützt und sehen aus wie immer"""
        page = self.world.device("Leser", **DESKTOP)
        for path in sorted(glob.glob(os.path.join(ROOT, "??/*.html"))):
            page.goto(self.world.url + os.path.relpath(path, ROOT))
            self.assertEqual(page.evaluate("[!!document.querySelector('meta[http-equiv=Content-Security-Policy]'), getComputedStyle(document.querySelector('.minis') ?? document.body).display !== 'inline', document.querySelector('.logo img').naturalWidth > 0]"), [True] * 3, path)
