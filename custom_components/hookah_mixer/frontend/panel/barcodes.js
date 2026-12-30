// Barcodes: read a list, recognise a pack, assign one by hand.
import { esc } from "./common.js";
import { parseImport } from "./import-files.js";

const digits = (v) => String(v || "").replace(/[\s-]/g, "");

export const BarcodesPart = (Base) => class extends Base {
  _isCode(q) { return /^\d{8}$|^\d{12,14}$/.test(digits(q)); }
  _codesOf(id) { return (this._s.data.eans || {})[id] || []; }

  // what the server says about a code, in the words of the dashboard
  _codeError(err) {
    const t = this._t, [, kind, what] = /^(invalid|taken|elsewhere):(.*)$/.exec(err?.message || "") || [];
    return kind ? t[`bc_${kind}`].replace("{x}", what) : `${t.saveErr} ${err?.message || ""}`.trim();
  }

  // ---- the list ----
  async _codesFile(file) {
    if (!file) return;
    const s = this._s, t = this._t;
    s.impMsg = "";
    let items = [];
    try { items = parseImport(await file.text(), file.name).filter((x) => x.name && x.ean?.length); } catch { /* said below */ }
    if (!items.length) { s.codes = { msg: t.bcNoList }; this._render(); return; }
    await this._codesPreview(items, file.name);
  }

  async _codesPreview(items, from) {
    const s = this._s, t = this._t;
    if (items.length > 5000) { s.codes = { msg: t.bcMany }; this._render(); return; }
    const short = items.map((x) => ({ ean: x.ean, brand: String(x.brand || "").slice(0, 60), name: x.name.slice(0, 80), pack_grams: x.pack_grams ?? null, aromas: x.aromas.slice(0, 30).map((a) => a.slice(0, 80)) }));
    try { s.codes = { items: short, from, plan: await this._ws("codes_preview", { items: short }) }; }
    catch (err) { s.codes = { msg: this._codeError(err) }; }
    this._render();
  }

  async _codesLarder() {
    const s = this._s, t = this._t;
    try {
      const r = await this._ws("codes_larder");
      if (!r.items.length) { s.codes = { msg: t.bcLarderNone }; this._render(); return; }
      await this._codesPreview(r.items, "Larder");
    } catch (err) { s.codes = { msg: this._codeError(err) }; this._render(); }
  }

  async _codesApply() {
    const s = this._s, t = this._t;
    try {
      const r = await this._ws("codes_apply", { items: s.codes.items });
      s.codes = { msg: t.bcDone.replace("{n}", this._num(r.new, 0)).replace("{c}", this._num(r.changed, 0)) };
    } catch (err) { s.codes = { msg: this._codeError(err) }; }
    s.codeFind = {};
    await this._load();
  }

  async _codesClear() {
    const s = this._s, t = this._t;
    if (!window.confirm(t.bcClearAsk)) return;
    s.codes = { msg: t.bcCleared }; s.codeFind = {};
    await this._change("codes_clear");
  }

  _codesPlan() {
    const t = this._t, c = this._s.codes, p = c.plan, n = (v) => this._num(v, 0);
    const line = (v, text) => (v ? `<li>${esc(text.replace("{n}", n(v)))}</li>` : "");
    const more = (all, shown) => (all > shown ? `<div class="muted">… ${esc(t.bcMore.replace("{n}", n(all - shown)))}</div>` : "");
    const list = (title, rows, all) => (rows.length ? `<details class="why"><summary>${esc(title)} (${n(all)})</summary>${rows.map((x) => `<div>${esc(x)}</div>`).join("")}${more(all, rows.length)}</details>` : "");
    return `<div class="why" id="codesplan"><b>${esc(c.from)}</b>
      <ul>${line(p.new, t.bcNew)}${line(p.changed, t.bcChanged)}${line(p.same, t.bcSame)}${line(p.with_notes, t.bcNotes)}</ul>
      ${list(t.bcTwice, p.twice.map((x) => `${x.ean}: ${x.names.join(" / ")}`), p.twice_count)}${list(t.bcBad, p.bad, p.bad_count)}
      <p class="muted">${esc(t.bcPlanHint)}</p>
      <div class="row"><button class="btn" data-a="codesApply" ${p.new || p.changed ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.impApply)}</button>
        <button class="btn sec" data-a="codesCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }

  // on the page with all kinds, folded
  _codesCard() {
    const s = this._s, t = this._t, c = s.data.codes, open = s.codesOpen || !!s.codes;
    const state = c.count ? t.bcCount.replace("{n}", this._num(c.count, 0)).replace("{a}", this._num(c.with_notes, 0)) : t.bcEmpty;
    return `<div class="card" id="codes"><button class="famrow" data-a="codesToggle" aria-expanded="${open}"><span>${esc(t.bcTitle)}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${open ? `<p>${esc(state)}</p><p class="muted">${esc(t.bcHint)}</p>${s.codes?.msg ? `<div class="okmsg" role="status">${esc(s.codes.msg)}</div>` : ""}
      ${s.codes?.plan ? this._codesPlan() : `<div class="row"><button class="btn sec" data-a="codesPick"><ha-icon icon="mdi:file-import-outline"></ha-icon>${esc(t.bcFile)}</button>
        ${s.data.larder.status === "ok" ? `<button class="btn sec" data-a="codesLarder"><ha-icon icon="mdi:database-import-outline"></ha-icon>${esc(t.bcLarder)}</button>` : ""}
        ${c.count ? `<button class="btn sec" data-a="codesClear"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.bcClear)}</button>` : ""}</div>`}
      <input type="file" id="codesfile" accept=".csv,.json,.xml,text/csv,application/json" hidden>` : ""}</div>`;
  }

  // ---- packs in Larder that are no tobacco of ours yet ----
  async _codeConfirm(ean, onShelf = false) {
    const s = this._s, t = this._t;
    try {
      const r = await this._ws("barcode_confirm", { ean, on_shelf: onShelf });
      await this._load();
      s.impMsg = s.addMsg = (onShelf ? t.putDone : t.bcConfirmed).replace("{x}", this._label(r.id));
      if (onShelf) { if (this._ownMode()) this._owStart(r.id); s.f.add.q = ""; s.codeFind = {}; }
    } catch (err) { s.impMsg = s.addMsg = this._codeError(err); }
    this._render();
  }

  async _codeAssign(id) {
    const s = this._s, t = this._t, u = (s.data.unknown_packs || []).find((x) => x.tobacco === s.bcFor);
    if (!u) return;
    try {
      await this._ws("barcode_set", { tobacco_id: id, eans: u.eans, add: true });
      s.bcFor = ""; s.bcQ = "";
      s.impMsg = t.bcConfirmed.replace("{x}", this._label(id));
      await this._load();
    } catch (err) { s.impMsg = this._codeError(err); this._render(); }
  }

  _foundText(f) {
    const t = this._t;
    return [f.pack_g ? `${this._num(f.pack_g, f.pack_g % 1 ? 1 : 0)} ${t.g}` : "", f.id && this._by[f.id] ? t.bcHave : t.bcFresh].filter(Boolean).join(" · ");
  }

  _unknownRow(u) {
    const s = this._s, t = this._t, f = u.found, here = s.bcFor === u.tobacco, words = (s.bcQ || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
    const hits = here && words.length ? s.data.tobaccos.filter((x) => !x.from_larder && words.every((w) => this._hay(x).includes(w))).slice(0, 8) : [];
    const pick = here ? `<div style="margin-top:8px"><input type="text" class="full" id="bcq" placeholder="${esc(t.pkSearch)}" aria-label="${esc(t.bcOther)}" value="${esc(s.bcQ || "")}">
      <div class="chips" style="margin-top:6px">${hits.map((x) => `<button class="chip pick" data-a="bcSet" data-id="${esc(x.id)}">${esc(this._label(x.id))}</button>`).join("")}${words.length && !hits.length ? `<span class="muted">${esc(t.pkNone)}</span>` : ""}</div></div>` : "";
    const what = f ? `<div>${esc(t.bcIs)} <b>${esc(`${f.brand} ${f.name}`.trim())}</b></div><div class="muted">${esc(this._foundText(f))}</div>${f.id && this._by[f.id] && this._label(f.id) !== `${f.brand} ${f.name}`.trim() ? `<div class="muted">${esc(t.bcBecomes.replace("{x}", this._label(f.id)))}</div>` : ""}${f.notes.length ? this._chips(f.notes) : ""}`
      : u.twice.length ? `<div class="warn">${esc(t.bcAlso.replace("{x}", u.twice.map((id) => this._label(id)).join(", ")))}</div>` : `<div class="muted">${esc(t.bcUnknown)}</div>`;
    return `<div class="item bcrow"><div class="main"><div class="t">${esc(this._label(u.tobacco))}</div><div class="b">${esc(u.eans.join(", "))}</div>${what}
      <div class="row" style="margin-top:8px">${f ? `<button class="btn" data-a="bcOk" data-v="${esc(f.ean)}"><ha-icon icon="mdi:check"></ha-icon>${esc(t.bcOk)}</button>` : ""}
        ${u.twice.length ? "" : `<button class="btn sec" data-a="bcOther" data-id="${esc(u.tobacco)}" aria-expanded="${here}"><ha-icon icon="mdi:magnify"></ha-icon>${esc(t.bcOther)}</button>`}</div>${pick}</div></div>`;
  }

  _unknownList() {
    const s = this._s, t = this._t, all = s.data.unknown_packs || [], found = all.filter((u) => u.found), rest = all.filter((u) => !u.found);
    return `${found.length ? `<h2>${esc(t.bcFoundTitle.replace("{n}", found.length))}</h2><p class="muted">${esc(t.bcFoundHint)}</p>${found.map((u) => this._unknownRow(u)).join("")}` : ""}
      ${rest.length ? `<h2 ${found.length ? 'style="margin-top:14px"' : ""}>${esc(t.bcRest.replace("{n}", rest.length))}</h2>${rest.map((u) => this._unknownRow(u)).join("")}` : ""}`;
  }
  // on the shelf only a line with their number
  _unknownCard() {
    const s = this._s, t = this._t, all = s.data.unknown_packs || [], found = all.filter((u) => u.found).length, open = !!s.bcOpen;
    if (!all.length) return "";
    return `<button class="fold" data-a="bcOpen" aria-expanded="${open}"><ha-icon icon="mdi:barcode"></ha-icon><span><b>${esc(all.length === 1 ? t.bcLine1 : t.bcLine.replace("{n}", all.length))}</b>${found && !open ? `<small>${esc(t.bcLineFound.replace("{n}", found))}</small>` : ""}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${open ? `<div class="card" id="unknown" style="margin-top:12px">${this._unknownList()}</div>` : ""}`;
  }

  // ---- a barcode typed or scanned into the search of "put on the shelf" ----
  _codeLookup(q) {
    const s = this._s, code = digits(q);
    if (!this._isCode(code)) return null;
    s.codeFind ||= {};
    if (!(code in s.codeFind)) {
      s.codeFind[code] = null;
      this._ws("barcode_find", { ean: code }).then((r) => { s.codeFind[code] = r; if (digits(s.f.add.q) === code) this._render("pq-add"); }, () => { delete s.codeFind[code]; });
    }
    return { code, answer: s.codeFind[code] };
  }

  _codeBox(q) {
    const t = this._t, look = this._codeLookup(q);
    if (!look) return "";
    if (!look.answer) return `<p class="muted">${esc(t.bcLooking)}</p>`;
    const f = look.answer.found;
    if (!look.answer.valid) return `<div class="warn">${esc(t.bc_invalid.replace("{x}", look.code))}</div>`;
    if (!f) return `<p>${esc(t.bcNot)}</p>`;
    if (f.sure) return "";
    return `<div class="why" id="codehit" style="text-align:left;font-size:14px"><div>${esc(t.bcIs)} <b>${esc(`${f.brand} ${f.name}`.trim())}</b></div><div class="muted">${esc(this._foundText(f))}</div>${f.notes.length ? this._chips(f.notes) : ""}
      <div class="row" style="margin-top:8px"><button class="btn" data-a="bcPut" data-v="${esc(f.ean)}"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.putGo)}</button></div></div>`;
  }

  _codeAction(a, el) {
    const s = this._s;
    if (a === "codesToggle") { const open = s.codesOpen || !!s.codes; s.codesOpen = !open; s.codes = null; this._render(); }
    else if (a === "codesPick") this.shadowRoot.getElementById("codesfile")?.click();
    else if (a === "codesLarder") this._codesLarder();
    else if (a === "codesApply") this._codesApply();
    else if (a === "codesClear") this._codesClear();
    else if (a === "codesCancel") { s.codes = null; s.codesOpen = true; this._render(); }
    else if (a === "bcOk") this._codeConfirm(el.dataset.v);
    else if (a === "bcPut") this._codeConfirm(el.dataset.v, true);
    else if (a === "bcOther") { s.bcFor = s.bcFor === el.dataset.id ? "" : el.dataset.id; s.bcQ = ""; this._render(); this.shadowRoot.getElementById("bcq")?.focus(); }
    else if (a === "bcSet") this._codeAssign(el.dataset.id);
    else if (a === "bcOpen") { s.bcOpen = !s.bcOpen; s.bcFor = ""; this._render(); }
    else return false;
    return true;
  }
};
