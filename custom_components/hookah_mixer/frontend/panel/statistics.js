// The page "Statistics" and the history of a tobacco.
import { esc } from "./common.js";

export const StatisticsPart = (Base) => class extends Base {
  async _loadStats() {
    const s = this._s;
    try { s.stats = await this._ws("stats", { range: s.statsRange }); } catch { s.stats = null; }
    this._render();
  }

  async _loadHist(id) {
    const s = this._s;
    try { s.hist = (await this._ws("events", { tobacco_id: id, limit: 10 })).events; } catch { s.hist = []; }
    if (s.editing && s.editing.id === id) this._render();
  }

  _histHtml() {
    const s = this._s, t = this._t;
    if (!s.editing || !s.editing.id || !Array.isArray(s.hist)) return "";
    const rows = s.hist.map((e) => `<div class="hist">${esc(this._date(e.ts))} · ${esc(t["hist_" + e.kind] || e.kind)}</div>`).join("");
    return `<h2 style="margin-top:14px">${esc(t.histTitle)}</h2>${rows || `<p class="muted">${esc(t.histNone)}</p>`}`;
  }

  _renderStats() {
    const s = this._s, t = this._t, st = s.stats;
    const chips = ["30d", "year", "all"].map((r) => `<span class="chip pick ${s.statsRange === r ? "on" : ""}" data-a="statsRange" data-v="${r}">${esc(t["rng" + { "30d": "30d", year: "Year", all: "All" }[r]])}</span>`).join("");
    let body = `<p class="muted">…</p>`;
    if (st) {
      const list = (title, rows) => rows.length ? `<h3 style="margin:12px 0 4px">${esc(title)}</h3>${rows.join("")}` : "";
      const line = (name, extra) => `<div class="statrow"><span class="n">${esc(name)}</span><span class="muted">${esc(extra)}</span></div>`;
      const tot = st.totals;
      body = tot.mixes || tot.shelf ? `<p>${esc(t.stTotals.replace("{m}", tot.mixes).replace("{c}", tot.mixed).replace("{s}", tot.shelf).replace("{u}", tot.unused))}</p>` : `<p class="muted">${esc(t.stEmpty)}</p>`;
      body += this._realHtml(st.real, list, line);
      body += list(t.stMost, st.most_mixed.map((x) => line(x.label, `${x.count}×`)));
      body += list(t.stBest, st.best_rated.map((x) => line(this._mixName(x), `${"★".repeat(x.rating)} · ${x.count}×`)));
      body += list(t.stBrands, st.brands.map((x) => line(x.brand, `${x.count}×`)));
      body += list(t.stUnused, st.unused.map((x) => line(x.label, "")));
      body += list(t.stUsedUp, st.used_up.map((x) => line(x.label, this._date(x.ts))));
      body += list(t.stAdded, st.added.map((x) => line(x.label, this._date(x.ts))));
    }
    return `${this._back()}<div class="card"><h2>${esc(t.statsTitle)}</h2><div class="chips" style="margin:6px 0">${chips}</div>${body}</div>`;
  }

  // what Larder says was really taken out: per month, per tobacco, per mix
  _realHtml(real, list, line) {
    const t = this._t;
    if (!real) return "";
    const gr = (v) => `${v.toLocaleString(this._lang === "de" ? "de-DE" : "en", { maximumFractionDigits: v < 100 ? 1 : 0 })} ${t.g}`;
    const cost = (x) => (x.cost == null ? "" : `${x.partly ? `${t.costFrom} ` : ""}${this._money(x.cost)}`);
    const both = (x) => [gr(x.grams), cost(x)].filter(Boolean).join(" · ");
    const notes = [real.thrown_g ? t.realThrown.replace("{g}", real.thrown_g) : "", real.without_grams ? t.realNoG.replace("{n}", real.without_grams) : "", [real.total, ...real.months, ...real.tobaccos, ...real.mixes].some((x) => x.partly) ? t.realPartly : "", real.assumed ? t.realGuess.replace("{n}", this._num(this._s.data.larder.pack_g, 0)) : ""].filter(Boolean).join(" ");
    const foot = notes ? `<p class="muted">${esc(notes)}</p>` : "";
    const head = `<h3 style="margin:12px 0 4px">${esc(t.realTitle)}${real.total.grams ? ` <span class="muted">${esc(both(real.total))}</span>` : ""}</h3>`;
    if (!real.total.grams) return `${head}<p class="muted">${esc(t.realNone)}</p>${foot}`;
    const max = Math.max(...real.months.map((m) => m.grams), 1);
    const month = (m) => new Date(`${m}-15T12:00:00`).toLocaleDateString(this._lang === "de" ? "de-DE" : "en", { month: "short", year: "2-digit" });
    const months = real.months.map((m) => `<div class="mbar"><span>${esc(month(m.month))}</span><span class="tt"><span class="tf pos" style="width:${(m.grams / max) * 100}%"></span></span><span class="muted">${esc(both(m))}</span></div>`);
    const name = (x) => (x.id && this._by[x.id] ? this._label(x.id) : x.label || x.id);
    return `${head}<p class="muted">${esc(t.realHint)}</p>${list(t.realMonths, months)}${list(t.realTob, real.tobaccos.map((x) => line(name(x), both(x))))}
      ${list(t.realMixes, real.mixes.map((x) => line(x.name, `${x.count}× · ${both(x)}`)))}${real.mixes.length ? `<p class="muted">${esc(t.realMixHint)}</p>` : ""}${foot}`;
  }
};
