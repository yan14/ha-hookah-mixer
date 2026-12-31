// Coals, foil, mouthpieces: how many are left. Deducted and put on the shopping list only when you say so.
import { esc } from "./common.js";

const KINDS = ["coal", "foil", "mouthpiece", "other"], NUMBERS = ["size", "amount", "pack", "low", "per"];

export const SuppliesPart = (Base) => class extends Base {
  _su() { return this._s.data.supplies || { items: [], open: [], log: [], costs: {} }; }
  _suItem(id) { return this._su().items.find((i) => i.id === id); }
  _suPieces(n) { return n === 1 ? this._t.suPiece : this._t.suPieces.replace("{n}", this._num(n, 0)); }
  // what the coals and the rest of a session cost, next to the tobacco and never added to it
  _suCost(key, ts) { const cost = this._su().costs[`${key}@${ts}`]; return cost ? `${this._t.moreSupplies}: ${this._money(cost)}` : ""; }

  // one quiet line where a session was noted: what did it use?
  _suLine() {
    const n = this._su().open.length;
    return n ? `<button class="link rdline suline" data-a="moreItem" data-v="supplies">${esc(n === 1 ? this._t.suLine1 : this._t.suLine.replace("{n}", n))}</button>` : "";
  }
  // for so many bowls: what is enough and what is not
  _suNeeds(bowls) {
    const t = this._t, rows = bowls > 0 ? this._su().items.filter((i) => i.plan).map((i) => ({ i, need: i.use * bowls })) : [];
    if (!rows.length) return "";
    return `<div class="suneeds"><h3>${esc(t.moreSupplies)}</h3>${rows.map(({ i, need }) => `<div class="item"><div class="main"><div class="t">${esc(i.name)}</div><div class="${need > i.amount ? "warn" : "b"}">${esc((need > i.amount ? t.suShort : t.suEnough).replace("{n}", this._num(need - i.amount, 0)).replace("{m}", this._num(i.amount, 0)))}</div></div>
      <b style="white-space:nowrap">${esc(this._suPieces(need))}</b>${need > i.amount ? this._suCart(i) : ""}</div>`).join("")}<p class="muted">${esc(t.suNeedsHint)}</p>${this._s.tab === "evening" && rows.some(({ i, need }) => need > i.amount) ? this._todoBox() : ""}</div>`;
  }
  _suCart(i) { const label = `${i.name}: ${this._t.slAdd}`; return `<button class="btn sec" data-a="suShop" data-id="${esc(i.id)}" title="${esc(this._t.slAdd)}" aria-label="${esc(label)}"><ha-icon icon="mdi:cart-plus"></ha-icon></button>`; }
  // on the page with the shopping hints
  _suLow() {
    const low = this._su().items.filter((i) => i.is_low);
    return low.length ? `<h3>${esc(this._t.moreSupplies)}</h3>${low.map((i) => `<div class="item"><div class="main"><div class="t">${esc(i.name)}</div><div class="b">${esc(this._t.suLeft.replace("{n}", this._suPieces(i.amount)))}</div></div>${this._suCart(i)}</div>`).join("")}` : "";
  }

  async _suDo(type, data) {
    const s = this._s;
    if (s.suBusy) return null; // a double tap is one deduction
    s.suBusy = true;
    let r = null;
    try { r = await this._ws(type, data); s.data.supplies = r.supplies; } catch (err) { this._failed(err); }
    s.suBusy = false;
    this._render();
    return r;
  }
  async _suShop(id) {
    const s = this._s, t = this._t, n = this._suItem(id)?.name;
    const show = () => { this._render(); this.shadowRoot.getElementById("slmsg")?.scrollIntoView({ block: "center" }); };
    if (!n) return;
    if (!this._can("shopping") && !s.data.todo_list) { s.slMsg = t.slNoList; show(); return; }
    if (!window.confirm(t.slAsk.replace("{n}", n))) return;
    try {
      const r = await this._ws("supply_shop", { item: id });
      s.slMsg = (r.already ? t.slAlready : t.slDone).replace("{n}", n).replace("{l}", r.list);
    } catch (err) { s.slMsg = err?.code === "no_list" ? t.slNoList : `${t.slErr}: ${err?.message || ""}`; }
    show();
  }
  _suValue(o, i) { return this._s.suN?.[o.session]?.[i.id] ?? o.parts[i.id] ?? 0; }
  _suRows(o) { return this._su().items.filter((i) => (i.kind === "coal" && o.coals) || o.parts[i.id]); }
  _suParts(o) { return Object.fromEntries(this._suRows(o).map((i) => [i.id, this._suValue(o, i)]).filter(([, n]) => n > 0)); }
  async _suAdd() {
    const el = this.shadowRoot.getElementById("sunew"), kind = this.shadowRoot.getElementById("sukind")?.value || "coal", name = el?.value.trim() || (kind === "other" ? "" : this._t[`su_${kind}`]);
    if (!name) { el?.focus(); return; }
    const size = kind === "coal" ? Number(name.match(/(?:^|\D)(1[5-9]|[2-4]\d|50)(?!\d)/)?.[1]) || null : null;
    const r = await this._suDo("supply_save", { name, kind, ...(size ? { size } : {}) });
    if (r) { this._s.suEdit = r.done; this._render(); this.shadowRoot.getElementById("suamount")?.focus(); }
  }
  _suppliesAction(a, el) {
    const s = this._s, id = el.dataset.id, open = this._su().open.find((o) => o.session === id);
    if (a === "suUse" && open) this._suDo("supply_use", { session: id, parts: this._suParts(open) });
    else if (a === "suSkip") this._suDo("supply_use", { session: id, parts: {} });
    else if (a === "suOne") this._suDo("supply_use", { parts: { [id]: 1 } });
    else if (a === "suBuy") this._suDo("supply_buy", { item: id });
    else if (a === "suUndo") this._suDo("supply_undo", { entry: id });
    else if (a === "suShop") this._suShop(id);
    else if (a === "suEdit") { s.suEdit = s.suEdit === id ? "" : id; this._render(); }
    else if (a === "suAdd") this._suAdd();
    else if (a === "suDel" && window.confirm(this._t.suDelAsk)) this._suDo("supply_delete", { item: id });
  }
  _suppliesChange(el) {
    const { id, f, k } = el.dataset, n = el.value === "" ? null : Math.round(Number(el.value));
    if (k) { ((this._s.suN ||= {})[k] ||= {})[id] = Math.max(0, Math.min(99, n || 0)); this._render(); return; }
    if (!id) return; // the kind of something new
    let value = el.value.trim();
    if (f === "price") value = Number(value.replace(",", ".")) || null;
    else if (NUMBERS.includes(f)) value = n === null || (n <= 0 && f !== "amount") ? (f === "amount" ? 0 : null) : Math.max(Number(el.min), Math.min(Number(el.max), n));
    this._suDo("supply_save", { item: id, [f]: value });
  }

  _suOpen(o) {
    const s = this._s, t = this._t, m = s.data.mixes.find((x) => x.key === o.key), at = `data-id="${esc(o.session)}"`, any = Object.keys(this._suParts(o)).length;
    const said = o.coals ? `${t.suSaid.replace("{x}", o.coals)}${o.fresh ? `, ${t.suFresh.replace("{n}", o.fresh)}` : ""}` : t.suByNumber;
    return `<div class="suopen"><b>${esc(m ? this._mixName(m) : "")}</b><div class="muted">${esc(`${this._date(o.ts)}. ${said}`)}</div>
      ${this._suRows(o).map((i) => `<label class="setrow"><span>${esc(i.name)}<small>${esc(t.suLeft.replace("{n}", this._suPieces(i.amount)))}</small></span><input type="number" inputmode="numeric" min="0" max="99" step="1" data-a="suField" data-k="${esc(o.session)}" data-id="${esc(i.id)}" value="${this._suValue(o, i)}"></label>`).join("")}
      <div class="row"><button class="btn" data-a="suUse" ${at} ${any && !s.suBusy ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.suUse)}</button><button class="btn sec" data-a="suSkip" ${at}>${esc(t.suSkip)}</button></div></div>`;
  }
  _suRow(i) {
    const s = this._s, t = this._t, at = `data-id="${esc(i.id)}"`, open = s.suEdit === i.id;
    const num = (f, label, min, max, hint = "") => `<label class="setrow"><span>${esc(label)}${hint ? `<small>${esc(hint)}</small>` : ""}</span><input type="number" inputmode="numeric" id="su${f}" data-a="suField" data-f="${f}" ${at} min="${min}" max="${max}" step="1" value="${i[f] ?? ""}"></label>`;
    const form = open ? `<div class="crform">${num("amount", t.suAmount, 0, 9999)}${num("pack", t.suPack, 1, 9999)}
      <label class="setrow"><span>${esc(t.suPrice)}</span><input type="text" inputmode="decimal" id="suprice" data-a="suField" data-f="price" ${at} maxlength="8" value="${i.price == null ? "" : esc(this._num(i.price, 2))}"></label>
      ${num("low", t.suLowAt, 1, 9999)}${num("per", t.suPer, 1, 99, i.kind === "coal" ? t.suPerCoal : i.kind === "foil" ? t.suPerFoil : t.suPerHint)}${i.kind === "coal" ? num("size", t.suSize, 15, 50, t.suSizeHint) : ""}
      <label class="tmwhat"><span>${esc(t.crName)}</span><input type="text" class="full" id="suname" data-a="suField" data-f="name" ${at} maxlength="60" value="${esc(i.name)}"></label>
      <button class="link" data-a="suDel" ${at}>${esc(t.suDel)}</button></div>` : "";
    const info = [t.suLeft.replace("{n}", this._suPieces(i.amount)), i.is_low ? t.suIsLow : "", i.use ? t.suUsual.replace("{n}", i.use) : ""].filter(Boolean).join(" · ");
    return `<div class="crrow ${i.is_low ? "due" : ""}" data-supply="${esc(i.id)}"><div class="setrow"><span><b>${esc(i.name)}</b><small>${esc(info)}</small></span>${i.is_low ? this._suCart(i) : ""}</div>
      <div class="row"><button class="btn sec" data-a="suOne" ${at} ${i.amount && !s.suBusy ? "" : "disabled"} aria-label="${esc(`${i.name}: ${t.suOne}`)}"><ha-icon icon="mdi:minus"></ha-icon>1</button>${i.pack ? `<button class="btn sec" data-a="suBuy" ${at} aria-label="${esc(`${i.name}: ${t.suBuy.replace("{n}", i.pack)}`)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.suBuy.replace("{n}", i.pack))}</button>` : ""}<button class="btn sec" data-a="suEdit" ${at} aria-expanded="${open}" aria-label="${esc(`${i.name}: ${t.crChange}`)}">${esc(t.crChange)}</button></div>${form}</div>`;
  }
  _renderSupplies() {
    const s = this._s, t = this._t, { items, open, log } = this._su();
    const done = log.map((e) => { const text = e.parts.map((p) => `${p.n < 0 ? "+" : "−"}${Math.abs(p.n)} ${this._suItem(p.item).name}`).join(", "); return `<div class="statrow"><span class="n"><span class="muted">${esc(this._date(e.ts))}</span><br>${esc(text)}</span><button class="btn sec" data-a="suUndo" data-id="${esc(e.id)}" aria-label="${esc(`${t.bl_undo}: ${text}`)}">${esc(t.bl_undo)}</button></div>`; }).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreSupplies)}</h1><p class="sub">${esc(t.suIntro)}</p></div>
      ${open.length ? `<div class="card hero" id="suopen"><h2>${esc(t.suOpenTitle)}</h2>${open.slice(0, 3).map((o) => this._suOpen(o)).join("")}${open.length > 3 ? `<p class="muted">${esc(t.suMore.replace("{n}", open.length - 3))}</p>` : ""}</div>` : ""}
      ${s.slMsg ? `<div class="card"><p id="slmsg" role="status"><b>${esc(s.slMsg)}</b></p></div>` : ""}
      ${items.length ? `<div class="card">${items.some((i) => i.is_low) ? this._todoBox() : ""}${items.map((i) => this._suRow(i)).join("")}</div>` : ""}
      <div class="card"><h2>${esc(t.suNew)}</h2><div class="sunew"><select id="sukind" aria-label="${esc(t.suKind)}">${KINDS.map((k) => `<option value="${k}">${esc(t[`su_${k}`])}</option>`).join("")}</select><input type="text" id="sunew" maxlength="60" aria-label="${esc(t.crName)}" placeholder="${esc(t.suNewHint)}"><button class="btn sec" data-a="suAdd"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.crAddBtn)}</button></div></div>
      ${done ? `<div class="card"><h2>${esc(t.suLog)}</h2>${done}</div>` : ""}<p class="muted">${esc(t.suHint)}</p>`;
  }
};
