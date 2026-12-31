"""How guests liked a session: one answer after the other on this device, without names."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine.learn import SAID
from .common import _store

SESSION = {
    vol.Required("key"): vol.All(str, vol.Length(max=1000)),
    vol.Required("ts"): vol.All(str, vol.Length(max=40)),
}


def _answer(connection: websocket_api.ActiveConnection, msg: dict[str, Any], act: Callable[[], Any]) -> None:
    try:
        before = act()
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown session")
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], {"before": before})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/guest_said",
        **SESSION,
        vol.Required("stars"): vol.All(int, vol.Range(min=1, max=5)),
        vol.Optional("said", default=list): vol.All([vol.In(SAID)], vol.Unique()),
    }
)
@websocket_api.require_admin
@callback
def ws_guest_said(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A guest gave stars; nobody writes down who."""
    _answer(connection, msg, lambda: _store(hass).guest_said(msg["key"], msg["ts"], msg["stars"], msg["said"]))


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/guests_set", **SESSION, vol.Required("answers"): vol.Any(None, dict)}
)
@websocket_api.require_admin
@callback
def ws_guests_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete the answers of a session, or put them back."""
    _answer(connection, msg, lambda: _store(hass).set_answers(msg["key"], msg["ts"], msg["answers"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/guests_count", vol.Required("on"): bool})
@websocket_api.require_admin
@callback
def ws_guests_count(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Whether suggestions follow the stars of guests where you gave none."""
    store = _store(hass)
    store.guests_count = msg["on"]
    store._save(notify=False, shelf=False)
    connection.send_result(msg["id"], {"guests_count": store.guests_count})
