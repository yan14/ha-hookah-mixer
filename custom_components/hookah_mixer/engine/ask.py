"""What the four questions ask for: leaf, strength and ice, measured on a mix, and shares that come closer to it.

Only what is entered counts: a tobacco without a known leaf or strength is named, never guessed.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from .model import Tobacco
from .structure import ACCENT_POTENCY, COOLANT_CAP, MIN_NEW_SHARE, potency_of
from .taxonomy import COOLANT

LEVELS = {"light": 0.0, "medium": 1.0, "strong": 2.0}
LEVEL_NEAR = 0.5  # so far from the wished strength it still is that strength
ICE = {"none": (0.0, 0.0), "touch": (1.0, 12.0), "cold": (15.0, 40.0)}  # percent of the bowl with a cooling flavour
COLD_CAP = 20.0  # a purely cooling tobacco may get more than usual when it is to be really cold
LOUD_CAP = 25.0  # a loud flavour does not take over the mix for the sake of leaf or strength
LEAF_NEAR = 10.0  # percentage points
STEP = 5.0
MOST = {2: 85.0}  # percent one tobacco may get for the sake of an answer, 70 with more than two
EASY = 0.25  # as close to the wished strength is as good as exactly on it


@dataclass(frozen=True, slots=True)
class Goal:
    """What was answered; empty answers do not count. ``leaf``: percent per kind of leaf, 100 together."""

    leaf: Mapping[str, float] = field(default_factory=dict)
    strength: str = ""
    ice: str = ""

    @property
    def any(self) -> bool:
        """Is there something to aim at?"""
        return bool(self.leaf or self.strength or self.ice)


@dataclass(frozen=True, slots=True)
class Check:
    """One answer and what came of it. ``ok`` is ``None`` when nothing is known about it."""

    kind: str
    goal: object
    ok: bool | None
    got: object = None
    unknown: tuple[str, ...] = ()


def is_cooling(tobacco: Tobacco) -> bool:
    """A cooling flavour is in it, alone or with others."""
    return COOLANT in tobacco.families


def leaf_shares(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> dict[str, float]:
    """Percent per kind of leaf among the tobaccos whose leaf is known."""
    out: dict[str, float] = {}
    for t, s in zip(tobaccos, shares, strict=True):
        if t.base:
            out[t.base] = out.get(t.base, 0.0) + s
    total = sum(out.values())
    return {k: 100.0 * v / total for k, v in out.items()} if total else {}


def level(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float | None:
    """0 light to 2 strong, by the shares of the tobaccos whose strength is known."""
    known = [(LEVELS[t.strength_level], s) for t, s in zip(tobaccos, shares, strict=True) if t.strength_level in LEVELS]
    total = sum(s for _, s in known)
    return sum(v * s for v, s in known) / total if total else None


def level_word(value: float | None) -> str:
    """A word for the strength of a mix; empty when it is not known."""
    return "" if value is None else "light" if value < 0.67 else "strong" if value > 1.33 else "medium"


def ice_share(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float:
    """Percent of the bowl from tobaccos with a cooling flavour."""
    return 100.0 * sum(s for t, s in zip(tobaccos, shares, strict=True) if is_cooling(t)) / (sum(shares) or 1.0)


def _leaf_gap(goal: Goal, tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float | None:
    """Percentage points in the wrong kind of leaf."""
    got = leaf_shares(tobaccos, shares)
    return sum(max(0.0, want - got.get(k, 0.0)) for k, want in goal.leaf.items()) if got else None


def _ice_gap(goal: Goal, tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float:
    low, high = ICE[goal.ice]
    got = ice_share(tobaccos, shares)
    return max(low - got, got - high, 0.0)


def distance(goal: Goal, tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float:
    """How far a mix is from the answers; 1 is about where an answer is no longer met."""
    out, total = 0.0, sum(shares) or 1.0

    def blank(known: Sequence[bool]) -> float:
        return sum(s for k, s in zip(known, shares, strict=True) if not k) / total

    if goal.leaf:
        gap = _leaf_gap(goal, tobaccos, shares)
        out += (gap / LEAF_NEAR if gap is not None else 0.0) + 2.0 * blank([bool(t.base) for t in tobaccos])
    if goal.strength:
        now = level(tobaccos, shares)
        out += max(0.0, abs(now - LEVELS[goal.strength]) - EASY) / (LEVEL_NEAR - EASY) if now is not None else 0.0
        out += 2.0 * blank([t.strength_level in LEVELS for t in tobaccos])
    if goal.ice:
        out += _ice_gap(goal, tobaccos, shares) / 5.0
    return out


def _cap(tobacco: Tobacco, goal: Goal, count: int) -> float:
    if tobacco.is_coolant:
        return COLD_CAP if goal.ice == "cold" else COOLANT_CAP
    return LOUD_CAP if potency_of(tobacco) >= ACCENT_POTENCY else MOST.get(count, 70.0)


def fit_shares(goal: Goal, tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> tuple[float, ...]:
    """The shares moved in steps of 5 as long as that brings the mix closer to the answers.

    Every tobacco keeps at least a little, cooling and loud flavours do not get more than they should, and of two
    ways that are equally good the one closer to the usual shares wins.
    """
    start = [float(s) for s in shares]
    if not goal.any or len(start) < 2:
        return tuple(start)
    caps = [max(_cap(t, goal, len(start)), s) for t, s in zip(tobaccos, start, strict=True)]

    def cost(now: Sequence[float]) -> float:
        return distance(goal, tobaccos, now) + 0.01 * sum(abs(a - b) for a, b in zip(now, start, strict=True))

    now, best = start, cost(start)
    for _ in range(40):
        moves = []
        for i, give in enumerate(now):
            for j, take in enumerate(now):
                if i != j and give - STEP >= MIN_NEW_SHARE and take + STEP <= caps[j]:
                    other = list(now)
                    other[i], other[j] = give - STEP, take + STEP
                    moves.append(other)
        found = min(moves, key=cost, default=None)
        if found is None or cost(found) >= best - 1e-9:
            break
        now, best = found, cost(found)
    return tuple(now)


def leanings(goal: Goal, tobaccos: Sequence[Tobacco]) -> dict[str, float]:
    """A weight per tobacco for the draw: what the answers ask for comes more often, what is not known less often."""
    out = {}
    leaves, levels = Counter(t.base for t in tobaccos), Counter(t.strength_level for t in tobaccos)

    def rare(count: int, part: float = 1.0) -> float:
        """What was asked for and is rare on the shelf has to be drawn just as often."""
        return min(12.0, max(1.0, 2.0 * part * len(tobaccos) / count))

    for t in tobaccos:
        weight = 1.0
        if goal.leaf and not (t.is_coolant and goal.ice in ("touch", "cold")):
            part = goal.leaf.get(t.base, 0.0) / 100.0
            weight *= rare(leaves[t.base], part) if part else 0.15 if t.base else 0.4
        if goal.strength:
            known = LEVELS.get(t.strength_level)
            off = round(abs(known - LEVELS[goal.strength])) if known is not None else None
            weight *= 0.4 if off is None else (min(4.0, rare(levels[goal.strength], 0.5)), 0.6, 0.15)[off]
        if goal.ice in ("touch", "cold") and is_cooling(t):
            weight *= 1.5
        if weight != 1.0:
            out[t.id] = round(weight, 3)
    return out


def check_goal(goal: Goal, tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> list[Check]:
    """Which of the answers the mix meets."""
    out = []
    if goal.leaf:
        gap, got = _leaf_gap(goal, tobaccos, shares), leaf_shares(tobaccos, shares)
        blank = tuple(t.id for t in tobaccos if not t.base)
        ok = gap <= LEAF_NEAR if gap is not None else None
        out.append(Check("leaf", dict(goal.leaf), ok, {k: round(v) for k, v in got.items()}, blank))
    if goal.strength:
        now = level(tobaccos, shares)
        blank = tuple(t.id for t in tobaccos if t.strength_level not in LEVELS)
        ok = abs(now - LEVELS[goal.strength]) <= LEVEL_NEAR if now is not None else None
        name = min(LEVELS, key=lambda k: abs(LEVELS[k] - now)) if now is not None else None
        out.append(Check("strength", goal.strength, ok, name, blank))
    if goal.ice:
        blank = tuple(t.id for t in tobaccos if not t.notes)
        got = ice_share(tobaccos, shares)
        ok: bool | None = _ice_gap(goal, tobaccos, shares) == 0
        out.append(Check("ice", goal.ice, None if ok and goal.ice == "none" and blank else ok, round(got), blank))
    return out
