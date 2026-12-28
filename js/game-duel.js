// Die Spiele mit Menschen am Spieltisch (game-table.js): gegen sie spielen (js/duel.js) oder ihnen zusehen (js/watch.js).
import { dropAsk } from "./dialogs.js";
import hachihachi from "./game-hachihachi.js";
import koikoi from "./game-koikoi.js";
import { t } from "./i18n.js";

const GAMES = { koikoi, hachihachi };
const READ = 20000, HANDS = 12000; // Millisekunden: So lange stehen das Ergebnis einer Runde und die Kombinationen auf der Hand höchstens da, die anderen wollen weiter

const limited = (ms, work) => async (...args) => {
  const late = setTimeout(dropAsk, ms);
  try { return await work(...args); } finally { clearTimeout(late); }
};

export function duelGame(duel) {
  const game = GAMES[duel.game], { hands } = game.phases;
  return {
    ...game,
    link: duel,
    badge: (s, who, acting) => game.badge(s, who, acting) || (duel.away[who] || duel.quit[who] ? "Bot" : ""),
    showRound: limited(READ, game.showRound),
    phases: { ...game.phases, ...(hands && { hands: limited(HANDS, hands) }) },
  };
}

// players: alle Spieler, [{ name, avatar } oder { bot }]; unten sitzt der erste
export function watchGame(id, players) {
  const game = GAMES[id], name = (who) => players[who].name || t(`level.${players[who].bot}`);
  return {
    ...game,
    name,
    portrait: (who) => players[who].bot || `avatar:${players[who].avatar}`,
    turn: (who) => ["turnOf", name(who)],
    starts: (who) => ["startsNow", name(who)],
    call: (who) => [id === "koikoi" ? `${t("koi")}!` : t("playOn"), t("callsOn", name(who))],
  };
}
