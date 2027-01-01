// A batch: mixed once, smoked bowl by bowl. It waits with the other ready mixes, or in a container.
import { esc } from "./common.js";

const MAX_G = 500, MAX_REST_D = 90;
const r1 = (x) => Math.round(x * 10) / 10;

export const BatchPart = (Base) => class extends Base {
  // ---- what a batch says about itself ----
  _btLeft(c) { return c.bowl ? r1(c.grams / c.bowl) : 0; }
  _btBowls(n) { return n === 1 ? this._t.btLeft1 : this._t.btLeft.replace("{n}", this._num(n, n % 1 ? 1 : 0)); }
  _btMore(c) { return !!c.bowl && c.grams - c.bowl > 0.5; } // one bowl out of it leaves something
  _btTime(ts) { return new Date(ts).toLocaleString(this._lang === "de" ? "de-DE" : undefined, { weekday: "short", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit" }); }
  _btRest(c) {
    const t = this._t;
    return !c.rest ? "" : (new Date(c.rest) > new Date() ? t.btRestTill : t.btRested).replace("{t}", this._btTime(c.rest));
  }
  _btShort(c) { return [c.bowl ? this._btBowls(this._btLeft(c)) : "", this._btRest(c)].filter(Boolean).map((x) => `, ${x}`).join(""); }
  _btCost(c) {
    const grams = c.bowl || c.grams, b = c.booked;
    return b?.cost != null && b.grams > 0 ? (b.cost * grams) / b.grams : this._mixCost(c.ids, c.shares.map((x) => (x * grams) / 100));
  }
  _btInfo(b) {
    const s = this._s, t = this._t, c = b.content, cost = c.bowl && this._usesPrices() ? this._btCost(c) : null;
    const rows = [c.bowl ? `${this._btBowls(this._btLeft(c))}, ${t.btEach.replace("{g}", this._num(c.bowl, c.bowl % 1 ? 1 : 0))}${cost == null ? "" : `, ${t.btCost.replace("{c}", this._money(cost))}`}` : "", this._btRest(c)].filter(Boolean);
    const undo = b.last?.how === "bowl" && s.bxNote?.box !== b.id ? `<button class="link" data-a="bxUndo" data-id="${esc(b.id)}">${esc(t.btUndo)}</button>` : "";
    return `${rows.map((x) => `<p class="btinfo">${esc(x)}</p>`).join("")}${undo}`;
  }
  _btSmokeText(c) { return this._btMore(c) ? this._t.btOne : this._t.smBtn; }
  // below the buttons: another amount, and the grams of a bowl or the rest
  _btTools(b) {
    const s = this._s, t = this._t, c = b.content, at = `data-id="${esc(b.id)}"`;
    if (s.btAsk === b.id) {
      return `<div class="row btask"><label class="muted" for="btg">${esc(t.btHow)}</label><input type="number" id="btg" min="0.5" max="${esc(c.grams)}" step="0.5" value="${esc(Math.min(c.bowl || c.grams, c.grams))}"> ${esc(t.g)}
        <button class="btn" data-a="btSmoke" ${at} ${s.bxBusy ? "disabled" : ""}>${esc(t.smBtn)}</button><button class="btn sec" data-a="btAsk" ${at}>${esc(t.cancel)}</button></div>`;
    }
    if (s.btEdit?.id === b.id) {
      return `<div class="btform" id="btform">${this._btField("bowl", t.btBowlG, s.btEdit.bowl, `min="0.5" max="${MAX_G}" step="0.5"`, t.g)}${this._btRestField(s.btEdit, c.rest)}
        <div class="row"><button class="btn" data-a="btSave" ${at}>${esc(t.save)}</button>${c.rest ? `<button class="btn sec" data-a="btNoRest" ${at}>${esc(t.btNoRest)}</button>` : ""}<button class="btn sec" data-a="btEdit" ${at}>${esc(t.cancel)}</button></div></div>`;
    }
    return `<div class="row btlinks"><button class="link" data-a="btAsk" ${at}>${esc(t.btOther)}</button><button class="link" data-a="btEdit" ${at}>${esc(t.btSet)}</button></div>`;
  }

  _btField(f, label, value, more, unit = "") {
    return `<label class="setrow"><span>${esc(label)}</span><span class="row" style="flex-wrap:nowrap"><input type="number" data-a="btf" data-f="${f}" inputmode="decimal" ${more} value="${esc(value)}"> ${esc(unit)}</span></label>`;
  }
  // no value is suggested: how long a mix should rest is up to the person who made it
  _btRestField(d, has = "") {
    const t = this._t, phone = (this._s.data.rest_phone || 0) > 0;
    return `<label class="setrow btrest"><span>${esc(t.btRest)}<small>${esc(has ? t.btRestNew : t.btRestHint)}</small></span><span class="row" style="flex-wrap:nowrap"><input type="number" data-a="btf" data-f="rest" inputmode="decimal" min="0" max="${d.unit === "h" ? MAX_REST_D * 24 : MAX_REST_D}" step="0.5" value="${esc(d.rest)}" aria-label="${esc(t.btRest)}">
      <select data-a="btf" data-f="unit" aria-label="${esc(t.btUnit)}">${["h", "d"].map((u) => `<option value="${u}" ${d.unit === u ? "selected" : ""}>${esc(t[`btUnit_${u}`])}</option>`).join("")}</select></span></label>
      ${Number(d.rest) > 0 || has ? (phone ? `<label class="setrow"><span>${esc(t.btTell)}</span><input type="checkbox" data-a="btf" data-f="tell" ${d.tell ? "checked" : ""}></label>` : `<p class="muted">${esc(t.btNoPhone)}</p>`) : ""}`;
  }
  _btHours(d) { const n = Number(d.rest); return n > 0 ? Math.min(MAX_REST_D * 24, n * (d.unit === "d" ? 24 : 1)) : 0; }

  // ---- mix a batch: in the mixer, for the mix that is there ----
  _btOpen() {
    const s = this._s, g = r1(Number(s.rounds[0]?.g) || Number(this._amount()) || s.data.bowl_g || 20), n = Math.max(1, Math.min(4, Math.floor(MAX_G / g)));
    s.bt = s.bt ? null : { n, g, total: r1(n * g), rest: "", unit: "d", tell: true };
    this._render();
    this.shadowRoot.getElementById("batch")?.scrollIntoView({ block: "center" });
  }
  _btCard() {
    const s = this._s, t = this._t, d = s.bt;
    if (!d || !s.mix || s.selected.length < 2) return "";
    const shares = s.shares || s.mix.shares, off = s.taking ? "disabled" : "";
    const rows = s.selected.map((id, i) => {
      const g = r1((shares[i] * d.total) / 100), have = this._by[id].stock_g, miss = have == null ? 0 : r1(g - have);
      return `<div class="cl"><i style="background:${this._color(id)}"></i><span>${esc(this._label(id))}${miss > 0.1 ? `<small class="warn">${esc(t.bagShort.replace("{g}", this._num(miss)))}</small>` : ""}</span><b>${esc(this._num(g))} ${esc(t.g)}</b></div>`;
    }).join("");
    // as much as the scarcest tobacco is enough for
    const fits = Math.floor(Math.min(...s.selected.map((id, i) => (this._by[id].stock_g == null || !shares[i] ? Infinity : (this._by[id].stock_g * 100) / shares[i]))) * 2) / 2;
    return `<div class="card" id="batch"><div class="row sp"><h2>${esc(t.btTitle)}</h2><button class="btn sec" data-a="btOpen" aria-label="${esc(t.cancel)}"><ha-icon icon="mdi:close"></ha-icon></button></div><p class="muted">${esc(t.btIntro)}</p>
      ${this._btField("n", t.bagBowls, d.n, 'min="1" max="99" step="1"')}${this._btField("g", t.btBowlG, d.g, `min="0.5" max="${MAX_G}" step="0.5"`, t.g)}${this._btField("total", t.btTotal, d.total, `min="1" max="${MAX_G}" step="0.5"`, t.g)}
      <div class="btrows">${rows}</div>${fits < d.total - 0.1 && fits >= 1 ? `<button class="link" data-a="btFit" data-v="${fits}">${esc(t.btFit.replace("{g}", this._num(fits)))}</button>` : ""}${this._btRestField(d)}
      <div class="row" style="margin-top:12px"><button class="btn" data-a="btMix" ${off}><ha-icon icon="mdi:bowl-mix-outline"></ha-icon>${esc(t.rdBtn)}</button></div><p class="muted">${esc(this._can("grams") ? t.btAsks : t.rdHintOwn)}</p></div>`;
  }
  async _btMix() {
    const s = this._s, d = s.bt, shares = s.shares || s.mix?.shares, rest = this._btHours(d);
    if (!shares || s.taking) return;
    const batch = { bowl: Math.min(d.g, d.total), ...(rest ? { rest_h: rest, tell: !!d.tell && (s.data.rest_phone || 0) > 0 } : {}) };
    const items = s.selected.map((id, i) => ({ tobacco_id: id, grams: r1((shares[i] * d.total) / 100) })).filter((x) => x.grams > 0);
    if (this._can("grams") && this._takeItems().length) await this._takeGrams(false, true, { batch, items, grams: d.total });
    else await this._mixedNow(true, { batch, grams: d.total });
    if (s.took?.ready) { s.bt = null; this._render(); }
  }

  _batchChange(el) {
    const s = this._s, f = el.dataset.f, d = s.btEdit || s.bt, v = Number(el.value);
    if (!d) return;
    if (f === "tell") d.tell = el.checked;
    else if (f === "unit") d.unit = el.value;
    else if (f === "rest") d.rest = v > 0 ? el.value : "";
    else if (f === "bowl") d.bowl = v >= 0.5 ? r1(Math.min(MAX_G, v)) : "";
    else if (f === "n" && v >= 1) { d.n = Math.min(99, Math.floor(MAX_G / d.g), Math.round(v)) || 1; d.total = r1(d.n * d.g); }
    else if (f === "g" && v >= 0.5) { d.g = r1(Math.min(MAX_G, v)); d.n = Math.max(1, Math.min(Math.round(d.n), Math.floor(MAX_G / d.g))); d.total = r1(d.n * d.g); }
    else if (f === "total" && v >= 1) { d.total = r1(Math.min(MAX_G, v)); d.n = r1(d.total / d.g); }
    this._render();
  }
  async _btSet(id, extra) {
    const s = this._s;
    if (await this._boxDo("batch_set", { box_id: id, ...extra })) { s.btEdit = null; this._render(); }
  }
  _batchAction(a, el) {
    const s = this._s, id = el.dataset.id, c = id && this._box(id)?.content;
    if (a === "btOpen") this._btOpen();
    else if (a === "btMix") this._btMix();
    else if (a === "btFit") { s.bt.total = Number(el.dataset.v); s.bt.n = r1(s.bt.total / s.bt.g); this._render(); }
    else if (a === "btAsk") { s.btAsk = s.btAsk === id ? "" : id; s.btEdit = null; this._render(); this.shadowRoot.getElementById("btg")?.focus(); }
    else if (a === "btSmoke") { const g = Number(this.shadowRoot.getElementById("btg")?.value); if (c && g > 0) this._boxEmpty(id, true, true, r1(Math.min(g, c.grams))); }
    else if (a === "btEdit" && c) { s.btEdit = s.btEdit?.id === id ? null : { id, bowl: c.bowl || "", rest: "", unit: "d", tell: c.rest ? c.tell : true }; s.btAsk = ""; this._render(); }
    else if (a === "btSave" && s.btEdit) { const d = s.btEdit, h = this._btHours(d); this._btSet(id, { ...(d.bowl ? { bowl: d.bowl } : {}), ...(h ? { rest_h: h } : {}), tell: !!d.tell && (s.data.rest_phone || 0) > 0 }); }
    else if (a === "btNoRest") this._btSet(id, { ...(c?.bowl ? { bowl: c.bowl } : {}), rest_h: 0 });
  }

  // ---- what the evening can take from it ----
  _btForEvening(bowls, grams) {
    const left = new Map(this._held().filter((b) => b.content).map((b) => [b, b.content.grams]));
    return bowls.map((x) => {
      if (this._evDone(x)) return null;
      const part = new Map(x.ids.map((id, i) => [id, x.shares[i]]));
      const from = [...left].find(([b, g]) => g >= grams - 0.5 && b.content.ids.length === x.ids.length && b.content.ids.every((id, i) => part.has(id) && Math.abs(part.get(id) - b.content.shares[i]) <= 5))?.[0];
      if (from) left.set(from, left.get(from) - grams);
      return from || null;
    });
  }
};
