"""Coals, foil, mouthpieces: how many are left, and what a session used up once you confirm it.

Nothing is deducted by itself. What a session used is suggested from its diary entry ("2x 27", and how often the timer
said new coals) or from your own number per session; without either nothing is suggested.
"""

from __future__ import annotations

from datetime import timedelta
from math import ceil
import re
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from .common import _number

SUPPLY_KINDS = ("coal", "foil", "mouthpiece", "other")
MAX_SUPPLIES = 30
MAX_SUPPLY_NAME = 60
MAX_PIECES = 9999
MAX_SUPPLY_LOG = 500
OPEN_DAYS = 14  # an older session is not asked about any more
LAST_USES = 5  # sessions the usual number is worked out from
SIZES = range(15, 51)  # millimetres of a coal


def coals_in(text: str) -> list[tuple[int, int]]:
    """How many coals of which size: ``2x 27`` is two of 27 mm. Size 0: not said."""
    pairs = [(int(n), int(size)) for n, size in re.findall(r"(\d{1,2})\s*[x×*]\s*(\d{2})(?!\d)", text)]
    if pairs and all(0 < n <= 12 and size in SIZES for n, size in pairs):
        return pairs
    numbers = [int(x) for x in re.findall(r"(?<![\d.,])\d{1,2}(?![\d.,]*\d)", text)]
    count = next((x for x in numbers if 0 < x <= 12), 0)
    return [(count, next((x for x in numbers if x in SIZES), 0))] if count else []


