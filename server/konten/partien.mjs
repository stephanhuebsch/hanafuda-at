// Mehrspielermodus: bringt angemeldete Spieler zusammen und leitet ihre Partie, Koi-Koi zu zweit oder Hachi-Hachi zu dritt (s. spiele.mjs). Gehört zu
// konten.mjs. Die Gegenstelle im Browser ist js/duel.js, das Zuschauen js/watch.js.
//
// Der Server führt die Regeln selbst aus: Er mischt, prüft jeden Zug und schickt niemandem Karten, die dieser nicht sehen darf.
// Statt ihrer steht null da. Aufgedeckt wird eine Runde erst, wenn sie vorbei ist, auch für Zuschauer; sie sind also immer eine Runde hinterher.
//
// Zum Browser geht es über einen offenen Kanal (Server-Sent Events, GET /api/play/live), zurück über gewöhnliche Anfragen. Jeder sieht sich selbst als
// Spieler 0, side() dreht den Stand, turned() alle Listen. Eine Entscheidung hat eine laufende Nummer n: Damit holt man nach einer Unterbrechung nach, was fehlt, und eine
// doppelt geschickte zählt einmal.
//
// Ein Bot springt ein, wenn die Bedenkzeit um ist, und spielt weiter, solange jemand weg ist (away): die Verbindung GRACE lang fort oder MISSES
// Züge hintereinander verpasst. Wer zurückkommt, übernimmt wieder. Wer am Ende weg ist, hat verloren; wer blieb, hat gewonnen, wenn er den Bot
// schlägt, sonst zählt die Partie für ihn nicht. Wer aufgibt, verliert sofort; zu dritt spielt für ihn ein Bot zu Ende, bis nur noch einer da ist, der dann
// gewonnen hat. Sind alle weg, steht die Partie still und verfällt nach VOID.
//
// Findet sich für Hachi-Hachi kein dritter, sitzt dort nach THIRD eine Figur (bot). Die spielt ganz gewöhnlich mit: Wer gegen sie verliert, hat verloren.
// Bilanz und Spielstärke entstehen aus jedem Paar von Menschen für sich: Wer mehr Punkte hat, hat gegen den anderen gewonnen.
//
// Kommt ein Bot mit einem Stand nicht zurecht, spielt er irgendetwas Erlaubtes (anyMove() in spiele.mjs). Geht auch das nicht, wird die Partie abgebrochen und zählt nicht;
// die anderen Partien stört das nie.
//
// Mit Freunden (friends) spielt man nach einer Einladung (einladungen.mjs), nach eigenen Regeln und mit mehr Bedenkzeit. Solche Partien ändern die Spielstärke nicht, und niemand
// kann zuschauen. Eingeladene ohne Konto sind Gäste: Ihre id beginnt mit ~ und ergibt sich aus einem Cookie (konten.mjs). Von ihnen steht nichts in der Datenbank außer dem Namen
// in der laufenden Partie; ihr Ergebnis wartet nur im Arbeitsspeicher auf sie.
//
// Nach der Partie bleiben die Kanäle offen, solange das Ergebnis zu sehen ist (stream.match). Wollen alle, die noch da sind, eine Revanche, beginnt gleich die nächste (again).
//
// Laufende Partien liegen auch in der Datenbank und überstehen einen Neustart. Was hier gespeichert wird, steht in der Datenschutzerklärung.
import { firstDealer, matches as fitting } from "../../js/capture.js";
import { DECK, fair, shuffled } from "../../js/deck.js";
import { FIGURES, HUMAN, ROSTER, opponentOf } from "../../js/opponents.js";
import { avatarIn, openRooms } from "./einladungen.mjs";
import { START, rate, rested } from "./glicko.mjs";
import { GAMES, anyMove, needed, seatFor, turned } from "./spiele.mjs";

const V = 1; // Fassung dessen, was hin und her geht. Ältere Apps, die es nicht verstehen, bekommen „update“ und können nicht suchen
const BOT = opponentOf("mittel"); // springt für Menschen ein
// Millisekunden
const TURN = 45e3, EASY = 12e4; // Bedenkzeit, die man sieht; EASY: unter Freunden
const SLACK = 4e3; // dazu, bis der letzte Zug am Bildschirm angekommen ist
const LOTS = 15e3; // dazu am Beginn der Partie: ziehen, wer gibt
const GRACE = 45e3, VOID = 6e5;
const THIRD = 12e3; // so lange warten zwei auf einen dritten
const MISSES = 2;
const SHOWN = 36e5; // so lange kann man bei einer beendeten Partie noch zuschauen
const UNCLAIMED = 60; // Tage, die ein Ergebnis auf ein Gerät wartet, das es abholt
export const EMOTES = ["hallo", "glueck", "schoen", "gut", "danke", "ups", "wow", "moment"];
const STREAMS = 5; // offene Kanäle je Konto
const AVOIDED = 200; // so viele kann man meiden

const clone = structuredClone;
const isGuest = (id) => id.startsWith("~");

