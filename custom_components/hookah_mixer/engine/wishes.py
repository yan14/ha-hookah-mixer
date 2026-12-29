"""What must not be in a mix, and what the guests like.

A wish is a flavour note (``mint``), a whole family (``fam:citrus``) or everything fruity (``fam:fruit``). What is unwanted is left out of
everything the mixer picks by itself; what is liked is a nudge, like the ratings, and the mixer draws again until
every guest and every wish of today finds something in the mix, if that is possible. A tobacco without known
flavours is never left out: nothing is known about it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .model import Tobacco
from .taxonomy import FAMILIES, FRUIT, NOTES, family_of, normalize_note

FAMILY_PREFIX = "fam:"
GROUPS = {"fruit": FRUIT}  # wishes that mean several families
GROUP_WORDS = {"fruit": "fruit", "fruity": "fruit", "frucht": "fruit", "fruchtig": "fruit"}
MINTS = ("spearmint", "peppermint", "menthol")
MAX_WISHES = 40
MAX_COVERS = 300  # sets of kept promises that are compared at most
LIKE_WEIGHT = 1.2  # a tobacco every guest likes is drawn 2.2 times as often
LIKE_POINTS = 0.8  # points a liked tobacco moves up in the suggestions; the shown score is unchanged
WANTED_POINTS = 1.2  # the same for what is wished for today
PUSH = 12.0  # weight of a tobacco that would keep a promise the first draws did not keep


def clean_wishes(raw: Any) -> tuple[str, ...]:
    """The usable wishes of a list, without duplicates; flavours may be written in German or English."""
    out: dict[str, None] = {}
    for item in raw if isinstance(raw, list | tuple | set | frozenset) else ():
        text = str(item).strip()
        if text.startswith(FAMILY_PREFIX):
            if text[len(FAMILY_PREFIX) :] in (*FAMILIES, *GROUPS):
                out[text] = None
        elif text in NOTES:
            out[text] = None
        elif note := normalize_note(text):
            out[note] = None
        elif group := GROUP_WORDS.get(text.casefold()):
            out[FAMILY_PREFIX + group] = None
    return tuple(out)[:MAX_WISHES]


def _means(wish: str, note: str) -> bool:
    """``apple`` also means ``double_apple``, ``mint`` also peppermint; a family means all its notes."""
    if wish.startswith(FAMILY_PREFIX):
        family = wish[len(FAMILY_PREFIX) :]
        return family_of(note) in GROUPS[family] if family in GROUPS else family_of(note) == family
    return note == wish or note.endswith("_" + wish) or (wish == "mint" and note in MINTS)


def matches(tobacco: Tobacco, wishes: Iterable[str]) -> tuple[str, ...]:
    """The notes of a tobacco that a list of wishes means."""
    wanted = tuple(wishes)
    return tuple(n for n in tobacco.notes if any(_means(w, n) for w in wanted))


def allowed(tobaccos: Iterable[Tobacco], avoid: Iterable[str]) -> list[Tobacco]:
    """The tobaccos without an unwanted flavour."""
    unwanted = frozenset(avoid)
    return [t for t in tobaccos if not matches(t, unwanted)] if unwanted else list(tobaccos)


def liked_by(tobacco: Tobacco, likes: Sequence[Iterable[str]]) -> float:
    """Which part of the guests (0 to 1) likes something about a tobacco."""
    return sum(1 for wishes in likes if matches(tobacco, wishes)) / len(likes) if likes else 0.0


def like_boosts(tobaccos: Iterable[Tobacco], likes: Sequence[Iterable[str]]) -> Mapping[str, float]:
    """A weight per tobacco for the draw; only those that somebody likes."""
    return {t.id: 1.0 + LIKE_WEIGHT * part for t in tobaccos if (part := liked_by(t, likes)) > 0}


def fewest_unkept(
    shelf: Iterable[Tobacco], promises: Sequence[Iterable[str]], places: int, fixed: Iterable[Tobacco] = ()
) -> int:
    """How many promises stay open at best when so many tobaccos may join the ``fixed`` ones.

    Only what they taste of counts, not whether they go together: it is a limit no mix can beat.
    """
    every = range(len(promises))
    open_ = {i for i in every if not any(matches(t, promises[i]) for t in fixed)}
    kept = {frozenset(i for i in open_ if matches(t, promises[i])) for t in shelf} - {frozenset()}
    best = {frozenset[int]()}
    for _ in range(max(0, places)):
        best |= {a | b for a in best for b in kept}
        if len(best) > MAX_COVERS:  # many wishes: a simpler limit will do
            return max(0, len(open_) - sum(sorted(map(len, kept), reverse=True)[:places]))
    return len(open_) - max(map(len, best))


def unkept(tobaccos: Iterable[Tobacco], promises: Sequence[Iterable[str]]) -> list[Iterable[str]]:
    """The promises (lists of wishes, one hit is enough) that no tobacco of a mix keeps."""
    items = list(tobaccos)
    return [wishes for wishes in promises if not any(matches(t, wishes) for t in items)]
