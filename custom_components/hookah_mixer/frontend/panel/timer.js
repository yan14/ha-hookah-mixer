// The timers of a session: start, follow, change a plan, choose where it is told. They run in Home Assistant.
import { esc } from "./common.js";

const copy = (x) => JSON.parse(JSON.stringify(x));
const clock = (sec) => { const s = Math.max(0, Math.round(sec)), h = Math.floor(s / 3600), two = (x) => String(x).padStart(2, "0"); return h ? `${h}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}` : `${Math.floor(s / 60)}:${two(s % 60)}`; };

export const TimerPart = (Base) => class extends Base {
  _session() { return this._s.data?.timer?.session || null; }
  _tmNow() { return (Date.now() + (this._tmOff || 0)) / 1000; }

  _tmTake(r) {
    const s = this._s;
    s.tm = r;
    this._tmOff = r.now * 1000 - Date.now(); // the clock of this device may be wrong
    if (s.data) s.data.timer = { now: r.now, session: r.session, last: r.last, problems: r.problems };
    if (!s.tmd || !(r.plans.some((p) => p.id === s.tmd.id) || !s.tmd.id)) this._tmPick(this._tmFirst());
  }

  async _timerLoad() {
    if (this._tmBusy) return;
    this._tmBusy = true;
    try { this._tmTake(await this._ws("timer")); if (!this._busyEditing()) this._render(); } catch { /* the next look finds it */ } finally { this._tmBusy = false; }
  }

  async _timerChoices() {
    try { this._s.tmc = await this._ws("timer_targets"); } catch { this._s.tmc = null; }
    if (this._s.tab === "timer" && !this._busyEditing()) this._render();
  }

  // every command answers with the whole state
  async _tmDo(type, extra = {}, then = null) {
    const s = this._s;
    s.tmMsg = "";
    try { const r = await this._ws(type, extra); this._tmTake(r); then?.(r); } catch (err) { s.tmMsg = `${this._t.saveErr} ${err?.message || ""}`.trim(); }
    this._render();
  }

  // ---- once a second only the numbers change ----
  _timerTick() {
    const x = this._session();
    if (!x || !this.isConnected) { clearInterval(this._tmTimer); this._tmTimer = null; return; }
    this._tmTimer ||= setInterval(() => this._timerTick(), 1000);
    const now = this._tmNow();
    for (const el of this.shadowRoot.querySelectorAll("[data-tm]")) {
      const v = this._tmValue(el.dataset.tm, x, now);
      if (el.textContent !== v) el.textContent = v;
    }
    if (x.state === "running" && now > x.due + 0.5 && now > (this._tmAsked || 0) + 3) { this._tmAsked = now; this._timerLoad(); }
  }
  _tmValue(what, x, now) {
    if (what === "left") return clock(x.state === "paused" ? x.left : x.due - now);
    if (what === "since") return clock(now - x.since);
    return clock((x.stopped || now) - x.started - x.paused);
  }

  // ---- words ----
  _planName(p) { return p.name || this._t[`tp_${p.id.replace("-", "_")}`] || this._t.tmNew; }
  _sayText(step) {
    if (step.text) return step.text;
    const words = this._s.tm.texts[this._lang], say = step.say;
    return step.temp && words[`${say}_t`] ? words[`${say}_t`].replace("{t}", step.temp) : words[say];
  }
  _hour(sec) { return new Date(sec * 1000 - (this._tmOff || 0)).toLocaleTimeString(this._lang === "de" ? "de-DE" : undefined, { hour: "2-digit", minute: "2-digit" }); }

  // ---- choosing a plan ----
  _tmFirst() {
    const s = this._s, plans = s.tm.plans, head = s.rounds[0]?.headId;
    return (head && plans.find((p) => p.head_id === head)) || plans.find((p) => p.id === s.tm.default) || plans.find((p) => p.id === s.tm.last_plan) || plans[0];
  }
  _tmPick(p) { this._s.tmd = copy(p); this._s.tmEdit = false; this._s.tmTip = false; }
  _tmSaved() { return this._s.tm.plans.find((p) => p.id === this._s.tmd.id); }
  _tmChanged() {
    const pure = ({ name, kind, start_temp, head_id, coals, layout, loop, steps }) => JSON.stringify([name, kind, start_temp, head_id, coals, layout, loop, steps]), saved = this._tmSaved();
    return !saved || pure(saved) !== pure(this._s.tmd);
  }

  _tmStart() {
    const s = this._s;
    this._tmDo("timer_start", { plan: s.tmd, ...this._tmPayload(s.tmMix), ...(s.tmAgain ? { setup: s.tmAgain } : {}) }, () => { s.tmEdit = false; s.tmMix = ""; s.tmAgain = null; window.scrollTo(0, 0); });
  }

  // ---- the mix of a session is only what you chose: "" is none, box:<id> one that is ready, now the mixer, key:<key> a saved one ----
  _timerOpen(ref) {
    const s = this._s;
    Object.assign(s, { tab: "timer", tmMix: this._tmRef(ref), tmAgain: null, tmTip: false, tmMsg: "", tmNoted: "", tmEnd: false, editing: null });
    this._render();
    window.scrollTo(0, 0);
    this._timerChoices();
    return this._timerLoad();
  }
  _tmRef(ref) {
    if (ref !== "now") return ref;
    const ready = !this._s.vd && this._readyOf(this._curKey());
    return ready ? `box:${ready.id}` : "now";
  }
  _tmPayload(ref) {
    const s = this._s, [kind, id] = [(ref || "").split(":")[0], (ref || "").slice(4)];
    if (kind === "box") return this._box(id)?.content ? { box: id } : {};
    if (kind === "now" && s.selected.length >= 2) return { ids: s.selected, key: s.vd ? "" : this._curKey(), ...(s.shares?.length === s.selected.length ? { shares: s.shares } : {}) };
    const m = kind === "key" && (s.data.mixes || []).find((x) => x.key === id);
    return m ? { ids: m.ids, key: m.key, ...(m.shares?.length === m.ids.length ? { shares: m.shares } : {}) } : {};
  }
  // what a session has: the choice that stands for it
  _tmRefOf(mix) {
    if (!mix) return "";
    if (mix.box && this._box(mix.box)?.content) return `box:${mix.box}`;
    return (this._s.data.mixes || []).some((m) => m.key === mix.key) ? `key:${mix.key}` : "its";
  }
  _tmMixPick(ref, f, mix = null) {
    const s = this._s, t = this._t, opt = (v, label) => `<option value="${esc(v)}" ${v === ref ? "selected" : ""}>${esc(label)}</option>`, group = (label, list) => (list.length ? `<optgroup label="${esc(label)}">${list.join("")}</optgroup>` : "");
    const ready = this._ready().map((r) => opt(`box:${r.id}`, `${this._boxMix(r.content)} (${this._madeWhen(r.content)})`)), boxes = (s.data.boxes || []).filter((b) => b.content).map((b) => opt(`box:${b.id}`, `${b.name}: ${this._boxMix(b.content)}`));
    const now = s.selected.length >= 2 ? [opt("now", this._tmMixName({ ids: s.selected }))] : [], when = (m) => m.diary?.at(-1)?.ts || m.ts || "";
    const saved = (s.data.mixes || []).filter((m) => !m.suggested || ref === `key:${m.key}`).sort((a, b) => (when(a) < when(b) ? 1 : -1)).map((m) => opt(`key:${m.key}`, this._tmKeyName(m.key)));
    return `<label class="tmwhat"><span>${esc(t.tmMix)}</span><select class="full" data-a="tmf" data-f="${f}" id="tmmix"><option value="">${esc(t.tmNoMix)}</option>${ref === "its" ? opt("its", this._tmMixName(mix)) : ""}${group(t.rdBtn, ready)}${group(t.tmInBoxes, boxes)}${group(t.tmInMixer, now)}${group(t.tmLately, saved)}</select></label>`;
  }

  _tmSave(asNew) {
    const s = this._s, d = copy(s.tmd);
    if (asNew) { d.id = ""; if (!d.name || d.name === this._tmSaved()?.name) d.name = `${this._planName(s.tmd)} 2`.slice(0, 40); }
    this._tmDo("timer_plan_save", { plan: d }, (r) => { this._tmPick(r.plans.find((p) => p.id === r.saved)); s.tmMsg = this._t.tmSaved; });
  }

  _tmTargets(targets) { return this._tmDo("timer_settings", { targets }); }
  async _tmTest(id) {
    const s = this._s, t = this._t;
    s.tmTest = { ...s.tmTest, [id]: t.tmTesting }; this._render();
    let text;
    try { const r = await this._ws("timer_test", { target_id: id }); text = r.problem ? this._tmProblem(r.problem) : t.tmTestOk; } catch (err) { text = err?.message || t.saveErr; }
    s.tmTest = { ...s.tmTest, [id]: text }; this._render();
  }
  _tmProblem(why) { return this._t[`tmBad_${why}`] || `${this._t.tmBad} ${why}`; }

  _timerAction(a, el) {
    const s = this._s, d = s.tmd, i = Number(el.dataset.i);
    if (a === "tmPick") { this._tmPick(s.tm.plans.find((p) => p.id === el.dataset.id)); s.tmMsg = ""; }
    else if (a === "tmStart") { this._tmStart(); return; }
    else if (a === "tmDo") { s.tmEnd = false; this._tmDo("timer_do", { what: el.dataset.v, ...(el.dataset.n ? { minutes: Number(el.dataset.n) } : {}) }); return; }
    else if (a === "tmEndAsk") s.tmEnd = !s.tmEnd;
    else if (a === "tmEdit") s.tmEdit = !s.tmEdit;
    else if (a === "tmUndo") this._tmPick(this._tmSaved() || this._tmFirst());
    else if (a === "tmStepAdd") d.steps.push({ minutes: 5, say: d.kind === "ehmd" ? "lower" : "ash", temp: d.kind === "ehmd" ? (d.steps[d.steps.length - 1]?.temp ?? 265) : null, wait: false, text: "" });
    else if (a === "tmStepDel") { d.steps.splice(i, 1); if (d.loop != null && d.loop >= d.steps.length) d.loop = null; }
    else if (a === "tmSave") { this._tmSave(el.dataset.v === "new"); return; }
    else if (a === "tmReset") { if (window.confirm(this._t[d.builtin ? "tmResetAsk" : "tmDelAsk"])) this._tmDo("timer_plan_delete", { plan_id: d.id }, (r) => this._tmPick(r.plans.find((p) => p.id === d.id) || this._tmFirst())); return; }
    else if (a === "tmTargetDel") { this._tmTargets(s.tm.targets.filter((x) => x.id !== el.dataset.id)); return; }
    else if (a === "tmBetter") {
      const plan = copy(this._tmSaved());
      plan.steps[i].minutes = Number(el.dataset.n);
      this._tmDo("timer_plan_save", { plan }, (r) => { this._tmPick(r.plans.find((p) => p.id === plan.id)); s.tmMsg = this._t.tmSaved; });
      return;
    }
    else if (a === "tmStar") { const n = Number(el.dataset.n); (s.tmn ||= {}).stars = s.tmn?.stars === n ? 0 : n; }
    else if (a === "tmNote") { this._tmNote(el.dataset.v === "yes"); return; }
    else if (a === "tmTest") { this._tmTest(el.dataset.id); return; }
    this._render();
  }

  _timerChange(el) {
    const s = this._s, d = s.tmd, f = el.dataset.f, step = d?.steps[Number(el.dataset.i)], num = (lo, hi, v) => Math.max(lo, Math.min(hi, Math.round(Number(el.value)) || v));
    if (f === "minutes") step.minutes = num(1, 240, 5);
    else if (f === "temp") step.temp = el.value ? num(50, 600, 265) : null;
    else if (f === "say") step.say = el.value;
    else if (f === "wait") step.wait = el.checked;
    else if (f === "text") step.text = el.value.trim();
    else if (f === "name") d.name = el.value.trim();
    else if (f === "start") d.start_temp = el.value ? num(50, 600, 310) : null;
    else if (f === "loop") d.loop = el.value === "" ? null : Number(el.value);
    else if (f === "head") d.head_id = el.value || null;
    else if (f === "default") { this._tmDo("timer_settings", { default: el.checked ? d.id : "" }); return; }
    else if (f === "coals" || f === "layout") d[f] = el.value.trim();
    else if (f === "result") { (s.tmn ||= {}).result = el.value; return; }
    else if (f === "runMix" || f === "noteMix") { const x = f === "runMix" ? this._session() : this._tmOpenEnd(); if (x) this._tmDo("timer_mix", { session_id: x.id, ...this._tmPayload(el.value) }); return; }
    else if (f === "helper" || f === "until") { this._tmHelper(el.dataset.kind, f, el.value); return; }
    else if (f === "mix") { s.tmMix = el.value; s.tmAgain = null; }
    else if (f === "speaker") { this._tmTargets(s.tm.targets.map((x) => (x.id === el.dataset.id ? { ...x, speaker: el.checked } : x))); return; }
    else if (f === "add" || f === "voice") {
      if (f === "voice") s.tmVoice = el.value;
      else {
        const [kind, id] = el.value.split("|"), found = (s.tmc?.[kind] || []).find((x) => x.id === id);
        if (kind === "tts") s.tmPlayer = id;
        else if (found) { this._tmTargets([...s.tm.targets, { kind, id, speaker: found.speaker }]); return; }
      }
      const voice = s.tmVoice || s.tmc.tts[0]?.id;
      if (s.tmPlayer && (f === "voice" || s.tmc.tts.length === 1)) { const id = s.tmPlayer; s.tmPlayer = ""; this._tmTargets([...s.tm.targets, { kind: "tts", id, tts: voice, speaker: true }]); return; }
    }
    else if (f === "quiet") { this._tmDo("timer_settings", { quiet: el.checked ? { from: "22:00", to: "08:00" } : null }); return; }
    else if (f === "from" || f === "to") { if (el.value) this._tmDo("timer_settings", { quiet: { ...s.tm.quiet, [f]: el.value } }); return; }
    this._render();
  }

  // ---- the page ----
  _renderTimer() {
    const s = this._s, t = this._t;
    if (!s.tm) return `${this._back()}<p class="muted">${esc(t.tmLoading)}</p>`;
    const x = this._session(), msg = s.tmMsg ? `<div class="okmsg" role="status">${esc(s.tmMsg)}</div>` : "";
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreTimer)}</h1><p class="sub">${esc(x ? this._planName(x.plan) : t.tmIntro)}</p></div>${msg}
      ${x ? this._tmRunning(x) : this._tmOffer() + this._tmIdle()}${this._tmWhere()}${this._tmHelpers()}`;
  }

  _tmMixName(mix) { const m = this._mixEntry(mix.ids); return (m && this._mixName(m)) || mix.ids.map((id) => this._label(id)).join(" + "); }

  _tmRunning(x) {
    const s = this._s, t = this._t, step = x.plan.steps[x.index], now = this._tmNow();
    const btn = (what, icon, label, cls = "sec", n = "") => `<button class="btn ${cls}" data-a="tmDo" data-v="${what}" ${n ? `data-n="${n}"` : ""}><ha-icon icon="${icon}"></ha-icon>${esc(label)}</button>`;
    const val = (what) => `<span data-tm="${what}">${esc(this._tmValue(what, x, now))}</span>`;
    let head, buttons;
    if (x.state === "waiting") {
      head = `<p class="tmnext"><b>${esc(this._sayText(step))}</b></p><p class="muted">${esc(t.tmWaiting)} ${val("since")}</p>`;
      buttons = (step.say === "over" ? btn("done", "mdi:restart", t.tmNext, "big") : btn("done", "mdi:check", t.tmDone, "big")) + btn("extend", "mdi:alarm-snooze", t.tmSnooze, "sec", 5);
    } else if (x.state === "smoking") {
      head = `<p class="tmnext"><b>${esc(t.tmSmoking)}</b></p><p class="muted">${esc(t.tmSince)} ${val("since")}</p>`;
      buttons = "";
    } else {
      const paused = x.state === "paused";
      head = `<div class="tmbig" role="timer" aria-label="${esc(t.tmLeft)}">${val("left")}</div><p class="tmnext">${esc(paused ? t.tmPaused : t.tmAt.replace("{t}", this._hour(x.due)))} <b>${esc(this._sayText(step))}</b></p>`;
      buttons = paused ? btn("resume", "mdi:play", t.tmResume, "big")
        : btn("pause", "mdi:pause", t.tmPause) + btn("skip", "mdi:skip-next", t.tmSkip) + btn("extend", "mdi:plus", t.tmPlus.replace("{n}", 1), "sec", 1) + btn("extend", "mdi:plus", t.tmPlus.replace("{n}", 5), "sec", 5);
    }
    const facts = [x.temp ? `<span class="tmtemp"><ha-icon icon="mdi:thermometer"></ha-icon>${esc(t.tmTemp.replace("{t}", x.temp))}</span>` : "", `<span>${esc(t.tmTotal)} ${val("total")}</span>`].filter(Boolean).join("");
    const end = s.tmEnd ? `<div class="why" id="tmend"><p style="margin:4px 0">${esc(t.tmEndAsk)}</p><div class="row">${btn("end", "mdi:stop", t.tmEndYes, "danger")}<button class="btn sec" data-a="tmEndAsk">${esc(t.tmEndNo)}</button></div></div>`
      : `<button class="btn danger" data-a="tmEndAsk"><ha-icon icon="mdi:stop"></ha-icon>${esc(t.tmEnd)}</button>`;
    return `<div class="card tmrun">${x.mix ? `<p class="muted" style="margin:0">${esc(this._tmMixName(x.mix))}</p>` : ""}${head}<div class="tmfacts">${facts}</div><div class="row tmbtns">${buttons}</div>${this._tmSteps(x.plan, x)}<div class="row" style="margin-top:12px">${end}</div>${this._tmMixPick(this._tmRefOf(x.mix), "runMix", x.mix)}${this._tmCool(x.mix?.ids)}</div>`;
  }

  // the plan as a list; while a session runs the steps that are done have a tick
  _tmSteps(plan, x = null) {
    const t = this._t;
    let sum = 0, at = x?.state === "running" ? x.due : null;
    const rows = plan.steps.map((step, i) => {
      sum += step.minutes;
      const gone = x && (x.state === "smoking" || i < x.index), on = x && x.state !== "smoking" && i === x.index;
      if (x && i > x.index && at) at += step.minutes * 60;
      const when = x ? (at && i >= x.index ? this._hour(at) : "") : plan.loop && i >= plan.loop ? t.tmEvery.replace("{n}", step.minutes) : t.tmAfter.replace("{n}", sum);
      return `<li class="${on ? "on" : gone ? "gone" : ""}" ${on ? 'aria-current="step"' : ""}><span class="w">${gone ? '<ha-icon icon="mdi:check"></ha-icon>' : esc(when)}</span><span>${esc(this._sayText(step))}${step.wait ? ` <span class="muted">(${esc(step.say === "over" ? t.tmWaitsNext : t.tmWaits)})</span>` : ""}</span></li>`;
    }).join("");
    const first = plan.start_temp ? `<li class="${x ? "gone" : ""}"><span class="w">${x ? '<ha-icon icon="mdi:check"></ha-icon>' : esc(t.tmStartAt)}</span><span>${esc(t.tmSet.replace("{t}", plan.start_temp))}</span></li>` : "";
    return `<ol class="tmsteps">${first}${rows}</ol>${this._tmRounds(plan) ? `<p class="muted">${esc(t.tmRounds)}</p>` : plan.loop != null ? `<p class="muted">${esc(t.tmLoops.replace("{x}", this._sayText(plan.steps[plan.loop])))}</p>` : ""}`;
  }

  // the device heats by itself and stops after a round
  _tmRounds(plan) { return plan.loop === 0 && plan.steps.some((x) => x.say === "over" && x.wait); }

  _tmIdle() {
    const s = this._s, t = this._t, d = s.tmd, last = s.tm.last;
    const chips = s.tm.plans.map((p) => `<button class="chip pick ${p.id === d.id ? "on" : ""}" aria-pressed="${p.id === d.id}" data-a="tmPick" data-id="${esc(p.id)}">${esc(this._planName(p))}</button>`).join("");
    const chosen = this._tmPayload(s.tmMix), ids = chosen.box ? this._box(chosen.box).content.ids : chosen.ids;
    if (!ids) s.tmMix = ""; // smoked meanwhile
    const mix = `${this._tmMixPick(s.tmMix, "mix")}${this._tmCool(ids)}${s.tmTip ? `<div class="why" id="tmtip">${esc(t.tiTimerNote)}</div>` : ""}${s.tmAgain ? `<div class="why" id="tmagain">${esc(t.lnAgainNote.replace("{x}", this._diaryLines({ setup: s.tmAgain }).join(", ") || "–"))}</div>` : ""}`;
    const changed = this._tmChanged();
    return `<div class="card"><h2>${esc(t.tmChoose)}</h2><div class="chips" style="gap:8px">${chips}</div>
      ${s.tmEdit ? this._tmEditor() : `${this._tmSteps(d)}${this._tmBetter(d)}${changed ? `<div class="warn">${esc(t.tmToday)}</div>` : ""}${mix}
      <div class="row" style="margin-top:14px"><button class="btn big" data-a="tmStart"><ha-icon icon="mdi:play"></ha-icon>${esc(t.tmStart)}</button>
        <button class="btn sec" data-a="tmEdit"><ha-icon icon="mdi:tune"></ha-icon>${esc(t.tmAdjust)}</button>${changed ? `<button class="btn sec" data-a="tmUndo"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tmUndo)}</button>` : ""}</div>
      ${last ? `<p class="muted">${esc(t.tmLast.replace("{p}", this._planName(last.plan)).replace("{d}", this._date(last.started * 1000)).replace("{n}", Math.round((last.ended - last.started - last.paused) / 60)))}</p>` : ""}`}</div>`;
  }

  _tmEditor() {
    const s = this._s, t = this._t, d = s.tmd, heat = d.kind === "ehmd", heads = s.data.heads || [];
    const says = s.tm.says.filter((x) => (heat ? ["hot", "lower", "done", "last", "over", "own"] : ["turn", "ready", "heated", "ash", "replace", "own"]).includes(x));
    const words = s.tm.texts[this._lang], at = (f, i) => `data-a="tmf" data-f="${f}" data-i="${i}" id="tm-${f}-${i}"`;
    const rows = d.steps.map((step, i) => `<div class="tmedit"><div class="row"><label class="muted">${esc(t.tmMin)} <input type="number" min="1" max="240" step="1" ${at("minutes", i)} value="${esc(step.minutes)}"></label>
        ${heat ? `<label class="muted">${esc(t.tmDeg)} <input type="number" min="50" max="600" step="5" ${at("temp", i)} value="${esc(step.temp ?? "")}"></label>` : ""}
        <button class="drop" style="margin:0 0 0 auto" data-a="tmStepDel" data-i="${i}" title="${esc(t.tmStepDel)}" aria-label="${esc(`${t.tmStepDel} ${i + 1}`)}" ${d.steps.length < 2 ? "disabled" : ""}><ha-icon icon="mdi:delete-outline"></ha-icon></button></div>
      <div class="row" style="margin-top:6px"><select ${at("say", i)} aria-label="${esc(t.tmSay)}">${says.map((x) => `<option value="${x}" ${x === step.say ? "selected" : ""}>${esc(x === "own" ? t.tmOwn : words[x])}</option>`).join("")}</select>
        <label class="muted"><input type="checkbox" ${at("wait", i)} ${step.wait ? "checked" : ""}> ${esc(t.tmWaitFor)}</label></div>
      <input type="text" class="full" style="margin-top:6px" maxlength="120" ${at("text", i)} placeholder="${esc(t.tmTextHint)}" aria-label="${esc(t.tmTextHint)}" value="${esc(step.text)}"></div>`).join("");
    const loop = `<label class="setrow"><span>${esc(t.tmLoop)}</span><select data-a="tmf" data-f="loop" id="tmloop"><option value="">${esc(t.tmLoopNo)}</option>${d.steps.map((step, i) => `<option value="${i}" ${d.loop === i ? "selected" : ""}>${esc(t.tmLoopAt.replace("{n}", i + 1))}</option>`).join("")}</select></label>`;
    const head = heads.length ? `<label class="setrow"><span>${esc(t.tmHead)}</span><select data-a="tmf" data-f="head" id="tmhead"><option value="">${esc(t.tmHeadNo)}</option>${heads.map((h) => `<option value="${esc(h.id)}" ${h.id === d.head_id ? "selected" : ""}>${esc(h.name)}</option>`).join("")}</select></label>` : "";
    return `${d.builtin ? "" : `<input type="text" class="full" style="margin-top:12px" maxlength="40" data-a="tmf" data-f="name" id="tmname" aria-label="${esc(t.tmName)}" placeholder="${esc(t.tmName)}" value="${esc(d.name)}">`}
      ${heat ? `<label class="setrow"><span>${esc(t.tmStartTemp)}</span><input type="number" min="50" max="600" step="5" data-a="tmf" data-f="start" id="tmstart" value="${esc(d.start_temp ?? "")}"></label>` : ""}
      <p class="muted">${esc(t.tmMinHint)}</p>${rows}
      <div class="row" style="margin-top:8px"><button class="btn sec" data-a="tmStepAdd" ${d.steps.length >= 12 ? "disabled" : ""}><ha-icon icon="mdi:plus"></ha-icon>${esc(t.tmStepAdd)}</button></div>
      ${heat ? "" : [["coals", t.dCoalsF, "dl-coals"], ["layout", t.dLayout, "dl-layout"]].map(([f, label, dl]) => `<label class="setrow"><span>${esc(label)}</span><input type="text" maxlength="60" style="max-width:190px" list="${dl}" data-a="tmf" data-f="${f}" id="tm${f}" value="${esc(d[f] || "")}"></label><datalist id="${dl}">${(s.data.diary_hints?.[f] || []).map((x) => `<option value="${esc(x)}"></option>`).join("")}</datalist>`).join("")}
      ${loop}${head}<label class="now"><input type="checkbox" data-a="tmf" data-f="default" id="tmdefault" ${s.tm.default === d.id ? "checked" : ""}> <span>${esc(t.tmDefault)}</span></label>
      <div class="row" style="margin-top:14px"><button class="btn" data-a="tmSave"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.save)}</button>
        <button class="btn sec" data-a="tmEdit"><ha-icon icon="mdi:calendar-today"></ha-icon>${esc(t.tmOnlyToday)}</button>
        <button class="btn sec" data-a="tmSave" data-v="new"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.tmAsNew)}</button>
        <button class="btn sec" data-a="tmUndo"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button>
        ${!d.builtin || d.changed ? `<button class="btn danger" data-a="tmReset"><ha-icon icon="${d.builtin ? "mdi:backup-restore" : "mdi:delete-outline"}"></ha-icon>${esc(d.builtin ? t.tmReset : t.del)}</button>` : ""}</div>`;
  }

  // ---- where it is told ----
  _tmWhere() {
    const s = this._s, t = this._t, c = s.tmc, q = s.tm.quiet, have = new Set(s.tm.targets.map((x) => x.id)), named = (id) => [...(c?.entity || []), ...(c?.player || []), ...(c?.action || [])].find((x) => x.id === id)?.name;
    const rows = s.tm.targets.map((x) => {
      const bad = s.tm.problems[x.id], test = s.tmTest?.[x.id];
      return `<div class="item wrapit"><div class="main"><div class="t">${esc(named(x.id) || x.id)}</div><div class="b">${esc(x.id)}</div>
        ${x.kind === "tts" ? "" : `<label class="muted" style="font-size:13px"><input type="checkbox" data-a="tmf" data-f="speaker" data-id="${esc(x.id)}" ${x.speaker ? "checked" : ""}> ${esc(t.tmSpeaker)}</label>`}
        ${test ? `<div class="why" role="status">${esc(test)}</div>` : bad ? `<div class="warn">${esc(this._tmProblem(bad))}</div>` : ""}</div>
        <div class="act"><button class="btn sec" data-a="tmTest" data-id="${esc(x.id)}"><ha-icon icon="mdi:bell-ring-outline"></ha-icon>${esc(t.tmTest)}</button><button class="drop" style="margin:0" data-a="tmTargetDel" data-id="${esc(x.id)}" title="${esc(t.del)}" aria-label="${esc(`${t.del} ${named(x.id) || x.id}`)}"><ha-icon icon="mdi:close"></ha-icon></button></div></div>`;
    }).join("");
    const group = (kind, list, label) => { const left = list.filter((x) => !have.has(x.id)); return left.length ? `<optgroup label="${esc(label)}">${left.map((x) => `<option value="${kind}|${esc(x.id)}" ${s.tmPlayer === x.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</optgroup>` : ""; };
    const opts = c ? group("action", c.action, t.tmPhones) + group("entity", c.entity, t.tmEntities) + (c.tts.length ? group("tts", c.player, t.tmPlayers) : "") : "";
    const voice = s.tmPlayer ? `<select data-a="tmf" data-f="voice" id="tmvoice" aria-label="${esc(t.tmVoice)}"><option value="">${esc(t.tmVoice)}</option>${c.tts.map((x) => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join("")}</select>` : "";
    return `<div class="card" id="tmwhere"><h2>${esc(t.tmWhere)}</h2><p class="muted">${esc(s.tm.targets.length ? t.tmWhereHint : t.tmWhereNone)}</p>${rows}
      ${opts ? `<div class="row" style="margin-top:10px"><select data-a="tmf" data-f="add" id="tmadd" aria-label="${esc(t.tmAdd)}"><option value="">${esc(t.tmAdd)}</option>${opts}</select>${voice}</div>` : c ? `<p class="muted">${esc(t.tmNoChoice)}</p>` : ""}
      ${s.tm.targets.some((x) => x.speaker) ? `<label class="now"><input type="checkbox" data-a="tmf" data-f="quiet" id="tmquiet" ${q ? "checked" : ""}> <span>${esc(t.tmQuiet)}</span></label>
      ${q ? `<div class="row" style="margin-top:6px"><label class="muted">${esc(t.tmFrom)} <input type="time" data-a="tmf" data-f="from" id="tmfrom" value="${esc(q.from)}"></label><label class="muted">${esc(t.tmTo)} <input type="time" data-a="tmf" data-f="to" id="tmto" value="${esc(q.to)}"></label></div>` : ""}` : ""}</div>`;
  }

  // ---- after a session: the diary ----
  _tmOpenEnd() {
    const x = this._s.data?.timer?.last;
    return x && !x.noted && !this._session() && x.ended - x.started - x.paused >= 600 && this._tmNow() - x.ended < 3 * 86400 ? x : null;
  }
  // device and bowl as in the latest entry; the name of the bowl profile when the plan has one
  _tmSetup(x) {
    const d = this._diaryDraft(), head = (this._s.data.heads || []).find((h) => h.id === x.plan.head_id);
    if (x.setup) return { ...x.setup, device: x.diary.device || x.setup.device };
    return { device: x.diary.device || (d.device === "ehmd" ? "" : d.device), head: d.head, head_desc: head ? head.name : d.head_desc };
  }
  _tmOffer() {
    const s = this._s, t = this._t, x = this._tmOpenEnd(), n = s.tmn || {};
    if (s.tmNoted) return `<div class="card" id="tmoffer"><div class="okmsg" role="status">${esc(t.tmNoted.replace("{x}", this._tmKeyName(s.tmNoted)))}</div><div class="row"><button class="btn sec" data-a="openMix" data-k="${esc(s.tmNoted)}"><ha-icon icon="mdi:notebook-outline"></ha-icon>${esc(t.tmNoteOpen)}</button><button class="btn sec" data-a="gsAsk" data-k="${esc(s.tmNoted)}"><ha-icon icon="mdi:tablet"></ha-icon>${esc(t.gsAsk)}</button></div>${this._suLine()}</div>`;
    if (!x) return "";
    const mixes = (s.data.mixes || []).filter((m) => !m.suggested), lines = this._diaryLines({ setup: this._tmSetup(x), ...x.diary });
    const mix = x.mix || mixes.length || this._held().some((b) => b.content) ? `${x.mix ? "" : `<p>${esc(t.tmNoteMix)}</p>`}${this._tmMixPick(this._tmRefOf(x.mix), "noteMix", x.mix)}` : `<p class="muted">${esc(t.tmNoteNoMix)}</p>`;
    const stars = `<div class="row"><span class="muted">${esc(t.lnStars)}</span><span class="stars" role="group" aria-label="${esc(t.lnStars)}">${[1, 2, 3, 4, 5].map((i) => `<button class="star ${i <= (n.stars || 0) ? "on" : ""}" data-a="tmStar" data-n="${i}" aria-label="${i}" aria-pressed="${i === n.stars}"><ha-icon icon="${i <= (n.stars || 0) ? "mdi:star" : "mdi:star-outline"}"></ha-icon></button>`).join("")}</span></div>`;
    return `<div class="card" id="tmoffer"><h2>${esc(t.tmNoteTitle)}</h2>${mix}<div class="why">${lines.map((l) => `<div>${esc(l)}</div>`).join("")}</div>${stars}
      <input type="text" class="full" style="margin-top:10px" maxlength="200" data-a="tmf" data-f="result" id="tmresult" placeholder="${esc(t.tmNoteResult)}" aria-label="${esc(t.dResult)}" value="${esc(n.result || "")}">
      <div class="row" style="margin-top:12px"><button class="btn" data-a="tmNote" data-v="yes" ${x.mix ? "" : "disabled"}><ha-icon icon="mdi:notebook-plus-outline"></ha-icon>${esc(t.tmNoteYes)}</button><button class="btn sec" data-a="tmNote" data-v="no">${esc(t.tmNoteNo)}</button></div></div>`;
  }
  _tmKeyName(key) { const m = (this._s.data.mixes || []).find((x) => x.key === key); return m ? this._mixName(m) || m.ids.map((id) => this._label(id)).join(" + ") : ""; }

  async _tmNote(yes) {
    const s = this._s, x = this._tmOpenEnd(), n = s.tmn || {};
    if (!x) return;
    const { head, head_desc, device } = this._tmSetup(x), result = (this.shadowRoot.getElementById("tmresult")?.value || "").trim();
    s.tmMsg = "";
    try {
      const r = await this._ws("timer_diary", yes ? { session_id: x.id, stars: n.stars || 0, head, head_desc, device, result } : { session_id: x.id, save: false });
      this._tmTake(r);
      s.tmn = null; s.tmNoted = r.key;
      if (yes) await this._load();
    } catch (err) { s.tmMsg = `${this._t.saveErr} ${err?.message || ""}`.trim(); }
    this._render();
  }

  // several sessions in a row took longer or shorter
  _tmBetter(d) {
    const s = this._s, t = this._t;
    if (this._tmChanged()) return "";
    return (s.tm.better || []).filter((b) => b.plan_id === d.id).map((b) => `<div class="why tmbetter"><div>${esc(t.tmBetter.replace("{x}", this._sayText(d.steps[b.index])).replace("{n}", b.minutes).replace("{o}", d.steps[b.index].minutes))}</div>
      <button class="btn sec" style="margin-top:8px" data-a="tmBetter" data-i="${b.index}" data-n="${b.minutes}"><ha-icon icon="mdi:check"></ha-icon>${esc(t.tmBetterGo.replace("{n}", b.minutes))}</button></div>`).join("");
  }

  // ---- a timer helper of Home Assistant that runs along ----
  _tmHelper(kind, f, value) {
    const helpers = copy(this._s.tm.helpers);
    if (f === "until") helpers[kind].until = value;
    else if (value) helpers[kind] = { id: value, until: helpers[kind]?.until || (kind === "coal" ? "replace" : "every") };
    else delete helpers[kind];
    this._tmDo("timer_settings", { helpers });
  }
  _tmHelpers() {
    const s = this._s, t = this._t, have = s.tm.helpers || {}, all = s.tmc?.timer || [];
    if (!all.length && !Object.keys(have).length) return "";
    const words = s.tm.texts[this._lang], says = { coal: ["turn", "ready", "heated", "ash", "replace", "own"], ehmd: ["hot", "lower", "done", "last", "over", "own"] };
    const row = (kind) => {
      const h = have[kind], bad = h && s.tm.problems[h.id], list = h && !all.some((x) => x.id === h.id) ? [...all, { id: h.id, name: h.id }] : all;
      return `<label class="setrow"><span>${esc(t[`tmHelp_${kind}`])}</span><select data-a="tmf" data-f="helper" data-kind="${kind}" id="tmh-${kind}"><option value="">${esc(t.tmHelpNone)}</option>${list.map((x) => `<option value="${esc(x.id)}" ${h?.id === x.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>
        ${h ? `<label class="setrow"><span>${esc(t.tmHelpUntil)}</span><select data-a="tmf" data-f="until" data-kind="${kind}" id="tmu-${kind}"><option value="every">${esc(t.tmHelpEvery)}</option>${says[kind].map((x) => `<option value="${x}" ${h.until === x ? "selected" : ""}>${esc(x === "own" ? t.tmOwn : words[x])}</option>`).join("")}</select></label>` : ""}${bad ? `<div class="warn">${esc(this._tmProblem(bad))}</div>` : ""}`;
    };
    return `<div class="card" id="tmhelpers"><h2>${esc(t.tmHelp)}</h2><p class="muted">${esc(t.tmHelpHint)}</p>${row("coal")}${row("ehmd")}</div>`;
  }

  // on every other page: a line above the bar
  _timerBar() {
    const s = this._s, t = this._t, x = this._session();
    if (s.tab === "timer" || s.editing) return "";
    if (!x) return this._tmOpenEnd() ? `<button class="tmbar" data-a="moreItem" data-v="timer"><ha-icon icon="mdi:notebook-plus-outline"></ha-icon><span class="x">${esc(t.tmNoteBar)}</span></button>` : "";
    if (!s.tm) return "";
    const what = x.state === "smoking" ? "total" : x.state === "waiting" ? "since" : "left", text = x.state === "smoking" ? t.tmSmoking : this._sayText(x.plan.steps[x.index]);
    return `<button class="tmbar ${x.state === "waiting" ? "wait" : ""}" data-a="moreItem" data-v="timer"><ha-icon icon="${x.state === "paused" ? "mdi:pause" : "mdi:timer-outline"}"></ha-icon><span class="x">${esc(text)}</span>${x.state === "waiting" ? "" : `<b data-tm="${what}">${esc(this._tmValue(what, x, this._tmNow()))}</b>`}</button>`;
  }
};
