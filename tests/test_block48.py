"""Block B48: tips for a mix by leaf and share (#133). The numbers are those of the sources in tips-table.js."""

from __future__ import annotations

import json

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.store.common import TIP_DEVICES

from .test_block12 import node, take
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401

LIB = take("TIP_DEVICES, goodSessions, planWith, tipOf", "tips-table")


def tip(light: float, dark: float, device: str, other: float = 0, heat: str = "", offset: int = 0, mine=None) -> dict:
    parts = [
        {"base": "virginia", "share": light, "heat": heat},
        {"base": "dark", "share": dark, "heat": ""},
        {"base": "honey", "share": other, "heat": ""},
    ]
    return node(f"{LIB}console.log(JSON.stringify(tipOf(...{json.dumps([parts, device, offset, mine])})));")


def test_the_devices_are_the_same_on_both_sides() -> None:
    assert node(f"{LIB}console.log(JSON.stringify(Object.keys(TIP_DEVICES)));") == list(TIP_DEVICES)


def test_the_example_of_the_issue() -> None:
    got = tip(80, 20, "xkah_pro")
    assert (got["leaf"], got["start"], got["hold"], got["from"]) == ("mixed", 285, 270, "table")  # 265 to 275
    assert [tip(100 - d, d, "xkah_lite")["hold"] for d in (0, 50, 80, 100)] == [265, 280, 290, 295]
    assert tip(100, 0, "xkah_pro")["start"] == 260
    assert tip(0, 100, "volta")["hold"] == 220 and tip(100, 0, "volta")["hold"] == 200


def test_no_number_where_no_source_has_one() -> None:
    for device in ("", "ehmd", "coal"):
        got = tip(80, 20, device)
        assert got["hold"] is None and got["start"] is None and got["from"] == ""
    assert tip(50, 50, "shii")["hold"] is None and tip(100, 0, "shii")["hold"] == 265
    assert tip(100, 0, "enso")["hold"] is None and tip(100, 0, "enso")["start"] == 270
    # more than half without a known leaf: nothing is said; a small part is only left out
    assert tip(30, 10, "xkah_pro", 60)["leaf"] == "" and tip(30, 10, "xkah_pro", 60)["hold"] is None
    assert tip(64, 16, "xkah_pro", 20)["hold"] == 270 and tip(64, 16, "xkah_pro", 20)["unknown"] == 20


def test_your_own_experience_moves_it() -> None:
    assert tip(80, 20, "xkah_pro", heat="little")["hold"] < 270 < tip(80, 20, "xkah_pro", heat="much")["hold"]
    assert tip(80, 20, "xkah_pro", offset=-10)["hold"] == 260
    assert tip(0, 100, "xkah_pro", offset=40)["hold"] == 305  # never above what the device can do
    mine = tip(80, 20, "xkah_pro", offset=20, heat="much", mine={"n": 3, "deg": 262})
    assert (mine["from"], mine["hold"]) == ("mine", 260)
    assert tip(80, 20, "ehmd", mine={"n": 2, "deg": 281})["hold"] == 280  # also without a table


def entry(stars: int, deg: int | None = None, coals: str = "") -> dict:
    steps = [{"minutes": 40, "deg": deg}, {"minutes": 5, "deg": 300}] if deg else []
    return {
        "stars": stars,
        "setup": {"device": "ehmd" if deg else "hmd"},
        "start": {"coals": coals, "steps": []},
        "smoke": {"coals": "", "steps": steps},
    }


def test_only_well_rated_sessions_and_never_a_single_one() -> None:
    def good(diary: list, device: str):
        return node(f"{LIB}console.log(JSON.stringify(goodSessions(...{json.dumps([diary, device])})));")

    assert good([entry(5, 270), entry(2, 300)], "xkah_pro") is None
    assert good([entry(5, 270), entry(4, 260), entry(1, 300)], "xkah_pro") == {"n": 2, "deg": 265}
    assert good([entry(5, coals="2x 27"), entry(4, coals="2x 27"), entry(5, coals="3x 26")], "coal") == {
        "n": 2,
        "coals": "2x 27",
    }
    assert good([], "coal") is None


def test_the_plan_of_the_timer_only_turns_down() -> None:
    plan = {
        "start_temp": 310,
        "steps": [
            {"minutes": 8, "say": "hot", "temp": 310},
            {"minutes": 5, "say": "lower", "temp": 285},
            {"minutes": 5, "say": "done", "temp": 265},
        ],
    }

    def filled(start: int | None, hold: int | None) -> tuple:
        got, same = node(
            f"{LIB}const p = {json.dumps(plan)}; const q = planWith(p, {json.dumps({'start': start, 'hold': hold})});"
            f"console.log(JSON.stringify([q, JSON.stringify(p) === {json.dumps(json.dumps(plan, separators=(',', ':')))}]));"
        )
        assert same, "the plan itself stays"
        return got["start_temp"], [(x["minutes"], x["say"], x["temp"]) for x in got["steps"]]

    assert filled(285, 270) == (285, [(8, "hot", 285), (5, "lower", 280), (5, "done", 270)])
    assert filled(260, 265) == (260, [(8, "hot", 260), (10, "done", None)])
    assert filled(None, 200) == (200, [(8, "hot", 200), (10, "done", None)])
    assert filled(270, None) == (270, [(8, "hot", 270), (10, "done", None)])


async def test_the_device_is_remembered(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    assert (await ok(client, "state"))["tips"] == {"device": "", "offset": 0}
    assert (await ok(client, "tips_save", device="xkah_pro", offset=-5))["tips"] == {"device": "xkah_pro", "offset": -5}
    assert store.user_data()["settings"]["tips"]["device"] == "xkah_pro"
    assert not (await call(client, "tips_save", device="toaster"))["success"]
    assert store._clean_tips({"device": "x", "offset": 5}) == {"device": "", "offset": 0}
