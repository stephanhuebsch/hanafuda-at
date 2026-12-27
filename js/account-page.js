// Einstellungen, Seite „Konto“: anlegen, anmelden, zwischen zwei Spielständen wählen, abgleichen, Passwort ändern, abmelden, löschen.
// Was dabei geschieht, steht in account.js; das Gerüst der Seite in index.html.
import * as account from "./account.js";
import { currentLanguage, t } from "./i18n.js";
import { fill, setupConfirm } from "./sheet.js";
import { play } from "./sound.js";

const $ = (id) => document.getElementById(id);
const EXPIRED = "expired";

// onReplace(): Gleich gilt ein anderer Spielstand, bis dahin darf niemand mehr etwas speichern · restart(seite): lädt neu und schlägt sie wieder auf
export function setupAccountPage({ onReplace, restart }) {
  let mode = "login"; // oder create
  let both = null; // die zwei Stände, zwischen denen zu wählen ist, s. sides() in account.js
  let working = false;
  const signedIn = () => !["out", EXPIRED].includes(account.status().state);
  const say = (text = "") => {
    $("accountStatus").textContent = text;
    if (text && !$("accountPage").hidden) $("accountStatus").scrollIntoView({ block: "nearest" }); // sie steht oben, gedrückt hat man vielleicht unten
  };

  // Führt etwas aus und meldet, was daneben ging. Währenddessen ist kein Knopf der Seite zu drücken
  async function run(work, done) {
    if (working) return;
    working = true;
    const buttons = [...$("accountPage").querySelectorAll("button, input")].filter((b) => !b.disabled);
    const patience = setTimeout(() => say(t("account.wait")), 250);
    buttons.forEach((b) => { b.disabled = true; });
    let failed = "";
    try { await work(); } catch (e) { failed = e.message; }
    clearTimeout(patience);
    buttons.forEach((b) => { b.disabled = false; });
    working = false;
    render();
    if (failed) play("gehtnicht");
    say(failed ? t(`account.${failed}`) : done ? t(done) : "");
    return !failed;
  }

  function renderModes() {
    fill($("accountModes"), ["login", "create"].map((id) => {
      const b = document.createElement("button");
      Object.assign(b, { type: "button", className: "segment", textContent: t(`account.${id}`) });
      b.setAttribute("aria-pressed", String(id === mode));
      b.addEventListener("click", () => { mode = id; say(); render(); });
      return b;
    }));
    const fresh = mode === "create";
    $("accountGo").textContent = t(`account.${mode}`);
    $("accountPassword").autocomplete = fresh ? "new-password" : "current-password";
    $("accountRules").hidden = !fresh;
    $("accountForgotten").hidden = fresh;
  }

  function render() {
    const s = account.status();
    $("accountOut").hidden = signedIn();
    $("accountChoose").hidden = s.state !== "choose";
    $("accountIn").hidden = !["in", "newer"].includes(s.state);
    renderModes();
    $("accountExpired").hidden = s.state !== EXPIRED;
    if (s.state === EXPIRED && !$("accountName").value) $("accountName").value = s.name;
    $("accountWho").textContent = t("account.as", s.name);
    renderSync(s);
    if (s.state === "choose") { if (!both && !working) compare(); }
    else both = null;
    $("accountPasswordForm").hidden = true;
    $("accountChange").hidden = false;
    for (const id of ["accountEverywhere", "accountRemove"]) { $(id).hidden = false; $(`${id}Confirm`).hidden = true; }
  }
  function renderSync(s = account.status()) {
    const when = s.at && new Intl.DateTimeFormat(currentLanguage().id, { dateStyle: "medium", timeStyle: "short" }).format(s.at);
    $("accountSync").textContent = s.state === "newer" ? t("account.newer")
      : s.busy ? t("account.busySync")
      : s.problem ? `${t(`account.${s.problem}`)} ${t("account.later")}`
      : when ? t("account.synced", when) : "";
  }

  async function compare() {
    const show = (id, side) => { $(id).textContent = side ? t("account.side", side.played, side.won, side.coins) : ""; };
    for (const id of ["accountUseCloud", "accountUseDevice"]) $(id).disabled = true;
    try { both = await account.sides(); } catch (e) { return say(t(`account.${e.message}`)); }
    show("accountThere", both.there);
    show("accountHere", both.here);
    for (const id of ["accountUseCloud", "accountUseDevice"]) $(id).disabled = false;
  }
  $("accountUseDevice").addEventListener("click", () => run(() => account.useDevice(both), "account.done"));
  $("accountUseCloud").addEventListener("click", () => run(async () => {
    onReplace();
    await account.useAccount(both);
    await restart("konto");
  }));
  $("accountCancel").addEventListener("click", () => run(() => account.logout()));

  $("accountForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = $("accountName").value, password = $("accountPassword").value, create = mode === "create";
    if (!name.trim() || !password) { say(t("account.missing")); return $(name.trim() ? "accountPassword" : "accountName").focus(); }
    const ok = await run(() => (create ? account.create : account.login)(name, password));
    if (!ok) return $("accountPassword").focus({ preventScroll: true });
    $("accountForm").reset();
    reveal();
    mode = "login";
    play("erfolg");
    render();
    say(account.status().state === "choose" ? "" : t(create ? "account.created" : "account.welcome"));
  });
  // Passwort zeigen: gibt es an beiden Feldern
  const reveal = () => { for (const [box, field] of [["accountShow", "accountPassword"], ["accountShowNew", "accountNew"]]) $(field).type = $(box).checked ? "text" : "password"; };
  for (const id of ["accountShow", "accountShowNew"]) $(id).addEventListener("change", reveal);

  $("accountNow").addEventListener("click", () => run(() => account.sync()));
  $("accountChange").addEventListener("click", () => {
    say();
    $("accountPasswordForm").reset();
    reveal();
    $("accountUser").value = account.status().name; // unsichtbar, damit der Passwortmanager weiß, zu wem es gehört
    $("accountPasswordForm").hidden = false;
    $("accountChange").hidden = true;
    $("accountNew").focus();
  });
  $("accountPasswordForm").querySelector("[data-no]").addEventListener("click", () => { say(); render(); $("accountChange").focus(); });
  $("accountPasswordForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const password = $("accountNew").value;
    if (!password) { say(t("account.missingNew")); return $("accountNew").focus(); }
    const ok = await run(() => account.changePassword(password), "account.changed");
    if (ok || !signedIn()) return;
    $("accountPasswordForm").hidden = false;
    $("accountChange").hidden = true;
    $("accountNew").focus({ preventScroll: true });
  });
  $("accountLogout").addEventListener("click", () => run(() => account.logout(), "account.bye"));
  setupConfirm($("accountEverywhere"), $("accountEverywhereConfirm"), () => run(() => account.logout(true), "account.bye"));
  setupConfirm($("accountRemove"), $("accountRemoveConfirm"), () => run(() => account.remove(), "account.removed"));

  // Im Hintergrund abgeglichen: nur diese Zeile neu, ein halb ausgefülltes Feld bleibt stehen. Hat sich mehr geändert, alles
  let shown = "";
  addEventListener("account", () => {
    if (!$("settingsDialog").open || working) return;
    const { state } = account.status();
    if (state !== shown && !$("accountPage").hidden) render();
    shown = state;
    renderSync();
    $("sumAccount").textContent = summary();
  });
  function summary() {
    const { state, name } = account.status();
    return state === "out" ? t("account.short") : state === "in" || state === "newer" ? t("account.as", name) : t(`account.short.${state}`);
  }
  return { signedIn, summary, render() { say(); render(); shown = account.status().state; } };
}
