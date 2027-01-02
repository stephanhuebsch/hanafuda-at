# Hanafuda

Kartenspiel-App als PWA: Koi-Koi und Hachi-Hachi gegen die KI, Kartendesigns, Galerie. Reines HTML, CSS und ES-Module, ohne
Build-Schritt und ohne Abhängigkeiten zur Laufzeit. Ohne Konto verlässt kein Spielstand das Gerät. Kommentare und Texte im Code sind deutsch.
Was eine Datei tut, steht in ihrem Kopfkommentar; hier steht nur, wie alles zusammenhängt und woran man denken muss.
Diese Datei bleibt aktuell: Ändert sich etwas, das hier steht, oder kommt etwas dazu, woran man künftig denken muss, wird sie im
selben Commit angepasst.

## Arbeitsweise

- Jede abgeschlossene Änderung ist ein eigener Commit, nie mehrere gesammelt. Commit-Nachrichten englisch: „bereich: was sich für wen ändert; version 121“
- **Ein Push auf `main` ist sofort bei allen Nutzern.** Größeres darum auf einem anderen Branch, und gepusht wird erst, wenn der Betreiber es sagt. Dasselbe gilt für Änderungen am Server
- Mit dem Betreiber deutsch, in einfachen Worten; in der README keine Gedankenstriche, das klingt nach KI
- **Nach jeder inhaltlichen Änderung wird die README angepasst**, im selben Commit: Kommt etwas dazu, was man in der App tun oder sehen kann, ändert es sich oder fällt es weg, muss sie es auch so sagen
- Die README ist englisch (`README.md`), `README.de.md` und `README.ja.md` sagen dasselbe: Änderungen immer in alle drei. Den Spieltisch darin macht `tools/bildschirmfotos/` in allen Sprachen, die Banner der Kapitel `banner.py` dort, für alle Sprachen dieselben (ein besonders schönes neues Design in `banner.js` bei „sammeln“ aufnehmen)
- Das Repo ist öffentlich: keine Passwörter, privaten Adressen oder Namen von Nutzern hinein, auch nicht in Commit-Nachrichten

**Neuer Rechner:** Es fehlt nach dem Klonen nur, was nicht ins Repo gehört. Für die Arbeit am Spiel Node ab 24, für die Tests im Browser `pip install playwright && playwright install chromium`,
für die Skripte in `tools/` jeweils, was in ihrem Kopf steht. In diesem Ordner einmal `git config user.email` auf die noreply-Adresse von GitHub setzen, sonst steht die private in jedem Commit.
Nur für den Server: der SSH-Schlüssel und der Eintrag `hanafuda` in `~/.ssh/config`. Zum Veröffentlichen reicht der Push.

## Aufbau

- **Start:** `index.html` (alle Dialoge, Spielregeln und Quellenangaben, auf Deutsch), `style.css`, `js/start.js` (zeigt die Startseite), `js/app.js` (Ansichten und alles Übrige).
  `js/start.js` lädt `app.js` erst nach der Startseite. Was die Startseite braucht, darf darum weder `app.js` noch Spieltisch, Sammlung, Shop oder Einstellungen
  importieren, sonst wartet beim ersten Besuch wieder jeder auf alles; `tests/projekt.test.mjs` prüft das und die Größe. `js/accessory.js` kommt nur, wenn Zubehör gewählt ist
- **Spiele:** `js/games.js` (Liste), `js/game-table.js` (Spieltisch für alle), `js/capture.js` (gemeinsame Spielzüge),
  `js/ai.js` (KI), `js/teacher.js` (Lehrmeister), `js/game-rules.js`, `js/dialogs.js`, `js/layout.js`.
  Je Spiel kommen dazu: `game-<id>.js`, `<id>-engine.js` (nur Regeln, ohne Anzeige), `-rules.js`, `-layout.js`, `-ai.js`,
  `-dialogs.js`, `-teacher.js`. Die Punktwerte von Hachi-Hachi samt ihren Quellen stehen für sich in `js/hachihachi-values.js`, weil auch der Server mit ihnen rechnet
- **Gegner:** `js/opponents.js` (Liste für alle Spiele: Stärke, eigene Art, Münzen, Profilbild), gewählt vor jeder neuen Partie in
  `js/opponent-picker.js`: immer den ganzen Bildschirm füllend; hinein und, wenn man nichts wählt, auch hinaus geht es durch Shoji-Türen (`js/doors.js`, gezeichnet
  von `tools/shoji/` mit dem Werkzeug aus `js/prints.js`, in mehreren Seitenverhältnissen, damit nichts verzerrt: `SHAPES` in `js/doors.js`); wischt man sie am Handy nach unten, endet das Bild als gerissenes Papier (`tools/risskante/`, `.pulled` in `style.css`); bei Hachi-Hachi zwei, mit Plätzen. In der Partie und in den Einstellungen stehen ihre ids als `foes`, in der
  Statistik als `won.<id>`: nie ändern. Bis Version 152 gab es nur `level`; das liest `foesIn()` noch. Die Figuren kommen aus den Karten,
  die drei Stärken sind Blumen; jedes Profilbild (`js/portrait.js`) ist ein Ausschnitt aus `vendor/cards-mantia/`, als fertiges Bild in `backgrounds/gegner/`: Als SVG so
  stark vergrößert bliebe Firefox bei jedem Wechsel stehen. Nur „Mensch“ ist gezeichnet, ein Siegel mit Fragezeichen (`tools/profilbilder/mensch.svg`, `tone` statt `face`); in der
  Gegnerwahl steht es ganz und mittig über dem Text (`.hero[data-id="mensch"]` in `style.css`). **Nach jeder neuen Figur und jeder Änderung an `face` oder `up` in `js/opponents.js` oder an `cut()` in
  `js/portrait.js` `python tools/profilbilder/profilbilder.py` ausführen**, sonst fehlt das Bild oder es bleibt das alte. Neue Figur: Eintrag dort, dieser Lauf, ihre id in der
  Liste für `backgrounds/gegner/` in `sw.js`, dazu `level.<id>`,
  `level.<id>.note` und `say.<id>` in allen Sprachen; die Erfolge `g-figuren` und `g-alle` nennen ihre Zahl im Text, je Spiel kommt von selbst
  ein Erfolg für den Sieg über sie dazu (`versus()` in `js/achievements.js`). Ihre Art werten `habit()`, `mood()` und `fancy()` in `js/ai.js` aus, in beiden
  Spielen. Vorher viele Partien ohne Anzeige gegen „Mittel“ spielen lassen: Ist die Art zu merken, passen die Münzen zur Stärke?
  Zur Wahl stehen in jedem Spiel dieselben zwölf (`ROSTER`): elf Gegner und „Mensch“. Mehr passen nicht ins Raster, darum hat „Mensch“ den Buschsänger abgelöst; in früheren Partien gibt es ihn noch.
  Eine neue Figur müsste ebenso eine andere ablösen
  Figuren heißen am Tisch bei ihrem Namen, die Stärken „Gegner“ oder „Aki“ und „Haru“. Das Lernspiel läuft immer gegen „Leicht“
- **Wer gibt die erste Runde?** Vor jeder Partie ziehen alle eine verdeckte Karte (`drawLots()` in `js/game-table.js`, für alle Spiele gleich; die Regel
  samt Quellen steht bei `firstDealer()` in `js/capture.js`). Die Partie entsteht erst danach und wird erst dann gespeichert. Das Lernspiel lässt es aus
- **Austeilen:** Auf dem Tisch landen die Karten der Reihe nach, nichts wird sortiert (`spread()` in `js/game-table.js`). Liegen drei eines Monats da, trägt sie
  `gather()` danach auf einen Stapel zusammen; in den Regeln liegen sie einfach im Feld
- **Regelvarianten für Koi-Koi** (`js/koikoi-rules.js`): Was eine Runde wert ist, rechnet nur `worth()` in `js/koikoi-engine.js`. Die KI zählt
  Kombinationen aus Tempogründen selbst (`points()` in `js/koikoi-ai.js`); eine neue Regel dort auch eintragen und beide mit
  zufälligen Karten vergleichen (`tests/regeln.test.mjs` tut es). Neue Schalter sind in den Vorgaben aus; fehlt einer in einer alten Partie, gilt er als aus.
  An ist dort nur, was Nintendo so spielt, seit Version 348 auch „Nur ein Koi-Koi je Runde“. Ändert sich eine Vorgabe, zieht `js/store.js` alle um, die sie eingestellt haben (`PRESETS`, `onlyOnce()`); sonst stünde bei ihnen „Eigene“.
  Zum Dienst muss sie vor dem Push: Er gibt für Partien gegen Unbekannte die Regeln vor, und wessen App sie nicht von ihm übernimmt (vor Version 292), den bittet er, sich zu aktualisieren
  Jede neue oder erweiterte Kombination führt zur Frage „Koi-Koi?“, auch wenn der Regen im selben Zug eine Schau verdirbt und die Punkte weniger werden; dafür gibt es `firm` neben `best`. Was sie verdirbt, sagt `spoils()`: `rain` ist `false`, `"poet"` (nur der Dichter im Regen) oder `true` (jede Karte der Weide, so hieß es bis Version 349, darum nicht umbenennen). Beim Austeilen kommt das Feld in den
  Stand, und nur mit ihm gilt die neue Regel: So lassen sich ältere Partien weiter nachspielen, ohne `V` in `js/record.js` zu erhöhen
- **Regelvarianten für Hachi-Hachi** (`js/hachihachi-rules.js`, die Werte in `js/hachihachi-values.js`): „Nintendo“ folgt genau der Spielanleitung auf nintendo.com. Was dort steht und was offen bleibt, sagt der Kopf von
  `js/hachihachi-values.js`; vor einer Änderung dort nachlesen, denn vieles, was sonst über Hachi-Hachi zu finden ist, ist „Klassisch“. Seit Version 392 zählen nach Nintendo die Kartenpunkte in jeder Runde (`cards`).
  Fehlt `cards` in den Regeln einer Partie, begann sie vorher: `former()` lässt sie laufen wie damals, auch beim Nachspielen und mit einer älteren App. Darum nie ergänzen, wo es fehlt; nur die eingestellten Regeln zieht `withCards()` in
  `js/store.js` um. Wer wem was zahlt, rechnet `finish()` in `js/hachihachi-engine.js`, und die KI noch einmal selbst (`settled()` in `js/hachihachi-ai.js`): immer beide ändern
- **Frühere Spiele** (Einstellungen, Fortschritt; `js/matches.js`): Jede zu Ende gespielte Partie wird aufgehoben, die letzten 200 und alle mit Stern, in
  einer eigenen Datenbank (IndexedDB, `js/archive.js`), nicht im Spielstand. Aufgezeichnet werden je Runde der Stand nach dem Austeilen und die
  Entscheidungen (`js/record.js`); den Rest rechnen die Regeln wieder aus. Darum gilt: Jede Entscheidung am Tisch meldet sich vorher mit `note()`, auch in einem
  neuen Spiel und in neuen Phasen, und die Regeln dürfen nur beim Austeilen und beim Geber würfeln. Ändert sich an ihnen etwas, das alte Züge anders ausgehen ließe, `V` in
  `js/record.js` hochzählen und beim Nachspielen unterscheiden. `kind` sagt, ob gegen die KI oder einen Menschen gespielt wurde; für einen Mehrspielermodus ist der
  Filter schon da, `recordOf()` schreibt bisher immer `"ai"`
