// Lists of tobaccos: search, brands, filters, order.
import { PHONE_BRAND_TILES, esc } from "./common.js";

const NO_BRAND = "-"; // a tobacco without a brand has a tile of its own

export const PickerPart = (Base) => class extends Base {
  // show two rows of brand tiles (twelve on a phone); the button only appears when more brands exist
  _fitTiles() {
    for (const grid of this.shadowRoot.querySelectorAll(".tiles")) {
      const tiles = [...grid.querySelectorAll(".tile")];
      for (const x of tiles) x.hidden = false;
      const cols = getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean).length || 1;
      const max = cols <= 3 ? PHONE_BRAND_TILES : cols * 2;
      const more = grid.querySelector(".moretiles");
      if (tiles.length <= max) { if (more) more.hidden = true; continue; }
      if (more) more.hidden = false;
      if (grid.dataset.all === "1") continue;
      for (const x of tiles) x.hidden = Number(x.dataset.rank) >= max;
    }
  }

  _loadFilters() {
    const def = () => ({ allBrands: false, brand: "", q: "", cat: "", base: "", note: "", sort: "name", sortOpen: "opened", open: false, status: "", strength: "", origin: "", place: "", taste: "", tolerate: "", heat: "", limit: 60 });
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem("hookah_mixer_filters2") || "{}"); } catch { saved = {}; }
    const mk = (k) => ({ ...def(), ...(saved[k] || {}), q: "", limit: 60 });
    return { mix: mk("mix"), shelf: mk("shelf"), kinds: mk("kinds"), add: def(), whatif: def() };
  }

  _saveFilters() {
    try {
      const keep = (f) => ({ allBrands: f.allBrands, brand: f.brand, cat: f.cat, base: f.base, note: f.note, sort: f.sort, open: f.open, strength: f.strength, origin: f.origin, place: f.place, taste: f.taste, tolerate: f.tolerate, heat: f.heat });
      localStorage.setItem("hookah_mixer_filters2", JSON.stringify({ mix: keep(this._s.f.mix), shelf: keep(this._s.f.shelf), kinds: keep(this._s.f.kinds) }));
    } catch { /* storage is optional */ }
  }

  // search over name, brand and the notes in both languages (so "Pfirsich" and "peach" both work)
  _hay(t) {
    return `${t.brand} ${t.name} ${t.origin || ""} ${this._codesOf(t.id).join(" ")} ${t.notes.map((n) => `${this._note?.[n]?.de || ""} ${this._note?.[n]?.en || ""} ${n}`).join(" ")}`.toLowerCase();
  }

  _cats(t) {
    return new Set(t.notes.map((n) => this._note?.[n]?.family).filter(Boolean));
  }

  _pickFilter(list, ctx, ignoreBrand = false) {
    const f = this._s.f[ctx], q = f.q.trim().toLowerCase();
    const words = q ? q.split(/\s+/) : [];
    return list.filter((x) => {
      if (!ignoreBrand && f.brand && (x.brand || NO_BRAND) !== f.brand) return false;
      if (f.base && (x.base || "other") !== f.base) return false;
      if (f.note && !x.notes.includes(f.note)) return false;
      if (f.strength && x.strength !== f.strength) return false;
      if (f.origin && x.origin !== f.origin) return false;
      if (ctx === "shelf" && this._placeNow() && !this._at(x.id)) return false;
      if (f.cat && !this._cats(x).has(f.cat)) return false;
      if (!this._opinionFits(x.id, f)) return false;
      if (words.length) { const h = this._hay(x); if (!words.every((w) => h.includes(w))) return false; }
      return true;
    });
  }

  _pickSort(list, ctx) {
    const by = this._s.f[ctx][this._sortKey(ctx)], cmp = new Intl.Collator(this._lang).compare;
    let out;
    if (by === "rating") { const stars = this._tobaccoRatings(); out = [...list].sort((a, b) => stars(b.id) - stars(a.id) || cmp(a.name, b.name)); }
    else if (by === "opened") { const days = (x) => this._daysOpen(x.id) ?? -1; out = [...list].sort((a, b) => days(b) - days(a) || cmp(a.name, b.name)); }
    else if (by === "smoked") { // never comes first, "not known" last
      const last = (x) => this._s.data.smoked?.[x.id] ?? "~";
      out = [...list].sort((a, b) => (last(a) < last(b) ? -1 : last(a) > last(b) ? 1 : cmp(a.name, b.name)));
    } else if (by === "least" || by === "most") { // without a known amount always at the end
      const g = (x) => x.stock_g ?? (by === "least" ? Infinity : -1);
      out = [...list].sort((a, b) => (g(a) === g(b) ? 0 : (g(a) - g(b)) * (by === "least" ? 1 : -1)) || cmp(a.name, b.name));
    } else if (by === "strength") { const lv = { light: 1, medium: 2, strong: 3 }; out = [...list].sort((a, b) => (lv[b.strength] || 0) - (lv[a.strength] || 0) || cmp(a.name, b.name)); }
    else if (["taste", "tolerate", "heat"].includes(by)) out = [...list].sort((a, b) => this._opinionRank(b.id, by) - this._opinionRank(a.id, by) || cmp(a.name, b.name));
    else if (by === "origin") out = [...list].sort((a, b) => (!a.origin - !b.origin) || cmp(a.origin, b.origin) || cmp(a.name, b.name));
    else out = [...list].sort((a, b) => (by === "brand" ? cmp(a.brand, b.brand) || cmp(a.name, b.name) : cmp(a.name, b.name) || cmp(a.brand, b.brand)));
    return out;
  }

  // the open tobaccos have their own order: the one that has been open the longest comes first
  _sortKey(ctx) { return ctx === "shelf" && this._quickNow() === "open" ? "sortOpen" : "sort"; }

  // search field, brand tiles and filters; returns the controls and the filtered, sorted items
  // `fit` (optional): Map id -> rank; then the list keeps the order of fit instead of the chosen sort
  _picker(ctx, all, fit = null) {
    const t = this._t, f = this._s.f[ctx], sk = this._sortKey(ctx);
    const filtered = this._pickFilter(all, ctx);
    const items = fit ? [...filtered].sort((x, y) => (fit.get(x.id) ?? 999) - (fit.get(y.id) ?? 999)) : this._pickSort(filtered, ctx);
    const brandBase = this._pickFilter(all, ctx, true);
    const counts = new Map();
    for (const x of brandBase) {
      const c = counts.get(x.brand) || { n: 0, own: 0 };
      c.n += 1; if (x.owned) c.own += 1;
      counts.set(x.brand, c);
    }
    const brands = [...counts.keys()].sort((a, b) => a.localeCompare(b, this._lang));
    // how many tiles are shown depends on the screen: `_fitTiles` hides the rest after rendering
    const rank = new Map([...brands].sort((x, y) => counts.get(y).n - counts.get(x).n || x.localeCompare(y, this._lang)).map((b, i) => [b, i]));
    const toggleBrands = brands.length
      ? `<div class="moretiles" hidden style="grid-column:1/-1"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="allBrands" data-n="${brands.length}">${esc(f.allBrands ? t.pkFewerBrands : `${t.pkMoreBrands} (${brands.length})`)}</button></div>` : "";
    const tile = (name, label, c) => `<div class="tile" title="${esc(label)}" data-rank="${rank.get(name)}" data-a="pick" data-c="${ctx}" data-k="brand" data-v="${esc(name || NO_BRAND)}">
      <div class="n">${esc(label)}</div><div class="c">${esc(c.n === 1 ? t.pkKind : t.pkKinds.replace("{n}", c.n))}<br>${c.own} ${esc(t.pkOnShelf)}</div></div>`;
    const noTiles = ctx === "shelf"; // the own shelf shows its cards at once, the brand is a filter there
    const tiles = f.brand
      ? `<div class="row" style="margin:8px 0"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="brand" data-v="">${esc(t.pkBack)}</button><strong>${esc(f.brand === NO_BRAND ? t.pkNoBrand : f.brand)}</strong></div>`
      : noTiles ? "" : `<div class="tiles" data-all="${f.allBrands ? 1 : 0}">${brands.map((b) => tile(b, b || t.pkNoBrand, counts.get(b))).join("")}${toggleBrands}</div>`;
    const fams = [...new Set(Object.values(this._note || {}).map((n) => n.family))].filter(Boolean);
    const sel = (key, opts, cur) => `<select data-a="pf" data-c="${ctx}" data-k="${key}"><option value="">${esc(t.pkAny)}</option>${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    const noteOpts = Object.values(this._note || {}).map((n) => [n.key, n[this._lang] || n.key]).sort((a, b) => a[1].localeCompare(b[1], this._lang));
    const active = [f.cat, f.base, f.note, f.strength, f.origin, f.taste, f.tolerate, f.heat, f.brand].filter(Boolean).length;
    const origins = [...new Set(all.map((x) => x.origin).filter(Boolean))].sort((a, b) => a.localeCompare(b, this._lang)).map((o) => [o, o]);
    const panel = f.open ? `<div class="filters">
        ${noTiles ? `<label>${esc(t.brand)}${sel("brand", brands.filter(Boolean).map((x) => [x, x]), f.brand)}</label>` : ""}
        <label>${esc(t.pkCat)}${sel("cat", fams.map((x) => [x, t["fam_" + x] || x]), f.cat)}</label>
        <label>${esc(t.pkBase)}${sel("base", ["virginia", "dark", "honey", "other"].map((x) => [x, t["base_" + x]]), f.base)}</label>
        <label>${esc(t.pkNote)}${sel("note", noteOpts, f.note)}</label>
        <label>${esc(t.pkStrength)}${sel("strength", ["light", "medium", "strong"].map((x) => [x, t["str_" + x]]), f.strength)}</label>
        ${origins.length ? `<label>${esc(t.pkOrigin)}${sel("origin", origins, f.origin)}</label>` : ""}${this._opinionFilters(sel, f)}
        ${fit ? "" : `<label>${esc(t.pkSort)}<select data-a="pf" data-c="${ctx}" data-k="${sk}">
          ${ctx === "shelf" ? `<option value="opened" ${f[sk] === "opened" ? "selected" : ""}>${esc(t.pkByOpened)}</option><option value="smoked" ${f[sk] === "smoked" ? "selected" : ""}>${esc(t.pkBySmoked)}</option>${all.some((x) => x.stock_g != null) || ["least", "most"].includes(f[sk]) ? ["least", "most"].map((v) => `<option value="${v}" ${f[sk] === v ? "selected" : ""}>${esc(t[`pkBy_${v}`])}</option>`).join("") : ""}` : ""}
          <option value="name" ${f[sk] === "name" ? "selected" : ""}>${esc(t.pkByName)}</option>
          <option value="brand" ${f[sk] === "brand" ? "selected" : ""}>${esc(t.pkByBrand)}</option>
          <option value="strength" ${f[sk] === "strength" ? "selected" : ""}>${esc(t.pkByStrength)}</option>
          <option value="origin" ${f[sk] === "origin" ? "selected" : ""}>${esc(t.pkByOrigin)}</option>
          <option value="rating" ${f[sk] === "rating" ? "selected" : ""}>${esc(t.pkByRating)}</option>${this._opinionOrders(f[sk])}</select></label>`}
      </div>` : "";
    const controls = `<div class="row">
        <input type="text" class="full" style="flex:1;min-width:160px" id="pq-${ctx}" placeholder="${esc(t.pkSearch)}" value="${esc(f.q)}">
        <button class="btn sec" data-a="pick" data-c="${ctx}" data-k="open"><ha-icon icon="mdi:filter-variant"></ha-icon>${esc(t.pkFilters)}${active ? ` (${active})` : ""}</button>
        ${active || f.q || (noTiles && this._placeNow()) ? `<button class="btn sec" data-a="pick" data-c="${ctx}" data-k="reset"><ha-icon icon="mdi:filter-remove-outline"></ha-icon>${esc(t.pkReset)}</button>` : ""}
      </div>${panel}${tiles}<p class="muted" style="margin:4px 0">${esc(items.length === 1 ? t.res1 : `${items.length} ${t.pkResults}`)}</p>`;
    const shown = items.slice(0, f.limit);
    const more = items.length > shown.length ? `<div class="row" style="justify-content:center;margin-top:8px"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="more">${esc(t.pkMore)}</button></div>` : "";
    return { controls, items: shown, more, empty: items.length === 0 };
  }

  _clearFilters(ctx) { Object.assign(this._s.f[ctx], { brand: "", q: "", cat: "", base: "", note: "", strength: "", origin: "", place: "", taste: "", tolerate: "", heat: "", limit: 60 }); }

  _pickAction(el) {
    const ctx = el.dataset.c, k = el.dataset.k, f = this._s.f[ctx];
    if (k === "open") f.open = !f.open;
    else if (k === "reset") this._clearFilters(ctx);
    else if (k === "more") f.limit += 60;
    else if (k === "allBrands") f.allBrands = !f.allBrands;
    else if (k === "brand") { f.brand = el.dataset.v; f.limit = 60; }
    this._saveFilters();
    this._render();
  }

  _pickChange(t) {
    const f = this._s.f[t.dataset.c], k = t.dataset.k;
    f[k] = t.value;
    f.limit = 60;
    this._saveFilters();
    this._render();
  }

  // the average stars of the mixes with a tobacco, for all tobaccos at once
  _tobaccoRatings() {
    const sums = new Map();
    for (const m of (this._s.data.mixes || []).filter((x) => x.rating)) for (const id of m.ids) { const [sum, n] = sums.get(id) || [0, 0]; sums.set(id, [sum + m.rating, n + 1]); }
    return (id) => { const [sum, n] = sums.get(id) || [0, 1]; return sum / n; };
  }
};
