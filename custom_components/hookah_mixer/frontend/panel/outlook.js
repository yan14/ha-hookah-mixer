// Looking ahead: what a new tobacco would bring. Looking back: the year in review.
import { esc } from "./common.js";
import { NO_COLOR, bowlSvg } from "./drawing.js";
import { yearPicture } from "./year-picture.js";

export const OutlookPart = (Base) => class extends Base {
  // ---- what if this tobacco were on the shelf? ----
  _wiButton(id) { return `<button class="btn sec" data-a="wiOpen" data-id="${esc(id)}" title="${esc(this._t.wiHint)}"><ha-icon icon="mdi:crystal-ball"></ha-icon>${esc(this._t.wiBtn)}</button>`; }
  async _wiLoad(id) {
    const s = this._s, mine = s.wi = { id, res: null, notes: this._by[id]?.notes.join() };
    this._render();
    try { mine.res = await this._ws("what_if", { tobacco_id: id }); } catch { mine.res = { error: true }; }
    if (s.wi === mine && s.tab === "whatif") this._render();
  }
  _wiAction(a, el) {
    const s = this._s;
    if (a === "wiOpen") {
      if (s.tab !== "whatif") s.wiFrom = s.tab;
      s.tab = "whatif"; s.slMsg = "";
      this._wiLoad(el.dataset.id);
      window.scrollTo(0, 0);
    } else if (a === "wiPick") { if (s.tab !== "whatif") s.wiFrom = s.tab; s.tab = "whatif"; s.wi = null; s.slMsg = ""; this._render(); window.scrollTo(0, 0); }
    else if (a === "wiBack") { s.tab = s.wiFrom || "shopping"; s.wi = null; this._render(); if (s.tab === "shopping") this._loadShopping(); }
    else if (a === "wiMix") {
      const m = s.wi?.res?.mixes?.[Number(el.dataset.i)];
      if (!m) return;
      Object.assign(s, { locks: null, vd: null, varKey: "", selected: [...m.ids], shares: [...m.shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, base: null });
      this._refresh();
      window.scrollTo(0, 0);
    }
  }

  _renderWhatIf() {
    const s = this._s, t = this._t, w = s.wi, x = w && this._by[w.id];
    const back = `<button class="btn sec back" data-a="wiBack"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(s.wiFrom === "kinds" ? t.moreKinds : t.moreShopping)}</button>`;
    const head = `${back}<div class="ptitle"><h1>${esc(t.wiTitle)}</h1><p class="sub">${esc(t.wiIntro)}</p></div>`;
    if (!x) {
      const rest = s.data.tobaccos.filter((y) => !this._usable(y));
      if (!rest.length) return `${head}<div class="card"><p>${esc(t.wiAll)}</p><button class="btn sec" data-a="moreItem" data-v="kinds"><ha-icon icon="mdi:leaf"></ha-icon>${esc(t.moreKinds)}</button></div>`;
      const pk = this._picker("whatif", rest);
      return `${head}<div class="card"><h2>${esc(t.wiChoose)}</h2>${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${pk.items.map((y) => this._tobaccoRow(y, this._wiButton(y.id))).join("")}${pk.more}</div>`;
    }
    const r = w.res;
    // the flavours were entered meanwhile
    if (r && w.notes !== x.notes.join()) setTimeout(() => s.wi === w && this._wiLoad(w.id));
    let body = `<p class="muted">…</p>`;
    if (r?.error) body = `<div class="warn">${esc(t.errorLoad)}</div>`;
    else if (r && !x.notes.length) body = `<p class="warn">${esc(t.wiNoNotes)}</p><button class="btn sec" data-a="edit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>`;
    else if (r && r.shelf < 1) body = `<p class="muted">${esc(t.emptyShelf)}</p>`;
    else if (r) {
      const fresh = !r.pairs ? "" : ` ${esc(r.new === r.pairs ? t.wiAllNew : r.new ? t.wiSomeNew.replace("{n}", r.new) : t.wiNoNew)}`;
      body = `<p class="wisay">${esc((r.pairs ? t.wiPairs : t.wiNoPairs).replace("{n}", r.pairs).replace("{m}", r.shelf))}${fresh}</p>
        ${r.alike.length ? `<p class="muted">${esc(t.wiAlike.replace("{x}", r.alike.map((id) => this._label(id)).join(", ")))}</p>` : ""}`;
    }
    const mixes = r?.mixes?.length ? `<div class="card"><h2>${esc(t.wiBest)}</h2>${r.mixes.map((m, i) => {
      const colors = this._colors(m.ids);
      return `<div class="item"><span class="mini" aria-hidden="true">${bowlSvg(colors, m.shares, null, 60)}</span><div class="main">${m.ids.map((id, k) => `<div class="cl"><i style="background:${colors[k]}"></i><span>${esc(this._label(id))}</span><b>${esc(this._num(m.shares[k], 0))} %</b></div>`).join("")}</div>
        <div class="act"><span class="score ${this._scoreCls(m.score)}">${esc(this._num(m.score))}</span><button class="btn sec" data-a="wiMix" data-i="${i}"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.tabMix)}</button></div></div>`;
    }).join("")}<p class="muted">${esc(t.wiSaved)}</p></div>` : r && !r.error && x.notes.length && r.shelf ? `<div class="card"><p class="muted">${esc(t.wiNoMix)}</p></div>` : "";
    return `${head}<div class="card"><div class="item selrow" style="border:none">${this._tin(this._color(x.id))}<div class="main"><div class="t">${esc(this._label(x.id))}</div>${this._brandLine(x)}${this._chips(x.notes)}</div></div>${body}
        ${s.slMsg ? `<p id="slmsg"><b>${esc(s.slMsg)}</b></p>` : ""}<div class="row" style="margin-top:12px"><button class="btn sec" data-a="slAdd" data-id="${esc(x.id)}"><ha-icon icon="mdi:cart-plus"></ha-icon>${esc(t.slAdd)}</button>
        <button class="btn sec" data-a="wiPick"><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.wiOther)}</button></div>${this._todoBox()}</div>${mixes}`;
  }

  // ---- names in Larder's history that belong to no tobacco: say which one it is ----
  _nameRow(x, extra) {
    const s = this._s, t = this._t, known = !!this._by[x.id], key = known || !x.product ? "" : `${x.brand}|${x.product}`, open = key && s.nmAsk === key;
    const all = !open ? [] : [...s.data.tobaccos].sort((a, b) => (b.brand.toLowerCase() === x.brand.toLowerCase()) - (a.brand.toLowerCase() === x.brand.toLowerCase()) || this._label(a.id).localeCompare(this._label(b.id), this._lang));
    return `<div class="statrow">${this._tin(known ? this._color(x.id) : NO_COLOR, "sm")}<span class="n">${esc(known ? this._label(x.id) : x.label || x.id)}${key ? `<br><button class="link" data-a="nmAsk" data-k="${esc(key)}" aria-expanded="${!!open}">${esc(t.nmAsk)}</button>` : ""}</span><span class="muted">${esc(extra)}</span></div>
      ${open ? `<select class="nmpick" data-a="nmPick" data-p="${esc(x.product)}" data-b="${esc(x.brand)}" aria-label="${esc(t.nmAsk)}"><option value="">${esc(t.nmPick)}</option>${all.map((y) => `<option value="${esc(y.id)}">${esc(this._label(y.id))}</option>`).join("")}</select>` : ""}`;
  }
  _nameDone() {
    const d = this._s.nmDone, t = this._t;
    return d ? `<p class="okmsg" role="status"><span>${esc(t.nmDone.replace("{a}", `${d.brand} ${d.product}`.trim()).replace("{b}", this._label(d.id)))}</span> <button class="link" data-a="nmUndo">${esc(t.undo)}</button></p>` : "";
  }
  async _nameSet(product, brand, id) {
    const s = this._s;
    try { await this._ws("larder_name_set", { product, brand, tobacco_id: id }); } catch (err) { this._failed(err); return; }
    s.nmAsk = ""; s.nmDone = id ? { product, brand, id } : null;
    await this._load();
    if (s.tab === "year") this._yearLoad(s.yr?.year); else if (s.tab === "stats") this._loadStats();
  }

  // ---- the year in review ----
  async _yearLoad(year) {
    const s = this._s, mine = s.yrTurn = {};
    try { const r = await this._ws("year", year ? { year } : {}); if (s.yrTurn !== mine) return; s.yr = r; s.yrErr = false; }
    catch { if (s.yrTurn !== mine) return; s.yr = null; s.yrErr = true; }
    s.yrPic = null;
    if (s.tab === "year") this._render();
  }
  _yrMixName(m) {
    // a guest may be part of the name of a mix: then the tobaccos say it
    const guest = (this._s.data.guests || []).some((g) => m.name.toLowerCase().includes(g.name.toLowerCase()));
    return m.name && !guest ? m.name : m.ids.map((id) => this._label(id)).join(" + ");
  }
  _yrCost(r) { return r.total.cost == null ? "" : `${r.total.partly ? `${this._t.costFrom} ` : ""}${this._money(r.total.cost)}`; }
  async _yrPicture() {
    const s = this._s, t = this._t, r = s.yr, best = r.favorite || r.often[0];
    try { await document.fonts?.load("600 40px Outfit"); } catch { /* any other font does as well */ }
    try {
      const known = (id) => !!this._by[id], row = (id) => ({ text: this._label(id), color: this._color(id) });
      const shares = best?.shares || best?.ids.map(() => 1);
      const canvas = yearPicture({
        title: t.yrPicTitle.replace("{y}", r.year), footer: t.yrPicFoot,
        smoke: r.notes.length ? r.notes.map((n) => this._noteColor(n)) : ["#7450D0"],
        mix: best && best.ids.every(known) ? { label: t[r.favorite ? "yrPicFav" : "yrOften1"], name: this._yrMixName(best), colors: this._colors(best.ids), shares } : null,
        lists: [
          { label: t.yrMost, rows: r.tobaccos.filter((x) => known(x.id)).slice(0, 3).map((x) => row(x.id)) },
          { label: t.yrFound, rows: r.discoveries.filter((x) => known(x.id)).slice(0, 3).map((x) => row(x.id)) },
          { label: t.yrNotes, rows: [{ text: r.notes.map((n) => this._noteName(n)).join(", "), color: this._noteColor(r.notes[0]) }].filter((x) => x.text) },
        ],
      });
      s.yrPic = { url: canvas.toDataURL("image/png"), blob: await new Promise((ok) => canvas.toBlob(ok, "image/png")) };
      s.yrMsg = "";
    } catch { s.yrMsg = t.qrErr; }
    this._render();
    this.shadowRoot.getElementById("yrpic")?.scrollIntoView({ block: "nearest" });
  }
  _yrFile() { return new File([this._s.yrPic.blob], `mixmaker-${this._s.yr.year}.png`, { type: "image/png" }); }
  _yrCanShare() { try { return !!navigator.canShare?.({ files: [this._yrFile()] }); } catch { return false; } }
  async _yearAction(a, el) {
    const s = this._s;
    if (a === "yrYear") this._yearLoad(Number(el.dataset.v));
    else if (a === "yrPic") this._yrPicture();
    else if (a === "yrSave" && s.yrPic) this._saveFile(s.yrPic.blob, `mixmaker-${s.yr.year}.png`, "image/png");
    else if (a === "yrShare" && s.yrPic) { try { await navigator.share({ files: [this._yrFile()] }); } catch { /* closed by the user */ } }
    else if (a === "yrDiary") { s.yrAll = !s.yrAll; this._render(); }
  }

  _yrMix(m, title) {
    const t = this._t, known = m.ids.every((id) => this._by[id]), shares = m.shares || m.ids.map(() => 1);
    return `<div class="card yrfav"><h2>${esc(title)}</h2><div class="yrmix">${known ? `<span class="mini big" aria-hidden="true">${bowlSvg(this._colors(m.ids), shares, null, 110)}</span>` : ""}
      <div class="main"><strong>${esc(m.name || m.ids.map((id) => this._label(id)).join(" + "))}</strong>${m.name ? `<p class="muted">${esc(m.ids.map((id) => this._label(id)).join(" + "))}</p>` : ""}
      <p class="muted">${esc([m.rating ? "★".repeat(m.rating) : "", m.times === 1 ? t.used1 : `${m.times} ${t.mxUsed}`].filter(Boolean).join(" · "))}</p>
      ${known ? `<button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.mxOpen)}</button>` : ""}</div></div></div>`;
  }

  _renderYear() {
    const s = this._s, t = this._t, r = s.yr;
    if (!r) return `${this._back()}<div class="ptitle"><h1>${esc(t.moreYear)}</h1></div>${s.yrErr ? `<div class="card warn">${esc(t.errorLoad)}</div>` : `<p class="muted">…</p>`}`;
    const line = (name, extra, id) => `<div class="statrow">${id && this._by[id] ? this._tin(this._color(id), "sm") : ""}<span class="n">${esc(name)}</span><span class="muted">${esc(extra)}</span></div>`;
    const name = (x) => (this._by[x.id] ? this._label(x.id) : x.label || x.id), g = (v) => `${this._num(v, v < 100 ? 1 : 0)} ${t.g}`, date = (ts) => new Date(ts).toLocaleDateString(this._lang === "de" ? "de-DE" : undefined, { day: "numeric", month: "long" });
    const years = r.years.length > 1 ? `<div class="chips" style="margin:0 6px 14px">${r.years.map((y) => `<button class="chip pick ${y === r.year ? "on" : ""}" data-a="yrYear" data-v="${y}" aria-pressed="${y === r.year}">${y}</button>`).join("")}</div>` : "";
    const head = `${this._back()}<div class="ptitle"><h1>${esc(t.yrTitle.replace("{y}", r.year))}</h1><p class="sub">${esc(r.running ? t.yrSoFar : t.yrIntro)}</p></div>${years}`;
    if (!r.sessions && !r.total.grams) return `${head}<div class="card"><p>${esc(t.yrNone)}</p></div>`;
    const few = r.few ? `<p class="okmsg" role="status">${esc(t.yrFew.replace("{n}", r.sessions))}</p>` : "";
    const max = Math.max(...r.months, 1), month = (i) => new Date(r.year, i, 15).toLocaleDateString(this._lang === "de" ? "de-DE" : "en", { month: "short" });
    const months = r.sessions ? `<div class="card"><h2>${esc(t.yrMonths)}</h2><div class="yrbars" role="img" aria-label="${esc(r.months.map((n, i) => `${month(i)}: ${n}`).join(", "))}">${r.months.map((n, i) => `<div><b>${n || ""}</b><i style="height:${(n / max) * 84}px"></i><span>${esc(month(i))}</span></div>`).join("")}</div><p class="muted">${esc(t.yrMonthsHint)}</p></div>` : "";
    const often = r.often.filter((m) => m.key !== r.favorite?.key).slice(0, 4);
    const entries = r.diary.slice(0, s.yrAll ? 100 : 5).map((e) => { const m = (s.data.mixes || []).find((x) => x.key === e.key); return `<div class="item"><div class="main"><div class="t">${esc(m ? this._mixName(m) : "")}</div><div class="b">${esc([date(e.ts), e.result].filter(Boolean).join(" · "))}</div></div></div>`; }).join("");
    const cost = this._yrCost(r);
    return `${head}${few}<div class="yrgrid">${r.favorite ? this._yrMix(r.favorite, t.yrFav) : r.often.length ? this._yrMix(r.often[0], t.yrOften1) : ""}
      ${r.tobaccos.length ? `<div class="card"><h2>${esc(t.yrMost)}</h2>${this._nameDone()}${r.tobaccos.map((x) => this._nameRow(x, g(x.grams))).join("")}
        <p style="margin:12px 0 0">${esc(t.yrTotal.replace("{g}", g(r.total.grams)))}${cost ? ` · ${esc(t.costLine)} ${esc(cost)}` : ""}</p>${r.estimated ? `<p class="muted">${esc(t.yrGuess)}</p>` : ""}${r.total.partly ? `<p class="muted">${esc(t.realPartly)}</p>` : ""}</div>` : ""}
      <div class="card"><h2>${esc(t.yrFound)}</h2>${r.discoveries.length ? r.discoveries.map((x) => line(name(x), date(x.ts), x.id)).join("") : `<p class="muted">${esc(t.yrFoundNone)}</p>`}<p class="muted">${esc(r.first_year ? t.yrFirst.replace("{y}", r.year) : t.yrFoundHint)}</p></div>
      ${months}
      ${often.length || r.notes.length ? `<div class="card">${often.length ? `<h2>${esc(t.yrOften)}</h2>${often.map((m) => line(this._mixName(m), `${m.times}×`)).join("")}` : ""}${r.notes.length ? `<h2 style="margin-top:${often.length ? 16 : 0}px">${esc(t.yrNotes)}</h2>${this._chips(r.notes)}` : ""}</div>` : ""}
      ${r.diary.length ? `<div class="card"><h2>${esc(t.yrDiary)} <small>· ${r.diary_total}</small></h2>${entries}${r.diary.length > 5 ? `<button class="link" data-a="yrDiary">${esc(s.yrAll ? t.clLess : t.pkMore)}</button>` : ""}</div>` : ""}</div>
      <div class="card" id="yrpic"><h2>${esc(t.yrPic)}</h2><p class="muted">${esc(t.yrPicHint)}</p>${s.yrMsg ? `<p class="warn">${esc(s.yrMsg)}</p>` : ""}
        ${s.yrPic ? `<img class="yrimg" src="${s.yrPic.url}" alt="${esc(t.yrPicTitle.replace("{y}", r.year))}"><div class="row">${this._yrCanShare() ? `<button class="btn" data-a="yrShare"><ha-icon icon="mdi:share-variant-outline"></ha-icon>${esc(t.qrShare)}</button>` : ""}<button class="btn ${this._yrCanShare() ? "sec" : ""}" data-a="yrSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.qrSave)}</button></div>`
        : `<button class="btn" data-a="yrPic"><ha-icon icon="mdi:image-outline"></ha-icon>${esc(t.yrPicMake)}</button>`}</div>`;
  }
};
