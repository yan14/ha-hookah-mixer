"""Make a mix from the shelf: shared by the dashboard, the actions and the mix of the day."""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from itertools import product
import random
from typing import Any

from homeassistant.util import dt as dt_util

from .engine import (
    CLASSICS,
    DEFAULT_MIN_SCORE,
    LIKE_POINTS,
    PUSH,
    TEMPLATES,
    WANTED_POINTS,
    Blocked,
    Mix,
    Template,
    Tobacco,
    UseUp,
    Word,
    allowed,
    apply_habits,
    boosts,
    build_mix,
    clean_wishes,
    fewest_unkept,
    hold_shares,
    like_boosts,
    liked_by,
    matches,
    mix_and_match,
    mix_from_template,
    mood_avoid,
    mood_promises,
    mood_weights,
    never_drawn,
    opinion_points,
    opinion_weights,
    read_mood,
    split_grams,
    too_strong,
    unkept,
    urgency,
)
from .mixer_data import DEFAULT_TOTAL_G, MixerData, days_to, mixer_data
from .store import HookahStore

MAX_STARTS = 8  # how many random tobaccos a mix may start with until one fits
WEAK_SCORE = 5.0  # what is still offered, clearly marked, when nothing good fits the wishes
REST_WEIGHT = 12.0  # how much likelier a nearly empty tobacco is drawn when its rest is to be used up
MAX_BOTH = 8  # how often a mix of two shelves is tried
MAX_DRAWS = 8  # how many mixes are drawn until everybody's wish is in one; the best one counts


def label(tobacco: Tobacco) -> str:
    """Brand and name."""
    return f"{tobacco.brand} {tobacco.name}".strip()


@dataclass(frozen=True, slots=True)
class Wishes:
    """What counts for one draw: unwanted flavours, and per guest what they like, and what is wished for."""

    avoid: frozenset[str] = frozenset()
    likes: tuple[tuple[str, ...], ...] = field(default=())
    wanted: tuple[str, ...] = ()
    opinions: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    mood: tuple[Word, ...] = ()

    @property
    def promises(self) -> list[tuple[str, ...]]:
        """Lists of flavours; at least one of each list belongs in the mix."""
        return [*((w,) for w in self.wanted), *self.likes, *mood_promises(self.mood)]

    def pool(self, tobaccos: list[Tobacco]) -> list[Tobacco]:
        """The tobaccos that may be suggested."""
        return [t for t in allowed(tobaccos, self.avoid) if not too_strong(t, self.mood)]

    def drawable(self, tobaccos: list[Tobacco]) -> list[Tobacco]:
        """Those on the shelf the mixer may draw by itself: not what the user does not tolerate at all."""
        return self.pool([t for t in tobaccos if t.available and not never_drawn(self.opinions.get(t.id))])

    def bonus(self, tobaccos: list[Tobacco]) -> dict[str, float]:
        """Points for the order of suggestions."""
        points = {t.id: LIKE_POINTS * liked_by(t, self.likes) for t in tobaccos}
        for t in tobaccos:
            if matches(t, self.wanted):
                points[t.id] += WANTED_POINTS
        for wants in mood_promises(self.mood):
            for t in tobaccos:
                if matches(t, wants):
                    points[t.id] += WANTED_POINTS
        for tid, weight in mood_weights(tobaccos, self.mood).items():
            points[tid] += weight - 1.0
        opinion = opinion_points(self.opinions)
        found = {t.id: points[t.id] + opinion.get(t.id, 0.0) for t in tobaccos}
        return {tid: value for tid, value in found.items() if value}


def wishes_for(
    source: HookahStore | MixerData,
    without: Sequence[str] = (),
    guests: Sequence[str] = (),
    wanted: Sequence[str] = (),
    mood: str = "",
) -> Wishes:
    """The standing exclusions, those of today, the wishes and what the guests who are there like and dislike.

    ``mood`` is free text (see ``engine.mood``).
    """
    words = tuple(read_mood(mood)[0])
    here = [g for g in source.guests if g["id"] in set(guests)]
    avoid = {*source.avoid, *clean_wishes(list(without)), *(w for g in here for w in g["dislikes"]), *mood_avoid(words)}
    return Wishes(
        frozenset(avoid),
        tuple(tuple(g["likes"]) for g in here if g["likes"]),
        clean_wishes(list(wanted)),
        source.opinions,
        words,
    )


