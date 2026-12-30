"""The year in review: only from what is already there (diary, Larder's history, saved mixes, opinions)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, tzinfo
from typing import Any

from .engine import (
    Booking,
    LarderInfo,
    Tobacco,
    session_times,
    split_grams,
    summarize_history,
)
from .stats import _parse

FEW = 5  # fewer sessions than this say little about a year
TOP = 5
MAX_DIARY = 100
GOOD = 4  # stars


def _name(mix: Mapping[str, Any], labels: Mapping[str, str]) -> str:
    return mix["name"] or " + ".join(labels.get(i, i) for i in mix["ids"])


def _times(mixes: Mapping[str, dict[str, Any]], bookings: Sequence[Booking], labels: Mapping[str, str]) -> dict:
    """When every mix was smoked: by the diary or by Larder's history, whatever knows more; else its last time."""
    larder = session_times(bookings)
    out: dict[str, list[datetime]] = {}
    for key, mix in mixes.items():
        if mix["suggested"]:
            continue
        diary = sorted(w for e in mix["diary"] if (w := _parse(e["ts"])) and w.tzinfo)
        booked = larder.pop(_name(mix, labels), [])
        times = diary if len(diary) >= len(booked) else booked
        last = _parse(mix["mixed_ts"])
        if last and last.tzinfo and not any(t.year == last.year for t in times):
            times = sorted([*times, last])
        if times:
            out[key] = times
    return out


def _estimate(
    counts: Mapping[str, int],
    mixes: Mapping[str, dict[str, Any]],
    packs: Mapping[str, Mapping[str, Any]],
    usual_g: float,
    bowl_g: float,
) -> tuple[dict[str, float], float | None, bool]:
    """Grams per tobacco and the cost, worked out from the saved mixes; the flag says that some prices are missing."""
    grams: Counter[str] = Counter()
    for key, times in counts.items():
        mix = mixes[key]
        shares = mix["shares"] or [100 / len(mix["ids"])] * len(mix["ids"])
        for tid, g in zip(mix["ids"], split_grams(mix["total_g"] or bowl_g, shares), strict=True):
            grams[tid] += g * times
    cost, priced = 0.0, 0
    for tid, g in grams.items():
        data = packs.get(tid) or {}
        if data.get("price"):
            cost += g / (data.get("pack_g") or usual_g) * data["price"]
            priced += 1
    return dict(grams), round(cost, 2) if priced else None, 0 < priced < len(grams)


