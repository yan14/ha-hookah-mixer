// "In your own words": optional, with an AI Task entity of Home Assistant. Without one nothing of this is shown.
import { esc } from "./common.js";

export const WordsPart = (Base) => class extends Base {
  _aiOn() { return !!this._s.data?.ai?.on; }

  // ---- the switch, in the settings: it says first what is sent ----
  _aiCard() {
    const s = this._s, t = this._t, ai = s.data.ai;
    if (!ai?.entities.length) return "";
    const pick = ai.on || (ai.entities.some((e) => e.id === s.aiPick) ? s.aiPick : ai.entities[0].id);
    return `<div class="card" id="aicard"><h2>${esc(t.aiTitle)}</h2><p>${esc(t.aiIntro)}</p>
      <h3>${esc(t.aiSent)}</h3><ul class="ailist">${[t.aiSentText, t.aiSentMix].map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      <h3>${esc(t.aiKept)}</h3><ul class="ailist"><li>${esc(t.aiKeptWhat)}</li><li>${esc(t.aiKeptNames)}</li></ul>
      <p class="muted">${esc(t.aiWhere)}</p>
      <label class="setrow"><span>${esc(t.aiWhich)}</span><select id="aipick" ${ai.on ? "disabled" : ""}>${ai.entities.map((e) => `<option value="${esc(e.id)}" ${e.id === pick ? "selected" : ""}>${esc(e.name)}</option>`).join("")}</select></label>
      <div class="row" style="margin-top:12px">${ai.on ? `<span class="kept"><ha-icon icon="mdi:check"></ha-icon>${esc(t.aiIsOn)}</span><button class="btn sec" data-a="aiOff">${esc(t.aiOff)}</button>` : `<button class="btn" data-a="aiOn">${esc(t.aiSwitch)}</button>`}</div></div>`;
  }

  // ---- a sentence becomes the answers ----
  _aiAskCard() {
    const s = this._s, t = this._t, w = s.aiSay || {};
    if (!this._aiOn()) return "";
    const said = w.guests?.map((id) => (s.data.guests || []).find((g) => g.id === id)).filter(Boolean) || [];
    return `<div class="card" id="aisay"><h2><label for="aitext">${esc(t.aiTitle)}</label></h2>
      <textarea class="full" id="aitext" rows="2" maxlength="500" placeholder="${esc(t.aiHint)}">${esc(w.text || "")}</textarea>
      <div class="row" style="margin-top:10px"><button class="btn" data-a="aiSay" ${w.busy ? "disabled" : ""}><ha-icon icon="mdi:text-recognition"></ha-icon>${esc(w.busy ? t.aiBusy : t.aiGo)}</button></div>
      <div role="status">${w.msg ? `<div class="${w.good ? "okmsg" : "warn"}">${esc(w.msg)}</div>` : ""}</div>
      ${said.length ? `<p class="muted" style="margin:10px 0 6px">${esc(t.aiGuests)}</p><div class="chips">${said.map((g) => { const on = s.today.guests.includes(g.id); return `<button class="chip pick ${on ? "on" : ""}" data-a="guestHere" data-id="${esc(g.id)}" aria-pressed="${on}">${esc(g.name)}</button>`; }).join("")}</div>` : ""}</div>`;
  }
  async _aiSayGo() {
    const s = this._s, t = this._t, text = (this.shadowRoot.getElementById("aitext")?.value || "").trim();
    if (s.aiSay?.busy) return;
    if (!text) { this.shadowRoot.getElementById("aitext")?.focus(); return; }
    s.aiSay = { text, busy: true };
    this._render();
    let r;
    try { r = await this._ws("say", { text }); } catch (err) { this._failed(err); r = { answers: null, error: "failed" }; }
    s.aiSay = { text, guests: r.guests || [], good: !!r.answers, msg: r.answers ? t.aiHeard : r.error ? t.aiFailed : t.aiNothing };
    if (r.answers) {
      const a = r.answers, leaf = Object.keys(a.leaf);
      s.ask = { ...this._askNew(), step: 4, leaf, split: a.leaf[leaf[0]] < 100 ? a.leaf[leaf[0]] : 50, strength: a.strength, ice: a.ice, dirs: a.directions, want: a.wanted, no: a.unwanted };
    }
    this._render();
  }

  // ---- a description and a name for the mix in the mixer ----
  _aiMixBox() {
    const s = this._s, t = this._t;
    if (!this._aiOn() || s.vd) return "";
    const w = s.aiMix?.key === this._aiKey() ? s.aiMix : {}, m = this._mixEntry(s.selected), off = w.busy ? "disabled" : "";
    const take = w.kind === "name" ? `<button class="btn sec" data-a="aiTake">${esc(t.aiTakeName)}</button>` : m?.note ? "" : `<button class="btn sec" data-a="aiTake">${esc(t.aiTakeNote)}</button>`;
    return `<div class="aimix"><div class="row"><button class="btn sec" data-a="aiMix" data-v="text" ${off}><ha-icon icon="mdi:text-short"></ha-icon>${esc(t.aiDescribe)}</button><button class="btn sec" data-a="aiMix" data-v="name" ${off}><ha-icon icon="mdi:lightbulb-outline"></ha-icon>${esc(t.aiName)}</button></div>
      <div role="status">${w.busy ? `<p class="muted">${esc(t.aiBusy)}</p>` : w.msg ? `<div class="warn">${esc(w.msg)}</div>` : w.text ? `<div><p class="aitext">${esc(w.text)}</p><p class="muted" style="margin:4px 0">${esc(t.aiBy)}</p>${w.done ? `<div class="okmsg">${esc(t.aiDone)}</div>` : `<div class="row">${take}</div>`}</div>` : ""}</div></div>`;
  }
  _aiKey() { const s = this._s; return `${this._curKey()} ${(s.shares || s.mix?.shares || []).join(",")}`; }
  async _aiMixGo(kind) {
    const s = this._s, t = this._t, key = this._aiKey(), mine = { key, kind, busy: true };
    if (s.aiMix?.busy) return;
    s.aiMix = mine;
    this._render();
    let r;
    try { r = await this._ws("ai_mix", { kind, ids: s.selected, shares: s.shares || s.mix.shares, language: this._lang.slice(0, 2) }); } catch (err) { this._failed(err); r = {}; }
    if (s.aiMix !== mine) return;
    s.aiMix = { key, kind, text: r.text || "", msg: r.text ? "" : t.aiFailed };
    this._render();
  }
  async _aiTake() {
    const s = this._s, w = s.aiMix;
    if (!w?.text || w.key !== this._aiKey()) return;
    await this._saveMix(s.selected, { [w.kind === "name" ? "name" : "note"]: w.text }, s.shares, this._amount());
    w.done = true;
    this._render();
  }

  async _aiAction(a, el) {
    const s = this._s;
    if (a === "aiSay") this._aiSayGo();
    else if (a === "aiMix") this._aiMixGo(el.dataset.v);
    else if (a === "aiTake") this._aiTake();
    else if (a === "aiOn" || a === "aiOff") {
      const id = a === "aiOn" ? this.shadowRoot.getElementById("aipick").value : "";
      try { s.data.ai = await this._ws("set_ai", { entity_id: id }); } catch (err) { this._failed(err); }
      this._render();
    }
  }
};
