// Mixed, but not smoked yet: the finished mixes that wait, in a container or not. They share the code of the containers.
import { esc } from "./common.js";

export const ReadyPart = (Base) => class extends Base {
  _ready() { return (this._s.data.ready || []).filter((r) => r.content); }
  // nothing was deducted for it, although there is something to deduct from
  _unbooked(c) { return !c.booked && this._can("grams") && (!this._ownMode() || c.ids.some((id) => this._ownPacks(id).length)); }
  // everything a finished mix can be in
  _held() { return [...(this._s.data.boxes || []), ...(this._s.data.ready || [])]; }
  // the oldest one that waits for this mix
  _readyOf(key) { return this._ready().find((r) => r.content.key === key); }
  _isReady(id) { return (this._s.data.ready || []).some((r) => r.id === id); }
  _madeWhen(c) {
    const t = this._t, time = new Date(c.ts).toLocaleTimeString(this._lang === "de" ? "de-DE" : undefined, { hour: "2-digit", minute: "2-digit" }), days = this._daysSince(c.ts);
    return days === 0 ? t.rdToday.replace("{t}", time) : days === 1 ? t.rdDay1.replace("{t}", time) : t.rdDays.replace("{n}", days).replace("{d}", this._date(c.ts));
  }
  _daysSince(ts) { return Math.max(0, Math.round((new Date(this._today()) - new Date(new Date(ts).toLocaleDateString("sv-SE"))) / 86400e3)); }

  // ---- "Mixed": deducts after the question and remembers the mix; without grams it only remembers it ----
  async _mixedNow(only = false, batch = null) {
    const s = this._s, t = this._t;
    if (s.taking) return;
    if (!only && this._can("grams") && this._takeItems().length) { await this._takeGrams(false, true); return; }
    if (s.vd && !(await this._draftSave())) return;
    const key = this._curKey(), same = this._ready().filter((r) => r.content.key === key).at(-1), shares = s.shares || s.mix?.shares;
    if (!shares || (same && this._hoursAgo(same.content.ts) < 1 && !window.confirm(t.rdAgain))) return;
    s.taking = true; this._render();
    const r = await this._boxDo("ready_add", { ids: s.selected, shares, grams: batch?.grams || Number(this._amount()) || 20, key, ...(batch ? { batch: batch.batch } : {}) });
    s.taking = false;
    if (r) this._mixedDone(r.box, { title: t.rdDone, lines: [] });
    else { s.took = { key, title: s.bxNote.bad, lines: [] }; s.bxNote = null; }
    this._render();
    this.shadowRoot.getElementById("took")?.scrollIntoView({ block: "center" });
  }
  _mixedDone(id, note) { this._s.bxNote = null; this._s.took = { ...note, key: this._curKey(), booked: true, ready: id }; }
  // what comes next, right below "Mixed"
  _mixedNext(id) {
    const t = this._t, r = this._ready().find((x) => x.id === id), booked = r?.content.booked?.id && this._booking(r.content.key)?.id === r.content.booked.id;
    if (!r) return "";
    return `<p class="muted">${esc(t.rdNext)}</p>${this._readyActs(r)}${booked ? "" : `<button class="link" data-a="rdBack" data-id="${esc(id)}">${esc(t.tkUndo)}</button>`}`;
  }

  // ---- take one out of the list; whether the grams go back is a question ----
  _readyBooking(r) {
    const b = r.content?.booked && (this._s.data.bookings || []).find((x) => x.id === r.content.booked.id);
    return b && Math.abs(b.items.reduce((n, i) => n + i.grams, 0) - r.content.booked.grams) < 0.2 ? b : null; // a part of it may be in a container
  }
  async _readyBack(id) {
    const s = this._s, r = this._ready().find((x) => x.id === id), b = r && this._readyBooking(r);
    if (!b || s.taking) return;
    s.rdAsk = "";
    const ok = await this._undoBooking(b), note = s.took;
    s.took = null;
    s.bxNote = { box: "", text: note.title, lines: ok ? [] : note.lines.filter((x) => x.bad).map((x) => x.text) };
    await this._load();
  }

  _readyAction(a, el) {
    const s = this._s, id = el.dataset.id;
    if (a === "rdMix") this._mixedNow();
    else if (a === "rdOnly") this._mixedNow(true);
    else if (a === "rdOpen") { s.rdOn = this._readyOn() === id ? "none" : id; s.rdAsk = ""; this._render(); }
    else if (a === "rdTimer") this._timerOpen(`box:${id}`);
    else if (a === "rdBox") { const c = this._box(id)?.content; if (c) this._boxPut(c.ids, c.shares, c.grams, c.key, false, id); }
    else if (a === "rdAsk") { s.rdAsk = s.rdAsk === id ? "" : id; this._render(); }
    else if (a === "rdGrams") this._readyBack(id);
    else if (a === "rdDrop") { s.rdAsk = ""; this._boxEmpty(id, false, true); }
    else if (a === "rdBack") { s.took = null; this._boxDo("ready_drop", { ready_id: id }).then((r) => { if (r) this._render(); }); }
    else if (a === "rdPage") { Object.assign(s, { tab: "boxes", bxEdit: null, bxNote: null, bxOn: "" }); this._render(); window.scrollTo(0, 0); }
  }

  _readyActs(r) {
    const s = this._s, t = this._t, at = `data-id="${esc(r.id)}"`, off = s.bxBusy || s.taking ? "disabled" : "", free = this._isReady(r.id);
    const btn = (a, icon, label, cls = "sec") => `<button class="btn ${cls}" data-a="${a}" ${at} ${off}><ha-icon icon="${icon}"></ha-icon>${esc(label)}</button>`;
    const ask = s.rdAsk === r.id ? `<div class="why" id="rdask"><p style="margin:4px 0">${esc(this._readyBooking(r) ? t.rdDropQ : t.rdDropQ0)}</p><div class="row">
      ${this._readyBooking(r) ? btn("rdGrams", "mdi:undo", t.rdGramsBack) : ""}${btn("rdDrop", "mdi:close", t.rdDropOnly)}<button class="btn sec" data-a="rdAsk" ${at}>${esc(t.cancel)}</button></div></div>` : "";
    const take = this._unbooked(r.content) && s.took?.ready !== r.id ? `<div class="warn">${esc(t.bxUnbooked)}</div><div class="row">${btn("bxTake", "mdi:scale", t.bxTake)}</div>` : "";
    return `${this._btInfo(r)}${take}<div class="row rdacts">${btn("bxSmoke", "mdi:check-circle-outline", this._btSmokeText(r.content), "")}${btn("rdTimer", "mdi:timer-outline", t.moreTimer)}${free ? btn("rdBox", "mdi:archive-arrow-down-outline", t.bxMixBtn) : ""}${s.selected.length ? "" : btn("bxOpen", "mdi:tune-variant", t.tabMix)}${free ? btn("rdAsk", "mdi:delete-outline", t.rdRemove) : ""}</div>${this._btTools(r)}${ask}`;
  }

  // ---- the list: on the start page with the containers, on the page of the containers without them ----
  _readyOn() {
    const s = this._s, list = this._readyList;
    return s.rdOn || (list?.length === 1 ? list[0].id : "");
  }
  _readyCard(all) {
    const s = this._s, t = this._t, list = [...this._ready(), ...(all ? (s.data.boxes || []).filter((b) => b.content) : [])], n = s.bxNote, note = n && !n.bad && (!n.box || this._isReady(n.box) || (all && this._box(n.box)));
    this._readyList = list;
    const back = all ? "" : (s.data.ready || []).filter((r) => !r.content && r.last && r.id !== n?.box).map((r) => `<button class="link" data-a="bxUndo" data-id="${esc(r.id)}">${esc(t.rdPutBack.replace("{x}", this._boxMix(r.last.content)))}</button>`).join("");
    if (!list.length && !note && !back) return "";
    const rows = list.map((r) => {
      const c = r.content, on = this._readyOn() === r.id, known = this._colors(c.ids);
      return `<div class="rdrow ${on ? "open" : ""}"><button class="rdhead" data-a="rdOpen" data-id="${esc(r.id)}" aria-expanded="${on}"><span class="rddots" aria-hidden="true">${known.map((x) => `<i style="background:${x}"></i>`).join("")}</span>
        <span class="mxtext"><strong>${esc(this._boxMix(c))}</strong><small>${esc(`${this._num(c.grams, c.grams % 1 ? 1 : 0)} ${t.g}, ${r.name ? t.rdIn.replace("{b}", r.name) : this._madeWhen(c)}${on ? "" : this._btShort(c)}`)}</small></span><ha-icon icon="${on ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${on ? this._readyActs(r) : ""}</div>`;
    }).join("");
    return `<div class="card" id="ready">${list.length ? `<h2>${esc(t.rdTitle)}</h2>` : ""}${note ? this._boxNote(n) : ""}${rows}${back}</div>`;
  }
  // with a mix in the mixer one line leads to the list
  _readyLine() {
    const n = this._ready().length + (this._s.data.boxes || []).filter((b) => b.content).length;
    return n ? `<button class="link rdline" data-a="rdPage">${esc(n === 1 ? this._t.rdOne : this._t.rdMany.replace("{n}", n))}</button>` : "";
  }
};
