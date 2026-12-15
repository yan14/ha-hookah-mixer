"""Compare an import file with the tobaccos we already have.

Pure Python. The result is a list of plan entries, one per tobacco in the file:
``new`` (not known yet), ``changed`` (known, but notes or leaf base differ) and
``same`` (nothing to do). Nothing is applied here; the user decides per entry.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .catalog import BASES, clean_notes, tobacco_id
from .model import Tobacco
from .taxonomy import normalize_note

NEW = "new"
CHANGED = "changed"
SAME = "same"


def plan_import(items: Iterable[Mapping[str, Any]], existing: Mapping[str, Tobacco]) -> list[dict[str, Any]]:
    """Describe what importing ``items`` would do, entry by entry."""
    plan: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        brand, name = str(item.get("brand", "")).strip(), str(item.get("name", "")).strip()
        if not name:
            continue
        key = tobacco_id(brand, name)
        if key in seen:
            continue
        seen.add(key)

        aromas = [str(a).strip() for a in item.get("aromas", ()) if str(a).strip()]
        notes = list(clean_notes(aromas))
        unknown = list(dict.fromkeys(a for a in aromas if normalize_note(a) is None))
        base = item.get("base") if item.get("base") in BASES else ""
        entry: dict[str, Any] = {
            "key": key,
            "brand": brand,
            "name": name,
            "notes": notes,
            "unknown": unknown,
            "base": base,
        }

        current = existing.get(key)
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
