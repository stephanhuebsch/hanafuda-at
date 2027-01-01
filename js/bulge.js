// Bläst Figuren auf, aus denen in der Großansicht etwas heraustritt (bulge() in js/leap-draw.js): macht aus einer Zeichnung eine Landschaft, am Rand 0 hoch, in der Mitte 1. Läuft als
// Worker, denn sonst stünde die Seite still, am Handy bis zu einer Sekunde. Wo es keinen gibt, ruft js/leap-draw.js inflate() selbst auf
// Hinein: { id, picture, nx, ny } · Heraus: { id, high }, nx × ny Höhen, null: geht hier nicht

// picture: Zeichnung · canvas: eine leere Leinwand, auf der sie verkleinert und ausgelesen wird
export function inflate(picture, nx, ny, canvas) {
  canvas.width = nx; canvas.height = ny;
  const g = canvas.getContext("2d", { willReadFrequently: true }), f = new Float32Array(nx * ny);
  g.imageSmoothingQuality = "high";
  g.drawImage(picture, 1, 1, nx - 2, ny - 2);
  const d = g.getImageData(0, 0, nx, ny).data, inside = []; // nur wo etwas gezeichnet ist, wächst etwas
  for (let y = 1; y < ny - 1; y++) for (let x = 1; x < nx - 1; x++) if (d[(y * nx + x) * 4 + 3] > 110) inside.push(y * nx + x);
  const cells = Int32Array.from(inside);
  let top = 1e-6;
  for (let r = 0; r < 160; r++) for (let k = 0; k < cells.length; k++) { const i = cells[k]; f[i] += 1.75 * ((f[i - 1] + f[i + 1] + f[i - nx] + f[i + nx] + 1) / 4 - f[i]); }
  for (const v of f) top = Math.max(top, v);
  for (let i = 0; i < f.length; i++) f[i] = Math.pow(Math.max(f[i], 0) / top, .66);
  for (let r = 0; r < 2; r++) { const a = f.slice(); for (let y = 1; y < ny - 1; y++) for (let x = 1; x < nx - 1; x++) { const i = y * nx + x; f[i] = (a[i] * 4 + (a[i - 1] + a[i + 1] + a[i - nx] + a[i + nx]) * 2 + a[i - nx - 1] + a[i - nx + 1] + a[i + nx - 1] + a[i + nx + 1]) / 16; } }
  return f;
}

if (typeof document === "undefined") onmessage = ({ data: { id, picture, nx, ny } }) => {
  let high = null;
  try { high = inflate(picture, nx, ny, new OffscreenCanvas(nx, ny)); } catch { /* dann rechnet es die Seite selbst */ }
  picture.close(); // gibt den Speicher sofort frei
  postMessage({ id, high }, high ? [high.buffer] : []);
};
