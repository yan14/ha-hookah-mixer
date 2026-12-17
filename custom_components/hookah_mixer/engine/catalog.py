"""The built-in flavour dataset and helpers to turn entries into tobaccos."""

from __future__ import annotations

from collections.abc import Iterable
import json
from pathlib import Path
import re
from typing import Any

from .model import Tobacco
from .taxonomy import normalize_note

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "flavors.json"
BASES = ("virginia", "dark", "honey", "other")
STRENGTHS = ("light", "medium", "strong")
_STRENGTH_WORDS = {
    "light": "light", "leicht": "light", "mild": "light", "low": "light", "1": "light",
    "medium": "medium", "mittel": "medium", "normal": "medium", "2": "medium",
    "strong": "strong", "stark": "strong", "schwer": "strong", "high": "strong", "3": "strong",
}  # fmt: skip
_TRUE_WORDS = {"1", "true", "yes", "y", "ja", "j", "x", "on", "wahr"}
_FALSE_WORDS = {"0", "false", "no", "n", "nein", "off", "falsch"}

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def tobacco_id(brand: str, name: str) -> str:
    """Stable id from brand and name, e.g. ``stral-grape-kiwi``."""
    text = f"{brand} {name}".lower().translate(_UMLAUTS)
    return _NON_ALNUM.sub("-", text).strip("-")


def clean_strength(value: Any) -> str:
    """``light``, ``medium`` or ``strong`` from a word in English or German; ``""`` if unknown."""
    if isinstance(value, str) and value in STRENGTHS:
        return value
    return _STRENGTH_WORDS.get(str(value or "").strip().casefold(), "")


def clean_origin(value: Any) -> str:
    """Country of origin as short free text."""
    return " ".join(str(value or "").split())[:40]


def parse_flag(value: Any) -> bool | None:
    """A yes/no value from a file (true, yes, ja, 1, x ...); ``None`` when empty or unclear."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value or "").strip().casefold()
    if text in _TRUE_WORDS:
        return True
    if text in _FALSE_WORDS:
        return False
    return None


def clean_notes(notes: Iterable[str]) -> tuple[str, ...]:
    """Canonical notes in order, without duplicates; unknown names are dropped."""
    result: list[str] = []
    for text in notes:
        note = normalize_note(str(text))
        if note is not None and note not in result:
            result.append(note)
    return tuple(result)


def entry_to_tobacco(entry: dict[str, Any]) -> Tobacco:
    """Build a tobacco from a dataset entry (``brand``, ``name``, ``notes``, ``base``)."""
    brand, name = str(entry["brand"]).strip(), str(entry["name"]).strip()
    return Tobacco(
        id=entry.get("id") or tobacco_id(brand, name),
        name=name,
        brand=brand,
        notes=clean_notes(entry.get("notes", ())),
        base=entry.get("base") if entry.get("base") in BASES else "",
        strength_level=clean_strength(entry.get("strength")),
        origin=clean_origin(entry.get("origin")),
    )


def load_catalog(path: Path = DATA_FILE) -> list[Tobacco]:
    """Read the built-in dataset (a JSON list of entries)."""
    with path.open(encoding="utf-8") as handle:
        entries = json.load(handle)
    return [entry_to_tobacco(entry) for entry in entries]
