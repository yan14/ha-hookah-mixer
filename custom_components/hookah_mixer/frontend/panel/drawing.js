// Colours and pictures: a tobacco has the colour of its flavour.
import { esc } from "./common.js";

// colour of a flavour family (hue); the chips mix it into the theme colours, so light and dark themes work
export const FAMILY_HUE = {
  citrus: 48, berry: 345, stone_fruit: 22, tropical: 34, orchard: 100, melon: 150, grape: 275, fresh_cool: 190,
  cream: 42, bakery: 30, nut_choc: 20, coffee: 24, floral: 315, herbal: 130, spice: 8, beverage: 210, candy: 295,
};

// one colour per flavour: a tobacco takes the colour of its first flavour that is not just cooling
export const FAMILY_COLOR = {
  citrus: "#F3D32B", berry: "#CB3A80", stone_fruit: "#F68B6C", tropical: "#F7A325", orchard: "#84BF45", melon: "#8FCB6B", grape: "#7450D0", fresh_cool: "#35C4A3",
  cream: "#E5C68B", bakery: "#D9A05B", nut_choc: "#8A5A3C", coffee: "#6B4430", floral: "#E58AC4", herbal: "#6FA05A", spice: "#C4562E", beverage: "#4E9BD8", candy: "#F06FB5",
};
export const NOTE_COLOR = {
  lime: "#A9D336", orange: "#F58A1F", mandarin: "#F79A2E", blood_orange: "#E4532D", grapefruit: "#F2705E", strawberry: "#E8384F", raspberry: "#D92F6A", blueberry: "#4C62C9",
  blackberry: "#6A3B86", cranberry: "#C42A45", currant: "#8E2450", acai: "#5A3A8C", pomegranate: "#C22F4E", gooseberry: "#B4C95A", cherry: "#B81E3E", plum: "#7D3F78", fig: "#7A4068",
  pineapple: "#F5C52E", passion_fruit: "#9B4FA8", banana: "#F0D65A", coconut: "#D9CDB8", lychee: "#F3A3B5", kiwi: "#8BB82F", dragon_fruit: "#E2479B", cactus: "#5FB46A",
  pear: "#B9C94A", watermelon: "#F0566B", cucumber: "#6DBB7A", white_grape: "#B4CF5E", ice: "#6FC8E8", cooling: "#6FC8E8", menthol: "#5BC6D6", caramel: "#D08A3A", honey: "#E9AE2E",
  hazelnut: "#A66E42", almond: "#C79A6B", pistachio: "#A3BC62", chocolate: "#6E4026", rose: "#E9799F", lavender: "#A58ADB", violet: "#8B62D6", cinnamon: "#B5622D", cola: "#94533A",
  energy: "#C6D92E", lemonade: "#F2DC5A", ice_tea: "#D98B3A", rum: "#A8642A", wine: "#8C2344", liquorice: "#4A3A4E",
};
export const NO_COLOR = "#9A8FA8";

export function mixHex(a, b, part) {
  const n = (h, i) => parseInt(h.slice(1 + 2 * i, 3 + 2 * i), 16);
  return `#${[0, 1, 2].map((i) => Math.round(n(a, i) * (1 - part) + n(b, i) * part).toString(16).padStart(2, "0")).join("")}`;
}
export function luminance(hex) {
  const c = [0, 1, 2].map((i) => { const v = parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

// the bowl from above: one piece per tobacco, as big as its share; `labels` are written on pieces that are big enough
export function bowlSvg(colors, shares, labels = null, size = 236) {
  const c = size / 2, r1 = c - 6, r0 = labels ? c * 0.45 : c * 0.4;
  const at = (rad, deg) => [c + rad * Math.cos((deg * Math.PI) / 180), c + rad * Math.sin((deg * Math.PI) / 180)].map((x) => x.toFixed(1)).join(" ");
  const parts = shares.map((x, i) => [Math.max(0, x), i]).filter(([x]) => x > 0), sum = parts.reduce((a, [x]) => a + x, 0) || 1;
  const w = labels ? 6 : 2;
  let a = -90, out = "", text = "";
  for (const [x, i] of parts) {
    const deg = (x / sum) * 360, gap = parts.length > 1 ? Math.min(labels ? 3.4 : 5, deg / 3) : 0, s = a + gap / 2, e = a + deg - gap / 2;
    a += deg;
    if (parts.length === 1) { out += `<circle cx="${c}" cy="${c}" r="${(r0 + r1) / 2}" fill="none" stroke="${colors[i]}" stroke-width="${r1 - r0 + w}"/>`; }
    else {
      const big = e - s > 180 ? 1 : 0, inner = Math.min((e - s) / 3, (gap * (r1 / r0 - 1)) / 2);
      out += `<path fill="${colors[i]}" stroke="${colors[i]}" stroke-width="${w}" stroke-linejoin="round" d="M${at(r1, s)}A${r1} ${r1} 0 ${big} 1 ${at(r1, e)}L${at(r0, e - inner)}A${r0} ${r0} 0 ${big} 0 ${at(r0, s + inner)}Z"/>`;
    }
    if (labels && deg >= 32) {
      const [tx, ty] = at((r0 + r1) / 2, (s + e) / 2).split(" "), most = deg < 60 ? 9 : 11, short = labels[i].length > most ? `${labels[i].slice(0, most - 1)}…` : labels[i];
      text += `<text x="${tx}" y="${ty}" text-anchor="middle" dominant-baseline="central" fill="${luminance(colors[i]) > 0.24 ? "#21132F" : "#ffffff"}">${esc(short)}</text>`;
    }
  }
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${out}${text}</svg>`;
}

// how full: `part` from 0 to 1, null when it is not known
export function ringSvg(color, part, size = 92, width = 11) {
  const rad = (size - width) / 2, u = 2 * Math.PI * rad, c = size / 2;
  const line = (col, extra = "") => `<circle cx="${c}" cy="${c}" r="${rad}" fill="none" stroke="${col}" stroke-width="${width}" ${extra}/>`;
  const fill = part == null ? line(color, 'opacity=".45"') : part > 0 ? line(color, `stroke-linecap="round" stroke-dasharray="${(u * Math.min(1, part)).toFixed(1)} ${u.toFixed(1)}" transform="rotate(-90 ${c} ${c})"`) : "";
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${line("var(--mx-track)")}${fill}</svg>`;
}
