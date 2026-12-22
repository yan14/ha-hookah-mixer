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
class LarderContainer:
    """One pack (or container) in an area; every value Larder does not know (or is too old for) is ``None``."""

    device_id: str
    compartment: str = ""
    best_before: str = ""
    opened: bool = False
    opened_on: str = ""  # ISO date
    packs: int = 1
    price: float | None = None  # per pack
    price_source: str = ""
    store: str = ""
    tare_g: float | None = None  # empty weight
    net_g: float | None = None  # content of a full pack
    gross_g: float | None = None  # content plus empty weight
    left_g: float | None = None  # what is left in the opened pack
    fill: int | None = None  # percent
    grams: float | None = None  # what this entry holds now (all its packs)
    pack_g: float | None = None  # content of a full pack, also from the package (7.16)
    ean: str = ""
    filled_at: str = ""  # ISO date
    use_by: bool = False  # ``best_before`` is a use-by date
    image: str = ""


@dataclass(frozen=True)
class LarderArea:
    """The amount of one product in one area."""

    area_id: str
    name: str
    packs: int
    grams: float | None
    compartments: tuple[str, ...] = ()
    containers: tuple[LarderContainer, ...] = ()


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

        A place is a whole area or one compartment of an area (see ``place_key``). For a compartment
        its packs are added up (Larder 7.13). Older versions only name the compartments of an area:
        then the whole area amount is used and flagged as an upper bound.
        Everything is counted when ``selected`` is empty. Grams are ``None`` when no size is known.
        """
        chosen = set(selected or ())
        packs, grams, estimate = 0, None, False
        for area in self.areas:
            if chosen and area.area_id not in chosen:
                if not any(place_key(area.area_id, c) in chosen for c in area.compartments):
                    continue
                if area.containers:
                    for c in area.containers:
                        if place_key(area.area_id, c.compartment) in chosen:
                            packs += c.packs
                            if c.grams is not None:
                                grams = round((grams or 0.0) + c.grams, 1)
                    continue
                estimate = True
            packs += area.packs
            if area.grams is not None:
                grams = round((grams or 0.0) + area.grams, 1)
        return packs, grams, estimate

    def containers(self, selected: Iterable[str] | None = None) -> list[tuple[LarderArea, LarderContainer]]:
        """The packs in the selected places: the opened ones first, then what runs out first."""
        chosen = set(selected or ())
        found = [
            (area, c)
            for area in self.areas
            for c in area.containers
            if not chosen or area.area_id in chosen or place_key(area.area_id, c.compartment) in chosen
        ]
        return sorted(found, key=lambda x: (not x[1].opened, x[1].best_before or "9999", x[0].name.casefold()))

    @property
    def eans(self) -> set[str]:
        """The barcodes on the packs of this line."""
        return {c.ean for area in self.areas for c in area.containers if c.ean}

    def amount(self, selected: Iterable[str] | None = None) -> tuple[int, float | None]:
        """Packs and grams in the selected places (all areas when ``selected`` is empty)."""
        packs, grams, _ = self.amount_ex(selected)
        return packs, grams


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _iso_day(value: Any) -> str:
    text = str(value or "")[:10]
    return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else ""


def _image(value: Any) -> str:
    """Only a web address or a path of this Home Assistant."""
    text = str(value or "")
    return text if len(text) <= 500 and re.match(r"https://|/(?!/)", text) else ""


def _containers(raw: Any) -> tuple[LarderContainer, ...]:
    """The packs of an area (Larder 7.13; weights since 7.15, day of opening and price since 7.15.1)."""
    out = []
    for c in raw if isinstance(raw, (list, tuple)) else ():
        if not isinstance(c, Mapping):
            continue
        packs, fill, price = _number(c.get("packs")), _number(c.get("fill_level")), _number(c.get("price"))
        out.append(
            LarderContainer(
                device_id=str(c.get("device_id") or ""),
                compartment=str(c.get("compartment") or "").strip(),
                best_before=_iso_day(c.get("best_before")),
                opened=bool(c.get("opened")),
                opened_on=_iso_day(c.get("opened_on")),
                packs=int(packs) if packs is not None else 1,
                price=price if price and price > 0 else None,
                price_source=str(c.get("price_source") or ""),
                store=str(c.get("store") or ""),
                tare_g=_number(c.get("tare_grams")),
                net_g=_number(c.get("net_grams")),
                gross_g=_number(c.get("gross_grams")),
                left_g=_number(c.get("left_grams")),
                fill=int(fill) if fill is not None else None,
                grams=_number(c.get("grams")),
                pack_g=_number(c.get("pack_grams")),
                ean=re.sub(r"\D", "", str(c.get("ean") or ""))[:20],
                filled_at=_iso_day(c.get("filled_at")),
                use_by=c.get("use_by") is True,
                image=_image(c.get("image")),
            )
        )
    return tuple(out)


# names in Larder's own list (7.16) -> ours
_FEATURE_NAMES = {
    "mark_opened": "open",
    "take_grams": "grams",
    "take_note": "note",
    "take_strict": "strict",
    "undo": "undo",
    "event_stock_changed": "events",
}


def stock_features(response: Any) -> frozenset[str]:
    """What this Larder can do: its own list (7.16: ``note``, ``strict``, ``undo``, ``events``), else the shape.

    ``open``: ``larder.mark_opened`` takes a product (7.13, packs are listed). ``grams``: ``larder.take``
    takes grams (7.15; recognised by the day of opening, 7.15.1).
    """
    listed = response.get("features") if isinstance(response, Mapping) else None
    found = {_FEATURE_NAMES[f] for f in listed if f in _FEATURE_NAMES} if isinstance(listed, (list, tuple)) else set()
    products = response.get("products") if isinstance(response, Mapping) else None
    for line in products if isinstance(products, (list, tuple)) else ():
        for area in (line.get("areas") or ()) if isinstance(line, Mapping) else ():
            for c in (area.get("containers") or ()) if isinstance(area, Mapping) else ():
                found.add("open")
                if isinstance(c, Mapping) and "opened_on" in c:
                    found.add("grams")
    return frozenset(found)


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
                    containers=_containers(area.get("containers")),
                )
            )
        items.append(LarderItem(str(line["product"]).strip(), str(line.get("brand") or "").strip(), tuple(areas)))
    return items


def _same_brand(item_brand: str, tobacco_brand: str) -> bool:
    a, b = norm(item_brand), norm(tobacco_brand)
    return not a or not b or a == b or a in b or b in a


def match_items(
    items: Iterable[LarderItem], tobaccos: Sequence[Tobacco], eans: Mapping[str, str] | None = None
) -> tuple[dict[str, list[LarderItem]], list[LarderItem]]:
    """Assign Larder lines to our tobaccos by brand and name; returns (matched by id, unmatched).

    Tolerant: case, umlauts and punctuation do not matter, a missing brand is fine, a brand may be
    a longer or shorter form of ours ("Ocean" / "Ocean Hookah") and small typos are accepted.
    ``eans`` (barcode -> tobacco id, learned from earlier matches) finds a product that was renamed.
    """
    by_full = {norm(t.brand + t.name): t for t in tobaccos}
    by_id = {t.id: t for t in tobaccos}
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
        if found is None and eans:
            found = next((by_id[eans[e]] for e in sorted(item.eans) if eans.get(e) in by_id), None)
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


def same_name(item: LarderItem, tobacco: Tobacco) -> bool:
    """True when the names agree without guessing: only then a barcode is worth remembering."""
    return norm(item.product) == norm(tobacco.name) or norm(item.brand + item.product) == norm(
        tobacco.brand + tobacco.name
    )


def unmatched_tobacco(item: LarderItem) -> Tobacco:
    """A placeholder for a Larder product we do not know yet: no notes, so the user can add them."""
    return Tobacco(id=tobacco_id(item.brand, item.product), name=item.product, brand=item.brand)
