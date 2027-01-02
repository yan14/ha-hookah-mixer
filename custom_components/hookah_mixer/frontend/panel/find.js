// Finding things: the one list of all functions, used by the page "More" and by the search on every page.
import { ICON, MORE_TABS, esc } from "./common.js";

const DOCS = "https://github.com/yan14/ha-hookah-mixer/blob/main/docs";
const MOST = 6; // hits per kind

// lower case and without accents, so "Fruhstuck" finds "Frühstück"
const plain = (text) => String(text ?? "").toLowerCase().replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "");

export const FindPart = (Base) => class extends Base {
  // [group, id, label, icon, attributes]; a group without a heading is only found by the search
  _spots() {
    const t = this._t, larder = this._s.data.larder.status === "ok", page = (id) => `data-a="moreItem" data-v="${id}"`;
    return [
      ["everyday", "timer", t.moreTimer, ICON.timer, page("timer")],
      ["everyday", "evening", t.moreEvening, ICON.evening, page("evening")],
      ["everyday", "visit", t.moreVisit, ICON.visit, page("visit")],
      ["everyday", "boxes", t.moreBoxes, ICON.boxes, page("boxes")],
      ["everyday", "guests", t.moreGuests, ICON.guests, page("guests")],
      ["everyday", "menu", t.moreMenu, ICON.menu, page("menu")],
      ["everyday", "care", t.moreCare, ICON.care, page("care")],
      ["everyday", "limit", t.moreLimit, ICON.limit, page("limit")],
      ["everyday", "supplies", t.moreSupplies, ICON.supplies, page("supplies")],
      ["everyday", "shopping", t.moreShopping, ICON.shopping, page("shopping")],
      ["everyday", "bag", t.moreBag, ICON.bag, page("bag")],
      ["overview", "stats", t.moreStats, ICON.stats, page("stats")],
      ["overview", "days", t.moreDays, ICON.days, page("days")],
      ["overview", "compare", t.moreCompare, ICON.compare, page("compare")],
      ["overview", "year", t.moreYear, ICON.year, page("year")],
      ["overview", "kinds", t.moreKinds, ICON.kinds, page("kinds")],
      ["overview", "gaps", t.moreGaps, ICON.gaps, page("gaps")],
      ...(larder ? [] : [["overview", "count", t.moreCount, ICON.count, page("count")]]),
      ["overview", "blocked", t.bl_never, ICON.blocked, page("blocked")],
      ["setup", "settings", t.setTitle, ICON.settings, page("settings")],
      ["setup", "source", t.srcTitle, "mdi:database-cog-outline", 'data-a="goSource"'],
      ["setup", "profiles", t.headsTitle, ICON.profiles, page("profiles")],
      ["setup", "templates", t.moreTemplates, ICON.templates, page("templates")],
      ["setup", "home", t.moreHome, ICON.home, page("home")],
      ["takeover", "mixIn", t.shImportTitle, "mdi:qrcode-scan", 'data-a="goMixIn"'],
      ["takeover", "kindsIn", t.kindImp, "mdi:file-import-outline", 'data-a="goKindsIn"'],
      ["takeover", "kindsOut", t.kindExp, "mdi:file-export-outline", 'data-a="expList" data-v="kinds"'],
      ...(larder ? [] : [["takeover", "shelfIn", t.shelfImp, "mdi:file-import-outline", 'data-a="goShelfIn"']]),
      ["takeover", "shelfOut", t.shelfExp, "mdi:file-export-outline", 'data-a="expList" data-v="shelf"'],
      ["takeover", "codes", t.fnCodes, "mdi:barcode", 'data-a="goCodes"'],
      ["takeover", "backup", t.moreBackup, ICON.backup, page("backup")],
      ["", "mix", t.tabMix, ICON.mix, 'data-a="tab" data-v="mix"'],
      ["", "mixes", t.tabMixes, ICON.mixes, 'data-a="tab" data-v="mixes"'],
      ["", "shelf", t.tabShelf, ICON.shelf, 'data-a="tab" data-v="shelf"'],
      ["", "put", t.putBtn, "mdi:tray-arrow-down", 'data-a="put"'],
      ["", "ask", t.akMe, "mdi:comment-question-outline", 'data-a="askOpen"'],
      ["", "swipe", t.swTitle, "mdi:gesture-swipe-horizontal", 'data-a="swOpen"'],
      ["", "mood", t.mdTitle, "mdi:emoticon-outline", 'data-a="goMood"'],
      ["", "view", t.moreView, ICON.view, 'data-a="goView"'],
      ["", "labels", t.moreLabels, ICON.labels, 'data-a="lbOpen"'],
      ["", "newKind", t.kindNew, "mdi:plus", 'data-a="goNew"'],
    ];
  }
  _spotRow([, id, label, icon, attrs], count = 0) {
    return `<button class="mrow" ${attrs} data-spot="${id}"><ha-icon icon="${icon}"></ha-icon><span>${esc(label)}</span>${count ? `<b class="num">${count}</b>` : ""}<ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
  }
  _whereLink() { return `<a class="mrow" href="${DOCS}/${this._lang}/find.md" target="_blank" rel="noopener"><ha-icon icon="mdi:sign-direction"></ha-icon><span>${esc(this._t.fnWhere)}</span><ha-icon class="go" icon="mdi:open-in-new"></ha-icon></a>`; }

  // another page of the dashboard, without what was open on the last one
  _goTo(tab, more = {}) {
    Object.assign(this._s, { tab, sharing: null, editing: null, editBack: "", imp: null, adding: false, cmp: "", impMsg: "", gd: null, td: null, headDraft: null, mixOrder: null, ...more });
    this._render();
    window.scrollTo(0, 0);
  }
  _goShow(id) { this.shadowRoot.getElementById(id)?.scrollIntoView({ block: "center" }); }
  _goAction(a) {
    const s = this._s;
    if (a === "goSource") { this._goTo("shelf", { shelfMenu: true, srcOpen: true }); this._goShow("source"); }
    else if (a === "goMixIn") { this._goTo("mixes", { imOpen: true }); this._reloadMixes(); }
    else if (a === "goKindsIn" || a === "goShelfIn") {
      const shelf = a === "goShelfIn";
      this._goTo(shelf ? "shelf" : "kinds", { impMode: shelf ? "shelf" : "kinds" });
      this.shadowRoot.getElementById("impfile")?.click();
    }
    else if (a === "goCodes") { this._goTo("kinds", { codesOpen: true }); this._goShow("codes"); }
    else if (a === "goView") { this._goTo("settings"); this._goShow("viewcard"); }
    else if (a === "goNew") { this._goTo("kinds", { edMsg: "", editing: this._newKind(false) }); this.shadowRoot.getElementById("ename")?.focus(); }
    else if (a === "goMood") {
      this._goTo("mix", s.selected.length ? { waysOpen: true, wayMix: "mood" } : { wayOpen: "mood" });
      this._goShow("ways");
      this.shadowRoot.getElementById("mood")?.focus();
    }
  }

  // ---- the search ----
  _findAction(a, el) {
    const s = this._s, id = el.dataset.id;
    if (a === "fiOpen") {
      if (s.tab !== "find") s.fiFrom = s.tab;
      this._goTo("find", { fiQ: "" });
      this.shadowRoot.getElementById("fiq")?.focus();
    }
    else if (a === "fiClose") this._goTo(s.fiFrom || "mix");
    else if (a === "fiTob") this._showTobacco(this._by[id]);
    else if (a === "fiAll") { this._clearFilters("kinds"); s.f.kinds.q = s.fiQ.trim(); this._goTo("kinds"); }
    else if (a === "fiMixes") { this._odClear(); s.mixQ = s.fiQ.trim(); this._goTo("mixes"); this._mixMoodSoon(); }
    else if (a === "fiGuest") {
      const g = s.data.guests.find((x) => x.id === id);
      if (g) this._goTo("guests", { gd: { ...g, likes: [...g.likes], dislikes: [...g.dislikes] }, gMsg: "" });
    }
  }
  // on the shelf with its card open, otherwise in the list of all kinds
  _showTobacco(x) {
    const s = this._s, tab = x.owned ? "shelf" : "kinds";
    this._clearFilters(tab);
    s.f[tab].q = this._label(x.id);
    if (x.owned) { s.f.shelf.status = ""; s.cardMore = ""; s.cardOpen = x.id; }
    this._goTo(tab);
    if (x.owned) this.shadowRoot.querySelector(".tcard.open")?.scrollIntoView({ block: "center" });
  }

  _findHits(q) {
    const s = this._s, t = this._t, words = plain(q).split(/\s+/).filter(Boolean);
    const all = (text) => { const h = plain(text); return words.every((w) => h.includes(w)); };
    // what begins with the words comes first
    const best = (list, name) => list.map((x) => [plain(name(x)).startsWith(words[0]) ? 0 : 1, x]).sort((a, b) => a[0] - b[0]).map(([, x]) => x);
    return {
      spots: best(this._spots().filter((x) => all(`${x[2]} ${t[`fw_${x[1]}`] || ""}`)), (x) => x[2]),
      tobaccos: best(s.data.tobaccos.filter((x) => all(this._hay(x))), (x) => x.name).sort((a, b) => b.owned - a.owned),
      mixes: best((s.data.mixes || []).filter((m) => !m.suggested && m.ids.every((id) => this._by[id]) && all(`${this._mixName(m)} ${m.note || ""} ${m.ids.map((id) => this._label(id)).join(" ")}`)), (m) => this._mixName(m)),
      guests: best((s.data.guests || []).filter((g) => all(g.name)), (g) => g.name),
    };
  }
  _renderFind() {
    const s = this._s, t = this._t, q = (s.fiQ || "").trim();
    const field = `<div class="ptitle"><h1>${esc(t.fnTitle)}</h1></div><input type="text" enterkeyhint="search" autocomplete="off" class="full" id="fiq" placeholder="${esc(t.fnHint)}" aria-label="${esc(t.fnTitle)}" value="${esc(s.fiQ || "")}">`;
    if (!q) return `${field}<p class="muted" style="margin:14px 6px">${esc(t.fnWhat)}</p><div class="card mgroup">${this._whereLink()}</div>`;
    const hits = this._findHits(q), n = hits.spots.length + hits.tobaccos.length + hits.mixes.length + hits.guests.length;
    const row = (attrs, left, title, sub) => `<button class="mrow" ${attrs}>${left}<span>${esc(title)}${sub ? `<small>${esc(sub)}</small>` : ""}</span><ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
    const group = (title, list, draw, more = "") => (list.length ? `<div class="card mgroup"><h3>${esc(title)}</h3>${list.slice(0, MOST).map(draw).join("")}${more && list.length > MOST ? `<button class="mrow" data-a="${more}"><span>${esc(t.fnAll.replace("{n}", list.length))}</span><ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>` : ""}</div>` : "");
    return `${field}<p class="muted" role="status" style="margin:12px 6px">${esc(n ? (n === 1 ? t.fnHit1 : t.fnHits.replace("{n}", n)) : t.fnNone)}</p>
      ${group(t.fnSpots, hits.spots, (x) => this._spotRow(x))}
      ${group(t.fnTobaccos, hits.tobaccos, (x) => row(`data-a="fiTob" data-id="${esc(x.id)}"`, this._tin(this._color(x.id)), x.name, [x.brand, x.owned ? t.qk_own : ""].filter(Boolean).join(" · ")), "fiAll")}
      ${group(t.tabMixes, hits.mixes, (m) => row(`data-a="openMix" data-k="${esc(m.key)}"`, `<ha-icon icon="${ICON.mixes}"></ha-icon>`, this._mixName(m), m.name ? m.ids.map((id) => this._by[id].name).join(" + ") : ""), "fiMixes")}
      ${group(t.fnGuests, hits.guests, (g) => row(`data-a="fiGuest" data-id="${esc(g.id)}"`, `<ha-icon icon="${ICON.guests}"></ha-icon>`, g.name, ""))}
      ${n ? "" : `<div class="card mgroup">${this._whereLink()}</div>`}`;
  }
  _findButton() {
    const t = this._t, on = this._s.tab === "find", label = on ? t.fnClose : t.fnTitle;
    return `<button class="menu" data-a="${on ? "fiClose" : "fiOpen"}" aria-label="${esc(label)}" title="${esc(label)}"><ha-icon icon="${on ? "mdi:close" : "mdi:magnify"}"></ha-icon></button>`;
  }
  _moreOn() { return this._s.tab === "more" || MORE_TABS.includes(this._s.tab); }

  // ---- the page "What is missing" ----
  _gaps() {
    const s = this._s, t = this._t, packs = s.data.unknown_packs || [], apart = new Set(packs.map((u) => u.tobacco)), prices = this._usesPrices(), grams = new Set(s.data.larder.no_grams);
    const tobaccos = s.data.tobaccos.filter((x) => x.owned && !apart.has(x.id)).map((x) => {
      const e = this._extra(x.id), own = [x.notes.length ? "" : t.noAroma, prices && !e.price ? t.noPrice : "", prices && !e.pack_g ? t.noSize : ""].filter(Boolean);
      return { x, own, larder: grams.has(x.id) };
    }).filter((g) => g.own.length || g.larder).sort((a, b) => b.own.length - a.own.length || this._label(a.x.id).localeCompare(this._label(b.x.id), this._lang));
    return { packs, tobaccos, mixes: (s.data.mixes || []).filter((m) => !m.suggested && m.ids.some((id) => !this._by[id])) };
  }
  _gapCount() { const g = this._gaps(); return g.packs.length + g.tobaccos.length + g.mixes.length; }
  _gapAction(a, el) {
    if (a !== "gpOpen") return;
    const s = this._s, m = s.data.mixes.find((x) => x.key === el.dataset.k);
    Object.assign(s, { locks: null, vd: null, varKey: "", selected: m.ids.filter((id) => this._by[id]), shares: null, usedTemplate: "", matchMsg: "" });
    this._goTo("mix");
    this._refresh();
  }
  _renderGaps() {
    const s = this._s, t = this._t;
    if (s.editing) return this._renderEditor();
    const g = this._gaps(), none = !g.packs.length && !g.tobaccos.length && !g.mixes.length;
    const rows = g.tobaccos.map(({ x, own, larder }) => `<div class="item"><div class="main"><div class="t">${esc(x.name)}</div><div class="b">${esc(x.brand)}</div><div class="chips">${[...own, ...(larder ? [t.gpGrams] : [])].map((v) => `<span class="chip">${esc(v)}</span>`).join("")}</div></div>
      ${own.length ? `<button class="btn sec" data-a="edit" data-id="${esc(x.id)}" aria-label="${esc(`${t.gpFill}: ${this._label(x.id)}`)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.gpFill)}</button>` : ""}</div>`).join("");
    const mixes = g.mixes.map((m) => { // the name of a deleted tobacco is not known any more
      const left = m.ids.filter((id) => this._by[id]), gone = m.ids.length - left.length, names = left.map((id) => this._label(id)).join(" + ");
      return `<div class="item"><div class="main"><div class="t">${esc(m.name || names || t.gpNoName)}</div><div class="b">${esc([m.name ? names : "", gone === 1 ? t.gpGone1 : t.gpGoneN.replace("{n}", gone)].filter(Boolean).join(" · "))}</div>
        <div class="row" style="margin-top:8px">${left.length ? `<button class="btn sec" data-a="gpOpen" data-k="${esc(m.key)}"><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.gpRest)}</button>` : ""}
          <button class="btn sec" data-a="delMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.mxDelete)}</button></div></div></div>`;
    }).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreGaps)}</h1><p class="sub">${esc(none ? t.lacksNone : t.gpIntro)}</p></div>${s.impMsg ? `<div class="okmsg" role="status">${esc(s.impMsg)}</div>` : ""}
      ${g.packs.length ? `<div class="card" id="unknown">${this._unknownList()}</div>` : ""}
      ${rows ? `<div class="card"><h2>${esc(t.gpTobaccos.replace("{n}", g.tobaccos.length))}</h2>${rows}</div>` : ""}
      ${mixes ? `<div class="card"><h2>${esc(t.gpMixes.replace("{n}", g.mixes.length))}</h2><p class="muted">${esc(t.gpMixHint)}</p>${mixes}</div>` : ""}${this._odUndo()}`;
  }
};
