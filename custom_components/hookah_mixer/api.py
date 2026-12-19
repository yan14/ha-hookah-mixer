"""WebSocket commands used by the dashboard panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .engine import (
    BASES,
    FAMILIES,
    NOTES,
    STRENGTHS,
    TEMPLATES,
    Mix,
    Tobacco,
    assign_roles,
    build_mix,
    default_shares,
    family_of,
    label_of,
    mix_and_match,
    mix_from_template,
    mix_score,
    plan_import,
    split_grams,
    stock_shortages,
    substitutes,
    suggest,
    summarize,
    taste_profile,
)
from .larder_source import async_refresh
from .store import MAX_NAME, MAX_NOTE, HookahStore, mix_key

MAX_SELECTION = 6


def _store(hass: HomeAssistant) -> HookahStore:
    return hass.data[DOMAIN]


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


def _larder_json(store: HookahStore, tobaccos: list[dict[str, Any]]) -> dict[str, Any]:
    """Where the shelf comes from, for the dashboard."""
    active = store.larder_active()
    known = store.known_places()
    return {
        "enabled": store.use_larder,
        "status": "off" if not store.use_larder else ("ok" if active else "unavailable"),
        "areas": store.larder_areas(),
        "selected": [a for a in store.areas if a in known],
        "new": sum(1 for t in tobaccos if t["from_larder"]),
        "no_grams": [t["id"] for t in tobaccos if active and t["owned"] and t["stock_g"] is None],
    }


def _mixes_json(store: HookahStore) -> list[dict[str, Any]]:
    return [{"key": mix_key(m["ids"]), **m} for m in store.history()]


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


def _templates_json() -> list[dict[str, Any]]:
    """The recipe templates; the dashboard writes the names and descriptions in the user's language."""
    return [
        {
            "id": t.id,
            "direction": t.direction,
            "slots": [{"role": s.role, "families": sorted(s.families), "optional": s.optional} for s in t.slots],
        }
        for t in TEMPLATES
    ]


def _mix_result(mix: Mix) -> dict[str, Any]:
    return {
        "ids": [t.id for t in mix.tobaccos],
        "score": mix.score,
        "shares": list(mix.shares),
        "warnings": list(mix.warnings),
    }


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all commands."""
    for handler in (
        ws_state,
        ws_set_owned,
        ws_save,
        ws_delete,
        ws_suggest,
        ws_mix_and_match,
        ws_grams,
        ws_import_preview,
        ws_import_apply,
        ws_used_up,
        ws_set_source,
        ws_mix_save,
        ws_mix_delete,
        ws_head_save,
        ws_head_delete,
        ws_substitutes,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the panel needs to start."""
    store = _store(hass)
    await async_refresh(hass, store, force=True)
    tobaccos = [_tobacco_json(store, t) for t in store.tobaccos()]
    connection.send_result(
        msg["id"],
        {
            "tobaccos": tobaccos,
            "larder": _larder_json(store, tobaccos),
            "notes": [
                {"key": key, "family": family_of(key), "de": label_of(key, "de"), "en": label_of(key, "en")}
                for key in sorted(NOTES, key=lambda k: (FAMILIES.index(family_of(k)), k))
            ],
            "mixes": _mixes_json(store),
            "heads": store.heads,
            "taste": _taste_json(store),
            "families": list(FAMILIES),
            "templates": _templates_json(),
            "bases": list(BASES),
            "strengths": list(STRENGTHS),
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
    ranked = suggest(
        chosen, store.tobaccos(), limit=msg["limit"], stock_only=msg["only_shelf"], ratings=store.ratings()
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
    import random

    store = _store(hass)
    await async_refresh(hass, store)
    shelf = [t for t in store.tobaccos() if t.available]
    rng = random.Random()
    template = msg.get("template")
    if template is not None:
        if template != "auto" and template not in {t.id for t in TEMPLATES}:
            connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown template")
            return
        start = None
        if msg.get("start"):
            picked = _pick(store, [msg["start"]])
            if picked is None:
                connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
                return
            start = picked[0]
        made = mix_from_template(template, shelf, start=start, rng=rng, recent=store.recent, ratings=store.ratings())
        if made is None:
            connection.send_result(msg["id"], {"mix": None, "template": None})
            return
        used, mix = made
        store.add_recent([t.id for t in mix.tobaccos])
        connection.send_result(msg["id"], {"mix": _mix_result(mix), "template": used})
        return
    if msg.get("start"):
        picked = _pick(store, [msg["start"]])
        if picked is None:
            connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
            return
        start = picked[0]
    elif shelf:
        start = rng.choice(shelf)
    else:
        connection.send_result(msg["id"], {"mix": None})
        return
    mix = mix_and_match(start, shelf, size=msg["size"], rng=rng, recent=store.recent, ratings=store.ratings())
    if mix is None:
        connection.send_result(msg["id"], {"mix": None})
        return
    store.add_recent([t.id for t in mix.tobaccos])
    connection.send_result(msg["id"], {"mix": _mix_result(mix)})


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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/used_up", vol.Required("tobacco_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_used_up(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A tin is empty: take one pack out of Larder (public action ``larder.take``) or tick the tobacco off.

    Only on an explicit click in the panel. Larder decides about its shopping list itself (per product).
    """
    store = _store(hass)
    await async_refresh(hass, store)
    tobacco_id = msg["tobacco_id"]
    if tobacco_id not in {t.id for t in store.tobaccos()}:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "unknown tobacco")
        return
    if not store.larder_active():
        store.set_owned([tobacco_id], False)
        connection.send_result(msg["id"], {"source": "own"})
        return
    line = store.larder_line(tobacco_id)
    if line is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "not in stock in Larder")
        return
    names = [f"{line.brand} {line.product}".strip(), line.product] if line.brand else [line.product]
    error: Exception | None = None
    for name in names:
        try:
            await hass.services.async_call(
                "larder", "take", {"product": name, "amount": 1, "outcome": "eaten"}, blocking=True
            )
            error = None
            break
        except HomeAssistantError as err:
            error = err
    if error is not None:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(error))
        return
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"source": "larder", "product": line.product})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_source",
        vol.Optional("use_larder"): bool,
        vol.Optional("areas"): vol.All([str], vol.Length(max=200)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_source(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Switch reading from Larder on or off and choose the Larder areas that count."""
    store = _store(hass)
    store.set_source(msg.get("use_larder"), msg.get("areas"))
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
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_NAME)),
        vol.Optional("note"): vol.All(str, vol.Length(max=MAX_NOTE)),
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
    )
    connection.send_result(msg["id"], {"mix": {"key": mix_key(entry["ids"]), **entry}, "taste": _taste_json(store)})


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


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/substitutes",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("missing"): str,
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
    found = substitutes(missing, others, store.tobaccos(), ratings=store.ratings())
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
