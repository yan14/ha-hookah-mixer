"""A blind tasting: the flavours of a mix among others, for guests to guess."""

from __future__ import annotations

from collections.abc import Sequence
import random

from .model import Tobacco
from .taxonomy import NOTES

MAX_RIGHT = 6  # the strongest flavours of a mix; more nobody can taste
MAX_OPTIONS = 12
COMMON = 0.5  # versatility from which a flavour is known well enough to be a fair wrong answer

# too vague to be right or wrong next to a real flavour
VAGUE = frozenset(
    {"fruit_mix", "forest_berry", "herbs", "nut", "spice", "candy", "cocktail", "alcohol", "tobacco", "cooling"}
)
# nobody should be wrong for tasting one of these as another one
ALIKE: tuple[frozenset[str], ...] = (
    *(
        frozenset(n for n, (family, _) in NOTES.items() if family == f)
        for f in ("fresh_cool", "cream", "bakery", "coffee", "grape", "melon", "nut_choc")
    ),
    frozenset({"apple", "green_apple", "double_apple", "anise", "fennel", "liquorice"}),
    frozenset({"orange", "blood_orange", "mandarin", "orange_blossom"}),
    frozenset({"lemon", "lime", "lemonade", "lemongrass", "yuzu", "bergamot"}),
    frozenset({"peach", "nectarine", "apricot", "ice_tea"}),
    frozenset({"tea", "green_tea", "ice_tea", "bergamot", "chai"}),
    frozenset({"raspberry", "blackberry", "mulberry"}),
    frozenset({"blueberry", "currant", "cowberry", "cranberry", "acai"}),
    frozenset({"lychee", "rambutan", "mangosteen", "rose"}),
    frozenset({"cinnamon", "cinnamon_roll", "chai"}),
    frozenset({"prosecco", "champagne", "wine", "grape", "white_grape"}),
    frozenset({"gummy_bear", "lollipop", "bubblegum", "cotton_candy", "marshmallow"}),
    frozenset({"kiwi", "gooseberry", "cactus", "dragon_fruit"}),
    frozenset({"cherry", "almond"}),
)


def _alike(a: str, b: str) -> bool:
    return a == b or any(a in group and b in group for group in ALIKE)


def unknown(tobaccos: Sequence[Tobacco]) -> list[str]:
    """The ids of tobaccos whose flavour nobody can name: with them the solution would be a guess itself."""
    return [t.id for t in tobaccos if not any(n in NOTES and n not in VAGUE for n in t.notes)]


def flavours(tobaccos: Sequence[Tobacco], shares: Sequence[float]) -> list[str]:
    """The flavours of a mix, the strongest first."""
    weight: dict[str, float] = {}
    for tobacco, share in zip(tobaccos, shares, strict=True):
        for at, note in enumerate(tobacco.notes):
            if note in NOTES and note not in VAGUE:
                weight[note] = weight.get(note, 0) + share / (1 + at / 2)
    return sorted(weight, key=lambda n: -weight[n])


def others(notes: Sequence[str], count: int, rng: random.Random) -> list[str]:
    """Wrong answers that are fair: known flavours, none like one in the mix, about half from related families."""
    families = {NOTES[n][0] for n in notes}
    pool = [n for n, (_, known) in NOTES.items() if known >= COMMON and n not in VAGUE]
    rng.shuffle(pool)
    near = [n for n in pool if NOTES[n][0] in families]
    out: list[str] = []
    for source, most in ((near, (count + 1) // 2), (pool, count)):
        for note in source:
            if len(out) >= most:
                break
            if not any(_alike(note, x) for x in (*notes, *out)):
                out.append(note)
    return out


def tasting(tobaccos: Sequence[Tobacco], shares: Sequence[float], rng: random.Random) -> dict[str, list[str]] | None:
    """``right`` and all ``options`` to tap; ``None`` when there are too few flavours to guess."""
    every = flavours(tobaccos, shares)
    right = every[:MAX_RIGHT]
    if len(right) < 2 or unknown(tobaccos):
        return None
    # a weaker flavour that is in the mix as well must not count as wrong: it is not among the others
    wrong = others(every, MAX_OPTIONS - len(right), rng)
    return {"right": right, "options": sorted([*right, *wrong])}
