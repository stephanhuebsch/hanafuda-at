// Hanafuda – Service Worker
//
// Update veröffentlichen: VERSION hier und alle ?v= in index.html auf dieselbe Zahl setzen.
//  - Die App startet immer sofort aus dem Speicher und wartet nie auf den Server.
//  - Bei jedem Start sieht der Browser im Hintergrund nach, ob es diese Datei in neuer Fassung gibt.
//    Die neue VERSION lässt ihn den Worker neu installieren; er lädt alles vorab. Der nächste
//    Start zeigt dann die neue Version, und die löscht den alten Speicher.
//  - Eine Version wird nur vollständig übernommen: Passt index.html (noch) nicht zu VERSION, weil der
//    Server gerade erst umstellt, bricht die Installation ab und der Browser versucht es später wieder.
// Dateien in vendor/ und Bilder behalten über Updates hinweg ihren eigenen Speicher; was die neue Version nicht mehr braucht, fliegt beim Update raus.
// Was sich geändert hat, sagen die Prüfsummen in sw-pictures.js, nur das lädt sie neu: bei Bildern jedes für sich, bei Kartendesigns das ganze Design.
// Eine Seite, die beim Update offen ist, behält bis zum nächsten Start auch ihre alten Bilder, s. takeOver().
importScripts("sw-pictures.js"); // PICTURES: Datei → Prüfsumme, CHANGED: dasselbe für das, was sich in vendor/ geändert hat, seit es den Speicher gibt, s. partOf()
const VERSION = 412;
const VENDOR = 32; // bleibt: Zählte man weiter, lüden alle alles neu
const APP_CACHE = `hanafuda-app-v${VERSION}`;
const VENDOR_CACHE = `hanafuda-vendor-v${VENDOR}`; // Geändertes unter „Datei?h=Prüfsumme“, alles andere nur unter seinem Namen
const PICTURE_CACHE = "hanafuda-pictures"; // unter „Datei?h=Prüfsumme“
const DRAWN = "hanafuda-bilder"; // gezeichnete Hintergründe; die verwaltet js/backdrop.js

