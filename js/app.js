// Ansichten, Partien und Service Worker. Zuvor hat start.js schon die Startseite gezeigt.
import { isSignedIn, request, setupAccount, status as account } from "./account.js";
import { callBack } from "./attention.js";
import { acknowledge, earned, setupAchievements, signOf } from "./achievements.js";
import { forget, settled, setupBack } from "./back.js";
import { DECK, cardById, cardLabel } from "./cards.js";
import { currentAccessory, currentAvatar, currentBackground, currentDesign, currentSleeve, FINISHES, finishOf, icon, loadDesign, lookOfCards, playsOf } from "./designs.js";
import hachihachi from "./game-hachihachi.js";
import koikoi from "./game-koikoi.js";
import { savedMatch, startTable } from "./game-table.js";
import { ROUNDS } from "./game-rules.js";
import { GAMES } from "./games.js";
import { setupGameDialogs } from "./dialogs.js";
import { t } from "./i18n.js";
import { renderOnline, setupOnline } from "./online.js";
import { pickOpponents, setupOpponentPicker } from "./opponent-picker.js";
import { FIGURES, HUMAN, factorOf } from "./opponents.js";
import { speech } from "./portrait.js";
import { setupRules } from "./rules.js";
import * as archive from "./archive.js";
import { copyReport, note, startLog } from "./log.js";
import { recordOf } from "./record.js";
import { setupKeys } from "./keys.js";
import { startReplay } from "./replay.js";
import { claim, currentDuel, letGo, resume } from "./duel.js";
import { askLeave, avoidLines, checkDuels, findFoe, setupDuelDialog, tellError, versusLines } from "./duel-dialogs.js";
import { openRoom } from "./friends.js";
import { openDeck } from "./deck-share.js";
import { duelGame } from "./game-duel.js";
import { startWatching } from "./watch.js";
import { setupSettings } from "./settings.js";
import { closeSheet, openSheet, setupSheet } from "./sheet.js";
import { showHome, takeHome } from "./start.js";
import { setupStatusTap, toStart } from "./status-tap.js";
import { holdStamps, readAhead, stockUp } from "./stock.js";
import { setupShop } from "./shop.js";
import { applyVolume, musicFor, play } from "./sound.js";
import { createLesson } from "./teacher.js";
import { leftViewer, openViewer, setupViewer } from "./viewer.js";
import { applyAccessory, renewTrays, showTrays } from "./trays.js";
import * as store from "./store.js";

// Die Version steht im ?v= dieser Datei: angezeigt wird also, was wirklich geladen wurde
const VERSION = new URL(import.meta.url).searchParams.get("v") || "?";

const $ = (id) => document.getElementById(id);
const PLAY = { koikoi, hachihachi }; // so läuft das Spiel am Tisch ab, s. game-table.js
let game = null; // der Tisch
let playing = null; // das Spiel daran
let lesson = null; // im Lernspiel der Lehrmeister; dann wird nichts gezählt
let homeHand = null;
export const inspect = (sprites, index, more) => openViewer(sprites.map((s) => s.card), { index, from: sprites, ...more });
let routed; // die Adresse, die route() zuletzt gezeigt hat; "" ist die Startseite
let reviewing = false; // am Tisch liegt eine gespielte Partie
let lastMatch = null; // die gerade beendete im Archiv, solange ihr Ergebnis dasteht
let drawn = lookOfCards(); // zuletzt gezeichnetes Aussehen der Karten
let refined = []; // Karten, die in dieser Partie eine Veredelung freigeschaltet haben: [karte, veredelung]
let since = null; // läuft die Spielzeit, der Zeitpunkt, bis zu dem sie schon gezählt ist
let shownAccessory = currentAccessory().id;
let earnedBefore = []; // Erfolge zu Beginn des Spiels, um die neuen zu erkennen

// Spielzeit: zählt, solange ein Spiel läuft und zu sehen ist
function clock(on) {
  const now = performance.now();
  if (since !== null) store.count(playing.id, "time", Math.round((now - since) / 1000));
  since = on && !lesson && !reviewing && !document.hidden ? now : null;
}

