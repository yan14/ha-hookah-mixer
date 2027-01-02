"""The user's own limit: sessions per week, or a break until a day. Off until the user sets one.

It counts and says so, nothing else: nothing is locked, and there are no points, praise, blame or advice.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .common import _number

MAX_PER_WEEK = 50
STATES = ["free", "reached", "break"]


class LimitStore:
    """Sessions per week and the last day of a break; both may be missing."""

    @staticmethod
    def _clean_limit(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, dict) else {}
        n = raw.get("sessions")
        try:
            until = date.fromisoformat(str(raw.get("until") or ""))
        except ValueError:
            until = None
        return {
            "sessions": int(n) if _number(n) and 1 <= n <= MAX_PER_WEEK else None,
            "until": until.isoformat() if until else "",
        }

    def _break_until(self) -> str:
        """The last day of a break that is not over."""
        until = self.limit["until"]
        return until if until and until >= dt_util.now().date().isoformat() else ""

    @property
    def limited(self) -> bool:
        """Something is set."""
        return bool(self.limit["sessions"] or self._break_until())

    def _this_week(self) -> int:
        """Sessions since Monday, by the same rule as the reminders to clean."""
        today = dt_util.now().date()
        monday = today - timedelta(days=today.weekday())
        return sum(dt_util.as_local(when).date() >= monday for when, _, _ in self._smoked_at())

    def limit_state(self) -> str:
        """``break``, ``reached`` or ``free``."""
        if self._break_until():
            return "break"
        most = self.limit["sessions"]
        return "reached" if most and self._this_week() >= most else "free"

    def limit_json(self) -> dict[str, Any]:
        """For the dashboard. Nothing is counted while no number is set."""
        most = self.limit["sessions"]
        return {
            "sessions": most,
            "until": self._break_until(),
            "count": self._this_week() if most else 0,
            "state": self.limit_state(),
        }

    def set_limit(self, sessions: int | None, until: date | None) -> None:
        """Set both; ``ValueError`` when the break would be over already."""
        if until and until < dt_util.now().date():
            raise ValueError("This day is over")
        self.limit = self._clean_limit({"sessions": sessions, "until": until.isoformat() if until else ""})
        self._save(shelf=False)
