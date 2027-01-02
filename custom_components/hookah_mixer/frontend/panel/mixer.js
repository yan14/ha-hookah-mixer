// The page "Mixer".
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";
import { bowlsOf, rebalanceShares, sessionGrams } from "./numbers.js";

export const MixerPart = (Base) => class extends Base {
  // all rounds together
  _amount() { return sessionGrams(this._s.rounds) || this._s.total; }
  _pristine(m) { return !!m && !!m.suggested && !this._booking(m.key); }

  // Every mix from Mix and Match is remembered at once as a suggestion; "Discard mix" deletes it and keeps only the base tobacco.
  async _discard(sure = false) {
    const s = this._s;
    let m = this._mixEntry(s.selected);
    // deducted in Larder a moment ago: ask what happens to the grams (an old booking was really smoked)
    const b = this._booking(this._curKey());
    if (!sure && b && this._hoursAgo(b.ts) < 24) { s.discAsk = b.id; this._render(); return; }
    // a mix with a name, stars, a note or a diary is worth a question
    if (!sure && m && !this._pristine(m)) { s.discAsk = "keep"; this._render(); return; }
    s.discAsk = "";
    if (sure === "close") m = null;
    // the base tobacco stays, unless every lock was opened: then nothing was to stay
    const base = s.locks && !this._locks().length ? "" : s.base && s.selected.includes(s.base) ? s.base : s.selected[0];
    try {
      if (m) await this._ws("mix_delete", { key: m.key });
      await this._fetchMixes();
    } catch (err) { this._failed(err); }
    s.varKey = ""; s.vd = null; s.selected = base ? [base] : []; s.shares = null; s.subs = {}; s.locks = null;
    await this._refresh();
    window.scrollTo(0, 0);
  }

  // the tobacco that carries the mix; the order of a mix from elsewhere says nothing about it
  _baseId() { const s = this._s; return s.selected[Math.max(0, (s.mix?.roles || []).indexOf("base"))]; }

  // ---- what stays when you mix again: the base tobacco, unless you open its lock ----
  _locks() {
    const s = this._s, kept = (s.locks || []).filter((id) => s.selected.includes(id));
    return s.locks && (kept.length || !s.locks.length) ? kept : s.selected.length ? [this._baseId()] : [];
  }
  _lock(id) {
    const s = this._s, now = this._locks();
    s.locks = now.includes(id) ? now.filter((x) => x !== id) : [...now, id];
    s.matchMsg = "";
    this._render();
  }

  // ---- start again: at once, with a way back instead of a question ----
  _clearMix() {
    const s = this._s, keep = ["selected", "shares", "locks", "vd", "varKey", "base", "usedTemplate", "matchMsg", "why"];
    const was = s.undo = { ids: s.selected, state: Object.fromEntries(keep.map((k) => [k, s[k]])) };
    Object.assign(s, { locks: null, vd: null, varKey: "", selected: [], shares: null, matchMsg: "", usedTemplate: "", discAsk: "", swap: null });
    this._refresh();
    window.scrollTo(0, 0);
    setTimeout(() => {
      if (s.undo !== was) return;
      s.undo = null;
      this.shadowRoot.getElementById("cleared")?.remove(); // nothing else is drawn anew: somebody may be typing
    }, 30000);
  }
  _clearUndo() {
    const s = this._s;
    if (!s.undo) return;
    Object.assign(s, s.undo.state, { undo: null });
    s.selected = s.selected.filter((id) => this._by[id]);
    if (s.shares && s.shares.length !== s.selected.length) s.shares = null;
    this._refresh();
  }
  _clearedNote() {
    const s = this._s, t = this._t;
    if (!s.undo || s.selected.length) return "";
    return `<div class="undo" id="cleared" role="status"><span>${esc(t.clDone)}</span><button class="btn sec" data-a="clearUndo"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.clUndo)}</button></div>`;
  }

  // ---- use up what is nearly empty to the last gram ----
  _restIds(ids) { const s = this._s; return ids.filter((id) => { const x = this._by[id]; return x?.owned && x.stock_g > 0 && !x.stock_estimate && x.stock_g <= s.data.larder.low_g; }); }
  _restWhy() { // why it does nothing right now
    const s = this._s, t = this._t, own = s.data.tobaccos.filter((x) => x.owned);
    if (!this._weighed() || !own.some((x) => x.stock_g != null && !x.stock_estimate)) return t.reNoGrams;
    return this._restIds(own.map((x) => x.id)).length ? "" : t.reNone.replace("{g}", this._num(s.data.larder.low_g, 0));
  }
  _restOn() { return !!this._s.useRest && !this._restWhy(); }
  async _restShares(ids, shares, fixed = []) {
    if (!this._restIds(ids).length) return shares;
    try { return (await this._ws("rest_shares", { ids, shares, total_g: sessionGrams(this._s.rounds), fixed })).shares; } catch { return shares; }
  }
  async _restFit() {
    const s = this._s;
    if (s.selected.length < 2 || !s.shares) return;
    const before = s.shares.join();
    s.shares = await this._restShares(s.selected, s.shares);
    s.restDone = `${s.selected.join()}|${s.shares.join()}|${sessionGrams(s.rounds)}`;
    if (s.shares.join() === before) this._render(); else await this._refresh();
  }
  _restNote() {
    const s = this._s, t = this._t;
    if (!this._restOn() || !s.grams) return "";
    const ids = this._restIds(s.selected);
    if (!ids.length) return `<div class="why" id="restnote">${esc(t.reNotIn)}</div>`;
    const left = ids.map((id) => [id, Math.round((this._by[id].stock_g - s.grams[s.selected.indexOf(id)]) * 10) / 10]);
    const tried = s.restDone === `${s.selected.join()}|${s.shares?.join()}|${sessionGrams(s.rounds)}`;
    return `<div class="why" id="restnote">${left.map(([id, g]) => `<div>${esc((g < 0 ? t.reShort : g ? t.reLeft : t.reAll).replace("{x}", this._label(id)).replace("{g}", this._num(Math.abs(g))))}</div>`).join("")}
      ${left.some(([, g]) => g) && !tried ? `<button class="btn sec" style="margin-top:8px" data-a="restFit"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.reFit)}</button>` : ""}</div>`;
  }

  async _match(fresh = false, top = false) {
    const s = this._s, base = this._baseId(), keep = fresh ? [] : this._locks().sort((a, b) => (b === base) - (a === base)), all = s.selected.length > 1 && keep.length === s.selected.length;
    if (all && !s.template && keep.length >= s.size) { s.matchMsg = this._t.matchAllKept; this._render(); return; }
    try {
      const r = await this._ws("mix_and_match", {
        ...(s.template ? { template: s.template } : { size: Math.max(s.size, keep.length + 1) }),
        keep, lead: !s.selected.length || keep.includes(base),
        // what you hold on to keeps its share as well
        ...(s.shares && s.selected.length > 1 && !s.template ? { held: Object.fromEntries(keep.map((id) => [id, s.shares[s.selected.indexOf(id)]])) } : {}),
        ...(s.useUp ? { use_up: true } : {}), ...(this._restOn() ? { use_rest: true } : {}), ...(this._vtBoth() ? { both: true } : {}), ...this._wishes(),
      });
      if (!r.mix) { s.matchMsg = this._noMatchText(r.left); this._render(); return; }
      s.vd = null; s.varKey = "";
      s.matchMsg = [r.weak ? this._t.matchWeak.replace("{n}", r.left) : "", r.both === false ? this._t.vtOne : ""].filter(Boolean).join(" ");
      s.usedTemplate = r.template || "";
      s.why = { key: this._mixKey(r.mix.ids), list: r.use_up || [] };
      s.base = s.selected.length && keep.includes(base) ? base : r.mix.ids[0];
      if (fresh || !s.selected.length) s.locks = null;
      const shares = this._restOn() ? await this._restShares(r.mix.ids, r.mix.shares, keep) : r.mix.shares;
      s.selected = r.mix.ids; s.shares = shares; s.undo = null;
      s.restDone = `${s.selected.join()}|${s.shares.join()}|${sessionGrams(s.rounds)}`;
      await this._refresh();
      if (!keep.includes(base) && s.mix) s.base = this._baseId();
      if (top || fresh) window.scrollTo(0, 0);
      if (s.selected.length >= 2) {
        await this._saveMix(s.selected, { suggested: true }, s.shares, this._amount());
      }
    } catch { s.matchMsg = this._t.errorLoad; this._render(); }
  }

  _discardAsk() {
    if (this._s.discAsk === "keep" && this._mixEntry(this._s.selected)) {
      const t = this._t;
      return `<div class="why" id="discask"><p style="margin:4px 0">${esc(t.daKeepAsk.replace("{x}", this._mixName(this._mixEntry(this._s.selected))))}</p><div class="row">
        <button class="btn" data-a="discardClose"><ha-icon icon="mdi:close"></ha-icon>${esc(t.daClose)}</button>
        <button class="btn sec" data-a="discardOnly"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.daDelete)}</button>
        <button class="btn sec" data-a="discardStop">${esc(t.cancel)}</button></div></div>`;
    }
    const s = this._s, t = this._t, b = s.discAsk && this._booking(this._curKey());
    if (!b || b.id !== s.discAsk) return "";
    return `<div class="why" id="discask"><p style="margin:4px 0">${esc(this._bookingText(t.daAsk, b))}</p><div class="row">
      <button class="btn" data-a="discardUndo" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:undo"></ha-icon>${esc(t.daUndo)}</button>
      <button class="btn sec" data-a="discardOnly" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.daOnly)}</button>
      <button class="btn sec" data-a="discardStop"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }

  async _discardUndo() {
    const s = this._s, b = this._booking(this._curKey());
    if (!b || s.taking) return;
    const ok = await this._undoBooking(b);
    s.discAsk = "";
    await this._load();
    if (ok) await this._discard(true);
  }

  _stars(value, attrs) {
    return `<span class="stars">${[1, 2, 3, 4, 5].map((n) =>
      `<button class="star ${n <= value ? "on" : ""}" ${attrs} data-n="${n}" data-a="rate" aria-label="${n}" aria-pressed="${n === value}"><ha-icon icon="${n <= value ? "mdi:star" : "mdi:star-outline"}"></ha-icon></button>`).join("")}</span>`;
  }

  _rateBar(ids, key) {
    const t = this._t, m = this._mixEntry(ids);
    return `<div class="row rate">${this._stars(m?.rating || 0, `data-k="${esc(key)}"`)}
      <span class="heart ${m?.favorite ? "on" : ""}" data-a="fav" data-k="${esc(key)}" title="${esc(t.mxFav)}"><ha-icon icon="${m?.favorite ? "mdi:heart" : "mdi:heart-outline"}"></ha-icon></span></div>`;
  }

  // other shares in the mixer than in the saved mix
  _changed(m) {
    const s = this._s, was = new Map(m.ids.map((id, i) => [id, m.shares?.[i]]));
    return !!m.shares && !!s.shares && s.selected.some((id, i) => Math.abs((was.get(id) ?? 0) - s.shares[i]) > 0.05);
  }

  // the three main steps; everything else is in the menu below them
  _steps(ids, shelfCount) {
    const s = this._s, t = this._t, m = this._mixEntry(ids), can = this._can("grams") && !!this._takeItems().length, saved = m && !m.suggested;
    const keep = s.vd ? "" : saved && !this._changed(m) ? `<span class="kept"><ha-icon icon="mdi:check"></ha-icon>${esc(t.mxKept)}</span>`
      : `<button class="btn sec" data-a="keepMix"><ha-icon icon="mdi:content-save-outline"></ha-icon><span>${esc(saved ? t.mxKeepNew : t.mxKeep)}</span></button>`;
    return `<div class="mainsteps"><button class="btn" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon><span>${esc(t.again)}</span></button>
      <button class="btn sec" data-a="rdMix" title="${esc(can ? t.rdHint : t.rdHintOwn)}" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:bowl-mix-outline"></ha-icon><span>${esc(t.rdBtn)}</span></button>${keep}</div>
      ${shelfCount && !s.vd && ((saved && !this._changed(m)) || (s.took?.booked && s.took.key === this._curKey())) ? `<button class="btn sec nextmix" data-a="nextMix" title="${esc(t.nxHint)}"><ha-icon icon="mdi:skip-next-outline"></ha-icon>${esc(t.nxBtn)}</button>` : ""}${this._readyLine()}${this._wishedLine()}`;
  }
  _mixMenu(ids, key) {
    const s = this._s, t = this._t, m = this._mixEntry(ids), can = this._can("grams") && !!this._takeItems().length, open = !!s.mixMenu, off = s.taking ? "disabled" : "";
    const item = (a, icon, label, more = "") => `<button class="btn sec" data-a="${a}" ${more}><ha-icon icon="${icon}"></ha-icon><span>${esc(label)}</span></button>`;
    const strict = can && this._can("strict") && this._can("undo");
    return `<button class="fold" data-a="mixMenu" aria-expanded="${open}"><span><b>${esc(t.mmTitle)}</b>${open ? "" : `<small>${esc(strict && s.strict ? t.tkStrict : t.mmWhat)}</small>`}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${open ? `<div class="mixmenu" id="mixmenu">
      ${item("matchNew", "mdi:refresh", t.allNew, `title="${esc(t.allNewHint)}"`)}${item("resetShares", "mdi:restore", t.resetShares)}
      ${item("smoke", "mdi:check-circle-outline", t.smBtn, `title="${esc(this._readyOf(key) ? t.rdSmokeHint : can ? t.smHint : t.smHintOwn)}" ${off}`)}${item("moreItem", "mdi:timer-outline", t.moreTimer, 'data-v="timer" data-for="now"')}${item("bxMix", "mdi:archive-arrow-down-outline", t.bxMixBtn, `title="${esc(t.bxMixHint)}" ${off}`)}
      ${item("btOpen", "mdi:pot-mix-outline", t.btTitle)}${can ? item("takeGrams", "mdi:scale", t.tkBtn, `title="${esc(t.tkHint)}" ${off}`) : ""}${item("shareMix", "mdi:share-variant-outline", t.shShare, `data-k="${esc(key)}"`)}
      ${m ? item("varTry", "mdi:source-branch", t.varTry, `data-k="${esc(key)}"`) : ""}${item("cpNow", "mdi:scale-balance", t.cpWith)}${item("guMix", "mdi:eye-off-outline", t.guBtn, `title="${esc(t.guHint)}"`)}${item("tplFromMix", "mdi:playlist-plus", t.tplFromMix)}
      ${item("blAsk", "mdi:cancel", t.bl_never)}<button class="btn discard" data-a="discard" title="${esc(t.mxDiscardHint)}"><ha-icon icon="mdi:delete-outline"></ha-icon><span>${esc(t.mxDiscard)}</span></button>
      ${strict ? `<label class="muted" title="${esc(t.tkStrictHint)}"><input type="checkbox" id="tkstrict" ${s.strict ? "checked" : ""}> ${esc(t.tkStrict)}</label>` : ""}${this._aiMixBox()}</div>` : ""}${this._btCard()}`;
  }

  // optional name and note of the mix; saved when the field loses focus
  _noteBar(ids) {
    const t = this._t, m = this._mixEntry(ids);
    return `<input type="text" class="full" id="mnote" maxlength="300" placeholder="${esc(t.mxNote)}" aria-label="${esc(t.mxNote)}" value="${esc(m?.note || "")}" style="margin-top:10px">`;
  }

  _fitWord(v) { return this._t[v >= 8 ? "q_top" : v >= 7 ? "q_good" : v >= 5 ? "q_ok" : "q_bad"]; }

  // name, score and stars on top: with the smoke of the flavours behind it, or as the bowl from above
  _mixTop() {
    const s = this._s, t = this._t, ids = s.selected, m = this._mixEntry(ids), v = s.mix.score, shares = s.shares || s.mix.shares;
    const fams = [...new Set(ids.flatMap((id) => this._by[id].notes.slice(0, 2).map((n) => this._note?.[n]?.family)))].filter((f) => f && t["fam_" + f]).slice(0, 4).map((f) => t["fam_" + f]);
    const word = this._fitWord(v);
    const score = s.data.mixer_view === "bowl"
      ? `<div class="bowl">${this._bowl(shares)}<button class="hub" ${this._askAttrs()}><b>${esc(this._num(v))}</b><span>${esc(word)} <ha-icon icon="mdi:help-circle-outline"></ha-icon></span></button></div>`
      : `<button class="bigscore" ${this._askAttrs()}><b>${esc(this._num(v))}</b><span>${esc(t.ofTen)} <ha-icon icon="mdi:help-circle-outline"></ha-icon><br><strong>${esc(word)}</strong></span></button>`;
    return `<div class="mxtop"><input type="text" class="titlein" id="mname" maxlength="60" placeholder="${esc(t.mxTitle)}" aria-label="${esc(t.mxTitle)}" value="${esc(s.vd ? s.vd.name : m?.name || "")}">
      <p class="sub">${esc(fams.join(", "))}</p>${score}${this._rateBar(ids, this._curKey())}${this._blockBox(ids)}</div>${this._explain()}`;
  }

  // ---- what the score is made of, and what the words mean ----
  _askAttrs() { return `data-a="explain" aria-expanded="${this._s.explain ? "true" : "false"}" title="${esc(this._t.exOpen)}"`; }
  _explain() {
    const s = this._s, t = this._t;
    if (!s.explain) return "";
    const line = (label, value) => `<div class="exl"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;
    const sign = (v) => `${v > 0 ? "+" : "−"}${this._num(Math.abs(v))}`;
    const one = s.mix.pairs.length === 1;
    const sum = (s.mix.parts || []).map((p) => line(p.code === "pairs" && !one ? t.ex_pairs_n : t[`ex_${p.code}`] || p.code, p.code === "pairs" ? this._num(p.points) : sign(p.points))).join("");
    const roles = ["base", "partner", "accent", "fresh"].filter((r) => (s.mix.roles || []).includes(r));
    return `<div class="card" id="explain"><div class="row sp"><h2>${esc(t.exTitle.replace("{n}", this._num(s.mix.score)))}</h2><button class="btn sec" data-a="explain"><ha-icon icon="mdi:close"></ha-icon>${esc(t.exClose)}</button></div>
      <p class="muted" style="margin:6px 0">${esc(t.exIntro)}</p>${sum}<div class="exl sum"><span>${esc(t.score)}</span><b>${esc(this._num(s.mix.score))}</b></div>
      <p class="muted" style="margin:6px 0 0">${esc(t.exScale)}</p>
      <h3>${esc(t.exRoles)}</h3>${roles.map((r) => `<p class="exr"><b>${esc(t["role_" + r])}</b> ${esc(t["ex_role_" + r])}</p>`).join("")}</div>`;
  }

  _bowl(shares) {
    const ids = this._s.selected;
    return bowlSvg(this._colors(ids), shares, ids.map((id) => (this._by[id].notes[0] ? this._noteName(this._by[id].notes[0]) : this._by[id].name)));
  }

  // every tobacco is a cloud: the more of it, the bigger
  _smoke() {
    const s = this._s;
    if (s.tab !== "mix" || s.selected.length < 2 || !s.mix || s.data.mixer_view === "bowl") return "";
    const shares = s.shares || s.mix.shares, spots = [[30, 40], [80, 26], [68, 74], [14, 80], [96, 62], [48, 12]];
    const cloud = this._colors(s.selected).map((c, i) => `radial-gradient(circle at ${spots[i][0]}% ${spots[i][1]}%, ${c} 0, transparent ${Math.round(20 + (shares[i] || 0) * 0.42)}%)`);
    return `<div class="smokebox" aria-hidden="true"><div class="smoke" style="background:${cloud.join(",")}"></div></div>`;
  }

  // the rows with the sliders: exact values stay possible in the number field
  _ingRows() {
    const s = this._s, t = this._t, colors = this._colors(s.selected), kept = this._locks();
    return s.selected.map((id, i) => {
      const x = this._by[id], share = Math.round((s.shares?.[i] ?? s.mix.shares[i]) * 10) / 10;
      const open = s.ingOpen === id, name = esc(t["role_" + (s.mix.roles?.[i] || "partner")]);
      const role = open ? `<button class="term" data-a="explain" data-v="${i}" title="${esc(t.exOpen)}">${name}</button>` : name;
      const part = open ? `<label class="pc"><input type="number" id="sh-${i}" min="0" max="100" step="1" aria-label="${esc(`${t.share} ${this._label(id)}`)}" data-a="share" data-i="${i}" value="${esc(share)}"> %</label>` : `<span class="pc" id="sh-${i}">${esc(this._num(share, share % 1 ? 1 : 0))} %</span>`;
      const on = kept.includes(id), leaf = [x.base ? t["base_" + x.base] || x.base : "", x.strength ? t["str_" + x.strength] : ""].filter(Boolean).join(" · "), bits = [x.brand, x.notes.slice(0, 3).map((n) => this._noteName(n)).join(", ")].filter(Boolean);
      return `<div class="ing" data-row="${i}">${this._tin(colors[i])}<div class="m">
          <div class="l"><button class="nm" data-a="ingOpen" data-id="${esc(id)}" aria-expanded="${open}" ${on ? "data-held" : ""} title="${esc(t.ingMore)}">${on ? `<ha-icon icon="mdi:lock" role="img" aria-label="${esc(t.lockOn)}"></ha-icon>` : ""}<span>${esc(x.name)}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button><span class="ge"><b class="g">${s.grams ? esc(this._num(s.grams[i])) : "–"} ${esc(t.g)}</b>${this._dropBtn(id)}</span></div>
          <input type="range" id="sl-${i}" class="slide" data-a="slide" data-i="${i}" min="0" max="100" step="1" value="${esc(share)}" style="--p:${esc(share)}%;--c:${colors[i]}" aria-label="${esc(`${t.shareOf} ${this._label(id)}`)}">
          <div class="l lo"><span>${role} · ${esc(bits.join(" · "))}${leaf ? `<span class="wide"> · ${esc(leaf)}</span>` : ""}</span>${part}</div>${x.notes.length ? "" : `<div class="warn">${esc(t.notesMissing)}</div>`}
          ${open ? `<div class="tools"><button data-a="lock" data-id="${esc(id)}" aria-pressed="${on}" class="${on ? "on" : ""}" title="${esc(t.lockHint)}"><ha-icon icon="${on ? "mdi:lock" : "mdi:lock-open-variant-outline"}"></ha-icon>${esc(on ? t.lockOn : t.lockOff)}</button><button data-a="swap" data-id="${esc(id)}" aria-expanded="${this._swapping(id)}" aria-label="${esc(t.swapOne.replace("{x}", this._label(id)))}"><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.swapBtn)}</button></div>` : ""}</div></div>${this._swapBox(id)}`;
    }).join("");
  }

  // ---- another tobacco in place of one: similar ones first, then what else goes with the rest ----
  _swapping(id) { const w = this._s.swap; return !!w && w.id === id && w.of === this._s.selected.join("|"); }
  async _swapAsk(id) {
    const s = this._s;
    if (this._swapping(id)) { s.swap = null; this._render(); return; }
    const mine = s.swap = { id, of: s.selected.join("|"), list: null };
    this._render();
    try {
      const r = await this._ws("substitutes", { ids: s.selected, missing: id, others: true, ...this._wishes() });
      mine.list = r.substitutes; mine.others = r.others || [];
    } catch (err) { this._failed(err); if (s.swap === mine) s.swap = null; }
    if (s.swap === mine) this._render();
  }
  _swapBox(id) {
    const s = this._s, t = this._t, w = s.swap;
    if (!this._swapping(id)) return "";
    if (!w.list) return `<div class="swapbox"><span class="muted">…</span></div>`;
    const row = (x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._by[x.id].name)}</div><div class="b">${esc([this._by[x.id].brand, this._by[x.id].notes.slice(0, 3).map((n) => this._noteName(n)).join(", ")].filter(Boolean).join(" · "))}</div>${this._vtMark(this._by[x.id])}</div>
      <span class="score ${this._scoreCls(x.score)}" title="${esc(t.swapScore)}">${esc(this._num(x.score))}</span><button class="btn sec" data-a="swapTake" data-id="${esc(x.id)}">${esc(t.swapTake)}</button></div>`;
    const part = (title, list) => { const known = list.filter((x) => this._by[x.id]); return known.length ? `<h3>${esc(title)}</h3>${known.map(row).join("")}` : ""; };
    const body = part(t.swapAlike, w.list) + part(t.swapOther, w.others);
    return `<div class="swapbox" role="region" aria-label="${esc(t.swapOne.replace("{x}", this._label(id)))}">${body ? `${body}<p class="muted" style="margin:6px 0 0">${esc(t.swapHint)}</p>` : `<p class="muted" style="margin:4px 0">${esc(t.swapNone)}</p>`}</div>`;
  }
  // the new one takes the place, the share and the lock of the old one
  _swapTake(id) {
    const s = this._s, old = s.swap?.id;
    if (!old || !this._swapping(old) || s.selected.includes(id)) return;
    const put = (list) => list.map((x) => (x === old ? id : x));
    if (s.locks) s.locks = put(s.locks);
    if (s.base === old) s.base = id;
    s.ingOpen = id;
    s.selected = put(s.selected);
    s.swap = null; s.discAsk = ""; s.matchMsg = ""; s.usedTemplate = "";
    this._refresh();
  }

  // while a slider moves: only the numbers, the other sliders and the bowl change, nothing is drawn anew
  _slide(el) {
    const s = this._s, i = Number(el.dataset.i), root = this.shadowRoot;
    s.drag = s.drag || [...(s.shares || s.mix.shares)];
    s.live = rebalanceShares(s.drag, i, Number(el.value));
    const total = sessionGrams(s.rounds);
    s.live.forEach((v, k) => {
      const slider = root.getElementById(`sl-${k}`), num = root.getElementById(`sh-${k}`), g = root.querySelector(`.ing[data-row="${k}"] .g`);
      if (!slider) return;
      if (k !== i) slider.value = v;
      slider.style.setProperty("--p", `${v}%`);
      if (num.tagName === "INPUT") num.value = v; else num.textContent = `${this._num(v, v % 1 ? 1 : 0)} %`;
      g.textContent = `${this._num((total * v) / 100)} ${this._t.g}`;
    });
    const svg = root.querySelector(".bowl svg");
    if (svg) svg.outerHTML = this._bowl(s.live);
  }
  _slideEnd() {
    const s = this._s;
    if (s.live) s.shares = s.live;
    s.drag = null; s.live = null;
    this._refresh();
  }

  // how many tobaccos a mix gets
  _sizes() { return [2, 3, 4, 5].map((n) => `<option value="${n}" ${n === this._s.size ? "selected" : ""}>${n}</option>`).join(""); }

  _useUpWhy(reasons) {
    const t = this._t;
    return reasons.map((r) => (r.kind === "expires" && r.value === 0 ? t.uu_today : t[`uu_${r.kind}`].replace("{n}", r.value))).join(", ");
  }
  // why the use-up mix chose these tobaccos
  _whyUse(ids) {
    const s = this._s, t = this._t, w = s.why;
    if (!w || w.key !== this._mixKey(ids) || !w.list.length) return "";
    return `<div class="why" id="useupwhy"><b>${esc(t.useUpTitle)}</b>${w.list.map((x) => `<div>${esc(this._label(x.id))}: ${esc(this._useUpWhy(x.reasons))}</div>`).join("")}</div>`;
  }

  _renderMix() {
    const s = this._s, t = this._t;
    // the tobaccos of a mix are already in "Your mix"
    const sel = s.selected.length === 1 ? this._selRow(this._by[s.selected[0]]) : "";
    const shelfCount = s.data.tobaccos.filter((x) => this._usable(x)).length;

    let list = "";
    if (!shelfCount && s.onlyShelf) list = `<p class="muted">${esc(t.emptyShelf)}</p>`;
    else if (!s.selected.length) {
      const pk = this._picker("mix", s.data.tobaccos.filter((x) => !s.onlyShelf || this._usable(x)));
      list = `${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${pk.items.map((x) => this._tobaccoRow(x, `<button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`)).join("")}${pk.more}`;
    } else if (s.sugg.length) {
      // search and filters stay available: they narrow down what fits the selection (best fit first)
      const byId = new Map(s.sugg.map((g, i) => [g.id, { g, i }]));
      const fit = new Map(s.sugg.map((g, i) => [g.id, i]));
      const pk = this._picker("mix", s.sugg.map((g) => this._by[g.id]).filter(Boolean), fit);
      list = pk.controls + (pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : "") + pk.items.map((x) => {
        const g = byId.get(x.id).g;
        const fan = this._likedBy(x);
        const why = [this._wishHits(x.notes, s.today.wanted).length ? t.wantFits : "", fan ? t.likesIt.replace("{x}", fan) : "", ...g.reasons.slice(0, 2).map((r) => this._reasonText(r))].filter(Boolean).join(" · ");
        return this._tobaccoRow(x, `<span class="score ${this._scoreCls(g.score)}">${esc(this._num(g.score))}</span><button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`, why);
      }).join("") + pk.more;
    } else list = `<p class="muted">${esc(t.nothingFits)}</p>`;

    const L = s.data.larder;
    const places = L.areas.length ? this._placeChips() : "";
    const mixed = s.selected.length >= 2 && !!s.mix;
    const selCard = `<div class="card">
      ${s.selected.length ? `<div class="row sp"><h2>${esc(mixed ? t.optsTitle : t.selected)}</h2>${mixed ? "" : `<button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button>`}</div>` : `<p style="margin:0">${esc(shelfCount ? t.wayFirst : t.shelfFirst)}</p>`}
      ${mixed ? "" : sel}
      <div class="row" style="margin-top:14px">
        ${mixed ? "" : `<button class="btn big" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.matchBtn)}</button>${shelfCount ? "" : `<button class="btn" data-a="put"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.firstOne)}</button>`}`}
        <label class="muted">${esc(t.matchSize)}
          <select id="size" ${s.template ? "disabled" : ""}>${this._sizes()}</select></label>
      </div>${s.selected.length < 2 ? this._matchNote() : ""}${this._options(places)}
      ${mixed && shelfCount && this._optsOpen() && !this._wide() ? `<div class="row" style="margin-top:12px"><button class="btn sec" data-a="match" data-v="top"><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.again)}</button></div>` : ""}
    </div>`;
    const only = `<label class="muted"><input type="checkbox" id="only" ${s.onlyShelf ? "checked" : ""}> ${esc(t.onlyShelf)}</label>`;
    // with a mix this is only one of the next steps: folded on the phone, with the best two in the line
    const adding = !mixed || (s.addOpen ?? this._wide()), best = s.sugg.slice(0, 2).map((g) => this._by[g.id]?.name).filter(Boolean).join(", ");
    const fitsCard = `<div class="card" id="fits">${mixed ? `<button class="fold" style="margin:0" data-a="addToggle" aria-expanded="${adding}"><span><b>${esc(t.addTitle)}</b>${adding ? "" : `<small>${esc(best ? t.addBest.replace("{x}", best) : t.nothingFits)}</small>`}</span><ha-icon icon="${adding ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>` : ""}
      ${adding ? `<div class="row sp" ${mixed ? 'style="margin-top:12px"' : ""}><h2>${esc(t.fitsNow)}</h2>${only}</div>${list}` : ""}
    </div>`;

    let main = "";
    if (mixed) {
      const pairs = s.mix.pairs.map((p) => {
        const why = p.reasons.map((r) => this._reasonText(r)).join(" · ");
        return `<div class="why">${esc(this._label(p.a))} + ${esc(this._label(p.b))}: ${esc(this._num(p.score))} · ${esc(why)}</div>`;
      }).join("");
      const open = s.roundsOpen || s.rounds.length > 1 || s.headsEdit;
      // just deducted: that the stock is lower now is no warning for this mix
      const b = this._booking(this._curKey()), done = !!b && this._hoursAgo(b.ts) < 12, saved = this._mixEntry(s.selected);
      main = `${this._draftBar()}${this._mixTop()}<div class="card hero sheet">
        <div class="row sp"><h2>${esc(t.yourMix)}${s.usedTemplate ? ` <small>${esc(t.tplUsed)} ${esc(this._tplName(s.usedTemplate))}</small>` : ""}</h2>
          <span class="row mxhead"><button class="btn sec" data-a="clear" title="${esc(t.clearMix)}" aria-label="${esc(t.clearMix)}"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button><button class="btn sec" data-a="roundsToggle" aria-expanded="${open ? "true" : "false"}" title="${esc(t.amountEdit)}">${esc(sessionGrams(s.rounds))} ${esc(t.g)}<ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button></span></div>
        ${open ? `<div class="amount">${this._roundRows()}<div class="row" style="margin:10px 0 0">
          ${s.rounds.length < 8 ? `<button class="btn sec" data-a="addRound"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.roundAdd)}</button>` : ""}
          <button class="btn sec" data-a="headsToggle" aria-expanded="${s.headsEdit ? "true" : "false"}"><ha-icon icon="mdi:cog-outline"></ha-icon>${esc(t.headManage)}</button></div>
        ${s.headsEdit ? this._headsEditor() : ""}</div>` : ""}
        ${this._ingRows()}${this._vtWho(s.selected, s.grams)}
        ${done && this._mixCost(s.selected, s.grams || []) == null ? "" : this._costLine(s.selected, s.grams, bowlsOf(s.rounds))}
        ${this._steps(s.selected, shelfCount)}${this._matchNote(`<button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clearMix)}</button>`)}${this._mixMenu(s.selected, this._curKey())}${this._discardAsk()}${this._vtLine()}${this._gzLine()}${this._takeNotes()}${this._guNote()}
        ${(done ? [] : s.short || []).map((x) => `<div class="warn">⚠ ${esc(t.short)}: ${esc(this._label(x.id))} (${esc(t.shortMissing)} ${esc(this._num(x.missing_g))} ${esc(t.g)})</div>`).join("")}
        ${[...s.mix.warnings.filter((w) => w !== "too_sweet" && w !== "too_sharp"), ...(s.taste ? [s.taste] : [])].map((w) => `<div class="warn">⚠ ${esc(w === "repeat" ? this._repeatText(s.mix.repeats || []) : (t["w_" + w] || w))}</div>`).join("")}${this._habitNotes()}${done ? "" : this._restNote()}${this._dryWarn(s.selected)}${this._opinionNotes(s.selected)}${this._wishNotes(s.selected)}
        <div class="facts">${this._bowlsHtml(s.selected, s.shares || s.mix.shares)}${this._whyUse(s.selected)}</div>
        ${this._tipsHtml(s.selected, s.shares || s.mix.shares, this._curKey())}
        ${this._noteBar(s.selected)}${saved && !saved.suggested ? `<p class="muted" style="margin:8px 0 0">${this._usedText(saved)}</p>` : ""}
        <button class="fold" data-a="whyToggle" aria-expanded="${!!s.whyOpen}"><span><b>${esc(t.whyTitle)}</b></span><ha-icon icon="${s.whyOpen ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${s.whyOpen ? pairs : ""}
      </div>`;
    } else if (s.selected.length === 1) { const say = this._opinionNotes(s.selected) + this._wishNotes(s.selected); main = selCard + (say ? `<div class="card">${say}</div>` : ""); }
    const note = L.status === "unavailable" ? `<p class="muted err" style="margin:0 0 8px">${esc(t.srcUnavailable)}</p>` : "";
    // the mix first, then the selection with the wishes, then what else fits; two columns on wide screens
    if (!main) return `${note}${this._shareCard()}<div class="ptitle"><h1>${esc(t.startTitle)}</h1></div>${this._clearedNote()}${this._wishedCard()}${this._readyCard(true)}${selCard}${this._vtLine()}${this._gzLine()}${this._careLine()}${this._suLine()}${this._waysCard(`<div class="row sp"><span></span>${only}</div>${list}`)}`;
    return `${note}${this._shareCard()}<div class="grid"><div>${main}</div><div>${mixed ? selCard : ""}${this._waysFold()}${fitsCard}</div></div>`;
  }

  // ---- wishes, template and places: folded on the phone, with a line that says what counts right now ----
  _wide() { return window.matchMedia("(min-width:861px)").matches; }
  _optsOpen() { return this._s.optsOpen ?? this._wide(); }
  _optsNow() {
    const s = this._s, t = this._t, L = s.data.larder, w = s.today;
    return [s.useUp ? t.useUp : "", this._restOn() ? t.reTitle : "", this._vtBoth() ? t.vtEach : "", ...(w.mood?.words || []).map((x) => this._moodName(x)), ...w.wanted.map((x) => this._wishName(x)), ...w.without.map((x) => t.wishNot.replace("{x}", this._wishName(x))),
      ...this._here().map((g) => g.name), s.template === "auto" ? t.tplAuto : s.template ? this._tplName(s.template) : "",
      L.selected.length ? (L.selected.length === 1 ? t.opPlace : t.opPlaces.replace("{n}", L.selected.length)) : ""].filter(Boolean);
  }
  _restBox() {
    const s = this._s, t = this._t, why = this._restWhy();
    return `<div style="margin-top:8px"><label class="muted" title="${esc(t.reHint)}"><input type="checkbox" id="userest" ${s.useRest ? "checked" : ""} ${why === t.reNoGrams ? "disabled" : ""} aria-describedby="restwhy"> ${esc(t.reTitle)}</label><small class="muted" id="restwhy" style="display:block;margin:2px 0 0 28px">${esc(why || t.reHint)}</small></div>`;
  }
  _options(places) {
    const s = this._s, t = this._t, open = this._optsOpen(), now = this._optsNow();
    return `<button class="fold" data-a="optsToggle" aria-expanded="${open}"><span><b>${esc(t.opTitle)}</b>${open ? "" : `<small>${esc(now.length ? now.join(", ") : t.opNone)}</small>`}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${open ? `<div id="opts">
      <label class="muted" title="${esc(t.useUpHint)}"><input type="checkbox" id="useup" ${s.useUp ? "checked" : ""}> ${esc(t.useUp)}</label>${this._restBox()}${this._vtSwitch()}${this._wishBox()}${this._templateBox()}${places}</div>` : ""}`;
  }

  // the recipe template picker: choice, and what the chosen template asks for
  _templateBox() {
    const s = this._s, t = this._t, list = s.data.templates || [];
    if (!list.length) return "";
    const opts = [["", t.tplNone], ["auto", t.tplAuto], ...list.map((x) => [x.id, this._tplName(x.id)])];
    const cur = list.find((x) => x.id === s.template);
    const slots = cur ? `<div class="chips" style="margin-top:8px">${this._tplSlots(cur)}</div>
      <p class="muted" style="margin:6px 0 0">${esc(t["tplDesc_" + cur.id] || "")} ${esc(t.tplDir)}: ${esc(t["dir_" + cur.direction] || cur.direction)}.</p>` : "";
    return `<div style="margin-top:12px"><label class="muted">${esc(t.tplLabel)}
        <select id="tpl">${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === s.template ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>${slots}</div>`;
  }

  // a chosen tobacco: the same picture as everywhere, with an X to take it out again
  _selRow(x) {
    const t = this._t;
    return `<div class="item selrow">${this._tin(this._color(x.id))}<div class="main"><div class="t">${esc(this._label(x.id))}</div>${this._brandLine(x)}${this._chips(x.notes)}
      ${x.notes.length ? "" : `<div class="warn">${esc(t.notesMissing)}</div>`}</div>${this._dropBtn(x.id)}</div>`;
  }
  _dropBtn(id) {
    const label = esc(this._t.dropOut.replace("{x}", this._label(id)));
    return `<button class="drop" data-a="remove" data-id="${esc(id)}" aria-label="${label}" title="${label}"><ha-icon icon="mdi:close"></ha-icon></button>`;
  }

  _tobaccoRow(x, action, why = "") {
    return `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(x.name)}</div>
      ${this._brandLine(x)}
      ${this._chips(x.notes)}${why ? `<div class="why">${esc(why)}</div>` : ""}${this._vtMark(x)}${this._jump(x.id)}</div><div class="act">${action}</div></div>`;
  }

  // number of saved mixes with a tobacco, and a button that opens them
  _mixCount(id) { return (this._s.data.mixes || []).filter((m) => !m.suggested && m.ids.includes(id)).length; }
  _jump(id, words = false) {
    const n = this._mixCount(id);
    return n ? `<button class="${words ? "btn sec" : "inmix"}" data-a="tobMixes" data-id="${esc(id)}" title="${esc(this._t.tobMixes)}"><ha-icon icon="mdi:bookmark-outline"></ha-icon>${words ? `${esc(this._t.tabMixes)} (${n})` : esc(n === 1 ? this._t.inMix : this._t.inMixes.replace("{n}", n))}</button>` : "";
  }
};
