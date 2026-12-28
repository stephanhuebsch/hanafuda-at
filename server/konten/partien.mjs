// Mehrspielermodus: bringt je zwei angemeldete Spieler zusammen und leitet ihre Partie Koi-Koi. Gehört zu konten.mjs. Die Gegenstelle im Browser ist
// js/duel.js, das Zuschauen js/watch.js.
//
// Der Server führt die Regeln selbst aus (js/koikoi-engine.js): Er mischt, prüft jeden Zug und schickt niemandem Karten, die dieser nicht sehen darf.
// Statt ihrer steht null da. Aufgedeckt wird eine Runde erst, wenn sie vorbei ist, auch für Zuschauer; sie sind also immer eine Runde hinterher.
//
// Zum Browser geht es über einen offenen Kanal (Server-Sent Events, GET /api/play/live), zurück über gewöhnliche Anfragen. Jeder sieht sich selbst als
// Spieler 0, side() dreht den Stand. Eine Entscheidung hat eine laufende Nummer n: Damit holt man nach einer Unterbrechung nach, was fehlt, und eine
// doppelt geschickte zählt einmal.
//
// Ein Bot springt ein, wenn die Bedenkzeit um ist, und spielt weiter, solange jemand weg ist (away): die Verbindung GRACE lang fort oder MISSES
// Züge hintereinander verpasst. Wer zurückkommt, übernimmt wieder. Wer am Ende weg ist, hat verloren; wer blieb, hat gewonnen, wenn er den Bot
// schlägt, sonst zählt die Partie für ihn nicht. Wer aufgibt, verliert sofort. Sind beide weg, steht die Partie still und verfällt nach VOID.
//
// Laufende Partien liegen auch in der Datenbank und überstehen einen Neustart. Was hier gespeichert wird, steht in der Datenschutzerklärung.
import { firstDealer, matches as fitting, play } from "../../js/capture.js";
import { DECK, fair, shuffled } from "../../js/deck.js";
import { chooseKoi, choosePick, choosePlay, view as sight } from "../../js/koikoi-ai.js";
import { NINTENDO, decide, draw, newMatch, nextRound, pick, valid } from "../../js/koikoi-engine.js";
import { opponentOf } from "../../js/opponents.js";
import { START, rate, rested } from "./glicko.mjs";

const V = 1; // Fassung dessen, was hin und her geht. Ältere Apps, die es nicht verstehen, bekommen „update“ und können nicht suchen
const ROUNDS = 6, BOT = opponentOf("mittel");
// Millisekunden
const TURN = 45e3; // Bedenkzeit, die man sieht
const SLACK = 4e3; // dazu, bis der letzte Zug am Bildschirm angekommen ist
const BETWEEN = 3e4; // dazu am Beginn einer Runde: Ergebnis ansehen, austeilen
const LOTS = 15e3; // dazu am Beginn der Partie: ziehen, wer gibt
const GRACE = 45e3, VOID = 6e5;
const MISSES = 2;
const SHOWN = 36e5; // so lange kann man bei einer beendeten Partie noch zuschauen
const UNCLAIMED = 60; // Tage, die ein Ergebnis auf ein Gerät wartet, das es abholt
export const EMOTES = ["hallo", "glueck", "schoen", "gut", "danke", "ups", "wow", "moment"];
const STREAMS = 5; // offene Kanäle je Konto

const clone = structuredClone;
const swapped = ([a, b]) => [b, a];
// Der Stand aus Sicht von p
export const side = (s, p) => (!p ? s : { ...s, hands: swapped(s.hands), taken: swapped(s.taken), scores: swapped(s.scores), koi: swapped(s.koi), best: swapped(s.best),
  turn: 1 - s.turn, dealer: 1 - s.dealer, result: s.result && { ...s.result, winner: s.result.winner === null ? null : 1 - s.result.winner } });
const masked = (s) => ({ ...s, hands: [s.hands[0], s.hands[1].map(() => null)], deck: s.deck.map(() => null) });

