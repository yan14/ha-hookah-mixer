// Bookings in Larder: always after a question.
import { esc } from "./common.js";

export const StockPart = (Base) => class extends Base {
  async _usedUp(id) {
    const s = this._s, t = this._t, x = this._by[id];
    if (!x) return;
    const larder = s.data.larder.status === "ok";
    if (!window.confirm((larder ? t.usedUpAskLarder : t.usedUpAskOwn).replace("{n}", this._label(id)))) return;
    try {
      await this._ws("used_up", { tobacco_id: id });
      s.impMsg = `${this._label(id)}: ${t.usedUpDone}`;
    } catch (err) { s.impMsg = `${t.usedUpErr}: ${err?.message || ""}`.trim(); }
    await this._load();
    if (s.cardMore === id) this._loadHist(id);
  }

  async _opened(id) {
    const s = this._s, t = this._t;
    const larder = (s.data.larder.features || []).includes("open");
    if (!window.confirm((larder ? t.opAskLarder : t.opAskOwn).replace("{n}", this._label(id)))) return;
    try {
      const r = await this._ws("opened", { tobacco_id: id });
      s.impMsg = `${this._label(id)}: ${r.already_open ? t.opAlready : r.source === "larder" ? `${t.opDone}${r.area ? ` (${r.area})` : ""}` : t.opOwn}`;
    } catch (err) { s.impMsg = `${t.usedUpErr}: ${err?.message || ""}`.trim(); }
    await this._load();
    if (s.cardMore === id) this._loadHist(id);
  }

  // ---- deduct the grams of the mix in Larder: only on a confirmed click ----
  _takeItems() {
    const s = this._s;
    return s.grams ? s.selected.map((id, i) => ({ tobacco_id: id, grams: s.grams[i] })).filter((x) => x.grams > 0) : [];
  }

  _can(f) { return this._s.data.larder.status === "ok" && (this._s.data.larder.features || []).includes(f); }
  _hoursAgo(ts) { return (Date.now() - new Date(ts).getTime()) / 3600000; }
  // the latest deduction of a mix that Larder can still take back
  _booking(key) { return (this._s.data.bookings || []).find((b) => b.key === key); }
  _bookingText(text, b) { return text.replace("{d}", this._date(b.ts)).replace("{g}", this._num(b.items.reduce((n, i) => n + i.grams, 0))); }
  _lines(rows) { return rows.map((x) => `<div class="${x.bad ? "warn" : ""}">${esc(x.text)}</div>`).join(""); }

  // one button for "smoked": deducts after a question and writes the diary; without Larder it only writes the diary
  _takeBar() {
    const s = this._s, t = this._t, L = s.data.larder.status === "ok", can = this._can("grams") && !!this._takeItems().length;
    const key = this._curKey(), b = this._booking(key), m = this._mixEntry(s.selected), note = s.took && s.took.key === key ? s.took : null, off = s.taking ? "disabled" : "";
    return `<div class="row" style="margin:12px 0 0"><button class="btn" data-a="smoke" title="${esc(can ? t.smHint : t.smHintOwn)}" ${off}><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(t.smBtn)}</button>
        ${can ? `<button class="btn sec" data-a="takeGrams" title="${esc(t.tkHint)}" ${off}><ha-icon icon="mdi:scale"></ha-icon>${esc(t.tkBtn)}</button>` : ""}
        <button class="btn sec" data-a="bxMix" title="${esc(t.bxMixHint)}" ${off}><ha-icon icon="mdi:archive-arrow-down-outline"></ha-icon>${esc(t.bxMixBtn)}</button>
        ${can && this._can("strict") && this._can("undo") ? `<label class="muted" title="${esc(t.tkStrictHint)}"><input type="checkbox" id="tkstrict" ${s.strict ? "checked" : ""}> ${esc(t.tkStrict)}</label>` : ""}</div>
      ${L && !this._can("grams") ? `<p class="muted" style="margin:8px 0 0">${esc(t.tkOld)}</p>` : ""}
      ${note ? `<div class="why" id="took">${note.booked ? `<div class="glad"><ha-icon icon="mdi:check-circle-outline"></ha-icon><strong>${esc(note.title)}</strong></div>` : `<b>${esc(note.title)}</b>`}${this._lines(note.lines)}
        ${note.only ? `<button class="btn sec" style="margin-top:8px" data-a="smokeOnly"><ha-icon icon="mdi:notebook-plus-outline"></ha-icon>${esc(t.smOnly)}</button>` : ""}
        ${note.entry ? `<button class="btn sec" style="margin-top:8px" data-a="smokeUndo"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button>` : ""}
        ${s.smoked === key && m && this._fillsBooked(m) ? `<div class="how"><h3>${esc(t.smHow)}</h3>${this._diaryForm(m)}</div>` : s.dDone === key ? `<div class="okmsg" role="status">${esc(t.dDone)}</div>` : ""}</div>` : ""}
      ${b ? `<div class="row" id="booked" style="margin:4px 0 0"><span class="muted">${esc(this._bookingText(t.tkBooked, b))}</span><button class="btn sec" data-a="undoTake" data-v="${esc(b.id)}" ${off}><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button></div>` : ""}`;
  }

  async _smokeMix(only = false) {
    const s = this._s, t = this._t;
    if (s.taking) return;
    if (!only && this._can("grams") && this._takeItems().length) { await this._takeGrams(true); return; }
    if (s.vd && !(await this._draftSave())) return;
    const key = this._curKey(), m = (s.data.mixes || []).find((x) => x.key === key), last = (m?.diary || []).at(-1);
    if (last && this._hoursAgo(last.ts) < 6 && !window.confirm(t.smAgain)) return;
    s.taking = true; this._render();
    try {
      if (!m || m.suggested || this._changed(m)) await this._ws("mix_save", { ids: s.selected, key, ...(s.shares?.length === s.selected.length ? { shares: s.shares } : {}), ...(this._amount() ? { total_g: Number(this._amount()) } : {}) });
      const r = await this._ws("diary_add", { key, smoked: true });
      this._smokedNow(key);
      s.took = { key, booked: true, title: t.smDone, lines: [], entry: r.mix.diary.at(-1).ts };
      await this._fetchMixes();
    } catch (err) { this._failed(err); }
    s.taking = false;
    this._render();
    this.shadowRoot.getElementById("took")?.scrollIntoView({ block: "center" });
  }
  // then the diary asks how it was
  _smokedNow(key) { const s = this._s; s.smoked = key; s.dDone = ""; s.dMore[key] = false; s.dd[key] = this._diaryDraft(); }
  async _smokeUndo() {
    const s = this._s, x = s.took;
    if (!x?.entry) return;
    s.took = null; s.smoked = "";
    await this._diaryDel(x.key, x.entry);
  }

  async _takeGrams(diary = false) {
    const s = this._s, t = this._t, items = this._takeItems();
    let key = this._curKey();
    if (s.taking || !items.length) return;
    const last = this._booking(key), strict = !!s.strict && this._can("strict") && this._can("undo");
    const again = (s.took && s.took.key === key && s.took.booked) || (last && this._hoursAgo(last.ts) < 1) ? `${t.tkAgain}\n\n` : "";
    const list = items.map((x) => `${this._label(x.tobacco_id)}: ${this._num(x.grams)} ${t.g}`).join("\n");
    if (!window.confirm(`${again}${t.tkAsk}\n\n${list}\n\n${strict ? `${t.tkStrictHint} ` : ""}${this._can("undo") ? t.tkCanUndo : t.tkNoUndo}`)) return;
    if (s.vd && !this._draftSame() && (await this._draftSave())) key = this._curKey(); // smoked now, so it is a mix of its own
    s.taking = true; this._render();
    try {
      const r = await this._ws("take_grams", { items, key, ...(strict ? { strict } : {}), ...(diary ? { diary: true } : {}) });
      const rows = r.nothing_booked ? r.results.filter((x) => x.error) : r.results;
      s.took = { key, booked: !r.nothing_booked && r.results.some((x) => x.taken > 0), title: r.nothing_booked ? t.tkNothing : t.tkDone, lines: rows.map((x) => ({
        bad: !!x.error || x.short > 0,
        text: `${this._label(x.id)}: ${r.nothing_booked ? x.error : `${this._num(x.taken)} ${t.g}${x.short > 0 ? ` (${t.tkShort} ${this._num(x.short)} ${t.g})` : ""}${x.error ? ` · ${x.error}` : ""}`}`,
      })) };
      if (r.diary) { s.took.lines.push({ bad: false, text: t.tkDiaryDone }); this._smokedNow(key); }
      else if (diary && !s.took.booked) s.took.only = true;
    } catch (err) { s.took = { key, title: t.usedUpErr, lines: [{ bad: true, text: err?.message || "" }] }; }
    s.taking = false;
    await this._load();
    this.shadowRoot.getElementById("took")?.scrollIntoView({ block: "center" });
  }

  // put a deduction back; returns true when Larder took all of it back
  async _undoBooking(b) {
    const s = this._s, t = this._t;
    let ok = false;
    s.smoked = "";
    s.taking = true; this._render();
    try {
      const r = await this._ws("undo_take", { booking: b.id });
      ok = r.results.every((x) => !x.error);
      s.took = { key: b.key, title: t.tkUndone, lines: r.results.map((x) => ({ bad: !!x.error, text: `${this._label(x.id)}: ${this._num(x.grams)} ${t.g}${x.error ? ` · ${x.error}` : ""}` })) };
      if (!ok && s.discAsk) s.took.title = t.daUndoErr;
    } catch (err) { s.took = { key: b.key, title: t.usedUpErr, lines: [{ bad: true, text: err?.message || "" }] }; }
    s.taking = false;
    return ok;
  }

  async _undoTake(id) {
    const t = this._t, b = (this._s.data.bookings || []).find((x) => x.id === id);
    if (!b || this._s.taking) return;
    const list = b.items.map((x) => `${this._label(x.id)}: ${this._num(x.grams)} ${t.g}`).join("\n");
    if (!window.confirm(`${t.tkUndoAsk}\n\n${list}`)) return;
    await this._undoBooking(b);
    await this._load();
  }
};
