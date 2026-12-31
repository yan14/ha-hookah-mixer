"""Coals, foil, mouthpieces: count them, deduct them after a tap, put them on the shopping list after a tap."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..larder_source import LarderActionError, async_refresh
from ..store.supplies import MAX_PIECES, MAX_SUPPLIES, MAX_SUPPLY_NAME, SIZES, SUPPLY_KINDS
from .common import _store
from .shopping import NoListError, async_put_on_list


def _maybe(least: int, top: int) -> vol.Any:
    return vol.Any(None, vol.All(int, vol.Range(min=least, max=top)))


def _answer(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], work: Callable[[], Any]
) -> None:
    """Do it and send what is there now."""
    try:
        done = work()
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown entry")
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], {"done": done, "supplies": _store(hass).supplies_json()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/supply_save",
        vol.Optional("item"): str,
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_SUPPLY_NAME)),
        vol.Optional("kind"): vol.In(SUPPLY_KINDS),
        vol.Optional("size"): _maybe(SIZES[0], SIZES[-1]),
        vol.Optional("amount"): vol.All(int, vol.Range(min=0, max=MAX_PIECES)),
        vol.Optional("pack"): _maybe(1, MAX_PIECES),
        vol.Optional("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.01, max=10000))),
        vol.Optional("low"): _maybe(1, MAX_PIECES),
        vol.Optional("per"): _maybe(1, 99),
    }
)
@websocket_api.require_admin
@callback
def ws_supply_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Change something, or add it when no id is given."""
    change = {k: v for k, v in msg.items() if k not in ("id", "type", "item")}
    _answer(hass, connection, msg, lambda: _store(hass).save_supply(msg.get("item"), **change))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/supply_delete", vol.Required("item"): str})
@websocket_api.require_admin
@callback
def ws_supply_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """It is no longer counted."""
    _answer(hass, connection, msg, lambda: _store(hass).delete_supply(msg["item"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/supply_use",
        vol.Required("parts"): vol.All(
            {str: vol.All(int, vol.Range(min=1, max=MAX_PIECES))}, vol.Length(max=MAX_SUPPLIES)
        ),
        vol.Optional("session", default=""): vol.All(str, vol.Length(max=400)),
    }
)
@websocket_api.require_admin
@callback
def ws_supply_use(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Deduct what the user confirmed; no parts: do not ask about this session again."""
    _answer(hass, connection, msg, lambda: _store(hass).use_supplies(msg["parts"], msg["session"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/supply_buy", vol.Required("item"): str})
@websocket_api.require_admin
@callback
def ws_supply_buy(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A new pack came."""
    _answer(hass, connection, msg, lambda: _store(hass).buy_supply(msg["item"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/supply_undo", vol.Required("entry"): str})
@websocket_api.require_admin
@callback
def ws_supply_undo(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take a deduction or a new pack back."""
    _answer(hass, connection, msg, lambda: _store(hass).undo_supplies(msg["entry"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/supply_shop", vol.Required("item"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_supply_shop(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put it on the shopping list, only on a click."""
    store = _store(hass)
    try:
        name = store.supply(msg["item"])["name"]
        await async_refresh(hass, store)
        result = await async_put_on_list(hass, store, name, "", name, connection.context(msg))
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown entry")
    except NoListError:
        connection.send_error(msg["id"], "no_list", "Choose a to-do list first")
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
    else:
        connection.send_result(msg["id"], result)
