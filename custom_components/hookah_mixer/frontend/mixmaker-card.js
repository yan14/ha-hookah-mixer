/*
 * Mixmaker card: the mix of the day, the last mix, the timer of a session or the menu for guests on any dashboard.
 *
 *   type: custom:mixmaker-card
 *   show: day        # or "last", "timer" or "menu"
 *
 * It reads the sensors of Mixmaker; only the buttons of a running session do something. The colours are the ones of the Mixmaker page
 * (a test compares them).
 */
const COLORS = {
  "#F3D32B": "lemon bergamot yuzu",
  "#A9D336": "lime",
  "#F58A1F": "orange",
  "#F2705E": "grapefruit",
  "#F79A2E": "mandarin",
  "#E4532D": "blood_orange",
  "#E8384F": "strawberry",
  "#D92F6A": "raspberry",
  "#4C62C9": "blueberry",
  "#6A3B86": "blackberry",
  "#C42A45": "cranberry",
  "#8E2450": "currant",
  "#CB3A80": "forest_berry cowberry mulberry",
  "#5A3A8C": "acai",
  "#C22F4E": "pomegranate",
  "#B4C95A": "gooseberry",
  "#F68B6C": "peach apricot nectarine",
  "#B81E3E": "cherry",
  "#7D3F78": "plum",
  "#7A4068": "fig",
  "#F7A325": "mango papaya guava fruit_mix star_fruit mangosteen rambutan jackfruit physalis",
  "#F5C52E": "pineapple",
  "#9B4FA8": "passion_fruit",
  "#F0D65A": "banana",
  "#D9CDB8": "coconut",
  "#F3A3B5": "lychee",
  "#8BB82F": "kiwi",
  "#E2479B": "dragon_fruit",
  "#5FB46A": "cactus",
  "#84BF45": "apple double_apple green_apple quince rhubarb",
  "#B9C94A": "pear",
  "#F0566B": "watermelon",
  "#8FCB6B": "melon",
  "#6DBB7A": "cucumber",
  "#7450D0": "grape",
  "#B4CF5E": "white_grape",
  "#35C4A3": "mint spearmint peppermint eucalyptus",
  "#5BC6D6": "menthol",
  "#6FC8E8": "ice cooling",
  "#E5C68B": "vanilla cream custard milk yogurt ice_cream",
  "#D08A3A": "caramel",
  "#E9AE2E": "honey",
  "#D9A05B": "cookie cake waffle muffin pie cinnamon_roll donut dough cereal tiramisu popcorn",
  "#A66E42": "hazelnut",
  "#C79A6B": "almond",
  "#A3BC62": "pistachio",
  "#6E4026": "chocolate",
  "#8A5A3C": "peanut walnut nougat nut",
  "#6B4430": "coffee espresso cappuccino latte mocha",
  "#E9799F": "rose",
  "#E58AC4": "jasmine hibiscus orange_blossom elderflower",
  "#A58ADB": "lavender",
  "#8B62D6": "violet",
  "#6FA05A": "basil tea green_tea rosemary sage thyme fennel cilantro pine woodruff juniper herbs lemongrass hemp",
  "#B5622D": "cinnamon",
  "#C4562E": "cardamom anise ginger clove chai pepper spice tobacco cumin sandalwood saffron wood",
  "#94533A": "cola",
  "#C6D92E": "energy",
  "#F2DC5A": "lemonade",
  "#D98B3A": "ice_tea",
  "#4E9BD8": "cocktail prosecco champagne aperol gin alcohol",
  "#A8642A": "rum",
  "#8C2344": "wine",
  "#F06FB5": "bubblegum cotton_candy gummy_bear marshmallow candy lollipop",
  "#4A3A4E": "liquorice",
};
const COOLING = "mint spearmint peppermint menthol ice eucalyptus cooling".split(" ");
const NO_COLOR = "#9A8FA8";
const COLOR_OF = Object.fromEntries(Object.entries(COLORS).flatMap(([color, notes]) => notes.split(" ").map((n) => [n, color])));
const PANEL = "/hookah-mixer";

