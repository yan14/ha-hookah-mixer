"""Validators."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol


def entity_id(value: Any) -> str:
    text = str(value).lower()
    if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", text):
        raise vol.Invalid("not an entity id")
    return text
