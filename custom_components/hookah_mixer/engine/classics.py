"""Flavour pairs that nearly everybody knows, as recipe templates.

Only flavours, no brands and no amounts; written for this project from what is common knowledge. Each of them is a
template whose slots ask for one flavour, so they are filled from the shelf like every other template.
"""

from __future__ import annotations

from .structure import BASE, FRESH, PARTNER
from .taxonomy import COOLANT, family_of
from .templates import Slot, Template

CLASSIC = "classic-"
_FLAVOURS: tuple[tuple[str, ...], ...] = (
    ("grape", "mint"),
    ("double_apple", "mint"),
    ("watermelon", "mint"),
    ("lemon", "mint"),
    ("peach", "mint"),
    ("blueberry", "mint"),
    ("mango", "passion_fruit"),
    ("pineapple", "coconut"),
    ("strawberry", "vanilla"),
    ("watermelon", "strawberry"),
    ("strawberry", "kiwi"),
    ("raspberry", "lemon"),
    ("peach", "ice_tea"),
    ("cola", "lemon"),
    ("cherry", "cola"),
    ("apple", "cinnamon"),
    ("orange", "vanilla"),
    ("banana", "chocolate"),
    ("chocolate", "mint"),
    ("coffee", "caramel"),
    ("pineapple", "coconut", "mint"),
    ("mango", "lime", "mint"),
)


def _template(notes: tuple[str, ...]) -> Template:
    slots = tuple(
        Slot(
            FRESH if family_of(note) == COOLANT else BASE if i == 0 else PARTNER,
            frozenset({family_of(note)}),
            notes=frozenset({note}),
        )
        for i, note in enumerate(notes)
    )
    return Template(CLASSIC + "-".join(notes), "sweet", slots)


CLASSICS: tuple[Template, ...] = tuple(_template(notes) for notes in _FLAVOURS)
CLASSIC_NOTES: dict[str, tuple[str, ...]] = {t.id: n for t, n in zip(CLASSICS, _FLAVOURS, strict=True)}