- **Partie ansehen** (`js/replay.js`, Adresse `#partie/<id>`): blättern, vom Lehrmeister auswerten lassen (`assess()` in `js/teacher.js`; er weiß nur, was man selbst
  wusste; in der letzten Runde zählt, ob man die Partie gewinnt, sonst die Punkte der Runde), aus Fehlern lernen (ein guter Zug wird mit `take()` wirklich ausgespielt, ein schlechter kommt auf die Hand zurück) und ab jeder Stellung weiterspielen, ohne dass es zählt. Der Tisch ist derselbe (`scene` in `js/game-table.js`); wer dort etwas
  ändert, prüft auch diese Ansicht. Rechnet `judge()` anders, `EDITION` dort hochzählen, sonst bleiben alte Urteile stehen. Ein neues Spiel braucht dafür `ask()`, `call()`, `rules.decide` und, wenn man vorzeitig aufhören kann, `mayHalf` und `askHalf`
- **Karten bewegen:** `js/table.js` (Greifen, Werfen, Federn, Neigung), gemeinsam für Spieltisch, Startseite (`js/home-hand.js`)
  und Spielwiese. Wer hier etwas ändert, prüft alle drei. Karten fangen den Zeiger auch knapp neben ihrem Rand; ist dort eine
  andere Karte zu sehen, gilt die. Welche gemeint ist, sagt `spriteAt()`, nicht `e.target`
  Während jemand eine Karte hält, geht das Spiel weiter: Ein Bot, eine Taste oder die nächste Runde kann sie ihm wegnehmen. Darum fragt der Tisch bei jedem Bild und beim Loslassen
  neu, ob man sie noch halten darf (`canGrab`), und wer alles neu anordnet, ruft vorher `letGo()` auf. Wer die Hand ändert, geht immer von `s.hands` aus, nie nur von dem, was gerade zu sehen ist: Beim
  Austeilen liegen dort noch nicht alle Karten, und ein ungültiger Stand kostet die ganze Partie
- **Klicks, die nicht gemeint waren:** Wer eine Karte gespielt hat, öffnet mit einem Tipp auf eine andere eine halbe Sekunde lang nichts (`AGAIN` in `js/game-table.js`), sonst ginge nach einem Doppeltipp die Großansicht auf. Geht unter dem Zeiger eine Frage auf, deren falsche Antwort etwas kostet (Koi-Koi?, aufgeben, kaufen, verwerfen), zählt ein Klick darin erst, wenn man sie gesehen haben kann:
  `weighty` bei `openSheet()`, so lange trägt sie `data-unseen`; Rückfragen aus `setupConfirm()` machen es von selbst. Nach einem Tipp auf „Geschichte“ zählt eine halbe Sekunde lang keiner daneben (`TWICE` in `js/viewer.js`): Der Knopf rückt weg, und der zweite eines Doppeltipps drehte die Karte um oder schlösse die Ansicht. Überall sonst zählt jeder Klick sofort. Während ein Fenster ausblendet, lässt es sich noch anklicken: Knöpfe, nach denen etwas anderes aufgeht, prüfen darum mit `if (!await closeSheet(…)) return`, ob sie es waren, die es geschlossen haben
- **Passende Karten hervorheben** (Schalter unter Spiel, `hints` im Spielstand) gilt für alle Spiele. Ausgeschaltet darf auch sonst
  nichts verraten, was zusammenpasst: weder Kopfzeile noch freier Platz noch Tastaturfokus. Das regelt `js/game-table.js`
- **Galerie:** `js/viewer.js` geöffnet auf der Startseite („Kartensammlung“), mit vier Ansichten: Raster, Cover-Flow, Quiz (`js/quiz.js`), Spielwiese (`js/playground.js`;
  Reibung zwischen aufeinanderliegenden Karten in `js/carry.js`, nur dort). Am Handy und Tablet stehen die Knöpfe aller Ansichten in der
  roten Leiste, hoch wie quer, und das Raster verschwindet hinter ihr; am Computer gibt es keine Leiste, dort blendet es aus. Quer am Handy liegt im Cover-Flow links eine Tafel
  mit Beschreibung über den Karten; ihre Breite (`--plate-end` in `style.css`) hängt an der Kartengröße.
  Hoch am Handy und am Tablet hat das Schild nur drei Zeilen, ab 900 px Breite steht alles nebeneinander; `--label` ist seine Höhe, nach ihr richtet sich die Karte. Neue Texte dort dürfen bei 320 px nicht umbrechen.
  Auf dem Schild unter der Karte öffnet „Geschichte“ den Hintergrund zur Karte; das Schild wächst dafür um `--more`, die Karte wird
  kleiner. Welche Karte welchen Text hat, sagt `storyOf()` in `js/cards.js`, die Texte heißen `story.…`. Sie beschreiben das
  klassische Kartenbild (Hinweis `storyNote`) und stützen sich auf die Quellen unter „Über die App“, „Quellen & Lizenzen“, Abschnitt „Texte“. Über
  Hanafuda ist viel Falsches im Umlauf: Neues erst nachlesen, Strittiges (etwa „akayoroshi“) auch so nennen
  Werden die Karten im Streifen breiter oder schmaler, während er noch vom Wischen gleitet, hält der Browser an seinem alten Ziel in Pixeln fest und landet bei einer anderen Karte; `scrollLeft` allein hält iOS nicht an.
  Darum hört der Streifen so lange ganz auf zu scrollen (`coasting()` und `loosen()`, s. `toggleStory()`); was sonst noch ihre Breite ändert, muss es auch so machen
  Lädt iOS die installierte App neu, während die Quelle eines Kartenbilds offen ist, stellt `leftViewer()` die Ansicht danach
  wieder her (`hanafuda-ansicht` im localStorage, gilt eine Stunde und nur einmal; ein eigenes Deck beim Zusammenstellen nicht)
  Eigene Grafikebenen (`will-change`) haben im Streifen nur Karten, die gerade ein Bild tragen (`.big-card:empty` in `style.css`); bei allen 48 ruckelt das Blättern am Handy
  Links und rechts gehen die Karten überall bis an den Rand, nichts blendet aus. Nur in flachen Fenstern und quer am Handy tut es der Streifen links, unter der Tafel (`--under` in `style.css`)
  Das Raster bleibt in den anderen Ansichten unsichtbar und fertig angeordnet liegen (`visibility`): Baute es sich erst beim Zurückwischen auf, stockte die Karte beim Losfliegen.
  Ob dort etwas zu sehen ist, sagt `offsetParent` also nicht.
  Eine Handkarte (Startseite, Spieltisch) öffnet einen Streifen mit der ganzen Hand; `from` nennt je Karte ihren Platz am Tisch, und die zuletzt gezeigte fliegt
  dorthin zurück. Solange sie fliegt, scrollt der Streifen nicht (`loosen()`), sonst schnitte er sie ab
  Am Desktop füllt das Raster die Höhe: `--card` in `style.css` rechnet die Kartengröße so aus, dass alle zwölf Monate ohne Scrollen zu sehen sind
- **Eine Karte wird groß und fliegt zurück** (`js/flight.js`), überall gleich: von der Hand auf der Startseite und am Spieltisch (ihr Platz ist ein `CardSprite`) und aus dem Raster (eine `.mini`). Hinaus fliegt sie mit `flyOut()`,
  zurück mit `flyHome()`: Federn, die den Schwung des Wischens mitnehmen, vorher ausgerechnet und als Animation abgespielt, damit nichts ruckelt, solange die Seite noch rechnet. Groß, im Raster und am Tisch wirft sie verschiedene Schatten,
  `shades()` lässt sie ineinander übergehen, sonst spränge der Schatten beim Landen. Ebenso das Bild: Groß ist es viel feiner, und am iPhone zeigt es verkleinert Streifen und gleißende
  Ränder; `likeness()` legt darum noch im Flug eine Kopie der kleinen Karte darüber. Was am Flug zu ändern ist, dort ändern, nie an einer der drei Stellen allein. In `js/viewer.js` steht nur, was drumherum geschieht: zurück in die Hand
  liegen Kopien der Nachbarkarten darüber (`cover()`), im Raster fliegt eine Kopie, weil es den Streifen da schon nicht mehr gibt (`flyInto()`)
- **Gewonnene Karten ansehen** (`openPiles()` in `js/viewer.js`): Am Spieltisch zeigt die Maus oder der erste Tipp auf einen Stoß gewonnener Karten das Schild mit ihrer Zahl, ein Klick oder der zweite Tipp öffnet das Raster der
  Großansicht mit allen gewonnenen Karten dieses Spielers, je Art ein Abschnitt. Unten (in flachen Fenstern oben) wechselt man zu den anderen Spielern, ein Tipp auf eine Karte führt in den Cover-Flow. Das Spiel geht dahinter weiter: `layout()` am Tisch ruft
  `refreshPiles()` auf, und was inzwischen dazukam, erscheint im Raster. Für jedes Spiel gleich, ein neues braucht dafür nichts
- **Deck wechseln in der Sammlung** (`js/deck-bar.js`): Leiste unten im Raster mit Pfeilen und einer Auswahl aller Decks, die man hat, nur beim Öffnen von der Startseite
  und nur mit mindestens zwei. Es ist dieselbe Einstellung `design` wie unter Design, gilt also auch am Tisch.
  Gewartet wird nur auf die kleinen Bilder, die großen lädt `loadDesign()` danach im Hintergrund; die beiden Decks daneben holt `prepare()` schon vorher. Die Karten im Raster dreht `redeck()` in `js/viewer.js` als
  Welle um; während der Drehung liegt die alte Vorderseite als `.away` auf der Rückseite, und Wellen dürfen sich überholen. Beim Vergleichen eines Motivs in allen Designs
  steht auf dem Schild statt der Veredelung „Damit spielen“. Dialogblätter mit der Klasse `from-below` fahren von unten herein
- **Eigenes Deck teilen** (`js/deck-share.js`, Knopf im Schild über einem vollständigen Deck): als Bild oder als Link `#deck/<name>/<designs>/<48 Zeichen>`, in dem das ganze Deck steckt; der Server erfährt davon nichts. Solche Links liegen in fremden
  Nachrichten und sollen immer gelten: ids der Designs, ihre Reihenfolge im Link und die von `DECK` nie ändern; fällt ein Design weg, gilt für sie, was in `GONE` in `js/store.js` steht. Unter dem Bild steht, von wem die Karten sind (`by` in `DESIGNS`)
