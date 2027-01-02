// Besucherstatistik, Einstellungen, Seite „besucher“: nur für das Konto „Admin“, und darum erst geladen, wenn es sie aufschlägt. Gezählt wird am Server; was, und warum das ohne
// Cookie-Banner geht, steht in server/konten/besucher.mjs. Ob jemand sie sehen darf, entscheidet allein er.
import { request } from "./account.js";
import { currentLanguage, t } from "./i18n.js";
import { element, fill } from "./sheet.js";

const $ = (id) => document.getElementById(id);
const RANGES = [1, 7, 30, 90, 365, 0]; // Tage, 0 für alles; der Server kennt dieselben
const SHOWN = 8; // Zeilen je Liste, der Rest auf Wunsch
let days = 30, asked = 0, data = null;

const svg = (tag, attributes, ...content) => {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) e.setAttribute(name, value);
  e.append(...content);
  return e;
};
const number = (n) => new Intl.NumberFormat(currentLanguage().id, { maximumFractionDigits: n < 10 ? 1 : 0 }).format(n);
const dateOf = (day, options) => new Intl.DateTimeFormat(currentLanguage().id, { timeZone: "UTC", ...options }).format(new Date(day));
const shortDay = (day) => dateOf(day, { day: "numeric", month: "short" }), longDay = (day) => dateOf(day, { weekday: "short", day: "numeric", month: "long", year: "numeric" });
const weekday = (w) => dateOf(Date.UTC(2027, 0, 4 + w), { weekday: "short" }); // ab Montag
const clock = (h) => t("visitors.clock", h);
const sum = (list, key) => list.reduce((n, x) => n + x[key], 0);
const stay = (x) => (x.visits ? t("duration", Math.round(x.seconds / x.visits)) : "–");

/* ---------- Bausteine ---------- */
const section = (title, ...content) => element("section", {}, element("h3", {}, title), ...content.filter(Boolean));
const facts = (rows, className = "facts") => element("dl", { className }, ...rows.map(([name, value]) => element("div", {}, element("dt", {}, name), element("dd", {}, String(value)))));

// Jedes Diagramm auch als Tabelle
function table(head, rows) {
  const line = (tag, cells) => element("tr", {}, ...cells.map((text, i) => element(i ? tag : "th", i && tag === "td" ? {} : { scope: tag === "th" ? "col" : "row" }, String(text))));
  return element("details", { className: "visit-table" }, element("summary", {}, t("visitors.table")),
    element("div", {}, element("table", {}, element("thead", {}, line("th", head)), element("tbody", {}, ...rows.map((cells) => line("td", cells))))));
}

// Zeichnet in der Breite, die gerade da ist. draw(breite) liefert { svg, spot(x, y): worauf der Zeiger zeigt, oder null, count, tell(i): { x, y, title, rows } }.
// Tasten: nach links und rechts zum nächsten Wert
function chart(label, draw) {
  const tip = element("div", { className: "tip", hidden: true }), box = element("div", { className: "chart", tabIndex: 0 }, tip);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", label);
  let width = 0, now = null, at = null;
  function show(i) {
    at = i;
    now.mark?.(i);
    tip.hidden = i === null;
    if (i === null) return;
    const { x, y, title, rows } = now.tell(i);
    tip.replaceChildren(element("span", {}, title), ...rows.map(([name, value]) => element("span", {}, element("strong", {}, String(value)), ` ${name}`)));
    tip.style.left = `${Math.max(0, Math.min(width - tip.offsetWidth, x - tip.offsetWidth / 2))}px`;
    tip.style.top = `${y - tip.offsetHeight - 10 < 0 ? y + 14 : y - tip.offsetHeight - 10}px`;
  }
  new ResizeObserver(() => {
    if (!box.clientWidth || box.clientWidth === width) return;
    width = box.clientWidth;
    now = draw(width);
    box.querySelector("svg")?.remove();
    box.prepend(now.svg);
    show(null);
  }).observe(box);
  const point = (e) => { const r = box.getBoundingClientRect(); show(now.spot(e.clientX - r.left, e.clientY - r.top)); };
  box.addEventListener("pointermove", point);
  box.addEventListener("pointerdown", point);
  box.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") show(null); });
  box.addEventListener("blur", () => show(null));
  box.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!step || !now.count) return;
    e.preventDefault();
    show(at === null ? (step > 0 ? 0 : now.count - 1) : Math.max(0, Math.min(now.count - 1, at + step)));
  });
  return box;
}

