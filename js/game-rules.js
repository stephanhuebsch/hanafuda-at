// Einstellungen eines Spiels: Regeln mit ihren Voreinstellungen, Zahl der Runden, Gegner. Jedes Spiel legt
// seine mit gameRules() fest (s. koikoi-rules.js); die Einstellungsseite und die Spielregeln zum Lesen lesen sie von dort.
import { localize } from "./i18n.js";
import { foesIn } from "./opponents.js";
import * as store from "./store.js";

export const ROUNDS = [3, 6, 12];

// key: so heißen die Einstellungen in store.js, gespeichert als { rounds, rules, custom, foes, human, presets (Fassung der Vorgaben, s. store.js) }; custom merkt sich die
// letzten eigenen Regeln, foes sind die zuletzt gewählten Gegner, human: zuletzt war es ein Mensch · opponents: wie viele mitspielen ·
// presets: { id, rules }, das erste gilt von Anfang an · switches: ids der Schalter, Texte unter
// „rule.<id>.…“ · choices: Regeln mit zwei oder drei Möglichkeiten statt Schalter, { id, options: [[wert, textschlüssel], …], noted: Darunter steht noch „rule.<id>.note“ }
export function gameRules(key, { presets, switches, choices, opponents }) {
  const base = presets[0].rules;
  const saved = () => store.get(key) || {};
  const write = (change) => {
    store.set(key, { ...saved(), ...change, presets: store.PRESETS });
    dispatchEvent(new Event("rules")); // die aufgeschlagenen Spielregeln ziehen nach, s. rules.js
  };
  const same = (a, b) => Object.keys(base).every((k) => (a[k] ?? false) === (b[k] ?? false)); // Regeln von früher fehlt manches, das gilt als aus
  const custom = localize({ id: "eigene" }, "preset");
  presets.forEach((p) => localize(p, "preset"));
  const game = {
    presets,
    choices: choices.map((c) => localize(c, "rule", c.noted ? ["name", "note"] : ["name"])),
    switches: switches.map((id) => localize({ id }, "rule", ["name", "note"])),
    rules: () => ({ ...base, ...saved().rules }),
    rounds: () => (ROUNDS.includes(saved().rounds) ? saved().rounds : 3),
    foes: () => foesIn(saved(), opponents) || Array(opponents).fill("leicht"),
    human: () => !!saved().human,
    presetOf: (rules) => presets.find((p) => same(p.rules, rules)) || custom,
    preset: () => game.presetOf(game.rules()),
    custom: () => saved().custom || null,
    // Regeln einer Partie, nicht die eingestellten. Was es noch nicht gab, als sie begann, spricht nicht für eigene
    isCustom: (rules) => !presets.some((p) => Object.keys(base).every((k) => rules[k] === undefined || p.rules[k] === rules[k])),
    setRounds: (rounds) => write({ rounds }),
    setFoes: (foes) => write({ foes, human: false }),
    setHuman: () => write({ human: true }),
    setRules: (rules) => write({ rules, custom: presets.some((p) => same(p.rules, rules)) ? game.custom() : rules }),
  };
  return game;
}
