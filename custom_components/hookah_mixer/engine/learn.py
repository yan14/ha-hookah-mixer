"""What the diary teaches: which set-up worked, and how a mix really tasted. Nothing is changed by it.

Pure Python. With few rated sessions nothing is concluded; the caller says how many there were.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .model import Tobacco
from .structure import COOLANT_CAP, MIN_NEW_SHARE, hold_shares

ENOUGH = 3  # rated sessions before anything is said
TWICE = 2  # one good evening is luck
CLEAR = 0.5  # stars between the best and the next set-up
STEP = 5.0  # percent more or less for the next time
TASTES = ("yes", "much", "little")
SAID = ("strong", "mild", "fresh", "sweet")  # what a guest can tap besides the stars
FEW_ANSWERS = 3  # with fewer answers there is no average


def _setup(entry: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    """What is the same when two sessions were prepared alike; minutes and degrees always differ a little."""
    setup, start, smoke = entry["setup"], entry["start"], entry["smoke"]
    coals, layout = (smoke[k] or start[k] for k in ("coals", "layout"))
    return setup["device"], setup["head"], setup["head_desc"], coals, layout


def _minutes(phase: Mapping[str, Any]) -> int:
    return (phase["minutes"] or 0) + sum(s.get("minutes") or 0 for s in phase["steps"])


def _degrees(entry: Mapping[str, Any]) -> int | None:
    """The temperature most of the smoking was done with."""
    steps = [s for s in entry["smoke"]["steps"] if s.get("deg")]
    return max(steps, key=lambda s: s.get("minutes") or 0)["deg"] if steps else None


def _mean(values: Iterable[float | None]) -> int | None:
    known = [v for v in values if v]
    return round(sum(known) / len(known)) if known else None


def guests_say(answers: Iterable[Mapping[str, Any] | None]) -> dict[str, Any]:
    """What guests said about some sessions: how many answers, and the average of the stars if there are enough."""
    counts = [sum(row) for row in zip(*(a["stars"] for a in answers if a), strict=True)]
    total = sum(counts)
    mean = round(sum(n * (i + 1) for i, n in enumerate(counts)) / total, 1) if total >= FEW_ANSWERS else None
    return {"answers": total, "stars": mean}


def best_setup(sessions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The set-ups of these diary entries, the best rated first.

    ``verdict``: ``few`` rated sessions, only ``one`` set-up tried, no clear difference (``even``), or ``clear``.
    """
    groups: dict[tuple[str, ...], list[Mapping[str, Any]]] = {}
    for entry in sessions:
        setup = _setup(entry)
        if any(setup):
            groups.setdefault(tuple(x.casefold() for x in setup), []).append(entry)
    out = []
    for entries in groups.values():
        rated = [e["stars"] for e in entries if e["stars"]]
        top = max(entries, key=lambda e: (e["stars"], e["ts"]))
        device, head, head_desc, coals, layout = _setup(top)
        out.append(
            {
                "setup": {"device": device, "head": head, "head_desc": head_desc},
                "coals": coals,
                "layout": layout,
                "sessions": len(entries),
                "rated": len(rated),
                "stars": round(sum(rated) / len(rated), 1) if rated else None,
                "start_min": _mean(_minutes(e["start"]) for e in entries),
                "smoke_min": _mean(_minutes(e["smoke"]) for e in entries),
                "deg": _mean(_degrees(e) for e in entries),
                "ts": top["ts"],
                "guests": guests_say(e.get("guests") for e in entries),  # beside your stars, never part of the order
            }
        )
    out.sort(key=lambda g: (g["rated"] >= TWICE, g["stars"] or 0, g["rated"], g["ts"]), reverse=True)
    rated = sum(g["rated"] for g in out)
    known = [g for g in out if g["rated"] >= TWICE]
    if rated < ENOUGH or not known:
        verdict = "few"
    elif len([g for g in out if g["rated"]]) == 1:
        verdict = "one"
    else:
        others = [g["stars"] for g in out[1:] if g["stars"]]
        verdict = "clear" if known[0]["stars"] - max(others) >= CLEAR else "even"
    return {"verdict": verdict, "rated": rated, "sessions": len(sessions), "setups": out[:5]}


def tasted(sessions: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    """How often every flavour came through, or was too much or too little."""
    out: dict[str, dict[str, int]] = {}
    for entry in sessions:
        for note, how in entry["taste"].items():
            out.setdefault(note, dict.fromkeys(TASTES, 0))[how] += 1
    return out


def other_shares(
    tobaccos: Sequence[Tobacco], shares: Sequence[float], taste: Mapping[str, Mapping[str, int]]
) -> tuple[float, ...] | None:
    """Shares for the next time: a little less of what was too much, a little more of what was missing.

    ``None`` when there is nothing to change, or when the wishes cancel each other out.
    """
    lean = {n: (v["little"] > v["much"]) - (v["much"] > v["little"]) for n, v in taste.items()}
    held: dict[str, float] = {}
    ways: set[bool] = set()
    for t, share in zip(tobaccos, shares, strict=True):
        way = sum(lean.get(n, 0) for n in t.notes)
        if way:
            ways.add(way > 0)
            top = COOLANT_CAP if t.is_coolant else 100.0 - MIN_NEW_SHARE * (len(tobaccos) - 1)
            step = min(STEP, share / 2) if way < 0 or share < 2 * STEP else STEP
            new = share + (step if way > 0 else -step)
            held[t.id] = round(max(min(new, max(top, share)), min(share, 1.0)), 1)
    if not held or (len(held) == len(tobaccos) and len(ways) == 1):  # there is no more of everything
        return None
    if all(held.get(t.id, s) == s for t, s in zip(tobaccos, shares, strict=True)):
        return None
    if len(held) == len(tobaccos):  # all of them move: only what is between them counts
        total = sum(held.values())
        out = [round(held[t.id] / total * 100, 1) for t in tobaccos]
        big = max(range(len(out)), key=lambda i: out[i])
        out[big] = round(out[big] + 100 - sum(out), 1)
    else:
        out = list(hold_shares(tobaccos, shares, held))
    same = all(abs(a - b) < 1 for a, b in zip(out, shares, strict=True))
    return None if same else tuple(out)
