// Sharing a mix, QR codes, reading a shared mix.
import { esc } from "./common.js";
import { MIX_CODE, qrMaker, qrPicture, qrReader, qrText } from "./qr-code.js";

export const SharePart = (Base) => class extends Base {
  async _exportList(what) {
    const s = this._s, t = this._t, shelf = what === "shelf";
    try {
      const r = await this._ws(shelf ? "shelf_export" : "tobaccos_export");
      this._saveFile(JSON.stringify(r.tobaccos, null, 1), `mixmaker-${shelf ? "shelf" : "tobaccos"}-${new Date().toLocaleDateString("sv-SE")}.json`, "application/json");
      s.impMsg = t[shelf ? "shelfExpDone" : "expDone"].replace("{n}", r.tobaccos.length);
    } catch (err) { s.impMsg = `${t.expErr}: ${err?.message || ""}`; }
    this._render();
  }

  // the note only goes along when it is ticked; that counts for the text, the code and the QR picture
  async _shareNote(on) {
    const s = this._s, x = s.sharing;
    if (!x) return;
    s.shNote = on;
    await this._share(x.key, x);
    if (x.qr && s.sharing && s.sharing !== x) await this._qrMake(x.qr.kind);
  }

  async _share(key, again = null) {
    const s = this._s, t = this._t;
    const m = (s.data.mixes || []).find((x) => x.key === key);
    const cur = key === this._curKey();
    const ids = cur ? [...s.selected] : m ? m.ids : [];
    if (ids.length < 2) return;
    const shares = cur ? (s.shares || (s.mix && s.mix.shares)) : m?.shares;
    const total = cur ? this._amount() : m?.total_g;
    const payload = { ids, lang: this._lang, name: m?.name || "", note: s.shNote ? m?.note || "" : "" };
    if (shares && shares.length === ids.length) payload.shares = shares;
    if (total) payload.total_g = Number(total);
    try { const r = await this._ws("mix_share", payload); s.sharing = { ...r, key, note: m?.note || "", name: payload.name, labels: ids.map((i) => this._label(i)) }; s.shMsg = ""; } catch (err) { s.sharing = null; s.shMsg = `${t.shErr}: ${err?.message || ""}`; }
    this._render();
    if (!again) window.scrollTo(0, 0); // the card with the text is on top of the page
  }

  _shareCard() {
    const s = this._s, t = this._t, x = s.sharing;
    if (!x) return "";
    return `<div class="card"><h2>${esc(t.shTitle)}</h2><textarea class="shbox" readonly id="shout">${esc(x.text)}</textarea>
      <p class="muted" style="margin:4px 0">${esc(s.shMsg || t.shHint)}</p>
      ${x.note ? `<label class="muted shnote"><input type="checkbox" id="shnote" ${s.shNote ? "checked" : ""}> <span>${esc(t.shNote)}<br><small>„${esc(x.note)}“</small></span></label>` : ""}
      ${this._qrBox(x)}
      <div class="row"><button class="btn ${x.qr ? "sec" : ""}" data-a="shCopyText"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.shCopyText)}</button>
        <button class="btn sec" data-a="shCopyCode"><ha-icon icon="mdi:code-tags"></ha-icon>${esc(t.shCopyCode)}</button>
        ${x.qr ? "" : `<button class="btn sec" data-a="qrMake" data-v="link"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.qrMake)}</button>`}
        <button class="btn sec" data-a="shDownload"><ha-icon icon="mdi:download"></ha-icon>${esc(t.shDownload)}</button>
        <button class="btn sec" data-a="shClose"><ha-icon icon="mdi:close"></ha-icon>${esc(t.shClose)}</button></div></div>`;
  }

  // the QR code as a picture with the name of the mix (or the tobaccos) below it
  async _qrMake(kind) {
    const s = this._s, x = s.sharing;
    if (!x) return;
    try {
      const make = await qrMaker(this._static);
      try { await document.fonts?.load("600 40px Outfit"); } catch { /* any other font does as well */ }
      const text = kind === "code" ? x.qr_code : x.qr_link, title = x.name ? [x.name] : x.labels;
      // with the logo only if it can be read again
      let canvas = text.length > 700 ? null : qrPicture(make, text, title);
      if (canvas) {
        try {
          const read = await qrReader(this._static), w = canvas.width, img = canvas.getContext("2d").getImageData(0, 0, w, w);
          if (read(img.data, w, w)?.data !== text) canvas = null;
        } catch { canvas = null; }
      }
      canvas ||= qrPicture(make, text, title, false);
      x.qr = { kind, url: canvas.toDataURL("image/png"), blob: await new Promise((ok) => canvas.toBlob(ok, "image/png")) };
      s.shMsg = "";
    } catch { s.shMsg = this._t.qrErr; }
    this._render();
  }

  _qrFile(x) { return new File([x.qr.blob], `${this._fileName(x.name)}.png`, { type: "image/png" }); }
  _canShare(x) { try { return !!navigator.canShare?.({ files: [this._qrFile(x)] }); } catch { return false; } }

  _qrBox(x) {
    if (!x.qr) return "";
    const t = this._t, kind = (v, label) => `<button class="chip pick ${x.qr.kind === v ? "on" : ""}" role="radio" aria-checked="${x.qr.kind === v}" data-a="qrMake" data-v="${v}">${esc(label)}</button>`;
    return `<div class="qrbox"><div class="row" role="radiogroup" aria-label="${esc(t.qrMake)}">${kind("link", t.qrLink)}${kind("code", t.qrCode)}</div>
      <p class="muted">${esc(x.qr.kind === "link" ? t.qrLinkHint : t.qrCodeHint)}</p>
      <img src="${x.qr.url}" alt="${esc(`${t.qrMake} ${x.name || x.labels.join(", ")}`)}">
      <div class="row">${this._canShare(x) ? `<button class="btn" data-a="qrShare"><ha-icon icon="mdi:share-variant-outline"></ha-icon>${esc(t.qrShare)}</button>` : ""}
        <button class="btn ${this._canShare(x) ? "sec" : ""}" data-a="qrSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.qrSave)}</button></div>
      <p class="muted">${esc(t.qrTip)}</p></div>`;
  }

  async _qrOut(share) {
    const x = this._s.sharing;
    if (!x?.qr) return;
    if (!share) { this._saveFile(x.qr.blob, `${this._fileName(x.name)}.png`, "image/png"); return; }
    try { await navigator.share({ files: [this._qrFile(x)] }); } catch { /* closed by the user */ }
  }

  // ---- reading a QR code: a photo, a saved picture or the camera; it stays on this device ----
  _scanned(text) {
    const s = this._s, code = String(text || "").match(MIX_CODE);
    if (!code) { s.shPrev = null; s.shMsg = this._t[text ? "scanOther" : "scanNone"]; this._render(); return; }
    this._shRead(code[0]);
  }

  async _scanFile(file) {
    if (!file) return;
    const s = this._s, url = URL.createObjectURL(file), img = new Image();
    s.sharing = null; s.shPrev = null; s.shMsg = this._t.scanBusy; this._render();
    try {
      const read = await qrReader(this._static);
      img.src = url;
      await img.decode();
      this._scanned(qrText(read, img, img.naturalWidth, img.naturalHeight, [1000, 1600, 700, 2400]));
    } catch { this._scanned(""); } finally { URL.revokeObjectURL(url); }
  }

  async _scanLive() {
    const s = this._s, t = this._t;
    this._scanStop?.();
    let stream = null, timer = 0;
    try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }); } catch { s.sharing = null; s.shMsg = t.scanCam; this._render(); return; }
    // outside the component: drawing the page anew must not stop the camera
    const box = document.createElement("div"), video = document.createElement("video"), hint = document.createElement("p"), close = document.createElement("button");
    box.style.cssText = "position:fixed;inset:0;z-index:1000;background:#000;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:16px;font:500 17px Outfit,sans-serif";
    video.style.cssText = "max-width:100%;max-height:70vh;border-radius:24px"; video.playsInline = true; video.muted = true; video.srcObject = stream;
    hint.textContent = t.scanHint; hint.style.margin = "0";
    close.textContent = t.cancel; close.style.cssText = "border:0;border-radius:999px;padding:14px 28px;font:inherit;background:#EBC06E;color:#2A1B3D";
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", t.scanLive);
    box.append(video, hint, close);
    const key = (e) => { if (e.key === "Escape") this._scanStop?.(); };
    this._scanStop = () => { clearTimeout(timer); document.removeEventListener("keydown", key); for (const x of stream.getTracks()) x.stop(); box.remove(); this._scanStop = null; };
    close.addEventListener("click", () => this._scanStop?.());
    document.addEventListener("keydown", key);
    document.body.append(box);
    close.focus();
    try {
      const read = await qrReader(this._static);
      await video.play();
      const look = () => {
        if (!this._scanStop) return;
        const text = video.videoWidth ? qrText(read, video, video.videoWidth, video.videoHeight, [900]) : "";
        if (text) { this._scanStop(); s.sharing = null; this._scanned(text); return; }
        timer = setTimeout(look, 180);
      };
      look();
    } catch { this._scanStop?.(); s.shMsg = t.scanCam; this._render(); }
  }

  async _copy(text) {
    const s = this._s, t = this._t;
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch { ok = false; }
    if (!ok) {
      // no clipboard without HTTPS: the old way over a text field
      const box = document.createElement("textarea");
      box.value = text; box.style.cssText = "position:fixed;top:0;left:0;opacity:0";
      this.shadowRoot.append(box); box.select();
      try { ok = document.execCommand("copy"); } catch { ok = false; }
      box.remove();
    }
    s.shMsg = ok ? t.shCopied : "";
    if (s.tab === "bag") s.slMsg = s.shMsg;
    this._render();
  }

  _fileName(name) { return (name || "mix").replace(/[^\p{L}\p{N}_-]+/gu, "-").slice(0, 40) || "mix"; }

  _download(x) {
    this._saveFile(x.text + "\n", `${this._fileName(x.name)}.mixmaker.txt`, "text/plain");
  }

  _saveFile(text, name, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  _importCard() {
    const s = this._s, t = this._t, p = s.shPrev;
    let preview = "";
    if (p) {
      const rows = p.items.map((i) => `<div class="statrow"><span class="n">${esc(`${i.brand} ${i.name}`.trim())}</span><span class="muted">${i.share == null ? "" : esc(i.share + " %")} · ${esc(i.id ? t.shKnown : t.shNew)}</span></div>`).join("");
      const head = `${p.name ? `<b>${esc(p.name)}</b>` : ""}${p.total_g ? ` <span class="muted">${esc(p.total_g)} ${esc(t.g)}</span>` : ""}`;
      preview = `<div class="why" style="margin-top:8px">${head}${rows}${p.note ? `<div class="muted">${esc(p.note)}</div>` : ""}
        ${p.unknown ? `<p class="muted">${esc(p.unknown === 1 ? t.unk1 : t.shUnknown.replace("{n}", p.unknown))}</p>` : ""}
        <div class="row"><button class="btn" data-a="shSave" data-v="${p.unknown ? "add" : ""}"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(p.unknown ? t.shSaveAdd : t.shSave)}</button>
          <button class="btn sec" data-a="shCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
    }
    return `<div class="card"><h2>${esc(t.shImportTitle)}</h2><p class="muted" style="margin:4px 0">${esc(t.shImportHint)}</p>
      <textarea class="shbox" id="shin" maxlength="6000">${esc(s.shText)}</textarea>
      <div class="row" style="margin-top:6px"><button class="btn" data-a="shRead"><ha-icon icon="mdi:text-search"></ha-icon>${esc(t.shRead)}</button>
        <button class="btn sec" data-a="shPick"><ha-icon icon="mdi:file-upload-outline"></ha-icon>${esc(t.shFile)}</button>
        <button class="btn sec" data-a="scanPick"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.scanPick)}</button>
        ${window.isSecureContext && navigator.mediaDevices?.getUserMedia ? `<button class="btn sec" data-a="scanLive"><ha-icon icon="mdi:qrcode-scan"></ha-icon>${esc(t.scanLive)}</button>` : ""}</div>
      <input type="file" id="scanfile" accept="image/*" hidden>
      <input type="file" id="shfile" accept=".txt,.mixmaker,text/plain" hidden>
      ${s.shMsg && !s.sharing ? `<p class="${s.shMsg.startsWith(t.shDone) ? "okmsg" : "warn"}" id="shmsg" role="status"><span>${esc(s.shMsg)}</span>${s.shMsg.startsWith(t.shDone) && s.shKey ? `<button class="btn" data-a="openMix" data-k="${esc(s.shKey)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button>` : ""}</p>` : ""}${preview}</div>`;
  }

  async _shFile(file) {
    if (!file || file.size > 20000) return;
    this._s.shText = await file.text();
    this._shRead(this._s.shText);
  }

  async _shRead(text) {
    const s = this._s, t = this._t;
    s.shText = text ?? this.shadowRoot.getElementById("shin")?.value ?? s.shText;
    s.shPrev = null; s.shMsg = "";
    try { s.shPrev = await this._ws("mix_decode", { text: s.shText }); } catch { s.shMsg = t.shBad; }
    this._render();
    // what was read is below the field: bring its buttons into view
    this.shadowRoot.querySelector("[data-a=shSave]")?.scrollIntoView({ block: "center" });
  }

  async _shSave(addUnknown) {
    const s = this._s, t = this._t;
    try {
      const r = await this._ws("mix_import", { text: s.shText, add_unknown: !!addUnknown });
      s.shKey = r.mix.key;
      const name = s.shPrev?.name;
      s.shPrev = null; s.shText = ""; s.shMsg = r.kept === "same" ? t.shSame.replace("{x}", this._mixName(r.mix)) : `${r.kept === "beside" ? t.shBeside : t.shDone}${name ? (this._lang === "de" ? ` „${name}“` : ` “${name}”`) : ""}`;
      await this._load();
    } catch (err) { s.shMsg = `${t.shErr}: ${err?.message || ""}`; }
    this._render();
    this.shadowRoot.getElementById("shmsg")?.scrollIntoView({ block: "center" });
  }
};
