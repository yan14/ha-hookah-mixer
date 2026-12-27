// The year as a picture to pass on: made on this device, without guests, notes and the diary.

const W = 1080, H = 1350, PAD = 84;

// a line that fits, shortened with dots
function fit(ctx, text, room) {
  let out = text;
  while (out.length > 1 && ctx.measureText(out).width > room) out = `${out.slice(0, -2).trimEnd()}…`;
  return out;
}
// up to `max` lines
function wrap(ctx, text, room, max) {
  const lines = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    if (line && ctx.measureText(`${line} ${word}`).width > room) { lines.push(line); line = word; } else line = line ? `${line} ${word}` : word;
  }
  lines.push(line);
  if (lines.length > max) lines.splice(max - 1, lines.length, lines.slice(max - 1).join(" "));
  return lines.map((x) => fit(ctx, x, room));
}

function bowl(ctx, x, y, r, colors, shares) {
  const sum = shares.reduce((a, b) => a + b, 0) || 1;
  let at = -Math.PI / 2;
  shares.forEach((s, i) => {
    const end = at + (s / sum) * 2 * Math.PI;
    ctx.beginPath(); ctx.arc(x, y, r, at, end); ctx.arc(x, y, r * 0.44, end, at, true); ctx.closePath();
    ctx.fillStyle = colors[i]; ctx.fill();
    ctx.lineWidth = 6; ctx.strokeStyle = "#1A1026"; ctx.stroke();
    at = end;
  });
}

// `d`: title, footer, mix {label, name, colors, shares}, lists [{label, rows: [{text, color}]}]
export function yearPicture(d) {
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
  canvas.width = W; canvas.height = H;
  ctx.fillStyle = "#1A1026"; ctx.fillRect(0, 0, W, H);
  // smoke in the colours of the year
  const spots = [[180, 260], [930, 160], [820, 640], [120, 900], [980, 1180]];
  d.smoke.slice(0, 5).forEach((c, i) => {
    const [x, y] = spots[i], g = ctx.createRadialGradient(x, y, 0, x, y, 430);
    g.addColorStop(0, `${c}66`); g.addColorStop(1, `${c}00`);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  });
  const font = (weight, size) => { ctx.font = `${weight} ${size}px Outfit, sans-serif`; };
  ctx.textBaseline = "alphabetic";
  ctx.fillStyle = "#F4EEFA"; font(600, 84); ctx.fillText(fit(ctx, d.title, W - 2 * PAD), PAD, 160);
  let y = 250;
  if (d.mix) {
    const r = 118, x = PAD + r;
    bowl(ctx, x, y + r, r, d.mix.colors, d.mix.shares);
    const left = x + r + 44, room = W - PAD - left;
    font(500, 30); ctx.fillStyle = "#C9BCD9"; ctx.fillText(d.mix.label, left, y + 62);
    font(600, 50); ctx.fillStyle = "#F4EEFA";
    wrap(ctx, d.mix.name, room, 3).forEach((line, i) => ctx.fillText(line, left, y + 122 + i * 58));
    y += 2 * r + 86;
  }
  for (const list of d.lists.filter((l) => l.rows.length)) {
    if (y > H - 210) break;
    font(500, 30); ctx.fillStyle = "#C9BCD9"; ctx.fillText(list.label, PAD, y);
    y += 56;
    for (const row of list.rows) {
      if (y > H - 130) break;
      ctx.fillStyle = row.color; ctx.beginPath(); ctx.arc(PAD + 15, y - 13, 15, 0, 2 * Math.PI); ctx.fill();
      font(500, 38); ctx.fillStyle = "#F4EEFA"; ctx.fillText(fit(ctx, row.text, W - 2 * PAD - 50), PAD + 50, y);
      y += 56;
    }
    y += 34;
  }
  font(400, 28); ctx.fillStyle = "#C9BCD9"; ctx.fillText(d.footer, PAD, H - 56);
  return canvas;
}
