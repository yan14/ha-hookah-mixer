"""Cleaning: what to be reminded of, and what was cleaned."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..store.care import COUNTS, MAX_CARE, MAX_CARE_DAYS, MAX_CARE_NAME
from ..store.common import MAX_DIARY
from .common import _store

IDS = vol.All([str], vol.Length(min=1, max=MAX_CARE))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/care_save",
        vol.Optional("part"): str,
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_CARE_NAME)),
        vol.Optional("on"): bool,
        vol.Optional("sessions"): vol.Any(None, vol.All(int, vol.Range(min=1, max=MAX_DIARY))),
        vol.Optional("days"): vol.Any(None, vol.All(int, vol.Range(min=1, max=MAX_CARE_DAYS))),
        vol.Optional("counts"): vol.In(COUNTS),
    }
)
@websocket_api.require_admin
@callback
def ws_care_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Change a part, or add an own one when none is named."""
    store = _store(hass)
    change = {k: msg[k] for k in ("name", "on", "sessions", "days", "counts") if k in msg}
    try:
        part = store.save_care(msg.get("part"), **change)
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown part")
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], {"part": part["id"], "care": store.care_json()})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/care_delete", vol.Required("part"): str})
@websocket_api.require_admin
@callback
def ws_care_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove an own part."""
    store = _store(hass)
    try:
        store.delete_care(msg["part"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown part")
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], {"care": store.care_json()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/care_done",
        vol.Required("parts"): IDS,
        vol.Optional("undo", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_care_done(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """These were cleaned, or they were not after all."""
    store = _store(hass)
    try:
        (store.not_cleaned if msg["undo"] else store.cleaned)(msg["parts"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown part")
    else:
        connection.send_result(msg["id"], {"care": store.care_json()})
