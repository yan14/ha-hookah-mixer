"""Data model: a tobacco and the result of a mix."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .taxonomy import COOLANT, OTHER, family_of, notes_from_name, versatility_of

ALLROUNDER_THRESHOLD = 0.75


@lru_cache(maxsize=8192)
def _families(notes: tuple[str, ...]) -> frozenset[str]:
    return frozenset(family_of(n) for n in notes) or frozenset({OTHER})


@dataclass(frozen=True, slots=True)
class Tobacco:
    """One tobacco from the stock.

    ``notes`` are canonical notes (see ``taxonomy``). ``stock_g`` is ``None`` when the
    amount is unknown. ``allrounder`` overrides the automatic guess when set.
    """

    id: str
    name: str
    brand: str = ""
    notes: tuple[str, ...] = ()
    strength: int | None = None
    stock_g: float | None = None
    allrounder: bool | None = None
    base: str = ""  # leaf base: virginia, dark, honey or other ("" = unknown)
    strength_level: str = ""  # light, medium or strong ("" = unknown); information only, no effect on the score
    origin: str = ""  # country of origin, free text ("" = unknown); information only

    @classmethod
    def from_name(cls, id: str, name: str, brand: str = "", **kwargs) -> Tobacco:
        """Build a tobacco and read its notes from the product name."""
        return cls(id=id, name=name, brand=brand, notes=notes_from_name(name), **kwargs)

    @property
    def families(self) -> frozenset[str]:
        """Families of all notes (``other`` if the notes are unknown)."""
        return _families(self.notes)

    @property
    def is_coolant(self) -> bool:
        """True for pure cooling flavours such as mint or ice."""
        return bool(self.notes) and self.families == {COOLANT}

    @property
    def versatility(self) -> float:
        """The highest versatility among the notes (0.5 if unknown)."""
        return max((versatility_of(n) for n in self.notes), default=0.5)

    @property
    def is_allrounder(self) -> bool:
        """Typical all-rounder: set by hand or guessed from the notes."""
        if self.allrounder is not None:
            return self.allrounder
        return not self.is_coolant and self.versatility >= ALLROUNDER_THRESHOLD

    @property
    def available(self) -> bool:
        """Usable for a mix: amount unknown or more than zero."""
        return self.stock_g is None or self.stock_g > 0

    @property
    def sort_key(self) -> tuple[str, str, str]:
        """Stable ordering for ties."""
        return (self.brand.lower(), self.name.lower(), self.id)


@dataclass(frozen=True, slots=True)
class Reason:
    """Why two flavours go together (or not). The dashboard turns ``code`` into text."""

    code: str
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PairResult:
    """Score of one pair of tobaccos (0..10)."""

    a_id: str
    b_id: str
    score: float
    reasons: tuple[Reason, ...]


@dataclass(frozen=True, slots=True)
class MixScore:
    """Score of a whole combination (0..10) with its pairs and warnings."""

    total: float
    pairs: tuple[PairResult, ...]
    warnings: tuple[str, ...]
    repeats: tuple[str, ...] = ()  # notes that more than one tobacco brings along
    parts: tuple[tuple[str, float], ...] = ()  # how the total comes about: what added or took how many points


@dataclass(frozen=True, slots=True)
class Mix:
    """A finished mix: tobaccos, score, default shares in percent and warnings."""

    tobaccos: tuple[Tobacco, ...]
    score: float
    shares: tuple[float, ...]
    warnings: tuple[str, ...] = ()
    repeats: tuple[str, ...] = ()
