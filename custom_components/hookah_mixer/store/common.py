"""Limits and small helpers of the saved data."""

from __future__ import annotations

from math import isfinite
from typing import Any

STORAGE_VERSION = 1
STORAGE_KEY = "hookah_mixer"
MAX_RECENT = 20
MAX_MIXES = 100  # above that the oldest suggestions drop out
MAX_KEPT = 1000  # what the user kept only goes when an automation saves mixes without end
MAX_NAME = 60
MAX_NOTE = 300
MAX_HEADS = 12
MAX_HEAD_NAME = 40
MAX_HEAD_COUNT = 10
MAX_COLLECTIONS = 30
MAX_COLLECTION_NAME = 40
BIN_DAYS = 30  # so long a deleted mix can come back
MAX_BIN = 200
MAX_EVENTS = 2000
MAX_EVENTS_PER_TOBACCO = 40
MAX_DIARY = 30  # diary entries per mix
SAME_SESSION_H = 6  # a deduction this soon after an entry belongs to it
MAX_DIARY_TEXT = 60
MAX_DIARY_DESC = 80
MAX_STEPS = 6  # temperature steps per phase of an e-HMD
DIARY_DEVICES = ("hmd", "chimney", "foil", "ehmd")
DIARY_HEADS = ("phunnel", "vortex", "multi", "xkah", "other")
MAX_DIARY_RESULT = 200
EVENT_KINDS = ("added", "removed", "used_up", "stock_in", "stock_out", "opened", "taken", "undone", "put_away")
MAX_BOOKINGS = 50
BOOKING_DAYS = 30  # as long as Larder can take a booking back
MAX_EANS = 5000
MAX_LARDER_NAMES = 2000
MAX_CODES = 10000  # barcodes of a list that was read in
MAX_TEMPLATES = 20
MAX_TEMPLATE_NAME = 40
MAX_GUESTS = 30
MAX_GUEST_NAME = 40
MAX_BOXES = 60  # containers for finished pods
MAX_BOX_NAME = 40
MAX_BOX_PLACE = 80
MAX_TASTES = 20  # flavours of a session
TIP_DEVICES = ("xkah_lite", "xkah_pro", "volta", "enso", "shii", "ehmd", "coal")  # tips-table.js has the numbers
MAX_MENU = 12  # mixes on the menu for guests
MAX_MENU_NAME = 40
MAX_WISHED = 60
MAX_READY = 30  # mixed, not smoked yet
MAX_PACKS = 2000  # own packs, without Larder
MAX_PACK_G = 5000
MAX_LOG = 3000  # what was taken out of them
MAX_PRICES = 2000
MAX_PLACE = 40
MAX_BLOCKED = 500  # mixes and pairs that are not suggested again
MAX_VARIANTS = 9  # with the same tobaccos, next to the original
DEFAULT_LOW_G = 20.0  # below this a tobacco counts as almost empty
DEFAULT_PACK_G = 200.0  # a full pack when nobody knows its size (only for the rings on the shelf)
MIXER_VIEWS = ("smoke", "bowl")  # how the panel draws a mix


def _number(value: Any) -> bool:
    """A finite number (JSON files may hold NaN or Infinity)."""
    return isinstance(value, int | float) and not isinstance(value, bool) and isfinite(value)


def mix_key(ids: list[str]) -> str:
    """The same tobaccos in any order are the same mix."""
    return "|".join(sorted(str(i) for i in ids))


def entry_key(entry: dict[str, Any]) -> str:
    """The key of a saved mix: a variation with the same tobaccos has a number at the end."""
    return mix_key(entry["ids"]) + (f"#{entry['variant']}" if entry.get("variant") else "")


def _new_entry(ids: list[str]) -> dict[str, Any]:
    return {
        "ids": [str(i) for i in ids],
        "shares": None,
        "total_g": None,
        "rating": 0,
        "favorite": False,
        "ts": "",
        "mixed_ts": "",
        "count": 0,
        "saved": True,
        "suggested": False,  # made by mix and match, nobody kept it yet
        "name": "",
        "note": "",
        "diary": [],
        "variant": 0,
        "of": "",
        "sets": [],  # the collections it is in
    }
