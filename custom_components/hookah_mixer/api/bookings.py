"""Commands that change something in Larder; the dashboard asks before every one."""

from __future__ import annotations

from contextlib import suppress
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..larder_source import (
    LarderActionError,
    async_open_pack,
    async_refresh,
    async_take_grams,
    async_take_pack,
    async_undo,
)
from ..mixing import label
from ..store import HookahStore
from .boxes import BATCH
from .common import MAX_SELECTION, _key_for, _pick, _store


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/used_up", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_used_up(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A tin is empty: take one pack out of Larder (public action ``larder.take``) or tick the tobacco off.

    Only on an explicit click in the panel. Larder decides about its shopping list itself (per product).
    """
    async with _store(hass).busy:  # one booking after the other, also from two open dashboards
        await _used_up(hass, connection, msg)


async def _used_up(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    store = _store(hass)
    await async_refresh(hass, store)
    tobacco_id = msg["tobacco_id"]
    if tobacco_id not in {t.id for t in store.tobaccos()}:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "unknown tobacco")
        return
    if not store.stock_active() or (store.own_active() and not store.own_packs_of(tobacco_id)):
        store.set_owned([tobacco_id], False, reason="used_up")
        store.set_extra(tobacco_id, opened=None)
        connection.send_result(msg["id"], {"source": "own"})
        return
    line = store.larder_line(tobacco_id)
    if line is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "not in stock in Larder")
        return
    try:
        await async_take_pack(hass, store, line, connection.context(msg))
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
        return
    store.set_extra(tobacco_id, opened=None)  # the next pack is a closed one
    if store.larder_active() or not store.logged_lately(("used_up",), tobacco_id, 5):
        store.log_event("used_up", [tobacco_id])
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"source": "larder" if store.larder_active() else "own", "product": line.product})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/opened", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_opened(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A pack was opened today: noted in Larder (7.13), or as an own date without it or with an older one."""
    store = _store(hass)
    await async_refresh(hass, store)
    wanted = msg["tobacco_id"]
    if wanted not in {t.id for t in store.tobaccos()}:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "unknown tobacco")
        return
    today = dt_util.now().date().isoformat()
    if not store.can("open") or (store.own_active() and not store.own_packs_of(wanted)):
        store.set_extra(wanted, opened=today)
        store.log_event("opened", [wanted])
        connection.send_result(msg["id"], {"source": "own", "already_open": False})
        return
    line = store.larder_line(wanted)
    if line is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "not in stock in Larder")
        return
    try:
        answer = await async_open_pack(hass, store, line, connection.context(msg))
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
        return
    already = bool(answer.get("already_open"))
    if not already:
        store.log_event("opened", [wanted])
    await async_refresh(hass, store, force=True)
    connection.send_result(
        msg["id"],
        {
            "source": "larder" if store.larder_active() else "own",
            "already_open": already,
            "product": str(answer.get("product") or line.product),
            "area": str(answer.get("area") or ""),
            "best_before": str(answer.get("best_before") or "")[:10],
        },
    )


