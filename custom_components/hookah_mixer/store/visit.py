"""The tobacco a friend brought along: part of the mixer for this evening, never of the own shelf.

Only the ids are kept. A tobacco nobody knew yet becomes an own kind for that time, without being on the shelf, and goes
again at the end unless a mix or something else needs it.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from ..engine import Tobacco, tobacco_id
from ..shelf_list import MAX_TOBACCOS

MAX_DAYS = 3
ENDS_AT = 6  # o'clock in the morning
MAX_FRIEND = 30


class VisitStore:
    """Who is here, until when, and which tobaccos are on the table."""

    @staticmethod
    def _clean_visit(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, dict) else {}
        until = dt_util.parse_datetime(str(raw.get("until") or ""))
        lists = {k: raw[k] if isinstance(raw.get(k), list) else [] for k in ("ids", "added")}
        ids, added = (list(dict.fromkeys(str(i) for i in lists[k]))[:MAX_TOBACCOS] for k in ("ids", "added"))
        if until is None or until.tzinfo is None:
            ids = []
        return {
            "name": " ".join(str(raw.get("name") or "").split())[:MAX_FRIEND],
            "until": until.isoformat() if until and ids else "",
            "ids": ids,
            "added": added,
        }

    @staticmethod
    def evening_end() -> datetime:
        """The next six o'clock in the morning."""
        now = dt_util.now()
        end = now.replace(hour=ENDS_AT, minute=0, second=0, microsecond=0)
        return dt_util.as_utc(end if end > now else end + timedelta(days=1))

    def visiting(self) -> bool:
        """Somebody is here with tobacco."""
        until = dt_util.parse_datetime(self.visit["until"]) if self.visit["ids"] else None
        return until is not None and until > dt_util.utcnow()

    def brought(self) -> set[str]:
        """What only the friend has. What is on the own shelf as well is used from there."""
        if not self.visiting():
            return set()
        on_shelf = {t.id for t in self.tobaccos() if t.available}
        return {i for i in self.visit["ids"] if i not in on_shelf}

    def here(self, tobaccos: Iterable[Tobacco] | None = None) -> list[Tobacco]:
        """All tobaccos for the mixer: what the friend brought is there, nobody knows how much."""
        found, brought = list(self.tobaccos() if tobaccos is None else tobaccos), self.brought()
        return [replace(t, stock_g=None) if t.id in brought else t for t in found] if brought else found

    def brought_in(self, ids: Iterable[str]) -> list[str]:
        """Those of a mix a friend brought."""
        brought = self.brought()
        return [i for i in ids if i in brought]

    def visit_json(self) -> dict[str, Any] | None:
        """For the dashboard; ``None`` when nobody is here."""
        if not self.visiting():
            return None
        return {"name": self.visit["name"], "until": self.visit["until"], "ids": self.visit["ids"]}

    def known_ids(self) -> dict[str, str]:
        """Ids by brand and name, and by both as one line of text."""
        out: dict[str, str] = {}
        for t in self.tobaccos():
            out.setdefault(tobacco_id("", f"{t.brand} {t.name}"), t.id)
        return {**out, **{tobacco_id(t.brand, t.name): t.id for t in self.tobaccos()}}

    def set_visit(self, name: str | None = None, until: datetime | None = None) -> None:
        """Change the name or the end. ``ValueError`` when the end is over or too far away."""
        if until is not None:
            if not timedelta(0) < until - dt_util.utcnow() <= timedelta(days=MAX_DAYS):
                raise ValueError("The end has to be within the next three days")
            self.visit["until"] = dt_util.as_utc(until).isoformat()
        if name is not None:
            self.visit["name"] = " ".join(name.split())[:MAX_FRIEND]
        self._save()

    def bring(self, items: Sequence[dict[str, Any]], name: str | None = None, until: datetime | None = None) -> None:
        """Put the tobaccos of a friend on the table; an item is an ``id`` or brand, name, notes and base."""
        if not self.visiting():
            self.end_visit(save=False)
            until = until or self.evening_end()
        known, ids = self.known_ids(), list(self.visit["ids"])
        mine = {t.id for t in self.tobaccos()}
        for item in items:
            tid = item.get("id") or known.get(tobacco_id(item["brand"], item["name"]))
            if tid is None:
                tid = tobacco_id(item["brand"], item["name"])
                self.custom[tid] = {k: item[k] for k in ("brand", "name", "notes", "base")} | {
                    "strength": "",
                    "origin": "",
                }
                self.visit["added"].append(tid)
                mine.add(tid)
            if tid in mine and tid not in ids:
                ids.append(tid)
        self.visit["ids"] = ids[:MAX_TOBACCOS]
        self.set_visit(name, until)

    def take_away(self, tobacco_id_: str) -> None:
        """One of them is not there after all."""
        if tobacco_id_ not in self.visit["ids"]:
            raise LookupError(tobacco_id_)
        self.visit["ids"].remove(tobacco_id_)
        self._forget_kinds([tobacco_id_])
        if not self.visit["ids"]:
            self.end_visit(save=False)
        self._save()

    def _forget_kinds(self, ids: Iterable[str]) -> None:
        """Kinds that came only with the friend go again, unless something needs them."""
        held = [c for b in self.held() for c in (b["content"], (b["last"] or {}).get("content")) if c]
        busy = {(self.session or {}).get("mix"), *self.bag["bowls"]}
        kept = [m for k, m in self.mixes.items() if not m["suggested"] or k in busy]  # a mere suggestion goes as well
        mixes = [*kept, *(e["mix"] for e in self.bin.values()), *held, *self.menu["items"]]
        needed = {i for m in mixes for i in m["ids"]} | self.owned | self.opinions.keys() | self.extras.keys()
        needed |= set(self.eans.values()) | {p["tobacco"] for p in self.own_stock["packs"]}
        for tid in ids:
            if tid in self.visit["added"]:
                self.visit["added"].remove(tid)
                if tid not in needed:
                    self.custom.pop(tid, None)
                    for key in [k for k, m in self.mixes.items() if tid in m["ids"]]:
                        del self.mixes[key]

    def end_visit(self, save: bool = True) -> dict[str, Any] | None:
        """The friend goes home. What was there, for undo."""
        before = None
        if self.visit["ids"]:
            by_id = {t.id: t for t in self.tobaccos()}
            left = [by_id[i] for i in self.visit["ids"] if i in by_id]
            items = [{"brand": t.brand, "name": t.name, "notes": list(t.notes), "base": t.base} for t in left]
            before = {"name": self.visit["name"], "until": self.visit["until"], "items": items}
        self._forget_kinds(list(self.visit["added"]))
        self.visit = self._clean_visit(None)
        if save:
            self._save()
        return before
