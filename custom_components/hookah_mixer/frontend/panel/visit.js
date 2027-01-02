// Two shelves, one mix: what a friend brought along, for this evening only. And the own list for a friend.
import { esc } from "./common.js";
import { hasCamera } from "./scanner.js";

const LIST_CODE = /mxs1\.[A-Za-z0-9_-]{8,}/;
const QR_MOST = 800; // characters in one picture, so that every phone reads it from a screen
const FILE_MOST = 60000;

export const VisitPart = (Base) => class extends Base {
  _vt() { return (this._s.vt ||= { pre: [], name: "", text: "", q: "", msg: "", list: null, qr: [], gone: null }); }
  _vtName() { return this._s.data.visit?.name || this._t.vtSomebody; }
  _usable(x) { return !!x && (x.owned || !!x.brought); } // there tonight, on whichever shelf
  _vtMark(x) { return x?.brought ? `<div class="vtm"><ha-icon icon="mdi:account-arrow-left-outline"></ha-icon>${esc(this._t.vtBrings.replace("{x}", this._vtName()))}</div>` : ""; }
  _vtTheirs() { return this._s.data.tobaccos.some((x) => x.brought); }
  _vtBoth() { return this._s.vtBoth !== false && this._vtTheirs(); }

  // in the mixer: who is here, and in a mix who puts in what
  _vtLine() {
    const v = this._s.data.visit, t = this._t;
    return v ? `<button class="link rdline" id="vtline" data-a="moreItem" data-v="visit">${esc((v.ids.length === 1 ? t.vtHere1 : t.vtHere).replace("{x}", this._vtName()).replace("{n}", v.ids.length))}</button>` : "";
  }
  _vtWho(ids, grams) {
    const t = this._t, part = (list) => list.map((i) => `${this._label(ids[i])}${grams ? ` ${this._num(grams[i])} ${t.g}` : ""}`).join(", ");
    const all = ids.map((_, i) => i), theirs = all.filter((i) => this._by[ids[i]]?.brought), own = all.filter((i) => !theirs.includes(i));
    if (!theirs.length) return "";
    return `<div class="why vtwho" id="vtwho">${own.length ? `<div><b>${esc(t.vtYou)}</b> ${esc(part(own))}</div>` : ""}<div><b>${esc(this._vtName())}</b> ${esc(part(theirs))}</div></div>`;
  }
  _vtSwitch() {
    const t = this._t;
    return this._vtTheirs() ? `<label class="muted" style="display:block;margin-top:8px"><input type="checkbox" id="vtboth" ${this._vtBoth() ? "checked" : ""}> ${esc(t.vtEach)}</label>` : "";
  }

  async _vtAsk(type, data = {}) {
    try {
      const r = await this._ws(type, data);
      await this._load();
      return r;
    } catch (err) { this._failed(err); return null; }
  }

  // ---- reading the list of a friend: first a preview, nothing is taken over yet ----
  _vtScanned(text) {
    const s = this._s, here = s.tab === "visit", list = LIST_CODE.test(text || "");
    if (!here && !list) return false;
    if (!here) this._goTo("visit");
    s.shMsg = "";
    if (list || /mxm1\./.test(text || "")) this._vtRead(text);
    else { this._vt().msg = this._t[text ? "vtOther" : "scanNone"]; this._render(); }
    return true;
  }
  async _vtRead(text) {
    const v = this._vt(), t = this._t;
    v.msg = ""; this._s.shMsg = "";
    try {
      this._vtPut((await this._ws("visit_read", { text })).items);
      v.text = "";
    } catch { v.msg = t.vtBad; }
    this._render();
    this._goShow("vtpre");
  }
  _vtPut(items) {
    const v = this._vt(), same = (x) => (x.id || `${x.brand} ${x.name}`.trim().toLowerCase());
    const there = new Set([...v.pre.map(same), ...(this._s.data.visit?.ids || [])]);
    for (const x of items) if (!there.has(same(x))) { there.add(same(x)); v.pre.push({ ...x, on: true, aromas: x.notes.map((n) => this._noteName(n)).join(", ") }); }
    if (!v.pre.length) v.msg = this._t.vtAllHere;
  }
  async _vtFile(file) {
    if (!file) return;
    if (file.size > FILE_MOST) { this._vt().msg = this._t.vtBad; this._render(); return; }
    this._vtRead(await file.text());
  }

  // ---- the own list: only what is ticked, and only these three things about it ----
  _vtOwn() { return this._s.data.tobaccos.filter((x) => x.owned); }
  async _vtCode(ids) { return (await this._ws("visit_list", { ids })).code; }
  async _vtText() {
    const ids = this._vt().list, lines = ids.map((id) => { const x = this._by[id], notes = x.notes.map((n) => this._noteName(n)).join(", "); return `${this._label(id)}${notes ? ` (${notes})` : ""}`; });
    return `${lines.join("\n")}\n${await this._vtCode(ids)}`;
  }
  // a long list becomes several pictures; each one is a list of its own
  async _vtParts(ids) {
    const code = await this._vtCode(ids);
    if (code.length <= QR_MOST || ids.length < 2) return [code];
    const half = Math.ceil(ids.length / 2);
    return [...(await this._vtParts(ids.slice(0, half))), ...(await this._vtParts(ids.slice(half)))];
  }
  async _vtQr() {
    const v = this._vt(), t = this._t, s = this._s;
    try {
      const parts = await this._vtParts(v.list), out = [];
      for (const [i, code] of parts.entries()) {
        const title = parts.length > 1 ? `${t.vtList} ${i + 1}/${parts.length}` : t.vtList;
        out.push({ title, url: (await this._qrCanvas(code, [title], true)).toDataURL("image/png") });
      }
      v.qr = out; s.shMsg = "";
    } catch { v.qr = []; s.shMsg = t.qrErr; }
    this._render();
    this._goShow("vtqr");
  }

  async _visitAction(a, el) {
    const s = this._s, t = this._t, v = this._vt(), id = el.dataset.id, i = Number(el.dataset.i), val = (k) => this.shadowRoot.getElementById(k)?.value.trim() || "";
    if (a === "vtRead") { if (val("vttext")) this._vtRead(val("vttext")); }
    else if (a === "vtFile") this.shadowRoot.getElementById("vtfile")?.click();
    else if (a === "vtKnown") { const x = this._by[id]; this._vtPut([{ id, brand: x.brand, name: x.name, notes: x.notes, owned: x.owned }]); v.q = ""; this._render(); }
    else if (a === "vtNew") {
      if (!val("vtname")) return;
      const text = `${val("vtbrand")} ${val("vtname")}`.trim(), found = s.data.tobaccos.find((x) => this._label(x.id).toLowerCase() === text.toLowerCase());
      if (found) this._vtPut([{ id: found.id, brand: found.brand, name: found.name, notes: found.notes, owned: found.owned }]);
      else { this._vtPut([{ brand: val("vtbrand"), name: val("vtname"), notes: [], base: "" }]); const x = v.pre.at(-1); if (x && x.name === val("vtname")) x.aromas = val("vtaromas"); }
      v.q = ""; for (const k of ["vtbrand", "vtname", "vtaromas"]) this.shadowRoot.getElementById(k).value = "";
      this._render(); this._goShow("vtpre");
    }
    else if (a === "vtCancel") { v.pre = []; this._render(); }
    else if (a === "vtTake") {
      const items = v.pre.filter((x) => x.on).map((x) => (x.id ? { id: x.id } : { brand: x.brand, name: x.name, aromas: x.aromas, base: x.base || "" }));
      if (!items.length) return;
      if (await this._vtAsk("visit_add", { items, ...(v.name || !s.data.visit ? { name: v.name } : {}) })) { Object.assign(v, { pre: [], name: "", gone: null, msg: "" }); this._render(); window.scrollTo(0, 0); }
    }
    else if (a === "vtOut") this._vtAsk("visit_remove", { tobacco_id: id });
    else if (a === "vtMix") { s.vtBoth = true; this._clearMix(); this._goTo("mix"); this._match(true); }
    else if (a === "vtEnd") { const r = await this._vtAsk("visit_end"); if (r) { v.gone = r.before; v.pre = []; this._render(); window.scrollTo(0, 0); } }
    else if (a === "vtBack") {
      const { items, name, until } = v.gone;
      if (await this._vtAsk("visit_add", { items, name, ...(new Date(until) > new Date() ? { until } : {}) })) { v.gone = null; this._render(); }
    }
    else if (a === "vtList") { v.list = v.list ? null : this._vtOwn().map((x) => x.id); v.qr = []; s.shMsg = ""; this._render(); }
    else if (a === "vtAll") { v.list = v.list.length ? [] : this._vtOwn().map((x) => x.id); v.qr = []; this._render(); }
    else if (a === "vtQr") this._vtQr();
    else if (a === "vtCopy") this._copy(await this._vtText());
    else if (a === "vtSave") this._saveFile(`${await this._vtText()}\n`, `${this._fileName(t.vtList)}.mixmaker.txt`, "text/plain");
    else if (a === "vtDrop") { v.pre.splice(i, 1); this._render(); }
  }
  _visitInput(el) {
    const v = this._vt();
    if (el.id === "vtq") { v.q = el.value; this._render("vtq"); }
    else if (el.id === "vttext") v.text = el.value;
    else if (el.id === "vtwhoin") v.name = el.value;
    else if (el.dataset.f === "aromas") v.pre[Number(el.dataset.i)].aromas = el.value;
  }
  _visitChange(el) {
    const s = this._s, v = this._vt();
    if (el.id === "vtboth") { s.vtBoth = el.checked; this._render(); }
    else if (el.id === "vtfile") this._vtFile(el.files?.[0]);
    else if (el.id === "vtwho2") this._vtAsk("visit_set", { name: el.value.trim() });
    else if (el.id === "vtuntil") { const d = new Date(el.value); if (Number.isNaN(d.getTime())) this._render(); else this._vtAsk("visit_set", { until: d.toISOString() }).then((r) => { if (!r) this._load(); }); }
    else if (el.dataset.f === "on") { v.pre[Number(el.dataset.i)].on = el.checked; this._render(); }
    else if (el.dataset.f === "list") { v.list = this._vtOwn().map((x) => x.id).filter((id) => (id === el.dataset.id ? el.checked : v.list.includes(id))); v.qr = []; this._render(); }
  }

  _vtNow() {
    const s = this._s, t = this._t, now = s.data.visit, v = this._vt();
    if (!now) return v.gone ? `<div class="okmsg" id="vtgone" role="status"><span>${esc(t.vtEnded)}</span><button class="btn sec" data-a="vtBack"><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button></div>` : "";
    const d = new Date(now.until), two = (n) => String(n).padStart(2, "0"), local = `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}T${two(d.getHours())}:${two(d.getMinutes())}`;
    const rows = now.ids.map((id) => this._by[id]).filter(Boolean).map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(x.name)}</div>${this._brandLine(x)}${this._chips(x.notes)}${x.notes.length ? "" : `<div class="warn">${esc(t.notesMissing)}</div>`}${x.brought ? "" : `<div class="muted">${esc(t.vtBothHave)}</div>`}</div>
      <button class="drop" data-a="vtOut" data-id="${esc(x.id)}" aria-label="${esc(`${t.rdRemove}: ${this._label(x.id)}`)}" title="${esc(t.rdRemove)}"><ha-icon icon="mdi:close"></ha-icon></button></div>`).join("");
    return `<div class="card" id="vtnow"><h2>${esc((now.ids.length === 1 ? t.vtHere1 : t.vtHere).replace("{x}", this._vtName()).replace("{n}", now.ids.length))}</h2>
      <div class="row" style="margin-top:12px"><button class="btn big" data-a="vtMix"><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.vtMix)}</button></div>
      <label class="setrow"><span>${esc(t.vtWho)}<small>${esc(t.vtWhoHint)}</small></span><input type="text" id="vtwho2" maxlength="30" value="${esc(now.name)}" style="width:130px"></label>
      <label class="setrow gzday"><span>${esc(t.vtUntil)}<small>${esc(t.vtUntilHint)}</small></span><input type="datetime-local" id="vtuntil" value="${local}"></label>
      ${rows}<div class="row" style="margin-top:12px"><button class="btn sec" data-a="vtEnd"><ha-icon icon="mdi:door-open"></ha-icon>${esc(t.vtEnd)}</button></div></div>`;
  }
  _vtPreview() {
    const s = this._s, t = this._t, v = this._vt(), n = v.pre.filter((x) => x.on).length;
    if (!v.pre.length) return "";
    const rows = v.pre.map((x, i) => `<div class="vtrow"><label><input type="checkbox" data-a="vtField" data-f="on" data-i="${i}" ${x.on ? "checked" : ""}><span><b>${esc(`${x.brand} ${x.name}`.trim())}</b><small>${esc(x.owned ? t.vtBothHave : x.id ? x.aromas || t.notesMissing : t.vtUnknown)}</small></span></label>
      ${x.id ? "" : `<input type="text" class="full" data-a="vtField" data-f="aromas" data-i="${i}" id="vta-${i}" maxlength="300" value="${esc(x.aromas)}" placeholder="${esc(t.vtAromas)}" aria-label="${esc(`${t.vtAromas} ${x.name}`)}">`}</div>`).join("");
    return `<div class="card" id="vtpre"><h2>${esc(t.vtLook)}</h2><p class="muted" style="margin:4px 0">${esc(t.vtLookHint)}</p>${rows}
      ${s.data.visit ? "" : `<label class="setrow"><span>${esc(t.vtWho)}<small>${esc(t.vtWhoHint)}</small></span><input type="text" id="vtwhoin" maxlength="30" value="${esc(v.name)}" style="width:130px"></label>`}
      <div class="row"><button class="btn" data-a="vtTake" ${n ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc((n === 1 ? t.vtTake1 : t.vtTake).replace("{n}", n))}</button><button class="btn sec" data-a="vtCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }
  _vtListCard() {
    const s = this._s, t = this._t, v = this._vt(), own = this._vtOwn();
    if (!v.list) return `<div class="card"><h2>${esc(t.vtMine)}</h2><p class="muted" style="margin:4px 0">${esc(t.vtMineHint)}</p><div class="row"><button class="btn sec" data-a="vtList" ${own.length ? "" : "disabled"}><ha-icon icon="mdi:format-list-checks"></ha-icon>${esc(t.vtMake)}</button></div></div>`;
    const off = v.list.length ? "" : "disabled";
    const rows = own.map((x) => `<div class="vtrow"><label><input type="checkbox" data-a="vtField" data-f="list" data-id="${esc(x.id)}" ${v.list.includes(x.id) ? "checked" : ""}><span><b>${esc(this._label(x.id))}</b><small>${esc(x.notes.map((n) => this._noteName(n)).join(", "))}</small></span></label></div>`).join("");
    const qr = v.qr.length ? `<div class="qrbox" id="vtqr"><p class="muted">${esc(v.qr.length > 1 ? t.vtQrMany.replace("{n}", v.qr.length) : t.vtQrHint)}</p>${v.qr.map((q) => `<img src="${q.url}" alt="${esc(q.title)}">`).join("")}</div>` : "";
    return `<div class="card" id="vtlist"><div class="row sp"><h2>${esc(t.vtMine)}</h2><button class="btn sec" data-a="vtList"><ha-icon icon="mdi:close"></ha-icon>${esc(t.exClose)}</button></div><p class="muted" style="margin:4px 0">${esc(t.vtInside)}</p>
      <div class="row"><button class="btn" data-a="vtQr" ${off}><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.vtQrBtn)}</button><button class="btn sec" data-a="vtCopy" ${off}><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.shCopyText)}</button><button class="btn sec" data-a="vtSave" ${off}><ha-icon icon="mdi:download"></ha-icon>${esc(t.shDownload)}</button></div>
      ${s.shMsg ? `<p role="status"><b>${esc(s.shMsg)}</b></p>` : ""}${qr}
      <div class="row sp" style="margin-top:8px"><span class="muted">${esc(t.vtChosen.replace("{n}", v.list.length).replace("{m}", own.length))}</span><button class="link" data-a="vtAll">${esc(v.list.length ? t.vtNone : t.vtAll)}</button></div>${rows}</div>`;
  }
  _renderVisit() {
    const s = this._s, t = this._t, v = this._vt(), q = v.q.trim().toLowerCase(), there = new Set([...v.pre.map((x) => x.id), ...(s.data.visit?.ids || [])]);
    const hits = q.length > 1 ? s.data.tobaccos.filter((x) => !there.has(x.id) && q.split(/\s+/).every((w) => this._hay(x).includes(w))).slice(0, 6) : [];
    const say = v.msg || (v.list ? "" : s.shMsg);
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreVisit)}</h1><p class="sub">${esc(t.vtIntro)}</p></div>${this._vtNow()}${this._vtPreview()}
      <div class="card" id="vtin"><h2>${esc(s.data.visit ? t.vtMore : t.vtWhat)}</h2><p class="muted" style="margin:4px 0">${esc(t.vtReadHint)}</p>
        <textarea class="shbox" id="vttext" maxlength="${FILE_MOST}" aria-label="${esc(t.vtPaste)}" placeholder="${esc(t.vtPaste)}">${esc(v.text)}</textarea>
        <div class="row" style="margin-top:6px"><button class="btn sec" data-a="vtRead"><ha-icon icon="mdi:text-search"></ha-icon>${esc(t.shRead)}</button><button class="btn sec" data-a="vtFile"><ha-icon icon="mdi:file-upload-outline"></ha-icon>${esc(t.shFile)}</button>
          <button class="btn sec" data-a="scanPick"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.scanPick)}</button>${hasCamera() ? `<button class="btn sec" data-a="scanLive"><ha-icon icon="mdi:qrcode-scan"></ha-icon>${esc(t.scanLive)}</button>` : ""}</div>
        <input type="file" id="scanfile" accept="image/*" hidden><input type="file" id="vtfile" accept=".txt,.json,text/plain,application/json" hidden>
        ${say ? `<p class="warn" id="vtmsg" role="status">${esc(say)}</p>` : ""}
        <h3>${esc(t.vtHand)}</h3><input type="text" class="full" id="vtq" value="${esc(v.q)}" placeholder="${esc(t.pkSearch)}" aria-label="${esc(t.pkSearch)}">
        ${hits.map((x) => `<div class="statrow"><span class="n">${esc(this._label(x.id))}</span><button class="btn sec" data-a="vtKnown" data-id="${esc(x.id)}" aria-label="${esc(`${t.add}: ${this._label(x.id)}`)}"><ha-icon icon="mdi:plus"></ha-icon></button></div>`).join("")}${q.length > 1 && !hits.length ? `<p class="muted">${esc(t.vtNoHit)}</p>` : ""}
        <div class="vtnew"><input type="text" id="vtbrand" maxlength="60" placeholder="${esc(t.brand)}" aria-label="${esc(t.brand)}"><input type="text" id="vtname" maxlength="80" placeholder="${esc(t.name)}" aria-label="${esc(t.name)}"><input type="text" id="vtaromas" maxlength="300" placeholder="${esc(t.vtAromas)}" aria-label="${esc(t.vtAromas)}"><button class="btn sec" data-a="vtNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button></div></div>
      ${this._vtListCard()}<p class="muted">${esc(t.vtFoot)}</p>`;
  }
};
