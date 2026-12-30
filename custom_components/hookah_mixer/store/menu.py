"""The menu for guests: which mixes are on it, and what guests wished for.

What a guest sees is made in one place, ``public_menu``: a name, flavours and the strength. Nothing else of the mixes,
the shelf or other guests leaves it.
"""

from __future__ import annotations

from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from ..engine.ask import level
from .common import MAX_MENU, MAX_MENU_NAME, MAX_WISHED, _number

MENU_NOTES = 4  # flavours per mix
WISH_H = 18  # hours: a wish of yesterday evening is over


class MenuStore:
    """The menu and the wishes."""

    @staticmethod
    def _clean_menu(raw: Any) -> dict[str, Any]:
        """Title, mixes and whether other users of Home Assistant may see it."""
        raw = raw if isinstance(raw, dict) else {}
        items: list[dict[str, Any]] = []
        found = raw.get("items")
        for e in found if isinstance(found, list) else ():
            ids, shares = (e.get("ids"), e.get("shares")) if isinstance(e, dict) else (None, None)
            if not isinstance(ids, list) or not isinstance(shares, list) or not 2 <= len(ids) <= 6:
                continue
            ids = [str(i) for i in ids]
            if len(set(ids)) != len(ids) or len(shares) != len(ids) or not all(_number(s) and s >= 0 for s in shares):
                continue
            iid = str(e.get("id") or "")[:20] or uuid.uuid4().hex[:8]
            if sum(shares) <= 0 or any(iid == x["id"] for x in items):
                continue
            name = " ".join(str(e.get("name") or "").split())[:MAX_MENU_NAME]
            items.append({"id": iid, "ids": ids, "shares": [round(float(s), 1) for s in shares], "name": name})
        title = " ".join(str(raw.get("title") or "").split())[:MAX_MENU_NAME]
        return {"title": title, "items": items[:MAX_MENU], "card": raw.get("card") is True}

    @staticmethod
    def _clean_wished(raw: Any) -> list[dict[str, str]]:
        rows = [w for w in raw if isinstance(w, dict) and w.get("item")] if isinstance(raw, list) else []
        return [{"item": str(w["item"])[:20], "ts": str(w.get("ts") or "")[:40]} for w in rows][-MAX_WISHED:]

    def save_menu(self, title: str, items: list[dict[str, Any]], card: bool) -> None:
        """Replace the menu; wishes for what is no longer on it go."""
        self.menu = self._clean_menu({"title": title, "items": items, "card": card})
        left = {i["id"] for i in self.menu["items"]}
        self.wished = [w for w in self.wished if w["item"] in left]
        self._save(shelf=False)

    def menu_items(self) -> list[dict[str, Any]]:
        """The mixes of the menu that can be shown: every tobacco is known, and nothing was blocked meanwhile."""
        known, rules = {t.id for t in self.tobaccos()}, self.blocked_rules()
        return [i for i in self.menu["items"] if known.issuperset(i["ids"]) and not rules.mix(i["ids"])]

    def public_menu(self) -> list[dict[str, Any]]:
        """All a guest gets to see: name, flavours (the strongest first) and strength."""
        by_id = {t.id: t for t in self.tobaccos()}
        out = []
        for item in self.menu_items():
            chosen, notes = [by_id[i] for i in item["ids"]], dict[str, float]()
            for tobacco, share in zip(chosen, item["shares"], strict=True):
                for at, note in enumerate(tobacco.notes):
                    notes[note] = notes.get(note, 0) + share / (1 + at / 2)
            strength = level(chosen, item["shares"])
            word = "" if strength is None else "light" if strength < 0.67 else "strong" if strength > 1.33 else "medium"
            best = sorted(notes, key=lambda n: -notes[n])[:MENU_NOTES]
            out.append({"id": item["id"], "name": item["name"], "notes": best, "strength": word})
        return out

    def menu_json(self) -> dict[str, Any]:
        """For the dashboard: the menu, what guests see of it and what they wished for, the newest first."""
        now, ids = dt_util.utcnow(), {i["id"] for i in self.menu_items()}
        fresh = []
        for w in reversed(self.wished):
            when = dt_util.parse_datetime(w["ts"])
            if when and when.tzinfo and (now - when).total_seconds() < WISH_H * 3600 and w["item"] in ids:
                fresh.append(w)
        return {**self.menu, "shown": self.public_menu(), "wished": fresh}

    def wish(self, item_id: str) -> None:
        """A guest tapped a mix; nobody writes down who. ``LookupError`` when it is not on the menu."""
        if not any(i["id"] == item_id for i in self.menu_items()):
            raise LookupError(item_id)
        self.wished = self._clean_wished([*self.wished, {"item": item_id, "ts": dt_util.utcnow().isoformat()}])
        self._save(notify=False, shelf=False)

    def wish_done(self, item_id: str | None = None) -> None:
        """The wishes for one mix, or all of them, are done."""
        self.wished = [w for w in self.wished if item_id is not None and w["item"] != item_id]
        self._save(notify=False, shelf=False)
