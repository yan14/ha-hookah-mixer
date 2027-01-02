// Two mixes side by side. What is the same is said once, what is not known is called unknown, and nobody wins.
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";

export const ComparePart = (Base) => class extends Base {
  // ---- what can be compared; a reference stays valid as long as the thing is there ----
  _cpChoices() {
    const s = this._s, t = this._t, ok = (ids) => ids.length >= 2 && ids.every((id) => this._by[id]), names = (ids) => ids.map((id) => this._shortName(id)).join(" + ");
    const now = s.selected.length >= 2 && ok(s.selected) ? [{ ref: "now", name: (s.vd ? s.vd.name : this._mixEntry(s.selected)?.name) || names(s.selected), ids: [...s.selected], shares: s.shares ? [...s.shares] : null, m: this._mixEntry(s.selected) }] : [];
    const saved = (s.data.mixes || []).filter((m) => !m.suggested && ok(m.ids)).map((m) => ({ ref: `m:${m.key}`, name: this._mixName(m), ids: m.ids, shares: m.shares?.length === m.ids.length ? m.shares : null, m }));
    const plan = this._evening().bowls.filter((b) => ok(b.ids)).map((b, i) => ({ ref: `e:${i}`, name: `${i + 1}. ${names(b.ids)}`, ids: b.ids, shares: b.shares, m: this._mixEntry(b.ids) }));
    const wait = this._held().filter((x) => x.content && ok(x.content.ids)).map((x) => ({ ref: `r:${x.id}`, name: [x.name, this._boxMix(x.content)].filter(Boolean).join(": "), ids: x.content.ids, shares: x.content.shares, m: s.data.mixes.find((m) => m.key === x.content.key) }));
    return [[t.cpNow, now], [t.tabMixes, saved], [t.moreEvening, plan], [t.cpWaits, wait]].filter(([, list]) => list.length);
  }
  _cpFind(ref) { return ref ? this._cpChoices().flatMap(([, list]) => list).find((x) => x.ref === ref) : null; }
  _cpOpen(ref) {
    const s = this._s;
    s.cp = { a: ref, b: "" };
    s.tab = "compare";
    this._render();
    window.scrollTo(0, 0);
    this.shadowRoot.getElementById("cpb")?.focus({ preventScroll: true });
  }
  async _cpLoad() {
    const s = this._s, pair = [this._cpFind(s.cp?.a), this._cpFind(s.cp?.b)];
    if (!pair.every(Boolean) || pair[0].ref === pair[1].ref) return;
    const mixes = pair.map((x) => ({ ids: x.ids, ...(x.shares ? { shares: x.shares } : {}) })), key = JSON.stringify(mixes);
    if (s.cpR?.key === key) return;
    s.cpR = { key };
    try { const r = await this._ws("compare", { mixes }); if (s.cpR?.key === key) s.cpR.mixes = r.mixes; } catch { if (s.cpR?.key === key) s.cpR.failed = true; }
    this._render();
  }
  _compareAction(a, el) {
    const s = this._s, v = el.dataset.v;
    if (a === "cpNow") this._cpOpen("now");
    else if (a === "cpMix") this._cpOpen(`m:${el.dataset.k}`);
    else if (a === "cpParts") { s.cpParts = !s.cpParts; this._render(); }
    else if (a === "cpGo") {
      const x = this._cpFind(v);
      if (!x) return;
      if (v === "now") { this._goTo("mix"); return; }
      if (v.startsWith("m:")) { this._openMix(x.m.key); return; }
      Object.assign(s, { locks: null, vd: null, varKey: "", selected: [...x.ids], shares: [...x.shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, base: null });
      this._refresh();
      window.scrollTo(0, 0);
    }
  }
  _compareChange(el) { (this._s.cp ||= { a: "", b: "" })[el.id === "cpa" ? "a" : "b"] = el.value; this._render(); }

  // ---- the table: a line for the word, below it both values, or one when they are the same ----
  _cpRow(label, a, b) {
    const same = a === b;
    return `<tr class="cplabel"><th colspan="2" scope="rowgroup">${esc(label)}</th></tr><tr class="${same ? "cpsame" : "cpdiff"}">${same ? `<td colspan="2"><span class="muted">${esc(this._t.cpBoth)}:</span> ${esc(a)}</td>` : `<td>${esc(a)}</td><td>${esc(b)}</td>`}</tr>`;
  }
  _cpTable(pair, got) {
    const s = this._s, t = this._t, g = Number(s.data.bowl_g) || 20, both = (fn) => pair.map((x, i) => fn(x, got[i])), row = (label, fn) => this._cpRow(label, ...both(fn)), part = (text, some) => (some ? `${text} (${t.cpPart})` : text);
    const num = (v) => this._num(v, v % 1 ? 1 : 0), grams = (r) => r.shares.map((p) => (p * g) / 100), sign = (v) => (v ? `${v > 0 ? "+" : "−"}${this._num(Math.abs(v))}` : "0");
    const head = pair.map((x, i) => `<th scope="col"><span class="mini" aria-hidden="true">${bowlSvg(this._colors(x.ids), got[i].shares, null, 84)}</span><b>${esc(x.name)}</b><button class="btn sec" data-a="cpGo" data-v="${esc(x.ref)}" aria-label="${esc(`${t.mxOpen}: ${x.name}`)}">${esc(t.mxOpen)}</button></th>`).join("");
    const one = (r) => r.ids.length === 2, codes = [...new Set(got.flatMap((r) => r.parts.map((p) => p.code)))], points = (r, code) => r.parts.find((p) => p.code === code)?.points || 0;
    const parts = s.cpParts ? codes.map((c) => this._cpRow(c === "pairs" && !(one(pair[0]) && one(pair[1])) ? t.ex_pairs_n : t[`ex_${c}`] || c, ...got.map((r) => (c === "pairs" ? this._num(points(r, c)) : sign(points(r, c)))))).join("") : "";
    const names = (list) => list.map((n) => this._noteName(n)).join(", "), shared = got[0].notes.filter((n) => got[1].notes.includes(n)), only = got.map((r) => names(r.notes.filter((n) => !shared.includes(n))));
    const flavours = `<tr class="cplabel"><th colspan="2" scope="rowgroup">${esc(t.cpFlavours)}</th></tr>${shared.length ? `<tr class="cpsame"><td colspan="2"><span class="muted">${esc(t.cpBoth)}:</span> ${esc(names(shared))}</td></tr>` : ""}${only.some(Boolean) ? `<tr class="cpdiff">${only.map((x, i) => `<td>${esc(x || (got[i].notes.length ? t.cpNoMore : t.cpUnknown))}</td>`).join("")}</tr>` : ""}`;
    const share = (x, r, id) => { const i = x.ids.indexOf(id); return i < 0 ? t.cpNotIn : `${num(Math.round(r.shares[i] * 10) / 10)} %, ${num(Math.round(grams(r)[i] * 10) / 10)} ${t.g}`; };
    const tobaccos = [...new Set(pair.flatMap((x) => x.ids))].map((id) => row(this._label(id), (x, r) => share(x, r, id))).join("");
    const leaf = (r) => { const list = Object.entries(r.leaf).sort((a, b) => b[1] - a[1]); return list.length ? part(list.map(([k, v]) => `${list.length > 1 ? `${v} % ` : ""}${t[`base_${k}`] || k}`).join(", "), r.leaf_part) : t.cpUnknown; };
    const stock = (x, r) => { const gone = x.ids.filter((id) => !this._usable(this._by[id])).length; return gone ? (gone === 1 ? t.mxGone1 : t.mxGoneN.replace("{n}", gone)) : this._bowlsText(this._bowls(x.ids, r.shares)) || t.cpUnknown; };
    const answers = pair.map((x) => (x.m?.diary || []).map((e) => e.guests).filter(Boolean)), guests = answers.map((l) => (this._gsMean(l) ? this._gsText(l).replace(/^[^:]*: /, "") : l.length ? t.cpFew : t.cpNone));
    const section = (title, rows) => `<tr class="cpsec"><th colspan="2" scope="rowgroup">${esc(title)}</th></tr>${rows}`;
    return `<table class="cptable"><caption class="sr">${esc(t.moreCompare)}</caption><thead><tr>${head}</tr></thead><tbody>
      ${row(t.score, (x, r) => `${this._num(r.score)} · ${this._fitWord(r.score)}`)}${got.some((r) => r.no_notes.length) ? `<tr>${got.map((r) => `<td class="warn">${r.no_notes.length ? esc(t.cpNoNotes.replace("{x}", r.no_notes.map((id) => this._label(id)).join(", "))) : ""}</td>`).join("")}</tr>` : ""}
      <tr><td colspan="2"><button class="link" data-a="cpParts" aria-expanded="${!!s.cpParts}">${esc(s.cpParts ? t.cpPartsHide : t.cpPartsShow)}</button></td></tr>${parts}
      ${row(t.strength, (x, r) => (r.strength ? part(t[`str_${r.strength}`], r.strength_part) : t.cpUnknown))}${row(t.cpBalance, (x, r) => (r.balance ? t[`cp_${r.balance}`] : t.cpUnknown))}${row(t.cpLeaf, (x, r) => leaf(r))}${flavours}
      ${section(t.cpBowl.replace("{g}", num(g)), tobaccos)}${this._usesPrices() ? row(t.cpCost, (x, r) => { const c = this._mixCost(x.ids, grams(r)); return c == null ? t.cpUnknown : this._money(c); }) : ""}${this._weighed() ? row(t.cpStock, stock) : ""}
      ${section(t.cpYours, row(t.cpStars, (x) => (x.m?.rating ? `${"★".repeat(x.m.rating)} ${x.m.rating}` : t.cpNone)) + (answers.some((l) => l.length) ? this._cpRow(t.cpGuests, ...guests) : "") + row(t.cpSmoked, (x) => String(x.m?.count || 0)))}</tbody></table>`;
  }

  _renderCompare2() {
    const s = this._s, t = this._t, groups = this._cpChoices(), all = groups.flatMap(([, l]) => l), cp = (s.cp ||= { a: "", b: "" });
    for (const k of ["a", "b"]) if (cp[k] && !all.some((x) => x.ref === cp[k])) cp[k] = "";
    const select = (k, label) => `<label class="tmwhat"><span>${esc(label)}</span><select id="cp${k}" class="full"><option value="">${esc(t.cpChoose)}</option>${groups.map(([name, list]) => `<optgroup label="${esc(name)}">${list.map((x) => `<option value="${esc(x.ref)}" ${x.ref === cp[k] ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</optgroup>`).join("")}</select></label>`;
    const pair = [this._cpFind(cp.a), this._cpFind(cp.b)], twice = pair[0] && pair[0].ref === pair[1]?.ref;
    this._cpLoad();
    const r = s.cpR, body = all.length < 2 ? `<p class="muted">${esc(t.cpTooFew)}</p>` : twice ? `<p class="muted">${esc(t.cpTwice)}</p>` : !pair.every(Boolean) ? "" : r?.failed ? `<div class="warn" role="alert">${esc(t.errorLoad)}</div>` : r?.mixes ? this._cpTable(pair, r.mixes) : `<p class="muted">…</p>`;
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreCompare)}</h1><p class="sub">${esc(t.cpIntro)}</p></div>
      <div class="card"><div class="cppick">${select("a", t.cpFirst)}${select("b", t.cpSecond)}</div></div>${body ? `<div class="card" id="cpcard">${body}</div>` : ""}`;
  }
};
