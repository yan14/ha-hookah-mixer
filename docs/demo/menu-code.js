// Reads the code of a menu for guests, strictly: only names, known flavours and a strength. Throws when it is not valid.
const text = (v, limit) => {
  if (typeof v !== "string") throw new Error("text expected");
  return v.split(/\s+/).filter(Boolean).join(" ").slice(0, limit);
};
const STRENGTHS = ["", "light", "medium", "strong"];

export function decodeMenu(input) {
  const found = String(input).slice(0, 6000).match(/mxg1\.([A-Za-z0-9_-]{8,4000})/);
  if (!found) throw new Error("no code");
  const raw = atob(found[1].replace(/-/g, "+").replace(/_/g, "/"));
  const data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Uint8Array.from(raw, (c) => c.charCodeAt(0))));
  if (!data || typeof data !== "object" || !Array.isArray(data.m) || !data.m.length || data.m.length > 12) throw new Error("wrong shape");
  const mixes = data.m.map((row) => {
    if (!Array.isArray(row) || row.length !== 3 || !(row[2] in STRENGTHS) || !Number.isInteger(row[2])) throw new Error("wrong mix");
    const notes = text(row[1], 200).split(" ").filter((n) => /^[a-z_]{1,30}$/.test(n)).slice(0, 4);
    return { name: text(row[0], 40), notes, strength: STRENGTHS[row[2]] };
  });
  return { title: text(data.n ?? "", 40), mixes };
}
