"""Signals inside the integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

_TARGETS: dict[str, list[Callable[..., Any]]] = {}


def async_dispatcher_connect(_hass: Any, signal: str, target: Callable[..., Any]) -> Callable[[], None]:
    _TARGETS.setdefault(signal, []).append(target)
    return lambda: _TARGETS[signal].remove(target)


def async_dispatcher_send(_hass: Any, signal: str, *args: Any) -> None:
    for target in list(_TARGETS.get(signal, ())):
        target(*args)
