// Schreibt die Seiten zum Nachlesen, damit Suchmaschinen und KIs das Spiel finden und verstehen: de/, en/, ja/ (Einstieg, Regeln, Karten, Glossar, Impressum),
// dazu sitemap.xml und llms.txt.
//     node tools/seiten/seiten.mjs            schreibt alles neu; nötig, wenn sich Regeltexte, Glossar, Kartengeschichten, Impressum oder texte.mjs ändern
//     node tools/seiten/seiten.mjs --pruefen  sagt nur, ob es stimmt (auch tests/projekt.test.mjs)
// Die App ist eine einzige Adresse und braucht Skripte; was darin steht, sieht ohne sie niemand auf Englisch oder Japanisch. Diese Seiten sind fertiges HTML, eine Adresse je
// Thema und Sprache. Ihre Texte holen sie aus index.html und js/lang/, mit den voreingestellten Regeln; was nur hier steht, steht in texte.mjs.
// Die Adressen enden auf .html und nie auf /: Bis Version 268 zeigte der Service Worker für jede, die auf / endet, das Spiel.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { DECK } from "../../js/deck.js";
import { NINTENDO as HACHI, VALUES } from "../../js/hachihachi-values.js";
import { NINTENDO as KOI } from "../../js/koikoi-engine.js";
import { TEXTS } from "./texte.mjs";

