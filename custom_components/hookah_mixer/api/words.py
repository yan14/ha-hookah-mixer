"""The commands for "in your own words" (optional, with AI Task)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import MAX_SAY
from ..plain_words import LIMITS, AiError, ai_entities, ai_state, read_text, write_text
from .common import MAX_SELECTION, _pick, _store


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_ai", vol.Required("entity_id"): str})
@websocket_api.require_admin
@callback
def ws_set_ai(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Switch the AI on by naming its entity; an empty text switches it off."""
    store = _store(hass)
    if msg["entity_id"] and msg["entity_id"] not in {e["id"] for e in ai_entities(hass)}:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown AI Task entity")
        return
    store.set_ai(msg["entity_id"])
    connection.send_result(msg["id"], ai_state(hass, store))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/say",
        vol.Required("text"): vol.All(str, vol.Strip, vol.Length(min=1, max=MAX_SAY)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_say(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A whole sentence as answers of the four questions. Nothing is mixed yet."""
    try:
        said, guests, asked = await read_text(hass, _store(hass), msg["text"], connection.context(msg))
    except AiError as err:
        connection.send_result(msg["id"], {"answers": None, "error": str(err)})
        return
    connection.send_result(
        msg["id"],
        {
            "answers": {
                "leaf": dict(said.leaf or {}),
                "strength": said.strength,
                "ice": said.ice,
                "directions": list(said.directions),
                "wanted": list(said.wanted),
                "unwanted": list(said.unwanted),
            }
            if said.any
            else None,
            "guests": guests,
            "ai": asked,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ai_mix",
        vol.Required("kind"): vol.In(tuple(LIMITS)),
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Optional("language", default="en"): vol.All(str, vol.Length(max=10)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_ai_mix(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A description of a mix or an idea for its name. It is only shown, nothing is saved."""
    store = _store(hass)
    chosen = _pick(store, msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    if len(msg["shares"]) != len(chosen):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Invalid shares")
        return
    try:
        text = await write_text(
            hass, store, msg["kind"], chosen, msg["shares"], msg["language"], connection.context(msg)
        )
    except AiError as err:
        connection.send_result(msg["id"], {"text": "", "error": str(err)})
        return
    connection.send_result(msg["id"], {"text": text})
