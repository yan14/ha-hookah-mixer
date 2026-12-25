"""Commands: what the user says about a tobacco, and what must not be suggested again."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import HEATS
from ..store.common import MAX_NOTE
from .common import MAX_SELECTION, _store

_ONE_TO_FIVE = vol.Any(None, vol.All(int, vol.Range(min=1, max=5)))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/opinion_save",
        vol.Required("tobacco_id"): str,
        vol.Optional("taste"): _ONE_TO_FIVE,
        vol.Optional("tolerate"): _ONE_TO_FIVE,
        vol.Optional("heat"): vol.Any(None, vol.In(HEATS)),
        vol.Optional("note"): vol.All(str, vol.Length(max=MAX_NOTE)),
    }
)
@websocket_api.require_admin
@callback
def ws_opinion_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save the impression of a tobacco; every field is optional, ``None`` clears it."""
    store = _store(hass)
    if not any(t.id == msg["tobacco_id"] for t in store.tobaccos()):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    store.set_opinion(msg["tobacco_id"], {k: msg[k] for k in ("taste", "tolerate", "heat", "note") if k in msg})
    connection.send_result(msg["id"], {"opinions": store.opinions})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/block",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Optional("pair", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_block(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Never suggest this mix again (any shares), or never these two tobaccos together. Saved mixes stay."""
    store = _store(hass)
    known = {t.id for t in store.tobaccos()}
    if not set(msg["ids"]) <= known or (msg["pair"] and len(msg["ids"]) != 2):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown tobacco or no pair")
        return
    connection.send_result(msg["id"], {"block_id": store.block(msg["ids"], msg["pair"]), "blocked": store.blocked})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/unblock", vol.Required("block_id"): str})
@websocket_api.require_admin
@callback
def ws_unblock(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """It may be suggested again."""
    store = _store(hass)
    if not store.unblock(msg["block_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "This is not blocked")
        return
    connection.send_result(msg["id"], {"blocked": store.blocked})