- **Neigen mit dem Gerät** (Schalter unter Design, `sway` im Spielstand, seit Version 290 anfangs an; ältere Spielstände behalten, was sie haben): `js/sway.js` liest den Bewegungssensor, nur für die Großansicht in
  `js/viewer.js`; der Spieltisch bleibt davon unberührt. iOS fragt um Erlaubnis und nur nach einem Tipp, und zwar erst eine halbe Sekunde danach, sonst
  zoomt es beim Doppeltippen die Seite; wer ablehnt, bei dem schaltet sich der Schalter aus, und die App fragt nicht wieder. Ist die Großansicht trotzdem gezoomt, setzt `unzoom()` in `js/viewer.js` sie zurück; den Schalter gibt es nur an Geräten mit
  Touchscreen, ohne „Bewegung reduzieren“ und über HTTPS (oder `localhost`), im Heimnetz über `http://` also nicht
- **Aussehen:** `js/designs.js` (Kartendesigns, eigene Decks, Kartenhüllen, Hintergründe, Zubehör, Profilbilder, App-Icons, Münzpreise, Veredelung),
  `js/trays.js` und `js/accessory.js` (Zubehör; tippt man es an, geschieht etwas: Man trinkt den Matcha aus, isst das Ramen, malt dem Daruma ein Auge), `js/motion.js`, `js/lights.js`.
  Knöpfe und Tafeln sehen aus wie gestempelt, die Abdrücke liegen in `stamps/`, der Schriftzug der Startseite in `lettering/`
- **Eigenes Profilbild** (`AVATARS` in `js/designs.js`, im Spielstand `avatar`): Ausschnitt aus `vendor/cards-mantia/` wie bei den Gegnern, aber nie
  dasselbe Motiv wie bei einem von ihnen. `ownPortrait()` in `js/portrait.js` liefert es oder null; wo ein Gegner am Tisch sein Bild zeigt, steht
  auch das eigene. Neues: Eintrag dort, Name in allen Sprachen
- **Hintergründe** sollen aussehen wie von Hand gemacht: `js/prints.js` druckt sie im Browser mit Holzstock, Schablone, Pinsel,
  Nadel und Blattmetall, als Worker ohne `import`, genau in Bildschirmgröße und in zwei Fassungen, für Tag und Nacht.
  `js/backdrop.js` gibt die Aufträge, zeigt das Bild und speichert die letzten zwölf im Cache `hanafuda-bilder`, den `sw.js` bei
  Updates stehen lässt. Bis das Bild fertig ist, steht dort die Vorschau aus `backgrounds/klein/`; schlägt das Zeichnen fehl,
  bleibt sie. Hintergründe bewegen sich nur auf der Startseite und nur ganz leicht (s. unten); im Steingarten kann man selbst Linien rechen (`js/garden.js`). Fast die ganze Zeit fürs Zeichnen vergeht in
  `ink()`: Dort zählt jede Rechnung, und neue Felder müssen immer dieselbe Art haben, sonst übersetzt der Browser die Funktion ständig neu, und alles dauert doppelt so lang. Ändert sich
  etwas an der Zeichnung: `EDITION` in `js/backdrop.js` erhöhen, sonst sehen alle weiter ihr gespeichertes Bild, und die
  Vorschauen mit `tools/vorschauen/` neu zeichnen. Jedes Bild muss quer wie hoch stimmen; am Handy beginnt es bei `--y` unter der
  roten Leiste, und alle Kartenplätze sollen auf Matte und Tatami liegen
- **Bewegung hinter der Startseite** (`js/breeze.js`, nach und nach geladen; `WAYS` sagt, bei welchen Hintergründen): eine Ebene über dem stehenden Bild, die mit ihm anfangs Punkt für Punkt übereinstimmt. Am Spieltisch, unter
  Sammlung und Gegnerwahl und mit „Bewegung reduzieren“ steht alles. „Mondnacht“ hat Wolken als einzelne Bilder (`js/clouds.js`; sie liegen neben dem Bild im Speicher, sonst entstünden sie bei jedem Start neu). Bei allen
  anderen verbiegt ein Shader das fertige Bild (`js/sheer.js`); wo sich was bewegt, steht als `S.moves` in der Szene in `js/prints.js`. Es soll so langsam und klein sein, dass man es kaum bemerkt. Was neben einer solchen
  Stelle liegt, wird ein wenig mitgezogen: Gleichmäßige Muster und Kreise (der Augustmond) verraten das sofort, dort lieber nichts bewegen. Neues quer und hoch ansehen, die Differenz zum stehenden Bild hilft
- **Zwölf Monate** (`monate`): Die Motive stehen wie die Zahlen einer Uhr am Rand, jedes mit den Wurzeln nach außen; hochkant liegen 1, 5, 7 und 11 in den Ecken, quer
  2, 4, 8 und 10. Die Umrisse der Figuren stehen in `backgrounds/monate.json`, gemacht von `tools/monate/` aus den klassischen Karten (CC BY-SA 4.0).
  Gedruckt werden sie mit `clean`: Farbe und Linien in einem Druck, ohne raue Kante; getrennt gedruckt verrutschen sie, und am Rand bleiben helle Reste stehen
- **Jahreslauf** (`jahreslauf`; `monthly` in `BACKGROUNDS`): ein Hintergrund aus zwölf Bildern, gezeigt wird das des laufenden Monats. Im Spielstand steht nur `jahreslauf`; welches Bild
  dran ist, sagt `pictureOf()` in `js/designs.js`, vor dem ersten Zeichnen auch das Skript in `index.html`. Gezeichnet wird er in `CALENDAR` in `js/prints.js`, mit den Figuren der „Zwölf Monate“.
  Pflanzen und Tiere sind nur ein kleiner Akzent in den Ecken (`SMALL`), alles andere bleibt ruhige Fläche; größer lenken sie vom Spiel ab
  Zum Ansehen anderer Monate die Uhr des Geräts oder in Playwright `page.clock` verstellen
- **Große Welle** (`hokusai`): Die Druckplatten stehen je Farbe als Pfad in `backgrounds/hokusai.json`, gezogen von `tools/hokusai/` aus einem Scan des Originals (CC0). Himmel und Wolken
  kommen aus `js/prints.js`: Hoch steht die Welle unten und der Himmel wächst nach oben, sehr quer fällt unten etwas weg, nie die Krone der Welle
- **Neonwand** (`neonwand`): Die Röhren sind die Figuren des Kartendesigns „Neon“ (`backgrounds/neonwand.json`, gemacht von `tools/neonwand/`). Licht und Schatten auf den Kacheln
  werden aus ihnen gerechnet, eine neue Figur beleuchtet die Wand also von selbst. Bilder mit eigener Datei stehen in `DRAWN` in `js/prints.js`
- **Eingezeichnete Plätze** (Duellmatte; `zones: true` in `BACKGROUNDS`): Das Bild zeigt nur das Motiv, die Plätze für Feld, Stapel und die vier Stöße
  jedes Spielers legt `js/zones.js` am Tisch darüber, genau dort, wo die Aufteilung des Spiels sie hat. Dann hat auch ein leerer Stoß seinen Platz (`zoned` in
  `pileZones()` in `js/layout.js`). Ein neues Spiel braucht dafür `zones()` in seiner `-layout.js`. Fürs Bild im Shop liegt `backgrounds/plaetze.svg` darüber
- **Veredelte Karten** (vier, von Perlglanz bis Goldlack; ab wann, sagt `FINISHES` in `js/designs.js`, die Zahlen dort nie erhöhen): `js/foil.js` malt sie mit WebGL auf
  eine Leinwand über dem Kartenbild, `js/foil-glsl.js` ist ihr Aussehen. Sie kennen nur die Farbe an der Stelle, Goldstaub (`BARE`) nicht einmal die, und müssen nicht wissen, was Motiv und was Hintergrund ist. So
  passen sie ohne eigene Angaben auf jedes Design; neue Veredelungen sollten es auch so halten. Ein neues Kartendesign trotzdem in allen ansehen. Wer wartet, bis Karten fertig sind, nimmt `painted()`, wer
  sie kopiert, `copyFoils()`. Eine neue: Shader, `FINISHES`, `finish.<id>`, `refined.<id>`, `stat.finish` und ein Erfolg `<id>` in allen Sprachen, die Zahl in den drei README. Fällt eine weg, sagt `OLD_FINISHES` in `js/store.js`,
  welche dafür gilt; so war es in Version 320 mit Goldrand, Milchstraße (`holo`) und Kintsugi, in Version 396 mit „Jahreszeit“, bei der Blüten und Laub fielen
  Jede besteht aus zwei Teilen: `pattern()`, wo Flocken, Splitter und Falten liegen, und `design()`, das Licht darauf. Das Muster ändert sich nie und ist die meiste Arbeit, darum rechnet `patternOf()` in `js/foil.js` es für die große Karte nur einmal und legt
  es in acht Bytes je Bildpunkt ab (`A`, `B`); Goldstaub kostet so ein Achtel. Was von Neigung, Zeit oder Kartenbild abhängt, gehört nach `design()`, alles andere nach `pattern()`. `test_zwei_wege` prüft, dass man keinen Unterschied sieht
  Große Kartenbilder entpackt dafür ein Worker (`js/unpack.js`), sonst hängt das Blättern bei jeder Karte; SVG und ältere Geräte gehen den Weg über eine Leinwand (`prepare()` in `js/foil.js`), und beides muss gleich aussehen
  Safari übersetzt Shader für Apples Geräte auf eigene Weise und lehnt manches ab, was hier läuft: einen neuen oder geänderten am iPhone ansehen, bevor er online geht. Geht einer nicht, steht der Grund im Protokoll („Shader geht nicht“)
  Ändert sich nur die Veredelung einer Karte, wechselt sie, wo sie liegt (`refinish()` in `js/table.js`); neu ausgeteilt wird die Hand der Startseite nur bei einem anderen Design (`redrawCards()` in `js/app.js`)
- **Licht im Kirchenfenster** (Kartendesign „Buntglas“; `light: "glass"` in `DESIGNS`): In der Großansicht wandert die Sonne hinter den Scheiben, mit Laub davor, auch
  unter jeder Veredelung (`window()` in `js/foil-glsl.js`). Farbige Strahlen im Raum gab es bis Version 396; sie fielen weg, damit es flüssig läuft. Der Effekt bleibt bewusst sanft, etwa 0,8- bis 1,2-mal so hell wie das Bild: Stärker wurden manche Farben grell, andere düster. Was Blei ist, erkennt sie daran, dass es dunkel ist: Neue Scheiben brauchen darum mindestens eine helle Grundfarbe
