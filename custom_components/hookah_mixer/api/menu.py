"""The menu for guests: what is on it, its link, and the wishes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send

from ..const import DOMAIN, MENU_URL, SIGNAL_STOCK
from ..share import encode_menu
from ..store import HookahStore
from ..store.common import MAX_MENU, MAX_MENU_NAME
from .common import MAX_SELECTION, _pick, _store


def menu_state(store: HookahStore) -> dict[str, Any]:
    """The menu as the dashboard needs it, with the link for the QR code."""
    menu = store.menu_json()
    code = encode_menu(menu["title"], menu["shown"]) if menu["shown"] else ""
    return {**menu, "link": f"{MENU_URL}#{code}" if code else ""}


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/menu_save",
        vol.Optional("title", default=""): vol.All(str, vol.Length(max=MAX_MENU_NAME)),
        vol.Optional("card", default=False): bool,
        vol.Required("items"): vol.All(
            [
                {
                    vol.Optional("id", default=""): vol.All(str, vol.Length(max=20)),
                    vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
                    vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
                    vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
                }
            ],
            vol.Length(max=MAX_MENU),
        ),
    }
)
@websocket_api.require_admin
@callback
def ws_menu_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Replace the menu."""
    store = _store(hass)
    kept = {i["id"] for i in store.menu["items"]}  # a tobacco that was deleted does not stop the rest
    if any(
        len(i["ids"]) != len(i["shares"]) or (i["id"] not in kept and _pick(store, i["ids"]) is None)
        for i in msg["items"]
    ):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown tobacco")
        return
    store.save_menu(msg["title"], msg["items"], msg["card"])
    connection.send_result(msg["id"], {"menu": menu_state(store)})


def _wishes(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], act: Callable[[], None]
) -> None:
    try:
        act()
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "This is not on the menu")
        return
    async_dispatcher_send(hass, SIGNAL_STOCK)  # the tablet shows the menu, the host has the phone in hand
    connection.send_result(msg["id"], {"menu": menu_state(_store(hass))})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/menu_wish", vol.Required("item"): str})
@websocket_api.require_admin
@callback
def ws_menu_wish(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A guest tapped a mix on this device."""
    _wishes(hass, connection, msg, lambda: _store(hass).wish(msg["item"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/menu_wish_done", vol.Optional("item"): str})
@websocket_api.require_admin
@callback
def ws_menu_wish_done(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The wishes for a mix (or all) are done."""
    _wishes(hass, connection, msg, lambda: _store(hass).wish_done(msg.get("item")))
