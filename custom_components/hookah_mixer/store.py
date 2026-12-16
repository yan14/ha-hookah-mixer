"""Persistent user data: what is on the shelf, own tobaccos, notes changes, recent mixes."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .engine import (
    BASES,
    Tobacco,
    clean_notes,
    entry_to_tobacco,
    load_catalog,
    match_items,
    place_key,
    tobacco_id,
    unmatched_tobacco,
)
from .larder_source import LarderSnapshot

STORAGE_VERSION = 1
STORAGE_KEY = "hookah_mixer"
MAX_RECENT = 20


class HookahStore:
    """The built-in dataset plus everything the user changed, saved in ``.storage``."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._catalog: dict[str, Tobacco] = {}
        self.owned: set[str] = set()
        self.custom: dict[str, dict[str, Any]] = {}
        self.overrides: dict[str, dict[str, Any]] = {}
        self.recent: list[list[str]] = []
        self.use_larder = True  # read the stock from Larder when it is there
        self.areas: list[str] = []  # Larder areas to use; empty = all
        self.larder: LarderSnapshot | None = None  # last answer, not saved
        self._placeholders: set[str] = set()
        self._estimates: set[str] = set()  # stock is an upper bound (place = compartment)

    async def async_load(self, hass: HomeAssistant) -> None:
        """Read the dataset (off the event loop) and the saved user data."""
        catalog = await hass.async_add_executor_job(load_catalog)
        self._catalog = {t.id: t for t in catalog}
        data = await self._store.async_load() or {}
        self.owned = set(data.get("owned", []))
        self.custom = dict(data.get("custom", {}))
        self.overrides = dict(data.get("overrides", {}))
        self.recent = [list(ids) for ids in data.get("recent", [])][:MAX_RECENT]
        settings = data.get("settings", {})
        self.use_larder = bool(settings.get("use_larder", True))
        self.areas = [str(a) for a in settings.get("areas", [])]

    def _save(self) -> None:
        self._store.async_delay_save(
            lambda: {
                "owned": sorted(self.owned),
                "custom": self.custom,
                "overrides": self.overrides,
                "recent": self.recent,
                "settings": {"use_larder": self.use_larder, "areas": self.areas},
            },
            1,
        )

    def larder_active(self) -> bool:
        """True while the shelf comes from Larder (switched on and Larder answered)."""
        return self.use_larder and self.larder is not None and self.larder.ok

    def _base_items(self) -> dict[str, Tobacco]:
        """The dataset with own tobaccos and note changes applied (no stock yet)."""
        items: dict[str, Tobacco] = dict(self._catalog)
        for entry_id, entry in self.custom.items():
            items[entry_id] = entry_to_tobacco({**entry, "id": entry_id})
        for entry_id, change in self.overrides.items():
            if entry_id in items:
                base = change.get("base", items[entry_id].base)
                items[entry_id] = replace(
                    items[entry_id],
                    notes=clean_notes(change.get("notes", items[entry_id].notes)),
                    base=base if base in BASES else "",
                )
        return items

    def larder_areas(self) -> list[dict[str, Any]]:
        """The Larder areas that hold tobacco with their compartments, for the place filter."""
        if not self.larder_active() or self.larder is None:
            return []
        seen: dict[str, str] = {}
        parts: dict[str, set[str]] = {}
        for item in self.larder.items:
            for area in item.areas:
                seen.setdefault(area.area_id, area.name)
                parts.setdefault(area.area_id, set()).update(area.compartments)
        return [
            {"area_id": k, "name": v, "compartments": sorted(parts.get(k, ()), key=str.casefold)}
            for k, v in sorted(seen.items(), key=lambda kv: kv[1].casefold())
        ]

    def known_places(self) -> set[str]:
        """The place ids that exist in Larder right now: areas and ``area|compartment``."""
        return {place_key(a["area_id"], c) for a in self.larder_areas() for c in ("", *a["compartments"])}

    def is_estimate(self, tobacco_id_: str) -> bool:
        """True when the stock of a tobacco is an upper bound because a compartment was chosen."""
        return tobacco_id_ in self._estimates

    def tobaccos(self) -> list[Tobacco]:
        """All tobaccos with their stock.

        Own shelf: tobaccos not ticked have ``stock_g == 0`` so the engine skips them. From Larder:
        the grams in the chosen areas (``None`` = on stock, amount unknown); Larder products we do not
        know yet come as tobaccos without notes.
        """
        items = self._base_items()
        self._placeholders = set()
        if not self.larder_active() or self.larder is None:
            return sorted(
                (replace(t, stock_g=None if t.id in self.owned else 0.0) for t in items.values()),
                key=lambda t: t.sort_key,
            )
        matched, unmatched = match_items(self.larder.items, list(items.values()))
        lines: dict[str, list] = dict(matched)
        for item in unmatched:
            placeholder = unmatched_tobacco(item)
            items.setdefault(placeholder.id, placeholder)
            lines.setdefault(placeholder.id, []).append(item)
        self._placeholders = {i for i in lines if i not in self._catalog and i not in self.custom}
        known = self.known_places()
        selected = {a for a in self.areas if a in known}
        self._estimates = set()
        result = []
        for tid, tobacco in items.items():
            packs, grams = 0, None
            for line in lines.get(tid, ()):
                p, g, est = line.amount_ex(selected)
                packs += p
                if est and p:
                    self._estimates.add(tid)
                if g is not None:
                    grams = g if grams is None else round(grams + g, 1)
            if grams is not None:
                stock = grams if grams > 0 else 0.0
            else:
                stock = None if packs > 0 else 0.0
            result.append(replace(tobacco, stock_g=stock))
        return sorted(result, key=lambda t: t.sort_key)

    def is_placeholder(self, tobacco_id_: str) -> bool:
        """True for a Larder product we have no notes for yet (not saved anywhere)."""
        return tobacco_id_ in self._placeholders

    def set_source(self, use_larder: bool | None = None, areas: list[str] | None = None) -> None:
        """Choose where the shelf comes from and which Larder areas count."""
        if use_larder is not None:
            self.use_larder = use_larder
        if areas is not None:
            self.areas = list(dict.fromkeys(areas))
        self._save()

    def is_custom(self, tobacco_id_: str) -> bool:
        """True for tobaccos the user added (not part of the dataset)."""
        return tobacco_id_ in self.custom

    def set_owned(self, ids: list[str], owned: bool) -> None:
        """Put tobaccos on the shelf or take them off."""
        known = {t.id for t in self.tobaccos()}
        for item in ids:
            if item in known:
                (self.owned.add if owned else self.owned.discard)(item)
        self._save()

    def save_entry(self, brand: str, name: str, notes: list[str], base: str, entry_id: str | None = None) -> str:
        """Add a tobacco or change the notes and base of an existing one; returns its id."""
        notes_clean = list(clean_notes(notes))
        base = base if base in BASES else ""
        if entry_id and entry_id in self._catalog:
            self.overrides[entry_id] = {"notes": notes_clean, "base": base}
            self._save()
            return entry_id
        entry_id = entry_id if entry_id in self.custom else tobacco_id(brand, name)
        if entry_id in self._catalog:
            entry_id = f"custom-{entry_id}"
        self.custom[entry_id] = {"brand": brand.strip(), "name": name.strip(), "notes": notes_clean, "base": base}
        self.owned.add(entry_id)
        self._save()
        return entry_id

    def import_entries(self, entries: list[dict[str, Any]]) -> dict[str, int]:
        """Apply chosen import entries; no tobacco is ever deleted.

        New tobaccos become own tobaccos (not put on the shelf). For known ones the notes
        are replaced by the imported ones (kept when the file has none) and the leaf base
        is set when given.
        """
        by_name = {tobacco_id(t.brand, t.name): t.id for t in self.tobaccos()}
        added = updated = 0
        for entry in entries:
            brand, name = str(entry["brand"]).strip(), str(entry["name"]).strip()
            if not name:
                continue
            entry_id = by_name.get(tobacco_id(brand, name)) or tobacco_id(brand, name)
            notes = list(clean_notes(entry.get("notes", ())))
            base = entry.get("base") if entry.get("base") in BASES else ""
            if entry_id in self._catalog or entry_id in self.custom:
                if entry_id in self.custom:
                    current = self.custom[entry_id]
                    old_notes, old_base = list(current.get("notes", [])), current.get("base", "")
                else:
                    current = self.overrides.get(entry_id, {})
                    old_notes = list(current.get("notes", self._catalog[entry_id].notes))
                    old_base = current.get("base", self._catalog[entry_id].base)
                result = {"notes": notes or old_notes, "base": base or old_base}
                if entry_id in self.custom:
                    self.custom[entry_id] = {**self.custom[entry_id], **result}
                else:
                    self.overrides[entry_id] = result
                updated += 1
            else:
                self.custom[entry_id] = {"brand": brand, "name": name, "notes": notes, "base": base}
                added += 1
        if added or updated:
            self._save()
        return {"added": added, "updated": updated}

    def delete_entry(self, entry_id: str) -> bool:
        """Remove an own tobacco, or undo the changes made to a dataset tobacco."""
        found = False
        if entry_id in self.custom:
            del self.custom[entry_id]
            self.owned.discard(entry_id)
            found = True
        if entry_id in self.overrides:
            del self.overrides[entry_id]
            found = True
        if found:
            self._save()
        return found

    def add_recent(self, ids: list[str]) -> None:
        """Remember a generated mix so the next one differs."""
        self.recent.insert(0, list(ids))
        del self.recent[MAX_RECENT:]
        self._save()
