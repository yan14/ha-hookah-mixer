"""Where the diary contradicts how loud Mixmaker thinks a flavour is, and what a confirmed correction does.

A session only counts where it says something about the estimate: "too much" when the mix had about the suggested share
or less, "too little" when it had about that share or more. Who took a double portion of mint does not prove that mint
is louder than thought.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from math import exp
from typing import Any

from .habits import MAX_TUNED, Habit, apply_habits
from .model import Tobacco
from .structure import NOTE_POTENCY, POTENCY, role_shares
from .taxonomy import NOTES, family_of

MIN_SESSIONS = 4  # that say something about the estimate
MIN_MIXES = 2  # never from a single mix
AGREE = 0.75  # so many of them have to say the same
NEAR = 1.1  # up to a tenth beside the suggested share is still "the suggested share"
WIDE = 1.5  # "came through" counts for the estimate as long as the share is not far from it
STEP = 0.2  # one step: about a fifth less or more of the flavour
MAX_STEPS = 2  # in either direction

Session = tuple[str, Sequence[Tobacco], Sequence[float], Mapping[str, str], str]  # mix, tobaccos, shares, taste, when


@dataclass(slots=True)
class Evidence:
    """What the sessions say about one flavour."""

    much: int = 0
    little: int = 0
    fine: int = 0
    mixes: set[str] = field(default_factory=set)
    speak: set[str] = field(default_factory=set)  # the mixes that speak for a change

    @property
    def count(self) -> int:
        """Sessions that say something."""
        return self.much + self.little + self.fine

    @property
    def way(self) -> int:
        """1: louder than estimated, -1: quieter, 0: nothing clear."""
        if self.count < MIN_SESSIONS or len(self.mixes) < MIN_MIXES:
            return 0
        if self.much >= AGREE * self.count:
            return 1
        return -1 if self.little >= AGREE * self.count else 0


def corrections(levels: Mapping[str, int]) -> dict[str, Habit]:
    """Confirmed steps as changes of the shares: what is louder gets less."""
    return {n: Habit(n, round(-STEP * level, 3), 0, tuned=True) for n, level in levels.items() if level}


def loudness(tobacco: Tobacco, levels: Mapping[str, int]) -> float:
    """How much louder than estimated a tobacco is, for the balance of a mix."""
    return exp(max(-MAX_TUNED, min(MAX_TUNED, STEP * sum(levels.get(n, 0) for n in tobacco.notes))))


def suggested(tobaccos: Sequence[Tobacco], levels: Mapping[str, int]) -> tuple[float, ...]:
    """The shares Mixmaker takes with these corrections, without what the sliders taught."""
    return apply_habits(tobaccos, role_shares(tobaccos), corrections(levels))[0]


def _all_the_same(tobaccos: Sequence[Tobacco], taste: Mapping[str, str]) -> bool:
    """Everything was too much or too little: that is the bowl or the heat, not one flavour."""
    ways = [{taste[n] for n in t.notes if n in taste} for t in tobaccos]
    return ways[0] in ({"much"}, {"little"}) and all(w == ways[0] for w in ways)


def evidence(sessions: Iterable[Session], levels: Mapping[str, int], since: Mapping[str, str]) -> dict[str, Evidence]:
    """Per flavour what the sessions say since it was last decided about it (``since``)."""
    out: dict[str, Evidence] = {}
    for key, tobaccos, shares, taste, when in sessions:
        total = sum(shares)
        if len(tobaccos) < 2 or len(shares) != len(tobaccos) or total <= 0 or _all_the_same(tobaccos, taste):
            continue
        usual = suggested(tobaccos, levels)
        for note, how in taste.items():
            had = sum(100.0 * s / total for t, s in zip(tobaccos, shares, strict=True) if note in t.notes)
            would = sum(s for t, s in zip(tobaccos, usual, strict=True) if note in t.notes)
            if note not in NOTES or had <= 0 or would <= 0 or when <= since.get(note, ""):
                continue
            ratio = had / would
            if how == "yes" and not 1 / WIDE <= ratio <= WIDE:
                continue
            if (how == "much" and ratio > NEAR) or (how == "little" and ratio < 1 / NEAR):
                continue
            found = out.setdefault(note, Evidence())
            found.much += how == "much"
            found.little += how == "little"
            found.fine += how == "yes"
            found.mixes.add(key)
            if how != "yes":
                found.speak.add(key)
    return out


def proposals(found: Mapping[str, Evidence], levels: Mapping[str, int]) -> dict[str, int]:
    """The new step per flavour the diary speaks for; none beyond the limit."""
    out = {}
    for note, e in found.items():
        new = max(-MAX_STEPS, min(MAX_STEPS, levels.get(note, 0) + e.way))
        if new != levels.get(note, 0):
            out[note] = new
    return out


def report(sessions: Iterable[Session], levels: Mapping[str, int]) -> str:
    """For the tuning of the tables: flavours, estimates and counts. No mixes, tobaccos, names, notes or dates."""
    found = evidence(sessions, {}, {})
    lines = []
    for note in sorted(found):
        e, estimate = found[note], NOTE_POTENCY.get(note, POTENCY.get(family_of(note), 1.0))
        step = f", corrected by {levels[note]:+d}" if levels.get(note) else ""
        lines.append(
            f"- {note} ({family_of(note)}): loudness {estimate:g}{step}; "
            f"too much {e.much}, too little {e.little}, came through {e.fine}; mixes: {len(e.mixes)}"
        )
    return "\n".join(["Mixmaker, loudness of flavours (#7)", *lines]) if lines else ""


def proposal_json(note: str, level: int, found: Evidence) -> dict[str, Any]:
    """For the dashboard: what is suggested and what it is based on."""
    agree = found.much if found.way > 0 else found.little
    return {"note": note, "level": level, "less": found.way > 0, "agree": agree, "sessions": found.count} | {
        "mixes": len(found.mixes)
    }