function startGame(next = playing, learn = !!lesson) {
  begin(next, learn, learn ? showLesson : showEnd);
}
// goOn: Es ist noch dieselbe Partie, nur der Tisch wird neu aufgebaut
function begin(next, learn, onEnd, goOn = false) {
  game?.destroy();
  if (next !== playing || learn) clock(false);
  playing = next;
  musicFor("spiel");
  lesson = learn ? createLesson(playing.teach) : null;
  $("table").dataset.game = playing.id;
  clock(true);
  if (!goOn) {
    earnedBefore = earned().map((a) => a.id);
    refined = [];
  }
  game = startTable($("table"), playing, {
    onStatus(text, round) {
      $("statusText").textContent = text;
      $("statusRound").textContent = round;
    },
    lesson,
    onCard(card, thrown) {
      if (lesson) return;
      store.recordCard(card.id, thrown);
      refined.push(...FINISHES.filter((f) => f.from === playsOf(card)).map((f) => [card, f]));
      if (card.month === new Date().getMonth()) store.mark("season", card.id);
    },
    onEnd,
    onRoom: () => game && showTrays(game.boxes),
    onRound: renewTrays,
  });
  showTrays(game.boxes);
}

// Ende eines Lernspiels: wie viele Entscheidungen gut waren
function showLesson() {
  store.reach("lernspiel");
  if (lesson.tally.all && lesson.tally.right === lesson.tally.all) store.reach("musterschueler");
  $("winTitle").textContent = t("lessonDone");
  $("winText").textContent = lesson.tally.all ? t("lessonScore", lesson.tally.right, lesson.tally.all) : "";
  $("winUnlocks").replaceChildren();
  $("winSpeech").replaceChildren();
  $("winBelow").replaceChildren();
  $("againBtn").hidden = false;
  $("otherBtn").hidden = true;
  $("realBtn").hidden = false;
  $("reviewBtn").hidden = true;
  openSheet($("winDialog"), { weighty: true });
}

function showEnd(s) {
  clock(false);
  $("realBtn").hidden = true;
  const record = recordOf(playing.id, s);
  lastMatch = record && archive.add(record).then(() => record.id);
  $("reviewBtn").hidden = !record;
  const mine = s.scores[0], best = Math.max(...s.scores.slice(1)), won = mine > best;
  const coins = Math.round(playing.coins(s) * (won ? factorOf(s.foes) : 1));
  const { rules } = GAMES.find((g) => g.id === playing.id);
  store.recordGame(playing.id, won, s.foes, mine < best);
  rules.setFoes(s.foes); // „Noch einmal“ ist eine Revanche
  store.earn(coins);
  if (won) {
    markStyle(playing.id);
    playing.markWin(s);
    if (s.rounds === ROUNDS.at(-1)) store.reach("lang");
  }
  if (rules.isCustom(s.rules)) store.reach("hausregeln");
  const news = newsFor(coins);
  $("winTitle").textContent = t(won ? "won" : mine < best ? "lost" : "tied");
  $("winText").textContent = playing.finalText(s);
  $("winSpeech").replaceChildren(...lastWord(s, won, mine < best));
  openEnd(news, coins, won ? "won" : mine < best ? "lost" : "tied");
}
// Erfolge für einen Sieg, die damit zu tun haben, womit und wo man spielt
function markStyle(id) {
  store.mark(id, "sieg");
  if (currentDesign().own) store.reach("sieg-eigen");
  store.mark("grounds", currentBackground().id);
  if (currentBackground().zones) store.reach("duell");
  if (![currentDesign(), currentSleeve(), currentBackground(), currentAccessory(), currentAvatar()].some((item) => item.free && !item.own)) store.reach("stil");
}
// Was die Partie gebracht hat: Münzen, Erfolge, veredelte Karten
function newsFor(coins) {
  const fresh = [
    ...(coins ? [{ icon: "coins", label: t("earnedCoins", coins, store.get("coins")) }] : []),
    ...earned().filter((a) => !earnedBefore.includes(a.id)).map((a) => ({ sign: signOf(a), label: t("newAchievement", a.name) })),
    ...refined.map(([card, f]) => ({ icon: "sparkles", label: t(`refined.${f.id}`, cardLabel(card)) })),
  ];
  acknowledge(); // sie stehen gleich im Fenster
  return fresh;
}
// result: won, lost oder tied · below: was unter den Knöpfen steht
function openEnd(fresh, coins, result, below = []) {
  $("winBelow").replaceChildren(...below);
  $("againBtn").hidden = false;
  $("againBtn").textContent = t("duel.plainAgain");
  $("otherBtn").hidden = true;
  $("winAgain").textContent = "";
  $("winUnlocks").replaceChildren(...fresh.map((item) => {
    const p = document.createElement("p");
    p.className = "unlock";
    p.append(item.sign || icon(item.icon), item.label);
    return p;
  }));
  openSheet($("winDialog"), { sound: null, weighty: true });
  if (result !== "tied") play(result === "won" ? "siegpartie" : "niederlagepartie");
  const music = result === "won" ? 1500 : 2300; // Münzen und Erfolge klingen, wenn das Klavier ausklingt
  if (coins) play("muenzen", { delay: result === "tied" ? 200 : music });
  if (fresh.length > (coins ? 1 : 0)) play("erfolg", { delay: music + 700 });
}