def build_year(
    year: int | None,
    *,
    mixes: Mapping[str, dict[str, Any]],
    tobaccos: Sequence[Tobacco],
    bookings: Sequence[Booking],
    sessions: Sequence[Booking] | None = None,
    tobacco_of: Mapping[tuple[str, str], str],
    packs: Mapping[str, Mapping[str, Any]],
    infos: Mapping[str, LarderInfo],
    opinions: Mapping[str, Mapping[str, Any]],
    zone: tzinfo,
    now: datetime,
    usual_g: float,
    bowl_g: float,
) -> dict[str, Any]:
    """One year; without ``year`` this one, or the last one as long as this one is still empty.

    ``sessions``: the bookings without what is mixed and still waits to be smoked.
    """
    by_id = {t.id: t for t in tobaccos}
    labels = {t.id: f"{t.brand} {t.name}".strip() for t in tobaccos}
    times = {
        k: [t.astimezone(zone) for t in ts]
        for k, ts in _times(mixes, bookings if sessions is None else sessions, labels).items()
    }
    smoked = [b for b in bookings if b.outcome != "thrown"]
    known = Counter(t.year for ts in times.values() for t in ts)
    years = sorted({*known, *(b.when.astimezone(zone).year for b in smoked), now.astimezone(zone).year}, reverse=True)
    if year is None:
        year = next((y for y in years[:2] if known[y] >= FEW), years[0])
    counts = {k: n for k, ts in times.items() if (n := sum(1 for t in ts if t.year == year))}

    def entry(key: str) -> dict[str, Any]:
        m = mixes[key]
        fields = ("ids", "shares", "name", "rating", "favorite")
        return {"key": key, **{f: m[f] for f in fields}, "times": counts[key]}

    def worth(key: str) -> tuple[int, int, int]:
        return (5 if mixes[key]["favorite"] else mixes[key]["rating"], counts[key], mixes[key]["rating"])

    liked = sorted((k for k in counts if worth(k)[0] >= GOOD), key=worth, reverse=True)
    often = sorted(counts, key=lambda k: (counts[k], worth(k)), reverse=True)

    start, end = datetime(year, 1, 1, tzinfo=zone), datetime(year + 1, 1, 1, tzinfo=zone)
    real = summarize_history(
        [b for b in bookings if start <= b.when < end], tobacco_of, packs, infos, zone, limit=TOP, usual_g=usual_g
    )
    if real["total"]["grams"]:
        total, estimated = real["total"], False
        fields = ("id", "label", "grams", "product", "brand")
        most = [{f: t[f] for f in fields if f in t} for t in real["tobaccos"]]
    else:
        grams, cost, partly = _estimate(counts, mixes, packs, usual_g, bowl_g)
        total, estimated = {"grams": round(sum(grams.values()), 1), "cost": cost, "partly": partly}, True
        ranked = sorted(grams.items(), key=lambda x: (-x[1], x[0]))[:TOP]
        most = [{"id": i, "label": labels.get(i, i), "grams": round(g, 1)} for i, g in ranked]

    # the first time a tobacco turns up anywhere
    first: dict[str, datetime] = {}
    seen = [(tid, t) for k, ts in times.items() for tid in mixes[k]["ids"] for t in ts]
    seen += [(tid, b.when.astimezone(zone)) for b in smoked if (tid := tobacco_of.get((b.product, b.brand)))]
    for tid, when in seen:
        first[tid] = min(first.get(tid, when), when)
    stars: Counter[str] = Counter()
    for key in liked:
        for tid in mixes[key]["ids"]:
            stars[tid] = max(stars[tid], worth(key)[0])
    for tid, opinion in opinions.items():
        taste = opinion.get("taste") or 0
        stars[tid] = taste if taste else stars[tid]  # what was said about the tobacco itself counts more
    found = [t for t, when in first.items() if when.year == year and stars[t] >= GOOD and t in by_id]
    found.sort(key=lambda t: (-stars[t], first[t]))

    notes: Counter[str] = Counter()
    for key, n in counts.items():
        for note in {n for tid in mixes[key]["ids"] if tid in by_id for n in by_id[tid].notes}:
            notes[note] += n
    months = Counter(t.month for ts in times.values() for t in ts if t.year == year)
    diary = [
        {"ts": e["ts"], "key": key, "result": e["result"]}
        for key, m in mixes.items()
        for e in m["diary"]
        if (w := _parse(e["ts"])) and w.tzinfo and w.astimezone(zone).year == year
    ]
    diary.sort(key=lambda e: datetime.fromisoformat(e["ts"]).astimezone(UTC), reverse=True)
    sessions = sum(counts.values())
    return {
        "year": year,
        "years": years,
        "sessions": sessions,
        "few": sessions < FEW,
        "running": year == now.astimezone(zone).year,
        "months": [months[m] for m in range(1, 13)],
        "favorite": entry(liked[0]) if liked else None,
        "often": [entry(k) for k in often[:TOP]],
        "tobaccos": most,
        "total": total,
        "estimated": estimated,
        "discoveries": [{"id": t, "ts": first[t].isoformat()} for t in found[:TOP]],
        # nothing older is known: then everything looks new
        "first_year": bool(first) and min(first.values()).year == year,
        "notes": [n for n, _ in sorted(notes.items(), key=lambda x: (-x[1], x[0]))[:TOP]],
        "diary": diary[:MAX_DIARY],
        "diary_total": len(diary),
    }