const APP_ICONS = ["gras", "hang", "karte", "grossmond", "susuki", "siegel", "bluetenmond", "wildgaense", "pinsel", "lack"];
const APP_FILES = [
  "./",
  ...[
    "style.css",
    "js/app.js", "js/accessory.js", "js/account.js", "js/account-page.js", "js/ai.js", "js/alive.js", "js/achievements.js", "js/archive.js", "js/attention.js", "js/back.js", "js/backdrop.js", "js/backup.js", "js/breeze.js", "js/bulge.js", "js/capture.js", "js/cards.js", "js/carry.js", "js/clouds.js", "js/deck-bar.js", "js/deck-share.js", "js/deck.js", "js/duel.js", "js/duel-dialogs.js", "js/emotes.js", "js/game-duel.js", "js/hachihachi-values.js", "js/hidden.js", "js/visitors.js", "js/watch.js", "js/designs.js", "js/dialogs.js", "js/doors.js", "js/flight.js", "js/foil.js", "js/foil-glsl.js", "js/friends.js", "js/game-hachihachi.js", "js/game-table.js", "js/hachihachi-ai.js", "js/hachihachi-dialogs.js", "js/hachihachi-engine.js", "js/hachihachi-layout.js", "js/game-koikoi.js", "js/game-rules.js", "js/games.js", "js/garden.js", "js/hachihachi-rules.js", "js/hachihachi-teacher.js", "js/home-hand.js", "js/keys.js", "js/i18n.js", "js/lang/de.js", "js/lang/en.js", "js/lang/ja.js", "js/matches.js", "js/merge.js", "js/motion.js", "js/music.js", "js/notice.js", "js/koikoi-ai.js", "js/koikoi-dialogs.js", "js/koikoi-engine.js", "js/koikoi-layout.js", "js/koikoi-rules.js", "js/koikoi-teacher.js", "js/koto.js", "js/layout.js", "js/leap.js", "js/leap-draw.js", "js/leap-glsl.js", "js/leap-nebuta.js", "js/leap-blech.js", "js/leap-kanzashi.js", "js/leap-wolle.js", "js/lights.js", "js/log.js", "js/online.js", "js/opponent-picker.js", "js/opponents.js", "js/playground.js", "js/portrait.js", "js/prints.js", "js/quiz.js", "js/record.js", "js/replay.js", "js/room.js", "js/room-glsl.js", "js/rules.js", "js/settings.js", "js/sheer.js", "js/sheet.js", "js/shop.js", "js/sound.js", "js/start.js", "js/status-tap.js", "js/stock.js", "js/stats.js", "js/store.js", "js/sway.js", "js/table.js", "js/teacher.js", "js/trays.js", "js/unpack.js", "js/viewer.js", "js/zones.js",
    "backgrounds/monate.json", "backgrounds/hokusai.json", "backgrounds/neonwand.json", "icons/gras/manifest.json", "icons/gras/192.png",
    ...APP_ICONS.map((id) => `icons/${id}/klein.svg`),
  ].map((f) => `${f}?v=${VERSION}`),
];
// Bilder, ohne ?v=. Sie behalten wie vendor/ ihren Speicher über Updates hinweg; ihre Prüfsummen in sw-pictures.js sagen, welche sich geändert haben.
// Nach jeder Änderung an diesen Listen oder an einem Bild: node tools/bilderliste/bilderliste.mjs
const PICTURE_FILES = [
  "backgrounds/kartenruecken.webp", "backgrounds/kartenschatten.webp", "backgrounds/risskante.webp",
  ...["spielmatte", "tatami", "tatami-beige", "wellen", "hanfblatt", "koiteich", "mondnacht", "kirschzweig", "bambus", "fuji", "herbstlaub", "marmor-weiss", "marmor-schwarz", "steingarten", "goldrisse", "laternen", "kiefer", "vorhang", "iris", "susuki", "weide", "monate", "hokusai", "neonwand", "duell", ...Array.from({ length: 12 }, (_, i) => `jahreslauf-${i + 1}`)].flatMap((id) => [`backgrounds/klein/${id}.webp`, `backgrounds/klein/nacht/${id}.webp`]),
  ...["schwarz", "hell", "rot", "bambus", "pflaume", "nuss", "sushi", "ramen", "suess", "sake", "maneki", "daruma", "faecher", "kraniche", "temari"].flatMap((id) => [`backgrounds/tablett/${id}-links.svg`, `backgrounds/tablett/${id}-rechts.svg`, `backgrounds/tablett/klein/${id}.webp`]),
  ...["gras", "hang", "karte", "grossmond", "susuki", "siegel", "bluetenmond", "wildgaense", "pinsel", "lack"].map((id) => `backgrounds/huellen/${id}.svg`),
  ...["leicht", "mittel", "stark", "mensch", "wildschwein", "reh", "buschsaenger", "kranich", "dichter", "schwalbe", "wildgans", "kuckuck", "phoenix"].flatMap((id) => [`backgrounds/gegner/${id}-gross.webp`, `backgrounds/gegner/${id}-klein.webp`]), // wie OPPONENTS in js/opponents.js
  ...APP_ICONS.map((id) => `icons/${id}/hell.svg`),
  "backgrounds/plaetze.svg", "lettering/mond.svg",
  "icons/own/acht.svg", "icons/own/export.svg", "icons/own/halb.svg", "icons/own/hantel.svg", "icons/own/haus.svg", "icons/own/heben.svg", "icons/own/hut.svg", "icons/own/import.svg", "icons/own/karten.svg", "icons/own/lauf.svg", "icons/own/lupe.svg", "icons/own/nochmal.svg", "icons/own/nudeln.svg", "icons/own/plus.svg", "icons/own/rahmen.svg", "icons/own/rechen.svg", "icons/own/ruck.svg", "icons/own/sanduhr.svg", "icons/own/schale.svg", "icons/own/schirm.svg", "icons/own/stern.svg", "icons/own/stift.svg", "icons/own/tablett.svg", "icons/own/tasche.svg", "icons/own/tausch.svg", "icons/own/umdrehen.svg", "icons/own/welle.svg", "icons/own/wuerfel.svg",
  "stamps/leiste.svg", "stamps/leiste-nacht.svg", "stamps/tafel.svg", "stamps/tafel-schmal.svg", "stamps/schild.svg",
  ...["breit-1", "breit-2", "breit-3", "breit-4", "schmal-1", "schmal-2", "schmal-3", "schmal-4", "schmal-5", "schmal-6", "schmal-7", "schmal-8"]
    .flatMap((f) => [`stamps/${f}.svg`, `stamps/${f}-rahmen.svg`]),
];
// Davon speichert der Worker nur, was dieses Gerät braucht; js/stock.js sagt es ihm
const ON_DEMAND = [
  ...["hoch", "tablet", "quer-140", "quer-156", "quer-174", "quer-194", "quer-216", "quer-241"].flatMap((id) => [`backgrounds/shoji/${id}.webp`, `backgrounds/shoji/${id}-nacht.webp`]), // wie SHAPES in js/doors.js
  ...Array.from({ length: 12 }, (_, i) => [".svg", "-x.svg", "-y.svg", "-xy.svg", "-spuren.webp"].map((part) => `backgrounds/abgenutzt/${i + 1}${part}`)).flat(),
];

