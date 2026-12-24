// The diary of a mix.
import { esc } from "./common.js";

export const DiaryPart = (Base) => class extends Base {
  // ---- diary of a mix: setup, heat-up and smoking (coals, or degrees for an e-HMD) ----
  _setPath(obj, path, value) {
    const parts = path.split(".");
    let cur = obj;
    for (let i = 0; i < parts.length - 1; i++) {
      if (cur[parts[i]] == null) cur[parts[i]] = /^\d+$/.test(parts[i + 1]) ? [] : {};
      cur = cur[parts[i]];
    }
    cur[parts[parts.length - 1]] = value;
  }

  // a new draft starts with the setup of the latest entry of any mix
  _diaryDraft() {
    let last = null;
    for (const m of this._s.data.mixes || []) for (const e of m.diary || []) if (!last || e.ts > last.ts) last = e;
    const su = last?.setup || {};
    return { device: su.device || "", head: su.head || "", head_desc: su.head_desc || "", st: {}, sm: {}, result: "", day: this._today() };
  }
  _today() { return new Date().toLocaleDateString("sv-SE"); }

  // an entry back into the form
  _diaryEdit(key, ts) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key), e = m?.diary?.find((x) => x.ts === ts);
    if (!e) return;
    s.dd[key] = { ...e.setup, st: JSON.parse(JSON.stringify(e.start || {})), sm: JSON.parse(JSON.stringify(e.smoke || {})), result: e.result || "", day: new Date(ts).toLocaleDateString("sv-SE"), edit: ts };
    s.dDone = "";
    this._render();
    this.shadowRoot.getElementById("dform")?.scrollIntoView({ block: "start" });
  }

  _phaseText(ph) {
    const t = this._t;
    const steps = (ph.steps || []).map((x) => [x.minutes != null ? `${x.minutes} min` : "", x.deg != null ? `${x.deg} ${t.dDeg}` : ""].filter(Boolean).join(" ")).filter(Boolean);
    return [ph.coals, ph.layout, ph.minutes != null ? `${ph.minutes} min` : "", ...steps].filter(Boolean).join(", ");
  }

  _phaseForm(key, d, ph, ehmd) {
    const t = this._t, v = d[ph] || {};
    const inp = (f, label, type, extra) => `<label class="muted">${esc(label)} <input type="${type}" ${extra || ""} data-a="dfield" data-k="${esc(key)}" data-f="${f}" value="${esc(this._getPath(d, f) ?? "")}"></label>`;
    if (ehmd) {
      const steps = v.steps && v.steps.length ? v.steps : [{}];
      return steps.map((x, i) => `<div class="row" style="margin:2px 0">${inp(`${ph}.steps.${i}.minutes`, t.dMinF, "number", 'min="0" max="600" style="width:70px"')}${inp(`${ph}.steps.${i}.deg`, t.dDeg, "number", 'min="50" max="500" style="width:70px"')}
        ${steps.length > 1 ? `<button class="btn sec" data-a="stepDel" data-k="${esc(key)}" data-p="${ph}" data-i="${i}" title="${esc(t.dStepDel)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}</div>`).join("")
        + `<button class="btn sec" data-a="stepAdd" data-k="${esc(key)}" data-p="${ph}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.dStepAdd)}</button>`;
    }
    return `<div class="row" style="margin:2px 0">${inp(`${ph}.coals`, t.dCoalsF, "text", 'maxlength="60" list="dl-coals" style="width:190px"')}${inp(`${ph}.layout`, t.dLayout, "text", 'maxlength="60" list="dl-layout" style="width:190px"')}${inp(`${ph}.minutes`, t.dMinF, "number", 'min="0" max="600" style="width:70px"')}</div>`;
  }

  _getPath(obj, path) { return path.split(".").reduce((o, k) => (o == null ? o : o[k]), obj); }

  _bookedText(b) {
    const t = this._t;
    if (!b) return "";
    return [`${t.dBooked} ${this._num(b.grams)} ${t.g}`, b.cost != null ? this._money(b.cost) : "", b.undone === "all" ? t.dUndone : b.undone === "part" ? t.dUndonePart : ""].filter(Boolean).join(" · ");
  }
  // the last entry is only a deduction of today: what is entered now goes into it (the backend decides the same way)
  _fillsBooked(m) {
    const e = (m.diary || [])[(m.diary || []).length - 1], su = e?.setup || {};
    return !!e?.booked && !e.result && !su.device && !su.head && !su.head_desc && !this._phaseText(e.start || {}) && !this._phaseText(e.smoke || {}) && this._hoursAgo(e.ts) < 24;
  }

  // what was written down about a session, one line per part
  _diaryLines(e) {
    const t = this._t, su = e.setup || {}, start = this._phaseText(e.start || {}), smoke = this._phaseText(e.smoke || {});
    const setup = [su.device ? t["dev_" + su.device] : "", su.head ? t["head_" + su.head] : "", su.head_desc].filter(Boolean).join(" · ");
    return [setup, start ? `${t.dStart}: ${start}` : "", smoke ? `${t.dSmoke}: ${smoke}` : "", e.result].filter(Boolean);
  }

  _diaryHtml(m) {
    const t = this._t, s = this._s, open = !!s.dOpen[m.key], list = m.diary || [];
    const toggle = `<button class="btn sec" data-a="diaryToggle" data-k="${esc(m.key)}"><ha-icon icon="mdi:notebook-outline"></ha-icon>${esc(t.diaryTitle)}${list.length ? ` (${list.length})` : ""}</button>`;
    if (!open) return `<div class="row" style="margin:6px 0 0">${toggle}</div>`;
    const d = s.dd[m.key] || this._diaryDraft(), ehmd = d.device === "ehmd", hints = s.data.diary_hints || {};
    const chips = (f, ids, prefix) => ids.map((x) => `<span class="chip pick ${d[f] === x ? "on" : ""}" data-a="dchip" data-k="${esc(m.key)}" data-f="${f}" data-v="${x}">${esc(t[prefix + x])}</span>`).join("");
    const dl = (id, list2) => `<datalist id="${id}">${(list2 || []).map((x) => `<option value="${esc(x)}"></option>`).join("")}</datalist>`;
    const rows = [...list].reverse().map((e) => {
      const lines = [...this._diaryLines(e), this._bookedText(e.booked)].filter(Boolean);
      return `<div class="statrow"><span class="n"><span class="muted">${esc(this._date(e.ts))}</span><br>${lines.map(esc).join("<br>")}</span>
        <button class="btn sec" data-a="diaryEdit" data-k="${esc(m.key)}" data-ts="${esc(e.ts)}" title="${esc(t.dEdit)}" aria-label="${esc(t.dEdit)}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button>
        <button class="btn sec" data-a="diaryDel" data-k="${esc(m.key)}" data-ts="${esc(e.ts)}" title="${esc(t.dDel)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div>`;
    }).join("");
    return `<div class="why" id="dform" style="margin-top:6px"><div class="row" style="margin:0 0 4px">${toggle}</div>
      ${d.edit ? `<p class="muted" style="margin:0 0 6px"><b>${esc(t.dEditing)}</b></p>` : ""}<div class="row" style="margin:4px 0"><label class="muted">${esc(t.dDay)} <input type="date" max="${this._today()}" data-a="dfield" data-k="${esc(m.key)}" data-f="day" value="${esc(d.day || this._today())}"></label></div>
      ${!d.edit && this._fillsBooked(m) ? `<p class="muted" style="margin:0 0 6px">${esc(t.dFill)}</p>` : ""}<b>${esc(t.dSetup)}</b>
      <div class="row" style="margin:4px 0"><span class="muted">${esc(t.dDevice)}</span>${chips("device", ["hmd", "chimney", "foil", "ehmd"], "dev_")}</div>
      <div class="row" style="margin:4px 0"><span class="muted">${esc(t.dHead)}</span>${chips("head", ["phunnel", "vortex", "multi", "xkah", "other"], "head_")}</div>
      <div class="row"><label class="muted" style="flex:1">${esc(t.dHeadDesc)} <input type="text" maxlength="80" list="dl-head" style="width:100%;box-sizing:border-box" data-a="dfield" data-k="${esc(m.key)}" data-f="head_desc" value="${esc(d.head_desc || "")}"></label></div>
      <b>${esc(t.dStart)}</b>${this._phaseForm(m.key, d, "st", ehmd)}
      <b>${esc(t.dSmoke)}</b>${this._phaseForm(m.key, d, "sm", ehmd)}
      <div class="row">${`<label class="muted" style="flex:1">${esc(t.dResult)} <input type="text" maxlength="200" style="width:100%;box-sizing:border-box" data-a="dfield" data-k="${esc(m.key)}" data-f="result" value="${esc(d.result || "")}"></label>`}<button class="btn" data-a="diaryAdd" data-k="${esc(m.key)}"><ha-icon icon="${d.edit ? "mdi:check" : "mdi:plus"}"></ha-icon>${esc(d.edit ? t.save : t.dAdd)}</button>${d.edit ? `<button class="btn sec" data-a="diaryStop" data-k="${esc(m.key)}">${esc(t.cancel)}</button>` : ""}</div>${s.dBad === m.key ? `<div class="warn" role="status">${esc(t.dBadDay)}</div>` : ""}${s.dDone === m.key ? `<div class="okmsg" role="status">${esc(t.dDone)}</div>` : ""}
      ${dl("dl-head", hints.head_desc)}${dl("dl-coals", hints.coals)}${dl("dl-layout", hints.layout)}
      ${rows || `<p class="muted" style="margin:4px 0 0">${esc(t.dEmpty)}</p>`}</div>`;
  }

  _phasePayload(ph) {
    const out = {};
    if ((ph.coals || "").trim()) out.coals = ph.coals.trim();
    if ((ph.layout || "").trim()) out.layout = ph.layout.trim();
    const num = (v, lo, hi) => (v === undefined || v === null || v === "" || Number.isNaN(Number(v)) ? null : Math.max(lo, Math.min(hi, Math.round(Number(v)))));
    const mins = num(ph.minutes, 0, 600);
    if (mins !== null) out.minutes = mins;
    const steps = (ph.steps || []).map((x) => ({ minutes: num(x.minutes, 0, 600), deg: num(x.deg, 50, 500) })).filter((x) => x.minutes !== null || x.deg !== null);
    if (steps.length) out.steps = steps;
    return out;
  }

  async _diaryAdd(key) {
    const s = this._s, d = s.dd[key] || this._diaryDraft(), ehmd = d.device === "ehmd";
    const clean = (ph) => { const p = this._phasePayload(ph || {}); if (ehmd) { delete p.coals; delete p.layout; delete p.minutes; } else delete p.steps; return p; };
    const p = { key, setup: { device: d.device || "", head: d.head || "", head_desc: (d.head_desc || "").trim() }, start: clean(d.st), smoke: clean(d.sm), result: (d.result || "").trim() };
    if (d.day && (d.edit || d.day !== this._today())) p.day = d.day;
    if (d.day > this._today()) { s.dBad = key; this._render(); return; }
    s.dBad = "";
    // 326 minutes of heating up are more likely a slip than a session
    const long = (ph) => Math.max(ph.minutes || 0, ...(ph.steps || []).map((x) => x.minutes || 0));
    const odd = [[this._t.dStart, long(p.start), 45], [this._t.dSmoke, long(p.smoke), 240]].filter(([, v, top]) => v > top);
    if (odd.length && !window.confirm(this._t.dLong.replace("{x}", odd.map(([name, v]) => `${name} ${v} min`).join(", ")))) return;
    try {
      const r = await this._ws(d.edit ? "diary_edit" : "diary_add", d.edit ? { ...p, ts: d.edit } : p);
      s.data.diary_hints = r.hints;
      s.dDone = key;
      s.dd[key] = { ...d, st: {}, sm: {}, result: "", day: this._today(), edit: undefined }; // the setup stays for the next entry
      await this._reloadMixes();
    } catch (err) { if (err?.code !== "invalid_format") this._failed(err); } // an empty entry: nothing to add
  }

  async _diaryDel(key, ts) {
    await this._change("diary_delete", { key, ts }, () => this._reloadMixes());
  }
};
