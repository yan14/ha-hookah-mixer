"""The command for the cards and the four questions."""

from __future__ import annotations

from functools import partial
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from ..asking import CARDS, Answers, ask_mix
from ..const import DOMAIN
from ..engine import BASES, DIRECTIONS, ICE, STRENGTHS, Goal, clean_wishes
from ..larder_source import async_refresh
from ..mixer_data import mixer_data
from .common import _WISH_LIST, MAX_SELECTION, _mix_result, _store

MAX_LEAVES = 2


def _leaf(value: Any) -> dict[str, float]:
    """One or two kinds of leaf with their percent, 100 together."""
    leaf = vol.Schema({vol.In(BASES): vol.All(vol.Coerce(float), vol.Range(min=0, max=100))})(value)
    if leaf and (len(leaf) > MAX_LEAVES or abs(sum(leaf.values()) - 100) > 0.5):
        raise vol.Invalid("one or two kinds of leaf, 100 percent together")
    return leaf


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ask",
        vol.Optional("card", default=""): vol.In(("", *CARDS)),
        vol.Optional("leaf", default=dict): _leaf,
        vol.Optional("strength", default=""): vol.In(("", *STRENGTHS)),
        vol.Optional("ice", default=""): vol.In(("", *ICE)),
        vol.Optional("directions", default=list): vol.All([vol.In(DIRECTIONS)], vol.Length(max=5), vol.Unique()),
        vol.Optional("wanted", default=list): _WISH_LIST,
        vol.Optional("unwanted", default=list): _WISH_LIST,
        vol.Optional("without", default=list): _WISH_LIST,
        vol.Optional("guests", default=list): vol.All([vol.All(str, vol.Length(max=20))], vol.Length(max=100)),
        vol.Optional("size", default=3): vol.All(int, vol.Range(min=2, max=MAX_SELECTION)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_ask(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A mix from one tap or from the answers, and which of them it meets. Nothing is saved as a mix.

    ``unwanted`` is an answer, ``without`` what is not wanted today anyway.
    """
    store = _store(hass)
    await async_refresh(hass, store)
    answers = Answers(
        Goal(msg["leaf"], msg["strength"], msg["ice"]),
        tuple(msg["directions"]),
        clean_wishes(msg["wanted"]),
        clean_wishes(msg["unwanted"]),
    )
    # thousands of combinations are scored: in the executor, with a copy of the shelf
    search = partial(
        ask_mix,
        mixer_data(store, visit=True),
        answers,
        card=msg["card"],
        size=msg["size"],
        without=msg["without"],
        guests=msg["guests"],
    )
    asked, missing = await hass.async_add_executor_job(search)
    if asked is None:
        connection.send_result(msg["id"], {"mix": None, "missing": missing})
        return
    store.add_recent([t.id for t in asked.mix.tobaccos])
    connection.send_result(
        msg["id"],
        {
            "mix": _mix_result(asked.mix),
            "weak": asked.weak,
            "checks": [
                {"kind": c.kind, "goal": c.goal, "ok": c.ok, "got": c.got, "unknown": list(c.unknown)}
                for c in asked.checks
            ],
            "about": list(asked.about),
            "use_up": [
                {"id": tid, "reasons": [{"kind": u.kind, "value": u.value} for u in found]}
                for tid, found in (asked.reasons or {}).items()
            ],
        },
    )
