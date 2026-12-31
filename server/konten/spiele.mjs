// Was partien.mjs über jedes Spiel wissen muss. Die Regeln und die Bots sind dieselben wie in der App (js/). Gegen Unbekannte wird immer nach Nintendo und sechs
// Runden gespielt, mit Freunden (einladungen.mjs) nach deren eigenen Regeln.
//
// seats: so viele spielen mit · between: Millisekunden, die am Beginn einer Runde zur Bedenkzeit dazukommen (Ergebnis ansehen, austeilen, Kombinationen auf der
// Hand) · usual: die Regeln gegen Unbekannte · create(geber, regeln, runden) · rulesIn(regeln): eigene Regeln, die von außen kommen; was darin fehlt oder nicht stimmt, ist wie bei Nintendo · engine: die Regeln · bot(stand, gegner): was die KI für den tut, der am Zug ist · side(stand, p): der Stand, wie ihn Spieler p sieht, der bei
// sich selbst immer Spieler 0 ist · masked(stand): ohne alles, was er noch nicht sehen darf, dort steht null
import { matches, play } from "../../js/capture.js";
import { chooseGiveUp, chooseOn, choosePick as pickFor88, choosePlay as playFor88 } from "../../js/hachihachi-ai.js";
import * as hachihachi from "../../js/hachihachi-engine.js";
import { NINTENDO, VALUES } from "../../js/hachihachi-values.js";
import { chooseKoi, choosePick, choosePlay, view } from "../../js/koikoi-ai.js";
import * as koikoi from "../../js/koikoi-engine.js";

export const ROUNDS = [3, 6, 12]; // wie in js/game-rules.js
const USUAL = 6;
// choices: Regeln, die nicht nur an oder aus sind
const adopt = (base, choices = {}) => (rules) => Object.fromEntries(Object.entries(base).map(([id, value]) => {
  const wish = rules?.[id];
  return [id, (choices[id] ? choices[id].includes(wish) : typeof wish === "boolean") ? wish : value];
}));
// Welche Fassung der Regeln eine App für diese kennen muss; sie nennt ihre als friends (RULES in js/duel.js). 1: seit Version 292, 2: seit Version 350, der Regen verdirbt die Schau auch
// nur mit dem Dichter, 3: seit Version 392, bei Hachi-Hachi zählen die Kartenpunkte in jeder Runde (cards), und sieben Schleifen ersetzen nach Nintendo auch rote und blaue
// zusammen, und zwei Drillinge zählen nur noch mit bothHands beide. Eine ältere rechnete anders als der Server, und ihr Tisch stimmte nicht mehr. Jede neue Regel und jeder neue Wert braucht hier eine höhere Zahl
export const needed = (rules) => (rules.cards || (rules.cards === false && (rules.values === "nintendo" || !rules.bothHands)) ? 3 : rules.rain === "poet" ? 2 : 1);
// Reihum gedreht, sodass p vorn steht; und die Nummer, die Spieler q dabei bekommt
export const turned = (list, p) => list.map((_, i) => list[(i + p) % list.length]);
export const seatFor = (q, p, n) => (q === null || q === undefined ? q : (q - p + n) % n);
const asMove = ({ card, target }) => (target === null ? [card] : [card, target]);
const hidden = (cards) => cards.map(() => null);

// Irgendetwas Erlaubtes für den, der am Zug ist, falls die KI versagt: die erste Karte mit dem ersten Partner, und lieber aufhören als weiterspielen
export function anyMove(s) {
  if (s.phase === "pick") return matches(s.field, s.drawn)[0];
  if (s.phase !== "play") return false;
  const card = s.hands[s.turn][0], [target] = matches(s.field, card);
  return target === undefined ? [card] : [card, target];
}

export const GAMES = {
  koikoi: {
    seats: 2,
    between: 3e4,
    usual: koikoi.NINTENDO,
    create: (dealer, rules = koikoi.NINTENDO, rounds = USUAL) => koikoi.newMatch(rules, rounds, dealer),
    rulesIn: adopt(koikoi.NINTENDO, { rain: [false, "poet", true] }),
    engine: { ...koikoi, play },
    async bot(s, level) {
      const seen = view(s, s.turn);
      return s.phase === "play" ? asMove(await choosePlay(seen, level)) : s.phase === "pick" ? choosePick(seen, level) : chooseKoi(seen, level);
    },
    side(s, p) {
      if (!p) return s;
      const seat = (q) => seatFor(q, p, 2);
      return { ...s, ...Object.fromEntries(["hands", "taken", "scores", "koi", "best", "firm"].filter((key) => s[key]).map((key) => [key, turned(s[key], p)])), turn: seat(s.turn), dealer: seat(s.dealer),
        result: s.result && { ...s.result, winner: seat(s.result.winner) } };
    },
    masked: (s) => ({ ...s, hands: s.hands.map((hand, q) => (q ? hidden(hand) : hand)), deck: hidden(s.deck) }),
  },
  hachihachi: {
    seats: 3,
    between: 4e4,
    usual: NINTENDO,
    create: (dealer, rules = NINTENDO, rounds = USUAL) => hachihachi.newMatch(rules, rounds, dealer),
    // Fehlt cards, kommt die Einladung von einer App vor Version 392: Dann spielen alle, wie sie es kennt
    rulesIn: (rules) => ({ ...adopt(NINTENDO, { values: Object.keys(VALUES) })(rules), ...(rules && rules.cards === undefined && { cards: undefined }) }),
    engine: hachihachi,
    async bot(s, level) {
      const who = s.turn;
      if (s.phase === "play") return await chooseGiveUp(s, who, level) ? "half" : asMove(await playFor88(s, who, level));
      return s.phase === "pick" ? pickFor88(s, who, level) : chooseOn(s, who, level);
    },
    side(s, p) {
      if (!p) return s;
      const seat = (q) => seatFor(q, p, 3), { result: r } = s;
      return { ...s, ...Object.fromEntries(["hands", "taken", "scores", "goneOn", "handYaku"].map((key) => [key, turned(s[key], p)])), turn: seat(s.turn), dealer: seat(s.dealer), firstOn: seat(s.firstOn),
        fed: Object.fromEntries(Object.entries(s.fed).map(([card, { by, helps }]) => [card, { by: seat(by), helps: helps.map((h) => ({ ...h, who: seat(h.who) })) }])),
        result: r && { ...r, winner: seat(r.winner), points: turned(r.points, p), delta: turned(r.delta, p), items: r.items.map((x) => ({ ...x, from: seat(x.from), to: seat(x.to) })) } };
    },
    // Kombinationen auf der Hand zeigt jeder vor der Runde her, die Karten darin kennen also alle
    masked: (s) => ({ ...s, hands: s.hands.map((hand, q) => (q ? hand.map((c) => (s.handYaku[q].some((y) => y.cards.includes(c)) ? c : null)) : hand)), deck: hidden(s.deck) }),
  },
};