// Zum Schluss sagt eine Figur etwas, die beste der Gegner. Zwei Sätze für jeden Ausgang, abwechselnd nach Zahl der Spiele
function lastWord(s, won, lost) {
  if (!won && !lost) return [];
  const [id] = s.foes.map((foe, i) => [foe, s.scores[i + 1]]).filter(([foe]) => FIGURES.includes(foe)).sort((a, b) => b[1] - a[1])[0] || [];
  // Hat ein anderer gewonnen als die Figur, passt keiner der Sätze
  if (!id || (lost && s.scores[s.foes.indexOf(id) + 1] < Math.max(...s.scores))) return [];
  const lines = t(`say.${id}`)[won ? "loses" : "wins"];
  return [speech(id, lines[store.gameStats(playing.id)[`played.${id}`] % lines.length])];
}

/* ---------- Gegen Menschen ---------- */
// Der Tisch für ein Duell; auch noch einmal, wenn der Stand vom Server neu geholt wurde
function startDuel(duel, goOn = false) {
  Object.assign(duel.on, { renew: () => startDuel(duel, true), over: () => { game?.stop(); showDuelEnd(duel); }, again: () => renderAgain(duel), async next(rematch) { await closeSheet($("winDialog")); if (currentDuel() === rematch) startDuel(rematch); } });
  begin(duelGame(duel), false, (s) => showDuelEnd(duel, s), goOn);
  if (duel.over) duel.on.over(); // aufgegeben, ehe der Tisch zuhörte, etwa während das vorige Ergebnis zuging
}
// Wer die Seite neu lädt, ist gleich wieder am Tisch
async function enterDuel() {
  const here = routed;
  let duel = currentDuel();
  if (!duel) {
    $("statusText").textContent = t("duel.connecting");
    duel = await resume().catch(() => null);
  }
  if (routed !== here) return;
  if (!duel) return goHome(true);
  startDuel(duel);
}
// Gibt jemand noch in der ersten Runde auf, ist nichts gespielt: Ein solcher Sieg steht nur in der Bilanz beim Server und bringt weder Münzen noch Erfolge.
// Sonst ließe sich beides mit einem Freund sammeln, der zehnmal gleich aufgibt
const tooSoon = ({ outcome, record }) => outcome === "won" && !record;
// Zählt das Ergebnis, s. resultFor() in server/konten/partien.mjs; liefert die Münzen. Aufgeben bringt keine, und was ein Bot für einen gewonnen hat, auch nicht. Unter Freunden bringt
// ein Sieg nicht mehr als einer gegen „Leicht“, und ein Gast zählt nicht als neues Gesicht: Beides ließe sich sonst mit einem zweiten Fenster sammeln
function countDuel(result) {
  if (tooSoon(result)) return 0;
  const { id: match, game: id, outcome, reason, quit, away, foes, scores, record, versus, friends } = result, won = outcome === "won", ids = foes.map(({ bot }) => bot || HUMAN);
  const coins = quit[0] || away[0] || !record ? 0 : Math.round(PLAY[id].coins({ scores, rules: record.rules }) * (won && !friends ? factorOf(ids) : 1));
  if (outcome !== "none") store.recordGame(id, won, reason === "resigned" ? [HUMAN] : ids, outcome === "lost"); // eine Figur, die nur mitspielte, ist dann nicht besiegt
  if (won) store.mark(id, "sieg");
  const upTo = (n, list, value) => { if ((store.get("marks")[list] || []).length < n) store.mark(list, value); }; // mehr braucht kein Erfolg
  if (outcome !== "none") foes.filter((foe) => !foe.bot && !foe.guest).forEach((foe) => upTo(5, "met", foe.name));
  if (reason === "played" && !away[0]) store.reach("m-erste");
  if (won && !foes.some((foe) => foe.guest)) upTo(10, "duelsWon", match);
  if (reason === "played" && GAMES.find((g) => g.id === id).rules.isCustom(record.rules)) store.reach("hausregeln");
  if (won && versus?.some((v) => v?.lost)) store.reach("m-revanche");
  store.earn(coins);
  if (record) archive.add(record);
  return coins;
}
// s: der Stand am Ende, wenn der Tisch bis dorthin kam
async function showDuelEnd(duel, s = null) {
  if (duel.shown) return;
  duel.shown = true;
  clock(false);
  const result = await duel.result, { outcome, reason, scores, foes, quit, away, record, versus } = result;
  if (currentDuel() !== duel) return;
  const known = ["played", "resigned"].includes(reason); // sonst: void, alle waren weg, oder s. nothing() in js/duel.js
  const first = known && await claim(result.id).catch(() => false); // sonst zählt es beim nächsten Start
  if (currentDuel() !== duel) return;
  const coins = first ? countDuel(result) : 0;
  if (first && outcome === "won" && !tooSoon(result)) {
    markStyle(duel.game);
    if (s) playing.markWin(s);
  }
  lastMatch = first && record ? Promise.resolve(record.id) : null;
  $("realBtn").hidden = true;
  $("reviewBtn").hidden = !lastMatch;
  const names = (gone) => foes.filter((foe, i) => gone[i + 1]).map((foe) => foe.name), left = names(away.map((x, i) => x || quit[i]));
  const why = !known ? [`duel.${reason}`] : quit[0] ? ["duel.youResigned"] : reason === "resigned" ? ["duel.foeResigned", names(quit)] : away[0] ? ["duel.youLeft"]
    : outcome === "none" ? ["duel.noCount", left] : left.length ? ["duel.foeLeft", left] : null;
  const standing = { scores, foes: foes.map(({ bot }) => bot || HUMAN), people: foes.map((foe) => (foe.bot ? null : foe)) };
  $("winTitle").textContent = t({ gone: "duel.goneTitle", signedOut: "duel.signedOutTitle" }[reason] || (outcome === "none" ? "duel.noneTitle" : outcome));
  $("winText").textContent = [...(known ? [playing.finalText(standing)] : []), ...(why ? [t(...why)] : []), ...(tooSoon(result) ? [t("duel.tooSoon")] : [])].join(" ");
  $("winSpeech").replaceChildren(...(versus && outcome !== "none" ? versusLines(foes, versus) : []));
  openEnd(newsFor(coins), coins, outcome === "none" ? "tied" : outcome, known && !duel.friends ? avoidLines(foes, (name, on) => {
    duel.avoided = new Set([...duel.avoided || []].filter((x) => x !== name).concat(on ? name : []));
    if (on && duel.rematch?.wants[0]) duel.askAgain(false).catch(() => {});
    renderAgain(duel);
  }) : []);
  renderAgain(duel);
}
// Wer hinter „Noch einmal“ steckt: dieselben Leute, solange sie noch vor dem Ergebnis sitzen und man keinen davon meidet, sonst jemand Neues. Freunde lädt man neu ein
function renderAgain(duel) {
  if (!duel.shown || currentDuel() !== duel || !duel.over) return;
  const never = duel.avoided?.size > 0, { there = [], wants = [] } = (!never && duel.rematch) || {}, here = duel.names((who) => there[who]), asked = duel.names((who) => there[who] && wants[who]), again = $("againBtn"), other = $("otherBtn"), waiting = here.length > 0 && wants[0];
  const heard = $("winAgain").textContent;
  again.dataset.way = here.length ? waiting ? "stop" : "again" : "other";
  other.textContent = t("duel.other", duel.foes.length);
  again.textContent = { stop: t("duel.againStop"), again: t("duel.again") }[again.dataset.way] || other.textContent;
  again.hidden = !here.length && (duel.friends || duel.over.reason === "signedOut");
  other.hidden = !here.length || duel.friends;
  $("winAgain").textContent = waiting ? t("duel.againWait", duel.names((who) => there[who] && !wants[who])) : asked.length ? t("duel.againWanted", asked) : duel.seen && !here.length && !never ? t("duel.againGone", duel.names(() => true)) : "";
  if (asked.length && !waiting && $("winAgain").textContent !== heard) {
    navigator.vibrate?.(30);
    play("wahl");
    callBack($("winAgain").textContent, { notify: true });
  }
  duel.seen ||= here.length > 0;
}
async function leaveDuel() {
  const duel = currentDuel();
  if (!duel || duel.over) return goHome(true);
  if (!await askLeave(duel) || duel.over) return;
  try { await duel.resign(); } catch { await tellError("account.offline"); }
}
// Auf der Startseite: Läuft noch eine Partie, oder ist inzwischen eine zu Ende?
async function lookForDuels(waits = false) {
  const here = location.hash;
  const back = await checkDuels(countDuel, (match) => request("POST", "play/leave", { match }), waits);
  if (!back || location.hash !== here) return;
  await settled();
  history.pushState({ fromHome: true }, "", back === true ? DUEL : ROOM + back);
  route();
}
// Eine Einladung unter Freunden, s. js/friends.js: Sie liegt über der Startseite, und sobald alle da sind, geht es an den Tisch
async function showRoom(code) {
  const here = routed, duel = await openRoom(code);
  if (routed !== here) return;
  if (!duel) return goHome(true);
  await settled();
  history.replaceState(history.state, "", DUEL);
  route();
}