const TEXT = {
  de: { day: "Mix des Tages", last: "Letzter Mix", open: "In Mixmaker öffnen", none: "Noch kein Mix. Lege Tabake in dein Regal.", noneLast: "Noch nichts gemixt.", missing: "Mixmaker ist nicht eingerichtet, oder der Sensor ist abgeschaltet.", score: "Bewertung {n} von 10", show: "Anzeigen", entity: "Anderer Sensor (nur wenn nötig)", desc: "Der Mix des Tages, der letzte Mix oder der Timer deiner Sitzung",
    menu: "Karte für Gäste", noMenu: "Noch keine Karte. Gib sie in Mixmaker unter „Karte für Gäste“ für andere Benutzer frei.", light: "leicht", medium: "mittel", strong: "stark", mix: "Mix", harm: "Nur für Erwachsene. Rauchen schadet deiner Gesundheit.",
    timer: "Timer der Sitzung", idle: "Gerade läuft keine Sitzung.", start: "Sitzung starten", next: "Um {t} Uhr", paused: "Pausiert", waiting: "Wartet auf dich", smoking: "Alles erledigt, genieß deine Shisha", temp: "{t} Grad", pause: "Pause", resume: "Weiter", more: "5 Min. mehr", done: "Erledigt", round: "Nächste Runde", end: "Beenden", sure: "Wirklich beenden?" },
  en: { day: "Mix of the day", last: "Last mix", open: "Open in Mixmaker", none: "No mix yet. Put tobaccos on your shelf.", noneLast: "Nothing mixed yet.", missing: "Mixmaker is not set up, or the sensor is disabled.", score: "Match {n} out of 10", show: "Show", entity: "Another sensor (only if needed)", desc: "The mix of the day, the last mix or the timer of your session",
    menu: "Menu for guests", noMenu: "No menu yet. Release it for other users in Mixmaker under “Menu for guests”.", light: "light", medium: "medium", strong: "strong", mix: "Mix", harm: "For adults only. Smoking harms your health.",
    timer: "Session timer", idle: "No session is running.", start: "Start session", next: "At {t}", paused: "Paused", waiting: "Waiting for you", smoking: "All done, enjoy your hookah", temp: "{t} degrees", pause: "Pause", resume: "Go on", more: "5 min more", done: "Done", round: "Next round", end: "End", sure: "Really end it?" },
};
const textFor = (hass) => TEXT[(hass?.locale?.language || hass?.language || "en").startsWith("de") ? "de" : "en"];
const KEYS = { day: "mix_of_the_day", last: "last_mix", timer: "session_step", menu: "guest_menu" };

function mixmakerSensor(hass, show, key = KEYS[show]) {
  const found = Object.values(hass?.entities || {}).find((e) => e.platform === "hookah_mixer" && e.translation_key === key);
  return found?.entity_id || "";
}

