// Labels for containers: a QR code that opens the container like its NFC tag, or what is inside.
import { esc } from "./common.js";
import { drawQr, newPage, qrReads, textLine, wrap } from "./print.js";
import { qrMaker, qrReader } from "./qr-code.js";

// the same address as a tag of Home Assistant: its app opens the container, Mixmaker reads it with the camera
export const LABEL_URL = "https://www.home-assistant.io/tag/";
const LABEL_LINK = /home-assistant\.io\/tag\/([\w%.-]+)/i, LABEL_TAG = "mixmaker-";

// millimetres: page, first label, columns, rows, label, distance between labels
const sheet = (w, h, cols, rows, left, top, gapX = 0, gapY = 0, page = [210, 297]) => ({ w, h, cols, rows, left, top, gapX, gapY, page });
const roll = (w, h) => sheet(w, h, 1, 1, 0, 0, 0, 0, [w, h]);
export const LABEL_SIZES = {
  a70x36: sheet(70, 36, 3, 8, 0, 4.5),
  a63x38: sheet(63.5, 38.1, 3, 7, 7.25, 15.15, 2.5),
  a99x38: sheet(99.1, 38.1, 2, 7, 4.65, 15.15, 2.5),
  a48x25: sheet(48.5, 25.4, 4, 10, 8, 21.5),
  a38x21: sheet(38.1, 21.2, 5, 13, 4.75, 10.7, 2.5),
  us67x25: sheet(66.7, 25.4, 3, 10, 4.8, 12.7, 3.2, 0, [215.9, 279.4]),
  r62x29: roll(62, 29),
  r50x30: roll(50, 30),
  r40x30: roll(40, 30),
};
const KEEP = "hookah_mixer_labels";