// Ein Deck aus einem Link, s. js/deck-share.js. Übernommen, liegt es gleich zum Ansehen da
async function showDeck() {
  const here = routed, deck = await openDeck(here);
  if (routed !== here) return;
  await goHome(true);
  if (deck) openViewer(DECK, { build: deck });
}

// Ansichten hängen an der Adresse (hash in games.js), damit die Zurück-Taste am Handy funktioniert
const REPLAY = "#partie/", DUEL = "#duell", WATCH = "#zuschauen", ROOM = "#freund/", DECK_LINK = "#deck/";
const place = () => (GAMES.some((g) => g.hash === location.hash) || [DUEL, WATCH].includes(location.hash) || [REPLAY, ROOM, DECK_LINK].some((x) => location.hash.startsWith(x)) ? location.hash : "");
function route() {
  const next = GAMES.find((g) => g.hash === location.hash), past = place().startsWith(REPLAY), duel = place() === DUEL, watch = place() === WATCH;
  const table = !!next || past || duel || watch, from = routed;
  routed = place();
  if ((from === DUEL || from?.startsWith(ROOM)) && !duel) letGo();
  note("Ansicht:", routed || "Startseite");
  reviewing = past || watch;
  forget(); // was offen war, steht im Verlauf einen Eintrag davor: Zurück führt wieder dorthin, etwa in die Liste der früheren Spiele
  document.querySelectorAll("dialog[open]").forEach((d) => (d.id === "viewer" ? d.close() : closeSheet(d)));
  document.documentElement.dataset.view = table ? "game" : "home";
  document.documentElement.toggleAttribute("data-review", past || watch);
  document.documentElement.toggleAttribute("data-watch", watch);
  document.documentElement.toggleAttribute("data-duel", duel);
  $("home").hidden = table;
  $("table").hidden = $("backBtn").hidden = !table;
  $("statusText").textContent = $("statusRound").textContent = "";
  const first = takeHome();
  homeHand?.destroy();
  homeHand = null;
  if (table) first?.destroy();
  if (next) startGame(PLAY[next.id], !!history.state?.lesson);
  else if (past) showMatch(location.hash.slice(REPLAY.length));
  else if (duel || watch) {
    game?.destroy();
    game = lesson = null;
    if (duel) enterDuel();
    else showOthers();
  }
  else {
    clock(false);
    game?.destroy();
    game = null;
    musicFor("menue");
    if (from === DUEL) setTimeout(lookForDuels, 900); // vielleicht nur mit „Zurück“ vom Tisch gegangen
    if (from === WATCH && !routed) settled().then(() => { if (!routed) chooseMatch(watched.id, watched); });
    homeHand = first || showHome();
    if (routed.startsWith(ROOM)) showRoom(routed.slice(ROOM.length));
    if (routed.startsWith(DECK_LINK)) showDeck();
  }
}

