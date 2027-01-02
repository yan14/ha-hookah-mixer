"""What the search for a mix needs, read once.

Drawing mixes scores thousands of combinations, so it runs in the executor. The store belongs to the event loop:
``mixer_data`` copies everything out of it there, and the search works with that copy only and writes nothing.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.util import dt as dt_util

from .engine import Blocked, Habit, Template, Tobacco
from .store import HookahStore

DEFAULT_TOTAL_G = 20.0


@dataclass(frozen=True, slots=True)
class MixerData:
    """A copy of the shelf and of what the user likes; it does not change while a mix is searched."""

    tobaccos: tuple[Tobacco, ...]
    templates: tuple[Template, ...]
    recent: tuple[tuple[str, ...], ...]
    ratings: tuple[tuple[tuple[str, ...], int], ...]
    habits: Mapping[str, Habit]
    opinions: Mapping[str, Mapping[str, Any]]
    blocked: Blocked
    avoid: frozenset[str]
    guests: tuple[Mapping[str, Any], ...]
    smoked: frozenset[str]
    ages: Mapping[str, tuple[int | None, int | None]]  # days open, days until the nearest date
    bowl_g: float
    rests: Mapping[str, float]  # grams of what is nearly empty


def mixer_data(source: HookahStore | MixerData, visit: bool = False) -> MixerData:
    """The copy; call it on the event loop and hand it to the executor job.

    ``visit``: with the tobacco a friend brought along. Only for what the user makes right now in the dashboard, not for
    the sensors, the actions or the mix of the day.
    """
    if isinstance(source, MixerData):
        return source
    tobaccos = tuple(source.here() if visit else source.tobaccos())
    return MixerData(
        tobaccos=tobaccos,
        templates=tuple(source.own_templates()),
        recent=tuple(tuple(ids) for ids in source.recent),
        ratings=tuple((tuple(ids), stars) for ids, stars in source.ratings()),
        habits=dict(source.moves()),
        opinions=deepcopy(source.opinions),
        blocked=source.blocked_rules(),
        avoid=frozenset(source.avoid),
        guests=tuple(deepcopy(source.guests)),
        smoked=frozenset(smoked_ids(source)),
        ages=_ages(source, tobaccos),
        bowl_g=usual_bowl(source),
        rests=rests_of(source, tobaccos),
    )


def smoked_ids(store: HookahStore) -> set[str]:
    """Every tobacco that was smoked as far as anybody noted it."""
    counts = store.smoked_counts()
    out = {tid for key, m in store.mixes.items() if counts.get(key) or m["diary"] for tid in m["ids"]}
    if store.can("history"):
        bookings, tobacco_of = store.bookings_of()
        out |= {tid for b in bookings if (tid := tobacco_of.get((b.product, b.brand)))}
    return out


def rests_of(store: HookahStore, tobaccos: Iterable[Tobacco]) -> dict[str, float]:
    """The last grams of what is nearly empty; only amounts Larder really knows, no estimates."""
    if not store.stock_active():
        return {}
    return {
        t.id: t.stock_g
        for t in tobaccos
        if t.available and t.stock_g is not None and 0 < t.stock_g <= store.low_g and not store.is_estimate(t.id)
    }


def usual_bowl(store: HookahStore) -> float:
    """The grams of one bowl (or pod): the default head profile, else 20 g."""
    head = next((h for h in store.heads if h["default"]), None)
    return float(head["grams"]) if head else DEFAULT_TOTAL_G


def days_to(day: str, today: date) -> int | None:
    """Days from ``today`` to an ISO date."""
    try:
        return (date.fromisoformat(day) - today).days
    except ValueError:
        return None


def _ages(store: HookahStore, tobaccos: tuple[Tobacco, ...]) -> dict[str, tuple[int | None, int | None]]:
    """How long a tobacco has been open and when its nearest date is; only those with one of them."""
    today, data, packs = dt_util.now().date(), store.pack_data(), store.packs()
    out: dict[str, tuple[int | None, int | None]] = {}
    for t in tobaccos:
        opened = days_to(str((data.get(t.id) or {}).get("opened") or ""), today)
        dates = [d for p in packs.get(t.id, ()) if (d := days_to(p["best_before"], today)) is not None]
        age = -opened if opened is not None and opened <= 0 else None
        if age is not None or dates:
            out[t.id] = (age, min(dates, default=None))
    return out
