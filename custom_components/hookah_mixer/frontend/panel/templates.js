// Own recipe templates.
import { esc } from "./common.js";
import { FRUIT } from "./wishes.js";

export const TemplatesPart = (Base) => class extends Base {
  // ---- own recipe templates ----
  _tplName(id) { return (this._s.data.templates || []).find((x) => x.id === id)?.name || this._classicName(id) || this._t["tpl_" + id] || id; }

  _allFruit(families) { return FRUIT.every((f) => families.includes(f)); }
  _tplSlots(x) {
    const t = this._t;
    const names = (list) => (this._allFruit(list) ? [t.wishAll.replace("{x}", t.fam_fruit), ...list.filter((f) => !FRUIT.includes(f)).map((f) => t["fam_" + f] || f)] : list.map((f) => t["fam_" + f] || f));
    return x.slots.map((sl) => `<span class="chip">${esc(t["role_" + sl.role])}: ${esc(names(sl.families).join(" / "))}${sl.optional ? ` (${esc(t.tplOptional)})` : ""}</span>`).join("");
  }

  _tplDraft(x, copy = false) {
    const slots = x ? x.slots.map((sl) => ({ ...sl, families: [...sl.families] })) : [{ role: "base", families: [], optional: false }, { role: "partner", families: [], optional: false }];
    return { id: x && x.own && !copy ? x.id : null, name: x ? (x.own && !copy ? x.name : `${this._tplName(x.id)} 2`) : "", direction: x?.direction || "sweet", slots };
  }

  async _tplFromMix() {
    const s = this._s, m = this._mixEntry(s.selected);
    try {
      const r = await this._ws("template_draft", { ids: s.selected });
      if (!r.draft) { s.matchMsg = this._t.tplNoDraft; this._render(); return; }
      s.td = { id: null, name: (m?.name || "").slice(0, 40), ...r.draft };
      s.tab = "templates"; s.tplMsg = "";
      this._render();
      window.scrollTo(0, 0);
    } catch { s.matchMsg = this._t.tplErr; this._render(); }
  }

  async _tplSave() {
    const s = this._s, t = this._t, d = s.td;
    const slots = d.slots.map((sl, i) => ({ role: sl.role, families: sl.role === "fresh" ? [] : sl.families, optional: i > 0 && !!sl.optional }));
    if (!d.name.trim() || slots.some((sl) => sl.role !== "fresh" && !sl.families.length)) { s.tplMsg = t.tplBad; this._render(); return; }
    if (s.data.templates.some((x) => x.own && x.id !== d.id && x.name.toLowerCase() === d.name.trim().toLowerCase())) { s.tplMsg = t.tplTaken; this._render(); return; }
    try {
      const r = await this._ws("template_save", { ...(d.id ? { template_id: d.id } : {}), name: d.name.trim(), direction: d.direction, slots });
      s.data.templates = r.templates; s.td = null; s.tplMsg = "";
    } catch (err) { s.tplMsg = `${t.tplErr}: ${err?.message || ""}`; }
    this._render();
  }

  async _tplDelete(id) {
    const s = this._s, t = this._t;
    if (!window.confirm(t.tplDelAsk.replace("{n}", this._tplName(id)))) return;
    try {
      const r = await this._ws("template_delete", { template_id: id });
      s.data.templates = r.templates;
      if (s.template === id) s.template = "";
      if (s.td?.id === id) s.td = null;
    } catch (err) { s.tplMsg = `${t.tplErr}: ${err?.message || ""}`; }
    this._render();
  }

  _tplForm() {
    const s = this._s, t = this._t, d = s.td;
    const fams = s.data.families.filter((f) => f !== "fresh_cool" && t["fam_" + f]);
    const cooled = d.slots.findIndex((sl) => sl.role === "fresh");
    const slot = (sl, i) => {
      const roles = i === 0 ? ["base"] : ["partner", "accent", ...(cooled < 0 || cooled === i ? ["fresh"] : [])];
      return `<div class="why" style="margin-top:10px"><div class="row sp"><label class="muted">${esc(t.tplRole)}
          <select data-a="tplrole" data-i="${i}" ${i === 0 ? "disabled" : ""}>${roles.map((x) => `<option value="${x}" ${x === sl.role ? "selected" : ""}>${esc(t["role_" + x])}</option>`).join("")}</select></label>
        ${i === 0 ? "" : `<label class="muted"><input type="checkbox" data-a="tplopt" data-i="${i}" ${sl.optional ? "checked" : ""}> ${esc(t.tplOptional)}</label>`}
        ${i > 0 && d.slots.length > 2 ? `<button class="btn sec" data-a="tplSlotDel" data-i="${i}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}</div>
        ${sl.role === "fresh" ? `<p class="muted" style="margin:6px 0 0">${esc(t.tplCool)}</p>` : `<p class="muted" style="margin:6px 0 0">${esc(t.tplFams)}</p><div class="chips"><span class="chip pick ${this._allFruit(sl.families) ? "on" : ""}" data-a="tplFam" data-i="${i}" data-v="fruit">${esc(t.wishAll.replace("{x}", t.fam_fruit))}</span>${fams.map((f) => `<span class="chip pick ${sl.families.includes(f) ? "on" : ""}" data-a="tplFam" data-i="${i}" data-v="${f}">${esc(t["fam_" + f])}</span>`).join("")}</div>`}</div>`;
    };
    return `<div class="card"><h2>${esc(d.id ? this._tplName(d.id) : t.tplNew)}</h2><div class="row">
        <label class="muted">${esc(t.tplName)} <input type="text" id="tplname" maxlength="40" value="${esc(d.name)}"></label>
        <label class="muted">${esc(t.tplDir)} <select id="tpldir">${["sweet", "tart", "fresh", "rich"].map((x) => `<option value="${x}" ${x === d.direction ? "selected" : ""}>${esc(t["dir_" + x])}</option>`).join("")}</select></label></div>
      ${d.slots.map(slot).join("")}${s.tplMsg ? `<div class="warn" style="margin-top:10px">${esc(s.tplMsg)}</div>` : ""}
      <div class="row" style="margin-top:12px"><button class="btn" data-a="tplSave"><ha-icon icon="mdi:check"></ha-icon>${esc(t.save)}</button>
        ${d.slots.length < 5 ? `<button class="btn sec" data-a="tplAdd"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.tplAddSlot)}</button>` : ""}
        <button class="btn sec" data-a="tplCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }

  _renderTemplates() {
    const s = this._s, t = this._t, all = s.data.templates || [];
    if (s.td) return `${this._back()}${this._tplForm()}`;
    const row = (x) => `<div class="item wrapit"><div class="main"><div class="t">${esc(this._tplName(x.id))} <small class="muted">· ${esc(t["dir_" + x.direction])}</small></div><div class="chips">${this._tplSlots(x)}</div></div>
      <div class="act">${x.own ? `<button class="btn sec" data-a="tplEdit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>` : ""}
        <button class="btn sec" data-a="tplCopy" data-id="${esc(x.id)}"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.tplCopy)}</button>
        ${x.own ? `<button class="btn danger" data-a="tplDel" data-id="${esc(x.id)}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>` : ""}</div></div>`;
    const own = all.filter((x) => x.own);
    return `${this._back()}<div class="card"><h2>${esc(t.moreTemplates)}</h2><p class="muted">${esc(t.tplIntro)}</p>${s.tplMsg ? `<div class="warn">${esc(s.tplMsg)}</div>` : ""}
      <h3>${esc(t.tplOwn)}</h3>${own.map(row).join("") || `<p class="muted">${esc(t.tplOwnNone)}</p>`}
      <div class="row" style="margin-top:8px"><button class="btn" data-a="tplNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.tplNew)}</button></div>
      <h3 style="margin-top:16px">${esc(t.tplBuiltin)}</h3>${all.filter((x) => !x.own).map(row).join("")}</div>`;
  }
};
