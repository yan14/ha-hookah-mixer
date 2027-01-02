// The page "My mixes": saved mixes, variations, stand-ins.
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";

export const MixesPart = (Base) => class extends Base {
  _keyIds(key) {
    const m = (this._s.data.mixes || []).find((x) => x.key === key);
    return m ? m.ids : key === this._curKey() ? this._s.selected : [];
  }

  _rateClick(el) {
    const s = this._s, key = el.dataset.k, ids = this._keyIds(key);
    if (ids.length < 2) return;
    const cur = (s.data.mixes || []).find((x) => x.key === key);
    const fromMixer = key === this._curKey();
    const patch = el.dataset.a === "fav" ? { favorite: !cur?.favorite } : { rating: cur?.rating === Number(el.dataset.n) ? 0 : Number(el.dataset.n) };
    this._saveMix(fromMixer ? s.selected : ids, patch, fromMixer ? s.shares : null, fromMixer ? this._amount() : null, key);
  }

  // only the mixes and what depends on them: Larder is not asked, the tobaccos stay as they are
  async _fetchMixes() { Object.assign(this._s.data, await this._ws("mixes")); }
  async _reloadMixes() {
    try { await this._fetchMixes(); } catch { return; } // the list stays as it was
    this._render();
    if (this._s.learn?.data) this._lnFetch(this._s.learn);
  }

  // ---- stand-ins for a tobacco of a saved mix that is missing ----
  async _findSubs(key, missing) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    s.subs[`${key}:${missing}`] = "loading";
    this._render();
    try {
      const r = await this._ws("substitutes", { ids: m.ids, missing, ...this._wishes() });
      s.subs[`${key}:${missing}`] = r.substitutes;
    } catch { s.subs[`${key}:${missing}`] = []; }
    this._render();
  }

  // open the mix in the mixer with the stand-in at the place of the missing tobacco; shares and grams stay
  _swapIn(key, missing, sub) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m || !m.ids.includes(missing) || !this._by[sub] || m.ids.includes(sub)) return;
    s.locks = null;
    s.vd = null; s.varKey = "";
    s.selected = m.ids.map((x) => (x === missing ? sub : x));
    s.shares = m.shares ? [...m.shares] : null;
    if (m.total_g) this._setTotal(m.total_g);
    s.tab = "mix"; s.matchMsg = this._t.subOpened; s.usedTemplate = "";
    this._refresh();
  }

  _openMix(key) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    s.locks = null; s.vd = null; s.varKey = m.variant ? m.key : "";
    s.selected = [...m.ids]; s.shares = m.shares ? [...m.shares] : null;
    if (m.total_g) this._setTotal(m.total_g);
    s.tab = "mix"; s.matchMsg = ""; s.sharing = null;
    this._refresh();
    window.scrollTo(0, 0);
  }
  _usedText(m) { return esc(!m.count ? this._t.used0 : m.count === 1 ? this._t.used1 : `${m.count} ${this._t.mxUsed}`); }

  _mixKey(ids) { return [...ids].sort().join("|"); }
  // the key of what is in the mixer: a saved variation has its own one, a new variation none yet
  _curKey() {
    const s = this._s, key = this._mixKey(s.selected);
    return s.vd ? "draft" : s.varKey && s.varKey.replace(/#\d+$/, "") === key ? s.varKey : key;
  }
  _mixEntry(ids) { const key = ids === this._s.selected ? this._curKey() : this._mixKey(ids); return (this._s.data.mixes || []).find((m) => m.key === key); }

  async _saveMix(ids, patch, shares, total, key) {
    const s = this._s;
    if (s.vd && ids === s.selected) { if (!(await this._draftSave())) return; }
    const extra = { key: ids === s.selected ? this._curKey() : key || this._mixKey(ids) };
    if (shares && shares.length === ids.length) extra.shares = shares;
    if (total) extra.total_g = Number(total);
    s.subs = {};
    await this._change("mix_save", { ids, ...extra, ...patch }, () => this._reloadMixes());
  }

  // ---- variations: a second version next to a saved mix, and which one won ----
  _root(m) { return m.of || m.key; }
  _group(root) { return (this._s.data.mixes || []).filter((m) => m.key === root || m.of === root).sort((a, b) => (a.key === root ? -1 : b.key === root ? 1 : a.ts < b.ts ? -1 : 1)); }
  _mixName(m) { return m.name || m.ids.map((id) => this._label(id)).join(" + "); }

  _varStart(key) {
    const s = this._s, t = this._t, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    const root = (s.data.mixes || []).find((x) => x.key === this._root(m)) || m, n = this._group(root.key).length + 1;
    s.vd = { of: m.key, ids: [...m.ids], shares: m.shares ? [...m.shares] : null, name: root.name ? t.varName.replace("{x}", root.name.slice(0, 44)).replace("{n}", n) : t.varNameless.replace("{n}", n), msg: "" };
    s.locks = null; s.varKey = ""; s.selected = [...m.ids]; s.shares = m.shares ? [...m.shares] : null; s.tab = "mix"; s.matchMsg = ""; s.usedTemplate = ""; s.sharing = null;
    if (m.total_g) this._setTotal(m.total_g);
    this._refresh().then(() => { if (s.vd && !s.vd.shares) s.vd.shares = [...(s.shares || [])]; });
    window.scrollTo(0, 0);
  }
  _draftSame() {
    const s = this._s, was = new Map(s.vd.ids.map((id, i) => [id, s.vd.shares?.[i]]));
    return s.selected.length === was.size && s.selected.every((id, i) => was.has(id) && Math.abs((was.get(id) ?? s.shares?.[i]) - (s.shares?.[i] ?? 0)) < 0.05);
  }
  async _draftSave() {
    const s = this._s, t = this._t;
    if (s.selected.length < 2 || !s.shares || this._draftSame()) { s.vd.msg = t.varSame; this._render(); return false; }
    try {
      const r = await this._ws("mix_variant", { of: s.vd.of, ids: s.selected, shares: s.shares, name: s.vd.name.trim().slice(0, 60), total_g: this._amount() });
      s.vd = null; s.varKey = r.mix.variant ? r.mix.key : "";
      return true;
    } catch { s.vd.msg = t.varExists; this._render(); return false; }
  }
  _draftBar() {
    const s = this._s, t = this._t;
    if (!s.vd) return "";
    const m = (s.data.mixes || []).find((x) => x.key === s.vd.of);
    return `<div class="card draft"><h2>${esc(t.varOf.replace("{x}", m ? this._mixName(m) : ""))}</h2><p class="muted">${esc(t.varHint)}</p>
      <div class="row"><button class="btn" data-a="varSave"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.varSave)}</button>
        <button class="btn sec" data-a="varStop"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div>${s.vd.msg ? `<div class="warn" role="status">${esc(s.vd.msg)}</div>` : ""}</div>`;
  }

  _renderCompare() {
    const s = this._s, t = this._t, list = this._group(s.cmp), root = list[0];
    const back = `<button class="btn sec back" data-a="cmpClose"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.varBack)}</button>`;
    if (list.length < 2) return "";
    const rated = list.filter((m) => m.rating), top = Math.max(0, ...rated.map((m) => m.rating)), best = rated.filter((m) => m.rating === top);
    const done = rated.length === list.length, was = new Map(root.ids.map((id, i) => [id, root.shares?.[i]]));
    const col = (m) => {
      const colors = this._colors(m.ids), last = [...(m.diary || [])].reverse().find((e) => e.result), win = done && best.length === 1 && best[0] === m;
      const rows = m.ids.map((id, i) => {
        const now = m.shares?.[i], old = was.get(id), diff = m !== root && now != null && old != null ? Math.round((now - old) * 10) / 10 : 0;
        const mark = m === root ? "" : !was.has(id) ? `<em>${esc(t.varNew)}</em>` : diff ? `<em>${diff > 0 ? "+" : "−"}${esc(this._num(Math.abs(diff), diff % 1 ? 1 : 0))}</em>` : "";
        return `<div class="cl"><i style="background:${colors[i]}"></i><span title="${esc(this._label(id))}">${esc(this._by[id]?.name || id)}</span><b>${now == null ? "" : `${esc(this._num(now, now % 1 ? 1 : 0))} %`} ${mark}</b></div>`;
      }).join("");
      return `<div class="card cmp ${win ? "win" : ""}"><div class="tag">${win ? `<ha-icon icon="mdi:trophy-outline"></ha-icon>${esc(t.varWin)}` : m === root ? esc(t.varOrig) : "&nbsp;"}</div>
        <span class="mini big">${bowlSvg(colors, m.shares || m.ids.map(() => 1), null, 110)}</span><h2>${esc(this._mixName(m))}</h2>
        <div class="row rate">${this._stars(m.rating || 0, `data-k="${esc(m.key)}"`)}</div>${rows}
        <p class="muted">${this._usedText(m)}</p>${last ? `<p class="muted">${esc(t.varLast)}<br>${esc(last.result)}</p>` : ""}
        <button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button></div>`;
    };
    return `${back}<div class="ptitle"><h1>${esc(t.varCmp)}</h1><p class="sub">${esc(!done ? t.varRate : best.length > 1 ? t.varTie : `${t.varWin} ${this._mixName(best[0])}`)}</p></div><div class="cmps">${list.map(col).join("")}</div>`;
  }

  // a line per missing tobacco of a saved mix, with stand-ins on request
  _subsHtml(m) {
    const s = this._s, t = this._t;
    return m.ids.filter((id) => this._by[id] && !this._usable(this._by[id])).map((id) => {
      const k = `${m.key}:${id}`, r = s.subs[k];
      let body;
      if (r === "loading") body = `<span class="muted">…</span>`;
      else if (Array.isArray(r)) {
        body = r.length ? r.map((x) => `<div class="row" style="margin:4px 0 0"><span class="t" style="font-size:14px">${esc(this._label(x.id))}</span>
          <span class="muted">${esc(t.subFit)} ${esc(this._num(x.score))} · ${esc(t.subSim)} ${Math.round(x.similarity * 100)} %</span>
          <button class="btn sec" data-a="subSwap" data-k="${esc(m.key)}" data-m="${esc(id)}" data-id="${esc(x.id)}"><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.subSwap)}</button></div>`).join("")
          : `<span class="muted">${esc(t.subNone)}</span>`;
      } else body = `<button class="btn sec" data-a="subFind" data-k="${esc(m.key)}" data-id="${esc(id)}"><ha-icon icon="mdi:swap-horizontal-bold"></ha-icon>${esc(t.subFind)}</button>`;
      return `<div class="why" style="margin-top:6px"><b>${esc(this._label(id))}</b> <span class="muted">${esc(t.subMissing)}</span><div>${body}</div></div>`;
    }).join("");
  }

  // how many bowls the stock is good for: the scarcest tobacco counts; null when the grams are not known
  _bowls(ids, shares) {
    const g = this._s.data.bowl_g;
    if (!g || !shares || shares.length !== ids.length || !this._weighed()) return null;
    let n = Infinity;
    for (let i = 0; i < ids.length; i++) {
      const x = this._by[ids[i]];
      if (x?.brought) continue; // that is up to the friend
      if (!x || !x.owned || x.stock_g == null) return null;
      if (shares[i] > 0) n = Math.min(n, x.stock_g / ((g * shares[i]) / 100));
    }
    return n === Infinity ? null : Math.floor(n + 1e-6);
  }
  _bowlsText(n) { const t = this._t; return n == null ? "" : n < 1 ? t.bowls0 : n === 1 ? t.bowls1 : t.bowlsN.replace("{n}", n); }
  _bowlsHtml(ids, shares) {
    const text = this._bowlsText(this._bowls(ids, shares));
    return text ? `<div class="muted" title="${esc(this._t.bowlsHint.replace("{g}", this._s.data.bowl_g))}">${esc(text.charAt(0).toUpperCase() + text.slice(1))}</div>` : "";
  }

  // a suggestion moves to the own mixes
  async _keepMix(key) {
    const m = (this._s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    await this._change("mix_save", { ids: m.ids, key }, () => this._reloadMixes());
  }
  _mixRowCost(m) {
    if (!m.total_g || !m.shares || m.shares.length !== m.ids.length) return "";
    return this._costLine(m.ids, m.shares.map((p) => (m.total_g * p) / 100));
  }

  // ---- a line per mix; everything else opens with a tap ----
  _mixToggle(key) {
    const s = this._s;
    s.mixOpen = s.mixOpen === key ? "" : key;
    this._render();
    if (s.mixOpen) this.shadowRoot.querySelector(".mxr.open")?.scrollIntoView({ block: "nearest" });
  }
  _shortName(id) { return this._by[id]?.name || id; }

  _mixRow(m) {
    const s = this._s, t = this._t, open = s.mixOpen === m.key, names = m.ids.map((id) => this._shortName(id)).join(" + ");
    const gone = m.ids.filter((id) => !this._usable(this._by[id])).length, k = `data-k="${esc(m.key)}"`;
    const marks = [m.rating ? `<span class="mxst" role="img" aria-label="${esc(t.mxStars.replace("{n}", m.rating))}">${"★".repeat(m.rating)}</span>` : "",
      m.favorite ? `<ha-icon class="mxheart" icon="mdi:heart" role="img" aria-label="${esc(t.mxIsFav)}"></ha-icon>` : "",
      gone ? `<span class="mxgone">${esc(gone === 1 ? t.mxGone1 : t.mxGoneN.replace("{n}", gone))}</span>` : ""].filter(Boolean).join("");
    return `<div class="mxr ${open ? "open" : ""}"><div class="mxline"><button class="mxhead" data-a="mixRow" ${k} aria-expanded="${open}">
        <span class="mini" aria-hidden="true">${bowlSvg(this._colors(m.ids), m.shares || m.ids.map(() => 1), null, 60)}</span>
        <span class="mxtext"><strong>${esc(m.name || names)}</strong>${m.name ? `<span class="mxsub">${esc(names)}</span>` : ""}${marks ? `<span class="mxmarks">${marks}</span>` : ""}</span>
        <ha-icon class="mxturn" icon="mdi:chevron-down"></ha-icon></button>
      <button class="btn sec mxgo" data-a="openMix" ${k} aria-label="${esc(`${t.mxOpen}: ${this._mixName(m)}`)}">${esc(t.mxOpen)}</button></div>${open ? this._mixDetails(m) : ""}</div>`;
  }

  _mixDetails(m) {
    const s = this._s, t = this._t, colors = this._colors(m.ids), k = `data-k="${esc(m.key)}"`, from = m.of && (s.data.mixes || []).find((x) => x.key === m.of);
    const grams = (i) => (m.total_g && m.shares ? ` · ${this._num((m.total_g * m.shares[i]) / 100)} ${t.g}` : "");
    const act = (a, icon, label) => `<button class="btn sec" data-a="${a}" ${k}><ha-icon icon="${icon}"></ha-icon>${esc(label)}</button>`;
    return `<div class="mxmore">${from ? `<p class="muted">${esc(t.varOf.replace("{x}", this._mixName(from)))}</p>` : ""}
      ${m.ids.map((id, i) => `<div class="cl"><i style="background:${colors[i]}"></i><span>${esc(this._label(id))}</span><b>${m.shares ? `${esc(this._num(m.shares[i], m.shares[i] % 1 ? 1 : 0))} %${esc(grams(i))}` : ""}</b></div>`).join("")}
      ${m.note ? `<div class="why">${esc(m.note)}</div>` : ""}${this._subsHtml(m)}
      <div class="row">${this._stars(m.rating || 0, k)}<button class="heart ${m.favorite ? "on" : ""}" data-a="fav" ${k} title="${esc(t.mxFav)}" aria-label="${esc(t.mxFav)}" aria-pressed="${!!m.favorite}"><ha-icon icon="${m.favorite ? "mdi:heart" : "mdi:heart-outline"}"></ha-icon></button></div>
      <p class="muted">${[m.total_g ? `${esc(this._num(m.total_g))} ${esc(t.g)}` : "", this._usedText(m)].filter(Boolean).join(" · ")}</p>${this._bowlsHtml(m.ids, m.shares)}${this._mixRowCost(m)}
      <div class="row mxacts">${act("shareMix", "mdi:share-variant-outline", t.shShare)}${act("varTry", "mdi:source-branch", t.varTry)}${act("cpMix", "mdi:scale-balance", t.cpWith)}${act("guStart", "mdi:eye-off-outline", t.guBtn)}${this._group(this._root(m)).length > 1 ? `<button class="btn sec" data-a="cmp" data-k="${esc(this._root(m))}"><ha-icon icon="mdi:compare-horizontal"></ha-icon>${esc(t.varCmp)}</button>` : ""}${this._blockBtn(m)}${act("delMix", "mdi:delete-outline", t.mxDelete)}</div>${this._odMix(m)}${this._guNote()}${this._tipsHtml(m.ids, m.shares, m.key)}${this._diaryHtml(m)}${this._learnHtml({ key: m.key })}</div>`;
  }

  _renderMixes() {
    const s = this._s, t = this._t;
    if (s.cmp) { const page = this._renderCompare(); if (page) return page; s.cmp = ""; }
    const words = (s.mixQ || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
    const hay = (m) => `${m.name || ""} ${m.note || ""} ${m.ids.map((id) => this._label(id)).join(" ")} ${(m.diary || []).map((e) => this._diaryLines(e).join(" ")).join(" ")}`.toLowerCase();
    // the order stays while you are here: a star or a diary entry must not move a mix away from the finger
    this._od();
    s.mixOrder ||= this._odSorted(s.data.mixes || []).map((m) => m.key);
    const place = new Map(s.mixOrder.map((k, i) => [k, i])), sorted = [...(s.data.mixes || [])].sort((a, b) => (place.get(a.key) ?? -1) - (place.get(b.key) ?? -1));
    const known = sorted.filter((m) => m.ids.every((id) => this._by[id])), all = known.filter((m) => !m.suggested), made = known.filter((m) => m.suggested);
    const list = all.filter((m) => this._odFits(m) && (!s.onlyFav || m.favorite) && s.mixTob.every((id) => m.ids.includes(id)) && (words.every((w) => hay(m).includes(w)) || this._mixMoodHit(m, hay(m))));
    const inMixes = [...new Set(all.flatMap((m) => m.ids))].filter((id) => !s.mixTob.includes(id)).sort((a, b) => this._label(a).localeCompare(this._label(b)));
    const od = this._odTools(all);
    const tob = `<select id="mixtob" aria-label="${esc(t.mixFilter)}"><option value="">${esc(s.mixTob.length ? t.mixFilter : t.mixFilterPick)}</option>${inMixes.map((id) => `<option value="${esc(id)}">${esc(this._label(id))}</option>`).join("")}</select>`;
    const filters = `${od.sets}<input type="text" class="full" id="mq" placeholder="${esc(t.mxSearch)}" aria-label="${esc(t.mxSearch)}" value="${esc(s.mixQ || "")}">
      ${od.many ? `<div class="row odcols">${od.sort}<label class="odcol"><span class="muted">${esc(t.odTob)}</span>${tob}</label></div>` : ""}
      <div class="row mxfilter"><label class="muted"><input type="checkbox" id="onlyfav" ${s.onlyFav ? "checked" : ""}> ${esc(t.mxOnlyFav)}</label>${od.many ? od.stock : tob}
        ${s.mixTob.map((id) => `<span class="chip pick on" data-a="tobFilterDel" data-id="${esc(id)}" title="${esc(t.mixFilterClear)}">${esc(this._label(id))} ✕</span>`).join("")}</div>
      ${this._moodHeard(s.mixMood && s.mixMood.q === (s.mixQ || "").trim() ? { ...s.mixMood, unknown: [] } : null, false)}${this._odCount(list.length, all.length)}`;
    const shown = s.sugAll ? made : made.slice(0, 5);
    const sugCard = made.length ? `<div class="card"><h2>${esc(t.sugTitle)}</h2><p class="muted" style="margin:4px 0">${esc(t.sugHint)}</p>${shown.map((m) => `<div class="item sug"><span class="mini">${bowlSvg(this._colors(m.ids), m.shares || m.ids.map(() => 1), null, 40)}</span><div class="main"><div class="t">${esc(m.ids.map((id) => this._label(id)).join(" + "))}</div><div class="b">${esc(this._date(m.ts))}</div></div>
        <div class="row"><button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button><button class="btn sec" data-a="keepMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.mxKeep)}</button>${this._blockBtn(m)}
        <button class="btn sec" data-a="delMix" data-k="${esc(m.key)}" title="${esc(t.mxDelete)}" aria-label="${esc(t.mxDelete)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div></div>`).join("")}
      ${shown.length < made.length ? `<button class="btn sec" style="margin-top:8px" data-a="sugAll">${esc(t.sugAll.replace("{n}", made.length))}</button>` : ""}</div>` : "";
    return `<div class="ptitle mxtop"><div><h1>${esc(t.tabMixes)}</h1><p class="sub">${esc(t.mixCount.replace("{n}", all.length))}</p></div>
        <button class="btn sec" data-a="imToggle" aria-expanded="${!!s.imOpen}"><ha-icon icon="${s.imOpen ? "mdi:close" : "mdi:qrcode-scan"}"></ha-icon>${esc(t.shImportTitle)}</button></div>
      ${this._shareCard()}${s.imOpen ? this._importCard() : ""}
      <div class="card">${all.length ? filters : ""}${list.map((m) => this._mixRow(m)).join("") || `<p class="muted">${esc(all.length ? t.odNone : t.mxEmpty)}</p>`}${all.length ? `<p class="muted mxhint">${esc(t.mxHint)}</p>` : ""}</div>${this._odFoot()}${sugCard}${this._odUndo()}`;
  }
};
