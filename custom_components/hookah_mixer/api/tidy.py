"""Collections of saved mixes, and the bin."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..store.common import MAX_COLLECTION_NAME, MAX_COLLECTIONS
from .common import _store


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/collection_save",
        vol.Required("name"): vol.All(str, vol.Length(max=MAX_COLLECTION_NAME)),
        vol.Optional("collection"): vol.All(str, vol.Match(r"^[0-9a-z]{1,20}$")),
        vol.Optional("keys"): [str],
    }
)
@websocket_api.require_admin
@callback
def ws_collection_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Make or rename a collection."""
    try:
        made = _store(hass).save_collection(msg["name"], msg.get("collection"), msg.get("keys"))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"collection": made})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/collection_delete", vol.Required("collection"): str})
@websocket_api.require_admin
@callback
def ws_collection_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete a collection; its mixes stay. Answers which ones were in it, for undo."""
    try:
        keys = _store(hass).delete_collection(msg["collection"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown collection")
        return
    connection.send_result(msg["id"], {"keys": keys})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_collections",
        vol.Required("key"): str,
        vol.Required("collections"): vol.All([str], vol.Length(max=MAX_COLLECTIONS)),
    }
)
@websocket_api.require_admin
@callback
def ws_mix_collections(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Say in which collections a mix is."""
    store = _store(hass)
    if msg["key"] not in store.mixes:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
        return
    store.sort_in(msg["key"], msg["collections"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/bin_restore", vol.Required("key"): str})
@websocket_api.require_admin
@callback
def ws_bin_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Bring a deleted mix back."""
    try:
        key = _store(hass).bring_back(msg["key"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not in the bin any more")
        return
    connection.send_result(msg["id"], {"key": key})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/bin_empty", vol.Optional("key"): str})
@websocket_api.require_admin
@callback
def ws_bin_empty(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete one mix, or all in the bin, for good."""
    try:
        _store(hass).empty_bin(msg.get("key"))
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not in the bin any more")
        return
    connection.send_result(msg["id"], {})
