"""The user's own limit."""

from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..store.limit import MAX_PER_WEEK
from .common import _store


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/limit_save",
        vol.Required("sessions"): vol.Any(None, vol.All(int, vol.Range(min=1, max=MAX_PER_WEEK))),
        vol.Required("until"): vol.Any(None, vol.All(str, vol.Match(r"^\d{4}-\d\d-\d\d$"))),
    }
)
@websocket_api.require_admin
@callback
def ws_limit_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Set the limit; two times ``None`` switches it off."""
    store = _store(hass)
    try:
        store.set_limit(msg["sessions"], date.fromisoformat(msg["until"]) if msg["until"] else None)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"limit": store.limit_json()})
