"""What happened: the history of the tobaccos and the deductions in Larder."""

from __future__ import annotations

from datetime import timedelta
import time
from typing import Any

from homeassistant.util import dt as dt_util

from ..engine import place_key
from .common import EVENT_KINDS

MOVED_SECONDS = 120  # the stock is read again some seconds after Larder said it


class EventStore:
    """History and deductions."""

    def add_booking(
        self, key: str, items: list[dict[str, Any]], fresh: bool = False, boxed: bool = False
    ) -> dict[str, Any] | None:
        """Remember what a deduction booked; only what Larder can take back is worth it.

        ``fresh``: only the deduction made it a mix of "My mixes". ``boxed``: it is for a container.
        """
        items = [i for i in items if i.get("undo_id")]
        if not items:
            return None
        now = dt_util.utcnow()
        booking = {
            "id": f"{int(now.timestamp() * 1000):x}",
            "ts": now.isoformat(),
            "key": key,
            "items": items,
            "fresh": fresh,
            "boxed": boxed,
        }
        self.bookings = self._clean_bookings([*self.bookings, booking])
        self._save(shelf=False)
        return booking

    def drop_undone(self, undo_ids: set[str]) -> None:
        """These were taken back, here or in Larder. A diary entry of the deduction stays, but says so."""
        kept = []
        for b in self.bookings:
            items = [i for i in b["items"] if i["undo_id"] not in undo_ids]
            if items:
                kept.append(b if len(items) == len(b["items"]) else {**b, "items": items})
            if not items and (mix := self.mixes.get(b["key"])):
                written = any(
                    e["booked"] and e["booked"]["id"] == b["id"] and not self._entry_empty(e) for e in mix["diary"]
                )
                if not written and not b["boxed"]:
                    self._smoked(mix, -1)
            if len(items) < len(b["items"]):
                for box in self.boxes:  # it is in there still, but no longer deducted
                    if self._booked_id(box) == b["id"]:
                        box["content"]["booked"] = None
                for e in (self.mixes.get(b["key"]) or {}).get("diary", ()):
                    if e["booked"] and e["booked"]["id"] == b["id"]:
                        e["booked"]["undone"] = "part" if items else "all"
            if not items and b["fresh"]:
                self._back_to_suggested(b)
        if kept != self.bookings:
            self.bookings = kept
            self._save(shelf=False)

    def _back_to_suggested(self, booking: dict[str, Any]) -> None:
        """The deduction was all that made it a saved mix: without it, it is a suggestion again."""
        mix = self.mixes.get(booking["key"])
        if mix is None or mix["count"] or any(mix[f] for f in ("rating", "favorite", "name", "note", "of")):
            return
        rest = [
            e for e in mix["diary"] if not (e["booked"] and e["booked"]["id"] == booking["id"] and self._entry_empty(e))
        ]
        if not rest and not any(m["of"] == booking["key"] for m in self.mixes.values()):
            mix.update(diary=[], suggested=True, mixed_ts="")

    def bookings_json(self) -> list[dict[str, Any]]:
        """The deductions that can still be undone, newest first (empty if Larder cannot undo)."""
        if not self.larder_can("undo"):
            return []
        self.bookings = self._clean_bookings(self.bookings)
        return [
            {**b, "items": [{"id": i["id"], "grams": i["grams"]} for i in b["items"]]} for b in reversed(self.bookings)
        ]

    # ---- event log ----
    def logged_lately(self, kinds: tuple[str, ...], tobacco_id_: str, seconds: int) -> bool:
        """True if one of these events was noted for the tobacco just now."""
        cutoff = (dt_util.utcnow() - timedelta(seconds=seconds)).isoformat(timespec="seconds")
        return any(
            e["id"] == tobacco_id_ and e["kind"] in kinds and e["ts"] >= cutoff for e in reversed(self.events[-50:])
        )

    def larder_event(self, data: dict[str, Any]) -> None:
        """Note a change that was made in Larder itself (event ``larder_stock_changed``, 7.16)."""
        reason, undo_id = data.get("reason"), data.get("undo_id")
        moved = str(undo_id or "") in self.moved_ids
        if reason == "moved" or moved:
            self._note_moved(data)
            return
        if reason == "undo":
            self.drop_undone({str(undo_id)} if undo_id else set())
        if self.booking or not self.larder_active():
            return  # our own booking: noted where it was made
        selected = self.selected_places()
        area = str(data.get("area_id") or "")
        if selected and not selected & {area, place_key(area, str(data.get("compartment") or ""))}:
            return
        kind = {"put_away": "put_away", "opened": "opened", "undo": "undone", "take": "taken"}.get(str(reason))
        if kind == "taken" and data.get("outcome") != "thrown":
            before, after = data.get("packs_before"), data.get("packs_after")
            if isinstance(before, int) and isinstance(after, int) and after < before:
                kind = "used_up"
        tid = self.tobacco_of(
            str(data.get("device_id") or ""), str(data.get("product") or ""), str(data.get("brand") or "")
        )
        if kind and tid and not self.logged_lately((kind,), tid, 10):
            self.log_event(kind, [tid])

    def _note_moved(self, data: dict[str, Any]) -> None:
        """From a pack into a tin of Larder, or back: nothing was smoked and nothing is new."""
        tid = self.tobacco_of(
            str(data.get("device_id") or ""), str(data.get("product") or ""), str(data.get("brand") or "")
        )
        self.note_moved(tid, str(data.get("undo_id") or ""))

    def note_moved(self, tobacco_id_: str | None, undo_id: str) -> None:
        """Remember it for a moment, until the stock was read again; the id as long as it may be taken back."""
        if undo_id:
            self.moved_ids.add(undo_id)
        if tobacco_id_:
            self.moved_at[tobacco_id_] = time.monotonic()

    def _moved_lately(self, tobacco_id_: str) -> bool:
        return time.monotonic() - self.moved_at.get(tobacco_id_, -MOVED_SECONDS) < MOVED_SECONDS

    def log_event(self, kind: str, ids: list[str], labels: dict[str, str] | None = None) -> None:
        """Note what happened to tobaccos (from now on only; what happens in Larder alone is unknown)."""
        if kind not in EVENT_KINDS or not ids:
            return
        names = labels or {}
        now = dt_util.utcnow().isoformat(timespec="seconds")
        for tobacco_id_ in ids:
            label = names.get(tobacco_id_) or self._name_of(tobacco_id_)
            self.events.append({"ts": now, "kind": kind, "id": tobacco_id_, "label": label[:80]})
        self.events = self._trim_events(self.events)
        self._save(shelf=False)

    def events_for(self, tobacco_id_: str | None = None, limit: int = 200) -> list[dict[str, str]]:
        """The newest events first, for one tobacco or for all."""
        found = [e for e in reversed(self.events) if tobacco_id_ is None or e["id"] == tobacco_id_]
        return found[:limit]
