// QR codes: made and read on this device.

// ---- QR codes: made and read on this device, the two libraries are only loaded when they are needed ----
export const MIX_CODE = /mxm1\.[A-Za-z0-9_-]{8,3000}/;
const qrLibs = {};
export const qrMaker = (base) => (qrLibs.make ||= import(`${base}/qr/qrcode.js`).then((m) => m.default).catch((err) => { delete qrLibs.make; throw err; }));
export const qrReader = (base) => (qrLibs.read ||= import(`${base}/qr/jsQR.js`).then(() => globalThis.jsQR).catch((err) => { delete qrLibs.read; throw err; }));

// how much of the code may be covered or dirty: more where the logo is in the middle, less for a very long text
export const qrLevel = (text, logo) => (text.length > 700 ? "L" : logo && text.length <= 300 ? "Q" : "M");
// the logo covers this many modules (odd, so it sits exactly in the middle), about 4 % of the code
export const qrLogo = (n) => { const k = Math.round(n * 0.21); return k % 2 ? k : k + 1; };

// the logo of Mixmaker: three colours that mix
function drawLogo(ctx, x, y, size) {
  const u = size / 256, circles = [["#B565C9", 102, 107], ["#3498DB", 154, 107], ["#3FB970", 128, 158]];
  ctx.save();
  ctx.fillStyle = "#1F2937";
  ctx.beginPath();
  ctx.moveTo(x + 56 * u, y);
  for (const [ax, ay, bx, by] of [[256, 0, 256, 256], [256, 256, 0, 256], [0, 256, 0, 0], [0, 0, 256, 0]]) ctx.arcTo(x + ax * u, y + ay * u, x + bx * u, y + by * u, 56 * u);
  ctx.closePath();
  ctx.fill();
  ctx.globalAlpha = 0.78;
  for (const [color, cx, cy] of circles) { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x + cx * u, y + cy * u, 60 * u, 0, 2 * Math.PI); ctx.fill(); }
  ctx.restore();
}

// a picture to pass on: black on white in light and dark, the logo in the middle and the lines of `title` below the code
export function qrPicture(make, text, title, logo = true) {
  const code = make(0, qrLevel(text, logo));
  code.addData(text, "Byte");
  code.make();
  const n = code.getModuleCount(), px = Math.max(5, Math.floor(1000 / (n + 8))), size = px * (n + 8);
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
  const big = title.length === 1, font = big ? `600 ${Math.round(size / 16)}px Outfit, sans-serif` : `500 ${Math.round(size / 24)}px Outfit, sans-serif`;
  const step = Math.round(size / (big ? 13 : 18)), room = size * 0.88, lines = [];
  ctx.font = font;
  const fits = (x) => ctx.measureText(x).width <= room;
  for (const part of title) {
    let line = "";
    for (let word of part.split(/\s+/)) {
      if (line && !fits(`${line} ${word}`)) { lines.push(line); line = ""; }
      while (!fits(word)) { let k = word.length - 1; while (k > 1 && !fits(word.slice(0, k))) k--; lines.push(word.slice(0, k)); word = word.slice(k); }
      line = line ? `${line} ${word}` : word;
    }
    if (line) lines.push(line);
  }
  canvas.width = size;
  canvas.height = size + lines.length * step + Math.round(step * 0.7);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#000000";
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (code.isDark(y, x)) ctx.fillRect((x + 4) * px, (y + 4) * px, px, px);
  if (logo) {
    const k = qrLogo(n), at = (4 + (n - k) / 2) * px;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(at, at, k * px, k * px);
    drawLogo(ctx, at + px * 0.6, at + px * 0.6, (k - 1.2) * px);
    ctx.fillStyle = "#000000";
  }
  ctx.font = font;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  lines.forEach((x, i) => ctx.fillText(x, size / 2, size + (i + 0.35) * step));
  return canvas;
}

// the text of the QR code in a picture (image, video or canvas), "" when there is none
export function qrText(read, source, width, height, sizes) {
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d", { willReadFrequently: true });
  for (const max of sizes) {
    const f = Math.min(1, max / Math.max(width, height)), w = Math.max(1, Math.round(width * f)), h = Math.max(1, Math.round(height * f));
    canvas.width = w; canvas.height = h;
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, w, h);
    ctx.drawImage(source, 0, 0, w, h);
    const found = read(ctx.getImageData(0, 0, w, h).data, w, h);
    if (found?.data) return found.data;
    if (f === 1) break;
  }
  return "";
}