- **Raum hinter der Karte** (Kartendesigns „Bühne“, „Goldwolken“ und „Laterne“; `room` in `DESIGNS`): Nur in der Großansicht ist die Karte ein Fenster in einen Guckkasten nach Art der japanischen Tatebanko, in den man beim Neigen
  hineinsieht, auch unter jeder Veredelung. Überall sonst liegt dort das fertige Bild, das kostet am Tisch nichts. `js/room.js` lädt die Bögen einer Karte (`vendor/cards-<id>/raum/`, je Karte eine Datei, dazu eine je Monat und eine
  fürs Deck mit dem, was mehrere brauchen) und kommt erst, wenn eine solche Karte groß zu sehen ist; `js/room-glsl.js` verfolgt je Bildpunkt einen Blickstrahl und ist das Aussehen von Papier und Licht. Schatten rechnet sie nur
  einmal beim Öffnen. Mit „Bewegung reduzieren“ bewegt sich nichts von selbst. Schafft ein Gerät ihn nicht, etwa ohne Grafikkarte, bleibt es beim Bild (`flatten()` in `js/foil.js`); zum Ansehen in Playwright darum die Grafikkarte
  einschalten (`--use-angle=gl-egl --ignore-gpu-blocklist --enable-gpu`). Bei „Laterne“ steht das Licht selbst im Kasten (Art 3 in `js/room-glsl.js`): Sonne, Mond, Blitz oder ein Schein, und alles
  spiegelt sich im Wasser, dort ohne Schnittkanten (man sieht sie nicht, sie kosteten aber ein Viertel).
  Die Karte wird in kleinen Feldern gemalt, und jedes weiß vorher, welche Bögen dort zu sehen sein können (`TILED` in `js/room-glsl.js`); beim Öffnen merkt sich dazu jeder Bogen, wo er leer ist. Was über sein Bild hinausreicht wie der Schein der Lampe, muss in `there()`
  stehen, sonst fehlt es in manchen Feldern (`test_felder` vergleicht). Ein neues Deck dieser Art gehört auch in `ROOMS` in `sw.js`, sonst fehlt der Raum offline
- **Was aus der Karte heraustritt** (Kartendesigns „Nebuta“, „Blech“, „Kanzashi“ und „Wolle“; `leap` in `DESIGNS`): das Gegenstück zum Raum dahinter. In der Großansicht stehen echte Körper vor der Karte, auch über
  den Rand hinaus, und beim Neigen sieht man um sie herum. Sie stehen starr: Bis Version 400 federten und schwangen sie, das wirkte wie Gummi, und Stephan wollte es nicht mehr. `js/leap.js` malt sie und kommt erst, wenn eine solche Karte groß zu sehen ist; `js/leap-glsl.js` ist das Aussehen der Stoffe, `js/leap-draw.js` das Werkzeug zum Zeichnen, `js/leap-<id>.js` das Deck. Es gibt
  dafür keine Dateien außer den fertigen Bildern: Jede Karte wird beim Öffnen gezeichnet, in 50 bis 250 ms am Computer. Die Leinwand ist dort um `PAD` (`js/foil-glsl.js`, `.leaps` in `style.css`) größer als die Karte; was weiter
  hinaussteht, wird hart abgeschnitten, darum neue Karten immer nach allen Seiten geneigt ansehen. Was aus dem Bild herauswächst (Äste, Halme), beginnt mit `grown()` hinter dem Rahmen, sonst endet es abgeschnitten in der Luft.
  Für `js/foil.js` ist es ein Raum wie jeder andere, Veredelungen, `flatten()` und „Bewegung reduzieren“ gelten also auch hier. Damit am iPhone nichts flimmert: keine Muster und Striche, die in der Großansicht feiner als ein Punkt
  werden, Schatten ohne Zufall, und auf feinen Displays glättet `mild()` in `js/leap.js` das fertige Bild ein wenig. Ob es ruhig genug ist, misst `tools/leap/flimmern.py`; bei „Kanzashi“ sprangen die hellen Ränder
  der vielen kleinen Blätter neben den dunklen Fugen. Eine Karte soll je Bild mit höchstens einer halben Million Dreiecke auskommen, samt denen für die Schatten (`test_fluessig` zählt nach), darum sind kleine Blätter dort gröber (`PLUME`, `TINY`).
  Gebaut wird eine Karte in kleinen Stücken, damit die Seite dabei nie stillsteht: Nach jedem `yield` darf der Browser Luft holen, und was länger als etwa 10 ms dauert, bekommt mit `yield []` eine Pause. Figuren bläst `yield* b.bulge()` in
  einem Worker auf (`js/bulge.js`); auf der Seite selbst nie `getImageData` verwenden, das wartet auf die Grafikkarte, am Handy bis zu einer Sekunde
  Flüssig muss es am Handy laufen, das geht vor: Weiche Schatten werden nur an den Ecken der Dreiecke gerechnet (`LAMP` in `js/leap-glsl.js`), nur scharfe für jeden Bildpunkt. Eine gewölbte Fläche braucht darum alle 0,07 Kartenbreiten eine Ecke, sonst sitzt ihr
  Schatten falsch; große ebene bekommen von selbst ein kleines Bild davon (`chart()` in `js/leap.js`), wenn ihre `uv` gerade darüberlaufen. Für den Schattenwurf genügt eine gröbere Form (`few`), nur nicht bei hohlen Blättern. Undurchsichtiges malt `order()` zuerst und von vorn nach
  hinten, und hält man die Karte ruhig, wird gar nicht gemalt. `move()` der Teile bekommt darum immer `time` und `swing` 0 und stellt sie nur beim Öffnen hin, wie weit, sagt `OUT` in `js/leap.js`. Bei „Blech“ sitzt alles auf Schraubenfedern (`coil()`), und das Blech schimmert nur
  weich: Spiegelnde Fenster stören. Vollmond gibt es bei „Nebuta“ nur im August und beim Kuckuck, die Sonne nur beim Kranich, damit man die Monate auch klein erkennt. Bei „Kanzashi“ ist alles gefaltete Seide: Jedes Blatt und jede Feder ist ein Stück aus `petal()`, Tiere bekommen ihr Kleid von `coat()`
  Blüten, die sich dort überschneiden, brauchen Abstand nach vorn, sonst stechen sie durcheinander: `apart()` sorgt dafür, was in der Liste später steht, liegt weiter vorn; wer Blüten einzeln setzt, gibt selbst rund 0,07 an. Kippen sollen sie nur wenig (`tilt` in `nod()`)
  „Wolle“ besteht nur aus Garn, Filz und Knopfaugen: Leiber strickt `knit()` aus einzelnen Maschen (`blob()` für alles Pralle, `vessel()` für Gefäße), Blüten und Blätter sind gehäkelt (`petal()`, `leaf()`), Bäume und Wolken Pompons, der Gedichtstreifen ist ein Schal (`scarf()`).
  Hängt etwas Gestricktes herab (`flow()`), biegt sich der dunkle Stoff unter den Maschen Ecke für Ecke mit.
  Was sonst glatt wäre, bekommt Filz (`soft()`). Maschen nie schmaler als 26, Fäden nie dünner als 7, dann flimmert auch nichts. Wie weit eine Gruppe heraustritt, rechnet `out()`; ein ganzes Tier macht `grow()` größer. Muster auf Schals ohne Kreuz auf Rot, das liest man als Flagge
- **Flüssig geht vor fein** (`govern()` in `js/foil.js`): Kommt die Grafikkarte bei der großen Karte nicht mit, malt sie nach etwa zehn Bildern gröber, gleich so viel, wie fehlt, und je Art für sich (`grades`: Veredelungen, Räume,
  was heraustritt). Unter `PLAIN` bekommen auch die Körper nur ein Viertel der Dreiecke (`few`); reicht das Gröbste nicht, bleibt es beim fertigen Bild. Wie schnell das Display ist, misst sie, bevor sich ein Raum öffnet: Im Stromsparmodus
  zeigt es nur 30 Bilder je Sekunde, das ist kein Grund, gröber zu malen. Im Protokoll steht dann „Großansicht gröber“. Liegt eine veredelte Karte ruhig, genügt jedes zweite Bild (`resting()`)
- **Funkelnde Goldfäden** (Kartendesign „Stickerei“; `light: "thread"` in `DESIGNS`): Wo Goldfaden liegt, ist das Bild um einen Hauch durchsichtig (`SPUR` in `stickerei.py`), sonst sähe
  die App ihn nicht von gelber Seide unterschieden. `threads()` in `js/foil-glsl.js` lässt genau diese Stellen aufblitzen, in der Großansicht immer, am Tisch reihum bei wenigen Karten
- **Abgenutzte Karten** (Schalter unter Design): `fray()` in `js/designs.js` gibt jeder Karte einen Umriss und ein halb durchsichtiges Bild mit
  Abrieb, Schmutz, Kratzern und Knicken aus `backgrounds/abgenutzt/`, gerechnet von `tools/abgenutzt/`; aufgelegt werden sie in `style.css` unter `[data-worn]`. Vorbild sind
  echte Karten: gerade Kanten, weicher, feinkörniger Abrieb, keine Flecken mit scharfem Rand. Zwölf Fassungen, jede vierfach gespiegelt, ergeben 48: für jede Karte eine eigene. Die Maske liegt auf `.face`: Was außerhalb der
  Karte zu sehen sein soll, gehört nicht dort hinein. Am Tisch ist der Rand der Rückseite zufällig und wechselt, solange die Karte offen
  liegt, sonst erkennt man verdeckte Karten daran. Nur in der Sammlung hat sie immer dieselben Spuren wie ihre Vorderseite (`frayLike()`)
- **Kartenhüllen** (`SLEEVES` in `js/designs.js`): hinten ein Bild aus `backgrounds/huellen/`, gezeichnet von `tools/huellen/`, vorn nur
  ein feiner Rand. Wer `renderFace(card)` und `renderBack()` ohne Design aufruft, bekommt die Karte in der gewählten Hülle, mit
  Design ohne (Vergleich, eigenes Deck zusammenstellen). Die Hülle liegt als `.sleeve` um die Karte und steht um `--over` über sie
  hinaus. Zu jedem App-Icon gibt es eine. Neue: `SLEEVES`, `huellen.py`, Liste in `sw.js`, Name in allen Sprachen
- **Ton:** `js/sound.js`, `js/music.js` (Musik wird im Browser erzeugt; die Töne dafür rechnet `js/koto.js` als Worker, ohne `import`).
  Ein Stück fürs Menü, eins für die Gegnerwahl, drei fürs Spiel, von denen jede Partie eins bekommt (`PIECES` in `js/music.js`); wo man ist, sagt `musicFor()`.
  Fährt die Maus auf der Startseite über einen Knopf, klingt `ueber.wav`; `tools/klaenge/ueberfahren.py` macht ihn und kennt noch fünf andere Fassungen
- **Spielstand:** `js/store.js`, ein JSON-Objekt `hanafuda` im localStorage; dazu `js/stats.js`, `js/achievements.js`,
  `js/notice.js` (Einblendung, sobald ein Erfolg geschafft ist). `js/backup.js` exportiert und importiert ihn samt den früheren Spielen als verschlüsselte
  Datei; der Import geht durch dieselbe Prüfung wie das Laden (`read()`), alte Sicherungen bleiben so lesbar. `SECRET` und `HEAD`
  dort nie ändern. Ändert sich das Format so, dass eine ältere App damit nicht zurechtkäme, `REV` in `js/store.js` erhöhen
