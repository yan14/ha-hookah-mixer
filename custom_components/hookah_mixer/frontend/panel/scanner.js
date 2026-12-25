// The camera: product barcodes are read on this device, by the Home Assistant app, the browser or the reader below.

import { esc } from "./common.js";

// ---- a small reader for EAN-13, EAN-8 and UPC-A ----
const LEFT = ["3211", "2221", "2122", "1411", "1132", "1231", "1114", "1312", "1213", "3112"].map((x) => [...x].map(Number));
const PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"];

export function eanValid(code) {
  if (!/^(\d{8}|\d{12,14})$/.test(code)) return false;
  return [...code].reverse().reduce((sum, d, i) => sum + Number(d) * (i % 2 ? 3 : 1), 0) % 10 === 0;
}

// one digit from four stripes: [digit, true for the mirrored set G], null when nothing is near
function digitOf(runs, at, both) {
  const w = runs.slice(at, at + 4), all = w[0] + w[1] + w[2] + w[3];
  let best = null, off = 1.7;
  for (let d = 0; d < 10; d++) for (const mirrored of both ? [false, true] : [false]) {
    let e = 0;
    for (let i = 0; i < 4; i++) e += Math.abs((w[i] * 7) / all - LEFT[d][mirrored ? 3 - i : i]);
    if (e < off) { off = e; best = [d, mirrored]; }
  }
  return best;
}

const even = (runs, at, n, unit) => runs.slice(at, at + n).every((x) => x > unit * 0.4 && x < unit * 1.9);

// `runs`: widths of the stripes from the left, the odd places are dark
function fromRuns(runs) {
  for (let s = 1; s + 43 <= runs.length; s += 2) {
    for (const half of s + 59 <= runs.length ? [6, 4] : [4]) {
      const stripes = half * 8 + 11, modules = half * 14 + 11;
      let all = 0;
      for (let i = 0; i < stripes; i++) all += runs[s + i];
      const unit = all / modules, mid = s + 3 + half * 4;
      if (runs[s - 1] < unit * 4 || !even(runs, s, 3, unit) || !even(runs, mid, 5, unit) || !even(runs, s + stripes - 3, 3, unit)) continue;
      let code = "", sets = "";
      for (let i = 0; i < half * 2; i++) {
        const right = i >= half, d = digitOf(runs, right ? mid + 5 + (i - half) * 4 : s + 3 + i * 4, half === 6 && !right);
        if (!d) { code = ""; break; }
        code += d[0];
        if (!right) sets += d[1] ? "G" : "L";
      }
      if (half === 6 && code) code = PARITY.includes(sets) ? PARITY.indexOf(sets) + code : "";
      if (code && eanValid(code)) return code;
    }
  }
  return "";
}

// a line of grey values; dark is what is darker than the middle of its surroundings
function fromLine(line) {
  const n = line.length, reach = Math.max(12, Math.round(n / 24)), runs = [];
  let dark = false, from = 0;
  for (let i = 0; i < n; i++) {
    let lo = 255, hi = 0;
    for (let k = Math.max(0, i - reach), end = Math.min(n, i + reach); k < end; k++) { if (line[k] < lo) lo = line[k]; if (line[k] > hi) hi = line[k]; }
    if (hi - lo < 36) { if (dark) { runs.push(i - from); from = i; dark = false; } continue; }
    const mid = (lo + hi) / 2, now = line[i] < mid;
    if (now === dark) continue;
    // the edge lies between two pixels
    const step = line[i] - line[i - 1], edge = i && step ? Math.min(i, Math.max(i - 1, i - 1 + (mid - line[i - 1]) / step)) : i;
    runs.push(edge - from); from = edge; dark = now;
  }
  runs.push(n - from);
  const back = runs.length % 2 ? [...runs].reverse() : [0, ...[...runs].reverse()];
  return fromRuns(runs) || fromRuns(back);
}

// the barcode in the pixels of a picture, "" when there is none; lines across first, then from top to bottom
export function eanText(data, w, h, votes = 2) {
  const seen = {}, grey = (x, y) => { const i = (y * w + x) * 4; return data[i] * 0.3 + data[i + 1] * 0.59 + data[i + 2] * 0.11; };
  for (const [long, wide, at] of [[w, h, grey], [h, w, (a, b) => grey(b, a)]]) {
    for (let k = 0; k < 24; k++) {
      const b = Math.min(wide - 2, Math.max(1, Math.round(wide * (0.5 + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.038))));
      const line = new Float32Array(long);
      for (let a = 0; a < long; a++) line[a] = (at(a, b - 1) + at(a, b) + at(a, b + 1)) / 3;
      const code = fromLine(line);
      if (code && (seen[code] = (seen[code] || 0) + 1) >= votes) return code;
    }
  }
  return "";
}

function readPicture(source, width, height, sizes) {
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d", { willReadFrequently: true });
  for (const max of sizes) {
    const f = Math.min(1, max / Math.max(width, height)), w = Math.max(3, Math.round(width * f)), h = Math.max(3, Math.round(height * f));
    canvas.width = w; canvas.height = h;
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, w, h);
    ctx.drawImage(source, 0, 0, w, h);
    const code = eanText(ctx.getImageData(0, 0, w, h).data, w, h);
    if (code || f === 1) return code;
  }
  return "";
}

// what the browser can do itself (Chrome on Android), else null
async function ownDetector() {
  try {
    const formats = (await globalThis.BarcodeDetector.getSupportedFormats()).filter((x) => ["ean_13", "ean_8", "upc_a"].includes(x));
    return formats.length ? new globalThis.BarcodeDetector({ formats }) : null;
  } catch { return null; }
}

const detect = async (detector, source) => {
  try { return (await detector?.detect(source))?.map((x) => x.rawValue).find(eanValid) || ""; } catch { return ""; }
};

