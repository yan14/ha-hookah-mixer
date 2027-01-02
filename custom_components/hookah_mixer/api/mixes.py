"""Commands for saved mixes, the diary and the statistics."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from ..engine import TASTES, best_setup, default_shares, other_shares, summarize_history, tasted
from ..larder_source import async_refresh
from ..stats import RANGE_DAYS, build_stats
from ..store.common import DIARY_DEVICES, DIARY_HEADS, MAX_NAME, MAX_NOTE
from .common import MAX_SELECTION, _entry_json, _mixes_json, _pick, _store, _taste_json


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mixes"})
@websocket_api.require_admin
@callback
def ws_mixes(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Only what changes when a mix is saved, rated or written about; Larder is not asked."""
    store = _store(hass)
    connection.send_result(
        msg["id"],
        {
            "mixes": _mixes_json(store),
            "smoked": store.last_smoked(),
            "taste": _taste_json(store),
            "diary_hints": store.diary_hints(),
            "care": store.care_json(),
            "limit": store.limit_json(),
            "tuning_open": store.tuning_open(),
            "collections": store.collections,
            "bin": store.bin_json(),
            "supplies": store.supplies_json(),
            "bookings": store.bookings_json(),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_save",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Optional("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Optional("total_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
        vol.Optional("rating"): vol.All(int, vol.Range(min=0, max=5)),
        vol.Optional("favorite"): bool,
        vol.Optional("mixed"): bool,
        vol.Optional("suggested"): bool,
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_NAME)),
        vol.Optional("note"): vol.All(str, vol.Length(max=MAX_NOTE)),
        vol.Optional("key"): str,
    }
)
@websocket_api.require_admin
@callback
def ws_mix_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Rate a mix, mark it as a favourite, or just keep it in the history."""
    store = _store(hass)
    if _pick(store, msg["ids"]) is None or len(set(msg["ids"])) != len(msg["ids"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    entry = store.save_mix(
        msg["ids"],
        shares=msg.get("shares"),
        total_g=msg.get("total_g"),
        rating=msg.get("rating"),
        favorite=msg.get("favorite"),
        mixed=msg.get("mixed", False),
        name=msg.get("name"),
        note=msg.get("note"),
        key=msg.get("key"),
        suggested=msg.get("suggested", False),
    )
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "taste": _taste_json(store)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mix_delete", vol.Required("key"): str})
@websocket_api.require_admin
@callback
def ws_mix_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a mix from the history."""
    store = _store(hass)
    if not store.delete_mix(msg["key"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {"taste": _taste_json(store)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_variant",
        vol.Required("of"): str,
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Optional("total_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=MAX_NAME)),
    }
)
@websocket_api.require_admin
@callback
def ws_mix_variant(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a variation of a mix; the original stays as it is."""
    store, ids = _store(hass), msg["ids"]
    if _pick(store, ids) is None or len(set(ids)) != len(ids) or len(msg["shares"]) != len(ids):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown tobacco or wrong shares")
        return
    try:
        entry = store.save_variant(msg["of"], ids, msg["shares"], msg.get("total_g"), msg["name"])
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"mix": _entry_json(entry)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/events",
        vol.Optional("tobacco_id"): str,
        vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=200)),
    }
)
@websocket_api.require_admin
@callback
def ws_events(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What happened to one tobacco (or to all): added, taken off, used up, appeared or gone in the stock."""
    store = _store(hass)
    connection.send_result(msg["id"], {"events": store.events_for(msg.get("tobacco_id"), msg["limit"])})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/stats", vol.Optional("range", default="all"): vol.In(list(RANGE_DAYS))}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_stats(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Most mixed, never used, best rated, favourite brands and what got used up."""
    store = _store(hass)
    await async_refresh(hass, store)
    now = dt_util.utcnow()
    counts = store.smoked_counts()
    mixes = [{**m, "count": counts[key]} for key, m in store.mixes.items() if not m["suggested"]]
    bookings, tobacco_of = store.bookings_of() if store.can("history") else ([], {})
    smoked = {tid for b in bookings if (tid := tobacco_of.get((b.product, b.brand)))}
    stats = build_stats(mixes, store.events, store.tobaccos(), now, msg["range"], smoked=smoked)
    if store.can("history"):
        days = RANGE_DAYS[msg["range"]]
        stats["real"] = summarize_history(
            bookings,
            tobacco_of,
            store.pack_data(),
            store.infos(),
            dt_util.get_default_time_zone(),
            cutoff=now - timedelta(days=days) if days else None,
            usual_g=store.pack_g,
        )
    connection.send_result(msg["id"], stats)


_MINUTES = vol.Any(None, vol.All(int, vol.Range(min=0, max=600)))


_PHASE = vol.Schema(
    {
        vol.Optional("coals"): vol.All(str, vol.Length(max=60)),
        vol.Optional("layout"): vol.All(str, vol.Length(max=60)),
        vol.Optional("minutes"): _MINUTES,
        vol.Optional("steps"): vol.All(
            [
                vol.Schema(
                    {
                        vol.Optional("minutes"): _MINUTES,
                        vol.Optional("deg"): vol.Any(None, vol.All(int, vol.Range(min=50, max=500))),
                    }
                )
            ],
            vol.Length(max=6),
        ),
    }
)


_SESSION = {
    vol.Required("key"): str,
    vol.Optional("setup"): vol.Schema(
        {
            vol.Optional("device"): vol.In(["", *DIARY_DEVICES]),
            vol.Optional("head"): vol.In(["", *DIARY_HEADS]),
            vol.Optional("head_desc"): vol.All(str, vol.Length(max=80)),
        }
    ),
    vol.Optional("start"): _PHASE,
    vol.Optional("smoke"): _PHASE,
    vol.Optional("result", default=""): vol.All(str, vol.Length(max=200)),
    vol.Optional("stars", default=0): vol.All(int, vol.Range(min=0, max=5)),
    vol.Optional("taste"): {vol.All(str, vol.Length(max=40)): vol.In(TASTES)},
    vol.Optional("day"): vol.All(str, vol.Match(r"^\d{4}-\d{2}-\d{2}$")),
}


def _session(msg: dict[str, Any]) -> dict[str, Any]:
    """What was written down about a session; ``ValueError`` for a day that does not exist or is still to come."""
    day = date.fromisoformat(msg["day"]) if msg.get("day") else None
    if day is not None and day > dt_util.now().date():
        raise ValueError("The day is still to come")
    return {
        "setup": msg.get("setup"),
        "start": msg.get("start"),
        "smoke": msg.get("smoke"),
        "result": msg["result"],
        "stars": msg["stars"],
        "taste": msg.get("taste"),
        "day": day,
    }


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/diary_add", vol.Optional("smoked", default=False): bool, **_SESSION}
)
@websocket_api.require_admin
@callback
def ws_diary_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Note how a session with a saved mix went: setup, heat-up, smoking (coals or e-HMD degrees) and a result."""
    store = _store(hass)
    if msg["key"] not in store.mixes:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
        return
    try:
        entry = store.add_diary(msg["key"], smoked=msg["smoked"], **_session(msg))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Empty entry")
        return
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "hints": store.diary_hints()})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/diary_edit", vol.Required("ts"): str, **_SESSION})
@websocket_api.require_admin
@callback
def ws_diary_edit(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Correct a diary entry, also its day."""
    store = _store(hass)
    try:
        entry = store.edit_diary(msg["key"], msg["ts"], **_session(msg))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown or empty entry")
        return
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "hints": store.diary_hints()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/learn",
        vol.Exclusive("key", "of"): vol.All(str, vol.Length(max=1000)),
        vol.Exclusive("tobacco_id", "of"): str,
    }
)
@websocket_api.require_admin
@callback
def ws_learn(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Which set-up worked for a mix or a tobacco, how the mix tasted, and shares to try. Changes nothing."""
    store, tid = _store(hass), msg.get("tobacco_id")
    mix = store.mixes.get(msg.get("key", ""))
    if mix is None and tid is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
        return
    mixes = [mix] if mix else [m for m in store.mixes.values() if tid in m["ids"]]
    sessions = [e for m in mixes for e in m["diary"]]
    out = {**best_setup(sessions), "taste": {}, "shares": None}
    if mix and (taste := tasted(sessions)) and (chosen := _pick(store, mix["ids"])):
        shares = mix["shares"] or default_shares(chosen)
        out |= {"taste": taste, "shares": other_shares(chosen, shares, taste), "now": list(shares)}
    connection.send_result(msg["id"], out)


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/diary_delete", vol.Required("key"): str, vol.Required("ts"): str}
)
@websocket_api.require_admin
@callback
def ws_diary_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a diary entry."""
    entry = _store(hass).delete_diary(msg["key"], msg["ts"])
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
        return
    connection.send_result(msg["id"], {"mix": _entry_json(entry)})