class SupplyStore:
    """What you use besides tobacco."""

    @staticmethod
    def _clean_supplies(raw: Any) -> dict[str, list[dict[str, Any]]]:
        raw = raw if isinstance(raw, dict) else {}

        def rows(name: str) -> list[dict[str, Any]]:
            found = raw.get(name)
            return [x for x in found if isinstance(x, dict)] if isinstance(found, list) else []

        def whole(value: Any, least: int = 1, top: int = MAX_PIECES) -> int | None:
            return int(value) if _number(value) and least <= value <= top else None

        items: list[dict[str, Any]] = []
        for x in rows("items"):
            name, iid = " ".join(str(x.get("name") or "").split())[:MAX_SUPPLY_NAME], str(x.get("id") or "")[:20]
            if not name or not iid or any(iid == i["id"] for i in items):
                continue
            kind, price = x.get("kind") if x.get("kind") in SUPPLY_KINDS else "other", x.get("price")
            items.append(
                {
                    "id": iid,
                    "name": name,
                    "kind": kind,
                    "size": whole(x.get("size"), SIZES[0], SIZES[-1]) if kind == "coal" else None,
                    "amount": whole(x.get("amount"), 0) or 0,
                    "pack": whole(x.get("pack")),
                    "price": round(float(price), 2) if _number(price) and 0 < price <= 10000 else None,
                    "low": whole(x.get("low")),
                    "per": whole(x.get("per"), 1, 99),
                    "added": str(x.get("added") or "")[:40],
                }
            )
        items = items[:MAX_SUPPLIES]
        known, log = {i["id"] for i in items}, []
        for x in rows("log"):
            parts = [
                {"item": str(p["item"]), "n": int(p["n"])}
                for p in (x.get("parts") if isinstance(x.get("parts"), list) else [])
                if isinstance(p, dict) and p.get("item") in known and _number(p.get("n")) and abs(p["n"]) <= MAX_PIECES
            ]
            session, cost = str(x.get("session") or "")[:400], x.get("cost")
            if not x.get("id") or not (parts or session):
                continue
            log.append(
                {
                    "id": str(x["id"])[:20],
                    "ts": str(x.get("ts") or "")[:40],
                    "session": session,
                    "parts": parts,  # above 0: used, below: bought
                    "cost": round(float(cost), 2) if _number(cost) and cost >= 0 else None,
                }
            )
        return {"items": items, "log": log[-MAX_SUPPLY_LOG:]}

    def supply(self, item_id: str) -> dict[str, Any]:
        """One of the things; ``LookupError`` when there is none with this id."""
        found = next((i for i in self.supplies["items"] if i["id"] == item_id), None)
        if found is None:
            raise LookupError(item_id)
        return found

    def save_supply(self, item_id: str | None, **change: Any) -> str:
        """Add something or change it; ``ValueError`` without a name or when there are too many."""
        items = self.supplies["items"]
        if item_id is None:
            if len(items) >= MAX_SUPPLIES:
                raise ValueError("Too many entries")
            old = {"id": uuid.uuid4().hex[:8], "added": dt_util.utcnow().isoformat()}
        else:
            old = self.supply(item_id)
        new = {**old, **change}
        if not str(new.get("name") or "").strip():
            raise ValueError("It needs a name")
        rows = [new if i["id"] == new["id"] else i for i in items] if item_id else [*items, new]
        self.supplies = self._clean_supplies({**self.supplies, "items": rows})
        self._save(notify=False, shelf=False)
        return str(new["id"])

    def delete_supply(self, item_id: str) -> None:
        """It is no longer counted."""
        self.supply(item_id)
        rows = [i for i in self.supplies["items"] if i["id"] != item_id]
        self.supplies = self._clean_supplies({**self.supplies, "items": rows})
        self._save(notify=False, shelf=False)

    def use_supplies(self, parts: dict[str, int], session: str = "") -> dict[str, Any]:
        """Deduct what was used, never below nothing. Without parts a session is only not asked about again.

        ``ValueError`` when that session was deducted already.
        """
        if session and any(e["session"] == session for e in self.supplies["log"]):
            raise ValueError("Already deducted")
        found = [(self.supply(i), n) for i, n in parts.items()]
        used, costs = [], []
        for item, n in found:
            took = max(-MAX_PIECES, min(n, item["amount"]))
            item["amount"] = min(MAX_PIECES, item["amount"] - took)
            if took:
                used.append({"item": item["id"], "n": took})
                costs.append(took * item["price"] / item["pack"] if item["price"] and item["pack"] else None)
        known = [c for c in costs if c is not None and c > 0]
        entry = {
            "id": uuid.uuid4().hex[:10],
            "ts": dt_util.utcnow().isoformat(),
            "session": session,
            "parts": used,
            "cost": round(sum(known), 2) if known and len(known) == len(costs) else None,
        }
        if used or session:
            self.supplies["log"] = [*self.supplies["log"], entry][-MAX_SUPPLY_LOG:]
            self._save(notify=False, shelf=False)
        return entry

    def buy_supply(self, item_id: str, packs: int = 1) -> dict[str, Any]:
        """New packs came; ``ValueError`` when nobody said how many are in one."""
        item = self.supply(item_id)
        if not item["pack"]:
            raise ValueError("No pack size")
        return self.use_supplies({item_id: -item["pack"] * packs})

    def undo_supplies(self, entry_id: str) -> None:
        """Take an entry of the log back. ``LookupError``: there is none."""
        entry = next((e for e in self.supplies["log"] if e["id"] == entry_id), None)
        if entry is None:
            raise LookupError(entry_id)
        for p in entry["parts"]:
            item = self.supply(p["item"])
            item["amount"] = max(0, min(MAX_PIECES, item["amount"] + p["n"]))
        self.supplies["log"] = [e for e in self.supplies["log"] if e["id"] != entry_id]
        self._save(notify=False, shelf=False)

    def supply_moved(self, key: str, old: str, new: str) -> None:
        """A diary entry is on another day now: it is the same session."""
        for e in self.supplies["log"]:
            if e["session"] == f"{key}@{old}":
                e["session"] = f"{key}@{new}"

    def _suggested(self, entry: dict[str, Any]) -> tuple[str, dict[str, int]]:
        """What the diary says about coals, and how many of what that makes."""
        coals = [i for i in self.supplies["items"] if i["kind"] == "coal"]
        # the same coals are often written down for both phases: the bigger number counts, not both
        texts = [entry[phase]["coals"] for phase in ("start", "smoke")]
        text = max(texts, key=lambda x: sum(n for n, _ in coals_in(x)))
        parts: dict[str, int] = {}
        for n, size in coals_in(text):
            fits = [i for i in coals if size and i["size"] == size]
            if not fits and len(coals) == 1 and not (size and coals[0]["size"]):
                fits = coals
            if len(fits) == 1:
                parts[fits[0]["id"]] = parts.get(fits[0]["id"], 0) + n * (1 + entry["fresh"])
        device = entry["setup"]["device"]
        for i in self.supplies["items"]:
            if not i["per"] or (i["kind"] == "coal" and (text or device == "ehmd")):
                continue
            if i["kind"] == "foil" and device not in ("", "foil"):
                continue
            parts[i["id"]] = i["per"]
        return (text if coals else ""), parts

    def _open_sessions(self) -> list[dict[str, Any]]:
        """Sessions nobody said yet what they used, the newest first; only since there is something to count."""
        items = self.supplies["items"]
        if not items:
            return []
        since = max(min(i["added"] for i in items), (dt_util.utcnow() - timedelta(days=OPEN_DAYS)).isoformat())
        done, out = {e["session"] for e in self.supplies["log"]}, []
        for key, mix in self.mixes.items():
            for e in mix["diary"]:
                sid = f"{key}@{e['ts']}"
                if e["ts"] <= since or sid in done or self._taken_back(e):
                    continue
                text, parts = self._suggested(e)
                if text or parts:
                    out.append(
                        {"session": sid, "key": key, "ts": e["ts"], "coals": text, "fresh": e["fresh"], "parts": parts}
                    )
        return sorted(out, key=lambda x: x["ts"], reverse=True)

    def _usual(self, item: dict[str, Any]) -> int | None:
        """How many a session needs: your own number, else what the last ones used."""
        if item["per"]:
            return int(item["per"])
        used = [p["n"] for e in self.supplies["log"] if e["session"] for p in e["parts"] if p["item"] == item["id"]][
            -LAST_USES:
        ]
        return ceil(sum(used) / len(used)) if used else None

    def supplies_json(self) -> dict[str, Any]:
        """For the dashboard: the things, what waits to be confirmed, and what was deducted."""
        items, log = self.supplies["items"], self.supplies["log"]
        last = next(
            (
                p["item"]
                for e in reversed(log)
                if e["session"]
                for p in e["parts"]
                if self.supply(p["item"])["kind"] == "coal"
            ),
            None,
        )
        rows = [{**{k: v for k, v in i.items() if k != "added"}, "use": self._usual(i)} for i in items]
        coal = last or next((i["id"] for i in rows if i["kind"] == "coal" and i["use"]), None)
        for i in rows:
            i["is_low"] = i["amount"] <= 0 or bool(i["low"] and i["amount"] < i["low"])
            i["plan"] = bool(i["use"]) and (i["kind"] != "coal" or i["id"] == coal)  # one kind of coal per evening
        return {
            "items": rows,
            "open": self._open_sessions(),
            "log": [e for e in reversed(log) if e["parts"]][:6],
            "costs": {e["session"]: e["cost"] for e in log if e["session"] and e["cost"]},
        }
