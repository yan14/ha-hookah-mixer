"""How guests liked a session: one answer after the other on this device, without names."""

from __future__ import annotations

from collections.abc import Callable
import random
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine.guess import tasting, unknown
from ..engine.learn import SAID
from .common import MAX_SELECTION, _pick, _store

SESSION = {
    vol.Required("key"): vol.All(str, vol.Length(max=1000)),
    vol.Required("ts"): vol.All(str, vol.Length(max=40)),
}


def _answer(connection: websocket_api.ActiveConnection, msg: dict[str, Any], act: Callable[[], Any]) -> None:
    try:
        before = act()
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown session")
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
    else:
        connection.send_result(msg["id"], {"before": before})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/guest_said",
        **SESSION,
        vol.Required("stars"): vol.All(int, vol.Range(min=1, max=5)),
        vol.Optional("said", default=list): vol.All([vol.In(SAID)], vol.Unique()),
    }
)
@websocket_api.require_admin
@callback
def ws_guest_said(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A guest gave stars; nobody writes down who."""
    _answer(connection, msg, lambda: _store(hass).guest_said(msg["key"], msg["ts"], msg["stars"], msg["said"]))


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/guests_set", **SESSION, vol.Required("answers"): vol.Any(None, dict)}
)
@websocket_api.require_admin
@callback
def ws_guests_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete the answers of a session, or put them back."""
    _answer(connection, msg, lambda: _store(hass).set_answers(msg["key"], msg["ts"], msg["answers"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/guests_count", vol.Required("on"): bool})
@websocket_api.require_admin
@callback
def ws_guests_count(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Whether suggestions follow the stars of guests where you gave none."""
    store = _store(hass)
    store.guests_count = msg["on"]
    store._save(notify=False, shelf=False)
    connection.send_result(msg["id"], {"guests_count": store.guests_count})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/guess_start",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Required("shares"): vol.All([vol.All(vol.Coerce(float), vol.Range(min=0))], vol.Length(min=2)),
    }
)
@websocket_api.require_admin
@callback
def ws_guess_start(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The flavours of a mix among others; which ones are unknown when that cannot be said."""
    chosen = _pick(_store(hass), msg["ids"])
    if chosen is None or len(chosen) != len(msg["shares"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    found = tasting(chosen, msg["shares"], random.Random())  # noqa: S311 - a game, no secret
    connection.send_result(msg["id"], found or {"unknown": unknown(chosen)})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/guess_keep", **SESSION, vol.Required("guessed"): vol.Any(None, dict)}
)
@websocket_api.require_admin
@callback
def ws_guess_keep(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Write the result of a blind tasting to the diary, or delete it there."""
    _answer(connection, msg, lambda: _store(hass).keep_guessed(msg["key"], msg["ts"], msg["guessed"]))
