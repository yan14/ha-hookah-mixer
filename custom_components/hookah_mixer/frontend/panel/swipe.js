// Swiping through the shelf: right is gladly, left is not today. Buttons and arrow keys do the same.
import { esc } from "./common.js";

const FAR = 90, FAST = 0.5, MOST = 6; // pixels, pixels per millisecond, tobaccos in a mix

export const SwipePart = (Base) => class extends Base {
  _sw() { return (this._s.sw ||= { hits: [], cards: null, log: [], mix: null, fit: 0, shelf: 0, busy: false }); }
  _swPassed() { return (this._s.today.passed ||= []); }

  async _swLoad() {
    const w = this._sw(), day = new Date().toDateString();
    if (w.day && w.day !== day) this._s.today.passed = []; // the page stayed open over midnight
    w.day = day;
    w.hits = w.hits.filter((id) => this._by[id]);
    const n = (w.asked = (w.asked || 0) + 1);
    w.busy = true;
    try {
      const r = await this._ws("swipe", { hits: w.hits, passed: this._swPassed(), ...this._wishes() });
      if (w.asked !== n) return;
      w.cards = r.cards.filter((c) => this._by[c.id]); w.mix = r.mix; w.fit = r.passed_fit; w.shelf = r.shelf;
    } catch (err) { if (w.asked === n) this._failed(err); }
    if (w.asked !== n) return;
    w.busy = false;
    this._render();
    this._swSay();
  }
  _swOpen() {
    this._s.tab = "swipe";
    this._render();
    window.scrollTo(0, 0);
    this._swLoad();
  }
  // a screen reader hears the next card, whatever has the focus
  _swSay() {
    clearTimeout(this._swSaid);
    this._swSaid = setTimeout(() => {
      const el = this.shadowRoot.getElementById("swlive"), w = this._sw(), c = w.cards?.[0];
      if (el) el.textContent = c ? `${this._swLabel(c)}. ${this._swLeft(w)}` : this._swEnd(w);
    }, 80);
  }
  _swLabel(c) {
    const x = this._by[c.id];
    return [`${x.name}, ${x.brand}`, x.notes.map((n) => this._noteName(n)).join(", "), c.score == null ? "" : this._t.swFits.replace("{n}", this._num(c.score))].filter(Boolean).join(". ");
  }
  _swLeft(w) { const n = w.cards.length; return n === 1 ? this._t.swLast : this._t.swMore.replace("{n}", n); }

  // ---- one card is decided ----
  async _swipe(yes, away = false) {
    const w = this._sw(), c = w.cards?.[0];
    if (!c || w.busy || this._swFly) return;
    const el = this.shadowRoot.getElementById("swcard");
    if (el && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      this._swFly = true;
      el.classList.add("fly");
      el.style.setProperty("--dx", `${(yes ? 1 : -1) * (away ? 460 : 360)}px`);
      el.style.setProperty("--tilt", `${yes ? 14 : -14}deg`);
      el.classList.add(yes ? "yes" : "no");
      await new Promise((r) => { setTimeout(r, 190); });
      this._swFly = false;
    }
    w.log.push({ id: c.id, yes, score: c.score, reasons: c.reasons });
    w.cards = w.cards.slice(1);
    if (yes) { w.hits.push(c.id); await this._swLoad(); return; }
    this._swPassed().push(c.id);
    if (c.score != null) w.fit += 1;
    this._saveToday();
    this._render();
    this._swSay();
  }
  async _swUndo() {
    const w = this._sw(), last = w.log.pop();
    if (!last || w.busy) return;
    const back = { id: last.id, score: last.score, reasons: last.reasons };
    if (last.yes) { w.hits = w.hits.filter((id) => id !== last.id); await this._swLoad(); }
    else { this._s.today.passed = this._swPassed().filter((id) => id !== last.id); w.fit = Math.max(0, w.fit - (last.score != null ? 1 : 0)); this._saveToday(); }
    // the very card is on top again
    w.cards = [back, ...(w.cards || []).filter((c) => c.id !== last.id)];
    this._render();
    this._swSay();
  }

  _swAction(a, el) {
    const s = this._s, w = this._sw(), id = el.dataset.id;
    if (a === "swOpen") this._swOpen();
    else if (a === "swYes" || a === "swNo") this._swipe(a === "swYes");
    else if (a === "swUndo") this._swUndo();
    else if (a === "swDrop") { w.hits = w.hits.filter((x) => x !== id); w.log = w.log.filter((x) => x.id !== id); this._swLoad(); }
    else if (a === "swAgain") { s.today.passed = []; this._saveToday(); w.log = w.log.filter((x) => x.yes); this._swLoad(); }
    else if (a === "swReset") { w.hits = []; w.log = []; this._swLoad(); }
    else if (a === "swTake" && w.mix) this._takeMix(w.hits, w.mix.shares);
  }
  _swKey(e) {
    if (this._s.tab !== "swipe" || e.altKey || e.ctrlKey || e.metaKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return false;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") this._swipe(e.key === "ArrowRight");
    else if (e.key === "Backspace") this._swUndo();
    else return false;
    e.preventDefault();
    return true;
  }

  // ---- the finger ----
  _swDown(e) {
    const el = e.target.closest?.("#swcard");
    if (!el || e.button || this._swFly || this._sw().busy) return;
    this._swDrag = { el, id: e.pointerId, x: e.clientX, t: e.timeStamp, dx: 0 };
    this._hold = true; // the page is not drawn anew under the finger
    try { el.setPointerCapture(e.pointerId); } catch { /* the pointer is gone already */ }
  }
  _swMove(e) {
    const d = this._swDrag;
    if (!d || d.id !== e.pointerId) return;
    d.dx = e.clientX - d.x;
    d.el.classList.add("drag");
    d.el.classList.toggle("yes", d.dx > 24);
    d.el.classList.toggle("no", d.dx < -24);
    d.el.style.setProperty("--dx", `${d.dx}px`);
    d.el.style.setProperty("--tilt", `${Math.max(-14, Math.min(14, d.dx / 18))}deg`);
  }
  _swUp(e, lost = false) {
    const d = this._swDrag;
    if (!d || d.id !== e.pointerId) return;
    this._swDrag = null; this._hold = false;
    d.el.classList.remove("drag");
    const speed = Math.abs(d.dx) / Math.max(1, e.timeStamp - d.t);
    if (!lost && (Math.abs(d.dx) > FAR || (Math.abs(d.dx) > 40 && speed > FAST))) { this._swipe(d.dx > 0, true); return; }
    d.el.classList.remove("yes", "no");
    d.el.style.removeProperty("--dx"); d.el.style.removeProperty("--tilt");
  }

  // ---- the page ----
  _swEnd(w) {
    const t = this._t;
    if (w.shelf < 2) return t.akNo_few;
    if (w.hits.length >= MOST) return t.swFull;
    return !w.hits.length ? t.swThrough : w.fit ? t.swDone : t.swNoFit;
  }
  _swCard(c, under = false) {
    const t = this._t, x = this._by[c.id], fact = [x.base ? t[`base_${x.base}`] : "", x.strength ? t[`str_${x.strength}`] : "", x.stock_g != null ? t.swRest.replace("{g}", this._num(x.stock_g, 0)) : ""].filter(Boolean).join(", ");
    const color = `style="--c:${this._color(c.id)}"`;
    if (under) return `<div class="swcard under" aria-hidden="true" ${color}><span class="swtop"></span></div>`;
    return `<div class="swcard" id="swcard" role="group" tabindex="0" aria-label="${esc(this._swLabel(c))}" ${color}>
      <span class="swtop"><b class="swsay yes">${esc(t.swYes)}</b><b class="swsay no">${esc(t.swNo)}</b></span>
      <div class="swin"><span class="muted">${esc(x.brand)}</span><h2>${esc(x.name)}</h2>${this._chips(x.notes)}
        ${fact ? `<p class="muted">${esc(fact)}</p>` : ""}${this._opinionLine(c.id)}
        ${c.score == null ? "" : `<p class="swfit"><span class="score ${this._scoreCls(c.score)}">${esc(this._num(c.score))}</span><span>${esc([t.swGoes, ...c.reasons.slice(0, 2).map((r) => this._reasonText(r))].join(" · "))}</span></p>`}</div></div>`;
  }
  _swMix(w) {
    const t = this._t, n = w.hits.length;
    if (!n) return "";
    const drop = (id) => `<button class="chip pick wish" data-a="swDrop" data-id="${esc(id)}" aria-label="${esc(t.wishDel.replace("{x}", this._label(id)))}"><i class="dot" style="background:${this._color(id)}"></i>${esc(this._by[id].name)} <ha-icon icon="mdi:close"></ha-icon></button>`;
    const ready = w.mix && w.mix.shares.length === n;
    return `<div class="card" id="swmix"><div class="row sp"><h2>${esc(ready ? t.swMix : t.swHits)}</h2>${ready ? `<span class="score ${this._scoreCls(w.mix.score)}">${esc(this._num(w.mix.score))}</span>` : ""}</div>
      <div class="chips">${w.hits.map(drop).join("")}</div>
      ${ready ? `${this._mixTable(w.hits, w.mix.shares)}${this._wishNotes(w.hits)}<button class="btn" data-a="swTake"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.akOpen)}</button>` : `<p class="muted">${esc(t.swOneMore)}</p>`}</div>`;
  }
  _renderSwipe() {
    const t = this._t, w = this._sw(), c = w.cards?.[0], passed = this._swPassed().length, off = w.busy ? "disabled" : "";
    const deck = !w.cards ? `<p class="muted">…</p>` : c
      ? `<div class="swdeck">${w.cards[1] ? this._swCard(w.cards[1], true) : ""}${this._swCard(c)}</div>
        <div class="swbtns"><button class="btn sec" id="swno" data-a="swNo" ${off}><ha-icon icon="mdi:arrow-left"></ha-icon>${esc(t.swNo)}</button><button class="btn" id="swyes" data-a="swYes" ${off}>${esc(t.swYes)}<ha-icon icon="mdi:arrow-right"></ha-icon></button></div>`
      : `<div class="card swend"><p>${esc(this._swEnd(w))}</p>${w.fit ? `<p class="muted">${esc((w.fit === 1 ? t.swFit1 : t.swFitN).replace("{n}", w.fit))}</p>` : ""}</div>`;
    return `<button class="btn sec back" data-a="askBack"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.tabMix)}</button>
      <div class="ptitle"><h1>${esc(t.swTitle)}</h1><p class="sub">${esc(t.swIntro)}</p></div><div class="sr" role="status" id="swlive"></div>
      <div class="swpage"><div>${deck}
        <div class="row swfoot">${w.cards?.length ? `<span class="muted">${esc(this._swLeft(w))}</span>` : ""}
          ${w.log.length ? `<button class="btn sec" id="swundo" data-a="swUndo" ${off}><ha-icon icon="mdi:undo"></ha-icon>${esc(t.swUndo)}</button>` : ""}
          ${passed ? `<button class="link" data-a="swAgain">${esc((passed === 1 ? t.swAgain1 : t.swAgain).replace("{n}", passed))}</button>` : ""}
          ${w.hits.length ? `<button class="link" data-a="swReset">${esc(t.akReset)}</button>` : ""}</div></div>
        <div>${this._swMix(w)}${this._alsoLine()}</div></div>`;
  }
};
