// Koi-Koi mit Menschen am Spieltisch (game-table.js): gegen einen (js/duel.js) oder zwei anderen zusehen (js/watch.js).
import { dropAsk } from "./dialogs.js";
import koikoi from "./game-koikoi.js";
import { t } from "./i18n.js";

const READ = 20000; // Millisekunden: So lange steht das Ergebnis einer Runde höchstens da, der andere will weiter

export const duelGame = (duel) => ({
  ...koikoi,
  link: duel,
  badge: (s, who, acting) => koikoi.badge(s, who, acting) || (duel.away[who] ? "Bot" : ""),
  async showRound(s) {
    const late = setTimeout(dropAsk, READ);
    await Promise.race([koikoi.showRound(s), new Promise((done) => setTimeout(done, READ))]);
    clearTimeout(late);
  },
});

// names: die beiden Spieler, [{ name, avatar }]; unten sitzt der erste
export const watchGame = (players) => ({
  ...koikoi,
  name: (who) => players[who].name,
  portrait: (who) => `avatar:${players[who].avatar}`,
  turn: (who) => ["turnOf", players[who].name],
  starts: (who) => ["startsNow", players[who].name],
  call: (who) => [`${t("koi")}!`, t("callsOn", players[who].name)],
});
