// A short tour through the demo: six steps, each one points at the real button of the dashboard. Only in the demo.
const T = {
  de: {
    name: "Rundgang", step: "Schritt {n} von {x}", next: "Weiter", back: "Zurück", end: "Beenden", done: "Fertig", find: "Zeig mir den Knopf", way: "Dafür zuerst auf den markierten Knopf tippen.",
    steps: [
      ["Einen Mix machen", "Tippe auf den markierten Knopf. Mixmaker sucht Tabake aus dem Regal, die zusammenpassen.", "Das ist dein Mix. Die Zahl oben sagt, wie gut er zusammenpasst."],
      ["Anteile ändern", "Zieh am markierten Regler.", "Die anderen Anteile gleichen sich an, und die Gramm werden neu gerechnet."],
      ["Einen Tabak festhalten", "Tippe auf „{lockOff}“.", "Dieser Tabak bleibt drin, wenn du „{again}“ wählst. Die anderen dürfen sich ändern."],
      ["Den Mix behalten", "Tippe auf „{mxKeep}“.", "Er steht jetzt unter „{tabMixes}“, dort kannst du ihn auch ins Tagebuch schreiben."],
      ["Das Regal", "Tippe unten auf „{tabShelf}“.", "Der Ring zeigt, wie viel von jedem Tabak noch da ist. Ein Tipp auf eine Karte zeigt mehr."],
      ["Der Timer", "Er steht unter „{tabMore}“ und „{moreTimer}“. Starte dort eine Sitzung.", "Er meldet, wann du nach der Kohle schauen solltest. Das war der Rundgang. Probier jetzt aus, was du magst."],
    ],
  },
  en: {
    name: "Tour", step: "Step {n} of {x}", next: "Next", back: "Back", end: "End", done: "Finish", find: "Show me the button", way: "Tap the marked button first.",
    steps: [
      ["Make a mix", "Tap the marked button. Mixmaker picks tobaccos from the shelf that go together.", "This is your mix. The number at the top says how well it goes together."],
      ["Change the shares", "Move the marked slider.", "The other shares follow, and the grams are worked out again."],
      ["Hold on to a tobacco", "Tap “{lockOff}”.", "This tobacco stays when you choose “{again}”. The others may change."],
      ["Keep the mix", "Tap “{mxKeep}”.", "It is under “{tabMixes}” now, where you can also write it into the diary."],
      ["The shelf", "Tap “{tabShelf}” at the bottom.", "The ring shows how much of each tobacco is left. Tap a card to see more."],
      ["The timer", "It is under “{tabMore}” and “{moreTimer}”. Start a session there.", "It tells you when to look after the coal. That was the tour. Now try whatever you like."],
    ],
  },
};
const MATCH = "[data-a=match]", MIX = "[data-a=tab][data-v=mix]";
const mixed = (s) => s.tab === "mix" && !!s.mix && !!s.grams && s.selected.length > 1;
// on: what counts as doing it; done: how the dashboard looks then; way: where to tap when the button is not there yet;
// see: what the text speaks about afterwards
const STEPS = [
  { at: MATCH, on: "click", done: (s, did, old) => mixed(s) && (did || s.selected.join() !== old), way: [MIX], see: ".bigscore, .hub" },
  { at: "[data-a=slide]", on: "change", done: (s, did) => did, way: [MATCH, MIX], mix: true },
  { at: "[data-a=lock]:not(.on)", on: "click", done: (s, did) => did, way: ["[data-a=ingOpen][aria-expanded=false]:not([data-held])", MATCH, MIX], mix: true },
  { at: ".mainsteps [data-a=keepMix]", on: "click", done: (s, did, old, root) => mixed(s) && !!root.querySelector(".mainsteps .kept"), way: [MATCH, MIX], mix: true },
  { at: "[data-a=tab][data-v=shelf]", on: "click", done: (s) => s.tab === "shelf", way: [], see: "[data-a=card]" },
  { at: "[data-a=tmStart]", on: "click", done: (s, did, old, r, panel) => s.tab === "timer" && !!panel._session(), way: ["[data-a=moreItem][data-v=timer]", "[data-a=more]"], quiet: true },
];

