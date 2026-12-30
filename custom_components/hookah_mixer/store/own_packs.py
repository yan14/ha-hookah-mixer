"""The own packs with their grams, for a shelf without Larder. Whoever only ticks tobaccos has none.

They are shown to the rest of the store like an answer of Larder (``LarderSnapshot``), so shortage, "almost empty",
places, prices and the history work the same way with both. Only one of the two counts at a time.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from ..engine import (
    THROWN,
    Booking,
    LarderInfo,
    LarderItem,
    Tobacco,
    mix_of_note,
)
from ..engine.larder import LarderArea, LarderContainer, LarderPrice
from ..larder_source import LarderSnapshot
from .common import MAX_LOG, MAX_PACK_G, MAX_PACKS, MAX_PLACE, MAX_PRICES, _number

UNDO = "own:"  # how the id of an own booking starts, and that of a place
PLACE = "own:"
FEATURES = frozenset({"grams", "open", "undo", "strict", "history"})
NOTHING = 0.05  # grams: less than this is an empty pack
HOW = ("taken", "count", "removed", THROWN)


def clean_place(value: Any) -> str:
    """The name of a place; the sign that separates area and compartment cannot be part of it."""
    return " ".join(str(value or "").replace("|", " ").split())[:MAX_PLACE]


def _day(value: Any) -> str:
    text = str(value or "")
    return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else ""


def _grams(value: Any, least: float = 0.1) -> float | None:
    return round(float(value), 1) if _number(value) and least <= value <= MAX_PACK_G else None


class OwnPackStore:
    """Packs, what was taken out of them, and what they cost."""

    # ---- reading what was saved ----
    @staticmethod
    def _clean_pack(raw: Any) -> dict[str, Any] | None:
        if not isinstance(raw, dict) or not raw.get("tobacco") or (grams := _grams(raw.get("grams"))) is None:
            return None
        pack_id = str(raw.get("id") or "")
        if not re.fullmatch(r"[0-9a-z]{1,20}", pack_id):
            return None
        size, price, tare = _grams(raw.get("size")), raw.get("price"), _grams(raw.get("tare"))
        return {
            "id": pack_id,
            "tobacco": str(raw["tobacco"]),
            "grams": grams,
            "size": max(size, grams) if size else None,
            "opened": _day(raw.get("opened")),
            "price": round(float(price), 2) if _number(price) and 0 < price <= 10000 else None,
            "place": clean_place(raw.get("place")),
            "tare": tare,
            "added": _day(raw.get("added")),
        }

    @classmethod
    def _clean_own_stock(cls, raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, dict) else {}
        packs: dict[str, dict[str, Any]] = {}
        for e in raw["packs"] if isinstance(raw.get("packs"), list) else ():
            if (pack := cls._clean_pack(e)) and pack["id"] not in packs:
                packs[pack["id"]] = pack
        log = []
        for e in raw["log"] if isinstance(raw.get("log"), list) else ():
            when = dt_util.parse_datetime(str(e.get("ts") or "")) if isinstance(e, dict) else None
            if when is None or when.tzinfo is None or e.get("how") not in HOW or not isinstance(e.get("parts"), list):
                continue
            parts = [
                {"pack": pack, "delta": round(float(p["delta"]), 1), "new": p.get("new") is True}
                for p in e["parts"]
                if isinstance(p, dict) and _number(p.get("delta")) and (pack := cls._clean_pack(p.get("pack")))
            ]
            if parts and e.get("id"):
                log.append(
                    {"id": str(e["id"]), "ts": str(e["ts"]), "how": e["how"], "note": str(e.get("note") or "")[:200]}
                    | {"parts": parts}
                )
        prices = [
            {
                "tobacco": str(p["tobacco"]),
                "day": _day(p["day"]),
                "price": round(float(p["price"]), 2),
                "size": _grams(p.get("size")),
            }
            for p in (raw["prices"] if isinstance(raw.get("prices"), list) else ())
            if isinstance(p, dict) and p.get("tobacco") and _day(p.get("day")) and _number(p.get("price"))
            if p["price"] > 0
        ]
        return {"packs": list(packs.values())[:MAX_PACKS], "log": log[-MAX_LOG:], "prices": prices[-MAX_PRICES:]}

    # ---- the own stock as an answer of Larder ----
    def own_active(self) -> bool:
        """True while the own packs count: there are some (or were), and the stock does not come from Larder.

        While Larder is installed but does not answer they rest: they are from another time.
        """
        if not (self.own_stock["packs"] or self.own_stock["log"]) or self.larder_active():
            return False
        return not self.use_larder or self.larder_missing() == "missing"

    def own_packs_of(self, tobacco_id_: str) -> list[dict[str, Any]]:
        """The packs of a tobacco, the one to use first in front: the open one, then the oldest."""
        found = [p for p in self.own_stock["packs"] if p["tobacco"] == tobacco_id_]
        return sorted(found, key=lambda p: (not p["opened"], p["opened"], p["added"]))

    def own_lines(self, items: dict[str, Tobacco]) -> dict[str, list[LarderItem]]:
        """The own packs as the lines of Larder, per tobacco."""
        by_tobacco: dict[str, dict[str, list[dict[str, Any]]]] = {}
        for p in self.own_stock["packs"]:
            by_tobacco.setdefault(p["tobacco"], {}).setdefault(p["place"], []).append(p)
        prices: dict[str, list[LarderPrice]] = {}
        sizes: dict[str, float | None] = {}
        for p in self.own_stock["prices"]:
            prices.setdefault(p["tobacco"], []).append(LarderPrice(p["price"], p["day"]))
            sizes[p["tobacco"]] = p["size"] or sizes.get(p["tobacco"])
        out: dict[str, list[LarderItem]] = {}
        for tid in dict.fromkeys((*by_tobacco, *prices)):
            if tid not in items:
                continue
            areas = tuple(
                LarderArea(
                    PLACE + place,
                    place,
                    len(packs),
                    round(sum(p["grams"] for p in packs), 1),
                    containers=tuple(self._container(p) for p in packs),
                )
                for place, packs in by_tobacco.get(tid, {}).items()
            )
            history = tuple(sorted(prices.get(tid, ()), key=lambda p: p.day))
            out[tid] = [
                LarderItem(
                    items[tid].name, items[tid].brand, areas, LarderInfo(price_history=history, pack_g=sizes.get(tid))
                )
            ]
        return out

    @staticmethod
    def _container(p: dict[str, Any]) -> LarderContainer:
        fill = min(100, round(p["grams"] / p["size"] * 100)) if p["size"] else None
        return LarderContainer(
            device_id=p["id"],
            opened=bool(p["opened"]),
            opened_on=p["opened"],
            price=p["price"],
            tare_g=p["tare"],
            net_g=p["size"],
            left_g=p["grams"],
            fill=fill,
            grams=p["grams"],
            pack_g=p["size"],
            net_source="own",
        )

    def own_snapshot(self) -> LarderSnapshot:
        """The own stock in the shape of an answer of Larder; worked out once until something changes."""
        return self._remember("own_snapshot", self._state(), self._read_own_snapshot)

    def _read_own_snapshot(self) -> LarderSnapshot:
        items = self._base_items()
        history = []
        for e in reversed(self.own_stock["log"]):
            if e["how"] not in ("taken", THROWN):
                continue
            when = datetime.fromisoformat(e["ts"])
            for part in e["parts"]:
                p = part["pack"]
                if (t := items.get(p["tobacco"])) is None:
                    continue
                history.append(
                    Booking(
                        when=when,
                        product=t.name,
                        brand=t.brand,
                        outcome=e["how"],
                        packs=0,
                        grams=-part["delta"],
                        mix=mix_of_note(e["note"]),
                        area_id=PLACE + p["place"],
                    )
                )
        lines = [line for found in self.own_lines(items).values() for line in found]
        return LarderSnapshot(ok=True, items=lines, features=FEATURES, history=history)

    # ---- changes: every one is noted, so it can be taken back ----
    def _own_note(self, how: str, parts: list[dict[str, Any]], note: str = "") -> str:
        """Write the change into the log; ``pack`` in a part is how it was before."""
        if not parts:
            return ""
        entry = {"id": uuid.uuid4().hex[:12], "ts": dt_util.utcnow().isoformat(), "how": how, "note": note[:200]}
        self.own_stock["log"] = [*self.own_stock["log"], {**entry, "parts": parts}][-MAX_LOG:]
        return UNDO + entry["id"]

    def _own_set(self, pack: dict[str, Any], grams: float) -> dict[str, Any]:
        """Another amount in a pack; an empty one is gone. Returns the part for the log."""
        before = dict(pack)
        grams = round(grams, 1)
        if grams < NOTHING:
            grams = 0.0
            self.own_stock["packs"].remove(pack)
        else:
            pack["grams"] = grams
            if pack["size"]:
                pack["size"] = max(pack["size"], grams)
        return {"pack": before, "delta": round(grams - before["grams"], 1), "new": False}

    def _own_empty(self, tobaccos: set[str]) -> None:
        """A tobacco without a pack is not on the shelf any more."""
        left = {p["tobacco"] for p in self.own_stock["packs"]}
        gone = [i for i in sorted(tobaccos) if i not in left and i in self.owned]
        self.owned.difference_update(gone)
        for tid in gone:
            self.extras.get(tid, {}).pop("opened", None)
        self.log_event("used_up", gone)

    def own_pack(self, pack_id: str) -> dict[str, Any]:
        """One pack; ``LookupError`` when there is no such one."""
        found = next((p for p in self.own_stock["packs"] if p["id"] == pack_id), None)
        if found is None:
            raise LookupError("Unknown pack")
        return found

    def save_own_pack(self, pack_id: str | None, tobacco_id_: str, count: int = 1, **fields: Any) -> list[str]:
        """Add one or several equal packs, or change one. ``ValueError`` without an amount or with too many packs."""
        old = self.own_pack(pack_id) if pack_id else None
        tid = old["tobacco"] if old else tobacco_id_
        if tid not in self._base_items():
            raise LookupError("Unknown tobacco")
        if not old and len(self.own_stock["packs"]) + count > MAX_PACKS:
            raise ValueError("too_many")
        today = dt_util.now().date().isoformat()
        ids = []
        for _ in range(1 if old else count):
            new = {"id": uuid.uuid4().hex[:10], "added": today, **(old or {}), **fields, "tobacco": tid}
            new["grams"] = new.get("grams") or new.get("size")
            pack = self._clean_pack(new)
            if pack is None:
                raise ValueError("amount")
            if old:
                old.update(pack)
            else:
                self.own_stock["packs"].append(pack)
            ids.append(pack["id"])
        if pack["price"] and (not old or not any(p["tobacco"] == tid for p in self.own_stock["prices"])):
            bought = {"tobacco": tid, "day": today, "price": pack["price"], "size": pack["size"]}
            if bought not in self.own_stock["prices"]:
                self.own_stock["prices"] = [*self.own_stock["prices"], bought][-MAX_PRICES:]
        elif pack["price"]:  # corrected on the day it came
            for p in self.own_stock["prices"]:
                if p["tobacco"] == tid and p["day"] == pack["added"]:
                    p.update(price=pack["price"], size=pack["size"])
        if not old:
            # a tobacco that was only ticked had its data here; from now on it is in the packs
            self.extras.get(tid, {}).pop("opened", None)
        if tid not in self.owned:
            self.owned.add(tid)
            self.log_event("added", [tid])
        self._save()
        return ids

    def delete_own_pack(self, pack_id: str, thrown: bool = False) -> str:
        """Entered by mistake or given away; ``thrown``: that is counted on its own. The id takes it back."""
        pack = self.own_pack(pack_id)
        last = len(self.own_packs_of(pack["tobacco"])) == 1
        undo = self._own_note(THROWN if thrown else "removed", [self._own_set(pack, 0)])
        if last:
            self.owned.discard(pack["tobacco"])
            self.log_event("removed", [pack["tobacco"]])
        self._save()
        return undo

    def move_own_pack(self, pack_id: str, place: str, grams: float | None = None) -> str:
        """Put a pack or a part of it somewhere else; returns the pack that is there now. Nothing is used up."""
        pack, place = self.own_pack(pack_id), clean_place(place)
        if place == pack["place"]:
            raise ValueError("same_place")
        if grams is None or round(pack["grams"] - grams, 1) < NOTHING:
            pack["place"] = place
            self._save()
            return pack["id"]
        if len(self.own_stock["packs"]) >= MAX_PACKS:
            raise ValueError("too_many")
        today = dt_util.now().date().isoformat()
        pack["opened"] = pack["opened"] or today
        pack["grams"] = round(pack["grams"] - grams, 1)
        # what goes back or comes on top of an earlier part of the same pack stays one entry
        there = next((p for p in self.own_packs_of(pack["tobacco"]) if p["place"] == place and p["opened"]), None)
        if there is not None and there["size"] == pack["size"] and there["price"] == pack["price"]:
            there["grams"] = round(there["grams"] + grams, 1)
            if there["size"]:
                there["size"] = max(there["size"], there["grams"])
        else:
            there = {**pack, "id": uuid.uuid4().hex[:10], "place": place, "grams": round(grams, 1), "tare": None}
            self.own_stock["packs"].append(there)
        self._save()
        return there["id"]

    def own_take(
        self, pack_ids: list[str], grams: float, note: str = "", strict: bool = False
    ) -> tuple[dict[str, float], str]:
        """Take grams out, the open pack first; what was taken, what was short, and the id to undo it."""
        packs = [self.own_pack(i) for i in pack_ids]
        there = round(sum(p["grams"] for p in packs), 1)
        if strict and there < grams:
            raise ValueError("short")
        rest, parts, today = min(grams, there), [], dt_util.now().date().isoformat()
        for pack in packs:
            if rest < NOTHING:
                break
            part = min(rest, pack["grams"])
            parts.append(self._own_set(pack, pack["grams"] - part))
            pack["opened"] = pack["opened"] or today
            rest = round(rest - part, 1)
        undo = self._own_note("taken", parts, note)
        self._own_empty({p["tobacco"] for p in packs})
        self._save()
        taken = min(grams, there)
        return {"taken": round(taken, 1), "short": round(grams - taken, 1)}, undo

    def own_open(self, pack_ids: list[str]) -> bool:
        """Open the first closed pack today; False when one is open already."""
        packs = [self.own_pack(i) for i in pack_ids]
        if any(p["opened"] for p in packs):
            return False
        packs[0]["opened"] = dt_util.now().date().isoformat()
        self._save()
        return True

    def count_own(self, rows: list[dict[str, Any]]) -> str:
        """What was found when counting. ``was``: what the list said then, so what was smoked meanwhile stays taken."""
        packs = [self.own_pack(r["pack"]) if r.get("pack") else None for r in rows]
        known = self._base_items()
        if any(p is None and r.get("tobacco") not in known for p, r in zip(packs, rows, strict=True)):
            raise LookupError("Unknown tobacco")
        parts, touched = [], set()
        for pack, row in zip(packs, rows, strict=True):
            if pack is None:
                if row["grams"] < NOTHING:  # it was only ticked, and there is none
                    self.set_owned([row["tobacco"]], False)
                    continue
                pack_id = self.save_own_pack(None, row["tobacco"], grams=row["grams"], size=None)[0]
                parts.append({"pack": dict(self.own_pack(pack_id)), "delta": row["grams"], "new": True})
                continue
            touched.add(pack["tobacco"])
            change = round(row["grams"] - row.get("was", pack["grams"]), 1)
            if change:
                parts.append(self._own_set(pack, max(0.0, pack["grams"] + change)))
        undo = self._own_note("count", parts)
        self._own_empty(touched)
        self._save()
        return undo

    def own_undo(self, undo_id: str) -> None:
        """Take a change back: the grams go into the pack again, also into one that was empty."""
        entry = next((e for e in self.own_stock["log"] if UNDO + e["id"] == undo_id), None)
        if entry is None:
            raise LookupError("nothing to undo")
        for part in reversed(entry["parts"]):
            before = part["pack"]
            pack = next((p for p in self.own_stock["packs"] if p["id"] == before["id"]), None)
            if part["new"]:
                if pack is not None:
                    self.own_stock["packs"].remove(pack)
                continue
            if pack is None:
                pack = {**before, "grams": round(-part["delta"], 1)}
                self.own_stock["packs"].append(pack)
            else:
                pack["grams"] = max(0.1, round(pack["grams"] - part["delta"], 1))
                if pack["size"]:
                    pack["size"] = max(pack["size"], pack["grams"])
            if pack["grams"] == before["grams"]:
                pack["opened"] = before["opened"]
            self.owned.add(pack["tobacco"])
        self.own_stock["log"].remove(entry)
        self._save()

    def drop_own_packs(self, tobacco_ids: set[str]) -> None:
        """Taken off the shelf: its packs go as well."""
        packs = [p for p in self.own_stock["packs"] if p["tobacco"] in tobacco_ids]
        self._own_note("removed", [self._own_set(p, 0) for p in packs])

    def own_json(self) -> dict[str, Any]:
        """The own packs for the dashboard; they are kept while the stock comes from Larder."""
        packs = self.own_stock["packs"]
        last = self.own_stock["log"][-1] if self.own_stock["log"] else None
        return {
            "active": self.own_active(),
            "packs": {tid: self.own_packs_of(tid) for tid in dict.fromkeys(p["tobacco"] for p in packs)},
            "places": sorted({p["place"] for p in packs if p["place"]}, key=str.casefold),
            "undo": {"id": UNDO + last["id"], "how": last["how"], "ts": last["ts"]}
            if last and last["how"] in ("count", "removed", THROWN)
            else None,
        }
