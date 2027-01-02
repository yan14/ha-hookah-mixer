// The menu for guests: chosen mixes with flavours and strength, on this device, on the guest's phone or on paper.
import { esc } from "./common.js";
import { newPage, textLine, wrap } from "./print.js";

const OPEN = "mixmaker_menu"; // the menu comes back after the page was loaded again
const HOLD = 1500; // ms: long enough that nobody leaves it by accident
const MOST = 12;

const CSS = `
:host { all:initial; }
* { box-sizing:border-box; }
.all { position:fixed; inset:0; z-index:1000; overflow:auto; background:#1A1026; color:#F4EEFA; font:400 18px/1.45 Outfit, system-ui, sans-serif; display:flex; flex-direction:column; padding:calc(24px + env(safe-area-inset-top)) 22px calc(18px + env(safe-area-inset-bottom)); }
.glow { position:fixed; inset:-60px; filter:blur(60px); opacity:.35; pointer-events:none; background:radial-gradient(circle at 20% 15%, #F7A325 0, transparent 36%), radial-gradient(circle at 85% 20%, #CB3A80 0, transparent 34%), radial-gradient(circle at 65% 85%, #35C4A3 0, transparent 34%); }
.in { position:relative; width:100%; max-width:980px; margin:0 auto; flex:1; display:flex; flex-direction:column; }
.mid { flex:1; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; gap:14px; }
h1 { font-size:clamp(34px, 6vw, 56px); line-height:1.08; font-weight:600; letter-spacing:-1px; margin:0; overflow-wrap:anywhere; } h2 { font-size:26px; font-weight:600; margin:0; } p { margin:0; } .soft { color:#C9BDD8; font-size:16px; }
.list { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 280px), 1fr)); gap:14px; margin:24px 0; padding:0; list-style:none; } .list li { display:flex; }
.mix { flex:1; min-height:112px; display:grid; grid-template-columns:auto 1fr; gap:4px 16px; align-content:center; text-align:left; border:0; border-radius:26px; padding:18px 20px; background:#2A1D3F; color:inherit; font:inherit; cursor:pointer; }
.mix .no { grid-row:1 / span 3; align-self:center; width:52px; height:52px; border-radius:50%; display:grid; place-items:center; font-size:22px; font-weight:600; color:#1A1026; } .mix b { font-size:21px; font-weight:600; line-height:1.2; overflow-wrap:anywhere; } .mix span { font-size:16px; }
.btns { display:flex; flex-wrap:wrap; gap:12px; justify-content:center; } button { -webkit-tap-highlight-color:transparent; touch-action:manipulation; }
.btn { min-height:56px; border:0; border-radius:999px; padding:12px 34px; font:600 18px Outfit, system-ui, sans-serif; background:#EBC06E; color:#2A1B3D; cursor:pointer; } .btn.sec { background:#3A2B52; color:#F4EEFA; }
.btn:disabled { opacity:.45; cursor:default; }
.stars { display:flex; justify-content:center; gap:clamp(2px, 1.5vw, 14px); } .star { width:clamp(54px, 15vw, 84px); height:clamp(60px, 15vw, 88px); border:0; border-radius:18px; background:none; color:#C9BDD8; font:400 clamp(46px, 13vw, 72px)/1 system-ui, sans-serif; padding:0; cursor:pointer; } .star.on { color:#EBC06E; }
.word { min-height:52px; border:2px solid #5A4778; border-radius:999px; padding:10px 22px; background:none; color:#F4EEFA; font:500 17px Outfit, system-ui, sans-serif; cursor:pointer; } .word.on { background:#EBC06E; border-color:#EBC06E; color:#2A1B3D; }
.word:disabled { opacity:.4; cursor:default; } .guess { gap:10px; max-width:760px; }
.solution { list-style:none; margin:0; padding:0; display:grid; gap:10px; text-align:left; } .solution li { display:grid; grid-template-columns:18px minmax(90px, auto) 1fr; gap:14px; align-items:center; } .solution i { width:18px; height:18px; border-radius:50%; } .solution b { font-size:22px; font-weight:600; }
.end { position:relative; overflow:hidden; align-self:center; min-height:48px; border:0; border-radius:999px; padding:10px 24px; background:#2A1D3F; color:#C9BDD8; font:500 15px Outfit, system-ui, sans-serif; user-select:none; -webkit-user-select:none; -webkit-touch-callout:none; touch-action:none; cursor:pointer; }
.end i { position:absolute; inset:0; background:#EBC06E; opacity:.4; transform:scaleX(0); transform-origin:left; } .end.on i { transform:scaleX(1); transition:transform ${HOLD}ms linear; } .end span { position:relative; }
button:focus-visible { outline:3px solid #EBC06E; outline-offset:3px; }
@media (prefers-reduced-motion: reduce) { .end.on i { transition:none; } }
`;