// Runde Werte für die Achse, höchstens vier Schritte
function scale(most) {
  const rough = Math.max(1, most / 4), power = 10 ** Math.floor(Math.log10(rough)), step = [1, 2, 5, 10].map((n) => n * power).find((n) => n >= rough && Number.isInteger(n));
  const top = Math.max(step, Math.ceil(most / step) * step);
  return { top, ticks: Array.from({ length: top / step + 1 }, (_, i) => i * step) };
}
const HEIGHT = 190, HEAD = 18, FOOT = 24;
function frame(width, most) {
  const { top, ticks } = scale(most), left = 12 + 7.5 * number(top).length, y = (n) => HEAD + (HEIGHT - HEAD - FOOT) * (1 - n / top);
  const root = svg("svg", { width, height: HEIGHT, viewBox: `0 0 ${width} ${HEIGHT}`, "aria-hidden": "true" });
  for (const n of ticks) root.append(svg("line", { class: "grid", x1: left, x2: width, y1: y(n), y2: y(n) }), svg("text", { class: "label", x: left - 6, y: y(n) + 4, "text-anchor": "end" }, number(n)));
  return { root, left, y };
}

// Besucher je Tag als Linie, auch bei einem ganzen Jahr
const line = (list) => chart(t("visitors.perDay"), (width) => {
  const most = Math.max(...list.map((d) => d.visitors)), { root, left, y } = frame(width, most), right = width - 8, base = y(0);
  const x = (i) => (list.length > 1 ? left + 6 + ((right - left - 6) * i) / (list.length - 1) : (left + right) / 2);
  const points = list.map((d, i) => `${x(i).toFixed(1)} ${y(d.visitors).toFixed(1)}`).join(" L"), best = list.findIndex((d) => d.visitors === most);
  const every = Math.ceil(list.length / Math.max(2, Math.floor((right - left) / 76)));
  for (let i = list.length - 1; i >= 0; i -= every) {
    if (x(i) - left < 14 && list.length > 1) break; // stünde über den Zahlen links hinaus
    root.append(svg("text", { class: "label", x: Math.min(x(i), width - 20), y: HEIGHT - 6, "text-anchor": "middle" }, shortDay(list[i].day)));
  }
  if (list.length > 1) root.append(svg("path", { class: "area", d: `M${x(0)} ${base} L${points} L${x(list.length - 1)} ${base} Z` }), svg("path", { class: "line", d: `M${points}` }));
  const cross = svg("line", { class: "cross", y1: HEAD, y2: base, visibility: "hidden" }), dot = svg("circle", { class: "dot", r: 5, visibility: "hidden" });
  root.append(cross, ...(list.length < 15 ? list.map((d, i) => svg("circle", { class: "dot", r: 4, cx: x(i), cy: y(d.visitors) })) : []));
  if (most) root.append(svg("text", { class: "value", x: Math.max(left + 12, Math.min(x(best), width - 14)), y: y(most) - 9, "text-anchor": "middle" }, number(most)));
  root.append(dot);
  return {
    svg: root, count: list.length,
    spot: (px) => Math.max(0, Math.min(list.length - 1, Math.round(list.length > 1 ? ((px - x(0)) / (x(list.length - 1) - x(0))) * (list.length - 1) : 0))),
    mark(i) {
      for (const e of [cross, dot]) e.setAttribute("visibility", i === null ? "hidden" : "visible");
      if (i === null) return;
      for (const end of ["x1", "x2"]) cross.setAttribute(end, x(i));
      dot.setAttribute("cx", x(i));
      dot.setAttribute("cy", y(list[i].visitors));
    },
    tell: (i) => ({ x: x(i), y: y(list[i].visitors), title: longDay(list[i].day), rows: [[t("visitors.all"), number(list[i].visitors)], [t("visitors.account"), number(list[i].accounts)], [t("visitors.visits"), number(list[i].visits)], [t("visitors.stay"), stay(list[i])]] }),
  };
});

// Ein einzelner Tag: Besucher je Stunde
const columns = (hours) => chart(t("visitors.perHour"), (width) => {
  const most = Math.max(...hours), { root, left, y } = frame(width, most), slot = (width - left - 4) / 24, thick = Math.min(24, slot - 2), base = y(0);
  const bars = hours.map((n, h) => {
    const x = left + 2 + slot * h + (slot - thick) / 2, r = Math.min(4, thick / 2, base - y(n));
    if (h % 6 === 0 || h === 23) root.append(svg("text", { class: "label", x: x + thick / 2, y: HEIGHT - 6, "text-anchor": h === 23 ? "end" : "middle" }, clock(h)));
    return svg("path", { class: "bar", d: n ? `M${x} ${base} V${y(n) + r} q0 ${-r} ${r} ${-r} h${thick - 2 * r} q${r} 0 ${r} ${r} V${base} Z` : "" });
  });
  root.append(...bars);
  if (most) root.append(svg("text", { class: "value", x: left + 2 + slot * (hours.indexOf(most) + .5), y: y(most) - 7, "text-anchor": "middle" }, number(most)));
  return {
    svg: root, count: 24, spot: (px) => Math.max(0, Math.min(23, Math.floor((px - left - 2) / slot))),
    mark: (i) => bars.forEach((b, h) => b.classList.toggle("on", h === i)),
    tell: (h) => ({ x: left + 2 + slot * (h + .5), y: y(hours[h]), title: t("visitors.between", clock(h), clock((h + 1) % 24)), rows: [[t("visitors.all"), number(hours[h])]] }),
  };
});

