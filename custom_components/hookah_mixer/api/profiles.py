"""Commands for guests, bowls and own recipe templates."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import template_from_mix
from ..store.common import MAX_GUEST_NAME, MAX_TEMPLATE_NAME
from .common import _WISH_LIST, MAX_SELECTION, _pick, _store, _templates_json


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/guest_save",
        vol.Optional("guest_id"): str,
        vol.Required("name"): vol.All(str, vol.Length(max=MAX_GUEST_NAME)),
        vol.Optional("likes", default=list): _WISH_LIST,
        vol.Optional("dislikes", default=list): _WISH_LIST,
    }
)
@websocket_api.require_admin
@callback
def ws_guest_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change a guest."""
    try:
        guest = _store(hass).save_guest(msg.get("guest_id"), msg["name"], msg["likes"], msg["dislikes"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"guest": guest})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/guest_delete", vol.Required("guest_id"): str})
@websocket_api.require_admin
@callback
def ws_guest_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a guest."""
    if not _store(hass).delete_guest(msg["guest_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown guest")
        return
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/head_save",
        vol.Optional("head_id"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("grams"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=200)),
        vol.Optional("count", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=10)),
        vol.Optional("default", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_head_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change a bowl / pod profile (grams per piece and how many pieces are usually used)."""
    store = _store(hass)
    if not msg["name"].strip():
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Name is empty")
        return
    head = store.save_head(msg.get("head_id"), msg["name"], msg["grams"], msg["count"], msg["default"])
    if head is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Too many head profiles")
        return
    connection.send_result(msg["id"], {"head": head, "heads": store.heads})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/head_delete", vol.Required("head_id"): str})
@websocket_api.require_admin
@callback
def ws_head_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a bowl / pod profile."""
    store = _store(hass)
    if not store.delete_head(msg["head_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {"heads": store.heads})


# ---- own recipe templates ----
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/template_save",
        vol.Optional("template_id"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=MAX_TEMPLATE_NAME)),
        vol.Required("direction"): str,
        vol.Required("slots"): vol.All([dict], vol.Length(min=2, max=5)),
    }
)
@websocket_api.require_admin
@callback
def ws_template_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change an own recipe template."""
    store = _store(hass)
    try:
        saved = store.save_template(msg.get("template_id"), msg["name"], msg["direction"], msg["slots"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"template": saved, "templates": _templates_json(store)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/template_delete", vol.Required("template_id"): str})
@websocket_api.require_admin
@callback
def ws_template_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove an own recipe template; the built-in ones stay."""
    store = _store(hass)
    if not store.delete_template(msg["template_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {"templates": _templates_json(store)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/template_draft",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
    }
)
@websocket_api.require_admin
@callback
def ws_template_draft(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The pattern behind a mix as a draft for an own template; nothing is saved."""
    chosen = _pick(_store(hass), msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    connection.send_result(msg["id"], {"draft": template_from_mix(chosen)})
