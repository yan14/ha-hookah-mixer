"""Mix and match: build a mix around one tobacco, with weighted randomness."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
import random
from types import MappingProxyType

from .mix import build_mix
from .model import Mix, Tobacco
from .opinion import NOTHING_BLOCKED, Blocked
from .pairing import mix_score
from .taste import Ratings, taste_factor
from .taxonomy import repeated_notes

DEFAULT_MIN_SCORE = 7.0
DEFAULT_SHARPNESS = 3.0  # higher = the best fits are picked more often
RECENT_DECAY = 0.8  # older mixes count less
ONE_SIDED_FACTOR = 0.4  # candidates from families that are already in the mix are less likely
NO_BOOST: Mapping[str, float] = MappingProxyType({})
REPEAT_FACTOR = 0.3  # candidates that repeat a flavour already in the mix are less likely


def _novelty(candidate: Tobacco, current: Sequence[Tobacco], recent: Sequence[Sequence[str]]) -> float:
    """1.0 for something new, smaller for tobaccos and pairs used in recent mixes."""
    pair_use = 0.0
    single_use = 0.0
    for age, mix_ids in enumerate(recent):
        decay = RECENT_DECAY**age
        ids = set(mix_ids)
        if candidate.id in ids:
            single_use += decay
            pair_use += decay * sum(1 for t in current if t.id in ids)
    return 1.0 / (1.0 + 2.0 * pair_use + 0.5 * single_use)


def _diversity(candidate: Tobacco, current: Sequence[Tobacco]) -> float:
    """Reduce the weight of candidates that only repeat families already in the mix."""
    if candidate.is_coolant:
        return 1.0
    known = frozenset().union(*(t.families for t in current if not t.is_coolant))
    return ONE_SIDED_FACTOR if candidate.families <= known else 1.0


def _repeat(candidate: Tobacco, current: Sequence[Tobacco]) -> float:
    """Reduce the weight of candidates that bring a flavour the mix already has."""
    before = set(repeated_notes(t.notes for t in current))
    after = set(repeated_notes(t.notes for t in (*current, candidate)))
    return REPEAT_FACTOR if after - before else 1.0


def limits(keep: Sequence[Tobacco], min_score: float) -> tuple[float, frozenset[str]]:
    """The lowest score and the warnings that rule a candidate out.

    Tobaccos you hold on to may go badly together: then the rest only has to make it no worse.
    """
    bad = frozenset({"two_coolants", "clash"})
    if len(keep) < 2:
        return min_score, bad
    now = mix_score(list(keep))
    return min(min_score, now.total - 0.5), bad - set(now.warnings)


def _build_once(
    keep: Sequence[Tobacco],
    pool: list[Tobacco],
    size: int,
    rng: random.Random,
    recent: Sequence[Sequence[str]],
    min_score: float,
    sharpness: float,
    ratings: Ratings = (),
    boost: Mapping[str, float] = NO_BOOST,
    blocked: Blocked = NOTHING_BLOCKED,
) -> list[Tobacco]:
    current = list(keep)
    floor, bad = limits(keep, min_score)
    pool = list(pool)
    while len(current) < size and pool:
        weighted: list[tuple[Tobacco, float]] = []
        ids = [t.id for t in current]
        for candidate in pool:
            if blocked.pair(candidate.id, ids) or (len(ids) + 1 == size and {*ids, candidate.id} in blocked.mixes):
                continue
            result = mix_score([*current, candidate])
            if result.total < floor or bad.intersection(result.warnings):
                continue
            weight = (
                (result.total / 10.0) ** sharpness
                * _novelty(candidate, current, recent)
                * _diversity(candidate, current)
                * _repeat(candidate, current)
                * taste_factor(candidate.id, [t.id for t in current], ratings)
                * boost.get(candidate.id, 1.0)
            )
            weighted.append((candidate, weight))
        if not weighted:
            break
        chosen = rng.choices([c for c, _ in weighted], weights=[w for _, w in weighted])[0]
        current.append(chosen)
        pool.remove(chosen)
    return current


def mix_and_match(
    start: Tobacco,
    candidates: Iterable[Tobacco],
    *,
    size: int = 3,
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
    """Build a mix of up to ``size`` tobaccos around ``start`` (and ``keep``, more tobaccos that have to stay).

    Each further tobacco is drawn at random, weighted by how well it fits what is
    already in the mix, and less likely if it (or the same pair) turned up in
    ``recent`` (a list of id lists, newest first). The same set as a recent mix is
    drawn again up to ``max_tries`` times. ``ratings`` (see ``taste``) make tobaccos and pairs
    from well rated mixes a bit more likely, ``boost`` (weight per id, see ``useup``) those that should go
    first. ``blocked`` mixes and pairs are never drawn. Returns ``None`` if nothing fits.
    """
    if size < 2:
        raise ValueError("size must be at least 2")
    rng = rng or random.Random()
    fixed = [start, *keep]
    fixed_ids = {t.id for t in fixed}
    pool = [c for c in candidates if c.id not in fixed_ids and (not stock_only or c.available)]
    recent_sets = [frozenset(ids) for ids in recent]

    best: list[Tobacco] = []
    repeated = False
    for _ in range(max(1, max_tries)):
        built = _build_once(fixed, pool, size, rng, recent, min_score, sharpness, ratings, boost, blocked)
        if len(built) < 2:
            return None
        if len(built) > len(fixed) and {t.id for t in built} in blocked.mixes:
            continue  # nothing more fitted, and like this it is not wanted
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
