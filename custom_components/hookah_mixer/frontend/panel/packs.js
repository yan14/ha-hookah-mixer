// Pack data: opened, price, size, what a mix costs.
import { FRESH_DAYS, esc } from "./common.js";

export const PacksPart = (Base) => class extends Base {
  // ---- pack data: opened date, price, pack size ----
  // Larder's values first, else the own ones (worked out by the integration)
  _extra(id) { return (this._s.data.pack_data || {})[id] || {}; }
  _money(v, digits = 2) {
    const cur = this._hass?.config?.currency;
    try { return new Intl.NumberFormat(this._lang === "de" ? "de-DE" : undefined, { ...(cur ? { style: "currency", currency: cur } : {}), minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v); }
    catch { return v.toFixed(digits); }
  }
  _isLow(x) { return !!x.low; }
  _product(id) { return (this._s.data.products || {})[id] || {}; }
  _lastsText(id) {
    const t = this._t, d = this._by[id]?.lasts_days;
    if (d == null) return "";
    return d > 365 ? t.lastsLong : d <= 1 ? t.lasts1 : t.lastsN.replace("{n}", d);
  }
  _minText(id) {
    const t = this._t, p = this._product(id);
    return [p.min_g ? t.minG.replace("{n}", p.min_g) : "", p.min_packs ? t.minP.replace("{n}", p.min_packs) : ""].filter(Boolean).join(" · ");
  }
  // last price per shop (cheapest first) and how the price changed
  _pricesHtml(id) {
    const t = this._t, p = this._product(id), g = this._extra(id).pack_g;
    const stores = p.stores || [], hist = p.history || [];
    const per = (v) => (g ? ` · ${this._money(v / g, 3)} ${t.exPerG}` : "");
    const rows = stores.map((x, i) => `<div class="statrow wrapit"><span class="n">${esc(x.store)}${i === 0 && stores.length > 1 && x.price < stores[stores.length - 1].price ? ` <span class="chip add">${esc(t.prBest)}</span>` : ""}</span><span class="muted">${esc(this._money(x.price) + per(x.price))}${x.day ? ` · ${esc(this._date(x.day))}` : ""}</span></div>`).join("");
    const line = hist.length > 1 ? `<div class="muted" style="margin-top:4px">${esc(t.prHistory)} ${hist.map((x) => `<span title="${esc([x.day ? this._date(x.day) : "", x.store].filter(Boolean).join(" · "))}">${esc(this._money(x.price))}</span>`).join(" → ")}</div>` : "";
    return rows || line ? `<h2 style="margin-top:14px">${esc(t.prStores)}</h2>${rows}${line}` : "";
  }

  // opened since, what is left and the fill level of the opened pack, in one line
  _packLine(id) {
    const t = this._t, d = this._daysOpen(id);
    const open = ((this._s.data.packs || {})[id] || []).find((p) => p.opened);
    const bits = [d != null ? this._openText(d) : "", open?.left_g != null ? t.leftG.replace("{g}", open.left_g) : "", open?.fill != null ? `${t.fillL} ${open.fill} %` : "", this._bowlsText(this._bowls([id], [100])), this._lastsText(id)].filter(Boolean);
    return bits.length ? `<div class="muted" style="font-size:12px">${esc(bits.join(" · "))}</div>` : "";
  }

  _openText(days) { return days === 0 ? this._t.opToday : this._t.exOpenDays.replace("{n}", days); }
  _hasOpen(id) { return this._daysOpen(id) != null || ((this._s.data.packs || {})[id] || []).some((p) => p.opened); }

  _packsHtml(id) {
    const t = this._t, packs = (this._s.data.packs || {})[id] || [];
    if (!packs.length) return "";
    const w = (label, v) => (v == null ? "" : `${label} ${this._num(v, v % 1 ? 1 : 0)} ${t.g}`);
    return `<h2 style="margin-top:14px">${esc(t.pkTitle)}</h2>${packs.map((p) => {
      const place = [p.area, p.compartment].filter(Boolean).join(" · ");
      const weights = [w(t.pkTare, p.tare_g), w(t.pkNet, p.net_g ?? p.pack_g), w(t.pkGross, p.gross_g)].filter(Boolean).join(" · ");
      const state = [p.opened ? (p.opened_on ? t.pkOpen.replace("{d}", this._date(p.opened_on)) : t.pkOpenNo) : "", p.left_g != null && p.opened ? t.leftG.replace("{g}", p.left_g) : "", p.fill != null ? `${t.fillL} ${p.fill} %` : "", p.best_before ? `${p.use_by ? t.pkUseBy : t.pkBest} ${this._date(p.best_before)}` : "", p.filled_at ? `${t.pkFilled} ${this._date(p.filled_at)}` : ""].filter(Boolean).join(" · ");
      const price = p.price ? [this._money(p.price), p.store, t["src_" + p.price_source] || p.price_source].filter(Boolean).join(" · ") : "";
      return `<div class="why pack">${p.image ? `<img src="${esc(p.image)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ""}<div><b>${esc(p.packs > 1 ? `${p.packs}× ${place}` : place)}</b>${[weights, state, price].filter(Boolean).map((x) => `<div>${esc(x)}</div>`).join("")}</div></div>`;
    }).join("")}`;
  }
  _daysOpen(id) {
    const o = this._extra(id).opened;
    if (!o) return null;
    const d = Math.floor((Date.now() - new Date(`${o}T12:00:00`).getTime()) / 86400000);
    return Number.isFinite(d) && d >= 0 ? d : null;
  }
  // content of a full pack; ``guess``: nobody said it, so the usual size counts
  _packSize(id) { const g = this._extra(id).pack_g; return { g: g || this._s.data.larder.pack_g, guess: !g }; }
  _usesPrices() {
    const data = this._s.data.pack_data || {};
    if (this._priced?.data !== data) this._priced = { data, any: Object.values(data).some((e) => e.price) };
    return this._priced.any;
  }
  // a tobacco without its price or without a known pack size
  _lacksPack(id) { const e = this._extra(id); return !this._by[id]?.notes.length || (this._usesPrices() && (!e.price || !e.pack_g)); }
  _perGram(id) { const e = this._extra(id); return e.price ? e.price / this._packSize(id).g : null; }
  // why the size is not known, and what counts instead
  _sizeWhy(id) {
    const t = this._t, e = this._extra(id), size = this._packSize(id);
    if (!size.guess) return "";
    return (e.rest_g ? t.sizeRest.replace("{r}", this._num(e.rest_g, e.rest_g % 1 ? 1 : 0)) : t.ringGuess).replace("{n}", this._num(size.g, 0));
  }
  // price per pack, its size and the price per gram, in one line
  _priceLine(id) {
    const t = this._t, e = this._extra(id), size = this._packSize(id);
    if (!e.price) return this._usesPrices() ? `<div class="cost">${esc(t.priceNone)}</div>` : "";
    return `<div class="cost">${esc([`${this._money(e.price)} ${t.pricePack}`, size.guess ? "" : `${this._num(size.g, size.g % 1 ? 1 : 0)} ${t.g}`, `${this._money(this._perGram(id), 3)} ${t.exPerG}`, e.store].filter(Boolean).join(" · "))}</div>`;
  }
  // cost of a mix from the grams per tobacco; null unless every tobacco has a price
  _mixCost(ids, grams) {
    if (!grams || grams.length !== ids.length) return null;
    let sum = 0;
    for (let i = 0; i < ids.length; i++) { if (this._by[ids[i]]?.brought) continue; const p = this._perGram(ids[i]); if (p == null) return null; sum += p * grams[i]; }
    return sum;
  }
  // ``bowls``: how many heads or pods the grams are for. Without a cost it says what is missing, a tap leads there.
  _costLine(ids, grams, bowls = 1) {
    if (!grams || grams.length !== ids.length || !this._usesPrices()) return "";
    const mine = ids.map((id) => !this._by[id]?.brought), guest = mine.includes(false); // only the own part costs something
    [ids, grams] = [ids, grams].map((list) => list.filter((_, i) => mine[i]));
    if (!ids.length) return "";
    const t = this._t, c = this._mixCost(ids, grams);
    const fix = (list) => list.map((id) => `<button class="link" data-a="fixPack" data-id="${esc(id)}">${esc(this._label(id))}</button>`).join(", ");
    if (c == null) {
      const known = ids.reduce((sum, id, i) => sum + (this._perGram(id) || 0) * grams[i], 0);
      return `<div class="cost">${known ? `<b>${esc(t.costAtLeast)} ${esc(this._money(known))}</b> · ${esc(t.costMissToo)}` : esc(t.costMissing)} ${fix(ids.filter((id) => this._perGram(id) == null))}</div>`;
    }
    const guess = ids.filter((id) => this._packSize(id).guess);
    return `<div class="cost" title="${esc(t.costHint)}"><b>${esc(t.costLine)} ${esc(this._money(c))}</b>${bowls > 1 ? ` · ${esc(this._money(c / bowls))} ${esc(t.costBowl)}` : ""}${guest ? ` · ${esc(t.vtCost)}` : ""}
      ${guess.length ? `<div class="muted">${esc(t.costGuess.replace("{n}", this._num(this._s.data.larder.pack_g, 0)))} ${fix(guess)}</div>` : ""}</div>`;
  }
  _dryWarn(ids) {
    return ids.map((id) => [id, this._daysOpen(id)]).filter(([, d]) => d != null && d >= FRESH_DAYS)
      .map(([id, d]) => `<div class="warn">⚠ ${esc(this._t.exDry.replace("{n}", this._label(id)).replace("{d}", d))}</div>`).join("");
  }
};
