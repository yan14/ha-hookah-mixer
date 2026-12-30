"""What was really smoked: read ``larder.get_history`` (Larder 7.16) and add it up.

Pure Python. Every booking names the product, the grams and the note ("Mix: Evening") that Mixmaker
sends along. Thrown away tobacco was not smoked and is counted on its own. Costs use the price that
was valid on that day where Larder knows it, else today's price.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
import re
from typing import Any

from .larder import PLACE_SEP, LarderInfo, LarderItem, number

SMOKED = frozenset({"eaten", "cooked", "taken"})
THROWN = "thrown"
MIX_NOTE = re.compile(r"^\s*mix:\s*(.+?)\s*$", re.IGNORECASE)
SESSION_GAP = timedelta(minutes=10)  # the tobaccos of one mix are booked right after each other
USAGE_DAYS = 90
MIN_SPAN = 14  # days: two bowls yesterday do not mean a kilo a month
MONTHS = 12


@dataclass(frozen=True, slots=True)
class Booking:
    """One booking of Larder's history."""

    when: datetime
    product: str
    brand: str
    outcome: str
    packs: int
    grams: float | None
    mix: str = ""
    area_id: str = ""
    compartment: str = ""

    @property
    def item(self) -> LarderItem:
        """Product and brand as a stock line, to find the tobacco the usual way."""
        return LarderItem(self.product, self.brand, ())


def mix_of_note(note: Any) -> str:
    """The name of the mix in the note of a booking, or nothing."""
    found = MIX_NOTE.match(str(note or ""))
    return found.group(1) if found else ""


def parse_history(response: Any) -> list[Booking]:
    """The bookings of a ``get_history`` answer; lines that do not look right are skipped."""
    out: list[Booking] = []
    entries = response.get("entries") if isinstance(response, Mapping) else None
    for e in entries if isinstance(entries, list | tuple) else ():
        if not isinstance(e, Mapping) or not str(e.get("product") or "").strip():
            continue
        try:
            when = datetime.fromisoformat(str(e.get("ts")))
        except ValueError:
            continue
        if when.tzinfo is None:
            continue
        grams, packs = number(e.get("grams")), number(e.get("packs"))
        out.append(
            Booking(
                when=when,
                product=str(e["product"]).strip(),
                brand=str(e.get("brand") or "").strip(),
                outcome=str(e.get("outcome") or ""),
                packs=max(0, int(packs)) if packs is not None else 0,
                grams=grams if grams is not None and grams >= 0 else None,
                mix=mix_of_note(e.get("note")),
                area_id=str(e.get("area_id") or ""),
                compartment=str(e.get("compartment") or "").strip(),
            )
        )
    return out


def in_places(bookings: Iterable[Booking], places: Iterable[str]) -> list[Booking]:
    """Only bookings from the chosen areas or compartments (all when nothing is chosen)."""
    chosen = set(places)
    return [
        b for b in bookings if not chosen or b.area_id in chosen or f"{b.area_id}{PLACE_SEP}{b.compartment}" in chosen
    ]


def grams_of(booking: Booking, pack_g: float | None) -> float | None:
    """The booked grams; for whole packs without a weight the pack size."""
    if booking.grams is not None:
        return booking.grams
    return booking.packs * pack_g if booking.packs and pack_g else None


def price_on(day: date, info: LarderInfo | None, now: float | None) -> float | None:
    """The price per pack on that day: the last one paid until then, else today's."""
    paid = [p for p in (info.price_history if info else ()) if p.day and p.day <= day.isoformat()]
    return max(paid, key=lambda p: p.day).price if paid else now


def lasts_days(bookings: Sequence[Booking], stock_g: float | None, pack_g: float | None, now: datetime) -> int | None:
    """How long the stock lasts at the pace of the last three months; ``None`` with too little to go by."""
    if not stock_g:
        return None
    recent = [
        (b.when, g)
        for b in bookings
        if b.outcome in SMOKED and now - b.when < timedelta(days=USAGE_DAYS) and (g := grams_of(b, pack_g))
    ]
    if len({when.date() for when, _ in recent}) < 2:
        return None
    span = max(MIN_SPAN, min(USAGE_DAYS, (now - min(when for when, _ in recent)).days + 1))
    return int(stock_g / (sum(g for _, g in recent) / span))


