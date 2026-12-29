// Part of a pack into a tin of Larder, for the travel bag for example. Nothing is used up by that.
import { esc } from "./common.js";

export const TinsPart = (Base) => class extends Base {
  _canTin(id) { return this._can("transfer") && this._can("empty") && !!(this._s.data.packs || {})[id]?.length; }

  async _tinAsk(id) {
    const s = this._s;
    if (s.tin?.id === id && !s.tin.done) { s.tin = null; this._render(); return; }
    s.tin = { id, busy: true };
    this._render();
    try {
      const r = await this._ws("tins", { tobacco_id: id }), from = r.sources[0];
      s.tin = { id, ...r, source: from?.device_id || "", target: r.targets.find((x) => x.device_id !== from?.device_id)?.device_id || "", grams: Math.min(20, Math.floor(from?.grams || 20)) };
    } catch (err) { s.tin = { id, bad: err?.message || "" }; }
    this._render();
  }
  _tinG(g) { return this._num(g, g % 1 ? 1 : 0); }
  _tinName(x) { return [x.name, x.place].filter(Boolean).join(", "); }
  _tinFrom(x) { const t = this._t; return `${[x.tin ? x.name || t.tnTin : x.opened ? t.tnOpen : t.tnPack, x.place].filter(Boolean).join(", ")} (${this._tinG(x.grams)} ${t.g})`; }

  async _tinGo() {
    const s = this._s, t = this._t, d = s.tin, from = d?.sources?.find((x) => x.device_id === d.source), to = d?.targets?.find((x) => x.device_id === d.target), g = Math.round(Number(d?.grams) * 10) / 10;
    if (!from || !to || d.busy) return;
    if (!(g > 0) || g > from.grams + 0.05) { d.msg = t.tnTooMuch.replace("{g}", this._tinG(from.grams)); this._render(); return; }
    const words = (text) => text.replace("{g}", this._tinG(g)).replace("{x}", this._label(d.id)).replace("{a}", this._tinFrom(from)).replace("{b}", this._tinName(to));
    if (!window.confirm(words(t.tnQ))) return;
    d.busy = true; d.msg = ""; this._render();
    try {
      const r = await this._ws("tin_fill", { tobacco_id: d.id, source: d.source, target: d.target, grams: g });
      s.tin = { id: d.id, done: t.tnDone.replace("{g}", this._tinG(r.grams)).replace("{b}", to.name || this._tinName(to)).replace("{h}", this._tinG(r.holds)), undo: r.undo_id };
    } catch (err) { d.busy = false; d.msg = err?.message || ""; this._render(); return; }
    await this._load();
  }
  async _tinUndo() {
    const s = this._s, t = this._t, d = s.tin;
    if (!d?.undo || d.busy) return;
    d.busy = true;
    try {
      await this._ws("tin_undo", { tobacco_id: d.id, undo_id: d.undo });
      s.tin = { id: d.id, done: t.tnUndone };
    } catch (err) { s.tin = { id: d.id, bad: err?.message || "" }; }
    await this._load();
  }

  _tinAction(a, el) {
    if (a === "tnAsk") this._tinAsk(el.dataset.id);
    else if (a === "tnGo") this._tinGo();
    else if (a === "tnUndo") this._tinUndo();
    else if (a === "tnStop") { this._s.tin = null; this._render(); }
  }
  _tinChange(el) {
    const d = this._s.tin;
    if (!d) return;
    d[el.dataset.f] = el.value;
    if (el.dataset.f === "source" && d.target === d.source) d.target = d.targets.find((x) => x.device_id !== d.source)?.device_id || "";
    d.msg = "";
    this._render();
  }

  _tinBox(id) {
    const s = this._s, t = this._t, d = s.tin;
    if (!d || d.id !== id) return "";
    if (d.done) return `<div class="tinbox"><div class="okmsg" role="status"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span>${esc(d.done)}</span></div>${d.undo ? `<button class="btn sec" data-a="tnUndo"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button>` : ""}</div>`;
    if (d.bad !== undefined) return `<div class="tinbox"><div class="warn" role="alert">${esc(`${t.usedUpErr}: ${d.bad}`)}</div></div>`;
    if (!d.sources) return `<div class="tinbox"><p class="muted">…</p></div>`;
    const goals = d.targets.filter((x) => x.device_id !== d.source), off = d.busy ? "disabled" : "";
    const pick = (f, label, list) => `<label class="setrow"><span>${esc(label)}</span><select data-a="tnf" data-f="${f}">${list.map(([v, l]) => `<option value="${esc(v)}" ${v === d[f] ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
    if (!d.sources.length || !goals.length) return `<div class="tinbox"><p>${esc(d.sources.length ? t.tnNone : t.srcUnknown)}</p></div>`;
    return `<div class="tinbox"><p class="muted">${esc(t.tnHint)}</p>${pick("source", t.tnFrom, d.sources.map((x) => [x.device_id, this._tinFrom(x)]))}
      ${pick("target", t.tnTo, goals.map((x) => [x.device_id, `${this._tinName(x)}${x.holds ? ` (${this._tinG(x.holds)} ${t.g})` : ""}`]))}
      <label class="setrow"><span>${esc(t.bxGrams)}</span><span class="row" style="flex-wrap:nowrap"><input type="number" data-a="tnf" data-f="grams" min="0.5" step="0.5" value="${esc(d.grams)}"> ${esc(t.g)}</span></label>
      ${d.msg ? `<div class="warn" role="alert">${esc(d.msg)}</div>` : ""}
      <div class="row"><button class="btn" data-a="tnGo" ${off}><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.tnGo)}</button><button class="btn sec" data-a="tnStop">${esc(t.cancel)}</button></div></div>`;
  }
};
