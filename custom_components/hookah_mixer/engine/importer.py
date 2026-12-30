"""Compare an import file with the tobaccos we already have.

Pure Python. The result is a list of plan entries, one per tobacco in the file:
``new`` (not known yet), ``changed`` (known, but notes or leaf base differ) and ``same`` (nothing to do).
Nothing is applied here; the user decides per entry. Importing never deletes a tobacco.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from typing import Any

from .barcodes import pack_grams, split_eans
from .catalog import BASES, clean_notes, clean_origin, clean_strength, parse_flag, tobacco_id
from .model import Tobacco
from .taxonomy import normalize_note, notes_from_name

NEW = "new"
CHANGED = "changed"
SAME = "same"


def plan_import(
    items: Iterable[Mapping[str, Any]],
    existing: Mapping[str, Tobacco],
    *,
    stock_from_larder: bool = False,
    eans: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Describe what importing ``items`` would do, entry by entry.

    ``on_stock`` (optional yes/no per entry) puts the tobacco on the own shelf. When the stock comes
    from Larder the column is ignored (``on_stock_ignored``): Larder stays the source of the stock.

    ``eans``: the barcodes we know (code -> tobacco id). An entry says which codes are new for the tobacco (``eans``),
    which belong to another one already (``eans_taken``) and which are none (``eans_bad``). A code that the file gives
    to two tobaccos counts for neither.
    """
    items = list(items)
    codes, twice = _codes_of(items)
    plan: list[dict[str, Any]] = []
    seen: set[str] = set()
    # Match by brand and name, so a tobacco keeps its id even if its brand was renamed later.
    by_name = {tobacco_id(t.brand, t.name): t for t in existing.values()}
    for item in items:
        brand, name = str(item.get("brand", "")).strip(), str(item.get("name", "")).strip()
        if not name:
            continue
        key = tobacco_id(brand, name)
        if key in seen:
            continue
        seen.add(key)

        aromas = [str(a).strip() for a in item.get("aromas", ()) if str(a).strip()]
        notes: list[str] = []
        unknown: list[str] = []
        for aroma in aromas:
            # a plain aroma name, or (for longer descriptions) the known notes inside the text
            single = normalize_note(aroma)
            found = (single,) if single else notes_from_name(aroma)
            if not found and aroma not in unknown:
                unknown.append(aroma)
            notes.extend(n for n in clean_notes(found) if n not in notes)
        base = item.get("base") if item.get("base") in BASES else ""
        entry: dict[str, Any] = {
            "key": key,
            "brand": brand,
            "name": name,
            "notes": notes,
            "unknown": unknown,
            "base": base,
            "strength": clean_strength(item.get("strength")),
            "origin": clean_origin(item.get("origin")),
        }
        entry["stock_g"] = pack_grams(item.get("stock_g"))
        on_stock = parse_flag(item.get("on_stock"))
        entry["on_stock"] = None if stock_from_larder else on_stock
        entry["on_stock_ignored"] = stock_from_larder and on_stock is not None

        current = by_name.get(key) or existing.get(key)
        if current is not None:
            entry["key"] = current.id
        good, bad, sizes = codes.get(key, ((), (), {}))
        owner = {c: (eans or {}).get(c) for c in good}
        names = {c: twice.get(c) or _title(existing.get(owner[c] or "")) for c in good}
        entry["eans"] = [c for c in good if owner[c] is None and c not in twice]
        entry["eans_taken"] = [
            {"ean": c, "name": names[c]} for c in good if c in twice or owner[c] not in (None, entry["key"])
        ]
        entry["eans_bad"] = list(bad)
        entry["pack_sizes"] = {c: g for c, g in sizes.items() if c not in twice}
        if current is None:
            entry["status"] = NEW
        else:
            added = [n for n in notes if n not in current.notes]
            removed = [n for n in current.notes if n not in notes] if notes else []
            base_change = bool(base) and base != current.base
            strength_change = bool(entry["strength"]) and entry["strength"] != current.strength_level
            origin_change = bool(entry["origin"]) and entry["origin"] != current.origin
            stock_change = entry["on_stock"] is True and current.stock_g == 0
            entry.update(
                {
                    "added": added,
                    "removed": removed,
                    "old_notes": list(current.notes),
                    "old_base": current.base,
                    "base_changed": base_change,
                    "old_strength": current.strength_level,
                    "old_origin": current.origin,
                    "strength_changed": strength_change,
                    "origin_changed": origin_change,
                    "stock_changed": stock_change,
                    "status": CHANGED
                    if added
                    or removed
                    or base_change
                    or strength_change
                    or origin_change
                    or stock_change
                    or entry["eans"]
                    else SAME,
                }
            )
        plan.append(entry)
    return plan


def _title(tobacco: Tobacco | None) -> str:
    return f"{tobacco.brand} {tobacco.name}".strip() if tobacco is not None else ""


def _codes_of(
    items: Iterable[Mapping[str, Any]],
) -> tuple[dict[str, tuple[list[str], list[str], dict[str, float]]], dict[str, str]]:
    """The barcodes per tobacco (one line per pack size is fine), and those the file gives to two tobaccos."""
    found: dict[str, tuple[list[str], list[str], dict[str, float]]] = {}
    owners: dict[str, dict[str, str]] = {}
    for item in items:
        brand, name = str(item.get("brand", "")).strip(), str(item.get("name", "")).strip()
        if not name:
            continue
        key = tobacco_id(brand, name)
        good, bad, sizes = found.setdefault(key, ([], [], {}))
        codes, wrong = split_eans(item.get("ean"))
        bad.extend(wrong)
        grams = pack_grams(item.get("pack_grams"))
        for code in codes:
            owners.setdefault(code, {})[key] = f"{brand} {name}".strip()
            if code not in good:
                good.append(code)
            if grams:
                sizes[code] = grams
    return found, {code: " / ".join(who.values()) for code, who in owners.items() if len(who) > 1}


def summarize(plan: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Number of entries per status."""
    counts = {NEW: 0, CHANGED: 0, SAME: 0}
    for entry in plan:
        counts[entry["status"]] += 1
    return counts


def split_shelf(
    plan: Iterable[Mapping[str, Any]], owned: set[str], weighed: Collection[str] = ()
) -> dict[str, list[dict[str, Any]]]:
    """What a shelf file means: known tobaccos to put on the shelf, those already there, and unknown ones.

    Entries that say "not on stock" are left out. A shelf file never changes the notes of a known tobacco; it only
    adds them where there are none. ``weighed``: tobaccos whose grams are known already.
    """
    out: dict[str, list[dict[str, Any]]] = {"put": [], "there": [], "unknown": []}
    for entry in plan:
        if entry.get("on_stock") is False:
            continue
        kind = "unknown" if entry["status"] == NEW else "put"
        if entry["key"] in owned and entry.get("stock_g") and entry["key"] not in weighed:
            kind = "put"  # it is there already, but nobody said how much
        elif kind == "put" and entry["key"] in owned:
            kind = "there"
        out[kind].append(dict(entry))
    return out


def export_items(tobaccos: Iterable[Tobacco], eans: Mapping[str, list[str]] | None = None) -> list[dict[str, Any]]:
    """All tobaccos in the format the import reads; nothing about stock, prices or mixes. ``eans``: codes per id."""
    return [
        {
            "brand": t.brand,
            "name": t.name,
            "aromas": list(t.notes),
            "base": t.base,
            "strength": t.strength_level,
            "origin": t.origin,
            **({"ean": eans[t.id]} if eans and eans.get(t.id) else {}),
        }
        for t in tobaccos
    ]
