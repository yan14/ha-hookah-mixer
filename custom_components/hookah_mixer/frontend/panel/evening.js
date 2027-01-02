// Plan an evening: several bowls one after the other.
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";

const HOURS = 18; // so long a plan stays, also over midnight
const COURSES = ["up", "down", "any"];

export const EveningPart = (Base) => class extends Base {
  // the plan stays on this device, like the wishes of today
  _evening() {
    const s = this._s;
    if (s.ev) return s.ev;
    const g = Number(s.data.bowl_g) || 20;
    s.ev = { n: 3, g, course: "up", ts: 0, bowls: [], asked: 0 };
    try {
      const x = JSON.parse(localStorage.getItem("hookah_mixer_evening") || "{}");
      if (Number.isInteger(x.n) && x.n >= 2 && x.n <= 8) s.ev.n = x.n;
      if (x.g >= 1 && x.g <= 500 && x.own) Object.assign(s.ev, { g: x.g, own: true });
      if (COURSES.includes(x.course)) s.ev.course = x.course;
      const good = (b) => Array.isArray(b?.ids) && b.ids.length >= 2 && b.ids.every((id) => this._by[id]) && Array.isArray(b.shares) && b.shares.length === b.ids.length && b.shares.every(Number.isFinite) && Number.isFinite(b.score) && Number.isFinite(b.level);
      if (Date.now() - x.ts < HOURS * 3600e3 && Array.isArray(x.bowls) && x.bowls.length && x.bowls.length <= 8 && x.bowls.every(good) && x.pg >= 1) Object.assign(s.ev, { ts: x.ts, bowls: x.bowls, asked: Number(x.asked) || x.bowls.length, pg: x.pg });
    } catch { /* starts empty */ }
    return s.ev;
  }
  _eveningKeep() { try { localStorage.setItem("hookah_mixer_evening", JSON.stringify(this._s.ev)); } catch { /* storage is optional */ } }

  // deducted in Larder since the plan was made: its grams are gone from the stock already
  _evDone(b) { const x = this._booking(this._mixKey(b.ids)); return !!x && new Date(x.ts).getTime() >= this._s.ev.ts; }
  _evGrams(b) { return b.shares.map((x) => (x * this._s.ev.pg) / 100); }

  async _evPlan(at = null) {
    const s = this._s, t = this._t, ev = this._evening();
    if (s.evBusy) return;
    s.evBusy = true; s.evMsg = ""; this._render();
    try {
      const r = await this._ws("evening", {
        bowls: ev.n, total_g: at === null ? ev.g : ev.pg, course: at === null ? ev.course : ev.made || ev.course, size: s.size, ...(s.useUp ? { use_up: true } : {}), ...this._wishes(),
        ...(at === null ? {} : { at, plan: ev.bowls.map((b, i) => ({ ids: b.ids, shares: b.shares, deducted: this._evDone(b) || !!this._evJars()[i] })) }),
      });
      if (at !== null) {
        if (r.bowls.length) ev.bowls[at] = r.bowls[0]; else s.evMsg = t.evNoOther;
      } else {
        Object.assign(ev, { ts: Date.now(), bowls: r.bowls, asked: ev.n, pg: ev.g, made: ev.course });
        if (!r.bowls.length) s.evMsg = t.evNone;
      }
      this._eveningKeep();
    } catch { s.evMsg = t.errorLoad; }
    s.evBusy = false;
    this._render();
    if (at === null && ev.bowls.length) this.shadowRoot.getElementById("evplan")?.scrollIntoView({ block: "start" });
  }

  _evOpen(b) {
    const s = this._s;
    Object.assign(s, { locks: null, vd: null, varKey: "", selected: [...b.ids], shares: [...b.shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, base: null });
    this._setTotal(s.ev.pg);
    this._refresh();
    window.scrollTo(0, 0);
  }

  // the travel bag counts saved mixes, so the mix is kept; one that is saved already stays as it is
  async _evBag(list) {
    const s = this._s, t = this._t, ev = s.ev;
    if (s.evBusy) return;
    s.evBusy = true; s.evMsg = "";
    try {
      const bag = s.bag || s.data.bag, bowls = { ...bag.bowls }, empty = !Object.values(bowls).some((n) => n > 0);
      for (const b of list) {
        const key = this._mixKey(b.ids), m = s.data.mixes.find((x) => x.key === key);
        if (!m || m.suggested) await this._ws("mix_save", { ids: b.ids, shares: b.shares, total_g: ev.pg });
        bowls[key] = Math.min(99, (bowls[key] || 0) + 1);
      }
      const bowlG = empty ? ev.pg : bag.bowl_g;
      const r = await this._ws("bag", { bowls, ...(bowlG ? { bowl_g: bowlG } : {}) });
      s.bag = null; s.data.bag = r.bag; s.bagRes = null;
      for (const b of list) b.bag = true;
      this._eveningKeep();
      await this._fetchMixes();
      const counts = bowlG || s.data.bowl_g || 20;
      s.evMsg = Math.abs(counts - ev.pg) > 0.05 ? t.evBagG.replace("{g}", this._num(counts)) : "";
    } catch (err) { this._failed(err); }
    s.evBusy = false;
    this._render();
  }

  _eveningAction(a, el) {
    const s = this._s, ev = this._evening(), b = ev.bowls[Number(el.dataset.i)];
    if (a === "evPlan") this._evPlan();
    else if (a === "evCourse") { ev.course = el.dataset.v; this._eveningKeep(); this._render(); }
    else if (a === "evOther" && b) this._evPlan(Number(el.dataset.i));
    else if (a === "evOpen" && b) this._evOpen(b);
    else if (a === "evBag" && b && !b.bag) this._evBag([b]);
    else if (a === "evBagAll") this._evBag(ev.bowls.filter((x) => !x.bag));
    else if (a === "evClear") { Object.assign(ev, { bowls: [], ts: 0 }); s.evMsg = ""; this._eveningKeep(); this._render(); }
  }
  _eveningChange(el) {
    const ev = this._evening(), v = Number(el.value);
    if (el.id === "evn") ev.n = Math.max(2, Math.min(8, Math.round(v) || 3));
    else if (v >= 1 && v <= 500) { ev.g = Math.round(v * 10) / 10; ev.own = true; }
    this._eveningKeep();
    this._render();
  }

  _evLevel(v) { return this._t[v < 0.67 ? "str_light" : v > 1.33 ? "str_strong" : "str_medium"]; }

  _evJars() { return this._btForEvening(this._s.ev.bowls, this._s.ev.pg); } // what is mixed already, per bowl

  _evBowl(b, i) {
    const s = this._s, t = this._t, ev = s.ev, colors = this._colors(b.ids), grams = this._evGrams(b), done = this._evDone(b), jar = this._evJars()[i];
    const known = b.ids.some((id) => this._by[id].strength), at = `data-i="${i}"`, name = t.evBowl.replace("{n}", i + 1);
    return `<li class="card evb"><div class="evtop"><span class="mini" aria-hidden="true">${bowlSvg(colors, b.shares, null, 60)}</span>
        <div class="evh"><h2>${esc(name)}</h2><span class="muted">${esc(known ? this._evLevel(b.level) : t.evNoLevel)}${done ? ` · ${esc(t.evDone)}` : ""}</span></div>
        <span class="score ${this._scoreCls(b.score)}">${esc(this._num(b.score))}</span></div>
      ${b.ids.map((id, k) => `<div class="cl"><i style="background:${colors[k]}"></i><span>${esc(this._label(id))}</span><b>${esc(this._num(grams[k]))} ${esc(t.g)}</b></div>`).join("")}
      ${jar ? `<button class="link evjar" data-a="rdPage">${esc(jar.name ? t.btIn.replace("{b}", jar.name) : t.btHere)}</button>` : ""}${this._wishNotes(b.ids)}
      <div class="tools evacts"><button data-a="evOpen" ${at} aria-label="${esc(`${name}: ${t.evOpen}`)}"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.tabMix)}</button>
        ${done ? "" : `<button data-a="evOther" ${at} ${s.evBusy ? "disabled" : ""} aria-label="${esc(`${name}: ${t.evOther}`)}"><ha-icon icon="mdi:refresh"></ha-icon>${esc(t.evOther)}</button>`}
        ${b.bag ? `<span class="kept"><ha-icon icon="mdi:check"></ha-icon>${esc(t.evBagged)}</span>` : ev.bowls.length > 1 || !done ? `<button data-a="evBag" ${at} ${s.evBusy ? "disabled" : ""} aria-label="${esc(`${name}: ${t.evBag}`)}"><ha-icon icon="mdi:bag-suitcase-outline"></ha-icon>${esc(t.moreBag)}</button>` : ""}<button data-a="bxEv" ${at} aria-label="${esc(`${name}: ${t.bxMixBtn}`)}"><ha-icon icon="mdi:archive-arrow-down-outline"></ha-icon>${esc(t.bxMixBtn)}</button></div></li>`;
  }

  // what the whole evening takes from the shelf
  _evNeeds() {
    const s = this._s, t = this._t, sum = new Map(), jars = this._evJars();
    for (const b of s.ev.bowls.filter((x, i) => !this._evDone(x) && !jars[i])) this._evGrams(b).forEach((g, k) => sum.set(b.ids[k], (sum.get(b.ids[k]) || 0) + g));
    if (!sum.size) return "";
    const rows = [...sum].sort((a, b) => b[1] - a[1]).map(([id, g]) => {
      const mark = this._vtMark(this._by[id]), have = this._by[id].stock_g, miss = have == null ? 0 : g - have;
      return `<div class="item">${this._tin(this._color(id), "sm")}<div class="main"><div class="t">${esc(this._label(id))}</div>
        ${mark || `<div class="${miss > 0.1 ? "warn" : "b"}">${esc(miss > 0.1 ? t.bagShort.replace("{g}", this._num(miss)) : have == null ? t.bagUnknown : t.evHave.replace("{g}", this._num(have)))}</div>`}</div><b style="white-space:nowrap">${esc(this._num(g))} ${esc(t.g)}</b></div>`;
    }).join("");
    return `<div class="card"><h2>${esc(t.evNeeds)}</h2>${rows}${this._suNeeds(s.ev.bowls.filter((b) => !this._evDone(b)).length)}${s.slMsg ? `<p id="slmsg" role="status"><b>${esc(s.slMsg)}</b></p>` : ""}</div>`;
  }

  _renderEvening() {
    const s = this._s, t = this._t, ev = this._evening(), many = ev.bowls.length;
    const shelf = s.data.tobaccos.some((x) => this._usable(x)), course = (v) => `<button class="chip pick ${ev.course === v ? "on" : ""}" data-a="evCourse" data-v="${v}" aria-pressed="${ev.course === v}">${esc(t[`ev_${v}`])}</button>`;
    const used = [...new Set(ev.bowls.flatMap((b) => b.ids))], blank = used.filter((id) => !this._by[id].strength).map((id) => this._label(id));
    const plan = many ? `<div id="evplan" class="evplan"><div class="row sp"><h2>${esc(t.evPlan)}</h2><button class="btn sec" data-a="evClear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.evClear)}</button></div>
        ${many < ev.asked ? `<div class="warn" role="status">${esc(t.evFewer.replace("{n}", many).replace("{m}", ev.asked))}</div>` : ""}
        ${blank.length ? `<p class="muted">${esc(blank.length === used.length ? t.evAllBlank : t.evBlank.replace("{x}", blank.join(", ")))}</p>` : ""}
        <ol class="evlist">${ev.bowls.map((b, i) => this._evBowl(b, i)).join("")}</ol>
        ${ev.bowls.some((b) => !b.bag) ? `<div class="row" style="margin-bottom:14px"><button class="btn sec" data-a="evBagAll" ${s.evBusy ? "disabled" : ""}><ha-icon icon="mdi:bag-suitcase-outline"></ha-icon>${esc(t.evBagAll)}</button></div>` : `<div class="row" style="margin-bottom:14px"><button class="btn sec" data-a="moreItem" data-v="bag"><ha-icon icon="mdi:bag-suitcase-outline"></ha-icon>${esc(t.evToBag)}</button></div>`}
        ${this._evNeeds()}</div>` : "";
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreEvening)}</h1><p class="sub">${esc(t.evIntro)}</p></div>
      <div class="card"><label class="setrow"><span>${esc(t.evCount)}</span><input type="number" id="evn" min="2" max="8" step="1" inputmode="numeric" value="${esc(ev.n)}"></label>
        <label class="setrow"><span>${esc(t.bagBowlG)}</span><input type="number" id="evg" min="1" max="500" step="0.5" value="${esc(ev.g)}"></label>
        <label class="setrow"><span>${esc(t.matchSize)}</span><select id="size">${this._sizes()}</select></label>
        <h3>${esc(t.evCourse)}</h3><div class="row">${["up", "down", "any"].map(course).join("")}</div>
        <h3>${esc(t.evWishes)}</h3>${this._wishBox()}${this._moodHeard(s.today.mood)}
        <label class="muted" style="display:block;margin-top:10px" title="${esc(t.useUpHint)}"><input type="checkbox" id="useup" ${s.useUp ? "checked" : ""}> ${esc(t.useUp)}</label>
        <div class="row" style="margin-top:16px"><button class="btn" data-a="evPlan" ${shelf && !s.evBusy ? "" : "disabled"}><ha-icon icon="mdi:weather-night"></ha-icon>${esc(many ? t.evAgain : t.evGo)}</button></div>
        ${shelf ? "" : `<p class="muted">${esc(t.emptyShelf)}</p>`}${s.evMsg ? `<div class="warn" role="status" id="evmsg">${esc(s.evMsg)}</div>` : ""}</div>${plan}`;
  }
};
