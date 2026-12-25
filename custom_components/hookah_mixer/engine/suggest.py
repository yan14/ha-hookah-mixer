"""Step-by-step suggestions: what fits to what I have already chosen?"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .model import MixScore, Reason, Tobacco
from .opinion import NOTHING_BLOCKED, Blocked
from .pairing import mix_score
from .taste import Ratings, taste_bonus

DEFAULT_MIN_SCORE = 5.0
TASTE_NUDGE = 0.6  # points a well rated pair can move a suggestion up (or down); the shown score is unchanged


@dataclass(frozen=True, slots=True)
class Suggestion:
    """A tobacco that fits the selection, with the score of the whole new combination."""

    tobacco: Tobacco
    score: float
    reasons: tuple[Reason, ...]
    warnings: tuple[str, ...]


def reasons_for(tobacco_id: str, result: MixScore) -> tuple[Reason, ...]:
    """Why a tobacco goes with the others of a mix: the reasons of its best pairs."""
    pairs = sorted((p for p in result.pairs if tobacco_id in (p.a_id, p.b_id)), key=lambda p: -p.score)
    return tuple(dict.fromkeys(r for p in pairs for r in p.reasons))[:3]


def suggest(
    selected: Sequence[Tobacco],
    candidates: Iterable[Tobacco],
    *,
    limit: int = 8,
    min_score: float = DEFAULT_MIN_SCORE,
    stock_only: bool = True,
    ratings: Ratings = (),
    bonus: Mapping[str, float] | None = None,
    blocked: Blocked = NOTHING_BLOCKED,
) -> list[Suggestion]:
    """Rank the candidates by how well they fit the *whole* selection.

    With nothing selected there is nothing to fit, so the list is empty. Tobaccos
    that are already selected are left out; with ``stock_only`` so are those with no
    stock left. ``bonus`` (points per id) moves a tobacco up without changing its score, ``blocked`` mixes and pairs
    are left out. Equal scores are ordered by all-rounders first, then by name.
    """
    if not selected:
        return []
    chosen_ids = {t.id for t in selected}
    ranked: list[Suggestion] = []
    for candidate in candidates:
        if candidate.id in chosen_ids or (stock_only and not candidate.available):
            continue
        if blocked.pair(candidate.id, chosen_ids) or {*chosen_ids, candidate.id} in blocked.mixes:
            continue
        result = mix_score([*selected, candidate])
        if result.total < min_score:
            continue
        ranked.append(Suggestion(candidate, result.total, reasons_for(candidate.id, result), result.warnings))

    chosen_list = [t.id for t in selected]
    ranked.sort(
        key=lambda s: (
            -(
                s.score
                + TASTE_NUDGE * taste_bonus(s.tobacco.id, chosen_list, ratings)
                + (bonus or {}).get(s.tobacco.id, 0.0)
            ),
            not s.tobacco.is_allrounder,
            s.tobacco.sort_key,
        )
    )
    return ranked[:limit]
