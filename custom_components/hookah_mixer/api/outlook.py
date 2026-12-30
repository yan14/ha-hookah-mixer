"""Commands that look ahead and back: what a new tobacco would bring, and the year in review."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..engine import what_if
from ..larder_source import async_refresh
from ..mixer_data import usual_bowl
from ..mixing import start_shares, wishes_for
from ..year import build_year
from .common import _pick, _store


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/what_if", vol.Required("tobacco_id"): vol.All(str, vol.Length(max=200))}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_what_if(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The best mixes a tobacco would give with the shelf. Nothing is saved."""
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, [msg["tobacco_id"]])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    # what must never be in a mix does not count, the wishes of today do not matter for a purchase
    shelf = [t for t in wishes_for(store).drawable(store.tobaccos()) if t.notes and t.id != chosen[0].id]
    blocked = store.blocked_rules()
    found = await hass.async_add_executor_job(lambda: what_if(chosen[0], shelf, blocked=blocked))
    connection.send_result(
        msg["id"],
        {
            "id": chosen[0].id,
            "shelf": len(shelf),
            "pairs": len(found.partners),
            "new": found.new,
            "alike": list(found.alike[:3]),
            "mixes": [
                {"ids": [t.id for t in mix], "shares": start_shares(store, mix), "score": score}
                for mix, score in found.mixes
            ],
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/year",
        vol.Optional("year"): vol.All(int, vol.Range(min=2000, max=2200)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_year(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The year in review."""
    store = _store(hass)
    await async_refresh(hass, store)
    bookings, tobacco_of = store.bookings_of() if store.can("history") else ([], {})
    connection.send_result(
        msg["id"],
        build_year(
            msg.get("year"),
            mixes=store.mixes,
            tobaccos=store.tobaccos(),
            bookings=bookings,
            sessions=store.sessions(),
            tobacco_of=tobacco_of,
            packs=store.pack_data(),
            infos=store.infos(),
            opinions=store.opinions,
            zone=dt_util.get_default_time_zone(),
            now=dt_util.utcnow(),
            usual_g=store.pack_g,
            bowl_g=usual_bowl(store),
        ),
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/larder_name_set",
        vol.Required("product"): vol.All(str, vol.Length(min=1, max=200)),
        vol.Optional("brand", default=""): vol.All(str, vol.Length(max=200)),
        vol.Required("tobacco_id"): vol.All(str, vol.Length(max=200)),
    }
)
@websocket_api.require_admin
@callback
def ws_larder_name_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Which tobacco a name in Larder's history is; an empty id takes it back."""
    try:
        _store(hass).set_larder_name(msg["product"], msg["brand"], msg["tobacco_id"])
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    connection.send_result(msg["id"], {})
