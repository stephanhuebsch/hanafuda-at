# Startseite und alles, was man von dort aus öffnet, ohne Konto: Sprachen, Sammlung, Shop, Einstellungen, beide Spiele, offline.
import re
from tests.helfer import *

KEYS = {"de-AT": ("de", "Noch einmal"), "de-CH": ("de", "Noch einmal"), "en-US": ("en", "Play again"), "fr-FR": ("en", "Play again"), "ja-JP": ("ja", "もう一度遊ぶ")}


def scripts(page): return page.evaluate("() => performance.getEntriesByType('resource').map((r) => new URL(r.name).pathname).filter((p) => p.endsWith('.js')).map((p) => p.slice(4))")


class Start(Browser):
    def test_sprachen(self):
        """Geladen wird nur die eigene Sprache, und man kann sie wechseln, auch wieder zurück"""
        for locale, (language, again) in KEYS.items():
            page = self.world.device(locale, locale=locale, **PHONE)
            self.assertEqual(page.evaluate("document.documentElement.lang"), language)
            self.assertEqual(page.locator("#againBtn").text_content(), again)
            self.assertEqual([s for s in scripts(page) if s.startswith("lang/")], [f"lang/{language}.js"], locale)
        page.click("#homeSettingsBtn")
        page.click("[data-page=''] [data-goto=sprache]")
        for name, language in (("English", "en"), ("Deutsch", "de"), ("日本語", "ja"), ("Deutsch", "de")):
            page.click(f"#languages >> text={name}")
            until(page, "(id) => document.documentElement.lang === id", language)
        self.assertEqual(text(page, "#settingsDialog h2"), "Sprache")
        self.assertRegex(text(page, "#koikoiBtn"), "Koi-Koi")
        shot(page, "sprache")

    def test_vorgabe_nach_nintendo(self):
        """Seit Version 348 darf man nach Nintendo nur einmal „Koi-Koi“ sagen. Wer eine Vorgabe eingestellt hatte, spielt danach; eigene Regeln bleiben, und wer es danach wieder mehrmals erlaubt, behält das"""
        old = dict(sake=True, extra=True, double7=True, doubleKoi=True, instant=True, dealerPoint=False, rain=False, raise_=False, once=False, brights=False)
        old["raise"] = old.pop("raise_")
        page = self.world.device("Regeln")
        def have(koikoi):
            if koikoi: page.evaluate("(koikoi) => localStorage.setItem('hanafuda', JSON.stringify({ ...JSON.parse(localStorage.getItem('hanafuda')), rev: 2, koikoi }))", koikoi)
            page.reload()
            ready(page)
            return page.evaluate("async () => { const { koikoi: k } = await import('./js/koikoi-rules.js'); return [k.preset().id, k.rules().once, k.rounds(), k.custom()?.once ?? null]; }")
        run(page, "store.set('hints', true)") # damit ein Stand da ist
        self.assertEqual(have(None), ["nintendo", True, 3, None])
        self.assertEqual(have(dict(rounds=6, rules=old)), ["nintendo", True, 6, None])
        self.assertEqual(have(dict(rounds=6, rules={**old, "sake": False})), ["ohne-sake", True, 6, None])
        self.assertEqual(have(dict(rounds=6, rules={**old, "rain": True}, custom={**old, "rain": True})), ["eigene", False, 6, False])
        self.assertEqual(have(dict(rounds=6, rules={k: v for k, v in old.items() if k != "once"} | {"rain": True})), ["eigene", False, 6, None]) # von früher, als es die Wahl noch nicht gab
        for first in (dict(rounds=6, rules=old), dict(rounds=6)):
            have(first)
            page.evaluate("async () => { const { koikoi: k } = await import('./js/koikoi-rules.js'); k.setRules({ ...k.rules(), once: false }); }")
            self.assertEqual(have(None), ["eigene", False, 6, False])

    def test_kartenpunkte_in_jeder_runde(self):
        """Seit Version 392 zählen die Kartenpunkte bei Hachi-Hachi nach Nintendo in jeder Runde. Wer die Vorgabe hatte, spielt danach; „Klassisch“ und eigene Regeln bleiben. Die Spielregeln und die Abrechnung sagen es"""
        page = self.world.device("Hachi", **DESKTOP)
        nintendo = dict(values="nintendo", boarDeer=True, bothHands=False, handBonus=False, blowOut=False, liability=False, goOnPenalty=True)
        classic = dict(values="kan", boarDeer=False, bothHands=True, handBonus=True, blowOut=True, liability=True, goOnPenalty=False)
        own = {**nintendo, "liability": True}
        def have(hachihachi):
            page.evaluate("(hachihachi) => localStorage.setItem('hanafuda', JSON.stringify({ ...JSON.parse(localStorage.getItem('hanafuda')), rev: 2, hachihachi }))", hachihachi)
            page.reload()
            ready(page)
            return run(page, "const { hachihachi: h } = await import('./js/hachihachi-rules.js'); return [h.preset().id, h.rules().cards, h.custom()?.cards ?? null]")
        run(page, "store.set('hints', true)") # damit ein Stand da ist
        self.assertEqual(have(dict(rounds=6)), ["nintendo", True, None])
        self.assertEqual(have(dict(rounds=6, rules=classic, custom=own)), ["klassisch", False, False])
        self.assertEqual(have(dict(rounds=6, rules=own, custom=own)), ["eigene", False, False])
        self.assertEqual(have(dict(rounds=6, rules=nintendo)), ["nintendo", True, None])
        # Partien von damals sprechen nicht für eigene Regeln
        self.assertEqual(run(page, "const { hachihachi: h } = await import('./js/hachihachi-rules.js'); return given.map((rules) => h.isCustom(rules))", [nintendo, classic, own]), [False, False, True])

        page.click("[data-rules=hachi-hachi]")
        told = lambda: page.evaluate("() => document.querySelector('#rulesDialog [data-page=hachi-hachi]').innerText")
        for wanted, there in (("bekommen die beiden anderen je die Hälfte", True), ("Du bekommst jeden Punkt über 88", False), ("Zwei Drillinge", False), ("Danach werden die Kartenpunkte abgerechnet", True)):
            self.assertEqual(wanted in told(), there, wanted)
        page.locator("#rulesDialog [data-t=hhEnd]").scroll_into_view_if_needed()
        shot(page, "regeln-nintendo")
        page.click("#rulesDialog [data-settings=spiel-hachihachi]")
        page.wait_for_selector("text=Kartenpunkte in jeder Runde")
        shot(page, "einstellungen-hachihachi")
        run(page, "const { hachihachi: h } = await import('./js/hachihachi-rules.js'); h.setRules(h.presets[1].rules)")
        self.assertIn("Du bekommst jeden Punkt über 88", told())
        self.assertIn("Zwei Drillinge", told())

        # Die Abrechnung: Spieler 0 hört mit den roten Schleifen auf, der zweite hat 90 Kartenpunkte, der dritte 20. js/app.js kommt erst nach
        # der Startseite und schließt dabei, was am Tisch offen ist: Darauf warten
        page = self.world.device("Abrechnung", **DESKTOP)
        page.evaluate("""async () => {
          await import("./js/app.js");
          const [{ decide, newMatch }, { NINTENDO }, { showRound }, { at }] = await Promise.all(["hachihachi-engine", "hachihachi-values", "hachihachi-dialogs", "capture"].map((name) => import(`./js/${name}.js`)));
          const cards = (...ids) => ids.map(at), taken = [cards("01-tanzaku", "02-tanzaku", "03-tanzaku", "01-hikari"), cards("03-hikari", "08-hikari", "12-hikari", "02-tane", "04-tane", "05-tane"), cards("11-hikari")];
          const s = Object.assign(newMatch(NINTENDO, 3, 0), { taken, handYaku: [[], [], []], factor: 1, phase: "decide", foes: ["kranich", "dichter"] });
          decide(s, false);
          showRound(s);
        }""")
        until(page, "() => /\\+121/.test(document.querySelector('#gameDialog[open]')?.innerText)")
        bill = text(page, "#gameDialog")
        shot(page, "abrechnung")
        for part in ("Abrechnung", "Du: Rote Gedichtschleifen +70", "Kranich: Kartenpunkte +121"): self.assertIn(part, bill)

    def test_regen_auf_drei_arten(self):
        """Was der Regen verdirbt, wählt man in den Einstellungen; die Spielregeln sagen es, und wer die Regel vor Version 350 eingeschaltet hatte, behält jede Karte der Weide"""
        page = self.world.device("Regen", **SMALL)
        chosen = lambda: page.locator("#koikoi-rain .segment[aria-pressed=true]").inner_text()
        run(page, "const { koikoi: k } = await import('./js/koikoi-rules.js'); k.setRules({ ...k.rules(), rain: true })")
        page.reload()
        ready(page)
        page.click("[data-rules=koi-koi]")
        page.click("#rulesDialog [data-settings=spiel-koikoi]")
        page.wait_for_selector("#koikoi-rain")
        self.assertEqual(chosen(), "Jede Weide")
        for label, value, text in (("Nur der Dichter", "poet", "den Dichter im Regen gewonnen"), ("Jede Weide", True, "eine Karte der Weide gewonnen"), ("Aus", False, None)):
            page.click(f"#koikoi-rain .segment:text-is('{label}')")
            self.assertEqual(chosen(), label)
            self.assertEqual(run(page, "const { koikoi: k } = await import('./js/koikoi-rules.js'); return [k.rules().rain, k.preset().id]"), [value, "eigene" if value else "nintendo"])
            shot(page, f"regen-{value}")
            # Die Spielregeln darunter ziehen gleich nach
            told = page.evaluate("() => [...document.querySelectorAll('#rulesDialog [data-rule^=\"sake rain\"]')].filter((p) => !p.hidden).map((p) => p.textContent)")
            self.assertEqual(len(told), 1 if text else 0)
            if text: self.assertIn(text, told[0])

    def test_seiten_zum_nachlesen(self):
        """Titel und Beschreibung sind in der Sprache des Besuchers, die Seiten zum Nachlesen öffnen sich auch, wenn der Service Worker läuft, und ohne Skripte steht da, was hier ist"""
        for locale, title in (("de-AT", "Hanafuda online spielen"), ("en-US", "Play Hanafuda online"), ("ja-JP", "花札オンライン")):
            page = self.world.device(locale, locale=locale, workers="allow", **PHONE)
            self.assertIn(title, page.title())
            self.assertNotEqual(page.locator("meta[name=description]").get_attribute("content"), "")
        until(page, "() => navigator.serviceWorker.controller", seconds=40)
        page.goto(self.world.url + "ja/koikoi-rules.html")
        self.assertEqual(text(page, "h1"), "こいこいのルールと役一覧")
        page.click(".play >> nth=0")
        ready(page)
        context = self.world.browser.new_context(java_script_enabled=False, **PHONE)
        page = context.new_page()
        page.goto(self.world.url)
        self.assertTrue(page.locator(".no-script").is_visible())
        page.click(".no-script a[href='en/koi-koi-rules.html']", timeout=5000)
        self.assertEqual(page.locator("h1").text_content(), "Koi-Koi rules and yaku")
        context.close()

    def test_startseite_zuerst(self):
        """Die Karten sind da, bevor der große Rest geladen ist, und was man so lange antippt, wird nachgeholt"""
        context = self.world.browser.new_context(locale="de-AT", service_workers="block", **PHONE)
        page = context.new_page()
        page.name = "früh"
        self.world.devices.append(page)
        held = []
        page.route("**/js/app.js*", lambda route: held.append(route))
        page.goto(self.world.url)
        ready(page)
        until(page, "() => document.querySelectorAll('#homeHand .card').length === 5")
        self.assertFalse(any(s.startswith(("game-table", "viewer", "settings", "shop", "accessory")) for s in scripts(page)))
        page.click("#shopBtn")
        page.wait_for_timeout(300)
        self.assertFalse(is_open(page, "#shopDialog"))
        held[0].continue_()
        page.wait_for_selector("#shopDialog[open]")

    def test_shop_zeichnet_vor(self):
        """Der Shop geht schnell auf und zeichnet den Rest danach in Ruhe, sonst ruckelte er auf schwachen Geräten beim ersten Scrollen. Die großen Zeichnungen des Zubehörs braucht erst das Kauffenster"""
        page = self.world.device("Shop", **PHONE)
        loaded = []
        page.on("request", lambda r: "/tablett/" in r.url and loaded.append(r.url.split("/tablett/")[1]))
        page.click("#shopBtn")
        page.wait_for_selector("#shopDialog[open]")
        self.assertGreater(page.locator("#shopDialog .choice:not(.drawn)").count(), 20)
        until(page, "() => !document.querySelector('#shopDialog .choice:not(.drawn)')", seconds=20)
        self.assertIn("klein/temari.webp", loaded) # liegt beim Scrollen schon bereit
        self.assertFalse([f for f in loaded if f.endswith(".svg")])
        with page.expect_request("**/tablett/temari-links.svg"): page.locator("#accessories .choice").last.click()
        page.wait_for_selector("#buyDialog[open]")

    def test_alles_oeffnen(self):
        """Jedes Fenster der Startseite geht auf und wieder zu, und der Verlauf stimmt danach"""
        page = self.world.device("Rundgang", **DESKTOP)
        for button, dialog in (("#shopBtn", "#shopDialog"), ("#achievementsBtn", "#achievementsDialog"), ("#collectionBtn", "#viewer"), ("[data-rules=koi-koi]", "#rulesDialog"), ("[data-rules=hachi-hachi]", "#rulesDialog"), ("#homeSettingsBtn", "#settingsDialog")):
            page.click(button)
            page.wait_for_selector(f"{dialog}[open]")
            page.wait_for_timeout(350)
            page.keyboard.press("Escape")
            until(page, "(d) => !document.querySelector(d).open", dialog)
        page.click("#homeSettingsBtn")
        for goto in page.locator("#settingsDialog [data-page=''] .nav [data-goto]:not([hidden])").evaluate_all("(l) => l.map((b) => b.dataset.goto)"): # einen sieht nur der Betreiber
            page.click(f"#settingsDialog [data-page=''] [data-goto={goto}]")
            page.wait_for_selector(f".page[data-page={goto}]:not([hidden])")
            page.click("#settingsDialog [data-back]")
        page.click("#settingsDialog [data-close]")
        until(page, "() => !document.querySelector('dialog[open]') && !history.state?.layers?.length")

    def test_neigen(self):
        """Neu am Handy: Die große Karte neigt sich mit dem Gerät, ohne dass man etwas einschaltet. Wer es ausgeschaltet hat oder iOS nicht erlaubt, den lässt die App damit in Ruhe"""
        ios = "DeviceOrientationEvent.requestPermission = async () => { window.asked = (window.asked || 0) + 1; return '%s'; };"
        def big(page):
            page.click("#collectionBtn")
            page.wait_for_selector(".mini")
            page.wait_for_timeout(600) # bis das Raster steht
            page.locator(".mini").first.click()
            page.wait_for_selector(".near")
            page.wait_for_timeout(1200) # gefragt wird erst eine halbe Sekunde nach dem Tipp
        def lean(page):
            """Kippt das Gerät zur Seite. Liefert, ob sich die Karte mitbewegt hat"""
            look = "() => document.querySelector('.near .big-card').style.transform"
            turn = lambda gamma: page.evaluate("(gamma) => dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: 0, beta: 40, gamma }))", gamma) # über CDP kommen im Browser ohne Fenster nur leere Werte an
            turn(0)
            before = page.evaluate(look)
            turn(12)
            page.wait_for_timeout(300)
            return page.evaluate(look) != before
        switch = lambda page: run(page, "return store.get('sway')")
        page = self.world.device("Android", **PHONE)
        self.assertTrue(switch(page))
        big(page)
        self.assertTrue(lean(page))

        page = self.world.device("ausgeschaltet", **PHONE)
        run(page, "store.set('sway', false)")
        page.reload()
        ready(page)
        self.assertFalse(switch(page)) # gilt weiter, auch für alle, die das Spiel schon länger haben
        big(page)
        self.assertFalse(lean(page))

        for answer, on in (("granted", True), ("denied", False)):
            page = self.world.device(answer, **PHONE)
            page.add_init_script(ios % answer)
            page.reload()
            ready(page)
            big(page)
            self.assertEqual([page.evaluate("window.asked"), switch(page), lean(page)], [1, on, on], answer)
        page.reload() # abgelehnt: Beim nächsten Mal fragt sie nicht wieder
        ready(page)
        big(page)
        self.assertIsNone(page.evaluate("window.asked ?? null"))

    def test_zubehoer(self):
        """Wer Zubehör gewählt hat, sieht zwei Tabletts, und nur er lädt, was man damit tun kann"""
        page = self.world.device("Tee", **DESKTOP)
        self.assertNotIn("accessory.js", scripts(page))
        run(page, "store.set('owned', ['accessory:schwarz']); store.set('accessory', 'schwarz')")
        page.wait_for_timeout(200)
        page.reload()
        ready(page)
        until(page, "() => document.querySelectorAll('.tray:not(.away)').length === 2")
        self.assertIn("accessory.js", scripts(page))
        page.wait_for_timeout(700) # bis sie hereingeglitten sind
        spot = page.evaluate("() => { const b = document.querySelector('.tray').getBoundingClientRect(); return [Math.max(30, b.left + b.width / 2), Math.min(innerHeight - 30, b.top + b.height / 2)]; }")
        page.mouse.click(*spot)
        until(page, "() => !!document.querySelector('.tray svg')")
        shot(page, "zubehoer")

    def test_gegnerwahl_wegwischen(self):
        """Der Finger zieht die Gegnerwahl nach unten: Sie endet oben als gerissenes Papier, federt zurück oder schließt, und danach ist die Kante wieder weg"""
        page = self.world.device("Wischen", **PHONE)
        finger = page.context.new_cdp_session(page)
        def touch(kind, *y): finger.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=[dict(x=180, y=v) for v in y]))
        edge = "() => getComputedStyle(document.querySelector('.arena'), '::before').content !== 'none'"
        for far in (60, 400):
            if not is_open(page, "#opponentDialog"):
                page.click("#koikoiBtn")
                page.wait_for_selector("#opponentDialog[open]:not(.behind)")
                until(page, "() => !document.querySelector('.doors')")
            self.assertFalse(page.evaluate(edge))
            touch("touchStart", 120)
            for part in (.3, .6, 1): touch("touchMove", 120 + far * part)
            until(page, edge)
            shot(page, f"wegwischen-{far}")
            page.wait_for_timeout(120) # kein Schwung
            touch("touchEnd")
            until(page, "(open) => document.querySelector('#opponentDialog').open === open && !document.querySelector('.doors') && !document.querySelector('.arena.pulled')", far < 100)
            self.assertFalse(page.evaluate(edge))

    def test_gegen_bots(self):
        """Beide Spiele: Gegner wählen, ein paar Züge, neu laden, die Partie liegt noch da"""
        for game, address in (("koikoi", "#koi-koi"), ("hachihachi", "#hachi-hachi")):
            page = self.world.device(game, hurry=8, **PHONE)
            page.click(f"#{game}Btn")
            page.wait_for_selector("#opponentDialog[open]:not(.behind)")
            until(page, "() => !document.querySelector('.doors')")
            page.locator("#opponentGo .btn.primary").click()
            until(page, "(hash) => location.hash === hash && document.querySelectorAll('#table .card').length === 48", address)
            self.assertGreaterEqual(play((page,), 3), 3)
            page.reload()
            until(page, "() => document.querySelectorAll('#table .card').length === 48")
            self.assertGreaterEqual(play((page,), 2), 2)
            page.click("#backBtn")
            ready(page)
            self.assertEqual(page.evaluate("location.hash"), "")

    def test_zum_ausdrucken(self):
        """Bei jedem Spiel gibt es sein Regelblatt und darunter die Übersicht über alle Karten und Kombinationen, sie auch in der Spielauswahl. Klappt es nicht, steht es davor, und beim nächsten Mal geht es wieder"""
        for locale, name, note in (("de-AT", "Hanafuda Karten und Kombinationen.pdf", "Zum Ausdrucken: alle 48 Karten"), ("en-US", "Hanafuda cards and combinations.pdf", "To print: all 48 cards"), ("ja-JP", "花札 札と役の一覧.pdf", "印刷用：48枚の札")):
            page = self.world.device(locale, locale=locale, **SMALL)
            for game, title in (("koi-koi", "こいこい" if locale == "ja-JP" else "Koi-Koi"), ("hachi-hachi", "八八" if locale == "ja-JP" else "Hachi-Hachi")):
                page.click(f"[data-rules={game}]")
                article = page.locator(f"#rulesDialog [data-page={game}]")
                self.assertEqual(article.locator("[data-sheet]").evaluate_all("(all) => all.map((b) => b.dataset.sheet)"), [game, "uebersicht"])
                with page.expect_download() as got: article.locator(f"[data-sheet={game}]").click()
                self.assertIn(title, got.value.suggested_filename)
                with page.expect_download() as got: article.locator("[data-sheet=uebersicht]").click()
                self.assertEqual(got.value.suggested_filename, name)
                self.assertIn(note, article.locator("[data-t=overviewNote]").text_content())
                page.wait_for_timeout(300)
                shot(page, f"regeln-{game}-{locale}")
                if game == "koi-koi": page.click("#rulesDialog [data-close]")
            page.click("#rulesDialog [data-back]")
            hint, button = page.locator(".games .hint"), page.locator(".games [data-sheet=uebersicht]")
            self.assertIn(note, hint.text_content())
            shot(page, f"uebersicht-{locale}")
            page.route("**/regeln/*.pdf", lambda route: route.abort())
            button.click()
            until(page, "(note) => !document.querySelector('.games .hint').textContent.includes(note)", note)
            page.unroute("**/regeln/*.pdf")
            with page.expect_download() as got: button.click()
            self.assertEqual(got.value.suggested_filename, name)
            with open(got.value.path(), "rb") as file: pdf = file.read()
            self.assertEqual((pdf[:5], len(re.findall(rb"/Type\s*/Page\b", pdf))), (b"%PDF-", 2))
            until(page, "(note) => document.querySelector('.games .hint').textContent.includes(note)", note)

    def test_tipp_auf_die_statusleiste(self):
        """iOS scrollt dabei nur die Seite selbst an den Anfang; das offene Fenster kommt mit, und zwar nur bei diesem Tipp"""
        iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1"
        p = self.world.device(**PHONE, user_agent=iphone)
        top = lambda dialog: p.evaluate("(d) => document.querySelector(d).querySelector('.sheet-body, .viewer-grid').scrollTop", dialog)
        down = lambda dialog: p.evaluate("(d) => { document.querySelector(d).querySelector('.sheet-body, .viewer-grid').scrollTop = 600; }", dialog)
        tap = lambda: p.evaluate("scrollTo(0, 0)") # was iOS tut
        def ready_again():
            until(p, "() => scrollY === 1")
            p.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))") # sonst höbe sich beides im selben Bild auf
        place = "() => JSON.stringify(document.querySelector('#koikoiBtn').getBoundingClientRect())"
        before = p.evaluate(place)
        self.assertEqual(p.evaluate("[scrollY, document.documentElement.scrollHeight - innerHeight]"), [0, 0])
        for opener, dialog in (("#shopBtn", "#shopDialog"), ("#collectionBtn", "#viewer")):
            p.click(opener)
            ready_again()
            self.assertEqual(p.evaluate(place), before) # dahinter verrutscht nichts
            for _ in range(2):
                down(dialog)
                self.assertGreater(top(dialog), 400)
                tap()
                until(p, "(d) => document.querySelector(d).querySelector('.sheet-body, .viewer-grid').scrollTop === 0", dialog)
                ready_again()
            # Dreht man das Gerät, holt die App die Seite selbst an den Anfang: Das ist kein Tipp
            down(dialog)
            at = top(dialog)
            p.evaluate("dispatchEvent(new Event('resize'))")
            until(p, "() => scrollY === 0")
            p.wait_for_timeout(1500) # sie tut es dreimal, zuletzt nach einer Sekunde
            ready_again()
            self.assertEqual(top(dialog), at)
            p.keyboard.press("Escape")
            until(p, "(d) => !document.querySelector(d).open && scrollY === 0 && !document.documentElement.hasAttribute('data-resting')", dialog)
        # Überall sonst bleibt die Seite, wie sie war
        p = self.world.device("Android", **PHONE)
        p.click("#shopBtn")
        p.wait_for_timeout(700)
        self.assertEqual(p.evaluate("[scrollY, document.documentElement.hasAttribute('data-resting')]"), [0, False])

    def test_gegner_zur_wahl(self):
        """In beiden Spielen stehen dieselben zwölf zur Wahl, „Mensch“ zuletzt. Den Buschsänger hat er abgelöst; wer zuletzt gegen ihn gespielt hat, bekommt einen anderen vorgeschlagen"""
        page, seen = self.world.device("Wahl", 8, **PHONE), []
        run(page, "store.set('koikoi', { foes: ['buschsaenger'] }); store.set('hachihachi', { foes: ['reh', 'buschsaenger'] })")
        for game in ("koikoi", "hachihachi"):
            page.click(f"#{game}Btn")
            page.wait_for_selector("#opponentDialog[open]:not(.behind)")
            until(page, "() => !document.querySelector('.doors')")
            seen.append(page.evaluate("() => [...document.querySelectorAll('.tile')].map((b) => b.dataset.id)"))
            self.assertEqual(page.locator(".tile[aria-pressed=true]").count(), 1 if game == "koikoi" else 2)
            page.keyboard.press("Escape")
            until(page, "() => !document.querySelector('#opponentDialog').open && !document.querySelector('.doors')")
        self.assertEqual(*seen)
        self.assertEqual((len(seen[0]), seen[0][-1], "buschsaenger" in seen[0]), (12, "mensch", False))

    def test_protokoll_nach_absturz(self):
        """Nach einem Absturz bietet die App das Protokoll an; darin steht, was zuletzt geschah und wie sie wieder anfing"""
        p = self.world.device(**PHONE)
        self.assertFalse(is_open(p, "#crashDialog"))
        p.click("#koikoiBtn")
        p.wait_for_selector("#opponentDialog[open]:not(.behind)")
        until(p, "() => !document.querySelector('.doors')")
        for foe in ("reh", "phoenix", "stark"): p.click(f".tile[data-id={foe}]")
        until(p, "() => localStorage.getItem('hanafuda-puls')")
        # Was danach im Speicher steht: ein Lauf, der noch offen ist und dessen Fenster es nicht mehr gibt
        left = p.evaluate("() => ['hanafuda-protokoll', 'hanafuda-puls'].map((key) => [key, localStorage.getItem(key)])")
        p.close()
        q = p.context.new_page()
        q.name = "danach"
        q.add_init_script("for (const [key, value] of %s) localStorage.setItem(key, value);" % json.dumps(left))
        q.goto(self.world.url)
        q.wait_for_selector("#crashDialog[open]", timeout=10000)
        report = run(q, "return (await import('./js/log.js')).report()")
        self.assertRegex(report, r"Gegner gewählt: stark, 3-mal\nletztes Lebenszeichen \+\d+")
        self.assertRegex(report, r"Start: navigate \d+ s nach dem letzten Lebenszeichen")
        self.assertNotIn("gewählt: reh", report)

    def test_ebenen_im_cover_flow(self):
        """Nur Karten in Sichtweite haben eigene Grafikebenen. Bei allen 48 ruckelt das Blättern am Handy"""
        page = self.world.device(**PHONE)
        page.click("#collectionBtn")
        page.locator(".mini").nth(20).click()
        page.wait_for_selector(".near .big-card .face")
        raised = page.evaluate("""() => [...document.querySelectorAll(".big-card")].map((b) => [b, getComputedStyle(b), getComputedStyle(b, "::after")])
          .filter(([, own, shine]) => own.willChange !== "auto" || (shine.content !== "none" && shine.willChange !== "auto")).map(([b]) => !!b.firstChild)""")
        self.assertLessEqual(len(raised), 7)
        self.assertTrue(raised and all(raised)) # und jede davon trägt ein Bild
        self.assertEqual(page.locator(".near .big-card").evaluate("(b) => getComputedStyle(b).visibility"), "visible")

    def test_flug_ins_raster(self):
        """Wischt man die große Karte nach oben, fliegt sie sofort von dort los, wo der Finger sie losgelassen hat, und zwar als Animation, die
        auch weiterläuft, während die Seite das Raster zeichnet. Früher stand sie so lange still und ruckelte dann los"""
        page = self.world.device(**PHONE)
        page.click("#collectionBtn")
        page.wait_for_selector("#viewer[open].as-grid .mini")
        page.wait_for_timeout(1500) # die Welle, mit der sich alle umdrehen
        cdp = page.context.new_cdp_session(page)
        def swipe():
            page.evaluate("document.querySelectorAll('#viewerGrid .mini')[17].click()")
            page.wait_for_selector("#viewer:not(.as-grid) .slide.near .big-card > *")
            page.wait_for_timeout(600)
            page.evaluate("""() => {
              const center = (e) => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; };
              window.seen = null;
              const look = new MutationObserver(() => {
                const fly = document.querySelector(".viewer-fly");
                if (!fly || window.seen) return;
                window.seen = { from: window.left, at: center(fly), runs: fly.getAnimations().length, grid: getComputedStyle(document.querySelector("#viewerGrid")).visibility };
              });
              look.observe(document.querySelector("#viewer"), { childList: true });
              document.querySelector("#viewer").addEventListener("pointerup", () => { window.left = center(document.querySelector(".slide.near .big-card")); }, { capture: true, once: true });
            }""")
            touch = lambda kind, y=0: cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": 195, "y": y}]})
            touch("touchStart", 480)
            for i in range(1, 13): touch("touchMove", 480 - 16 * i); page.wait_for_timeout(12)
            touch("touchEnd")
            until(page, "() => window.seen")
            return page.evaluate("window.seen")
        seen = swipe()
        self.assertEqual(seen["runs"], 1)
        self.assertEqual(seen["grid"], "hidden") # das Raster kommt erst, wenn sie unterwegs ist
        self.assertLess(abs(seen["at"] - seen["from"]), 4, seen)
        landed = "() => !document.querySelector('.viewer-fly') && getComputedStyle(document.querySelector('#viewerGrid')).visibility === 'visible' && document.querySelectorAll('#viewerGrid .mini')[17].firstChild.style.opacity === ''"
        until(page, landed)
        # Scrollt man, während sie fliegt, bleibt sie bei ihrem Platz und kommt trotzdem an
        swipe()
        page.wait_for_timeout(80)
        page.evaluate("document.querySelector('#viewerGrid').scrollBy(0, 60)")
        page.wait_for_selector(".mini.landing > .viewer-fly")
        until(page, landed)

    def test_ueberall_derselbe_flug(self):
        """Ob von der Hand oder aus dem Raster: Eine Karte wird auf dieselbe Weise groß, und wischt man sie weg, nimmt sie den Schwung mit und fliegt
        an denselben Federn zurück. Die Handkarte flog früher gleich schnell heim, wie auch immer man sie wegwischte"""
        page = self.world.device(**PHONE)
        until(page, "() => document.querySelectorAll('#homeHand .card').length === 5")
        page.wait_for_timeout(1200) # die Hand fächert sich auf
        cdp = page.context.new_cdp_session(page)
        page.evaluate("""() => {
          window.seen = {};
          const animate = Element.prototype.animate;
          Element.prototype.animate = function (frames, timing) { // was fliegt, ist die Karte samt ihrem Platz
            const path = this.matches(".slide.near, .viewer-fly") && (Array.isArray(frames) ? frames.map((f) => f.transform) : frames.transform);
            if (path) seen[path.length > 2 ? "home" : "out"] = { at: path.map((css) => new DOMMatrix(css).f), easing: timing.easing, duration: timing.duration };
            return animate.call(this, frames, timing);
          };
        }""")
        def flight(come, leave, gone):
            page.evaluate("""() => {
              window.seen = {};
              window.beside = [];
              (function look() { // wo der Platz neben ihr steht, solange sie heranfliegt
                const next = document.querySelector(".loose .slide.near")?.nextElementSibling;
                if (next) beside.push(next.getBoundingClientRect().left);
                if (!seen.home) requestAnimationFrame(look);
              })();
            }""")
            come()
            until(page, "() => window.seen.out && document.querySelector('.slide.near .big-card > *') && !document.querySelector('.slide.near').getAnimations().length")
            still, moving = page.evaluate("[document.querySelector('.slide.near').nextElementSibling.getBoundingClientRect().left, beside]")
            self.assertTrue(moving)
            self.assertLess(max(abs(x - still) for x in moving), 1, "Der Streifen springt, wenn die Karte ankommt")
            leave()
            until(page, "() => window.seen.home")
            until(page, gone)
            at = page.evaluate("window.seen.home.at")
            return page.evaluate("window.seen.out"), [(y - at[0]) / (at[-1] - at[0]) for y in at] # der Rückflug als Anteil des Wegs
        def swipe():
            touch = lambda kind, y=0: cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": 195, "y": y}]})
            touch("touchStart", 480)
            for i in range(1, 9): touch("touchMove", 480 - 30 * i); page.wait_for_timeout(8)
            touch("touchEnd")
        def from_hand():
            box = page.locator("#homeHand .card").nth(1).bounding_box()
            for _ in range(2): page.touchscreen.tap(box["x"] + box["width"] * .4, box["y"] + box["height"] * .35); page.wait_for_timeout(500) # der erste Tipp hebt sie nur an
        shut = "() => !document.querySelector('#viewer').open"
        out, home = flight(from_hand, lambda: page.click("#viewerClose"), shut)
        self.assertEqual(page.evaluate("[...document.querySelectorAll('#homeHand .card')].filter((c) => c.style.opacity).length"), 0) # alle wieder da
        thrown = flight(from_hand, swipe, shut)[1]
        page.click("#collectionBtn")
        page.wait_for_selector("#viewer[open].as-grid .mini")
        page.wait_for_timeout(1500) # die Welle, mit der sich alle umdrehen
        grid_out, grid_home = flight(lambda: page.evaluate("document.querySelectorAll('#viewerGrid .mini')[9].click()"), lambda: page.click("#viewerModes [data-mode=grid]"), "() => !document.querySelector('.viewer-fly')")
        for key in ("easing", "duration"): self.assertEqual(out[key], grid_out[key])
        for k in range(1, 20): self.assertAlmostEqual(home[k], grid_home[k], delta=.03, msg=f"Bild {k}")
        self.assertLess(thrown[3], home[3] - .02) # nach oben geworfen, kehrt sie später um

    def story(self, motion):
        """Wer weiterwischt und gleich auf „Geschichte“ tippt, liest die der neuen Karte: Der Streifen gleitet da noch, und die Karten werden schmaler"""
        page = self.world.device(motion, reduced_motion=motion, **PHONE)
        finger = page.context.new_cdp_session(page)
        def touch(kind, *at): finger.send("Input.dispatchTouchEvent", dict(type=kind, touchPoints=[dict(x=x, y=y) for x, y in at]))
        def swipe(way, now):
            touch("touchStart", (195 - way * 108, 250)) # mehr als eine halbe und weniger als eine ganze Karte weit, ob die Geschichte offen ist oder nicht
            for i in range(1, 9): touch("touchMove", (195 - way * 108 + way * i * 27, 250)); page.wait_for_timeout(8)
            touch("touchEnd")
            until(page, "(now) => document.querySelector('#viewerCount').textContent === now", now)
        def tap(twice):
            box = page.locator("#viewerMore").bounding_box()
            for again in range(2 if twice else 1):
                if again: page.wait_for_timeout(120) # da ist der Knopf schon weggerückt
                touch("touchStart", (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2))
                touch("touchEnd")
        shows = lambda: page.evaluate("[document.querySelector('#viewerCount').textContent, document.querySelector('#viewer').matches('.with-story')]")
        at_rest = """() => {
          const track = document.querySelector("#viewerTrack"), near = track.querySelector(".slide.near"), box = near?.getBoundingClientRect();
          return !!box && !track.matches(".loose") && !track.getAnimations({ subtree: true }).length && !!near.querySelector(".big-card > *") && Math.abs(box.left + box.width / 2 - innerWidth / 2) < 1;
        }"""
        until(page, "() => document.querySelectorAll('#homeHand .card').length === 5")
        page.wait_for_load_state("networkidle")
        box = page.locator("#homeHand .card").nth(4).bounding_box()
        for _ in range(2): page.touchscreen.tap(box["x"] + box["width"] * .4, box["y"] + box["height"] * .35); page.wait_for_timeout(500) # der erste Tipp hebt sie nur an
        until(page, at_rest)
        page.evaluate("""() => {
          window.seen = [];
          const look = () => {
            const cards = [...document.querySelectorAll("#viewerTrack .big-card")].filter((c) => c.firstChild).map((c) => c.getBoundingClientRect()).filter((b) => b.right > 0 && b.left < innerWidth);
            seen.push([document.querySelector("#viewerCount").textContent, cards.length]);
            requestAnimationFrame(look);
          };
          look();
        }""")
        for way, opens, now, twice in ((1, True, "4 von 5", False), (1, False, "3 von 5", False), (-1, True, "4 von 5", True), (-1, False, "5 von 5", True)): # öffnen und schließen, dann dasselbe mit einem Doppeltipp: Der zweite Tipp trifft nichts
            swipe(way, now)
            told = page.evaluate("() => { seen.length = 0; return document.querySelector('#viewerStoryText').textContent; }")
            tap(twice)
            page.wait_for_timeout(700) # so lange glitt er früher weiter
            until(page, at_rest)
            self.assertEqual(shows(), [now, opens])
            self.assertEqual(page.locator(".slide.near .turning").count(), 0, "Die Karte hat sich umgedreht")
            self.assertEqual(page.locator("#viewerStoryText").text_content(), told)
            seen = page.evaluate("seen")
            self.assertEqual({said for said, _ in seen}, {now}, "Zwischendurch war es eine andere Karte")
            self.assertTrue(all(cards for _, cards in seen), "Zwischendurch war keine Karte zu sehen")
        for back, now, opens in (("#viewerMore", "4 von 5", False), ("#viewerPrev", "3 von 5", True)): # zweimal der Knopf: wie vorher. Mit dem Pfeil gleitet er auch: Es gilt die Karte, zu der er unterwegs ist
            if back == "#viewerMore": swipe(1, now)
            page.evaluate("(back) => { document.querySelector(back).click(); document.querySelector('#viewerMore').click(); }", back)
            until(page, at_rest)
            self.assertEqual(shows(), [now, opens])
        swipe(1, "2 von 5") # und danach lässt er sich wischen wie immer
        until(page, at_rest)
        page.wait_for_timeout(500)
        for _ in range(2): touch("touchStart", (195, 838)); touch("touchEnd"); page.wait_for_timeout(50) # zweimal daneben, unter dem Schild: Der erste Tipp schließt die Geschichte, der zweite die Ansicht
        until(page, "() => !document.querySelector('#viewer').open")

    def test_geschichte_beim_blaettern(self): self.story("no-preference")
    def test_geschichte_beim_blaettern_ruhig(self): self.story("reduce")

    def landing(self, turned=False, hand=False, red=False):
        """Eine Karte fliegt aus dem Cover-Flow ins Raster oder auf die Hand. Vergleicht den letzten Augenblick des Flugs mit dem danach: der stärkste
        Unterschied rund um die Karte (0 bis 255) und welcher Teil ihrer Fläche deutlich anders aussieht (0 bis 1). red: Die kleinen Bilder sind
        nur rot, dann sieht man, welches die fliegende Karte trägt"""
        page = self.world.device(f"{turned} {hand} {red}", device_scale_factor=2, **PHONE)
        if red:
            page.route("**/cards-manga/klein/*", lambda route: route.fulfill(content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="400" height="656"><path fill="red" d="M0 0h400v656H0z"/></svg>'))
            run(page, "store.set('owned', ['design:' + given]); store.set('design', given)", "manga")
            page.reload()
            until(page, "() => document.querySelectorAll('#homeHand .card').length === 5")
        style(page, "#viewerBg { background: #fff !important; }") # hier sieht man jeden Schatten
        place, flying = ("#homeHand .card", ".slide.near") if hand else ("#viewerGrid .mini", ".viewer-fly")
        at = 2 if hand else 17
        if hand:
            page.wait_for_timeout(1500) # die Hand fächert sich auf
            box = page.locator(place).nth(at).bounding_box()
            for _ in range(2): page.touchscreen.tap(box["x"] + box["width"] * .4, box["y"] + box["height"] * .35); page.wait_for_timeout(500) # der erste Tipp hebt sie nur an
            until(page, "([i, y]) => Math.abs(document.querySelectorAll('#homeHand .card')[i].getBoundingClientRect().y - y) < .2", [at, box["y"]]) # ihr Platz sinkt zurück
        else:
            page.click("#collectionBtn")
            page.wait_for_selector("#viewer[open].as-grid .mini")
            page.wait_for_timeout(1500) # die Welle, mit der sich alle umdrehen
            if turned:
                page.click("#viewerTurn")
                page.wait_for_timeout(1500)
            page.evaluate("document.querySelectorAll('#viewerGrid .mini')[17].click()")
        page.wait_for_timeout(900)
        clip = page.evaluate("""async ([place, flying, at, button]) => {
          document.querySelector(button).click();
          const flight = () => (document.querySelector(flying)?.getAnimations() || []).length;
          while (!flight()) await new Promise(requestAnimationFrame);
          window.runs = document.querySelector(flying).getAnimations({ subtree: true });
          for (const a of runs) { a.pause(); a.currentTime = a.effect.getComputedTiming().endTime - .5; }
          const r = document.querySelectorAll(place)[at].getBoundingClientRect();
          return { x: r.x - 12, y: r.y - 12, width: r.width + 24, height: Math.min(innerHeight - 1, r.bottom + 12) - r.y + 12 };
        }""", [place, flying, at, "#viewerClose" if hand else "#viewerModes [data-mode=grid]"])
        if hand: page.wait_for_timeout(500) # alles andere blendet aus
        else: until(page, "() => getComputedStyle(document.querySelector('#viewerGrid')).visibility === 'visible' && document.querySelector('#viewerGrid').getAnimations().every((a) => a.playState === 'finished')")
        page.evaluate("document.querySelector('.notice')?.remove()")
        look = lambda: list(page.screenshot(clip=clip))
        before = look()
        page.evaluate("runs.forEach((a) => a.play())")
        until(page, "() => !document.querySelector('.viewer-fly, #viewer[open] .flying')")
        return page.evaluate("""async (shots) => {
          const [a, b] = await Promise.all(shots.map(async (bytes) => {
            const img = await createImageBitmap(new Blob([new Uint8Array(bytes)], { type: "image/png" })), c = new OffscreenCanvas(img.width, img.height), g = c.getContext("2d");
            g.drawImage(img, 0, 0);
            return g.getImageData(0, 0, c.width, c.height);
          }));
          let ring = 0, other = 0, all = 0;
          for (let y = 0; y < a.height; y++) for (let x = 0; x < a.width; x++) {
            const i = (y * a.width + x) * 4, d = Math.max(...[0, 1, 2].map((k) => Math.abs(a.data[i + k] - b.data[i + k]))), edge = Math.min(x, y, a.width - 1 - x, a.height - 1 - y);
            if (edge < 18) ring = Math.max(ring, d); // 3 px Abstand zur Karte: Direkt an der Kante rundet der Browser
            else if (edge > 28) { all++; other += d > 60; }
          }
          return [ring, other / all];
        }""", [before, look()])

    def test_bild_beim_landen(self):
        """Groß trägt eine Karte ein viel feineres Bild als an ihrem Platz. Verkleinert zeigt es am iPhone Streifen und gleißende Ränder, und beim
        Landen sprang es auf das andere um. Darum nimmt sie das kleine noch im Flug an, in der Hand wie im Raster"""
        self.assertLess(self.landing(hand=True, red=True)[1], .02)

    def test_bild_beim_landen_im_raster(self):
        """Dasselbe wie eben, vom Cover-Flow zurück ins Raster"""
        self.assertLess(self.landing(red=True)[1], .02)

    def test_verdeckt_ins_raster(self):
        """Sind die Karten umgedreht, fliegt auch die große mit dem Rücken nach oben zurück. Sie zeigte dabei ihre Vorderseite, spiegelverkehrt"""
        self.assertLess(self.landing(turned=True)[1], .02)
        page = self.world.devices[-1] # dasselbe noch einmal, diesmal mitten im Flug, wenn sie sich eben umgedreht hat
        page.evaluate("document.querySelectorAll('#viewerGrid .mini')[17].click()")
        page.wait_for_timeout(900)
        clip = page.evaluate("""async () => {
          document.querySelector("#viewerModes [data-mode=grid]").click();
          const card = () => document.querySelector(".viewer-fly .big-card"), turned = () => new DOMMatrix(getComputedStyle(card()).transform).m11 < -.3;
          while (!card()?.getAnimations().length) await new Promise(requestAnimationFrame);
          const runs = document.querySelector(".viewer-fly").getAnimations({ subtree: true });
          let t = 0;
          for (const a of runs) a.pause();
          do for (const a of runs) a.currentTime = t; while (!turned() && (t += 4) < 2000);
          const r = card().getBoundingClientRect();
          return { x: r.x + r.width * .3, y: r.y + r.height * .3, width: r.width * .4, height: r.height * .4 };
        }""")
        light = page.evaluate("""async (bytes) => {
          const img = await createImageBitmap(new Blob([new Uint8Array(bytes)], { type: "image/png" })), c = new OffscreenCanvas(img.width, img.height), g = c.getContext("2d");
          g.drawImage(img, 0, 0);
          const { data } = g.getImageData(0, 0, img.width, img.height);
          return data.reduce((sum, v, i) => sum + (i % 4 < 3 ? v : 0), 0) / data.length * 4 / 3; // so hell ist sie im Mittel
        }""", list(page.screenshot(clip=clip)))
        self.assertLess(light, 60, "Durch den Rücken scheint die Vorderseite") # der Rücken ist fast schwarz, die Vorderseite fast weiß

    def test_schatten_beim_landen(self):
        """Der Schatten der fliegenden Karte geht in den über, den sie im Raster wirft, statt beim Landen umzuspringen"""
        self.assertLess(self.landing()[0], 10)

    def test_serie_im_quiz(self):
        """„12 von 48, 12 in Folge“ hat auch am schmalen Handy Platz neben dem Knopf zum Schließen"""
        for width in (320, 360, 390):
            p = self.world.device(f"breit-{width}", 6, viewport=dict(width=width, height=640), has_touch=True, is_mobile=True)
            p.click("#collectionBtn")
            p.wait_for_selector("#viewer[open]")
            p.evaluate("() => document.querySelector('#viewerModes [data-mode=quiz]').click()")
            for row in range(1, 13):
                p.evaluate("""async () => {
                  const { DECK } = await import('./js/cards.js'), id = /(\\d\\d-[a-z]+(?:-\\d)?)\\./.exec(document.querySelector('.slide img').src)[1], { month, type } = DECK.find((c) => c.id === id);
                  document.querySelector(`.quiz-months button[value="${month}"]`).click();
                  document.querySelector(`.quiz-types button[value="${type}"]`).click();
                }""")
                until(p, "(row) => document.querySelector('#quizCount').textContent.startsWith(`${row} von 48`)", row)
                if row < 12: p.evaluate("() => document.querySelector('.quiz-foot .btn')?.click()") # auf einem ausgelasteten Rechner ist das Quiz schon von selbst weiter
            self.assertIn("12 in Folge", text(p, "#quizCount"))
            self.assertGreaterEqual(p.evaluate("""() => {
              const range = document.createRange();
              range.selectNodeContents(document.querySelector("#quizCount"));
              return document.querySelector("#viewerClose .icon").getBoundingClientRect().left - range.getBoundingClientRect().right;
            }"""), 4, width)

    def test_japanisch_am_schmalen_handy(self):
        """Schriftzeichen sind breiter und höher als Buchstaben: Die Spielzeit bleibt in ihrem Rahmen, Monat und Pflanze im Quiz berühren sich nicht"""
        p = self.world.device("schmal", 6, viewport=dict(width=320, height=568), has_touch=True, is_mobile=True, locale="ja-JP")
        run(p, "store.set('stats', { koikoi: { played: 1280, won: 710, time: 454740 } })")
        p.reload()
        ready(p)
        p.click("#homeSettingsBtn")
        p.wait_for_selector("#settingsDialog[open]")
        for page in ("fortschritt", "statistik"): p.evaluate("(id) => document.querySelector(`#settingsDialog [data-goto=${id}]`).click()", page)
        until(p, "() => document.querySelector('#stats .tiles dd')?.getClientRects().length")
        self.assertEqual("126時間19分", text(p, "#stats .tiles > :last-child dd"))
        self.assertGreaterEqual(p.evaluate("""() => {
          const dd = document.querySelector("#stats .tiles > :last-child dd"), range = document.createRange();
          range.selectNodeContents(dd);
          return dd.parentElement.getBoundingClientRect().right - range.getBoundingClientRect().right;
        }"""), 8)
        p.evaluate("() => document.querySelector('#settingsDialog').close()")
        p.click("#collectionBtn")
        p.wait_for_selector("#viewer[open]")
        p.evaluate("() => document.querySelector('#viewerModes [data-mode=quiz]').click()")
        p.wait_for_selector(".quiz-months small")
        # Die Schriftzeichen sind so hoch wie ihre Schriftgröße, egal, wie knapp die Zeile ist
        self.assertGreaterEqual(p.evaluate("""() => {
          const button = document.querySelector(".quiz-months button"), small = button.querySelector("small"), range = document.createRange();
          range.selectNode(button.firstChild);
          const high = (e) => parseFloat(getComputedStyle(e).fontSize), middle = (r) => (r.top + r.bottom) / 2;
          return middle(small.getBoundingClientRect()) - high(small) / 2 - middle(range.getBoundingClientRect()) - high(button) / 2;
        }"""), 1)

    def test_ansichten_fuellen_den_bildschirm(self):
        """Hintergrund und Spielwiese reichen in jeder Ansicht der Sammlung bis an alle Ränder, und der Stapel liegt in der Mitte der Höhe. Bis Version 418 hieß eine Tabelle der Besucherstatistik wie die Spielwiese, und die endete nach 320 Punkten"""
        for size in (PHONE, WIDE_PHONE, DESKTOP):
            page = self.world.device(**size)
            full = [0, 0, size["viewport"]["width"], size["viewport"]["height"]]
            box = "(q) => { const b = document.querySelector(q).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); }"
            page.click("#collectionBtn")
            page.wait_for_selector("#viewer[open].as-grid .mini")
            for mode in ("flow", "quiz", "table", "grid"):
                page.evaluate("(mode) => document.querySelector(`#viewerModes [data-mode=${mode}]`).click()", mode)
                self.assertEqual(page.evaluate(box, "#viewerBg"), full, mode)
                if mode != "table": continue
                self.assertEqual(page.evaluate(box, "#viewerTable"), full)
                until(page, "() => { const b = [...document.querySelectorAll('#viewerTable .card')].at(-1).getBoundingClientRect(); return b.left > 0 && Math.abs((b.top + b.bottom) / 2 - innerHeight / 2) < 50; }")
                shot(page, f"spielwiese-{full[2]}")

    def test_pfeiltasten_im_quiz(self):
        """Das Raster liegt in den anderen Ansichten unsichtbar darunter. Die Pfeiltasten gehen trotzdem nur zu dem, was man sieht"""
        page = self.world.device()
        page.click("#collectionBtn")
        page.wait_for_selector("#viewer[open].as-grid .mini")
        page.click("#viewerModes [data-mode=quiz]")
        page.wait_for_selector("#viewer.as-quiz #viewerQuiz button")
        page.keyboard.press("ArrowDown")
        self.assertTrue(page.evaluate("!!document.activeElement.closest('#viewerQuiz')"))

    def test_erfolge_nach_und_nach(self):
        """Beim Öffnen kommt gleich nur, was man zuerst sieht, der Rest je Bild ein Abschnitt. Alle auf einmal hielten schwache Geräte sichtbar an"""
        page = self.world.device(**PHONE)
        page.click("#achievementsBtn") # damit alles geladen ist
        page.wait_for_selector("#achievementsDialog[open]")
        page.evaluate("document.querySelector('#achievementsDialog').close()")
        first, every = page.evaluate("""async () => {
          const { ACHIEVEMENTS } = await import("./js/achievements.js");
          document.querySelector("#achievementsBtn").click();
          return [document.querySelectorAll(".achievement").length, ACHIEVEMENTS.map((a) => a.id)];
        }""")
        self.assertGreaterEqual(first, 12) # füllt den Bildschirm
        self.assertLess(first, 40)
        listed = "[...document.querySelectorAll('.achievement')].map((a) => a.dataset.id)"
        until(page, f"(n) => {listed}.length >= n", len(every))
        self.assertEqual(page.evaluate(listed), every) # jeder genau einmal und in derselben Reihenfolge
        # Schließt man, bevor alles da ist, und öffnet wieder, steht trotzdem nichts doppelt da
        page.evaluate("""async () => {
          const button = document.querySelector("#achievementsBtn"), dialog = document.querySelector("#achievementsDialog");
          dialog.close(); button.click(); await new Promise(requestAnimationFrame); dialog.close(); button.click();
        }""")
        until(page, f"(n) => {listed}.length >= n", len(every))
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate(listed), every)

    def test_erfolg_aus_der_meldung(self):
        """Tippt man auf die Einblendung, steht der Erfolg gleich da, auch wenn er weit unten in der Liste ist"""
        page = self.world.device(**PHONE)
        page.click("#achievementsBtn") # damit alles geladen ist
        page.wait_for_selector("#achievementsDialog[open]")
        page.evaluate("document.querySelector('#achievementsDialog').close()")
        run(page, "store.mark('hachihachi', 'besonders')")
        page.click(".notice")
        at = page.locator("[data-id=hh-besonders]").bounding_box()
        self.assertTrue(at and 60 < at["y"] < PHONE["viewport"]["height"] - 100, at)
        self.assertEqual(page.evaluate("document.querySelectorAll('.achievement').length"), page.evaluate("async () => (await import('./js/achievements.js')).ACHIEVEMENTS.length"))

    def test_karten_vorher_eingelesen(self):
        """Auf der Startseite liest der Browser die Karten schon ein, damit Sammlung und Tisch ohne Ruck aufgehen"""
        page = self.world.device(**PHONE)
        until(page, "() => new Set(performance.getEntriesByType('resource').map((r) => r.name).filter((n) => /cards-mantia\\/[^/]+\\.svg/.test(n))).size === 48", seconds=20)
        self.assertEqual(page.evaluate("document.documentElement.dataset.view"), "home")

    def test_symbole_gleich_da(self):
        """Wer gleich nach dem Start ein Fenster öffnet, sieht darin sofort alle Symbole und Knöpfe: Nichts davon holt der Browser erst dann. Am iPhone fehlten sie nach einem Kaltstart eine halbe Sekunde lang"""
        page = self.world.device(**PHONE)
        fetched = "(what) => [...new Set(performance.getEntriesByType('resource').map((r) => new URL(r.name).pathname).filter((f) => new RegExp(`^/(${what})/`).test(f)))].sort()"
        page.click("#homeSettingsBtn")
        page.wait_for_function("() => document.querySelector('#settingsDialog .i-palette').checkVisibility()")
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate(fetched, "vendor/lucide|icons/own"), [])
        for way in (["#homeSettingsBtn", "[data-page=''] [data-goto=spiel]", "[data-page=spiel] [data-goto]"], ["#homeSettingsBtn", "[data-page=''] [data-goto=ueber]"], ["#homeSettingsBtn", "[data-page=''] [data-goto=konto]"],
                    ["[data-rules=koi-koi]"], ["#achievementsBtn"], ["#collectionBtn"]):
            page.reload()
            ready(page)
            until(page, "() => performance.getEntriesByType('resource').filter((r) => r.name.includes('/stamps/')).length >= 28")
            before = page.evaluate(fetched, "vendor/lucide|icons/own|stamps")
            for step in way:
                page.locator(step).first.click()
                page.wait_for_timeout(500)
            self.assertEqual(page.evaluate(fetched, "vendor/lucide|icons/own|stamps"), before, way)

    def test_zurueck_vom_zuschauen(self):
        """Der Pfeil, die Zurück-Taste und „Selbst spielen“ führen vom Zuschauen zur Gegnerwahl zurück, und erst von dort geht es auf die Startseite"""
        page = self.world.device(hurry=8, **PHONE)
        saved = "() => !!JSON.parse(localStorage.getItem('hanafuda')).matches.koikoi"
        def watch():
            until(page, "() => !document.querySelector('.doors')")
            page.click(".tile[data-id=mensch]")
            page.click("#opponentGo .watch")
            until(page, "() => location.hash === '#zuschauen'")
        def chosen(seats):
            page.wait_for_selector("#opponentDialog[open]:not(.behind)")
            self.assertEqual(page.evaluate("[location.hash, document.documentElement.dataset.view].join()"), ",home")
            self.assertEqual(page.locator(".tile[data-id=mensch]").get_attribute("aria-pressed"), "true")
            self.assertEqual(page.locator("#opponentHeroes .hero").count(), seats)
        for game, seats, back in (("koikoi", 1, lambda: page.click("#backBtn")), ("hachihachi", 2, page.go_back), ("koikoi", 1, lambda: page.locator("#review .btn").last.click())):
            page.click(f"#{game}Btn")
            watch()
            back()
            chosen(seats)
            page.keyboard.press("Escape")
            until(page, "() => !document.querySelector('#opponentDialog').open")
            self.assertEqual(page.evaluate("[location.hash, document.documentElement.dataset.view].join()"), ",home")
        # Von dort geht es auch in eine Partie. Bleibt sie liegen, fragt die App nur einmal, ob sie weitergehen soll
        page.click("#koikoiBtn")
        watch()
        page.click("#backBtn")
        chosen(1)
        page.click(".tile[data-id=mittel]")
        page.locator("#opponentGo .btn.primary").click()
        until(page, "() => location.hash === '#koi-koi' && document.querySelectorAll('#table .card').length === 48")
        play((page,), 1)
        page.click("#backBtn")
        ready(page)
        page.click("#koikoiBtn")
        page.locator("#gameDialog[open]:not([data-unseen]) #gameButtons button", has_text="Neu").click()
        watch()
        page.click("#backBtn")
        chosen(1)
        self.assertFalse(is_open(page, "#gameDialog"))
        self.assertTrue(page.evaluate(saved))

    def test_rand_im_cover_flow(self):
        """Die Karten gehen links und rechts bis an den Rand, nichts blendet aus. Nur quer am Handy liegt links ein weicher Rand, unter der Tafel"""
        soft = {}
        for name, look in (("hoch", PHONE), ("quer", WIDE_PHONE), ("computer", DESKTOP)):
            page = self.world.device(name, **look)
            page.click("#collectionBtn")
            page.locator(".mini").nth(8).click()
            page.wait_for_selector(".near .big-card .face")
            until(page, "() => !document.querySelector('.flying, .loose')") # solange die Karte heranfliegt, hat der Streifen keinen Rand, sonst schnitte er sie an
            soft[name] = page.locator("#viewerTrack").evaluate("(e) => getComputedStyle(e).maskImage")
        self.assertEqual((soft["hoch"], soft["computer"]), ("none", "none"))
        self.assertRegex(soft["quer"], r"^linear-gradient\(90deg, rgba\(0, 0, 0, 0\), rgb\(0, 0, 0\) [\d.]+px\)$") # rechts deckend