def _note_booking(
    store: HookahStore, key: str, wanted: list[dict[str, Any]], booked: list[dict[str, Any]], booking_id: str
) -> bool:
    """Write a deduction into the diary of the mix (the mix is saved for it); True if something was booked."""
    grams = sum(b["grams"] for b in booked)
    if grams <= 0:
        return False
    if key not in store.mixes:
        ids = [i["tobacco_id"] for i in wanted]
        total = sum(i["grams"] for i in wanted)
        store.save_mix(ids, shares=[i["grams"] / total * 100 for i in wanted], total_g=total)
    cost = store.cost_of(booked)
    return store.add_diary(key, booked={"id": booking_id, "grams": grams, "cost": cost}) is not None


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/take_grams",
        vol.Required("items"): vol.All(
            [
                {
                    vol.Required("tobacco_id"): str,
                    vol.Required("grams"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=500)),
                }
            ],
            vol.Length(min=1, max=MAX_SELECTION),
        ),
        vol.Optional("strict", default=False): bool,
        vol.Optional("diary", default=False): bool,
        vol.Optional("key"): str,
        vol.Optional("for_box", default=False): bool,
        vol.Optional("ready"): {
            vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
            vol.Required("grams"): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=500)),
            vol.Optional("batch"): BATCH,
        },
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_take_grams(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Deduct the grams of a mix in Larder (7.15). Only on an explicit, confirmed click in the panel.

    The tobaccos are taken one after the other, so the answer says for every one what really happened. With
    ``strict`` (7.16) it is all or nothing: if one is short, what was booked before is taken back. ``for_box``: the mix is
    in a container and counts as a session when it is smoked. ``ready``: the same without a container.
    """
    async with _store(hass).busy:  # one booking after the other, also from two open dashboards
        await _take_grams(hass, connection, msg)


async def _take_grams(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    store = _store(hass)
    await async_refresh(hass, store)
    ids = [i["tobacco_id"] for i in msg["items"]]
    if (
        _pick(store, ids) is None
        or len(set(ids)) != len(ids)
        or len(msg.get("ready", {}).get("shares", ids)) != len(ids)
    ):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "unknown tobacco")
        return
    if not store.can("grams"):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "Larder 7.15.1 or newer is needed")
        return
    strict = msg["strict"] and store.can("strict") and store.can("undo")
    key, context = _key_for(store, msg.get("key"), ids), connection.context(msg)
    saved = store.mixes.get(key)
    saved_as_suggestion = saved is not None and saved["suggested"]  # asked now: the deduction changes it
    by_id = {t.id: label(t) for t in store.tobaccos()}
    by_stock = {t.id: t.stock_g for t in store.tobaccos()}
    note = f"Mix: {(saved or {}).get('name') or ' + '.join(by_id[i] for i in ids)}"[:200]
    results: list[dict[str, Any]] = []
    booked: list[dict[str, Any]] = []
    failed = False
    brought = store.brought()
    for item in msg["items"]:
        tid, grams = item["tobacco_id"], round(item["grams"], 1)
        if tid in brought:
            results.append({"id": tid, "taken": 0, "short": 0, "brought": True})  # the friend gives it
            continue
        line = store.larder_line(tid)
        if line is None and store.own_active() and by_stock[tid] is None:
            results.append({"id": tid, "taken": 0, "short": 0, "unknown": True})  # only ticked: nothing to deduct
            continue
        try:
            if line is None:
                raise LarderActionError("not in stock in Larder")
            done, undo_id = await async_take_grams(hass, store, line, grams, context, note=note, strict=strict)
        except LarderActionError as err:
            results.append({"id": tid, "taken": 0, "short": grams, "error": str(err)})
            failed = True
            if strict:
                break
            continue
        results.append({"id": tid, **done})
        booked.append({"id": tid, "grams": done["taken"], "undo_id": undo_id})
    rolled_back = strict and failed
    if rolled_back:
        left = []
        for item in reversed(booked):
            result = next(r for r in results if r["id"] == item["id"])
            try:
                await async_undo(hass, store, item["undo_id"], context)
            except LarderActionError as err:
                result["error"] = str(err)
                left.append(item)
            else:
                result.update(taken=0, short=0)
        booked = left[::-1]
    store.log_event("taken", [b["id"] for b in booked if b["grams"] > 0])
    ready = msg.get("ready")
    boxed = msg["for_box"] or ready is not None
    booking = store.add_booking(key, booked, fresh=not boxed and (saved is None or saved_as_suggestion), boxed=boxed)
    noted = (
        not boxed
        and (msg["diary"] or store.just_noted(key))
        and _note_booking(store, key, msg["items"], booked, booking["id"] if booking else "")
    )
    if not noted and not boxed and any(b["grams"] > 0 for b in booked):
        store.count_booking(key)
    item = None
    if ready is not None and any(b["grams"] > 0 for b in booked):
        mix = (ids, ready["shares"], ready["grams"], key, booking["id"] if booking else "", booking is None)
        with suppress(ValueError):  # the list is full; the grams are taken all the same
            item = store.add_ready(*mix, batch=ready.get("batch"))
    await async_refresh(hass, store, force=True)
    connection.send_result(
        msg["id"],
        {
            "ready": item["id"] if item else None,
            "results": results,
            "nothing_booked": rolled_back and not booked,
            "booking": booking["id"] if booking else None,
            "diary": noted,
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/undo_take", vol.Required("booking"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_undo_take(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Take the deduction of a mix back in Larder (7.16); says per tobacco if Larder refused."""
    async with _store(hass).busy:  # one booking after the other, also from two open dashboards
        await _undo_take(hass, connection, msg)


async def _undo_take(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    store = _store(hass)
    await async_refresh(hass, store)
    booking = next((b for b in store.bookings if b["id"] == msg["booking"]), None)
    if booking is None or not store.can("undo"):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to undo")
        return
    results: list[dict[str, Any]] = []
    done: list[dict[str, Any]] = []
    waiting = store.ready_of(booking["id"])  # before: Larder tells about it while it happens
    for item in reversed(booking["items"]):
        try:
            await async_undo(hass, store, item["undo_id"], connection.context(msg))
        except LarderActionError as err:
            results.append({"id": item["id"], "grams": item["grams"], "error": str(err)})
            continue
        results.append({"id": item["id"], "grams": item["grams"]})
        done.append(item)
    if len(done) == len(booking["items"]):  # made and taken back: it does not wait to be smoked
        store.drop_ready(waiting)
    store.drop_undone({i["undo_id"] for i in done})
    store.log_event("undone", [i["id"] for i in done])
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"results": results[::-1]})
