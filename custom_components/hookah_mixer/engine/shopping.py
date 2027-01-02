"""Which tobacco would add the most? From your good mixes and from what the shelf still lacks.

Pure Python. Two answers:

* ``missing_in_mixes``: tobaccos that alone keep a mix you like from being mixed again.
* ``most_useful``: tobaccos you do not have that go very well with many on the shelf and bring
  something new, instead of the fourth grape mint.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from .model import Tobacco
from .pairing import pair_score
from .substitute import similarity
from .taste import Ratings, taste_profile
from .taxonomy import COOLANT, family_of

GOOD_PAIR = 8.0
GOOD_RATING = 4
MIN_SHELF = 3
TOO_ALIKE = 0.85  # as similar as this to something on the shelf: nothing new
SAME_IDEA = 0.5  # do not suggest the same idea twice
NOVELTY_WEIGHT = 0.6
TASTE_WEIGHT = 0.25
BUSY_FACTOR = 0.93  # per flavour beyond two: with six flavours one of them always fits somewhere


@dataclass(frozen=True, slots=True)
class Useful:
    """A tobacco worth buying: with how many of the shelf it makes a very good pair, and what is new."""

    tobacco: Tobacco
    partners: tuple[str, ...]  # ids, the best first
    new_notes: tuple[str, ...]
    value: float


def missing_in_mixes(
    mixes: Iterable[Mapping[str, Any]],
    tobaccos: Mapping[str, Tobacco],
    *,
    limit: int = 5,
    never: Collection[str] = (),
) -> list[tuple[str, list[Mapping[str, Any]]]]:
    """Tobaccos that are the only missing part of well rated or favourite mixes, the most useful first.

    ``never``: what somebody else brought for a mix is not to be bought.
    """
    found: dict[str, list[Mapping[str, Any]]] = {}
    for mix in mixes:
        if not (mix.get("favorite") or int(mix.get("rating") or 0) >= GOOD_RATING):
            continue
        if any(i not in tobaccos for i in mix["ids"]):
            continue
        missing = [i for i in mix["ids"] if not tobaccos[i].available]
        if len(missing) == 1 and missing[0] not in never:
            found.setdefault(missing[0], []).append(mix)

    def worth(item: tuple[str, list[Mapping[str, Any]]]) -> tuple[int, int]:
        return -len(item[1]), -sum(5 if m.get("favorite") else int(m.get("rating") or 0) for m in item[1])

    return sorted(found.items(), key=lambda x: (*worth(x), tobaccos[x[0]].sort_key))[:limit]


def _flavour(tobacco: Tobacco) -> Tobacco:
    """Without the cooling finish: ice goes with everything and would hide how well the flavour fits."""
    notes = tuple(n for n in tobacco.notes if family_of(n) != COOLANT)
    return replace(tobacco, notes=notes) if notes else tobacco


def most_useful(
    shelf: Sequence[Tobacco], candidates: Iterable[Tobacco], *, ratings: Ratings = (), limit: int = 6
) -> list[Useful]:
    """Tobaccos not on the shelf, ranked by good pairs, novelty and your taste."""
    shelf = [t for t in shelf if t.notes]
    if len(shelf) < MIN_SHELF:
        return []
    notes_of = {t.id: t.notes for t in shelf}
    liked, disliked = taste_profile(ratings, notes_of, top=20)
    taste = {n.note: n.score for n in (*liked, *disliked)}
    known = {n for t in shelf for n in t.notes}
    cache: dict[tuple[frozenset[str], str], tuple[list[tuple[float, str]], float]] = {}
    flavours = [_flavour(t) for t in shelf]
    ranked: list[Useful] = []
    for candidate in candidates:
        if not candidate.notes:
            continue
        # many brands have the same flavour: work it out once per set of notes and leaf
        key = (frozenset(candidate.notes), candidate.base)
        if key not in cache:
            plain = _flavour(candidate)
            pairs = [
                (score, t.id)
                for t in flavours
                if (score := pair_score(plain, t).score) >= GOOD_PAIR and not set(t.notes) & set(candidate.notes)
            ]
            cache[key] = (sorted(pairs, reverse=True), max(similarity(candidate, t) for t in shelf))
        pairs, alike = cache[key]
        if not pairs or alike >= TOO_ALIKE:
            continue
        nudge = sum(taste.get(n, 0.0) for n in candidate.notes) / len(candidate.notes)
        value = len(pairs) / len(shelf) * (1 - NOVELTY_WEIGHT * alike) * (1 + TASTE_WEIGHT * nudge)
        value *= BUSY_FACTOR ** max(0, len(candidate.notes) - 2)
        # a cooling flavour goes with everything: one is useful, but it is not the interesting answer
        if all(family_of(n) == COOLANT for n in candidate.notes):
            value *= 0.5
        new = tuple(n for n in candidate.notes if n not in known)
        ranked.append(Useful(candidate, tuple(i for _, i in pairs), new, round(value * (1.1 if new else 1.0), 4)))
    ranked.sort(key=lambda u: (-u.value, not u.tobacco.is_allrounder, u.tobacco.sort_key))
    picked: list[Useful] = []
    for useful in ranked:
        if all(similarity(useful.tobacco, p.tobacco) < SAME_IDEA for p in picked):
            picked.append(useful)
            if len(picked) == limit:
                break
    return picked
