"""The version of the integration."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any


async def async_get_integration(_hass: Any, domain: str) -> SimpleNamespace:
    import custom_components

    manifest = Path(next(iter(custom_components.__path__))) / domain / "manifest.json"
    return SimpleNamespace(version=json.loads(manifest.read_text(encoding="utf-8"))["version"])
