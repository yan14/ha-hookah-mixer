// Tips for a mix: heat, heating up and filling, as a starting point. The numbers are in tips-table.js.
import { esc } from "./common.js";
import { TIP_DEVICES, goodSessions, planWith, tipOf } from "./tips-table.js";

export const TipsPart = (Base) => class extends Base {
  _tipSet() { return this._s.data.tips || { device: "", offset: 0 }; }
  _tip(ids, shares, key) {
    const { device, offset } = this._tipSet(), all = shares?.length === ids.length ? shares : ids.map(() => 100 / ids.length), total = all.reduce((a, b) => a + b, 0) || 1;
    const parts = ids.map((id, i) => ({ base: this._by[id]?.base || "", share: (all[i] / total) * 100, heat: this._opinion(id).heat })), mine = goodSessions((this._s.data.mixes || []).find((m) => m.key === key)?.diary, device);
    return { ...tipOf(parts, device, offset, mine), mine, parts, device };
  }
  _tipDegrees(x) { return x.from === "mine" ? this._t.tiAbout.replace("{n}", x.hold) : `${x.hold - 5}–${x.hold + 5} ${this._t.dDeg}`; }
  // the closed line
  _tipShort(x) {
    const t = this._t;
    if (!x.device) return t.tiChoose;
    if (x.hold) return t.tiHoldShort.replace("{x}", this._tipDegrees(x));
    if (x.start) return t.tiStartShort.replace("{n}", x.start);
    if (x.device === "coal" && x.mine) return t.tiMineCoals.replace("{n}", x.mine.n).replace("{x}", x.mine.coals);
    return x.leaf ? t[`tiHeat_${x.leaf}`] : t.tiNoLeaf;
  }
  _tipPick(where) {
    const t = this._t, { device } = this._tipSet();
    return `<label class="setrow"><span>${esc(t.tiDevice)}</span><select id="tidevice${where}"><option value="">${esc(t.tiNone)}</option>${Object.keys(TIP_DEVICES).map((d) => `<option value="${d}" ${d === device ? "selected" : ""}>${esc(t[`ti_${d}`])}</option>`).join("")}</select></label>`;
  }
  _tipOffset() {
    const t = this._t, { device, offset } = this._tipSet();
    return TIP_DEVICES[device] ? `<label class="setrow"><span>${esc(t.tiOffset)}<small>${esc(t.tiOffsetHint)}</small></span><input type="number" id="tioffset" min="-40" max="40" step="5" value="${offset}"></label>` : "";
  }

  _tipsHtml(ids, shares, key) {
    const s = this._s, t = this._t, x = this._tip(ids, shares, key), open = s.tipOn === key, icon = open ? "mdi:chevron-up" : "mdi:chevron-down";
    const fold = `<button class="fold" data-a="tiOpen" data-k="${esc(key)}" aria-expanded="${open}"><span><b>${esc(t.tiTitle)}</b>${open ? "" : `<small>${esc(this._tipShort(x))}</small>`}</span><ha-icon icon="${icon}"></ha-icon></button>`;
    if (!open) return fold;
    const pct = (v) => this._num(Math.round(v), 0), row = (label, text) => (text ? `<div class="tirow"><dt>${esc(label)}</dt><dd>${esc(text)}</dd></div>` : ""), coal = x.device === "coal", names = (test) => x.parts.map((p, i) => (test(p) ? this._label(ids[i]) : "")).filter(Boolean).join(", ");
    const heat = !x.device ? "" : x.hold ? this._tipDegrees(x) : x.leaf ? t[`${coal ? "tiCoal" : "tiHeat"}_${x.leaf}`] : "";
    const up = x.start && x.start !== x.hold ? t[x.hold && x.start > x.hold ? "tiUpDown" : "tiUp"].replace("{n}", x.start) : coal ? t.tiUpCoal : "";
    const why = [];
    if (x.mine?.deg) why.push(t.tiMine.replace("{n}", x.mine.n).replace("{d}", this._num(Math.round(x.mine.deg), 0)));
    if (x.mine?.coals) why.push(`${t.tiMineCoals.replace("{n}", x.mine.n).replace("{x}", x.mine.coals)}.`);
    if (x.leaf) why.push(t.tiLeaf.replace("{l}", pct(x.light)).replace("{d}", pct(x.dark)));
    if (x.from === "table") {
      why.push(t.tiFrom.replace("{x}", TIP_DEVICES[x.device].source));
      if (x.leaf === "mixed" && x.hold) why.push(t.tiThumb);
      if (Math.abs(x.noted) >= 1) why.push(t.tiNoted.replace("{x}", names((p) => p.heat === "little" || p.heat === "much")));
      if (this._tipSet().offset) why.push(t.tiOwnOffset.replace("{n}", `${this._tipSet().offset > 0 ? "+" : ""}${this._tipSet().offset}`));
    }
    const missing = names((p) => !["virginia", "dark"].includes(p.base));
    return `${fold}<div class="why tibox" id="tips"><p style="margin:4px 0 8px">${esc(t.tiIntro)}</p>${x.device ? "" : `<p class="muted">${esc(t.tiChooseHint)}</p>`}
      <dl>${row(coal ? t.tiCoals : t.tiHold, heat)}${row(t.dStart, up)}${row(t.tiFill, x.leaf ? `${t[x.device.startsWith("xkah") ? "tiFill_pod" : `tiFill_${x.leaf}`]}${x.leaf === "mixed" ? ` ${t.tiMixWell}` : ""}` : "")}${row(t.tiHot, coal ? t.tiHotCoal : t.tiHotDeg)}${row(t.tiWeak, coal ? t.tiWeakCoal : t.tiWeakDeg)}</dl>
      ${missing ? `<div class="warn" id="tileaf">${esc((x.leaf ? t.tiUnknown : t.tiUnknownMost).replace("{x}", missing))}</div>` : ""}${why.length ? `<p class="muted">${esc(why.join(" "))}</p>` : ""}
      ${x.hold || x.start ? `<button class="btn sec" data-a="tiTimer" data-k="${esc(key)}"><ha-icon icon="mdi:timer-play-outline"></ha-icon>${esc(t.tiTimer)}</button>` : ""}
      ${this._tipPick("")}${this._tipOffset()}</div>`;
  }

  // the timer with these degrees, only for today; it starts when you tap there
  async _tipTimer(key) {
    const s = this._s, here = s.tab === "mix", m = (s.data.mixes || []).find((x) => x.key === key), x = here ? this._tip(s.selected, s.shares || s.mix?.shares, key) : m && this._tip(m.ids, m.shares, key), ready = this._readyOf(key);
    if (!x || !(x.hold || x.start)) return;
    await this._timerOpen(here ? "now" : ready ? `box:${ready.id}` : `key:${key}`);
    if (!s.tm || s.tab !== "timer" || this._session()) return; // one session at a time
    const plan = s.tm.plans.find((p) => p.id === "ehmd") || s.tm.plans.find((p) => p.kind === "ehmd" && p.start_temp);
    if (!plan) return;
    this._tmPick(planWith(plan, x));
    s.tmTip = true;
    this._render();
  }
  async _tipSave(change) {
    try { this._s.data.tips = (await this._ws("tips_save", { ...this._tipSet(), ...change })).tips; } catch (err) { this._failed(err); return; }
    this._render();
  }
  _tipsAction(a, el) {
    const s = this._s, k = el.dataset.k;
    if (a === "tiOpen") { s.tipOn = s.tipOn === k ? null : k; this._render(); }
    else if (a === "tiTimer") this._tipTimer(k);
  }
  _tipsChange(el) {
    if (el.id === "tioffset") this._tipSave({ offset: Math.min(40, Math.max(-40, five(Number(el.value) || 0))) });
    else this._tipSave({ device: el.value, offset: 0 });
  }
};
const five = (x) => Math.round(x / 5) * 5;
