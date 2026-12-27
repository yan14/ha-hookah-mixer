"""What a tobacco that is not on the shelf would make possible: the best mixes with what is there. Pure Python."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from .model import Tobacco
from .opinion import NOTHING_BLOCKED, Blocked
from .pairing import mix_score, pair_score
from .shopping import GOOD_PAIR, SAME_IDEA, TOO_ALIKE, _flavour
from .substitute import similarity

PARTNERS = 24  # the best partners are tried in mixes of three
GOOD_MIX = 7.0
MIXES = 5
PER_PARTNER = 2  # so often a tobacco of the shelf may turn up in the list
BAD = frozenset({"clash", "two_coolants", "duplicate"})


@dataclass(frozen=True, slots=True)
class WhatIf:
    """``partners`` go very well with it, ``new`` of these pairs have no like on the shelf yet, ``alike`` taste so."""

    partners: tuple[str, ...]
    new: int
    alike: tuple[str, ...]
    mixes: tuple[tuple[tuple[Tobacco, ...], float], ...]


def what_if(candidate: Tobacco, shelf: Sequence[Tobacco], *, blocked: Blocked = NOTHING_BLOCKED) -> WhatIf:
    """Look at a tobacco together with the shelf, as if it stood there already."""
    known = [t for t in shelf if t.notes and t.id != candidate.id]
    if not candidate.notes or not known:
        return WhatIf((), 0, (), ())
    plain, own = _flavour(candidate), set(candidate.notes)
    good = [
        t
        for t in known
        if not own & set(t.notes)
        and not blocked.pair(t.id, [candidate.id])
        and pair_score(plain, _flavour(t)).score >= GOOD_PAIR
    ]
    # something like it may be there already: then the pair is new only where that one does not go well
    near_it = [_flavour(t) for t in known if similarity(plain, _flavour(t)) >= SAME_IDEA]
    new = sum(
        1 for t in good if not any(s.id != t.id and pair_score(s, _flavour(t)).score >= GOOD_PAIR for s in near_it)
    )
    alike = sorted((t for t in known if similarity(candidate, t) >= TOO_ALIKE), key=lambda t: t.sort_key)
    near = sorted(known, key=lambda t: (-pair_score(candidate, t).score, t.sort_key))[:PARTNERS]
    found: list[tuple[tuple[Tobacco, ...], float]] = []
    for size in (2, 1):
        for others in combinations(near, size):
            mix = (candidate, *others)
            if blocked.mix(t.id for t in mix):
                continue
            result = mix_score(mix)
            if result.total >= GOOD_MIX and not BAD.intersection(result.warnings):
                found.append((mix, result.total))
    found.sort(key=lambda m: (-m[1], -len(m[0]), [t.sort_key for t in m[0]]))
    used: Counter[str] = Counter()
    picked = []
    for mix, score in found:
        if any(used[t.id] >= PER_PARTNER for t in mix[1:]):
            continue
        used.update(t.id for t in mix[1:])
        picked.append((mix, score))
        if len(picked) == MIXES:
            break
    return WhatIf(tuple(t.id for t in good), new, tuple(t.id for t in alike), tuple(picked))
