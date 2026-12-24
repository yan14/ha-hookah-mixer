"""Compare an import file with the tobaccos we already have.

Pure Python. The result is a list of plan entries, one per tobacco in the file:
``new`` (not known yet), ``changed`` (known, but notes or leaf base differ) and ``same`` (nothing to do).
Nothing is applied here; the user decides per entry. Importing never deletes a tobacco.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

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
) -> list[dict[str, Any]]:
    """Describe what importing ``items`` would do, entry by entry.

    ``on_stock`` (optional yes/no per entry) puts the tobacco on the own shelf. When the stock comes
    from Larder the column is ignored (``on_stock_ignored``): Larder stays the source of the stock.
    """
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
        on_stock = parse_flag(item.get("on_stock"))
        entry["on_stock"] = None if stock_from_larder else on_stock
        entry["on_stock_ignored"] = stock_from_larder and on_stock is not None

        current = by_name.get(key) or existing.get(key)
        if current is not None:
            entry["key"] = current.id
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
                    if added or removed or base_change or strength_change or origin_change or stock_change
                    else SAME,
                }
            )
        plan.append(entry)
    return plan


def summarize(plan: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Number of entries per status."""
    counts = {NEW: 0, CHANGED: 0, SAME: 0}
    for entry in plan:
        counts[entry["status"]] += 1
    return counts


def split_shelf(plan: Iterable[Mapping[str, Any]], owned: set[str]) -> dict[str, list[dict[str, Any]]]:
    """What a shelf file means: known tobaccos to put on the shelf, those already there, and unknown ones.

    Entries that say "not on stock" are left out. A shelf file never changes the notes of a known tobacco; it only
    adds them where there are none.
    """
    out: dict[str, list[dict[str, Any]]] = {"put": [], "there": [], "unknown": []}
    for entry in plan:
        if entry.get("on_stock") is False:
            continue
        kind = "unknown" if entry["status"] == NEW else "there" if entry["key"] in owned else "put"
        out[kind].append(dict(entry))
    return out


def export_items(tobaccos: Iterable[Tobacco]) -> list[dict[str, Any]]:
    """All tobaccos in the format the import reads; nothing about stock, prices or mixes."""
    return [
        {
            "brand": t.brand,
            "name": t.name,
            "aromas": list(t.notes),
            "base": t.base,
            "strength": t.strength_level,
            "origin": t.origin,
        }
        for t in tobaccos
    ]