// Wochentag und Stunde: je kräftiger, desto mehr sind im Schnitt da
const shade = (n, most) => (n ? .12 + .88 * (n / most) : 0);
const week = (hours) => chart(t("visitors.when"), (width) => {
  const left = 34, slot = (width - left) / 24, high = Math.max(18, Math.min(24, slot)), most = Math.max(...hours.flat()), height = 7 * high + FOOT;
  const root = svg("svg", { width, height, viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" }), cells = [];
  hours.forEach((row, w) => {
    root.append(svg("text", { class: "label", x: 0, y: high * (w + .5) + 4 }, weekday(w)));
    row.forEach((n, h) => {
      const place = { x: left + slot * h, y: high * w, width: slot - 2, height: high - 2, rx: 2 };
      cells.push(svg("rect", { ...place, class: "cell", "fill-opacity": shade(n, most).toFixed(3) }));
      root.append(svg("rect", { ...place, class: "empty" }), cells.at(-1));
    });
  });
  for (const h of [0, 6, 12, 18]) root.append(svg("text", { class: "label", x: left + slot * h, y: height - 6 }, clock(h)));
  return {
    svg: root, count: 168,
    spot: (x, y) => (x < left || y > 7 * high ? null : Math.min(6, Math.floor(y / high)) * 24 + Math.max(0, Math.min(23, Math.floor((x - left) / slot)))),
    mark: (i) => cells.forEach((c, n) => c.classList.toggle("on", n === i)),
    tell: (i) => ({ x: left + slot * (i % 24 + .5), y: high * Math.floor(i / 24), title: `${weekday(Math.floor(i / 24))}, ${t("visitors.between", clock(i % 24), clock((i + 1) % 24))}`, rows: [[t("visitors.average"), number(hours[Math.floor(i / 24)][i % 24])]] }),
  };
});
const legend = (most) => element("p", { className: "hint scale" }, "0", ...[.12, .34, .56, .78, 1].map((o) => { const s = element("span", {}); s.style.opacity = o; return s; }), t("visitors.scale", number(most)));

// Eine Rangliste mit Balken. rows: [Name, Zahl]
function bars(rows) {
  if (!rows.length) return element("p", { className: "hint" }, t("visitors.none"));
  const all = rows.reduce((n, [, count]) => n + count, 0), most = Math.max(...rows.map(([, count]) => count));
  const list = element("ul", { className: "bars" }, ...rows.map(([name, count], i) => {
    const bar = element("i", {});
    bar.style.width = `${(count / most) * 100}%`;
    return element("li", { hidden: i >= SHOWN }, element("span", {}, name), element("strong", {}, number(count)), element("small", {}, t("percent", count && count / all < .01 ? "< 1" : Math.round((count / all) * 100))), bar);
  }));
  if (rows.length <= SHOWN) return list;
  const more = element("button", { type: "button", className: "text-btn" }, t("visitors.more", rows.length - SHOWN));
  more.addEventListener("click", () => { for (const item of list.children) item.hidden = false; more.remove(); });
  return element("div", {}, list, more);
}

/* ---------- Die Seite ---------- */
// Namen, die der Browser kennt; was er nicht kennt, bleibt als Kürzel stehen
function naming(type) {
  const names = new Intl.DisplayNames(currentLanguage().id, { type });
  return (code) => { try { return names.of(code); } catch { return code; } };
}
const ROBOTS = ["asked", "gather", "search"]; // s. ROBOTS in server/konten/besucher.mjs
const LENGTHS = ["0", "1", "5", "15", "60"];

function draw() {
  const { days: list, lists, hours, now, accounts, before } = data, all = sum(list, "visitors"), total = { visits: sum(list, "visits"), seconds: sum(list, "seconds") };
  const rows = (kind, nameOf = (key) => key) => bars((lists[kind] || []).map(([key, n]) => [key ? nameOf(key) : t("visitors.unknown"), n]));
  const today = days === 1, hoursToday = today && hours.find((row) => row.some(Boolean)) || Array(24).fill(0), lengths = Object.fromEntries(lists.length || []);
  const named = (key, content) => element("div", {}, element("p", { className: "hint" }, t(`visitors.robots.${key}`)), content);
  const pageName = (path) => (path === "/" ? t("visitors.app") : path.slice(1));
  const device = (key) => t(`visitors.device.${key}`), pair = (...parts) => element("div", { className: "bars-pair" }, ...parts);
  $("visitors").replaceChildren(
    element("section", {}, facts([
      [t("visitors.now"), number(now.online)], [t("visitors.all"), number(all)], [t("visitors.visits"), number(total.visits)],
      [t("visitors.stay"), stay(total)], [t("visitors.peak"), number(Math.max(...list.map((d) => d.peak)))], [t("visitors.created"), number(sum(list, "created"))],
    ], "tiles")),
    section(t(today ? "visitors.perHour" : "visitors.perDay"), today ? columns(hoursToday) : line(list),
      before !== null && element("p", { className: "hint below" }, t("visitors.before", number(before), before ? Math.round((all / before - 1) * 100) : null)),
      element("p", { className: "hint below" }, t("visitors.counting")),
      today ? table([t("visitors.hour"), t("visitors.all")], hoursToday.map((n, h) => [clock(h), number(n)]))
        : table([t("visitors.day"), t("visitors.all"), t("visitors.account"), t("visitors.visits"), t("visitors.stay"), t("visitors.peak")], [...list].reverse().map((d) => [dateOf(d.day, { dateStyle: "medium" }), number(d.visitors), number(d.accounts), number(d.visits), stay(d), number(d.peak)]))),
    section(t("visitors.countries"), rows("country", naming("region")), element("p", { className: "hint below" }, element("a", { href: "https://db-ip.com", target: "_blank", rel: "noopener" }, "IP Geolocation by DB-IP"))),
    section(t("visitors.from"), bars((lists.from || []).map(([site, n]) => [site || t("visitors.direct"), n])), element("p", { className: "hint below" }, t("visitors.fromNote"))),
    section(t("visitors.pages"), rows("page", pageName)),
    section(t("visitors.robots"), ...ROBOTS.flatMap((group) => {
      const n = (lists[group] || []).reduce((all, [, count]) => all + count, 0);
      return [element("h4", {}, `${t(`visitors.robots.${group}`)}: ${number(n)}`), n ? pair(named("which", rows(group)), named("read", rows(`${group}.page`, pageName))) : null];
    }), element("p", { className: "hint below" }, t("visitors.robotsNote"))),
    ...(today ? [] : [section(t("visitors.when"), week(hours), legend(Math.max(...hours.flat())), table([t("visitors.hour"), ...hours.map((_, w) => weekday(w))], hours[0].map((_, h) => [clock(h), ...hours.map((row) => number(row[h]))])))]),
    section(t("visitors.lengths"), total.visits ? bars(LENGTHS.map((m) => [t(`visitors.length.${m}`), lengths[m] || 0])) : bars([])),
    section(t("visitors.devices"), pair(rows("device", device), rows("system")), element("p", { className: "hint below" }, t("visitors.ipad"))),
    section(t("visitors.browsers"), rows("browser")),
    section(t("visitors.languages"), rows("language", naming("language"))),
    section(t("visitors.accounts"), facts([[t("visitors.accountsAll"), number(accounts.all)], [t("visitors.accountsWeek"), number(accounts.week)], [t("visitors.accountsMonth"), number(accounts.month)]])),
    section(t("visitors.matches"), rows("play", (key) => { const [game, friends] = key.split("."); return friends ? t("visitors.friends", t(`game.${game}`)) : t(`game.${game}`); })),
  );
}

export async function renderVisitors() {
  fill($("visitorRanges"), RANGES.map((n) => {
    const b = element("button", { type: "button", className: "segment" }, t("visitors.range", n));
    b.setAttribute("aria-pressed", String(n === days));
    b.addEventListener("click", () => { days = n; renderVisitors(); });
    return b;
  }));
  const turn = ++asked, box = $("visitors");
  box.classList.add("waits"); // das Alte bleibt so lange stehen
  let problem = "";
  try {
    const answer = await request("GET", `visitors?days=${days}`);
    if (turn !== asked) return; // inzwischen etwas anderes gewählt
    data = answer;
  } catch (e) {
    if (turn !== asked) return;
    problem = t(`account.${e.message}`);
    data = null;
  }
  box.classList.remove("waits");
  $("visitorStatus").textContent = problem;
  if (data) draw();
  else box.replaceChildren();
}