@dataclass
class _Sum:
    grams: float = 0.0
    cost: float = 0.0
    priced_g: float = 0.0  # how many of the grams have a price

    def add(self, grams: float, cost: float | None) -> None:
        self.grams += grams
        if cost is not None:
            self.cost += cost
            self.priced_g += grams

    def json(self) -> dict[str, Any]:
        """Grams, cost (``None`` when nothing has a price) and whether some grams have no price."""
        return {
            "grams": round(self.grams, 1),
            "cost": round(self.cost, 2) if self.priced_g else None,
            "partly": bool(self.priced_g) and round(self.grams - self.priced_g, 1) > 0,
        }


def summarize_history(
    bookings: Iterable[Booking],
    tobacco_of: Mapping[tuple[str, str], str],
    packs: Mapping[str, Mapping[str, Any]],
    infos: Mapping[str, LarderInfo],
    zone: tzinfo,
    *,
    cutoff: datetime | None = None,
    limit: int = 8,
    usual_g: float | None = None,
) -> dict[str, Any]:
    """Grams and costs per month, per tobacco and per mix.

    ``usual_g`` is the pack size for the cost when a tobacco has none; ``assumed`` in the answer says it was used.

    ``tobacco_of`` maps (product, brand) to a tobacco id, ``packs`` holds price and pack size per tobacco.
    """
    total = _Sum()
    months: dict[str, _Sum] = {}
    tobaccos: dict[tuple[str, str, str], _Sum] = {}
    mixes: dict[str, dict[str, Any]] = {}
    thrown, unknown, assumed = 0.0, 0, False
    for b in sorted(bookings, key=lambda x: x.when):
        if cutoff is not None and b.when < cutoff:
            continue
        name = (b.product, b.brand)
        tid = tobacco_of.get(name, "")
        data = packs.get(tid) or {}
        pack_g = data.get("pack_g")
        grams = grams_of(b, pack_g)
        if b.outcome == THROWN:
            thrown += grams or 0.0
            continue
        if b.outcome not in SMOKED:
            continue
        if grams is None:
            unknown += 1
            continue
        local = b.when.astimezone(zone)
        price = price_on(local.date(), infos.get(tid), data.get("price"))
        size = pack_g or usual_g
        cost = grams / size * price if price and size else None
        assumed = assumed or (cost is not None and not pack_g)
        total.add(grams, cost)
        months.setdefault(local.strftime("%Y-%m"), _Sum()).add(grams, cost)
        tobaccos.setdefault((tid, "", "") if tid else ("", *name), _Sum()).add(grams, cost)
        if b.mix:
            mix = mixes.setdefault(b.mix, {"sum": _Sum(), "count": 0, "last": None})
            mix["sum"].add(grams, cost)
            if mix["last"] is None or b.when - mix["last"] > SESSION_GAP:
                mix["count"] += 1
            mix["last"] = b.when
    return {
        "total": total.json(),
        "thrown_g": round(thrown, 1),
        "without_grams": unknown,
        "assumed": assumed,
        "months": _month_rows(months),
        "tobaccos": [
            {
                "id": tid,
                "label": f"{brand} {product}".strip(),
                **({} if tid else {"product": product, "brand": brand}),
                **s.json(),
            }
            for (tid, product, brand), s in sorted(tobaccos.items(), key=lambda x: (-x[1].grams, x[0]))[:limit]
        ],
        "mixes": [
            {"name": name, "count": m["count"], **m["sum"].json()}
            for name, m in sorted(mixes.items(), key=lambda x: (-x[1]["count"], -x[1]["sum"].grams, x[0]))[:limit]
        ],
    }


def session_times(bookings: Iterable[Booking]) -> dict[str, list[datetime]]:
    """When each mix (by the name in the note) was smoked; what was booked shortly after another is one session."""
    out: dict[str, list[datetime]] = {}
    last: dict[str, datetime] = {}
    for b in sorted(bookings, key=lambda x: x.when):
        if not b.mix or b.outcome not in SMOKED:
            continue
        if b.mix not in last or b.when - last[b.mix] > SESSION_GAP:
            out.setdefault(b.mix, []).append(b.when)
        last[b.mix] = b.when
    return out


def sessions_of(bookings: Iterable[Booking]) -> dict[str, int]:
    """How often each mix was smoked."""
    return {name: len(times) for name, times in session_times(bookings).items()}


def _month_rows(months: Mapping[str, _Sum]) -> list[dict[str, Any]]:
    """The last twelve months up to the newest booking, also those without one in between, oldest first."""
    if not months:
        return []
    year, month = (int(x) for x in max(months).split("-"))
    first, rows = min(months), []
    while len(rows) < MONTHS and (key := f"{year:04d}-{month:02d}") >= first:
        rows.append({"month": key, **months.get(key, _Sum()).json()})
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return rows[::-1]