def make_mix(
    source: HookahStore | MixerData,
    *,
    start_id: str | None = None,
    keep: Sequence[str] = (),
    lead: bool = True,
    size: int = 3,
    template: str | None = None,
    use_up: bool = False,
    use_rest: bool = False,
    wishes: Wishes | None = None,
    held: Mapping[str, float] | None = None,
    min_score: float = DEFAULT_MIN_SCORE,
    pool: list[Tobacco] | None = None,
    nudge: Mapping[str, float] | None = None,
    recent: Sequence[Sequence[str]] | None = None,
) -> tuple[Mix | None, str | None]:
    """A fresh mix around a tobacco (or a random one from the shelf) and the template that was used.

    ``use_up`` prefers what should go first (see ``use_up_reasons``), ``use_rest`` what is nearly empty.

    ``wishes`` leaves out flavours and sees to it that everybody finds something they like, as far as the shelf
    allows; without it the standing exclusions count. The start and the tobaccos in ``keep`` are always taken.

    With ``lead`` the first tobacco that stays is the base of the mix, else a drawn one becomes the base (templates
    choose the base themselves). ``held`` are the shares that tobaccos in ``keep`` have now and stay with.

    ``pool`` draws from these tobaccos instead of the whole shelf, ``nudge`` makes some of them more or less likely.
    ``recent`` are the mixes to stay away from, by default the ones made lately.

    This is a lot of work: call it in the executor, with ``mixer_data`` read on the event loop before. Nothing is
    saved here; whoever shows the mix calls ``store.add_recent`` on the event loop afterwards.

    ``LookupError`` for an unknown tobacco or template; ``None`` as the mix when nothing fits.
    """
    data = mixer_data(source)
    tobaccos = list(data.tobaccos)
    wishes = wishes or wishes_for(data)
    shelf = wishes.drawable(tobaccos) if pool is None else pool
    lately = data.recent if recent is None else recent
    own: Sequence[Template] = data.templates
    if template in {t.id for t in CLASSICS}:
        own = CLASSICS
    if template is not None and template != "auto" and template not in {t.id for t in (*TEMPLATES, *own)}:
        raise LookupError("Unknown template")
    by_id = {t.id: t for t in tobaccos}
    ids = list(dict.fromkeys([*([start_id] if start_id else []), *keep]))
    if any(tid not in by_id for tid in ids):
        raise LookupError("Unknown tobacco")
    fixed = [by_id[tid] for tid in ids]
    boost = opinion_weights(data.opinions)
    if use_up:
        for tid, weight in boosts(use_up_reasons(data, shelf)).items():
            boost[tid] = boost.get(tid, 1.0) * weight
    if use_rest:
        for tid in data.rests:
            boost[tid] = boost.get(tid, 1.0) * REST_WEIGHT
    for tid, weight in mood_weights(shelf, wishes.mood).items():
        boost[tid] = boost.get(tid, 1.0) * weight
    for likes in (wishes.likes, (wishes.wanted,) if wishes.wanted else (), mood_promises(wishes.mood)):
        for tid, weight in like_boosts(shelf, likes).items():
            boost[tid] = boost.get(tid, 1.0) * weight
    for tid, weight in (nudge or {}).items():
        boost[tid] = boost.get(tid, 1.0) * weight
    rng = random.Random()
    ratings, blocked = data.ratings, data.blocked

    def draw(weights: dict[str, float], recent: Sequence[Sequence[str]]) -> tuple[Mix | None, str | None]:
        if template is not None:
            made = mix_from_template(
                template,
                shelf,
                keep=fixed,
                rng=rng,
                own=own,
                recent=recent,
                ratings=ratings,
                boost=weights,
                min_score=min_score,
                blocked=blocked,
            )
            return (made[1], made[0]) if made is not None else (None, None)
        # a random start may go with nothing (no flavours known yet): then another one gets its turn
        for first in fixed[:1] or _draw(shelf, weights, rng):
            mix = mix_and_match(
                first,
                shelf,
                size=size,
                keep=fixed[1:],
                rng=rng,
                recent=recent,
                ratings=ratings,
                boost=weights,
                min_score=min_score,
                blocked=blocked,
            )
            if mix is not None:
                return mix, None
        return None, None

    mix, used = draw(boost, lately)
    # a promise nobody on the shelf can keep is no reason to draw again
    promises = [p for p in wishes.promises if any(matches(t, p) for t in (*fixed, *shelf))]
    push = {t.id: boost.get(t.id, 1.0) * PUSH ** len(hit) for t in shelf if (hit := _kept(t, promises))}
    # more wishes than places: once as many are kept as can be, drawing on changes nothing (templates have other sizes)
    least = fewest_unkept(shelf, promises, size - len(fixed), fixed) if template is None and promises else 0
    for i in range(MAX_DRAWS - 1):
        open_ = unkept(mix.tobaccos, promises) if mix is not None else []
        if mix is None or len(open_) <= least:
            break
        # a kept promise counts more than something new: in the end recent mixes may come again
        other, template_used = draw({**boost, **push}, lately if i < MAX_DRAWS // 2 else ())
        if other is not None and len(unkept(other.tobaccos, promises)) < len(open_):
            mix, used = other, template_used
    if mix is not None and fixed and not lead and template is None:
        drawn = [t for t in mix.tobaccos if t.id not in ids]
        mix = replace(build_mix([*drawn, *fixed]), warnings=mix.warnings)
    if mix is not None:
        mix = replace(mix, shares=apply_habits(mix.tobaccos, mix.shares, data.habits)[0])
    if mix is not None and held:
        stay = {tid: share for tid, share in held.items() if tid in ids}
        mix = replace(mix, shares=hold_shares(mix.tobaccos, mix.shares, stay))
    return mix, used


def mix_of_both(
    draw: Callable[..., tuple[Mix | None, str | None]],
    shelf: Sequence[Tobacco],
    brought: Collection[str],
    start: str | None,
    keep: Sequence[str],
    blocked: Blocked,
) -> tuple[Mix | None, str | None]:
    """A mix with something from the own shelf and something a friend brought; ``None`` if none turns up.

    ``draw`` is ``make_mix`` with everything else set. First mixes are drawn as always, and the first one with both
    counts. If there is none, one from every side that is missing is held, and the best of those counts.
    """

    def both(mix: Mix | None) -> bool:
        return mix is not None and len({t.id in brought for t in mix.tobaccos}) == 2

    fixed = list(dict.fromkeys([*([start] if start else []), *keep]))
    known = [t.id for t in shelf if t.notes and t.id not in fixed]
    random.shuffle(known)
    sides = [[i for i in known if (i in brought) is theirs] for theirs in (True, False)]
    need = [
        s for s, theirs in zip(sides, (True, False), strict=True) if not any((i in brought) is theirs for i in fixed)
    ]
    if any(not side for side in need):
        return None, None
    for n in range(MAX_BOTH):
        side = sides[n % 2]  # with nothing chosen the first one comes from either shelf in turn
        extra = [side[n // 2 % len(side)]] if not fixed else []
        mix, used = draw(keep=[*keep, *extra])
        if both(mix):
            return mix, used
    held = [x for x in product(*need) if not blocked.mix([*fixed, *x])]
    pairs = random.sample(held, min(len(held), MAX_BOTH * 2))
    found = [(mix, used) for extra in pairs for mix, used in [draw(keep=[*keep, *extra])] if both(mix)]
    found = [x for x in found if not blocked.mix(t.id for t in x[0].tobaccos)]
    return max(found, key=lambda x: x[0].score, default=(None, None))


def _kept(tobacco: Tobacco, promises: Sequence[Sequence[str]]) -> list[Sequence[str]]:
    """The promises a tobacco keeps."""
    return [p for p in promises if matches(tobacco, p)]


def _draw(shelf: list[Tobacco], boost: dict[str, float], rng: random.Random) -> list[Tobacco]:
    """A few tobaccos to start with, drawn by weight; those without known flavours come last."""
    pool, out = list(shelf), []
    while pool and len(out) < MAX_STARTS:
        known = [t for t in pool if t.notes] or pool
        out.append(rng.choices(known, weights=[boost.get(t.id, 1.0) for t in known])[0])
        pool.remove(out[-1])
    return out


def use_up_reasons(source: HookahStore | MixerData, shelf: Sequence[Tobacco]) -> dict[str, list[UseUp]]:
    """Per tobacco on the shelf why it should go first; only those with a reason."""
    data = mixer_data(source)
    out: dict[str, list[UseUp]] = {}
    for t in shelf:
        opened, date_days = data.ages.get(t.id, (None, None))
        if found := urgency(t, open_days=opened, date_days=date_days, bowl_g=data.bowl_g):
            out[t.id] = found
    return out


def open_days(store: HookahStore) -> dict[str, int]:
    """How many days the tobaccos on the shelf have been open, the longest first; only those with a date."""
    today, data = dt_util.now().date(), store.pack_data()
    found = {}
    for t in store.tobaccos():
        days = days_to(str((data.get(t.id) or {}).get("opened") or ""), today) if t.available else None
        if days is not None and days <= 0:
            found[t.id] = -days
    return dict(sorted(found.items(), key=lambda e: -e[1]))


def usual_total(store: HookahStore) -> float:
    """The grams of the usual session: the default head profile, else 20 g."""
    head = next((h for h in store.heads if h["default"]), None)
    return min(500.0, round(head["grams"] * head["count"], 1)) if head else DEFAULT_TOTAL_G


def start_shares(store: HookahStore, tobaccos: Sequence[Tobacco]) -> list[float]:
    """The shares a mix starts with: by the roles, and a bit towards what the user usually makes of them."""
    return list(apply_habits(tobaccos, build_mix(tobaccos).shares, store.moves())[0])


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
    shelf = wishes_for(store).drawable(store.tobaccos())
    daily, blocked = store.daily, store.blocked_rules()
    if daily.get("date") == day and not blocked.mix(daily["ids"]):
        if not shelf or {t.id for t in shelf} >= set(daily["ids"]):
            return daily
    rng = random.Random(day)
    recent = [daily["ids"], *store.recent] if daily.get("ids") else store.recent
    starts = rng.sample(shelf, min(len(shelf), 5))
    for start in starts:
        mix = mix_and_match(
            start,
            shelf,
            size=3,
            rng=rng,
            recent=recent,
            ratings=store.ratings(),
            boost=opinion_weights(store.opinions),
            blocked=blocked,
        )
        if mix is not None:
            shares, _ = apply_habits(mix.tobaccos, mix.shares, store.moves())
            made = {"date": day, "ids": [t.id for t in mix.tobaccos], "shares": list(shares), "score": mix.score}
            store.set_daily(made)
            return made
    return {}
