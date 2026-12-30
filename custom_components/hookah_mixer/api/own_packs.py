"""Commands for the own packs (grams without Larder)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from ..const import DOMAIN
from ..larder_source import async_refresh
from ..store import HookahStore
from ..store.common import MAX_PACK_G, MAX_PLACE
from .common import _store

_GRAMS = vol.All(vol.Coerce(float), vol.Range(min=0.1, max=MAX_PACK_G))
_COUNTED = vol.All(vol.Coerce(float), vol.Range(min=0, max=MAX_PACK_G))
_PLACE = vol.All(str, vol.Length(max=MAX_PLACE))


async def _own(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> HookahStore | None:
    """The store, unless the stock comes from Larder: then the own packs rest."""
    store = _store(hass)
    await async_refresh(hass, store)
    if store.larder_active():
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "The stock comes from Larder")
        return None
    return store


def _answer(connection: websocket_api.ActiveConnection, msg: dict[str, Any], change: Any) -> None:
    """Do it and send the result, or say what was wrong."""
    try:
        result = change()
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/own_pack_save",
        vol.Exclusive("pack", "which"): str,
        vol.Exclusive("tobacco_id", "which"): str,
        vol.Optional("count", default=1): vol.All(int, vol.Range(min=1, max=20)),
        vol.Optional("grams"): _GRAMS,
        vol.Optional("size"): vol.Any(None, _GRAMS),
        vol.Optional("opened"): vol.Any("", vol.Match(r"^\d{4}-\d{2}-\d{2}$")),
        vol.Optional("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.01, max=10000))),
        vol.Optional("place"): _PLACE,
        vol.Optional("tare"): vol.Any(None, _GRAMS),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_own_pack_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add packs of a tobacco, or change one."""
    if (store := await _own(hass, connection, msg)) is None:
        return
    fields = {k: msg[k] for k in ("grams", "size", "opened", "price", "place", "tare") if k in msg}
    _answer(
        connection,
        msg,
        lambda: {"packs": store.save_own_pack(msg.get("pack"), msg.get("tobacco_id", ""), msg["count"], **fields)},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/own_pack_delete",
        vol.Required("pack"): str,
        vol.Optional("thrown", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_own_pack_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Take a pack out of the list; the answer has the id to take that back."""
    if (store := await _own(hass, connection, msg)) is None:
        return
    _answer(connection, msg, lambda: {"undo": store.delete_own_pack(msg["pack"], msg["thrown"])})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/own_pack_move",
        vol.Required("pack"): str,
        vol.Required("place"): _PLACE,
        vol.Optional("grams"): _GRAMS,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_own_pack_move(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Put a pack or a part of it somewhere else."""
    if (store := await _own(hass, connection, msg)) is None:
        return
    _answer(connection, msg, lambda: {"pack": store.move_own_pack(msg["pack"], msg["place"], msg.get("grams"))})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/own_count",
        vol.Required("rows"): vol.All(
            [
                vol.Any(
                    {vol.Required("pack"): str, vol.Required("grams"): _COUNTED, vol.Required("was"): _COUNTED},
                    {vol.Required("tobacco"): str, vol.Required("grams"): _COUNTED},
                )
            ],
            vol.Length(min=1, max=2000),
        ),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_own_count(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take over what was found when counting; the answer has the id to take that back."""
    if (store := await _own(hass, connection, msg)) is None:
        return
    async with store.busy:
        _answer(connection, msg, lambda: {"undo": store.count_own(msg["rows"])})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/own_undo", vol.Required("undo"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_own_undo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take a count or a removed pack back."""
    if (store := await _own(hass, connection, msg)) is None:
        return
    _answer(connection, msg, lambda: store.own_undo(msg["undo"]) or {})
