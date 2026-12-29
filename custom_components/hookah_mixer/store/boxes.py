"""Containers for what is mixed already: a finished pod, or mixed tobacco for later."""

from __future__ import annotations

from datetime import timedelta
import re
import time
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from .common import MAX_BOX_NAME, MAX_BOX_PLACE, MAX_BOXES, MAX_DIARY, MAX_NAME, _number, entry_key, mix_key

SCAN_SECONDS = 45
UNDO_HOURS = 24  # so long emptying a container can be taken back
_HOW = ("smoked", "emptied", "replaced")


class BoxStore:
    """What is in which container. Filling one never deducts anything."""

    @classmethod
    def _clean_content(cls, raw: Any) -> dict[str, Any] | None:
        """What is in a container: the mix as it was filled in, also when the saved mix changes later."""
        if not isinstance(raw, dict) or not isinstance(raw.get("ids"), list) or not 2 <= len(raw["ids"]) <= 6:
            return None
        ids, shares, grams = [str(i) for i in raw["ids"]], raw.get("shares"), raw.get("grams")
        if not isinstance(shares, list) or len(shares) != len(ids) or not all(_number(s) and s >= 0 for s in shares):
            return None
        if not _number(grams) or not 0 < grams <= 500 or dt_util.parse_datetime(str(raw.get("ts") or "")) is None:
            return None
        return {
            "ids": ids,
            "shares": [round(float(s), 1) for s in shares],
            "grams": round(float(grams), 1),
            "key": str(raw.get("key") or mix_key(ids)),
            "name": " ".join(str(raw.get("name") or "").split())[:MAX_NAME],
            "ts": str(raw["ts"]),
            "booked": cls._clean_booked(raw.get("booked")),
        }

    @classmethod
    def _clean_boxes(cls, raw: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            bid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_BOX_NAME]
            if not re.fullmatch(r"[0-9a-z]{1,20}", bid) or not name or any(b["id"] == bid for b in out):
                continue
            tag, last = str(e.get("tag") or "").strip()[:200], e.get("last")
            before = cls._clean_content(last.get("content")) if isinstance(last, dict) else None
            out.append(
                {
                    "id": bid,
                    "name": name,
                    "place": " ".join(str(e.get("place") or "").split())[:MAX_BOX_PLACE],
                    "tag": "" if any(tag and b["tag"] == tag for b in out) else tag,
                    "content": cls._clean_content(e.get("content")),
                    "last": {
                        "how": last["how"],
                        "ts": str(last.get("ts") or ""),
                        "entry": str(last.get("entry") or ""),
                        "content": before,
                    }
                    if before and last.get("how") in _HOW
                    else None,
                }
            )
        return out[:MAX_BOXES]

    def box(self, box_id: str) -> dict[str, Any]:
        """One container; ``LookupError`` when there is no such one."""
        found = next((b for b in self.boxes if b["id"] == box_id), None)
        if found is None:
            raise LookupError("Unknown container")
        return found

    def box_by_tag(self, tag: str) -> dict[str, Any] | None:
        """The container this NFC tag is on."""
        return next((b for b in self.boxes if tag and b["tag"] == tag), None)

    def save_box(self, box_id: str | None, name: str, place: str, tag: str) -> dict[str, Any]:
        """Add or change a container. ``ValueError``: no name, too many, or the name or the tag is taken."""
        name, tag = " ".join(name.split())[:MAX_BOX_NAME], tag.strip()[:200]
        box = self.box(box_id) if box_id else None
        others = [b for b in self.boxes if b is not box]
        if not name:
            raise ValueError("no_name")
        if any(b["name"].casefold() == name.casefold() for b in others):
            raise ValueError("name_taken")
        if tag and any(b["tag"] == tag for b in others):
            raise ValueError("tag_taken")
        if box is None:
            if len(self.boxes) >= MAX_BOXES:
                raise ValueError("too_many")
            box = {"id": uuid.uuid4().hex[:8], "content": None, "last": None}
            self.boxes.append(box)
        box.update(name=name, place=" ".join(place.split())[:MAX_BOX_PLACE], tag=tag)
        self._save(shelf=False)
        return box

    def delete_box(self, box_id: str) -> None:
        """Forget a container and what was in it."""
        self.boxes.remove(self.box(box_id))
        self._save(shelf=False)

    def fill_box(
        self,
        box_id: str,
        ids: list[str],
        shares: list[float],
        grams: float,
        *,
        key: str | None = None,
        booking: str = "",
        deducted: bool = False,
        replace: bool = False,
    ) -> dict[str, Any]:
        """Put a mix in. ``booking`` is its deduction in Larder, ``deducted`` one that Larder cannot take back.

        ``ValueError`` when something is in there already, unless it may be replaced.
        """
        box = self.box(box_id)
        old = box["content"]
        if old is not None and not replace:
            raise ValueError("full")
        saved = self.mixes.get(key or "") or self.mixes.get(mix_key(ids))
        if saved is not None and mix_key(saved["ids"]) != mix_key(ids):
            saved = None
        same = saved is not None and saved["shares"] and dict(zip(saved["ids"], saved["shares"], strict=True))
        if saved is None or saved["suggested"] or same != {i: round(s, 1) for i, s in zip(ids, shares, strict=True)}:
            known = entry_key(saved) if saved is not None else None
            total = None if saved is not None and saved["total_g"] else grams
            saved = self.save_mix(ids, shares=shares, total_g=total, key=known)
        now = dt_util.utcnow().isoformat()
        content = {"ids": ids, "shares": shares, "grams": grams, "key": entry_key(saved), "name": saved["name"]}
        box["last"] = {"how": "replaced", "ts": now, "entry": "", "content": old} if old else None
        box["content"] = self._clean_content({**content, "ts": now})
        self._claim(box["content"], booking, deducted)
        self._save(shelf=False)
        return box

    def book_box(self, box_id: str, booking: str = "", deducted: bool = False) -> dict[str, Any]:
        """What is in there was deducted now."""
        box = self.box(box_id)
        if box["content"] is None:
            raise ValueError("empty")
        self._claim(box["content"], booking, deducted)
        self._save(shelf=False)
        return box

    def _claim(self, content: dict[str, Any], booking_id: str, deducted: bool) -> None:
        """The deduction belongs to this container: it is no session until it is smoked."""
        booking = next((b for b in self.bookings if b["id"] == booking_id), None) if booking_id else None
        mix = self.mixes.get(content["key"])
        if booking is None:
            if deducted:
                content["booked"] = {"id": "", "grams": content["grams"], "cost": None, "undone": ""}
                if mix is not None:
                    self._smoked(mix, -1)
            return
        items = booking["items"]
        total = sum(i["grams"] for i in items)
        used = sum(b["content"]["booked"]["grams"] for b in self.boxes if self._booked_id(b) == booking_id)
        grams = min(content["grams"], round(total - used, 1))
        if grams <= 0:
            return
        cost = self.cost_of(items)
        cost = round(cost * grams / total, 2) if cost is not None else None
        content["booked"] = {"id": booking_id, "grams": grams, "cost": cost, "undone": ""}
        if booking["boxed"]:
            return
        booking["boxed"] = True
        if mix is None:
            return
        entry = next((e for e in mix["diary"] if e["booked"] and e["booked"]["id"] == booking_id), None)
        if entry is None:
            self._smoked(mix, -1)
        elif entry["ts"] < booking["ts"]:
            entry["booked"] = None  # an earlier session: the deduction was not for it
        elif self._entry_empty(entry):
            mix["diary"].remove(entry)
            self._smoked(mix, -1)

    @staticmethod
    def _booked_id(box: dict[str, Any]) -> str:
        return ((box["content"] or {}).get("booked") or {}).get("id") or ""

    def empty_box(self, box_id: str, smoked: bool) -> dict[str, Any]:
        """Take out what is in there. ``smoked`` writes it into the diary, with the day of now; nothing is deducted."""
        box = self.box(box_id)
        content = box["content"]
        if content is None:
            raise ValueError("empty")
        now = dt_util.utcnow().isoformat()
        box["last"] = {"how": "smoked" if smoked else "emptied", "ts": now, "entry": "", "content": content}
        box["content"] = None
        if smoked:
            mix = self.mixes.get(content["key"])
            if mix is None or mix_key(mix["ids"]) != mix_key(content["ids"]):
                mix = self.save_mix(content["ids"], shares=content["shares"], total_g=content["grams"])
                content["key"] = entry_key(mix)
            new = self._clean_diary([{"ts": now, "booked": content["booked"], "box": box["name"]}])[0]
            mix["diary"] = [*mix["diary"], new][-MAX_DIARY:]
            mix["ts"] = now
            self._smoked(mix)
            box["last"]["entry"] = now
        self._save(shelf=False)
        return box

    def undo_box(self, box_id: str) -> dict[str, Any]:
        """Emptied by mistake: it is in there again, and the diary entry goes."""
        box = self.box(box_id)
        last = self._undoable(box)
        if last is None:
            raise ValueError("nothing")
        box["content"], box["last"] = last["content"], None
        if last["entry"]:
            self.delete_diary(last["content"]["key"], last["entry"])
        self._save(shelf=False)
        return box

    @staticmethod
    def _undoable(box: dict[str, Any]) -> dict[str, Any] | None:
        """What was taken out last, as long as nothing else was put in since."""
        last = box["last"]
        limit = (dt_util.utcnow() - timedelta(hours=UNDO_HOURS)).isoformat()
        if last is None or last["ts"] < limit or (box["content"] is not None and last["how"] != "replaced"):
            return None
        return last

    def set_box_notify(self, on: bool) -> None:
        """Whether the phone that scanned a tag gets a message."""
        self.box_notify = on
        self._save(shelf=False)

    def recent_scan(self) -> str:
        """The container whose tag was scanned a moment ago: for a dashboard that opens because of it."""
        if self.scan is None or time.monotonic() - self.scan["at"] > SCAN_SECONDS:
            return ""
        return str(self.scan["box"])

    def names_of(self, ids: list[str]) -> str:
        """A mix without a name by its tobaccos."""
        return " + ".join(self._name_of(i) for i in ids)

    @staticmethod
    def local_day(ts: str) -> str:
        """The day of a saved time, as people write it."""
        when = dt_util.parse_datetime(ts)
        return f"{dt_util.as_local(when):%d.%m.}" if when else ""

    def boxes_json(self) -> list[dict[str, Any]]:
        """The containers for the dashboard, by name."""
        by_name = sorted(self.boxes, key=lambda b: [int(p) if p.isdigit() else p for p in self._parts(b["name"])])
        return [{**b, "last": self._undoable(b)} for b in by_name]

    @staticmethod
    def _parts(name: str) -> list[str]:
        """Text and numbers in turn, so "Box 10" comes after "Box 9"."""
        return re.split(r"(\d+)", name.casefold())

    def waiting_in_boxes(self) -> dict[str, int]:
        """Per mix the deductions that are still in a container: deducted, but not smoked."""
        found: dict[str, set[str]] = {}
        for box in self.boxes:
            if box["content"] and (bid := self._booked_id(box)):
                found.setdefault(box["content"]["key"], set()).add(bid)
        return {key: len(ids) for key, ids in found.items()}
