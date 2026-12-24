// Reads the code of a shared mix, as strictly as the integration does (share.py). Throws when it is not valid.
const text = (v, limit) => {
  if (typeof v !== "string") throw new Error("text expected");
  return v.split(/\s+/).filter(Boolean).join(" ").slice(0, limit);
};
const number = (v, min, max) => typeof v === "number" && Number.isFinite(v) && v >= min && v <= max;
const round = (v) => Math.round(v * 10) / 10;

export function decodeMix(input) {
  const found = String(input).slice(0, 6000).match(/mxm1\.([A-Za-z0-9_-]{8,3000})/);
  if (!found) throw new Error("no code");
  const raw = atob(found[1].replace(/-/g, "+").replace(/_/g, "/"));
  const data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Uint8Array.from(raw, (c) => c.charCodeAt(0))));
  if (!data || typeof data !== "object" || !Array.isArray(data.t) || data.t.length < 2 || data.t.length > 6) throw new Error("wrong shape");
  const items = data.t.map((row) => {
    if (!Array.isArray(row) || row.length !== 3) throw new Error("wrong item");
    const brand = text(row[0], 60), name = text(row[1], 80), share = row[2];
    if (!name || !(share === null || number(share, 0, 100))) throw new Error("wrong item");
    return { brand, name, share: share === null ? null : round(share) };
  });
  const open = items.filter((x) => x.share === null).length;
  if (open && open < items.length) throw new Error("shares incomplete");
  const total = data.g ?? null;
  if (total !== null && !number(total, 0.5, 500)) throw new Error("wrong grams");
  return { name: text(data.n ?? "", 60), note: text(data.o ?? "", 300), total_g: total === null ? null : round(total), items, code: `mxm1.${found[1]}` };
}