export const MenuPart = (Base) => class extends Base {
  _mn() { return this._s.data.menu; }
  _mnFlavours(m, most = 4) { return m.notes.slice(0, most).map((n) => this._noteName(n)).join(", "); }
  // what guests read: a name of your own, else the flavours, never the tobaccos
  _mnTitle(m) { return m.name || m.notes.slice(0, 2).map((n) => this._noteName(n)).join(" + ") || this._t.mnNoName; }
  _mnShownAs(id) { return this._mn().shown.find((x) => x.id === id); }
  _mnSub(m) { return [m.name || m.notes.length > 2 ? this._mnFlavours(m) : "", m.strength ? this._t[`str_${m.strength}`] : ""].filter(Boolean).join(" · "); }

  // ---- change it ----
  async _mnSave(change) {
    const s = this._s, { title, items, card } = { ...this._mn(), ...change };
    s.mnQr = null; s.mnMsg = "";
    try { s.data.menu = (await this._ws("menu_save", { title, card, items })).menu; } catch (err) { this._failed(err); }
    this._render();
  }
  _mnBlocked(ids) { return (this._s.data.blocked || []).some((b) => b.ids.every((id) => ids.includes(id)) && (b.pair || b.ids.length === ids.length)); }
  _mnSame(a, b) { return this._mixKey(a.ids) === this._mixKey(b.ids) && a.ids.every((id, i) => Math.abs(a.shares[i] - b.shares[b.ids.indexOf(id)]) < 0.6); }
  // what can be put on it: saved mixes, the planned evening, and new ones
  _mnOffers() {
    const s = this._s, t = this._t, even = (ids) => ids.map(() => Math.round(1000 / ids.length) / 10), good = (x) => x.ids.every((id) => this._by[id]) && !this._mnBlocked(x.ids) && !this._mn().items.some((i) => this._mnSame(i, x));
    const saved = (s.data.mixes || []).filter((m) => !m.suggested).sort((a, b) => b.favorite - a.favorite || b.rating - a.rating).map((m) => ({ ids: m.ids, shares: m.shares?.length === m.ids.length ? m.shares : even(m.ids), name: m.name || "" }));
    const plan = this._evening().bowls.map((b) => ({ ids: b.ids, shares: b.shares, name: "" }));
    return [["saved", t.tabMixes, saved], ["plan", t.moreEvening, plan], ["new", t.mnNewOnes, s.mnNew || []]].map(([id, label, list]) => [id, label, list.filter(good)]).filter(([, , list]) => list.length);
  }
  async _mnMake() {
    const s = this._s;
    if (s.mnBusy) return;
    s.mnBusy = true; this._render();
    try {
      const r = await this._ws("evening", { bowls: 3, total_g: Number(s.data.bowl_g) || 20, course: "any", size: s.size, ...this._wishes() });
      s.mnNew = r.bowls.map((b) => ({ ids: b.ids, shares: b.shares, name: "" }));
      if (!r.bowls.length) s.mnMsg = this._t.evNone;
    } catch (err) { this._failed(err); }
    s.mnBusy = false;
    this._render();
  }

  // ---- the wishes of the guests ----
  _mnWishes() {
    const out = new Map();
    for (const w of this._mn()?.wished || []) out.set(w.item, (out.get(w.item) || 0) + 1);
    return [...out].map(([id, n]) => ({ id, n, item: this._mn().items.find((i) => i.id === id), shown: this._mnShownAs(id) })).filter((w) => w.item && w.shown);
  }
  _wishedCard() {
    const t = this._t, list = this._mnWishes();
    if (!list.length) return "";
    return `<div class="card" id="wished"><h2>${esc(t.mnWished)}</h2>${list.map((w) => `<div class="statrow wrapit"><span class="n"><b>${esc(this._mnTitle(w.shown))}</b>${w.n > 1 ? ` <span class="muted">${esc(t.mnTimes.replace("{n}", w.n))}</span>` : ""}</span>
      <span class="row"><button class="btn" data-a="mnOpen" data-id="${esc(w.id)}"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.tabMix)}</button><button class="btn sec" data-a="mnDone" data-id="${esc(w.id)}"><ha-icon icon="mdi:check"></ha-icon>${esc(t.mnDone)}</button></span></div>`).join("")}</div>`;
  }
  _wishedLine() {
    const n = this._mn()?.wished?.length || 0;
    return n ? `<button class="link rdline" data-a="moreItem" data-v="menu">${esc(n === 1 ? this._t.mnLine1 : this._t.mnLine.replace("{n}", n))}</button>` : "";
  }

  // ---- show it on this device ----
  // ``of``: a session guests are asked about, else the menu
  _mnShow(of = null) {
    if (this._mnBox || !(of?.ts || of?.guess || this._mn()?.shown.length)) return;
    this._mnOf = of;
    const host = this._mnBox = document.createElement("div"), root = host.attachShadow({ mode: "open" }), style = document.createElement("style");
    style.textContent = CSS;
    root.append(style);
    document.body.append(host);
    this._mnKeep();
    this._mnGuard();
    navigator.wakeLock?.request("screen").then((lock) => { if (this._mnBox === host) this._mnAwake = lock; else lock.release(); }).catch(() => {});
    this._mnScreen("ask");
  }
  _mnKeep() { try { sessionStorage.setItem(OPEN, this._mnOf ? JSON.stringify(this._mnOf) : "1"); } catch { /* then it does not come back by itself */ } }
  // Back must not leave the menu
  _mnGuard() { if (this._views?.length) history.pushState({ ...(history.state || {}), mixmaker: { i: this._views.length - 1, view: this._viewKey() } }, ""); }
  _mnClose(back = true) {
    if (!this._mnBox) return;
    clearTimeout(this._mnTimer);
    this._mnBox.remove(); this._mnBox = null; this._mnOf = null;
    this._mnAwake?.release().catch(() => {}); this._mnAwake = null;
    if (!back) return;
    try { sessionStorage.removeItem(OPEN); } catch { /* it was not kept */ }
    if (this._views?.length) { this._skipPop = (this._skipPop || 0) + 1; history.back(); }
    this._load();
  }
  _mnMaybe() { try { const of = JSON.parse(sessionStorage.getItem(OPEN)); if (of) this._mnShow(of === 1 ? null : of); } catch { /* nothing to come back to */ } }

  // one screen after the other: the question, the list, "wished"; every guest starts with the question
  _mnScreen(what, m = null) {
    const t = this._t, root = this._mnBox?.shadowRoot;
    if (!root) return;
    clearTimeout(this._mnTimer);
    const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids.filter((k) => k != null && k !== "")); return n; };
    const btn = (text, act, cls = "btn") => el("button", { type: "button", className: cls, textContent: text, onclick: act });
    const of = this._mnOf, title = of?.guess ? t.guTitle : of ? t.gsTitle : this._mn().title || t.mnTitle, mid = (...kids) => el("div", { className: "mid" }, ...kids), body = [];
    if (what === "ask") body.push(mid(el("h1", { textContent: title }), el("h2", { textContent: t.mnAge }), el("div", { className: "btns" }, btn(t.mnYes, () => this._mnScreen(of ? "rate" : "list")), btn(t.mnNo, () => this._mnScreen("stop"), "btn sec")), el("p", { className: "soft", textContent: t.mnHarm })));
    else if (what === "stop") body.push(mid(el("h1", { textContent: title }), el("h2", { textContent: of ? t.gsAdults : t.mnAdults }), btn(t.mnBack, () => this._mnScreen("ask"), "btn sec")));
    else if (what === "done") body.push(mid(el("p", { className: "soft", textContent: t.mnNumber.replace("{n}", m.no) }), el("h1", { textContent: this._mnTitle(m) }), el("h2", { textContent: m.sent ? t.mnSent : t.mnTell }), btn(t.mnNext, () => this._mnScreen("ask"))));
    else if (of?.guess) body.push(...this._guScreen(what, el, btn, mid));
    else if (of) body.push(...this._gsScreen(what, el, btn, mid));
    else {
      const list = el("ol", { className: "list" });
      this._mn().shown.forEach((x, i) => {
        const no = el("span", { className: "no", textContent: String(i + 1) });
        no.style.background = this._noteColor(x.notes[0]) || "#EBC06E";
        list.append(el("li", {}, el("button", { type: "button", className: "mix", onclick: () => this._mnWish(x, i + 1) }, no, el("b", { textContent: this._mnTitle(x) }), x.name || x.notes.length > 2 ? el("span", { textContent: this._mnFlavours(x) }) : null, x.strength ? el("span", { className: "soft", textContent: t[`str_${x.strength}`] }) : null)));
      });
      body.push(el("h1", { textContent: title }), el("p", { className: "soft", textContent: t.mnTap }), list, el("p", { className: "soft", style: "margin:auto 0 16px", textContent: t.mnHarm }));
    }
    // what only the host should do has to be held, so that nobody does it by accident
    const held = (text, act, more = "") => {
      const end = el("button", { type: "button", className: `end ${more}` }, el("i"), el("span", { textContent: text }));
      let hold = 0;
      const down = () => { if (hold) return; end.classList.add("on"); hold = setTimeout(act, HOLD); }, up = () => { clearTimeout(hold); hold = 0; end.classList.remove("on"); };
    for (const [k, run] of [["pointerdown", down], ["pointerup", up], ["pointerleave", up], ["pointercancel", up], ["blur", up], ["contextmenu", (e) => e.preventDefault()], ["keydown", (e) => { if (e.key === "Enter" || e.key === " ") down(); }], ["keyup", up]]) end.addEventListener(k, run);
      return end;
    };
    const foot = el("div", { className: "btns" }, of?.guess && of.rounds && what !== "solution" && what !== "rate" ? held(t.guSolve, () => this._mnScreen("solution"), "solve") : null, held(t.mnEnd, () => this._mnClose(), "leave"));
    root.querySelector(".all")?.remove();
    const all = el("div", { className: "all" }, el("div", { className: "glow" }), el("div", { className: "in" }, ...body, foot));
    all.setAttribute("role", "dialog"); all.setAttribute("aria-label", title);
    root.append(all);
    root.querySelector(what === "list" ? ".mix" : what === "rate" ? ".star, .word" : ".btn")?.focus({ preventScroll: true });
    // the next guest sees neither the list nor what the last one wished for
    if (what !== "ask") this._mnTimer = setTimeout(() => this._mnScreen("ask"), what === "list" || what === "rate" || what === "solution" ? 180e3 : 12e3);
  }
  async _mnWish(x, no) {
    if (this._mnSending) return;
    this._mnSending = true;
    let sent = false;
    try { this._s.data.menu = (await this._ws("menu_wish", { item: x.id })).menu; sent = true; } catch { /* then the guest says the number */ }
    this._mnSending = false;
    this._mnScreen("done", { ...x, no, sent });
  }

  // ---- on the guest's phone ----
  async _mnQr() {
    const s = this._s, m = this._mn(), title = m.title || this._t.mnTitle;
    if (!m.link) return;
    try {
      const canvas = await this._qrCanvas(m.link, [title], true);
      s.mnQr = { link: m.link, url: canvas.toDataURL("image/png"), blob: await new Promise((ok) => canvas.toBlob(ok, "image/png")) };
      s.mnMsg = "";
    } catch { s.mnQr = null; s.mnMsg = this._t.mnQrErr; }
    this._render();
    this.shadowRoot.getElementById("mnqr")?.scrollIntoView({ block: "nearest" });
  }

  // ---- on paper ----
  _mnPages() {
    const t = this._t, m = this._mn(), W = 210, H = 297, left = 22, room = W - 2 * left, page = newPage(W, H), small = m.shown.length > 8 ? 0.82 : 1;
    let y = 34;
    for (const line of wrap(page, m.title || t.mnTitle, room, 12, 600, 2)) { textLine(page, line, left, y, room, 12, 600); y += 14; }
    y += 6;
    m.shown.forEach((x, i) => {
      textLine(page, `${i + 1}`, left, y, 14, 8 * small, 600);
      textLine(page, this._mnTitle(x), left + 16, y, room - 16, 7 * small, 600);
      const sub = this._mnSub(x);
      if (sub) textLine(page, sub, left + 16, y + 6.5 * small, room - 16, 4.6 * small);
      y += 22 * small;
    });
    textLine(page, t.mnPaper, left, H - 18, room, 3.6);
    return [page];
  }
  async _mnOut(how) {
    try { await Promise.all([document.fonts?.load("600 40px Outfit"), document.fonts?.load("400 40px Outfit")]); } catch { /* any other font does as well */ }
    await this._pagesOut(this._mnPages(), this._mn().title || this._t.mnTitle, how);
  }

  _menuAction(a, el) {
    const s = this._s, m = this._mn(), id = el.dataset.id, i = m.items.findIndex((x) => x.id === id);
    if (a === "mnAdd") { const x = this._mnOffers().find(([k]) => k === el.dataset.v)?.[2][Number(el.dataset.i)]; if (x && m.items.length < MOST) this._mnSave({ items: [...m.items, x] }); }
    else if (a === "mnDel") this._mnSave({ items: m.items.filter((x) => x.id !== id) });
    else if (a === "mnUp" && i > 0) { const items = [...m.items]; items.splice(i - 1, 0, ...items.splice(i, 1)); this._mnSave({ items }); }
    else if (a === "mnAll") { s.mnAll = !s.mnAll; this._render(); }
    else if (a === "mnMake") this._mnMake();
    else if (a === "mnShow") this._mnShow();
    else if (a === "mnQr") this._mnQr();
    else if (a === "mnOut") this._mnOut(el.dataset.v);
    else if (a === "mnQrSave" && s.mnQr) this._saveFile(s.mnQr.blob, `${this._fileName(m.title || this._t.mnTitle)}.png`, "image/png");
    else if (a === "mnOpen" && i >= 0) {
      const x = m.items[i];
      Object.assign(s, { locks: null, vd: null, varKey: "", selected: [...x.ids], shares: [...x.shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, base: null });
      this._refresh();
      window.scrollTo(0, 0);
    }
    else if (a === "mnDone") this._ws("menu_wish_done", { item: id }).then((r) => { s.data.menu = r.menu; this._render(); }).catch((err) => this._failed(err));
  }
  _menuChange(el) {
    const m = this._mn(), v = el.value?.trim() ?? "";
    if (el.id === "mntitle") this._mnSave({ title: v });
    else if (el.id === "mncard") this._mnSave({ card: el.checked });
    else if (el.id.startsWith("mnn-")) this._mnSave({ items: m.items.map((x) => (x.id === el.id.slice(4) ? { ...x, name: v } : x)) });
  }

  _renderMenu() {
    const s = this._s, t = this._t, m = this._mn(), full = m.items.length >= MOST;
    const rows = m.items.map((x, i) => {
      const shown = this._mnShownAs(x.id), at = `data-id="${esc(x.id)}"`, flat = shown ? { ...shown, name: "" } : null, label = shown ? this._mnTitle(shown) : x.name || t.mnNoName;
      return `<li class="mnrow"><div class="row"><input type="text" class="grow" id="mnn-${esc(x.id)}" maxlength="40" value="${esc(x.name)}" placeholder="${esc(flat ? this._mnTitle(flat) : "")}" aria-label="${esc(`${t.mnName} ${i + 1}`)}">
        ${i ? `<button class="btn sec" data-a="mnUp" ${at} aria-label="${esc(`${label}: ${t.mnUp}`)}" title="${esc(t.mnUp)}"><ha-icon icon="mdi:arrow-up"></ha-icon></button>` : ""}<button class="btn sec" data-a="mnDel" ${at} aria-label="${esc(`${label}: ${t.rdRemove}`)}" title="${esc(t.rdRemove)}"><ha-icon icon="mdi:close"></ha-icon></button></div>
        ${shown ? `<span class="muted">${esc([this._mnFlavours(shown), shown.strength ? t[`str_${shown.strength}`] : t.mnNoStrength].filter(Boolean).join(" · "))}</span>` : `<div class="warn">${esc(t.mnHidden)}</div>`}</li>`;
    }).join("");
    const offers = this._mnOffers().map(([k, label, list]) => `<h3>${esc(label)}</h3>${list.slice(0, s.mnAll || k !== "saved" ? 99 : 6).map((x, i) => `<div class="statrow"><span class="n">${esc(x.name || x.ids.map((id) => this._by[id].name).join(" + "))}</span><button class="btn sec" data-a="mnAdd" data-v="${k}" data-i="${i}" ${full ? "disabled" : ""} aria-label="${esc(`${t.mnPut}: ${x.name || x.ids.map((id) => this._label(id)).join(" + ")}`)}"><ha-icon icon="mdi:plus"></ha-icon></button></div>`).join("")}${k === "saved" && list.length > 6 ? `<button class="link" data-a="mnAll">${esc(s.mnAll ? t.mnFewer : t.fnAll.replace("{n}", list.length))}</button>` : ""}`).join("");
    const off = m.shown.length ? "" : "disabled";
    const qr = s.mnQr && s.mnQr.link === m.link ? `<div class="qrbox" id="mnqr"><p class="muted">${esc(t.mnQrHint)}</p><img src="${s.mnQr.url}" alt="${esc(t.mnQrBtn)}"><div class="row"><button class="btn sec" data-a="mnQrSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.qrSave)}</button></div>${m.link.length > 900 ? `<p class="muted">${esc(t.mnQrBig)}</p>` : ""}</div>` : "";
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreMenu)}</h1><p class="sub">${esc(t.mnIntro)}</p></div>${this._wishedCard()}
      <div class="card"><label class="tmwhat"><span>${esc(t.mnHead)}</span><input type="text" class="full" id="mntitle" maxlength="40" value="${esc(m.title)}" placeholder="${esc(t.mnTitle)}"></label>
        ${rows ? `<ol class="mnlist">${rows}</ol><p class="muted">${esc(t.mnNameHint)}</p>` : `<p class="muted">${esc(t.mnEmpty)}</p>`}</div>
      <div class="card"><h2>${esc(t.mnAddTitle)}</h2>${full ? `<p class="muted">${esc(t.mnFull)}</p>` : ""}${offers}
        <div class="row" style="margin-top:12px"><button class="btn sec" data-a="mnMake" ${s.mnBusy || !s.data.tobaccos.some((x) => this._usable(x)) ? "disabled" : ""}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.mnMake)}</button></div></div>
      <div class="card"><h2>${esc(t.mnUse)}</h2><p class="muted">${esc(t.mnShowHint)}</p><div class="row"><button class="btn" data-a="mnShow" ${off}><ha-icon icon="mdi:tablet"></ha-icon>${esc(t.mnShowBtn)}</button><button class="btn sec" data-a="mnQr" ${off}><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.mnQrBtn)}</button></div>
        ${s.mnMsg ? `<div class="warn" role="alert">${esc(s.mnMsg)}</div>` : ""}${qr}
        <h3>${esc(t.mnPrint)}</h3><div class="row">${this._outButtons("mn", off).replace('class="btn "', 'class="btn sec"')}</div>
        <label class="setrow" style="margin-top:12px"><span>${esc(t.mnCard)}<small>${esc(t.mnCardHint)}</small></span><input type="checkbox" id="mncard" ${m.card ? "checked" : ""}></label></div>${this._gsCard()}`;
  }
};
