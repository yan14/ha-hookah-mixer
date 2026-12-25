"""Time in the time zone of the visitor."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone, tzinfo

_zone: tzinfo = UTC


def set_offset(minutes: int) -> None:
    """Minutes east of UTC, as the browser says."""
    global _zone
    _zone = timezone(timedelta(minutes=minutes))


def get_default_time_zone() -> tzinfo:
    return _zone


def now() -> datetime:
    return datetime.now(_zone)


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """The same moment in UTC."""
    return value.astimezone(UTC)


def as_local(value: datetime) -> datetime:
    """The same moment in the time zone of the visitor."""
    return value.astimezone(get_default_time_zone())


def parse_datetime(value: str) -> datetime | None:
    """An ISO time, or nothing."""
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def utc_from_timestamp(value: float) -> datetime:
    """Seconds since 1970 as a time."""
    return datetime.fromtimestamp(value, UTC)
