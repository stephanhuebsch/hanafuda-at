// Zuschauen (Adresse #zuschauen): irgendeine Partie zwischen Menschen, am liebsten in dem Spiel, von dem man kommt, und ist sie vorbei, gleich die nächste. Der Server gibt nur Runden her, die
// zu Ende sind (watch() in server/konten/partien.mjs): Beide Hände liegen offen, darum darf niemand sehen, was gerade geschieht. Man ist also
// immer eine Runde hinterher. Gespielt wird in ihrem Tempo, langes Nachdenken gekürzt.
import { el, yakuName } from "./dialogs.js";
import { RULES } from "./duel.js";
import { watchGame } from "./game-duel.js";
import { startTable } from "./game-table.js";
import { minus } from "./hachihachi-dialogs.js";
import { t } from "./i18n.js";
import { HUMAN } from "./opponents.js";
import { decideBy } from "./record.js";
import * as store from "./store.js";

const LONGEST = 5000, SHORTEST = 500; // Millisekunden, die ein Zug auf sich warten lässt
const RESULT = 6500, DEAL = 1600, ASK = 4000, LOOK = 8000;
const $ = (id) => document.getElementById(id);

async function get(path) {
  const res = await fetch(`api/watch${path}`, { cache: "no-store" }).catch(() => null);
  if (!res?.ok) throw Object.assign(new Error("offline"), { offline: !res });
  return res.json();
}

// wanted: das Spiel, das man am liebsten sieht · options: { onStatus, onRoom } wie bei startTable(), onPlay: Der Zuschauer will selbst spielen
export function startWatching(root, wanted, { onPlay, ...options }) {
  const bar = $("review"), seen = [];
  let table = null, game = null, gone = false, turn = 0, line = () => t("watch.searching"), match = null, k = 0;
  const pause = (ms) => new Promise((done) => setTimeout(done, ms));

  const button = (label, onClick, className = "") => {
    const b = el("button", `btn ${className}`, label);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
  };
  function draw() {
    const next = button(t("watch.next"), () => follow());
    next.hidden = !match;
    bar.replaceChildren(el("div", "review-caption", ...(match ? [el("p", "", el("strong", "", names().reduce((a, b) => t("watch.pair", a, b))))] : []), el("p", "watch-line", line())),
      el("div", "review-actions", next, button(t("watch.play"), onPlay, match ? "" : "primary")));
    bar.querySelector(".watch-line").setAttribute("role", "status");
  }
  const names = () => match.players.map((p) => p.name || t(`level.${p.bot}`));
  const tell = (text) => { line = text; draw(); };

  // Sucht eine Partie und zeigt sie bis zum Ende, dann die nächste. Ein neuer Aufruf beendet den alten
  async function follow() {
    const mine = ++turn, over = () => gone || mine !== turn;
    while (!over()) {
      match = null;
      tell(() => t("watch.searching"));
      try {
        const { match: found, soon } = await get(`?game=${wanted}&friends=${RULES}&not=${seen.slice(-20).join()}`);
        if (over()) return;
        if (!found) {
          if (seen.length) seen.splice(0, seen.length, seen.at(-1)); // alle gesehen: dann eben noch einmal, nur nicht gleich dieselbe
          tell(() => t(soon ? "watch.soon" : "watch.nobody"));
          await pause(LOOK);
          continue;
        }
        seen.push(found.id);
        match = found;
        await showMatch(over);
      } catch (e) {
        if (over()) return;
        if (e.offline) tell(() => t("watch.offline"));
        else console.warn(e); // etwa weil jemand sein Konto gelöscht hat: dann eben die nächste
        await pause(e.offline ? LOOK : 1000);
      }
    }
  }

  async function showMatch(over) {
    const { id, players, rounds, rules } = match, others = players.slice(1);
    const set = { rules, rounds, foes: others.map((p) => p.bot || HUMAN), people: others.map((p) => (p.bot ? null : p)) };
    k = match.live ? match.done - 1 : 0; // läuft sie noch, dort einsteigen, wo sie gerade ist
    for (;; k++) {
      const round = await get(`/round?id=${id}&k=${k}`);
      if (over()) return;
      if (round.wait) {
        tell(() => t("watch.wait", k + 1));
        await pause(ASK);
        if (over()) return;
        k--;
        continue;
      }
      if (round.over) {
        const { scores, reason, quit, winner } = round.over, score = scores.map(minus).join(" : ");
        tell(() => (reason === "resigned" ? t("watch.resigned", names().filter((name, i) => quit[i]), names()[winner]) : winner === null ? t("watch.tied", score) : t("watch.won", names()[winner], score)));
        return pause(RESULT);
      }
      await showRound({ ...round.start, ...set, round: k + 1 }, round, over);
      if (over()) return;
    }
  }

  async function showRound(s, { moves, ms }, over) {
    tell(() => t("watch.behind"));
    if (!table || table.id !== match.id) {
      table?.destroy();
      root.dataset.game = match.game;
      game = watchGame(match.game, match.players);
      table = Object.assign(startTable(root, game, { ...options, scene: s, onCard() {}, onRound() {}, onEnd() {} }), { id: match.id });
      options.onRoom();
    }
    if (s.phase === "hands") game.rules.begin(s);
    table.show(s, { open: true, fresh: true });
    const now = structuredClone(s);
    if (now.phase !== "roundEnd") await pause(DEAL);
    for (const [i, move] of moves.entries()) {
      if (over()) return;
      await pause(Math.max(SHORTEST, Math.min(LONGEST, (ms[i] ?? 2000) - 2000))); // etwa so lange dauerte es, bis der Zug davor zu sehen war
      if (over()) return;
      await table.act(move);
      decideBy(game, now, move);
      while (now.phase === "draw") game.rules.draw(now);
    }
    if (over()) return;
    table.show(now, { open: true }); // mit den neuen Punkten
    store.reach("m-loge");
    const { winner, draw: none, instant, yaku, total, delta } = now.result;
    const what = () => (instant ? t(`instant.${instant}`) : yaku.map((y) => yakuName(match.game, y.id)).join(", ") || t("cardPoints"));
    tell(() => (none || winner === null ? t("review.roundOver", null) : t("watch.round", names()[winner], total ?? (delta[winner] < 0 ? minus(delta[winner]) : delta[winner]), what())));
    await pause(RESULT);
  }

  bar.hidden = false;
  follow();
  return {
    key: () => false,
    boxes: () => [...(table?.boxes() || []), bar.getBoundingClientRect()],
    hints() {}, avatar() {},
    accessory() { table?.accessory(); },
    rename() { table?.rename(); draw(); },
    redraw() { table?.redraw(); },
    refinish(cards) { table?.refinish(cards); },
    destroy() {
      gone = true;
      bar.hidden = true;
      bar.replaceChildren();
      table?.destroy();
    },
  };
}
