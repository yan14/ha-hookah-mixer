"""Really use up what is nearly empty: the shares follow the last grams.

Pure Python. A tobacco never gets more than suits its part in the mix, and the mix must not become too sweet or too
sharp by it. What cannot be used stays in the pack; the caller says how much.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

from .grams import split_grams
from .model import Tobacco
from .structure import (
    ACCENT,
    ACCENT_CAP,
    BALANCE_LIMIT,
    BASE,
    COOLANT_CAP,
    FRESH,
    HERBAL_CAP,
    MIN_NEW_SHARE,
    assign_roles,
    balance,
    hold_shares,
)

BASE_CAP, PARTNER_CAP = 75.0, 50.0  # percent
STEP = 1.0  # percent less per try when the mix would get out of balance


def _cap(tobacco: Tobacco, role: str) -> float:
    if tobacco.is_coolant:
        return COOLANT_CAP
    if role != BASE and tobacco.families == {"herbal"}:
        return HERBAL_CAP
    return {BASE: BASE_CAP, ACCENT: ACCENT_CAP, FRESH: COOLANT_CAP}.get(role, PARTNER_CAP)


def use_rest(
    tobaccos: Sequence[Tobacco],
    shares: Sequence[float],
    total_g: float,
    rests: Mapping[str, float],
    fixed: Collection[str] = (),
) -> tuple[float, ...]:
    """The shares with which the ``rests`` (grams by tobacco id) are used up as far as the mix allows.

    ``fixed`` keep their share when something else can give way.
    """
    now = tuple(shares)
    roles = assign_roles(tobaccos)
    caps = {t.id: max(_cap(t, r), s) for t, r, s in zip(tobaccos, roles, shares, strict=True)}
    others = [t.id for t in tobaccos if t.id not in rests]
    kept = {t.id: s for t, s in zip(tobaccos, shares, strict=True) if t.id in fixed and t.id not in rests}
    if not set(others) - set(kept):
        kept = {}
    was_fine = balance(tobaccos, shares)[0] >= BALANCE_LIMIT
    done: dict[str, float] = {}

    def attempt(share: float, tid: str) -> tuple[float, ...] | None:
        held = {**kept, **done, tid: share}
        if len(held) == len(tobaccos) or sum(held.values()) > 100 - MIN_NEW_SHARE * (len(tobaccos) - len(held)):
            return None
        out = hold_shares(tobaccos, shares, held)
        if any(s > caps[t.id] + 0.05 for t, s in zip(tobaccos, out, strict=True)):
            return None
        if was_fine and balance(tobaccos, out)[0] < BALANCE_LIMIT:
            return None
        grams = split_grams(total_g, out)
        if any(t.id in rests and t.id in held and g > rests[t.id] for t, g in zip(tobaccos, grams, strict=True)):
            return None
        return out

    # the smallest rest first: it fits most easily
    for tid in sorted((t.id for t in tobaccos if rests.get(t.id, 0) > 0), key=lambda i: rests[i]):
        goal = min(caps[tid], round(rests[tid] / total_g * 100, 1))
        # exactly the rest, or a hair less because of the rounding; then as much as the mix allows
        tries = [goal, goal - 0.1, goal - 0.2]
        usual = now[next(i for i, t in enumerate(tobaccos) if t.id == tid)]
        while tries[-1] - STEP > usual:
            tries.append(tries[-1] - STEP)
        for share in tries:
            if share > 0 and (out := attempt(round(share, 1), tid)) is not None:
                now, done[tid] = out, round(share, 1)
                break
    return now
