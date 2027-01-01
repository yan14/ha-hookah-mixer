"""Block B56: a batch for several bowls, with a rest the user sets (#143). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import json

from freezegun import freeze_time
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.rest_watch import RestWatch
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.util import dt as dt_util

from .test_block39 import KEY, MIX, ok, two_boxes
from .test_block45 import grams
from .test_ha import call, ready  # noqa: F401
from .test_larder_716 import Larder716, items, stock

BASE = {k: MIX[k] for k in ("ids", "shares")}


async def made(client, total: float = 50, **batch) -> str:
    return (await ok(client, "ready_add", grams=total, key=KEY, batch={"bowl": 20, **batch}, **BASE))["box"]


async def test_bowl_by_bowl(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    rid = await made(client)
    mix = store.mixes[KEY]
    for n, left in ((1, 30), (2, 10)):
        answer = await ok(client, "box_empty", box_id=rid, smoked=True)
        item = next(r for r in answer["ready"] if r["id"] == rid)
        assert (item["content"]["grams"], item["last"]["how"], mix["count"]) == (left, "bowl", n)
    await ok(client, "box_undo", box_id=rid)
    assert store.box(rid)["content"]["grams"] == 30 and len(mix["diary"]) == mix["count"] == 1
    assert not (await call(client, "box_undo", box_id=rid))["success"]  # only the last one
    await ok(client, "box_empty", box_id=rid, smoked=True, grams=25)  # another amount
    assert store.box(rid)["content"]["grams"] == 5
    await ok(client, "box_empty", box_id=rid, smoked=True)  # what is left is less than a bowl
    assert store.box(rid)["content"] is None and mix["count"] == 3
    await ok(client, "box_undo", box_id=rid)
    assert store.box(rid)["content"]["grams"] == 5 and mix["count"] == 2
    await ok(client, "box_empty", box_id=rid, smoked=False)  # thrown away: all of it, and no session
    assert store.box(rid)["content"] is None and mix["count"] == 2


async def test_crumbs_are_nothing(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    rid = await made(client, 20.4)
    await ok(client, "box_empty", box_id=rid, smoked=True)
    assert store.box(rid)["content"] is None


async def test_deducted_once(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, two = await two_boxes(client)
    wanted = {"shares": MIX["shares"], "grams": 10, "batch": {"bowl": 3}}
    done = await ok(client, "take_grams", items=items(), key=KEY, ready=wanted)
    left, rid = grams(store), done["ready"]
    await ok(client, "box_empty", box_id=rid, smoked=True)
    content, (entry,) = store.box(rid)["content"], store.mixes[KEY]["diary"]
    assert entry["booked"]["grams"] == 3 and content["booked"]["grams"] == 7 and grams(store) == left
    await ok(client, "box_undo", box_id=rid)
    assert store.box(rid)["content"]["booked"]["grams"] == 10 and store.mixes[KEY]["diary"] == []
    await ok(client, "box_empty", box_id=rid, smoked=True)
    # the rest goes into a container and keeps being a batch
    await ok(client, "ready_to_box", ready_id=rid, box_id=one, grams=7)
    assert (store.box(one)["content"]["bowl"], store.box(one)["content"]["booked"]["grams"]) == (3, 7)
    # what was smoked already is not there for another container
    await ok(client, "box_fill", box_id=two, booking=done["booking"], **{**MIX, "grams": 5})
    assert store.box(two)["content"]["booked"] is None
    # taken back as a whole in Larder: nothing of it counts as deducted any more
    await ok(client, "undo_take", booking=done["booking"])
    assert store.box(one)["content"]["booked"] is None and store.mixes[KEY]["diary"][0]["booked"]["undone"] == "all"
    await ok(client, "box_empty", box_id=one, smoked=True)
    await ok(client, "box_undo", box_id=one)
    assert store.box(one)["content"]["grams"] == 7


async def test_cost_per_bowl(hass, ready) -> None:  # noqa: F811
    content = {"grams": 50, "booked": {"id": "x", "grams": 50.0, "cost": 10.0, "undone": ""}}
    part, rest = HookahStore._split_booked(content, 20)
    assert (part["grams"], part["cost"], rest["grams"], rest["cost"]) == (20, 4, 30, 6)


async def test_change_it_later(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **{**MIX, "grams": 40})
    content = store.box(one)["content"]
    assert content["bowl"] is None and content["rest"] == ""
    await ok(client, "batch_set", box_id=one, bowl=20, rest_h=48, tell=True)
    assert content["bowl"] == 20 and content["rest"] and content["tell"]
    was = content["rest"]
    await ok(client, "batch_set", box_id=one, bowl=10)  # the rest stays as it is
    assert (content["bowl"], content["rest"], content["tell"]) == (10, was, False)
    await ok(client, "batch_set", box_id=one, rest_h=0)
    assert content["bowl"] is None and content["rest"] == ""
    await ok(client, "box_empty", box_id=one, smoked=True)
    assert store.box(one)["content"] is None  # no batch: all of it, as before
    assert not (await call(client, "batch_set", box_id=one, bowl=10))["success"]
    assert not (await call(client, "batch_set", box_id="nope", bowl=10))["success"]


async def test_told_once_when_it_has_rested(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    phone, speaker = (async_mock_service(hass, "notify", n) for n in ("mobile_app_phone", "echo"))
    store.set_timer(
        targets=[
            {"kind": "action", "id": "notify.mobile_app_phone"},
            {"kind": "action", "id": "notify.echo", "speaker": True},
        ]
    )
    rid = await made(client, rest_h=24, tell=True)
    quiet = await made(client, rest_h=24)
    now = dt_util.utcnow()
    async_fire_time_changed(hass, now + timedelta(hours=23))
    await hass.async_block_till_done()
    assert not phone and not store.box(rid)["content"]["rested"]
    with freeze_time(now + timedelta(hours=24, minutes=1)):
        async_fire_time_changed(hass, now + timedelta(hours=24, minutes=1))
        await hass.async_block_till_done()
        assert len(phone) == 1 and not speaker
        assert rid in phone[0].data["data"]["url"] and phone[0].data["data"]["tag"] == f"mixmaker_rest_{rid}"
        assert "push" not in phone[0].data["data"] and store.box(quiet)["content"]["rested"]
        # a restart does not tell it again
        RestWatch(hass, store).async_begin()()
        await hass.async_block_till_done()
    assert len(phone) == 1 and store.next_rest() == ""


async def test_missed_while_off_is_told_after_the_start(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    store.set_timer(targets=[{"kind": "action", "id": "notify.mobile_app_phone"}])
    rid = await made(client, rest_h=1, tell=True)
    store.box(rid)["content"]["rest"] = (dt_util.utcnow() - timedelta(hours=3)).isoformat()
    RestWatch(hass, store).async_begin()()
    await hass.async_block_till_done()
    assert len(phone) == 1


async def test_the_bag_takes_what_is_mixed(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, _store = await hass_ws_client(hass), hass.data[DOMAIN]
    await made(client, 50)
    need = await ok(client, "bag", bowls={KEY: 4}, bowl_g=20)
    assert (need["bowls"], need["made"], need["total_g"]) == (4, {KEY: 50}, 30)
    need = await ok(client, "bag", bowls={KEY: 2}, bowl_g=20)
    assert (need["bowls"], need["made"], need["rows"]) == (2, {KEY: 40}, [])


async def test_backup_and_old_data(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    rid = await made(client, rest_h=24)
    await ok(client, "box_empty", box_id=rid, smoked=True)
    was = json.loads(json.dumps(store.box(rid)))
    file = json.loads(json.dumps(backup.export(store, "1.42.0")))
    store.ready = []
    store.restore(backup.read(file))
    assert store.box(rid) == was
    old = {k: v for k, v in was["content"].items() if k not in ("bowl", "rest", "rested", "tell")}
    clean = HookahStore._clean_content(old)
    assert clean["bowl"] is None and clean["rest"] == "" and not clean["tell"]
    for bad in ({"bowl": "x"}, {"bowl": 0}, {"rest": "soon"}, {"rest": 5}):
        found = HookahStore._clean_content({**old, **bad})
        assert found["bowl"] is None and found["rest"] == ""


@pytest.mark.parametrize("name", ["batch_set"])
async def test_only_for_administrators(hass, hass_ws_client, hass_admin_user, ready, name) -> None:  # noqa: F811
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    assert (await call(client, name, box_id="x"))["error"]["code"] == "unauthorized"
