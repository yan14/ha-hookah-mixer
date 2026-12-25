"""Block B24: the session for automations, dashboards and helpers (#89) and in the diary (#90)."""

from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.hookah_mixer.const import DOMAIN, EVENT_SESSION
from custom_components.hookah_mixer.engine.session import (
    BUILTIN,
    act,
    advance,
    clean_session,
    diary_of,
    helper_due,
    new_session,
)
from homeassistant.components import automation
from homeassistant.components.blueprint import models
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import yaml as yaml_util

from .test_block23 import forward
from .test_ha import call, ready  # noqa: F401

PLANS = {p["id"]: p for p in BUILTIN}
MIN = 60
IDS = ["aino-smash", "nameless-black-nana"]


# ---- the engine ----
def test_the_diary_of_a_heat_plan() -> None:
    session = new_session("a", PLANS["ehmd"], None, 0)
    advance(session, 18 * MIN)
    act(session, "end", 80 * MIN)
    assert diary_of(session) == {
        "device": "ehmd",
        "start": {"steps": [{"minutes": 13, "deg": 310}, {"minutes": 5, "deg": 285}]},
        "smoke": {"steps": [{"minutes": 62, "deg": 265}]},
    }
    # with a pause, more time and an early end
    session = new_session("a", PLANS["ehmd"], None, 0)
    act(session, "extend", 1 * MIN, 5)
    act(session, "pause", 2 * MIN)
    act(session, "resume", 12 * MIN)
    advance(session, 23 * MIN)
    act(session, "pause", 25 * MIN)
    act(session, "end", 60 * MIN)
    assert diary_of(session)["start"] == {"steps": [{"minutes": 15, "deg": 310}]}
    assert diary_of(session)["smoke"] == {"steps": []}


def test_the_diary_of_coals() -> None:
    plan = {**PLANS["coal-natural"], "coals": "3 cubes", "layout": "outside"}
    session = new_session("a", plan, None, 0)
    advance(session, 9 * MIN)
    act(session, "done", 11 * MIN)
    advance(session, 16 * MIN)
    act(session, "end", 61 * MIN)
    same = {"coals": "3 cubes", "layout": "outside"}
    assert diary_of(session) == {
        "device": "",
        "start": {**same, "minutes": 5},
        "smoke": {**same, "minutes": 45},
    }
    session = new_session("a", PLANS["coal-quick"], None, 0)
    act(session, "end", 2 * MIN)
    assert diary_of(session) == {"device": "", "start": {}, "smoke": {"minutes": 2}}


def test_the_real_time_of_a_step() -> None:
    session = new_session("a", PLANS["coal-quick"], None, 0)
    advance(session, 3 * MIN)
    act(session, "extend", 4 * MIN, 5)  # not ready yet
    advance(session, 9 * MIN)
    act(session, "done", 10 * MIN)
    act(session, "pause", 11 * MIN)
    act(session, "resume", 21 * MIN)
    act(session, "skip", 22 * MIN)
    assert [(e["index"], e["minutes"]) for e in session["spent"]] == [(0, 9.0), (1, 2.0)]
    old = {k: v for k, v in session.items() if k not in ("began", "spent")}
    assert clean_session(old)["began"] == session["since"] and clean_session(old)["spent"] == []


def test_until_when_a_helper_runs() -> None:
    session = new_session("a", PLANS["coal-natural"], None, 0)
    assert helper_due(session, "every") == 5 * MIN and helper_due(session, "ready") == 9 * MIN
    assert helper_due(session, "replace") is None  # nobody knows how long it waits before that
    advance(session, 9 * MIN)
    assert helper_due(session, "every") is None
    act(session, "done", 10 * MIN)
    assert helper_due(session, "replace") == 60 * MIN and helper_due(session, "hot") is None
    assert helper_due(new_session("a", PLANS["ehmd"], None, 0), "replace") is None


# ---- sensors, events and actions ----
async def do(hass, name: str, **data) -> None:
    await hass.services.async_call(DOMAIN, name, data, blocking=True)
    await hass.async_block_till_done()


