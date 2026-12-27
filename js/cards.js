// Die Karten mit allem, was man von ihnen liest: Namen, Schriftzeichen, Geschichten. Das Deck selbst steht in deck.js.
import { DECK } from "./deck.js";
import { t } from "./i18n.js";

export { DECK, TYPES, shuffled } from "./deck.js";

// color: für Schriftzeichen auf hellem Papier, bright: auf schwarzem
export const MONTHS = [
  { kanji: "松", number: "一", color: "#2f6b46", bright: "#5cc286" },
  { kanji: "梅", number: "二", color: "#b5304f", bright: "#f4657f" },
  { kanji: "桜", number: "三", color: "#cf5d86", bright: "#ffa3c2" },
  { kanji: "藤", number: "四", color: "#6d4f9e", bright: "#c3a0f5" },
  { kanji: "菖蒲", number: "五", color: "#3a55a4", bright: "#7f9cf5" },
  { kanji: "牡丹", number: "六", color: "#a8265f", bright: "#ee62ab" },
  { kanji: "萩", number: "七", color: "#8a4a2b", bright: "#dc9166" },
  { kanji: "芒", number: "八", color: "#55606b", bright: "#b4c0cc" },
  { kanji: "菊", number: "九", color: "#a97400", bright: "#f2bd3a" },
  { kanji: "紅葉", number: "十", color: "#bf3a1b", bright: "#ff7446" },
  { kanji: "柳", number: "十一", color: "#4c7a2a", bright: "#a0d062" },
  { kanji: "桐", number: "十二", color: "#54407c", bright: "#9d86d6" },
];

// Namen stehen in den Sprachdateien (js/lang/): Motive unter „motif.…“, Monate und Pflanzen als Liste
export const monthName = (c) => t("months")[c.month];
export const plantName = (c) => t("plants")[c.month];
export const motifName = (c) => t(`motif.${c.motif}`);
export const typeName = (c) => t(`type.${c.type}`);
export const kindLabel = (c) => (c.type === "kasu" ? t("plainCard") : c.ribbon ? motifName(c) : `${motifName(c)} · ${typeName(c)}`);

// Geschichte zur Karte: Texte in js/lang/ unter „story.…“, bei Kasu eine Liste mit der Pflanze jedes Monats
export function storyOf(c) {
  const id = storyId(c);
  return c.type === "kasu" ? t("story.kasu")[c.month] : t(`story.${id}`);
}
// Manche Karten teilen sich eine Geschichte
export function storyId(c) {
  if (c.type === "kasu") return `kasu-${c.month}`;
  if (!c.ribbon) return c.motif;
  if (c.ribbon === "poem") return c.month === 2 ? "miyoshino" : "akayoroshi";
  return c.month === 10 ? "weidenschleife" : c.ribbon === "blue" ? "blau" : "rot";
}

export const cardById = (id) => DECK.find((c) => c.id === id);

export const cardLabel = (c) => `${t("pair", plantName(c), motifName(c))} (${monthName(c)})`;
