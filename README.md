# Hanafuda 花札

***English** · [Deutsch](README.de.md) · [日本語](README.ja.md)*

**Japanese Hanafuda cards in your browser: play Koi-Koi and Hachi-Hachi online, alone against eleven computer opponents or live against real people.**

### [Play now at hanafuda.at](https://hanafuda.at)

![A game of Koi-Koi at the table](.github/screenshots/en/tisch.webp)

**Free. Open source. No ads. No tracking.**

There is nothing to buy, no premium version and no waiting. You need neither an account nor an email address. All of the source code
is right here, so you can see for yourself what the app does.

<p align="center">
  <img src=".github/screenshots/en/start.webp" width="24%" alt="Home screen">
  <img src=".github/screenshots/en/gegner.webp" width="24%" alt="Choosing an opponent, here the Phoenix">
  <img src=".github/screenshots/en/menschen.webp" width="24%" alt="Hachi-Hachi against two people">
  <img src=".github/screenshots/en/sammlung.webp" width="24%" alt="Card collection by month">
</p>

## What you get

### Play

- **Two classics:** Koi-Koi for two players and Hachi-Hachi for three, with adjustable rules
- **Eleven opponents with a character of their own:** from easy to hard, plus figures from the cards such as the Crane, the Poet and the Phoenix, each with its own way of playing
- **Against people:** One click, and the app looks for someone of about your strength. If you step away for a moment, a bot plays for you
- **Watch:** Follow other people’s matches, even without an account
- **Phrases instead of chat:** “Nice move!” and “Well played!” with one tap, and everyone reads them in their own language

### Learn

- **Guided first game:** It explains everything from the first move on
- **Rules to look up and print:** [Koi-Koi](https://hanafuda.at/en/koi-koi-rules.html) and [Hachi-Hachi](https://hanafuda.at/en/hachi-hachi-rules.html), each game on a single A4 page, plus a [glossary](https://hanafuda.at/en/hanafuda-glossary.html)
- **About the cards:** [all 48 Hanafuda cards and their meanings](https://hanafuda.at/en/hanafuda-cards.html)
- **Review your matches:** Go through any past match move by move. The teacher shows where you could have done better, and you can play on from any position

### Collect and customise

![The crane card in many of the card designs, among them ukiyo-e, embroidery, stained glass, neon and ink painting](.github/screenshots/designs.webp)

- **35 card designs:** classic, ukiyo-e, origami, Bauhaus, manga, neon, pixel art and more
- **Backgrounds, card sleeves, profile pictures and accessories:** all for coins you earn by playing. Nothing costs real money
- **Card collection:** Look at all 48 cards up close, compare the designs and build your own deck from them
- **More than 140 achievements** and detailed statistics

### Everywhere

- **Installable** on phone, tablet and computer, no app store needed
- **Playable offline** once the page has loaded
- **English, German and Japanese**
- **With mouse, finger or keyboard,** and with a screen reader too
- **An account if you want one:** The same progress on all your devices, with just a username and a password

## Your data is yours

- No ads, no visitor statistics, and the app loads nothing from other providers
- Without an account, your progress stays on your device, and the site does not set a single cookie
- With an account, the server stores only what the game needs. You can delete it yourself at any time
- You can export your progress as a file and import it again

## How it is built

Plain HTML, CSS and JavaScript, with no framework, no build step and no dependencies. The server for accounts and for matches against
people is a small Node.js program, also without any packages, and lives in [`server/`](server). It uses the same rules as the app,
shuffles the cards itself and never tells anyone about cards they are not allowed to see. Comments in the code are in German.

## Run it locally

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000/`. Everything works except accounts and matches against people. To include those (Node.js 24 or later):

```bash
node tools/lokal/lokal.mjs
```

All tests, with and without a browser (this needs Playwright for Python):

```bash
python3 tests/alle.py
```

## License

Copyright 2026 Stephan Hübsch. The program is licensed under the [Apache License 2.0](LICENSE): You may use, change and share it, also
commercially. When you do, include the copyright notice, the license and the [NOTICE](NOTICE) file with its attributions, and mark the
files you changed.

**This does not cover all images and sounds.** Many card designs were made by others and have their own licenses, mostly CC BY-SA 4.0. Two
of them (`vendor/cards-minimal/` and `vendor/cards-pop/`) may only be used non-commercially. The full list is in [NOTICE](NOTICE), and the
individual sources are in each `SOURCES.txt`.
