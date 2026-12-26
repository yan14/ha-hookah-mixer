// The page "Dashboard and phone": how the mix of the day gets out of Mixmaker.
import { esc } from "./common.js";

const BLUEPRINT = "https://github.com/yan14/ha-hookah-mixer/blob/main/blueprints/automation/hookah_mixer/mix_of_the_day.yaml";
const STEP = BLUEPRINT.replace("mix_of_the_day", "session_step");
const ASK = BLUEPRINT.replace("mix_of_the_day", "ask_for_the_mix"), OPEN = BLUEPRINT.replace("mix_of_the_day", "open_for_long");
const SAY = BLUEPRINT.replace("automation/hookah_mixer/mix_of_the_day", "script/hookah_mixer/say_mix");
const YAML = "type: custom:mixmaker-card\nshow: day";

export const HomePart = (Base) => class extends Base {
  // the sensors of Mixmaker as they are called in this Home Assistant
  _sensors() {
    const all = Object.values(this._hass?.entities || {}).filter((x) => x.platform === "hookah_mixer");
    return ["mix_of_the_day", "last_mix", "almost_empty", "open_tobaccos", "session_step", "session_end"].map((key) => {
      const id = all.find((x) => x.translation_key === key)?.entity_id, state = id && this._hass.states?.[id];
      return { key, id, value: state && !key.startsWith("session_") && !["unknown", "unavailable"].includes(state.state) ? state.state : "" };
    });
  }

  _renderHome() {
    const s = this._s, t = this._t, ha = !!this._hass?.panels?.config;
    const steps = (list) => `<ol class="steps">${list.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>`;
    const copy = (text, label) => `<button class="btn sec" data-a="homeCopy" data-v="${esc(text)}" aria-label="${esc(label)}"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(s.shMsg && s.hoCopied === text ? t.shCopied : t.hoCopy)}</button>`;
    const go = (url, icon, label) => (ha ? `<button class="btn" data-a="toHa" data-v="${esc(url)}"><ha-icon icon="${icon}"></ha-icon>${esc(label)}</button>` : "");
    const rows = this._sensors().map((x) => `<div class="item"><div class="main"><div class="t">${esc(t[`ho_${x.key}`])}</div><div class="why">${esc(x.value || t[`hoIs_${x.key}`])}</div>${x.id ? `<code>${esc(x.id)}</code>` : ""}</div>${x.id ? copy(x.id, `${t.hoCopy} ${x.id}`) : ""}</div>`).join("");
    const get = (url, label = t.hoImport) => go(`/config/blueprint/dashboard/import?blueprint_url=${encodeURIComponent(url)}`, "mdi:download", label);
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreHome)}</h1><p class="sub">${esc(t.hoIntro)}</p></div>
      <div class="card"><h2>${esc(t.hoCard)}</h2>${steps([t.hoCard1, t.hoCard2, t.hoCard3])}<p class="muted">${esc(t.hoCardWho)}</p>
        <details ${s.shMsg && s.hoCopied === YAML ? "open" : ""}><summary>${esc(t.hoYaml)}</summary><pre>${esc(YAML)}</pre>${copy(YAML, `${t.hoCopy} YAML`)}</details></div>
      <div class="card"><h2>${esc(t.hoPhone)}</h2><p class="muted">${esc(t.hoPhoneWhat)}</p>${steps([ha ? t.hoPhone1 : t.hoPhone1Demo, t.hoPhone2, t.hoPhone3])}
        ${ha ? `<div class="row">${go(`/config/blueprint/dashboard/import?blueprint_url=${encodeURIComponent(BLUEPRINT)}`, "mdi:download", t.hoImport)}</div>` : ""}</div>
      <div class="card"><h2>${esc(t.hoStep)}</h2><p class="muted">${esc(t.hoStepWhat)}</p>${ha ? `<div class="row">${go(`/config/blueprint/dashboard/import?blueprint_url=${encodeURIComponent(STEP)}`, "mdi:download", t.hoImport)}</div>` : ""}</div>
      <div class="card"><h2>${esc(t.hoAsk)}</h2><p class="muted">${esc(t.hoAskWhat)}</p>${ha ? `<div class="row">${get(ASK)}</div>` : ""}<h3 style="margin-top:14px">${esc(t.hoAlexa)}</h3>${steps([t.hoAlexa1, t.hoAlexa2, t.hoAlexa3])}${ha ? `<div class="row">${get(SAY)}</div>` : ""}</div>
      <div class="card"><h2>${esc(t.hoOpen)}</h2><p class="muted">${esc(t.hoOpenWhat)}</p>${ha ? `<div class="row">${get(OPEN)}</div>` : ""}</div>
      <div class="card"><h2>${esc(t.hoSensors)}</h2><p class="muted">${esc(t.hoSensorsHint)}</p>${rows}
        <p class="muted">${esc(t.hoActions)}</p></div>`;
  }
};
