# Verkleinert für den Server (server/verkleinern.mjs) sagen Stil und Seite noch dasselbe. Für die Skripte prüft es das selbst.
import subprocess
from tests.helfer import *

SMALL_ONES = """import { readFileSync } from "node:fs"; import { smallPage, smallStyle } from "./server/verkleinern.mjs";
process.stdout.write(JSON.stringify([["style.css", smallStyle], ["index.html", smallPage]].map(([file, small]) => { const text = readFileSync(file, "utf8"); return [text, small(text)]; })))"""


class Verkleinern(Browser):
    def test_stil_und_seite(self):
        (style, small_style), (html, small_html) = json.loads(subprocess.run(["node", "--input-type=module", "-e", SMALL_ONES], cwd=ROOT, stdout=subprocess.PIPE, text=True, check=True).stdout)
        self.assertLess(len(small_style), len(style) * .85)
        self.assertLess(len(small_html), len(html))
        page = self.world.device("Vergleich")
        rules = page.evaluate("""(sheets) => sheets.map((text) => { const s = new CSSStyleSheet(); s.replaceSync(text); return [...s.cssRules].map((r) => r.cssText.replace(/\\s+/g, " ")); })""", [style, small_style])
        self.assertGreater(len(rules[0]), 500)
        self.assertEqual(*rules)
        elements = page.evaluate("""(pages) => pages.map((text) => {
          const walk = (n) => n.nodeType === 3 ? n.data.replace(/\\s+/g, " ") : n.nodeType === 8 ? "" : `<${n.localName} ${[...n.attributes].map((a) => `${a.name}=${a.value}`)}>${[...n.childNodes].map(walk).join("").replace(/ +/g, " ")}`;
          return [...new DOMParser().parseFromString(text, "text/html").documentElement.children].map(walk);
        })""", [html, small_html])
        self.assertEqual(*elements)
