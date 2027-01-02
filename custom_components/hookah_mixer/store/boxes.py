"""Containers for what is mixed already: a finished pod, or mixed tobacco for later."""

from __future__ import annotations

from datetime import timedelta
import re
import time
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from .common import MAX_BOX_NAME, MAX_BOX_PLACE, MAX_BOXES, MAX_DIARY, MAX_NAME, MAX_READY, _number, entry_key, mix_key

SCAN_SECONDS = 45
UNDO_HOURS = 24  # so long emptying a container can be taken back
LABEL_TAG = "mixmaker-"  # the id of a container after this is what the QR code on its label says
MAX_REST_H = 24 * 90
REST_G = 0.5  # what is left of a ready mix below this is nothing
_HOW = ("smoked", "emptied", "replaced", "bowl")  # "bowl": one of several, the others are still in there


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
            # a batch for several bowls, and how long it shall rest; new in 1.42
            "bowl": round(float(raw["bowl"]), 1) if _number(raw.get("bowl")) and 0.5 <= raw["bowl"] <= 500 else None,
            "rest": str(raw["rest"]) if dt_util.parse_datetime(str(raw.get("rest") or "")) else "",
            "rested": raw.get("rested") is True,
            "tell": raw.get("tell") is True,
            "brought": [str(i) for i in raw["brought"]][:6] if isinstance(raw.get("brought"), list) else [],
        }

    @classmethod
    def _clean_boxes(cls, raw: Any, names: bool = True) -> list[dict[str, Any]]:
        """Containers; without ``names`` the mixes that are ready and in none."""
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            bid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_BOX_NAME]
            if not re.fullmatch(r"[0-9a-z]{1,20}", bid) or bool(name) != names or any(b["id"] == bid for b in out):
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
                        "ready": last.get("ready") is True,
                    }
                    if before and last.get("how") in _HOW
                    else None,
                }
            )
        return [b for b in out if names or b["content"] or b["last"]][: MAX_BOXES if names else 2 * MAX_READY]

    def held(self) -> list[dict[str, Any]]:
        """Everything a finished mix can be in: the containers, and the ready mixes, which are in none."""
        return [*self.boxes, *self.ready]

    def box(self, box_id: str) -> dict[str, Any]:
        """One container or one mix that is ready; ``LookupError`` when there is no such one."""
        found = next((b for b in self.held() if b["id"] == box_id), None)
        if found is None:
            raise LookupError("Unknown container")
        return found

    def box_by_tag(self, tag: str) -> dict[str, Any] | None:
        """The container this NFC tag is on."""
        printed = tag.removeprefix(LABEL_TAG) if tag.startswith(LABEL_TAG) else None  # the QR code of its label
        return next((b for b in self.boxes if tag and (b["tag"] == tag or b["id"] == printed)), None)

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
        content = self._mixed(ids, shares, grams, key)
        now = content["ts"]
        box["last"] = {"how": "replaced", "ts": now, "entry": "", "content": old, "ready": False} if old else None
        box["content"] = content
        self._claim(content, booking, deducted)
        self._save(shelf=False)
        return box

    def add_ready(
        self,
        ids: list[str],
        shares: list[float],
        grams: float,
        key: str = "",
        booking: str = "",
        deducted: bool = False,
        batch: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """A mix is made and will be smoked later. The same mix can be there several times.

        ``batch``: for several bowls, see ``set_batch``.
        """
        self._tidy_ready()
        if sum(1 for r in self.ready if r["content"]) >= MAX_READY:
            raise ValueError("too_many_ready")
        content = self._mixed(ids, shares, grams, key, (batch or {}).get("bowl"))
        self._as_batch(content, **(batch or {}))
        item = {"id": f"r{uuid.uuid4().hex[:9]}", "name": "", "place": "", "tag": "", "content": content, "last": None}
        self.ready.append(item)
        self._claim(content, booking, deducted)
        self._save(shelf=False)
        return item

    def _tidy_ready(self) -> None:
        """Smoked or taken out, and too long ago to take that back."""
        self.ready = [r for r in self.ready if r["content"] or self._undoable(r)]

    def ready_of(self, booking_id: str) -> list[str]:
        """The ready mixes this deduction was made for."""
        return [r["id"] for r in self.ready if self._booked_id(r) == booking_id]

    def drop_ready(self, ready_ids: list[str]) -> None:
        """Mixing was taken back: these were never there."""
        self.ready = [r for r in self.ready if r["id"] not in ready_ids]
        self._save(shelf=False)

    def ready_to_box(self, ready_id: str, box_id: str, grams: float, replace: bool = False) -> dict[str, Any]:
        """A ready mix or a part of it goes into a container; what was deducted goes along."""
        item, box = self.box(ready_id), self.box(box_id)
        content, old = item["content"], box["content"]
        if content is None or item not in self.ready or box not in self.boxes:
            raise ValueError("empty")
        if old is not None and not replace:
            raise ValueError("full")
        rest = round(content["grams"] - grams, 1)
        part = {**content, "grams": round(min(grams, content["grams"]), 1)}
        if rest > REST_G:
            part["booked"], content["booked"] = self._split_booked(content, part["grams"])
        now = dt_util.utcnow().isoformat()
        box["last"] = {"how": "replaced", "ts": now, "entry": "", "content": old, "ready": True} if old else None
        box["content"] = self._clean_content(part)
        if rest > REST_G:
            content["grams"] = rest
        else:
            self.ready.remove(item)
        self._save(shelf=False)
        return box

    @staticmethod
    def _split_booked(content: dict[str, Any], grams: float) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """What was deducted, for so many grams of the content and for the rest."""
        booked = content["booked"]
        if booked is None:
            return None, None
        gone = round(booked["grams"] * grams / content["grams"], 1)
        cost = booked["cost"]
        paid = round(cost * grams / content["grams"], 2) if cost is not None else None
        left = round(cost - paid, 2) if cost is not None and paid is not None else None
        rest = {**booked, "grams": round(booked["grams"] - gone, 1), "cost": left}
        return {**booked, "grams": gone, "cost": paid}, rest

    # ---- a batch for several bowls ----
    @staticmethod
    def _as_batch(
        content: dict[str, Any], bowl: float | None = None, rest_h: float | None = None, tell: bool = False
    ) -> None:
        content["bowl"] = round(bowl, 1) if bowl else None
        until = dt_util.utcnow() + timedelta(hours=min(rest_h, MAX_REST_H)) if rest_h else None
        content.update(rest=until.isoformat() if until else "", rested=False, tell=bool(tell and until))

    def set_batch(self, box_id: str, bowl: float | None, rest_h: float | None, tell: bool) -> dict[str, Any]:
        """Say how much a bowl is, and how long it shall rest from now on (``None``: leave the rest, 0: none)."""
        box = self.box(box_id)
        content = box["content"]
        if content is None:
            raise ValueError("empty")
        if rest_h is None:
            content["bowl"] = round(bowl, 1) if bowl else None
            content["tell"] = bool(tell and content["rest"])
        else:
            self._as_batch(content, bowl, rest_h, tell)
        self._save(shelf=False)
        return box

    def next_rest(self) -> str:
        """When the next one is done resting."""
        return min(
            (c["rest"] for b in self.held() if (c := b["content"]) and c["rest"] and not c["rested"]), default=""
        )

    def rested(self) -> list[dict[str, Any]]:
        """What is done resting since the last time this was asked."""
        now, out = dt_util.utcnow(), []
        for box in self.held():
            content = box["content"]
            when = dt_util.parse_datetime(content["rest"]) if content and content["rest"] else None
            if when is not None and not content["rested"] and when <= now:
                content["rested"] = True
                out.append(box)
        if out:
            self._save(shelf=False)
        return out

    def in_jars(self, key: str) -> float:
        """How many grams of a saved mix are made already."""
        return round(sum(c["grams"] for b in self.held() if (c := b["content"]) and c["key"] == key), 1)

    def _mixed(
        self, ids: list[str], shares: list[float], grams: float, key: str | None, bowl: float | None = None
    ) -> dict[str, Any]:
        """The content for a mix of now; the mix is saved for it, with the grams of one ``bowl``."""
        saved = self.mixes.get(key or "") or self.mixes.get(mix_key(ids))
        if saved is not None and mix_key(saved["ids"]) != mix_key(ids):
            saved = None
        same = saved is not None and saved["shares"] and dict(zip(saved["ids"], saved["shares"], strict=True))
        if saved is None or saved["suggested"] or same != {i: round(s, 1) for i, s in zip(ids, shares, strict=True)}:
            known = entry_key(saved) if saved is not None else None
            total = None if saved is not None and saved["total_g"] else bowl or grams
            saved = self.save_mix(ids, shares=shares, total_g=total, key=known)
        now = dt_util.utcnow().isoformat()
        content = {"ids": ids, "shares": shares, "grams": grams, "key": entry_key(saved), "name": saved["name"]}
        return self._clean_content({**content, "ts": now, "brought": self.brought_in(ids)})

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
        used = sum(b["content"]["booked"]["grams"] for b in self.held() if self._booked_id(b) == booking_id)
        used += sum(  # smoked out of a container or a batch already
            e["booked"]["grams"]
            for e in (mix or {"diary": []})["diary"]
            if e["later"] and e["booked"] and e["booked"]["id"] == booking_id
        )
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
        elif self._unwritten(entry):
            mix["diary"].remove(entry)
            self._smoked(mix, -1)

    @staticmethod
    def _booked_id(box: dict[str, Any]) -> str:
        return ((box["content"] or {}).get("booked") or {}).get("id") or ""

    def empty_box(
        self, box_id: str, smoked: bool, when: float | None = None, grams: float | None = None
    ) -> dict[str, Any]:
        """Take out what is in there. ``smoked`` writes it into the diary, with the time of now or ``when``.

        Nothing is deducted. Of a batch only one bowl is smoked, or so many ``grams``; the rest stays.
        """
        box = self.box(box_id)
        content = box["content"]
        if content is None:
            raise ValueError("empty")
        now = dt_util.utcnow().isoformat()
        part = (grams or content["bowl"] or content["grams"]) if smoked else content["grams"]
        rest = round(content["grams"] - part, 1)
        if rest > REST_G:
            jar, content = content, self._clean_content({**content, "grams": part})
            content["booked"], jar["booked"] = self._split_booked(jar, part)
            jar["grams"] = rest
        else:
            box["content"] = None
        how = "bowl" if box["content"] else "smoked" if smoked else "emptied"
        box["last"] = {"how": how, "ts": now, "entry": "", "content": content, "ready": False}
        if smoked:
            mix = self.mixes.get(content["key"])
            if mix is None or mix_key(mix["ids"]) != mix_key(content["ids"]):
                mix = self.save_mix(content["ids"], shares=content["shares"], total_g=content["grams"])
                content["key"] = entry_key(mix)
            entry = (dt_util.utc_from_timestamp(when) if when else dt_util.utcnow()).isoformat()
            had = {"shares": dict(zip(content["ids"], content["shares"], strict=True)), "brought": content["brought"]}
            new = self._clean_diary(
                [{"ts": entry, "booked": content["booked"], "box": box["name"], "later": True} | had]
            )[0]
            mix["diary"] = sorted([*mix["diary"], new], key=lambda e: e["ts"])[-MAX_DIARY:]
            mix["ts"] = now
            self._smoked(mix)
            box["last"]["entry"] = entry
        self._save(shelf=False)
        return box

    def undo_box(self, box_id: str) -> dict[str, Any]:
        """Emptied by mistake: it is in there again, and the diary entry goes."""
        box = self.box(box_id)
        last = self._undoable(box)
        if last is None:
            raise ValueError("nothing")
        if last["ready"] and box["content"]:  # what was put in came from the ready mixes and goes back there
            self.ready.append(
                {**box, "id": f"r{uuid.uuid4().hex[:9]}", "name": "", "place": "", "tag": "", "last": None}
            )
        if last["how"] == "bowl":
            jar, back = box["content"], last["content"]["booked"]
            jar["grams"] = round(jar["grams"] + last["content"]["grams"], 1)
            if back and jar["booked"] and back["id"] == jar["booked"]["id"]:
                known = jar["booked"]["cost"] is not None and back["cost"] is not None
                jar["booked"]["grams"] = round(jar["booked"]["grams"] + back["grams"], 1)
                jar["booked"]["cost"] = round(jar["booked"]["cost"] + back["cost"], 2) if known else None
        else:
            box["content"] = last["content"]
        box["last"] = None
        if last["entry"]:
            self.delete_diary(last["content"]["key"], last["entry"])
        self._save(shelf=False)
        return box

    @staticmethod
    def _undoable(box: dict[str, Any]) -> dict[str, Any] | None:
        """What was taken out last, as long as nothing else was put in since."""
        last = box["last"]
        limit = (dt_util.utcnow() - timedelta(hours=UNDO_HOURS)).isoformat()
        if last is None or last["ts"] < limit:
            return None
        if last["how"] == "bowl":  # the others have to be in there still
            return last if box["content"] is not None else None
        if box["content"] is not None and last["how"] != "replaced":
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

    def ready_json(self) -> list[dict[str, Any]]:
        """The mixes that wait to be smoked, the oldest first, and those that can still be brought back."""
        items = [{**r, "last": self._undoable(r)} for r in self.ready]
        return sorted((r for r in items if r["content"] or r["last"]), key=lambda r: (r["content"] or r["last"])["ts"])

    @staticmethod
    def _parts(name: str) -> list[str]:
        """Text and numbers in turn, so "Box 10" comes after "Box 9"."""
        return re.split(r"(\d+)", name.casefold())

    def waiting_in_boxes(self) -> dict[str, int]:
        """Per mix the deductions that are still in a container: deducted, but not smoked."""
        found: dict[str, set[str]] = {}
        for box in self.held():
            if box["content"] and (bid := self._booked_id(box)):
                found.setdefault(box["content"]["key"], set()).add(bid)
        return {key: len(ids) for key, ids in found.items()}
