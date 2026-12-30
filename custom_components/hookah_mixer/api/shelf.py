"""Commands for the tobaccos: shelf, own kinds, pack data, import and export."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import export_items, plan_import, split_shelf, summarize
from ..larder_source import async_refresh
from .common import _store


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/set_owned", vol.Required("ids"): [str], vol.Required("owned"): bool}
)
@websocket_api.require_admin
@callback
def ws_set_owned(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put tobaccos on the shelf or take them off."""
    _store(hass).set_owned(msg["ids"], msg["owned"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Optional("tobacco_id"): str,
        vol.Required("brand"): vol.All(str, vol.Length(max=60)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=80)),
        vol.Required("notes"): [str],
        vol.Optional("base", default=""): str,
        vol.Optional("strength", default=""): str,
        vol.Optional("origin", default=""): vol.All(str, vol.Length(max=40)),
        vol.Optional("on_shelf", default=True): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add a tobacco or change the notes of one."""
    entry_id = _store(hass).save_entry(
        msg["brand"],
        msg["name"],
        msg["notes"],
        msg["base"],
        msg.get("tobacco_id"),
        msg["strength"],
        msg["origin"],
        msg["on_shelf"],
    )
    connection.send_result(msg["id"], {"id": entry_id})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/delete", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@callback
def ws_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove an own tobacco or reset a changed dataset tobacco."""
    if not _store(hass).delete_entry(msg["tobacco_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {})


MAX_IMPORT = 5000


_IMPORT_ITEM = vol.Schema(
    {
        vol.Required("brand"): vol.All(str, vol.Length(max=60)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=80)),
        vol.Optional("aromas", default=list): vol.All([vol.All(str, vol.Length(max=80))], vol.Length(max=30)),
        vol.Optional("base", default=""): str,
        vol.Optional("strength", default=""): vol.Any(str, int, None),
        vol.Optional("origin", default=""): vol.All(vol.Any(str, None), vol.Length(max=80)),
        vol.Optional("on_stock"): vol.Any(bool, str, int, float, None),
    },
    extra=vol.ALLOW_EXTRA,
)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/import_preview",
        vol.Required("items"): vol.All([_IMPORT_ITEM], vol.Length(max=MAX_IMPORT)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_preview(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Compare the import file with what we have; changes nothing."""
    store = _store(hass)
    await async_refresh(hass, store)
    known = {t.id: t for t in store.tobaccos()}
    plan = plan_import(msg["items"], known, stock_from_larder=store.larder_active(), eans=store.eans)
    connection.send_result(msg["id"], {"items": plan, "counts": summarize(plan)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/import_apply",
        vol.Required("items"): vol.All(
            [
                {
                    vol.Required("brand"): vol.All(str, vol.Length(max=60)),
                    vol.Required("name"): vol.All(str, vol.Length(min=1, max=80)),
                    vol.Required("notes"): [str],
                    vol.Optional("base", default=""): str,
                    vol.Optional("strength", default=""): str,
                    vol.Optional("origin", default=""): vol.All(str, vol.Length(max=40)),
                    vol.Optional("on_stock"): vol.Any(bool, None),
                    vol.Optional("eans"): vol.All([str], vol.Length(max=50)),
                    vol.Optional("pack_sizes"): {str: vol.Any(int, float)},
                }
            ],
            vol.Length(max=MAX_IMPORT),
        ),
    }
)
@websocket_api.require_admin
@callback
def ws_import_apply(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Apply the entries the user ticked."""
    connection.send_result(msg["id"], _store(hass).import_entries(msg["items"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tobaccos_export"})
@websocket_api.require_admin
@callback
def ws_tobaccos_export(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """All tobaccos we know, for the import of another Mixmaker.

    Products that only come from Larder's stock are left out: they would tell what is on the shelf.
    """
    store = _store(hass)
    items = export_items((t for t in store.tobaccos() if not store.is_placeholder(t.id)), store.eans_of())
    connection.send_result(msg["id"], {"tobaccos": items})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/shelf_export"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shelf_export(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Only the tobaccos on the shelf, with the grams where they are known (no prices).

    The entries also fit the import of tobaccos: ``on_stock`` puts them on the shelf there.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    shelf = [t for t in store.tobaccos() if t.available]
    items = [
        {**item, "on_stock": True, **({"stock_g": t.stock_g} if t.stock_g is not None else {})}
        for t, item in zip(shelf, export_items(shelf), strict=True)
    ]
    connection.send_result(msg["id"], {"tobaccos": items})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/shelf_import",
        vol.Required("items"): vol.All([_IMPORT_ITEM], vol.Length(max=MAX_IMPORT)),
        vol.Optional("apply"): vol.All([str], vol.Length(max=MAX_IMPORT)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shelf_import(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put the tobaccos of a file on the own shelf.

    Without ``apply`` it only says what would happen. ``apply`` names the entries (``key``) the user ticked:
    known ones go on the shelf as they are, unknown ones are created first. Nothing leaves the shelf.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    if store.larder_active():
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "The shelf comes from Larder")
        return
    plan = split_shelf(
        plan_import(msg["items"], {t.id: t for t in store.tobaccos()}, eans=store.eans),
        store.owned,
        {p["tobacco"] for p in store.own_stock["packs"]},
    )
    if "apply" not in msg:
        connection.send_result(msg["id"], plan)
        return
    chosen = set(msg["apply"])
    put = [e["key"] for e in plan["put"] if e["key"] in chosen]
    create = [{**e, "on_stock": True} for e in plan["unknown"] if e["key"] in chosen]
    if put:
        store.set_owned(put, True)
        # a known tobacco keeps its flavours, but where there are none the file fills the gap
        gaps = [e for e in plan["put"] if e["key"] in put and e["notes"] and not e["old_notes"]]
        store.import_entries([{k: e[k] for k in ("brand", "name", "notes")} for e in gaps])
    if create:
        store.import_entries(create)
    for e in (*plan["put"], *create):
        if e["key"] in chosen and e["stock_g"]:
            sizes = set(e["pack_sizes"].values())
            size = sizes.pop() if len(sizes) == 1 else None
            # two packs of 200 g with 230 g are one full and one open one, but nobody said so: one entry
            store.save_own_pack(None, e["key"], grams=e["stock_g"], size=size)
    connection.send_result(msg["id"], {"put": len(put), "created": len(create)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_source",
        vol.Optional("use_larder"): bool,
        vol.Optional("areas"): vol.All([str], vol.Length(max=200)),
        vol.Optional("low_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=1000)),
        vol.Optional("pack_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=5000)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_source(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Switch reading from Larder on or off and choose the Larder areas that count."""
    store = _store(hass)
    if "use_larder" in msg or "areas" in msg:
        store.set_source(msg.get("use_larder"), msg.get("areas"))
    if "low_g" in msg:
        store.set_low(msg["low_g"])
    if "pack_g" in msg:
        store.set_pack(msg["pack_g"])
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/extra_save",
        vol.Required("tobacco_id"): str,
        vol.Optional("opened"): vol.Any(None, "", vol.Match(r"^\d{4}-\d{2}-\d{2}$")),
        vol.Optional("price"): vol.Any(None, "", vol.All(vol.Coerce(float), vol.Range(min=0.01, max=10000))),
        vol.Optional("pack_g"): vol.Any(None, "", vol.All(vol.Coerce(float), vol.Range(min=0.5, max=5000))),
    }
)
@websocket_api.require_admin
@callback
def ws_extra_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Opened date, price per pack and pack size of a tobacco (all optional; empty clears)."""
    store = _store(hass)
    if not any(t.id == msg["tobacco_id"] for t in store.tobaccos()):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    fields = {k: msg[k] for k in ("opened", "price", "pack_g") if k in msg}
    connection.send_result(
        msg["id"],
        {"extra": store.set_extra(msg["tobacco_id"], **fields), "extras": store.extras, "pack_data": store.pack_data()},
    )
