"""The tips at a mix: what you heat with. The tips themselves are worked out in the dashboard."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..store.common import TIP_DEVICES
from .common import _store


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tips_save",
        vol.Required("device"): vol.In(["", *TIP_DEVICES]),
        vol.Optional("offset", default=0): vol.All(int, vol.Range(min=-40, max=40)),
    }
)
@websocket_api.require_admin
@callback
def ws_tips_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remember the device and your own degrees more or less."""
    store = _store(hass)
    store.set_tips(msg["device"], msg["offset"])
    connection.send_result(msg["id"], {"tips": store.tips})
