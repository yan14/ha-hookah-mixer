"""Compare an import file with the tobaccos we already have.

Pure Python. The result is a list of plan entries, one per tobacco in the file:
``new`` (not known yet), ``changed`` (known, but notes or leaf base differ) and ``same`` (nothing to do).
Nothing is applied here; the user decides per entry. Importing never deletes a tobacco.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .catalog import BASES, clean_notes, tobacco_id
from .model import Tobacco
from .taxonomy import normalize_note, notes_from_name

NEW = "new"
CHANGED = "changed"
SAME = "same"


def plan_import(items: Iterable[Mapping[str, Any]], existing: Mapping[str, Tobacco]) -> list[dict[str, Any]]:
    """Describe what importing ``items`` would do, entry by entry."""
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
        }

        current = by_name.get(key) or existing.get(key)
        if current is not None:
            entry["key"] = current.id
        if current is None:
            entry["status"] = NEW
        else:
            added = [n for n in notes if n not in current.notes]
            removed = [n for n in current.notes if n not in notes] if notes else []
            base_change = bool(base) and base != current.base
            entry.update(
                {
                    "added": added,
                    "removed": removed,
                    "old_notes": list(current.notes),
                    "old_base": current.base,
                    "base_changed": base_change,
                    "status": CHANGED if added or removed or base_change else SAME,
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