// sql, together, now, refuse, pack, unpack: aus konten.mjs
export function openGames({ db, sql, together, now, refuse, pack, unpack }) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS players (                       -- Spielstärke, s. glicko.mjs
      account TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, rating REAL NOT NULL, rd REAL NOT NULL, vol REAL NOT NULL, day INTEGER NOT NULL
    ) STRICT;
    CREATE TABLE IF NOT EXISTS versus (                        -- die Bilanz von account gegen foe
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, foe TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
      won INTEGER NOT NULL DEFAULT 0, lost INTEGER NOT NULL DEFAULT 0, tied INTEGER NOT NULL DEFAULT 0, day INTEGER NOT NULL, PRIMARY KEY (account, foe)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS versus_foe ON versus(foe);
    CREATE TABLE IF NOT EXISTS games (id TEXT PRIMARY KEY, data TEXT NOT NULL) STRICT; -- laufende Partien
    CREATE TABLE IF NOT EXISTS results (                       -- Ergebnisse, die noch kein Gerät gezählt hat
      account TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, match TEXT NOT NULL, day INTEGER NOT NULL, data BLOB NOT NULL, PRIMARY KEY (account, match)
    ) STRICT;
  `);
  const today = () => Math.floor(now() / 864e5);
  const games = new Map(); // id → laufende Partie
  const past = new Map(); // id → beendete, für Zuschauer und für Geräte, die gerade keine Verbindung haben
  const queue = new Map(); // konto → { avatar, since }: sucht einen Gegner
  const streams = new Map(); // konto → Menge offener Kanäle

  /* ---------- Kanäle ---------- */
  const write = (stream, value) => {
    if (stream.res.writableLength > 1e6) return stream.res.destroy(); // nimmt nichts mehr an
    stream.res.write(`data: ${JSON.stringify(value)}\n\n`);
  };
  const tell = (account, value) => { for (const stream of streams.get(account) || []) write(stream, value); };
  const online = (account) => !!streams.get(account)?.size;
  const gameOf = (account) => { for (const m of games.values()) if (m.players.some((x) => x.id === account)) return m; return null; };
  const seat = (m, account) => m.players.findIndex((x) => x.id === account);

  function live(res, { id: account, token, cookie }, query) {
    const mine = streams.get(account) || streams.set(account, new Set()).get(account);
    if (mine.size >= STREAMS) [...mine][0].res.end();
    const stream = { res, token: token.toString("hex") };
    mine.add(stream);
    res.writeHead(200, { "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store", "X-Accel-Buffering": "no", ...(cookie && { "Set-Cookie": cookie }) });
    res.on("error", () => {});
    res.on("close", () => {
      mine.delete(stream);
      if (mine.size) return;
      if (streams.get(account) === mine) streams.delete(account);
      queue.delete(account);
      const m = gameOf(account);
      if (m) m.gone[seat(m, account)] = now();
    });
    const m = gameOf(account);
    if (m) back(m, seat(m, account));
    const wanted = query.get("match"), after = Number(query.get("after")), known = games.get(wanted) || past.get(wanted), p = known ? seat(known, account) : -1;
    if (p >= 0 && Number.isInteger(after) && after >= 0 && after <= known.steps.length) {
      for (let n = after; n < known.steps.length; n++) write(stream, stepFor(known, n, p));
      write(stream, known.over ? overFor(known, p) : statusFor(known, p));
    } else write(stream, m ? viewFor(m, seat(m, account)) : { type: "none" });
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
  const personOf = ({ name, avatar }) => ({ name, avatar });
  const versusOf = (account, foe) => {
    const row = sql("SELECT won, lost, tied FROM versus WHERE account = ? AND foe = ?").get(account, foe);
    return { won: row?.won || 0, lost: row?.lost || 0, tied: row?.tied || 0 };
  };
  // Runde k, so wie p sie beginnt. Mit Sofortpunkten ist sie schon vorbei und liegt offen
  const dealFor = (m, k, p) => { const start = side(m.rounds[k].start, p); return { k, start: start.phase === "roundEnd" ? start : masked(start) }; };
  // Entscheidung n. drawn: was danach vom Stapel kam · full: Damit endete die Runde, so lag sie von Anfang an · deals: die nächste
  function stepFor(m, n, p) {
    const { who, move, drawn, auto, ended, dealt = [] } = m.steps[n];
    return { type: "step", match: m.id, n, who: who === p ? 0 : 1, move, drawn, auto, ...(ended !== undefined && { full: side(m.rounds[ended].start, p) }),
      deals: dealt.map((k) => dealFor(m, k, p)), ...(n === m.steps.length - 1 && !m.over && { clock: clockFor(m, p) }) };
  }
  const clockFor = (m, p) => ({ who: m.s.turn === p ? 0 : 1, ms: m.idle ? null : Math.max(0, m.until - now()) });
  const statusFor = (m, p) => ({ type: "status", match: m.id, away: p ? swapped(m.away) : m.away, clock: clockFor(m, p) });
  function viewFor(m, p) {
    const k = m.rounds.length - 1, base = m.rounds.slice(0, k).reduce((n, r) => n + r.moves.length, 0), foe = m.players[1 - p], fresh = !m.steps.length && now() - m.at < 2e4;
    return { ...statusFor(m, p), type: "match", id: m.id, rounds: m.s.rounds, foe: personOf(foe), versus: versusOf(m.players[p].id, foe.id), lots: m.lots.map((pair) => (p ? swapped(pair) : pair)),
      fresh, deals: (fresh ? m.rounds.map((_, i) => i) : [k]).map((i) => dealFor(m, i, p)), base: fresh ? 0 : base, steps: m.steps.slice(base).map((_, i) => stepFor(m, base + i, p)) };
  }
  const overFor = (m, p) => ({ type: "over", match: m.id, ...resultFor(m, p), versus: versusOf(m.players[p].id, m.players[1 - p].id) });
  // outcome: won, lost, tied oder none (zählt nicht) · reason: played, resigned oder void · by: wer aufgab · away: wer am Ende nicht da war · record: fürs Archiv, wie recordOf() in js/record.js
  function resultFor(m, p) {
    const { outcomes, reason, by, away } = m.over, foe = personOf(m.players[1 - p]), scores = p ? swapped(m.s.scores) : m.s.scores;
    const played = m.rounds.filter((r) => r.done).map(({ start, moves }) => ({ start: side(start, p), moves }));
    return { id: m.id, outcome: outcomes[p], reason, by: by === undefined ? undefined : by === p ? 0 : 1, away: p ? swapped(away) : away, foe, scores, record: !played.length ? null : {
      v: 1, id: `${m.id}-${p}`, game: "koikoi", kind: "human", at: m.over.at, foes: ["mensch"], human: foe, outcome: outcomes[p], rules: { ...m.s.rules }, rounds: played.length, scores, fav: false,
      played, review: played.map(() => null) } };
  }

  /* ---------- Gegner suchen ---------- */
  function strength(account) {
    const row = sql("SELECT rating, rd, vol, day FROM players WHERE account = ?").get(account);
    return row ? rested(row, today() - row.day) : START;
  }
  function seek({ id: account }, { avatar, v }) {
    if (v !== V) refuse(409, "update");
    if (!online(account)) refuse(409, "noStream");
    const m = gameOf(account);
    if (m) { tell(account, viewFor(m, seat(m, account))); return {}; }
    queue.set(account, { avatar: typeof avatar === "string" && /^[\w-]{1,30}$/.test(avatar) ? avatar : "keines", since: now() });
    pair();
    return {};
  }
  const unseek = ({ id: account }) => { queue.delete(account); return {}; };
  // Am liebsten ähnlich stark; je länger jemand wartet, desto egaler wird es
  function pair() {
    const waiting = [...queue].map(([account, q]) => ({ account, ...q, rating: strength(account).rating })).sort((a, b) => a.since - b.since);
    while (waiting.length > 1) {
      const a = waiting.shift(), room = 200 + (now() - a.since) / 1000 * 40;
      const near = waiting.map((b) => ({ b, off: Math.abs(a.rating - b.rating) })).filter(({ b, off }) => off <= Math.max(room, 200 + (now() - b.since) / 1000 * 40)).sort((x, y) => x.off - y.off)[0];
      if (!near) continue;
      waiting.splice(waiting.indexOf(near.b), 1);
      begin(a, near.b);
    }
  }

  /* ---------- Partie ---------- */
  // Beide ziehen eine Karte, der frühere Monat gibt; bei Gleichstand noch einmal (firstDealer() in js/capture.js)
  function drawLots() {
    const lots = [];
    do lots.push(shuffled(DECK.map((_, c) => c), fair).slice(0, 2)); while (firstDealer(lots.at(-1)) === null);
    return lots;
  }
  function begin(...both) {
    const lots = drawLots(), s = newMatch(NINTENDO, ROUNDS, firstDealer(lots.at(-1)));
    const players = both.map(({ account, avatar }) => ({ id: account, name: sql("SELECT name FROM accounts WHERE id = ?").get(account).name, avatar }));
    const m = { v: V, id: `${now().toString(36)}-${Math.floor(fair() * 36 ** 6).toString(36).padStart(6, "0")}`, at: now(), players, s, lots, rounds: [], steps: [], since: now(), until: 0, botAt: 0,
      missed: [0, 0], away: [false, false], gone: [null, null], idle: null, over: null };
    for (const { id } of players) queue.delete(id);
    games.set(m.id, m);
    openRounds(m);
    wind(m, BETWEEN + LOTS);
    save(m);
    players.forEach(({ id }, p) => tell(id, viewFor(m, p)));
  }
  const save = (m) => { sql("INSERT INTO games (id, data) VALUES (?, ?) ON CONFLICT DO UPDATE SET data = excluded.data").run(m.id, JSON.stringify(m, (key, value) => (key === "busy" ? undefined : value))); };

  // Trägt die eben gegebene Runde ein, mit Sofortpunkten auch gleich die danach. Liefert die Nummern
  function openRounds(m) {
    const dealt = [];
    for (;;) {
      const { rules, rounds, ...start } = m.s;
      m.rounds.push({ start: clone(start), moves: [], ms: [], done: m.s.phase === "roundEnd" });
      dealt.push(m.rounds.length - 1);
      if (m.s.phase !== "roundEnd") return dealt;
      nextRound(m.s);
      if (m.s.phase === "matchEnd") return dealt;
    }
  }
  function wind(m, more = 0) {
    m.since = now();
    m.until = now() + TURN + SLACK + more;
    m.botAt = now() + 1500 + Math.random() * 1500 + more / 3;
  }

  // Führt eine Entscheidung aus und erzählt sie beiden. move wie in js/record.js; was nicht geht, weist es ab, ohne etwas zu ändern
  function act(m, move, auto = false) {
    const { s } = m, who = s.turn, round = m.rounds.at(-1), step = { who, move, ...(auto && { auto }) };
    if (s.phase === "play") {
      if (!Array.isArray(move) || !s.hands[who].includes(move[0])) refuse(400, "broken");
      const [card, wish] = move, hits = fitting(s.field, card), target = hits.includes(wish) ? wish : hits.length === 2 ? refuse(400, "broken") : hits[0] ?? null;
      step.move = target === null ? [card] : [card, target];
      play(s, card, target);
      step.drawn = s.deck.at(-1);
      draw(s);
    } else if (s.phase === "pick") {
      if (!fitting(s.field, s.drawn).includes(move)) refuse(400, "broken");
      pick(s, move);
    } else {
      if (typeof move !== "boolean") refuse(400, "broken");
      decide(s, move);
    }
    round.moves.push(step.move);
    round.ms.push(Math.min(6e4, now() - m.since));
    m.steps.push(step);
    if (s.phase === "roundEnd") {
      round.done = true;
      step.ended = m.rounds.length - 1;
      nextRound(s);
      if (s.phase !== "matchEnd") step.dealt = openRounds(m);
    }
    wind(m, step.dealt ? BETWEEN : 0);
    const last = s.phase === "matchEnd";
    if (last) judge(m, "played");
    m.players.forEach(({ id }, p) => tell(id, stepFor(m, m.steps.length - 1, p)));
    if (last) finish(m);
    else save(m);
  }

  function move({ id: account }, { match, n, move: wish }) {
    const m = games.get(match), p = m ? seat(m, account) : -1;
    if (p < 0) refuse(409, "stale");
    const before = m.steps[n];
    if (before?.who === p && !before.auto && JSON.stringify(before.move) === JSON.stringify(wish)) return {}; // schon angekommen, nur die Antwort ging verloren
    if (n !== m.steps.length || m.s.turn !== p) refuse(409, "stale");
    back(m, p);
    act(m, wish);
    return {};
  }

  /* ---------- Weg und wieder da ---------- */
  function notify(m) { m.players.forEach(({ id }, p) => tell(id, statusFor(m, p))); }
  function back(m, p) {
    m.gone[p] = null;
    m.missed[p] = 0;
    const was = m.away[p];
    m.away[p] = false;
    if (m.idle && was) { m.idle = null; wind(m); }
    else if (was && m.s.turn === p) wind(m); // die Bedenkzeit beginnt neu
    if (was) notify(m);
  }
  function lose(m, p) {
    if (m.away[p]) return;
    m.away[p] = true;
    if (m.away[1 - p]) m.idle = now();
    if (m.s.turn === p) m.botAt = Math.min(m.botAt, now() + 1500);
    notify(m);
  }
  async function bot(m) {
    if (m.busy) return;
    m.busy = true;
    const { s } = m, n = m.steps.length, seen = sight(s, s.turn);
    try {
      const wish = s.phase === "play" ? await choosePlay(seen, BOT).then(({ card, target }) => (target === null ? [card] : [card, target])) : s.phase === "pick" ? await choosePick(seen, BOT) : await chooseKoi(seen, BOT);
      if (!m.over && !m.idle && m.steps.length === n) act(m, wish, true); // sonst war der Mensch schneller
    } finally { m.busy = false; }
  }
  // Zweimal in der Sekunde: Wessen Zeit ist um?
  function tick() {
    for (const m of games.values()) {
      for (const p of [0, 1]) if (m.gone[p] !== null && now() - m.gone[p] >= GRACE) lose(m, p);
      if (m.idle) {
        if (now() - m.idle > VOID) { judge(m, "void"); finish(m); }
        continue;
      }
      const p = m.s.turn;
      if (m.away[p] ? now() < m.botAt : now() < m.until) continue;
      if (!m.away[p] && !m.busy && ++m.missed[p] >= MISSES) lose(m, p);
      bot(m).catch((e) => console.error("Bot:", e));
    }
    for (const [id, m] of past) if (now() - m.over.at > SHOWN) past.delete(id);
    if (queue.size > 1) pair();
  }

  /* ---------- Ende ---------- */
  // by: der Platz dessen, der aufgibt
  function judge(m, reason, by) {
    const lead = Math.sign(m.s.scores[0] - m.s.scores[1]), outcomes = [0, 1].map((p) => {
      const mine = p ? -lead : lead, foeAway = m.away[1 - p];
      if (reason === "void") return "none";
      if (reason === "resigned") return p === by ? "lost" : m.away[p] ? "none" : "won";
      if (m.away[p]) return "lost";
      return mine > 0 ? "won" : foeAway ? "none" : mine ? "lost" : "tied";
    });
    m.over = { at: now(), reason, by, away: [...m.away], outcomes };
  }
  function finish(m) {
    const { outcomes } = m.over, there = m.players.map(({ id }) => !!sql("SELECT 1 FROM accounts WHERE id = ?").get(id));
    together(() => {
      const before = m.players.map(({ id }) => strength(id));
      m.players.forEach(({ id }, p) => {
        if (!there[p]) return;
        const score = { won: 1, tied: .5, lost: 0 }[outcomes[p]];
        if (score !== undefined) {
          const { rating, rd, vol } = rate(before[p], [{ ...before[1 - p], score }]);
          sql("INSERT INTO players (account, rating, rd, vol, day) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET rating = excluded.rating, rd = excluded.rd, vol = excluded.vol, day = excluded.day").run(id, rating, rd, vol, today());
          if (there[1 - p]) {
            const n = ["won", "lost", "tied"].map((x) => Number(x === outcomes[p]));
            sql("INSERT INTO versus (account, foe, won, lost, tied, day) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET won = won + excluded.won, lost = lost + excluded.lost, tied = tied + excluded.tied, day = excluded.day")
              .run(id, m.players[1 - p].id, ...n, today());
          }
        }
        if (m.over.reason !== "void") sql("INSERT OR REPLACE INTO results (account, match, day, data) VALUES (?, ?, ?, ?)").run(id, m.id, today(), pack(resultFor(m, p)));
      });
      sql("DELETE FROM games WHERE id = ?").run(m.id);
    });
    games.delete(m.id);
    past.set(m.id, m);
    m.players.forEach(({ id }, p) => tell(id, overFor(m, p)));
  }
  function leave({ id: account }, { match } = {}) {
    const m = gameOf(account);
    if (!m || (match && m.id !== match)) return {};
    judge(m, "resigned", seat(m, account));
    finish(m);
    return {};
  }
  // Das Konto wird gelöscht: Die laufende Partie gilt als aufgegeben, und Zuschauer sehen seine letzten nicht mehr
  function forget(account) {
    leave({ id: account });
    queue.delete(account);
    hangUp(account);
    for (const [id, m] of past) if (seat(m, account) >= 0) past.delete(id);
  }

  /* ---------- Sprüche, Bilanz, Ergebnisse ---------- */
  function emote({ id: account }, { match, id }) {
    const m = games.get(match), p = m ? seat(m, account) : -1;
    if (p < 0 || !EMOTES.includes(id)) refuse(400, "broken");
    m.said ??= [0, 0];
    if (now() - m.said[p] < 1500) refuse(429, "tooMany");
    m.said[p] = now();
    m.players.forEach(({ id: to }, q) => tell(to, { type: "emote", match, who: q === p ? 0 : 1, id }));
    return {};
  }
  const here = ({ id: account }) => { const m = gameOf(account); if (m) back(m, seat(m, account)); return {}; };
  // Läuft etwas? Und was ging zu Ende, ohne dass es ein Gerät gezählt hat?
  function look({ id: account }) {
    const m = gameOf(account), p = m ? seat(m, account) : 0;
    return { match: m && { id: m.id, foe: personOf(m.players[1 - p]), round: m.rounds.length, rounds: m.s.rounds, scores: p ? swapped(m.s.scores) : m.s.scores },
      results: sql("SELECT data FROM results WHERE account = ? ORDER BY rowid").all(account).map(({ data }) => unpack(data)) };
  }
  // Nur das Gerät, das zuerst kommt, zählt Münzen und Statistik
  const claim = ({ id: account }, { match }) => ({ first: typeof match === "string" && sql("DELETE FROM results WHERE account = ? AND match = ?").run(account, match).changes > 0 });
  const foes = ({ id: account }) => ({ foes: sql("SELECT a.name, v.won, v.lost, v.tied FROM versus v JOIN accounts a ON a.id = v.foe WHERE v.account = ? ORDER BY v.won + v.lost + v.tied DESC, v.day DESC LIMIT 100").all(account) });

  /* ---------- Zuschauen ---------- */
  const doneIn = (m) => m.rounds.filter((r) => r.done).length;
  // Irgendeine Partie, von der schon eine Runde fertig ist, lieber eine laufende. not: die zuletzt gesehenen. soon: Eine läuft, aber noch in der ersten Runde
  function watch(query) {
    const not = (query.get("not") || "").split(","), fit = (list) => [...list].filter((m) => doneIn(m) && !not.includes(m.id));
    const list = [fit(games.values()), fit(past.values())].find((l) => l.length);
    if (!list) return { match: null, soon: [...games.values()].some((m) => !doneIn(m) && !m.idle) };
    const m = list[Math.floor(Math.random() * list.length)];
    return { match: { id: m.id, players: m.players.map(personOf), rounds: m.s.rounds, rules: m.s.rules, done: doneIn(m), live: !m.over } };
  }
  function watchRound(query) {
    const m = games.get(query.get("id")) || past.get(query.get("id")), k = Number(query.get("k")), round = m?.rounds[k];
    if (!m) refuse(404, "gone");
    if (round?.done) return { start: round.start, moves: round.moves, ms: round.ms };
    return m.over ? { over: { scores: m.s.scores, reason: m.over.reason, by: m.over.by, lead: Math.sign(m.s.scores[0] - m.s.scores[1]) } } : { wait: true };
  }

  /* ---------- Anfang und Ende des Dienstes ---------- */
  for (const { id, data } of sql("SELECT id, data FROM games").all()) {
    try {
      const m = JSON.parse(data);
      if (m.v !== V || !valid(m.s) || m.over) throw new Error("passt nicht mehr");
      Object.assign(m, { gone: [now(), now()], idle: null });
      if (m.away[0] && m.away[1]) m.idle = now();
      wind(m);
      games.set(id, m);
    } catch (e) {
      console.error("Laufende Partie verworfen:", e.message);
      sql("DELETE FROM games WHERE id = ?").run(id);
    }
  }
  return {
    live, seek, unseek, move, emote, leave, here, look, claim, foes, watch, watchRound, forget, hangUp, tick, ping,
    tidyUp: () => sql("DELETE FROM results WHERE day < ?").run(today() - UNCLAIMED),
    close() { for (const account of streams.keys()) hangUp(account); },
  };
}
