"""Plan an evening: several bowls one after the other, by strength, guests and stock."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
import random

from .engine import DEFAULT_MIN_SCORE, Mix, Tobacco, fewest_unkept, matches, split_grams, unkept
from .mixer_data import MixerData, mixer_data
from .mixing import WEAK_SCORE, Wishes, make_mix, wishes_for
from .store import HookahStore

COURSES = ("up", "down", "any")
MIN_BOWLS, MAX_BOWLS = 2, 8
LEVELS = {"light": 0.0, "medium": 1.0, "strong": 2.0}
UNKNOWN_LEVEL = 1.0  # the strength is not entered: it counts as medium
MAX_CHOICES = 3  # how many mixes that work are compared per bowl
MAX_TRIES = 9  # how often one is drawn for that
MAX_POOL = 80  # a big shelf: so many tobaccos, drawn anew for every bowl, are plenty to choose from
MIN_SHARE = 0.1  # less than this part of a bowl is not worth a tobacco


@dataclass(frozen=True, slots=True)
class Bowl:
    """One bowl of the evening."""

    ids: tuple[str, ...]
    shares: tuple[float, ...]
    score: float
    level: float = UNKNOWN_LEVEL  # 0 light to 2 strong


def tobacco_level(tobacco: Tobacco) -> float:
    """How strong a tobacco counts, unknown as medium."""
    return LEVELS.get(tobacco.strength_level, UNKNOWN_LEVEL)


def mix_level(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> float:
    """The strength of a mix, by the shares."""
    total = sum(shares) or 1.0
    return round(sum(tobacco_level(t) * s for t, s in zip(tobaccos, shares, strict=True)) / total, 2)


def targets(count: int, course: str) -> list[float | None]:
    """The strength every bowl should have: evenly from light to strong or back; ``None`` when it does not matter."""
    if course == "any":
        return [None] * count
    steps = [2.0 * i / (count - 1) for i in range(count)] if count > 1 else [UNKNOWN_LEVEL]
    return list(steps if course == "up" else reversed(steps))


class Stock:
    """What is left on the shelf after the bowls that are planned already."""

    def __init__(self, tobaccos: Sequence[Tobacco], total_g: float) -> None:
        self.total_g = total_g
        self.left = {t.id: t.stock_g for t in tobaccos if t.stock_g is not None}

    def grams(self, ids: Sequence[str], shares: Sequence[float]) -> dict[str, float]:
        """The grams of one bowl."""
        return dict(zip(ids, split_grams(self.total_g, shares), strict=True))

    def take(self, ids: Sequence[str], shares: Sequence[float]) -> None:
        """Set the grams of a bowl aside."""
        for tid, grams in self.grams(ids, shares).items():
            if tid in self.left:
                self.left[tid] = round(self.left[tid] - grams, 1)

    def short(self, ids: Sequence[str], shares: Sequence[float]) -> set[str]:
        """The tobaccos that are not enough for this bowl."""
        return {tid for tid, g in self.grams(ids, shares).items() if tid in self.left and self.left[tid] < g - 0.05}

    def pool(self, tobaccos: Sequence[Tobacco]) -> list[Tobacco]:
        """The tobaccos with what is left of them, without those that are as good as gone."""
        least = self.total_g * MIN_SHARE
        return [
            replace(t, stock_g=self.left[t.id]) if t.id in self.left else t
            for t in tobaccos
            if t.id not in self.left or self.left[t.id] >= least
        ]


def _draw(
    data: MixerData,
    stock: Stock,
    shelf: list[Tobacco],
    target: float | None,
    taken: Sequence[Sequence[str]],
    wishes: Wishes,
    size: int,
    use_up: bool,
) -> Mix | None:
    """The best of a few mixes for one bowl: close to the wished strength, different from the others, in stock."""
    nudge = {t.id: 1.0 / (1.0 + 4.0 * abs(tobacco_level(t) - target) ** 2) for t in shelf} if target is not None else {}
    seen = {frozenset(ids) for ids in taken}
    # what nobody on the shelf can give is no reason to go on searching
    promises = [p for p in wishes.promises if any(matches(t, p) for t in shelf)]
    least = fewest_unkept(shelf, promises, size)  # more wishes than places: some have to wait for another bowl
    if len(shelf) > MAX_POOL and not use_up:
        # those somebody wished for come first, half of the places at most
        asked = {t.id for t in shelf if any(matches(t, p) for p in wishes.promises)}
        mixed = random.sample(shelf, len(shelf))
        first = [t for t in mixed if t.id in asked][: MAX_POOL // 2]
        have = {t.id for t in first}
        shelf = [*first, *(t for t in mixed if t.id not in have)][:MAX_POOL]
    for min_score in (DEFAULT_MIN_SCORE, WEAK_SCORE):
        found: list[Mix] = []
        out: set[str] = set()  # not enough of it for the share it got
        for _ in range(MAX_TRIES):
            pool = [t for t in stock.pool(shelf) if t.id not in out]
            mix, _used = make_mix(
                data,
                size=size,
                use_up=use_up,
                wishes=wishes,
                min_score=min_score,
                pool=pool,
                nudge=nudge,
                recent=[*reversed(taken), *data.recent],
            )
            if mix is None:
                break
            ids = [t.id for t in mix.tobaccos]
            if short := stock.short(ids, mix.shares):
                out |= short
            elif frozenset(ids) not in seen:
                found.append(mix)
                # a mix with something for everybody ends the search, unless the strength is to be compared
                good = sum(1 for m in found if len(unkept(m.tobaccos, promises)) <= least)
                if good >= (MAX_CHOICES if target is not None else 1):
                    break
        if found:
            # guests and wishes first, then the strength
            return min(
                found,
                key=lambda m: (
                    len(unkept(m.tobaccos, promises)),
                    abs(mix_level(m.tobaccos, m.shares) - target) if target is not None else 0.0,
                    -m.score,
                ),
            )
    return None


def plan_evening(
    source: HookahStore | MixerData,
    count: int,
    total_g: float,
    *,
    course: str = "up",
    size: int = 3,
    use_up: bool = False,
    wishes: Wishes | None = None,
    keep: Sequence[Sequence[tuple[Sequence[str], Sequence[float]]]] = (),
    at: int | None = None,
    old: Sequence[str] = (),
) -> list[Bowl]:
    """The bowls of an evening, fewer than ``count`` when the shelf does not give more.

    ``at`` asks for one bowl only, the one at this place. ``keep`` are then the others: first those that still need
    tobacco from the shelf, second those that were deducted already. ``old`` is the mix that is to be replaced.
    Nothing is saved, and the mixer does not avoid these mixes later. This is a lot of work: call it in the executor,
    with ``mixer_data`` read on the event loop before.
    """
    data = mixer_data(source)
    wishes = wishes or wishes_for(data)
    tobaccos = list(data.tobaccos)
    shelf = wishes.drawable(tobaccos)
    stock = Stock(tobaccos, total_g)
    waiting, gone = (*keep, (), ())[:2]
    for ids, shares in waiting:
        stock.take(ids, shares)
    taken: list[Sequence[str]] = [ids for ids, _ in (*waiting, *gone)]
    if old:
        taken.append(old)
    goals = targets(count, course)
    bowls: list[Bowl] = []
    for goal in goals if at is None else [goals[at]]:
        mix = _draw(data, stock, shelf, goal, taken, wishes, size, use_up)
        if mix is None:
            break
        ids = tuple(t.id for t in mix.tobaccos)
        stock.take(ids, mix.shares)
        taken.append(ids)
        bowls.append(Bowl(ids, tuple(mix.shares), mix.score, mix_level(mix.tobaccos, mix.shares)))
    if at is None and course != "any":
        # the shelf decides how close each one came: in the end the order counts
        bowls.sort(key=lambda b: b.level, reverse=course == "down")
    return bowls
