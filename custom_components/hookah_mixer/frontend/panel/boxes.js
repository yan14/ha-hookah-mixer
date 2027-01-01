// Containers for finished pods: what is in which one, and since when. An NFC tag opens the right one.
import { esc } from "./common.js";
import { hasCamera } from "./scanner.js";

export const BoxesPart = (Base) => class extends Base {
  _box(id) { return this._held().find((b) => b.id === id); }
  _boxMix(c) { return c.name || c.ids.map((id) => this._label(id)).join(" + "); }
  _boxGrams(c) { return c.shares.map((x) => Math.round(x * c.grams) / 100); }
  _boxErr(err) {
    const t = this._t, known = { full: t.bxFull, name_taken: t.bxNameTaken, no_name: t.bxNoName, tag_taken: t.bxTagTaken, too_many: t.bxTooMany, nothing: t.bxNothing, empty: t.bxNothing, too_many_ready: t.rdTooMany };
    return known[err?.code] || `${t.saveErr} ${err?.message || ""}`.trim();
  }

  // a command that changes a container; the answer brings the containers and the mixes
  async _boxDo(type, extra) {
    const s = this._s;
    try {
      const r = await this._ws(type, extra);
      Object.assign(s.data, { boxes: r.boxes, ready: r.ready, mixes: r.mixes, bookings: r.bookings });
      return r;
    } catch (err) { s.bxNote = { bad: this._boxErr(err) }; this._render(); return null; }
  }

  // ---- put a mix in: from the mixer, the planned evening or the travel bag ----
  _boxLeft(b) {
    const inside = this._held().reduce((n, x) => n + (x.content?.booked?.id === b.id ? x.content.booked.grams : 0), 0);
    const smoked = (this._s.data.mixes.find((m) => m.key === b.key)?.diary || []).reduce((n, e) => n + (e.later && e.booked?.id === b.id ? e.booked.grams : 0), 0);
    return Math.round((b.items.reduce((n, i) => n + i.grams, 0) - inside - smoked) * 10) / 10;
  }
  // a mix that is ready comes from there, with what was deducted for it
  _boxPut(ids, shares, grams, key, deducted = false, ready = "") {
    const s = this._s, item = ready ? this._box(ready) : this._readyOf(key);
    if (item) {
      const c = item.content;
      s.bxPut = { ids: c.ids, shares: c.shares, grams: Math.min(grams, c.grams), key: c.key, ready: item.id, deducted: !!c.booked };
      Object.assign(s, { tab: "boxes", bxEdit: null, bxNote: null, bxOn: "" });
      this._render();
      window.scrollTo(0, 0);
      return;
    }
    const b = this._booking(key), left = b && this._hoursAgo(b.ts) < 24 ? this._boxLeft(b) : 0;
    s.bxPut = { ids: [...ids], shares: [...shares], grams: Math.round((left > 0.5 ? Math.min(grams, left) : grams) * 10) / 10, key, booking: left > 0.5 ? b.id : "", deducted: !b && deducted };
    Object.assign(s, { tab: "boxes", bxEdit: null, bxNote: null, bxOn: "" });
    this._render();
    window.scrollTo(0, 0);
  }
  async _boxFromMixer() {
    const s = this._s;
    if (s.vd && !(await this._draftSave())) return;
    const key = this._curKey(), r = s.rounds[0];
    this._boxPut(s.selected, s.shares || s.mix.shares, Math.min(this._amount(), Number(r?.g) || this._amount()), key, !!(s.took?.key === key && s.took.booked && !s.took.entry));
  }
  async _boxFill(id) {
    const s = this._s, t = this._t, p = s.bxPut, b = this._box(id);
    if (!p || !b || s.bxBusy) return;
    if (b.content && !window.confirm(t.bxReplaceQ.replace("{b}", b.name).replace("{x}", this._boxMix(b.content)))) return;
    s.bxBusy = true;
    const r = p.ready ? await this._boxDo("ready_to_box", { ready_id: p.ready, box_id: id, grams: p.grams, ...(b.content ? { replace: true } : {}) }) : await this._boxDo("box_fill", { box_id: id, ids: p.ids, shares: p.shares, grams: p.grams, key: p.key, ...(p.booking ? { booking: p.booking } : {}), ...(p.deducted ? { deducted: true } : {}), ...(b.content ? { replace: true } : {}) });
    s.bxBusy = false;
    if (!r) return;
    const c = this._box(id).content, rest = (s.data.bookings || []).find((x) => x.id === p.booking), more = p.ready && this._box(p.ready)?.content, left = more ? more.grams : rest ? this._boxLeft(rest) : 0;
    s.bxPut = null; s.bxOn = id;
    s.bxNote = { box: id, text: t.bxIn.replace("{b}", b.name), undo: !!b.content, next: left > 0.5 ? { ...p, key: c.key, grams: Math.min(p.grams, left) } : null };
    this._render();
    this._boxShow(id);
  }

  // deduct what is in there afterwards, always after a question
  async _boxTake(id) {
    const s = this._s, t = this._t, c = this._box(id)?.content;
    if (!c || s.bxBusy || !this._can("grams")) return;
    const grams = this._boxGrams(c), items = c.ids.map((x, i) => ({ tobacco_id: x, grams: Math.round(grams[i] * 10) / 10 })).filter((x) => x.grams > 0);
    if (!window.confirm(`${t.tkAsk}\n\n${items.map((x) => `${this._label(x.tobacco_id)}: ${this._num(x.grams)} ${t.g}`).join("\n")}\n\n${this._can("undo") ? t.tkCanUndo : t.tkNoUndo}`)) return;
    s.bxBusy = true; this._render();
    try {
      const r = await this._ws("take_grams", { items, key: c.key, for_box: true }), got = r.results.reduce((n, x) => n + x.taken, 0);
      const bad = r.results.filter((x) => x.error || x.short > 0).map((x) => `${this._label(x.id)}: ${x.error || `${t.tkShort} ${this._num(x.short)} ${t.g}`}`);
      if (got > 0) await this._boxDo("box_book", { box_id: id, ...(r.booking ? { booking: r.booking } : { deducted: true }) });
      s.bxNote = { box: id, text: got > 0 ? t.tkDone : t.tkNothing, lines: bad };
    } catch (err) { s.bxNote = { bad: `${t.usedUpErr}: ${err?.message || ""}` }; }
    s.bxBusy = false;
    await this._load();
  }

  async _boxEmpty(id, smoked, sure = false, grams = 0) {
    const s = this._s, t = this._t, b = this._box(id), c = b?.content;
    if (!c || s.bxBusy) return;
    if (!smoked && !sure && !window.confirm(t.bxEmptyQ.replace("{b}", b.name).replace("{x}", this._boxMix(c)))) return;
    s.bxBusy = true;
    const r = await this._boxDo("box_empty", { box_id: id, smoked, ...(grams ? { grams } : {}) });
    s.bxBusy = false;
    if (!r) return;
    s.bxOn = id; s.rdAsk = s.btAsk = "";
    const left = this._box(id).content;
    if (s.took?.ready === id) s.took = null;
    s.bxNote = { box: id, text: smoked && left ? this._t.btSmoked.replace("{n}", left.bowl ? this._btBowls(this._btLeft(left)) : t.btLeftG.replace("{g}", this._num(left.grams))) : (b.name ? (smoked ? t.bxSmoked : t.bxEmptied) : smoked ? t.rdSmoked : t.rdDropped).replace("{b}", b.name).replace("{x}", this._boxMix(c)), undo: true, key: smoked ? this._box(id).last?.content.key || "" : "" };
    if (s.bxNote.key) this._smokedNow(s.bxNote.key);
    this._render();
    this._boxShow(id);
  }
  async _boxUndo(id) {
    const s = this._s, t = this._t, last = this._box(id)?.last, m = last && s.data.mixes.find((x) => x.key === last.content.key), e = m?.diary.find((x) => x.ts === last.entry);
    if (e && this._diaryLines(e).length && !window.confirm(t.bxUndoQ)) return;
    if (!(await this._boxDo("box_undo", { box_id: id }))) return;
    s.smoked = "";
    s.bxNote = { box: id, text: t.bxUndone };
    this._render();
  }

  // ---- add, change, delete ----
  async _boxSave() {
    const s = this._s, d = s.bxEdit;
    if (!d || s.bxBusy) return;
    s.bxBusy = true;
    let r = null;
    try {
      r = await this._ws("box_save", { ...(d.id ? { box_id: d.id } : {}), name: d.name.trim(), place: d.place.trim(), tag: d.tag });
      Object.assign(s.data, { boxes: r.boxes });
    } catch (err) { d.msg = this._boxErr(err); }
    s.bxBusy = false;
    if (r) {
      if (d.tag && d.fresh) await this._tagName(d.tag, d.name.trim());
      s.bxEdit = null; s.bxOn = r.box; s.bxNote = null;
    }
    this._render();
    if (r && !s.bxPut) this._boxShow(r.box);
  }
  async _boxDelete() {
    const s = this._s, d = s.bxEdit, b = this._box(d?.id);
    if (!b || !window.confirm((b.content ? this._t.bxDelFullQ : this._t.bxDelQ).replace("{b}", b.name))) return;
    if (await this._boxDo("box_delete", { box_id: b.id })) { s.bxEdit = null; s.bxNote = null; this._render(); }
  }
  // a tag with a name belongs to something: Larder then does not ask what it is for
  async _tagName(tag, name) {
    try {
      const known = (await this._hass.callWS({ type: "tag/list" })).find((x) => x.id === tag);
      if (known && !known.name) await this._hass.callWS({ type: "tag/update", tag_id: tag, name: `Mixmaker: ${name}` });
    } catch { /* only for the list of tags in Home Assistant */ }
  }

  // ---- a tag was scanned somewhere ----
  _tagScanned(d) {
    const s = this._s, t = this._t, e = s.bxEdit;
    if (!s.data || document.visibilityState === "hidden") return;
    if (e && s.tab === "boxes") {
      if (d.box && d.box !== e.id) e.msg = t.bxTagOther.replace("{b}", this._box(d.box)?.name || "");
      else if (d.box) e.msg = t.bxTagSame;
      else if (d.larder) e.msg = t.bxTagLarder;
      else if (d.name && !window.confirm(t.bxTagNamed.replace("{x}", d.name))) return;
      else { e.tag = d.tag; e.fresh = true; e.msg = ""; }
      this._render();
      return;
    }
    if (s.bxPut && s.tab === "boxes") {
      if (d.box) this._boxFill(d.box);
      else { s.bxNote = { bad: d.larder ? t.bxTagLarder : t.bxTagNew }; this._render(); }
      return;
    }
    if (!d.box || this._busyEditing()) return;
    if (/Home ?Assistant/i.test(navigator.userAgent)) this._ws("box_seen").catch(() => {});
    this._boxOpen(d.box);
  }
  _boxOpen(id) {
    const s = this._s;
    if (!this._box(id)) return;
    Object.assign(s, { tab: "boxes", bxOn: id, bxEdit: null, bxNote: null, editing: null, imp: null });
    this._render();
    this._boxShow(id);
  }
  _boxShow(id) { (this.shadowRoot.getElementById(`box-${id}`) || this.shadowRoot.getElementById("bxnote"))?.scrollIntoView({ block: "center" }); }

  _boxAction(a, el) {
    const s = this._s, id = el.dataset.id;
    if (a === "bxMix") this._boxFromMixer();
    else if (a === "bxEv") { const b = s.ev.bowls[Number(el.dataset.i)]; if (b) this._boxPut(b.ids, b.shares, s.ev.pg, this._mixKey(b.ids)); }
    else if (a === "bxBag") { const m = s.data.mixes.find((x) => x.key === el.dataset.k); if (m) this._boxPut(m.ids, m.shares || m.ids.map(() => 100 / m.ids.length), Number(s.bag?.bowl_g || s.data.bag.bowl_g || s.data.bowl_g) || 20, m.key); }
    else if (a === "bxFill") this._boxFill(id);
    else if (a === "bxStop") { s.bxPut = null; s.bxNote = null; this._render(); }
    else if (a === "bxNext") { s.bxPut = s.bxNote?.next; s.bxNote = null; this._render(); window.scrollTo(0, 0); }
    else if (a === "bxTake") this._boxTake(id);
    else if (a === "bxSmoke") this._boxEmpty(id, true);
    else if (a === "bxEmpty") this._boxEmpty(id, false);
    else if (a === "bxUndo") this._boxUndo(id);
    else if (a === "bxOpen") { const c = this._box(id)?.content; if (c) this._boxToMixer(c); }
    else if (a === "bxNew") { s.bxEdit = { id: "", name: "", place: "", tag: "" }; s.bxNote = null; this._render(); this.shadowRoot.getElementById("bxname")?.focus(); }
    else if (a === "bxEdit") { const b = this._box(id); if (b) { s.bxEdit = { id, name: b.name, place: b.place, tag: b.tag }; s.bxNote = null; this._render(); window.scrollTo(0, 0); } }
    else if (a === "bxCancel") { s.bxEdit = null; this._render(); }
    else if (a === "bxSave") this._boxSave();
    else if (a === "bxDelete") this._boxDelete();
    else if (a === "bxUnlink") { Object.assign(s.bxEdit, { tag: "", fresh: false, msg: "" }); this._render(); }
    else if (a === "bxHow") { s.bxHow = !s.bxHow; this._render(); }
  }
  _boxToMixer(c) {
    const s = this._s;
    if (!c.ids.every((id) => this._by[id])) return;
    const m = s.data.mixes.find((x) => x.key === c.key);
    Object.assign(s, { locks: null, vd: null, varKey: m?.variant ? m.key : "", selected: [...c.ids], shares: [...c.shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, base: null });
    this._setTotal(c.bowl || c.grams);
    this._refresh();
    window.scrollTo(0, 0);
  }

  // ---- the page ----
  _boxForm() {
    const s = this._s, t = this._t, d = s.bxEdit, places = new Set((s.data.boxes || []).map((b) => b.place).filter(Boolean));
    for (const a of s.data.larder.areas) if (a.name) for (const p of a.compartments.length ? a.compartments.map((c) => `${a.name}, ${c}`) : [a.name]) places.add(p);
    const tag = !s.data.tags ? "" : `<div class="setrow"><span>${esc(t.bxTag)}<small>${esc(d.tag ? t.bxTagOn : t.bxTagHint)}</small></span>${d.tag ? `<button class="btn sec" data-a="bxUnlink"><ha-icon icon="mdi:close"></ha-icon>${esc(t.bxUnlink)}</button>` : `<ha-icon icon="mdi:nfc-variant"></ha-icon>`}</div>`;
    return `<div class="card" id="bxform"><h2>${esc(d.id ? t.bxEditTitle : t.bxNew)}</h2>
      <label class="setrow"><span>${esc(t.bxName)}</span><input type="text" id="bxname" maxlength="40" placeholder="${esc(t.bxNameEg)}" value="${esc(d.name)}"></label>
      <label class="setrow"><span>${esc(t.bxPlace)}</span><input type="text" id="bxplace" maxlength="80" list="bxplaces" value="${esc(d.place)}"></label>
      <datalist id="bxplaces">${[...places].map((x) => `<option value="${esc(x)}"></option>`).join("")}</datalist>${tag}
      ${d.msg ? `<div class="warn" role="alert">${esc(d.msg)}</div>` : ""}
      <div class="row" style="margin-top:14px"><button class="btn" data-a="bxSave"><ha-icon icon="mdi:check"></ha-icon>${esc(t.save)}</button><button class="btn sec" data-a="bxCancel">${esc(t.cancel)}</button>
        ${d.id ? `<button class="btn sec" data-a="lbOpen" data-id="${esc(d.id)}"><ha-icon icon="mdi:label-outline"></ha-icon>${esc(t.lbPrintOne)}</button><button class="btn sec" data-a="bxDelete"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.bxDelete)}</button>` : ""}</div></div>`;
  }

  _boxNote(n) {
    const s = this._s, t = this._t, m = n.key && s.smoked === n.key ? s.data.mixes.find((x) => x.key === n.key) : null;
    return `<div class="okmsg" role="status" id="bxnote"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span>${esc(n.text)}</span></div>${this._lines((n.lines || []).map((text) => ({ bad: true, text })))}
      <div class="row">${n.undo && this._box(n.box)?.last ? `<button class="btn sec" data-a="bxUndo" data-id="${esc(n.box)}"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button>` : ""}${n.next ? `<button class="btn sec" data-a="bxNext"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.bxNext.replace("{g}", this._num(n.next.grams, n.next.grams % 1 ? 1 : 0)))}</button>` : ""}</div>
      ${m && this._fillsBooked(m) ? `<div class="how"><h3>${esc(t.smHow)}</h3>${this._diaryForm(m)}</div>` : n.key && s.dDone === n.key ? `<div class="okmsg" role="status">${esc(t.dDone)}</div>` : ""}`;
  }

  _boxCard(b) {
    const s = this._s, t = this._t, c = b.content, put = s.bxPut, off = s.bxBusy ? "disabled" : "", at = `data-id="${esc(b.id)}"`, n = s.bxNote?.box === b.id ? s.bxNote : null;
    const head = `<div class="bxtop"><span class="bxpic ${c ? "full" : ""}" aria-hidden="true"><ha-icon icon="${c ? "mdi:archive" : "mdi:archive-outline"}"></ha-icon></span><div class="evh"><h2>${esc(b.name)}</h2>${b.place ? `<span class="muted"><ha-icon icon="mdi:map-marker-outline"></ha-icon>${esc(b.place)}</span>` : ""}</div>
      ${b.tag && s.data.tags ? `<ha-icon icon="mdi:nfc-variant" title="${esc(t.bxTagOn)}"></ha-icon>` : ""}<button class="btn sec" data-a="bxEdit" ${at} aria-label="${esc(`${b.name}: ${t.edit}`)}" title="${esc(t.edit)}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>`;
    const fill = put ? `<div class="row"><button class="btn ${c ? "sec" : ""}" data-a="bxFill" ${at} ${off}><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(c ? t.bxReplace : t.bxHere)}</button></div>` : "";
    if (!c) return `<div class="card bx ${s.bxOn === b.id ? "on" : ""}" id="box-${esc(b.id)}">${head}<p class="muted">${esc(t.bxIsEmpty)}</p>${n ? this._boxNote(n) : !put && b.last ? `<button class="link" data-a="bxUndo" ${at}>${esc(t.bxPutBack.replace("{x}", this._boxMix(b.last.content)))}</button>` : ""}${fill}</div>`;
    const grams = this._boxGrams(c), days = this._daysSince(c.ts), colors = this._colors(c.ids);
    const since = `${t.bxFilled} ${this._date(c.ts)}, ${days === 0 ? t.bxToday : days === 1 ? t.bxDay1 : t.bxDays.replace("{n}", days)}`;
    return `<div class="card bx ${s.bxOn === b.id ? "on" : ""}" id="box-${esc(b.id)}">${head}
      <strong class="bxmix">${esc(this._boxMix(c))}</strong>
      ${c.ids.map((id, i) => `<div class="cl"><i style="background:${colors[i]}"></i><span>${esc(this._label(id))}</span><b>${esc(this._num(grams[i]))} ${esc(t.g)}</b></div>`).join("")}
      <p class="muted">${esc(since)} · ${esc(this._num(c.grams, c.grams % 1 ? 1 : 0))} ${esc(t.g)}</p>
      ${this._btInfo(b)}
      ${this._unbooked(c) ? `<div class="warn">${esc(t.bxUnbooked)}</div><div class="row"><button class="btn sec" data-a="bxTake" ${at} ${off}><ha-icon icon="mdi:scale"></ha-icon>${esc(t.bxTake)}</button></div>` : ""}
      ${n ? this._boxNote(n) : ""}
      ${put ? fill : `<div class="row bxacts"><button class="btn" data-a="bxSmoke" ${at} ${off}><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(this._btSmokeText(c))}</button>
        <button class="btn sec" data-a="rdTimer" ${at} ${off}><ha-icon icon="mdi:timer-outline"></ha-icon>${esc(t.moreTimer)}</button>
        ${c.ids.every((id) => this._by[id]) ? `<button class="btn sec" data-a="bxOpen" ${at}><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.tabMix)}</button>` : ""}
        <button class="btn sec" data-a="bxEmpty" ${at} ${off} title="${esc(t.bxEmptyHint)}"><ha-icon icon="mdi:archive-off-outline"></ha-icon>${esc(t.bxEmpty)}</button></div>${this._btTools(b)}`}</div>`;
  }

  _renderBoxes() {
    const s = this._s, t = this._t, list = s.data.boxes || [], p = s.bxPut, full = list.filter((b) => b.content).length;
    const put = p ? `<div class="card hero bxput"><h2>${esc(t.bxPutTitle)}</h2><strong>${esc(this._boxMix({ ids: p.ids, name: s.data.mixes.find((m) => m.key === p.key)?.name }))}</strong>
        <label class="setrow"><span>${esc(t.bxGrams)}</span><span class="row" style="flex-wrap:nowrap"><input type="number" id="bxg" min="0.5" max="500" step="0.5" value="${esc(p.grams)}"> ${esc(t.g)}</span></label>
        <p class="muted">${esc(p.booking || p.deducted ? t.bxBooked : this._can("grams") ? t.bxNotBooked : t.bxNoBook)}</p>
        <p>${esc(list.length ? (s.data.tags && list.some((b) => b.tag) ? t.bxPickScan : t.bxPick) : t.bxFirst)}</p>
        <button class="btn sec" data-a="bxStop">${esc(t.cancel)}</button></div>` : "";
    const nfc = s.data.tags ? `<div class="card"><label class="setrow"><span>${esc(t.bxNotify)}<small>${esc(t.bxNotifyHint)}</small></span><input type="checkbox" id="bxnotify" ${s.data.box_notify ? "checked" : ""}></label>
        <button class="fold" data-a="bxHow" aria-expanded="${!!s.bxHow}"><span><b>${esc(t.bxHowTitle)}</b></span><ha-icon icon="${s.bxHow ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${s.bxHow ? `<ol class="bxhow">${[t.bxHow1, t.bxHow2, t.bxHow3].map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}</div>` : "";
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreBoxes)}</h1><p class="sub">${esc(list.length ? t.bxCount.replace("{n}", full).replace("{m}", list.length) : t.bxIntro)}</p></div>
      ${s.bxNote?.bad ? `<div class="card"><div class="warn" role="alert">${esc(s.bxNote.bad)}</div></div>` : ""}${put}
      ${s.bxEdit ? this._boxForm() : `<div class="row" style="margin-bottom:14px"><button class="btn ${list.length ? "sec" : ""}" data-a="bxNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.bxNew)}</button>${list.length ? `${hasCamera() ? `<button class="btn sec" data-a="scanLive"><ha-icon icon="mdi:qrcode-scan"></ha-icon>${esc(t.lbScan)}</button>` : `<button class="btn sec" data-a="scanPick"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.scanPick)}</button><input type="file" id="scanfile" accept="image/*" hidden>`}<button class="btn sec" data-a="lbOpen"><ha-icon icon="mdi:label-outline"></ha-icon>${esc(t.moreLabels)}</button>` : ""}</div>`}${put ? "" : this._readyCard(false)}
      <div class="bxlist">${list.map((b) => this._boxCard(b)).join("")}</div>${nfc}`;
  }
};
