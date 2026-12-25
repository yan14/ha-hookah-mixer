// Import of a list of tobaccos.
import { esc } from "./common.js";
import { parseImport } from "./import-files.js";

export const ImportPagePart = (Base) => class extends Base {
  async _impLoad(file) {
    if (!file) return;
    const s = this._s;
    let items;
    try {
      items = parseImport(await file.text(), file.name).filter((x) => x.name);
      if (!items.length) throw new Error("empty");
    } catch { s.imp = { error: this._t.impBad }; this._render(); return; }
    s.imp = { loading: true, file: file.name };
    this._render();
    try {
      if (s.impMode === "shelf") {
        const p = await this._ws("shelf_import", { items });
        const plan = [...p.put.map((x) => ({ ...x, status: "put" })), ...p.unknown.map((x) => ({ ...x, status: "new" }))];
        s.imp = { shelf: true, items, skipped: items.filter((x) => /^(no|nein|false|0|n)$/i.test(String(x.on_stock ?? ""))).length, file: file.name, plan, there: p.there.length, sel: new Set(p.put.map((x) => x.key)), q: "", limit: 150 };
        this._render();
        return;
      }
      const r = await this._ws("import_preview", { items });
      const sel = new Set(r.items.filter((x) => (x.notes.length || x.eans.length) && (x.status === "new" || (x.status === "changed" && (!x.old_notes.length || (x.eans.length && !x.added.length && !x.removed.length))))).map((x) => x.key));
      s.imp = { file: file.name, plan: r.items, counts: r.counts, sel, q: "", limit: 150 };
    } catch { s.imp = { error: this._t.impBad }; }
    this._render();
  }

  _impVisible(status) {
    const imp = this._s.imp, q = imp.q.trim().toLowerCase();
    return imp.plan.filter((x) => x.status === status && (!q || `${x.brand} ${x.name}`.toLowerCase().includes(q)));
  }

  _impSelect(status, on) {
    const imp = this._s.imp;
    for (const x of this._impVisible(status)) { if (on) imp.sel.add(x.key); else imp.sel.delete(x.key); }
    this._render();
  }

  async _impApply() {
    const imp = this._s.imp;
    if (imp.shelf) {
      if (!imp.sel.size) return;
      try {
        const r = await this._ws("shelf_import", { items: imp.items, apply: [...imp.sel] });
        this._s.imp = null;
        this._s.impMsg = this._t.siDone.replace("{a}", r.put + r.created).replace("{b}", r.created);
        await this._load();
      } catch { this._s.imp = { error: this._t.errorLoad }; this._render(); }
      return;
    }
    const items = imp.plan.filter((x) => imp.sel.has(x.key)).map((x) => ({ brand: x.brand, name: x.name, notes: x.notes, base: x.base, strength: x.strength, origin: x.origin, ...(x.on_stock === true ? { on_stock: true } : {}), ...(x.eans.length ? { eans: x.eans, pack_sizes: x.pack_sizes } : {}) }));
    if (!items.length) return;
    try {
      const r = await this._ws("import_apply", { items });
      this._s.imp = null; this._s.tab = "kinds";
      this._s.impMsg = `${this._t.impDone}: ${r.added} ${this._t.impAdded}, ${r.updated} ${this._t.impUpdated}`;
      await this._load();
    } catch { this._s.imp = { error: this._t.errorLoad }; this._render(); }
  }

  _impInput() { return `<input type="file" id="impfile" accept=".json,.csv,.xml,application/json,text/csv,text/xml,application/xml" hidden>`; }

  _impRow(x) {
    const t = this._t, imp = this._s.imp;
    const chips = (list, cls) => list.map((n) => `<span class="chip ${cls}">${esc(this._noteName(n))}</span>`).join("");
    let diff = "";
    if (x.status === "changed") {
      const kept = x.old_notes.filter((n) => !x.removed.includes(n));
      diff = `<div class="chips">${chips(kept, "")}${chips(x.added, "add")}${chips(x.removed, "del")}${x.base_changed
        ? `<span class="chip">${esc(t.impBase)}: ${esc(t["base_" + x.old_base] || x.old_base)} → ${esc(t["base_" + x.base] || x.base)}</span>` : ""}</div>`;
    } else {
      diff = x.notes.length ? this._chips(x.notes) : `<div class="chips"><span class="chip">${esc(t.impNoNotes)}</span></div>`;
    }
    const unk = x.unknown.length ? `<div class="chips"><span class="muted" style="font-size:12px">${esc(t.impUnknown)}:</span>${x.unknown.map((u) => `<span class="chip unk">${esc(u)}</span>`).join("")}</div>` : "";
    const base = x.status === "new" && x.base ? ` · ${esc(t["base_" + x.base] || x.base)}` : "";
    const tag = (label, text, cls = "") => `<span class="chip ${cls}">${esc(label)}: ${text}</span>`;
    const more = [
      x.strength && (x.status === "new" || x.strength_changed) ? tag(t.impStrength, `${x.status === "changed" && x.old_strength ? esc(t["str_" + x.old_strength]) + " → " : ""}${esc(t["str_" + x.strength])}`) : "",
      x.origin && (x.status === "new" || x.origin_changed) ? tag(t.impOrigin, `${x.status === "changed" && x.old_origin ? esc(x.old_origin) + " → " : ""}${esc(x.origin)}`) : "",
      x.on_stock === true && (x.status === "new" || x.stock_changed) ? `<span class="chip add">${esc(t.impStock)}</span>` : "",
      x.on_stock_ignored ? `<span class="chip unk">${esc(t.impStockIgnored)}</span>` : "",
      x.eans.length ? `<span class="chip add"><ha-icon icon="mdi:barcode"></ha-icon>${esc(x.eans.join(", "))}</span>` : "",
      ...x.eans_taken.map((e) => `<span class="chip del">${esc(t.impEanTaken.replace("{e}", e.ean).replace("{x}", e.name))}</span>`),
      x.eans_bad.length ? `<span class="chip unk">${esc(t.impEanBad.replace("{e}", x.eans_bad.join(", ")))}</span>` : "",
    ].filter(Boolean).join("");
    const extra = more ? `<div class="chips">${more}</div>` : "";
    return `<div class="item"><input type="checkbox" data-a="impsel" data-key="${esc(x.key)}" ${imp.sel.has(x.key) ? "checked" : ""}>
      <div class="main"><div class="t">${esc(x.name)}</div><div class="b">${esc(x.brand)}${base}</div>${diff}${extra}${unk}</div></div>`;
  }

  _impSection(status, title, hint = "") {
    const imp = this._s.imp, t = this._t;
    const all = this._impVisible(status);
    const rows = status === "changed" ? all : all.slice(0, imp.limit);
    const more = all.length > rows.length
      ? `<div class="row" style="margin-top:8px"><button class="btn sec" data-a="impMore">${esc(t.impMore)} (${all.length - rows.length})</button></div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(title)} (${all.length})</h2>
      <div class="row"><button class="btn sec" data-a="impAll" data-v="${status}">${esc(t.impAll)}</button>
      <button class="btn sec" data-a="impNone" data-v="${status}">${esc(t.impNone)}</button></div></div>
      ${hint ? `<p class="muted">${esc(hint)}</p>` : ""}${rows.map((x) => this._impRow(x)).join("") || `<p class="muted">–</p>`}${more}</div>`;
  }

  // barcodes that are not taken over, also for tobaccos where nothing else changes
  _impConflicts() {
    const t = this._t, rows = this._s.imp.plan.flatMap((x) => [
      ...x.eans_taken.map((e) => [x, t.impEanTaken.replace("{e}", e.ean).replace("{x}", e.name)]),
      ...x.eans_bad.map((e) => [x, t.impEanBad.replace("{e}", e)]),
    ]);
    return rows.length ? `<details class="card" id="eanclash"><summary>${esc(t.impEanClash.replace("{n}", rows.length))}</summary>${rows.slice(0, 200).map(([x, text]) => `<div class="warn">${esc(`${x.brand} ${x.name}`.trim())} · ${esc(text)}</div>`).join("")}</details>` : "";
  }

  _renderImport() {
    const imp = this._s.imp, t = this._t;
    if (imp.error) return `<div class="card err">${esc(imp.error)}<div class="row" style="margin-top:12px"><button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>`;
    if (imp.loading) return `<div class="card muted">${esc(t.impLoading)}</div>`;
    if (imp.shelf) {
      const n = (k) => imp.plan.filter((x) => x.status === k).length;
      return `<div class="card"><div class="row sp"><h2>${esc(t.shelfImp)}</h2>
        <div class="row"><button class="btn" data-a="impApply" ${imp.sel.size ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.impApply)} (${imp.sel.size})</button>
        <button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>
        <p class="muted">${esc(imp.file)}</p><p class="muted">${esc(imp.plan.length ? t.siHint : t.siNothing)} ${imp.there ? esc(imp.there === 1 ? t.there1 : t.siThere.replace("{n}", imp.there)) : ""} ${imp.skipped ? esc(t.skipped.replace("{n}", imp.skipped)) : ""}</p>
        ${imp.plan.length ? `<input type="text" class="full" id="iq" placeholder="${esc(t.search)}" value="${esc(imp.q)}">` : ""}</div>
        ${n("put") ? this._impSection("put", t.siPut) : ""}${n("new") ? this._impSection("new", t.siNew, t.siNewHint) : ""}`;
    }
    const c = imp.counts;
    const head = `<div class="card"><div class="row sp"><h2>${esc(t.impTitle)}</h2>
      <div class="row"><button class="btn" data-a="impApply" ${imp.sel.size ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.impApply)} (${imp.sel.size})</button>
      <button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>
      <p class="muted">${esc(imp.file)} · ${c.new + c.changed + c.same} ${esc(t.impRead)}: ${c.changed} ${esc(t.impChanged)}, ${c.new} ${esc(t.impNew)}, ${c.same} ${esc(t.impSame.split(" (")[0])}</p>
      <p class="muted">${esc(t.impHint)}</p>
      <input type="text" class="full" id="iq" placeholder="${esc(t.search)}" value="${esc(imp.q)}"></div>`;
    const changed = c.changed ? this._impSection("changed", t.impChanged) : `<div class="card muted">${esc(t.impEmptyChanged)}</div>`;
    const added = c.new ? this._impSection("new", t.impNew, t.impNewHint) : "";
    return head + this._impConflicts() + changed + added;
  }
};
