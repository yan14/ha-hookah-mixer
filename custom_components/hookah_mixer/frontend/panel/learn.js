// What the diary teaches: which set-up worked, two sessions side by side, and how a mix really tasted.
import { esc } from "./common.js";

const HOW = ["yes", "much", "little"];

export const LearnPart = (Base) => class extends Base {
  // ---- how it really tasted: a part of the diary form ----
  _lnNotes(m) { return [...new Set(m.ids.flatMap((id) => this._by[id]?.notes || []))]; }
  _tasteForm(m, d) {
    const s = this._s, t = this._t, notes = this._lnNotes(m), k = `data-k="${esc(m.key)}"`, open = !!s.lnTaste?.[m.key], got = Object.entries(d.taste || {});
    if (!notes.length) return "";
    const short = got.map(([n, how]) => `${this._noteName(n)}: ${t[`ln_${how}`]}`).join(", ");
    return `<button class="fold" data-a="lnTaste" ${k} aria-expanded="${open}"><span><b>${esc(t.lnTasteTitle)}</b>${open || !short ? "" : `<small>${esc(short)}</small>`}</span><ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${open ? `<div class="lntaste">${notes.map((n) => `<div class="row"><b>${esc(this._noteName(n))}</b><span class="chips">${HOW.map((how) => { const on = d.taste?.[n] === how; return `<button class="chip pick ${on ? "on" : ""}" data-a="lnNote" ${k} data-n="${esc(n)}" data-v="${how}" aria-pressed="${on}">${esc(t[`ln_${how}`])}</button>`; }).join("")}</span></div>`).join("")}</div>` : ""}`;
  }
  _starsForm(m, d) {
    const t = this._t;
    return `<div class="row"><span class="muted">${esc(t.lnStars)}</span><span class="stars" role="group" aria-label="${esc(t.lnStars)}">${[1, 2, 3, 4, 5].map((n) =>
      `<button class="star ${n <= (d.stars || 0) ? "on" : ""}" data-a="lnStar" data-k="${esc(m.key)}" data-n="${n}" aria-label="${n}" aria-pressed="${n === d.stars}"><ha-icon icon="${n <= (d.stars || 0) ? "mdi:star" : "mdi:star-outline"}"></ha-icon></button>`).join("")}</span></div>`;
  }
  _sessionStars(n) { return n ? "★".repeat(n) : ""; }

  // ---- the box: of a mix (key) or of a tobacco (id) ----
  async _lnLoad(of) {
    const s = this._s;
    if (s.learn && s.learn.id === (of.key || of.tobacco_id)) { s.learn = null; this._render(); return; }
    const learn = s.learn = { id: of.key || of.tobacco_id, of, data: null, a: "", b: "" };
    this._render();
    await this._lnFetch(learn);
  }
  async _lnFetch(learn) {
    const s = this._s;
    try { const data = await this._ws("learn", learn.of); if (s.learn !== learn) return; learn.data = data; } catch (err) { s.learn = null; this._failed(err); return; }
    this._render();
  }

  _lnSetup(g) {
    const t = this._t, su = g.setup;
    return [su.device ? t[`dev_${su.device}`] : "", su.head_desc || (su.head ? t[`head_${su.head}`] : ""), g.coals, g.layout].filter(Boolean).join(", ");
  }
  _lnFacts(g) {
    const t = this._t;
    return [g.stars ? `${t.lnMean} ${this._num(g.stars, 1)} ★` : t.lnNoStars, t[g.sessions === 1 ? "caOne" : "caMany"].replace("{n}", g.sessions), g.start_min ? `${t.dStart} ${g.start_min} min` : "", g.smoke_min ? `${t.dSmoke} ${g.smoke_min} min` : "", g.deg ? `${g.deg} ${t.dDeg}` : "", g.guests.stars ? t.gsMean.replace("{x}", this._num(g.guests.stars, 1)).replace("{n}", g.guests.answers) : ""].filter(Boolean).join(", ");
  }
  _learnHtml(of) {
    const s = this._s, t = this._t, id = of.key || of.tobacco_id, on = s.learn?.id === id, d = on && s.learn.data, m = of.key && (s.data.mixes || []).find((x) => x.key === of.key);
    if (m && !m.diary?.length) return "";
    const fold = `<button class="fold" data-a="lnOpen" ${of.key ? `data-k="${esc(id)}"` : `data-id="${esc(id)}"`} aria-expanded="${on}"><span><b>${esc(t.lnTitle)}</b></span><ha-icon icon="${on ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>`;
    if (!on) return fold;
    if (!d) return `${fold}<p class="muted">…</p>`;
    const say = !d.setups.length ? t.lnNone : d.verdict === "few" ? t.lnFew.replace("{n}", d.rated) : d.verdict === "one" ? t.lnOne : d.verdict === "even" ? t.lnEven : t.lnClear.replace("{x}", this._lnSetup(d.setups[0]));
    const rows = d.setups.map((g, i) => `<div class="statrow wrapit"><span class="n"><b>${esc(this._lnSetup(g))}</b><br><span class="muted">${esc(this._lnFacts(g))}</span></span><button class="btn sec" data-a="lnAgain" data-i="${i}"><ha-icon icon="mdi:replay"></ha-icon>${esc(t.lnAgain)}</button></div>`).join("");
    return `${fold}<div class="why lnbox" id="learn"><p style="margin:4px 0">${esc(say)}</p>${rows}${m ? this._lnTasted(m, d) + this._lnCompare(m) : ""}</div>`;
  }

  _pct(v) { return this._num(v, v % 1 ? 1 : 0); }
  // expected next to tasted, and other shares only as something to look at
  _lnShareOf(m, d, note) { return m.ids.reduce((n, id, i) => n + (this._by[id]?.notes.includes(note) ? d.now[i] : 0), 0); }
  _lnCounts(c) { return HOW.filter((how) => c[how]).map((how) => `${this._t[`ln_${how}`]}${c[how] > 1 ? ` (${c[how]}×)` : ""}`).join(", "); }
  _lnTasted(m, d) {
    const t = this._t, known = Object.keys(d.taste).filter((n) => this._noteName(n));
    if (!known.length || !d.now) return `<h3>${esc(t.lnTasteTitle)}</h3><p class="muted">${esc(t.lnTasteNone)}</p>`;
    const rows = this._lnNotes(m).sort((a, b) => this._lnShareOf(m, d, b) - this._lnShareOf(m, d, a)).map((n) => `<tr><th scope="row">${esc(this._noteName(n))}</th><td>${esc(this._pct(this._lnShareOf(m, d, n)))} %</td><td>${esc(d.taste[n] ? this._lnCounts(d.taste[n]) : "–")}</td></tr>`).join("");
    const other = d.shares ? `<p style="margin:10px 0 4px">${esc(t.lnShares)}</p>${m.ids.map((id, i) => `<div class="cl"><i style="background:${this._colors(m.ids)[i]}"></i><span>${esc(this._label(id))}</span><b>${esc(this._pct(d.now[i]))} → ${esc(this._pct(d.shares[i]))} %</b></div>`).join("")}
      <button class="btn sec" data-a="lnShares" data-k="${esc(m.key)}"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.lnTry)}</button>` : "";
    return `<h3>${esc(t.lnTasteTitle)}</h3>${this._tuLine()}<table class="lntab"><thead><tr><th></th><th scope="col">${esc(t.lnExpected)}</th><th scope="col">${esc(t.lnTasted)}</th></tr></thead><tbody>${rows}</tbody></table>${other}
      <button class="btn sec" data-a="lnCopy" data-k="${esc(m.key)}"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.lnCopy)}</button><p class="muted">${esc(this._s.lnMsg || t.lnCopyHint)}</p>`;
  }

  // two sessions of the mix: only what was different
  _lnCompare(m) {
    const s = this._s, t = this._t, list = [...m.diary].reverse(), L = s.learn, told = [...list.filter((e) => e.stars), ...list.filter((e) => !e.stars)];
    if (list.length < 2) return "";
    const a = list.find((e) => e.ts === L.a) || told[0], b = list.find((e) => e.ts === L.b && e !== a) || told.find((e) => e !== a);
    const pick = (f, cur, label) => `<select data-a="lnPick" data-f="${f}" id="ln${f}" aria-label="${esc(label)}">${list.map((e) => `<option value="${esc(e.ts)}" ${e === cur ? "selected" : ""}>${esc(`${this._date(e.ts)} ${this._sessionStars(e.stars)}`.trim())}</option>`).join("")}</select>`;
    const taste = (e) => Object.entries(e.taste || {}).map(([n, how]) => `${this._noteName(n) || n}: ${t[`ln_${how}`]}`).join(", ");
    const parts = [[t.lnStars, (e) => this._sessionStars(e.stars)], [t.dDevice, (e) => (e.setup.device ? t[`dev_${e.setup.device}`] : "")], [t.dHead, (e) => [e.setup.head ? t[`head_${e.setup.head}`] : "", e.setup.head_desc].filter(Boolean).join(", ")], [t.dStart, (e) => this._phaseText(e.start)], [t.dSmoke, (e) => this._phaseText(e.smoke)], [t.lnTasted, taste], [t.dResult, (e) => e.result]];
    const rows = parts.map(([name, of]) => [name, of(a), of(b)]).filter(([, x, y]) => x !== y);
    const best = a.stars && b.stars && a.stars !== b.stars ? t.lnBetter.replace("{d}", this._date((a.stars > b.stars ? a : b).ts)) : "";
    return `<h3>${esc(t.lnCompare)}</h3><div class="row lnpick">${pick("a", a, t.lnFirst)}${pick("b", b, t.lnSecond)}</div>${best ? `<p style="margin:4px 0">${esc(best)}</p>` : ""}
      ${rows.length ? `<table class="lntab" id="lncmp"><thead><tr><th></th><th scope="col">${esc(this._date(a.ts))}</th><th scope="col">${esc(this._date(b.ts))}</th></tr></thead><tbody>${rows.map(([n, x, y]) => `<tr><th scope="row">${esc(n)}</th><td>${esc(x || "–")}</td><td>${esc(y || "–")}</td></tr>`).join("")}</tbody></table>` : `<p class="muted">${esc(t.lnSame)}</p>`}`;
  }

  // only what the tuning needs: no name of the mix, no notes, no stock
  _lnText(m, d) {
    const t = this._t, notes = this._lnNotes(m);
    return [t.lnTextHead, ...m.ids.map((id, i) => `- ${this._label(id)}: ${this._pct(d.now[i])} %`), `${t.lnExpected}: ${notes.map((n) => this._noteName(n)).join(", ")}`,
      `${t.lnTasted}: ${notes.filter((n) => d.taste[n]).map((n) => `${this._noteName(n)}: ${this._lnCounts(d.taste[n])}`).join("; ")}`].join("\n");
  }

  // ---- "Again like that": the timer and later the diary with the set-up of that session; nothing starts by itself ----
  async _lnAgain(i) {
    const s = this._s, L = s.learn, g = L.data.setups[i], e = (s.data.mixes || []).flatMap((m) => m.diary || []).find((x) => x.ts === g.ts);
    if (!e) return;
    const key = L.of.key || "", ready = key && this._readyOf(key);
    await this._timerOpen(ready ? `box:${ready.id}` : key ? `key:${key}` : "");
    if (!s.tm || s.tab !== "timer" || this._session()) return; // one session at a time
    this._tmPick(this._lnPlan(e));
    s.tmAgain = { ...e.setup };
    this._render();
  }
  _lnPlan(e) {
    const s = this._s, copy = (x) => JSON.parse(JSON.stringify(x)), head = (s.data.heads || []).find((h) => h.name && h.name === e.setup.head_desc), own = head && s.tm.plans.find((p) => p.head_id === head.id);
    if (e.setup.device === "ehmd") {
      const first = e.start.steps.filter((x) => x.minutes), then = e.smoke.steps.filter((x) => x.minutes), all = [...first, ...then], base = copy(s.tm.plans.find((p) => p.id === "ehmd") || s.tm.plans.find((p) => p.kind === "ehmd"));
      // without degrees it was the programme of the device
      if (all.length < 2 || !all.every((x) => x.deg)) return copy(s.tm.plans.find((p) => p.kind === "ehmd" && !p.start_temp) || base);
      const steps = all.slice(0, -1).slice(0, 12).map((x, i) => ({ minutes: Math.max(1, x.minutes), say: i === first.length - 1 ? "done" : "lower", temp: all[i + 1].deg, wait: false, text: "" }));
      return { ...base, start_temp: all[0].deg, steps, loop: null };
    }
    const plan = copy(own && own.kind === "coal" ? own : s.tm.plans.find((p) => p.kind === "coal" && p.id === s.tm.last_plan) || s.tm.plans.find((p) => p.kind === "coal")), hot = plan.steps.find((x) => x.say === "heated");
    if (hot && e.start.minutes) hot.minutes = Math.min(240, Math.max(1, e.start.minutes));
    return { ...plan, coals: e.smoke.coals || e.start.coals || plan.coals, layout: e.smoke.layout || e.start.layout || plan.layout };
  }

  // a tobacco that wants little heat, by your own word
  _tmCool(ids) {
    const cool = (ids || []).filter((id) => this._by[id] && this._opinion(id).heat === "little");
    return cool.length ? `<div class="why" id="tmcool">${esc(this._t.lnCool.replace("{x}", cool.map((id) => this._label(id)).join(", ")))}</div>` : "";
  }

  _learnAction(a, el) {
    const s = this._s, k = el.dataset.k, m = k && (s.data.mixes || []).find((x) => x.key === k);
    if (a === "lnOpen") { s.lnMsg = ""; this._lnLoad(k ? { key: k } : { tobacco_id: el.dataset.id }); return; }
    if (a === "lnAgain") { this._lnAgain(Number(el.dataset.i)); return; }
    if (a === "lnTaste") (s.lnTaste ||= {})[k] = !s.lnTaste[k];
    else if (a === "lnStar") { const d = (s.dd[k] ||= this._diaryDraft()), n = Number(el.dataset.n); d.stars = d.stars === n ? 0 : n; }
    else if (a === "lnNote") { const d = (s.dd[k] ||= this._diaryDraft()), n = el.dataset.n, how = el.dataset.v; d.taste = { ...d.taste }; if (d.taste[n] === how) delete d.taste[n]; else d.taste[n] = how; }
    else if (a === "lnShares" && m && s.learn?.data?.shares) { const shares = s.learn.data.shares; if (m.ids.every((id) => this._by[id])) { this._openMix(k); s.shares = [...shares]; this._refresh(); } return; }
    else if (a === "lnCopy" && m) { this._copy(this._lnText(m, s.learn.data)).then(() => { s.lnMsg = s.shMsg; s.shMsg = ""; this._render(); }); return; }
    this._render();
  }
};
