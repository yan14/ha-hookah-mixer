"""Read the answer of Larder's ``larder.get_stock`` and match its products to our tobaccos.

Pure Python. The answer lists one line per product and brand with the total and the amount per
area (``area_id``, ``name``, ``packs``, ``grams``). ``grams`` is ``None`` when Larder knows no
size. Only the public answer format is used, nothing of Larder's inside.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from functools import lru_cache
from math import isfinite
import re
from typing import Any

from .barcodes import norm_ean
from .catalog import tobacco_id
from .model import Tobacco

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
FUZZY_CUTOFF = 0.93


def norm(text: Any) -> str:
    """Lower case, umlauts spelled out, only letters and digits."""
    return _norm(str(text or ""))


@lru_cache(maxsize=16384)
def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold().translate(_UMLAUTS))


# contents tobacco is sold in; a weighed pack that is close to none of them has already been used
PACK_SIZES = (20, 25, 30, 40, 50, 65, 100, 125, 150, 200, 250, 500, 1000)
SIZE_TOLERANCE = 0.02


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
    net_source: str = ""  # where the content comes from: amount, entered, calculated, own, package
    full_source: str = ""  # the same for the full pack of tobacco counted in grams (7.23.1), also: start

    @property
    def is_tin(self) -> bool:
        """Filled by hand or from a pack: only the amount in it is known, no full pack."""
        return self.net_source == "amount" and self.pack_g is None

    @property
    def size_g(self) -> float | None:
        """The content of a full pack, or None when it is only known what is in it now.

        Larder says it in ``pack_grams`` (7.23.1), but a pack that was already used by then has its rest as the first
        amount, and a closed pack that was weighed may be a used one nobody marked as opened. Such a value only counts
        if tobacco is sold like that.
        """
        if self.net_source == "amount":
            size = self.pack_g
            sure = self.full_source not in ("", "start") or (not self.full_source and size != self.net_g)
        else:
            size = self.pack_g or self.net_g
            sure = self.opened or self.net_source not in ("entered", "calculated")
        if not size:
            return None
        usual = size >= 200 or any(abs(size - x) <= x * SIZE_TOLERANCE for x in PACK_SIZES)
        return size if sure or usual else None


@dataclass(frozen=True)
class LarderArea:
    """The amount of one product in one area."""

    area_id: str
    name: str
    packs: int
    grams: float | None
    compartments: tuple[str, ...] = ()
    containers: tuple[LarderContainer, ...] = ()


@dataclass(frozen=True)
class LarderPrice:
    """A price per pack: in a shop, or on a day."""

    price: float
    day: str = ""  # ISO date
    store: str = ""


@dataclass(frozen=True)
class LarderInfo:
    """What Larder knows about the product as a whole (7.16), over all its places."""

    min_packs: int = 0  # minimum stock in packs, 0 = none
    min_amount: float | None = None  # minimum stock in grams
    low: bool = False  # below one of them
    lasts_days: int | None = None  # worked out by Larder from whole packs
    pack_g: float | None = None
    store_prices: tuple[LarderPrice, ...] = ()  # the last price per shop, cheapest first
    price_history: tuple[LarderPrice, ...] = ()  # oldest first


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
    info: LarderInfo = LarderInfo()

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


def number(value: Any) -> float | None:
    """A finite number, or ``None`` for anything else."""
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) else None


def _prices(raw: Any) -> tuple[LarderPrice, ...]:
    out = []
    for p in raw if isinstance(raw, (list, tuple)) else ():
        price = number(p.get("price")) if isinstance(p, Mapping) else None
        if price and price > 0:
            out.append(LarderPrice(price, _iso_day(p.get("day")), str(p.get("store") or "").strip()[:80]))
    return tuple(out)


def _info(line: Mapping[str, Any]) -> LarderInfo:
    """Minimum stock, use and prices of a product; older versions simply do not send them."""
    usage = line.get("usage")
    least = number(line.get("min"))
    lasts = number(usage.get("lasts_days")) if isinstance(usage, Mapping) else None
    amount = number(line.get("min_amount"))
    return LarderInfo(
        min_packs=int(least) if least and least > 0 else 0,
        min_amount=amount if amount and amount > 0 else None,
        low=line.get("low") is True,
        lasts_days=int(lasts) if lasts is not None and lasts >= 0 else None,
        pack_g=number(line.get("pack_grams")),
        store_prices=tuple(sorted((p for p in _prices(line.get("store_prices")) if p.store), key=lambda p: p.price)),
        price_history=tuple(sorted(_prices(line.get("price_history")), key=lambda p: p.day)),
    )


def _iso_day(value: Any) -> str:
    text = str(value or "")[:10]
    return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else ""


def _image(value: Any) -> str:
    """Only a web address or a path of this Home Assistant."""
    text = str(value or "")
    return text if len(text) <= 500 and re.match(r"https://|/(?!/)", text) else ""


def _net_source(raw: Any) -> str:
    return str(raw.get("net") or "") if isinstance(raw, Mapping) else ""


def _containers(raw: Any) -> tuple[LarderContainer, ...]:
    """The packs of an area (Larder 7.13; weights since 7.15, day of opening and price since 7.15.1)."""
    out = []
    for c in raw if isinstance(raw, (list, tuple)) else ():
        if not isinstance(c, Mapping):
            continue
        packs, fill, price = number(c.get("packs")), number(c.get("fill_level")), number(c.get("price"))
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
                tare_g=number(c.get("tare_grams")),
                net_g=number(c.get("net_grams")),
                gross_g=number(c.get("gross_grams")),
                left_g=number(c.get("left_grams")),
                fill=int(fill) if fill is not None else None,
                grams=number(c.get("grams")),
                pack_g=number(c.get("pack_grams")),
                ean=norm_ean(c.get("ean")),
                filled_at=_iso_day(c.get("filled_at")),
                use_by=c.get("use_by") is True,
                image=_image(c.get("image")),
                net_source=_net_source(c.get("weights_source")),
                full_source=_net_source(c.get("full_source")),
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
    "get_history": "history",
    "event_stock_changed": "events",
    "add_to_shopping_list": "shopping",
    "get_barcodes": "barcodes",
    "transfer": "transfer",
    "empty_containers": "empty",
}


def stock_features(response: Any) -> frozenset[str]:
    """What this Larder can do: its own list (7.16: ``note``, ``strict``, ``undo``, ``events``, ``history``), else the shape.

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
            packs = number(area.get("packs"))
            areas.append(
                LarderArea(
                    area_id=str(area["area_id"]),
                    name=str(area.get("name") or area["area_id"]),
                    packs=int(packs) if packs is not None else 0,
                    grams=number(area.get("grams")),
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
        items.append(
            LarderItem(str(line["product"]).strip(), str(line.get("brand") or "").strip(), tuple(areas), _info(line))
        )
    return _with_brand(items)


def _with_brand(items: list[LarderItem]) -> list[LarderItem]:
    """A tin that was filled from a pack is a line of its own without a brand: it is the tobacco of the pack."""
    brands: dict[str, set[str]] = {}
    for item in items:
        if item.brand:
            brands.setdefault(norm(item.product), set()).add(item.brand)
    out = []
    for item in items:
        known = brands.get(norm(item.product), set()) if not item.brand else set()
        out.append(replace(item, brand=next(iter(known))) if len(known) == 1 else item)
    return out


def _same_brand(item_brand: str, tobacco_brand: str) -> bool:
    a, b = norm(item_brand), norm(tobacco_brand)
    return not a or not b or a == b or a in b or b in a


def _closest(full: str, keys: Iterable[str]) -> str:
    """The key that is nearly the same, or ``""``; the cheap upper bounds sort out almost all of them."""
    best = (FUZZY_CUTOFF, "")
    matcher = SequenceMatcher(None, "", full)
    for key in keys:
        if abs(len(key) - len(full)) > 3:
            continue
        matcher.set_seq1(key)
        if matcher.real_quick_ratio() >= best[0] and matcher.quick_ratio() >= best[0]:
            best = max(best, (matcher.ratio(), key))
    return best[1]


def _by_name(item: LarderItem, by_name: Mapping[str, list[Tobacco]]) -> Tobacco | None:
    """The tobacco with this name; the brand may also stand in front of the product name ("Ocean Iced Fuzz")."""
    name = norm(item.product)
    if found := next((t for t in by_name.get(name, []) if _same_brand(item.brand, t.brand)), None):
        return found
    for cut in range(3, len(name) - 2):
        for t in by_name.get(name[cut:], []):
            if norm(t.brand).startswith(name[:cut]) and _same_brand(item.brand, t.brand):
                return t
    return None


def name_key(product: str, brand: str) -> str:
    """How a product of Larder is remembered."""
    return f"{norm(brand)}|{norm(product)}"


_SOUNDS = (("ph", "f"), ("ck", "k"), ("sch", "sh"), ("qu", "kw"), ("q", "k"), ("c", "k"), ("x", "ks"), ("z", "s"))


@lru_cache(maxsize=16384)
def _sound(text: str) -> tuple[str, str]:
    """The consonants of a name and its vowels, spelled the way they sound."""
    for a, b in _SOUNDS:
        text = text.replace(a, b)
    text = re.sub(r"(.)\1+", r"\1", text.replace("y", "i"))
    return re.sub(r"[aeiou]", "", text), re.sub(r"[^aeiou]", "", text)


def _within(short: str, long: str) -> bool:
    """The letters of one are in the other, in the same order."""
    rest = iter(long)
    return all(c in rest for c in short)


def _by_sound(item: LarderItem, tobaccos: Iterable[Tobacco]) -> Tobacco | None:
    """The one tobacco of the brand that sounds the same: "PLM Kola" is "Plum Cola". ``None`` when two do."""
    brand, (bones, vowels) = norm(item.brand), _sound(norm(item.product))
    if not brand or len(bones) < 4:
        return None
    found = []
    for t in tobaccos:
        if norm(t.brand) != brand:
            continue
        other, sung = _sound(norm(t.name))
        if other == bones and (_within(vowels, sung) or _within(sung, vowels)):
            found.append(t)
    return found[0] if len(found) == 1 else None


def match_items(
    items: Iterable[LarderItem],
    tobaccos: Sequence[Tobacco],
    eans: Mapping[str, str] | None = None,
    names: Mapping[str, str] | None = None,
    *,
    past: bool = False,
) -> tuple[dict[str, list[LarderItem]], list[LarderItem]]:
    """Assign Larder lines to our tobaccos by brand and name; returns (matched by id, unmatched).

    Tolerant: case, umlauts and punctuation do not matter, a missing brand is fine, a brand may be
    a longer or shorter form of ours ("Ocean" / "Ocean Hookah") and small typos are accepted.
    ``eans`` (barcode -> tobacco id, learned from earlier matches) finds a product that was renamed. If the
    tobacco is there under its own name as well, nothing was renamed: the barcode was entered twice by mistake.
    ``names`` (see ``name_key``) are names a tobacco had in Larder before. ``past``: the lines are from the history, so a
    tobacco may well be there under two names.
    """
    by_full = {norm(t.brand + t.name): t for t in tobaccos}
    by_id = {t.id: t for t in tobaccos}
    by_name: dict[str, list[Tobacco]] = {}
    for t in tobaccos:
        by_name.setdefault(norm(t.name), []).append(t)
    matched: dict[str, list[LarderItem]] = {}
    unmatched: list[LarderItem] = []
    items = list(items)
    # the id keeps the name a tobacco of our list had before it was tidied up ("stral-plm-kola" is "Plum Cola")
    # without a brand several could be meant: what was moved from a pack is remembered by its name
    known = {k: by_id[t] for k, t in (names or {}).items() if k.startswith("|") and t in by_id}
    named = [
        (None if i.brand else known.get(name_key(i.product, "")))
        or by_full.get(norm(i.brand + i.product))
        or _by_name(i, by_name)
        or by_id.get(tobacco_id(i.brand, i.product))
        for i in items
    ]
    present = {t.id for t in named if t is not None}
    for item, found in zip(items, named, strict=True):
        full = norm(item.brand + item.product)
        if found is None and eans:
            ids = (eans.get(e) for e in sorted(item.eans))
            found = next((by_id[i] for i in ids if i in by_id and i not in present), None)
        if found is None and names:
            found = by_id.get(names.get(name_key(item.product, item.brand), ""))
            if found is not None and not past and found.id in present:
                found = None
        if found is None and full:
            key = _closest(full, by_full)
            found = by_full[key] if key else None
        if found is None:
            found = _by_sound(item, tobaccos)
            if found is not None and not past and found.id in present:
                found = None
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