// Zwei anderen zusehen. Von dort geht es zurück zur Gegnerwahl, aus der man kam, auch wenn man selbst spielen will
let watched = null; // { id: das Spiel, again: Ob eine liegen gebliebene Partie weitergehen soll, ist schon gefragt }
function showOthers() {
  clock(false);
  musicFor("menue");
  watched = { id: history.state?.game || "koikoi", again: !!history.state?.game };
  $("table").replaceChildren();
  game = startWatching($("table"), watched.id, {
    onStatus(text, round) {
      $("statusText").textContent = text;
      $("statusRound").textContent = round;
    },
    onRoom: () => game && showTrays(game.boxes),
    onPlay: goHome,
  });
  showTrays(game.boxes);
}

// Eine gespielte Partie aus dem Archiv
async function showMatch(id) {
  clock(false);
  game?.destroy();
  game = lesson = null;
  const here = routed, record = await archive.get(id);
  if (routed !== here || game) return; // inzwischen woanders
  musicFor("menue");
  try {
    $("table").dataset.game = record.game;
    game = startReplay($("table"), PLAY[record.game], record, {
      onStatus(text, round) {
        $("statusText").textContent = text;
        $("statusRound").textContent = round;
      },
      onRoom: () => game && showTrays(game.boxes),
    });
    showTrays(game.boxes);
  } catch (e) {
    console.warn(e);
    $("table").replaceChildren();
    $("statusText").textContent = t("review.broken");
  }
}
const openMatch = (id) => {
  if (routed === REPLAY + id) return closeSheet($("settingsDialog")); // liegt schon am Tisch
  history.pushState({ fromHome: true }, "", REPLAY + id);
  route();
};

