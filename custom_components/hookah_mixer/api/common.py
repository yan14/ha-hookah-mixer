"""What several commands need: the store, and how things look as JSON."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ..const import DOMAIN
from ..engine import (
    TEMPLATES,
    Habit,
    LarderInfo,
    Mix,
    Tobacco,
    apply_habits,
    assign_roles,
    default_shares,
    family_of,
    mix_score,
    taste_profile,
    template_json,
)
from ..store import HookahStore
from ..store.common import entry_key, mix_key

MAX_SELECTION = 6


def _store(hass: HomeAssistant) -> HookahStore:
    store = hass.data.get(DOMAIN)
    if store is None:  # a dashboard that is still open after the integration was removed or while it reloads
        raise HomeAssistantError("Mixmaker is not loaded")
    return store


def _pick(store: HookahStore, ids: list[str]) -> list[Tobacco] | None:
    """The tobaccos for ``ids`` in that order; ``None`` if one is unknown."""
    by_id = {t.id: t for t in store.tobaccos()}
    if any(i not in by_id for i in ids):
        return None
    return [by_id[i] for i in ids]


def _tobacco_json(store: HookahStore, tobacco: Tobacco) -> dict[str, Any]:
    return {
        "id": tobacco.id,
        "brand": tobacco.brand,
        "name": tobacco.name,
        "notes": list(tobacco.notes),
        "base": tobacco.base,
        "strength": tobacco.strength_level,
        "origin": tobacco.origin,
        "owned": tobacco.available,
        "stock_g": tobacco.stock_g if store.stock_active() else None,
        "from_larder": store.is_placeholder(tobacco.id),
        "stock_estimate": store.is_estimate(tobacco.id),
        "custom": store.is_custom(tobacco.id),
        "allrounder": tobacco.is_allrounder,
    }


def _info_json(info: LarderInfo) -> dict[str, Any]:
    """Minimum stock and prices of a product, as Larder knows them."""
    return {
        "min_packs": info.min_packs,
        "min_g": info.min_amount,
        "stores": [{"store": p.store, "price": p.price, "day": p.day} for p in info.store_prices],
        "history": [{"store": p.store, "price": p.price, "day": p.day} for p in info.price_history],
    }


def _larder_json(store: HookahStore, tobaccos: list[dict[str, Any]]) -> dict[str, Any]:
    """Where the shelf comes from, for the dashboard."""
    active = store.larder_active()
    known = store.known_places()
    return {
        "enabled": store.use_larder,
        "status": "off" if not store.use_larder else ("ok" if active else store.larder_missing()),
        "areas": store.larder_areas(),
        "selected": [a for a in store.areas if a in known],
        "low_g": store.low_g,
        "pack_g": store.pack_g,
        "features": sorted(source.features) if (source := store.source()) else [],
        "own": store.own_active(),
        "new": sum(1 for t in tobaccos if t["from_larder"]),
        "no_grams": [t["id"] for t in tobaccos if active and t["owned"] and t["stock_g"] is None],
    }


def _entry_json(entry: dict[str, Any]) -> dict[str, Any]:
    """A saved mix with its key."""
    return {"key": entry_key(entry), **entry}


def _mixes_json(store: HookahStore) -> list[dict[str, Any]]:
    """The saved mixes; ``nr`` is the order they came in."""
    counts, nr = store.smoked_counts(), {key: i for i, key in enumerate(store.mixes)}
    return [{**m, "count": counts[m["key"]], "nr": nr[m["key"]]} for m in map(_entry_json, store.history())]


def _taste_json(store: HookahStore) -> dict[str, Any]:
    """Liked and disliked flavour notes from the rated mixes."""
    ratings = store.ratings()
    notes_of = {t.id: t.notes for t in store.tobaccos()}
    liked, disliked = taste_profile(ratings, notes_of)
    return {
        "rated": len(ratings),
        "liked": [{"note": t.note, "score": t.score, "mixes": t.mixes} for t in liked],
        "disliked": [{"note": t.note, "score": t.score, "mixes": t.mixes} for t in disliked],
    }


def _reasons_json(reasons: Any) -> list[dict[str, Any]]:
    return [{"code": r.code, "notes": list(r.notes)} for r in reasons]


def _habits_json(store: HookahStore) -> dict[str, Any]:
    learned = sorted(store.learned().values(), key=lambda h: (-abs(h.change), h.group))
    # a flavour that only repeats what is known about its family is not worth a line
    shown = [h for h in learned if (f := store.learned().get(f"fam:{family_of(h.group)}")) is None or f.less != h.less]
    return {
        "on": store.habit_data["on"],
        "learned": [{"group": h.group, "less": h.less, "mixes": h.mixes} for h in shown],
    }


def _mix_json(tobaccos: list[Tobacco], habits: Mapping[str, Habit]) -> dict[str, Any]:
    result = mix_score(tobaccos)
    shares, used = apply_habits(tobaccos, default_shares(tobaccos), habits)
    return {
        "score": result.total,
        "parts": [{"code": code, "points": points} for code, points in result.parts],
        "warnings": list(result.warnings),
        "repeats": list(result.repeats),
        "pairs": [
            {"a": p.a_id, "b": p.b_id, "score": p.score, "reasons": _reasons_json(p.reasons)} for p in result.pairs
        ],
        "shares": list(shares),
        "habits": [{"group": h.group, "less": h.less, "tuned": h.tuned} for h in used],
        "roles": list(assign_roles(tobaccos)),
    }


def _templates_json(store: HookahStore) -> list[dict[str, Any]]:
    """The built-in recipe templates (the dashboard writes their names) and the own ones (with a name)."""
    return [*(template_json(t) for t in TEMPLATES), *({**t, "own": True} for t in store.templates)]


def _mix_result(mix: Mix) -> dict[str, Any]:
    return {
        "ids": [t.id for t in mix.tobaccos],
        "score": mix.score,
        "shares": list(mix.shares),
        "warnings": list(mix.warnings),
    }


_WISH_LIST = vol.All([vol.All(str, vol.Length(max=60))], vol.Length(max=100))


_WISHES = {
    vol.Optional("without", default=list): _WISH_LIST,
    vol.Optional("wanted", default=list): _WISH_LIST,
    vol.Optional("mood", default=""): vol.All(str, vol.Length(max=200)),
    vol.Optional("guests", default=list): vol.All([vol.All(str, vol.Length(max=20))], vol.Length(max=100)),
}


def _key_for(store: HookahStore, key: str | None, ids: list[str]) -> str:
    """The saved variation the dashboard means, else the mix with these tobaccos."""
    known = store.mixes.get(key) if key else None
    return key if key and known and set(ids) <= set(known["ids"]) else mix_key(ids)
