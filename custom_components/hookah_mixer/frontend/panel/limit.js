// Your own limit: sessions per week, or a break. One quiet line, nothing is locked and nothing is judged.
import { esc } from "./common.js";

export const LimitPart = (Base) => class extends Base {
  _gzCount(n) { return n === 1 ? this._t.crSession1 : this._t.crSessions.replace("{n}", n); }
  _gzDay(iso) { return new Date(`${iso}T12:00`).toLocaleDateString(this._lang === "de" ? "de-DE" : undefined, { weekday: "short", day: "numeric", month: "long", year: "numeric" }); }
  _gzText() {
    const t = this._t, l = this._s.data.limit || {};
    return l.state === "break" ? t.gzBreak.replace("{d}", this._gzDay(l.until)) : l.sessions ? t.gzWeek.replace("{x}", this._gzCount(l.count)).replace("{m}", l.sessions) : "";
  }
  // in the mixer: only when the number is reached or during a break
  _gzLine() {
    const l = this._s.data.limit;
    return l && l.state !== "free" ? `<button class="link rdline" id="gzline" data-a="moreItem" data-v="limit">${esc(this._gzText())}</button>` : "";
  }
  async _gzSave(change) {
    const s = this._s, l = s.data.limit;
    try { s.data.limit = (await this._ws("limit_save", { sessions: l.sessions, until: l.until || null, ...change })).limit; } catch (err) { this._failed(err); }
    this._render();
  }
  _limitChange(el) {
    if (el.dataset.f === "until") this._gzSave({ until: el.value && el.value >= el.min ? el.value : null });
    else { const n = Math.round(Number(el.value)); this._gzSave({ sessions: n > 0 ? Math.min(Number(el.max), n) : null }); }
  }
  _renderLimit() {
    const t = this._t, l = this._s.data.limit || {}, d = new Date(), today = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const week = l.state === "break" && l.sessions ? t.gzWeek.replace("{x}", this._gzCount(l.count)).replace("{m}", l.sessions) : "";
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreLimit)}</h1><p class="sub">${esc(t.gzIntro)}</p></div>
      <div class="card"><p id="gznow" role="status"><b>${esc(this._gzText() || t.gzOff)}</b>${week ? `<br>${esc(week)}` : ""}</p>
        <label class="setrow"><span>${esc(t.gzSessions)}<small>${esc(t.gzSessionsHint)}</small></span><input type="number" inputmode="numeric" id="gzn" data-a="gzField" data-f="sessions" min="1" max="50" step="1" value="${l.sessions ?? ""}" style="width:84px"></label>
        <label class="setrow gzday"><span>${esc(t.gzUntil)}<small>${esc(t.gzUntilHint)}</small></span><input type="date" id="gzd" data-a="gzField" data-f="until" min="${today}" value="${esc(l.until || "")}"></label>
        ${l.sessions || l.until ? `<button class="btn sec" data-a="gzStop">${esc(t.gzStop)}</button>` : ""}</div>
      <p class="muted">${esc(t.gzHint)}</p>`;
  }
};
