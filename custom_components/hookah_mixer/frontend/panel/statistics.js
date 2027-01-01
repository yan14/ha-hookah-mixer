// The page "Statistics" and the history of a tobacco.
import { esc } from "./common.js";

export const StatisticsPart = (Base) => class extends Base {
  async _loadStats() {
    const s = this._s;
    try { s.stats = await this._ws("stats", { range: s.statsRange }); } catch { s.stats = null; }
    this._render();
  }

  // your taste: bars for the notes of well rated and badly rated mixes
  _tasteCard() {
    const t = this._t, p = this._s.data.taste;
    if (!p || !p.rated) return "";
    const bars = (list, cls) => list.map((x) => `<div class="tbar"><span class="tn">${this._chip(x.note)}</span>
      <span class="tt"><span class="tf ${cls}" style="width:${Math.max(6, Math.round(Math.abs(x.score) * 100))}%"></span></span><span class="tm muted">${x.mixes}×</span></div>`).join("");
    const body = p.liked.length || p.disliked.length
      ? `${p.liked.length ? `<h3 style="margin:8px 0 2px">${esc(t.tasteLiked)}</h3>${bars(p.liked, "up")}` : ""}${p.disliked.length ? `<h3 style="margin:10px 0 2px">${esc(t.tasteDisliked)}</h3>${bars(p.disliked, "down")}` : ""}`
      : `<p class="muted">${esc(t.tasteFew)}</p>`;
    return `<div class="card"><h2>${esc(t.tasteTitle)} <small>· ${esc(p.rated === 1 ? t.rated1 : `${p.rated} ${t.tasteRated}`)}</small></h2>${body}<p class="muted" style="margin:8px 0 0">${esc(t.tasteHint)}</p></div>`;
  }

  // ---- what the sliders taught the mixer ----
  _habitName(h) { const t = this._t; return t[h.less ? "hbLess" : "hbMore"].replace("{x}", this._wishName(h.group)); }
  _habitsCard() {
    const t = this._t, h = this._s.data.habits;
    if (!h) return "";
    const list = h.learned.map((x) => `<div class="statrow"><span class="n">${esc(this._habitName(x))}</span><span class="muted">${esc(t.hbFrom.replace("{n}", x.mixes))}</span></div>`).join("");
    return `<div class="card" id="habits"><h2>${esc(t.hbTitle)}</h2>${list || `<p class="muted">${esc(t.hbNone)}</p>`}<p class="muted">${esc(t.hbHint)}</p>
      <label class="setrow"><span>${esc(t.hbOn)}</span><input type="checkbox" id="habiton" ${h.on ? "checked" : ""}></label>
      ${h.learned.length ? `<button class="btn sec" data-a="habitForget"><ha-icon icon="mdi:eraser"></ha-icon>${esc(t.hbForget)}</button>` : ""}</div>`;
  }
  async _habitSet(change) {
    try { this._s.data.habits = (await this._ws("habits_set", change)).habits; } catch (err) { this._failed(err); return; }
    if (this._s.selected.length) await this._refresh(); else this._render();
  }
  // in the mixer, as long as the shares are the ones it started with
  _habitNotes() {
    const s = this._s, t = this._t, used = s.mix?.habits || [];
    if (!used.length || (s.shares && s.shares.some((v, i) => Math.abs(v - s.mix.shares[i]) > 0.05))) return "";
    const say = (used, text) => (used.length ? text.replace("{x}", [true, false].map((less) => used.filter((h) => h.less === less)).filter((l) => l.length).map((l) => t[l[0].less ? "hbLess" : "hbMore"].replace("{x}", l.map((h) => this._wishName(h.group)).join(` ${t.hbAnd} `))).join(", ")) : "");
    return `<div class="glad"><ha-icon icon="mdi:tune-variant"></ha-icon><span>${esc([say(used.filter((h) => !h.tuned), t.hbSay), say(used.filter((h) => h.tuned), t.tuSay)].filter(Boolean).join(" "))} <button class="link" data-a="moreItem" data-v="stats">${esc(t.hbEdit)}</button></span></div>`;
  }

  async _loadHist(id) {
    const s = this._s;
    let list = [];
    try { list = (await this._ws("events", { tobacco_id: id, limit: 10 })).events; } catch { /* then there is none to show */ }
    if (s.editing ? s.editing.id !== id : s.cardMore !== id) return; // closed in the meantime
    s.hist = { id, list };
    this._render();
  }

  _histHtml(id) {
    const s = this._s, t = this._t;
    if (s.hist?.id !== id) return "";
    const rows = s.hist.list.map((e) => `<div class="hist">${esc(this._date(e.ts))} · ${esc(t["hist_" + e.kind] || e.kind)}</div>`).join("");
    return `<h2 style="margin-top:14px">${esc(t.histTitle)}</h2>${rows || `<p class="muted">${esc(t.histNone)}</p>`}`;
  }

  _renderStats() {
    const s = this._s, t = this._t, st = s.stats;
    const chips = ["30d", "year", "all"].map((r) => `<span class="chip pick ${s.statsRange === r ? "on" : ""}" data-a="statsRange" data-v="${r}">${esc(t["rng" + { "30d": "30d", year: "Year", all: "All" }[r]])}</span>`).join("");
    let body = `<p class="muted">…</p>`, extra = "";
    if (st) {
      const list = (title, rows) => rows.length ? `<h3 style="margin:12px 0 4px">${esc(title)}</h3>${rows.join("")}` : "";
      const line = (name, extra) => `<div class="statrow"><span class="n">${esc(name)}</span><span class="muted">${esc(extra)}</span></div>`;
      const tot = st.totals;
      body = tot.mixes || tot.shelf ? `<p>${esc(t.stTotals.replace("{m}", tot.mixes).replace("{c}", tot.mixed).replace("{s}", tot.shelf).replace("{u}", tot.unused))}</p>` : `<p class="muted">${esc(t.stEmpty)}</p>`;
      const real = this._realHtml(st.real, list, line);
      extra = real ? `<div class="card">${real}</div>` : "";
      if (real) body += `<p class="muted">${esc(t.stAll)}</p>`;
      body += list(t.stMost, st.most_mixed.map((x) => line(x.label, `${x.count}×`)));
      body += list(t.stBest, st.best_rated.map((x) => line(this._mixName(x), `${"★".repeat(x.rating)} · ${x.count}×`)));
      body += list(t.stBrands, st.brands.map((x) => line(x.brand, `${x.count}×`)));
      body += list(t.stUnused, st.unused.map((x) => line(x.label, "")));
      body += list(t.stUsedUp, st.used_up.map((x) => line(x.label, this._date(x.ts))));
      body += list(t.stAdded, st.added.map((x) => line(x.label, this._date(x.ts))));
    }
    return `${this._back()}<div class="card"><h2>${esc(t.statsTitle)}</h2><div class="chips" style="margin:6px 0">${chips}</div>${body}</div>${extra}${this._gsStats()}${this._tasteCard()}${this._tuningCard()}${this._habitsCard()}`;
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
    const head = `<h2>${esc(t.realTitle)}${real.total.grams ? ` <small>· ${esc(both(real.total))}</small>` : ""}</h2>`;
    if (!real.total.grams) return `${head}<p class="muted">${esc(t.realNone)}</p>${foot}`;
    const max = Math.max(...real.months.map((m) => m.grams), 1);
    const month = (m) => new Date(`${m}-15T12:00:00`).toLocaleDateString(this._lang === "de" ? "de-DE" : "en", { month: "short", year: "2-digit" });
    const months = real.months.map((m) => `<div class="mbar"><span>${esc(month(m.month))}</span><span class="tt"><span class="tf pos" style="width:${(m.grams / max) * 100}%"></span></span><span class="muted">${esc(both(m))}</span></div>`);
    return `${head}<p class="muted">${esc(t.realHint)}</p>${list(t.realMonths, months)}${this._nameDone()}${list(t.realTob, real.tobaccos.map((x) => this._nameRow(x, both(x))))}
      ${list(t.realMixes, real.mixes.map((x) => line(x.name, `${x.count}× · ${both(x)}`)))}${real.mixes.length ? `<p class="muted">${esc(t.realMixHint)}</p>` : ""}${foot}`;
  }
};
