"""Block B51: guests give stars without names, apart from the user's own (#138). Made-up data."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.engine.learn import FEW_ANSWERS, SAID, best_setup, guests_say

from .test_block25 import shelf
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401

PANEL = Path("custom_components/hookah_mixer/frontend/panel")


async def session(hass, ready, **more):  # noqa: F811
    store, ids = await shelf(hass, ready)
    store.save_mix(ids[:2], shares=[60, 40])
    key = "|".join(sorted(ids[:2]))
    store.add_diary(key, smoked=True, **more)
    return store, key, store.mixes[key]["diary"][-1]["ts"], ids


def entry(store, key: str) -> dict:
    return store.mixes[key]["diary"][-1]


def test_no_average_with_few_answers() -> None:
    two = {"stars": [0, 0, 0, 1, 1], "said": {}}
    assert guests_say([two, None]) == {"answers": 2, "stars": None}
    assert guests_say([two, two]) == {"answers": 4, "stars": 4.5}
    assert guests_say([]) == {"answers": 0, "stars": None}


async def test_only_counts_are_kept(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, _ = await session(hass, ready, stars=2, result="mine")
    client = await hass_ws_client(hass)
    for stars, said in ((5, []), (3, ["strong", "sweet"]), (5, ["sweet"])):
        assert await ok(client, "guest_said", key=key, ts=ts, stars=stars, said=said) == {"before": None}
    assert entry(store, key)["guests"] == {"stars": [0, 0, 1, 0, 2], "said": {"strong": 1, "sweet": 2}}
    assert (entry(store, key)["stars"], store.mixes[key]["rating"], store.ratings()) == (2, 0, [])
    for bad in ({"stars": 0}, {"stars": 6}, {"stars": 3, "said": ["Anna"]}, {"stars": 3, "name": "Anna"}):
        assert not (await call(client, "guest_said", key=key, ts=ts, **bad))["success"]
    assert not (await call(client, "guest_said", key=key, ts="x", stars=3))["success"]
    assert not (await call(client, "guest_said", key="x", ts=ts, stars=3))["success"]
    entry(store, key)["guests"]["stars"][0] = 96
    assert not (await call(client, "guest_said", key=key, ts=ts, stars=3))["success"]  # 99 are enough


async def test_delete_and_undo(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, _ = await session(hass, ready)
    client = await hass_ws_client(hass)
    await ok(client, "guest_said", key=key, ts=ts, stars=4)
    kept = entry(store, key)["guests"]
    assert (await ok(client, "guests_set", key=key, ts=ts, answers=None))["before"] == kept
    assert entry(store, key)["guests"] is None
    await ok(client, "guests_set", key=key, ts=ts, answers=kept)
    assert entry(store, key)["guests"] == kept


async def test_they_stay_when_you_write_or_undo(hass, ready) -> None:  # noqa: F811
    store, key, ts, ids = await session(hass, ready)
    store.guest_said(key, ts, 4, [])
    kept = entry(store, key)["guests"]
    store.add_diary(key, result="written later")  # goes into the same session
    assert len(store.mixes[key]["diary"]) == 1 and entry(store, key)["guests"] == kept
    store.edit_diary(key, ts, result="corrected", stars=5)
    assert entry(store, key)["guests"] == kept
    # a deduction taken back: guests were asked, so it was a session
    other = "|".join(sorted(ids[1:3]))
    store.save_mix(ids[1:3])
    booking = store.add_booking(other, [{"id": ids[1], "grams": 10, "undo_id": "u1"}], fresh=False)
    store.add_diary(other, booked={"id": booking["id"], "grams": 10})
    store.guest_said(other, entry(store, other)["ts"], 3, [])
    before = store.mixes[other]["count"]
    store.drop_undone({"u1"})
    assert store.mixes[other]["count"] == before and entry(store, other)["guests"]
    assert not store._taken_back(entry(store, other))


async def test_beside_what_worked_best(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, _ = await session(hass, ready, setup={"device": "hmd"}, stars=3)
    client = await hass_ws_client(hass)
    before = (await ok(client, "learn", key=key))["setups"][0]
    for _i in range(3):
        store.guest_said(key, ts, 5, [])
    after = (await ok(client, "learn", key=key))["setups"][0]
    assert after["guests"] == {"answers": 3, "stars": 5.0}
    assert {**after, "guests": None} == {**before, "guests": None}
    assert best_setup(store.mixes[key]["diary"])["verdict"] == "few"


async def test_suggestions_only_when_you_want_it(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, ids = await session(hass, ready)
    client = await hass_ws_client(hass)
    for _i in range(2):
        store.guest_said(key, ts, 5, [])
    assert (await ok(client, "state"))["guests_count"] is False
    assert (await ok(client, "guests_count", on=True)) == {"guests_count": True}
    assert store.ratings() == []  # two answers say nothing
    store.guest_said(key, ts, 4, [])
    assert [(sorted(i), n) for i, n in store.ratings()] == [(sorted(ids[:2]), 5)]
    store.save_mix(ids[:2], rating=2)
    assert store.ratings()[0][1] == 2  # your own stars come first
    store.save_mix(ids[:2], rating=0)
    await ok(client, "guests_count", on=False)
    assert store.ratings() == []


async def test_nothing_of_it_leaves_home_assistant(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, ids = await session(hass, ready)
    client = await hass_ws_client(hass)
    code = await ok(client, "mix_share", ids=ids[:2], shares=[60, 40])
    states = {s.entity_id: dict(s.attributes) for s in hass.states.async_all()}
    for _i in range(4):
        await ok(client, "guest_said", key=key, ts=ts, stars=1, said=["strong"])
    store._save()  # the sensors follow
    await hass.async_block_till_done()
    assert await ok(client, "mix_share", ids=ids[:2], shares=[60, 40]) == code
    assert {s.entity_id: dict(s.attributes) for s in hass.states.async_all()} == states
    assert "guests" not in json.dumps(await ok(client, "year"))
    # but it is in the backup
    file = json.loads(json.dumps(backup.export(store, "1.37.0")))
    store.set_answers(key, ts, None)
    store.restore(backup.read(file))
    assert entry(store, key)["guests"]["stars"] == [4, 0, 0, 0, 0]


async def test_the_commands_are_for_administrators(hass, hass_ws_client, ready, hass_read_only_access_token) -> None:  # noqa: F811
    client = await hass_ws_client(hass, hass_read_only_access_token)
    at = {"key": "a", "ts": "b"}
    for kind, more in (("guest_said", {**at, "stars": 3}), ("guests_set", {**at, "answers": None})):
        assert (await call(client, kind, **more))["error"]["code"] == "unauthorized"
    assert (await call(client, "guests_count", on=True))["error"]["code"] == "unauthorized"


@pytest.mark.parametrize(
    "raw",
    [None, 3, [], {}, {"stars": [0] * 5}, {"stars": [1, 2]}, {"stars": "12345"}, {"stars": [True, 0, 0, 0, 0]}],
)
def test_broken_answers(raw) -> None:
    from custom_components.hookah_mixer.store import HookahStore

    assert HookahStore._clean_answers(raw) is None
    good = {"stars": [1, "x", -2, 0, 2], "said": {"sweet": 1, "Anna": 2, "mild": "x"}}
    assert HookahStore._clean_answers(good) == {"stars": [1, 0, 0, 0, 2], "said": {"sweet": 1}}


def test_the_same_on_both_sides() -> None:
    text = (PANEL / "answers.js").read_text("utf-8")
    listed = re.search(r"const SAID = \[(.*?)\]", text)
    assert listed and tuple(re.findall(r'"([^"]+)"', listed[1])) == SAID
    assert f"FEW = {FEW_ANSWERS}" in text