- **Konto** (Einstellungen, Seite `konto`; freiwillig, nur Benutzername und Passwort, nie eine E-Mail-Adresse): gleicht Spielstand und frühere Spiele zwischen Geräten
  ab. `js/account.js` (wann und wie), `js/merge.js` (zwei Stände zusammenführen), `js/account-page.js` (Anzeige), `server/konten/konten.mjs` (Gegenstelle). Gespielt wird immer
  mit dem Stand am Gerät, offline wie online. **Neues Feld im Spielstand:** Zählt oder sammelt es, in `js/merge.js` eintragen, sonst gewinnt bei gleichzeitigen Änderungen
  ein Gerät; soll es jedes Gerät für sich haben, in `OWN` in `js/store.js`. Haben zwei Geräte offline dasselbe gekauft, gibt `merge()` den Preis einmal
  zurück; haben beide dieselbe Sicherung eingelesen (`restored` im Spielstand), rechnet es ab ihr (`origin` in `js/account.js`). Kommt ein Stand von anderswo, meldet `store.js` das Ereignis `elsewhere`. Münzen rechnet das Gerät
  aus, Schummeln ist also möglich. Der Server traut dem Spielstand darum nicht: Was gegen Menschen zählt (Bilanz, Spielstärke), steht nur bei ihm
- **Gegen Menschen** (Gegner „Mensch“, nur mit Konto): `server/konten/partien.mjs` bringt Spieler zusammen, zwei für Koi-Koi, drei für Hachi-Hachi (nach kurzem Warten auch zwei und eine
  Figur), führt die Regeln aus und verrät niemandem Karten, die er nicht sehen darf. Wer ungefähr gleich stark ist, rechnet `server/konten/glicko.mjs`; diese Zahl bekommt niemand zu sehen.
  `js/duel.js` hält die Verbindung, `js/hidden.js` legt für jede unbekannte Karte irgendeine andere hin und tauscht sie unbemerkt, sobald man sie erfährt; am Tisch (`js/game-table.js`) heißt
  das `link`. Was der Server über ein Spiel wissen muss, steht in `server/konten/spiele.mjs`; ein neues Spiel braucht dort einen Eintrag und in `ENGINES` in `js/duel.js`. `js/duel-dialogs.js`: suchen (samt der Zahl der anderen, die gerade suchen; wer einander meidet, zählt füreinander nicht), verlassen, zurückkommen · `js/attention.js`: ruft zurück, wenn das Fenster verdeckt ist (Titel, auf Wunsch eine Benachrichtigung) · `js/emotes.js`: fertige Sprüche, bewusst kein freier Text · `js/watch.js`: zuschauen, immer eine Runde
  hinterher; zurück geht es wieder zur Gegnerwahl (`watched` in `js/app.js`) · `js/game-duel.js`: was dabei am Tisch anders ist. Wer weg ist, für den spielt ein Bot; die Regeln dazu stehen oben in `partien.mjs`. Der Server benutzt die Regeln und
  Bots aus `js/` (`capture`, `deck`, `*-engine`, `*-ai`, `ai`, `opponents`): **Ändern sich diese Dateien, muss auch der Dienst neu auf den Server**, und in ihnen darf nichts stehen, was es nur
  im Browser gibt. Wen man nicht mehr treffen will (`avoid`, am Ende der Partie und in der Statistik), steht nur beim Server; der andere erfährt es nie, auch nicht über Umwege wie „jemand ist schon da“. Ändert sich, was hin und her geht, `V` in `partien.mjs` und `js/duel.js` erhöhen: Ältere Apps werden dann gebeten, sich zu aktualisieren
- **Mit Freunden** (`js/friends.js`, `server/konten/einladungen.mjs`): Wer ein Konto hat, lädt per Link oder Code ein, mit den Regeln und Runden, die er eingestellt hat. Die anderen brauchen keines: Als Gast erkennt sie der
  Server an einem Cookie (`GUEST` in `konten.mjs`), ihre id beginnt mit `~`, und außer in der Partie selbst steht nichts von ihnen in der Datenbank. Die Adresse `#freund/<code>` ist für alle dieselbe und übersteht ein Neuladen. Solche Partien (`friends`)
  ändern keine Spielstärke, niemand kann zuschauen, die Bedenkzeit ist länger, und ein Sieg bringt nicht mehr Münzen als gegen „Leicht“: Sonst sammelte man sie mit einem zweiten Fenster. Eine neue Regelvariante gilt dort von selbst, solange sie in
  `presets` und `switches` oder `choices` steht, und in `rulesIn` in `spiele.mjs`, wenn sie mehr als an und aus kennt. Ältere Apps rechneten damit aber anders als der Server, und ihr Tisch stimmte nicht mehr: Für jede neue Regel und jeden
  neuen Wert `RULES` in `js/duel.js` erhöhen und in `needed()` in `spiele.mjs` eintragen, dann erfahren sie von diesen Partien nichts. Gilt sie auch gegen Unbekannte (`usual` dort), müssen sie sich zum Suchen erst aktualisieren und können bei solchen Partien nicht zuschauen. Apps vor Version 292 kennen fremde Regeln nicht, ihnen verschweigt der Server diese Partien
- **Revanche** nach jeder Partie gegen Menschen (`renew()` und `again()` in `partien.mjs`, `renderAgain()` in `js/app.js`): Der Kanal bleibt dafür nach dem Ende noch bis zu fünf Minuten offen. Wer den anderen meidet, wird nicht gefragt, und der merkt davon nichts
- **Wie viele online sind** (`js/online.js`, oben links auf der Startseite): Jedes sichtbare Fenster meldet sich mit einer Zufallszahl beim Dienst für die Konten, nichts davon wird
  gespeichert. Aufgeklappt zeigt es, wie viele ein Konto haben und wie viele Gäste sind, nie wer. So bleiben, sonst stimmt die Datenschutzerklärung nicht. Wer eine Version vor 244 offen hat, zählt nicht mit
- **Besucherstatistik** (Einstellungen, Seite `besucher`; `js/visitors.js`, gezählt in `server/konten/besucher.mjs`): sieht nur das Konto „Admin“, das prüft der Server. Sie kommt ohne Cookie-Banner aus, aber nur, solange die App dafür am Gerät nichts
  speichert und nichts ausliest (auch keine Bildschirmgröße, kein `document.referrer`), kein fremder Dienst beteiligt ist und in der Datenbank nur Summen je Tag stehen, jede für sich. Die Gründe stehen im Kopf von `besucher.mjs`; wer dort mehr zählt, passt vorher die
  Datenschutzerklärung an. Quellen sind die Meldungen für „wie viele online“ und, für geladene Seiten und Links von anderswo, eine Zeile je Seite von Caddy (`Caddyfile`, ohne IP-Adresse). Die Länder kommen aus einer Liste von DB-IP, die `hanafuda-laender.timer` jeden Monat
  holt (`laender.mjs`). KIs und Suchmaschinen, die ihren Namen nennen, zählen getrennt von den Besuchern (`ROBOTS` in `besucher.mjs`; kommt ein neuer Name dazu, vorher beim Anbieter nachlesen).
  Sie sagen Caddy nicht, dass sie eine Seite laden, darum entscheidet dort auch der Pfad: Ein neuer Ordner mit Seiten gehört auch ins `Caddyfile`. Browser ohne Fenster (Playwright) zählen als Programm und damit nicht; wer das prüfen will, gibt ihnen eine gewöhnliche Kennung wie `tests/test_besucher.py`
- **Shop:** `js/shop.js`, Dialog `shopDialog`: alles, was man noch kaufen kann; was man hat, verschwindet dort. Geöffnet auf der Startseite oder unter Einstellungen,
  Design, damit er auch mitten im Spiel erreichbar ist. Unter Design selbst stehen die
  echten Einstellungen (Erscheinungsbild, abgenutzte Karten) und je Abschnitt eine Reihe mit allem, was man schon hat, dazu die eigenen Decks (`renderOwned()`). Ein neuer
  Abschnitt im Shop braucht darum auch dort ein `data-owned` in `index.html`
  Beim Öffnen zeichnet er nur, was zu sehen ist, den Rest holt `drawRest()` danach in Ruhe nach. In die Kacheln gehören kleine fertige Bilder, keine großen SVG: Die einzulesen, ließ ihn auf schwachen Geräten beim Scrollen stocken
- **Einstellungen und Regeln zum Lesen:** `js/settings.js`, `js/sheet.js` (Dialogblätter), `js/rules.js`
- **Regeln zum Ausdrucken:** `regeln/<spiel>-<sprache>.pdf`, je eine Seite A4, macht `tools/regelblatt/regelblatt.py` aus den Regeltexten der App. Dazu `uebersicht-<sprache>.pdf` aus `uebersicht.py`, ein Blatt quer
  für beide Seiten: vorn alle Karten so groß wie möglich, hinten alle Kombinationen beider Spiele; ihr Knopf steht in der Spielauswahl und in den Regeln jedes Spiels. Die Adressen der PDFs werden geteilt und stehen in den README, darum nie ändern. Ändern sich Regeltexte, Punktwerte oder Voreinstellungen, beide Skripte neu ausführen und die Blätter ansehen.
  Ein neues Spiel braucht auch ein Regelblatt, seine Punkte in der Übersicht und beide Knöpfe
- **Gefunden werden:** Die App ist eine einzige Adresse und braucht Skripte. Damit Suchmaschinen und KIs sie finden, gibt es in `de/`, `en/` und `ja/` fertige Seiten (Einstieg, Regeln, Karten,
  Glossar, Impressum), dazu `sitemap.xml` und `llms.txt`. Alles macht `node tools/seiten/seiten.mjs` aus den Texten der App: **nach jeder Änderung an Regeltexten, Glossar, Kartengeschichten,
  Impressum oder an dem, was die App kann (`tools/seiten/texte.mjs`), neu ausführen**, sonst scheitert `tests/projekt.test.mjs`, und nichts geht online. Ihre Adressen nie ändern und nie auf `/` enden lassen.
  Titel, Beschreibung und die Angaben für Suchmaschinen der App selbst stehen im Kopf von `index.html`, `seiten/tisch.jpg` ist das Bild für Vorschauen in Nachrichten
- **Tipp auf die Statusleiste** (`js/status-tap.js`, nur iOS): scrollt ein offenes Fenster nach oben. Dafür steht die Seite, solange eines offen ist, um ein Pixel gescrollt da
  (`data-resting`). Wer die Seite selbst scrollt, nimmt darum `toStart()`, sonst gilt es als Tipp. Ein Fenster mit eigener Klasse für seinen scrollenden Teil gehört in `LISTS`
