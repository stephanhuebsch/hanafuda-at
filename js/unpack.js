// Entpackt die großen Kartenbilder für js/foil.js in einem eigenen Thread (Worker): Im Hauptstrang hing das Blättern sonst bei jeder Karte, bei Bildern mit Deckkraft am längsten
// Hinein: { src, w, h, paper }, paper: Farbe unter durchsichtigen Stellen oder null · Heraus: { src, pixels }, die Farbwerte in der Größe w × h, null: geht hier nicht

const open = []; // das jüngste zuerst: Wer schnell blättert, wartet nicht auf Karten, die schon vorbei sind
let busy = false;

async function unpack({ src, w, h, paper }) {
  const res = await fetch(src);
  if (!res.ok) throw new Error(`${src}: ${res.status}`);
  const picture = await createImageBitmap(await res.blob()), g = new OffscreenCanvas(w, h).getContext("2d", { willReadFrequently: true });
  if (paper) { g.fillStyle = paper; g.fillRect(0, 0, w, h); }
  g.imageSmoothingQuality = "high";
  g.drawImage(picture, 0, 0, w, h);
  picture.close(); // gibt den Speicher sofort frei
  return g.getImageData(0, 0, w, h).data;
}

onmessage = async ({ data }) => {
  open.push(data);
  if (busy) return;
  busy = true;
  while (open.length) {
    const job = open.pop(), pixels = await unpack(job).catch(() => null);
    postMessage({ src: job.src, pixels }, pixels ? [pixels.buffer] : []);
  }
  busy = false;
};
