"""Pack the travel bag: how much of which tobacco for these mixes and bowls?"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .model import Tobacco


def pack_bag(
    mixes: Iterable[tuple[Sequence[str], Sequence[float], float]], tobaccos: Mapping[str, Tobacco], bowl_g: float
) -> dict[str, Any]:
    """Add up (ids, shares in percent, bowls); the biggest amount first.

    ``missing_g`` is what the stock does not cover; ``None`` when Larder does not know the grams.
    """
    need: dict[str, float] = {}
    bowls = 0.0
    for ids, shares, count in mixes:
        if count <= 0 or len(ids) != len(shares) or any(i not in tobaccos for i in ids):
            continue
        bowls += count
        for tid, share in zip(ids, shares, strict=True):
            need[tid] = need.get(tid, 0.0) + bowl_g * count * share / 100
    rows = []
    for tid, grams in sorted(need.items(), key=lambda x: (-x[1], tobaccos[x[0]].sort_key)):
        amount = round(grams, 1)
        if not amount:
            continue
        tobacco = tobaccos[tid]
        stock = tobacco.stock_g if tobacco.available else 0.0
        missing = None if stock is None else round(max(0.0, amount - stock), 1)
        rows.append({"id": tid, "grams": amount, "stock_g": stock, "missing_g": missing})
    return {"bowls": round(bowls, 1), "total_g": round(sum(r["grams"] for r in rows), 1), "rows": rows}