// left: Ein Duell ist zu Ende oder verlassen, sonst fragt es nach
let leaving = null; // schon unterwegs: Ein zweites „Zurück“ im Verlauf führte aus der App hinaus
function goHome(left = false) {
  if (routed === DUEL && left !== true && !currentDuel()?.over) return leaveDuel();
  return leaving ??= toHome().finally(() => { leaving = null; });
}
async function toHome() {
  await settled();
  if (history.state?.fromHome) {
    history.back();
    await new Promise((done) => { addEventListener("popstate", () => setTimeout(done), { once: true }); setTimeout(done, 2000); });
  } else {
    history.replaceState(null, "", location.pathname + location.search);
    route();
  }
}

// Fokusring nur bei Tastaturbedienung (s. style.css)
addEventListener("keydown", (e) => { if (!e.key.startsWith("Arrow")) document.documentElement.dataset.keys = ""; }, true);
addEventListener("pointerdown", () => { delete document.documentElement.dataset.keys; }, true);

// Dreht man das Handy, lässt iOS die installierte App manchmal um die Höhe der Statusleiste nach oben gescrollt stehen
// (scrollY etwa -60). Zu sehen ist das nicht, aber jede Berührung trifft dann, was so weit darüber liegt: Die Knöpfe der
// Kopfzeile reagieren erst darunter. Die Seite selbst scrollt nie, also darf sie nach jeder neuen Größe an den Anfang.
// Mehrmals, weil iOS sie auch erst am Ende der Drehung verschiebt
let settling = [];
function settle() {
  settling.forEach(clearTimeout);
  settling = [0, 350, 1000].map((ms) => setTimeout(() => {
    const typing = document.activeElement?.matches(".deck-name, .field input"); // die Tastatur schiebt das Feld ins Bild
    if (!typing && !(visualViewport?.scale > 1.01)) toStart(); // und wer hineinzoomt, will den Ausschnitt behalten
  }, ms));
}
for (const type of ["resize", "orientationchange", "pageshow"]) addEventListener(type, settle);
visualViewport?.addEventListener("resize", settle);
setupStatusTap();