const month = (n) => String(n).padStart(2, "0");
const CARDS = [
  ...[1, 3, 8, 11, 12].map((n) => `${month(n)}-hikari`),
  ...[2, 4, 5, 6, 7, 8, 9, 10, 11].map((n) => `${month(n)}-tane`),
  ...[1, 2, 3, 4, 5, 6, 7, 9, 10, 11].map((n) => `${month(n)}-tanzaku`),
  ...[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12].flatMap((n) => [`${month(n)}-kasu-1`, `${month(n)}-kasu-2`]),
  "11-kasu", "12-kasu-3",
];
// Weitere Kartendesigns: vorab nur die Vorschau und die Quellen. Die Karten lädt die App erst, wenn man das Design
// wählt; dann bleiben sie im Speicher
const DECKS = { gruen: "svg", hwatu: "svg", jahreszeiten: "svg", holzschnitt: "webp", ukiyoe: "webp", rot: "svg", "hwatu-japan": "svg", showa: "webp", "hwatu-schlicht": "webp", edo: "webp", minimal: "webp", lack: "webp", pop: "webp", klar: "webp", mon: "webp", scherenschnitt: "webp", origami: "webp", neon: "webp", bauhaus: "svg", manga: "webp", strich: "webp", plakat: "webp", stickerei: "webp", buntglas: "webp", porzellan: "webp", tusche: "webp", buntstift: "webp", aquarell: "webp", panorama: "webp", nebel: "webp", rinpa: "webp", buehne: "webp", goldwolken: "webp", laterne: "webp", nebuta: "webp", blech: "webp", kanzashi: "webp", wolle: "webp", poker: "svg", gold: "webp", schwarz: "svg", pixel: "webp" };
// Bild-Decks dazu in klein/ mit 400 px Breite für Tisch und Raster, s. imageFace() in js/designs.js
const ROOMS = ["buehne", "goldwolken", "laterne"]; // dazu die Räume hinter den Karten, s. js/room.js
const roomFiles = (id) => (ROOMS.includes(id) ? ["deck", ...new Set(CARDS.map((c) => c.slice(0, 2))), ...CARDS].map((f) => `vendor/cards-${id}/raum/${f}.bin`) : []);
const deckFiles = (id) => (DECKS[id] ? CARDS.flatMap((c) => [`vendor/cards-${id}/${c}.${DECKS[id]}`, ...(DECKS[id] === "svg" ? [] : [`vendor/cards-${id}/klein/${c}.${DECKS[id]}`])]).concat(roomFiles(id)) : []);
const ICONS = [
  "arrow-left", "arrow-right", "bird", "book-open-text", "calendar-check", "calendar-days", "chart-column", "check", "circle-user-round",
  "chevron-right", "circle-question-mark", "coins", "crown", "eye", "feather", "fish", "flame", "flower", "gallery-horizontal", "handshake", "history", "images", "info",
  "languages", "layers", "layout-grid", "list-checks", "medal", "megaphone", "message-circle", "moon",
  "palette", "paw-print", "ribbon", "rotate-ccw", "scroll-text", "settings", "shield", "skip-back", "skip-forward", "sliders-horizontal",
  "sparkles", "star", "sun", "trophy", "users-round", "volume-2", "wind", "x",
];
// wie in js/sound.js
const SOUNDS = [
  "knopf.wav", "auf.wav", "zu.wav", "wahl.wav", "gehtnicht.wav", "greifen.wav", "ablegen.wav", "nehmen.wav",
  "austeilen.wav", "umdrehen.wav", "zurueck.wav", "stapel.wav", "kombination.mp3", "koikoi.mp3",
  "rundegewonnen.mp3", "rundeverloren.mp3", "siegpartie.mp3", "niederlagepartie.mp3", "muenzen.wav", "kaufen.wav", "erfolg.mp3", "ueber.wav", "tuerzu.wav", "tuerauf.wav",
  "blaettern-1.wav", "blaettern-2.wav", "blaettern-3.wav", "blaettern-4.wav",
];
const VENDOR_FILES = [
  "vendor/fonts/yuji-syuku-subset.woff2",
  "vendor/fonts/bricolage-grotesque-variable.woff2",
  "vendor/fonts/LICENSE-YujiSyuku.txt",
  "vendor/fonts/LICENSE-BricolageGrotesque.txt",
  "vendor/lucide/LICENSE.txt",
  ...["mantia", ...Object.keys(DECKS)].flatMap((id) => [`vendor/cards-${id}/lichter.webp`, `vendor/cards-${id}/SOURCES.txt`]),
  ...["mantia", ...Object.keys(DECKS)].map((id) => `vendor/cards-${id}/tane.webp`),
  ...CARDS.map((c) => `vendor/cards-mantia/${c}.svg`),
  "vendor/cards-poker/rueckseite.webp", "vendor/cards-manga/rueckseite.webp", "vendor/cards-gold/glitzer.svg", "vendor/cards-gold/rueckseite.webp", // aus style.css
  "vendor/sounds/SOURCES.txt",
  ...SOUNDS.map((f) => `vendor/sounds/${f}`),
  ...ICONS.map((i) => `vendor/lucide/${i}.svg`),
];

