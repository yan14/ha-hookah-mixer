"""Commands for the containers with finished pods, and for the tins of Larder."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from ..const import DOMAIN, SIGNAL_TAG
from ..larder_source import LarderActionError, async_refresh
from ..larder_tins import async_choice, async_move, async_move_back, can_move
from ..store.boxes import MAX_REST_H
from ..store.common import MAX_BOX_NAME, MAX_BOX_PLACE
from .common import MAX_SELECTION, _mixes_json, _pick, _store

_GRAMS = vol.All(vol.Coerce(float), vol.Range(min=0.1, max=500))
_BOX = {vol.Required("box_id"): str}
_BOWL = vol.All(vol.Coerce(float), vol.Range(min=0.5, max=500))
_REST = vol.All(vol.Coerce(float), vol.Range(min=0, max=MAX_REST_H))
# a mix for several bowls: the grams of one, and how long it shall rest
BATCH = {vol.Optional("bowl"): _BOWL, vol.Optional("rest_h"): _REST, vol.Optional("tell", default=False): bool}


def _change(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], act: Callable[[], Any]
) -> None:
    """Do it and answer with the containers and the mixes, or say why not (the code names it)."""
    store = _store(hass)
    try:
        box = act()
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    except ValueError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    answer = {
        "boxes": store.boxes_json(),
        "ready": store.ready_json(),
        "mixes": _mixes_json(store),
        "bookings": store.bookings_json(),
    }
    connection.send_result(msg["id"], {**answer, "box": box["id"] if box else None})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/box_save",
        vol.Optional("box_id"): str,
        vol.Required("name"): vol.All(str, vol.Length(max=MAX_BOX_NAME)),
        vol.Optional("place", default=""): vol.All(str, vol.Length(max=MAX_BOX_PLACE)),
        vol.Optional("tag", default=""): vol.All(str, vol.Length(max=200)),
    }
)
@websocket_api.require_admin
@callback
def ws_box_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change a container."""
    store = _store(hass)
    _change(hass, connection, msg, lambda: store.save_box(msg.get("box_id"), msg["name"], msg["place"], msg["tag"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/box_delete", **_BOX})
@websocket_api.require_admin
@callback
def ws_box_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Forget a container."""
    _change(hass, connection, msg, lambda: _store(hass).delete_box(msg["box_id"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/box_fill",
        **_BOX,
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Required("grams"): _GRAMS,
        vol.Optional("key"): vol.All(str, vol.Length(max=1000)),
        vol.Optional("booking", default=""): str,
        vol.Optional("deducted", default=False): bool,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_box_fill(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put a mix into a container. Nothing is deducted by that."""
    store = _store(hass)
    if _pick(store, msg["ids"]) is None or len(msg["shares"]) != len(msg["ids"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    more = {k: msg[k] for k in ("booking", "deducted", "replace")}
    fill = (msg["box_id"], msg["ids"], msg["shares"], msg["grams"])
    _change(hass, connection, msg, lambda: store.fill_box(*fill, key=msg.get("key"), **more))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/box_book",
        **_BOX,
        vol.Optional("booking", default=""): str,
        vol.Optional("deducted", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_box_book(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What is in a container was deducted in Larder afterwards."""
    _change(hass, connection, msg, lambda: _store(hass).book_box(msg["box_id"], msg["booking"], msg["deducted"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/box_empty",
        **_BOX,
        vol.Required("smoked"): bool,
        vol.Optional("grams"): _GRAMS,
    }
)
@websocket_api.require_admin
@callback
def ws_box_empty(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Smoked, or only taken out. Of a batch one bowl is smoked, or so many ``grams``."""
    take = (msg["box_id"], msg["smoked"], None, msg.get("grams"))
    _change(hass, connection, msg, lambda: _store(hass).empty_box(*take))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/batch_set", **_BOX, **BATCH})
@websocket_api.require_admin
@callback
def ws_batch_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Change the grams of a bowl or the rest of something that is mixed already."""
    new = (msg["box_id"], msg.get("bowl"), msg.get("rest_h"), msg["tell"])
    _change(hass, connection, msg, lambda: _store(hass).set_batch(*new))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/box_undo", **_BOX})
@websocket_api.require_admin
@callback
def ws_box_undo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Emptied by mistake."""
    _change(hass, connection, msg, lambda: _store(hass).undo_box(msg["box_id"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/box_notify", vol.Required("on"): bool})
@websocket_api.require_admin
@callback
def ws_box_notify(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Whether the phone that scanned gets a message."""
    _store(hass).set_box_notify(msg["on"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/box_subscribe"})
@websocket_api.require_admin
@callback
def ws_box_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell an open dashboard about scanned tags."""

    @callback
    def scanned(data: dict[str, Any]) -> None:
        connection.send_event(msg["id"], data)

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_TAG, scanned)
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/box_seen"})
@websocket_api.require_admin
@callback
def ws_box_seen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The phone shows the container already: it needs no message."""
    if scan := _store(hass).scan:
        scan["seen"] = True
    connection.send_result(msg["id"], {})


# ---- mixed, not smoked yet ----
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ready_add",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Required("grams"): _GRAMS,
        vol.Optional("key", default=""): vol.All(str, vol.Length(max=1000)),
        vol.Optional("batch"): BATCH,
    }
)
@websocket_api.require_admin
@callback
def ws_ready_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remember a mix as made. Nothing is deducted by that (``take_grams`` does both)."""
    store = _store(hass)
    if _pick(store, msg["ids"]) is None or len(msg["shares"]) != len(msg["ids"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    mix = (msg["ids"], msg["shares"], msg["grams"], msg["key"])
    _change(hass, connection, msg, lambda: store.add_ready(*mix, batch=msg.get("batch")))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ready_drop", vol.Required("ready_id"): str})
@websocket_api.require_admin
@callback
def ws_ready_drop(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take "Mixed" back when nothing was deducted for it."""
    _change(hass, connection, msg, lambda: _store(hass).drop_ready([msg["ready_id"]]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ready_to_box",
        vol.Required("ready_id"): str,
        **_BOX,
        vol.Required("grams"): _GRAMS,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_ready_to_box(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A ready mix, or a part of it, goes into a container."""
    move = (msg["ready_id"], msg["box_id"], msg["grams"], msg["replace"])
    _change(hass, connection, msg, lambda: _store(hass).ready_to_box(*move))


# ---- tins of Larder ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tins", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_tins(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """From which pack and into which tins a tobacco can be moved."""
    store = _store(hass)
    await async_refresh(hass, store)
    if not can_move(store):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "Larder 7.40 or newer is needed")
        return
    try:
        connection.send_result(msg["id"], await async_choice(hass, store, msg["tobacco_id"]))
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tin_fill",
        vol.Required("tobacco_id"): str,
        vol.Required("source"): str,
        vol.Required("target"): str,
        vol.Required("grams"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=5000)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_tin_fill(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Move so many grams from a pack into a tin. Only on an explicit, confirmed click."""
    store = _store(hass)
    async with store.busy:
        await async_refresh(hass, store)
        if not can_move(store):
            connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "Larder 7.40 or newer is needed")
            return
        move = (msg["tobacco_id"], msg["source"], msg["target"], round(msg["grams"], 1))
        try:
            done = await async_move(hass, store, *move, connection.context(msg))
        except LarderActionError as err:
            connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
            return
    connection.send_result(msg["id"], done)


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/tin_undo", vol.Required("tobacco_id"): str, vol.Required("undo_id"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_tin_undo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Back from the tin into the pack."""
    store = _store(hass)
    async with store.busy:
        try:
            await async_move_back(hass, store, msg["tobacco_id"], msg["undo_id"], connection.context(msg))
        except LarderActionError as err:
            connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
            return
    connection.send_result(msg["id"], {})