- **Tastenkürzel** (`js/keys.js`, am Spieltisch `key()` in `js/game-table.js`): Ein neues kommt auch in die Übersicht, Seite `tasten` in `index.html`, in allen Sprachen.
  Eine Ziffer darf nie eine Frage am Tisch beantworten: Wer schon die nächste Karte wählen will, hätte sonst aufgehört
- **Glossar** (Über die App, Seite `glossar` in `index.html`): deutsch dort, übersetzt in `en.js` und `ja.js` (`g…`, `g…Text`). Auch hier gilt: erst nachlesen, dann schreiben
- **Zurück und Vorwärts** im Browser (`js/back.js`): Jedes modale Fenster und jede Ebene darin hat einen Eintrag im Verlauf. Fenster aus `openSheet()` und Seiten aus `setupPages()`
  melden sich von selbst; wer wie die Kartensammlung eigene Ebenen hat, ruft bei jedem Wechsel `opened(name, ebenen)` und beim Schließen `left(name)` auf. Zurück tut dasselbe wie
  Escape. Gehört ein Fenster zur Ansicht selbst (Ergebnis einer Partie), bekommt es `data-no-back`. Vor eigenem `history.pushState()` oder `replaceState()` auf `settled()` warten
- **Protokoll für die Fehlersuche** (`js/log.js`): die letzten Schritte der App, laufend im localStorage. Stürzt sie ab (iOS lädt sie dann ohne Fehlermeldung neu, man steht auf
  der Startseite), bietet sie beim nächsten Start an, es zu kopieren (`crashDialog`); jederzeit geht das unter Einstellungen, Über die App. Wo etwas Neues viel Speicher oder Zeit
  braucht, mit `note()` vermerken, nie etwas Persönliches. Schickt jemand ein Protokoll: Die Zeiten sind Sekunden seit dem Start, `hing` heißt, dass die Seite so lange stand, `schlief`, dass das Gerät gesperrt war.
  Ein „Absturz“ kann auch heißen, dass jemand die App im App-Umschalter weggewischt hat, denn das meldet iOS nicht: Steht im Lauf danach „Start: navigate“, war es eher das, bei „reload“ hat iOS sie neu geladen
- **`tools/`:** Skripte, die Kartendesigns, Kartenhüllen, die Shoji-Türen, die gerissene Papierkante der Gegnerwahl, die Profilbilder der Gegner, die Vorlagen für „Zwölf Monate“, „Große Welle“ und „Neonwand“ und die Vorschauen der Hintergründe erzeugen; der Aufruf steht jeweils oben in der Datei
  Gold (`tools/gold/gold.py`) ist Goldschmiedearbeit: Aus den Farben der klassischen Karten wird eine Höhenkarte, und das Licht darauf macht Gold, Email, Blattgold und Perlmutt. Das Papier bleibt durchsichtig, darunter schillert die Folie aus `style.css` (`.design-gold`)
  8-bit (`tools/pixel/pixel.py`) ist von Hand gesetzte Pixelkunst ohne Vorlage (Apache 2.0): 40 × 66 Pixel, feste Palette, die Figuren stehen als Text im Skript. Nie wieder eine Vorlage verkleinern, das gibt Matsch
  Poker hat sein Skript in `tools/poker/`, Tiefschwarz seines in `tools/dunkel/`.
  Klar, Scherenschnitt, Origami, Mon, Bauhaus und Neon zeichnet je ein Skript in `tools/kartendesigns/`. Jedes hat bewusst seine eigene Formensprache und eine echte Technik
  als Vorbild (Faltschnitt, Schablonenfärberei, Leuchtröhren …); eine gemeinsame Bibliothek von Formen gab es früher, damit sahen alle gleich aus.
  Origami besteht aus Papierlagen mit Knicken (`papier.py`): Licht, Schatten und die helle Rückseite an umgeschlagenen Ecken ergeben sich daraus von selbst
  Manga (`manga.py`) ist ganz eigen (Apache 2.0) und kennt nur Tusche und Papier: Grau ist immer Raster. Die vier Karten eines Monats erzählen in der Reihenfolge der Sammlung (`REIHE`) eine kleine Geschichte wie ein Yonkoma, mit Panels,
  Tempolinien, Sprechblasen und Lautmalerei. **Menschen kommen dort nicht vor**, das will Stephan so: Große Augen haben die Tiere und die Schleifen, den Dichter im November spielt ein Frosch. Die Schleifen unterscheiden sich durch Muster (rot gerastert,
  blau schwarz mit Glanz, mit Gedicht beschriftet). Werkzeug in `rasterfolie.py`, Gesichter in `manga_augen.py`, Pflanzen und Tiere in `manga_pflanzen.py` und `manga_tiere.py`. `python tools/kartendesigns/manga.py ORDNER 07` zeigt einen Monat groß und klein
  Stickerei, Buntglas, Porzellan, Tusche und Panorama haben keine Vorlage in den klassischen Karten, alles daran ist eigen (Apache 2.0). Die Formen der Pflanzen, Tiere und Schleifen stehen in `natur.py`, Hilfen fürs Rechnen in `werkstoff.py`;
  Damit sie sich trotzdem unterscheiden, wählt jedes Skript oben mit `stil()` seine eigenen Blütenformen (`STIL` in `natur.py`), und die Tiere stehen in verschiedenen Haltungen (`haltungen.py`, auch gespiegelt). So bleiben: Was ein Design schon hat,
  bekommt das nächste nicht noch einmal. `python tools/kartendesigns/haltungen.py ORDNER` und `natur.py ORDNER` zeigen alle Formen auf einem Bild
  das Bild jeder Karte und wie es gemacht ist (jeder Faden einzeln gezogen, jede Scheibe in Blei gefasst) stehen im Skript selbst. Zur Probe nur einzelne Karten oder Monate: `python tools/kartendesigns/stickerei.py ORDNER 01 05-tane`
  Porzellan kennt nur Kobaltblau, Eisenrot, Gold und das Weiß des Scherbens, alles andere ist verdünnt
  Tusche kommt mit wenigen Strichen aus Schwarz, Zinnober und etwas Indigo aus. Der Kranich dort ist nur eine Linie, durch ihn scheint die Sonne: So will es Stephan, nie wieder weiß ausmalen. Alle anderen
  Figuren sind genauso gemacht (`pinsel()` in `tusche.py`): freie, offene Züge, das Papier ist der Körper. Geschlossene Umrisse mit Grau darin sehen nach Comic aus, nicht nach Tusche.
  Die vier Karten eines Monats sind ein einziges breites Bild (`monat()`), meist hält es ein Ast, ein Ufer oder ein Zaun zusammen. Darin keine einzelnen Striche, die zu nichts gehören. Das Siegel jeder Karte darf nichts Wichtiges verdecken (`SIEGEL`)
  Panorama: Die vier Karten eines Monats ergeben in der Reihenfolge der Sammlung (`REIHE`) eine durchgehende Landschaft; Zufall darf darum nie vom Ausschnitt einer Karte abhängen. Alles ist Papier in vielen Lagen
  mit Schatten (`blatt()`, `lage()`), nie Umrisse oder bunte Verläufe, sonst sieht es nach Clipart aus. Ändert sich etwas, alle vier Karten des Monats nebeneinander ansehen
  Ein Strich, Plakat, Nebel und Rinpa sind ebenfalls eigen (Apache 2.0) und sehr reduziert; auch bei ihnen ergeben die vier Karten eines Monats ein Bild. Gemeinsam haben sie nur das Werkzeug zum Rechnen (`linien.py`), nie Formen: Jedes zeichnet seine
  Pflanzen und Tiere selbst, und jedes Tier hat in jedem der vier eine andere Haltung. So will es Stephan; auch neue Designs sollen vorhandene Figuren nicht wiederverwenden. `python tools/kartendesigns/strich.py ORDNER 03 11` zeigt Monate als Ganzes und klein wie am Tisch
  Ein Strich: eine Linie, überall gleich dick, die jeden Monat links und rechts auf derselben Höhe betritt und verlässt (`BO`); Farbe gibt es nur als Kreis und als Streifen, dazu je Monat ein eigenes Papier
  Plakat: je Monat eine einzige Pflanze, so groß, dass keine Karte sie ganz zeigt, flache Farben ohne Umriss, eigene Grundfarbe; Tiere aus Eiformen und Sicheln
  Nebel: Tiefe entsteht nur daraus, wie deckend und wie weich eine Form aufgetragen ist (`ebene()`), nach unten verschwindet alles im Papier. Keine Umrisse, viel Leere
  Rinpa: flache Farben auf Blattgold, im August auf Silber; in jedem Monat läuft ein Ding durch alle vier Karten (Ast, Bach, Hügel, Steg). Kein Umriss, kein Verlauf, kein Schatten, und das Gold bleibt glatt, ohne die Stöße der Goldblätter
  Buntstift (`buntstift.py`, Werkzeug `wachs.py`) ist wie von einem Kind mit Wachsmalstiften gemalt: dicke Umrisse, lockere Schraffur, lachende Gesichter. Jeder Strich wird einzeln gezogen und bleibt am Korn des Papiers hängen. Nur reine
  Farben aus der Schachtel, nichts mischen oder verlaufen lassen; was vorn liegt, bekommt vorher mit `frei()` leeres Papier. Die Zeichen auf Streifen und Schale kommen als Striche aus `schreiben.py`.
  Jeder Monat ist eine einzige Zeichnung über vier Karten (`monat()`), fast immer auf einer durchgehenden Wiese; Bäume, Wolken und Regenbogen dürfen über den Rand einer Karte reichen
  Aquarell (`aquarell.py`, Werkzeug `wasser.py`) zeigt auf weißem Papier je Karte ein großes Motiv. Die vier Karten eines Monats sind ein Bild (`monat()`): Ein Ast, ein Bach oder der Wind verbindet sie, und dahinter läuft ein einziger blasser, nasser Zug (`schleier()`).
  Wasserfarbe deckt nicht, darum wird von vorn nach hinten gemalt und Fertiges mit `krepp()` abgedeckt; wer die Abdeckung wieder abzieht, stellt her, was vorher galt, sonst ist sie im ganzen Monat weg. Streifen sind ein
  Zug mit dem Flachpinsel, ihr Ende bleibt fast geschlossen: Zu trocken sieht Rot nach herunterlaufendem Blut aus. Der Vorhang im März ist violett und weiß, mit Blau und Rot sah er aus wie die amerikanische Flagge
  Mosaik (`mosaik.py`, Werkzeug `legen.py`) legt die klassischen Karten Stein für Stein aus Glas und Blattgold nach, darum CC BY-SA. Was auf jeder Karte was ist (Laub, Holz, Gefieder, Wolke …), sagen `DUNKEL` und `MEINT` in `legen.py`, denn
  auf den Vorlagen ist vieles einfach dunkelgrau oder weiß. Jede Linie ist eine eigene Reihe von Steinen, und alle Reihen folgen dem Umriss, auch im Grund; ein Raster sähe nach 8-bit aus. Vor jeder ganzen Runde mit `Z=1` zur Probe rechnen
  Scherben (`scherben.py`, auch mit `legen.py`) sind dieselben Karten aus zerbrochenen Kacheln auf Gelb. Die dunkelblaue Kontur um jede Figur ist absichtlich so kräftig (`BREIT`, `SCHMAL`): So will es Stephan, damit man die Formen auch klein am Tisch
  erkennt. Nach jeder Änderung bei 46 und 62 Punkten Breite ansehen. Gelbes und Oranges verschwindet leicht im Grund, darum sind Blüten, Falter und Gänse dort weiß
  `figuren.py` schneidet die Figuren aus den klassischen Karten aus, `ausgabe.py` schreibt die Dateien. Eine Figur braucht all ihre Linien, auch Umriss, Haare und Fühler:
  nach jeder Änderung neben das Original halten. Aus ihr entstehen Klar, Mon, Neon, Scherenschnitt und die Hintergründe „Zwölf Monate“, „Jahreslauf“ und „Neonwand“, alle dann neu erzeugen
  Ukiyo-e (`ukiyoe.py`, Werkzeug `drucke.py`) zeichnet nichts: Jede Karte ist ein Ausschnitt aus dem Scan eines gemeinfreien Farbholzschnitts, manche mit einer Figur aus einem
  zweiten. So bleibt es auch bei Änderungen: lieber ein anderes Blatt suchen als etwas dazumalen. Die Scans liegen nicht im Repo; welche es sind und wie man sie lädt, steht oben in der Datei.
  Die Museen sperren, wer viele Anfragen zugleich schickt: eins nach dem anderen laden
