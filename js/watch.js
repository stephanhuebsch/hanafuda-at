// Zuschauen (Adresse #zuschauen): irgendeine Partie zwischen zwei Menschen, und ist sie vorbei, gleich die nächste. Der Server gibt nur Runden her, die
// zu Ende sind (watch() in server/konten/partien.mjs): Beide Hände liegen offen, darum darf niemand sehen, was gerade geschieht. Man ist also
// immer eine Runde hinterher. Gespielt wird im Tempo der beiden, langes Nachdenken gekürzt.
import { play } from "./capture.js";
import { el, yakuName } from "./dialogs.js";
import { watchGame } from "./game-duel.js";
import { startTable } from "./game-table.js";
import { t } from "./i18n.js";
import * as engine from "./koikoi-engine.js";

const LONGEST = 5000, SHORTEST = 500; // Millisekunden, die ein Zug auf sich warten lässt
const RESULT = 6500, DEAL = 1600, ASK = 4000, LOOK = 8000;
const $ = (id) => document.getElementById(id);

async function get(path) {
  const res = await fetch(`api/watch${path}`, { cache: "no-store" });
  if (!res.ok) throw Object.assign(new Error("offline"), { status: res.status });
  return res.json();
}

// options: { onStatus, onRoom } wie bei startTable(), onPlay: Der Zuschauer will selbst spielen
export function startWatching(root, { onPlay, ...options }) {
  const bar = $("review"), seen = [];
  let table = null, gone = false, turn = 0, line = () => t("watch.searching"), match = null, k = 0;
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
    bar.replaceChildren(el("div", "review-caption", ...(match ? [el("p", "", el("strong", "", match.players.map((p) => p.name).reduce((a, b) => t("watch.pair", a, b))))] : []), el("p", "watch-line", line())),
      el("div", "review-actions", next, button(t("watch.play"), onPlay, match ? "" : "primary")));
    bar.querySelector(".watch-line").setAttribute("role", "status");
  }
  const tell = (text) => { line = text; draw(); };

  // Sucht eine Partie und zeigt sie bis zum Ende, dann die nächste. Ein neuer Aufruf beendet den alten
  async function follow() {
    const mine = ++turn, over = () => gone || mine !== turn;
    while (!over()) {
      match = null;
      tell(() => t("watch.searching"));
      try {
        const { match: found, soon } = await get(`?not=${seen.slice(-20).join()}`);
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
        if (!e.status) tell(() => t("watch.offline"));
        await pause(e.status ? 1000 : LOOK); // Bei 404 hat jemand sein Konto gelöscht
      }
    }
  }

  async function showMatch(over) {
    const { id, players, rounds, rules } = match, names = { rules, rounds, foes: ["mensch"], human: players[1] };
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
        const { scores, reason, by } = round.over, lead = Math.sign(scores[0] - scores[1]);
        const winner = reason === "resigned" ? players[1 - by].name : lead ? players[lead > 0 ? 0 : 1].name : null;
        tell(() => (reason === "resigned" ? t("watch.resigned", players[by].name, winner) : winner ? t("watch.won", winner, ...scores) : t("watch.tied", ...scores)));
        return pause(RESULT);
      }
      await showRound({ ...round.start, ...names, round: k + 1 }, round, over);
      if (over()) return;
    }
  }

  async function showRound(s, { moves, ms }, over) {
    tell(() => t("watch.behind"));
    if (!table || table.id !== match.id) {
      table?.destroy();
      table = Object.assign(startTable(root, watchGame(match.players), { ...options, scene: s, onCard() {}, onRound() {}, onEnd() {} }), { id: match.id });
      options.onRoom();
    }
    table.show(s, { open: true, fresh: true });
    const now = structuredClone(s);
    if (now.phase !== "roundEnd") await pause(DEAL);
    for (const [i, move] of moves.entries()) {
      if (over()) return;
      await pause(Math.max(SHORTEST, Math.min(LONGEST, (ms[i] ?? 2000) - 2000))); // etwa so lange dauerte es, bis der Zug davor zu sehen war
      if (over()) return;
      await table.act(move);
      apply(now, move);
    }
    if (over()) return;
    table.show(now, { open: true }); // mit den neuen Punkten
    const { winner, draw: none, instant, yaku, total } = now.result;
    tell(() => (none || winner === null ? t("review.roundOver", null) : t("watch.round", match.players[winner].name, total, instant ? t(`instant.${instant}`) : yaku.map((y) => yakuName("koikoi", y.id)).join(", "))));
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
    destroy() {
      gone = true;
      bar.hidden = true;
      bar.replaceChildren();
      table?.destroy();
    },
  };
}
function apply(s, move) {
  if (s.phase === "decide") engine.decide(s, move);
  else if (s.phase === "pick") engine.pick(s, move);
  else { play(s, move[0], move[1] ?? null); engine.draw(s); }
}
