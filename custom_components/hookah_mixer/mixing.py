"""Make a mix from the shelf: shared by the dashboard, the actions and the mix of the day."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
import random
from typing import Any

from homeassistant.util import dt as dt_util

from .engine import (
    LIKE_POINTS,
    TEMPLATES,
    Mix,
    Tobacco,
    UseUp,
    allowed,
    boosts,
    clean_wishes,
    like_boosts,
    liked_by,
    mix_and_match,
    mix_from_template,
    split_grams,
    urgency,
)
from .store import HookahStore

DEFAULT_TOTAL_G = 20.0
MAX_STARTS = 8  # how many random tobaccos a mix may start with until one fits


def label(tobacco: Tobacco) -> str:
    """Brand and name."""
    return f"{tobacco.brand} {tobacco.name}".strip()


@dataclass(frozen=True, slots=True)
class Wishes:
    """What counts for one draw: unwanted flavours, and per guest what they like."""

    avoid: frozenset[str] = frozenset()
    likes: tuple[tuple[str, ...], ...] = field(default=())

    def pool(self, tobaccos: list[Tobacco]) -> list[Tobacco]:
        """The tobaccos the mixer may pick from."""
        return allowed(tobaccos, self.avoid)

    def bonus(self, tobaccos: list[Tobacco]) -> dict[str, float]:
        """Points for the order of suggestions."""
        return {t.id: LIKE_POINTS * part for t in tobaccos if (part := liked_by(t, self.likes)) > 0}


def wishes_for(store: HookahStore, without: Sequence[str] = (), guests: Sequence[str] = ()) -> Wishes:
    """The standing exclusions, those of today and what the guests who are there like and dislike."""
    here = [g for g in store.guests if g["id"] in set(guests)]
    avoid = {*store.avoid, *clean_wishes(list(without)), *(w for g in here for w in g["dislikes"])}
    return Wishes(frozenset(avoid), tuple(tuple(g["likes"]) for g in here if g["likes"]))


def make_mix(
    store: HookahStore,
    *,
    start_id: str | None = None,
    size: int = 3,
    template: str | None = None,
    use_up: bool = False,
    wishes: Wishes | None = None,
) -> tuple[Mix | None, str | None]:
    """A fresh mix around a tobacco (or a random one from the shelf) and the template that was used.

    ``use_up`` prefers what should go first (see ``use_up_reasons``).

    ``wishes`` leaves out flavours and prefers what guests like; without it the standing exclusions count.
    A tobacco chosen as the start is always taken.

    ``LookupError`` for an unknown tobacco or template; ``None`` as the mix when nothing fits.
    """
    tobaccos = store.tobaccos()
    wishes = wishes or wishes_for(store)
    shelf = wishes.pool([t for t in tobaccos if t.available])
    own = store.own_templates()
    if template is not None and template != "auto" and template not in {t.id for t in (*TEMPLATES, *own)}:
        raise LookupError("Unknown template")
    start = None
    if start_id:
        start = next((t for t in tobaccos if t.id == start_id), None)
        if start is None:
            raise LookupError("Unknown tobacco")
    boost = dict(boosts(use_up_reasons(store, shelf))) if use_up else {}
    for tid, weight in like_boosts(shelf, wishes.likes).items():
        boost[tid] = boost.get(tid, 1.0) * weight
    rng = random.Random()
    used: str | None = None
    mix: Mix | None = None
    if template is not None:
        made = mix_from_template(
            template,
            shelf,
            start=start,
            rng=rng,
            own=own,
            recent=store.recent,
            ratings=store.ratings(),
            boost=boost,
        )
        if made is not None:
            used, mix = made
    else:
        # a random start may go with nothing (no flavours known yet): then another one gets its turn
        starts = [start] if start is not None else _draw(shelf, boost, rng)
        ratings = store.ratings()
        for first in starts:
            mix = mix_and_match(first, shelf, size=size, rng=rng, recent=store.recent, ratings=ratings, boost=boost)
            if mix is not None:
                break
    if mix is not None:
        store.add_recent([t.id for t in mix.tobaccos])
    return mix, used


def _draw(shelf: list[Tobacco], boost: dict[str, float], rng: random.Random) -> list[Tobacco]:
    """A few tobaccos to start with, drawn by weight; those without known flavours come last."""
    pool, out = list(shelf), []
    while pool and len(out) < MAX_STARTS:
        known = [t for t in pool if t.notes] or pool
        out.append(rng.choices(known, weights=[boost.get(t.id, 1.0) for t in known])[0])
        pool.remove(out[-1])
    return out


def _days(day: str, today: date) -> int | None:
    """Days from ``today`` to an ISO date."""
    try:
        return (date.fromisoformat(day) - today).days
    except ValueError:
        return None


def use_up_reasons(store: HookahStore, shelf: list[Tobacco]) -> dict[str, list[UseUp]]:
    """Per tobacco on the shelf why it should go first; only those with a reason. Call after ``tobaccos``."""
    today = dt_util.now().date()
    data, packs, bowl = store.pack_data(), store.packs(), usual_bowl(store)
    out: dict[str, list[UseUp]] = {}
    for t in shelf:
        opened = _days(str((data.get(t.id) or {}).get("opened") or ""), today)
        dates = [d for p in packs.get(t.id, ()) if (d := _days(p["best_before"], today)) is not None]
        found = urgency(
            t,
            open_days=-opened if opened is not None and opened <= 0 else None,
            date_days=min(dates, default=None),
            bowl_g=bowl,
        )
        if found:
            out[t.id] = found
    return out


def usual_bowl(store: HookahStore) -> float:
    """The grams of one bowl (or pod): the default head profile, else 20 g."""
    head = next((h for h in store.heads if h["default"]), None)
    return float(head["grams"]) if head else DEFAULT_TOTAL_G


def usual_total(store: HookahStore) -> float:
    """The grams of the usual session: the default head profile, else 20 g."""
    head = next((h for h in store.heads if h["default"]), None)
    return min(500.0, round(head["grams"] * head["count"], 1)) if head else DEFAULT_TOTAL_G


def describe(
    store: HookahStore, ids: list[str], shares: list[float] | None, total_g: float | None
) -> dict[str, Any] | None:
    """A mix in plain words for sensors and action answers; ``None`` if a tobacco is no longer known."""
    by_id = {t.id: t for t in store.tobaccos()}
    if any(i not in by_id for i in ids):
        return None
    chosen = [by_id[i] for i in ids]
    grams: list[float] | None = None
    if shares and total_g:
        try:
            grams = list(split_grams(total_g, shares))
        except ValueError:
            grams = None
    return {
        "tobaccos": [
            {
                "id": t.id,
                "name": label(t),
                "notes": list(t.notes),
                "share": shares[i] if shares else None,
                "grams": grams[i] if grams else None,
            }
            for i, t in enumerate(chosen)
        ],
        "total_g": total_g,
    }


def mix_of_the_day(store: HookahStore, day: str) -> dict[str, Any]:
    """The mix for ``day``: stays the same all day, unless a tobacco of it leaves the shelf or is unwanted now."""
    shelf = wishes_for(store).pool([t for t in store.tobaccos() if t.available])
    daily = store.daily
    if daily.get("date") == day and (not shelf or {t.id for t in shelf} >= set(daily["ids"])):
        return daily
    rng = random.Random(day)
    recent = [daily["ids"], *store.recent] if daily.get("ids") else store.recent
    starts = rng.sample(shelf, min(len(shelf), 5))
    for start in starts:
        mix = mix_and_match(start, shelf, size=3, rng=rng, recent=recent, ratings=store.ratings())
        if mix is not None:
            made = {"date": day, "ids": [t.id for t in mix.tobaccos], "shares": list(mix.shares), "score": mix.score}
            store.set_daily(made)
            return made
    return {}
