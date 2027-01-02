"""Commands for what to buy, the shopping list and the travel bag."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv

from ..const import DOMAIN
from ..engine import missing_in_mixes, most_useful, never_drawn, pack_bag
from ..larder_source import LarderActionError, async_refresh, async_shopping_list, async_todo_add
from ..mixer_data import usual_bowl
from ..mixing import label, start_shares
from ..store import HookahStore
from ..store.common import entry_key
from .common import _pick, _store


# ---- what to buy ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/shopping"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shopping(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tobaccos that are missing for good mixes, and those that would go best with the shelf."""
    store = _store(hass)
    await async_refresh(hass, store)
    tobaccos, brought = {t.id: t for t in store.tobaccos()}, store.brought()
    theirs = brought | {i for m in store.history() for e in m.get("diary", []) for i in e["brought"]}
    shelf = [t for t in tobaccos.values() if t.available]
    disliked = {i for i, e in store.opinions.items() if never_drawn(e) or e.get("taste") == 1}
    rest = [t for t in tobaccos.values() if not t.available and t.id not in disliked | brought]
    ratings = store.ratings()
    useful = await hass.async_add_executor_job(lambda: most_useful(shelf, rest, ratings=ratings))
    connection.send_result(
        msg["id"],
        {
            "shelf": len(shelf),
            "missing": [
                {"id": tid, "mixes": [{"key": entry_key(m), "ids": m["ids"], "name": m["name"]} for m in mixes]}
                for tid, mixes in missing_in_mixes(store.history(), tobaccos, never=theirs)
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


class NoListError(Exception):
    """Nobody chose a to-do list, and Larder does not do it."""


async def async_put_on_list(
    hass: HomeAssistant, store: HookahStore, product: str, brand: str, item: str, context: Context
) -> dict[str, Any]:
    """Put a line on the shopping list: Larder chooses the list (7.17), else the user's to-do list."""
    if store.larder_can("shopping"):
        answer = await async_shopping_list(hass, store, product, brand, context)
        result = {"item": str(answer.get("item") or product), "already": bool(answer.get("already"))}
        entity = str(answer.get("list") or "")
    else:
        entity = store.todo_list
        if not entity or hass.states.get(entity) is None:
            raise NoListError
        result = {"item": item, "already": not await async_todo_add(hass, entity, item, context)}
    state = hass.states.get(entity) if entity else None
    return {**result, "list": state.name if state else entity}


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/shopping_add", vol.Required("tobacco_id"): vol.All(str, vol.Length(max=200))}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_shopping_add(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put a tobacco on the shopping list, only on a click."""
    store = _store(hass)
    chosen = _pick(store, [msg["tobacco_id"]])
    if chosen is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    line = store.larder_line(chosen[0].id) if store.larder_can("shopping") else None
    product, brand = (line.product, line.brand) if line else (chosen[0].name, chosen[0].brand)
    try:
        result = await async_put_on_list(hass, store, product, brand, label(chosen[0]), connection.context(msg))
    except NoListError:
        connection.send_error(msg["id"], "no_list", "Choose a to-do list first")
    except LarderActionError as err:
        connection.send_error(msg["id"], websocket_api.ERR_UNKNOWN_ERROR, str(err))
    else:
        connection.send_result(msg["id"], result)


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
    wanted, made, count, each = [], {}, 0, store.bag["bowl_g"] or usual_bowl(store)
    for key, bowls in store.bag["bowls"].items():
        mix = store.mixes[key]
        if any(i not in tobaccos for i in mix["ids"]):
            continue
        count += bowls
        if grams := min(bowls * each, store.in_jars(key)):  # what is mixed already needs no tobacco
            made[key] = round(grams, 1)
        shares = mix["shares"] or start_shares(store, [tobaccos[i] for i in mix["ids"]])
        wanted.append((mix["ids"], shares, bowls - grams / each))
    connection.send_result(
        msg["id"],
        {
            "bag": store.bag,
            **pack_bag(wanted, tobaccos, each),
            "bowls": count,
            "made": made,
        },
    )