- **Tatebanko** (`tools/tatebanko/`) macht die Kartendesigns mit Raum, s. „Raum hinter der Karte“. Je Design ein Skript, das alle 48 Karten als Bögen Papier zeichnet (`@teil`) und in `karte(monat, art)` sagt, welche
  Bögen auf welcher Karte stehen; `bogen.py` ist das gemeinsame Werkzeug, `karten.py` baut: `python tools/tatebanko/karten.py ORDNER buehne 03 --schau` zeigt den März gerade und geneigt, ohne Monat und ohne `--schau` entsteht
  das fertige Deck. Nur so ein vollständiger Lauf darf nach `vendor/`: Ein Lauf mit einzelnen Monaten schreibt auch die gemeinsamen Dateien in `raum/` neu, und dann fehlt den anderen Karten etwas. Das Bild einer Karte malt derselbe
  Shader wie den Raum, darum gehen sie beim Öffnen ohne Sprung ineinander über. An Wänden endet jede Kulisse, und was hinter etwas weitergeht, muss weit genug gezeichnet sein, sonst sieht man beim Neigen sein Ende. Höchstens 24 Bögen je Karte.
  „Goldwolken“ hat keine Wände: Dort muss jeder Bogen größer sein als das, was darauf ist, sonst endet ein Flügel an einer geraden Kante (`test_nichts_abgeschnitten`)
- **Was heraustritt** (`tools/leap/karten.py`) malt die fertigen Bilder dieser Kartendesigns mit demselben Skript wie die App: `python tools/leap/karten.py nebuta 07 --schau BILD.png` zeigt den Juli gerade, geneigt und klein, ohne
  `--schau` landen die Bilder in `vendor/`. Nach jeder Änderung an `js/leap*.js` neu ausführen, sonst springt das Bild beim Öffnen; `tests/test_heraus.py` vergleicht einzelne Karten. Die Figuren zeichnet jedes Deck selbst, wie überall

## Server und Veröffentlichen

hanafuda.at liegt auf einem eigenen vServer (World4You, Debian 13), erreichbar als `ssh hanafuda` (Eintrag in `~/.ssh/config`). Alles dazu steht in `server/`, wie es geht, im
Kopf der Dateien. Am Server nichts von Hand ändern, sondern hier und dann `einrichten.sh` erneut ausführen; es darf beliebig oft laufen.

- `einrichten.sh`: Updates, Benutzer, Firewall, Caddy · `absperren.sh`: sperrt root und Passwörter, einmalig danach · `Caddyfile`: Webserver
- `veroeffentlichen.sh`: überträgt den letzten Commit, prüft vorher die Versionsnummern und die Prüfsummen der Bilder und nachher, ob sie online ist.
  **Jeder Push auf `main` geht damit von selbst online** (`.github/workflows/veroeffentlichen.yml`), Unfertiges gehört in einen anderen Branch. Änderungen in `server/`
  selbst kommen so nicht auf den Server, dafür `einrichten.sh` ausführen.
  Neue Dateien und Ordner im Hauptordner kommen mit; was nur zur Entwicklung gehört, dort in `WEG` eintragen
- `verkleinern.mjs`: Dabei verlieren Skripte, `style.css` und `index.html` ihre Kommentare und Einrückungen, und neben jede Textdatei kommt eine komprimierte `.br`. Im Repo bleibt alles
  lesbar, Kommentare kosten die Nutzer also nichts. Auch die Symbole kommen dabei in den Stil (`symbole.mjs`). Namen und Zeilennummern bleiben, eine Zeile aus dem Fehlerbericht eines Nutzers stimmt auch hier
- `schutz.mjs`: Schutz vor fremdem Code (Content Security Policy). Der Browser führt nur aus und lädt nur, was von hanafuda.at selbst kommt. Die Regel steht in jeder Seite und wird erst beim Verkleinern eingetragen, weil
  sie die Prüfsummen der Skripte in `index.html` enthält; im Repo sieht man sie nicht, `tools/lokal/` hat sie auch, der Python-Server nicht. Darum: keine `onclick=`, keine `style="…"` und kein `<style>` in Text, der mit
  `innerHTML` oder als SVG in die Seite kommt (`element.style` geht), nichts von anderen Servern. Was abgewiesen wird, gilt in allen Tests als Fehler
- `konten/`: Dienst für die Konten und die Partien gegen Menschen (`hanafuda-konten`, Node.js, Datenbank in `/var/lib/hanafuda-konten`, dort auch die täglichen Sicherungen von 14 Tagen; sie liegen nur auf
  diesem Server). Er läuft in `/usr/local/lib/hanafuda` mit einer eigenen Kopie von `js/`. Änderungen daran oder an den Regeln und Bots kommen nur mit `einrichten.sh` auf den
  Server, **und zwar vor dem Push**, wenn das Spiel sie braucht: `rsync -a --delete server js hanafuda: && ssh hanafuda sudo bash server/einrichten.sh`. Ein Neustart
  unterbricht keine Partie, sie stehen in der Datenbank. Ältere Fassungen der App
  bleiben auf manchen Geräten noch lange in Gebrauch: Der Dienst muss sie weiter verstehen. Bekommt die Datenbank ein neues Feld, reicht `CREATE TABLE IF NOT EXISTS` nicht
- `sudo hanafuda-konto` am Server: ein Konto umbenennen oder vom Spiel gegen Menschen sperren. Anstößige Namen fängt schon `konten/namen.mjs` ab
- `sudo hanafuda-tester Admin` am Server legt ein Konto an, bei dem im Shop alles freigeschaltet ist, oder gibt ihm ein neues Passwort. Nur das mit diesem Namen sieht auch die Besucherstatistik
- Caddy schickt für alles `Cache-Control: no-cache`, den Speicher verwaltet allein `sw.js`

## Impressum und Datenschutz

Seite `impressum` in `index.html`, erreichbar über Einstellungen, „Über die App“; dort steht „Impressum“ schon in der Zeile darunter (`aboutNote`). Weiter weg soll es nicht rücken, § 25 MedienG verlangt „ständig leicht und unmittelbar auffindbar“. Einen
Knopf auf der Startseite und einen eigenen Link unten in den Einstellungen will Stephan nicht. Speichert, überträgt oder protokolliert die App oder der Server
künftig mehr (freier Text, Statistik, fremde Anbieter), vorher den Text in allen drei Sprachen anpassen. `cards-minimal` und `cards-pop` und die knappe Offenlegung setzen
voraus, dass das Spiel kostenlos und ohne Werbung bleibt.

## Lizenz

Alles Eigene steht unter Apache 2.0 (`LICENSE`, Stephan Hübsch). Was von anderen stammt oder auf ihren Bildern beruht, ist davon ausgenommen und steht in
`NOTICE`. Kommt so etwas dazu, auch außerhalb von `vendor/`, dort und auf der Seite `quellen` in `index.html` eintragen. Kein Code unter GPL oder anderen
Lizenzen, die sich nicht mit Apache 2.0 vertragen. `cards-minimal` und `cards-pop` dürfen nur nicht kommerziell genutzt werden.

## Bei jeder Änderung

- **Version:** `VERSION` in `sw.js` und alle `?v=` in `index.html` auf dieselbe neue Zahl setzen, sonst kommt nichts bei den
  Nutzern an. Die Zahl steht auch am Ende der Commit-Nachricht („; version 121“).
  Wird schon vor dem Push am Handy getestet (Server im Heimnetz), nach jeder Runde von Änderungen erhöhen: Safari mischt sonst alte und
  neue Module, und fehlt einem davon ein Export, startet `js/app.js` oder schon `js/start.js` nicht; die Startseite steht da, aber kein Knopf tut etwas
- **Bilder:** Kommt eines dazu (in die Listen in `sw.js`), ändert es sich oder fällt es weg: `node tools/bilderliste/bilderliste.mjs`. Das schreibt `sw-pictures.js` mit den
  Prüfsummen neu; der Service Worker behält Bilder über Updates hinweg und lädt nur, was eine neue hat. Was nur manche Geräte brauchen (Schiebetüren, abgenutzte Karten),
  steht in `ON_DEMAND`, und `js/stock.js` fordert es an. Dort liest `readAhead()` auf der Startseite auch die Karten als SVG schon ein, sonst stockt es, wenn Sammlung oder Tisch aufgehen.
- **Neue Datei in `js/`:** in die Import Map in `index.html` und in `APP_FILES` in `sw.js` eintragen. Neue Klänge
  kommen in die Listen in `sw.js`, sonst fehlen sie offline.
- **Neues Symbol** (`vendor/lucide/`, `icons/own/`): eine Zeile `.i-<name>` in `style.css`, in `sw.js` nichts. Beim Veröffentlichen kommen alle in den Stil selbst (`server/symbole.mjs`); als einzelne Dateien
  holte sie der Browser erst, wenn sie zu sehen sind, und nach einem Kaltstart fehlten sie am iPhone eine halbe Sekunde lang. Aus demselben Grund lädt `holdStamps()` in `js/stock.js` die Abdrücke aus `stamps/` vorher:
  Ein neuer kommt auch in `.stamps` in `style.css`
