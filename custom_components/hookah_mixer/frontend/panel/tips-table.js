// Heat for a mix by its leaf: one table with sources, and a rule of thumb for the shares. Only starting points.
// Looked up on 2026-12-29 and 2026-12-30:
//   Moze, Xkah Pro (custom mode): light about 260 to start; dark or mixed about 285, then 260 to 270; at most 305
//   Moze, Xkah Lite: light 260 to 270, dark and strong mixes 290 to 305
//   Hookain, comparison of devices: ShishaX Volta 180 to 220 and 200 to 240; Enso Diamond 270 to heat up, dark up to 320;
//     shii light from 265, for dark leaf it only says "a higher setting"
// `null` means that no source gives a number: then it is said in words and never made up.
const XKAH = { light: 265, dark: 297, start: [260, 285], max: 305, source: "Moze, Hookain" };
export const TIP_DEVICES = {
  xkah_lite: XKAH,
  xkah_pro: XKAH,
  volta: { light: 200, dark: 220, start: null, max: 240, source: "Hookain" },
  enso: { light: null, dark: null, start: [270, 270], max: 320, source: "Hookain" },
  shii: { light: 265, dark: null, start: null, max: 315, source: "Hookain" },
  ehmd: null, // another e-HMD
  coal: null,
};
export const LITTLE_DARK = 10; // percent: below this a mix counts as light, above 90 as dark
const NOTED = 10; // degrees up or down for a tobacco of which you noted much or little heat
const ENOUGH = 2, GOOD = 4; // sessions, stars
const five = (x) => Math.round(x / 5) * 5;

// parts: [{ base, share, heat }]; mine: from `goodSessions`
export function tipOf(parts, device, offset = 0, mine = null) {
  const sum = (test) => parts.reduce((n, p) => n + (test(p) ? p.share : 0), 0), light = sum((p) => p.base === "virginia"), dark = sum((p) => p.base === "dark"), known = light + dark;
  const share = known ? (dark / known) * 100 : 0, leaf = known < 50 ? "" : share < LITTLE_DARK ? "light" : share > 100 - LITTLE_DARK ? "dark" : "mixed";
  const table = TIP_DEVICES[device] || null, noted = parts.reduce((n, p) => n + (p.heat === "much" ? p.share : p.heat === "little" ? -p.share : 0), 0) * (NOTED / 100);
  const out = { leaf, light, dark, unknown: Math.max(0, 100 - known), noted, hold: null, start: null, from: "" };
  if (device && device !== "coal" && mine?.deg) { // what worked for you comes first, and nothing is added to it
    const mid = five(mine.deg);
    return { ...out, from: "mine", hold: mid, start: table?.start && leaf ? Math.max(mid, Math.min(table.max, five(table.start[leaf === "light" ? 0 : 1] + offset))) : mid };
  }
  if (!table || !leaf) return out;
  const move = (deg) => Math.min(table.max, five(deg + noted + offset));
  if (table.light && table.dark) out.hold = move((table.light * (100 - share) + table.dark * share) / 100);
  else if (table[leaf]) out.hold = move(table[leaf]);
  if (table.start) out.start = Math.max(move(table.start[leaf === "light" ? 0 : 1]), leaf === "light" ? 0 : out.hold || 0);
  if (out.hold || out.start) out.from = "table";
  return out;
}

// the well rated sessions of a mix with this way of heating: their degrees, or the coals used most
export function goodSessions(diary, device) {
  const list = (diary || []).filter((e) => e.stars >= GOOD);
  if (device === "coal") {
    const count = new Map();
    for (const e of list) { const c = e.setup.device === "ehmd" ? "" : e.smoke.coals || e.start.coals; if (c) count.set(c, (count.get(c) || 0) + 1); }
    const [coals, n] = [...count].sort((a, b) => b[1] - a[1])[0] || [];
    return n >= ENOUGH ? { n, coals } : null;
  }
  const degrees = list.filter((e) => e.setup.device === "ehmd").map((e) => [...e.smoke.steps].filter((x) => x.deg).sort((a, b) => (b.minutes || 0) - (a.minutes || 0))[0]?.deg).filter(Boolean);
  return degrees.length >= ENOUGH ? { n: degrees.length, deg: degrees.reduce((a, b) => a + b, 0) / degrees.length } : null;
}

// the e-HMD plan with these degrees; the times are those of the plan, and the plan itself stays as it is
export function planWith(plan, tip) {
  const p = JSON.parse(JSON.stringify(plan)), end = p.steps.findIndex((x) => x.say === "done"), last = end < 0 ? p.steps.length - 1 : end, start = tip.start || tip.hold, hold = tip.hold || start;
  p.start_temp = start;
  p.steps.forEach((x, i) => {
    const warm = x.say === "hot" || i > last;
    // something is only turned down when there is something to turn down
    x.temp = warm ? (i > last ? null : start) : start > hold ? (i === last ? hold : five(start - ((start - hold) * i) / last)) : null;
  });
  // a step that would change nothing is not worth a message; its minutes stay
  for (let i = p.steps.length - 1; i > 0; i--) if (p.steps[i].say === "lower" && (p.steps[i].temp === null || p.steps[i].temp >= (p.steps[i - 1].temp ?? start))) { if (p.steps[i + 1]) p.steps[i + 1].minutes += p.steps[i].minutes; p.steps.splice(i, 1); }
  return p;
}
