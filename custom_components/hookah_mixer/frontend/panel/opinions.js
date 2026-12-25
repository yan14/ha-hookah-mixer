// What you say about single tobaccos, and mixes or pairs that are not suggested again.
import { esc } from "./common.js";

const HEATS = ["little", "medium", "much"];

export const OpinionsPart = (Base) => class extends Base {
  // while the editor is open, what was chosen there counts; it is saved with everything else
  _opinion(id) { return { ...((this._s.data.opinions || {})[id] || {}), ...(this._s.editing?.id === id ? this._s.editing.op : null) }; }
  _anyOpinion(f) { return Object.values(this._s.data.opinions || {}).some((x) => x[f]); }

  // one to five; a tap on the chosen one takes it back
  _five(id, f, value) {
    const t = this._t, icons = f === "taste" ? ["mdi:star", "mdi:star-outline"] : ["mdi:circle", "mdi:circle-outline"];
    return `<div class="oprow"><span class="oplab">${esc(t[`op_${f}`])}</span><span class="stars" role="group" aria-label="${esc(t[`op_${f}`])}">${[1, 2, 3, 4, 5].map((n) =>
      `<button class="star ${n <= value ? "on" : ""}" data-a="op" data-id="${esc(id)}" data-f="${f}" data-v="${n}" aria-label="${n}: ${esc(t[`op_${f}${n}`])}" title="${esc(t[`op_${f}${n}`])}" aria-pressed="${n === value}"><ha-icon icon="${icons[n <= value ? 0 : 1]}"></ha-icon></button>`).join("")}</span><small>${esc(value ? t[`op_${f}${value}`] : "")}</small></div>`;
  }
  _opinionBox(id) {
    const t = this._t, o = this._opinion(id);
    return `<div class="opbox"><h3 class="edh">${esc(t.opTitleMine)}</h3>${this._five(id, "taste", o.taste || 0)}${this._five(id, "tolerate", o.tolerate || 0)}
      <div class="oprow"><span class="oplab">${esc(t.op_heat)}</span><span class="chips">${HEATS.map((h) => `<button class="chip pick ${o.heat === h ? "on" : ""}" data-a="op" data-id="${esc(id)}" data-f="heat" data-v="${h}" aria-pressed="${o.heat === h}">${esc(t[`op_heat_${h}`])}</button>`).join("")}</span></div>
      <input type="text" class="full" data-a="opNote" data-id="${esc(id)}" maxlength="300" placeholder="${esc(t.op_note)}" aria-label="${esc(t.op_note)}" value="${esc(o.note || "")}">
      <p class="muted opmine">${esc(t.op_mine)}</p></div>`;
  }
  // the short line on a closed card
  _opinionLine(id) {
    const t = this._t, o = this._opinion(id);
    const bits = [o.taste ? `<span aria-label="${esc(`${t.op_taste} ${o.taste}`)}">★ ${o.taste}</span>` : "", o.tolerate && o.tolerate <= 2 ? `<span class="low">${esc(t.op_poor)}</span>` : "", o.heat && o.heat !== "medium" ? `<span>${esc(t[`op_heat_line_${o.heat}`])}</span>` : ""].filter(Boolean);
    return bits.length ? `<small class="opline">${bits.join(" · ")}</small>` : "";
  }

  async _opinionSet(id, f, value) {
    const s = this._s;
    if (s.editing?.id === id) { s.editing.op = { ...s.editing.op, [f]: value }; this._render(); return; }
    try { s.data.opinions = (await this._ws("opinion_save", { tobacco_id: id, [f]: value })).opinions; } catch (err) { this._failed(err); return; }
    this._render();
    if (s.selected.length) this._refresh(); // the order of what fits depends on it
  }
  _opinionClick(el) {
    const { id, f, v } = el.dataset, value = f === "heat" ? v : Number(v);
    this._opinionSet(id, f, this._opinion(id)[f] === value ? null : value);
  }

  // you picked it yourself, so it stays; it is only said
  _opinionNotes(ids) {
    const t = this._t, of = new Map(ids.map((id) => [id, this._opinion(id)])), names = (test) => ids.filter((id) => test(of.get(id))).map((id) => this._label(id)).join(", ");
    const warn = (text) => `<div class="warn">⚠ ${esc(text)}</div>`, out = [];
    const poor = names((o) => o.tolerate && o.tolerate <= 2), dull = names((o) => o.taste && o.taste <= 2);
    if (poor) out.push(warn(t.op_warnTolerate.replace("{x}", poor)));
    if (dull) out.push(warn(t.op_warnTaste.replace("{x}", dull)));
    const cool = names((o) => o.heat === "little"), hot = names((o) => o.heat === "much");
    if (cool && hot) out.push(warn(t.op_warnHeat.replace("{a}", cool).replace("{b}", hot)));
    return out.join("");
  }

  // ---- lists of tobaccos: filters and orders, once there is something to filter ----
  _opinionFilters(sel, f) {
    const t = this._t, part = (k, opts) => (this._anyOpinion(k) || f[k] ? `<label>${esc(t[`op_${k}`])}${sel(k, opts, f[k])}</label>` : "");
    return part("taste", [["good", t.op_f_liked], ["bad", t.op_f_disliked], ["none", t.op_f_none]])
      + part("tolerate", [["good", t.op_f_well], ["bad", t.op_f_poor], ["none", t.op_f_none]]) + part("heat", HEATS.map((h) => [h, t[`op_heat_${h}`]]));
  }
  _opinionFits(id, f) {
    const o = this._opinion(id), fits = (want, v) => !want || (want === "good" ? v >= 4 : want === "bad" ? v <= 2 : !v);
    return fits(f.taste, o.taste) && fits(f.tolerate, o.tolerate) && (!f.heat || o.heat === f.heat);
  }
  _opinionOrders(cur) {
    return ["taste", "tolerate", "heat"].filter((k) => this._anyOpinion(k) || cur === k).map((k) => `<option value="${k}" ${cur === k ? "selected" : ""}>${esc(this._t[`op_by_${k}`])}</option>`).join("");
  }
  _opinionRank(id, by) { const v = this._opinion(id)[by]; return by === "heat" ? HEATS.indexOf(v) + 1 : v || 0; }

  // ---- never suggest again ----
  _blockOf(ids, pair = false) {
    const key = this._mixKey(ids);
    return (this._s.data.blocked || []).find((b) => b.pair === pair && this._mixKey(b.ids) === key);
  }
  _pairsOf(ids) { return ids.flatMap((a, i) => ids.slice(i + 1).map((b) => [a, b])); }
  _blocksIn(ids) { return [this._blockOf(ids), ...this._pairsOf(ids).map((p) => this._blockOf(p, true))].filter(Boolean); }
  _pairName(ids) { return ids.map((id) => this._label(id)).join(" + "); }

  async _block(ids, pair) {
    try { this._s.data.blocked = (await this._ws("block", { ids, pair })).blocked; } catch (err) { this._failed(err); return; }
    this._s.blAsk = "";
    this._render();
  }
  async _unblock(id) {
    try { this._s.data.blocked = (await this._ws("unblock", { block_id: id })).blocked; } catch (err) { this._failed(err); return; }
    this._render();
  }

  // below the stars of the mix in the mixer: what is blocked, the question, or an offer after a bad rating
  _blockBox(ids) {
    const s = this._s, t = this._t, key = this._mixKey(ids), found = this._blocksIn(ids);
    const list = found.map((b) => `<div class="row blrow"><span><ha-icon icon="mdi:cancel"></ha-icon>${esc(b.pair ? t.bl_pairDone.replace("{x}", this._pairName(b.ids)) : t.bl_mixDone)}</span><button class="btn sec" data-a="blUndo" data-id="${esc(b.id)}">${esc(t.bl_undo)}</button></div>`).join("");
    const bad = this._mixEntry(ids)?.rating, whole = !this._blockOf(ids), pairs = this._pairsOf(ids).filter((p) => !this._blockOf(p, true));
    if (s.blAsk === key) return `<div class="why blbox" id="blbox">${list}<p>${esc(t.bl_ask)}</p><div class="blopts">
      ${whole ? `<button class="btn" data-a="blMix">${esc(t.bl_mix)}</button>` : ""}${pairs.map((p) => `<button class="btn sec" data-a="blPair" data-ids="${esc(JSON.stringify(p))}">${esc(t.bl_pair.replace("{x}", this._pairName(p)))}</button>`).join("")}
      <button class="btn sec" data-a="blAsk">${esc(t.cancel)}</button></div><p class="muted">${esc(t.bl_askHint)}</p></div>`;
    if (list) return `<div class="why blbox">${list}</div>`;
    return bad && bad <= 2 ? `<div class="why blbox"><div class="row blrow"><span>${esc(t.bl_offer)}</span><button class="btn sec" data-a="blAsk"><ha-icon icon="mdi:cancel"></ha-icon>${esc(t.bl_never)}</button></div></div>` : "";
  }
  // the same as one button in the lists of mixes
  _blockBtn(m) {
    const t = this._t, b = this._blockOf(m.ids);
    if (b) return `<button class="btn sec" data-a="blUndo" data-id="${esc(b.id)}"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.bl_again)}</button>`;
    return m.suggested || (m.rating && m.rating <= 2) ? `<button class="btn sec" data-a="blMix" data-k="${esc(m.key)}" title="${esc(t.bl_never)}" aria-label="${esc(t.bl_never)}"><ha-icon icon="mdi:cancel"></ha-icon>${m.suggested ? "" : esc(t.bl_never)}</button>` : "";
  }
  _blockClick(a, el) {
    const s = this._s;
    if (a === "blAsk") { const key = this._mixKey(s.selected); s.blAsk = s.blAsk === key ? "" : key; this._render(); if (s.blAsk) this.shadowRoot.getElementById("blbox")?.scrollIntoView({ block: "center" }); }
    else if (a === "blMix") this._block(el.dataset.k ? this._keyIds(el.dataset.k) : s.selected, false);
    else if (a === "blPair") this._block(JSON.parse(el.dataset.ids), true);
    else if (a === "blUndo") this._unblock(el.dataset.id);
  }

  _renderBlocked() {
    const t = this._t, all = [...(this._s.data.blocked || [])].reverse();
    const part = (title, list) => (list.length ? `<h3>${esc(title)}</h3>${list.map((b) => `<div class="item"><div class="main"><div class="t">${esc(this._pairName(b.ids))}</div>${b.ts ? `<div class="b">${esc(this._date(b.ts))}</div>` : ""}</div><button class="btn sec" data-a="blUndo" data-id="${esc(b.id)}"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.bl_again)}</button></div>`).join("")}` : "");
    return `${this._back()}<div class="card"><h2>${esc(t.bl_never)}</h2><p class="muted">${esc(t.bl_intro)}</p>
      ${all.length ? part(t.bl_mixes, all.filter((b) => !b.pair)) + part(t.bl_pairs, all.filter((b) => b.pair)) : `<p>${esc(t.bl_none)}</p>`}</div>`;
  }
};
