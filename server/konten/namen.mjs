// Welche Benutzernamen niemand sehen soll: Beschimpfungen, sexuelle Ausdrücke, Verherrlichung der NS-Zeit, dazu Namen, die nach dem Betreiber
// klingen. Alle Gegner und Zuschauer lesen sie. Der Filter fängt nur das Naheliegende ab; was durchrutscht, ändert man am Server mit
// „sudo hanafuda-konto umbenennen“ (konten.mjs).
//
// ACHTUNG, die Listen enthalten genau diese Wörter. ANYWHERE gilt mitten im Namen, ALONE nur als eigenes Wort: Sonst wären „Marschall“, „Yoshito“, „Hancock“ und
// „Essex“ verboten. Neues lieber in ALONE, und vorher überlegen, in welchen deutschen, englischen und japanischen Namen es vorkommt.
const ANYWHERE = `
  arschloch arschgeige fick fotze hurensohn hurenkind hurensoehne wichser wixer wixxer schwuchtel schlampe missgeburt pimmel titten scheisse drecksau nigger nigga neger
  kanake zigeuner kameltreiber judensau judenschwein untermensch krueppel spasti kinderschaender paedophil pedophil
  hitler himmler goebbels siegheil heilhit hakenkreuz auschwitz holocaust gaskammer neonazi reichsfuehrer
  fuck motherf cunt whore bitch asshole faggot dickhead bullshit shithead pussy porno blowjob cumshot retarded killyou killall pedobear
  ちんぽ まんこ きちがい 気違い 強姦 れいぷ せっくす おっぱい 殺す 死ね`.trim().split(/\s+/);
const ALONE = new Set(`
  arsch hure huren nutte nutten sau spast spacko mongo tschusch polacke scheiss titte schwanzlutscher vergewaltiger nazi nazis
  shit slut sluts cock cocks dick dicks tits penis vagina anal anus sex rape rapist porn dildo tranny chink gook paki spic coon kys nude nudes incest
  chinko しね ちんこ れいぷ`.trim().split(/\s+/));
const HARMLESS = ["scunthorpe", "ぱちんこ"]; // enthalten etwas aus ANYWHERE oder ALONE, sind aber keine
const OURS = new Set(["admin", "administrator", "moderator", "support"]);

const DIGITS = { 0: "o", 1: "i", 3: "e", 4: "a", 5: "s", 7: "t" }; // „f1ck“
// Umlaute ausgeschrieben, andere Zeichen ohne Akzente, Katakana wie Hiragana, „fuuuck“ wie „fuck“
const plain = (text) => text.normalize("NFKC").toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "").normalize("NFC")
  .replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 96)).replace(/(.)\1{2,}/gu, "$1");
const spelled = (text) => text.replace(/[013457]/g, (d) => DIGITS[d]);

// true: Diesen Namen darf sich niemand aussuchen
export function improper(name) {
  const whole = plain(name.replace(/[._-]/g, "")), words = name.replace(/(\p{Ll})(\p{Lu})/gu, "$1 $2").split(/[\s._-]+/).map(plain);
  const all = [whole, spelled(whole)].map((w) => HARMLESS.reduce((rest, x) => rest.replaceAll(x, " "), w));
  const single = [...words, ...words.map(spelled), ...words.map((w) => w.replace(/\d+/g, "")), ...all, whole.replace(/\d+/g, "")];
  return all.some((w) => ANYWHERE.some((bad) => w.includes(bad))) || single.some((w) => ALONE.has(w) || OURS.has(w)) || /^k[._-]*k[._-]*k$/i.test(name);
}
