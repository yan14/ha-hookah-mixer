"""What the user says about single tobaccos, and mixes or pairs that must not be suggested again.

Pure Python. An opinion is only the impression of the user: ``taste`` and ``tolerate`` from 1 to 5 and how much
``heat`` the tobacco takes. It moves what is drawn and suggested; what the user picks is never touched.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

HEATS = ("little", "medium", "much")
TASTE_WEIGHT = {1: 0.15, 2: 0.5, 3: 1.0, 4: 1.4, 5: 1.8}  # how likely it is drawn
TOLERATE_WEIGHT = {2: 0.25}  # 1 is never drawn at all
TASTE_POINTS = {1: -2.0, 2: -0.8, 4: 0.4, 5: 0.8}  # the place in the list of suggestions
TOLERATE_POINTS = {1: -4.0, 2: -1.5}


def never_drawn(opinion: Mapping[str, Any] | None) -> bool:
    """The user does not tolerate it at all: only they can put it into a mix."""
    return bool(opinion) and opinion.get("tolerate") == 1


def opinion_weights(opinions: Mapping[str, Mapping[str, Any]]) -> dict[str, float]:
    """A weight per tobacco for the draw."""
    out = {}
    for tid, e in opinions.items():
        weight = TASTE_WEIGHT.get(e.get("taste"), 1.0) * TOLERATE_WEIGHT.get(e.get("tolerate"), 1.0)
        if weight != 1.0:
            out[tid] = weight
    return out


def opinion_points(opinions: Mapping[str, Mapping[str, Any]]) -> dict[str, float]:
    """Points per tobacco for the order of the suggestions."""
    out = {}
    for tid, e in opinions.items():
        points = TASTE_POINTS.get(e.get("taste"), 0.0) + TOLERATE_POINTS.get(e.get("tolerate"), 0.0)
        if points:
            out[tid] = points
    return out


@dataclass(frozen=True, slots=True)
class Blocked:
    """Mixes with exactly these tobaccos, and pairs that must not be in one mix."""

    mixes: frozenset[frozenset[str]] = frozenset()
    pairs: frozenset[frozenset[str]] = frozenset()

    def pair(self, candidate: str, current: Iterable[str]) -> bool:
        """The candidate must not be together with one of the others."""
        return bool(self.pairs) and any(frozenset((candidate, i)) in self.pairs for i in current)

    def mix(self, ids: Iterable[str]) -> bool:
        """These tobaccos are a blocked mix, or two of them a blocked pair."""
        found = frozenset(ids)
        return found in self.mixes or any(p <= found for p in self.pairs)


NOTHING_BLOCKED = Blocked()
