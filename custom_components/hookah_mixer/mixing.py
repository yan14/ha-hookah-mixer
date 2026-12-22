"""Make a mix from the shelf: shared by the dashboard, the actions and the mix of the day."""

from __future__ import annotations

from datetime import date
import random
from typing import Any

from homeassistant.util import dt as dt_util

from .engine import TEMPLATES, Mix, Tobacco, UseUp, boosts, mix_and_match, mix_from_template, split_grams, urgency
from .store import HookahStore

DEFAULT_TOTAL_G = 20.0


def label(tobacco: Tobacco) -> str:
    """Brand and name."""
    return f"{tobacco.brand} {tobacco.name}".strip()


def make_mix(
    store: HookahStore,
    *,
    start_id: str | None = None,
    size: int = 3,
    template: str | None = None,
    use_up: bool = False,
) -> tuple[Mix | None, str | None]:
    """A fresh mix around a tobacco (or a random one from the shelf) and the template that was used.

    ``use_up`` prefers what should go first (see ``use_up_reasons``).

    ``LookupError`` for an unknown tobacco or template; ``None`` as the mix when nothing fits.
    """
    tobaccos = store.tobaccos()
    shelf = [t for t in tobaccos if t.available]
    own = store.own_templates()
    if template is not None and template != "auto" and template not in {t.id for t in (*TEMPLATES, *own)}:
        raise LookupError("Unknown template")
    start = None
    if start_id:
        start = next((t for t in tobaccos if t.id == start_id), None)
        if start is None:
            raise LookupError("Unknown tobacco")
    boost = boosts(use_up_reasons(store, shelf)) if use_up else {}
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
        if start is None and shelf:
            start = rng.choices(shelf, weights=[boost.get(t.id, 1.0) for t in shelf])[0]
        if start is not None:
            mix = mix_and_match(
                start, shelf, size=size, rng=rng, recent=store.recent, ratings=store.ratings(), boost=boost
            )
    if mix is not None:
        store.add_recent([t.id for t in mix.tobaccos])
    return mix, used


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
                "share": shares[i] if shares else None,
                "grams": grams[i] if grams else None,
            }
            for i, t in enumerate(chosen)
        ],
        "total_g": total_g,
    }


def mix_of_the_day(store: HookahStore, day: str) -> dict[str, Any]:
    """The mix for ``day``: stays the same all day, unless a tobacco of it leaves the shelf."""
    shelf = [t for t in store.tobaccos() if t.available]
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
