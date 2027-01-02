"""The command for an evening with several bowls."""

from __future__ import annotations

from functools import partial
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from ..const import DOMAIN
from ..evening import COURSES, MAX_BOWLS, MIN_BOWLS, plan_evening
from ..larder_source import async_refresh
from ..mixer_data import mixer_data
from ..mixing import wishes_for
from .common import _WISHES, MAX_SELECTION, _pick, _store

_SHARE = vol.All(vol.Coerce(float), vol.Range(min=0, max=100))
_IDS = vol.All([str], vol.Length(min=2, max=MAX_SELECTION))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/evening",
        vol.Required("bowls"): vol.All(int, vol.Range(min=MIN_BOWLS, max=MAX_BOWLS)),
        vol.Required("total_g"): vol.All(vol.Coerce(float), vol.Range(min=1, max=500)),
        vol.Optional("course", default="up"): vol.In(COURSES),
        vol.Optional("size", default=3): vol.All(int, vol.Range(min=2, max=MAX_SELECTION)),
        vol.Optional("use_up", default=False): bool,
        vol.Inclusive("at", "one"): vol.All(int, vol.Range(min=0, max=MAX_BOWLS - 1)),
        vol.Inclusive("plan", "one"): vol.All(
            [
                {
                    vol.Required("ids"): _IDS,
                    vol.Required("shares"): vol.All([_SHARE], vol.Length(min=2, max=MAX_SELECTION)),
                    vol.Optional("deducted", default=False): bool,
                }
            ],
            vol.Length(min=1, max=MAX_BOWLS),
        ),
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_evening(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Several bowls one after the other; with ``plan`` and ``at`` another mix for one of them."""
    store = _store(hass)
    await async_refresh(hass, store)
    at, plan, more = msg.get("at"), msg.get("plan", []), {}
    if at is not None:
        bad = at >= len(plan) or any(len(b["ids"]) != len(b["shares"]) or sum(b["shares"]) <= 0 for b in plan)
        if bad or any(_pick(store, b["ids"]) is None for b in plan):
            connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown bowl or tobacco")
            return
        others = [b for i, b in enumerate(plan) if i != at]
        keep = [[(b["ids"], b["shares"]) for b in others if b["deducted"] is gone] for gone in (False, True)]
        more = {"at": at, "keep": keep, "old": plan[at]["ids"]}
    # thousands of combinations are scored: in the executor, with a copy of the shelf
    data = mixer_data(store, visit=True)
    search = partial(
        plan_evening,
        data,
        len(plan) if at is not None and len(plan) > 1 else msg["bowls"],
        msg["total_g"],
        course=msg["course"],
        size=msg["size"],
        use_up=msg["use_up"],
        wishes=wishes_for(data, msg["without"], msg["guests"], msg["wanted"], msg["mood"]),
        **more,
    )
    bowls = await hass.async_add_executor_job(search)
    connection.send_result(
        msg["id"],
        {"bowls": [{"ids": list(b.ids), "shares": list(b.shares), "score": b.score, "level": b.level} for b in bowls]},
    )
