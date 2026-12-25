"""No timers here: the dashboard asks when a step is due, and then the session moves on."""

from __future__ import annotations

from typing import Any


def async_track_point_in_utc_time(*_args: Any) -> None:
    return None