// Anderes Design: Karten auf dem Tisch und auf der Startseite neu zeichnen. Hat nur eine Karte eine andere Veredelung, wechselt sie, wo sie liegt
function redrawCards() {
  const before = drawn, now = drawn = lookOfCards(), refined = DECK.filter((_, i) => now.finishes[i] !== before.finishes[i]).map((card) => card.id);
  if (now.deck === before.deck) {
    if (refined.length) for (const place of [game, homeHand]) place?.refinish(refined);
    return;
  }
  game?.redraw();
  // Verdecken Shop oder Einstellungen die Hand, fliegen die Karten erst nach dem Schließen ein
  const covering = [$("shopDialog"), $("settingsDialog")].filter((sheet) => sheet.open && homeHand?.under(sheet.getBoundingClientRect().bottom));
  homeHand?.redraw(covering.length ? Promise.all(covering.map((sheet) => new Promise((done) => sheet.addEventListener("close", done, { once: true })))) : undefined);
}

const shop = setupShop({
  onDesign: redrawCards,
  async onAccessory() {
    const before = shownAccessory;
    shownAccessory = currentAccessory().id;
    if ((before === "keines") !== (shownAccessory === "keines")) game?.accessory();
    await applyAccessory();
  },
  onAvatar() { game?.avatar(); },
});
const settings = setupSettings({
  onMatch: openMatch,
  version: VERSION,
  shop,
  onHints() { game?.hints(); },
  onLanguage() { (game || homeHand)?.rename(); renderOnline(); },
  onImport() {
    clock(false);
    game?.destroy();
    game = null;
  },
  onReset() { // sonst gälten gelöschte Erfolge im laufenden Spiel noch als schon geschafft
    const still = earned().map((a) => a.id);
    earnedBefore = earnedBefore.filter((id) => still.includes(id));
  },
});
setupKeys({
  table: () => game,
  help: () => settings.show("tasten"),
  settings: () => settings.show(""),
  music() {
    store.set("music", !store.get("music"));
    applyVolume();
    return true;
  },
});
setupAchievements();
setupRules();
setupViewer(redrawCards);
setupGameDialogs();
setupOpponentPicker(settings.show);
setupDuelDialog();
// Liegt noch eine Partie da: weiterspielen oder neu? Und wenn neu: gegen wen? Liefert "resume", "new", "abort", "human", "watch", die Adresse einer Einladung oder null.
// Die alte Partie bleibt liegen, bis der Gegner gewählt ist. back: Man kommt vom Zuschauen, s. showOthers()
async function askMatch(id, back = null) {
  const { rules } = GAMES.find((g) => g.id === id);
  const match = back?.again ? null : savedMatch(PLAY[id]);
  const answer = match ? await PLAY[id].askResume(match) : "new";
  if (answer === "new") {
    const before = musicFor("wahl"), foes = await pickOpponents(id, rules.foes(), !!back || rules.human(), !!back);
    if (!foes) { if (!routed) before(); return null; } // oder es ging inzwischen in ein Duell
    if (foes === "watch") return foes;
    if (foes.room) return ROOM + foes.room;
    if (foes[0] === HUMAN) { rules.setHuman(); return "human"; } // die alte Partie bleibt liegen
    rules.setFoes(foes);
  }
  if (answer === "new" || answer === "abort") store.setMatch(id, null);
  return answer;
}
const viewOf = (answer) => ({ human: DUEL, watch: WATCH })[answer] || (answer.startsWith(ROOM) ? answer : "");
async function chooseMatch(id, back) {
  const answer = await askMatch(id, back);
  if (answer === null || answer === "abort") return;
  await settled();
  history.pushState({ fromHome: true, game: id }, "", viewOf(answer) || GAMES.find((g) => g.id === id).hash);
  route();
}
for (const { id, hash } of GAMES) {
  $(`${id}Btn`).addEventListener("click", () => chooseMatch(id));
  // Am Ende der Spielregeln, die sich nur von der Startseite aus öffnen lassen
  document.querySelector(`[data-lesson="${id}"]`).addEventListener("click", () => {
    history.pushState({ fromHome: true, lesson: true }, "", hash);
    route();
  });
}
// Nach dem Lernspiel gleich eine richtige Partie
$("realBtn").addEventListener("click", async () => {
  if (!await closeSheet($("winDialog"))) return; // doppelt gedrückt
  const answer = await askMatch(playing.id);
  if (answer === null) return openSheet($("winDialog"));
  if (answer === "abort") return goHome();
  await settled();
  history.replaceState({ ...history.state, lesson: false, game: playing.id }, "", viewOf(answer) || location.hash);
  route();
});
$("backBtn").addEventListener("click", goHome);
$("homeBtn").addEventListener("click", () => goHome(true));
$("reviewBtn").addEventListener("click", async () => {
  const id = await lastMatch;
  await settled();
  history.replaceState({ ...history.state, lesson: false }, "", REPLAY + id);
  route();
});
$("againBtn").addEventListener("click", async () => {
  if (routed !== DUEL) { closeSheet($("winDialog")); return startGame(); }
  const { way } = $("againBtn").dataset;
  if (way === "other") return meetOther();
  try { await currentDuel()?.askAgain(way === "again"); } catch { currentDuel()?.shut(); }
});
$("otherBtn").addEventListener("click", meetOther);
async function meetOther() {
  if (!await closeSheet($("winDialog"))) return; // doppelt gedrückt: Die zweite Suche bräche die erste ab
  const { id } = playing, { rules, hash } = GAMES.find((g) => g.id === id), found = await findFoe(id);
  if (routed !== DUEL) return;
  if (!found) return goHome(true);
  if (found !== "bot") return startDuel(found);
  rules.setFoes(rules.foes().map(() => "mittel"));
  store.setMatch(id, null);
  await settled();
  history.replaceState(history.state, "", hash);
  route();
}
$("winDialog").addEventListener("cancel", (e) => { e.preventDefault(); goHome(true); });
document.addEventListener("visibilitychange", () => clock(!!game && !$("winDialog").open));
route();
setupBack(() => { if (place() !== routed) route(); });
reopenViewer();
offerLog();
setupAccount();
setupOnline();
// Eben angemeldet: Sind die Einstellungen zu, geht es vielleicht gleich zurück in eine laufende Partie
let wasIn = isSignedIn(), justIn = false;
addEventListener("account", () => { const now = isSignedIn(); if (now !== wasIn) justIn = now; wasIn = now; });
$("settingsDialog").addEventListener("close", () => { if (justIn && !routed) { justIn = false; setTimeout(lookForDuels, 300); } });
addEventListener("duelwaits", () => lookForDuels(true)); // die Suche abgebrochen, aber da saß schon jemand
const greet = () => { const { state, busy, at } = account(); if (state === "in" && !busy && at) store.reach("m-konto"); }; // erst wenn da ist, was das Konto schon weiß
addEventListener("account", greet);
greet();
if (!routed) setTimeout(lookForDuels, 700);

