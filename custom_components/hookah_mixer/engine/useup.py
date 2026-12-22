"""What should go first? Tobacco that is open for long, runs out of date or is only enough for one bowl.

Pure Python. The urgency only makes a tobacco more likely to be drawn; how well the flavours fit still
decides whether it gets into a mix at all.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .model import Tobacco

OPEN_FROM, OPEN_FULL = 21, 90  # days open: from when it counts, and when it cannot get more urgent
DATE_FROM = 45  # days before the date
LAST_LEVEL = 0.8
MAX_BOOST = 7.0  # the most urgent tobacco is drawn eight times as often


@dataclass(frozen=True, slots=True)
class UseUp:
    """Why a tobacco should go first: ``expired``/``expires`` (days), ``open`` (days) or ``last`` (grams)."""

    kind: str
    value: float
    level: float  # above 0 up to 1


def urgency(
    tobacco: Tobacco, *, open_days: int | None = None, date_days: int | None = None, bowl_g: float = 0.0
) -> list[UseUp]:
    """The reasons to use a tobacco soon, the most urgent first."""
    found: list[UseUp] = []
    if date_days is not None and date_days <= DATE_FROM:
        if date_days < 0:
            found.append(UseUp("expired", -date_days, 1.0))
        else:
            found.append(UseUp("expires", date_days, round(0.4 + 0.6 * (1 - date_days / DATE_FROM), 3)))
    if open_days is not None and open_days >= OPEN_FROM:
        level = min(1.0, 0.25 + 0.75 * (open_days - OPEN_FROM) / (OPEN_FULL - OPEN_FROM))
        found.append(UseUp("open", open_days, round(level, 3)))
    if tobacco.stock_g is not None and 0 < tobacco.stock_g <= bowl_g:
        found.append(UseUp("last", tobacco.stock_g, LAST_LEVEL))
    return sorted(found, key=lambda u: -u.level)


def boosts(reasons: Mapping[str, Iterable[UseUp]]) -> dict[str, float]:
    """The weight per tobacco id for the draw; whoever is not in there counts once."""
    return {tid: 1.0 + MAX_BOOST * max(u.level for u in found) for tid, r in reasons.items() if (found := list(r))}
