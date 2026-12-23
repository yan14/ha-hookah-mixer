"""Numbers about your mixing: what you mix most, what you never touch, what got used up.

Pure functions over data the store already has (saved mixes, the event log); nothing here changes
the scoring. A saved mix keeps only when it was last touched, so a time range filters by that.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Sequence
from datetime import datetime, timedelta
from typing import Any

from .engine import Tobacco

RANGE_DAYS: dict[str, int | None] = {"30d": 30, "year": 365, "all": None}
LIMIT = 8


def _parse(ts: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(ts))
    except ValueError:
        return None


def build_stats(
    mixes: Sequence[dict[str, Any]],
    events: Sequence[dict[str, str]],
    tobaccos: Sequence[Tobacco],
    now: datetime,
    range_key: str = "all",
    *,
    limit: int = LIMIT,
    smoked: Collection[str] = (),
) -> dict[str, Any]:
    """The statistics for ``range_key`` (``30d``, ``year`` or ``all``). ``smoked``: ids Larder has bookings of."""
    days = RANGE_DAYS.get(range_key)
    cutoff = now - timedelta(days=days) if days else None

    def in_range(ts: Any) -> bool:
        if cutoff is None:
            return True
        when = _parse(ts)
        return when is not None and when >= cutoff

    by_id = {t.id: t for t in tobaccos}
    kept = [m for m in mixes if in_range(m.get("ts"))]
    counts: Counter[str] = Counter()
    brands: Counter[str] = Counter()
    for mix in kept:
        for tobacco_id_ in mix["ids"]:
            counts[tobacco_id_] += int(mix.get("count") or 0)
            tobacco = by_id.get(tobacco_id_)
            if tobacco is not None and tobacco.brand:
                brands[tobacco.brand] += int(mix.get("count") or 0)

    def name(tobacco_id_: str) -> str:
        t = by_id.get(tobacco_id_)
        return f"{t.brand} {t.name}".strip() if t else tobacco_id_

    most = sorted(((i, c) for i, c in counts.items() if c > 0 and i in by_id), key=lambda x: (-x[1], name(x[0])))
    unused = sorted(
        (t for t in tobaccos if t.available and not counts.get(t.id) and t.id not in smoked), key=lambda t: t.sort_key
    )
    rated = sorted(
        (m for m in kept if int(m.get("rating") or 0) >= 4),
        key=lambda m: (-int(m["rating"]), -int(m.get("count") or 0), str(m.get("name") or "")),
    )
    used_up = [e for e in reversed(events) if e["kind"] == "used_up" and in_range(e["ts"])]
    added = [e for e in reversed(events) if e["kind"] == "added" and in_range(e["ts"])]
    return {
        "range": range_key if range_key in RANGE_DAYS else "all",
        "totals": {
            "mixes": len(kept),
            "mixed": sum(int(m.get("count") or 0) for m in kept),
            "shelf": sum(1 for t in tobaccos if t.available),
            "unused": len(unused),
        },
        "most_mixed": [{"id": i, "label": name(i), "count": c} for i, c in most[:limit]],
        "unused": [{"id": t.id, "label": name(t.id)} for t in unused[: limit * 3]],
        "best_rated": [
            {
                "key": "|".join(sorted(m["ids"])) + (f"#{m['variant']}" if m.get("variant") else ""),
                "ids": list(m["ids"]),
                "name": m.get("name") or "",
                "rating": int(m["rating"]),
                "count": int(m.get("count") or 0),
            }
            for m in rated[:limit]
        ],
        "brands": [{"brand": b, "count": c} for b, c in brands.most_common(5) if c > 0],
        "used_up": [{"id": e["id"], "label": e["label"], "ts": e["ts"]} for e in used_up[:limit]],
        "added": [{"id": e["id"], "label": e["label"], "ts": e["ts"]} for e in added[:limit]],
    }
