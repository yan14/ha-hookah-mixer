// The page "Mixer".
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";
import { rebalanceShares, sessionGrams } from "./numbers.js";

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
    const base = s.base && s.selected.includes(s.base) ? s.base : s.selected[0];
    try {
      if (m) await this._ws("mix_delete", { key: m.key });
      await this._fetchMixes();
    } catch (err) { this._failed(err); }
    s.varKey = ""; s.vd = null; s.selected = base ? [base] : []; s.shares = null; s.subs = {};
    await this._refresh();
  }

  async _match() {
    const s = this._s;
    try {
      const r = await this._ws("mix_and_match", {
        ...(s.template ? { template: s.template } : { size: s.size }),
        ...(s.selected[0] ? { start: s.selected[0] } : {}),
        ...(s.useUp ? { use_up: true } : {}), ...this._wishes(),
      });
      if (!r.mix) { s.matchMsg = this._noMatchText(); this._render(); return; }
      s.vd = null; s.varKey = "";
      s.matchMsg = "";
      s.usedTemplate = r.template || "";
      s.why = { key: this._mixKey(r.mix.ids), list: r.use_up || [] };
      s.base = s.selected[0] || r.mix.ids[0];
      s.selected = r.mix.ids; s.shares = r.mix.shares;
      await this._refresh();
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
      <span class="heart ${m?.favorite ? "on" : ""}" data-a="fav" data-k="${esc(key)}" title="${esc(t.mxFav)}"><ha-icon icon="${m?.favorite ? "mdi:heart" : "mdi:heart-outline"}"></ha-icon></span>
      ${this._s.vd ? "" : m && !m.suggested ? `<span class="kept"><ha-icon icon="mdi:check"></ha-icon>${esc(t.mxKept)}</span>` : `<button class="btn sec" data-a="keepMix"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.mxKeep)}</button>`}</div>`;
  }

  // what you can do with the mix itself
  _mixActions(ids, key) {
    const t = this._t, m = this._mixEntry(ids);
    return `<div class="row acts2"><button class="btn sec" data-a="shareMix" data-k="${esc(key)}"><ha-icon icon="mdi:share-variant-outline"></ha-icon>${esc(t.shShare)}</button>
      <button class="btn sec" data-a="tplFromMix"><ha-icon icon="mdi:playlist-plus"></ha-icon>${esc(t.tplFromMix)}</button>
      ${m ? `<button class="btn sec" data-a="varTry" data-k="${esc(key)}"><ha-icon icon="mdi:source-branch"></ha-icon>${esc(t.varTry)}</button>` : ""}
      ${this._s.vd || this._can("grams") ? "" : `<button class="btn sec" data-a="mixed"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(t.mxSmoked)}</button>`}</div>${m && !m.suggested ? `<p class="muted" style="margin:8px 0 0">${this._usedText(m)}</p>` : ""}`;
  }

  // optional name and note of the mix; saved when the field loses focus
  _noteBar(ids) {
    const t = this._t, m = this._mixEntry(ids);
    return `<input type="text" class="full" id="mnote" maxlength="300" placeholder="${esc(t.mxNote)}" aria-label="${esc(t.mxNote)}" value="${esc(m?.note || "")}" style="margin-top:10px">`;
  }

  // name, score and stars on top: with the smoke of the flavours behind it, or as the bowl from above
  _mixTop() {
    const s = this._s, t = this._t, ids = s.selected, m = this._mixEntry(ids), v = s.mix.score, shares = s.shares || s.mix.shares;
    const fams = [...new Set(ids.flatMap((id) => this._by[id].notes.slice(0, 2).map((n) => this._note?.[n]?.family)))].filter((f) => f && t["fam_" + f]).slice(0, 4).map((f) => t["fam_" + f]);
    const word = t[v >= 8 ? "q_top" : v >= 7 ? "q_good" : v >= 5 ? "q_ok" : "q_bad"];
    const score = s.data.mixer_view === "bowl"
      ? `<div class="bowl" title="${esc(t.score)}">${this._bowl(shares)}<div class="hub"><b>${esc(this._num(v))}</b><span>${esc(word)}</span></div></div>`
      : `<div class="bigscore" title="${esc(t.score)}"><b>${esc(this._num(v))}</b><span>${esc(t.ofTen)}<br><strong>${esc(word)}</strong></span></div>`;
    return `<div class="mxtop"><input type="text" class="titlein" id="mname" maxlength="60" placeholder="${esc(t.mxTitle)}" aria-label="${esc(t.mxTitle)}" value="${esc(s.vd ? s.vd.name : m?.name || "")}">
      <p class="sub">${esc(fams.join(", "))}</p>${score}${this._rateBar(ids, this._curKey())}</div>`;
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
    const s = this._s, t = this._t, colors = this._colors(s.selected);
    return s.selected.map((id, i) => {
      const x = this._by[id], share = Math.round((s.shares?.[i] ?? s.mix.shares[i]) * 10) / 10;
      const bits = [t["role_" + (s.mix.roles?.[i] || "partner")], x.brand, x.notes.slice(0, 3).map((n) => this._noteName(n)).join(", ")].filter(Boolean);
      return `<div class="ing" data-row="${i}">${this._tin(colors[i])}<div class="m">
          <div class="l"><strong class="nm">${esc(x.name)}</strong><span class="ge"><b class="g">${s.grams ? esc(this._num(s.grams[i])) : "–"} ${esc(t.g)}</b>${this._dropBtn(id)}</span></div>
          <input type="range" id="sl-${i}" class="slide" data-a="slide" data-i="${i}" min="0" max="100" step="1" value="${esc(share)}" style="--p:${esc(share)}%;--c:${colors[i]}" aria-label="${esc(`${t.shareOf} ${this._label(id)}`)}">
          <div class="l lo"><span>${esc(bits.join(" · "))}</span><label class="pc"><input type="number" id="sh-${i}" min="0" max="100" step="1" aria-label="${esc(`${t.share} ${this._label(id)}`)}" data-a="share" data-i="${i}" value="${esc(share)}"> %</label></div></div></div>`;
    }).join("");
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
      num.value = v;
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

  // why the use-up mix chose these tobaccos
  _whyUse(ids) {
    const s = this._s, t = this._t, w = s.why;
    if (!w || w.key !== this._mixKey(ids) || !w.list.length) return "";
    const text = (r) => (r.kind === "expires" && r.value === 0 ? t.uu_today : t[`uu_${r.kind}`].replace("{n}", r.value));
    return `<div class="why" id="useupwhy"><b>${esc(t.useUpTitle)}</b>${w.list.map((x) => `<div>${esc(this._label(x.id))}: ${esc(x.reasons.map(text).join(", "))}</div>`).join("")}</div>`;
  }

  _renderMix() {
    const s = this._s, t = this._t;
    const sel = s.selected.map((id) => this._selRow(this._by[id])).join("");
    const shelfCount = s.data.tobaccos.filter((x) => x.owned).length;

    let list = "";
    if (!shelfCount && s.onlyShelf) list = `<p class="muted">${esc(t.emptyShelf)}</p>`;
    else if (!s.selected.length) {
      const pk = this._picker("mix", s.data.tobaccos.filter((x) => !s.onlyShelf || x.owned));
      list = `${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${pk.items.map((x) => this._tobaccoRow(x, `<button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`)).join("")}${pk.more}`;
    } else if (s.sugg.length) {
      // search and filters stay available: they narrow down what fits the selection (best fit first)
      const byId = new Map(s.sugg.map((g, i) => [g.id, { g, i }]));
      const fit = new Map(s.sugg.map((g, i) => [g.id, i]));
      const pk = this._picker("mix", s.sugg.map((g) => this._by[g.id]).filter(Boolean), fit);
      list = pk.controls + (pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : "") + pk.items.map((x) => {
        const g = byId.get(x.id).g;
        const fan = this._likedBy(x);
        const why = [fan ? t.likesIt.replace("{x}", fan) : "", ...g.reasons.slice(0, 2).map((r) => this._reasonText(r))].filter(Boolean).join(" · ");
        return this._tobaccoRow(x, `<span class="score ${this._scoreCls(g.score)}">${esc(this._num(g.score))}</span><button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`, why);
      }).join("") + pk.more;
    } else list = `<p class="muted">${esc(t.nothingFits)}</p>`;

    const L = s.data.larder;
    const places = L.status === "ok" && L.areas.length ? this._placeChips() : "";
    const mixed = s.selected.length >= 2 && !!s.mix;
    const selCard = `<div class="card">
      <div class="row sp"><h2>${esc(mixed ? t.optsTitle : t.selected)}</h2>${s.selected.length ? `<button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button>` : ""}</div>
      ${sel || `<p class="muted" style="margin:8px 0 0">${esc(t.pickFirst)}</p>`}
      <div class="row" style="margin-top:14px">
        ${mixed ? "" : `<button class="btn" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.matchBtn)}</button>${shelfCount ? "" : `<span class="muted">${esc(t.shelfFirst)}</span>`}`}
        <label class="muted">${esc(t.matchSize)}
          <select id="size" ${s.template ? "disabled" : ""}>${[2, 3, 4].map((n) => `<option value="${n}" ${n === s.size ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <label class="muted" title="${esc(t.useUpHint)}"><input type="checkbox" id="useup" ${s.useUp ? "checked" : ""}> ${esc(t.useUp)}</label>
      </div>${this._wishBox()}${this._templateBox()}
      ${s.matchMsg && s.selected.length < 2 ? `<div class="warn" role="status">${esc(s.matchMsg)}</div>` : ""}${places}
    </div>`;
    const fitsCard = `<div class="card">
      <div class="row sp"><h2>${esc(s.selected.length ? t.fitsNow : t.pickList)}</h2>
        <label class="muted"><input type="checkbox" id="only" ${s.onlyShelf ? "checked" : ""}> ${esc(t.onlyShelf)}</label></div>
      ${list}
    </div>`;

    let main = "";
    if (mixed) {
      const pairs = s.mix.pairs.map((p) => {
        const why = p.reasons.map((r) => this._reasonText(r)).join(" · ");
        return `<div class="why">${esc(this._label(p.a))} + ${esc(this._label(p.b))}: ${esc(this._num(p.score))} · ${esc(why)}</div>`;
      }).join("");
      const open = s.roundsOpen || s.rounds.length > 1 || s.headsEdit;
      main = `${this._draftBar()}${this._mixTop()}<div class="card hero sheet">
        <div class="row sp"><h2>${esc(t.yourMix)}${s.usedTemplate ? ` <small>${esc(t.tplUsed)} ${esc(this._tplName(s.usedTemplate))}</small>` : ""}</h2>
          <button class="btn sec" data-a="roundsToggle" aria-expanded="${open ? "true" : "false"}" title="${esc(t.amountEdit)}">${esc(sessionGrams(s.rounds))} ${esc(t.g)}<ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button></div>
        ${open ? `<div class="amount">${this._roundRows()}<div class="row" style="margin:10px 0 0">
          ${s.rounds.length < 8 ? `<button class="btn sec" data-a="addRound"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.roundAdd)}</button>` : ""}
          <button class="btn sec" data-a="headsToggle" aria-expanded="${s.headsEdit ? "true" : "false"}"><ha-icon icon="mdi:cog-outline"></ha-icon>${esc(t.headManage)}</button></div>
        ${s.headsEdit ? this._headsEditor() : ""}</div>` : ""}
        ${this._ingRows()}
        ${this._costLine(s.selected, s.grams, s.rounds.reduce((a, x) => a + (Number(x.count) || 1), 0))}
        <div class="acts"><button class="btn big" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.again)}</button>
          <button class="btn sec" data-a="resetShares"><ha-icon icon="mdi:restore"></ha-icon><span>${esc(t.resetShares)}</span></button>
          ${this._mixEntry(s.selected) ? `<button class="btn discard" data-a="discard" title="${esc(t.mxDiscardHint)}"><ha-icon icon="mdi:delete-outline"></ha-icon><span>${esc(t.mxDiscard)}</span></button>` : ""}</div>${s.matchMsg ? `<div class="warn" id="matchmsg" role="status">${esc(s.matchMsg)}<div class="row" style="margin-top:6px"><button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button></div></div>` : ""}${this._discardAsk()}
        ${(s.short || []).map((x) => `<div class="warn">⚠ ${esc(t.short)}: ${esc(this._label(x.id))} (${esc(t.shortMissing)} ${esc(this._num(x.missing_g))} ${esc(t.g)})</div>`).join("")}
        ${s.mix.warnings.map((w) => `<div class="warn">⚠ ${esc(w === "repeat" ? this._repeatText(s.mix.repeats || []) : (t["w_" + w] || w))}</div>`).join("")}${this._dryWarn(s.selected)}${this._wishNotes(s.selected)}
        ${this._takeBar()}
        <div class="facts">${this._bowlsHtml(s.selected, s.shares || s.mix.shares)}${this._whyUse(s.selected)}</div>
        ${this._noteBar(s.selected)}${this._mixActions(s.selected, this._curKey())}
        <div class="why"><b>${esc(t.whyTitle)}</b></div>${pairs}
      </div>`;
    } else if (s.selected.length === 1) main = selCard + (this._wishNotes(s.selected) ? `<div class="card">${this._wishNotes(s.selected)}</div>` : "");
    const note = L.status === "unavailable" ? `<p class="muted err" style="margin:0 0 8px">${esc(t.srcUnavailable)}</p>` : "";
    // the mix first, then the selection with the wishes, then what else fits; two columns on wide screens
    if (!main) return `${note}${this._shareCard()}<div class="ptitle"><h1>${esc(t.startTitle)}</h1><p class="sub">${esc(t.startHint)}</p></div>${selCard}${fitsCard}`;
    return `${note}${this._shareCard()}<div class="grid"><div>${main}</div><div>${mixed ? selCard : ""}${fitsCard}</div></div>`;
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
      ${this._chips(x.notes)}${why ? `<div class="why">${esc(why)}</div>` : ""}</div><div class="act">${this._jump(x.id)}${action}</div></div>`;
  }

  // number of saved mixes with a tobacco, and a button that opens them
  _mixCount(id) { return (this._s.data.mixes || []).filter((m) => !m.suggested && m.ids.includes(id)).length; }
  _jump(id, words = false) {
    const n = this._mixCount(id);
    return n ? `<button class="btn sec" data-a="tobMixes" data-id="${esc(id)}" title="${esc(this._t.tobMixes)}"><ha-icon icon="mdi:star-outline"></ha-icon>${words ? `${esc(this._t.tabMixes)} (${n})` : n}</button>` : "";
  }
};
