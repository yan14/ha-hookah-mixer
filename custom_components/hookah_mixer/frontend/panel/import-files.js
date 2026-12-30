// Lists of tobaccos from a file.

// ---- import files: JSON, CSV and XML are turned into the same list of plain entries ----
const FIELD_NAMES = {
  brand: ["brand", "marke", "hersteller"],
  name: ["name", "sorte", "tobacco", "tabak", "product", "produkt"],
  aromas: ["aromas", "aroma", "aromen", "notes", "noten", "flavors", "flavours", "geschmack"],
  base: ["base", "tabakblatt", "blatt", "leaf", "tabakart"],
  strength: ["strength", "stärke", "staerke", "starke"],
  origin: ["origin", "herkunft", "land", "country", "herkunftsland"],
  ean: ["ean", "eans", "barcode", "barcodes", "gtin", "upc", "strichcode"],
  pack_grams: ["pack_grams", "pack_g", "grams", "gramm", "packungsgröße", "packung", "pack size"],
  stock_g: ["stock_g", "left_g", "rest_g", "restmenge", "rest", "left", "grams left", "gramm übrig", "noch da"],
  on_stock: ["on_stock", "onstock", "on stock", "bestand", "vorrat", "imregal", "im regal", "instock", "in stock"],
};
const BASE_WORDS = { virginia: "virginia", dark: "dark", "dark blend": "dark", honey: "honey", "honey blend": "honey", other: "other", sonstige: "other" };

function fieldKey(name) {
  const n = String(name || "").trim().toLowerCase().replace(/^\ufeff/, "");
  return Object.keys(FIELD_NAMES).find((k) => FIELD_NAMES[k].includes(n)) || "";
}

function splitAromas(value) {
  if (Array.isArray(value)) return value.map(String).map((x) => x.trim()).filter(Boolean);
  return String(value ?? "").split(/[,|]/).map((x) => x.trim()).filter(Boolean);
}

// barcodes stay text, so that leading zeros are kept
function splitEans(value) {
  return (Array.isArray(value) ? value : String(value ?? "").split(/[,;|/\n]+/)).map((x) => String(x ?? "").trim().slice(0, 20)).filter(Boolean);
}

function normalizeEntry(raw) {
  const out = {
    brand: String(raw.brand ?? "").trim(), name: String(raw.name ?? "").trim(),
    aromas: splitAromas(raw.aromas), base: BASE_WORDS[String(raw.base ?? "").trim().toLowerCase()] || "",
    strength: String(raw.strength ?? "").trim(), origin: String(raw.origin ?? "").trim().slice(0, 40),
  };
  const ean = splitEans(raw.ean);
  if (ean.length) out.ean = ean;
  if (raw.pack_grams) out.pack_grams = String(raw.pack_grams).trim().slice(0, 12);
  if (raw.stock_g) out.stock_g = String(raw.stock_g).trim().slice(0, 12);
  if (raw.on_stock !== undefined && raw.on_stock !== "") out.on_stock = typeof raw.on_stock === "string" ? raw.on_stock.trim() : raw.on_stock;
  return out;
}

// RFC 4180 style: quoted cells may contain separators, quotes ("") and line breaks
function parseCsv(text) {
  const src = String(text).replace(/^\ufeff/, "");
  const first = src.split(/\r?\n/, 1)[0];
  const sep = [";", ",", "\t"].map((c) => [c, first.split(c).length]).sort((a, b) => b[1] - a[1])[0][0];
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (quoted) {
      if (c === '"' && src[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') quoted = false; else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === sep) { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && src[i + 1] === "\n") i++;
      row.push(cell); cell = "";
      if (row.some((x) => x.trim())) rows.push(row);
      row = [];
    } else cell += c;
  }
  row.push(cell);
  if (row.some((x) => x.trim())) rows.push(row);
  if (rows.length < 2) return [];
  const keys = rows[0].map(fieldKey);
  return rows.slice(1).map((r) => {
    const raw = {};
    keys.forEach((k, i) => { if (k && r[i] !== undefined) raw[k] = r[i]; });
    return normalizeEntry(raw);
  });
}

// <tobaccos><tobacco brand=".." name=".." ..><aroma>..</aroma></tobacco></tobaccos>; fields as attributes or child elements
function parseXml(text) {
  const doc = new DOMParser().parseFromString(String(text), "application/xml");
  if (doc.querySelector("parsererror")) return [];
  const items = [...doc.documentElement.children].filter((el) => el.children.length || el.attributes.length);
  return items.map((el) => {
    const raw = {}, aromas = [];
    for (const a of el.attributes) { const k = fieldKey(a.name); if (k) raw[k] = a.value; }
    for (const child of el.children) {
      const k = fieldKey(child.tagName);
      if (k === "aromas" && child.children.length) aromas.push(...[...child.children].map((c) => c.textContent));
      else if (k === "aromas") aromas.push(...splitAromas(child.textContent));
      else if (k) raw[k] = child.textContent;
      else if (/^(aroma|note|flavou?r)$/i.test(child.tagName)) aromas.push(child.textContent);
    }
    if (aromas.length) raw.aromas = [...splitAromas(raw.aromas), ...aromas];
    return normalizeEntry(raw);
  });
}

export function parseImport(text, fileName) {
  const trimmed = String(text).trim();
  const lower = String(fileName || "").toLowerCase();
  if (trimmed.startsWith("<") || lower.endsWith(".xml")) return parseXml(trimmed);
  if (trimmed.startsWith("[") || trimmed.startsWith("{") || lower.endsWith(".json")) {
    const data = JSON.parse(trimmed);
    const list = Array.isArray(data) ? data : data.tobaccos || data.barcodes || data.products || data.items;
    if (!Array.isArray(list)) throw new Error("no list");
    return list.map((x) => normalizeEntry({ ...x, aromas: x.aromas ?? x.notes ?? [], ean: x.ean ?? x.barcode }));
  }
  return parseCsv(trimmed);
}
