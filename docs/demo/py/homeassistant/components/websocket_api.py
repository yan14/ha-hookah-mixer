"""Commands of the dashboard, called directly instead of over a WebSocket."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

ERR_INVALID_FORMAT = "invalid_format"
ERR_NOT_FOUND = "not_found"
ERR_NOT_SUPPORTED = "not_supported"
ERR_UNKNOWN_ERROR = "unknown_error"

COMMANDS: dict[str, tuple[Callable[..., Any], vol.Schema]] = {}


class ActiveConnection:
    """Collects the answer to one command; events go to ``push``."""

    def __init__(self, push: Callable[[int, Any], None]) -> None:
        self.subscriptions: dict[int, Callable[[], None]] = {}
        self.answers: dict[int, dict[str, Any]] = {}
        self._push = push

    def send_result(self, msg_id: int, result: Any = None) -> None:
        self.answers[msg_id] = {"ok": True, "result": result}

    def send_error(self, msg_id: int, code: str, message: str) -> None:
        self.answers[msg_id] = {"ok": False, "code": code, "message": message}

    def send_event(self, msg_id: int, event: Any = None) -> None:
        self._push(msg_id, event)

    def context(self, _msg: dict[str, Any]) -> None:
        return None


def websocket_command(schema: dict[Any, Any]) -> Callable[..., Any]:
    """Remember name and schema of a command."""

    def decorate(func: Callable[..., Any]) -> Callable[..., Any]:
        func.demo_name = schema["type"]
        func.demo_schema = vol.Schema({**schema, vol.Required("type"): str, vol.Required("id"): int})
        return func

    return decorate


def require_admin(func: Callable[..., Any]) -> Callable[..., Any]:
    return func


def async_response(func: Callable[..., Any]) -> Callable[..., Any]:
    return func


def async_register_command(_hass: Any, handler: Callable[..., Any]) -> None:
    COMMANDS[handler.demo_name] = (handler, handler.demo_schema)
