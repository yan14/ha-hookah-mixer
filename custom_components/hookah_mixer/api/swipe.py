"""The command for swiping through the shelf."""

from __future__ import annotations

import random
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from ..const import DOMAIN
from ..engine import suggest
from ..larder_source import async_refresh
from ..mixing import wishes_for
from .common import _WISHES, MAX_SELECTION, _mix_json, _pick, _reasons_json, _store

LUCK = 2.0  # points by chance for the first cards, so that they are not the same every day


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/swipe",
        vol.Optional("hits", default=list): vol.All([str], vol.Length(max=MAX_SELECTION), vol.Unique()),
        vol.Optional("passed", default=list): vol.All([str], vol.Length(max=2000)),
        **_WISHES,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_swipe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The cards to swipe: only what the mixer may draw from the shelf, and what goes with all hits, best fit first.

    ``passed`` is what was swiped away today; ``passed_fit`` says how many of those would fit. Nothing is saved.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    hits, passed = _pick(store, msg["hits"]), set(msg["passed"])
    if hits is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    wishes = wishes_for(store, msg["without"], msg["guests"], msg["wanted"], msg["mood"])
    pool = [t for t in wishes.drawable(store.tobaccos()) if t.notes]
    bonus = wishes.bonus(pool)
    cards: list[dict[str, Any]]
    if len(hits) >= MAX_SELECTION:
        cards = []
    elif hits:
        ranked = suggest(
            hits, pool, limit=len(pool), ratings=store.ratings(), bonus=bonus, blocked=store.blocked_rules()
        )
        cards = [{"id": s.tobacco.id, "score": s.score, "reasons": _reasons_json(s.reasons)} for s in ranked]
    else:
        order = sorted(pool, key=lambda t: bonus.get(t.id, 0.0) + LUCK * random.random(), reverse=True)
        cards = [{"id": t.id, "score": None, "reasons": []} for t in order]
    connection.send_result(
        msg["id"],
        {
            "cards": [c for c in cards if c["id"] not in passed],
            "passed_fit": sum(1 for c in cards if c["id"] in passed),
            "shelf": len(pool),
            "mix": _mix_json(hits, store.habits()) if len(hits) >= 2 else None,
        },
    )
