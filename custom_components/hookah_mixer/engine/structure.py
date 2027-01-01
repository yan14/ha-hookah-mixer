"""Mixology: roles, aroma strength and taste balance of a mix.

Bartenders build a drink from a *base*, a *modifier* and a small *accent* ("a dash"), and they
balance sweet against sour and fresh. This module does the same for tobacco: every flavour gets
a role, strong aromas get small shares, and the whole mix is checked for balance. The pairing
table (``pairing.py``) still decides which flavours *go together*; this module decides *how much
of each* and whether the mix is *balanced*.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache

from .model import Tobacco
from .taxonomy import COOLANT, OTHER, family_of, repeated_notes

BASE, PARTNER, ACCENT, FRESH = "base", "partner", "accent", "fresh"

# family -> (sweet, tart, fresh, rich), each 0..1
TASTE: dict[str, tuple[float, float, float, float]] = {
    "citrus": (0.3, 0.9, 0.3, 0.0),
    "berry": (0.6, 0.5, 0.2, 0.1),
    "stone_fruit": (0.75, 0.25, 0.1, 0.1),
    "tropical": (0.8, 0.3, 0.15, 0.2),
    "orchard": (0.6, 0.5, 0.3, 0.0),
    "melon": (0.6, 0.1, 0.5, 0.0),
    "grape": (0.7, 0.3, 0.1, 0.1),
    COOLANT: (0.0, 0.0, 1.0, 0.0),
    "cream": (0.8, 0.0, 0.0, 0.9),
    "bakery": (0.85, 0.0, 0.0, 0.9),
    "nut_choc": (0.6, 0.0, 0.0, 1.0),
    "coffee": (0.3, 0.0, 0.0, 0.9),
    "floral": (0.4, 0.1, 0.2, 0.2),
    "herbal": (0.1, 0.2, 0.5, 0.1),
    "spice": (0.3, 0.1, 0.1, 0.5),
    "beverage": (0.7, 0.4, 0.3, 0.1),
    "candy": (0.95, 0.2, 0.0, 0.1),
    OTHER: (0.5, 0.2, 0.2, 0.2),
}

# how loud a flavour is: loud flavours get a smaller share ("a dash of bitters")
POTENCY: dict[str, float] = {
    "citrus": 1.0,
    "berry": 1.0,
    "stone_fruit": 0.9,
    "tropical": 1.0,
    "orchard": 1.0,
    "melon": 0.9,
    "grape": 1.0,
    COOLANT: 2.0,
    "cream": 0.9,
    "bakery": 1.0,
    "nut_choc": 1.1,
    "coffee": 1.2,
    "floral": 1.6,
    "herbal": 1.5,
    "spice": 1.6,
    "beverage": 1.1,
    "candy": 1.2,
    OTHER: 1.0,
}
NOTE_POTENCY: dict[str, float] = {
    "rose": 1.7,
    "violet": 1.7,
    "lavender": 1.8,
    "anise": 1.8,
    "clove": 1.8,
    "pine": 1.7,
    "basil": 1.6,
    "eucalyptus": 2.2,
    "menthol": 2.0,
    "cinnamon": 1.6,
    "cilantro": 1.8,
    "sage": 1.8,
    "thyme": 1.7,
    "rosemary": 1.7,
    "pepper": 1.7,
    "cardamom": 1.6,
    "coconut": 1.1,
    "juniper": 1.7,
    "saffron": 1.8,
    "hemp": 1.7,
    "liquorice": 1.7,
    "gooseberry": 1.1,
    "banana": 1.1,
}

REPEAT_SHARE_FACTOR = 0.8  # a tobacco that repeats a flavour of the mix gets a smaller share
ROLE_WEIGHT = {BASE: 1.0, PARTNER: 0.55, ACCENT: 0.2, FRESH: 0.12}
ACCENT_POTENCY = 1.4  # a flavour at least this loud becomes the accent
COOLANT_CAP = 10.0  # percent
MIN_NEW_SHARE = 5.0  # what a tobacco gets at least next to those that keep their share
HERBAL_CAP = 30.0
ACCENT_CAP = 20.0
DARK_FACTOR = 0.75  # a dark leaf next to a light one is turned down
BALANCE_LIMIT = 0.7  # below that the mix gets a warning
IDEAL_LIFT = (0.35, 1.2)  # lift (tart + fresh) relative to sweetness


def potency_of(tobacco: Tobacco) -> float:
    """The loudest flavour note decides.

    A cooling note on top of a fruit ("lychee ice") is a finish, not the flavour itself: it does not
    make the tobacco an accent, it only adds a little.
    """
    return _potency(tobacco.notes)


@lru_cache(maxsize=8192)
def _potency(notes: tuple[str, ...]) -> float:
    flavour = [n for n in notes if family_of(n) != COOLANT]
    if not flavour:
        return max((NOTE_POTENCY.get(n, POTENCY[COOLANT]) for n in notes), default=1.0)
    loudest = max(NOTE_POTENCY.get(n, POTENCY.get(family_of(n), 1.0)) for n in flavour)
    return loudest * (1.1 if len(flavour) < len(notes) else 1.0)


def taste_of(tobacco: Tobacco) -> tuple[float, float, float, float]:
    """Average (sweet, tart, fresh, rich) of the notes."""
    return _taste(tobacco.notes)


@lru_cache(maxsize=8192)
def _taste(notes: tuple[str, ...]) -> tuple[float, float, float, float]:
    if not notes:
        return TASTE[OTHER]
    rows = [TASTE.get(family_of(n), TASTE[OTHER]) for n in notes]
    return tuple(sum(r[i] for r in rows) / len(rows) for i in range(4))  # type: ignore[return-value]


def assign_roles(tobaccos: Sequence[Tobacco]) -> tuple[str, ...]:
    """Role of each tobacco, in the given order.

    Cooling flavours are the *fresh* finish. Of the others the first one is the *base* (like
    hookahtools, the first choice leads), the loudest of the rest becomes the *accent* when it is
    loud enough, everything else is a *partner*.
    """
    roles = [PARTNER] * len(tobaccos)
    rest = [i for i, t in enumerate(tobaccos) if not t.is_coolant]
    for i, t in enumerate(tobaccos):
        if t.is_coolant:
            roles[i] = FRESH
    if rest:
        roles[rest[0]] = BASE
        others = rest[1:]
        if others:
            loudest = max(others, key=lambda i: (potency_of(tobaccos[i]), -i))
            if potency_of(tobaccos[loudest]) >= ACCENT_POTENCY:
                roles[loudest] = ACCENT
    return tuple(roles)


def _round_to_steps(values: list[float], step: float = 5.0) -> list[float]:
    """Round to multiples of ``step`` keeping the sum at 100 (largest remainder first)."""
    units = [v / step for v in values]
    floors = [int(u) for u in units]
    rest = round(100 / step) - sum(floors)
    order = sorted(range(len(values)), key=lambda i: (-(units[i] - floors[i]), -values[i], i))
    for i in order[: max(rest, 0)]:
        floors[i] += 1
    return [f * step for f in floors]


def role_shares(tobaccos: Sequence[Tobacco], roles: Sequence[str] | None = None) -> tuple[float, ...]:
    """Shares in percent (sum 100, steps of 5) from roles and aroma strength.

    Base and partners get shares by role, loud flavours get less, a dark leaf next to a light one
    is turned down. Cooling flavours are capped at 10 %, herbal-only flavours at 30 %, an accent at
    20 %; the surplus goes to the base.
    """
    n = len(tobaccos)
    if n == 0:
        return ()
    if n == 1:
        return (100.0,)
    roles = tuple(roles) if roles is not None else assign_roles(tobaccos)
    bases = {t.base for t in tobaccos if t.base}
    mixed_leaf = "dark" in bases and len(bases) > 1

    repeats = set(repeated_notes(t.notes for t in tobaccos))
    weights = []
    for tobacco, role in zip(tobaccos, roles, strict=True):
        weight = ROLE_WEIGHT[role]
        if role != FRESH:
            weight /= potency_of(tobacco) ** 0.5
        if mixed_leaf and tobacco.base == "dark":
            weight *= DARK_FACTOR
        if role != BASE and set(tobacco.notes) & repeats:
            weight *= REPEAT_SHARE_FACTOR
        weights.append(weight)
    total = sum(weights)
    shares = [100.0 * w / total for w in weights]

    base_index = roles.index(BASE) if BASE in roles else max(range(n), key=lambda i: shares[i])
    for i, (tobacco, role) in enumerate(zip(tobaccos, roles, strict=True)):
        cap = None
        if role == FRESH:
            cap = COOLANT_CAP
        elif role == ACCENT:
            cap = ACCENT_CAP
        elif tobacco.families == {"herbal"}:
            cap = HERBAL_CAP
        if cap is not None and i != base_index and shares[i] > cap:
            shares[base_index] += shares[i] - cap
            shares[i] = cap
    return tuple(_round_to_steps(shares))


def hold_shares(tobaccos: Sequence[Tobacco], shares: Sequence[float], held: Mapping[str, float]) -> tuple[float, ...]:
    """The shares when some tobaccos keep the ones they have; the others divide the rest.

    A cooling newcomer never gets more than its cap, and every newcomer gets at least a little.
    """
    old = {i: max(0.0, float(held[t.id])) for i, t in enumerate(tobaccos) if t.id in held}
    new = [i for i in range(len(tobaccos)) if i not in old]
    if not old or not new or sum(old.values()) <= 0:
        return tuple(shares)
    room = 100.0 - MIN_NEW_SHARE * len(new)
    if (kept := sum(old.values())) > room:
        old = {i: v * room / kept for i, v in old.items()}
    out = [old.get(i, 0.0) for i in range(len(tobaccos))]
    rest = 100.0 - sum(old.values())
    cool = [i for i in new if tobaccos[i].is_coolant]
    others = [i for i in new if i not in cool]
    total = sum(shares[i] for i in new) or 1.0
    for i in cool:
        out[i] = min(COOLANT_CAP, rest * shares[i] / total)
    rest -= sum(out[i] for i in cool)
    # only something cooling is new: what it does not need goes back to the others
    takers = {i: shares[i] for i in others} or old
    weight = sum(takers.values()) or 1.0
    for i, part in takers.items():
        out[i] += rest * part / weight
    tenths = [round(v, 1) for v in out]
    top = max(range(len(out)), key=lambda i: tenths[i])
    tenths[top] = round(tenths[top] + 100.0 - sum(tenths), 1)
    return tuple(tenths)


def balance(
    tobaccos: Sequence[Tobacco], shares: Sequence[float] | None = None, loud: Sequence[float] | None = None
) -> tuple[float, str | None]:
    """How balanced the mix is (0..1) and, if not, why (``too_sweet`` or ``too_sharp``).

    Sweet and rich flavours need something to lift them (tart, fresh) - sweet needs sour, fat needs
    acid. Too little lift is cloying, too much is sharp. ``loud``: how much louder than estimated each one is.
    """
    if len(tobaccos) < 2:
        return 1.0, None
    shares = shares if shares is not None else role_shares(tobaccos)
    if loud is not None:
        shares = [s * v for s, v in zip(shares, loud, strict=True)]
    total = sum(shares) or 1.0
    sweet = tart = fresh = rich = 0.0
    for tobacco, share in zip(tobaccos, shares, strict=True):
        s, t, f, r = taste_of(tobacco)
        weight = share / total
        sweet += weight * s
        tart += weight * t
        fresh += weight * f
        rich += weight * r
    load = sweet + 0.5 * rich
    lift = tart + 0.5 * fresh
    if load < 0.15:
        return 1.0, None
    ratio = lift / load
    low, high = IDEAL_LIFT
    if ratio < low:
        return max(0.0, ratio / low), "too_sweet"
    if ratio > high:
        return max(0.0, 1.0 - (ratio - high) / high), "too_sharp"
    return 1.0, None
