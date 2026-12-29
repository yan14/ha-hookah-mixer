// The page "More", settings and backup.
import { ICON, esc } from "./common.js";
import { bowlSvg } from "./drawing.js";

export const MorePart = (Base) => class extends Base {
  _back() {
    return `<button class="btn sec back" data-a="more"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(this._t.moreBack)}</button>`;
  }

  // the "More" page: its own page with grouped entries, like the More page of Larder
  _renderMore() {
    const t = this._t;
    const row = (id, label) => `<button class="mrow" data-a="moreItem" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}<ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
    return `<div class="ptitle"><h1>${esc(t.tabMore)}</h1></div><div class="card mgroup"><h3>${esc(t.moreGroupSmoke)}</h3>${row("timer", t.moreTimer)}${row("evening", t.moreEvening)}${row("boxes", t.moreBoxes)}</div><div class="card mgroup"><h3>${esc(t.moreGroupEval)}</h3>${row("stats", t.moreStats)}${row("year", t.moreYear)}${row("shopping", t.moreShopping)}${row("bag", t.moreBag)}</div>
      <div class="card mgroup"><h3>${esc(t.moreGroupHa)}</h3>${row("home", t.moreHome)}</div>
      <div class="card mgroup"><h3>${esc(t.moreGroupSetup)}</h3>${row("settings", t.setTitle)}${row("guests", t.moreGuests)}${row("blocked", t.bl_never)}${row("kinds", t.moreKinds)}${row("view", t.moreView)}${row("profiles", t.moreProfiles)}${row("templates", t.moreTemplates)}${row("backup", t.moreBackup)}</div>`;
  }

  // ---- backup and restore ----
  async _bkSave() {
    const s = this._s;
    try {
      const r = await this._ws("backup_export");
      const day = new Date().toLocaleDateString("sv-SE");
      this._saveFile(JSON.stringify(r.backup, null, 1), `mixmaker-backup-${day}.json`, "application/json");
    } catch { s.bk = { msg: this._t.errorLoad }; this._render(); }
  }

  async _bkFile(file) {
    if (!file) return;
    const s = this._s, t = this._t;
    if (file.size > 3500000) { s.bk = { msg: t.bkBig }; this._render(); return; }
    let backup;
    try { backup = JSON.parse(await file.text()); } catch { s.bk = { msg: `${file.name}: ${t.bkBad}` }; this._render(); return; }
    try { s.bk = { backup, prev: await this._ws("backup_preview", { backup }) }; }
    catch { s.bk = { msg: `${file.name}: ${Number(backup?.version) > 1 ? t.bkNewer : t.bkBad}` }; }
    this._render();
  }

  async _bkRestore() {
    const s = this._s, t = this._t, backup = s.bk?.backup;
    if (!backup || !window.confirm(t.bkAsk)) return;
    try {
      await this._ws("backup_restore", { backup, confirm: true });
      s.bk = { msg: t.bkDone };
      // nothing on the screen may point to data that is gone
      Object.assign(s, { vd: null, varKey: "", cmp: "", gd: null, selected: [], shares: null, mix: null, template: "", usedTemplate: "", base: null, mixTob: [], subs: {}, sharing: null, dd: {}, dOpen: {}, dMore: {}, smoked: "", took: null, bxPut: null, bxNote: null, bxEdit: null, tin: null, editing: null, stats: null, hist: null, td: null, bag: null, bagRes: null, why: null });
      await this._load();
      this._fixRounds();
    } catch (err) { s.bk = { msg: `${t.bkErr}: ${err?.message || ""}` }; }
    this._render();
  }

  _renderBackup() {
    const s = this._s, t = this._t, b = s.bk, p = b?.prev;
    const keys = ["shelf", "custom", "overrides", "mixes", "diary", "guests", "templates", "heads", "plans", "bag", "boxes", "opinions", "blocked", "extras", "events"];
    const prev = p ? `<div class="why" style="margin-top:10px"><b>${p.created ? `${esc(t.bkFrom)} ${esc(this._date(p.created))}` : esc(t.bkFile)}</b>${p.app_version ? ` <span class="muted">Mixmaker ${esc(p.app_version)}</span>` : ""}
        <div class="bkrow muted"><span></span><span>${esc(t.bkNow)}</span><span>${esc(t.bkFile)}</span></div>
        ${keys.map((k) => `<div class="bkrow"><span>${esc(t["bk_" + k])}</span><span class="muted">${esc(p.now[k])}</span><b>${esc(p.file[k] ?? t.bkStays)}</b></div>`).join("")}
        <div class="warn" style="margin-top:10px">${esc(t.bkWarn)}</div>
        <div class="row" style="margin-top:10px"><button class="btn danger" data-a="bkGo"><ha-icon icon="mdi:backup-restore"></ha-icon>${esc(t.bkGo)}</button>
          <button class="btn sec" data-a="bkSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.bkSave)}</button>
          <button class="btn sec" data-a="bkCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>` : "";
    return `${this._back()}<div class="card"><h2>${esc(t.moreBackup)}</h2><p class="muted">${esc(t.bkIntro)}</p>
      <h3>${esc(t.bkSaveTitle)}</h3><div class="row"><button class="btn" data-a="bkSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.bkSave)}</button></div>
      <h3 style="margin-top:16px">${esc(t.bkRestoreTitle)}</h3><p class="muted">${esc(t.bkRestoreHint)}</p>
      <div class="row"><button class="btn sec" data-a="bkPick"><ha-icon icon="mdi:file-upload-outline"></ha-icon>${esc(t.bkPick)}</button></div>
      <input type="file" id="bkfile" accept=".json,application/json" hidden>
      ${b?.msg ? `<p><b>${esc(b.msg)}</b></p>` : ""}${prev}</div>`;
  }

  // ---- how the mixer looks ----
  async _setView(v) {
    const s = this._s, before = s.data.mixer_view;
    s.data.mixer_view = v; s.viewMsg = "";
    this._render();
    try { await this._ws("set_view", { view: v }); } catch { s.data.mixer_view = before; s.viewMsg = this._t.viewErr; this._render(); }
  }

  // the values that used to be only at the source of the shelf; they are still there as well
  _renderSettings() {
    const t = this._t, L = this._s.data.larder;
    const num = (id, label, top, v, hint) => `<label class="setrow"><span>${esc(label)}${hint ? `<small>${esc(hint)}</small>` : ""}</span><span class="row" style="flex-wrap:nowrap"><input type="number" id="${id}" min="1" max="${top}" step="1" style="width:76px" value="${esc(v)}"> ${esc(t.g)}</span></label>`;
    const row = (id, label) => `<button class="mrow" data-a="moreItem" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}<ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
    return `${this._back()}<div class="card"><h2>${esc(t.setTitle)}</h2><p class="muted">${esc(t.setIntro)}</p>${num("lowg", t.lowSet, 1000, L.low_g, "")}${num("packg", t.packSet, 5000, L.pack_g, t.packHint)}</div>
      <div class="card mgroup"><h3>${esc(t.setMore)}</h3>${row("view", t.moreView)}${row("guests", t.moreGuests)}${row("profiles", t.moreProfiles)}</div>${this._aiCard()}`;
  }
  _renderView() {
    const s = this._s, t = this._t, colors = ["#F7A325", "#F3D32B", "#35C4A3"];
    const pic = (v) => (v === "bowl" ? `<span class="vpic">${bowlSvg(colors, [60, 30, 10], null, 92)}</span>`
      : `<span class="vpic" style="background:radial-gradient(circle at 30% 40%,${colors[0]},transparent 60%),radial-gradient(circle at 80% 20%,${colors[1]},transparent 55%),radial-gradient(circle at 70% 85%,${colors[2]},transparent 50%)"><b>${esc(this._num(8.7))}</b></span>`);
    return `${this._back()}<div class="card"><h2>${esc(t.moreView)}</h2><p class="muted">${esc(t.viewIntro)}</p>${s.viewMsg ? `<div class="warn">${esc(s.viewMsg)}</div>` : ""}
      <div class="views" role="radiogroup" aria-label="${esc(t.moreView)}">${["smoke", "bowl"].map((v) => `<button class="view ${s.data.mixer_view === v ? "on" : ""}" role="radio" aria-checked="${s.data.mixer_view === v}" data-a="setView" data-v="${v}">${pic(v)}<span><strong>${esc(t["view_" + v])}</strong><br>${esc(t["viewDesc_" + v])}</span></button>`).join("")}</div></div>`;
  }
};