// ignoreVary: GitHub Pages schickt „Vary: Accept-Encoding“
const MATCH = { ignoreVary: true };

// „no-cache“: beim Server nachfragen, nie blind den HTTP-Cache nehmen (GitHub Pages: max-age=600)
const fresh = (url) => fetch(new Request(url, { cache: "no-cache", credentials: "same-origin" }));

const load = async (file) => {
  const res = await fresh(file);
  if (!res.ok) throw new Error(`${file}: ${res.status}`);
  return res;
};
const urlOf = (file) => new URL(file, location.href).href;
const stored = async (cache) => new Set((await cache.keys()).map((r) => r.url));

async function fill(name, files, key = (file) => file) {
  const cache = await caches.open(name), there = await stored(cache);
  await Promise.all(files.map(async (file) => {
    if (there.has(urlOf(key(file)))) return;
    const res = await load(file);
    if (file === "./" && !(await res.clone().text()).includes(`js/start.js?v=${VERSION}"`)) throw new Error("index.html gehört zu einer anderen Version");
    await cache.put(key(file), res);
  }));
}
// Was in vendor/ zusammen eine Prüfsumme hat: die Bilder eines Kartendesigns, sonst jede Datei für sich
const partOf = (file) => (!file.endsWith(".txt") && /^vendor\/(cards-[^/]+)\//.exec(file)?.[1]) || file;
const vendorKey = (file) => { const hash = CHANGED[partOf(file)]; return hash ? `${file}?h=${hash}` : file; };
const pictureKey = (file) => `${file}?h=${PICTURES[file]}`;
// Speichert ein Bild, aber nur das, zu dem die Prüfsumme gehört: Während der Server umstellt, kann es noch das alte sein
async function keep(cache, file, res) {
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", await res.clone().arrayBuffer())), hex = [...hash.slice(0, 4)].map((b) => b.toString(16).padStart(2, "0")).join("");
  if (hex !== PICTURES[file]) return false;
  await cache.put(pictureKey(file), res);
  return true;
}
async function fillPictures(files) {
  const cache = await caches.open(PICTURE_CACHE), there = await stored(cache);
  await Promise.all(files.filter((file) => PICTURES[file] && !there.has(urlOf(pictureKey(file)))).map(async (file) => {
    if (!await keep(cache, file, await load(file))) throw new Error(`${file} gehört zu einer anderen Version`);
  }));
}
// Zuerst index.html: Passt sie, stammen auch die übrigen Dateien aus derselben Veröffentlichung
async function fillAll() {
  await fill(APP_CACHE, ["./"]);
  await Promise.all([fill(APP_CACHE, APP_FILES), fillPictures(PICTURE_FILES), fill(VENDOR_CACHE, VENDOR_FILES, vendorKey)]);
}

self.addEventListener("install", (e) => e.waitUntil(fillAll().then(() => self.skipWaiting())));

async function prune(name, files) {
  const cache = await caches.open(name), wanted = new Set(files.map(urlOf));
  await Promise.all((await cache.keys()).filter((r) => !wanted.has(r.url)).map((r) => cache.delete(r)));
}

// Die Speicher früherer Versionen
async function outdated() {
  const older = (name, own) => { const [, v] = /^(?:hanafuda-app|hanafuda-vendor)-v(\d+)$/.exec(name) || []; return v && Number(v) < own; };
  return (await caches.keys()).filter((k) => older(k, k.includes("vendor") ? VENDOR : VERSION));
}

// Räumt weg, was zu früheren Versionen gehört. Erst, wenn sich eine Seite dieser Version meldet: Bis dahin läuft vielleicht noch eine alte, und die lädt manches
// später nach (js/start.js, js/i18n.js). Bekäme sie dann die neue Datei, passte nichts mehr zusammen.
// Und nur Älteres: Vielleicht füllt eine noch neuere Version gerade ihren Speicher, dann überlässt sie ihr das Aufräumen
async function tidy() {
  const old = await outdated();
  if (!old.length || self.registration.installing || self.registration.waiting) return;
  former = null;
  await Promise.all([...old.map((k) => caches.delete(k)), caches.open(APP_CACHE).then((cache) => cache.delete(FORMER)), prune(VENDOR_CACHE, [...VENDOR_FILES, ...Object.keys(DECKS).flatMap(deckFiles)].map(vendorKey)), prune(PICTURE_CACHE, Object.keys(PICTURES).map(pictureKey))]);
}

// Seiten, die schon offen waren, als diese Version übernahm. Sie laufen mit der alten weiter und bekommen auch deren Bilder: Die Handkarten der Startseite haben sie längst geladen,
// die übrigen holen sie erst in der Sammlung, und in einem geänderten Kartendesign lägen dort sonst alte neben neuen. Die Liste steht im Speicher, denn der Browser beendet den Worker
// zwischendurch; tidy() löscht sie
const FORMER = "former";
let former = null;
const formerPages = () => (former ??= caches.open(APP_CACHE).then((cache) => cache.match(FORMER)).then((res) => res?.json() ?? []).catch(() => []));
async function takeOver() {
  if (!(await outdated()).length) return; // der erste Besuch
  const pages = (await self.clients.matchAll({ type: "window", includeUncontrolled: true })).map((c) => c.id);
  if (pages.length) await (await caches.open(APP_CACHE)).put(FORMER, new Response(JSON.stringify(pages)));
  former = Promise.resolve(pages);
}
// Worker einer Seite (js/unpack.js) haben eine eigene id, auch solche, die sie erst später startet. Sie verrät ihre Adresse samt ?v=
const isFormer = async (e) => { const [, v] = /\?v=(\d+)$/.exec(e.request.referrer) || []; return v ? Number(v) < VERSION : (await formerPages()).includes(e.clientId); };

self.addEventListener("activate", (e) => e.waitUntil(takeOver().catch(() => {}).then(() => self.clients.claim())));

self.addEventListener("message", (e) => {
  if (!e.data?.fill) return;
  e.waitUntil(self.clients.claim()); // nach Strg+Shift+R lädt der Browser die Seite am Worker vorbei; ab hier kommt wieder alles aus dem Speicher
  if (Number(e.data.version) === VERSION) e.waitUntil(tidy());
  e.waitUntil(fillAll().then(() => Promise.all([fill(VENDOR_CACHE, deckFiles(e.data.fill), vendorKey), fillPictures(e.data.pictures || [])])).catch(() => {}));
});

const withTimeout = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error("timeout")), ms))]);
const START = /\/(index\.html)?$/;

