// The menu for guests on their own phone. It is only in the part of the address after "#", which browsers never send.
import { FAMILY_COLOR, NOTE_COLOR, NO_COLOR } from "./app/panel/drawing.js";
import { AGE, REPO, followDark, isAdult, lang, rememberAdult } from "./common.js";
import { decodeMenu } from "./menu-code.js";
import { NOTES } from "./notes.js";

const L = lang(), page = document.getElementById("page"), A = AGE[L];
const T = {
  de: { title: "Was darf es sein?", tap: "Tippe an, worauf du Lust hast.", tell: "Zeig das deinem Gastgeber, oder nenne die Nummer.", back: "Zurück zur Karte", mix: "Mix", number: "Nummer", light: "leicht", medium: "mittel", strong: "stark", bad: "In diesem Link steckt keine gültige Karte.", badHint: "Bitte scanne den QR-Code noch einmal.", what: "Was ist Mixmaker?", privacy: "Die Karte steht nur im Link selbst. Was du antippst, bleibt auf deinem Handy." },
  en: { title: "What would you like?", tap: "Tap what you feel like.", tell: "Show this to your host, or say the number.", back: "Back to the menu", mix: "Mix", number: "Number", light: "light", medium: "medium", strong: "strong", bad: "This link holds no valid menu.", badHint: "Please scan the QR code again.", what: "What is Mixmaker?", privacy: "The menu is only in the link itself. What you tap stays on your phone." },
}[L];
document.documentElement.lang = L;

// everything is set as text, never as HTML
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) { if (k === "class") node.className = v; else if (k === "style") node.style.cssText = v; else if (k.startsWith("on")) node.addEventListener(k.slice(2), v); else node[k] = v; }
  node.append(...children.filter((x) => x !== null));
  return node;
}
const known = (m) => m.notes.filter((n) => Object.hasOwn(NOTES, n));
const flavour = (n) => NOTES[n][L === "de" ? 0 : 1];
const nameOf = (m) => m.name || known(m).slice(0, 2).map(flavour).join(" + ") || T.mix;
const color = (m) => { const n = known(m)[0]; return n ? NOTE_COLOR[n] || FAMILY_COLOR[NOTES[n][2]] || NO_COLOR : NO_COLOR; };
const small = () => el("p", { class: "small", style: "margin-top:26px" }, `${T.privacy} ${A.harm} `, el("a", { href: REPO }, T.what));

function list(menu) {
  document.title = `${menu.title || T.title} – Mixmaker`;
  page.className = "mix";
  page.replaceChildren(el("h1", {}, menu.title || T.title), el("p", {}, T.tap),
    el("ol", { class: "menulist" }, ...menu.mixes.map((m, i) => el("li", {}, el("button", { onclick: () => chosen(menu, i) },
      el("i", { style: `background:${color(m)}` }, String(i + 1)),
      el("span", {}, el("b", {}, nameOf(m)), m.name || known(m).length > 2 ? el("span", {}, known(m).map(flavour).join(", ")) : null, m.strength ? el("em", {}, T[m.strength]) : null))))), small());
  window.scrollTo(0, 0);
}
function chosen(menu, i) {
  const m = menu.mixes[i];
  page.className = "gate";
  page.replaceChildren(el("div", { class: "number", style: `background:${color(m)}`, ariaLabel: `${T.number} ${i + 1}` }, String(i + 1)), el("h1", {}, nameOf(m)), el("p", {}, known(m).map(flavour).join(", ")), el("h2", {}, T.tell),
    el("div", { class: "btns" }, el("button", { class: "btn", onclick: () => list(menu) }, T.back)), el("p", { class: "small", style: "margin-top:28px" }, A.harm));
  window.scrollTo(0, 0);
}
function show() {
  let menu;
  try { menu = decodeMenu(decodeURIComponent(location.hash.slice(1))); } catch {
    page.className = "gate";
    page.replaceChildren(el("h1", {}, "Mixmaker"), el("h2", {}, T.bad), el("p", {}, T.badHint), el("p", {}, el("a", { href: REPO }, T.what)));
    return;
  }
  list(menu);
}
function ask() {
  page.className = "gate";
  const stop = () => page.replaceChildren(el("h1", {}, "Mixmaker"), el("h2", {}, A.stopped), el("p", { class: "small" }, A.harm));
  page.replaceChildren(el("h1", {}, "Mixmaker"), el("h2", {}, A.question),
    el("div", { class: "btns" }, el("button", { class: "btn", onclick: () => { rememberAdult(); show(); } }, A.yes), el("button", { class: "btn sec", onclick: stop }, A.no)),
    el("p", { class: "small", style: "margin-top:28px" }, A.harm));
}

followDark();
const start = () => (isAdult() ? show() : ask());
addEventListener("hashchange", start);
start();
