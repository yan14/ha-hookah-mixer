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

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def tobacco_id(brand: str, name: str) -> str:
    """Stable id from brand and name, e.g. ``stral-grape-kiwi``."""
    text = f"{brand} {name}".lower().translate(_UMLAUTS)
    return _NON_ALNUM.sub("-", text).strip("-")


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
    )


def load_catalog(path: Path = DATA_FILE) -> list[Tobacco]:
    """Read the built-in dataset (a JSON list of entries)."""
    with path.open(encoding="utf-8") as handle:
        entries = json.load(handle)
    return [entry_to_tobacco(entry) for entry in entries]