export function startTour(panel, lang, ended) {
  const t = T[lang], root = panel.shadowRoot, still = matchMedia("(prefers-reduced-motion: reduce)");
  const make = (tag, cls, parent) => { const el = document.createElement(tag); if (cls) el.className = cls; parent?.append(el); return el; };
  const button = (label, cls, act, parent) => { const b = make("button", cls, parent); b.type = "button"; b.textContent = label; b.addEventListener("click", act); return b; };
  const words = (text) => text.replace(/\{(\w+)\}/g, (all, key) => panel._t[key] || all);
  const ring = make("div", "tourmark", document.body), box = make("section", "tour", document.body);
  ring.setAttribute("aria-hidden", "true");
  box.setAttribute("aria-label", t.name);
  const head = make("div", "tourhead", box), count = make("span", "", head);
  button(t.end, "plain", () => stop(), head);
  const title = make("h2", "", box);
  title.tabIndex = -1;
  const say = make("p", "", box);
  say.setAttribute("role", "status");
  const row = make("div", "btns", box);
  const back = button(t.back, "btn sec", () => go(n - 1), row), next = button("", "btn", () => (n + 1 < STEPS.length ? go(n + 1) : stop()), row);
  const find = button(t.find, "plain", () => { const el = target(); if (el) { show(el); el.focus({ preventScroll: true }); } }, row);
  let n = 0, did = false, ready = false, old = "", seen = "", frame = 0, covered = 0, lost = 0, until = 0, over = false;

  const visible = (selector) => [...root.querySelectorAll(selector)].find((el) => !el.disabled && el.getClientRects().length);
  function target() {
    if (ready) return null;
    for (const selector of [STEPS[n].at, ...STEPS[n].way]) { const el = visible(selector); if (el) return el; }
    return null;
  }
  // into the free part of the window, between its top and this box
  function show(el) {
    if (el.closest(".nav")) return;
    const at = el.getBoundingClientRect(), top = box.getBoundingClientRect().top;
    const free = matchMedia("(max-width:900px)").matches && top > 200 ? top : window.innerHeight;
    window.scrollBy({ top: at.top + at.height / 2 - free / 2, behavior: still.matches ? "auto" : "smooth" });
  }
  function write() {
    const [, todo, after] = t.steps[n], el = target(), way = !!el && !STEPS[n].quiet && !el.matches(STEPS[n].at);
    const text = ready ? words(after) : way ? t.way : words(todo);
    if (say.textContent !== text) say.textContent = text;
    next.textContent = n + 1 < STEPS.length ? t.next : t.done;
    next.classList.toggle("sec", !ready);
    find.hidden = !el;
  }
  function look() {
    if (over) return;
    const s = panel._s, was = ready;
    ready ||= !!STEPS[n].done(s, did, old, root, panel);
    const el = target(), mark = el ? `${n} ${el.dataset.a} ${el.dataset.v || ""}` : "";
    if (el) {
      const at = el.getBoundingClientRect(), pad = 5;
      Object.assign(ring.style, { left: `${at.left - pad}px`, top: `${at.top - pad}px`, width: `${at.width + 2 * pad}px`, height: `${at.height + 2 * pad}px` });
    }
    ring.hidden = !el;
    // on a short page the box can lie on the button and nothing can be scrolled: then it moves to the other end
    const mine = box.getBoundingClientRect(), at = el?.getBoundingClientRect();
    covered = at && at.top < mine.bottom && at.bottom > mine.top && at.left < mine.right && at.right > mine.left ? covered + 1 : 0;
    if (covered > 25) { box.classList.toggle("up"); covered = 0; }
    // the dashboard scrolls by itself when its page changes: look again for a moment, later the visitor decides
    lost = at && !el.closest(".nav") && (at.top < 64 || at.bottom > window.innerHeight - 64) ? lost + 1 : 0;
    if (lost > 25 && Date.now() < until) { show(el); lost = 0; }
    if (ready !== was || mark !== seen) {
      until = Date.now() + 4000;
      write();
      const see = ready && STEPS[n].see && visible(STEPS[n].see);
      if (el || see) show(el || see);
      seen = mark;
    }
    frame = window.requestAnimationFrame(look);
  }
  function go(to) {
    box.classList.remove("up");
    n = to; did = false; ready = false; seen = " ";
    old = panel._s.selected.join();
    count.textContent = t.step.replace("{n}", n + 1).replace("{x}", STEPS.length);
    title.textContent = t.steps[n][0];
    back.hidden = n === 0;
    // whoever only taps "Next" gets the mix that the next steps need
    if (STEPS[n].mix && !mixed(panel._s)) { visible(MIX)?.click(); if (!mixed(panel._s)) visible(MATCH)?.click(); }
    write();
    title.focus({ preventScroll: true });
  }
  const acted = (e) => { if (e.type === STEPS[n].on && e.target.closest?.(STEPS[n].at)) did = true; };
  const key = (e) => { if (e.key === "Escape") stop(); };
  function stop() {
    if (over) return;
    over = true;
    window.cancelAnimationFrame(frame);
    for (const kind of ["click", "change"]) root.removeEventListener(kind, acted, true);
    ring.remove(); box.remove();
    ended();
  }
  for (const kind of ["click", "change"]) root.addEventListener(kind, acted, true);
  box.addEventListener("keydown", key);
  go(0);
  look();
  return stop;
}
