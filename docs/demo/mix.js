// Shows a mix from a QR code. The mix is only in the part of the address after "#", which browsers never send.
import { AGE, REPO, followDark, isAdult, lang, rememberAdult } from "./common.js";
import { decodeMix } from "./mix-code.js";

const L = lang(), page = document.getElementById("page");
const T = {
  de: { shared: "Jemand hat einen Shisha-Mix mit dir geteilt.", mix: "Shisha-Mix", total: "Gesamt", copy: "Code kopieren", copied: "Kopiert", copyHint: "Hast du Mixmaker? Füge den Code unter Meine Mixe ein, dann kannst du den Mix speichern.", demo: "Mixmaker ausprobieren", what: "Was ist Mixmaker?", bad: "In diesem Link steckt kein gültiger Mix.", badHint: "Bitte scanne den QR-Code noch einmal.", privacy: "Der Mix steht nur im Link selbst. Er wurde an keinen Server geschickt." },
  en: { shared: "Somebody shared a hookah mix with you.", mix: "Hookah mix", total: "Total", copy: "Copy code", copied: "Copied", copyHint: "Do you have Mixmaker? Paste the code under My mixes to save the mix.", demo: "Try Mixmaker", what: "What is Mixmaker?", bad: "This link holds no valid mix.", badHint: "Please scan the QR code again.", privacy: "The mix is only in the link itself. It was not sent to any server." },
}[L];
const A = AGE[L], COLORS = ["#F7A325", "#35C4A3", "#CB3A80", "#F3D32B", "#7450D0", "#F68B6C"];
const fmt = (v) => v.toLocaleString(L === "de" ? "de-DE" : "en", { maximumFractionDigits: 1 });
document.documentElement.lang = L;

// everything is set as text, never as HTML
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) { if (k === "class") node.className = v; else if (k === "style") node.style.cssText = v; else if (k.startsWith("on")) node.addEventListener(k.slice(2), v); else node[k] = v; }
  node.append(...children.filter((x) => x !== null));
  return node;
}

function ring(items) {
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), r = 76, u = 2 * Math.PI * r;
  for (const [k, v] of Object.entries({ width: 210, height: 210, viewBox: "0 0 210 210", "aria-hidden": "true" })) svg.setAttribute(k, v);
  const sum = items.reduce((a, x) => a + (x.share ?? 1), 0) || 1;
  let at = 0;
  items.forEach((x, i) => {
    const part = (x.share ?? 1) / sum, c = document.createElementNS(NS, "circle");
    for (const [k, v] of Object.entries({ cx: 105, cy: 105, r, fill: "none", stroke: COLORS[i], "stroke-width": 50, "stroke-dasharray": `${Math.max(0, part * u - (items.length > 1 ? 3 : 0))} ${u}`, "stroke-dashoffset": -at * u, transform: "rotate(-90 105 105)" })) c.setAttribute(k, v);
    at += part;
    svg.append(c);
  });
  return svg;
}

async function copy(button, code) {
  try { await navigator.clipboard.writeText(code); } catch {
    const box = el("textarea", { value: code, style: "position:fixed;opacity:0" });
    document.body.append(box); box.select(); document.execCommand("copy"); box.remove();
  }
  button.textContent = T.copied;
}

function show() {
  let mix;
  try { mix = decodeMix(decodeURIComponent(location.hash.slice(1))); } catch {
    page.className = "gate";
    page.replaceChildren(el("h1", {}, "Mixmaker"), el("h2", {}, T.bad), el("p", {}, T.badHint), el("p", {}, el("a", { href: REPO }, T.what)));
    return;
  }
  document.title = `${mix.name || T.mix} – Mixmaker`;
  const lines = mix.items.map((x, i) => {
    const grams = x.share !== null && mix.total_g ? `${fmt((mix.total_g * x.share) / 100)} g` : "";
    return el("div", { class: "line" }, el("i", { style: `background:${COLORS[i]}` }), el("b", {}, `${x.brand} ${x.name}`.trim()),
      el("span", {}, grams, x.share === null ? "" : el("em", {}, `${grams ? "  " : ""}${fmt(x.share)} %`)));
  });
  page.className = "mix";
  page.replaceChildren(el("h1", {}, mix.name || T.mix), el("p", {}, T.shared), ring(mix.items),
    el("div", { class: "card" }, ...lines, mix.total_g ? el("div", { class: "line" }, el("b", {}, T.total), el("span", {}, `${fmt(mix.total_g)} g`)) : null),
    mix.note ? el("p", {}, `“${mix.note}”`) : "",
    el("p", {}, T.copyHint),
    el("div", { class: "btns" }, el("button", { class: "btn", onclick: (e) => copy(e.currentTarget, mix.code) }, T.copy), el("a", { class: "btn sec", href: `./?lang=${L}` }, T.demo)),
    el("p", { class: "small", style: "margin-top:26px" }, `${T.privacy} ${A.harm} `, el("a", { href: REPO }, T.what)));
}

function ask() {
  page.className = "gate";
  const stop = () => page.replaceChildren(el("h1", {}, "Mixmaker"), el("h2", {}, A.stopped), el("p", { class: "small" }, A.harm));
  page.replaceChildren(el("h1", {}, "Mixmaker"), el("p", {}, T.shared), el("h2", {}, A.question),
    el("div", { class: "btns" }, el("button", { class: "btn", onclick: () => { rememberAdult(); show(); } }, A.yes), el("button", { class: "btn sec", onclick: stop }, A.no)),
    el("p", { class: "small", style: "margin-top:28px" }, A.harm));
}

followDark();
const start = () => (isAdult() ? show() : ask());
addEventListener("hashchange", start);
start();
