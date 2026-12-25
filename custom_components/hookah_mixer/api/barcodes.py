"""Commands for barcodes: read a list, recognise a pack, assign a code."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import norm_ean, normalize_note, valid_ean
from ..larder_source import LarderActionError, async_barcodes, async_refresh
from ..store import HookahStore
from .common import _store
from .shelf import _IMPORT_ITEM, MAX_IMPORT

SHOWN = 20  # problems the preview lists; the numbers count all of them
_CODE = vol.All(str, vol.Length(min=8, max=20))
_LIST = vol.All([_IMPORT_ITEM], vol.Length(max=MAX_IMPORT))


def _plan_json(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        **{k: plan[k] for k in ("new", "changed", "same", "with_notes")},
        "total": len(plan["rows"]),
        "bad": plan["bad"][:SHOWN],
        "bad_count": len(plan["bad"]),
        "twice": plan["twice"][:SHOWN],
        "twice_count": len(plan["twice"]),
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes_preview", vol.Required("items"): _LIST})
@websocket_api.require_admin
@callback
def ws_codes_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What a barcode list would add; changes nothing."""
    connection.send_result(msg["id"], _plan_json(_store(hass).plan_codes(msg["items"])))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes_apply", vol.Required("items"): _LIST})
@websocket_api.require_admin
@callback
def ws_codes_apply(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remember a barcode list. No tobacco is created or changed by it."""
    store = _store(hass)
    plan = store.plan_codes(msg["items"])
    store.add_codes(plan["rows"])
    connection.send_result(msg["id"], {**_plan_json(plan), "codes": len(store.codes)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes_clear"})
@websocket_api.require_admin
@callback
def ws_codes_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Forget the barcode list; codes that belong to a tobacco stay."""
    _store(hass).clear_codes()
    connection.send_result(msg["id"], {})


def _from_stock(store: HookahStore) -> list[dict[str, Any]]:
    """Before Larder 7.31: only the packs that are there."""
    out = []
    for line in store.larder.items if store.larder else ():
        for _, pack in line.containers():
            if valid_ean(pack.ean):
                out.append({"ean": pack.ean, "brand": line.brand, "name": line.product, "pack_grams": pack.size_g})
    return out


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes_larder"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_codes_larder(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The barcodes Larder knows, in the format of a list, for the preview. Nothing is taken over here."""
    store = _store(hass)
    await async_refresh(hass, store, force=True)
    if not store.larder_active() or store.larder is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "Larder is not available")
        return
    if not store.larder_can("barcodes"):
        connection.send_result(msg["id"], {"items": _from_stock(store)})
        return
    try:
        found = await async_barcodes(hass, store, connection.context(msg))
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
        return
    # Larder's list also holds milk and batteries: only what is tobacco for sure
    here = {code for line in store.larder.items for code in line.eans}
    brands = {t.brand.casefold() for t in store.tobaccos() if t.brand}
    items = [
        r
        for r in found
        if norm_ean(r["ean"]) in here
        or any(normalize_note(a) for a in r["aromas"])
        or (r["brand"] and r["brand"].casefold() in brands)
    ]
    connection.send_result(msg["id"], {"items": items[:MAX_IMPORT]})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/barcode_find", vol.Required("ean"): _CODE})
@websocket_api.require_admin
@callback
def ws_barcode_find(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What a barcode is, if it is known."""
    connection.send_result(msg["id"], {"valid": valid_ean(msg["ean"]), "found": _store(hass).find_code(msg["ean"])})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/barcode_confirm",
        vol.Required("ean"): _CODE,
        vol.Optional("on_shelf", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_barcode_confirm(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The user confirms what the list says about a barcode."""
    try:
        tid = _store(hass).confirm_code(msg["ean"], msg["on_shelf"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    if tid is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown barcode")
        return
    connection.send_result(msg["id"], {"id": tid})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/barcode_set",
        vol.Required("tobacco_id"): str,
        vol.Required("eans"): vol.All([_CODE], vol.Length(max=20)),
        vol.Optional("add", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_barcode_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The barcodes of a tobacco, entered by hand; with ``add`` the ones it has stay."""
    store, tid = _store(hass), msg["tobacco_id"]
    try:
        codes = store.set_eans(tid, [*(store.eans_of().get(tid, []) if msg["add"] else []), *msg["eans"]])
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"eans": codes})