const CARD_CSS = `
ha-card { position:relative; overflow:hidden; padding:18px; height:100%; box-sizing:border-box; display:flex; flex-direction:column; }
.smoke { position:absolute; inset:-30px; filter:blur(32px); opacity:.34; pointer-events:none; }
.in { position:relative; display:flex; flex-direction:column; flex:1; }
.top { display:flex; align-items:center; gap:16px; } .top div { min-width:0; }
.kind { font-size:14px; color:var(--secondary-text-color); }
h2 { margin:2px 0 0; font-size:20px; line-height:1.25; font-weight:600; overflow-wrap:anywhere; }
svg { flex:none; }
ul { list-style:none; margin:14px 0 0; padding:0; } li { display:flex; align-items:center; gap:10px; padding:6px 0; font-size:15px; }
li i { flex:none; width:16px; height:16px; border-radius:50%; } li span { flex:1; min-width:0; overflow-wrap:anywhere; } li b { white-space:nowrap; font-weight:600; } li em { font-style:normal; font-weight:400; color:var(--secondary-text-color); margin-left:6px; }
button { margin-top:auto; min-height:44px; border:0; border-radius:999px; padding:8px 20px; font:inherit; font-size:15px; font-weight:600; cursor:pointer; background:var(--primary-color); color:var(--text-primary-color, #fff); }
.run { padding:0 0 14px; margin:0 0 14px; border-bottom:1px solid var(--divider-color); } .run.alone { padding:0; margin:0; border:0; } .run strong { display:block; font-size:44px; line-height:1.1; font-weight:300; font-variant-numeric:tabular-nums; } .run .say { margin:4px 0 2px; font-size:16px; font-weight:600; color:var(--primary-text-color); } .btns { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; } .btns button { margin:0; background:var(--secondary-background-color); color:var(--primary-text-color); } .btns button.main { background:var(--primary-color); color:var(--text-primary-color, #fff); }
li i.no { width:34px; height:34px; display:grid; place-items:center; font-style:normal; font-weight:600; color:#1A1026; } li span b { display:block; white-space:normal; } li small { color:var(--secondary-text-color); font-size:14px; }
.gap { flex:1; min-height:12px; } button:focus-visible { outline:3px solid var(--primary-text-color); outline-offset:2px; } p { margin:8px 0 14px; color:var(--secondary-text-color); }
`;

class MixmakerCard extends HTMLElement {
  setConfig(config) {
    const show = config?.show ?? "day";
    if (!KEYS[show]) throw new Error('show must be "day", "last", "timer" or "menu"');
    this._config = { ...config, show };
    this._state = undefined;
    this._draw();
  }
  set hass(hass) { this._hass = hass; this._draw(); }

  connectedCallback() { this._draw(); }
  disconnectedCallback() { clearInterval(this._tick); this._tick = null; }