export const hasCamera = () => !!(window.isSecureContext && navigator.mediaDevices?.getUserMedia);

export const ScannerPart = (Base) => class extends Base {
  // ---- the camera in a window of its own; `look(video)` returns the text it found ----
  async _camera(label, hintText, prepare, done, failed) {
    const t = this._t;
    this._scanStop?.();
    let stream = null, timer = 0;
    try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment", width: { ideal: 1280 } }, audio: false }); } catch { failed(); return; }
    // outside the component: drawing the page anew must not stop the camera
    const box = document.createElement("div"), video = document.createElement("video"), hint = document.createElement("p"), close = document.createElement("button");
    box.style.cssText = "position:fixed;inset:0;z-index:1000;background:#000;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:16px;font:500 17px Outfit,sans-serif;text-align:center";
    video.style.cssText = "max-width:100%;max-height:70vh;border-radius:24px"; video.playsInline = true; video.muted = true; video.srcObject = stream;
    hint.textContent = hintText; hint.style.margin = "0";
    close.textContent = t.cancel; close.style.cssText = "border:0;border-radius:999px;padding:14px 28px;font:inherit;background:#EBC06E;color:#2A1B3D";
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", label);
    box.append(video, hint, close);
    const key = (e) => { if (e.key === "Escape") stop(); };
    const stop = () => { clearTimeout(timer); document.removeEventListener("keydown", key); for (const x of stream.getTracks()) x.stop(); box.remove(); if (this._scanStop === stop) this._scanStop = null; };
    this._scanStop = stop;
    close.addEventListener("click", stop);
    document.addEventListener("keydown", key);
    document.body.append(box);
    close.focus();
    try {
      const look = await prepare();
      await video.play();
      const turn = async () => {
        if (this._scanStop !== stop) return;
        const text = video.videoWidth ? await look(video) : "";
        if (this._scanStop !== stop) return;
        if (text) { stop(); done(text); return; }
        timer = setTimeout(turn, 150);
      };
      turn();
    } catch { if (this._scanStop === stop) { stop(); failed(); } }
  }

  // ---- the scanner of the Home Assistant app ----
  _appScanner() {
    const app = this._hass?.auth?.external;
    return app?.config?.hasBarCodeScanner && typeof app._commandHandler === "function" && typeof app.addCommandHandler === "function" ? app : null;
  }

  _appScan(app, done) {
    const t = this._t, before = app._commandHandler;
    this._scanStop?.();
    const end = () => { if (this._scanStop === stop) { this._scanStop = null; app.addCommandHandler(before); } };
    const stop = () => { end(); app.fireMessage({ type: "bar_code/close" }); };
    this._scanStop = stop;
    app.addCommandHandler((msg) => {
      if (this._scanStop === stop && msg?.command === "bar_code/scan_result") {
        const code = String(msg.payload?.rawValue || "").trim();
        if (eanValid(code)) { stop(); done(code); }
        else app.fireMessage({ type: "bar_code/notify", payload: { message: t.eanOther } });
      } else if (this._scanStop === stop && msg?.command === "bar_code/aborted") end();
      return before(msg);
    });
    app.fireMessage({ type: "bar_code/scan", payload: { title: t.eanScan, description: t.eanHint, alternative_option_label: t.eanType } });
  }

  // ---- a product barcode, for the shelf or for the tobacco that is being edited ----
  _eanButtons(target) {
    const t = this._t, app = this._appScanner(), live = app || hasCamera();
    return `${live ? `<button class="btn ${target === "add" ? "" : "sec"}" data-a="eanScan" data-v="${target}"><ha-icon icon="mdi:barcode-scan"></ha-icon>${esc(t.eanScan)}</button>` : ""}
      ${app ? "" : `<button class="btn sec" data-a="eanPhoto" data-v="${target}"><ha-icon icon="mdi:camera-outline"></ha-icon>${esc(t.eanPhoto)}</button><input type="file" id="eanfile" accept="image/*" capture="environment" hidden>`}`;
  }

  _eanScan(target) {
    const t = this._t, app = this._appScanner(), done = (code) => this._eanDone(target, code);
    this._eanSay(target, "");
    if (app) { this._appScan(app, done); return; }
    this._camera(t.eanScan, t.eanHint, async () => {
      const own = await ownDetector();
      return async (video) => (own && (await detect(own, video))) || readPicture(video, video.videoWidth, video.videoHeight, [1280]);
    }, done, () => { this._eanSay(target, t.eanCam); this._render(); });
  }

  async _eanFile(file) {
    if (!file) return;
    const t = this._t, target = this._s.eanFor || "add", url = URL.createObjectURL(file), img = new Image();
    this._eanSay(target, t.scanBusy); this._render();
    let code = "";
    try {
      img.src = url;
      await img.decode();
      code = (await detect(await ownDetector(), img)) || readPicture(img, img.naturalWidth, img.naturalHeight, [1000, 1800, 3000]);
    } catch { /* no picture: said below */ } finally { URL.revokeObjectURL(url); }
    if (code) this._eanDone(target, code);
    else { this._eanSay(target, t.eanNone); this._render(); }
  }

  _eanSay(target, text) { if (target === "add") { this._s.addErr = text; this._s.addMsg = ""; } else if (this._s.editing) this._s.editing.codeErr = text; }

  _eanDone(target, code) {
    const s = this._s;
    this._eanSay(target, "");
    if (target === "add") { this._clearFilters("add"); s.f.add.q = code; }
    else if (s.editing) {
      const have = (s.editing.eans || "").split(/[,;]/).map((x) => x.trim()).filter(Boolean);
      if (!have.includes(code)) s.editing.eans = [...have, code].join(", ");
    }
    this._render();
  }
};
