// Bowls and pods: profiles and the rounds of a session.
import { esc } from "./common.js";
import { roundGrams, sessionGrams } from "./numbers.js";

export const HeadsPart = (Base) => class extends Base {
  // ---- head and pod profiles, rounds of a session ----
  _head(id) { return (this._s.data.heads || []).find((h) => h.id === id) || null; }

  // the amount of the first round is what a single mix uses (and what gets saved with a mix)
  _syncTotal() {
    const s = this._s;
    if (!s.rounds.length) s.rounds = [{ headId: null, count: 1, g: 20 }];
    s.total = s.rounds[0].g;
  }

  _setTotal(g) {
    this._s.rounds = [{ headId: null, count: 1, g: Math.max(1, Math.min(500, Number(g) || 20)) }];
    this._syncTotal();
  }

  // first start: the default profile is used; later changes of the list keep the rounds consistent
  _initHeads() {
    const s = this._s;
    if (!this._headsInit) {
      this._headsInit = true;
      const d = (s.data.heads || []).find((h) => h.default);
      if (d) s.rounds = [{ headId: d.id, count: d.count, g: roundGrams(d, d.count) }];
    }
    this._fixRounds();
  }

  _fixRounds() {
    const s = this._s;
    for (const r of s.rounds) {
      if (!r.headId) continue;
      const h = this._head(r.headId);
      if (h) r.g = roundGrams(h, r.count);
      else r.headId = null; // the profile is gone: the amount stays as a own amount
    }
    this._syncTotal();
  }

  _roundChange(t) {
    const s = this._s, r = s.rounds[Number(t.dataset.i)];
    if (!r) return;
    if (t.dataset.a === "rhead") {
      const h = this._head(t.value);
      r.headId = h ? h.id : null;
      if (h) { r.count = h.count; r.g = roundGrams(h, r.count); }
    } else if (t.dataset.a === "rcount") {
      r.count = Math.max(1, Math.min(10, Math.round(Number(t.value) || 1)));
      const h = this._head(r.headId);
      if (h) r.g = roundGrams(h, r.count);
    } else {
      r.g = Math.max(1, Math.min(500, Number(t.value) || 20));
      r.headId = null; // typed by hand: an own amount
    }
    this._syncTotal();
    this._refresh();
  }

  _draftChange(t) {
    const d = this._s.headDraft;
    if (!d) return;
    if (t.dataset.f === "grams") d.grams = Math.max(0.5, Math.min(200, Number(t.value) || 12));
    else if (t.dataset.f === "count") d.count = Math.max(1, Math.min(10, Math.round(Number(t.value) || 1)));
    else if (t.dataset.f === "default") d.default = t.checked;
    this._render();
  }

  async _headSave() {
    const s = this._s, d = s.headDraft;
    if (!d || !String(d.name || "").trim()) return;
    try {
      const r = await this._ws("head_save", {
        ...(d.id ? { head_id: d.id } : {}), name: d.name, grams: d.grams, count: d.count, default: !!d.default,
      });
      const made = !d.id && r.heads.find((h) => !(s.data.heads || []).some((x) => x.id === h.id));
      s.data.heads = r.heads;
      s.headDraft = null;
      // a new default profile, or one made right at the mix, is what the mix is for
      if (made && s.rounds.length === 1 && !s.rounds[0].headId && (made.default || s.tab === "mix")) s.rounds = [{ headId: made.id, count: made.count, g: roundGrams(made, made.count) }];
      this._fixRounds();
      this._refresh();
    } catch { s.headMsg = this._t.saveErr; this._render(); }
  }

  async _headDelete(id) {
    const s = this._s;
    try {
      const r = await this._ws("head_delete", { head_id: id });
      s.data.heads = r.heads;
      s.headDraft = null;
      this._fixRounds();
      this._refresh();
    } catch { s.headMsg = this._t.saveErr; this._render(); }
  }

  // one line per round: profile, count, grams
  _roundRows() {
    const s = this._s, t = this._t, heads = s.data.heads || [], many = s.rounds.length > 1;
    const rows = s.rounds.map((r, i) => {
      const opts = [`<option value="">${esc(t.headCustom)}</option>`, ...heads.map((h) => `<option value="${esc(h.id)}" ${h.id === r.headId ? "selected" : ""}>${esc(h.name)} · ${esc(h.grams)} ${esc(t.g)}</option>`)].join("");
      return `<div class="row" style="margin:8px 0 0">
        ${many ? `<span class="muted">${esc(t.roundN)} ${i + 1}</span>` : ""}
        ${i > 0 ? `<button class="btn sec" data-a="delRound" data-i="${i}" title="${esc(t.roundDel)}" aria-label="${esc(t.roundDel)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}
        ${heads.length ? `<select data-a="rhead" data-i="${i}" aria-label="${esc(t.headsTitle)}">${opts}</select>` : ""}
        ${r.headId ? `<label class="muted">${esc(t.headCount)} <input type="number" min="1" max="10" step="1" data-a="rcount" data-i="${i}" value="${esc(r.count)}"></label>` : ""}
        <label>${esc(many ? t.roundGrams : t.grams)} <input type="number" min="1" max="500" step="1" data-a="rg" data-i="${i}" value="${esc(r.g)}"></label>
      </div>`;
    }).join("");
    const total = many ? `<p class="muted" style="margin:8px 0 0"><b>${esc(t.roundsTotal)}: ${esc(sessionGrams(s.rounds))} ${esc(t.g)}</b> · ${s.rounds.length} ${esc(t.roundsWord)}. ${esc(t.sessionHint)}</p>` : "";
    return rows + total;
  }

  _headsEditor(bare = false) {
    const s = this._s, t = this._t, heads = s.data.heads || [], d = s.headDraft;
    const list = heads.length ? heads.map((h) => `<div class="item"><div class="main"><div class="t">${esc(h.name)}${h.default ? ` <span class="chip">${esc(t.headDefaultSet)}</span>` : ""}</div>
        <div class="b">${esc(h.grams)} ${esc(t.g)} × ${esc(h.count)}</div></div>
        <div class="act"><button class="btn sec" data-a="headEdit" data-id="${esc(h.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>
        <button class="btn danger" data-a="headDel" data-id="${esc(h.id)}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div></div>`).join("")
      : `<p class="muted">${esc(t.headsNone)}</p>`;
    const form = d ? `<div style="margin-top:10px"><div class="row">
        <label class="muted">${esc(t.headName)} <input type="text" data-a="hdraft" data-f="name" maxlength="40" value="${esc(d.name)}"></label>
        <label class="muted">${esc(t.headGrams)} <input type="number" min="0.5" max="200" step="0.5" data-a="hdraft" data-f="grams" value="${esc(d.grams)}"></label>
        <label class="muted">${esc(t.headCount)} <input type="number" min="1" max="10" step="1" data-a="hdraft" data-f="count" value="${esc(d.count)}"></label>
        <label class="muted"><input type="checkbox" data-a="hdraft" data-f="default" ${d.default ? "checked" : ""}> ${esc(t.headDefault)}</label></div>
        <div class="row" style="margin-top:8px"><button class="btn" data-a="headSave"><ha-icon icon="mdi:check"></ha-icon>${esc(t.save)}</button>
        <button class="btn sec" data-a="headCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`
      : `<div class="row" style="margin-top:8px"><button class="btn" data-a="headNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.headNew)}</button></div>`;
    return `<div ${bare ? "" : 'style="margin-top:12px;padding-top:10px;border-top:1px solid var(--mx-line)"'}>${bare ? "" : `<h3 style="margin:0 0 4px">${esc(t.headsTitle)}</h3>`}
      <p class="muted" style="margin:0 0 6px">${esc(t.headsHint)}</p>${s.headMsg ? `<div class="warn">${esc(s.headMsg)}</div>` : ""}${list}${form}</div>`;
  }

  _renderProfiles() {
    const t = this._t;
    return `${this._back()}<div class="card"><h2>${esc(t.profilesTitle)}</h2><p class="muted" style="margin:4px 0 8px">${esc(t.profilesIntro)}</p>${this._headsEditor(true)}</div><div class="card"><h2>${esc(t.tiHeatWith)}</h2><p class="muted">${esc(t.tiHeatWithHint)}</p>${this._tipPick("p")}${this._tipOffset()}</div>`;
  }
};
