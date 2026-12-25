"""The fixed programme of the Xkah heads: 8 minutes of preheat, 50 of smoking, then another round or the end."""

from __future__ import annotations

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine.session import (
    BUILTIN,
    act,
    advance,
    clean_plan,
    diary_of,
    new_session,
    step_text,
    temperature,
)

from .test_block24 import do, forward
from .test_ha import ready  # noqa: F401

PLAN = next(p for p in BUILTIN if p["id"] == "xkah-auto")
MIN = 60


def of(m: int) -> dict:
    return {"steps": [{"minutes": m, "deg": None}] if m else []}


def test_one_round_and_nobody_answers() -> None:
    session = new_session("a", PLAN, None, 0)
    assert [(s["say"], s["at"] / MIN) for s in advance(session, 58 * MIN)] == [("hot", 8), ("last", 55), ("over", 58)]
    assert session["state"] == "waiting" and temperature(session) is None
    assert "Pod" in step_text(PLAN["steps"][2], "de")
    advance(session, 200 * MIN)  # the head has long been off
    assert session["state"] == "ended" and session["ended"] == 118 * MIN
    assert diary_of(session) == {"device": "ehmd", "start": of(8), "smoke": of(50)}


def test_two_rounds_count_only_while_the_head_is_on() -> None:
    session = new_session("a", PLAN, None, 0)
    advance(session, 58 * MIN)
    assert act(session, "extend", 60 * MIN, 5)  # "remind me again"
    advance(session, 65 * MIN)
    assert act(session, "done", 70 * MIN) and session["index"] == 0 and session["due"] == 78 * MIN
    assert act(session, "skip", 71 * MIN)  # a warm pod needs no preheat
    assert session["due"] == 118 * MIN
    advance(session, 90 * MIN)
    act(session, "pause", 90 * MIN)
    act(session, "resume", 95 * MIN)
    act(session, "end", 101 * MIN)
    assert diary_of(session) == {"device": "ehmd", "start": of(8), "smoke": of(50 + 25)}


def test_ended_early() -> None:
    session = new_session("a", PLAN, None, 0)
    act(session, "end", 5 * MIN)
    assert diary_of(session) == {"device": "ehmd", "start": of(5), "smoke": of(0)}
    session = new_session("a", PLAN, None, 0)
    advance(session, 30 * MIN)
    act(session, "end", 30 * MIN)
    assert diary_of(session)["smoke"] == of(22)


def test_heat_plans_may_wait_and_repeat() -> None:
    assert clean_plan(PLAN) == PLAN
    assert clean_plan({**PLAN, "loop": 7})["loop"] is None


async def test_in_home_assistant(hass, ready, freezer) -> None:  # noqa: F811
    seen = []
    hass.bus.async_listen("hookah_mixer_session", lambda e: seen.append((e.data["type"], e.data["step"])))
    buttons = []
    hass.services.async_register("notify", "mobile_app_x", lambda c: buttons.append(c.data["data"]["actions"]))
    store = hass.data[DOMAIN]
    store.set_timer(targets=[{"kind": "action", "id": "notify.mobile_app_x"}])
    await do(hass, "start_session", plan="Xkah Auto")
    for minutes in (8, 47, 3):
        await forward(hass, freezer, minutes=minutes, seconds=1)
    assert store.session["state"] == "waiting"
    assert [b["title"] for b in buttons[-1]][0] == "Next round" and len(buttons[0]) == 2
    await do(hass, "confirm_step")
    assert store.session["index"] == 0 and store.session["state"] == "running"
    assert ("step_due", "over") in seen
    await do(hass, "end_session")
    assert store.better_times() == [] and not store.timer["times"].get("xkah-auto")
