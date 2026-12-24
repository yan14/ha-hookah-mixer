"""Persistent user data: what is on the shelf, own tobaccos, notes changes, recent mixes."""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from math import isfinite
import re
from typing import Any
import uuid

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .engine import (
    BASES,
    Booking,
    LarderInfo,
    Template,
    Tobacco,
    clean_notes,
    clean_origin,
    clean_strength,
    clean_wishes,
    entry_to_tobacco,
    in_places,
    lasts_days,
    load_catalog,
    match_items,
    parse_template,
    place_key,
    same_name,
    sessions_of,
    template_json,
    tobacco_id,
    unmatched_tobacco,
)
from .engine.larder import LarderItem
from .larder_source import LarderSnapshot

STORAGE_VERSION = 1
STORAGE_KEY = "hookah_mixer"
MAX_RECENT = 20
MAX_MIXES = 100  # above that the oldest suggestions drop out
MAX_KEPT = 1000  # what the user kept only goes when an automation saves mixes without end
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
EVENT_KINDS = ("added", "removed", "used_up", "stock_in", "stock_out", "opened", "taken", "undone", "put_away")
MAX_BOOKINGS = 50
BOOKING_DAYS = 30  # as long as Larder can take a booking back
MAX_EANS = 2000
MAX_TEMPLATES = 20
MAX_TEMPLATE_NAME = 40
MAX_GUESTS = 30
MAX_GUEST_NAME = 40
MAX_VARIANTS = 9  # with the same tobaccos, next to the original
DEFAULT_LOW_G = 20.0  # below this a tobacco counts as almost empty
DEFAULT_PACK_G = 200.0  # a full pack when nobody knows its size (only for the rings on the shelf)
MIXER_VIEWS = ("smoke", "bowl")  # how the panel draws a mix


def _number(value: Any) -> bool:
    """A finite number (JSON files may hold NaN or Infinity)."""
    return isinstance(value, int | float) and not isinstance(value, bool) and isfinite(value)


def mix_key(ids: list[str]) -> str:
    """The same tobaccos in any order are the same mix."""
    return "|".join(sorted(str(i) for i in ids))


def entry_key(entry: dict[str, Any]) -> str:
    """The key of a saved mix: a variation with the same tobaccos has a number at the end."""
    return mix_key(entry["ids"]) + (f"#{entry['variant']}" if entry.get("variant") else "")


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
        "suggested": False,  # made by mix and match, nobody kept it yet
        "name": "",
        "note": "",
        "diary": [],
        "variant": 0,
        "of": "",
    }


