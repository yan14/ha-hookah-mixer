"""Block B50: coals and accessories are counted, deducted only when confirmed (#137). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import json
from pathlib import Path
import re

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine.session import diary_of
from custom_components.hookah_mixer.store.supplies import SUPPLY_KINDS, coals_in
from homeassistant.core import SupportsResponse
from homeassistant.util import dt as dt_util

from .test_block25 import shelf
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("2x 27", [(2, 27)]),
        ("3 × 26 mm", [(3, 26)]),
        ("2x27 + 1x25", [(2, 27), (1, 25)]),
        ("3", [(3, 0)]),
        ("3 Kohlen", [(3, 0)]),
        ("27er, 3 Stück", [(3, 27)]),
        ("Naturkohle", []),
        ("Naturkohle 27", []),
        ("2026", []),
        ("", []),
    ],
)
def test_reading_the_coals_of_the_diary(text: str, found: list) -> None:
    assert coals_in(text) == found


async def saved(hass, ready):  # noqa: F811
    store, ids = await shelf(hass, ready)
    store.save_mix(ids[:2])
    return store, "|".join(sorted(ids[:2]))


async def test_nothing_without_an_entry_and_nothing_by_itself(hass, ready, freezer) -> None:  # noqa: F811
    store, key = await saved(hass, ready)
    store.add_diary(key, smoke={"coals": "2x 27"})
    assert store.supplies_json() == {"items": [], "open": [], "log": [], "costs": {}}
    freezer.tick(60)
    coal = store.save_supply(None, name="Coal", kind="coal", size=27, amount=10)
    assert store.supplies_json()["open"] == []  # from before there was something to count
    freezer.tick(2 * 86400)
    store.add_diary(key, smoked=True)
    assert store.supplies_json()["open"] == []  # the diary names no coals: nothing is guessed
    freezer.tick(2 * 86400)
    store.add_diary(key, start={"coals": "3x 27"}, smoke={"coals": "2x 27"})
    (one,) = store.supplies_json()["open"]
    assert (one["coals"], one["parts"]) == ("3x 27", {coal: 3})  # one of the phases, not both
    assert store.supply(coal)["amount"] == 10


async def test_deduct_undo_and_not_twice(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    store, key = await saved(hass, ready)
    client = await hass_ws_client(hass)
    coal = (await ok(client, "supply_save", name="Coal", kind="coal", size=27, amount=5, pack=50, price=10))["done"]
    freezer.tick(60)
    store.add_diary(key, smoke={"coals": "4x 27"})
    before = store.mixes[key]["diary"][-1]
    one = (await ok(client, "mixes"))["supplies"]["open"][0]
    got = (await ok(client, "supply_use", session=one["session"], parts=one["parts"]))["supplies"]
    assert (got["open"], got["items"][0]["amount"], got["items"][0]["use"]) == ([], 1, 4)
    assert got["costs"] == {one["session"]: 0.8}
    assert store.mixes[key]["diary"][-1] == before  # the costs of the tobacco are untouched
    assert not (await call(client, "supply_use", session=one["session"], parts={coal: 1}))["success"]
    got = (await ok(client, "supply_undo", entry=got["log"][0]["id"]))["supplies"]
    assert got["items"][0]["amount"] == 5 and len(got["open"]) == 1 and got["costs"] == {}
    # more than there is: down to nothing, and undo gives back only what was taken
    got = (await ok(client, "supply_use", session=one["session"], parts={coal: 9}))["supplies"]
    assert got["items"][0]["amount"] == 0 and got["items"][0]["is_low"] and got["log"][0]["parts"][0]["n"] == 5
    assert (await ok(client, "supply_undo", entry=got["log"][0]["id"]))["supplies"]["items"][0]["amount"] == 5
    # "Do not deduct" is not asked again, also when the entry moves to another day
    got = (await ok(client, "supply_use", session=one["session"], parts={}))["supplies"]
    assert got["open"] == [] and got["log"] == []
    day = dt_util.now().date() - timedelta(days=1)
    freezer.tick(86400 * 2)
    store.edit_diary(key, before["ts"], smoke={"coals": "4x 27"}, day=day + timedelta(days=2))
    assert store.mixes[key]["diary"][-1]["ts"] != before["ts"] and store.supplies_json()["open"] == []


async def test_which_coal_and_how_many(hass, ready, freezer) -> None:  # noqa: F811
    store, key = await saved(hass, ready)
    big = store.save_supply(None, name="Big", kind="coal", size=27, amount=50)
    small = store.save_supply(None, name="Small", kind="coal", size=25, amount=50, per=2)
    foil = store.save_supply(None, name="Foil", kind="foil", amount=50, per=1)
    tips = store.save_supply(None, name="Tips", kind="mouthpiece", amount=50, per=3)
    other = store.save_supply(None, name="Wipes", kind="other", amount=50)

    def after(**entry) -> dict:
        freezer.tick(2 * 86400)
        store.add_diary(key, **entry)
        return store.supplies_json()["open"][0]["parts"]

    assert after(smoke={"coals": "2x 27 + 1x 25"}) == {big: 2, small: 1, foil: 1, tips: 3}
    assert after(setup={"device": "hmd"}, smoke={"coals": "3"}) == {tips: 3}  # two sizes: you choose
    assert after(setup={"device": "ehmd"}, result="x") == {tips: 3}  # no coals there
    assert after(setup={"device": "foil"}, result="x") == {small: 2, foil: 1, tips: 3}  # your number
    assert after(setup={"device": "hmd"}, smoke={"coals": "2x 27"}, fresh=2) == {big: 6, tips: 3}
    assert other not in after(result="x")
    freezer.tick(timedelta(days=20))
    assert store.supplies_json()["open"] == []  # nobody remembers that


def test_the_timer_tells_how_often_new_coals_came() -> None:
    steps = [{"minutes": 5, "say": s, "temp": None, "wait": s == "replace"} for s in ("ready", "heated", "replace")]
    log = [{"what": "done", "at": 300.0 * (i + 1), "index": i} for i in range(3)]
    plan = {"kind": "coal", "steps": steps, "coals": "2x 27", "layout": "", "start_temp": None}
    session = {"plan": plan, "log": log, "started": 0.0, "ended": 3000.0}
    assert diary_of(session)["fresh"] == 1
    log[2]["what"] = "skip"
    assert "fresh" not in diary_of(session)


async def test_the_plan_counts_one_kind_of_coal(hass, ready, freezer) -> None:  # noqa: F811
    store, key = await saved(hass, ready)
    a = store.save_supply(None, name="A", kind="coal", size=27, amount=50, per=3)
    b = store.save_supply(None, name="B", kind="coal", size=25, amount=50)
    tips = store.save_supply(None, name="Tips", kind="mouthpiece", amount=50, per=2)

    def plan() -> dict:
        return {i["id"]: i["use"] for i in store.supplies_json()["items"] if i["plan"]}

    assert plan() == {a: 3, tips: 2}
    for n in (2, 3):
        store.use_supplies({b: n}, f"{key}@{n}")
    assert plan() == {b: 3, tips: 2}  # used last, 2.5 rounded up
    store.use_supplies({a: 1})  # by hand is no session
    assert plan() == {b: 3, tips: 2}


async def test_packs_and_limits(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    client = await hass_ws_client(hass)
    foil = (await ok(client, "supply_save", name="  Foil  50 ", kind="foil", amount=4, low=5))["done"]
    assert store.supply(foil)["name"] == "Foil 50" and store.supplies_json()["items"][0]["is_low"]
    assert not (await call(client, "supply_buy", item=foil))["success"]  # nobody said how many are in one
    await ok(client, "supply_save", item=foil, pack=50)
    got = (await ok(client, "supply_buy", item=foil))["supplies"]
    assert got["items"][0]["amount"] == 54 and not got["items"][0]["is_low"] and got["log"][0]["cost"] is None
    assert (await ok(client, "supply_undo", entry=got["log"][0]["id"]))["supplies"]["items"][0]["amount"] == 4
    for bad in ({"name": " "}, {"item": foil, "name": ""}, {"item": "x", "low": 1}, {"item": foil, "amount": -1}):
        assert not (await call(client, "supply_save", **bad))["success"]
    assert not (await call(client, "supply_use", parts={"x": 1}))["success"]
    assert not (await call(client, "supply_use", parts={foil: 0}))["success"]
    assert not (await call(client, "supply_undo", entry="x"))["success"]
    assert (await ok(client, "supply_delete", item=foil))["supplies"]["items"] == []
    assert not (await call(client, "supply_delete", item=foil))["success"]


async def test_shopping_list_only_on_a_tap(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    client = await hass_ws_client(hass)
    lines: list[dict] = []
    hass.services.async_register(
        "todo", "get_items", lambda c: {"todo.shop": {"items": lines}}, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register("todo", "add_item", lambda c: lines.append({"summary": c.data["item"]}))
    hass.states.async_set("todo.shop", "0", {"friendly_name": "Shop"})
    coal = store.save_supply(None, name="Coal 27", kind="coal", amount=0)
    store.use_larder = False
    answer = await call(client, "supply_shop", item=coal)
    assert answer["error"]["code"] == "no_list" and lines == []
    await ok(client, "set_todo_list", entity_id="todo.shop")
    assert await ok(client, "supply_shop", item=coal) == {"item": "Coal 27", "already": False, "list": "Shop"}
    assert (await ok(client, "supply_shop", item=coal))["already"] and lines == [{"summary": "Coal 27"}]
    assert not (await call(client, "supply_shop", item="x"))["success"]


async def test_backup_and_broken_data(hass, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    store.save_supply(None, name="Coal", kind="coal", amount=7)
    file = json.loads(json.dumps(backup.export(store, "1.36.0")))
    assert backup.preview(store, file)["file"]["supplies"] == 1
    store.supplies["items"][0]["amount"] = 1
    store.restore(backup.read(file))
    assert store.supplies["items"][0]["amount"] == 7
    del file["data"]["supplies"]
    store.restore(backup.read(file))
    assert store.supplies["items"][0]["amount"] == 7  # an older file leaves it
    bad = {
        "items": [3, {"id": "a"}, {"id": "b", "name": "B", "kind": 4, "amount": "x", "price": True, "size": 27}],
        "log": [{"id": "1", "parts": [{"item": "gone", "n": 2}]}, {"id": "2", "parts": 5}, 7],
    }
    clean = store._clean_supplies(bad)
    assert [(i["name"], i["kind"], i["amount"], i["size"]) for i in clean["items"]] == [("B", "other", 0, None)]
    assert clean["log"] == [] and store._clean_supplies([1]) == {"items": [], "log": []}


def test_the_kinds_are_the_same_on_both_sides() -> None:
    root = Path("custom_components/hookah_mixer/frontend/panel")
    listed = re.search(r"const KINDS = \[(.*?)\]", (root / "supplies.js").read_text("utf-8"))
    assert listed and tuple(re.findall(r'"([^"]+)"', listed[1])) == SUPPLY_KINDS
    texts = (root / "texts.js").read_text("utf-8")
    assert all(texts.count(f"su_{k}:") == 2 for k in SUPPLY_KINDS)
