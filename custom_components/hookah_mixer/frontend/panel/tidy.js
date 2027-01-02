// Order in "My mixes": collections, sorting, and the bin for deleted mixes.
import { esc } from "./common.js";

const MANY = 8; // from so many mixes on, sorting and filtering help
const KEEP = "hookah_mixer_mixlist";
const SORTS = ["recent", "name", "stars", "last", "often", "newest"];

export const TidyPart = (Base) => class extends Base {
  // the choice stays on this device
  _od() {
    const s = this._s;
    if (!s.od) {
      let x = {};
      try { x = JSON.parse(localStorage.getItem(KEEP) || "{}") || {}; } catch { /* storage is optional */ }
      s.od = { sort: SORTS.includes(x.sort) ? x.sort : "recent", set: String(x.set || ""), stock: x.stock === true };
      s.onlyFav = s.onlyFav || x.fav === true;
    }
    if (s.od.set && !(s.data.collections || []).some((c) => c.id === s.od.set)) s.od.set = "";
    return s.od;
  }
  _odKeep() { try { localStorage.setItem(KEEP, JSON.stringify({ ...this._od(), fav: !!this._s.onlyFav })); } catch { /* storage is optional */ } }
  _odClear() { const s = this._s; Object.assign(this._od(), { set: "", stock: false }); Object.assign(s, { onlyFav: false, mixTob: [], mixQ: "", mixMood: null }); }

  _enough(m) { const n = this._bowls(m.ids, m.shares); return n == null ? m.ids.every((id) => this._usable(this._by[id])) : n >= 1; }
  _odFits(m) { const o = this._od(); return (!o.set || m.sets.includes(o.set)) && (!o.stock || this._enough(m)); }
  _odSorted(mixes) {
    const last = (m) => [m.mixed_ts || "", ...(m.diary || []).map((e) => e.ts)].reduce((a, b) => (a > b ? a : b));
    const by = { name: (a, b) => this._mixName(a).localeCompare(this._mixName(b), this._lang), stars: (a, b) => b.rating - a.rating || b.favorite - a.favorite,
      last: (a, b) => (last(a) < last(b) ? 1 : last(a) > last(b) ? -1 : 0), often: (a, b) => b.count - a.count, newest: (a, b) => b.nr - a.nr }[this._od().sort];
    return by ? [...mixes].sort(by) : mixes;
  }

  // collections as soon as there are some, the rest when the list is long or something is chosen
  _odTools(all) {
    const t = this._t, o = this._od(), sets = this._s.data.collections || [], n = (id) => all.filter((m) => m.sets.includes(id)).length;
    const chip = (id, label) => `<button class="chip pick ${o.set === id ? "on" : ""}" data-a="odSet" data-v="${esc(id)}" aria-pressed="${o.set === id}">${esc(label)}</button>`;
    const many = all.length >= MANY || o.sort !== "recent" || o.stock;
    return {
      many,
      sets: sets.length ? `<div class="chips odsets">${chip("", t.odAll)}${sets.map((c) => chip(c.id, `${c.name} (${n(c.id)})`)).join("")}</div>` : "",
      sort: many ? `<label class="odcol"><span class="muted">${esc(t.odSort)}</span><select id="odsort">${SORTS.map((x) => `<option value="${x}" ${o.sort === x ? "selected" : ""}>${esc(t[`odSort_${x}`])}</option>`).join("")}</select></label>` : "",
      stock: many ? `<label class="muted"><input type="checkbox" id="odstock" ${o.stock ? "checked" : ""}> ${esc(t.odStock)}</label>` : "",
    };
  }
  _odCount(shown, all) {
    const s = this._s, o = this._od();
    return shown === all && !s.onlyFav && !o.set && !o.stock ? "" : `<p class="muted odn" role="status">${esc(this._t.odShown.replace("{a}", shown).replace("{n}", all))} <button class="link" data-a="odClear">${esc(this._t.odClear)}</button></p>`;
  }

  // in the details of a mix
  _odMix(m) {
    const s = this._s, t = this._t, k = `data-k="${esc(m.key)}"`;
    const chips = (s.data.collections || []).map((c) => { const on = m.sets.includes(c.id); return `<button class="chip pick ${on ? "on" : ""}" data-a="odPut" ${k} data-v="${esc(c.id)}" aria-pressed="${on}">${esc(c.name)}</button>`; }).join("");
    return `<div class="odmix"><p class="muted">${esc(t.odSets)}</p><div class="chips">${chips}<button class="chip pick" data-a="odNew" ${k}>+ ${esc(t.odNew)}</button></div>${s.odNew === m.key ? this._odField(m.key) : ""}</div>`;
  }
  _odField(key, c = null) {
    const t = this._t;
    return `<div class="row odfield"><input type="text" id="odname" maxlength="40" placeholder="${esc(t.odName)}" aria-label="${esc(t.odName)}" value="${esc(c?.name || "")}">
      <button class="btn" data-a="odSave" data-k="${esc(key)}" data-v="${esc(c?.id || "")}">${esc(t.save)}</button><button class="btn sec" data-a="odStop">${esc(t.cancel)}</button></div>${this._s.odErr ? `<div class="warn" role="status">${esc(t.odErr)}</div>` : ""}`;
  }

  _odUndo() {
    const s = this._s, t = this._t, g = s.odGone;
    if (!g || g.tab !== s.tab) return "";
    return `<div class="odgone ${this._timerBar() ? "up" : ""}" role="status"><span>${esc((g.set ? t.odSetGone : t.odGone).replace("{x}", g.name))}</span><button class="btn sec" data-a="odUndo">${esc(t.bl_undo)}</button></div>`;
  }

  // below the list: the collections to rename or delete, and the bin
  _odFoot() {
    const s = this._s, t = this._t, sets = s.data.collections || [], bin = s.data.bin || [];
    const head = (v, icon, label, n) => `<button class="mrow" data-a="odOpen" data-v="${v}" aria-expanded="${s.odOpen === v}"><ha-icon icon="${icon}"></ha-icon><span>${esc(label)}</span><b class="num">${n}</b><ha-icon class="go" icon="${s.odOpen === v ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>`;
    if (!sets.length && !bin.length) return "";
    const setRows = sets.map((c) => (s.odEdit === c.id ? this._odField("", c) : `<div class="item"><div class="main"><div class="t">${esc(c.name)}</div></div><div class="row"><button class="btn sec" data-a="odEdit" data-v="${esc(c.id)}" aria-label="${esc(`${t.odRename}: ${c.name}`)}">${esc(t.odRename)}</button><button class="btn sec" data-a="odDel" data-v="${esc(c.id)}" aria-label="${esc(`${t.mxDelete}: ${c.name}`)}">${esc(t.mxDelete)}</button></div></div>`)).join("");
    const name = (m) => m.name || m.ids.filter((id) => this._by[id]).map((id) => this._label(id)).join(" + ") || t.gpNoName;
    const sub = (m) => [m.rating ? "★".repeat(m.rating) : "", m.sessions ? (m.sessions === 1 ? t.odSession1 : t.odSessions.replace("{n}", m.sessions)) : "", m.days === 1 ? t.odDay1 : t.odDays.replace("{n}", m.days)].filter(Boolean).join(", ");
    const binRows = bin.map((m) => `<div class="item"><div class="main"><div class="t">${esc(name(m))}</div><div class="b">${esc(sub(m))}</div>
      <div class="row odacts"><button class="btn sec" data-a="odBack" data-k="${esc(m.key)}" aria-label="${esc(`${t.odBack}: ${name(m)}`)}"><ha-icon icon="mdi:restore"></ha-icon>${esc(t.odBack)}</button><button class="btn sec" data-a="odKill" data-k="${esc(m.key)}" aria-label="${esc(`${t.odKill}: ${name(m)}`)}">${esc(t.odKill)}</button></div></div></div>`).join("");
    return `<div class="card mgroup" id="odfoot">${sets.length ? head("sets", "mdi:folder-multiple-outline", t.odSets, sets.length) : ""}${s.odOpen === "sets" && sets.length ? `<div class="odbody"><p class="muted">${esc(t.odSetsHint)}</p>${setRows}</div>` : ""}
      ${bin.length ? head("bin", "mdi:trash-can-outline", t.odBin, bin.length) : ""}${s.odOpen === "bin" && bin.length ? `<div class="odbody"><p class="muted">${esc(t.odBinHint)}</p>${binRows}${bin.length > 1 ? `<button class="link" data-a="odEmpty">${esc(t.odEmpty)}</button>` : ""}</div>` : ""}</div>`;
  }

  async _odDelete(key) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    const kept = !m.suggested, name = this._by[m.ids[0]] || m.name ? this._mixName(m) : this._t.gpNoName;
    if (await this._change("mix_delete", { key }, () => this._reloadMixes()) && kept) { s.odGone = { key, name, tab: s.tab }; this._render(); }
  }
  async _odRestore(key) {
    const s = this._s;
    try { const r = await this._ws("bin_restore", { key }); s.odGone = null; await this._reloadMixes(); if (s.tab === "mixes") { s.mixOpen = r.key; s.mixOrder = null; this._render(); } } catch (err) { this._failed(err); await this._reloadMixes(); }
  }
  async _odSave(el) {
    const s = this._s, name = this.shadowRoot.getElementById("odname")?.value.trim() || "";
    if (!name) return;
    try { await this._ws("collection_save", { name, ...(el.dataset.v ? { collection: el.dataset.v } : {}), ...(el.dataset.k ? { keys: [el.dataset.k] } : {}) }); s.odNew = s.odEdit = ""; s.odErr = false; } catch { s.odErr = true; }
    await this._reloadMixes();
  }

  async _tidyAction(a, el) {
    const s = this._s, t = this._t, key = el.dataset.k, v = el.dataset.v || "";
    if (a === "odSet") { this._od().set = v; this._odKeep(); this._render(); }
    else if (a === "odClear") { this._odClear(); this._odKeep(); this._render(); }
    else if (a === "odOpen") { s.odOpen = s.odOpen === v ? "" : v; s.odEdit = ""; this._render(); }
    else if (a === "odNew") { s.odNew = key; s.odErr = false; this._render("odname"); this.shadowRoot.getElementById("odname")?.focus(); }
    else if (a === "odEdit") { s.odEdit = v; s.odErr = false; this._render(); this.shadowRoot.getElementById("odname")?.focus(); }
    else if (a === "odStop") { s.odNew = s.odEdit = ""; s.odErr = false; this._render(); }
    else if (a === "odSave") this._odSave(el);
    else if (a === "odPut") {
      const m = s.data.mixes.find((x) => x.key === key);
      if (m) this._change("mix_collections", { key, collections: m.sets.includes(v) ? m.sets.filter((x) => x !== v) : [...m.sets, v] }, () => this._reloadMixes());
    }
    else if (a === "odDel") {
      const c = s.data.collections.find((x) => x.id === v);
      try { const r = await this._ws("collection_delete", { collection: v }); s.odGone = { set: v, name: c.name, keys: r.keys, tab: s.tab }; } catch (err) { this._failed(err); }
      await this._reloadMixes();
    }
    else if (a === "odUndo") {
      const g = s.odGone;
      if (!g.set) { this._odRestore(g.key); return; }
      s.odGone = null;
      this._change("collection_save", { name: g.name, collection: g.set, keys: g.keys }, () => this._reloadMixes());
    }
    else if (a === "odBack") this._odRestore(key);
    else if (a === "odKill") { if (window.confirm(t.odKillAsk)) { s.odGone = null; this._change("bin_empty", { key }, () => this._reloadMixes()); } }
    else if (a === "odEmpty") { if (window.confirm(t.odEmptyAsk.replace("{n}", s.data.bin.length))) { s.odGone = null; this._change("bin_empty", {}, () => this._reloadMixes()); } }
  }
};
