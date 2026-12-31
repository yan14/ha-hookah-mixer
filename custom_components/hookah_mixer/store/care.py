"""Cleaning: what is due after how many sessions or days. Everything is off until it is switched on.

A session is a mix that was smoked. It is read from the diary every time, so correcting, deleting or taking back an
entry is right at once. What was only mixed and still waits does not count.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from .common import DIARY_DEVICES, DIARY_HEADS, MAX_DIARY, _number

MAX_CARE = 16
MAX_CARE_NAME = 40
MAX_CARE_DAYS = 365
MAX_CLEANED = 10  # how many cleanings are remembered, so undo has something to go back to
# what is there from the start, and which sessions count for it
PARTS = {"bowl": "", "hose": "", "base": "", "hmd": "device:hmd", "ehmd": "device:ehmd"}
COUNTS = ("", *(f"device:{d}" for d in DIARY_DEVICES), *(f"head:{h}" for h in DIARY_HEADS))
NAMES = {
    "de": {"bowl": "Kopf", "hose": "Schlauch", "base": "Bowl und Rauchsäule", "hmd": "HMD", "ehmd": "E-HMD"},
    "en": {"bowl": "Bowl", "hose": "Hose", "base": "Base and stem", "hmd": "HMD", "ehmd": "e-HMD"},
}


def part_name(part: dict[str, Any], lang: str) -> str:
    """The name you gave it, else the usual one."""
    return part["name"] or NAMES["de" if lang == "de" else "en"].get(part["id"], part["id"])


def _when(raw: Any) -> datetime | None:
    found = dt_util.parse_datetime(raw) if isinstance(raw, str) else None
    return found if found and found.tzinfo else None


class CareStore:
    """What wants to be cleaned."""

    @staticmethod
    def _clean_care(raw: Any) -> list[dict[str, Any]]:
        """The parts, the usual ones always among them."""

        def limit(value: Any, top: int) -> int | None:
            return int(value) if _number(value) and 1 <= value <= top else None

        out: list[dict[str, Any]] = []
        for p in raw if isinstance(raw, list) else ():
            pid = str(p.get("id") or "")[:20] if isinstance(p, dict) else ""
            name = " ".join(str(p.get("name") or "").split())[:MAX_CARE_NAME] if pid else ""
            if not pid or any(pid == x["id"] for x in out) or (not name and pid not in PARTS):
                continue
            log = p.get("log") if isinstance(p.get("log"), list) else []
            out.append(
                {
                    "id": pid,
                    "name": name,
                    "on": p.get("on") is True,
                    "sessions": limit(p.get("sessions"), MAX_DIARY),
                    "days": limit(p.get("days"), MAX_CARE_DAYS),
                    "counts": p["counts"] if p.get("counts") in COUNTS else PARTS.get(pid, ""),
                    "since": str(p["since"]) if _when(p.get("since")) else "",  # switched on, never cleaned yet
                    "log": sorted(str(x) for x in log if _when(x))[-MAX_CLEANED:],
                }
            )
        empty = {"name": "", "on": False, "sessions": None, "days": None, "since": "", "log": []}
        own = [p for p in out if p["id"] not in PARTS][: MAX_CARE - len(PARTS)]
        usual = [
            next((p for p in out if p["id"] == i), {**empty, "id": i, "counts": c, "log": []}) for i, c in PARTS.items()
        ]
        return [*usual, *own]

    def _taken_back(self, entry: dict[str, Any]) -> bool:
        """Only deducted, and all of it was taken back: that was no session."""
        back = (entry["booked"] or {}).get("undone") == "all" and self._entry_empty(entry)
        return back and not entry["box"] and not entry["later"]

    def _smoked_at(self) -> list[tuple[datetime, str, str]]:
        """Every session: when, on what it was heated and in which head, the oldest first."""
        out = []
        for key, mix in self.mixes.items():
            noted = []
            for e in mix["diary"]:
                if (when := _when(e["ts"])) is None:
                    continue
                noted.append(when)
                if not self._taken_back(e):
                    out.append((when, e["setup"]["device"], e["setup"]["head"]))
            for b in self.bookings:  # deducted, but nothing was written down about it
                if b["key"] != key or b["boxed"] or (when := _when(b["ts"])) is None:
                    continue
                if not any(timedelta(hours=-6) < n - when < timedelta(days=1) for n in noted):
                    out.append((when, "", ""))
        return sorted(out)

    def care_json(self) -> list[dict[str, Any]]:
        """The parts with what was counted since the last cleaning, and since when they are due."""
        smoked, now = self._smoked_at() if any(p["on"] for p in self.care) else [], dt_util.now()
        out = []
        for p in self.care:
            start = _when(p["log"][-1] if p["log"] else p["since"])
            kind, _, wanted = p["counts"].partition(":")
            times = [
                when
                for when, device, head in smoked
                if start and when > start and (not kind or (device if kind == "device" else head) in ("", wanted))
            ]
            due = []
            if p["on"] and times and start:  # what was not used does not get dirty
                if p["sessions"] and len(times) >= p["sessions"]:
                    due.append(dt_util.as_local(times[p["sessions"] - 1]).date())
                if p["days"]:
                    first = dt_util.as_local(start).date() + timedelta(days=p["days"])
                    due.append(max(first, dt_util.as_local(times[0]).date()))
            due_on = min(due, default=None)
            is_due = due_on is not None and due_on <= now.date()
            out.append(
                {
                    **{k: p[k] for k in ("id", "name", "on", "sessions", "days", "counts")},
                    "own": p["id"] not in PARTS,
                    "last": p["log"][-1] if p["log"] else "",
                    "since": p["since"],
                    "count": len(times),
                    "since_days": max(0, (now.date() - dt_util.as_local(start).date()).days) if start else 0,
                    "due": is_due,
                    "due_days": max(0, (now.date() - due_on).days) if is_due and due_on else 0,
                }
            )
        return out

    def _part(self, part_id: str) -> dict[str, Any]:
        found = next((p for p in self.care if p["id"] == part_id), None)
        if found is None:
            raise LookupError(part_id)
        return found

    def save_care(self, part_id: str | None, **change: Any) -> dict[str, Any]:
        """Change a part or add an own one. ``LookupError``: unknown, ``ValueError``: no name or too many."""
        if part_id is None:
            if len(self.care) >= MAX_CARE:
                raise ValueError("Too many parts")
            part_id = uuid.uuid4().hex[:8]
            old: dict[str, Any] = {"id": part_id}
        else:
            old = self._part(part_id)
        new = {**old, **change}
        if part_id not in PARTS and not str(new.get("name") or "").strip():
            raise ValueError("The part needs a name")
        if new.get("on") and not old.get("on") and not new.get("log"):
            new["since"] = dt_util.utcnow().isoformat()  # what was smoked before nobody asked about
        rows = [new if p["id"] == part_id else p for p in self.care]
        self.care = self._clean_care(rows if old in self.care else [*rows, new])
        self._save(shelf=False)
        return self._part(part_id)

    def delete_care(self, part_id: str) -> None:
        """Remove an own part; the usual ones can only be switched off."""
        if part_id in PARTS:
            raise ValueError("This part can only be switched off")
        self._part(part_id)
        self.care = [p for p in self.care if p["id"] != part_id]
        self._save(shelf=False)

    def cleaned(self, part_ids: list[str]) -> None:
        """These were cleaned just now."""
        now = dt_util.utcnow().isoformat()
        for part in [self._part(i) for i in dict.fromkeys(part_ids)]:
            part["log"] = [*part["log"], now][-MAX_CLEANED:]
        self._save(shelf=False)

    def not_cleaned(self, part_ids: list[str]) -> None:
        """Take the last cleaning of these back."""
        for part in [self._part(i) for i in dict.fromkeys(part_ids)]:
            part["log"] = part["log"][:-1]
        self._save(shelf=False)
