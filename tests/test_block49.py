"""Block B49: reminders to clean, counted from what was smoked (#136). Made-up data."""

from __future__ import annotations

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.store.care import COUNTS, NAMES, PARTS
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .test_block25 import shelf
from .test_block28 import blueprints  # noqa: F401
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401


def part(store, part_id: str) -> dict:
    return next(p for p in store.care_json() if p["id"] == part_id)


def smoke(store, key: str, **more) -> None:
    assert store.add_diary(key, smoked=True, **more)


async def saved(hass, ready):  # noqa: F811
    store, ids = await shelf(hass, ready)
    store.save_mix(ids[:2])
    return store, ids, "|".join(sorted(ids[:2]))


async def test_everything_is_off_and_no_interval_is_made_up(hass, ready) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    smoke(store, key)
    assert [p["id"] for p in store.care] == list(PARTS)
    assert not any(p["on"] or p["sessions"] or p["days"] or p["due"] for p in store.care_json())
    store.save_care("hose", on=True)
    smoke(store, key)
    assert part(store, "hose")["count"] == 1 and not part(store, "hose")["due"]  # counted, but nobody said how many


async def test_only_what_was_smoked_counts(hass, ready, freezer) -> None:  # noqa: F811
    store, ids, key = await saved(hass, ready)
    smoke(store, key)
    freezer.tick(60)
    store.save_care("hose", on=True, sessions=2)
    assert part(store, "hose")["count"] == 0  # from now on
    freezer.tick(60)
    waiting = store.add_ready(ids[:2], [50, 50], 20, key)
    store.save_mix(ids[:2], made=True)
    assert part(store, "hose")["count"] == 0  # only mixed
    store.empty_box(waiting["id"], True)
    assert part(store, "hose")["count"] == 1
    freezer.tick(60)
    smoke(store, key)
    assert part(store, "hose")["due"]
    # an entry for a day before the cleaning is no session since
    smoke(store, key, day=dt_util.now().date() - timedelta(days=3))
    assert part(store, "hose")["count"] == 2
    store.delete_diary(key, store.mixes[key]["diary"][-1]["ts"])
    assert not part(store, "hose")["due"]


async def test_a_deduction_counts_once_and_not_when_it_was_taken_back(hass, ready, freezer) -> None:  # noqa: F811
    store, ids, key = await saved(hass, ready)
    store.save_care("hose", on=True, sessions=5)
    freezer.tick(60)
    item = [{"id": ids[0], "grams": 10, "undo_id": "u1"}]
    booking = store.add_booking(key, item, fresh=False)
    store.count_booking(key)
    assert part(store, "hose")["count"] == 1
    freezer.tick(600)
    smoke(store, key, result="fein")  # written down about the same session
    assert part(store, "hose")["count"] == 1
    freezer.tick(3 * 86400)
    booking = store.add_booking(key, [{**item[0], "undo_id": "u2"}], fresh=False)
    store.add_diary(key, booked={"id": booking["id"], "grams": 10})
    assert part(store, "hose")["count"] == 2
    store.drop_undone({"u2"})
    assert part(store, "hose")["count"] == 1
    store.add_booking(key, [{**item[0], "undo_id": "u3"}], fresh=False, boxed=True)
    assert part(store, "hose")["count"] == 1


async def test_device_and_head_where_the_diary_names_them(hass, ready, freezer) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    for pid in PARTS:
        store.save_care(pid, on=True, sessions=30)
    store.save_care("bowl", counts="head:vortex")
    for setup in ({"device": "hmd", "head": "vortex"}, {"device": "ehmd", "head": "xkah"}, {}):
        freezer.tick(2 * 86400)
        smoke(store, key, setup=setup)
    assert {p["id"]: p["count"] for p in store.care_json()} == {"bowl": 2, "hose": 3, "base": 3, "hmd": 2, "ehmd": 2}


async def test_days_need_a_session(hass, ready, freezer) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    store.save_care("base", on=True, days=7)
    freezer.tick(timedelta(days=9))
    assert not part(store, "base")["due"]  # not used, not dirty
    smoke(store, key)
    now = part(store, "base")
    assert now["due"] and now["due_days"] == 0 and now["since_days"] == 9
    freezer.tick(timedelta(days=2))
    assert part(store, "base")["due_days"] == 2


