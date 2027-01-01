"""What is worth knowing about a mix when it stands next to another one. Nothing here says which one is better."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .ask import leaf_shares, level, level_word
from .mix import mix_score
from .model import Tobacco
from .structure import BALANCE_LIMIT, balance


def weighted_notes(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> list[str]:
    """The flavours of a mix, the strongest first: by the share of the tobacco and the place in its list."""
    notes: dict[str, float] = {}
    for tobacco, share in zip(tobaccos, shares, strict=True):
        for at, note in enumerate(tobacco.notes):
            notes[note] = notes.get(note, 0) + share / (1 + at / 2)
    return sorted(notes, key=lambda n: -notes[n])


def describe(
    tobaccos: Sequence[Tobacco], shares: Sequence[float], loud: Sequence[float] | None = None
) -> dict[str, Any]:
    """Score, strength, balance, leaf and flavours. ``None`` or an empty word means: not known."""
    result = mix_score(list(tobaccos))
    value, word = balance(tobaccos, shares, loud)
    strength = level(tobaccos, shares)
    named = [t.id for t in tobaccos if not t.notes]
    return {
        "score": result.total,
        "parts": [{"code": code, "points": points} for code, points in result.parts],
        "no_notes": named,  # the score does not know what these taste like
        "strength": level_word(strength),
        "strength_part": strength is not None and any(not t.strength_level for t in tobaccos),
        "balance": None if named else word if value < BALANCE_LIMIT else "even",
        "leaf": {k: round(v) for k, v in leaf_shares(tobaccos, shares).items()},
        "leaf_part": any(not t.base for t in tobaccos),
        "notes": weighted_notes(tobaccos, shares),
    }
