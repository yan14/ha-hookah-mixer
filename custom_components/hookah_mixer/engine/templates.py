"""Recipe templates: fixed mix patterns, like the specs of a cocktail menu.

A template is a short list of *slots* (base, partner, accent, fresh finish), each one limited to a few
flavour families, plus a *taste direction* (what the finished mix should lean towards). Filling a
template works like mix and match: the slots are filled one after the other from the shelf, each draw is
weighted by how well the candidate fits what is already in the mix. The shares are not part of the
template: they still come from the roles and the aroma strength (``structure.role_shares``).

The patterns are our own, described in general flavour terms; they do not copy any recipe collection.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import random
from typing import Any

from .matchmaker import DEFAULT_MIN_SCORE, DEFAULT_SHARPNESS, NO_BOOST, _novelty, limits
from .mix import build_mix
from .model import Mix, Tobacco
from .opinion import NOTHING_BLOCKED, Blocked
from .pairing import mix_score
from .structure import ACCENT, BASE, FRESH, PARTNER, assign_roles, role_shares, taste_of
from .taste import Ratings, taste_factor
from .taxonomy import COOLANT, FAMILIES, FRUIT
from .wishes import matches

SWEET_FRUIT = FRUIT - {"citrus"}
CREAMY = frozenset({"cream", "bakery", "nut_choc"})

# taste direction -> index in ``structure.taste_of`` (sweet, tart, fresh, rich)
DIRECTIONS: dict[str, int] = {"sweet": 0, "tart": 1, "fresh": 2, "rich": 3}
DIRECTION_BIAS = 0.6  # how much the direction counts in the draw (0 = not at all)


@dataclass(frozen=True, slots=True)
class Slot:
    """One place in a template: its role and the families that may fill it."""

    role: str
    families: frozenset[str]
    optional: bool = False
    notes: frozenset[str] = frozenset()  # one certain flavour (see ``classics``); empty: any of the families


@dataclass(frozen=True, slots=True)
class Template:
    """A mix pattern: ``slots`` in the order of the mix (base first) and a taste ``direction``."""

    id: str
    direction: str
    slots: tuple[Slot, ...]


TEMPLATES: tuple[Template, ...] = (
    Template(
        "sour",
        "tart",
        (
            Slot(BASE, SWEET_FRUIT),
            Slot(PARTNER, frozenset({"citrus"})),
            Slot(FRESH, frozenset({COOLANT}), optional=True),
        ),
    ),
    Template(
        "dessert",
        "rich",
        (Slot(BASE, CREAMY), Slot(PARTNER, FRUIT), Slot(ACCENT, frozenset({"spice"}), optional=True)),
    ),
    Template(
        "long_drink",
        "fresh",
        (
            Slot(BASE, frozenset({"tropical"})),
            Slot(PARTNER, frozenset({"citrus"})),
            Slot(FRESH, frozenset({COOLANT}), optional=True),
        ),
    ),
    Template(
        "berry_bowl",
        "sweet",
        (
            Slot(BASE, frozenset({"berry"})),
            Slot(PARTNER, frozenset({"berry", "stone_fruit", "grape"})),
            Slot(ACCENT, frozenset({"citrus"}), optional=True),
        ),
    ),
)

BY_ID: dict[str, Template] = {t.id: t for t in TEMPLATES}


MIN_SLOTS, MAX_SLOTS = 2, 5
# what is usual for a mix; a direction is what stands out against it (every mix is mostly sweet)
_USUAL = (0.6, 0.3, 0.3, 0.3)


def parse_template(template_id: str, direction: Any, slots: Any) -> Template | None:
    """An own template from plain data; ``None`` if it cannot work.

    The first slot is the base and always needed. A cooling finish takes only cooling flavours (and
    comes at most once), the other slots at least one family that is not cooling.
    """
    if direction not in DIRECTIONS or not isinstance(slots, list) or not MIN_SLOTS <= len(slots) <= MAX_SLOTS:
        return None
    built: list[Slot] = []
    for i, raw in enumerate(slots):
        if not isinstance(raw, dict) or not isinstance(raw.get("families", []), list | tuple):
            return None
        role = raw.get("role")
        if (role == BASE) != (i == 0) or role not in (BASE, PARTNER, ACCENT, FRESH):
            return None
        families = frozenset(f for f in raw.get("families", []) if f in FAMILIES and f != COOLANT)
        if role == FRESH:
            families = frozenset({COOLANT})
        if not families:
            return None
        built.append(Slot(role, families, i > 0 and bool(raw.get("optional"))))
    if sum(1 for s in built if s.role == FRESH) > 1:
        return None
    return Template(template_id, direction, tuple(built))


def template_json(template: Template) -> dict[str, Any]:
    """Plain data of a template, the families in their usual order."""
    return {
        "id": template.id,
        "direction": template.direction,
        "slots": [
            {"role": s.role, "families": [f for f in FAMILIES if f in s.families], "optional": s.optional}
            for s in template.slots
        ],
    }


def template_from_mix(tobaccos: Sequence[Tobacco]) -> dict[str, Any] | None:
    """The pattern behind a mix as a draft: roles, families and what it leans towards."""
    if len(tobaccos) < MIN_SLOTS or any(not t.notes for t in tobaccos):
        return None
    roles = assign_roles(tobaccos)
    if BASE not in roles:
        return None  # only cooling flavours
    order = sorted(range(len(tobaccos)), key=lambda i: (BASE, PARTNER, ACCENT, FRESH).index(roles[i]))
    slots, cooled = [], False
    for i in order[:MAX_SLOTS]:
        if roles[i] == FRESH and cooled:
            continue
        cooled = cooled or roles[i] == FRESH
        families = [f for f in FAMILIES if f in tobaccos[i].families and f != COOLANT]
        slots.append(
            {"role": roles[i], "families": families, "optional": roles[i] == FRESH and len(tobaccos) > MIN_SLOTS}
        )
    shares = role_shares(tobaccos, roles)
    taste = [sum(taste_of(t)[k] * share / 100 for t, share in zip(tobaccos, shares, strict=True)) for k in range(4)]
    direction = max(DIRECTIONS, key=lambda d: taste[DIRECTIONS[d]] - _USUAL[DIRECTIONS[d]])
    return {"direction": direction, "slots": slots} if len(slots) >= MIN_SLOTS else None


def _fits(tobacco: Tobacco, slot: Slot) -> bool:
    """Cooling slots take pure cooling flavours, all others take tobaccos with a matching family."""
    if slot.notes and not matches(tobacco, slot.notes):
        return False
    if slot.role == FRESH:
        return tobacco.is_coolant
    return not tobacco.is_coolant and bool(tobacco.families & slot.families)


def _purity(tobacco: Tobacco, slot: Slot) -> float:
    """For a certain flavour the tobacco that tastes of nothing else is the better one."""
    return len(matches(tobacco, slot.notes)) / len(tobacco.notes) if slot.notes else 1.0


def _direction_factor(tobacco: Tobacco, direction: str) -> float:
    """Between 1 - bias/2 and 1 + bias/2: tobaccos that lean towards the direction are drawn more often."""
    value = taste_of(tobacco)[DIRECTIONS[direction]]
    return 1.0 + DIRECTION_BIAS * (value - 0.5)


def _seats(template: Template, keep: Sequence[Tobacco], taken: tuple[int, ...] = ()) -> tuple[int, ...] | None:
    """A slot for every tobacco that has to stay, the first ones that work out; ``None`` if there is no such way."""
    if len(taken) == len(keep):
        return taken
    for i, slot in enumerate(template.slots):
        if (
            i not in taken
            and _fits(keep[len(taken)], slot)
            and (found := _seats(template, keep, (*taken, i))) is not None
        ):
            return found
    return None


def _fill_once(
    template: Template,
    keep: Sequence[Tobacco],
    pool: list[Tobacco],
    rng: random.Random,
    recent: Sequence[Sequence[str]],
    min_score: float,
    sharpness: float,
    ratings: Ratings,
    boost: Mapping[str, float],
    blocked: Blocked = NOTHING_BLOCKED,
) -> list[Tobacco] | None:
    """Fill the slots once; ``None`` if a required slot stays empty."""
    chosen: list[Tobacco | None] = [None] * len(template.slots)
    pool = list(pool)
    order = list(range(len(template.slots)))
    seats = _seats(template, keep)
    if seats is None:
        return None
    for tobacco, i in zip(keep, seats, strict=True):
        chosen[i] = tobacco
        order.remove(i)
    floor, bad = limits(keep, min_score)

    for i in order:
        current = [t for t in chosen if t is not None]
        weighted: list[tuple[Tobacco, float]] = []
        ids = [t.id for t in current]
        for candidate in pool:
            if blocked.pair(candidate.id, ids) or (i == order[-1] and {*ids, candidate.id} in blocked.mixes):
                continue
            if not _fits(candidate, template.slots[i]):
                continue
            if current:
                result = mix_score([*current, candidate])
                if result.total < floor or bad.intersection(result.warnings):
                    continue
                fit = (result.total / 10.0) ** sharpness
            else:
                fit = 1.0
            weight = (
                fit
                * _direction_factor(candidate, template.direction)
                * _novelty(candidate, current, recent)
                * taste_factor(candidate.id, [t.id for t in current], ratings)
                * boost.get(candidate.id, 1.0)
                * _purity(candidate, template.slots[i])
            )
            weighted.append((candidate, weight))
        if not weighted:
            if template.slots[i].optional:
                continue
            return None
        pick = rng.choices([c for c, _ in weighted], weights=[w for _, w in weighted])[0]
        chosen[i] = pick
        pool.remove(pick)

    result_list = [t for t in chosen if t is not None]
    return result_list if len(result_list) >= 2 else None


def fill_template(
    template: Template,
    candidates: Iterable[Tobacco],
    *,
    start: Tobacco | None = None,
    keep: Sequence[Tobacco] = (),
    rng: random.Random | None = None,
    recent: Sequence[Sequence[str]] = (),
    ratings: Ratings = (),
    min_score: float = DEFAULT_MIN_SCORE,
    sharpness: float = DEFAULT_SHARPNESS,
    stock_only: bool = True,
    max_tries: int = 6,
    boost: Mapping[str, float] = NO_BOOST,
    blocked: Blocked = NOTHING_BLOCKED,
) -> Mix | None:
    """Fill ``template`` from ``candidates``; the mix is in slot order (base first).

    ``start`` and every tobacco of ``keep`` get a slot they fit. Optional slots (such as a cooling finish) stay empty when nothing fits. The
    same set as a recent mix is drawn again up to ``max_tries`` times. Returns ``None`` if a required
    slot cannot be filled or a tobacco that has to stay fits no slot.
    """
    rng = rng or random.Random()
    fixed = [*([start] if start is not None else []), *keep]
    fixed_ids = {t.id for t in fixed}
    pool = [c for c in candidates if c.id not in fixed_ids and (not stock_only or c.available)]
    recent_sets = [frozenset(ids) for ids in recent]

    best: list[Tobacco] = []
    repeated = False
    for _ in range(max(1, max_tries)):
        built = _fill_once(template, fixed, pool, rng, recent, min_score, sharpness, ratings, boost, blocked)
        if built is None:
            return None
        if len(built) > len(fixed) and {t.id for t in built} in blocked.mixes:
            continue  # an optional slot stayed empty, and like this it is not wanted
        best = built
        repeated = frozenset(t.id for t in built) in recent_sets
        if not repeated:
            break

    if not best:
        return None
    mix = build_mix(best)
    if repeated:
        return Mix(mix.tobaccos, mix.score, mix.shares, (*mix.warnings, "recent_repeat"))
    return mix


def mix_from_template(
    template_id: str,
    candidates: Iterable[Tobacco],
    *,
    start: Tobacco | None = None,
    rng: random.Random | None = None,
    own: Sequence[Template] = (),
    **kwargs,
) -> tuple[str, Mix] | None:
    """Fill a template by id, or let the mixer choose when ``template_id`` is ``"auto"``.
    ``own`` are the user's own templates, next to the built-in ones.

    Returns the id of the template that was used and the mix, or ``None`` if nothing fits. Raises
    ``KeyError`` for an unknown id.
    """
    rng = rng or random.Random()
    pool = list(candidates)
    if template_id != "auto":
        template = {**BY_ID, **{t.id: t for t in own}}[template_id]
        mix = fill_template(template, pool, start=start, rng=rng, **kwargs)
        return (template.id, mix) if mix else None
    order = [*TEMPLATES, *own]
    rng.shuffle(order)
    for template in order:
        mix = fill_template(template, pool, start=start, rng=rng, **kwargs)
        if mix:
            return template.id, mix
    return None
