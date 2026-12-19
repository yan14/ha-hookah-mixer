"""Your own taste: ratings of mixes nudge what is suggested and drawn.

Pure Python. ``ratings`` is a list of ``(ids, rating)`` with ``rating`` 1 to 5 (3 = neutral).
Tobaccos and pairs from well rated mixes become a bit more likely, those from badly rated mixes
less likely. It is a nudge, not a rule: the fit of the flavours still decides most.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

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


@dataclass(frozen=True, slots=True)
class TasteNote:
    """How much a flavour note is liked (+1) or disliked (-1) across the rated mixes."""

    note: str
    score: float
    mixes: int  # in how many rated mixes the note appeared


MIN_PROFILE_SCORE = 0.05


def taste_profile(
    ratings: Ratings, notes_of: Mapping[str, Sequence[str]], *, top: int = 6
) -> tuple[list[TasteNote], list[TasteNote]]:
    """Liked and disliked flavour notes from the rated mixes (3 stars = neutral).

    Every rated mix counts once per note it brings along. The average is pulled towards 0 with one
    neutral vote, so a note seen in a single mix does not rank as high as one seen in many.
    """
    sums: dict[str, float] = {}
    counts: dict[str, int] = {}
    for ids, rating in ratings:
        weight = _centered(rating)
        notes = {n for i in ids for n in notes_of.get(i, ())}
        for note in notes:
            sums[note] = sums.get(note, 0.0) + weight
            counts[note] = counts.get(note, 0) + 1
    scored = [TasteNote(n, round(sums[n] / (counts[n] + 1), 3), counts[n]) for n in sums]
    liked = sorted((t for t in scored if t.score >= MIN_PROFILE_SCORE), key=lambda t: (-t.score, -t.mixes, t.note))
    disliked = sorted((t for t in scored if t.score <= -MIN_PROFILE_SCORE), key=lambda t: (t.score, -t.mixes, t.note))
    return liked[:top], disliked[:top]