async def test_sensors_events_and_actions(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    events = async_capture_events(hass, EVENT_SESSION)
    step, end = "sensor.mixmaker_timer_next_step", "sensor.mixmaker_timer_next_step_at"
    assert hass.states.get(step).state == "idle" and hass.states.get(end).state == "unknown"
    with pytest.raises(ServiceValidationError, match="No session"):
        await do(hass, "skip_step")
    with pytest.raises(ServiceValidationError, match="no plan"):
        await do(hass, "start_session", plan="nothing")
    with pytest.raises(ServiceValidationError, match="no mix"):
        await do(hass, "start_session", mix="last")
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=IDS, shares=[60, 40], name="Abend")
    await do(hass, "start_session", plan="E-HMD", mix="abend")
    session = hass.data[DOMAIN].session
    assert session["mix"]["ids"] == IDS and session["mix"]["key"] in hass.data[DOMAIN].mixes
    state = hass.states.get(step)
    assert state.state == "hot" and state.attributes["temperature"] == 310 and state.attributes["steps"] == 3
    assert state.attributes["text"] == "The e-HMD has heated up" and hass.states.get(end).state != "unknown"
    with pytest.raises(ServiceValidationError, match="already running"):
        await do(hass, "start_session")
    with pytest.raises(ServiceValidationError, match="does not fit"):
        await do(hass, "confirm_step")
    await do(hass, "extend_step", minutes=2)
    await do(hass, "pause_session")
    assert hass.states.get(step).attributes["seconds_left"] == 600 and hass.states.get(end).state == "unknown"
    await do(hass, "resume_session")
    await forward(hass, freezer, minutes=10, seconds=1)
    assert hass.states.get(step).state == "lower" and hass.states.get(step).attributes["next_temperature"] == 285
    await do(hass, "skip_step")
    await do(hass, "skip_step")
    assert hass.states.get(step).state == "smoking" and hass.states.get(step).attributes["temperature"] == 265
    await do(hass, "end_session")
    assert hass.states.get(step).state == "idle"
    assert [(e.data["type"], e.data["step"]) for e in events] == [
        ("session_started", "hot"),
        ("step_started", "hot"),
        ("extended", "hot"),
        ("paused", "hot"),
        ("resumed", "hot"),
        ("step_due", "hot"),
        ("step_started", "lower"),
        ("skipped", "lower"),
        ("step_started", "done"),
        ("skipped", "done"),
        ("smoking", None),
        ("session_ended", None),
    ]
    assert not any("mix" in e.data for e in events)


async def later(hass, hass_ws_client):
    """A new connection after time has passed: the first one and its login are too old."""
    user = next(u for u in await hass.auth.async_get_users() if u.is_admin)
    token = hass.auth.async_create_access_token(await hass.auth.async_create_refresh_token(user, "https://x.test/"))
    return await hass_ws_client(hass, token)