- **`vendor/`:** Ändert sich dort etwas oder kommt ein Kartendesign dazu: ebenfalls `node tools/bilderliste/bilderliste.mjs`. Neu geladen wird dann nur das betroffene Kartendesign, bei Klängen, Symbolen und Schriften nur die eine Datei
  (`CHANGED` in `sw-pictures.js`). Wer die App beim Update offen hat, sieht bis zum nächsten Start noch alle alten Bilder (`takeOver()` in `sw.js`), sonst lägen in der Sammlung alte Handkarten neben neuen. `VENDOR` in `sw.js` und `tools/bilderliste/vendor-367.json` bleiben, wie sie sind, sonst lädt jeder alles neu, 6 MB und dazu sein ganzes Deck.
- **Texte:** Skripte holen sie mit `t("schlüssel")`. Neue Texte immer in allen drei Sprachen: `js/lang/de.js`, `en.js`, `ja.js`.
  Text, der fest auf der Seite steht, steht deutsch in `index.html` (mit `data-t`) und nur übersetzt in `en.js` und `ja.js`. Geladen wird nur die gewählte Sprache
  (`js/i18n.js`), ein fehlender Text fällt also nicht auf Deutsch zurück; ob alle da sind, prüft `tests/projekt.test.mjs`.
- **Neues Kartendesign:** `DESIGNS` in `js/designs.js` (`group` ist der Abschnitt im Shop: klassisch, modern, 3d für alle mit
  `room` oder `leap`, oder besonders; in der Liste stehen sie je Abschnitt beisammen, in derselben Reihenfolge wie im Shop), `DECKS` in `sw.js`, Name in allen Sprachen, Ordner `vendor/cards-<id>/` mit den 48 Karten, `lichter.webp`,
  `tane.webp` und `SOURCES.txt` (Bild-Decks zusätzlich `klein/`, solche mit Raum `raum/`), dazu Quelle und Lizenz auf der Seite `quellen` in `index.html` und, wenn der Urheber genannt werden will, `by`.
  Reine Schriftdecks (`schrift`, `schrift-schwarz`) haben kein `type`, keinen Ordner und keinen Eintrag in `DECKS`; ihr Aussehen
  steht in `style.css` unter `.design-schrift`.
- **Neuer Hintergrund:** eine Funktion in `SCENES` in `js/prints.js`, dazu `BACKGROUNDS` in `js/designs.js` (`color` ist die Farbe am
  oberen Rand, `tools/vorschauen/` nennt sie), Vorschauen, die Liste der `klein`-Bilder in `sw.js` und der Name in allen Sprachen.
- **Neues Zubehör:** `ACCESSORIES` in `js/designs.js`, zwei Zeichnungen `backgrounds/tablett/<id>-links.svg` und `-rechts.svg`, daraus mit `tools/vorschauen/zubehoer.py` das kleine Bild für den Shop (auch nach jeder Änderung an der linken), die Liste in `sw.js`, der Name in allen Sprachen und in `PIECES` in
  `js/accessory.js`, was beim Antippen geschieht. Danach nachmessen, s. „Tabletts und Karten“.
- **Neues App-Icon:** `APP_ICONS` in `js/designs.js` und in `sw.js`, Ordner `icons/<id>/` mit denselben Dateien wie bei den anderen, Name in allen Sprachen, dazu eine gleichnamige Kartenhülle.
- **Zahlen in Texten:** Kommt ein Kartendesign, ein Gegner oder ein Erfolg dazu, stimmen manche Texte nicht mehr. Alle drei Zahlen stehen in den drei README, die der Designs und Gegner auch in
  `tools/seiten/texte.mjs`, die der Gegner außerdem in `seiten.mjs` und in der Beschreibung für Suchmaschinen (`siteDescription` in `en.js` und `ja.js`, deutsch im Kopf von `index.html`).
- **Dunkle Kartendesigns** bekommen `dark: true` und müssen auch bei „Reines Schwarz“ spielbar sein: Jede Karte braucht vorn und
  hinten einen Rand oder eine Linie, an der man sie auf schwarzem Tisch, im Fächer und im Stapel erkennt.
- **Spielstand:** Er muss Updates überstehen. Neue Felder in `DEFAULTS` und wenn nötig in `CHECKS` in `js/store.js` eintragen.
  Fällt ein Kartendesign weg, in `GONE` dort eintragen, welches dafür gilt: Auswahl, Gekauftes, eigene Decks und geteilte Links stellen sich dann um, und wer beide gekauft hatte, bekommt Münzen zurück.
- **Neuer Erfolg:** Eintrag in `SECTIONS` in `js/achievements.js`, Name und Text in allen Sprachen. Ist er mit einem Mal geschafft,
  reicht dort `once(id, symbol)` und an der richtigen Stelle im Spiel `store.reach(id)`; die Einblendung kommt von selbst.
  Beim Öffnen baut sich die Liste Bild für Bild auf, ein Abschnitt nach dem anderen, sonst stockt es am Handy; wer sofort alle braucht, nimmt `render(true)`.
- **Bewegung:** `prefers-reduced-motion` beachten, wie es `js/table.js` und `js/accessory.js` tun.
- **Alles freischalten** lässt sich am Ende des Shops nur mit einem Konto zum Testen (Admin, `testing()` in `js/designs.js`), und nur, solange man angemeldet ist. Ohne
  Server geht es bis zum nächsten Neuladen in der Konsole: `(await import("./js/store.js")).setTester(true)`.

## Testen

- **`python3 tests/alle.py`** führt alle Tests aus, ein paar Minuten lang (braucht Playwright für Python und Node ab 24); `tests/alle.py schnell` nur die ohne Browser, `tests/alle.py suche konto`
  nur diese Dateien. Geht einer erst beim zweiten Mal durch, steht am Ende, woran er zuerst gescheitert ist: nachgehen, es kann ein Fehler sein, der nur manchmal auftritt. Vor jedem Push alle. Die schnellen laufen auch auf GitHub vor dem Veröffentlichen, und scheitert dort einer, geht nichts online.
  `tests/projekt.test.mjs` prüft Versionen, Dateilisten, Prüfsummen und Texte, `tests/regeln.test.mjs` seltene Stellungen in den Regeln, `tests/test_*.py` spielt im Browser: Startseite, Konto, offline und Update, Suche, Duelle, Freunde, geteilte Decks, die Besucherstatistik, die Räume hinter den Karten, was aus ihnen heraustritt, die Hintergründe, wildes Herumklicken (`test_klicken.py`), der Schutz vor fremdem Code.
- **Neuer Test:** Jeder bekommt einen eigenen Server mit leerer Datenbank (`tests/helfer.py`). Mit `until()` auf etwas warten, nie eine feste Zeit, außer eine Bewegung hat kein Ende, das man
  sehen kann. Wer einen Fehler behebt, schreibt zuerst den Test, der ihn zeigt.
  Playwright hängt sich an Service Worker: Öffnet man die Seite, während der neue den alten ablöst, bleibt sie dort manchmal leer, in einem Browser ohne Werkzeug nicht. Tests mit Update nehmen darum `reopen()` in `tests/test_offline.py`
- Im Hauptordner `python3 -m http.server 8000` starten und `http://localhost:8000/` öffnen. Über `file://` läuft die App nicht.
- Mit Konten: `node tools/lokal/lokal.mjs` statt des Python-Servers (Node ab 24). Änderungen am Abgleich zusätzlich mit zwei Browserprofilen ausprobieren, eines davon zwischendurch offline
- Der Service Worker liefert Dateien aus dem Speicher. Ändert sich eine Datei, ohne dass die Version steigt, sieht man weiter die
  alte: vor jedem Test Service Worker abmelden, Caches löschen und die Seite neu laden.
  Strg+Shift+R lädt nur die Seite selbst an ihm vorbei; gleich danach übernimmt er sie wieder (`clients.claim()` in `sw.js`).
- Liefert ein laufender Server den Arbeitsordner aus, während jemand testet: in einer Kopie arbeiten und nur Fertiges übertragen. Sonst lädt
  der Browser halbe Zwischenstände, und etwa der Spieltisch startet nicht mehr.
- Hoch und quer am Handy und am Desktop ansehen, hell und dunkel, bei Texten auch Englisch und Japanisch.

## Tabletts und Karten: bei jedem Spiel prüfen

Wer im Shop ein Zubehör wählt, sieht auf jedem Hintergrund links und rechts am Bildschirmrand oder
in den Ecken zwei Tabletts mit Matcha (`js/trays.js`). Für **jedes Spiel**, also Koi-Koi, Hachi-Hachi und alle, die noch kommen, gilt:

- Keine Karte darf „auf“ einem Tablett abgelegt werden. Die Tabletts stehen immer so weit am Rand, dass sich alle Karten
  und das Deck ausgehen. Im Zweifel weicht das Tablett, nie die Karte.
- Im Steingarten dürfen die Tabletts auch die Steine nicht überlappen.
- Die beiden Tabletts stehen nie auf gleicher Höhe, das sieht nicht gut aus. Ecken und asymmetrische Anordnungen sind erwünscht.
- Nur wenn links und rechts nicht beide Platz haben, stehen beide auf derselben Seite, dann leicht horizontal versetzt.

So wird es umgesetzt:

- Jedes Spiel liefert `boxes()`: die Kästen (`cardBox()` in `js/layout.js`) von **allem**, wo im Lauf des Spiels Karten
  liegen können, auch wenn dort gerade keine liegt. Das sind Feld mit allen möglichen Plätzen, eigene Hand samt Anheben,
  Hände der Gegner, Deck und die gewonnenen Karten aller Seiten.
  Vorbild ist `boxes()` in `js/koikoi-layout.js`.
- Am Handy im Hochformat bleibt die letzte Spalte des Felds frei (`edge` aus `fieldGrid()` in `js/layout.js`), solange Zubehör
  gewählt ist. Braucht das Feld sie doch (sehr selten), meldet der Spieltisch das über `onRoom`, und die Tabletts weichen.
- Beim Start ruft das Spiel `showTrays(game.boxes)` auf (s. `startGame()` in `js/app.js`). Den Platz sucht `js/trays.js`;
  reicht er nicht, wird das Tablett kleiner, rückt weiter hinaus oder bleibt ganz weg.

Vor dem Commit eines neuen Spiels oder einer geänderten Tischaufteilung im Browser nachmessen, dass keine Karte, kein Platz
und kein Deck ein Tablett berührt:

- hoch und quer am Handy (z. B. 320 × 568, 375 × 812, 740 × 360), am Tablet (820 × 1180) und am Desktop (1280 × 800, 1920 × 1080)
- auf Spielmatte und Steingarten, mit eckigem (`hell`, `sushi`, `sake`: `square` in `js/designs.js`) und rundem Tablett (`schwarz`) und einer Figur (`maneki`: `whole`)
- mit der größten Zahl an Karten, die auf dem Tisch liegen kann

## Mögliche Erweiterungen

Ideen, noch nicht beschlossen und nicht umgesetzt. Was fertig ist, hier streichen.

- **Mehr Erfolge:** Hier sind es 147 (Dezember 2026), Hanafuda Legends wirbt mit über 130