// Ist die App beim letzten Mal abgestürzt, bietet sie das Protokoll davon an, s. log.js
async function offerLog() {
  const dialog = $("crashDialog"), standalone = navigator.standalone || matchMedia("(display-mode: standalone)").matches;
  setupSheet(dialog, [], null);
  $("crashCopy").addEventListener("click", async () => {
    const done = await copyReport();
    $("crashText").textContent = t(done ? "logCopied" : "logFailed");
    if (done) setTimeout(() => closeSheet(dialog), 1200);
  });
  const look = [currentDesign(), currentSleeve(), currentBackground(), currentAccessory()].map((item) => item.id).join(", ");
  const crashed = await startLog([`Version ${VERSION}, ${standalone ? "installiert" : "im Browser"}, ${innerWidth} × ${innerHeight} × ${devicePixelRatio}`, navigator.userAgent, `Aussehen: ${look}; Veredelungen: ${DECK.filter(finishOf).length}; abgenutzt: ${store.get("worn")}; Neigen: ${store.get("sway")}`].join("\n"));
  if (crashed && !document.querySelector("dialog[open]")) openSheet(dialog, { sound: null });
}

// Hat iOS die App neu geladen, während die Quelle eines Kartenbilds offen war: wieder zur Karte, s. leftViewer()
function reopenViewer() {
  const left = leftViewer();
  if (!left) return;
  const { ids, index, browse, story, hand } = left, more = { story, instant: true };
  if (hand && homeHand) homeHand.show(ids[index], more);
  else openViewer(ids.map(cardById), { index, browse, ...more });
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).catch(() => {});
  stockUp();
  if (currentDesign().own) loadDesign(currentDesign()).catch(() => {}); // aus vielen Designs, die kennt der Worker nicht
}
holdStamps();
setTimeout(readAhead, 1500); // erst, wenn die Karten auf der Startseite ausgeteilt sind