class HookahStore:
    """The built-in dataset plus everything the user changed, saved in ``.storage``."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._catalog: dict[str, Tobacco] = {}
        self.owned: set[str] = set()
        self.custom: dict[str, dict[str, Any]] = {}
        self.overrides: dict[str, dict[str, Any]] = {}
        self.mixes: dict[str, dict[str, Any]] = {}  # key (sorted ids) -> saved or suggested mix
        self.heads: list[dict[str, Any]] = []  # bowl / pod profiles: id, name, grams per piece, count, default
        self.avoid: list[str] = []  # flavours that must never be in a mix (see ``engine.wishes``)
        self.guests: list[dict[str, Any]] = []  # id, name, likes, dislikes; the names never leave Home Assistant
        self.templates: list[dict[str, Any]] = []  # own recipe templates: id, name, direction, slots
        self.extras: dict[str, dict[str, Any]] = {}  # per tobacco: opened (date), price, pack_g
        self.events: list[dict[str, str]] = []  # event log, oldest first: ts, kind, id, label
        self.stock_seen: set[str] | None = None  # tobaccos that were in Larder's stock at the last look
        self.recent: list[list[str]] = []  # generated mixes, newest first; only to avoid repeats, never shown
        self.use_larder = True  # read the stock from Larder when it is there
        self.areas: list[str] = []  # Larder areas to use; empty = all
        self.low_g = DEFAULT_LOW_G
        self.pack_g = DEFAULT_PACK_G
        self.mixer_view = MIXER_VIEWS[0]  # how the panel draws a mix
        self.todo_list = ""  # to-do list for the shopping, when Larder cannot do it
        self.bag: dict[str, Any] = {"bowls": {}, "bowl_g": None}  # travel bag: bowls per mix key
        self.daily: dict[str, Any] = {}  # mix of the day: date, ids, shares
        self.eans: dict[str, str] = {}  # barcode -> tobacco id, learned from Larder
        self.bookings: list[dict[str, Any]] = []  # deductions in Larder that can be undone, oldest first
        self.booking = 0  # own calls to Larder that are running right now
        self._larder: LarderSnapshot | None = None  # last answer, not saved
        self._changes = 0  # goes up with every change; what was worked out before is then out of date
        self._cached: dict[str, tuple[Any, Any]] = {}  # name -> (state it was worked out for, result)
        self.busy = asyncio.Lock()  # deductions in Larder one after the other
        self._listeners: list[Callable[[], None]] = []
        self._placeholders: set[str] = set()
        self._estimates: set[str] = set()  # stock is an upper bound (place = compartment)
        self._lines: dict[str, list[LarderItem]] = {}  # Larder lines per tobacco id, for "used up"

    @property
    def larder(self) -> LarderSnapshot | None:
        """The last answer of Larder."""
        return self._larder

    @larder.setter
    def larder(self, snapshot: LarderSnapshot | None) -> None:
        old, self._larder = self._larder, snapshot
        same = old is not None and snapshot is not None
        if not (same and (old.ok, old.features, old.items) == (snapshot.ok, snapshot.features, snapshot.items)):
            self._changes += 1

    def _state(self) -> tuple[Any, ...]:
        """What the tobaccos and their stock depend on, cheap enough to compare on every call."""
        return (
            self._changes,
            self.use_larder,
            tuple(self.areas),
            len(self.owned),
            len(self.custom),
            len(self.overrides),
            len(self.eans),
        )

    def _remember(self, name: str, state: Any, work: Callable[[], Any]) -> Any:
        """The result of ``work``, worked out once per state."""
        found = self._cached.get(name)
        if found is None or found[0] != state:
            found = self._cached[name] = (state, work())
        return found[1]

    async def async_load(self, hass: HomeAssistant) -> None:
        """Read the dataset (off the event loop) and the saved user data."""
        catalog = await hass.async_add_executor_job(load_catalog)
        self._catalog = {t.id: t for t in catalog}
        data = await self._store.async_load() or {}
        self.recent = [list(ids) for ids in data.get("recent", []) if len(ids) >= 2][:MAX_RECENT]
        mixes, legacy = self._clean_mixes(data.get("mixes"))
        for kept in sorted(legacy, key=lambda m: m["ts"]):
            self.recent.insert(0, kept["ids"])
        del self.recent[MAX_RECENT:]
        self._set_user_data({**self.clean_user_data({**data, "mixes": []}), "mixes": mixes})
        self.bookings = self._clean_bookings(data.get("bookings"))
        for b in self.bookings:  # what was deducted was no mere suggestion
            if (mix := self.mixes.get(b["key"])) and mix["suggested"]:
                mix.update(suggested=False, count=1, mixed_ts=b["ts"])
        seen = data.get("stock_seen")
        self.stock_seen = {str(i) for i in seen} if isinstance(seen, list) else None
        daily = data.get("daily")
        self.daily = daily if isinstance(daily, dict) and isinstance(daily.get("ids"), list) else {}
        self.bag = self._clean_bag(data.get("bag"))

    # ---- everything the user entered: saved, exported and restored in the same shape ----
    @classmethod
    def _clean_mixes(cls, raw: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The saved mixes, and the generated ones that versions before 0.8.0 stored as well."""
        mixes: dict[str, dict[str, Any]] = {}
        legacy: list[dict[str, Any]] = []
        for entry in raw if isinstance(raw, list) else []:
            if not (isinstance(entry, dict) and isinstance(entry.get("ids"), list) and len(entry["ids"]) >= 2):
                continue
            ids = [str(i) for i in entry["ids"]]
            shares = entry.get("shares")
            if not (isinstance(shares, list) and len(shares) == len(ids) and all(_number(x) for x in shares)):
                shares = None
            total = entry.get("total_g")
            rating, count, variant = entry.get("rating"), entry.get("count"), entry.get("variant")
            kept = {
                "ids": ids,
                "shares": shares,
                "total_g": total if _number(total) and 0 < total <= 1000 else None,
                "rating": max(0, min(5, int(rating))) if _number(rating) else 0,
                "favorite": bool(entry.get("favorite")),
                "ts": str(entry.get("ts") or ""),
                "mixed_ts": str(entry.get("mixed_ts") or (entry.get("ts") if entry.get("count") else "") or ""),
                "count": max(0, int(count)) if _number(count) else 0,
                "name": " ".join(str(entry.get("name") or "").split())[:MAX_NAME],
                "note": str(entry.get("note") or "").strip()[:MAX_NOTE],
                "diary": cls._clean_diary(entry.get("diary")),
                "variant": int(variant) if _number(variant) and 0 < variant <= MAX_VARIANTS else 0,
                "of": str(entry.get("of") or ""),
            }
            untouched = not any(kept[f] for f in ("rating", "favorite", "name", "note", "diary", "of"))
            if "suggested" in entry:
                kept["suggested"] = bool(entry["suggested"]) and untouched and not kept["count"]
            else:
                # before 1.4.0 every suggestion counted as mixed once, and a diary entry did not count
                kept["suggested"] = untouched and kept["count"] <= 1
                kept["count"] = 0 if kept["suggested"] else max(kept["count"], len(kept["diary"]))
            if kept["suggested"]:
                kept["mixed_ts"] = ""
            # since 0.8.0 only mixes the user kept are saved; earlier versions also stored generated ones
            if any(kept[f] for f in ("rating", "favorite", "name", "note", "diary")) or entry.get("saved"):
                mixes[entry_key(kept)] = {**kept, "saved": True}
            else:
                legacy.append(kept)
        for key, mix in mixes.items():  # a variation belongs to an original, never to another variation
            root = mixes.get(mix["of"])
            if mix["of"] == key or root is None or root["of"]:
                mix["of"] = ""
        return list(mixes.values()), legacy

    @staticmethod
    def _clean_guests(raw: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            gid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_GUEST_NAME]
            if not re.fullmatch(r"[0-9a-z]{1,20}", gid) or not name or any(x["id"] == gid for x in out):
                continue
            dislikes = clean_wishes(e.get("dislikes"))
            likes = [w for w in clean_wishes(e.get("likes")) if w not in dislikes]
            out.append({"id": gid, "name": name, "likes": likes, "dislikes": list(dislikes)})
        return out[:MAX_GUESTS]

    @staticmethod
    def _clean_custom(raw: Any) -> dict[str, dict[str, Any]]:
        """Own tobaccos: a name is needed, everything else may be empty."""
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict) or not tid or not str(e.get("name") or "").strip():
                continue
            out[str(tid)] = {
                "brand": str(e.get("brand") or "").strip(),
                "name": str(e["name"]).strip(),
                "notes": list(clean_notes(e["notes"] if isinstance(e.get("notes"), list) else ())),
                "base": e.get("base") if e.get("base") in BASES else "",
                "strength": clean_strength(e.get("strength")),
                "origin": clean_origin(e.get("origin")),
            }
        return out

    @staticmethod
    def _clean_overrides(raw: Any) -> dict[str, dict[str, Any]]:
        """Changes to tobaccos of the dataset; a field that is not there keeps the value of the dataset."""
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict):
                continue
            clean: dict[str, Any] = {}
            if isinstance(e.get("notes"), list):
                clean["notes"] = list(clean_notes(e["notes"]))
            if "base" in e:
                clean["base"] = e["base"] if e["base"] in BASES else ""
            if "strength" in e:
                clean["strength"] = clean_strength(e["strength"])
            if "origin" in e:
                clean["origin"] = clean_origin(e["origin"])
            if clean:
                out[str(tid)] = clean
        return out

    @classmethod
    def clean_user_data(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Read user data (from the storage or a backup file); whatever is unusable is dropped."""
        owned, eans = data.get("owned"), data.get("eans")
        settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
        areas, low, pack = settings.get("areas"), settings.get("low_g"), settings.get("pack_g")
        todo, view = str(settings.get("todo_list") or ""), settings.get("mixer_view")
        return {
            "owned": sorted({str(i) for i in owned}) if isinstance(owned, list) else [],
            "custom": cls._clean_custom(data.get("custom")),
            "overrides": cls._clean_overrides(data.get("overrides")),
            "mixes": cls._clean_mixes(data.get("mixes"))[0],
            "heads": cls._clean_heads(data.get("heads")),
            "templates": cls._clean_templates(data.get("templates")),
            "guests": cls._clean_guests(data.get("guests")),
            "events": cls._clean_events(data.get("events")),
            "extras": cls._clean_extras(data.get("extras")),
            "eans": {str(k): str(v) for k, v in list(eans.items())[-MAX_EANS:]} if isinstance(eans, dict) else {},
            "settings": {
                "use_larder": bool(settings.get("use_larder", True)),
                "areas": [str(a) for a in areas] if isinstance(areas, list) else [],
                "low_g": float(low) if _number(low) and 0 < low <= 1000 else DEFAULT_LOW_G,
                "pack_g": float(pack) if _number(pack) and 1 <= pack <= 5000 else DEFAULT_PACK_G,
                "todo_list": todo if todo.startswith("todo.") else "",
                "mixer_view": view if view in MIXER_VIEWS else MIXER_VIEWS[0],
                "avoid": list(clean_wishes(settings.get("avoid"))),
            },
        }

    def _set_user_data(self, data: dict[str, Any]) -> None:
        """Take over cleaned user data."""
        self._changes += 1
        self.owned = set(data["owned"])
        self.custom, self.overrides = data["custom"], data["overrides"]
        self.mixes = {entry_key(m): m for m in data["mixes"]}
        self.guests, self.avoid = data["guests"], data["settings"]["avoid"]
        self.heads, self.templates = data["heads"], data["templates"]
        self.events, self.extras, self.eans = data["events"], data["extras"], data["eans"]
        self.use_larder = data["settings"]["use_larder"]
        self.areas = data["settings"]["areas"]
        self.low_g = data["settings"]["low_g"]
        self.pack_g = data["settings"]["pack_g"]
        self.todo_list = data["settings"]["todo_list"]
        self.mixer_view = data["settings"]["mixer_view"]

    def user_data(self) -> dict[str, Any]:
        """Everything the user entered, as plain data."""
        return {
            "owned": sorted(self.owned),
            "custom": self.custom,
            "overrides": self.overrides,
            "mixes": list(self.mixes.values()),
            "heads": self.heads,
            "templates": self.templates,
            "guests": self.guests,
            "events": self.events,
            "extras": self.extras,
            "eans": self.eans,
            "settings": {
                "use_larder": self.use_larder,
                "areas": self.areas,
                "low_g": self.low_g,
                "pack_g": self.pack_g,
                "todo_list": self.todo_list,
                "mixer_view": self.mixer_view,
                "avoid": self.avoid,
            },
        }

    def restore(self, data: dict[str, Any]) -> None:
        """Replace everything the user entered by the (cleaned) data of a backup."""
        self._set_user_data(data)
        self._prune_mixes()
        self.recent, self.daily = [], {}
        self._save()

    # ---- travel bag and shopping list ----
    @staticmethod
    def _clean_bag(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, dict) else {}
        bowls, grams = raw.get("bowls"), raw.get("bowl_g")
        kept = (
            {str(k): min(99, int(n)) for k, n in bowls.items() if _number(n) and n >= 1}
            if isinstance(bowls, dict)
            else {}
        )
        return {"bowls": kept, "bowl_g": round(float(grams), 1) if _number(grams) and 1 <= grams <= 500 else None}

    def set_bag(self, bowls: dict[str, int], bowl_g: float | None) -> None:
        """Remember what is planned for the trip (only for mixes that are saved)."""
        self.bag = self._clean_bag({"bowls": {k: n for k, n in bowls.items() if k in self.mixes}, "bowl_g": bowl_g})
        self._save(notify=False, shelf=False)

    def set_todo_list(self, entity_id: str) -> None:
        """The to-do list that takes the shopping when Larder does not."""
        self.todo_list = entity_id
        self._save(notify=False, shelf=False)

    def set_mixer_view(self, view: str) -> None:
        """How the panel draws a mix: with smoke or as a bowl."""
        self.mixer_view = view
        self._save(notify=False, shelf=False)

    # ---- unwanted flavours and guests ----
    def set_avoid(self, wishes: list[str]) -> list[str]:
        """The flavours that must never be in a mix."""
        self.avoid = list(clean_wishes(wishes))
        self._save(shelf=False)
        return self.avoid

    def save_guest(self, guest_id: str | None, name: str, likes: list[str], dislikes: list[str]) -> dict[str, Any]:
        """Add or change a guest; ``ValueError`` without a name, for a name twice or when there are too many."""
        known = [g["id"] for g in self.guests]
        if guest_id is not None and guest_id not in known:
            raise ValueError("Unknown guest")
        if guest_id is None and len(known) >= MAX_GUESTS:
            raise ValueError("Too many guests")
        gid = guest_id or uuid.uuid4().hex[:8]
        cleaned = self._clean_guests([{"id": gid, "name": name, "likes": likes, "dislikes": dislikes}])
        if not cleaned:
            raise ValueError("A guest needs a name")
        if any(g["name"].casefold() == cleaned[0]["name"].casefold() and g["id"] != gid for g in self.guests):
            raise ValueError("The name is already used")
        if guest_id is None:
            self.guests.append(cleaned[0])
        else:
            self.guests[known.index(gid)] = cleaned[0]
        self._save(notify=False, shelf=False)
        return cleaned[0]

    def delete_guest(self, guest_id: str) -> bool:
        """Remove a guest."""
        kept = [g for g in self.guests if g["id"] != guest_id]
        if len(kept) == len(self.guests):
            return False
        self.guests = kept
        self._save(notify=False, shelf=False)
        return True

    # ---- own recipe templates ----
    @staticmethod
    def _clean_templates(raw: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            tid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_TEMPLATE_NAME]
            if not re.fullmatch(r"own-[0-9a-z]{1,20}", tid) or not name or any(x["id"] == tid for x in out):
                continue
            parsed = parse_template(tid, e.get("direction"), e.get("slots"))
            if parsed is not None:
                out.append({**template_json(parsed), "name": name})
        return out[:MAX_TEMPLATES]

    def own_templates(self) -> list[Template]:
        """The own templates for the mixer."""
        found = (parse_template(t["id"], t["direction"], t["slots"]) for t in self.templates)
        return [t for t in found if t is not None]

    def save_template(self, template_id: str | None, name: str, direction: str, slots: list[Any]) -> dict[str, Any]:
        """Add or change an own template; ``ValueError`` if it cannot work or there are too many."""
        known = [t["id"] for t in self.templates]
        if template_id is not None and template_id not in known:
            raise ValueError("Unknown template")
        if template_id is None and len(known) >= MAX_TEMPLATES:
            raise ValueError("Too many templates")
        tid = template_id or f"own-{uuid.uuid4().hex[:8]}"
        cleaned = self._clean_templates([{"id": tid, "name": name, "direction": direction, "slots": slots}])
        if not cleaned:
            raise ValueError("The template is not complete")
        if any(t["name"].casefold() == cleaned[0]["name"].casefold() and t["id"] != tid for t in self.templates):
            raise ValueError("The name is already used")
        if template_id is None:
            self.templates.append(cleaned[0])
        else:
            self.templates[known.index(tid)] = cleaned[0]
        self._save(shelf=False)
        return cleaned[0]

    def delete_template(self, template_id: str) -> bool:
        """Remove an own template."""
        kept = [t for t in self.templates if t["id"] != template_id]
        if len(kept) == len(self.templates):
            return False
        self.templates = kept
        self._save(shelf=False)
        return True

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` whenever something changed; returns the function that removes it."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def notify(self) -> None:
        """Tell the listeners (the sensors) that something changed."""
        for listener in list(self._listeners):
            listener()

    def _save(self, *, notify: bool = True, shelf: bool = True) -> None:
        """Save soon. ``shelf=False``: nothing changed that the tobaccos, their stock or their pack data depend on."""
        if shelf:
            self._changes += 1
        if notify:
            self.notify()
        self._store.async_delay_save(
            lambda: {
                **self.user_data(),
                "recent": self.recent,
                "bookings": self.bookings,
                "stock_seen": sorted(self.stock_seen) if self.stock_seen is not None else None,
                "daily": self.daily,
                "bag": self.bag,
            },
            1,
        )

    def larder_active(self) -> bool:
        """True while the shelf comes from Larder (switched on and Larder answered)."""
        return self.use_larder and self.larder is not None and self.larder.ok

    def larder_missing(self) -> str:
        """Why there is no Larder: ``missing`` = not installed, ``unavailable`` = installed, but no answer."""
        return "unavailable" if self.larder is None or self.larder.installed else "missing"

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
        """All tobaccos with their stock (worked out once, until something changes).

        Own shelf: tobaccos not ticked have ``stock_g == 0`` so the engine skips them. From Larder:
        the grams in the chosen areas (``None`` = on stock, amount unknown); Larder products we do not
        know yet come as tobaccos without notes.
        """
        return list(self._remember("tobaccos", self._state(), self._read_tobaccos))

    def _read_tobaccos(self) -> list[Tobacco]:
        items = self._base_items()
        self._placeholders = set()
        if not self.larder_active() or self.larder is None:
            return sorted(
                (replace(t, stock_g=None if t.id in self.owned else 0.0) for t in items.values()),
                key=lambda t: t.sort_key,
            )
        matched, unmatched = match_items(self.larder.items, list(items.values()), self.eans)
        lines: dict[str, list] = dict(matched)
        for item in unmatched:
            placeholder = unmatched_tobacco(item)
            items.setdefault(placeholder.id, placeholder)
            lines.setdefault(placeholder.id, []).append(item)
        self._lines = lines
        self._placeholders = {i for i in lines if i not in self._catalog and i not in self.custom}
        selected = self.selected_places()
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
        """The packs per tobacco as Larder lists them (7.13), for the dashboard."""
        if not self.larder_active():
            return {}
        self.tobaccos()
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
                        "pack_g": c.size_g,
                        "filled_at": c.filled_at,
                        "use_by": c.use_by,
                        "image": c.image,
                    }
                    for area, c in found
                ]
        return out

    def pack_data(self) -> dict[str, dict[str, Any]]:
        """Opened date, price and pack size that count: Larder's values first, else the own ones.

        ``larder`` names the fields that came from Larder, so the dashboard can show them read-only. ``rest_g`` is a
        pack size from Larder that does not count because it is only what is left.
        """
        found = self._remember("pack_data", self._state(), self._read_pack_data)
        return {tid: dict(e) for tid, e in found.items()}

    def _read_pack_data(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {tid: dict(e) for tid, e in self.extras.items()}
        infos = self.infos()
        for tid, packs in self.packs().items():
            found: dict[str, Any] = {}
            days = sorted(p["opened_on"] for p in packs if p["opened_on"])
            if days:
                found["opened"] = days[0]
            elif self.larder_can("grams") and not any(p["opened"] for p in packs):
                found["opened"] = ""  # Larder knows that all packs are closed: an old own date does not count
            priced = next((p for p in packs if p["price"]), None)
            history = [p for p in infos[tid].price_history if p.price] if tid in infos else []
            if priced:
                found["price"] = priced["price"]
            elif history and not out.get(tid, {}).get("price"):
                found["price"] = history[-1].price  # the packs have none, but it was bought before
            sized = priced if priced and priced["pack_g"] else next((p for p in packs if p["pack_g"]), None)
            if sized:
                found["pack_g"] = sized["pack_g"]
            elif tid in infos and infos[tid].pack_g and infos[tid].pack_g not in self._only_rests(tid):
                found["pack_g"] = infos[tid].pack_g
            rests = self._only_rests(tid) if "pack_g" not in found and not out.get(tid, {}).get("pack_g") else None
            if found or rests:
                entry = {**out.get(tid, {}), **found, "larder": sorted(found)}
                if rests:
                    entry["rest_g"] = max(rests)
                if priced:
                    entry.update({k: priced[k] for k in ("price_source", "store") if priced[k]})
                out[tid] = entry
        return out

    def _only_rests(self, tobacco_id_: str) -> set[float]:
        """Pack sizes from Larder that are only what is left; it also reports them for the whole product."""
        packs = [c for line in self._lines.get(tobacco_id_, ()) for _, c in line.containers()]
        return {c.pack_g for c in packs if c.pack_g and c.size_g is None}

    def infos(self) -> dict[str, LarderInfo]:
        """What Larder knows per tobacco as a product: minimum stock, prices (7.16)."""
        self.tobaccos()
        out: dict[str, LarderInfo] = {}
        for tid, lines in self._lines.items() if self.larder_active() else ():
            # the same tobacco under two names: the line that says more counts
            out[tid] = max(
                (line.info for line in lines),
                key=lambda i: (i.low, i.min_amount is not None, i.min_packs, len(i.store_prices), len(i.price_history)),
            )
        return out

    def is_low(self, tobacco: Tobacco, info: LarderInfo | None = None) -> bool:
        """Almost empty: below the product's own minimum in Larder, else below the threshold here.

        A minimum in grams says it all. One in packs does not notice that the last pack is nearly
        empty, so the threshold counts as well.
        """
        if not self.larder_active() or not tobacco.available:
            return False
        if info is not None and info.min_amount is not None:
            return info.low
        if info is not None and info.min_packs and info.low:
            return True
        return tobacco.stock_g is not None and tobacco.stock_g < self.low_g

    def bookings_of(self) -> tuple[list[Booking], dict[tuple[str, str], str]]:
        """What was taken out of the chosen places, and which tobacco a product (name, brand) is."""
        if not self.larder_active() or self.larder is None or not self.larder.history:
            return [], {}
        state = (self._state(), self.larder.history_fetched, len(self.larder.history))
        return self._remember("bookings", state, self._read_bookings)

    def _read_bookings(self) -> tuple[list[Booking], dict[tuple[str, str], str]]:
        found = in_places(self.larder.history, self.selected_places())
        items = {(b.product, b.brand): b.item for b in found}
        matched, _ = match_items(items.values(), self.tobaccos(), self.eans)
        return found, {(i.product, i.brand): tid for tid, lines in matched.items() for i in lines}

    def lasts(self, tobaccos: list[Tobacco], now: datetime) -> dict[str, int]:
        """For how many days the stock lasts: from the grams taken out, else what Larder says."""
        bookings, tobacco_of = self.bookings_of()
        by_id: dict[str, list[Booking]] = {}
        for b in bookings:
            if tid := tobacco_of.get((b.product, b.brand)):
                by_id.setdefault(tid, []).append(b)
        packs, infos = self.pack_data(), self.infos()
        out: dict[str, int] = {}
        for t in tobaccos:
            if not t.available:
                continue
            days = lasts_days(by_id.get(t.id, ()), t.stock_g, (packs.get(t.id) or {}).get("pack_g"), now)
            if days is None and t.id in infos:
                days = infos[t.id].lasts_days
            if days is not None:
                out[t.id] = days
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
        self._save(shelf=False)

    def set_pack(self, grams: float) -> None:
        """How much a full pack holds when neither Larder nor the user says it."""
        self.pack_g = round(float(grams), 1)
        self._save(shelf=False)

    def set_daily(self, daily: dict[str, Any]) -> None:
        """Remember the mix of the day (quietly: the sensors are just being worked out)."""
        self.daily = daily
        self._save(notify=False, shelf=False)

    def set_source(self, use_larder: bool | None = None, areas: list[str] | None = None) -> None:
        """Choose where the shelf comes from and which Larder areas count."""
        if use_larder is not None:
            self.use_larder = use_larder
        if areas is not None:
            self.areas = list(dict.fromkeys(areas))
        self.stock_seen = None  # another source: what is "new" in the stock starts from scratch
        self._save()

    # ---- barcodes ----
    def learn_eans(self) -> None:
        """Remember the barcodes of clearly matched products, so a renamed one is still found."""
        if not self.larder_active():
            return
        tobaccos = {t.id: t for t in self.tobaccos()}
        found: dict[str, str] = {}
        owners: dict[str, set[str]] = {}  # barcode -> the tobaccos that carry it right now
        for tid, lines in self._lines.items():
            for line in lines:
                for ean in line.eans:
                    owners.setdefault(ean, set()).add(tid)
                    if tid not in self._placeholders and same_name(line, tobaccos[tid]):
                        found.setdefault(ean, tid)
        # on two tobaccos it was entered by mistake, and on another one than remembered it was corrected
        twice = {ean for ean, tids in owners.items() if len(tids) > 1}
        kept = {k: v for k, v in self.eans.items() if k not in twice and v in owners.get(k, {v})}
        kept.update({k: v for k, v in found.items() if k not in twice})
        if kept == self.eans:
            return
        self.eans = kept
        for ean in list(self.eans)[: max(0, len(self.eans) - MAX_EANS)]:
            del self.eans[ean]
        self._save(notify=False)

    def tobacco_of(self, device_id: str, product: str, brand: str) -> str | None:
        """The tobacco behind a pack of a Larder event; ``None`` if it is not one we show."""
        for tid, lines in self._lines.items():
            if device_id and any(c.device_id == device_id for line in lines for a in line.areas for c in a.containers):
                return tid
        item = LarderItem(product, brand, ())
        matched, _ = match_items([item], list(self._base_items().values()))
        if matched:
            return next(iter(matched))
        placeholder = unmatched_tobacco(item).id
        return placeholder if placeholder in self._placeholders else None

    # ---- deductions in Larder that can be taken back ----
    @staticmethod
    def _clean_bookings(raw: Any) -> list[dict[str, Any]]:
        """Read the saved deductions; old and unusable ones go."""
        cutoff = (dt_util.utcnow() - timedelta(days=BOOKING_DAYS)).isoformat()
        out: list[dict[str, Any]] = []
        for b in raw if isinstance(raw, list) else []:
            if not isinstance(b, dict) or str(b.get("ts") or "") < cutoff or not isinstance(b.get("items"), list):
                continue
            items = [
                {"id": str(i["id"]), "grams": float(i.get("grams") or 0), "undo_id": str(i["undo_id"])}
                for i in b["items"]
                if isinstance(i, dict) and i.get("id") and i.get("undo_id")
            ]
            if items and b.get("id"):
                out.append({"id": str(b["id"]), "ts": str(b["ts"]), "key": str(b.get("key") or ""), "items": items})
        return out[-MAX_BOOKINGS:]

    def add_booking(self, key: str, items: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Remember what a deduction booked; only what Larder can take back is worth it."""
        items = [i for i in items if i.get("undo_id")]
        if not items:
            return None
        now = dt_util.utcnow()
        booking = {"id": f"{int(now.timestamp() * 1000):x}", "ts": now.isoformat(), "key": key, "items": items}
        self.bookings = self._clean_bookings([*self.bookings, booking])
        self._save(shelf=False)
        return booking

    def drop_undone(self, undo_ids: set[str]) -> None:
        """These were taken back, here or in Larder. A diary entry of the deduction stays, but says so."""
        kept = []
        for b in self.bookings:
            items = [i for i in b["items"] if i["undo_id"] not in undo_ids]
            if items:
                kept.append(b if len(items) == len(b["items"]) else {**b, "items": items})
            if not items and (mix := self.mixes.get(b["key"])):
                written = any(
                    e["booked"] and e["booked"]["id"] == b["id"] and not self._entry_empty(e) for e in mix["diary"]
                )
                if not written:
                    self._smoked(mix, -1)
            if len(items) < len(b["items"]):
                for e in (self.mixes.get(b["key"]) or {}).get("diary", ()):
                    if e["booked"] and e["booked"]["id"] == b["id"]:
                        e["booked"]["undone"] = "part" if items else "all"
        if kept != self.bookings:
            self.bookings = kept
            self._save(shelf=False)

    def bookings_json(self) -> list[dict[str, Any]]:
        """The deductions that can still be undone, newest first (empty if Larder cannot undo)."""
        if not self.larder_can("undo"):
            return []
        self.bookings = self._clean_bookings(self.bookings)
        return [
            {**b, "items": [{"id": i["id"], "grams": i["grams"]} for i in b["items"]]} for b in reversed(self.bookings)
        ]

    # ---- event log ----
    def logged_lately(self, kinds: tuple[str, ...], tobacco_id_: str, seconds: int) -> bool:
        """True if one of these events was noted for the tobacco just now."""
        cutoff = (dt_util.utcnow() - timedelta(seconds=seconds)).isoformat(timespec="seconds")
        return any(
            e["id"] == tobacco_id_ and e["kind"] in kinds and e["ts"] >= cutoff for e in reversed(self.events[-50:])
        )

    def larder_event(self, data: dict[str, Any]) -> None:
        """Note a change that was made in Larder itself (event ``larder_stock_changed``, 7.16)."""
        reason, undo_id = data.get("reason"), data.get("undo_id")
        if reason == "undo":
            self.drop_undone({str(undo_id)} if undo_id else set())
        if self.booking or not self.larder_active():
            return  # our own booking: noted where it was made
        selected = self.selected_places()
        area = str(data.get("area_id") or "")
        if selected and not selected & {area, place_key(area, str(data.get("compartment") or ""))}:
            return
        kind = {"put_away": "put_away", "opened": "opened", "undo": "undone", "take": "taken"}.get(str(reason))
        if kind == "taken" and data.get("outcome") != "thrown":
            before, after = data.get("packs_before"), data.get("packs_after")
            if isinstance(before, int) and isinstance(after, int) and after < before:
                kind = "used_up"
        tid = self.tobacco_of(
            str(data.get("device_id") or ""), str(data.get("product") or ""), str(data.get("brand") or "")
        )
        if kind and tid and not self.logged_lately((kind,), tid, 10):
            self.log_event(kind, [tid])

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
        now = dt_util.utcnow().isoformat(timespec="seconds")
        for tobacco_id_ in ids:
            label = names.get(tobacco_id_) or self._name_of(tobacco_id_)
            self.events.append({"ts": now, "kind": kind, "id": tobacco_id_, "label": label[:80]})
        self.events = self._trim_events(self.events)
        self._save(shelf=False)

    def _name_of(self, tobacco_id_: str) -> str:
        """Brand and name of a tobacco of the dataset or an own one, else its id."""
        if (own := self.custom.get(tobacco_id_)) is not None:
            return f"{own['brand']} {own['name']}".strip()
        known = self._catalog.get(tobacco_id_)
        return f"{known.brand} {known.name}".strip() if known is not None else tobacco_id_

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
            self._save(shelf=False)
            return
        if not current and len(self.stock_seen) > 1:
            return  # everything gone at once: Larder is starting or reloading, not a real change
        labels = {t.id: f"{t.brand} {t.name}".strip() for t in tobaccos}
        came, went = sorted(current - self.stock_seen), sorted(self.stock_seen - current)
        self.stock_seen = current
        # "put away" already says it
        self.log_event("stock_in", [i for i in came if not self.logged_lately(("put_away",), i, 60)], labels)
        self.log_event("stock_out", went, labels)
        if came or went:
            self._save(shelf=False)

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
        on_shelf: bool = True,
    ) -> str:
        """Add a tobacco or change the notes, base, strength and origin of one; returns its id.

        ``on_shelf``: a new tobacco also goes on the own shelf (an existing one stays where it is).
        """
        notes_clean = list(clean_notes(notes))
        base = base if base in BASES else ""
        extra = {"strength": clean_strength(strength), "origin": clean_origin(origin)}
        if entry_id and entry_id in self._catalog:
            self.overrides[entry_id] = {"notes": notes_clean, "base": base, **extra}
            self._save()
            return entry_id
        known = entry_id in self.custom
        entry_id = entry_id if known else tobacco_id(brand, name)
        if entry_id in self._catalog:
            entry_id = f"custom-{entry_id}"
        self.custom[entry_id] = {
            "brand": brand.strip(),
            "name": name.strip(),
            "notes": notes_clean,
            "base": base,
            **extra,
        }
        if on_shelf and not known and entry_id not in self.owned:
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
        self._save(shelf=False)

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
        key: str | None = None,
        suggested: bool = False,
        made: bool = False,
    ) -> dict[str, Any]:
        """Save a mix (or update it): when it was smoked, rated, marked as a favourite, named or annotated.

        ``suggested`` only remembers what mix and match made; every other call means the user keeps the mix.
        ``made`` shows it as the last mix without counting it as smoked.

        ``key`` names a saved variation with these tobaccos; without it the original is meant.
        """
        known = self.mixes.get(key) if key else None
        key = key if key and known and mix_key(known["ids"]) == mix_key(ids) else mix_key(ids)
        entry = self.mixes.get(key)
        if entry is None:
            entry = self.mixes[key] = {**_new_entry(ids), "suggested": suggested}
        elif not suggested:
            entry["suggested"] = False
        if mixed:
            self._smoked(entry)
        if made:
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
        self._save(shelf=False)
        return entry

    @staticmethod
    def _smoked(entry: dict[str, Any], times: int = 1) -> None:
        """Count a session with this mix (or take one back)."""
        entry["count"] = max(0, entry["count"] + times)
        if times > 0:
            entry["mixed_ts"], entry["suggested"] = dt_util.utcnow().isoformat(), False

    def count_booking(self, key: str) -> None:
        """A deduction that got no diary entry is a session as well."""
        if (entry := self.mixes.get(key)) is not None:
            self._smoked(entry)
            self._save(shelf=False)

    def smoked_counts(self) -> dict[str, int]:
        """How often each saved mix was smoked: counted here or found in Larder's history, whatever is more."""
        out = {key: m["count"] for key, m in self.mixes.items()}
        if not self.larder_can("history"):
            return out
        tobaccos = {t.id: f"{t.brand} {t.name}".strip() for t in self.tobaccos()}
        keys: dict[str, str] = {}
        for key, m in self.mixes.items():
            keys.setdefault(m["name"] or " + ".join(tobaccos.get(i, i) for i in m["ids"]), key)
        for name, times in sessions_of(self.bookings_of()[0]).items():
            if key := keys.get(name):
                out[key] = max(out[key], times)
        return out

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
            except (TypeError, ValueError, OverflowError):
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
        self._save(shelf=False)
        return next(h for h in self.heads if h["id"] == entry["id"])

    def delete_head(self, head_id: str) -> bool:
        """Remove a head profile."""
        kept = [h for h in self.heads if h["id"] != head_id]
        if len(kept) == len(self.heads):
            return False
        self.heads = self._clean_heads(kept)
        self._save(shelf=False)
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
            if _number(minutes) or _number(deg):
                steps.append(
                    {
                        "minutes": max(0, min(600, int(minutes))) if _number(minutes) else None,
                        "deg": max(50, min(500, int(deg))) if _number(deg) else None,
                    }
                )
        minutes = raw.get("minutes")
        phase: dict[str, Any] = {
            "coals": " ".join(str(raw.get("coals") or "").split())[:MAX_DIARY_TEXT],
            "layout": " ".join(str(raw.get("layout") or "").split())[:MAX_DIARY_TEXT],
            "minutes": max(0, min(600, int(minutes))) if _number(minutes) else None,
            "steps": steps[:MAX_STEPS],
        }
        return phase

    @staticmethod
    def _phase_empty(phase: dict[str, Any]) -> bool:
        return not (phase["coals"] or phase["layout"] or phase["minutes"] is not None or phase["steps"])

    @staticmethod
    def _clean_booked(raw: Any) -> dict[str, Any] | None:
        """What was deducted for a session: grams, cost, the booking and whether it was taken back."""
        if not isinstance(raw, dict) or not _number(raw.get("grams")) or not 0 < raw["grams"] <= 5000:
            return None
        cost = raw.get("cost")
        return {
            "id": str(raw.get("id") or "")[:40],
            "grams": round(float(raw["grams"]), 1),
            "cost": round(float(cost), 2) if _number(cost) and cost >= 0 else None,
            "undone": raw["undone"] if raw.get("undone") in ("part", "all") else "",
        }

    @classmethod
    def _entry_empty(cls, entry: dict[str, Any]) -> bool:
        """Nothing written down (a deduction alone is no description)."""
        setup = entry["setup"]
        return not (
            entry["result"]
            or setup["device"]
            or setup["head"]
            or setup["head_desc"]
            or not cls._phase_empty(entry["start"])
            or not cls._phase_empty(entry["smoke"])
        )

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
                    "booked": cls._clean_booked(e.get("booked")),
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
        booked: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Note how a session with this mix went. Returns ``None`` for an unknown mix or an empty entry.

        ``booked`` is a deduction in Larder. What is written down within a day goes into that entry.
        """
        entry = self.mixes.get(key)
        if entry is None:
            return None
        now = dt_util.utcnow().isoformat()
        new = self._clean_diary(
            [{"ts": now, "setup": setup, "start": start, "smoke": smoke, "result": result, "booked": booked}]
        )[0]
        empty = self._entry_empty(new)
        if empty and new["booked"] is None:
            return None
        diary = entry.get("diary", [])
        last = diary[-1] if diary else None
        yesterday = (dt_util.utcnow() - timedelta(days=1)).isoformat()
        if not empty and last and last["booked"] and self._entry_empty(last) and last["ts"] > yesterday:
            new = {**new, "ts": last["ts"], "booked": last["booked"]}
            diary = diary[:-1]
        elif new["booked"] or not self._just_booked(key, diary):
            self._smoked(entry)
        entry["suggested"] = False
        entry["diary"] = (diary + [new])[-MAX_DIARY:]
        entry["ts"] = now
        self._save(shelf=False)
        return entry

    def _just_booked(self, key: str, diary: list[dict[str, Any]]) -> bool:
        """Deducted within a day and not written down yet: the entry is about that session, which counted already."""
        last = next((b for b in reversed(self.bookings) if b["key"] == key), None)
        yesterday = (dt_util.utcnow() - timedelta(days=1)).isoformat()
        return last is not None and last["ts"] > yesterday and not any(e["ts"] >= last["ts"] for e in diary)

    def delete_diary(self, key: str, ts: str) -> dict[str, Any] | None:
        """Remove one diary entry."""
        entry = self.mixes.get(key)
        if entry is None:
            return None
        gone = [e for e in entry.get("diary", []) if e["ts"] == ts]
        entry["diary"] = [e for e in entry.get("diary", []) if e["ts"] != ts]
        self._smoked(entry, -sum(1 for e in gone if not e["booked"]))
        self._save(shelf=False)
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
                if _number(value) and 0 < value <= top:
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
        self._drop_mix(key)
        self._save(shelf=False)
        return True

    def _drop_mix(self, key: str) -> None:
        """Remove a mix; when it had variations, the oldest one becomes the original."""
        self.mixes.pop(key, None)
        heirs = [m for m in self.mixes.values() if m["of"] == key]
        for heir in heirs:
            heir["of"] = "" if heir is heirs[0] else entry_key(heirs[0])

    def save_variant(
        self, of: str, ids: list[str], shares: list[float], total_g: float | None, name: str
    ) -> dict[str, Any]:
        """Save a variation next to the mix it was made from: other shares, or another tobacco.

        ``LookupError`` for an unknown mix, ``ValueError`` when nothing was changed or there are too many.
        """
        source = self.mixes.get(of)
        if source is None:
            raise LookupError("Unknown mix")
        root = source["of"] or of
        wanted = {i: round(float(s), 1) for i, s in zip(ids, shares, strict=True)}
        used = set()
        for mix in self.mixes.values():
            if mix_key(mix["ids"]) == mix_key(ids):
                used.add(mix["variant"])
                if mix["shares"] and dict(zip(mix["ids"], mix["shares"], strict=True)) == wanted:
                    raise ValueError("There is already a mix with these shares")
        number = next((n for n in range(MAX_VARIANTS + 1) if n not in used), None)
        if number is None:
            raise ValueError("Too many variations")
        now = dt_util.utcnow().isoformat()
        entry = {**_new_entry(ids), "shares": list(wanted.values()), "ts": now, "variant": number, "of": root}
        entry["total_g"] = round(float(total_g), 1) if total_g else source["total_g"]
        entry["name"] = " ".join(name.split())[:MAX_NAME]
        self.mixes[entry_key(entry)] = entry
        self._save(shelf=False)
        return entry

    def _prune_mixes(self) -> None:
        """Keep the list within its limits. The newest suggestion always stays: it is in the mixer right now."""
        oldest = list(reversed(self.history()))
        suggested = [m for m in oldest if m["suggested"]][:-1]
        for entry in suggested[: max(0, len(self.mixes) - MAX_MIXES)]:
            self._drop_mix(entry_key(entry))
        plain = [m for m in oldest if not (m["suggested"] or m["count"] or m["favorite"] or m["rating"])]
        plain = [m for m in plain if not (m["name"] or m["note"] or m["diary"] or m["variant"] or m["of"])]
        for entry in plain[: max(0, len(self.mixes) - MAX_KEPT)]:
            self._drop_mix(entry_key(entry))

    def ratings(self) -> list[tuple[list[str], int]]:
        """Rated mixes for the taste nudge; a favourite without stars counts as 5."""
        out = []
        for m in self.mixes.values():
            value = m["rating"] or (5 if m["favorite"] else 0)
            if value:
                out.append((list(m["ids"]), value))
        return out
