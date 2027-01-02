"""Commands of the mixer: suggestions, mix and match, grams, stand-ins."""

from __future__ import annotations

from functools import partial
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN
from ..engine import (
    BALANCE_LIMIT,
    Mix,
    Substitute,
    Suggestion,
    balance,
    read_mood,
    split_grams,
    stock_shortages,
    substitutes,
    suggest,
    suits,
    use_rest,
)
from ..engine.compare import describe
from ..engine.tuning import loudness
from ..larder_source import async_refresh
from ..mixer_data import mixer_data, rests_of
from ..mixing import WEAK_SCORE, make_mix, mix_of_both, start_shares, use_up_reasons, wishes_for
from ..store.common import MIXER_VIEWS
from .common import (
    _WISH_LIST,
    _WISHES,
    MAX_SELECTION,
    _habits_json,
    _mix_json,
    _mix_result,
    _pick,
    _reasons_json,
    _store,
)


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
    data = mixer_data(store, visit=True)
    wishes = wishes_for(data, msg["without"], msg["guests"], msg["wanted"], msg["mood"])

    def search() -> list[Suggestion]:
        pool = wishes.pool(list(data.tobaccos))
        return suggest(
            chosen,
            pool,
            limit=msg["limit"],
            stock_only=msg["only_shelf"],
            ratings=data.ratings,
            bonus=wishes.bonus(pool),
            blocked=data.blocked,
        )

    ranked = await hass.async_add_executor_job(search)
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
            "mix": _mix_json(chosen, store.moves()) if len(chosen) >= 2 else None,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_and_match",
        vol.Optional("start"): str,
        vol.Optional("keep", default=list): vol.All([str], vol.Length(max=MAX_SELECTION)),
        vol.Optional("lead", default=True): bool,
        vol.Optional("held", default=dict): {str: vol.All(vol.Coerce(float), vol.Range(min=0, max=100))},
        vol.Optional("size", default=3): vol.All(int, vol.Range(min=2, max=MAX_SELECTION)),
        vol.Optional("template"): vol.All(str, vol.Length(max=40)),
        vol.Optional("use_up", default=False): bool,
        vol.Optional("use_rest", default=False): bool,
        vol.Optional("both", default=False): bool,
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_mix_and_match(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A fresh mix around the chosen tobacco (or around a random one from the shelf).

    All tobaccos in ``keep`` stay in the mix, the others are drawn.

    With ``template`` (a template id, or ``auto`` to let the mixer choose) the mix follows that recipe
    template and ``size`` is ignored; the answer then also names the template that was used.

    ``both``: at least one tobacco from the own shelf and one the friend brought along; ``both`` in the answer says
    whether that worked.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    data = mixer_data(store, visit=True)
    wishes = wishes_for(data, msg["without"], msg["guests"], msg["wanted"], msg["mood"])
    draw = partial(
        make_mix,
        data,
        start_id=msg.get("start"),
        keep=msg["keep"],
        lead=msg["lead"],
        size=msg["size"],
        template=msg.get("template"),
        use_up=msg["use_up"],
        use_rest=msg["use_rest"],
        wishes=wishes,
        held=msg["held"],
    )

    brought = store.brought() if msg["both"] else set()
    together = partial(
        mix_of_both, draw, wishes.drawable(list(data.tobaccos)), brought, msg.get("start"), msg["keep"], data.blocked
    )

    def search() -> tuple[Mix | None, str | None, bool]:
        if brought and (found := together())[0] is not None:
            return *found, False
        mix, used = draw()
        if mix is not None:
            return mix, used, False
        return *draw(min_score=WEAK_SCORE), True  # better a so-so mix that says so than none at all

    try:
        mix, used, weak = await hass.async_add_executor_job(search)
    except LookupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    if mix is not None:
        store.add_recent([t.id for t in mix.tobaccos])
    result: dict[str, Any] = {"mix": _mix_result(mix) if mix is not None else None}
    if brought:
        ids = {t.id for t in mix.tobaccos} if mix is not None else set()
        result["both"] = bool(ids & brought) and bool(ids - brought)
    if weak:
        result["weak"] = mix is not None
        result["left"] = sum(1 for t in wishes.drawable(list(data.tobaccos)) if t.notes)
    if msg.get("template") is not None:
        result["template"] = used
    if msg["use_up"] and mix is not None:
        reasons = use_up_reasons(data, list(mix.tobaccos))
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
    shares = shares or start_shares(store, chosen)
    try:
        grams = split_grams(msg["total_g"], shares)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    short = [{"id": t.id, "missing_g": missing} for t, missing in stock_shortages(chosen, grams)]
    # whether it is too sweet or too sharp depends on the shares that are set, the score does not
    value, taste = balance(chosen, shares, [loudness(t, store.levels()) for t in chosen])
    connection.send_result(
        msg["id"],
        {
            "grams": list(grams),
            "shares": shares,
            "short": short,
            "taste": taste if value < BALANCE_LIMIT else None,
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/rest_shares",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Required("total_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
        vol.Optional("fixed", default=list): [str],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_rest_shares(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Shares with which the nearly empty tobaccos of a mix are used up. Nothing is deducted or saved."""
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, msg["ids"])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    if len(msg["shares"]) != len(chosen) or sum(msg["shares"]) <= 0:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Invalid shares")
        return
    rests = rests_of(store, chosen)
    shares = use_rest(chosen, msg["shares"], msg["total_g"], rests, msg["fixed"]) if rests else msg["shares"]
    connection.send_result(msg["id"], {"shares": list(shares), "rests": rests})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mood",
        vol.Required("text"): vol.All(str, vol.Length(max=200)),
        vol.Optional("find", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_mood(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """How a few words such as "fresh with mango" are understood; with ``find`` the saved mixes per word."""
    store = _store(hass)
    words, unknown = read_mood(msg["text"])
    out: list[dict[str, Any]] = [
        {"text": w.text, "mood": w.mood, "note": w.note, "no": w.no, "want": list(w.want), "strength": w.strength}
        for w in words
    ]
    if msg["find"] and words:
        by_id = {t.id: t for t in store.tobaccos()}
        mixes = [(k, m) for k, m in store.mixes.items() if all(i in by_id for i in m["ids"])]
        for entry, word in zip(out, words, strict=True):
            entry["keys"] = [k for k, m in mixes if suits(word, [by_id[i] for i in m["ids"]], m["shares"])]
    connection.send_result(msg["id"], {"words": out, "unknown": unknown})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/habits_set",
        vol.Optional("on"): bool,
        vol.Optional("forget", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_habits_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Learn from the shares of kept mixes or not; ``forget`` starts again."""
    store = _store(hass)
    store.set_habits(msg.get("on"), msg["forget"])
    connection.send_result(msg["id"], {"habits": _habits_json(store)})


# ---- unwanted flavours and guests ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/set_avoid", vol.Required("avoid"): _WISH_LIST})
@websocket_api.require_admin
@callback
def ws_set_avoid(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The flavours that must never be in a mix."""
    connection.send_result(msg["id"], {"avoid": _store(hass).set_avoid(msg["avoid"])})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/set_view", vol.Required("view"): vol.In(MIXER_VIEWS)}
)
@websocket_api.require_admin
@callback
def ws_set_view(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Choose how the panel draws a mix."""
    _store(hass).set_mixer_view(msg["view"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/substitutes",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Required("missing"): str,
        vol.Optional("others", default=False): bool,
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_substitutes(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Stand-ins from the shelf for one tobacco of a mix.

    With ``others`` the answer also names a few that taste different, but go well with the rest.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    chosen = _pick(store, msg["ids"])
    if chosen is None or msg["missing"] not in msg["ids"]:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    missing = next(t for t in chosen if t.id == msg["missing"])
    others = [t for t in chosen if t.id != missing.id]
    data = mixer_data(store, visit=True)
    wishes = wishes_for(data, msg["without"], msg["guests"], msg["wanted"], msg["mood"])

    def search() -> tuple[list[Substitute], list[Suggestion]]:
        pool = wishes.pool(list(data.tobaccos))
        nudge = {"ratings": data.ratings, "bonus": wishes.bonus(pool), "blocked": data.blocked}
        found = substitutes(missing, others, pool, **nudge)
        if not msg["others"]:
            return found, []
        seen = {missing.id, *(s.tobacco.id for s in found)}
        rest = [t for t in pool if t.id not in seen and t.notes]
        return found, suggest(others, rest, limit=5, **nudge)

    found, fitting = await hass.async_add_executor_job(search)
    more: dict[str, Any] = {}
    if msg["others"]:
        more["others"] = [{"id": s.tobacco.id, "score": s.score, "reasons": _reasons_json(s.reasons)} for s in fitting]
    connection.send_result(
        msg["id"],
        {
            **more,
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


_COMPARED = vol.Schema(
    {
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Optional("shares"): vol.All([vol.All(vol.Coerce(float), vol.Range(min=0))], vol.Length(min=2)),
    }
)


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/compare", vol.Required("mixes"): vol.All([_COMPARED], vol.Length(min=2, max=2))}
)
@websocket_api.require_admin
@callback
def ws_compare(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Two mixes side by side: score, strength, balance, leaf and flavours of each."""
    store, out = _store(hass), []
    for mix in msg["mixes"]:
        chosen = _pick(store, mix["ids"])
        if chosen is None:
            connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
            return
        shares = mix.get("shares") or start_shares(store, chosen)
        if len(shares) != len(chosen) or sum(shares) <= 0:
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Invalid shares")
            return
        out.append({"shares": list(shares), **describe(chosen, shares, [loudness(t, store.levels()) for t in chosen])})
    connection.send_result(msg["id"], {"mixes": out})