async def test_cleaned_with_undo(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    client = await hass_ws_client(hass)
    for pid in ("hose", "bowl"):
        await ok(client, "care_save", part=pid, on=True, sessions=1)
    freezer.tick(60)
    smoke(store, key)
    care = {p["id"]: p for p in (await ok(client, "mixes"))["care"]}
    assert care["hose"]["due"] and care["bowl"]["due"] and care["hose"]["last"] == ""
    freezer.tick(60)
    got = (await ok(client, "care_done", parts=["hose", "bowl"]))["care"]
    assert not any(p["due"] for p in got) and got[0]["last"]
    got = (await ok(client, "care_done", parts=["hose", "bowl"], undo=True))["care"]
    assert [p["due"] for p in got[:2]] == [True, True] and got[0]["last"] == ""
    # switched off and on again it still knows the last cleaning
    store.cleaned(["hose"])
    last = part(store, "hose")["last"]
    store.save_care("hose", on=False)
    store.save_care("hose", on=True)
    assert part(store, "hose")["last"] == last
    assert not (await call(client, "care_done", parts=["no such"]))["success"]


async def test_own_parts(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    client = await hass_ws_client(hass)
    made = await ok(client, "care_save", name="  Mouth  piece ", on=True, days=3)
    assert (part(store, made["part"])["name"], part(store, made["part"])["own"]) == ("Mouth piece", True)
    assert not (await call(client, "care_save", name=" "))["success"]
    assert not (await call(client, "care_save", part=made["part"], name=""))["success"]
    assert not (await call(client, "care_save", part="hose", sessions=0))["success"]
    assert not (await call(client, "care_save", part="hose", counts="head:hat"))["success"]
    assert not (await call(client, "care_delete", part="hose"))["success"]
    await ok(client, "care_save", part="hose", name="Silicone", sessions=4)
    await ok(client, "care_save", part="hose", sessions=None, name="")
    assert (part(store, "hose")["name"], part(store, "hose")["sessions"]) == ("", None)
    assert len((await ok(client, "care_delete", part=made["part"]))["care"]) == len(PARTS)
    for i in range(11):
        await ok(client, "care_save", name=f"Part {i}")
    assert not (await call(client, "care_save", name="One more"))["success"]


async def test_backup_and_broken_data(hass, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    store.save_care("hose", on=True, sessions=4)
    file = backup.export(store, "1.35.0")
    assert backup.preview(store, file)["file"]["care"] == 1
    store.save_care("hose", on=False)
    store.restore(backup.read(file))
    assert part(store, "hose")["on"] and part(store, "hose")["sessions"] == 4
    del file["data"]["care"]
    store.restore(backup.read(file))
    assert part(store, "hose")["on"]  # an older file leaves it
    bad = [
        7,
        {"id": "x"},
        {"id": "hose", "on": 1, "sessions": True, "days": 9999, "counts": [], "since": 3, "log": "x"},
    ]
    assert store._clean_care(bad) == store._clean_care(None) == store._clean_care({"a": 1})
    assert set(NAMES["de"]) == set(NAMES["en"]) == set(PARTS) and set(PARTS.values()) <= set(COUNTS)


async def test_sensor_and_message(hass, ready, blueprints, freezer) -> None:  # noqa: F811
    store, _ids, key = await saved(hass, ready)
    state = next(s for s in hass.states.async_all("sensor") if "cleaning" in s.entity_id)
    assert state.state == "0" and state.attributes["parts"] == []
    noon = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0) + timedelta(days=1)
    freezer.move_to(noon)
    store.save_care("hose", on=True, sessions=1)
    freezer.tick(60)
    smoke(store, key)
    await hass.async_block_till_done()
    state = hass.states.get(state.entity_id)
    assert state.state == "1"
    assert state.attributes["parts"] == [{"name": "Hose", "sessions": 1, "days": 0, "due_days": 0}]

    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", "p1")}, name="Phone One"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_phone_one")
    use = {
        "path": "time_to_clean.yaml",
        "input": {"due_sensor": state.entity_id, "phones": [phone.id], "pause": 3},
    }
    assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": use}})
    await hass.async_block_till_done()
    counts = []
    for day in range(6):
        for hour in (0, 17):  # the sensor follows at midnight
            at = (noon + timedelta(days=day)).replace(hour=hour, second=6)
            if at <= dt_util.now():
                continue
            freezer.move_to(at)
            async_fire_time_changed(hass, at)
            await hass.async_block_till_done(wait_background_tasks=True)
        counts.append(len(sent))
    assert counts == [0, 1, 1, 1, 2, 2]  # the day after, then every three days
    assert (sent[0].data["title"], sent[0].data["message"]) == ("Reinigen fällig", "Hose")


def test_the_counts_are_the_same_on_both_sides() -> None:
    from pathlib import Path
    import re

    text = Path("custom_components/hookah_mixer/frontend/panel/care.js").read_text("utf-8")
    listed = re.search(r"const COUNTS = \[(.*?)\]", text)
    assert listed and tuple(re.findall(r'"([^"]*)"', listed[1])) == COUNTS


@pytest.mark.parametrize("pid", list(PARTS))
def test_usual_parts_have_a_text(pid: str) -> None:
    from pathlib import Path

    text = Path("custom_components/hookah_mixer/frontend/panel/texts.js").read_text("utf-8")
    assert text.count(f"cr_{pid}:") == 2
