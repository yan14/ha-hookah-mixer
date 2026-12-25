"""Commands for the timers of a session."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from ..const import DOMAIN, SIGNAL_TIMER
from ..engine.session import SAYS, TEXTS, clean_plan
from ..session_notify import async_tell, choices, language
from .common import MAX_SELECTION, _pick, _store

_TARGET = {
    vol.Required("kind"): str,
    vol.Required("id"): str,
    vol.Optional("tts"): str,
    vol.Optional("speaker"): bool,
}


def _all(hass: HomeAssistant) -> dict[str, Any]:
    store = _store(hass)
    store.clock.tick()
    return {
        **store.clock.as_json(),
        "plans": store.plans(),
        **{k: store.timer[k] for k in ("default", "targets", "quiet")},
        "last_plan": store.timer["last"],
        "says": list(SAYS),
        "texts": TEXTS,
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer"})
@websocket_api.require_admin
@callback
def ws_timer(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The running session, the plans and where it is told."""
    connection.send_result(msg["id"], _all(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer_subscribe"})
@websocket_api.require_admin
@callback
def ws_timer_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell an open dashboard when the session moved on."""

    @callback
    def changed() -> None:
        connection.send_event(msg["id"], {"changed": "timer"})

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_TIMER, changed)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timer_start",
        vol.Required("plan"): dict,
        vol.Optional("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Optional("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Optional("key", default=""): vol.All(str, vol.Length(max=1000)),
    }
)
@websocket_api.require_admin
@callback
def ws_timer_start(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start a session with a plan as it is on the page, saved or only for today."""
    store = _store(hass)
    plan, ids = clean_plan(msg["plan"]), msg.get("ids")
    if plan is None or (ids and _pick(store, ids) is None):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown plan or tobacco")
        return
    shares = msg.get("shares")
    mix = {"ids": ids, "shares": shares if shares and len(shares) == len(ids) else None, "key": msg["key"]}
    try:
        store.clock.start(plan, mix if ids else None)
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, str(err))
        return
    connection.send_result(msg["id"], _all(hass))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timer_do",
        vol.Required("what"): vol.In(("done", "skip", "extend", "pause", "resume", "end")),
        vol.Optional("minutes", default=5): vol.All(int, vol.Range(min=-60, max=60)),
    }
)
@websocket_api.require_admin
@callback
def ws_timer_do(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A button of the running session. What does not fit any more changes nothing."""
    done = _store(hass).clock.do(msg["what"], msg["minutes"])
    connection.send_result(msg["id"], {**_all(hass), "done": done})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer_plan_save", vol.Required("plan"): dict})
@websocket_api.require_admin
@callback
def ws_timer_plan_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a plan; without an id it is a new one."""
    try:
        plan = _store(hass).save_plan(msg["plan"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    connection.send_result(msg["id"], {**_all(hass), "saved": plan["id"]})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer_plan_delete", vol.Required("plan_id"): str})
@websocket_api.require_admin
@callback
def ws_timer_plan_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Delete an own plan, or reset one that comes with Mixmaker."""
    if not _store(hass).delete_plan(msg["plan_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown plan")
        return
    connection.send_result(msg["id"], _all(hass))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timer_settings",
        vol.Optional("default"): str,
        vol.Optional("targets"): vol.All([_TARGET], vol.Length(max=20)),
        vol.Optional("quiet"): vol.Any(None, {vol.Required("from"): str, vol.Required("to"): str}),
    }
)
@websocket_api.require_admin
@callback
def ws_timer_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The plan that is chosen first, where to say it, and quiet hours for speakers."""
    _store(hass).set_timer(**{k: msg[k] for k in ("default", "targets", "quiet") if k in msg})
    connection.send_result(msg["id"], _all(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer_targets"})
@websocket_api.require_admin
@callback
def ws_timer_targets(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What Home Assistant could tell it to."""
    connection.send_result(msg["id"], choices(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/timer_test", vol.Required("target_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_timer_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Send a test to one of the chosen targets, also in the quiet hours."""
    targets = [t for t in _store(hass).timer["targets"] if t["id"] == msg["target_id"]]
    if not targets:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown target")
        return
    problems = await async_tell(hass, targets, TEXTS[language(hass)]["test"])
    connection.send_result(msg["id"], {"problem": problems.get(msg["target_id"], "")})
