# 花札 – Hanafuda

Japanische Hanafuda-Karten im Browser: Koi-Koi und Hachi-Hachi gegen die KI, mit vielen Kartendesigns, Kartensammlung und Lernspiel.
Auf Deutsch, Englisch und Japanisch, als App installierbar und auch offline spielbar. Reines HTML, CSS und JavaScript, ohne Build-Schritt.

## Lokal starten

```bash
python3 -m http.server 8000
```

Dann `http://localhost:8000/` öffnen. Damit läuft alles bis auf die Konten; mit ihnen (Node.js ab 24):

```bash
node tools/lokal/lokal.mjs
```

## Lizenz

Copyright 2026 Stephan Hübsch. Das Programm steht unter der [Apache-Lizenz 2.0](LICENSE): Du darfst es verwenden, ändern und
weitergeben, auch kommerziell. Dabei musst du den Copyright-Vermerk, die Lizenz und die Datei [NOTICE](NOTICE) mit der Namensnennung
mitgeben und geänderte Dateien als geändert kennzeichnen.

**Das gilt nicht für alle Bilder und Klänge.** Viele Kartendesigns stammen von anderen und haben eigene Lizenzen, meist CC BY-SA 4.0. Zwei
davon (`vendor/cards-minimal/` und `vendor/cards-pop/`) dürfen nur nicht kommerziell genutzt werden. Die vollständige Liste steht in
[NOTICE](NOTICE), die Einzelquellen stehen jeweils in `SOURCES.txt`.