// sql, together, now, refuse, refuseFor, pack, unpack: aus konten.mjs
export function openGames({ db, sql, together, now, refuse, refuseFor, pack, unpack, began }) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS players (                       -- Spielstärke je Spiel, s. glicko.mjs
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, game TEXT NOT NULL, rating REAL NOT NULL, rd REAL NOT NULL, vol REAL NOT NULL, day INTEGER NOT NULL,
      PRIMARY KEY (account, game)
    ) STRICT;
    CREATE TABLE IF NOT EXISTS versus (                        -- die Bilanz von account gegen foe
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, foe TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, game TEXT NOT NULL,
      won INTEGER NOT NULL DEFAULT 0, lost INTEGER NOT NULL DEFAULT 0, tied INTEGER NOT NULL DEFAULT 0, day INTEGER NOT NULL, PRIMARY KEY (account, foe, game)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS versus_foe ON versus(foe);
    CREATE TABLE IF NOT EXISTS avoided (                       -- wen account nicht mehr treffen will
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, foe TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, day INTEGER NOT NULL, PRIMARY KEY (account, foe)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS avoided_foe ON avoided(foe);
    CREATE TABLE IF NOT EXISTS banned (account TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, day INTEGER NOT NULL) STRICT; -- darf nicht gegen Menschen spielen, s. hanafuda-konto
    CREATE TABLE IF NOT EXISTS games (id TEXT PRIMARY KEY, data TEXT NOT NULL) STRICT; -- laufende Partien
    CREATE TABLE IF NOT EXISTS results (                       -- Ergebnisse, die noch kein Gerät gezählt hat
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, match TEXT NOT NULL, day INTEGER NOT NULL, data BLOB NOT NULL, PRIMARY KEY (account, match)
    ) STRICT;
  `);
  const today = () => Math.floor(now() / 864e5);
  const games = new Map(); // id → laufende Partie
  const past = new Map(); // id → beendete, für Zuschauer und für Geräte, die gerade keine Verbindung haben
  const queue = new Map(); // konto → { game, avatar, since, told }: sucht Gegner; told: was er zuletzt über die anderen erfuhr
  const streams = new Map(); // konto oder gast → Menge offener Kanäle: { res, token, match: die Partie, die er zeigt, room: die Einladung, die er zeigt, friends: welche Regeln die App kennt, 0: nur die alten Vorgaben }

  /* ---------- Kanäle ---------- */
  const write = (stream, value) => {
    if (stream.res.writableLength > 1e6) return stream.res.destroy(); // nimmt nichts mehr an
    stream.res.write(`data: ${JSON.stringify(value)}\n\n`);
  };
  const tell = (account, value) => { for (const stream of streams.get(account) || []) write(stream, value); };
  const online = (account) => !!streams.get(account)?.size;
  const seat = (m, account) => m.players.findIndex((x) => x.id === account);
  const seats = (m) => m.players.map((_, q) => q);
  const playing = (m) => seats(m).filter((q) => m.players[q].id && !m.quit[q]); // Menschen, die nicht aufgegeben haben
  const manned = (m, q) => !!m.players[q].id && !m.quit[q] && !m.away[q]; // dort entscheidet gerade ein Mensch
  const gameOf = (account) => { for (const m of games.values()) if (playing(m).some((q) => m.players[q].id === account)) return m; return null; };
  // Allen am Tisch etwas sagen, jedem aus seiner Sicht
  const tellAll = (m, make) => { for (const p of playing(m)) tell(m.players[p].id, make(p)); };

  // Apps vor Version 292 kennen keine eigenen Regeln: Für sie gibt es die Partien mit Freunden nicht. Sie spielen auch nach dem, was früher für Koi-Koi voreingestellt war
  // (mehrmals „Koi-Koi“), und können dort erst wieder suchen, wenn sie sich aktualisiert haben
  // friends sagt, welche Fassung der Regeln eine App kennt, s. needed() in spiele.mjs. Ebenso geht es Apps vor Version 392 bei Hachi-Hachi. Eine Partie, die vorher begonnen hat, spielen sie noch
  // zu Ende: In ihren Regeln fehlt cards, und dann rechnet auch der Server wie damals
  const level = (query) => Number(query.get("friends")) || 0;
  // Gegen Unbekannte durften auch die ganz alten noch zu Ende spielen, solange sie die Regeln der Partie kennen
  const tooOld = (known, m) => known < needed(m.s.rules) && (m.friends || needed(m.s.rules) > 1);
  const shown = (m, query) => (m && tooOld(level(query), m) ? null : m);
  function live(res, { id: account, token, cookie }, query) {
    const mine = streams.get(account) || streams.set(account, new Set()).get(account);
    if (mine.size >= STREAMS) [...mine][0].res.end();
    const stream = { res, token: token.toString("hex"), match: null, room: null, friends: level(query) };
    mine.add(stream);
    res.writeHead(200, { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store", "X-Accel-Buffering": "no", ...(cookie && { "Set-Cookie": cookie }) });
    res.on("error", () => {});
    res.on("close", () => {
      mine.delete(stream);
      if (!mine.size) {
        if (streams.get(account) === mine) streams.delete(account);
        queue.delete(account);
        const m = gameOf(account);
        if (m) m.gone[seat(m, account)] = now();
      }
      if (stream.room) rooms.changed(account);
      if (past.has(stream.match)) renew(past.get(stream.match));
    });
    const m = shown(gameOf(account), query);
    if (m) back(m, seat(m, account));
    const wanted = query.get("match"), after = Number(query.get("after")), known = games.get(wanted) || past.get(wanted), p = known ? seat(known, account) : -1;
    if (p >= 0 && (known.over ? !m : !known.quit[p]) && Number.isInteger(after) && after >= 0 && after <= known.steps.length) {
      stream.match = known.id;
      for (let n = after; n < known.steps.length; n++) write(stream, stepFor(known, n, p));
      write(stream, known.over ? overFor(known, p) : statusFor(known, p));
      if (known.over) renew(known);
    } else if (m) {
      stream.match = m.id;
      write(stream, viewFor(m, seat(m, account)));
    } else if (query.has("room")) {
      stream.room = query.get("room").toUpperCase();
      if (!rooms.arrived(account, stream.room)) write(stream, { type: "room", code: stream.room, gone: true });
    } else write(stream, { type: "none" });
  }
  const ping = () => { for (const mine of streams.values()) for (const stream of mine) write(stream, { type: "ping" }); };
  // token: nur die Kanäle dieser Anmeldung · except: alle anderen
  function hangUp(account, { token, except } = {}) {
    for (const stream of streams.get(account) || []) {
      if (token && stream.token !== token.toString("hex")) continue;
      if (except && stream.token === except.toString("hex")) continue;
      stream.res.end();
    }
  }

  /* ---------- Was ein Spieler zu sehen bekommt ---------- */
  const nameOf = ({ id, name }) => sql("SELECT name FROM accounts WHERE id = ?").get(id)?.name ?? name; // inzwischen umbenannt?
  const personOf = (x) => (x.bot ? { bot: x.bot } : { name: nameOf(x), avatar: x.avatar, ...(isGuest(x.id) && { guest: true }) });
  const around = (m, p) => turned(seats(m), p).slice(1); // die anderen, wie p sie der Reihe nach sieht
  const foesOf = (m, p) => around(m, p).map((q) => personOf(m.players[q]));
  const sideOf = (m, s, p) => GAMES[m.game].side(s, p);
  const versusOf = (account, foe, game) => {
    const row = sql("SELECT won, lost, tied FROM versus WHERE account = ? AND foe = ? AND game = ?").get(account, foe, game);
    return { won: row?.won || 0, lost: row?.lost || 0, tied: row?.tied || 0 };
  };
  const versusFor = (m, p) => around(m, p).map((q) => (hasAccount(m, p) && hasAccount(m, q) ? versusOf(m.players[p].id, m.players[q].id, m.game) : null));
  const hasAccount = (m, q) => !!m.players[q].id && !isGuest(m.players[q].id);
  // Runde k, so wie p sie beginnt. Mit Sofortpunkten ist sie schon vorbei und liegt offen
  const dealFor = (m, k, p) => { const start = sideOf(m, m.rounds[k].start, p); return { k, start: start.phase === "roundEnd" ? start : GAMES[m.game].masked(start) }; };
  // Entscheidung n. drawn: was danach vom Stapel kam · full: Damit endete die Runde, so lag sie von Anfang an · deals: die nächste
  function stepFor(m, n, p) {
    const { who, move, drawn, auto, ended, dealt = [] } = m.steps[n];
    return { type: "step", match: m.id, n, who: seatFor(who, p, m.players.length), move, drawn, auto, ...(ended !== undefined && { full: sideOf(m, m.rounds[ended].start, p) }),
      deals: dealt.map((k) => dealFor(m, k, p)), ...(n === m.steps.length - 1 && !m.over && { clock: clockFor(m, p) }) };
  }
  // Die Bedenkzeit; ms ist null, wenn keine läuft
  const clockFor = (m, p) => ({ who: seatFor(m.s.turn, p, m.players.length), ms: m.idle || !manned(m, m.s.turn) ? null : Math.max(0, m.until - now()) });
  const statusFor = (m, p) => ({ type: "status", match: m.id, away: turned(m.away, p), quit: turned(m.quit, p), clock: clockFor(m, p) });
  function viewFor(m, p) {
    const k = m.rounds.length - 1, base = m.rounds.slice(0, k).reduce((n, r) => n + r.moves.length, 0), fresh = !m.steps.length && now() - m.at < 2e4;
    return { ...statusFor(m, p), type: "match", id: m.id, game: m.game, friends: !!m.friends, rules: m.s.rules, rounds: m.s.rounds, foes: foesOf(m, p), versus: versusFor(m, p), lots: m.lots.map((cards) => turned(cards, p)),
      fresh, deals: (fresh ? m.rounds.map((_, i) => i) : [k]).map((i) => dealFor(m, i, p)), base: fresh ? 0 : base, steps: m.steps.slice(base).map((_, i) => stepFor(m, base + i, p)) };
  }
  const overFor = (m, p) => ({ type: "over", match: m.id, ...resultFor(m, p), versus: versusFor(m, p) });
  // outcome: won, lost, tied oder none (zählt nicht) · reason: played, resigned oder void · quit, away: wer aufgegeben hat und wer am Ende nicht da war · record: fürs
  // Archiv, wie recordOf() in js/record.js
  function resultFor(m, p) {
    const outcome = outcomeOf(m, p), scores = turned(m.s.scores, p), foes = foesOf(m, p);
    const played = m.rounds.filter((r) => r.done).map(({ start, moves }) => ({ start: sideOf(m, start, p), moves }));
    return { id: m.id, game: m.game, ...(m.friends && { friends: true }), outcome, reason: m.quit[p] ? "resigned" : m.over.reason, quit: turned(m.quit, p), away: turned(m.away, p), foes, scores, record: !played.length ? null : {
      v: 1, id: `${m.id}-${p}`, game: m.game, kind: "human", at: now(), foes: foes.map(({ bot }) => bot || HUMAN), people: foes.map((x) => (x.bot ? null : x)), outcome, rules: { ...m.s.rules },
      rounds: played.length, scores, fav: false, played, review: played.map(() => null) } };
  }

  /* ---------- Gegner suchen ---------- */
  const banned = (account) => !!sql("SELECT 1 FROM banned WHERE account = ?").get(account);
  function strength(account, game) {
    const row = sql("SELECT rating, rd, vol, day FROM players WHERE account = ? AND game = ?").get(account, game);
    return row ? rested(row, today() - row.day) : START;
  }
  function seek({ id: account }, { game = "koikoi", avatar, v }) {
    if (v !== V) refuse(409, "update");
    if (!Object.hasOwn(GAMES, game)) refuse(400, "broken");
    if (banned(account)) refuseFor(403, "broken", "banned");
    if (!online(account)) refuse(409, "noStream");
    const m = gameOf(account), known = Math.min(...[...streams.get(account)].map((stream) => stream.friends));
    if (m) {
      if (tooOld(known, m)) refuse(409, "update");
      tell(account, viewFor(m, seat(m, account)));
      return {};
    }
    if (isGuest(account)) refuse(401, "signedOut");
    if (known < needed(GAMES[game].usual)) refuse(409, "update");
    queue.set(account, { game, avatar: avatarIn(avatar), since: now() });
    pair();
    tellWaiting();
    return {};
  }
  // match: Im selben Augenblick hat sich doch noch jemand gefunden
  const unseek = ({ id: account }) => { queue.delete(account); return { match: !!gameOf(account) }; };
  const apart = (a, b) => !!sql("SELECT 1 FROM avoided WHERE (account = ? AND foe = ?) OR (account = ? AND foe = ?)").get(a, b, b, a);
  // Am liebsten ähnlich stark; je länger jemand wartet, desto egaler wird es. Wer jemanden meidet, trifft ihn nie, auch zu dritt nicht
  function pair() {
    for (const [game, { seats: size }] of Object.entries(GAMES)) {
      const waiting = [...queue].filter(([, q]) => q.game === game).map(([account, q]) => ({ account, ...q, rating: strength(account, game).rating, room: 200 + (now() - q.since) / 1000 * 40 }))
        .sort((a, b) => a.since - b.since);
      while (waiting.length > 1) {
        const a = waiting.shift(), off = (b) => Math.abs(a.rating - b.rating);
        const mates = [];
        for (const b of waiting.filter((x) => off(x) <= Math.max(a.room, x.room)).sort((x, y) => off(x) - off(y))) {
          if (mates.length < size - 1 && ![a, ...mates].some((x) => apart(x.account, b.account))) mates.push(b);
        }
        if (!mates.length || (mates.length < size - 1 && now() - Math.max(a.since, ...mates.map((b) => b.since)) < THIRD)) continue;
        for (const b of mates) waiting.splice(waiting.indexOf(b), 1);
        begin(game, [a, ...mates]);
      }
    }
  }
  // Wer sucht, sieht, wie viele andere das auch tun, je Spiel, aber nicht wer (others). Wer einander meidet, zählt füreinander nicht: Sonst sähe man jemanden
  // suchen, den man nie trifft, und wüsste Bescheid. there: So viele sind für eine Partie zu dritt schon da, man selbst mitgezählt; zu zweit bleibt es bei 1,
  // Apps vor Version 273 schrieben sonst, dass noch ein dritter fehlt
  function tellWaiting() {
    for (const [account, q] of queue) {
      const others = Object.fromEntries(Object.keys(GAMES).map((game) => [game, 0]));
      for (const [other, x] of queue) if (other !== account && !apart(account, other)) others[x.game]++;
      const now = JSON.stringify(others);
      if (q.told === now) continue;
      q.told = now;
      tell(account, { type: "queue", there: GAMES[q.game].seats > 2 ? others[q.game] + 1 : 1, others });
    }
  }

  /* ---------- Partie ---------- */
  // Jeder zieht eine Karte, der früheste Monat gibt; bei Gleichstand noch einmal (firstDealer() in js/capture.js)
  function drawLots(n) {
    const lots = [];
    do lots.push(shuffled(DECK.map((_, c) => c), fair).slice(0, n)); while (firstDealer(lots.at(-1)) === null);
    return lots;
  }
  // people: [{ account, avatar, name }], der Name nur bei Gästen
  function begin(id, people, { rules, rounds, friends = false } = {}) {
    const game = GAMES[id], lots = drawLots(game.seats), s = game.create(firstDealer(lots.at(-1)), rules, rounds);
    const players = shuffled(people, fair).map(({ account, avatar, name }) => ({ id: account, name: nameOf({ id: account, name }), avatar }));
    if (players.length < game.seats) players.push({ id: null, bot: shuffled(FIGURES.filter((x) => ROSTER.includes(x)))[0] });
    const none = (value) => players.map(() => value);
    const m = { v: V, id: `${now().toString(36)}-${Math.floor(fair() * 36 ** 6).toString(36).padStart(6, "0")}`, game: id, friends, at: now(), players, s, lots, rounds: [], steps: [], since: now(), until: 0, botAt: 0,
      missed: none(0), away: none(false), quit: none(false), gone: none(null), idle: null, over: null };
    games.set(m.id, m);
    began(id, friends);
    const before = new Set(); // die Ergebnisse, vor denen sie gerade noch saßen
    for (const { account } of people) {
      queue.delete(account);
      for (const stream of [...streams.get(account) || []]) {
        if (tooOld(stream.friends, m)) { // ein zweites Gerät mit einer älteren App: Es meldet sich neu und erfährt von dieser Partie nichts
          streams.get(account).delete(stream);
          stream.res.end();
          continue;
        }
        before.add(stream.match);
        Object.assign(stream, { match: m.id, room: null });
      }
    }
    openRounds(m);
    wind(m, game.between + LOTS);
    save(m);
    tellAll(m, (p) => viewFor(m, p));
    for (const old of before) if (past.has(old)) renew(past.get(old));
  }
  const save = (m) => { sql("INSERT INTO games (id, data) VALUES (?, ?) ON CONFLICT DO UPDATE SET data = excluded.data").run(m.id, JSON.stringify(m, (key, value) => (key === "busy" ? undefined : value))); };

  // Trägt die eben gegebene Runde ein, mit Sofortpunkten auch gleich die danach. Liefert die Nummern
  function openRounds(m) {
    const dealt = [], { engine } = GAMES[m.game];
    for (;;) {
      const { rules, rounds, ...start } = m.s;
      m.rounds.push({ start: clone(start), moves: [], ms: [], done: m.s.phase === "roundEnd" });
      dealt.push(m.rounds.length - 1);
      if (m.s.phase === "hands") engine.begin(m.s); // was jemand auf der Hand hat, sieht man sich nur an
      if (m.s.phase !== "roundEnd") return dealt;
      engine.nextRound(m.s);
      if (m.s.phase === "matchEnd") return dealt;
    }
  }
  function wind(m, more = 0) {
    m.since = now();
    m.until = now() + (m.friends ? EASY : TURN) + SLACK + more;
    m.botAt = now() + 1500 + Math.random() * 1500 + more / 3;
  }

  // Führt eine Entscheidung aus und erzählt sie allen. move wie in js/record.js; was nicht geht, weist es ab, ohne etwas zu ändern
  function act(m, move, auto = false) {
    const { s } = m, { engine, between } = GAMES[m.game], who = s.turn, round = m.rounds.at(-1), step = { who, move, ...(auto && { auto }) };
    if (s.phase === "play" && move === "half") {
      if (!engine.canGiveUp?.(s)) refuse(400, "broken");
      engine.giveUp(s);
    } else if (s.phase === "play") {
      if (!Array.isArray(move) || !s.hands[who].includes(move[0])) refuse(400, "broken");
      const [card, wish] = move, hits = fitting(s.field, card), target = hits.includes(wish) ? wish : hits.length === 2 ? refuse(400, "broken") : hits[0] ?? null;
      step.move = target === null ? [card] : [card, target];
      engine.play(s, card, target);
      step.drawn = s.deck.at(-1);
      engine.draw(s);
    } else if (s.phase === "pick") {
      if (!fitting(s.field, s.drawn).includes(move)) refuse(400, "broken");
      engine.pick(s, move);
    } else {
      if (typeof move !== "boolean") refuse(400, "broken");
      engine.decide(s, move);
    }
    round.moves.push(step.move);
    round.ms.push(Math.min(6e4, now() - m.since));
    m.steps.push(step);
    if (s.phase === "roundEnd") {
      round.done = true;
      step.ended = m.rounds.length - 1;
      engine.nextRound(s);
      if (s.phase !== "matchEnd") step.dealt = openRounds(m);
    }
    wind(m, step.dealt ? between : 0);
    const last = s.phase === "matchEnd";
    if (last) m.over = { at: now(), reason: "played" };
    tellAll(m, (p) => stepFor(m, m.steps.length - 1, p));
    if (last) finish(m);
    else save(m);
  }

  function move({ id: account }, { match, n, move: wish }) {
    const m = games.get(match), p = m ? seat(m, account) : -1;
    if (p < 0 || m.quit[p]) refuse(409, "stale");
    const before = m.steps[n];
    if (before?.who === p && !before.auto && JSON.stringify(before.move) === JSON.stringify(wish)) return {}; // schon angekommen, nur die Antwort ging verloren
    if (n !== m.steps.length || m.s.turn !== p) refuse(409, "stale");
    back(m, p);
    act(m, wish);
    return {};
  }

  /* ---------- Weg und wieder da ---------- */
  const notify = (m) => tellAll(m, (p) => statusFor(m, p));
  function back(m, p) {
    m.gone[p] = null;
    m.missed[p] = 0;
    const was = m.away[p];
    m.away[p] = false;
    if (m.idle && was) { m.idle = null; wind(m); }
    else if (was && m.s.turn === p) wind(m); // die Bedenkzeit beginnt neu
    if (was) notify(m);
  }
  // Niemand mehr da, der zusieht: Dann wartet auch der Bot
  const rest = (m) => { if (!m.idle && playing(m).every((q) => m.away[q])) m.idle = now(); };
  function lose(m, p) {
    if (m.away[p]) return;
    m.away[p] = true;
    rest(m);
    if (m.s.turn === p) m.botAt = Math.min(m.botAt, now() + 1500);
    notify(m);
  }
  async function bot(m) {
    if (m.busy) return;
    m.busy = true;
    const n = m.steps.length, { bot: own, id } = m.players[m.s.turn], late = () => m.over || m.idle || m.steps.length !== n; // Der Mensch war schneller
    try {
      const wish = await GAMES[m.game].bot(clone(m.s), own ? opponentOf(own) : BOT);
      if (!late()) act(m, wish, !!id);
    } catch (e) {
      console.error("Bot:", e);
      if (!late()) act(m, anyMove(m.s), !!id);
    } finally { m.busy = false; }
  }
  // Mit dieser Partie stimmt etwas nicht. Ginge sie weiter, käme der Fehler zweimal in der Sekunde wieder
  function abandon(m, e) {
    console.error("Partie abgebrochen:", e);
    m.over ??= { at: now(), reason: "void" };
    try { finish(m); } catch (again) {
      console.error("Abbrechen:", again);
      games.delete(m.id);
      sql("DELETE FROM games WHERE id = ?").run(m.id);
    }
  }
  function check(m) {
    for (const p of playing(m)) if (m.gone[p] !== null && now() - m.gone[p] >= GRACE) lose(m, p);
    if (m.idle) {
      if (now() - m.idle > VOID) { m.over = { at: now(), reason: "void" }; finish(m); }
      return;
    }
    const p = m.s.turn, there = manned(m, p);
    if (now() < (there ? m.until : m.botAt)) return;
    if (there && !m.busy && ++m.missed[p] >= MISSES) lose(m, p);
    bot(m).catch((e) => abandon(m, e));
  }
  // Zweimal in der Sekunde: Wessen Zeit ist um?
  function tick() {
    for (const m of games.values()) try { check(m); } catch (e) { abandon(m, e); }
    for (const [id, m] of past) if (now() - m.over.at > SHOWN) past.delete(id);
    if (queue.size > 1) pair();
    rooms.tick();
    tellWaiting();
  }

  /* ---------- Ende ---------- */
  // Wie die Partie für p ausging. Vor einem Bot, der für jemanden einsprang, muss man liegen; dahinter zu liegen zählt nicht
  function outcomeOf(m, p) {
    const { scores } = m.s, others = seats(m).filter((q) => q !== p), most = (list) => Math.max(-Infinity, ...list.map((q) => scores[q]));
    if (m.quit[p]) return "lost";
    if (m.over.reason === "void") return "none";
    if (m.over.reason === "resigned") return m.away[p] ? "none" : "won"; // alle anderen haben aufgegeben
    if (m.away[p]) return "lost";
    if (scores[p] > most(others)) return "won";
    const honest = others.filter((q) => manned(m, q) || m.players[q].bot);
    return most(honest) > scores[p] ? "lost" : most(others.filter((q) => !honest.includes(q))) >= scores[p] ? "none" : "tied";
  }
  // Und für p gegen q allein
  function pairOf(m, p, q) {
    const gone = (x) => m.quit[x] || m.away[x], lead = Math.sign(m.s.scores[p] - m.s.scores[q]);
    if (m.quit[p]) return m.quit[q] ? "none" : "lost";
    if (m.over.reason === "void") return "none";
    if (m.over.reason === "resigned") return m.away[p] ? "none" : "won";
    if (m.away[p]) return gone(q) ? "none" : "lost";
    return lead > 0 ? "won" : gone(q) ? "none" : lead ? "lost" : "tied";
  }
  // Schreibt für p Spielstärke, Bilanz und das Ergebnis auf, das eines seiner Geräte abholt. before: wie stark alle vorher waren
  function settle(m, p, before) {
    const { id } = m.players[p], known = (q) => !!m.players[q].id && !!sql("SELECT 1 FROM accounts WHERE id = ?").get(m.players[q].id);
    if (!known(p)) return;
    const met = seats(m).filter((q) => q !== p && m.players[q].id).map((q) => ({ q, result: pairOf(m, p, q) })).filter(({ result }) => result !== "none");
    if (met.length && !m.friends) {
      const { rating, rd, vol } = rate(before[p], met.map(({ q, result }) => ({ ...before[q], score: { won: 1, tied: .5, lost: 0 }[result] })));
      sql("INSERT INTO players (account, game, rating, rd, vol, day) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET rating = excluded.rating, rd = excluded.rd, vol = excluded.vol, day = excluded.day")
        .run(id, m.game, rating, rd, vol, today());
    }
    for (const { q, result } of met) {
      if (known(q)) sql("INSERT INTO versus (account, foe, game, won, lost, tied, day) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET won = won + excluded.won, lost = lost + excluded.lost, tied = tied + excluded.tied, day = excluded.day")
        .run(id, m.players[q].id, m.game, ...["won", "lost", "tied"].map((x) => Number(x === result)), today());
    }
    if (m.quit[p] || m.over.reason !== "void") sql("INSERT OR REPLACE INTO results (account, match, day, data) VALUES (?, ?, ?, ?)").run(id, m.id, today(), pack(resultFor(m, p)));
  }
  const strengths = (m) => m.players.map(({ id }) => (id ? strength(id, m.game) : null));
  function finish(m) {
    together(() => {
      const before = strengths(m);
      for (const p of playing(m)) settle(m, p, before);
      sql("DELETE FROM games WHERE id = ?").run(m.id);
    });
    games.delete(m.id);
    past.set(m.id, m);
    tellAll(m, (p) => overFor(m, p));
    renew(m);
  }
  function leave({ id: account }, { match } = {}) {
    const m = gameOf(account);
    if (!m || (match && m.id !== match)) return {};
    const p = seat(m, account);
    m.quit[p] = true;
    together(() => settle(m, p, strengths(m)));
    tell(account, overFor(m, p));
    if (playing(m).length === 1) {
      m.over = { at: now(), reason: "resigned" };
      finish(m);
      return {};
    }
    rest(m);
    if (m.s.turn === p) m.botAt = Math.min(m.botAt, now() + 1500);
    save(m);
    notify(m);
    return {};
  }
  // Das Konto wird gelöscht: Die laufende Partie gilt als aufgegeben, und Zuschauer sehen seine letzten nicht mehr
  function forget(account) {
    leave({ id: account });
    queue.delete(account);
    rooms.forget(account);
    hangUp(account);
    for (const [id, m] of past) if (seat(m, account) >= 0) past.delete(id);
  }

  /* ---------- Revanche ---------- */
  // Wer noch vor dem Ergebnis sitzt (there) und wer eine Revanche will (wants). Wollen alle, die noch da sind, geht es mit ihnen gleich weiter. Meidet einer den anderen, erfährt er von
  // dessen Wunsch nichts, und der andere sieht nur, dass keine Antwort kommt; Freunde haben einander selbst eingeladen. Gespielt wird nach denselben Regeln wie eben: Die kennen alle Apps am Tisch
  function renew(m) {
    const people = seats(m).filter((q) => m.players[q].id), away = (a, b) => !m.friends && apart(m.players[a].id, m.players[b].id);
    const there = seats(m).map((q) => people.includes(q) && [...streams.get(m.players[q].id) || []].some((stream) => stream.match === m.id)), wants = there.map((x, q) => x && !!m.again?.[q]);
    const here = people.filter((q) => there[q]);
    if (here.length > 1 && here.every((q) => wants[q]) && !here.some((a) => here.some((b) => away(a, b)))) {
      m.again = null;
      return begin(m.game, here.map((q) => ({ account: m.players[q].id, avatar: m.players[q].avatar, name: m.players[q].name })), { rules: m.s.rules, rounds: m.s.rounds, friends: !!m.friends });
    }
    for (const p of here) {
      const news = { type: "again", match: m.id, there: turned(there, p), wants: turned(wants.map((x, q) => x && (q === p || !away(p, q))), p) };
      for (const stream of streams.get(m.players[p].id)) if (stream.match === m.id) write(stream, news);
    }
  }
  function again({ id: account }, { match, on = true }) {
    const m = past.get(match), p = m ? seat(m, account) : -1;
    if (p < 0) refuse(404, "gone");
    (m.again ??= seats(m).map(() => false))[p] = !!on;
    renew(m);
    return {};
  }

  /* ---------- Sprüche, Bilanz, Ergebnisse ---------- */
  function emote({ id: account }, { match, id }) {
    const m = games.get(match), p = m ? seat(m, account) : -1;
    if (p < 0 || m.quit[p] || !EMOTES.includes(id)) refuse(400, "broken");
    m.said ??= m.players.map(() => 0);
    if (now() - m.said[p] < 1500) refuse(429, "tooMany");
    m.said[p] = now();
    tellAll(m, (q) => ({ type: "emote", match, who: seatFor(p, q, m.players.length), id }));
    return {};
  }
  const here = ({ id: account }) => { const m = gameOf(account); if (m) back(m, seat(m, account)); return {}; };
  // Läuft etwas? Und was ging zu Ende, ohne dass es ein Gerät gezählt hat?
  function look({ id: account }, query) {
    const m = shown(gameOf(account), query), match = m && summary(m, seat(m, account));
    if (isGuest(account)) return { match, room: null, results: [...games.values(), ...past.values()].filter((x) => unclaimed(x, account)).map((x) => resultFor(x, seat(x, account))) };
    return { match, room: rooms.waiting(account),
      results: sql("SELECT data FROM results WHERE account = ? ORDER BY rowid").all(account).map(({ data }) => unpack(data)) };
  }
  const summary = (m, p) => ({ id: m.id, game: m.game, foes: foesOf(m, p), round: m.rounds.length, rounds: m.s.rounds, scores: turned(m.s.scores, p) });
  // Hat ein Gast dieses Ergebnis noch nicht abgeholt?
  const unclaimed = (m, id) => { const p = seat(m, id); return p >= 0 && !m.claimed?.[p] && (m.quit[p] || (m.over && m.over.reason !== "void")); };
  function claimed({ id }, match) {
    const m = games.get(match) || past.get(match);
    if (!m || !unclaimed(m, id)) return { first: false };
    (m.claimed ??= seats(m).map(() => false))[seat(m, id)] = true;
    return { first: true };
  }
  // Nur das Gerät, das zuerst kommt, zählt Münzen und Statistik
  const claim = (who, { match }) => (isGuest(who.id) ? claimed(who, match) : claimFor(who, match));
  const claimFor = ({ id: account }, match) => ({ first: typeof match === "string" && sql("DELETE FROM results WHERE account = ? AND match = ?").run(account, match).changes > 0 });
  const foes = ({ id: account }, query) => ({ foes: sql("SELECT a.name, v.won, v.lost, v.tied FROM versus v JOIN accounts a ON a.id = v.foe WHERE v.account = ? AND v.game = ? ORDER BY v.won + v.lost + v.tied DESC, v.day DESC LIMIT 100")
    .all(account, query.get("game") || "koikoi"), avoided: avoidedBy(account) });

  /* ---------- Jemanden nicht mehr treffen ---------- */
  // Der andere erfährt nichts davon. Es geht nur bei Menschen, gegen die man schon gespielt hat, sonst ließe sich so fragen, welche Namen es gibt
  const avoidedBy = (account) => sql("SELECT a.name FROM avoided v JOIN accounts a ON a.id = v.foe WHERE v.account = ? ORDER BY v.rowid DESC").all(account).map(({ name }) => name);
  function avoid({ id: account }, { name, on }) {
    const foe = typeof name === "string" && sql("SELECT id FROM accounts WHERE key = ?").get(name.toLowerCase())?.id;
    const met = (id) => !!sql("SELECT 1 FROM versus WHERE account = ? AND foe = ?").get(account, id) || [...games.values(), ...past.values()].some((m) => seat(m, account) >= 0 && seat(m, id) >= 0);
    if (!on) sql("DELETE FROM avoided WHERE account = ? AND foe = ?").run(account, foe || "");
    else {
      if (!foe || foe === account || !met(foe)) refuse(404, "broken");
      if (sql("SELECT count(*) AS n FROM avoided WHERE account = ?").get(account).n >= AVOIDED) refuse(409, "broken");
      sql("INSERT OR IGNORE INTO avoided (account, foe, day) VALUES (?, ?, ?)").run(account, foe, today());
    }
    return { avoided: avoidedBy(account) };
  }

  /* ---------- Zuschauen ---------- */
  const doneIn = (m) => m.rounds.filter((r) => r.done).length;
  // Irgendeine Partie, von der schon eine Runde fertig ist, lieber eine laufende, am liebsten vom Spiel game. not: die zuletzt gesehenen. soon: Eine läuft, aber noch in der ersten Runde.
  // Was nach Regeln läuft, die eine ältere App nicht kennt, bekommt sie nicht zu sehen: Sie rechnete die Runden falsch ab
  function watch(query) {
    const not = (query.get("not") || "").split(","), wanted = query.get("game"), open = (m) => !m.friends && !tooOld(level(query), m), fit = (list) => [...list].filter((m) => open(m) && doneIn(m) && !not.includes(m.id));
    const [now, before] = [fit(games.values()), fit(past.values())], same = (list) => list.filter((m) => m.game === wanted);
    const list = [same(now), now, same(before), before].find((l) => l.length);
    if (!list) return { match: null, soon: [...games.values()].some((m) => open(m) && !doneIn(m) && !m.idle) };
    const m = list[Math.floor(Math.random() * list.length)];
    return { match: { id: m.id, game: m.game, players: m.players.map(personOf), rounds: m.s.rounds, rules: m.s.rules, done: doneIn(m), live: !m.over } };
  }
  function watchRound(query) {
    const m = games.get(query.get("id")) || past.get(query.get("id")), k = Number(query.get("k")), round = m?.rounds[k];
    if (!m || m.friends) refuse(404, "gone");
    if (round?.done) return { start: round.start, moves: round.moves, ms: round.ms };
    if (!m.over) return { wait: true };
    // winner: die Nummer oder null bei Gleichstand; haben alle anderen aufgegeben, der letzte
    const { scores } = m.s, most = Math.max(...scores), ahead = seats(m).filter((q) => scores[q] === most);
    return { over: { scores, reason: m.over.reason, quit: m.quit, winner: m.over.reason === "resigned" ? playing(m)[0] : ahead.length === 1 ? ahead[0] : null } };
  }

  /* ---------- Anfang und Ende des Dienstes ---------- */
  const attached = (id, code) => [...streams.get(id) || []].some((stream) => stream.room === code);
  const rooms = openRooms({ db, sql, now, refuse, refuseFor, tell, attached, playing: (id) => !!gameOf(id), banned, nameOf, begin });
  for (const { id, data } of sql("SELECT id, data FROM games").all()) {
    try {
      const m = JSON.parse(data);
      if (m.v !== V || !GAMES[m.game].engine.valid(m.s) || m.over) throw new Error("passt nicht mehr");
      Object.assign(m, { gone: m.players.map(() => now()), idle: null });
      rest(m);
      wind(m);
      games.set(id, m);
    } catch (e) {
      console.error("Laufende Partie verworfen:", e.message);
      sql("DELETE FROM games WHERE id = ?").run(id);
    }
  }
  return {
    live, seek, unseek, move, emote, leave, here, look, claim, again, foes, avoid, watch, watchRound, forget, hangUp, tick, ping, rooms,
    // Ein Gast, dessen Partie noch läuft, und einer, der irgendwo mitspielt, eingeladen ist oder eben fertig wurde
    playing: (id) => !!gameOf(id),
    knows: (id) => !!gameOf(id) || rooms.has(id) || [...games.values(), ...past.values()].some((m) => seat(m, id) >= 0),
    tidyUp: () => sql("DELETE FROM results WHERE day < ?").run(today() - UNCLAIMED),
    close() { for (const account of streams.keys()) hangUp(account); },
  };
}
