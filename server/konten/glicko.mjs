// Spielstärke nach Glicko-2 (glicko.net/glicko/glicko2.pdf, gelesen im Dezember 2026). Sie bringt nur ähnlich starke Spieler zusammen und wird nirgends angezeigt.
// rating: die Stärke, anfangs 1500 · rd: wie unsicher sie noch ist · vol: wie stark sie schwankt. Jede Partie gilt als eigener Zeitraum
const SCALE = 173.7178, TAU = .5, WEEK = 7;
export const START = { rating: 1500, rd: 350, vol: .06 };

const g = (phi) => 1 / Math.sqrt(1 + 3 * phi * phi / Math.PI ** 2);

// Wer lange nicht spielt, wird wieder unsicherer: je Woche so viel wie in einem Zeitraum ohne Partie
export const rested = ({ rating, rd, vol }, days) => ({ rating, vol, rd: Math.min(START.rd, Math.sqrt(rd * rd + (vol * SCALE) ** 2 * Math.max(0, days) / WEEK)) });

// games: [{ rating, rd, score }] mit score 1 gewonnen, .5 unentschieden, 0 verloren
export function rate(player, games) {
  const mu = (player.rating - 1500) / SCALE, phi = player.rd / SCALE, { vol } = player;
  let precision = 0, gain = 0;
  for (const { rating, rd, score } of games) {
    const weight = g(rd / SCALE), expected = 1 / (1 + Math.exp(-weight * (mu - (rating - 1500) / SCALE)));
    precision += weight * weight * expected * (1 - expected);
    gain += weight * (score - expected);
  }
  const v = 1 / precision, delta = v * gain, a = Math.log(vol * vol);
  const f = (x) => Math.exp(x) * (delta * delta - phi * phi - v - Math.exp(x)) / (2 * (phi * phi + v + Math.exp(x)) ** 2) - (x - a) / (TAU * TAU);
  let A = a, B;
  if (delta * delta > phi * phi + v) B = Math.log(delta * delta - phi * phi - v);
  else for (let k = 1; f(B = a - k * TAU) < 0; k++);
  let fA = f(A), fB = f(B);
  while (Math.abs(B - A) > 1e-6) {
    const C = A + (A - B) * fA / (fB - fA), fC = f(C);
    if (fC * fB <= 0) { A = B; fA = fB; } else fA /= 2;
    B = C;
    fB = fC;
  }
  const next = Math.exp(A / 2), wide = Math.sqrt(phi * phi + next * next), now = 1 / Math.sqrt(1 / (wide * wide) + 1 / v);
  return { rating: 1500 + SCALE * (mu + now * now * gain), rd: Math.min(START.rd, SCALE * now), vol: next };
}
