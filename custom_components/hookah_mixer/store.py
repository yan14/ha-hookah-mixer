"""Persistent user data: what is on the shelf, own tobaccos, notes changes, recent mixes."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import replace
import re
from typing import Any
import uuid

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .engine import (
    BASES,
    Tobacco,
    clean_notes,
    clean_origin,
    clean_strength,
    entry_to_tobacco,
    load_catalog,
    match_items,
    place_key,
    tobacco_id,
    unmatched_tobacco,
)
from .engine.larder import LarderItem
from .larder_source import LarderSnapshot

STORAGE_VERSION = 1
STORAGE_KEY = "hookah_mixer"
MAX_RECENT = 20
MAX_MIXES = 100  # saved mixes; unrated ones that are not favourites (and have no name or note) drop out first
MAX_NAME = 60
MAX_NOTE = 300
MAX_HEADS = 12
MAX_HEAD_NAME = 40
MAX_HEAD_COUNT = 10
MAX_EVENTS = 2000
MAX_EVENTS_PER_TOBACCO = 40
MAX_DIARY = 30  # diary entries per mix
MAX_DIARY_TEXT = 60
MAX_DIARY_DESC = 80
MAX_STEPS = 6  # temperature steps per phase of an e-HMD
DIARY_DEVICES = ("hmd", "chimney", "foil", "ehmd")
DIARY_HEADS = ("phunnel", "vortex", "multi", "xkah", "other")
MAX_DIARY_RESULT = 200
EVENT_KINDS = ("added", "removed", "used_up", "stock_in", "stock_out", "opened", "taken")
DEFAULT_LOW_G = 20.0  # below this a tobacco counts as almost empty


def mix_key(ids: list[str]) -> str:
    """The same tobaccos in any order are the same mix."""
    return "|".join(sorted(str(i) for i in ids))


def _new_entry(ids: list[str]) -> dict[str, Any]:
    return {
        "ids": [str(i) for i in ids],
        "shares": None,
        "total_g": None,
        "rating": 0,
        "favorite": False,
        "ts": "",
        "mixed_ts": "",
        "count": 0,
        "saved": True,
        "name": "",
        "note": "",
        "diary": [],
    }


class HookahStore:
    """The built-in dataset plus everything the user changed, saved in ``.storage``."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._catalog: dict[str, Tobacco] = {}
        self.owned: set[str] = set()
        self.custom: dict[str, dict[str, Any]] = {}
        self.overrides: dict[str, dict[str, Any]] = {}
        self.mixes: dict[str, dict[str, Any]] = {}  # key (sorted ids) -> saved mix (rated, favourite or "mixed")
        self.heads: list[dict[str, Any]] = []  # bowl / pod profiles: id, name, grams per piece, count, default
        self.extras: dict[str, dict[str, Any]] = {}  # per tobacco: opened (date), price, pack_g
        self.events: list[dict[str, str]] = []  # event log, oldest first: ts, kind, id, label
        self.stock_seen: set[str] | None = None  # tobaccos that were in Larder's stock at the last look
        self.recent: list[list[str]] = []  # generated mixes, newest first; only to avoid repeats, never shown
        self.use_larder = True  # read the stock from Larder when it is there
        self.areas: list[str] = []  # Larder areas to use; empty = all
        self.low_g = DEFAULT_LOW_G
        self.daily: dict[str, Any] = {}  # mix of the day: date, ids, shares
        self.larder: LarderSnapshot | None = None  # last answer, not saved
        self._listeners: list[Callable[[], None]] = []
        self._placeholders: set[str] = set()
        self._estimates: set[str] = set()  # stock is an upper bound (place = compartment)
        self._lines: dict[str, list[LarderItem]] = {}  # Larder lines per tobacco id, for "used up"

    async def async_load(self, hass: HomeAssistant) -> None:
        """Read the dataset (off the event loop) and the saved user data."""
        catalog = await hass.async_add_executor_job(load_catalog)
        self._catalog = {t.id: t for t in catalog}
        data = await self._store.async_load() or {}
        self.owned = set(data.get("owned", []))
        self.custom = dict(data.get("custom", {}))
        self.overrides = dict(data.get("overrides", {}))
        self.mixes = {}
        self.recent = [list(ids) for ids in data.get("recent", []) if len(ids) >= 2][:MAX_RECENT]
        legacy: list[dict[str, Any]] = []
        for entry in data.get("mixes", []):
            if not (isinstance(entry, dict) and isinstance(entry.get("ids"), list) and len(entry["ids"]) >= 2):
                continue
            kept = {
                "ids": [str(i) for i in entry["ids"]],
                "shares": entry.get("shares"),
                "total_g": entry.get("total_g"),
                "rating": max(0, min(5, int(entry.get("rating") or 0))),
                "favorite": bool(entry.get("favorite")),
                "ts": str(entry.get("ts") or ""),
                "mixed_ts": str(entry.get("mixed_ts") or (entry.get("ts") if entry.get("count") else "") or ""),
                "count": int(entry.get("count") or 0),
                "name": " ".join(str(entry.get("name") or "").split())[:MAX_NAME],
                "note": str(entry.get("note") or "").strip()[:MAX_NOTE],
                "diary": self._clean_diary(entry.get("diary")),
            }
            # since 0.8.0 only mixes the user kept are saved; earlier versions also stored generated ones
            if (
                kept["rating"]
                or kept["favorite"]
                or kept["name"]
                or kept["note"]
                or kept["diary"]
                or entry.get("saved")
            ):
                self.mixes[mix_key(kept["ids"])] = {**kept, "saved": True}
            else:
                legacy.append(kept)
        for kept in sorted(legacy, key=lambda m: m["ts"]):
            self.recent.insert(0, kept["ids"])
        del self.recent[MAX_RECENT:]
        self.heads = self._clean_heads(data.get("heads", []))
        self.events = self._clean_events(data.get("events", []))
        self.extras = self._clean_extras(data.get("extras"))
        seen = data.get("stock_seen")
        self.stock_seen = {str(i) for i in seen} if isinstance(seen, list) else None
        settings = data.get("settings", {})
        self.use_larder = bool(settings.get("use_larder", True))
        self.areas = [str(a) for a in settings.get("areas", [])]
        low = settings.get("low_g")
        self.low_g = float(low) if isinstance(low, int | float) and 0 < low <= 1000 else DEFAULT_LOW_G
        daily = data.get("daily")
        self.daily = daily if isinstance(daily, dict) and isinstance(daily.get("ids"), list) else {}

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` whenever something changed; returns the function that removes it."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def notify(self) -> None:
        """Tell the listeners (the sensors) that something changed."""
        for listener in list(self._listeners):
            listener()

    def _save(self, *, notify: bool = True) -> None:
        if notify:
            self.notify()
        self._store.async_delay_save(
            lambda: {
                "owned": sorted(self.owned),
                "custom": self.custom,
                "overrides": self.overrides,
                "mixes": list(self.mixes.values()),
                "recent": self.recent,
                "heads": self.heads,
                "events": self.events,
                "extras": self.extras,
                "stock_seen": sorted(self.stock_seen) if self.stock_seen is not None else None,
                "daily": self.daily,
                "settings": {"use_larder": self.use_larder, "areas": self.areas, "low_g": self.low_g},
            },
            1,
        )

    def larder_active(self) -> bool:
        """True while the shelf comes from Larder (switched on and Larder answered)."""
        return self.use_larder and self.larder is not None and self.larder.ok

    def larder_can(self, feature: str) -> bool:
        """True when the connected Larder offers ``open`` or ``grams`` (see ``engine.larder.stock_features``)."""
        return self.larder_active() and self.larder is not None and feature in self.larder.features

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
                    strength_level=clean_strength(change.get("strength", items[entry_id].strength_level)),
                    origin=clean_origin(change.get("origin", items[entry_id].origin)),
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
        self._lines = lines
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

    def selected_places(self) -> set[str]:
        """The chosen places that exist right now (empty = everything counts)."""
        known = self.known_places()
        return {a for a in self.areas if a in known}

    def packs(self) -> dict[str, list[dict[str, Any]]]:
        """The packs per tobacco as Larder lists them (7.13), for the dashboard. Call after ``tobaccos``."""
        if not self.larder_active():
            return {}
        selected = self.selected_places()
        out: dict[str, list[dict[str, Any]]] = {}
        for tid, lines in self._lines.items():
            found = [x for line in lines for x in line.containers(selected)]
            if found:
                out[tid] = [
                    {
                        "area": area.name,
                        "compartment": c.compartment,
                        "packs": c.packs,
                        "best_before": c.best_before,
                        "opened": c.opened,
                        "opened_on": c.opened_on,
                        "price": c.price,
                        "price_source": c.price_source,
                        "store": c.store,
                        "tare_g": c.tare_g,
                        "net_g": c.net_g,
                        "gross_g": c.gross_g,
                        "left_g": c.left_g,
                        "fill": c.fill,
                    }
                    for area, c in found
                ]
        return out

    def pack_data(self) -> dict[str, dict[str, Any]]:
        """Opened date, price and pack size that count: Larder's values first, else the own ones.

        ``larder`` names the fields that came from Larder, so the dashboard can show them read-only.
        """
        out: dict[str, dict[str, Any]] = {tid: dict(e) for tid, e in self.extras.items()}
        for tid, packs in self.packs().items():
            found: dict[str, Any] = {}
            days = sorted(p["opened_on"] for p in packs if p["opened_on"])
            if days:
                found["opened"] = days[0]
            elif self.larder_can("grams") and not any(p["opened"] for p in packs):
                found["opened"] = ""  # Larder knows that all packs are closed: an old own date does not count
            priced = next((p for p in packs if p["price"]), None)
            if priced:
                found["price"] = priced["price"]
            sized = priced if priced and priced["net_g"] else next((p for p in packs if p["net_g"]), None)
            if sized:
                found["pack_g"] = sized["net_g"]
            if found:
                entry = {**out.get(tid, {}), **found, "larder": sorted(found)}
                if priced:
                    entry.update({k: priced[k] for k in ("price_source", "store") if priced[k]})
                out[tid] = entry
        return out

    def larder_line(self, tobacco_id_: str) -> LarderItem | None:
        """The Larder product (name and brand as Larder knows it) to take a pack from, if any is in stock."""
        selected = self.selected_places()
        for line in self._lines.get(tobacco_id_, ()):
            if line.amount(selected)[0] > 0:
                return line
        return None

    def is_placeholder(self, tobacco_id_: str) -> bool:
        """True for a Larder product we have no notes for yet (not saved anywhere)."""
        return tobacco_id_ in self._placeholders

    def set_low(self, grams: float) -> None:
        """From which amount on a tobacco counts as almost empty."""
        self.low_g = round(float(grams), 1)
        self._save()

    def set_daily(self, daily: dict[str, Any]) -> None:
        """Remember the mix of the day (quietly: the sensors are just being worked out)."""
        self.daily = daily
        self._save(notify=False)

    def set_source(self, use_larder: bool | None = None, areas: list[str] | None = None) -> None:
        """Choose where the shelf comes from and which Larder areas count."""
        if use_larder is not None:
            self.use_larder = use_larder
        if areas is not None:
            self.areas = list(dict.fromkeys(areas))
        self.stock_seen = None  # another source: what is "new" in the stock starts from scratch
        self._save()

    # ---- event log ----
    @staticmethod
    def _clean_events(raw: Any) -> list[dict[str, str]]:
        """Read the saved log; drop what is unusable and keep it within its limits."""
        events: list[dict[str, str]] = []
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, dict) or item.get("kind") not in EVENT_KINDS or not item.get("id"):
                continue
            events.append(
                {
                    "ts": str(item.get("ts") or ""),
                    "kind": str(item["kind"]),
                    "id": str(item["id"]),
                    "label": str(item.get("label") or item["id"])[:80],
                }
            )
        return HookahStore._trim_events(events)

    @staticmethod
    def _trim_events(events: list[dict[str, str]]) -> list[dict[str, str]]:
        """Keep the newest events: at most a few per tobacco and a total cap."""
        kept: dict[str, int] = {}
        result: list[dict[str, str]] = []
        for event in reversed(events):
            kept[event["id"]] = kept.get(event["id"], 0) + 1
            if kept[event["id"]] <= MAX_EVENTS_PER_TOBACCO:
                result.append(event)
        return list(reversed(result[:MAX_EVENTS]))

    def log_event(self, kind: str, ids: list[str], labels: dict[str, str] | None = None) -> None:
        """Note what happened to tobaccos (from now on only; what happens in Larder alone is unknown)."""
        if kind not in EVENT_KINDS or not ids:
            return
        names = labels or {}
        base = self._base_items()
        now = dt_util.utcnow().isoformat(timespec="seconds")
        for tobacco_id_ in ids:
            tobacco = base.get(tobacco_id_)
            label = names.get(tobacco_id_) or (
                f"{tobacco.brand} {tobacco.name}".strip() if tobacco is not None else tobacco_id_
            )
            self.events.append({"ts": now, "kind": kind, "id": tobacco_id_, "label": label[:80]})
        self.events = self._trim_events(self.events)
        self._save()

    def events_for(self, tobacco_id_: str | None = None, limit: int = 200) -> list[dict[str, str]]:
        """The newest events first, for one tobacco or for all."""
        found = [e for e in reversed(self.events) if tobacco_id_ is None or e["id"] == tobacco_id_]
        return found[:limit]

    def track_stock(self) -> None:
        """With Larder as the source: note tobaccos that newly appear in or disappear from the stock."""
        if not self.larder_active():
            return
        tobaccos = self.tobaccos()
        current = {t.id for t in tobaccos if t.available}
        if self.stock_seen is None:  # first look: nothing is "new" yet
            self.stock_seen = current
            self._save()
            return
        if not current and len(self.stock_seen) > 1:
            return  # everything gone at once: Larder is starting or reloading, not a real change
        labels = {t.id: f"{t.brand} {t.name}".strip() for t in tobaccos}
        came, went = sorted(current - self.stock_seen), sorted(self.stock_seen - current)
        self.stock_seen = current
        self.log_event("stock_in", came, labels)
        self.log_event("stock_out", went, labels)
        if not (came or went):
            return
        self._save()

    def is_custom(self, tobacco_id_: str) -> bool:
        """True for tobaccos the user added (not part of the dataset)."""
        return tobacco_id_ in self.custom

    def set_owned(self, ids: list[str], owned: bool, *, reason: str | None = None) -> None:
        """Put tobaccos on the shelf or take them off; ``reason`` names the event (default added / removed)."""
        known = {t.id for t in self.tobaccos()}
        changed: list[str] = []
        for item in dict.fromkeys(ids):
            if item in known and (item in self.owned) != owned:
                (self.owned.add if owned else self.owned.discard)(item)
                changed.append(item)
        self.log_event(reason or ("added" if owned else "removed"), changed)
        self._save()

    def save_entry(
        self,
        brand: str,
        name: str,
        notes: list[str],
        base: str,
        entry_id: str | None = None,
        strength: str = "",
        origin: str = "",
    ) -> str:
        """Add a tobacco or change the notes, base, strength and origin of one; returns its id."""
        notes_clean = list(clean_notes(notes))
        base = base if base in BASES else ""
        extra = {"strength": clean_strength(strength), "origin": clean_origin(origin)}
        if entry_id and entry_id in self._catalog:
            self.overrides[entry_id] = {"notes": notes_clean, "base": base, **extra}
            self._save()
            return entry_id
        entry_id = entry_id if entry_id in self.custom else tobacco_id(brand, name)
        if entry_id in self._catalog:
            entry_id = f"custom-{entry_id}"
        self.custom[entry_id] = {
            "brand": brand.strip(),
            "name": name.strip(),
            "notes": notes_clean,
            "base": base,
            **extra,
        }
        if entry_id not in self.owned:
            self.owned.add(entry_id)
            self.log_event("added", [entry_id])
        self._save()
        return entry_id

    def import_entries(self, entries: list[dict[str, Any]]) -> dict[str, int]:
        """Apply chosen import entries; no tobacco is ever deleted.

        New tobaccos become own tobaccos (not put on the shelf). For known ones the notes
        are replaced by the imported ones (kept when the file has none); leaf base, strength
        and origin are set when given. ``on_stock`` ticks the tobacco on the own shelf (ignored
        while the stock comes from Larder).
        """
        by_name = {tobacco_id(t.brand, t.name): t.id for t in self.tobaccos()}
        added = updated = 0
        stock_on: list[str] = []
        for entry in entries:
            brand, name = str(entry["brand"]).strip(), str(entry["name"]).strip()
            if not name:
                continue
            entry_id = by_name.get(tobacco_id(brand, name)) or tobacco_id(brand, name)
            notes = list(clean_notes(entry.get("notes", ())))
            base = entry.get("base") if entry.get("base") in BASES else ""
            strength, origin = clean_strength(entry.get("strength")), clean_origin(entry.get("origin"))
            if entry.get("on_stock") is True:
                stock_on.append(entry_id)
            if entry_id in self._catalog or entry_id in self.custom:
                if entry_id in self.custom:
                    current = self.custom[entry_id]
                    old_notes, old_base = list(current.get("notes", [])), current.get("base", "")
                    old_strength, old_origin = current.get("strength", ""), current.get("origin", "")
                else:
                    current = self.overrides.get(entry_id, {})
                    old_notes = list(current.get("notes", self._catalog[entry_id].notes))
                    old_base = current.get("base", self._catalog[entry_id].base)
                    old_strength = current.get("strength", self._catalog[entry_id].strength_level)
                    old_origin = current.get("origin", self._catalog[entry_id].origin)
                result = {
                    "notes": notes or old_notes,
                    "base": base or old_base,
                    "strength": strength or old_strength,
                    "origin": origin or old_origin,
                }
                if entry_id in self.custom:
                    self.custom[entry_id] = {**self.custom[entry_id], **result}
                else:
                    self.overrides[entry_id] = result
                updated += 1
            else:
                self.custom[entry_id] = {
                    "brand": brand,
                    "name": name,
                    "notes": notes,
                    "base": base,
                    "strength": strength,
                    "origin": origin,
                }
                added += 1
        if stock_on and not self.larder_active():
            self.log_event("added", [i for i in dict.fromkeys(stock_on) if i not in self.owned])
            self.owned.update(stock_on)
        if added or updated or stock_on:
            self._save()
        stocked = len(stock_on) if not self.larder_active() else 0
        return {"added": added, "updated": updated, "stocked": stocked}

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

    def history(self) -> list[dict[str, Any]]:
        """The saved mixes, the most recently touched first."""
        return sorted(self.mixes.values(), key=lambda m: m["ts"], reverse=True)

    def add_recent(self, ids: list[str]) -> None:
        """Remember a generated mix so the next one differs. It is not saved and not shown."""
        key = mix_key(ids)
        self.recent = [r for r in self.recent if mix_key(r) != key]
        self.recent.insert(0, list(ids))
        del self.recent[MAX_RECENT:]
        self._save()

    def save_mix(
        self,
        ids: list[str],
        *,
        shares: list[float] | None = None,
        total_g: float | None = None,
        rating: int | None = None,
        favorite: bool | None = None,
        mixed: bool = False,
        name: str | None = None,
        note: str | None = None,
    ) -> dict[str, Any]:
        """Save a mix (or update it): when it was mixed, rated, marked as a favourite, named or annotated."""
        key = mix_key(ids)
        entry = self.mixes.get(key)
        if entry is None:
            entry = self.mixes[key] = _new_entry(ids)
        if mixed:
            entry["count"] += 1
            entry["mixed_ts"] = dt_util.utcnow().isoformat()
        entry["ts"] = dt_util.utcnow().isoformat()
        if shares is not None and len(shares) == len(ids):
            entry["ids"], entry["shares"] = list(ids), [round(float(s), 1) for s in shares]
        if total_g is not None:
            entry["total_g"] = round(float(total_g), 1)
        if rating is not None:
            entry["rating"] = max(0, min(5, int(rating)))
        if favorite is not None:
            entry["favorite"] = bool(favorite)
        if name is not None:
            entry["name"] = " ".join(str(name).split())[:MAX_NAME]
        if note is not None:
            entry["note"] = str(note).strip()[:MAX_NOTE]
        self._prune_mixes()
        self._save()
        return entry

    @staticmethod
    def _clean_heads(raw: Any) -> list[dict[str, Any]]:
        """Read the saved head profiles; drop what is unusable and keep exactly one default."""
        heads: list[dict[str, Any]] = []
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, dict):
                continue
            try:
                grams = round(float(item.get("grams")), 1)
                count = int(item.get("count") or 1)
            except (TypeError, ValueError):
                continue
            name = " ".join(str(item.get("name") or "").split())[:MAX_HEAD_NAME]
            if not name or not 0 < grams <= 200:
                continue
            heads.append(
                {
                    "id": str(item.get("id") or uuid.uuid4().hex[:8]),
                    "name": name,
                    "grams": grams,
                    "count": max(1, min(MAX_HEAD_COUNT, count)),
                    "default": bool(item.get("default")),
                }
            )
        heads = heads[:MAX_HEADS]
        if heads and not any(h["default"] for h in heads):
            heads[0]["default"] = True
        seen = False
        for h in heads:  # more than one default: the first one wins
            if h["default"] and seen:
                h["default"] = False
            seen = seen or h["default"]
        return heads

    def save_head(
        self, head_id: str | None, name: str, grams: float, count: int, default: bool
    ) -> dict[str, Any] | None:
        """Add or change a head profile; None when the list is full."""
        entry = {
            "id": head_id or uuid.uuid4().hex[:8],
            "name": " ".join(name.split())[:MAX_HEAD_NAME],
            "grams": round(float(grams), 1),
            "count": max(1, min(MAX_HEAD_COUNT, int(count))),
            "default": default,
        }
        for i, h in enumerate(self.heads):
            if h["id"] == entry["id"]:
                self.heads[i] = entry
                break
        else:
            if len(self.heads) >= MAX_HEADS:
                return None
            self.heads.append(entry)
        if default:
            for h in self.heads:
                h["default"] = h["id"] == entry["id"]
        self.heads = self._clean_heads(self.heads)
        self._save()
        return next(h for h in self.heads if h["id"] == entry["id"])

    def delete_head(self, head_id: str) -> bool:
        """Remove a head profile."""
        kept = [h for h in self.heads if h["id"] != head_id]
        if len(kept) == len(self.heads):
            return False
        self.heads = self._clean_heads(kept)
        self._save()
        return True

    @staticmethod
    def _clean_phase(raw: Any) -> dict[str, Any]:
        """One phase of a session (heat-up or smoking): coals and layout, or the temperature steps of an e-HMD."""
        raw = raw if isinstance(raw, dict) else {}
        steps: list[dict[str, int | None]] = []
        for step in raw.get("steps") if isinstance(raw.get("steps"), list) else []:
            if not isinstance(step, dict):
                continue
            minutes, deg = step.get("minutes"), step.get("deg")
            if isinstance(minutes, int | float) and not isinstance(minutes, bool) or isinstance(deg, int | float):
                steps.append(
                    {
                        "minutes": max(0, min(600, int(minutes))) if isinstance(minutes, int | float) else None,
                        "deg": max(50, min(500, int(deg))) if isinstance(deg, int | float) else None,
                    }
                )
        minutes = raw.get("minutes")
        phase: dict[str, Any] = {
            "coals": " ".join(str(raw.get("coals") or "").split())[:MAX_DIARY_TEXT],
            "layout": " ".join(str(raw.get("layout") or "").split())[:MAX_DIARY_TEXT],
            "minutes": max(0, min(600, int(minutes))) if isinstance(minutes, int | float) else None,
            "steps": steps[:MAX_STEPS],
        }
        return phase

    @staticmethod
    def _phase_empty(phase: dict[str, Any]) -> bool:
        return not (phase["coals"] or phase["layout"] or phase["minutes"] is not None or phase["steps"])

    @classmethod
    def _clean_diary(cls, raw: Any) -> list[dict[str, Any]]:
        """Diary entries of a mix, oldest first: setup, heat-up, smoking and a short result.

        Entries of 0.16 (coal, coals, heat, minutes, result) become one free text in ``result``.
        """
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict) or not e.get("ts"):
                continue
            setup = e.get("setup") if isinstance(e.get("setup"), dict) else {}
            result = str(e.get("result") or "").strip()
            if "coal" in e or "heat" in e:  # the old shape
                old = [
                    f"{e.get('coal')}" + (f" x{e['coals']}" if e.get("coals") else "") if e.get("coal") else "",
                    str(e.get("heat") or ""),
                    f"{e['minutes']} min" if isinstance(e.get("minutes"), int | float) else "",
                    result,
                ]
                result = " · ".join(x for x in old if x)
            device, head = str(setup.get("device") or ""), str(setup.get("head") or "")
            out.append(
                {
                    "ts": str(e["ts"]),
                    "setup": {
                        "device": device if device in DIARY_DEVICES else "",
                        "head": head if head in DIARY_HEADS else "",
                        "head_desc": " ".join(str(setup.get("head_desc") or "").split())[:MAX_DIARY_DESC],
                    },
                    "start": cls._clean_phase(e.get("start")),
                    "smoke": cls._clean_phase(e.get("smoke")),
                    "result": result[:MAX_DIARY_RESULT],
                }
            )
        return out[-MAX_DIARY:]

    def diary_hints(self, limit: int = 8) -> dict[str, list[str]]:
        """What was entered before (head descriptions, coal setups, layouts), most used first."""
        counts: dict[str, Counter[str]] = {"head_desc": Counter(), "coals": Counter(), "layout": Counter()}
        for mix in self.mixes.values():
            for e in mix.get("diary", []):
                counts["head_desc"][e["setup"]["head_desc"]] += 1
                for phase in (e["start"], e["smoke"]):
                    counts["coals"][phase["coals"]] += 1
                    counts["layout"][phase["layout"]] += 1
        return {k: [v for v, _ in c.most_common(limit + 1) if v][:limit] for k, c in counts.items()}

    def add_diary(
        self,
        key: str,
        *,
        setup: dict[str, Any] | None = None,
        start: dict[str, Any] | None = None,
        smoke: dict[str, Any] | None = None,
        result: str = "",
    ) -> dict[str, Any] | None:
        """Note how a session with this mix went. Returns ``None`` for an unknown mix or an empty entry."""
        entry = self.mixes.get(key)
        if entry is None:
            return None
        now = dt_util.utcnow().isoformat()
        new = self._clean_diary([{"ts": now, "setup": setup, "start": start, "smoke": smoke, "result": result}])[0]
        if not (
            new["result"]
            or new["setup"]["device"]
            or new["setup"]["head"]
            or new["setup"]["head_desc"]
            or not self._phase_empty(new["start"])
            or not self._phase_empty(new["smoke"])
        ):
            return None
        entry["diary"] = (entry.get("diary", []) + [new])[-MAX_DIARY:]
        entry["ts"] = now
        self._save()
        return entry

    def delete_diary(self, key: str, ts: str) -> dict[str, Any] | None:
        """Remove one diary entry."""
        entry = self.mixes.get(key)
        if entry is None:
            return None
        entry["diary"] = [e for e in entry.get("diary", []) if e["ts"] != ts]
        self._save()
        return entry

    @staticmethod
    def _clean_extras(raw: Any) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict):
                continue
            clean: dict[str, Any] = {}
            opened = str(e.get("opened") or "")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", opened):
                clean["opened"] = opened
            for field, top in (("price", 10000.0), ("pack_g", 5000.0)):
                value = e.get(field)
                if isinstance(value, int | float) and not isinstance(value, bool) and 0 < value <= top:
                    clean[field] = round(float(value), 2)
            if clean:
                out[str(tid)] = clean
        return out

    def set_extra(self, tobacco_id_: str, **fields: Any) -> dict[str, Any]:
        """Set opened date, price per pack and pack size of a tobacco; ``None`` or ``""`` clears a field."""
        merged = dict(self.extras.get(tobacco_id_, {}))
        for name, value in fields.items():
            if value in (None, ""):
                merged.pop(name, None)
            else:
                merged[name] = value
        cleaned = self._clean_extras({tobacco_id_: merged}).get(tobacco_id_)
        if cleaned:
            self.extras[tobacco_id_] = cleaned
        else:
            self.extras.pop(tobacco_id_, None)
        self._save()
        return cleaned or {}

    def delete_mix(self, key: str) -> bool:
        """Remove a mix from the history."""
        if key not in self.mixes:
            return False
        del self.mixes[key]
        self._save()
        return True

    def _prune_mixes(self) -> None:
        extra = len(self.mixes) - MAX_MIXES
        if extra <= 0:
            return
        droppable = [
            m
            for m in reversed(self.history())
            if not m["favorite"] and not m["rating"] and not m.get("name") and not m.get("note") and not m.get("diary")
        ]
        for entry in droppable[:extra]:
            self.mixes.pop(mix_key(entry["ids"]), None)

    def ratings(self) -> list[tuple[list[str], int]]:
        """Rated mixes for the taste nudge; a favourite without stars counts as 5."""
        out = []
        for m in self.mixes.values():
            value = m["rating"] or (5 if m["favorite"] else 0)
            if value:
                out.append((list(m["ids"]), value))
        return out
