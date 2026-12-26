// What you feel like: a few words, or a pair of flavours that everybody knows.
import { esc } from "./common.js";

const SHOWN = 6;

export const MoodPart = (Base) => class extends Base {
  // ---- words such as "fresh with mango" ----
  _moodName(w) {
    const t = this._t, name = w.note ? this._noteName(w.note) : t[`md_${w.mood}`] || w.text;
    return w.no ? t.wishNot.replace("{x}", name) : name;
  }
  async _moodGo() {
    const s = this._s, t = this._t, text = (this.shadowRoot.getElementById("mood")?.value || "").trim();
    s.moodText = text; s.moodMsg = "";
    if (!text) { this._moodClear(); return; }
    let r;
    try { r = await this._ws("mood", { text }); } catch (err) { this._failed(err); return; }
    if (!r.words.length) { s.today.mood = null; this._saveToday(); s.moodMsg = t.mdNone; this._render("mood"); return; }
    s.today.mood = { text, words: r.words, unknown: r.unknown };
    this._saveToday();
    s.swap = null;
    await this._match(true);
  }
  _moodClear() {
    const s = this._s;
    s.today.mood = null; s.moodText = s.moodMsg = s.matchMsg = ""; s.swap = null;
    this._saveToday();
    this._refresh();
  }
  // how it was understood, and what was not
  _moodHeard(mood, close = true) {
    const t = this._t;
    if (!mood) return "";
    return `<div class="row mdheard"><span class="muted">${esc(t.mdHeard)}:</span>${mood.words.map((w) => `<span class="chip">${esc(this._moodName(w))}</span>`).join("")}${close ? `<button class="btn sec" data-a="moodClear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.mdClear)}</button>` : ""}</div>
      ${mood.unknown.length ? `<p class="muted mdun">${esc(t.mdUnknown.replace("{x}", mood.unknown.join(", ")))}</p>` : ""}`;
  }

  // did the mix turn out like that?
  _moodNotes(ids) {
    const t = this._t, mood = this._s.today.mood, out = [];
    if (!mood || ids.length < 2) return "";
    const hits = (w) => ids.some((id) => this._wishHits(this._by[id].notes, w.want).length);
    for (const w of mood.words) {
      if (w.want.length && !w.no && !hits(w)) out.push(`<div class="warn">${esc(t.mdMiss.replace("{x}", this._moodName(w)))} ${esc(this._couldBe(w.want) ? t.wantClash : t.wantNowhere)}</div>`);
      if (w.want.length && w.no && hits(w)) out.push(`<div class="warn">⚠ ${esc(t.mdStill.replace("{x}", this._moodName(w)))}</div>`);
      if (!w.strength) continue;
      const open = ids.filter((id) => !this._by[id].strength), strong = ids.filter((id) => this._by[id].strength === "strong");
      if (w.strength === "light" ? strong.length : !strong.length && !open.length) out.push(`<div class="warn">${esc(t[w.strength === "light" ? "mdTooStrong" : "mdNotStrong"].replace("{x}", strong.map((id) => this._label(id)).join(", ")))}</div>`);
      if (open.length) out.push(`<div class="muted mdun">${esc(t.mdNoStrength.replace("{x}", open.map((id) => this._label(id)).join(", ")))}</div>`);
    }
    return out.join("");
  }

  // ---- pairs everybody knows ----
  _cooling(note) { return this._note?.[note]?.family === "fresh_cool"; }
  // which tobaccos of the shelf could be in it, a different one for every flavour
  _classic(c) {
    const s = this._s, off = [...s.today.without, ...(s.data.avoid || []), ...this._here().flatMap((g) => g.dislikes), ...(s.today.mood?.words || []).filter((w) => w.no).flatMap((w) => w.want)];
    const own = s.data.tobaccos.filter((x) => x.owned && x.notes.length), can = own.filter((x) => !this._wishHits(x.notes, off).length && this._opinion(x.id).tolerate !== 1);
    const fits = (x, note) => this._wishHits(x.notes, [note]).length > 0 && x.notes.every((n) => this._cooling(n)) === this._cooling(note);
    const seat = (list, i = 0, used = []) => i === c.notes.length || list.some((x) => !used.includes(x.id) && fits(x, c.notes[i]) && seat(list, i + 1, [...used, x.id]));
    const missing = c.notes.filter((n) => !own.some((x) => fits(x, n)));
    // all flavours are there: either the wishes are in the way, or a single tobacco already has them
    return { ...c, missing, ready: !missing.length && seat(can), one: missing.length || seat(own) ? null : own.find((x) => c.notes.every((n) => this._wishHits(x.notes, [n]).length)) };
  }
  _classicName(id) {
    const c = (this._s.data.classics || []).find((x) => x.id === id);
    return c ? c.notes.map((n) => this._noteName(n)).join(" + ") : "";
  }
  async _classicGo(id) {
    const s = this._s, before = s.template;
    s.template = id; s.moodMsg = "";
    try { await this._match(true); } finally { s.template = before; }
    if (s.matchMsg) { s.moodMsg = s.matchMsg; s.matchMsg = ""; }
    this._render();
  }

  _moodCard(folded = false) {
    const s = this._s, t = this._t, mood = s.today.mood, open = !folded || s.moodOpen;
    if (!s.data.tobaccos.some((x) => x.owned)) return "";
    const head = folded ? `<button class="fold" style="margin:0" data-a="moodToggle" aria-expanded="${!!open}"><span><b>${esc(t.mdTitle)}</b>${open ? "" : `<small>${esc(mood ? mood.words.map((w) => this._moodName(w)).join(", ") : t.mdFold)}</small>`}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>` : `<h2>${esc(t.mdTitle)}</h2>`;
    if (!open) return `<div class="card" id="moodcard">${head}</div>`;
    const all = (s.data.classics || []).map((c) => this._classic(c)), ready = all.filter((c) => c.ready), rest = all.filter((c) => !c.ready).sort((a, b) => a.missing.length - b.missing.length);
    const dots = (c) => c.notes.map((n) => `<i style="background:${this._noteColor(n)}"></i>`).join("");
    const chips = ready.slice(0, s.clAll ? 99 : SHOWN).map((c) => `<button class="chip pick classic" data-a="classicGo" data-id="${esc(c.id)}"><span class="cldots" aria-hidden="true">${dots(c)}</span>${esc(this._classicName(c.id))}</button>`).join("");
    const lacks = s.clAll ? rest.map((c) => `<div class="clrow"><span class="cldots" aria-hidden="true">${dots(c)}</span><span>${esc(this._classicName(c.id))}<small>${esc(c.missing.length ? t.clMissing.replace("{x}", c.missing.map((n) => this._noteName(n)).join(", ")) : c.one ? t.clOne.replace("{x}", this._label(c.one.id)) : t.clOff)}</small></span></div>`).join("") : "";
    return `<div class="card" id="moodcard">${head}
      <div class="row" style="margin-top:12px;flex-wrap:nowrap"><input type="text" class="full" id="mood" maxlength="200" enterkeyhint="go" autocomplete="off" placeholder="${esc(t.mdHint)}" aria-label="${esc(t.mdTitle)}" value="${esc(s.moodText ?? mood?.text ?? "")}">
        <button class="btn" data-a="moodGo" style="flex:none"><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.mdGo)}</button></div>
      ${this._moodHeard(mood)}${s.moodMsg ? `<div class="warn" role="status">${esc(s.moodMsg)}</div>` : ""}
      <h3 style="margin-top:16px">${esc(t.clTitle)}</h3>${chips ? `<div class="chips clist">${chips}</div>` : `<p class="muted">${esc(t.clNone)}</p>`}${lacks ? `<p class="muted" style="margin:14px 0 4px">${esc(t.clRest)}</p>${lacks}` : ""}
      ${rest.length || ready.length > SHOWN ? `<button class="link" data-a="classicAll" aria-expanded="${!!s.clAll}">${esc(s.clAll ? t.clLess : t.clMore.replace("{n}", all.length))}</button>` : ""}</div>`;
  }

  _moodAction(a, el) {
    const s = this._s;
    if (a === "moodGo") this._moodGo();
    else if (a === "moodClear") this._moodClear();
    else if (a === "moodToggle") { s.moodOpen = !s.moodOpen; this._render(); }
    else if (a === "classicGo") this._classicGo(el.dataset.id);
    else if (a === "classicAll") { s.clAll = !s.clAll; this._render(); }
  }

  // ---- the same words find saved mixes ----
  _mixMoodSoon() {
    const s = this._s, q = (s.mixQ || "").trim();
    clearTimeout(this._moodWait);
    if (s.mixMood?.q !== q) s.mixMood = null;
    if (q.length < 3) return;
    this._moodWait = setTimeout(async () => {
      try {
        const r = await this._ws("mood", { text: q, find: true });
        if ((s.mixQ || "").trim() !== q) return;
        s.mixMood = r.words.length ? { q, ...r } : null;
        if (s.tab === "mixes") this._render(this.shadowRoot.activeElement?.id === "mq" ? "mq" : undefined);
      } catch { /* the plain search still works */ }
    }, 300);
  }
  // every word is either understood and fits, or it is written somewhere in the mix
  _mixMoodHit(m, hay) {
    const f = this._s.mixMood;
    if (!f || f.q !== (this._s.mixQ || "").trim()) return false;
    return f.words.every((w) => w.keys.includes(m.key) || (!w.no && hay.includes(w.text.toLowerCase()))) && f.unknown.every((w) => hay.includes(w.toLowerCase()));
  }
};
