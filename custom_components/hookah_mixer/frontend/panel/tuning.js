// Where your diary contradicts the estimates of Mixmaker: a suggestion, never a change by itself.
import { esc } from "./common.js";

export const TuningPart = (Base) => class extends Base {
  async _tuLoad() {
    const s = this._s;
    try { s.tuning = (await this._ws("tuning")).tuning; } catch { s.tuning = null; }
    this._render();
  }
  // where the taste of a session is shown: something waits on the page with the statistics
  _tuLine() {
    const n = this._s.data.tuning_open;
    return n ? `<button class="link" data-a="moreItem" data-v="stats">${esc(n === 1 ? this._t.tuLine1 : this._t.tuLine.replace("{n}", n))}</button>` : "";
  }
  _tuRow(x) {
    const t = this._t, name = this._noteName(x.note), colors = this._colors(x.ids), at = `data-n="${esc(x.note)}"`;
    return `<div class="tunew" data-note="${esc(x.note)}"><b>${esc(t[x.less ? "tuLouder" : "tuQuieter"].replace("{x}", name))}</b>
      <p class="muted">${esc(t[x.less ? "tuMuch" : "tuLittle"].replace("{a}", x.agree).replace("{n}", x.sessions).replace("{m}", x.mixes))}</p>
      <p>${esc(t.tuExample)}:</p>${x.ids.map((id, i) => `<div class="cl"><i style="background:${colors[i]}"></i><span>${esc(this._label(id))}</span><b>${esc(this._pct(x.before[i]))}${x.before[i] === x.after[i] ? "" : ` → ${esc(this._pct(x.after[i]))}`} %</b></div>`).join("")}
      <div class="row"><button class="btn" data-a="tuYes" ${at}><ha-icon icon="mdi:check"></ha-icon>${esc(t.tuYes)}</button><button class="btn sec" data-a="tuNo" ${at}>${esc(t.tuNo)}</button></div></div>`;
  }
  _tuningCard() {
    const s = this._s, t = this._t, d = s.tuning;
    if (!d) return "";
    const active = d.active.map((x) => `<div class="statrow"><span class="n">${esc(t[x.level > 0 ? "hbLess" : "hbMore"].replace("{x}", this._noteName(x.note)))}${Math.abs(x.level) > 1 ? ` <span class="muted">(${esc(t.tuTwice)})</span>` : ""}<br><span class="muted">${esc(t.tuSince.replace("{d}", this._date(x.ts)))}</span></span><button class="btn sec" data-a="tuBack" data-n="${esc(x.note)}" aria-label="${esc(`${t.tuBack}: ${this._noteName(x.note)}`)}">${esc(t.tuBack)}</button></div>`).join("");
    const none = d.suggest.length ? "" : `<p class="muted">${esc(d.sessions ? t.tuNone : t.tuEmpty)}</p>`;
    return `<div class="card" id="tuning"><h2>${esc(t.tuTitle)}</h2>${s.tuBefore ? `<div class="setrow" role="status"><span>${esc(t.tuDone)}</span><button class="btn sec" data-a="tuUndo">${esc(t.bl_undo)}</button></div>` : ""}
      ${d.suggest.map((x) => this._tuRow(x)).join("")}${none}${active ? `<h3>${esc(t.tuActive)}</h3>${active}${d.active.length > 1 ? `<button class="link" data-a="tuAll">${esc(t.tuAll)}</button>` : ""}` : ""}
      <p class="muted">${esc(t.tuHint)}</p>${d.report ? `<button class="btn sec" data-a="tuCopy"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.lnCopy)}</button><p class="muted" role="status">${esc(s.tuMsg || t.tuCopyHint)}</p>` : ""}</div>`;
  }
  async _tuDo(type, data) {
    const s = this._s;
    if (s.tuBusy) return;
    s.tuBusy = true;
    try { const r = await this._ws(type, data); s.tuning = r.tuning; s.tuBefore = r.before; s.data.tuning_open = r.tuning.suggest.length; } catch (err) { this._failed(err); }
    s.tuBusy = false;
    if (s.selected.length) await this._refresh(false);
    this._render();
  }
  _tuningAction(a, el) {
    const s = this._s, note = el.dataset.n;
    if (a === "tuYes" || a === "tuNo") this._tuDo("tuning_decide", { note, accept: a === "tuYes" });
    else if (a === "tuBack") this._tuDo("tuning_back", { note });
    else if (a === "tuAll") { if (window.confirm(this._t.tuAllAsk)) this._tuDo("tuning_back", {}); }
    else if (a === "tuUndo") this._tuDo("tuning_back", { before: s.tuBefore });
    else if (a === "tuCopy") this._copy(s.tuning.report).then(() => { s.tuMsg = s.shMsg; s.shMsg = ""; this._render(); });
  }
};
