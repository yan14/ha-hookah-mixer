"""Block B33: a short diary and one button for a smoked mix (#114, made-up data)."""

from __future__ import annotations

from datetime import timedelta

from custom_components.hookah_mixer.const import DOMAIN
from homeassistant.util import dt as dt_util

from .test_block10 import KEY
from .test_block24 import IDS, PLANS, do, forward, later
from .test_ha import call, ready  # noqa: F401
from .test_larder_716 import Larder716, items, stock


def mix_of(hass, key=KEY):
    return hass.data[DOMAIN].mixes[key]


async def test_smoked_without_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=KEY.split("|"))
    assert not (await call(client, "diary_add", key=KEY))["success"]  # an empty form is still no entry
    (entry,) = (await call(client, "diary_add", key=KEY, smoked=True))["result"]["mix"]["diary"]
    assert entry["result"] == "" and entry["booked"] is None and mix_of(hass)["count"] == 1
    # what is written down now goes into it
    diary = (await call(client, "diary_add", key=KEY, result="smooth", smoke={"minutes": 50}))["result"]["mix"]["diary"]
    assert [(e["ts"], e["result"], e["smoke"]["minutes"]) for e in diary] == [(entry["ts"], "smooth", 50)]
    assert mix_of(hass)["count"] == 1
    await call(client, "diary_add", key=KEY, smoked=True)  # another one is another session
    assert mix_of(hass)["count"] == 2 and len(mix_of(hass)["diary"]) == 2
    last = mix_of(hass)["diary"][-1]["ts"]
    assert (await call(client, "diary_edit", key=KEY, ts=last))["success"]  # it may stay as empty as it was
    await call(client, "diary_delete", key=KEY, ts=last)
    assert mix_of(hass)["count"] == 1


async def test_smoked_with_larder_after_the_diary(hass, hass_ws_client, ready) -> None:  # noqa: F811
    """What was noted just before and the deduction are one session."""
    Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=KEY.split("|"), name="Mine")
    await call(client, "diary_add", key=KEY, result="smooth")
    for diary in (True, False):  # the second deduction is a session of its own
        done = (await call(client, "take_grams", items=items(6, 3), diary=diary))["result"]
        assert done["diary"] is diary
    (entry,) = mix_of(hass)["diary"]
    assert entry["result"] == "smooth" and entry["booked"]["grams"] == 9.0
    assert mix_of(hass)["count"] == 2


async def test_only_deducted_after_the_diary(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=KEY.split("|"), name="Mine")
    await call(client, "diary_add", key=KEY, result="smooth")
    done = (await call(client, "take_grams", items=items()))["result"]
    assert mix_of(hass)["count"] == 1 and mix_of(hass)["diary"][0]["booked"]
    await call(client, "undo_take", booking=done["booking"])
    assert mix_of(hass)["count"] == 1 and mix_of(hass)["diary"][0]["booked"]["undone"] == "all"


async def test_an_old_entry_is_another_session(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    Larder716(hass, stock())
    store = hass.data[DOMAIN]
    store.save_mix(KEY.split("|"), name="Mine")
    store.add_diary(KEY, result="lunch")
    freezer.tick(timedelta(hours=7))
    client = await later(hass, hass_ws_client)
    await call(client, "take_grams", items=items(), diary=True)
    assert mix_of(hass)["count"] == 2 and [bool(e["booked"]) for e in mix_of(hass)["diary"]] == [False, True]


async def test_the_timer_completes_the_entry(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    """ "Smoked" with a result first, then the session of the timer: one entry, counted once."""
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=IDS)
    key = "|".join(sorted(IDS))
    await call(client, "diary_add", key=key, smoked=True)
    await call(client, "diary_add", key=key, result="smooth")
    await call(client, "timer_start", plan=PLANS["ehmd"], ids=IDS, key=key)
    await forward(hass, freezer, minutes=18, seconds=1)
    await forward(hass, freezer, minutes=30)
    await do(hass, "end_session")
    client = await later(hass, hass_ws_client)
    last = hass.data[DOMAIN].last_session
    await call(client, "timer_diary", session_id=last["id"], head_desc="clay", result="long")
    (entry,) = mix_of(hass, key)["diary"]
    assert entry["result"] == "smooth · long" and entry["setup"]["head_desc"] == "clay"
    assert entry["smoke"]["steps"] and entry["start"]["steps"] and mix_of(hass, key)["count"] == 1
    # an entry from long before the session is another one
    store = hass.data[DOMAIN]
    start = dt_util.utcnow().timestamp() + 5 * 3600
    store.add_diary(key, smoke={"minutes": 40}, since=start)
    assert len(mix_of(hass, key)["diary"]) == 2
