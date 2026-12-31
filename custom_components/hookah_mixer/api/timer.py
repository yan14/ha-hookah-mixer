"""Commands for the timers of a session."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from ..const import DOMAIN, SIGNAL_TIMER
from ..engine.session import KINDS, SAYS, TEXTS, clean_plan, diary_of
from ..session_notify import async_tell, choices, language
from ..store import HookahStore
from ..store.common import DIARY_DEVICES, DIARY_HEADS, mix_key
from .common import MAX_SELECTION, _pick, _store

LATE = 12 * 3600  # seconds: a session noted later belongs to the day it started
_TARGET = {
    vol.Required("kind"): str,
    vol.Required("id"): str,
    vol.Optional("tts"): str,
    vol.Optional("speaker"): bool,
}


_SETUP = {
    vol.Optional("device", default=""): vol.In(["", *DIARY_DEVICES]),
    vol.Optional("head", default=""): vol.In(["", *DIARY_HEADS]),
    vol.Optional("head_desc", default=""): vol.All(str, vol.Length(max=80)),
}


def _mix(store: HookahStore, msg: dict[str, Any]) -> dict[str, Any] | bool | None:
    """The mix that was chosen: a ready one or one in a container (``box``), or any other; ``False``: unknown."""
    ids, shares, key, box = msg.get("ids"), msg.get("shares"), msg["key"], msg["box"]
    if box:
        content = next((b["content"] for b in store.held() if b["id"] == box), None)
        if content is None:
            return False
        ids, shares, key = content["ids"], content["shares"], content["key"]
    if not ids:
        return None
    if not box and _pick(store, ids) is None:
        return False
    return {"ids": ids, "shares": shares if shares and len(shares) == len(ids) else None, "key": key, "box": box}


def _all(hass: HomeAssistant) -> dict[str, Any]:
    store = _store(hass)
    store.clock.tick()
    return {
        **store.clock.as_json(),
        "plans": store.plans(),
        **{k: store.timer[k] for k in ("default", "targets", "quiet", "helpers")},
        "last_plan": store.timer["last"],
        "better": store.better_times(),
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
        vol.Optional("box", default=""): str,
        vol.Optional("setup"): _SETUP,
    }
)
@websocket_api.require_admin
@callback
def ws_timer_start(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start a session with a plan as it is on the page, saved or only for today."""
    store = _store(hass)
    plan, mix = clean_plan(msg["plan"]), _mix(store, msg)
    if plan is None or mix is False:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Unknown plan or tobacco")
        return
    try:
        store.clock.start(plan, mix or None, msg.get("setup"))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_SUPPORTED, str(err))
        return
    connection.send_result(msg["id"], _all(hass))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timer_mix",
        vol.Required("session_id"): str,
        vol.Optional("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION), vol.Unique()),
        vol.Optional("shares"): [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))],
        vol.Optional("key", default=""): vol.All(str, vol.Length(max=1000)),
        vol.Optional("box", default=""): str,
    }
)
@websocket_api.require_admin
@callback
def ws_timer_mix(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Another mix for the running session or the one that just ended, or none."""
    store = _store(hass)
    store.clock.tick()
    session = next((x for x in (store.session, store.last_session) if x and x["id"] == msg["session_id"]), None)
    mix = _mix(store, msg)
    if session is None or session.get("noted") or mix is False:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown session or mix")
        return
    store.set_session_mix(session, mix)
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
        vol.Optional("helpers"): {vol.In(KINDS): {vol.Required("id"): str, vol.Optional("until"): str}},
    }
)
@websocket_api.require_admin
@callback
def ws_timer_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The plan that is chosen first, where to say it, and quiet hours for speakers."""
    _store(hass).set_timer(**{k: msg[k] for k in ("default", "targets", "quiet") if k in msg})
    if "helpers" in msg:
        _store(hass).clock.set_helpers(msg["helpers"])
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


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timer_diary",
        vol.Required("session_id"): str,
        vol.Optional("save", default=True): bool,
        vol.Optional("key", default=""): str,
        vol.Optional("device", default=""): vol.In(["", *DIARY_DEVICES]),
        vol.Optional("head", default=""): vol.In(["", *DIARY_HEADS]),
        vol.Optional("head_desc", default=""): vol.All(str, vol.Length(max=80)),
        vol.Optional("result", default=""): vol.All(str, vol.Length(max=200)),
        vol.Optional("stars", default=0): vol.All(int, vol.Range(min=0, max=5)),
    }
)
@websocket_api.require_admin
@callback
def ws_timer_diary(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Put the last session into the diary of its mix (``key``: another saved mix), or leave it out for good."""
    store = _store(hass)
    last = store.last_session
    if last is None or last["id"] != msg["session_id"] or last.get("noted"):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown session")
        return
    key = ""
    if msg["save"]:
        mix = last["mix"]
        # a ready mix or a container: now it is smoked, and what was deducted for it belongs to this entry
        entry = ""
        if not msg["key"] and mix and any(b["id"] == mix.get("box") and b["content"] for b in store.held()):
            taken = store.empty_box(mix["box"], True, last["ended"])["last"]
            entry, mix = taken["entry"], {**mix, "key": taken["content"]["key"]}
        key = msg["key"] or (mix and (mix["key"] if mix.get("key") in store.mixes else mix_key(mix["ids"]))) or ""
        if key not in store.mixes and (msg["key"] or not mix or _pick(store, mix["ids"]) is None):
            connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown mix")
            return
        if key not in store.mixes:
            store.save_mix(mix["ids"], shares=mix.get("shares"))
        found = diary_of(last)
        started = dt_util.as_local(dt_util.utc_from_timestamp(last["started"])).date()
        old = dt_util.utcnow().timestamp() - last["ended"] > LATE
        setup = {"device": found["device"] or msg["device"], "head": msg["head"], "head_desc": msg["head_desc"]}
        phases = {
            "start": found["start"],
            "smoke": found["smoke"],
            "result": msg["result"],
            "stars": msg["stars"],
            "fresh": found.get("fresh", 0),
        }
        if entry:
            store.edit_diary(key, entry, setup=setup, **phases)
        else:
            store.add_diary(key, setup=setup, day=started if old else None, since=last["started"], **phases)
    store.close_last()
    connection.send_result(msg["id"], {**_all(hass), "key": key})
