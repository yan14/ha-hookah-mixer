"""Read the answer of Larder's ``larder.get_stock`` and match its products to our tobaccos.

Pure Python. The answer lists one line per product and brand with the total and the amount per
area (``area_id``, ``name``, ``packs``, ``grams``). ``grams`` is ``None`` when Larder knows no
size. Only the public answer format is used, nothing of Larder's inside.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
from typing import Any

from .catalog import tobacco_id
from .model import Tobacco

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
FUZZY_CUTOFF = 0.93


def norm(text: Any) -> str:
    """Lower case, umlauts spelled out, only letters and digits."""
    return re.sub(r"[^a-z0-9]+", "", str(text or "").casefold().translate(_UMLAUTS))


@dataclass(frozen=True)
class LarderArea:
    """The amount of one product in one area."""

    area_id: str
    name: str
    packs: int
    grams: float | None
    compartments: tuple[str, ...] = ()


PLACE_SEP = "|"


def place_key(area_id: str, compartment: str = "") -> str:
    """The id of a place: a whole area (``area_id``) or one compartment (``area_id|compartment``)."""
    return f"{area_id}{PLACE_SEP}{compartment}" if compartment else area_id


@dataclass(frozen=True)
class LarderItem:
    """One product (and brand) of the Larder stock."""

    product: str
    brand: str
    areas: tuple[LarderArea, ...]

    def amount_ex(self, selected: Iterable[str] | None = None) -> tuple[int, float | None, bool]:
        """Packs, grams and whether the amount is only an upper bound, in the selected places.

        A place is a whole area or one compartment of an area (see ``place_key``). Larder tells us
        the amount per area and only the names of the compartments, so when a product is counted
        because of a compartment the whole area amount is used and flagged as an upper bound.
        Everything is counted when ``selected`` is empty. Grams are ``None`` when no size is known.
        """
        chosen = set(selected or ())
        packs, grams, estimate = 0, None, False
        for area in self.areas:
            if chosen and area.area_id not in chosen:
                if not any(place_key(area.area_id, c) in chosen for c in area.compartments):
                    continue
                estimate = True
            packs += area.packs
            if area.grams is not None:
                grams = round((grams or 0.0) + area.grams, 1)
        return packs, grams, estimate

    def amount(self, selected: Iterable[str] | None = None) -> tuple[int, float | None]:
        """Packs and grams in the selected places (all areas when ``selected`` is empty)."""
        packs, grams, _ = self.amount_ex(selected)
        return packs, grams


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def parse_stock(response: Any) -> list[LarderItem]:
    """The products of a ``get_stock`` answer; lines that do not look right are skipped."""
    items: list[LarderItem] = []
    products = response.get("products") if isinstance(response, Mapping) else None
    for line in products if isinstance(products, Sequence) and not isinstance(products, str) else ():
        if not isinstance(line, Mapping) or not str(line.get("product") or "").strip():
            continue
        areas = []
        for area in line.get("areas") or ():
            if not isinstance(area, Mapping) or not area.get("area_id"):
                continue
            packs = area.get("packs")
            areas.append(
                LarderArea(
                    area_id=str(area["area_id"]),
                    name=str(area.get("name") or area["area_id"]),
                    packs=int(packs) if isinstance(packs, (int, float)) else 0,
                    grams=_number(area.get("grams")),
                    compartments=tuple(
                        dict.fromkeys(
                            str(c).strip()
                            for c in (
                                area["compartments"] if isinstance(area.get("compartments"), (list, tuple)) else ()
                            )
                            if str(c or "").strip()
                        )
                    ),
                )
            )
        items.append(LarderItem(str(line["product"]).strip(), str(line.get("brand") or "").strip(), tuple(areas)))
    return items


def _same_brand(item_brand: str, tobacco_brand: str) -> bool:
    a, b = norm(item_brand), norm(tobacco_brand)
    return not a or not b or a == b or a in b or b in a


def match_items(
    items: Iterable[LarderItem], tobaccos: Sequence[Tobacco]
) -> tuple[dict[str, list[LarderItem]], list[LarderItem]]:
    """Assign Larder lines to our tobaccos by brand and name; returns (matched by id, unmatched).

    Tolerant: case, umlauts and punctuation do not matter, a missing brand is fine, a brand may be
    a longer or shorter form of ours ("Ocean" / "Ocean Hookah") and small typos are accepted.
    """
    by_full = {norm(t.brand + t.name): t for t in tobaccos}
    by_name: dict[str, list[Tobacco]] = {}
    for t in tobaccos:
        by_name.setdefault(norm(t.name), []).append(t)
    matched: dict[str, list[LarderItem]] = {}
    unmatched: list[LarderItem] = []
    for item in items:
        full = norm(item.brand + item.product)
        found = by_full.get(full)
        if found is None:
            found = next((t for t in by_name.get(norm(item.product), []) if _same_brand(item.brand, t.brand)), None)
        if found is None and full:
            close = [
                (SequenceMatcher(None, full, key).ratio(), key) for key in by_full if abs(len(key) - len(full)) <= 3
            ]
            best = max(close, default=(0.0, ""))
            if best[0] >= FUZZY_CUTOFF:
                found = by_full[best[1]]
        if found is None:
            unmatched.append(item)
        else:
            matched.setdefault(found.id, []).append(item)
    return matched, unmatched


def unmatched_tobacco(item: LarderItem) -> Tobacco:
    """A placeholder for a Larder product we do not know yet: no notes, so the user can add them."""
    return Tobacco(id=tobacco_id(item.brand, item.product), name=item.product, brand=item.brand)