const ROOT = fileURLToPath(new URL("../../", import.meta.url)), SITE = "https://hanafuda.at/", GITHUB = "https://github.com/stephanhuebsch/hanafuda-at";
const ROUNDS = 3, LANGUAGES = ["de", "en", "ja"], PAGES = ["start", "koikoi", "hachihachi", "cards", "glossary", "legal"];
const LANG = Object.fromEntries(await Promise.all(LANGUAGES.map(async (id) => [id, (await import(`../../js/lang/${id}.js`)).default])));
const urlOf = (lang, page) => `${SITE}${lang}/${TEXTS[lang][page].file}`;
const escape = (text) => text.replace(/&(?!\w+;)/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

// ---------- Aus der Seite der App ----------
// index.html ist sauber geschrieben, da reicht ein ganz einfacher Parser: Text oder { tag, attrs, children }
function parse(html) {
  const root = { children: [] }, open = [root];
  for (const [, comment, close, tag, attrs, text] of html.matchAll(/(<!--[\s\S]*?-->)|<\/(\w+)>|<(\w+)((?:\s+[\w-]+(?:="[^"]*")?)*)\s*>|([^<]+)/g)) {
    if (comment) continue;
    if (close) {
      if (open.pop().tag !== close) throw new Error(`</${close}> passt nicht`);
    } else if (tag) {
      const node = { tag, attrs: Object.fromEntries([...attrs.matchAll(/([\w-]+)(?:="([^"]*)")?/g)].map(([, name, value]) => [name, value ?? ""])), children: [] };
      open.at(-1).children.push(node);
      if (!["br", "img"].includes(tag)) open.push(node);
    } else open.at(-1).children.push(text);
  }
  if (open.length > 1) throw new Error(`<${open.at(-1).tag}> bleibt offen`);
  return root.children;
}
const app = readFileSync(`${ROOT}index.html`, "utf8");
function section(id) {
  const [, tag] = new RegExp(`<(div|article) class="page[^"]*"[^>]* data-page="${id}"`).exec(app);
  const from = app.indexOf(`data-page="${id}"`), start = app.lastIndexOf("<", from), line = app.lastIndexOf("\n", start) + 1;
  const end = app.indexOf(`\n${app.slice(line, start)}</${tag}>`, start); // schließt auf derselben Einrückung
  return parse(app.slice(start, end) + `</${tag}>`)[0];
}

const cardName = (t, c) => `${t.pair(t.plants[c.month], t[`motif.${c.motif}`])} (${t.months[c.month]})`;
const picture = (t, c, lazy = true) => `<img src="../vendor/cards-mantia/${c.id}.svg" alt="${escape(cardName(t, c))}" width="122" height="200"${lazy ? " loading=\"lazy\"" : ""}>`;

// Die japanischen Namen der Kombinationen, unter denen viele sie suchen: aus dem Glossar
const GLOSSARY = app.slice(app.indexOf("data-page=\"glossar\""));
const JAPANESE = { fiveBrights: "gGoko", fourBrights: "gShiko", rainyBrights: "gAme", threeBrights: "gSanko", flowerViewing: "gHanami", moonViewing: "gTsukimi", boarDeer: "gIno", poetry: "gAkatan", blues: "gAotan" };
const japanese = (lang, key) => (lang === "ja" || !JAPANESE[key] ? "" : ` <span class="also">${lang === "de" ? new RegExp(`data-t="${JAPANESE[key]}">(.*?)</dt>`).exec(GLOSSARY)[1] : LANG[lang].page[JAPANESE[key]]}</span>`);

const KEEP = new Set(["href", "lang"]);
const LEVEL = { h3: "h2", h4: "h3" };
function render(nodes, lang, rules, values) {
  const t = LANG[lang], holds = (r) => {
    if (r[0] === "!") return !holds(r.slice(1));
    const [id, value] = r.split("=");
    return value ? rules[id] === value : rules[id];
  };
  const show = (n) => {
    if (typeof n === "string") return n;
    const { tag, attrs } = n, key = attrs["data-t"];
    if (tag === "button" || /\b(rules-note|lesson|icon)\b/.test(attrs.class || "")) return "";
    if (attrs["data-rule"] && !attrs["data-rule"].split(" ").every(holds)) return "";
    let children = key && lang !== "de" ? parse(t.page[key]) : n.children;
    if ("data-rounds" in attrs) return t.roundsWord[ROUNDS];
    if (attrs["data-points"]) children = [t.points(values[attrs["data-points"]])];
    let inner = attrs["data-cards"] ? attrs["data-cards"].split(" ").map((id) => picture(t, DECK.find((c) => c.id === id))).join("") : children.map(show).join("");
    if (key === "combosText") inner = inner.replace(/(?<=[.。])\s*[^.。]+[.。]$/, ""); // „Tippe eine Karte an …“ geht nur in der App
    if (key === "hhGoOn") inner = inner.replace(TEXTS[lang].tap, "");
    if (tag === "span" && !attrs.class && !attrs.lang) return inner;
    const kept = Object.entries(attrs).filter(([name, value]) => KEEP.has(name) || (name === "class" && value !== "red" && !value.startsWith("page"))).map(([name, value]) => ` ${name}="${name === "href" && !/^(https?|mailto):/.test(value) ? `../${value}` : value}"`).join("");
    return `<${LEVEL[tag] || tag}${kept}>${inner}${tag === "br" ? "" : `</${LEVEL[tag] || tag}>`}${tag === "strong" ? japanese(lang, key) : ""}`;
  };
  return nodes.map(show).join("").replace(/^\s*\n/gm, "").replace(/^ +/gm, "").trim();
}

// ---------- Was auf den Seiten steht ----------
function start(lang) {
  const text = TEXTS[lang], link = (page, words) => `<a href="${text[page].file}">${words}</a>`, t = LANG[lang].page || {};
  const put = (s) => s.replace(/\{(\w+)\}/g, (_, id) => ({
    koikoi: link("koikoi", t.koikoi || "Koi-Koi"), hachihachi: link("hachihachi", t.hachihachi || "Hachi-Hachi"), koikoiRules: link("koikoi", text.koikoi.link), karten: link("cards", text.cards.link), github: `<a href="${GITHUB}">GitHub</a>`,
  })[id]);
  return `<img class="table" src="../seiten/tisch.jpg" alt="${text.picture}" width="1200" height="630">
${text.start.sections.map(([title, body]) => `<section>\n<h2>${title}</h2>\n${Array.isArray(body) ? `<ul>\n${body.map((b) => `<li>${put(b)}</li>`).join("\n")}\n</ul>` : `<p>${put(body)}</p>`}\n</section>`).join("\n")}
<section>
<h2>${text.start.faqTitle}</h2>
${text.start.faq.map(([q, a]) => `<h3>${q}</h3>\n<p>${put(a)}</p>`).join("\n")}
</section>`;
}
const rules = (id, sheet) => (lang) => `<p><a href="../regeln/${sheet}-${lang}.pdf">${TEXTS[lang].pdf}</a></p>
${render(section(sheet).children, lang, id === "koikoi" ? KOI : HACHI, VALUES[HACHI.values])}`;
// Je Monat die vier Karten, darunter, was man von ihnen erzählt. Mehrere Karten teilen sich manche Geschichte: Die steht nur beim ersten Mal
function cards(lang) {
  const t = LANG[lang], told = new Set();
  const story = (c) => {
    const id = c.type === "kasu" ? `kasu-${c.month}` : !c.ribbon ? c.motif : c.ribbon === "poem" ? (c.month === 2 ? "miyoshino" : "akayoroshi") : c.month === 10 ? "weidenschleife" : c.ribbon === "blue" ? "blau" : "rot"; // wie storyId() in js/cards.js
    if (told.has(id)) return "";
    told.add(id);
    const name = c.type === "kasu" ? t["type.kasu"] : c.ribbon ? t[`motif.${c.motif}`] : `${t[`motif.${c.motif}`]} (${t[`type.${c.type}`]})`;
    return `<h3>${name}</h3>\n<p>${c.type === "kasu" ? t["story.kasu"][c.month] : t[`story.${id}`]}</p>\n`;
  };
  return `<p class="hint">${t.storyNote}</p>\n${t.months.map((month, i) => {
    const four = DECK.filter((c) => c.month === i);
    return `<section>\n<h2>${lang === "de" || lang === "en" ? `${month}: ${t.plants[i]}` : `${month}　${t.plants[i]}`}</h2>\n<div class="minis month">${four.map((c) => picture(t, c, i > 0)).join("")}</div>\n${four.map(story).join("")}</section>`;
  }).join("\n")}`;
}
const CONTENT = {
  start, koikoi: rules("koikoi", "koi-koi"), hachihachi: rules("hachihachi", "hachi-hachi"), cards,
  glossary: (lang) => render(section("glossar").children, lang), legal: (lang) => render(section("impressum").children, lang),
};

// ---------- Das Gerüst ----------
const STYLE = readFileSync(new URL("seiten.css", import.meta.url), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/\n\s*/g, "\n").trim();
const game = (lang) => ({ // auch in index.html, dort von Hand
  "@context": "https://schema.org", "@type": ["VideoGame", "WebApplication"], name: "Hanafuda", alternateName: ["花札", "hanafuda.at"], url: SITE, description: TEXTS[lang].start.description, image: `${SITE}seiten/tisch.jpg`,
  applicationCategory: "GameApplication", genre: ["Card game", "Hanafuda", "Koi-Koi", "Hachi-Hachi"], gamePlatform: "Web browser", operatingSystem: "Any", playMode: ["SinglePlayer", "MultiPlayer"], inLanguage: LANGUAGES,
  isAccessibleForFree: true, offers: { "@type": "Offer", price: 0, priceCurrency: "EUR" }, author: { "@type": "Person", name: "Stephan Hübsch" }, sameAs: [GITHUB],
});
function build(lang, page) {
  const text = TEXTS[lang], { title, description, h1, lead } = text[page], url = urlOf(lang, page), legal = page === "legal";
  const others = PAGES.filter((p) => p !== page && p !== "legal");
  // Die App selbst (/) wählt ihre Sprache nach dem Gerät: Sie ist die Fassung für alle anderen Sprachen
  const alternate = [...LANGUAGES.map((l) => [l, urlOf(l, page)]), ...(page === "start" ? [["x-default", SITE]] : [])];
  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<!-- Erzeugt von tools/seiten/seiten.mjs, nicht von Hand ändern -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${title}</title>
<meta name="description" content="${escape(description)}">
${legal ? "<meta name=\"robots\" content=\"noindex, follow\">" : `<link rel="canonical" href="${url}">
${alternate.map(([l, href]) => `<link rel="alternate" hreflang="${l}" href="${href}">`).join("\n")}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Hanafuda">
<meta property="og:title" content="${escape(title)}">
<meta property="og:description" content="${escape(description)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${SITE}seiten/tisch.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">`}
<meta name="theme-color" content="#c5301f">
<link rel="icon" href="../icons/gras/klein.svg" type="image/svg+xml">
<link rel="icon" href="../icons/gras/192.png" type="image/png" sizes="192x192">
${page === "start" ? `<script type="application/ld+json">${JSON.stringify(game(lang))}</script>\n` : ""}<style>
${STYLE}
</style>
</head>
<body>
<header>
<a class="logo" href="../"><img src="../lettering/mond.svg" alt="Hanafuda" width="125" height="65"></a>
<nav aria-label="${text.languages}">${LANGUAGES.map((l) => (l === lang ? `<strong>${TEXTS[l].name}</strong>` : `<a href="../${l}/${TEXTS[l][page].file}" hreflang="${l}" lang="${l}">${TEXTS[l].name}</a>`)).join("")}</nav>
</header>
<main>
<h1>${h1}</h1>
${lead ? `<p class="lead">${lead}</p>\n` : ""}${legal ? "" : `<p class="go"><a class="play" href="../">${text.play}</a> <span>${text.playNote}</span></p>\n`}${CONTENT[page](lang)}
${legal || page === "start" ? "" : `<p class="go"><a class="play" href="../">${text.play}</a> <span>${text.playNote}</span></p>\n`}</main>
<footer>
<nav aria-label="${text.more}">${others.map((p) => `<a href="${text[p].file}">${text[p].link}</a>`).join("")}<a href="${GITHUB}">${text.source}</a>${legal ? "" : `<a href="${text.legal.file}">${text.legal.link}</a>`}</nav>
${legal ? "" : `<p>${text.credit}</p>\n`}</footer>
</body>
</html>
`;
}

function sitemap() {
  const entry = (url, alternate) => `<url><loc>${url}</loc>${alternate.map(([l, href]) => `<xhtml:link rel="alternate" hreflang="${l}" href="${href}"/>`).join("")}</url>`;
  const pages = PAGES.filter((p) => p !== "legal"), all = (page) => [...LANGUAGES.map((l) => [l, urlOf(l, page)]), ...(page === "start" ? [["x-default", SITE]] : [])];
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${[entry(SITE, all("start")), ...pages.flatMap((page) => LANGUAGES.map((lang) => entry(urlOf(lang, page), all(page))))].join("\n")}
</urlset>
`;
}

// Kurzfassung für KIs, die danach suchen (llmstxt.org)
const llms = () => `# Hanafuda (hanafuda.at)

> ${TEXTS.en.start.lead}

- Play: ${SITE}
- Price: free, no ads, no purchases, no tracking
- Account: not needed to play against the computer; user name and password only (no e-mail address) to play against people or to sync progress
- Games: Koi-Koi (two players), Hachi-Hachi (three players), with adjustable house rules
- Opponents: eleven computer opponents, or live games against people
- Learning: guided first game, printable rules, review of finished games move by move
- Devices: any current browser on phone, tablet or computer; can be installed as an app and works offline
- Languages: English, German, Japanese
- Open source: ${GITHUB}
${LANGUAGES.toSorted((a) => (a === "en" ? -1 : 0)).map((lang) => `
## ${TEXTS[lang].name}

${PAGES.filter((p) => p !== "legal").map((p) => `- [${TEXTS[lang][p].link}](${urlOf(lang, p)}): ${TEXTS[lang][p].description}`).join("\n")}
`).join("")}`;

export const files = () => ({
  ...Object.fromEntries(LANGUAGES.flatMap((lang) => PAGES.map((page) => [`${lang}/${TEXTS[lang][page].file}`, build(lang, page)]))),
  "sitemap.xml": sitemap(), "llms.txt": llms(),
});
export const outdated = () => Object.entries(files()).filter(([file, text]) => !existsSync(ROOT + file) || readFileSync(ROOT + file, "utf8") !== text).map(([file]) => file);

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (process.argv.includes("--pruefen")) {
    const old = outdated();
    if (old.length) { console.error(`Nicht aktuell: ${old.join(", ")}\nnode tools/seiten/seiten.mjs`); process.exit(1); }
  } else for (const [file, text] of Object.entries(files())) {
    mkdirSync(dirname(ROOT + file), { recursive: true });
    writeFileSync(ROOT + file, text);
  }
}
