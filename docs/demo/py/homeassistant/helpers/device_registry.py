"""The demo has no devices."""

from __future__ import annotations

from typing import Any


class DeviceRegistry:
    def async_get(self, _device_id: str) -> Any:
        return None


def async_get(_hass: Any) -> DeviceRegistry:
    return DeviceRegistry()
