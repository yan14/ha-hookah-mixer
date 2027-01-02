"""A friend brings tobacco along: read the list, put it on the table, and make an own list for a friend."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..engine import tobacco_id
from ..engine.catalog import BASES
from ..shelf_list import MAX_TEXT, MAX_TOBACCOS, encode_list, read_list, read_notes
from ..store import HookahStore
from ..store.visit import MAX_FRIEND
from .common import _pick, _store

_NEW = vol.Schema(
    {
        vol.Optional("brand", default=""): vol.All(str, vol.Length(max=60)),
        vol.Required("name"): vol.All(str, vol.Strip, vol.Length(min=1, max=80)),
        vol.Optional("aromas", default=""): vol.All(str, vol.Length(max=300)),
        vol.Optional("notes", default=list): vol.All([vol.All(str, vol.Length(max=60))], vol.Length(max=20)),
        vol.Optional("base", default=""): vol.In(["", *BASES]),
    }
)
_ITEMS = vol.All([vol.Any(vol.Schema({vol.Required("id"): str}), _NEW)], vol.Length(max=MAX_TOBACCOS))
_ABOUT = {vol.Optional("name"): vol.All(str, vol.Length(max=MAX_FRIEND)), vol.Optional("until"): str}


def _answer(store: HookahStore, connection: websocket_api.ActiveConnection, msg: dict[str, Any], **more: Any) -> None:
    connection.send_result(msg["id"], {"visit": store.visit_json(), **more})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/visit_read", vol.Required("text"): vol.All(str, vol.Length(max=MAX_TEXT))}
)
@websocket_api.require_admin
@callback
def ws_visit_read(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Which tobaccos are in the list of a friend; nothing is saved."""
    store = _store(hass)
    try:
        rows = read_list(msg["text"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    known, by_id, seen, items = store.known_ids(), {t.id: t for t in store.tobaccos()}, set(), []
    brands = sorted({t.brand for t in by_id.values() if t.brand}, key=len, reverse=True)
    for row in rows:
        if not row["brand"]:  # a line of text: does it start with a brand we know?
            begins = (b for b in brands if row["name"].lower().startswith(f"{b.lower()} "))
            if brand := next(begins, ""):
                row = {**row, "brand": brand, "name": row["name"][len(brand) :].strip()}
        key = tobacco_id(row["brand"], row["name"])
        tid = known.get(key)
        if (tid or key) in seen:
            continue
        seen.add(tid or key)
        if tid:
            t = by_id[tid]
            row = {"brand": t.brand, "name": t.name, "notes": list(t.notes), "base": t.base, "owned": t.available}
        elif not row["notes"]:
            row["notes"] = read_notes([row["name"]])  # the name often says it; the user sees and changes it
        items.append({**row, "id": tid})
    connection.send_result(msg["id"], {"items": items})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/visit_add", vol.Required("items"): _ITEMS, **_ABOUT})
@websocket_api.require_admin
@callback
def ws_visit_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put these tobaccos on the table for this evening."""
    store = _store(hass)
    items = [
        i if "id" in i else {**i, "notes": read_notes([*i["notes"], *i["aromas"].replace(";", ",").split(",")])[:8]}
        for i in msg["items"]
    ]
    _change(store, connection, msg, lambda until: store.bring(items, msg.get("name"), until))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/visit_set", **_ABOUT})
@websocket_api.require_admin
@callback
def ws_visit_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Who it is, and until when."""
    store = _store(hass)
    if not store.visiting():
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nobody is here")
        return
    _change(store, connection, msg, lambda until: store.set_visit(msg.get("name"), until))


def _change(store: HookahStore, connection: websocket_api.ActiveConnection, msg: dict[str, Any], work: Any) -> None:
    until = dt_util.parse_datetime(msg["until"]) if msg.get("until") else None
    try:
        if msg.get("until") and (until is None or until.tzinfo is None):
            raise ValueError("No time")
        work(until)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    _answer(store, connection, msg)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/visit_remove", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@callback
def ws_visit_remove(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """One of them is not there after all."""
    store = _store(hass)
    try:
        store.take_away(msg["tobacco_id"])
    except LookupError:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    _answer(store, connection, msg)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/visit_end"})
@websocket_api.require_admin
@callback
def ws_visit_end(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The friend goes home; answers what was there, for undo."""
    store = _store(hass)
    before = store.end_visit()
    _answer(store, connection, msg, before=before)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/visit_list",
        vol.Required("ids"): vol.All([str], vol.Length(min=1, max=MAX_TOBACCOS), vol.Unique()),
    }
)
@websocket_api.require_admin
@callback
def ws_visit_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The code of an own list: brand, name, flavours and leaf of the chosen tobaccos."""
    chosen = _pick(_store(hass), msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    connection.send_result(msg["id"], {"code": encode_list(chosen)})
