"""Block B23: the timers of a session (#87) and where they are told (#88)."""

from datetime import timedelta
import json

import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine.session import (
    BUILTIN,
    MAX_HOURS,
    TEXTS,
    act,
    advance,
    clean_plan,
    clean_session,
    new_session,
    next_time,
    step_text,
    temperature,
)
from custom_components.hookah_mixer.session_notify import is_quiet
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .test_ha import call, ready  # noqa: F401

PLANS = {p["id"]: p for p in BUILTIN}
MIN = 60


def test_the_plans_are_whole() -> None:
    for plan in BUILTIN:
        assert clean_plan(plan) == plan
    assert set(TEXTS["de"]) == set(TEXTS["en"])


def test_the_heat_plan_counts_from_the_start() -> None:
    session = new_session("a", PLANS["ehmd"], None, 0)
    assert temperature(session) == 310
    seen = []
    for minute in range(19):
        for step in advance(session, minute * MIN + 7):  # looked at a bit late: the next step does not move
            seen.append((step["at"] / MIN, step_text(step, "de"), temperature(session)))
    assert seen == [
        (8, "Der E-HMD ist aufgeheizt", 310),
        (13, "Jetzt auf 285 Grad herunterdrehen", 285),
        (18, "Das Anrauchen ist fertig, auf 265 Grad herunterdrehen", 265),
    ]
    assert session["state"] == "smoking" and session["due"] is None and temperature(session) == 265
    assert advance(session, 5 * 3600) == [] and session["state"] == "ended" and session["ended"] == (4 * 60 + 18) * MIN
    assert "degrees" in step_text({"say": "lower", "temp": 285, "text": ""}, "en")
    assert step_text({"say": "lower", "temp": None, "text": ""}, "en") == "Turn it down now"
    assert step_text({"say": "lower", "temp": 1, "text": "Meins"}, "en") == "Meins"


def test_coals_wait_and_repeat() -> None:
    session = new_session("a", PLANS["coal-natural"], None, 0)
    assert [s["say"] for s in advance(session, 60 * MIN)] == ["turn", "ready"]
    assert session["state"] == "waiting" and advance(session, 90 * MIN) == []
    assert act(session, "done", 90 * MIN) and session["due"] == 95 * MIN
    assert [s["say"] for s in advance(session, 140 * MIN)] == ["heated", "ash", "ash", "replace"]
    assert act(session, "extend", 141 * MIN, 5) and session["due"] == 146 * MIN  # remind me again
    assert [s["say"] for s in advance(session, 146 * MIN)] == ["replace"]
    assert act(session, "done", 147 * MIN) and session["index"] == 3 and session["due"] == 162 * MIN
    advance(session, 10**9)
    assert session["state"] == "ended" and session["ended"] == MAX_HOURS * 3600
    assert not act(session, "end", 10**9) and next_time(session) is None


def test_pause_skip_and_more_time() -> None:
    session = new_session("a", PLANS["ehmd"], None, 0)
    assert act(session, "extend", 1 * MIN, 5) and session["due"] == 13 * MIN  # and so do all later steps
    assert act(session, "pause", 3 * MIN) and next_time(session) is None
    assert not act(session, "skip", 4 * MIN) and advance(session, 100 * MIN) == []
    assert act(session, "resume", 103 * MIN) and session["due"] == 113 * MIN and session["paused"] == 100 * MIN
    assert act(session, "skip", 104 * MIN) and session["due"] == 109 * MIN
    assert act(session, "extend", 105 * MIN, -60) and session["due"] == 105 * MIN
    assert act(session, "pause", 105 * MIN) and act(session, "end", 106 * MIN)
    assert session["paused"] == 101 * MIN and session["ended"] == 106 * MIN


def test_unusable_plans_and_sessions() -> None:
    step = {"minutes": 5, "say": "turn"}
    assert clean_plan(None) is None and clean_plan({"id": "a", "kind": "x", "steps": [step]}) is None
    assert clean_plan({"id": "a", "kind": "coal", "steps": [{"minutes": 5, "say": "?"}, {"say": "turn"}, 3]}) is None
    plan = clean_plan({"id": "a", "kind": "coal", "loop": 4, "steps": [{**step, "minutes": 9999, "temp": 300}]})
    assert plan["loop"] is None and plan["steps"][0]["minutes"] == 240 and plan["steps"][0]["temp"] is None
    heat = clean_plan({"id": "a", "kind": "ehmd", "loop": 0, "steps": [{**step, "wait": True}]})
    assert heat["loop"] == 0 and heat["steps"][0]["wait"] is True  # as the Xkah needs it
    session = new_session("a", PLANS["ehmd"], {"ids": ["x", "y"]}, 5.0)
    assert clean_session(json.loads(json.dumps(session))) == session
    for odd in ({"index": 7}, {"state": "?"}, {"due": None}, {"state": "paused"}, {"plan": {}}, {"started": "x"}):
        assert clean_session({**session, **odd}) is None


