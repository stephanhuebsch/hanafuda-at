// Einstellbare Regeln für Hachi-Hachi. Was sie wert sind, steht in hachihachi-values.js.
import { gameRules } from "./game-rules.js";
import { CLASSIC, NINTENDO } from "./hachihachi-values.js";

export const hachihachi = gameRules("hachihachi", {
  opponents: 2,
  presets: [{ id: "nintendo", rules: NINTENDO }, { id: "klassisch", rules: CLASSIC }],
  switches: ["cards", "boarDeer", "bothHands", "handBonus", "blowOut", "liability", "goOnPenalty"],
  choices: [{ id: "values", options: [["nintendo", "valuesNintendo"], ["kan", "valuesKan"]] }],
});
