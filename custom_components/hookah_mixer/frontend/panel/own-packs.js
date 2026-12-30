// The own packs: how many grams are left, without Larder. Nothing has to be entered.
import { esc } from "./common.js";

const COUNT_KEY = "hookah_mixer_count"; // what was counted so far, so that it can be interrupted
const num = (v) => { const n = Number(String(v ?? "").replace(",", ".")); return String(v ?? "").trim() && Number.isFinite(n) ? n : null; };

export const OwnPacksPart = (Base) => class extends Base {
  // the shelf is kept here, and not only because Larder does not answer right now
  _ownMode() { return ["off", "missing"].includes(this._s.data.larder.status); }
  _ownPacks(id) { return this._ownMode() ? this._s.data.own.packs[id] || [] : []; }
  // the grams are known, from Larder or from the own packs
  _weighed() { const L = this._s.data.larder; return L.status === "ok" || L.own; }

  // ---- one pack: add, change, move ----
  _owStart(id, pack = null) {
    const e = this._extra(id), last = this._ownPacks(id)[0];
    this._s.ow = pack ? { id, pack: pack.id, size: pack.size ?? "", grams: pack.grams, opened: pack.opened, price: pack.price ?? "", place: pack.place, tare: pack.tare ?? "", more: true }
      : { id, count: 1, size: e.pack_g ?? "", grams: "", opened: last ? "" : e.opened || "", price: e.price ?? "", place: last?.place || "", tare: "", more: false };
  }
  _owField(el) {
    const d = this._s.ow;
    if (!d) return;
    d[el.dataset.f] = el.type === "checkbox" ? (el.checked ? this._today() : "") : el.value;
    if (el.type === "checkbox") this._render();
  }
  _owAction(a, el) {
    const s = this._s, id = el.dataset.id, pack = this._ownPacks(id).find((p) => p.id === el.dataset.p);
    if (a === "owAdd") { this._owStart(id); this._render(); this._owFocus("owsize"); }
    else if (a === "owEdit" && pack) { this._owStart(id, pack); this._render(); this._owFocus("owgrams"); }
    else if (a === "owMove" && pack) { s.ow = { id, pack: pack.id, move: true, grams: pack.grams, all: pack.grams, place: "", was: pack.place }; this._render(); this._owFocus("owplace"); }
    else if (a === "owMore") { s.ow.more = !s.ow.more; this._render(); }
    else if (a === "owStop") { s.ow = null; this._render(); }
    else if (a === "owSave") this._owSave();
    else if (a === "owDel" && pack) this._owDelete(id, pack);
    else if (a === "owUndo") this._owUndo(el.dataset.v);
    else if (/^owc[A-Z]/.test(a)) this._countAction(a);
  }
  _owFocus(id) { const el = this.shadowRoot.getElementById(id); el?.focus(); this.shadowRoot.getElementById("owform")?.scrollIntoView({ block: "nearest" }); }
  _owError(err) { const m = err?.message || "", t = this._t; return m === "too_many" ? t.owMany : m === "same_place" ? t.owSame : m || t.errorLoad; }

  async _owSave() {
    const s = this._s, t = this._t, d = s.ow;
    if (!d || d.busy) return;
    const grams = num(d.grams), size = num(d.size);
    const bad = d.move ? !grams || grams > d.all : (!grams && !size) || (grams || 0) < 0 || (size || 0) < 0 || [d.price, d.tare].some((x) => String(x).trim() && !(num(x) > 0));
    if (bad) { d.err = d.move ? t.owMoveBad.replace("{g}", this._num(d.all)) : t.owNeed; this._render(); return; }
    d.busy = true;
    try {
      if (d.move) await this._ws("own_pack_move", { pack: d.pack, place: d.place.trim(), ...(grams < d.all ? { grams } : {}) });
      else await this._ws("own_pack_save", { ...(d.pack ? { pack: d.pack } : { tobacco_id: d.id, count: Math.min(20, Math.max(1, Math.round(num(d.count) || 1))) }), grams: grams || size, size: size || null, opened: d.opened || "", price: num(d.price), place: d.place.trim(), tare: num(d.tare) });
    } catch (err) { d.busy = false; d.err = this._owError(err); this._render(); return; }
    s.ow = null;
    s.owSaid = { id: d.id, text: d.move ? t.owMoved : t.owSaved };
    s.addMsg = "";
    await this._load();
  }
  async _owDelete(id, pack) {
    const s = this._s, t = this._t;
    if (!window.confirm(t.owDelAsk.replace("{x}", this._label(id)).replace("{g}", this._num(pack.grams)))) return;
    try {
      const r = await this._ws("own_pack_delete", { pack: pack.id });
      s.owSaid = { id, text: t.owDeleted, undo: r.undo };
    } catch (err) { this._failed(err); return; }
    s.ow = null;
    await this._load();
  }
  async _owUndo(undo) {
    const s = this._s;
    try { await this._ws("own_undo", { undo }); s.owSaid = null; s.cntSaid = ""; s.impMsg = this._t.owUndone; } catch (err) { this._failed(err); return; }
    await this._load();
  }
  // off the shelf: the packs go as well, so ask first
  async _owOff(id) {
    const s = this._s, t = this._t, g = this._ownPacks(id).reduce((n, p) => n + p.grams, 0);
    if (!window.confirm(t.owOffAsk.replace("{x}", this._label(id)).replace("{g}", this._num(g)))) { this._render(); return; }
    await this._setOwned([id], false);
    s.owSaid = { id, text: t.owOff.replace("{x}", this._label(id)), undo: s.data.own.undo?.id };
    this._render();
  }
  _owSaidHtml(here = "") {
    const x = this._s.owSaid, t = this._t;
    if (!x || (here ? x.id !== here : this._by[x.id]?.owned)) return "";
    return `<div class="undo" role="status"><span>${esc(x.text)}</span>${x.undo ? `<button class="btn sec" data-a="owUndo" data-v="${esc(x.undo)}"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button>` : ""}</div>`;
  }

  _placeList() { return `<datalist id="owplaces">${(this._s.data.own?.places || []).map((p) => `<option value="${esc(p)}"></option>`).join("")}</datalist>`; }
  _owForm() {
    const s = this._s, t = this._t, d = s.ow, n = (f, label, extra = "") => `<label><span>${esc(label)}</span><input type="text" inputmode="decimal" autocomplete="off" id="ow${f}" data-a="owf" data-f="${f}" maxlength="8" value="${esc(typeof d[f] === "number" ? this._plain(d[f]) : d[f])}" ${extra}></label>`;
    const place = `<label><span>${esc(d.move ? t.owWhere : t.owPlace)}</span><input type="text" id="owplace" data-a="owf" data-f="place" maxlength="40" list="owplaces" autocomplete="off" placeholder="${esc(t.owPlaceEg)}" value="${esc(d.place)}"></label>`;
    const buttons = `${d.err ? `<div class="warn" role="alert">${esc(d.err)}</div>` : ""}<div class="row"><button class="btn" data-a="owSave"><ha-icon icon="mdi:check"></ha-icon>${esc(d.move ? t.owMove : d.pack ? t.save : t.owAdd)}</button><button class="btn sec" data-a="owStop">${esc(d.pack || this._ownPacks(d.id).length ? t.cancel : t.owLater)}</button></div>`;
    if (d.move) return `<div class="owform" id="owform"><h3>${esc(t.owMoveTitle)}</h3><div class="owgrid">${n("grams", t.owHow)}${place}</div>${this._placeList()}${buttons}</div>`;
    const more = d.more ? `<div class="owgrid">${n("price", t.exPrice)}${place}${n("tare", t.owTare)}${d.pack ? "" : n("count", t.owCount)}</div>${this._placeList()}` : `<button class="link" data-a="owMore">${esc(t.owMore)}</button>`;
    return `<div class="owform" id="owform"><h3>${esc(d.pack ? t.owEdit : t.owNew)}</h3><div class="owgrid">${n("size", t.exPack)}${n("grams", t.owLeft, `placeholder="${esc(t.owFull)}"`)}</div>
      <label class="muted owopen"><input type="checkbox" data-a="owf" data-f="opened" ${d.opened ? "checked" : ""}> ${esc(t.owOpen)}</label>${d.opened ? `<label class="muted owopen">${esc(t.exOpened)} <input type="date" data-a="owf" data-f="opened" value="${esc(d.opened)}"></label>` : ""}${more}${buttons}</div>`;
  }
  _plain(v) { return String(v).replace(".", this._lang === "de" ? "," : "."); }

  // the packs of a tobacco on its card
  _ownBox(id) {
    const s = this._s, t = this._t, packs = this._ownPacks(id), on = s.ow?.id === id;
    if (!this._ownMode()) return "";
    const rows = packs.map((p) => {
      const at = `data-id="${esc(id)}" data-p="${esc(p.id)}"`, about = [p.opened ? t.pkOpen.replace("{d}", this._date(p.opened)) : "", p.place, p.price ? this._money(p.price) : ""].filter(Boolean).join(" · ");
      if (on && s.ow.pack === p.id) return this._owForm();
      const icon = (a, i, label) => `<button class="btn sec" data-a="${a}" ${at} aria-label="${esc(label)}" title="${esc(label)}"><ha-icon icon="${i}"></ha-icon></button>`;
      return `<div class="owrow"><span><b>${esc(this._num(p.grams, p.grams % 1 ? 1 : 0))} ${esc(t.g)}</b>${p.size ? ` ${esc(t.owOf.replace("{g}", this._num(p.size, p.size % 1 ? 1 : 0)))}` : ""}${about ? `<small>${esc(about)}</small>` : ""}</span>${icon("owEdit", "mdi:pencil-outline", t.owEdit)}${icon("owMove", "mdi:map-marker-right-outline", t.owMoveTitle)}${icon("owDel", "mdi:delete-outline", t.owDel)}</div>`;
    }).join("");
    return `<div class="owbox">${this._owSaidHtml(id)}${rows}${on && !s.ow.pack ? this._owForm() : `<button class="btn sec" data-a="owAdd" data-id="${esc(id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(packs.length ? t.owNew : t.owFirst)}</button>`}${packs.length || on ? "" : `<p class="muted">${esc(t.owHint)}</p>`}</div>`;
  }

  // ---- count what is there ----
  _countDone() {
    if (!this._s.cnt) { try { this._s.cnt = JSON.parse(localStorage.getItem(COUNT_KEY)) || {}; } catch { this._s.cnt = {}; } }
    return this._s.cnt;
  }
  _countKeep() { try { localStorage.setItem(COUNT_KEY, JSON.stringify(this._s.cnt || {})); } catch { /* storage is optional */ } }
  _countRows() {
    const out = [];
    for (const x of this._s.data.tobaccos) {
      if (!x.owned) continue;
      const packs = this._ownPacks(x.id);
      for (const p of packs) out.push({ key: p.id, id: x.id, p });
      if (!packs.length) out.push({ key: `t:${x.id}`, id: x.id, p: null });
    }
    const by = (r) => `${r.p?.place || "~"}|${this._label(r.id)}`;
    return out.sort((a, b) => by(a).localeCompare(by(b), this._lang, { numeric: true }));
  }
  _countNow(rows = this._countRows()) { const done = this._countDone(); return rows.find((r) => !(r.key in done)); }
  _countSet(key, value) { this._s.cnt = { ...this._countDone(), [key]: value }; this._s.cntSaid = ""; this._s.cntErr = ""; this._countKeep(); }
  _countAction(a) {
    const s = this._s, t = this._t, row = this._countNow(), done = this._countDone();
    const put = (grams) => this._countSet(row.key, { grams, was: row.p?.grams ?? null });
    if (a === "owcSame" && row) put(row.p ? row.p.grams : null);
    else if (a === "owcEmpty" && row) put(0);
    else if (a === "owcOther" && row) {
      const v = num(this.shadowRoot.getElementById("cntg")?.value), tare = num(this.shadowRoot.getElementById("cntt")?.value) || 0, g = v == null ? null : Math.round((v - tare) * 10) / 10;
      if (g == null || g < 0 || g > 5000) { s.cntErr = t.cntBad; this._render(); return; }
      put(g);
    }
    else if (a === "owcBack") { const keys = Object.keys(done); s.cnt = Object.fromEntries(Object.entries(done).filter(([k]) => k !== keys.at(-1))); s.cntEnd = false; this._countKeep(); }
    else if (a === "owcAgain") { s.cnt = {}; s.cntEnd = false; s.cntSaid = ""; this._countKeep(); }
    else if (a === "owcEnd") s.cntEnd = !s.cntEnd;
    else if (a === "owcBook") { this._countBook(); return; }
    this._render();
    window.scrollTo(0, 0);
  }
  // only what is different; a pack that is gone meanwhile is left out
  _countDiff() {
    const done = this._countDone();
    return this._countRows().filter((r) => done[r.key] && (r.p ? done[r.key].grams !== done[r.key].was : done[r.key].grams != null)).map((r) => ({ ...r, ...done[r.key] }));
  }
  async _countBook() {
    const s = this._s, t = this._t, diff = this._countDiff();
    if (!diff.length || s.cntBusy || !window.confirm(t.cntAsk.replace("{n}", diff.length))) return;
    s.cntBusy = true;
    try {
      await this._ws("own_count", { rows: diff.map((r) => (r.p ? { pack: r.p.id, grams: r.grams, was: r.was } : { tobacco: r.id, grams: r.grams })) });
      s.cnt = {}; s.cntEnd = false; s.cntSaid = t.cntDone; this._countKeep();
    } catch (err) { this._failed(err); }
    s.cntBusy = false;
    await this._load();
  }
  _renderCount() {
    const s = this._s, t = this._t, head = `${this._back()}<div class="ptitle"><h1>${esc(t.moreCount)}</h1><p class="sub">${esc(t.cntIntro)}</p></div>`;
    if (!this._ownMode()) return `${head}<div class="card"><p>${esc(t.cntLarder)}</p></div>`;
    const rows = this._countRows(), done = this._countDone(), n = rows.filter((r) => r.key in done).length, row = s.cntEnd ? null : this._countNow(rows), last = s.data.own.undo;
    const undo = last?.how === "count" && this._hoursAgo(last.ts) < 24 ? `<div class="undo" role="status"><span>${esc(s.cntSaid || t.cntLast)}</span><button class="btn sec" data-a="owUndo" data-v="${esc(last.id)}"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button></div>` : "";
    if (!rows.length) return `${head}${undo}<div class="card"><p>${esc(t.shelfHint)}</p></div>`;
    const back = n ? `<button class="btn sec" data-a="owcBack"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.cntBack)}</button>` : "";
    if (row) {
      const p = row.p;
      return `${head}${undo}<div class="card cnt" id="cnt"><div class="row sp"><span class="muted" role="status">${esc(t.cntAt.replace("{a}", n + 1).replace("{b}", rows.length))}</span>${n ? `<button class="btn sec" data-a="owcEnd">${esc(t.cntStop)}</button>` : ""}</div>
        <h2>${esc(this._label(row.id))}</h2><p>${p ? `<b>${esc(this._num(p.grams, p.grams % 1 ? 1 : 0))} ${esc(t.g)}</b>${p.size ? ` ${esc(t.owOf.replace("{g}", this._num(p.size, 0)))}` : ""}${p.place ? ` · ${esc(p.place)}` : ""}` : esc(t.cntOnly)}</p>
        <div class="cntacts"><button class="btn big" data-a="owcSame"><ha-icon icon="mdi:check"></ha-icon>${esc(p ? t.cntSame : t.cntLeave)}</button><button class="btn sec" data-a="owcEmpty"><ha-icon icon="mdi:package-variant-closed-remove"></ha-icon>${esc(t.cntEmpty)}</button></div>
        <h3>${esc(t.cntOther)}</h3><div class="owgrid"><label><span>${esc(t.cntWeight)}</span><input type="text" inputmode="decimal" autocomplete="off" id="cntg" maxlength="8"></label><label><span>${esc(t.owTare)}</span><input type="text" inputmode="decimal" autocomplete="off" id="cntt" maxlength="8" value="${esc(p?.tare ? this._plain(p.tare) : "")}"></label></div>
        <p class="muted">${esc(t.cntTare)}</p>${s.cntErr ? `<div class="warn" role="alert">${esc(s.cntErr)}</div>` : ""}<div class="row"><button class="btn sec" data-a="owcOther"><ha-icon icon="mdi:scale"></ha-icon>${esc(t.cntTake)}</button>${back}</div></div>`;
    }
    const diff = this._countDiff();
    return `${head}${undo}<div class="card" id="cntend"><h2>${esc(diff.length ? t.cntDiff : t.cntAll)}</h2><p class="muted">${esc(t.cntSum.replace("{a}", n).replace("{b}", rows.length))}</p>
      ${diff.map((r) => `<div class="statrow"><span class="n">${esc(this._label(r.id))}${r.p?.place ? `<br><span class="muted">${esc(r.p.place)}</span>` : ""}</span><span>${r.p ? `${esc(this._num(r.was))} → ` : ""}<b>${esc(this._num(r.grams))} ${esc(t.g)}</b></span></div>`).join("")}
      <div class="row" style="margin-top:12px">${diff.length ? `<button class="btn" data-a="owcBook"><ha-icon icon="mdi:check"></ha-icon>${esc(t.cntBook)}</button>` : ""}${n < rows.length ? `<button class="btn sec" data-a="owcEnd">${esc(t.cntGo)}</button>` : ""}${back}<button class="btn sec" data-a="owcAgain">${esc(t.cntAgain)}</button></div></div>`;
  }
};
