"""Default shares and the gram calculator (one decimal place, exact sum)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

from .model import Tobacco

# shares in percent by number of flavours, strongest first
SHARE_TEMPLATES: dict[int, tuple[float, ...]] = {
    1: (100.0,),
    2: (60.0, 40.0),
    3: (50.0, 30.0, 20.0),
    4: (40.0, 30.0, 20.0, 10.0),
    5: (32.0, 24.0, 20.0, 14.0, 10.0),
}
COOLANT_CAP = 10.0  # a cooling flavour never gets more than this many percent


def default_shares(tobaccos: Sequence[Tobacco]) -> tuple[float, ...]:
    """Shares in percent for the tobaccos, in the same order as given (sum 100).

    The first non-cooling tobacco is the base and gets the biggest share; cooling
    flavours go last and are capped, the surplus goes to the base.
    """
    n = len(tobaccos)
    if n == 0:
        return ()
    if n not in SHARE_TEMPLATES:
        return tuple(100.0 / n for _ in range(n))

    order = [i for i, t in enumerate(tobaccos) if not t.is_coolant] + [
        i for i, t in enumerate(tobaccos) if t.is_coolant
    ]
    shares = [0.0] * n
    for rank, index in enumerate(order):
        shares[index] = SHARE_TEMPLATES[n][rank]

    base = order[0]
    if not tobaccos[base].is_coolant:
        for index in order:
            if tobaccos[index].is_coolant and shares[index] > COOLANT_CAP:
                shares[base] += shares[index] - COOLANT_CAP
                shares[index] = COOLANT_CAP
    return tuple(shares)


def split_grams(total_g: float, shares: Sequence[float]) -> tuple[float, ...]:
    """Split ``total_g`` according to ``shares`` in steps of 0.1 g; the sum is exact.

    The rest after rounding down goes to the biggest fractions (ties: bigger share
    first). Every share above zero gets at least 0.1 g.
    """
    if total_g <= 0:
        raise ValueError("total must be positive")
    if not shares or any(s < 0 for s in shares) or sum(shares) <= 0:
        raise ValueError("shares must be non-negative and not all zero")

    total_tenths = int((Decimal(str(total_g)) * 10).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    positive = [i for i, s in enumerate(shares) if s > 0]
    if total_tenths < len(positive):
        raise ValueError("total is too small for the number of flavours")

    weights = [Decimal(str(s)) for s in shares]
    weight_sum = sum(weights)
    raw = [w / weight_sum * total_tenths for w in weights]
    tenths = [int(r) for r in raw]  # rounds down, values are not negative

    rest = total_tenths - sum(tenths)
    by_fraction = sorted(range(len(shares)), key=lambda i: (-(raw[i] - tenths[i]), -weights[i], i))
    for i in by_fraction[:rest]:
        tenths[i] += 1

    for i in positive:  # at least 0.1 g for every flavour that takes part
        if tenths[i] == 0:
            donor = max(range(len(tenths)), key=lambda j: (tenths[j], -j))
            tenths[donor] -= 1
            tenths[i] = 1

    return tuple(float(Decimal(t) / 10) for t in tenths)


def stock_shortages(tobaccos: Sequence[Tobacco], grams: Sequence[float]) -> list[tuple[Tobacco, float]]:
    """Tobaccos whose known stock is smaller than the grams needed, with the missing grams."""
    short = []
    for tobacco, needed in zip(tobaccos, grams, strict=True):
        if tobacco.stock_g is not None and tobacco.stock_g < needed:
            short.append((tobacco, round(needed - tobacco.stock_g, 1)))
    return short
