// Cleaning: what is due after your own number of sessions or days. Everything is off until you switch it on.
import { esc } from "./common.js";

const COUNTS = ["", "device:hmd", "device:chimney", "device:foil", "device:ehmd", "head:phunnel", "head:vortex", "head:multi", "head:xkah", "head:other"];

export const CarePart = (Base) => class extends Base {
  _crName(p) { return p.name || this._t[`cr_${p.id}`]; }
  _crDue() { return (this._s.data.care || []).filter((p) => p.due); }
  // one quiet line on the start page of the mixer
  _careLine() {
    const due = this._crDue();
    return due.length ? `<button class="link rdline" id="careline" data-a="moreItem" data-v="care">${esc(this._t.crLine.replace("{x}", due.map((p) => this._crName(p)).join(", ")))}</button>` : "";
  }
  _crCounts(value) {
    const t = this._t, [kind, what] = value.split(":");
    return !value ? t.crEvery : kind === "device" ? t[`dev_${what}`] : `${t.dHead}: ${t[`head_${what}`]}`;
  }
  _crSessions(n) { return n === 1 ? this._t.crSession1 : this._t.crSessions.replace("{n}", n); }
  _crDays(n) { return n === 1 ? this._t.crDay1 : this._t.crDays.replace("{n}", n); }

  async _crDo(type, data) {
    try { const r = await this._ws(type, data); this._s.data.care = r.care; return r; } catch (err) { this._failed(err); return null; }
  }
  async _crDone(ids, undo = false) {
    const s = this._s;
    if (s.crBusy) return; // a double tap is one cleaning
    s.crBusy = true;
    if (await this._crDo("care_done", { parts: ids, undo })) s.crUndo = undo ? null : ids;
    s.crBusy = false;
    this._render();
  }
  async _crSwitch(p, on) {
    if (await this._crDo("care_save", { part: p.id, on })) this._s.crEdit = on && !p.sessions && !p.days ? p.id : this._s.crEdit === p.id ? "" : this._s.crEdit;
    this._render();
  }
  async _crAdd() {
    const el = this.shadowRoot.getElementById("crnew"), name = el?.value.trim();
    if (!name) { el?.focus(); return; }
    const r = await this._crDo("care_save", { name, on: true });
    if (r) this._s.crEdit = r.part;
    this._render();
  }
  _careAction(a, el) {
    const s = this._s, id = el.dataset.id;
    if (a === "crDone") this._crDone([id]);
    else if (a === "crAll") this._crDone(this._crDue().map((p) => p.id));
    else if (a === "crUndo") this._crDone(s.crUndo, true);
    else if (a === "crEdit") { s.crEdit = s.crEdit === id ? "" : id; this._render(); }
    else if (a === "crAdd") this._crAdd();
    else if (a === "crDel" && window.confirm(this._t.crDelAsk)) this._crDo("care_delete", { part: id }).then(() => { s.crUndo = null; this._render(); });
  }
  _careChange(el) {
    const p = this._s.data.care.find((x) => x.id === el.dataset.id), f = el.dataset.f;
    if (!p) return;
    if (f === "on") { this._crSwitch(p, el.checked); return; }
    const n = Math.round(Number(el.value)), value = f === "name" || f === "counts" ? el.value.trim() : n > 0 ? Math.min(n, Number(el.max)) : null;
    this._crDo("care_save", { part: p.id, [f]: value }).then(() => this._render());
  }

  _crState(p) {
    const t = this._t;
    if (!p.sessions && !p.days) return t.crNoLimit;
    const of = (n, most, text) => (n > most ? t.crOver : t.crOf).replace("{n}", n).replace("{m}", text);
    const from = p.last || p.since, day = from ? this._date(from) : "";
    const parts = [p.sessions ? of(p.count, p.sessions, this._crSessions(p.sessions)) : this._crSessions(p.count), p.days ? of(p.since_days, p.days, this._crDays(p.days)) : ""].filter(Boolean).join(", ");
    return `${parts}. ${(p.last ? t.crLast : t.crSince).replace("{d}", day)}`;
  }
  _crRow(p) {
    const s = this._s, t = this._t, name = this._crName(p), at = `data-id="${esc(p.id)}"`, open = s.crEdit === p.id;
    const field = (f, label, max) => `<label class="setrow"><span>${esc(label)}</span><input type="number" inputmode="numeric" id="cr${f}" data-a="crField" data-f="${f}" ${at} min="1" max="${max}" step="1" value="${p[f] ?? ""}"></label>`;
    const form = open ? `<div class="crform">${field("sessions", t.crAfterSessions, 30)}${field("days", t.crAfterDays, 365)}<p class="muted">${esc(t.crBoth)}</p>
      <label class="tmwhat"><span>${esc(t.crWhich)}</span><select id="crcounts" data-a="crField" data-f="counts" ${at}>${COUNTS.map((c) => `<option value="${c}" ${c === p.counts ? "selected" : ""}>${esc(this._crCounts(c))}</option>`).join("")}</select></label><p class="muted">${esc(t.crWhichHint)}</p>
      <label class="tmwhat"><span>${esc(t.crName)}</span><input type="text" class="full" id="crname" data-a="crField" data-f="name" ${at} maxlength="40" value="${esc(p.name)}" placeholder="${esc(p.own ? "" : name)}"></label>
      ${p.own ? `<button class="link" data-a="crDel" ${at}>${esc(t.crDel)}</button>` : ""}</div>` : "";
    return `<div class="crrow ${p.due ? "due" : ""}" data-part="${esc(p.id)}"><label class="setrow"><span><b>${esc(name)}</b><small>${esc(p.on ? (p.due ? `${t.crIsDue} ${this._crState(p)}` : this._crState(p)) : p.last ? `${t.crOff} ${t.crLast.replace("{d}", this._date(p.last))}` : t.crOff)}</small></span><input type="checkbox" data-a="crField" data-f="on" ${at} ${p.on ? "checked" : ""}></label>
      ${p.on ? `<div class="row"><button class="btn ${p.due ? "" : "sec"}" data-a="crDone" ${at} aria-label="${esc(`${name}: ${t.crDone}`)}"><ha-icon icon="mdi:check"></ha-icon>${esc(t.crDone)}</button><button class="btn sec" data-a="crEdit" ${at} aria-expanded="${open}" aria-label="${esc(`${name}: ${t.crChange}`)}">${esc(t.crChange)}</button></div>${form}` : ""}</div>`;
  }
  _renderCare() {
    const s = this._s, t = this._t, list = s.data.care || [], due = this._crDue(), undone = (s.crUndo || []).map((id) => list.find((p) => p.id === id)).filter(Boolean);
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreCare)}</h1><p class="sub">${esc(t.crIntro)}</p></div>
      ${undone.length ? `<div class="card" role="status"><div class="setrow"><span>${esc(t.crDoneNote.replace("{x}", undone.map((p) => this._crName(p)).join(", ")))}</span><button class="btn sec" data-a="crUndo">${esc(t.bl_undo)}</button></div></div>` : ""}
      <div class="card">${due.length > 1 ? `<button class="btn" data-a="crAll" style="margin-bottom:8px"><ha-icon icon="mdi:check-all"></ha-icon>${esc(t.crAll)}</button>` : ""}${list.map((p) => this._crRow(p)).join("")}</div>
      <div class="card"><h2>${esc(t.crNew)}</h2><div class="row" style="flex-wrap:nowrap"><input type="text" class="grow" style="flex:1;min-width:0" id="crnew" maxlength="40" aria-label="${esc(t.crName)}" placeholder="${esc(t.crNewHint)}"><button class="btn sec" data-a="crAdd"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.crAddBtn)}</button></div></div>
      <p class="muted">${esc(t.crHint)}</p>`;
  }
};