def test_quiet_hours(freezer) -> None:
    freezer.move_to("2026-12-25 23:30:00")
    zone = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.UTC)
    try:
        assert is_quiet({"from": "22:00", "to": "08:00"}) and not is_quiet({"from": "08:00", "to": "22:00"})
        assert not is_quiet(None) and is_quiet({"from": "23:00", "to": "23:45"})
    finally:
        dt_util.set_default_time_zone(zone)


async def forward(hass, freezer, **time) -> None:
    freezer.tick(timedelta(**time))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_a_session_runs_in_home_assistant(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    phone, said = [], []

    async def on_phone(c):
        phone.append(c.data)

    async def broken(_c):
        raise HomeAssistantError("no network")

    async def entity(c):
        said.append(c.data)

    hass.services.async_register("notify", "mobile_app_demo", on_phone)
    hass.services.async_register("notify", "broken", broken)
    hass.services.async_register("notify", "send_message", entity)
    hass.services.async_register("tts", "speak", entity)
    hass.states.async_set("notify.kitchen_speak", "unknown", {"friendly_name": "Kitchen speak"})
    hass.states.async_set("media_player.den", "idle")
    hass.states.async_set("tts.voice", "unknown")
    found = (await call(client, "timer_targets"))["result"]
    assert found["entity"] == [{"id": "notify.kitchen_speak", "name": "Kitchen speak", "speaker": True}]
    assert [a["id"] for a in found["action"]] == ["notify.broken", "notify.mobile_app_demo"] + [
        a["id"] for a in found["action"][2:]
    ]
    assert found["player"][0]["id"] == "media_player.den" and found["tts"][0]["id"] == "tts.voice"
    targets = [
        {"kind": "action", "id": "notify.mobile_app_demo"},
        {"kind": "action", "id": "notify.broken"},
        {"kind": "action", "id": "notify.gone"},
        {"kind": "entity", "id": "notify.kitchen_speak", "speaker": True},
        {"kind": "tts", "id": "media_player.den", "tts": "tts.voice"},
        {"kind": "tts", "id": "media_player.den2"},
    ]
    state = (await call(client, "timer_settings", targets=targets))["result"]
    assert len(state["targets"]) == 5  # the player without a voice is none
    assert (await call(client, "timer_test", target_id="notify.broken"))["result"]["problem"] == "no network"
    assert (await call(client, "timer_test", target_id="media_player.den"))["result"]["problem"] == ""
    assert (await call(client, "timer_test", target_id="notify.other"))["error"]["code"] == "not_found"
    said.clear()

    plan = next(p for p in state["plans"] if p["id"] == "ehmd")
    ids = ["aino-smash", "nameless-black-nana"]
    state = (await call(client, "timer_start", plan=plan, ids=ids, shares=[60, 40]))["result"]
    assert state["session"]["temp"] == 310 and state["session"]["mix"]["ids"] == ids and state["last_plan"] == "ehmd"
    assert not (await call(client, "timer_start", plan=plan))["success"]  # one at a time
    await forward(hass, freezer, minutes=8, seconds=1)
    assert phone[-1]["message"] == "The e-HMD has heated up" and phone[-1]["title"] == "Mixmaker"
    assert {s["message"] for s in said} == {"The e-HMD has heated up"} and len(said) == 2
    sid = state["session"]["id"]
    assert [a["action"] for a in phone[-1]["data"]["actions"]] == [f"MIXMAKER_MORE_{sid}", f"MIXMAKER_END_{sid}"]
    state = (await call(client, "timer"))["result"]
    assert state["problems"] == {"notify.broken": "no network", "notify.gone": "missing"}
    # the button on the phone; one of an older session does nothing
    due = state["session"]["due"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": "MIXMAKER_END_old"})
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"MIXMAKER_MORE_{sid}"})
    hass.bus.async_fire("mobile_app_notification_action", {"action": "OTHER"})
    await hass.async_block_till_done()
    assert (await call(client, "timer"))["result"]["session"]["due"] == due + 300
    # quiet hours: the phone still gets it
    now = dt_util.now()
    quiet = {"from": (now - timedelta(hours=1)).strftime("%H:%M"), "to": (now + timedelta(hours=2)).strftime("%H:%M")}
    await call(client, "timer_settings", quiet=quiet)
    said.clear()
    await forward(hass, freezer, minutes=10)
    assert "285" in phone[-1]["message"] and said == []
    await client.send_json_auto_id({"type": f"{DOMAIN}/timer_subscribe"})
    await client.receive_json()
    await client.send_json_auto_id({"type": f"{DOMAIN}/timer_do", "what": "end"})
    assert (await client.receive_json())["event"] == {"changed": "timer"}
    answer = (await client.receive_json())["result"]
    assert answer["done"] and answer["session"] is None and answer["last"]["state"] == "ended"
    assert not (await call(client, "timer_do", what="skip"))["result"]["done"]