export const LabelsPart = (Base) => class extends Base {
  _labels() {
    const s = this._s;
    if (s.lb) return s.lb;
    s.lb = { size: "a70x36", kind: "code", qr: true, copies: 1, skip: 0, w: 50, h: 30, pick: null };
    try {
      const x = JSON.parse(localStorage.getItem(KEEP) || "{}");
      if (x.size === "own" || LABEL_SIZES[x.size]) s.lb.size = x.size;
      if (["code", "content"].includes(x.kind)) s.lb.kind = x.kind;
      if (x.qr === false) s.lb.qr = false;
      for (const k of ["w", "h"]) if (x[k] >= 15 && x[k] <= 200) s.lb[k] = x[k];
    } catch { /* starts with the usual ones */ }
    return s.lb;
  }
  _lbSheet() { const L = this._labels(); return L.size === "own" ? roll(L.w, L.h) : LABEL_SIZES[L.size]; }
  // what can get a label: the containers, and with their content also the mixes that are ready
  _lbList() {
    const L = this._labels(), boxes = this._s.data.boxes || [];
    return L.kind === "code" ? boxes : [...boxes.filter((b) => b.content), ...this._ready()];
  }
  _lbPicked() { const L = this._labels(); return this._lbList().filter((b) => (L.pick ? L.pick.includes(b.id) : true)); }

  _lbData(b) {
    const L = this._labels(), t = this._t, link = this._isReady(b.id) || (L.kind === "content" && !L.qr) ? "" : `${LABEL_URL}${LABEL_TAG}${b.id}`;
    if (L.kind === "code") return { link, title: b.name, lines: b.place ? [b.place] : [], foot: "" };
    const c = b.content;
    return { link, title: this._boxMix({ ...c, ids: c.ids.map(String) }), lines: c.ids.map((id, i) => `${this._num(c.shares[i], c.shares[i] % 1 ? 1 : 0)} % ${this._label(id)}`), foot: `${this._num(c.grams, c.grams % 1 ? 1 : 0)} ${t.g}, ${this._date(c.ts)}` };
  }

  // one label at x, y; returns where its QR code is
  _lbDraw(page, make, d, x, y, { w, h }) {
    const pad = Math.min(3, Math.max(1.5, h * 0.08)), high = h > w * 1.15 && d.link, inW = w - 2 * pad, inH = h - 2 * pad;
    const side = !d.link ? 0 : high ? Math.min(inW, inH * 0.6) : Math.min(inH, Math.max(inW * (d.lines.length > 1 ? 0.34 : 0.5), Math.min(15, inW * 0.45))), gap = d.link ? 1.5 : 0;
    const spot = d.link ? drawQr(page, make, d.link, high ? x + (w - side) / 2 : x + pad, high ? y + pad : y + (h - side) / 2, side) : null;
    const tx = high ? x + pad : x + pad + side + gap, room = high ? inW : inW - side - gap, top = high ? y + pad + side + gap : y + pad, tall = high ? inH - side - gap : inH;
    // the largest letters with which everything fits; only below 1.9 mm a long line is cut instead
    const wide = ([v, z, weight]) => { page.ctx.font = `${weight} ${z * page.k}px Outfit, sans-serif`; return page.ctx.measureText(v).width > room * page.k; };
    let size = Math.min(5, tall / 3.2), lines, title;
    for (;; size *= 0.93) {
      title = wrap(page, d.title, room, size * 1.25, 600, 2);
      lines = [...title.map((v) => [v, size * 1.25, 600]), ...d.lines.map((v) => [v, size, 400]), ...(d.foot ? [[d.foot, size * 0.85, 400]] : [])];
      const fits = lines.reduce((n, [, z]) => n + z * 1.25, 0) <= tall;
      if ((fits && (size < 1.9 || !lines.some(wide))) || size < 1.3) break;
    }
    let at = top + (tall - lines.reduce((n, [, z]) => n + z * 1.25, 0)) / 2;
    for (const [v, z, weight] of lines) { at += z * 1.25; textLine(page, v, tx, at - z * 0.27, room, z, weight); }
    return spot;
  }

  // the pages with all labels; every code is read back before anything is printed
  async _lbPages(dpi, most = 40) {
    const L = this._labels(), S = this._lbSheet(), per = S.cols * S.rows, make = await qrMaker(this._static), read = await qrReader(this._static), skip = per > 1 ? Math.min(L.skip, per - 1) : 0;
    try { await Promise.all([document.fonts?.load("600 40px Outfit"), document.fonts?.load("400 40px Outfit")]); } catch { /* any other font does as well */ }
    const all = this._lbPicked().flatMap((b) => Array(L.copies).fill(this._lbData(b))), pages = [], seen = new Set();
    for (const [i, d] of all.entries()) {
      const n = i + skip, p = Math.floor(n / per), col = n % per % S.cols, row = Math.floor((n % per) / S.cols);
      if (p >= most) break;
      const page = pages[p] ||= newPage(...S.page, dpi), spot = this._lbDraw(page, make, d, S.left + col * (S.w + S.gapX), S.top + row * (S.h + S.gapY), S);
      if (spot && !seen.has(d.link)) {
        seen.add(d.link);
        if (dpi >= 200 && !qrReads(page, read, spot)) throw new Error("unreadable");
      }
    }
    return pages.filter(Boolean);
  }
  // the rows that are used, otherwise a sheet is mostly white on a phone
  _lbCrop({ canvas, k, h }) {
    const L = this._labels(), S = this._lbSheet(), per = S.cols * S.rows, n = Math.min(per, (per > 1 ? Math.min(L.skip, per - 1) : 0) + this._lbPicked().length * L.copies), bottom = Math.min(h, S.top + Math.ceil(n / S.cols) * (S.h + S.gapY) + S.top), part = document.createElement("canvas");
    part.width = canvas.width; part.height = Math.round(bottom * k);
    part.getContext("2d").drawImage(canvas, 0, 0);
    return part.toDataURL("image/png");
  }
  async _lbPreview() {
    const s = this._s, turn = this._lbTurn = (this._lbTurn || 0) + 1;
    let pic = "";
    try { const [page] = await this._lbPages(110, 1); pic = page ? this._lbCrop(page) : ""; } catch { s.lbMsg = this._t.qrErr; }
    if (turn !== this._lbTurn) return;
    s.lbPic = pic;
    if (s.tab === "labels") this._render();
  }
  async _lbOut(how) {
    const s = this._s, t = this._t;
    if (s.lbBusy) return;
    s.lbBusy = true; s.lbMsg = ""; this._render();
    try { await this._pagesOut(await this._lbPages(300), t.moreLabels, how); } catch (err) { s.lbMsg = err?.message === "unreadable" ? t.lbSmall : t.qrErr; }
    s.lbBusy = false;
    this._render();
  }
  _lbOpen(id = "") {
    const s = this._s, L = this._labels();
    L.pick = id ? [id] : null;
    if (id) L.kind = "code";
    s.lbPic = ""; s.lbMsg = "";
    this._goTo("labels", { bxEdit: null });
    this._lbPreview();
  }
  _lbChanged() {
    const { size, kind, qr, w, h } = this._labels();
    try { localStorage.setItem(KEEP, JSON.stringify({ size, kind, qr, w, h })); } catch { /* storage is optional */ }
    this._s.lbMsg = "";
    this._render();
    this._lbPreview();
  }
  _labelsAction(a, el) {
    const L = this._labels(), id = el.dataset.id;
    if (a === "lbOpen") this._lbOpen(id);
    else if (a === "lbKind") { L.kind = el.dataset.v; L.pick = null; this._lbChanged(); }
    else if (a === "lbPick") { const now = this._lbPicked().map((b) => b.id); L.pick = now.includes(id) ? now.filter((x) => x !== id) : [...now, id]; this._lbChanged(); }
    else if (a === "lbOut") this._lbOut(el.dataset.v);
  }
  _labelsChange(el) {
    const L = this._labels(), v = Number(el.value), clamp = (min, max) => Math.min(max, Math.max(min, Math.round(v) || min));
    if (el.id === "lbsize") { L.size = el.value; L.skip = 0; }
    else if (el.id === "lbqr") L.qr = el.checked;
    else if (el.id === "lbcopies") L.copies = clamp(1, 50);
    else if (el.id === "lbskip") { const S = this._lbSheet(); L.skip = clamp(0, S.cols * S.rows - 1); }
    else if (el.id === "lbw" || el.id === "lbh") L[el.id.slice(2)] = clamp(15, 200);
    this._lbChanged();
  }

  // ---- a label or any other code was read with the camera ----
  _labelBox(text) {
    const tag = decodeURIComponent(String(text || "").match(LABEL_LINK)?.[1] || "");
    return tag ? (this._s.data.boxes || []).find((b) => b.tag === tag || `${LABEL_TAG}${b.id}` === tag) || null : undefined;
  }
  // true when the code was a label
  _labelScanned(text) {
    const s = this._s, box = this._labelBox(text);
    if (box === undefined) return false;
    s.sharing = null; s.shMsg = "";
    if (!box) { this._goTo("boxes", { bxNote: { bad: this._t.lbGone } }); return true; }
    if (s.bxPut && s.tab === "boxes") this._boxFill(box.id); else this._boxOpen(box.id);
    return true;
  }

  _renderLabels() {
    const s = this._s, t = this._t, L = this._labels(), S = this._lbSheet(), per = S.cols * S.rows, list = this._lbList(), on = this._lbPicked(), many = on.length * L.copies, off = !on.length || s.lbBusy ? "disabled" : "";
    const num = (v) => this._num(v, v % 1 ? 1 : 0), kind = (v, label) => `<button class="chip pick ${L.kind === v ? "on" : ""}" data-a="lbKind" data-v="${v}" aria-pressed="${L.kind === v}">${esc(label)}</button>`;
    const size = Object.entries(LABEL_SIZES).map(([k, x]) => `<option value="${k}" ${k === L.size ? "selected" : ""}>${esc(`${num(x.w)} × ${num(x.h)} mm, ${x.cols * x.rows > 1 ? t.lbPer.replace("{n}", x.cols * x.rows) : t.lbRoll}${x.page[0] > 215 ? " (Letter)" : ""}`)}</option>`).join("");
    const pages = Math.ceil((many + (per > 1 ? Math.min(L.skip, per - 1) : 0)) / per);
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreLabels)}</h1><p class="sub">${esc(t.lbIntro)}</p></div>
      <div class="card"><h2>${esc(t.lbWhat)}</h2><div class="row">${kind("code", t.lbCode)}${kind("content", t.lbContent)}</div><p class="muted">${esc(L.kind === "code" ? t.lbCodeHint : t.lbContentHint)}</p>
        ${L.kind === "content" ? `<label class="setrow"><span>${esc(t.lbQr)}</span><input type="checkbox" id="lbqr" ${L.qr ? "checked" : ""}></label>` : ""}
        ${list.length ? `<div class="chips">${list.map((b) => { const sel = on.includes(b); return `<button class="chip pick ${sel ? "on" : ""}" data-a="lbPick" data-id="${esc(b.id)}" aria-pressed="${sel}">${esc(b.name || this._boxMix(b.content))}</button>`; }).join("")}</div>` : `<p class="muted">${esc(L.kind === "code" ? t.lbNoBox : t.lbNoContent)}</p>`}</div>
      <div class="card"><h2>${esc(t.lbPaper)}</h2><label class="setrow"><span>${esc(t.lbSize)}</span><select id="lbsize">${size}<option value="own" ${L.size === "own" ? "selected" : ""}>${esc(t.lbOwn)}</option></select></label>
        ${L.size === "own" ? `<label class="setrow"><span>${esc(t.lbW)}</span><input type="number" id="lbw" min="15" max="200" step="1" inputmode="numeric" value="${L.w}"></label><label class="setrow"><span>${esc(t.lbH)}</span><input type="number" id="lbh" min="15" max="200" step="1" inputmode="numeric" value="${L.h}"></label>` : ""}
        <label class="setrow"><span>${esc(t.lbCopies)}</span><input type="number" id="lbcopies" min="1" max="50" step="1" inputmode="numeric" value="${L.copies}"></label>
        ${per > 1 ? `<label class="setrow"><span>${esc(t.lbSkip)}<small>${esc(t.lbSkipHint)}</small></span><input type="number" id="lbskip" min="0" max="${per - 1}" step="1" inputmode="numeric" value="${L.skip}"></label>` : ""}</div>
      <div class="card"><h2>${esc(t.lbPreview)}</h2>${on.length && s.lbPic ? `<img class="lbpic" src="${s.lbPic}" alt="${esc(t.lbPreview)}">` : ""}<p class="muted">${esc(on.length ? `${many === 1 ? t.lbN1 : t.lbN.replace("{n}", many)}${pages > 1 ? `, ${t.lbPages.replace("{n}", pages)}` : ""}. ${t.lbReal}` : t.lbNone)}</p>
        ${s.lbMsg ? `<div class="warn" role="alert">${esc(s.lbMsg)}</div>` : ""}<div class="row">${this._outButtons("lb", off)}</div></div>`;
  }
};
