# Hanafuda 花札

*[English](README.md) · **Deutsch** · [日本語](README.ja.md)*

**Japanische Hanafuda-Karten im Browser: Koi-Koi und Hachi-Hachi, allein gegen elf Gegner oder live gegen echte Menschen.**

### [Jetzt spielen auf hanafuda.at](https://hanafuda.at)

![Eine Partie Koi-Koi am Spieltisch](.github/screenshots/de/tisch.webp)

**Kostenlos. Open Source. Keine Werbung. Kein Tracking.**

Es gibt nichts zu kaufen, keine Premium-Version und keine Wartezeiten. Du brauchst weder ein Konto noch eine E-Mail-Adresse. Der gesamte
Quellcode liegt hier, du kannst also selbst nachsehen, was die App tut.

<p align="center">
  <img src=".github/screenshots/de/start.webp" width="24%" alt="Startseite">
  <img src=".github/screenshots/de/gegner.webp" width="24%" alt="Auswahl der Gegner, hier der Phönix">
  <img src=".github/screenshots/de/menschen.webp" width="24%" alt="Hachi-Hachi gegen zwei Menschen">
  <img src=".github/screenshots/de/sammlung.webp" width="24%" alt="Kartensammlung nach Monaten">
</p>

## Das steckt drin

### Spielen

- **Zwei Klassiker:** Koi-Koi zu zweit und Hachi-Hachi zu dritt, mit einstellbaren Regeln
- **Elf Gegner mit eigenem Charakter:** von leicht bis stark, dazu Figuren von den Karten wie Kranich, Dichter und Phönix, jede mit ihrer eigenen Spielweise
- **Gegen Menschen:** Ein Klick, und die App sucht jemanden, der ungefähr gleich stark ist. Wer kurz weg ist, wird von einem Bot vertreten
- **Zuschauen:** Sieh anderen bei ihren Partien zu, auch ohne Konto
- **Sprüche statt Chat:** „Schöner Zug!“ und „Gut gespielt!“ mit einem Tipp, und jeder liest sie in seiner Sprache

### Lernen

- **Lernspiel:** Eine geführte Partie erklärt alles vom ersten Zug an
- **Regeln zum Nachschlagen und Ausdrucken:** [Koi-Koi](https://hanafuda.at/de/koi-koi-regeln.html) und [Hachi-Hachi](https://hanafuda.at/de/hachi-hachi-regeln.html), jedes Spiel auf einer Seite A4, dazu ein [Glossar](https://hanafuda.at/de/hanafuda-glossar.html)
- **Kartenkunde:** [alle 48 Karten und ihre Bedeutung](https://hanafuda.at/de/hanafuda-karten.html)
- **Partien auswerten:** Jedes frühere Spiel lässt sich Zug für Zug ansehen. Der Lehrmeister zeigt, wo es besser gegangen wäre, und du kannst von jeder Stelle aus weiterspielen

### Sammeln und gestalten

![Die Kranichkarte in vielen der Kartendesigns, darunter Ukiyo-e, Stickerei, Buntglas, Neon und Tusche](.github/screenshots/designs.webp)

- **35 Kartendesigns:** klassisch, Ukiyo-e, Origami, Bauhaus, Manga, Neon, Pixel und mehr
- **Hintergründe, Kartenhüllen, Profilbilder und Accessoires:** alles mit Münzen, die man beim Spielen verdient. Für echtes Geld gibt es nichts
- **Kartensammlung:** alle 48 Karten groß ansehen, die Designs vergleichen und daraus ein eigenes Deck zusammenstellen
- **Über 140 Erfolge** und eine ausführliche Statistik

### Überall

- **Installierbar** auf Handy, Tablet und Computer, ohne App-Store
- **Offline spielbar,** sobald die Seite einmal geladen ist
- **Deutsch, Englisch und Japanisch**
- **Mit Maus, Finger oder Tastatur,** auch mit Bildschirmleser
- **Konto, wenn du willst:** Derselbe Spielstand auf allen Geräten, nur mit Benutzername und Passwort

## Deine Daten gehören dir

- Keine Werbung, keine Besucherstatistik, und die App lädt nichts von anderen Anbietern
- Ohne Konto bleibt dein Spielstand auf deinem Gerät, und die Seite setzt kein einziges Cookie
- Mit Konto speichert der Server nur, was für das Spielen nötig ist. Du kannst es jederzeit selbst löschen
- Dein Spielstand lässt sich als Datei exportieren und wieder einlesen

## Technik

Reines HTML, CSS und JavaScript, ohne Framework, ohne Build-Schritt und ohne Abhängigkeiten. Der Server für Konten und Partien gegen Menschen
ist ein kleines Node.js-Programm, ebenfalls ohne fremde Pakete, und liegt in [`server/`](server). Es benutzt dieselben Regeln wie die App,
mischt selbst und verrät niemandem Karten, die er nicht sehen darf.

## Lokal starten

```bash
python3 -m http.server 8000
```

Dann `http://localhost:8000/` öffnen. Damit läuft alles bis auf Konten und Partien gegen Menschen; mit ihnen (Node.js ab 24):

```bash
node tools/lokal/lokal.mjs
```

Alle Tests, die ohne Browser und die mit (dafür braucht es Playwright für Python):

```bash
python3 tests/alle.py
```

## Lizenz

Copyright 2026 Stephan Hübsch. Das Programm steht unter der [Apache-Lizenz 2.0](LICENSE): Du darfst es verwenden, ändern und
weitergeben, auch kommerziell. Dabei musst du den Copyright-Vermerk, die Lizenz und die Datei [NOTICE](NOTICE) mit der Namensnennung
mitgeben und geänderte Dateien als geändert kennzeichnen.

**Das gilt nicht für alle Bilder und Klänge.** Viele Kartendesigns stammen von anderen und haben eigene Lizenzen, meist CC BY-SA 4.0. Zwei
davon (`vendor/cards-minimal/` und `vendor/cards-pop/`) dürfen nur nicht kommerziell genutzt werden. Die vollständige Liste steht in
[NOTICE](NOTICE), die Einzelquellen stehen jeweils in `SOURCES.txt`.
