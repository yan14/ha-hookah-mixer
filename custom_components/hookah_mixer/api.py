"""WebSocket commands used by the dashboard panel."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import backup
from .const import DOMAIN, SHARE_URL, SIGNAL_STOCK
from .engine import (
    BASES,
    FAMILIES,
    NOTES,
    STRENGTHS,
    TEMPLATES,
    LarderInfo,
    Mix,
    Tobacco,
    assign_roles,
    build_mix,
    default_shares,
    export_items,
    family_of,
    label_of,
    missing_in_mixes,
    mix_score,
    most_useful,
    pack_bag,
    plan_import,
    split_grams,
    split_shelf,
    stock_shortages,
    substitutes,
    suggest,
    summarize,
    summarize_history,
    taste_profile,
    template_from_mix,
    template_json,
    tobacco_id,
)
from .larder_source import (
    LarderActionError,
    async_open_pack,
    async_refresh,
    async_shopping_list,
    async_take_grams,
    async_take_pack,
    async_todo_add,
    async_undo,
)
from .mixing import label, make_mix, use_up_reasons, usual_bowl, wishes_for
from .share import decode as decode_share, encode as encode_share, share_text
from .stats import RANGE_DAYS, build_stats
from .store import (
    DIARY_DEVICES,
    DIARY_HEADS,
    MAX_GUEST_NAME,
    MAX_NAME,
    MAX_NOTE,
    MAX_TEMPLATE_NAME,
    MIXER_VIEWS,
    HookahStore,
    entry_key,
    mix_key,
)

MAX_SELECTION = 6


def _store(hass: HomeAssistant) -> HookahStore:
    store = hass.data.get(DOMAIN)
    if store is None:  # a dashboard that is still open after the integration was removed or while it reloads
        raise HomeAssistantError("Mixmaker is not loaded")
    return store


def _pick(store: HookahStore, ids: list[str]) -> list[Tobacco] | None:
    """The tobaccos for ``ids`` in that order; ``None`` if one is unknown."""
    by_id = {t.id: t for t in store.tobaccos()}
    if any(i not in by_id for i in ids):
        return None
    return [by_id[i] for i in ids]


def _tobacco_json(store: HookahStore, tobacco: Tobacco) -> dict[str, Any]:
    return {
        "id": tobacco.id,
        "brand": tobacco.brand,
        "name": tobacco.name,
        "notes": list(tobacco.notes),
        "base": tobacco.base,
        "strength": tobacco.strength_level,
        "origin": tobacco.origin,
        "owned": tobacco.available,
        "stock_g": tobacco.stock_g if store.larder_active() else None,
        "from_larder": store.is_placeholder(tobacco.id),
        "stock_estimate": store.is_estimate(tobacco.id),
        "custom": store.is_custom(tobacco.id),
        "allrounder": tobacco.is_allrounder,
    }


def _info_json(info: LarderInfo) -> dict[str, Any]:
    """Minimum stock and prices of a product, as Larder knows them."""
    return {
        "min_packs": info.min_packs,
        "min_g": info.min_amount,
        "stores": [{"store": p.store, "price": p.price, "day": p.day} for p in info.store_prices],
        "history": [{"store": p.store, "price": p.price, "day": p.day} for p in info.price_history],
    }


def _larder_json(store: HookahStore, tobaccos: list[dict[str, Any]]) -> dict[str, Any]:
    """Where the shelf comes from, for the dashboard."""
    active = store.larder_active()
    known = store.known_places()
    return {
        "enabled": store.use_larder,
        "status": "off" if not store.use_larder else ("ok" if active else store.larder_missing()),
        "areas": store.larder_areas(),
        "selected": [a for a in store.areas if a in known],
        "low_g": store.low_g,
        "pack_g": store.pack_g,
        "features": sorted(store.larder.features) if active and store.larder else [],
        "new": sum(1 for t in tobaccos if t["from_larder"]),
        "no_grams": [t["id"] for t in tobaccos if active and t["owned"] and t["stock_g"] is None],
    }


def _entry_json(entry: dict[str, Any]) -> dict[str, Any]:
    """A saved mix with its key."""
    return {"key": entry_key(entry), **entry}


def _mixes_json(store: HookahStore) -> list[dict[str, Any]]:
    counts = store.smoked_counts()
    return [{**m, "count": counts[m["key"]]} for m in map(_entry_json, store.history())]


def _taste_json(store: HookahStore) -> dict[str, Any]:
    """Liked and disliked flavour notes from the rated mixes."""
    ratings = store.ratings()
    notes_of = {t.id: t.notes for t in store.tobaccos()}
    liked, disliked = taste_profile(ratings, notes_of)
    return {
        "rated": len(ratings),
        "liked": [{"note": t.note, "score": t.score, "mixes": t.mixes} for t in liked],
        "disliked": [{"note": t.note, "score": t.score, "mixes": t.mixes} for t in disliked],
    }


def _reasons_json(reasons: Any) -> list[dict[str, Any]]:
    return [{"code": r.code, "notes": list(r.notes)} for r in reasons]


def _mix_json(tobaccos: list[Tobacco]) -> dict[str, Any]:
    result = mix_score(tobaccos)
    return {
        "score": result.total,
        "warnings": list(result.warnings),
        "repeats": list(result.repeats),
        "pairs": [
            {"a": p.a_id, "b": p.b_id, "score": p.score, "reasons": _reasons_json(p.reasons)} for p in result.pairs
        ],
        "shares": list(default_shares(tobaccos)),
        "roles": list(assign_roles(tobaccos)),
    }


def _templates_json(store: HookahStore) -> list[dict[str, Any]]:
    """The built-in recipe templates (the dashboard writes their names) and the own ones (with a name)."""
    return [*(template_json(t) for t in TEMPLATES), *({**t, "own": True} for t in store.templates)]


def _mix_result(mix: Mix) -> dict[str, Any]:
    return {
        "ids": [t.id for t in mix.tobaccos],
        "score": mix.score,
        "shares": list(mix.shares),
        "warnings": list(mix.warnings),
    }


_WISH_LIST = vol.All([vol.All(str, vol.Length(max=60))], vol.Length(max=100))
_WISHES = {
    vol.Optional("without", default=list): _WISH_LIST,
    vol.Optional("guests", default=list): vol.All([vol.All(str, vol.Length(max=20))], vol.Length(max=100)),
}


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all commands."""
    for handler in (
        ws_state,
        ws_mixes,
        ws_set_owned,
        ws_save,
        ws_delete,
        ws_suggest,
        ws_mix_and_match,
        ws_grams,
        ws_import_preview,
        ws_import_apply,
        ws_tobaccos_export,
        ws_shelf_export,
        ws_shelf_import,
        ws_used_up,
        ws_opened,
        ws_take_grams,
        ws_undo_take,
        ws_subscribe,
        ws_set_source,
        ws_mix_save,
        ws_mix_delete,
        ws_mix_variant,
        ws_set_avoid,
        ws_guest_save,
        ws_guest_delete,
        ws_head_save,
        ws_head_delete,
        ws_substitutes,
        ws_events,
        ws_extra_save,
        ws_diary_add,
        ws_template_save,
        ws_template_delete,
        ws_template_draft,
        ws_shopping,
        ws_shopping_add,
        ws_set_todo_list,
        ws_set_view,
        ws_bag,
        ws_backup_export,
        ws_backup_preview,
        ws_backup_restore,
        ws_diary_delete,
        ws_stats,
        ws_mix_share,
        ws_mix_decode,
        ws_mix_import,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the panel needs to start."""
    store = _store(hass)
    await async_refresh(hass, store, force=True)
    known = store.tobaccos()
    tobaccos = [_tobacco_json(store, t) for t in known]
    infos, lasts = store.infos(), store.lasts(known, dt_util.utcnow())
    for tobacco, data in zip(known, tobaccos, strict=True):
        data["low"] = store.is_low(tobacco, infos.get(tobacco.id))
        data["lasts_days"] = lasts.get(tobacco.id)
    connection.send_result(
        msg["id"],
        {
            "tobaccos": tobaccos,
            "products": {tid: _info_json(info) for tid, info in infos.items()},
            "larder": _larder_json(store, tobaccos),
            "notes": [
                {"key": key, "family": family_of(key), "de": label_of(key, "de"), "en": label_of(key, "en")}
                for key in sorted(NOTES, key=lambda k: (FAMILIES.index(family_of(k)), k))
            ],
            "mixes": _mixes_json(store),
            "heads": store.heads,
            "extras": store.extras,
            "packs": store.packs(),
            "pack_data": store.pack_data(),
            "bookings": store.bookings_json(),
            "diary_hints": store.diary_hints(),
            "taste": _taste_json(store),
            "families": list(FAMILIES),
            "templates": _templates_json(store),
            "bases": list(BASES),
            "strengths": list(STRENGTHS),
            "bowl_g": usual_bowl(store),
            "todo_list": store.todo_list,
            "mixer_view": store.mixer_view,
            "avoid": store.avoid,
            "guests": store.guests,
            "bag": store.bag,
        },
    )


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
            "taste": _taste_json(store),
            "diary_hints": store.diary_hints(),
            "bookings": store.bookings_json(),
        },
    )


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


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/suggest",
        vol.Required("selected"): vol.All([str], vol.Length(max=MAX_SELECTION)),
        vol.Optional("limit", default=10): vol.All(int, vol.Range(min=1, max=50)),
        vol.Optional("only_shelf", default=True): bool,
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_suggest(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What fits to the selection? Also scores the selection itself."""
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, msg["selected"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    wishes = wishes_for(store, msg["without"], msg["guests"])
    pool = wishes.pool(store.tobaccos())
    ranked = suggest(
        chosen,
        pool,
        limit=msg["limit"],
        stock_only=msg["only_shelf"],
        ratings=store.ratings(),
        bonus=wishes.bonus(pool),
    )
    connection.send_result(
        msg["id"],
        {
            "suggestions": [
                {
                    "id": s.tobacco.id,
                    "score": s.score,
                    "reasons": _reasons_json(s.reasons),
                    "warnings": list(s.warnings),
                }
                for s in ranked
            ],
            "mix": _mix_json(chosen) if len(chosen) >= 2 else None,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_and_match",
        vol.Optional("start"): str,
        vol.Optional("size", default=3): vol.All(int, vol.Range(min=2, max=4)),
        vol.Optional("template"): vol.All(str, vol.Length(max=40)),
        vol.Optional("use_up", default=False): bool,
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_mix_and_match(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A fresh mix around the chosen tobacco (or around a random one from the shelf).

    With ``template`` (a template id, or ``auto`` to let the mixer choose) the mix follows that recipe
    template and ``size`` is ignored; the answer then also names the template that was used.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    try:
        mix, used = make_mix(
            store,
            start_id=msg.get("start"),
            size=msg["size"],
            template=msg.get("template"),
            use_up=msg["use_up"],
            wishes=wishes_for(store, msg["without"], msg["guests"]),
        )
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    result: dict[str, Any] = {"mix": _mix_result(mix) if mix is not None else None}
    if msg.get("template") is not None:
        result["template"] = used
    if msg["use_up"] and mix is not None:
        reasons = use_up_reasons(store, list(mix.tobaccos))
        result["use_up"] = [
            {"id": t.id, "reasons": [{"kind": u.kind, "value": u.value} for u in reasons[t.id]]}
            for t in mix.tobaccos
            if t.id in reasons
        ]
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/grams",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("total_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
        vol.Optional("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_grams(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """How many grams of which tobacco (one decimal place), and what is missing in stock."""
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    shares = msg.get("shares")
    if shares is not None and (len(shares) != len(chosen) or sum(shares) <= 0):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Invalid shares")
        return
    shares = shares or list(build_mix(chosen).shares)
    try:
        grams = split_grams(msg["total_g"], shares)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    short = [{"id": t.id, "missing_g": missing} for t, missing in stock_shortages(chosen, grams)]
    connection.send_result(msg["id"], {"grams": list(grams), "shares": shares, "short": short})


MAX_IMPORT = 3000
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
    plan = plan_import(msg["items"], {t.id: t for t in store.tobaccos()}, stock_from_larder=store.larder_active())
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
    items = export_items(t for t in store.tobaccos() if not store.is_placeholder(t.id))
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
    plan = split_shelf(plan_import(msg["items"], {t.id: t for t in store.tobaccos()}), store.owned)
    if "apply" not in msg:
        connection.send_result(msg["id"], plan)
        return
    chosen = set(msg["apply"])
    put = [e["key"] for e in plan["put"] if e["key"] in chosen]
    create = [{**e, "on_stock": True} for e in plan["unknown"] if e["key"] in chosen]
    if put:
        store.set_owned(put, True)
    if create:
        store.import_entries(create)
    connection.send_result(msg["id"], {"put": len(put), "created": len(create)})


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
    if not store.larder_active():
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
    store.log_event("used_up", [tobacco_id])
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"source": "larder", "product": line.product})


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
    if not store.larder_can("open"):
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
            "source": "larder",
            "already_open": already,
            "product": str(answer.get("product") or line.product),
            "area": str(answer.get("area") or ""),
            "best_before": str(answer.get("best_before") or "")[:10],
        },
    )


def _key_for(store: HookahStore, key: str | None, ids: list[str]) -> str:
    """The saved variation the dashboard means, else the mix with these tobaccos."""
    known = store.mixes.get(key) if key else None
    return key if key and known and set(ids) <= set(known["ids"]) else mix_key(ids)


def _note_booking(
    store: HookahStore, key: str, wanted: list[dict[str, Any]], booked: list[dict[str, Any]], booking_id: str
) -> bool:
    """Write a deduction into the diary of the mix (the mix is saved for it); True if something was booked."""
    grams = sum(b["grams"] for b in booked)
    if grams <= 0:
        return False
    data = store.pack_data()
    costs = []
    for b in booked:
        price, size = ((data.get(b["id"]) or {}).get(k) for k in ("price", "pack_g"))
        size = size or store.pack_g
        if b["grams"] > 0:
            costs.append(b["grams"] / size * price if price and size else None)
    if key not in store.mixes:
        ids = [i["tobacco_id"] for i in wanted]
        total = sum(i["grams"] for i in wanted)
        store.save_mix(ids, shares=[i["grams"] / total * 100 for i in wanted], total_g=total)
    cost = None if None in costs else sum(costs)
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
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_take_grams(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Deduct the grams of a mix in Larder (7.15). Only on an explicit, confirmed click in the panel.

    The tobaccos are taken one after the other, so the answer says for every one what really happened. With
    ``strict`` (7.16) it is all or nothing: if one is short, what was booked before is taken back.
    """
    async with _store(hass).busy:  # one booking after the other, also from two open dashboards
        await _take_grams(hass, connection, msg)


async def _take_grams(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    store = _store(hass)
    await async_refresh(hass, store)
    ids = [i["tobacco_id"] for i in msg["items"]]
    if _pick(store, ids) is None or len(set(ids)) != len(ids):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "unknown tobacco")
        return
    if not store.larder_can("grams"):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, "Larder 7.15.1 or newer is needed")
        return
    strict = msg["strict"] and store.larder_can("strict") and store.larder_can("undo")
    key, context = _key_for(store, msg.get("key"), ids), connection.context(msg)
    saved = store.mixes.get(key)
    by_id = {t.id: label(t) for t in store.tobaccos()}
    note = f"Mix: {(saved or {}).get('name') or ' + '.join(by_id[i] for i in ids)}"[:200]
    results: list[dict[str, Any]] = []
    booked: list[dict[str, Any]] = []
    failed = False
    for item in msg["items"]:
        tid, grams = item["tobacco_id"], round(item["grams"], 1)
        line = store.larder_line(tid)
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
    booking = store.add_booking(key, booked)
    noted = msg["diary"] and _note_booking(store, key, msg["items"], booked, booking["id"] if booking else "")
    if not noted and any(b["grams"] > 0 for b in booked):
        store.count_booking(key)
    await async_refresh(hass, store, force=True)
    connection.send_result(
        msg["id"],
        {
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
    if booking is None or not store.larder_can("undo"):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to undo")
        return
    results: list[dict[str, Any]] = []
    done: list[dict[str, Any]] = []
    for item in reversed(booking["items"]):
        try:
            await async_undo(hass, store, item["undo_id"], connection.context(msg))
        except LarderActionError as err:
            results.append({"id": item["id"], "grams": item["grams"], "error": str(err)})
            continue
        results.append({"id": item["id"], "grams": item["grams"]})
        done.append(item)
    store.drop_undone({i["undo_id"] for i in done})
    store.log_event("undone", [i["id"] for i in done])
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"results": results[::-1]})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@websocket_api.require_admin
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell an open dashboard when the stock in Larder changed."""

    @callback
    def changed() -> None:
        connection.send_event(msg["id"], {"changed": "stock"})

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_STOCK, changed)
    connection.send_result(msg["id"])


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


# ---- unwanted flavours and guests ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_avoid", vol.Required("avoid"): _WISH_LIST})
@websocket_api.require_admin
@callback
def ws_set_avoid(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The flavours that must never be in a mix."""
    connection.send_result(msg["id"], {"avoid": _store(hass).set_avoid(msg["avoid"])})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/guest_save",
        vol.Optional("guest_id"): str,
        vol.Required("name"): vol.All(str, vol.Length(max=MAX_GUEST_NAME)),
        vol.Optional("likes", default=list): _WISH_LIST,
        vol.Optional("dislikes", default=list): _WISH_LIST,
    }
)
@websocket_api.require_admin
@callback
def ws_guest_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change a guest."""
    try:
        guest = _store(hass).save_guest(msg.get("guest_id"), msg["name"], msg["likes"], msg["dislikes"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"guest": guest})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/guest_delete", vol.Required("guest_id"): str})
@websocket_api.require_admin
@callback
def ws_guest_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a guest."""
    if not _store(hass).delete_guest(msg["guest_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown guest")
        return
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/head_save",
        vol.Optional("head_id"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("grams"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=200)),
        vol.Optional("count", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=10)),
        vol.Optional("default", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_head_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change a bowl / pod profile (grams per piece and how many pieces are usually used)."""
    store = _store(hass)
    if not msg["name"].strip():
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Name is empty")
        return
    head = store.save_head(msg.get("head_id"), msg["name"], msg["grams"], msg["count"], msg["default"])
    if head is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Too many head profiles")
        return
    connection.send_result(msg["id"], {"head": head, "heads": store.heads})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/head_delete", vol.Required("head_id"): str})
@websocket_api.require_admin
@callback
def ws_head_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove a bowl / pod profile."""
    store = _store(hass)
    if not store.delete_head(msg["head_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {"heads": store.heads})


# ---- own recipe templates ----
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/template_save",
        vol.Optional("template_id"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Required("name"): vol.All(str, vol.Length(min=1, max=MAX_TEMPLATE_NAME)),
        vol.Required("direction"): str,
        vol.Required("slots"): vol.All([dict], vol.Length(min=2, max=5)),
    }
)
@websocket_api.require_admin
@callback
def ws_template_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add or change an own recipe template."""
    store = _store(hass)
    try:
        saved = store.save_template(msg.get("template_id"), msg["name"], msg["direction"], msg["slots"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {"template": saved, "templates": _templates_json(store)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/template_delete", vol.Required("template_id"): str})
@websocket_api.require_admin
@callback
def ws_template_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove an own recipe template; the built-in ones stay."""
    store = _store(hass)
    if not store.delete_template(msg["template_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Nothing to delete")
        return
    connection.send_result(msg["id"], {"templates": _templates_json(store)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/template_draft",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
    }
)
@websocket_api.require_admin
@callback
def ws_template_draft(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The pattern behind a mix as a draft for an own template; nothing is saved."""
    chosen = _pick(_store(hass), msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    connection.send_result(msg["id"], {"draft": template_from_mix(chosen)})


# ---- what to buy ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/shopping"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shopping(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tobaccos that are missing for good mixes, and those that would go best with the shelf."""
    store = _store(hass)
    await async_refresh(hass, store)
    tobaccos = {t.id: t for t in store.tobaccos()}
    shelf = [t for t in tobaccos.values() if t.available]
    rest = [t for t in tobaccos.values() if not t.available]
    ratings = store.ratings()
    useful = await hass.async_add_executor_job(lambda: most_useful(shelf, rest, ratings=ratings))
    connection.send_result(
        msg["id"],
        {
            "shelf": len(shelf),
            "missing": [
                {"id": tid, "mixes": [{"key": entry_key(m), "ids": m["ids"], "name": m["name"]} for m in mixes]}
                for tid, mixes in missing_in_mixes(store.history(), tobaccos)
            ],
            "useful": [
                {
                    "id": u.tobacco.id,
                    "pairs": len(u.partners),
                    "partners": list(u.partners[:3]),
                    "new_notes": list(u.new_notes),
                }
                for u in useful
            ],
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/shopping_add", vol.Required("tobacco_id"): vol.All(str, vol.Length(max=200))}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shopping_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put a tobacco on the shopping list, only on a click: Larder chooses the list (7.17), else the user's."""
    store = _store(hass)
    chosen = _pick(store, [msg["tobacco_id"]])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    context = connection.context(msg)
    try:
        if store.larder_can("shopping"):
            line = store.larder_line(chosen[0].id)
            product, brand = (line.product, line.brand) if line else (chosen[0].name, chosen[0].brand)
            answer = await async_shopping_list(hass, store, product, brand, context)
            result = {"item": str(answer.get("item") or product), "already": bool(answer.get("already"))}
            entity = str(answer.get("list") or "")
        else:
            entity = store.todo_list
            if not entity or hass.states.get(entity) is None:
                connection.send_error(msg["id"], "no_list", "Choose a to-do list first")
                return
            item = label(chosen[0])
            result = {"item": item, "already": not await async_todo_add(hass, entity, item, context)}
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
        return
    state = hass.states.get(entity) if entity else None
    connection.send_result(msg["id"], {**result, "list": state.name if state else entity})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_todo_list",
        vol.Required("entity_id"): vol.Any("", vol.All(cv.entity_id, vol.Match(r"^todo\."))),
    }
)
@websocket_api.require_admin
@callback
def ws_set_todo_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Choose the to-do list for the shopping when Larder does not do it."""
    _store(hass).set_todo_list(msg["entity_id"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/set_view", vol.Required("view"): vol.In(MIXER_VIEWS)}
)
@websocket_api.require_admin
@callback
def ws_set_view(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Choose how the panel draws a mix."""
    _store(hass).set_mixer_view(msg["view"])
    connection.send_result(msg["id"], {})


# ---- travel bag ----
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/bag",
        vol.Required("bowls"): vol.All({str: vol.All(int, vol.Range(min=0, max=99))}, vol.Length(max=1000)),
        vol.Optional("bowl_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_bag(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Remember the bowls per mix for a trip and add up what to take along. Nothing is booked."""
    store = _store(hass)
    await async_refresh(hass, store)
    store.set_bag(msg["bowls"], msg.get("bowl_g"))
    tobaccos = {t.id: t for t in store.tobaccos()}
    wanted = []
    for key, bowls in store.bag["bowls"].items():
        mix = store.mixes[key]
        if any(i not in tobaccos for i in mix["ids"]):
            continue
        shares = mix["shares"] or list(build_mix([tobaccos[i] for i in mix["ids"]]).shares)
        wanted.append((mix["ids"], shares, bowls))
    connection.send_result(
        msg["id"], {"bag": store.bag, **pack_bag(wanted, tobaccos, store.bag["bowl_g"] or usual_bowl(store))}
    )


# ---- backup and restore ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_export"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_backup_export(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Everything the user entered as the content of one file."""
    integration = await async_get_integration(hass, DOMAIN)
    connection.send_result(msg["id"], {"backup": backup.export(_store(hass), str(integration.version or ""))})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_preview", vol.Required("backup"): dict})
@websocket_api.require_admin
@callback
def ws_backup_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What is in a backup file next to what is there now; nothing is changed."""
    try:
        connection.send_result(msg["id"], backup.preview(_store(hass), msg["backup"]))
    except backup.BackupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/backup_restore",
        vol.Required("backup"): dict,
        vol.Required("confirm"): vol.All(bool, True),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_backup_restore(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Replace the user's data by a backup file. Larder is not touched."""
    store = _store(hass)
    try:
        data = backup.read(msg["backup"])
    except backup.BackupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    store.restore(data)
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"restored": backup.counts(store.user_data())})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/substitutes",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("missing"): str,
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_substitutes(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Stand-ins from the shelf for one tobacco of a mix that is missing."""
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, msg["ids"])
    if chosen is None or msg["missing"] not in msg["ids"]:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    missing = next(t for t in chosen if t.id == msg["missing"])
    others = [t for t in chosen if t.id != missing.id]
    wishes = wishes_for(store, msg["without"], msg["guests"])
    pool = wishes.pool(store.tobaccos())
    found = substitutes(missing, others, pool, ratings=store.ratings(), bonus=wishes.bonus(pool))
    connection.send_result(
        msg["id"],
        {
            "missing": missing.id,
            "substitutes": [
                {
                    "id": s.tobacco.id,
                    "score": s.score,
                    "similarity": s.similarity,
                    "reasons": _reasons_json(s.reasons),
                }
                for s in found
            ],
        },
    )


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
    bookings, tobacco_of = store.bookings_of() if store.larder_can("history") else ([], {})
    smoked = {tid for b in bookings if (tid := tobacco_of.get((b.product, b.brand)))}
    stats = build_stats(mixes, store.events, store.tobaccos(), now, msg["range"], smoked=smoked)
    if store.larder_can("history"):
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


def _share_items(
    store: HookahStore, ids: list[str], shares: list[float] | None
) -> list[tuple[str, str, float | None]] | None:
    chosen = _pick(store, ids)
    if chosen is None or len(set(ids)) != len(ids):
        return None
    use = shares if shares is not None and len(shares) == len(ids) else [None] * len(ids)
    return [(t.brand, t.name, None if s is None else round(float(s), 1)) for t, s in zip(chosen, use, strict=True)]


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_share",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Optional("shares"): vol.All([vol.Coerce(float)], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Optional("total_g"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=500)),
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("note", default=""): vol.All(str, vol.Length(max=300)),
        vol.Optional("lang", default="en"): vol.In(["de", "en"]),
    }
)
@websocket_api.require_admin
@callback
def ws_mix_share(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A text and a compact code for a mix; only names, shares and grams."""
    items = _share_items(_store(hass), msg["ids"], msg.get("shares"))
    if items is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    name, note = " ".join(msg["name"].split()), msg["note"].strip()
    text = share_text(items, name, note, msg.get("total_g"), msg["lang"])
    # the QR code goes without the note: it can be private, and it makes the picture dense
    short = encode_share(items, name, "", msg.get("total_g"))
    connection.send_result(
        msg["id"],
        {"text": text, "code": text.rsplit(": ", 1)[-1], "qr_code": short, "qr_link": f"{SHARE_URL}#{short}"},
    )


def _preview(store: HookahStore, text: str) -> dict[str, Any]:
    mix = decode_share(text)
    known = {tobacco_id(t.brand, t.name): t.id for t in store.tobaccos()}
    for item in mix["items"]:
        item["id"] = known.get(tobacco_id(item["brand"], item["name"]))
    ids = [i["id"] or tobacco_id(i["brand"], i["name"]) for i in mix["items"]]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate tobacco")
    return {**mix, "unknown": sum(1 for i in mix["items"] if i["id"] is None)}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mix_decode", vol.Required("text"): str})
@websocket_api.require_admin
@callback
def ws_mix_decode(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read a shared mix and say which tobaccos are known; nothing is saved."""
    try:
        connection.send_result(msg["id"], _preview(_store(hass), msg["text"]))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_import",
        vol.Required("text"): str,
        vol.Optional("add_unknown", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_mix_import(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a shared mix to "My mixes". Unknown tobaccos are only added (without notes, not on the shelf) when asked."""
    store = _store(hass)
    try:
        preview = _preview(store, msg["text"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    if preview["unknown"] and not msg["add_unknown"]:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "unknown tobaccos")
        return
    if preview["unknown"]:
        store.import_entries([{"brand": i["brand"], "name": i["name"]} for i in preview["items"] if i["id"] is None])
    ids = [i["id"] or tobacco_id(i["brand"], i["name"]) for i in preview["items"]]
    shares = [i["share"] for i in preview["items"]]
    entry = store.save_mix(
        ids,
        shares=None if any(s is None for s in shares) else shares,
        total_g=preview["total_g"],
        name=preview["name"] or "Imported mix",
        note=preview["note"],
    )
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "added": preview["unknown"]})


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


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/diary_add",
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
    }
)
@websocket_api.require_admin
@callback
def ws_diary_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Note how a session with a saved mix went: setup, heat-up, smoking (coals or e-HMD degrees) and a result."""
    store = _store(hass)
    if msg["key"] not in store.mixes:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
        return
    entry = store.add_diary(
        msg["key"], setup=msg.get("setup"), start=msg.get("start"), smoke=msg.get("smoke"), result=msg["result"]
    )
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Empty entry")
        return
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "hints": store.diary_hints()})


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
