"""Build a ``Mix`` from a chosen set of tobaccos."""

from __future__ import annotations

from collections.abc import Sequence

from .grams import default_shares
from .model import Mix, Tobacco
from .pairing import mix_score


def build_mix(tobaccos: Sequence[Tobacco]) -> Mix:
    """Score the combination and attach the default shares (in the given order)."""
    items = tuple(tobaccos)
    score = mix_score(items)
    return Mix(
        tobaccos=items, score=score.total, shares=default_shares(items), warnings=score.warnings, repeats=score.repeats
    )
