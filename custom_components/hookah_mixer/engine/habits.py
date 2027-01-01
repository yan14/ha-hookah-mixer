"""What the user keeps changing at the shares: "always less mint".

The shares of the mixes that were kept are compared with what the mixer gives such a mix by itself. When the same
flavour is moved the same way in several of them, new mixes start a part of the way in that direction. It is always
measured against the untouched shares, so a suggestion that was already moved does not push itself any further.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from math import exp, log
from statistics import fmean

from .model import Tobacco
from .structure import role_shares
from .taxonomy import COOLANT, family_of
from .wishes import FAMILY_PREFIX

MIN_MIXES = 4  # different mixes with this flavour
MOVED = 0.1  # about a tenth more or less counts as moved
AGREE = 0.75  # so many of them have to go the same way
PART = 0.6  # how much of the usual change is applied
MAX_CHANGE = 0.35  # at most about 30 % less or 40 % more of a tobacco
MAX_TUNED = 0.4  # confirmed corrections: at most a third less or half more
FULL = 1.0  # a single mix never counts more than this


@dataclass(frozen=True, slots=True)
class Habit:
    """``group``: a flavour or ``fam:...``; ``change``: what is added to the logarithm of its share."""

    group: str
    change: float
    mixes: int
    tuned: bool = False  # a correction the user confirmed, see ``tuning``

    @property
    def less(self) -> bool:
        """Less of it than the mixer would take."""
        return self.change < 0


def _moves(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> list[float]:
    """Per tobacco how far it was moved, as logarithm.

    Less mint means more of everything else, so what most of the bowl did (the weighted median) counts as "not moved".
    """
    usual = role_shares(tobaccos)
    total = sum(shares) or 1.0
    moves = [log(max(100.0 * s / total, 1.0) / max(u, 1.0)) for s, u in zip(shares, usual, strict=True)]
    reached = 0.0
    middle = 0.0
    for move, usual_share in sorted(zip(moves, usual, strict=True)):
        reached += usual_share
        middle = move
        if reached >= 50.0:
            break
    return [max(-FULL, min(FULL, m - middle)) for m in moves]


def learn_habits(mixes: Iterable[tuple[Sequence[Tobacco], Sequence[float]]]) -> dict[str, Habit]:
    """From the kept mixes (their tobaccos in order, and the shares), one entry per set of tobaccos."""
    seen: dict[str, list[float]] = {}
    sources: dict[str, set[str]] = {}
    for tobaccos, shares in mixes:
        if len(tobaccos) < 2 or len(shares) != len(tobaccos) or sum(shares) <= 0:
            continue
        found: dict[str, list[float]] = {}
        for tobacco, move in zip(tobaccos, _moves(tobaccos, shares), strict=True):
            for group in {*tobacco.notes, *(FAMILY_PREFIX + family_of(n) for n in tobacco.notes)}:
                found.setdefault(group, []).append(move)
                sources.setdefault(group, set()).add(tobacco.id)
        for group, values in found.items():
            seen.setdefault(group, []).append(fmean(values))
    out = {}
    for group, values in seen.items():
        if len(values) < MIN_MIXES:
            continue
        # a whole family is only judged by more than one tobacco; cooling ones do the same job
        if group.startswith(FAMILY_PREFIX) and group != FAMILY_PREFIX + COOLANT and len(sources[group]) < 2:
            continue
        mean = fmean(values)
        same = sum(1 for v in values if v * mean > 0 and abs(v) >= MOVED)
        if abs(mean) < MOVED or same < AGREE * len(values):
            continue
        change = PART * mean * len(values) / (len(values) + 2)  # careful as long as there are few
        out[group] = Habit(group, round(max(-MAX_CHANGE, min(MAX_CHANGE, change)), 3), len(values))
    return out


def habit_of(note: str, habits: Mapping[str, Habit]) -> Habit | None:
    """What counts for a flavour: its own habit, else the one of its family."""
    return habits.get(note) or habits.get(FAMILY_PREFIX + family_of(note))


def _change(tobacco: Tobacco, habits: Mapping[str, Habit]) -> float:
    """What a tobacco is moved by: its flavours on average, but a correction of one of them counts in full."""
    found = [habit_of(n, habits) for n in tobacco.notes]
    if tuned := [h.change for h in found if h and h.tuned]:
        return max(-MAX_TUNED, min(MAX_TUNED, sum(tuned)))
    return fmean([h.change if h else 0.0 for h in found]) if found else 0.0


def apply_habits(
    tobaccos: Sequence[Tobacco], shares: Sequence[float], habits: Mapping[str, Habit]
) -> tuple[tuple[float, ...], tuple[Habit, ...]]:
    """The shares a bit closer to what the user makes of them, and the habits that made a difference."""
    if not habits or len(tobaccos) < 2 or sum(shares) <= 0:
        return tuple(shares), ()
    changes = [_change(t, habits) for t in tobaccos]
    if not any(changes):
        return tuple(shares), ()
    raw = [s * exp(c) for s, c in zip(shares, changes, strict=True)]
    total = sum(raw)
    exact = [100.0 * r / total for r in raw]
    new = [float(int(v)) for v in exact]
    for i in sorted(range(len(new)), key=lambda i: new[i] - exact[i])[: round(100 - sum(new))]:
        new[i] += 1.0
    used: dict[str, Habit] = {}
    for t, change, before, after in zip(tobaccos, changes, shares, new, strict=True):
        if change and (after - before) * change > 0 and abs(after - before) >= 1:
            for note in t.notes:
                if (h := habit_of(note, habits)) and h.change * change > 0:
                    used[h.group] = h
    return (tuple(new), tuple(used.values())) if used else (tuple(shares), ())
