// What to buy, the shopping list and the travel bag.
import { esc } from "./common.js";

export const ShoppingPart = (Base) => class extends Base {
  // ---- what to buy ----
  async _loadShopping() {
    const s = this._s;
    s.buy = null;
    try { s.buy = await this._ws("shopping"); } catch { s.buy = { error: true }; }
    if (s.tab === "shopping") this._render();
  }

  _renderShopping() {
    const s = this._s, t = this._t, b = s.buy;
    const names = (ids) => ids.filter((i) => this._by[i]).map((i) => this._label(i)).join(" + ");
    let body = `<p class="muted">…</p>`;
    if (b && b.error) body = `<div class="warn">${esc(t.errorLoad)}</div>`;
    else if (b) {
      const missing = b.missing.filter((x) => this._by[x.id]).map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))} <span class="chip">${x.mixes.length} ${esc(x.mixes.length === 1 ? t.buyMix : t.buyMixes)}</span></div>
        <div class="b">${x.mixes.slice(0, 3).map((m) => esc(m.name || names(m.ids))).join(" · ")}</div></div>${this._cart(x.id)}</div>`).join("");
      const useful = b.useful.filter((x) => this._by[x.id]).map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div>${this._chips(this._by[x.id].notes)}
        <div class="b">${esc(t.buyPairs.replace("{n}", x.pairs).replace("{m}", b.shelf))}, ${esc(t.buyWith)} ${esc(x.partners.map((i) => this._label(i)).join(", "))}${x.new_notes.length ? ` · ${esc(t.buyNew)} (${esc(x.new_notes.map((n) => this._noteName(n)).join(", "))})` : ""}</div></div><div class="act">${this._wiButton(x.id)}${this._cart(x.id)}</div></div>`).join("");
      const low = s.data.tobaccos.filter((x) => this._isLow(x)).sort((x, y) => (x.lasts_days ?? 9999) - (y.lasts_days ?? 9999) || (x.stock_g ?? 0) - (y.stock_g ?? 0)).map((x) => {
        const best = (this._product(x.id).stores || [])[0];
        const bits = [x.stock_g != null ? t.leftG.replace("{g}", x.stock_g) : "", this._lastsText(x.id), this._minText(x.id), best ? `${best.store} ${this._money(best.price)}` : ""].filter(Boolean);
        return `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div><div class="b">${esc(bits.join(" · "))}</div></div>${this._cart(x.id)}</div>`;
      }).join("");
      body = `<div class="row" style="margin:10px 0"><button class="btn sec" data-a="wiPick"><ha-icon icon="mdi:crystal-ball"></ha-icon>${esc(t.wiTitle)}</button></div>${this._todoBox()}${s.slMsg ? `<p id="slmsg"><b>${esc(s.slMsg)}</b></p>` : ""}${low ? `<h3>${esc(t.buyLow)}</h3><p class="muted">${esc(t.buyLowHint)}</p>${low}` : ""}${this._suLow()}<h3 style="margin-top:16px">${esc(t.buyMissing)}</h3><p class="muted">${esc(missing ? t.buyMissingHint : t.buyMissingNone)}</p>${missing}
        <h3 style="margin-top:16px">${esc(t.buyUseful)}</h3><p class="muted">${esc(useful ? t.buyUsefulHint : t.buyFew)}</p>${useful}`;
    }
    return `${this._back()}<div class="card"><h2>${esc(t.moreShopping)}</h2><p class="muted">${esc(t.buyIntro)}</p>${body}</div>`;
  }

  // ---- shopping list ----
  _cart(id) { return `<button class="btn sec" data-a="slAdd" data-id="${esc(id)}" title="${esc(this._t.slAdd)}" aria-label="${esc(this._t.slAdd)}"><ha-icon icon="mdi:cart-plus"></ha-icon></button>`; }

  // Larder chooses the list itself; else a to-do list that can take entries (feature 1)
  _todoBox() {
    const s = this._s, t = this._t;
    if (this._can("shopping")) return "";
    const lists = Object.values(this._hass.states || {}).filter((x) => x.entity_id.startsWith("todo.") && (Number(x.attributes.supported_features) || 0) & 1);
    if (!lists.length) return `<p class="muted">${esc(t.slNoTodo)}</p>`;
    return `<div class="row"><label class="muted" title="${esc(t.slPickHint)}">${esc(t.slPick)} <select id="todolist"><option value="">${esc(t.slPickNone)}</option>${lists.map((x) => `<option value="${esc(x.entity_id)}" ${x.entity_id === s.data.todo_list ? "selected" : ""}>${esc(x.attributes.friendly_name || x.entity_id)}</option>`).join("")}</select></label></div>`;
  }

  async _setTodo(id) {
    const s = this._s;
    try { await this._ws("set_todo_list", { entity_id: id }); s.data.todo_list = id; s.slMsg = ""; } catch { s.slMsg = this._t.slErr; }
    this._render();
  }

  async _shopAdd(id) {
    const s = this._s, t = this._t, n = this._label(id);
    const show = () => { this._render(); this.shadowRoot.getElementById("slmsg")?.scrollIntoView({ block: "center" }); };
    if (!this._can("shopping") && !s.data.todo_list) { s.slMsg = t.slNoList; show(); return; }
    if (!window.confirm(t.slAsk.replace("{n}", n))) return;
    try {
      const r = await this._ws("shopping_add", { tobacco_id: id });
      s.slMsg = (r.already ? t.slAlready : t.slDone).replace("{n}", n).replace("{l}", r.list);
    } catch (err) { s.slMsg = err?.code === "no_list" ? t.slNoList : `${t.slErr}: ${err?.message || ""}`; }
    show();
  }

  // ---- travel bag ----
  async _loadBag() {
    const s = this._s;
    s.bag = s.bag || { ...s.data.bag, bowls: { ...s.data.bag.bowls } };
    const bowls = Object.fromEntries(Object.entries(s.bag.bowls).filter(([k, n]) => n > 0 && s.data.mixes.some((m) => m.key === k)));
    try {
      s.bagRes = await this._ws("bag", { bowls, ...(s.bag.bowl_g ? { bowl_g: s.bag.bowl_g } : {}) });
      s.bag = { ...s.bagRes.bag };
    } catch { s.bagRes = { error: true, rows: [] }; }
    if (s.tab !== "bag") return;
    // the next field is already in use when the answer comes: keep it, and what was typed there
    const at = this.shadowRoot.activeElement, key = at?.dataset?.a === "bagN" ? at.dataset.k : "", typed = at?.value;
    this._render();
    const again = key ? [...this.shadowRoot.querySelectorAll('[data-a="bagN"]')].find((x) => x.dataset.k === key) : null;
    if (again) { again.focus(); if (again.value !== typed) again.value = typed; again.select(); }
  }

  _bagCopy() {
    const s = this._s, t = this._t, b = s.bag;
    const mixes = s.data.mixes.filter((m) => b.bowls[m.key]).map((m) => `${b.bowls[m.key]}× ${this._mixName(m)}`);
    this._copy([t.moreBag, ...mixes, "", ...s.bagRes.rows.map((x) => `- ${this._label(x.id)}: ${this._num(x.grams)} ${t.g}`), ...this._su().items.filter((i) => i.plan).map((i) => `- ${i.name}: ${this._suPieces(i.use * s.bagRes.bowls)}`)].join("\n"));
  }

  _renderBag() {
    const s = this._s, t = this._t, b = s.bag || s.data.bag, r = s.bagRes;
    const known = (s.data.mixes || []).filter((m) => (!m.suggested || b.bowls[m.key]) && m.ids.every((id) => this._by[id]));
    const mixes = [...known].sort((x, y) => Number(y.favorite) - Number(x.favorite) || (y.rating || 0) - (x.rating || 0) || this._mixName(x).localeCompare(this._mixName(y)));
    const rows = mixes.map((m) => `<div class="item"><div class="main"><div class="t">${m.favorite ? `<span class="heart on" style="cursor:default"><ha-icon icon="mdi:heart"></ha-icon></span> ` : ""}${esc(this._mixName(m))}</div>
        <div class="b">${m.name ? `${esc(m.ids.map((id) => this._label(id)).join(" + "))}<br>` : ""}${esc([m.rating ? "★".repeat(m.rating) : "", this._bowlsText(this._bowls(m.ids, m.shares))].filter(Boolean).join(" · "))}</div></div>
        ${b.bowls[m.key] ? `<button class="btn sec" data-a="bxBag" data-k="${esc(m.key)}" title="${esc(t.bxMixBtn)}" aria-label="${esc(`${this._mixName(m)}: ${t.bxMixBtn}`)}"><ha-icon icon="mdi:archive-arrow-down-outline"></ha-icon></button>` : ""}
        <input type="number" min="0" max="99" step="1" inputmode="numeric" style="width:64px" aria-label="${esc(t.bagBowls)}" data-a="bagN" data-k="${esc(m.key)}" value="${esc(b.bowls[m.key] || "")}" placeholder="0"></div>`).join("");
    let out = `<p class="muted">…</p>`;
    if (r) {
      const made = Object.entries(r.made || {}).map(([k, g]) => `<div class="item"><div class="main"><div class="t">${esc(this._mixName(s.data.mixes.find((m) => m.key === k)))}</div><div class="b">${esc(t.btBag)}</div></div><b style="white-space:nowrap">${esc(this._num(g))} ${esc(t.g)}</b></div>`).join("");
      out = r.error ? `<div class="warn">${esc(t.errorLoad)}</div>` : !r.rows.length && !made ? `<p class="muted">${esc(t.bagEmpty)}</p>` : `<p>${esc(t.bagTotal.replace("{n}", r.bowls).replace("{g}", this._num(r.total_g + Object.values(r.made || {}).reduce((n, g) => n + g, 0))))}</p>${made}
        ${r.rows.map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div>
          <div class="${x.missing_g ? "warn" : "b"}">${esc(x.missing_g == null ? t.bagUnknown : x.missing_g ? t.bagShort.replace("{g}", this._num(x.missing_g)) : t.bagOk)}</div></div>
          <b style="white-space:nowrap">${this._num(x.grams)} ${esc(t.g)}</b>${x.missing_g ? this._cart(x.id) : ""}</div>`).join("")}
        ${this._suNeeds(r.bowls)}<div class="row" style="margin-top:10px"><button class="btn sec" data-a="bagCopy"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.bagCopy)}</button>
          <button class="btn sec" data-a="bagClear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.bagClear)}</button></div>`;
    }
    const todo = r?.rows?.some((x) => x.missing_g) ? this._todoBox() : "";
    return `${this._back()}<div class="card"><h2>${esc(t.moreBag)}</h2><p class="muted">${esc(t.bagIntro)}</p>
      <label class="muted">${esc(t.bagBowlG)} <input type="number" id="bagg" min="1" max="500" step="0.5" style="width:76px" value="${esc(b.bowl_g || s.data.bowl_g || 20)}"></label>
      ${rows || `<p class="muted">${esc(t.bagNone)}</p>`}</div>
      <div class="card"><h2>${esc(t.bagPack)}</h2>${todo}${s.slMsg ? `<p id="slmsg"><b>${esc(s.slMsg)}</b></p>` : ""}${out}</div>`;
  }
};