async def test_the_session_survives_a_restart(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    phone = []

    async def on_phone(c):
        phone.append(c.data["message"])

    hass.services.async_register("notify", "mobile_app_demo", on_phone)
    client = await hass_ws_client(hass)
    await call(client, "timer_settings", targets=[{"kind": "action", "id": "notify.mobile_app_demo"}])
    plan = PLANS["ehmd"]
    await call(client, "timer_start", plan=plan)
    start = hass.data[DOMAIN].session["started"]
    await hass.data[DOMAIN]._store._async_handle_write_data()
    assert await hass.config_entries.async_unload(ready.entry_id)
    await forward(hass, freezer, minutes=14)  # two steps passed meanwhile
    assert phone == []
    assert await hass.config_entries.async_setup(ready.entry_id)
    await hass.async_block_till_done()
    assert phone == ["Turn it down to 285 degrees now"]  # only the last one
    assert hass.data[DOMAIN].session["due"] == pytest.approx(start + 18 * MIN)
    await forward(hass, freezer, minutes=4, seconds=1)
    assert len(phone) == 2 and hass.data[DOMAIN].session["state"] == "smoking"


async def test_plans_can_be_changed(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    plans = (await call(client, "timer"))["result"]["plans"]
    assert [p["id"] for p in plans] == ["coal-natural", "coal-quick", "ehmd", "xkah-auto"] and all(
        p["builtin"] for p in plans
    )
    changed = {**plans[2], "steps": [{**plans[2]["steps"][0], "minutes": 9}, *plans[2]["steps"][1:]]}
    plans = (await call(client, "timer_plan_save", plan=changed))["result"]["plans"]
    assert plans[2]["changed"] and plans[2]["steps"][0]["minutes"] == 9
    new = {**changed, "id": "", "name": "Meiner"}
    answer = (await call(client, "timer_plan_save", plan=new))["result"]
    assert [p["name"] for p in answer["plans"]] == ["", "", "", "", "Meiner"]
    await call(client, "timer_settings", default=answer["saved"])
    assert not (await call(client, "timer_plan_save", plan={**new, "name": ""}))["success"]
    assert not (await call(client, "timer_plan_save", plan={**new, "id": "nobody"}))["success"]
    await call(client, "timer_plan_delete", plan_id=answer["saved"])
    state = (await call(client, "timer_plan_delete", plan_id="ehmd"))["result"]
    assert state["default"] == "" and len(state["plans"]) == 4 and state["plans"][2]["steps"][0]["minutes"] == 8
    assert not (await call(client, "timer_plan_delete", plan_id="ehmd"))["success"]
    assert not (await call(client, "timer_start", plan={"kind": "coal"}))["success"]


async def test_an_older_backup_leaves_the_plans(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    await call(client, "timer_plan_save", plan={**PLANS["ehmd"], "id": "", "name": "Meiner"})
    backup = (await call(client, "backup_export"))["result"]["backup"]
    assert "session" not in backup["data"]
    del backup["data"]["timer"]
    assert (await call(client, "backup_preview", backup=backup))["result"]["file"]["plans"] is None
    await call(client, "backup_restore", backup=backup, confirm=True)
    assert [p["name"] for p in hass.data[DOMAIN].timer["plans"]] == ["Meiner"]