  getCardSize() { return 4; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getStubConfig() { return { show: "day" }; }
  static getConfigForm() {
    const t = textFor(document.querySelector("home-assistant")?.hass);
    return {
      schema: [
        { name: "show", required: true, selector: { select: { mode: "dropdown", options: [{ value: "day", label: t.day }, { value: "last", label: t.last }, { value: "timer", label: t.timer }, { value: "menu", label: t.menu }] } } },
        { name: "entity", selector: { entity: { filter: [{ integration: "hookah_mixer", domain: "sensor" }] } } },
      ],
      computeLabel: (field) => t[field.name],
    };
  }

  _draw() {
    const hass = this._hass, c = this._config;
    if (!hass || !c) return;
    const id = c.entity || mixmakerSensor(hass, c.show), state = hass.states[id], mark = `${id} ${textFor(hass) === TEXT.de} ${!!hass.user?.is_admin}`;
    const step = hass.states[mixmakerSensor(hass, "timer")], due = hass.states[mixmakerSensor(hass, "", "session_end")], run = step && !["idle", "unknown", "unavailable"].includes(step.state);
    if (this._step === step && this._due === due && this._state === state && this._mark === mark && this.shadowRoot) return; // nothing new
    this._state = state; this._mark = mark; this._step = step; this._due = due;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const t = textFor(hass), root = this.shadowRoot, list = Array.isArray(state?.attributes.tobaccos) ? state.attributes.tobaccos : [];
    const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids.filter((k) => k != null)); return n; };
    const card = el("ha-card"), inner = el("div", { className: "in" });
    const lang = hass.locale?.language || "en", num = (v) => Number(v).toLocaleString(lang, { maximumFractionDigits: 1 });
    card.append(inner);
    root.replaceChildren(el("style", { textContent: CARD_CSS }), card);
    clearInterval(this._tick); this._tick = null;
    if (c.show === "menu") { // the same for everybody: only what the host released, and nothing to press
      const mixes = Array.isArray(state?.attributes.mixes) ? state.attributes.mixes : [];
      if (!mixes.length) { inner.append(el("div", { className: "kind", textContent: t.menu }), el("p", { textContent: !state || state.state === "unavailable" ? t.missing : t.noMenu })); return; }
      inner.append(el("h2", { textContent: state.attributes.title || t.menu }), el("ul", {}, ...mixes.map((m, i) => {
        const no = el("i", { className: "no", textContent: String(i + 1) }), say = m.flavours || [];
        no.style.background = COLOR_OF[(m.notes || [])[0]] || NO_COLOR;
        return el("li", {}, no, el("span", {}, el("b", { textContent: m.name || say.slice(0, 2).join(" + ") || t.mix }), el("small", { textContent: [m.name || say.length > 2 ? say.join(", ") : "", t[m.strength] || ""].filter(Boolean).join(" · ") })));
      })), el("div", { className: "gap" }), el("div", { className: "kind", textContent: t.harm }));
      return;
    }
    if (run) inner.append(this._running(el, t, step, due, c.show === "timer"));
    if (c.show === "timer") {
      if (!run) inner.append(el("div", { className: "kind", textContent: t.timer }), el("p", { textContent: step && step.state === "idle" ? t.idle : t.missing }));
      if (!run && step && hass.user?.is_admin) inner.append(el("button", { type: "button", textContent: t.start, onclick: () => this._go(`${PANEL}?page=timer`) }));
      return;
    }
    if (!state || !list.length) {
      inner.append(el("div", { className: "kind", textContent: t[c.show] }), el("p", { textContent: !state || state.state === "unavailable" ? t.missing : c.show === "day" ? t.none : t.noneLast }));
      return;
    }
    const colors = list.map((x) => { const notes = x.notes || [], n = notes.find((k) => !COOLING.includes(k)) || notes[0]; return COLOR_OF[n] || NO_COLOR; });
    const shares = list.map((x) => (Number.isFinite(x.share) ? x.share : 100 / list.length));
    const smoke = el("div", { className: "smoke" }), spots = [[14, 12], [90, 8], [72, 60], [20, 80], [96, 86], [50, 30]];
    smoke.style.background = colors.map((x, i) => `radial-gradient(circle at ${spots[i % 6][0]}% ${spots[i % 6][1]}%, ${x} 0, transparent ${Math.round(18 + shares[i] * 0.4)}%)`).join(",");
    card.prepend(smoke);
    // a mix without a name has its tobaccos as the state; they are in the list below anyway
    const named = state.state !== list.map((x) => x.name).join(" + ") && !state.state.endsWith("…"), score = state.attributes.score;
    const head = named ? [el("div", { className: "kind", textContent: t[c.show] }), el("h2", { textContent: state.state })]
      : [el("h2", { textContent: t[c.show] }), Number.isFinite(score) ? el("div", { className: "kind", textContent: t.score.replace("{n}", num(score)) }) : null];
    inner.append(el("div", { className: "top" }, this._bowl(colors, shares), el("div", {}, ...head)),
      el("ul", {}, ...list.map((x, i) => {
        const dot = el("i"); dot.style.background = colors[i];
        return el("li", {}, dot, el("span", { textContent: x.name }), el("b", {}, x.grams == null ? "" : `${num(x.grams)} g`, x.share == null ? null : el("em", { textContent: `${num(x.share)} %` })));
      })), el("div", { className: "gap" }));
    // the page of Mixmaker is for administrators only
    if (hass.user?.is_admin) inner.append(el("button", { type: "button", textContent: t.open, onclick: () => this._open(list) }));
  }

  // the running session: what comes next, the time left and, for administrators, the buttons
  _running(el, t, step, due, alone) {
    const hass = this._hass, a = step.attributes, lang = hass.locale?.language || "en", end = due ? Date.parse(due.state) : NaN;
    const clock = (sec) => { const s = Math.max(0, Math.round(sec)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
    const left = el("strong"), show = () => { left.textContent = clock((end - Date.now()) / 1000); };
    if (a.state === "running" && Number.isFinite(end)) { show(); this._tick = setInterval(show, 1000); } else if (a.state === "paused") left.textContent = clock(a.seconds_left);
    const what = a.state === "running" && Number.isFinite(end) ? t.next.replace("{t}", new Date(end).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" })) : a.state === "smoking" ? "" : t[a.state] || "";
    const info = [what, a.temperature ? t.temp.replace("{t}", a.temperature) : ""].filter(Boolean).join(" · ");
    const press = (label, action, data, main) => el("button", { type: "button", className: main ? "main" : "", textContent: label, onclick: () => hass.callService("hookah_mixer", action, data || {}) });
    const stop = el("button", { type: "button", textContent: t.end });
    stop.onclick = () => { if (stop.textContent === t.sure) hass.callService("hookah_mixer", "end_session", {}); else { stop.textContent = t.sure; setTimeout(() => { stop.textContent = t.end; }, 4000); } };
    const buttons = !hass.user?.is_admin ? [] : [
      ...(a.state === "running" ? [press(t.pause, "pause_session"), press(t.more, "extend_step", { minutes: 5 })] : []),
      ...(a.state === "paused" ? [press(t.resume, "resume_session", {}, true)] : []),
      ...(a.state === "waiting" ? [press(step.state === "over" ? t.round : t.done, "confirm_step", {}, true), press(t.more, "extend_step", { minutes: 5 })] : []), stop];
    return el("div", { className: `run${alone ? " alone" : ""}` }, el("div", { className: "kind", textContent: t.timer }), left.textContent ? left : null,
      el("div", { className: "say", textContent: a.text || t.smoking }), info ? el("div", { className: "kind", textContent: info }) : null, buttons.length ? el("div", { className: "btns" }, ...buttons) : null);
  }

  _bowl(colors, shares) {
    const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), r = 22, u = 2 * Math.PI * r, sum = shares.reduce((a, b) => a + b, 0) || 1;
    for (const [k, v] of Object.entries({ width: 62, height: 62, viewBox: "0 0 62 62", "aria-hidden": "true" })) svg.setAttribute(k, v);
    let at = 0;
    shares.forEach((x, i) => {
      const part = x / sum, ring = document.createElementNS(NS, "circle");
      for (const [k, v] of Object.entries({ cx: 31, cy: 31, r, fill: "none", stroke: colors[i], "stroke-width": 15, "stroke-dasharray": `${Math.max(0, part * u - 1.5)} ${u}`, "stroke-dashoffset": -at * u, transform: "rotate(-90 31 31)" })) ring.setAttribute(k, v);
      at += part;
      svg.append(ring);
    });
    return svg;
  }

  _open(list) {
    const ids = list.map((x) => x.id), shares = list.map((x) => x.share);
    const query = ids.every((x) => /^[a-z0-9-]+$/.test(x)) ? `?mix=${ids.join(",")}${shares.every(Number.isFinite) ? `&shares=${shares.join(",")}` : ""}` : "";
    this._go(PANEL + query);
  }
  _go(url) {
    history.pushState(null, "", url);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }
}

// Home Assistant replaces the element registry while it starts: what was defined before that gets lost.
// So wait until its own app element is there, and define the card only then.
function define(tries = 0) {
  if (customElements.get("mixmaker-card")) return;
  if (customElements.get("home-assistant") || tries > 600) customElements.define("mixmaker-card", MixmakerCard);
  else setTimeout(() => define(tries + 1), 50);
}
define();
if (!(window.customCards || []).some((x) => x.type === "mixmaker-card")) {
  const t = TEXT[(navigator.language || "en").startsWith("de") ? "de" : "en"];
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "mixmaker-card", name: "Mixmaker", description: t.desc, preview: true, documentationURL: "https://github.com/yan14/ha-hookah-mixer" });
}
