// The editor of a tobacco.
import { esc } from "./common.js";

export const EditorPart = (Base) => class extends Base {
  _editState(t) { return { id: t.id, brand: t.brand, name: t.name, notes: [...t.notes], base: t.base || "", strength: t.strength || "", origin: t.origin || "", own: t.custom, placeholder: t.from_larder, eans: this._codesOf(t.id).join(", "), was: JSON.stringify([t.brand, t.name, t.notes, t.base || "", t.strength || "", t.origin || ""]) }; }

  // with `next` the editor stays open for another kind of the same brand
  async _save(next = false) {
    const ed = this._s.editing;
    if (!ed.name.trim()) { this.shadowRoot.getElementById("ename")?.focus(); this._s.edMsg = this._t.nameNeeded; this._render("ename"); return; }
    const same_ = (x) => [x.brand, x.name].map((v) => v.trim().toLowerCase()).join("|");
    if (!ed.id && this._s.data.tobaccos.some((x) => same_(x) === same_(ed))) { this._s.edMsg = this._t.edTwice; this._render("ename"); return; }
    this._s.edMsg = "";
    if (ed.extra && !this._priceFine(ed)) return;
    const saveExtra = async (id) => {
      try { await this._ws("extra_save", { tobacco_id: id, ...ed.extra }); return true; } catch { this._s.edMsg = this._t.packBad; this._render(); return false; }
    };
    if (ed.id && ed.extra && !(await saveExtra(ed.id))) return;
    // only the pack data changed: the tobacco itself stays as it is
    const same = ed.id && ed.was === JSON.stringify([ed.brand, ed.name, ed.notes, ed.base, ed.strength, ed.origin]);
    let saved = null;
    try { if (!same) saved = await this._ws("save", { ...(ed.id ? { tobacco_id: ed.id } : { on_shelf: !!ed.shelf }), brand: ed.brand.trim(), name: ed.name.trim(), notes: ed.notes, base: ed.base, strength: ed.strength, origin: ed.origin }); } catch (err) { this._failed(err); return; } // what was typed stays
    if (!ed.id && ed.extra && saved?.id && !(await saveExtra(saved.id))) { ed.id = saved.id; return; }
    if (!(await this._eansSave(ed.id || saved?.id))) { if (!ed.id && saved?.id) { ed.id = saved.id; ed.extra = null; ed.was = JSON.stringify([ed.brand, ed.name, ed.notes, ed.base, ed.strength, ed.origin]); } return; }
    if (ed.id && ed.op) { try { await this._ws("opinion_save", { tobacco_id: ed.id, ...ed.op }); } catch (err) { this._failed(err); return; } }
    const label = `${ed.brand.trim()} ${ed.name.trim()}`.trim(), done = [...(ed.done || []), label];
    if (next && saved) {
      this._s.editing = { ...this._newKind(ed.shelf), brand: ed.brand.trim(), base: ed.base, origin: ed.origin, kept: ed.brand.trim(), done };
      await this._load();
      window.scrollTo(0, 0);
      this.shadowRoot.getElementById("ename")?.focus();
      return;
    }
    this._editDone();
    if (!ed.id) this._addedMsg(ed.shelf, done);
    await this._load();
  }
  _newKind(shelf) { return { shelf, id: null, brand: "", name: "", notes: [], base: "virginia", strength: "", origin: "", own: true }; }
  _addedMsg(shelf, done) {
    const s = this._s, t = this._t;
    if (shelf) s.adding = false;
    s.impMsg = (done.length > 1 ? t[shelf ? "putDoneN" : "edDoneN"].replace("{n}", done.length) : t[shelf ? "putDone" : "edDone1"]).replace("{x}", done.join(", "));
  }
  // leaving the editor; what was saved on the way is said like after saving
  _editCancel() {
    const ed = this._s.editing;
    this._editDone();
    if (ed?.done?.length) this._addedMsg(ed.shelf, ed.done);
    this._render();
  }

  // the barcodes are saved apart: a wrong one keeps the editor open and says why
  async _eansSave(id) {
    const s = this._s, ed = s.editing;
    if ((ed.eans || "").trim() === this._codesOf(id).join(", ")) return true;
    const eans = (ed.eans || "").split(/[,;|\n]+/).map((x) => x.replace(/[\s-]/g, "")).filter(Boolean), odd = eans.find((x) => !this._isCode(x));
    try {
      if (odd) throw new Error(`invalid:${odd}`);
      await this._ws("barcode_set", { tobacco_id: id, eans });
      return true;
    } catch (err) { ed.codeErr = this._codeError(err); this._render("eeans"); return false; }
  }

  async _delete() {
    const ed = this._s.editing;
    if (!ed.id || !window.confirm(this._t[ed.own ? "delAsk" : "resetAsk"].replace("{x}", `${ed.brand} ${ed.name}`.trim()))) return;
    try { await this._ws("delete", { tobacco_id: ed.id }); } catch { /* nothing to reset */ }
    this._editDone();
    await this._load();
  }

  _extraHtml() {
    const ed = this._s.editing, t = this._t;
    if (!ed) return "";
    const e = { ...this._extra(ed.id), ...ed.extra }, days = this._daysOpen(ed.id), size = e.pack_g || this._packSize(ed.id).g, pg = e.price ? e.price / size : null;
    const info = [days != null ? this._openText(days) : "", pg != null ? `${this._money(pg, 3)} ${t.exPerG}` : "", this._lastsText(ed.id), this._minText(ed.id)].filter(Boolean).join(" · ");
    const fromL = (f) => (e.larder || []).includes(f);
    const field = (f, label, type, attrs, value) => `<label class="muted">${esc(label)}${fromL(f) ? ` (${esc(t.fromLarder)})` : ""} <input type="${type}" ${attrs} data-a="extra" data-f="${f}" value="${esc(value ?? "")}" ${fromL(f) ? "disabled" : ""}></label>`;
    return `<h3 class="edh" id="packh">${esc(t.extraTitle)}</h3><div class="row">
      ${field("opened", t.exOpened, "date", "", e.opened)}
      ${field("price", t.exPrice, "number", 'min="0" step="0.01" style="width:90px"', e.price)}
      ${field("pack_g", t.exPack, "number", 'min="0" step="1" style="width:90px"', e.pack_g)}</div>
      ${info ? `<p class="muted" style="margin:4px 0 0">${esc(info)}</p>` : ""}${e.price || e.rest_g ? `<p class="muted" style="margin:4px 0 0">${esc(e.pack_g ? "" : this._sizeWhy(ed.id))}</p>` : ""}`;
  }

  // the searched text as a new kind: a brand that is known goes into its own field
  _newFrom(text) {
    const ed = this._s.editing, q = text.trim(), low = q.toLowerCase();
    if (this._isCode(q)) { ed.eans = q; return; }
    const brand = [...new Set(this._s.data.tobaccos.map((x) => x.brand))].filter((b) => b && (low === b.toLowerCase() || low.startsWith(`${b.toLowerCase()} `))).sort((a, b) => b.length - a.length)[0] || "";
    ed.brand = brand; ed.name = q.slice(brand.length).trim().slice(0, 80);
  }

  // back to the mix that sent me here
  _editDone() {
    const s = this._s;
    s.editing = null; s.edMsg = "";
    if (s.editBack) { s.tab = s.editBack; s.editBack = ""; window.scrollTo(0, 0); }
    else if (s.editY != null) { const y = s.editY; setTimeout(() => window.scrollTo(0, y), 60); }
    s.editY = null;
  }

  // 1890 instead of 18.90: ask once when the price per gram is far away from the other tobaccos
  _priceFine(ed) {
    const e = { ...this._extra(ed.id), ...ed.extra };
    if (!e.price || (ed.extra.price == null && ed.extra.pack_g == null)) return true;
    const size = e.pack_g || this._packSize(ed.id).g, pg = e.price / size;
    const others = Object.entries(this._s.data.pack_data || {}).filter(([id, x]) => id !== ed.id && x.price && x.pack_g).map(([, x]) => x.price / x.pack_g).sort((a, b) => a - b);
    const mid = others[Math.floor(others.length / 2)], usual = ["EUR", "USD", "GBP", "CHF"].includes(this._hass?.config?.currency);
    const odd = others.length >= 3 ? pg > mid * 8 || pg < mid / 8 : usual && (pg > 2 || pg < 0.01);
    return !odd || window.confirm(this._t.priceOdd.replace("{p}", this._money(e.price)).replace("{g}", this._num(size, 0)).replace("{x}", this._money(pg, 3)));
  }

  async _extraSave(el) {
    const s = this._s;
    if (!s.editing) return;
    const f = el.dataset.f, v = el.value.trim();
    if (el.validity && !el.validity.valid) { this._render(); return; }
    (s.editing.extra ||= {})[f] = f === "opened" || v === "" ? v : Number(v);
    this._render();
  }

  _renderEditor() {
    const ed = this._s.editing, t = this._t, d = this._s.data, locked = !!ed.id && !ed.own;
    const chip = (n) => `<span class="chip pick ${ed.notes.includes(n.key) ? "on" : ""}" data-a="note" data-k="${esc(n.key)}">${esc(n[this._lang])}</span>`;
    const q = (ed.nq || "").trim().toLowerCase(), chosen = ed.notes.map((k) => this._note[k]).filter(Boolean);
    let pick;
    if (q) {
      const hits = d.notes.filter((n) => `${n.de} ${n.en} ${t["fam_" + n.family] || ""}`.toLowerCase().includes(q));
      pick = hits.length ? `<div class="chips" style="margin-top:8px">${hits.map(chip).join("")}</div>` : `<p class="muted">${esc(t.edNone)}</p>`;
    } else {
      pick = d.families.map((f) => {
        const inFam = d.notes.filter((n) => n.family === f), on = inFam.filter((n) => ed.notes.includes(n.key)).length, open = (ed.fams || []).includes(f);
        return inFam.length ? `<button class="famrow" data-a="famToggle" data-v="${f}" aria-expanded="${open}"><span>${esc(t["fam_" + f] || f)}</span>${on ? `<b>${on}</b>` : ""}<ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${open ? `<div class="chips famchips">${inFam.map(chip).join("")}</div>` : ""}` : "";
      }).join("");
    }
    const bases = d.bases.map((x) => `<option value="${x}" ${ed.base === x ? "selected" : ""}>${esc(t["base_" + x])}</option>`).join("");
    const name = locked ? `<h2>${esc(`${ed.brand} ${ed.name}`.trim())}</h2><p class="muted" style="margin:2px 0 10px">${esc(t.edLocked)}</p>`
      : `<h2>${esc(ed.id ? t.edEdit : t.edNew)}</h2><div class="row" style="margin:8px 0 12px"><input type="text" id="ebrand" maxlength="60" placeholder="${esc(t.brand)}" aria-label="${esc(t.brand)}" value="${esc(ed.brand)}">
        <input type="text" id="ename" maxlength="80" placeholder="${esc(t.name)}" aria-label="${esc(t.name)}" value="${esc(ed.name)}"></div>`;
    const codes = ed.placeholder ? "" : `<label class="muted" style="display:block;margin-top:10px">${esc(t.bcField)} <input type="text" id="eeans" class="full" inputmode="numeric" autocomplete="off" maxlength="300" placeholder="${esc(t.bcFieldHint)}" value="${esc(ed.eans || "")}"></label><div class="row" style="margin-top:8px">${this._eanButtons("editor")}</div>${ed.codeErr ? `<div class="warn" role="alert">${esc(ed.codeErr)}</div>` : ""}`;
    const pack = (ed.id || ed.shelf ? this._extraHtml() : "") + codes;
    const notes = `<h3 class="edh">${esc(t.notes)}</h3><div class="chips"><span class="muted">${esc(chosen.length ? `${t.edChosen}:` : t.edNoChosen)}</span>${chosen.map(chip).join("")}</div>
      <input type="text" class="full" id="nq" style="margin-top:10px" placeholder="${esc(t.edFind)}" aria-label="${esc(t.edFind)}" value="${esc(ed.nq || "")}">${pick}`;
    const kind = `<div class="row" style="margin-top:14px"><label class="muted">${esc(t.base)} <select id="ebase"><option value="" ${ed.base ? "" : "selected"}>${esc(t.base_)}</option>${bases}</select></label>
        <label class="muted">${esc(t.strength)} <select id="estrength"><option value="" ${ed.strength ? "" : "selected"}>${esc(t.str_)}</option>${["light", "medium", "strong"].map((v) => `<option value="${v}" ${ed.strength === v ? "selected" : ""}>${esc(t["str_" + v])}</option>`).join("")}</select></label>
        <input type="text" id="eorigin" maxlength="40" placeholder="${esc(t.origin)}" aria-label="${esc(t.origin)}" value="${esc(ed.origin)}"></div>`;
    const more = ed.id ? `${this._opinionBox(ed.id)}${this._ownMode() ? "" : this._packsHtml(ed.id)}${this._pricesHtml(ed.id)}${this._histHtml(ed.id)}` : "";
    const done = ed.done?.length ? `<div class="okmsg" role="status"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span>${esc(t.edSaved.replace("{x}", ed.done.at(-1)))}${ed.done.length > 1 ? ` ${esc(t.edSoFar.replace("{n}", ed.done.length))}` : ""}</span></div>` : "";
    return `<div class="card editor">${done}${name}${this._s.edMsg && (!ed.name.trim() || [t.packBad, t.edTwice].includes(this._s.edMsg)) ? `<div class="warn" role="alert">${esc(this._s.edMsg)}</div>` : ""}${pack}${notes}${kind}${more}
      <div class="row savebar"><button class="btn" data-a="save"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.save)}</button>
        ${ed.id ? "" : `<button class="btn sec" data-a="saveNext"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.edNext)}</button>`}
        <button class="btn sec" data-a="cancel"><ha-icon icon="${ed.done?.length ? "mdi:check" : "mdi:close"}"></ha-icon>${esc(ed.done?.length ? t.edReady : t.cancel)}</button></div></div>${ed.id ? `<div class="row" style="justify-content:center"><button class="btn danger" data-a="delete"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(ed.own ? t.del : t.reset)}</button></div>` : ""}`;
  }
};
