// Einstellbare Regeln für Koi-Koi.
import { gameRules } from "./game-rules.js";
import { NINTENDO } from "./koikoi-engine.js";

export const koikoi = gameRules("koikoi", {
  opponents: 1,
  presets: [
    { id: "nintendo", rules: NINTENDO },
    { id: "ohne-sake", rules: { ...NINTENDO, sake: false } },
  ],
  switches: ["sake", "rain", "extra", "double7", "doubleKoi", "raise", "once", "brights", "instant"],
  choices: [{ id: "dealerPoint", options: [[false, "dealerNone"], [true, "dealerOne"]] }],
});
