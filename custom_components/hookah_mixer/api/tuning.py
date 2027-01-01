"""Corrections of the estimates, from the diary: look at them, take them or not, take them back."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from .common import _store


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tuning"})
@websocket_api.require_admin
@callback
def ws_tuning(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What the diary speaks for. Changes nothing."""
    connection.send_result(msg["id"], {"tuning": _store(hass).tuning_json()})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/tuning_decide", vol.Required("note"): str, vol.Required("accept"): bool}
)
@websocket_api.require_admin
@callback
def ws_tuning_decide(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take a suggestion, or not."""
    store = _store(hass)
    try:
        before = store.decide(msg["note"], msg["accept"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing is suggested for this flavour")
    else:
        connection.send_result(msg["id"], {"before": before, "tuning": store.tuning_json()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tuning_back",
        vol.Exclusive("note", "what"): str,
        vol.Exclusive("before", "what"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_tuning_back(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take one correction (``note``) or all of them back; with ``before`` undo the last step."""
    store = _store(hass)
    if "before" in msg:
        store.restore_tuning(msg["before"])
        before = None
    else:
        before = store.take_back(msg.get("note"))
    connection.send_result(msg["id"], {"before": before, "tuning": store.tuning_json()})
