// The page "Shelf": the tobaccos you have, and where they are.
import { esc } from "./common.js";
import { ringSvg } from "./drawing.js";

export const ShelfPart = (Base) => class extends Base {
  async _setAreas(id) {
    const cur = new Set(this._s.data.larder.selected);
    this._s.matchMsg = "";
    if (id === "") cur.clear(); else if (cur.has(id)) cur.delete(id); else cur.add(id);
    await this._change("set_source", { areas: [...cur] });
  }

  // chips for the Larder places: an area, and below it its compartments (shelf, bag, ...)
  _placeChips() {
    const L = this._s.data.larder, t = this._t;
    if (!L.areas.length || (L.own && L.areas.length < 2)) return "";
    const on = (id) => (L.selected.includes(id) ? "on" : "");
    const rows = L.areas.map((a) => `<div class="row" style="margin-top:4px">
        <span class="chip pick ${on(a.area_id)}" data-a="area" data-id="${esc(a.area_id)}">${esc(this._placeName(a.area_id))}</span>
        ${a.compartments.map((c) => `<span class="chip pick ${on(`${a.area_id}|${c}`)}" data-a="area" data-id="${esc(`${a.area_id}|${c}`)}">↳ ${esc(c)}</span>`).join("")}</div>`).join("");
    return `<div style="margin-top:8px"><div class="row"><span class="muted">${esc(t.srcPlaces)}:</span>
        <span class="chip pick ${L.selected.length ? "" : "on"}" data-a="area" data-id="">${esc(t.srcAll)}</span></div>${rows}
      <p class="muted" style="margin:6px 0 0">${esc(t.srcHint)}${this._s.data.tobaccos.some((x) => x.stock_estimate) ? " " + esc(t.srcPlaceHint) : ""}</p></div>`;
  }

  _sourceCard() {
    const L = this._s.data.larder, t = this._t;
    const status = L.status === "ok" ? t.srcOk : L.status === "unavailable" ? t.srcUnavailable : L.status === "missing" ? t.srcMissing : t.srcOff;
    const chips = this._placeChips();
    const gaps = L.no_grams.length ? `<div class="warn">${esc(t.srcNoGrams)} ${esc(L.no_grams.map((id) => this._label(id)).join(", "))} ${esc(t.srcNoGramsTail)}</div>` : "";
    const fresh = L.new ? `<div class="muted" style="margin-top:6px">${L.new} ${esc(t.srcNew)}. ${esc(t.srcNewHint)}</div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(t.srcTitle)}</h2>
        <label class="muted"><input type="checkbox" id="usel" ${L.enabled ? "checked" : ""}> ${esc(t.srcLarder)}</label></div>
      <div class="muted ${L.status === "unavailable" ? "err" : ""}">${esc(status)}</div>${chips}${gaps}${fresh}
      ${this._ownMode() || !this._ownKept() ? "" : `<p class="muted">${esc(t.owKept.replace("{n}", this._ownKept()))}</p>`}${this._weighed() ? `<label class="muted" style="display:block;margin-top:8px">${esc(t.lowSet)} <input type="number" id="lowg" min="1" max="1000" step="1" style="width:70px" value="${esc(L.low_g)}"> ${esc(t.g)}</label><label class="muted" style="display:block;margin-top:8px">${esc(t.packSet)} <input type="number" id="packg" min="1" max="5000" step="1" style="width:70px" value="${esc(L.pack_g)}"> ${esc(t.g)}</label><p class="muted" style="margin:4px 0 0">${esc(t.packHint)}</p>${Object.values(this._s.data.products || {}).some((p) => p.min_g || p.min_packs) ? `<p class="muted" style="margin:4px 0 0">${esc(t.minHint)}</p>` : ""}` : ""}</div>`;
  }

  _ownKept() { return Object.values(this._s.data.own.packs).flat().length; }
  async _setOwned(ids, owned) {
    await this._change("set_owned", { ids, owned });
  }

  _markAll(owned) {
    // everything the list of kinds shows right now (search, brand and filters apply)
    const ids = this._pickFilter(this._s.data.tobaccos, "kinds").filter((t) => t.owned !== owned).map((t) => t.id);
    if (!ids.length || !window.confirm(this._t[owned ? "markAllQ" : "markNoneQ"].replace("{n}", ids.length))) return;
    this._setOwned(ids, owned);
  }

  // ---- a bought tobacco goes on the own shelf ----
  async _putOnShelf(id) {
    const s = this._s;
    s.addMsg = s.addErr = "";
    if (await this._change("set_owned", { ids: [id], owned: true })) {
      s.addMsg = this._t.putDone.replace("{x}", this._label(id));
      if (this._ownMode()) this._owStart(id);
      if (this._isCode(s.f.add.q)) s.f.add.q = ""; // ready for the next pack
      this._render();
    }
  }

  _renderAdd() {
    const s = this._s, t = this._t, L = s.data.larder;
    const close = `<button class="btn sec back" data-a="putClose"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.tabShelf)}</button>`;
    if (L.status === "ok") return `${close}<div class="card"><h2>${esc(t.putBtn)}</h2><p>${esc(t.putLarder)}</p>
      ${this._hass?.panels?.larder ? `<div class="row"><button class="btn" data-a="openLarder" data-v="putaway"><ha-icon icon="mdi:barcode-scan"></ha-icon>${esc(t.putScan)}</button><button class="btn sec" data-a="openLarder" data-v="add"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.putHand)}</button></div>` : ""}</div>`;
    const pk = this._picker("add", s.data.tobaccos), q = s.f.add.q.trim();
    const create = (cls, label) => `<button class="btn ${cls}" data-a="new" data-v="shelf"><ha-icon icon="mdi:plus"></ha-icon>${esc(label)}</button>`;
    const rows = pk.items.map((x) => this._tobaccoRow(x, x.owned ? `<span class="muted"><ha-icon icon="mdi:check"></ha-icon> ${esc(t.putThere)}</span>${this._ownMode() ? `<button class="btn sec" data-a="owAdd" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.owNew)}</button>` : ""}` : `<button class="btn" data-a="putGo" data-id="${esc(x.id)}"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.putGo)}</button>`)).join("");
    const hit = pk.empty ? this._codeBox(q) : "";
    const none = pk.empty ? `<div class="putnone">${hit || `<p>${esc(t.putNone)}</p>`}${hit.includes("codehit") ? "" : create("", t.putNew)}</div>` : "";
    const other = !pk.empty && q ? `<div class="row putother"><span class="muted">${esc(t.putMissing)}</span>${create("sec", t.putNew)}</div>` : "";
    return `${close}<div class="card"><h2>${esc(t.putTitle)}</h2><p class="muted">${esc(t.putHint)}</p>
      ${s.addMsg ? `<div class="okmsg" role="status"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(s.addMsg)}</div>` : ""}
      ${s.addErr ? `<div class="warn" role="alert">${esc(s.addErr)}</div>` : ""}
      ${this._owAdding()}
      <div class="row" id="eanrow" style="margin-bottom:12px">${this._eanButtons("add")}</div>
      ${pk.controls}${none}${rows}${pk.more}${other}</div>`;
  }

  // how much was bought: nothing has to be said
  _owAdding() {
    const s = this._s, t = this._t;
    if (!s.ow || s.ow.pack || !this._ownMode()) return s.owSaid ? `<div class="okmsg" role="status"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(`${this._label(s.owSaid.id)}: ${s.owSaid.text}`)}</div>` : "";
    return `<div class="why"><b>${esc(this._label(s.ow.id))}</b><p class="muted">${esc(t.owHint)}</p>${this._owForm()}</div>`;
  }

  // ---- all kinds of tobacco Mixmaker knows ----
  _renderKinds() {
    const s = this._s, t = this._t, fromLarder = s.data.larder.status === "ok";
    if (s.imp) return this._renderImport();
    if (s.editing) return this._renderEditor();
    const pk = this._picker("kinds", s.data.tobaccos);
    const rows = pk.items.map((x) => this._tobaccoRow(x, `${fromLarder ? (x.owned ? `<span class="muted">${esc(t.putThere)}</span>` : "") : `<label class="muted have"><input type="checkbox" data-a="owned" data-id="${esc(x.id)}" ${x.owned ? "checked" : ""}> ${esc(t.qk_own)}</label>`}${x.owned ? "" : this._wiButton(x.id)}
      <button class="btn sec" data-a="edit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>`)).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreKinds)}</h1><p class="sub">${esc(t.kindsCount.replace("{n}", s.data.tobaccos.length))}</p></div>
      <p class="muted" style="margin:0 6px 12px">${esc(t.kindsHint)}</p>
      <div class="row"><button class="btn" data-a="new" data-v="kind"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.kindNew)}</button>
        <button class="btn sec" data-a="impPick" data-v="kinds"><ha-icon icon="mdi:file-import-outline"></ha-icon>${esc(t.kindImp)}</button>
        <button class="btn sec" data-a="expList" data-v="kinds" title="${esc(t.expHint)}"><ha-icon icon="mdi:file-export-outline"></ha-icon>${esc(t.kindExp)}</button>${this._impInput()}</div>
      ${s.impMsg ? `<div class="okmsg" role="status">${esc(s.impMsg)}</div>` : ""}
      <div style="margin-top:14px">${this._codesCard()}</div>
      <div class="card" style="margin-top:14px">${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}
      ${fromLarder || pk.empty ? "" : `<div class="row" style="margin:6px 0"><button class="btn sec" data-a="markAll"><ha-icon icon="mdi:check-all"></ha-icon>${esc(t.markAll)}</button>
        <button class="btn sec" data-a="markNone"><ha-icon icon="mdi:checkbox-blank-off-outline"></ha-icon>${esc(t.markNone)}</button></div>`}${rows}${pk.more}</div>`;
  }

  // which tobaccos the shelf shows: all I have, the open ones or what is almost empty
  // ---- where a tobacco lies: areas and compartments of Larder ----
  _placeNow() { return Object.keys(this._s.data.places || {}).length ? this._s.f.shelf.place : ""; }
  _at(id, key = this._placeNow()) { return (this._s.data.places || {})[id]?.[key]; }
  _placeName(key) {
    const [area, ...part] = key.split("|"), name = this._s.data.larder.areas.find((a) => a.area_id === area)?.name || (area === "own:" ? this._t.owNoPlace : area.replace(/^own:/, ""));
    return part.length ? `${name}, ${part.join("|")}` : name;
  }
  // every place with how many of the tobaccos lie there; the chosen one stays in the list, also when it is empty now
  _placeOptions(all) {
    const now = this._placeNow(), count = new Map(now ? [[now, 0]] : []);
    for (const x of all) for (const key of Object.keys((this._s.data.places || {})[x.id] || {})) count.set(key, (count.get(key) || 0) + 1);
    return [...count].sort((a, b) => this._placeName(a[0]).localeCompare(this._placeName(b[0]), this._lang, { numeric: true })).map(([key, n]) => [key, `${this._placeName(key)} (${n})`]);
  }
  // always in view: the choice of the place, as soon as there is more than one
  _placePick(own) {
    const t = this._t, now = this._placeNow(), list = this._placeOptions(own);
    if (list.length < 2 && !now) return "";
    return `<label class="placepick ${now ? "on" : ""}"><ha-icon icon="mdi:map-marker-outline"></ha-icon><select data-a="pf" data-c="shelf" data-k="place" aria-label="${esc(t.pkPlace)}"><option value="">${esc(t.pkAllPlaces)}</option>${list.map(([v, l]) => `<option value="${esc(v)}" ${v === now ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
  }
  // only what lies there: the ring and the order by what is left go by the amount in this place
  _thereOnly(x) { const at = this._placeNow() && this._at(x.id); return at ? { ...x, stock_g: at.grams, stock_estimate: at.estimate } : x; }
  // the exact places; the area alone only when no compartment is known in it
  _placeLine(id) {
    const keys = Object.keys((this._s.data.places || {})[id] || {}), exact = keys.filter((k) => k.includes("|") || !keys.some((x) => x.startsWith(`${k}|`)));
    return exact.length && exact.join() !== "own:" ? `<div class="muted placeline"><ha-icon icon="mdi:map-marker-outline"></ha-icon>${esc(exact.map((k) => this._placeName(k)).join("; "))}</div>` : "";
  }

  _quickNow() { return this._s.f.shelf.status || "own"; }
  _quick(v) {
    const f = this._s.f.shelf;
    f.status = ["open", "low", "lacks"].includes(v) ? v : "";
    f.limit = 60; this._s.cardOpen = "";
    this._saveFilters();
    this._render();
  }

  // how full the open pack is; whole packs do not count, so two full ones are full
  _fill(x) {
    const size = this._extra(x.id).pack_g || this._s.data.larder.pack_g;
    if (x.stock_g == null || !size) return null;
    return x.stock_g <= 0 ? 0 : x.stock_g / (size * Math.ceil(x.stock_g / size - 1e-6));
  }

  // by the diary and Larder's history; "not since it came" only when that is known
  _smokedText(id) {
    const t = this._t, last = this._s.data.smoked?.[id];
    if (last === undefined) return t.lsUnknown;
    if (!last) return t.lsNever;
    const days = Math.round((new Date(`${this._today()}T12:00`) - new Date(`${new Date(last).toLocaleDateString("sv-SE")}T12:00`)) / 864e5);
    return days <= 0 ? t.lsToday : days === 1 ? t.lsYesterday : t.lsDays.replace("{n}", days);
  }

  _shelfCard(x, fromLarder) {
    const s = this._s, t = this._t, open = s.cardOpen === x.id, low = this._isLow(x), days = x.owned ? this._daysOpen(x.id) : null;
    const known = this._weighed() && x.owned && x.stock_g != null, fill = known ? this._fill(x) : null, pay = this._extra(x.id).price, prices = x.owned && this._usesPrices();
    const guess = known || prices ? this._sizeWhy(x.id) : "";
    const price = !prices ? "" : `<small>${pay ? esc(this._money(pay)) : `<em>${esc(t.noPrice)}</em>`}${this._packSize(x.id).guess ? ` · <em>${esc(t.noSize)}</em>` : ""}</small>`;
    const hub = known ? `${x.stock_estimate ? `<small>${esc(t.srcUpTo)}</small>` : ""}${esc(this._num(x.stock_g, x.stock_g % 1 && x.stock_g < 100 ? 1 : 0))} ${esc(t.g)}` : `<ha-icon icon="mdi:check"></ha-icon>`;
    const line = low ? `<small class="low">${esc(t.low)}</small>${days != null ? `<small>${esc(this._openText(days))}</small>` : ""}` : days != null ? `<small>${esc(this._openText(days))}</small>` : fromLarder && !known ? `<small>${esc(t.srcUnknown)}</small>` : "";
    const acts = open ? `<div class="more">${this._brandLine(x)}${x.custom ? `<span class="chip">${esc(t.own)}</span>` : ""}${x.owned ? this._placeLine(x.id) + this._packLine(x.id) + this._priceLine(x.id) : ""}${x.owned ? `<div class="muted smokedline"><ha-icon icon="mdi:history"></ha-icon>${esc(this._smokedText(x.id))}</div>` : ""}${guess ? `<div class="muted" style="font-size:12px">${esc(guess)}</div>` : ""}${this._chips(x.notes)}${this._opinionBox(x.id)}
        <div class="row" style="margin-top:10px;justify-content:center">
        ${x.owned ? `<button class="btn" data-a="mixWith" data-id="${esc(x.id)}" title="${esc(t.mixWithHint)}"><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.mixWith)}</button>` : ""}
        <button class="btn sec" data-a="edit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>
        ${x.owned ? `${this._hasOpen(x.id) ? "" : `<button class="btn sec" data-a="opened" data-id="${esc(x.id)}" title="${esc(t.opHint)}"><ha-icon icon="mdi:package-variant"></ha-icon>${esc(t.opBtn)}</button>`}<button class="btn sec" data-a="usedUp" data-id="${esc(x.id)}" title="${esc(t.usedUpHint)}"><ha-icon icon="mdi:package-variant-closed-remove"></ha-icon>${esc(t.usedUp)}</button>${this._canTin(x.id) ? `<button class="btn sec" data-a="tnAsk" data-id="${esc(x.id)}" aria-expanded="${s.tin?.id === x.id}" title="${esc(t.tnHint)}"><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.tnBtn)}</button>` : ""}` : ""}${this._jump(x.id, true)}</div>${x.owned ? this._ownBox(x.id) : ""}${this._tinBox(x.id)}${this._cardMore(x.id)}</div>` : "";
    return `<div class="tcard ${open ? "open" : ""}">
      <button class="face" data-a="card" data-id="${esc(x.id)}" aria-expanded="${open}"><span class="ring" title="${esc(known ? guess || t.ringHint : "")}">${ringSvg(this._color(x.id), fill)}<b>${hub}</b></span>
        <strong>${esc(x.name)}</strong><span>${esc(x.brand)}</span>${price}${x.owned && !x.notes.length ? `<small><em>${esc(t.noAroma)}</em></small>` : ""}${line}${x.owned && !open && s.f.shelf[this._sortKey("shelf")] === "smoked" ? `<small>${esc(this._smokedText(x.id))}</small>` : ""}${this._opinionLine(x.id)}</button>
      ${fromLarder ? "" : `<label class="have"><input type="checkbox" data-a="owned" data-id="${esc(x.id)}" ${x.owned ? "checked" : ""}> ${esc(t.haveIt)}</label>`}${acts}</div>`;
  }

  // packs, prices per shop and the history, without opening the editor
  _cardMore(id) {
    const s = this._s, t = this._t, on = s.cardMore === id, packs = !this._ownMode() && !!(s.data.packs || {})[id]?.length;
    const above = on ? (packs ? this._packsHtml(id) : "") + this._pricesHtml(id) : "";
    return `<button class="fold" data-a="cardMore" data-id="${esc(id)}" aria-expanded="${on}"><span><b>${esc(packs ? t.cardPacks : t.histTitle)}</b></span><ha-icon icon="${on ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${on ? `<div class="cardmore ${above ? "" : "solo"}">${above}${this._histHtml(id) || `<p class="muted">…</p>`}${(s.data.mixes || []).some((m) => m.ids.includes(id) && m.diary?.length) ? this._learnHtml({ tobacco_id: id }) : ""}</div>` : ""}`;
  }

  // the mixer starts with this tobacco and mixes at once
  async _mixWith(id) {
    const s = this._s;
    Object.assign(s, { locks: null, vd: null, varKey: "", selected: [id], shares: null, usedTemplate: "", discAsk: "", swap: null, sharing: null, matchMsg: "", tab: "mix" });
    this._render();
    window.scrollTo(0, 0);
    await this._refresh();
    if (s.tab === "mix" && s.selected.length === 1 && s.selected[0] === id) await this._match(false, true);
  }

  // where the stock comes from, in words
  _sourceWords() {
    const L = this._s.data.larder, t = this._t;
    if (L.own) return `${t.owSource}${L.selected.length ? `: ${L.selected.map((key) => this._placeName(key)).join("; ")}` : ""}`;
    if (L.status !== "ok") return L.status === "unavailable" ? t.srcUnavailable : t.srcOff;
    return `Larder: ${L.selected.length ? L.selected.map((key) => this._placeName(key)).join("; ") : t.srcAllPlaces}`;
  }
  // rarely needed: the source and the files
  _shelfMenu(own, fromLarder) {
    const s = this._s, t = this._t, broken = s.data.larder.status === "unavailable", open = !!s.shelfMenu || broken, srcOpen = s.srcOpen || broken;
    return `<button class="fold" style="margin-top:0" data-a="shelfMenu" aria-expanded="${open}"><span><b>${esc(t.shMenu)}</b><small>${esc(this._sourceWords())}</small></span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${open ? `<div class="mixmenu" id="shelfmenu"><button class="btn sec" data-a="srcToggle" aria-expanded="${srcOpen}"><ha-icon icon="mdi:database-cog-outline"></ha-icon><span>${esc(t.srcTitle)}</span></button>
        <button class="btn sec" data-a="moreItem" data-v="gaps"><ha-icon icon="mdi:clipboard-check-outline"></ha-icon><span>${esc(t.moreGaps)}</span></button>
        ${this._ownMode() ? `<button class="btn sec" data-a="moreItem" data-v="count"><ha-icon icon="mdi:clipboard-list-outline"></ha-icon><span>${esc(t.moreCount)}</span></button>` : ""}
        ${fromLarder ? "" : `<button class="btn sec" data-a="impPick" data-v="shelf"><ha-icon icon="mdi:file-import-outline"></ha-icon><span>${esc(t.shelfImp)}</span></button>`}
        <button class="btn sec" data-a="expList" data-v="shelf" title="${esc(t.shelfExpHint)}" ${own.length ? "" : "disabled"}><ha-icon icon="mdi:file-export-outline"></ha-icon><span>${esc(t.shelfExp)}</span></button></div>
        ${srcOpen ? `<div style="margin-top:12px" id="source">${this._sourceCard()}${fromLarder ? `<p class="muted" style="margin:0 6px 10px">${esc(t.shelfImpLarder)}</p>` : ""}</div>` : ""}` : ""}`;
  }

  _renderShelf() {
    const s = this._s, t = this._t;
    if (s.imp) return this._renderImport();
    if (s.editing) return this._renderEditor();
    const L = s.data.larder, fromLarder = L.status === "ok", quick = this._quickNow(), own = s.data.tobaccos.filter((x) => x.owned);
    if (s.adding) return this._renderAdd();
    const pool = quick === "open" ? own.filter((x) => this._hasOpen(x.id)) : quick === "low" ? own.filter((x) => this._isLow(x)) : quick === "lacks" ? own.filter((x) => this._lacksPack(x.id)) : own;
    const pk = this._picker("shelf", pool.map((x) => this._thereOnly(x))), low = own.filter((x) => this._isLow(x)).length;
    const sub = own.length ? [own.length === 1 ? t.tob1 : t.shelfCount.replace("{n}", own.length), low ? t.shelfLow.replace("{n}", low) : ""].filter(Boolean).join(", ") : t.shelfNone;
    const quicks = ["own", "open", ...(this._weighed() ? ["low"] : []), ...(quick === "lacks" || own.some((x) => this._lacksPack(x.id)) ? ["lacks"] : [])].map((v) => `<button class="chip pick ${quick === v ? "on" : ""}" data-a="quick" data-v="${v}" aria-pressed="${quick === v}">${esc(t["qk_" + v])}${v === "lacks" ? ` (${own.filter((x) => this._lacksPack(x.id)).length})` : ""}</button>`).join("");
    return `<div class="ptitle"><h1>${esc(t.tabShelf)}</h1><p class="sub">${esc(sub)}</p></div>
      <button class="btn big putbtn" data-a="put"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.putBtn)}</button>
      ${this._shelfMenu(own, fromLarder)}${this._impInput()}
      ${s.impMsg ? `<div class="okmsg" role="status">${esc(s.impMsg)}</div>` : ""}
      ${this._owSaidHtml()}${this._unknownCard()}
      ${own.length ? `<div class="row quicks">${quicks}${this._placePick(own)}</div>${quick === "lacks" && !pool.length ? `<p class="okmsg" role="status">${esc(t.lacksNone)}</p>` : `${pk.controls}${this._placeNow() ? `<p class="muted" style="margin:4px 0">${esc(t.pkOnlyThere.replace("{x}", this._placeName(this._placeNow())))}</p>` : ""}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}`}<div class="tcards">${pk.items.map((x) => this._shelfCard(x, fromLarder)).join("")}</div>${pk.more}`
        : `<p class="muted" style="margin:16px 6px">${esc(t.shelfHint)}</p>`}`;
  }
};
