"""A stand-in for a tobacco of a mix that is missing: similar flavour, and it still fits the rest."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .model import Reason, Tobacco
from .pairing import mix_score
from .suggest import DEFAULT_MIN_SCORE, TASTE_NUDGE
from .taste import Ratings, taste_bonus

MIN_SIMILARITY = 0.15
SIMILARITY_WEIGHT = 4.0  # points a perfectly similar tobacco gains over a dissimilar one


@dataclass(frozen=True, slots=True)
class Substitute:
    """A candidate for the missing tobacco, with the score of the mix once swapped."""

    tobacco: Tobacco
    score: float
    similarity: float
    reasons: tuple[Reason, ...]


# Families that feel alike: a peach can stand in for a strawberry far better than for mint.
_GROUPS: dict[str, str] = {
    **dict.fromkeys(("citrus", "berry", "stone_fruit", "tropical", "orchard", "melon", "grape"), "fruit"),
    **dict.fromkeys(("cream", "bakery", "nut_choc", "coffee", "candy"), "sweet"),
    **dict.fromkeys(("herbal", "floral", "spice"), "botanical"),
}


def _groups(families: frozenset[str]) -> frozenset[str]:
    return frozenset(_GROUPS.get(f, f) for f in families)


def _jaccard(a: frozenset[str] | set[str], b: frozenset[str] | set[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def similarity(a: Tobacco, b: Tobacco) -> float:
    """0 to 1: shared notes count most, then shared families, similar groups and the same leaf base."""
    value = (
        0.5 * _jaccard(set(a.notes), set(b.notes))
        + 0.25 * _jaccard(a.families, b.families)
        + 0.15 * _jaccard(_groups(a.families), _groups(b.families))
    )
    if a.base and a.base == b.base:
        value += 0.1
    return round(min(1.0, value), 3)


def substitutes(
    missing: Tobacco,
    others: Sequence[Tobacco],
    candidates: Iterable[Tobacco],
    *,
    limit: int = 3,
    min_score: float = DEFAULT_MIN_SCORE,
    ratings: Ratings = (),
    bonus: Mapping[str, float] | None = None,
) -> list[Substitute]:
    """The best stand-ins for ``missing`` that go with ``others``.

    Only tobaccos that are available, not already in the mix and similar enough are considered.
    Ranked by the fit of the swapped mix plus the similarity; your ratings nudge the order.
    """
    if not others:
        return []
    skip = {missing.id, *(t.id for t in others)}
    kept_ids = [t.id for t in others]
    ranked: list[tuple[float, Substitute]] = []
    for candidate in candidates:
        if candidate.id in skip or not candidate.available or not candidate.notes:
            continue
        sim = similarity(missing, candidate)
        if sim < MIN_SIMILARITY:
            continue
        result = mix_score([*others, candidate])
        if result.total < min_score:
            continue
        reasons: list[Reason] = []
        for pair in sorted((p for p in result.pairs if candidate.id in (p.a_id, p.b_id)), key=lambda p: -p.score):
            for reason in pair.reasons:
                if reason not in reasons:
                    reasons.append(reason)
        rank = result.total + SIMILARITY_WEIGHT * sim + TASTE_NUDGE * taste_bonus(candidate.id, kept_ids, ratings)
        rank += (bonus or {}).get(candidate.id, 0.0)
        ranked.append((rank, Substitute(candidate, result.total, sim, tuple(reasons[:3]))))
    ranked.sort(key=lambda item: (-item[0], not item[1].tobacco.is_allrounder, item[1].tobacco.sort_key))
    return [sub for _, sub in ranked[:limit]]
