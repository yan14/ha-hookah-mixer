// Pages to print, made on this device: drawn once, then printed by the browser or saved as a PDF with the exact size.
import { esc } from "./common.js";
import { qrLevel } from "./qr-code.js";

export const PRINT_DPI = 300;
const FONT = "Outfit, sans-serif";

// a white page; everything on it is given in millimetres
export function newPage(w, h, dpi = PRINT_DPI) {
  const canvas = document.createElement("canvas"), k = dpi / 25.4;
  canvas.width = Math.round(w * k);
  canvas.height = Math.round(h * k);
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#000000";
  ctx.textBaseline = "alphabetic";
  return { canvas, ctx, k, w, h };
}

// one line of text, shortened when there is no room; `size` is the height of the letters in millimetres
export function textLine(page, text, x, y, room, size, weight = 400) {
  const { ctx, k } = page;
  ctx.font = `${weight} ${size * k}px ${FONT}`;
  let shown = text;
  if (ctx.measureText(shown).width > room * k) {
    while (shown.length > 1 && ctx.measureText(`${shown}…`).width > room * k) shown = shown.slice(0, -1);
    shown = `${shown.trimEnd()}…`;
  }
  ctx.fillText(shown, x * k, y * k);
}

// words in as many lines as they need
export function wrap(page, text, room, size, weight = 400, most = 9) {
  const { ctx, k } = page, lines = [];
  ctx.font = `${weight} ${size * k}px ${FONT}`;
  for (const word of text.split(/\s+/).filter(Boolean)) {
    const longer = lines.length ? `${lines.at(-1)} ${word}` : word;
    if (lines.length && ctx.measureText(longer).width <= room * k) lines[lines.length - 1] = longer;
    else lines.push(word);
  }
  return lines.length > most ? [...lines.slice(0, most - 1), lines.slice(most - 1).join(" ")] : lines;
}

// a QR code no larger than `side` millimetres with whole pixels per module; returns where it is, for reading it back
export function drawQr(page, make, text, x, y, side) {
  const code = make(0, qrLevel(text, false)), { ctx, k } = page;
  code.addData(text, "Byte");
  code.make();
  const n = code.getModuleCount(), px = Math.max(1, Math.floor((side * k) / (n + 4))), all = px * (n + 4), left = Math.round(x * k + (side * k - all) / 2), top = Math.round(y * k + (side * k - all) / 2);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (code.isDark(r, c)) ctx.fillRect(left + (c + 2) * px, top + (r + 2) * px, px, px);
  return { text, left, top, all };
}

// read it as a phone would: the code with white around it
export function qrReads(page, read, spot) {
  const { ctx } = page, room = Math.round(spot.all * 0.12), size = spot.all + 2 * room, canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const c = canvas.getContext("2d");
  c.fillStyle = "#ffffff";
  c.fillRect(0, 0, size, size);
  c.drawImage(ctx.canvas, spot.left, spot.top, spot.all, spot.all, room, room, spot.all, spot.all);
  return read(c.getImageData(0, 0, size, size).data, size, size)?.data === spot.text;
}

// a PDF with one picture per page, so labels come out in their real size
export async function pdfOf(pages) {
  const enc = new TextEncoder(), parts = [], at = [];
  let length = 0;
  const add = (x) => { const bytes = typeof x === "string" ? enc.encode(x) : x; parts.push(bytes); length += bytes.length; };
  const object = (n, ...body) => { at[n] = length; add(`${n} 0 obj\n`); body.forEach(add); add("\nendobj\n"); };
  add("%PDF-1.4\n%\u00e4\u00f6\u00fc\n");
  object(1, "<< /Type /Catalog /Pages 2 0 R /ViewerPreferences << /PrintScaling /None >> >>");
  object(2, `<< /Type /Pages /Count ${pages.length} /Kids [${pages.map((_, i) => `${3 + i * 3} 0 R`).join(" ")}] >>`);
  for (const [i, { canvas, w, h }] of pages.entries()) {
    const n = 3 + i * 3, pt = (mm) => ((mm * 72) / 25.4).toFixed(3), draw = `q ${pt(w)} 0 0 ${pt(h)} 0 0 cm /P Do Q`;
    const jpeg = new Uint8Array(await (await new Promise((ok) => canvas.toBlob(ok, "image/jpeg", 0.92))).arrayBuffer());
    object(n, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pt(w)} ${pt(h)}] /Resources << /XObject << /P ${n + 2} 0 R >> >> /Contents ${n + 1} 0 R >>`);
    object(n + 1, `<< /Length ${draw.length} >>\nstream\n${draw}\nendstream`);
    object(n + 2, `<< /Type /XObject /Subtype /Image /Width ${canvas.width} /Height ${canvas.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>\nstream\n`, jpeg, "\nendstream");
  }
  const count = 3 + pages.length * 3, start = length;
  add(`xref\n0 ${count}\n0000000000 65535 f \n${at.slice(1).map((x) => `${String(x).padStart(10, "0")} 00000 n \n`).join("")}trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);
  return new Blob(parts, { type: "application/pdf" });
}

// the app of Home Assistant cannot print: there the PDF is the way
export const canPrint = () => typeof window.print === "function" && !/Home ?Assistant/i.test(navigator.userAgent);

export const PrintPart = (Base) => class extends Base {
  // `how`: print, save or share
  async _pagesOut(pages, name, how) {
    if (how === "print") { this._printPages(pages); return; }
    const blob = await pdfOf(pages), file = `${this._fileName(name)}.pdf`;
    if (how === "share") { try { await navigator.share({ files: [new File([blob], file, { type: blob.type })] }); } catch { /* closed by the user */ } return; }
    this._saveFile(blob, file, "application/pdf");
  }
  _canSharePdf() { try { return !!navigator.canShare?.({ files: [new File(["x"], "x.pdf", { type: "application/pdf" })] }); } catch { return false; } }

  // in a frame of its own, so only these pages are printed and not the dashboard
  _printPages(pages) {
    this._printFrame?.remove();
    const frame = this._printFrame = document.createElement("iframe"), { w, h } = pages[0];
    frame.style.cssText = "position:fixed;right:0;bottom:0;width:1px;height:1px;border:0;opacity:0";
    frame.setAttribute("aria-hidden", "true");
    document.body.append(frame);
    const doc = frame.contentDocument, style = doc.createElement("style");
    style.textContent = `@page { size:${w}mm ${h}mm; margin:0; } html, body { margin:0; } img { display:block; width:${w}mm; height:${h}mm; break-after:page; } img:last-child { break-after:auto; }`;
    doc.head.append(style);
    const pics = pages.map(({ canvas }) => { const img = doc.createElement("img"); img.src = canvas.toDataURL("image/png"); doc.body.append(img); return img.decode().catch(() => {}); });
    Promise.all(pics).then(() => { if (frame.isConnected) { frame.contentWindow.focus(); frame.contentWindow.print(); } });
  }
  _outButtons(prefix, off = "") {
    const t = this._t, print = canPrint(), share = this._canSharePdf(), btn = (how, icon, label, main) => `<button class="btn ${main ? "" : "sec"}" data-a="${prefix}Out" data-v="${how}" ${off}><ha-icon icon="${icon}"></ha-icon>${esc(label)}</button>`;
    return `${print ? btn("print", "mdi:printer-outline", t.prPrint, true) : ""}${share ? btn("share", "mdi:share-variant-outline", t.prShare, !print) : ""}${btn("save", "mdi:download", t.prSave, !print && !share)}`;
  }
};