# ---- a timer helper that runs along ----
async def test_a_helper_follows_only_its_kind(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    assert await async_setup_component(hass, "timer", {"timer": {"coals": {}}})
    finished, cancelled = (async_capture_events(hass, f"timer.{x}") for x in ("finished", "cancelled"))
    client = await hass_ws_client(hass)
    assert (await call(client, "timer_targets"))["result"]["timer"] == [{"id": "timer.coals", "name": "coals"}]
    helpers = {"coal": {"id": "timer.coals", "until": "replace"}}
    assert (await call(client, "timer_settings", helpers=helpers))["result"]["helpers"] == helpers
    helper = lambda: hass.states.get("timer.coals")  # noqa: E731

    await do(hass, "start_session", plan="ehmd")
    await forward(hass, freezer, minutes=8, seconds=1)
    assert helper().state == "idle"  # new coals are of no interest here
    await do(hass, "end_session")

    await do(hass, "start_session", plan="coal-natural")
    await forward(hass, freezer, minutes=5, seconds=1)
    await forward(hass, freezer, minutes=4, seconds=1)
    assert helper().state == "idle"
    await do(hass, "confirm_step")
    assert helper().state == "active" and helper().attributes["duration"] == "0:50:00"
    await do(hass, "pause_session")
    assert helper().state == "paused"
    await do(hass, "resume_session")
    await do(hass, "extend_step", minutes=5)
    assert helper().state == "active" and helper().attributes["duration"] == "0:55:00"
    for _ in range(4):
        await forward(hass, freezer, minutes=15)
    assert hass.data[DOMAIN].session["state"] == "waiting"
    assert len(finished) == 1 and helper().state == "idle" and not cancelled
    await do(hass, "confirm_step")
    assert helper().state == "active"
    await do(hass, "end_session")
    assert helper().state == "idle" and len(finished) == 1 and len(cancelled) == 1
    # one that is gone is said, and the session goes on
    client = await later(hass, hass_ws_client)
    await call(client, "timer_settings", helpers={"coal": {"id": "timer.gone"}, "ehmd": {"id": "light.x"}})
    await do(hass, "start_session", plan="coal-quick")
    state = (await call(client, "timer"))["result"]
    assert state["problems"] == {"timer.gone": "missing"} and list(state["helpers"]) == ["coal"]
    assert state["helpers"]["coal"]["until"] == "every" and state["session"]["state"] == "running"


async def test_every_step_finishes_the_helper(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    assert await async_setup_component(hass, "timer", {"timer": {"heat": {}}})
    finished = async_capture_events(hass, "timer.finished")
    client = await hass_ws_client(hass)
    await do(hass, "start_session", plan="ehmd")
    await call(client, "timer_settings", helpers={"ehmd": {"id": "timer.heat", "until": "every"}})
    await hass.async_block_till_done()
    assert hass.states.get("timer.heat").state == "active"  # also when it is chosen later
    for minutes in (8, 5, 5):
        await forward(hass, freezer, minutes=minutes, seconds=1)
    assert len(finished) == 3 and hass.states.get("timer.heat").state == "idle"


# ---- the blueprint ----
async def test_the_blueprint_runs_at_a_step(hass, ready, freezer) -> None:  # noqa: F811
    file = Path(__file__).parents[1] / "blueprints/automation/hookah_mixer/session_step.yaml"

    def load(_self, path):
        return models.Blueprint(
            yaml_util.load_yaml(file),
            expected_domain="automation",
            path=path,
            schema=automation.config.AUTOMATION_BLUEPRINT_SCHEMA,
        )

    light = async_mock_service(hass, "test", "light")
    use = {
        "path": "step.yaml",
        "input": {"moments": ["lower", "session_ended"], "do": [{"action": "test.light", "data": {"t": "{{ text }}"}}]},
    }
    with patch.object(models.DomainBlueprints, "_load_blueprint", load):
        assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": use}})
        await hass.async_block_till_done()
    await do(hass, "start_session", plan="ehmd")
    await forward(hass, freezer, minutes=8, seconds=1)
    assert not light
    await forward(hass, freezer, minutes=5)
    assert [c.data["t"] for c in light] == ["Turn it down to 285 degrees now"]
    await do(hass, "end_session")
    assert len(light) == 2


# ---- the diary ----
async def session_of(hass, freezer, minutes: int, plan: str = "ehmd", **data) -> dict:
    await do(hass, "start_session", plan=plan, **data)
    await forward(hass, freezer, minutes=minutes)
    await do(hass, "end_session")
    return hass.data[DOMAIN].last_session


async def test_a_session_goes_into_the_diary_once(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    await call(client, "timer_start", plan=PLANS["ehmd"], ids=IDS, shares=[60, 40])
    await forward(hass, freezer, minutes=18, seconds=1)
    await forward(hass, freezer, minutes=40)
    client = await later(hass, hass_ws_client)
    answer = (await call(client, "timer_do", what="end"))["result"]
    last, store = answer["last"], hass.data[DOMAIN]
    assert last["diary"]["smoke"] == {"steps": [{"minutes": 40, "deg": 265}]} and store.mixes == {}  # only an offer
    saved = (await call(client, "timer_diary", session_id=last["id"], head="phunnel", result="Rund"))["result"]
    entry = store.mixes[saved["key"]]
    assert saved["last"]["noted"] and entry["count"] == 1 and entry["shares"] == [60, 40]
    (note,) = entry["diary"]
    assert note["setup"] == {"device": "ehmd", "head": "phunnel", "head_desc": ""} and note["result"] == "Rund"
    assert [(s["minutes"], s["deg"]) for s in note["start"]["steps"]] == [(13, 310), (5, 285)]
    assert not (await call(client, "timer_diary", session_id=last["id"]))["success"]  # once is enough

    # without a mix the user names one; the next day it belongs to the day it started
    last = await session_of(hass, freezer, 30)
    client = await later(hass, hass_ws_client)
    assert not (await call(client, "timer_diary", session_id=last["id"]))["success"]
    freezer.tick(timedelta(days=1))
    client = await later(hass, hass_ws_client)
    assert (await call(client, "timer_diary", session_id=last["id"], key=saved["key"]))["success"]
    assert entry["count"] == 2 and len(entry["diary"]) == 2
    last = await session_of(hass, freezer, 30)
    client = await later(hass, hass_ws_client)
    assert (await call(client, "timer_diary", session_id=last["id"], save=False))["result"]["last"]["noted"]
    assert entry["count"] == 2


async def test_better_times(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    for extra in (3, 4, 3):
        assert (await call(client, "timer"))["result"]["better"] == []
        await do(hass, "start_session", plan="ehmd")
        await do(hass, "extend_step", minutes=extra)
        await session_end(hass, freezer, 8 + extra)
    state = (await call(client, "timer"))["result"]
    assert state["better"] == [{"plan_id": "ehmd", "index": 0, "minutes": 11}]
    plan = next(p for p in state["plans"] if p["id"] == "ehmd")
    plan["steps"][0]["minutes"] = 11
    assert (await call(client, "timer_plan_save", plan=plan))["result"]["better"] == []
    assert hass.data[DOMAIN].timer["times"]["ehmd"] == {}


async def session_end(hass, freezer, minutes: int) -> None:
    await forward(hass, freezer, minutes=minutes, seconds=1)
    await do(hass, "end_session")
