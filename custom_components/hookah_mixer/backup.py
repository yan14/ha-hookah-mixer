"""Backup and restore: everything the user entered in one JSON file.

Not part of it: Larder's stock, open deductions (they only make sense in the Larder they came from),
the mix of the day and the list of generated mixes. Restoring replaces the data; the dashboard shows
first what the file holds and what is there now.
"""

from __future__ import annotations

from typing import Any

from homeassistant.util import dt as dt_util

from .store import HookahStore

FORMAT = "mixmaker-backup"
VERSION = 1


class BackupError(ValueError):
    """The file is no backup of Mixmaker, or it was written by a newer version."""


def counts(data: dict[str, Any]) -> dict[str, int | None]:
    """How much of everything is in there; ``None`` for what an older backup does not know."""
    return {
        "shelf": len(data["owned"]),
        "custom": len(data["custom"]),
        "overrides": len(data["overrides"]),
        "mixes": len(data["mixes"]),
        "collections": len(data["collections"]) if data["collections"] is not None else None,
        "bin": len(data["bin"]) if data["bin"] is not None else None,
        "diary": sum(len(m["diary"]) for m in data["mixes"]),
        "templates": len(data["templates"]),
        "guests": len(data["guests"]),
        "heads": len(data["heads"]),
        "bag": sum(data["bag"]["bowls"].values()) if data["bag"] is not None else None,
        "boxes": len(data["boxes"]) if data["boxes"] is not None else None,
        "ready": sum(1 for r in data["ready"] if r["content"]) if data["ready"] is not None else None,
        "menu": len(data["menu"]["items"]) if data["menu"] is not None else None,
        "tuning": sum(1 for e in data["tuning"].values() if e["level"]) if data["tuning"] is not None else None,
        "limit": int(any(data["limit"].values())) if data["limit"] is not None else None,
        "visit": len(data["visit"]["ids"]),
        "care": sum(1 for p in data["care"] if p["on"]) if data["care"] is not None else None,
        "supplies": len(data["supplies"]["items"]) if data["supplies"] is not None else None,
        "packs": len(data["own_stock"]["packs"]) if data["own_stock"] is not None else None,
        "plans": len(data["timer"]["plans"]) if data["timer"] is not None else None,
        "opinions": len(data["opinions"]) if data["opinions"] is not None else None,
        "blocked": len(data["blocked"]) if data["blocked"] is not None else None,
        "extras": len(data["extras"]),
        "events": len(data["events"]),
    }


def export(store: HookahStore, version: str) -> dict[str, Any]:
    """The content of a backup file."""
    return {
        "format": FORMAT,
        "version": VERSION,
        "app_version": version,
        "created": dt_util.utcnow().isoformat(),
        "data": store.user_data(),
    }


def read(raw: Any) -> dict[str, Any]:
    """The cleaned user data of a backup file; everything unusable is dropped."""
    if not isinstance(raw, dict) or raw.get("format") != FORMAT or not isinstance(raw.get("data"), dict):
        raise BackupError("This is not a Mixmaker backup")
    version = raw.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise BackupError("This is not a Mixmaker backup")
    if version > VERSION:
        raise BackupError("The backup was written by a newer version of Mixmaker")
    return HookahStore.clean_user_data(raw["data"])


def preview(store: HookahStore, raw: Any) -> dict[str, Any]:
    """What restoring would replace, without changing anything."""
    return {
        "created": str(raw.get("created") or "")[:40] if isinstance(raw, dict) else "",
        "app_version": str(raw.get("app_version") or "")[:20] if isinstance(raw, dict) else "",
        "file": counts(read(raw)),
        "now": counts(store.user_data()),
    }
