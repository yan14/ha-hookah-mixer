"""Your own taste: ratings of mixes nudge what is suggested and drawn.

Pure Python. ``ratings`` is a list of ``(ids, rating)`` with ``rating`` 1 to 5 (3 = neutral).
Tobaccos and pairs from well rated mixes become a bit more likely, those from badly rated mixes
less likely. It is a nudge, not a rule: the fit of the flavours still decides most.
"""

from __future__ import annotations

from collections.abc import Sequence

Ratings = Sequence[tuple[Sequence[str], int]]

PAIR_WEIGHT = 0.3  # a rated mix that held the candidate and something already in the mix
SINGLE_WEIGHT = 0.1  # a rated mix that held only the candidate
MIN_FACTOR = 0.4
MAX_FACTOR = 1.6


def _centered(rating: int) -> float:
    """-1 for 1 star, 0 for 3 stars, +1 for 5 stars."""
    return (max(1, min(5, rating)) - 3) / 2.0


def taste_bonus(candidate_id: str, current_ids: Sequence[str], ratings: Ratings) -> float:
    """From -1 (disliked) to +1 (liked) for a candidate next to what is already chosen."""
    current = set(current_ids)
    pair: list[float] = []
    single: list[float] = []
    for ids, rating in ratings:
        members = set(ids)
        if candidate_id not in members:
            continue
        (pair if members & current else single).append(_centered(rating))
    value = 0.0
    if pair:
        value += sum(pair) / len(pair)
    if single:
        value += sum(single) / len(single) * (SINGLE_WEIGHT / PAIR_WEIGHT) * (1.0 if not pair else 0.5)
    return max(-1.0, min(1.0, value))


def taste_factor(candidate_id: str, current_ids: Sequence[str], ratings: Ratings) -> float:
    """A weight around 1.0 to multiply into the draw."""
    if not ratings:
        return 1.0
    return max(MIN_FACTOR, min(MAX_FACTOR, 1.0 + PAIR_WEIGHT * 2 * taste_bonus(candidate_id, current_ids, ratings)))