async function page(req) {
  const cache = await caches.open(APP_CACHE);
  const start = await cache.match("./", MATCH);
  if (start && START.test(new URL(req.url).pathname)) return start;
  try {
    const res = await withTimeout(fresh(req.url), 4000);
    // Eine umgeleitete Antwort darf keine Navigation beantworten
    return res.redirected ? await fetch(req) : res;
  } catch {
    // Offline: Lizenztexte und Ähnliches direkt, sonst die Startseite
    return (await caches.match(req, MATCH)) || start || Response.error();
  }
}

const BASE = new URL("./", location.href).href;

async function asset(e) {
  const req = e.request;
  const file = req.url.startsWith(BASE) ? req.url.slice(BASE.length) : "", picture = Object.hasOwn(PICTURES, file), vendor = file.startsWith("vendor/");
  // Ohne die Prüfsumme findet sich das zuerst gespeicherte, also das älteste: das, womit die Seite begonnen hat
  const before = (picture || vendor) && await isFormer(e) && await caches.match(file, { ...MATCH, ignoreSearch: true });
  if (before) return before;
  const hit = await caches.match(picture ? pictureKey(file) : vendor ? vendorKey(file) : req, MATCH);
  if (hit) return hit;
  try {
    const res = await fresh(req.url);
    if (res.ok && picture) await keep(await caches.open(PICTURE_CACHE), file, res.clone());
    else if (res.ok) await (await caches.open(vendor ? VENDOR_CACHE : APP_CACHE)).put(vendor ? vendorKey(file) : req, res.clone());
    return res;
  } catch {
    // Offline und nicht gespeichert: notfalls dieselbe Datei aus einer anderen Version
    return (await caches.match(req, { ...MATCH, ignoreSearch: true })) || Response.error();
  }
}

// Benachrichtigung angetippt, s. js/attention.js: zurück in die App
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  e.waitUntil(clients.matchAll({ type: "window" }).then(([open]) => (open ? open.focus() : clients.openWindow("./"))));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const { origin, pathname } = new URL(req.url);
  if (req.method !== "GET" || origin !== location.origin || pathname.startsWith("/api/")) return; // Antworten zum Konto (js/account.js) nie speichern
  e.respondWith(req.mode === "navigate" ? page(req) : asset(e));
});
