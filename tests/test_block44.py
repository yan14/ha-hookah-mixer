"""Block B44: grams, places and counting without Larder (#126, #127). Made-up data."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.coordinator import snapshot
from custom_components.hookah_mixer.larder_source import LarderSnapshot, async_refresh
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.util import dt as dt_util

from .test_block9 import Larder9, stock9
from .test_block39 import KEY, MIX, ok, two_boxes
from .test_ha import call, ready  # noqa: F401
from .test_larder_716 import NANA, SMASH, items


@pytest.fixture
async def shelf(hass, hass_ws_client, ready):  # noqa: F811
    """A client, the store, and two tobaccos on the shelf without an amount."""
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    store.set_owned([t.id for t in store.tobaccos()], False)
    store.set_owned([SMASH, NANA], True)
    return client, store


def grams(store: HookahStore) -> dict[str, float | None]:
    return {t.id: t.stock_g for t in store.tobaccos() if t.available}


async def refused(client, what: str, **data) -> str:
    answer = await call(client, what, **data)
    assert not answer["success"]
    return answer["error"]["message"]


async def test_who_only_ticks_notices_nothing(shelf) -> None:
    client, store = shelf
    state = await ok(client, "state")
    assert not state["larder"]["own"] and state["larder"]["features"] == [] and state["packs"] == {}
    assert grams(store) == {SMASH: None, NANA: None} and snapshot(store)["almost_empty"] is None
    assert not (await call(client, "take_grams", items=items()))["success"]
    await ok(client, "used_up", tobacco_id=NANA)
    assert set(grams(store)) == {SMASH} and store.own_stock == {"packs": [], "log": [], "prices": []}


async def test_packs_are_taken_from_and_put_back(shelf) -> None:
    client, store = shelf
    first = (await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, price=20, count=2))["packs"]
    await ok(client, "own_pack_save", pack=first[1], grams=9, opened="2026-12-01")
    await ok(client, "own_pack_save", tobacco_id=NANA, size=50, grams=10, price=5)
    state = await ok(client, "state")
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert state["larder"]["own"] and by_id[SMASH]["stock_g"] == 209 and by_id[NANA]["low"] and not by_id[SMASH]["low"]
    assert state["pack_data"][SMASH]["price"] == 20 and state["pack_data"][SMASH]["opened"] == "2026-12-01"
    assert [t["id"] for t in snapshot(store)["almost_empty"]] == [NANA]

    # 14 g and 6 g: the open pack first, then the next one is opened
    done = await ok(client, "take_grams", items=items(14, 6), diary=True, strict=True)
    assert [r["taken"] for r in done["results"]] == [14, 6] and done["diary"]
    assert grams(store) == {SMASH: 195, NANA: 4}
    (left,) = store.own_packs_of(SMASH)
    assert left["opened"] == dt_util.now().date().isoformat()
    diary = store.mixes[KEY]["diary"]
    assert len(diary) == 1 and diary[0]["booked"]["grams"] == 20 and diary[0]["booked"]["cost"] == 2
    assert store.last_smoked()[SMASH] and store.smoked_counts()[KEY] == 1
    stats = await ok(client, "stats")
    assert stats["real"]["total"]["grams"] == 20

    # one is short: with "all or nothing" nothing is booked
    none = await ok(client, "take_grams", items=items(10, 10), strict=True)
    assert none["nothing_booked"] and grams(store) == {SMASH: 195, NANA: 4}
    part = await ok(client, "take_grams", items=items(10, 10))
    assert part["results"][1]["short"] == 6 and grams(store) == {SMASH: 185}
    assert store.cost_of([{"id": NANA, "grams": 10}]) == 1  # the price is known when the last pack is empty
    assert NANA not in store.owned and store.events[-1]["kind"] == "taken"

    for booking in (part["booking"], done["booking"]):
        back = await ok(client, "undo_take", booking=booking)
        assert not any("error" in r for r in back["results"])
    assert grams(store) == {SMASH: 209, NANA: 10} and store.own_stock["log"] == []
    assert {p["id"]: (p["grams"], p["opened"]) for p in store.own_packs_of(SMASH)} == {
        first[0]: (200, ""),
        first[1]: (9, "2026-12-01"),
    }


async def test_a_tobacco_without_an_amount_does_not_stop_the_rest(shelf) -> None:
    client, store = shelf
    await ok(client, "own_pack_save", tobacco_id=SMASH, size=200)
    done = await ok(client, "take_grams", items=items(14, 6), diary=True, strict=True)
    assert done["results"][1] == {"id": NANA, "taken": 0, "short": 0, "unknown": True}
    assert grams(store) == {SMASH: 186, NANA: None} and list(store.mixes) == [KEY]


async def test_the_last_pack_is_empty(shelf) -> None:
    client, store = shelf
    (pack,) = (await ok(client, "own_pack_save", tobacco_id=NANA, grams=12))["packs"]
    assert (await ok(client, "opened", tobacco_id=NANA))["already_open"] is False
    assert (await ok(client, "opened", tobacco_id=NANA))["already_open"] is True
    await ok(client, "used_up", tobacco_id=NANA)
    assert NANA not in store.owned and [e["kind"] for e in store.events if e["id"] == NANA][-1] == "used_up"
    assert [e["kind"] for e in store.events].count("used_up") == 1
    await ok(client, "own_undo", undo="own:" + store.own_stock["log"][-1]["id"])
    assert grams(store)[NANA] == 12 and store.own_pack(pack)["opened"]
    assert await refused(client, "own_undo", undo="own:nothere")
    assert await refused(client, "own_pack_save", tobacco_id=NANA)  # no amount
    assert await refused(client, "own_pack_save", tobacco_id="nothere", grams=5)
    assert await refused(client, "own_pack_save", pack="nothere", grams=5)


async def test_places_filter_and_moving(shelf) -> None:
    client, store = shelf
    (pack,) = (await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, place=" Keller | A "))["packs"]
    await ok(client, "own_pack_save", tobacco_id=NANA, size=50)
    bag = (await ok(client, "own_pack_move", pack=pack, place="Tasche", grams=30))["pack"]
    assert bag != pack and grams(store) == {SMASH: 200, NANA: 50}
    # more of it goes to the part that is there already
    assert (await ok(client, "own_pack_move", pack=pack, place="Tasche", grams=10))["pack"] == bag
    assert await refused(client, "own_pack_move", pack=pack, place="Keller A") == "same_place"
    state = await ok(client, "state")
    assert [a["name"] for a in state["larder"]["areas"]] == ["", "Keller A", "Tasche"]
    assert state["places"][SMASH]["own:Tasche"]["grams"] == 40 and state["own"]["places"] == ["Keller A", "Tasche"]

    await ok(client, "set_source", areas=["own:Tasche"])
    assert grams(store) == {SMASH: 40}
    assert await refused(client, "used_up", tobacco_id=NANA)  # it lies somewhere else and stays
    await ok(client, "take_grams", items=[{"tobacco_id": SMASH, "grams": 5}, {"tobacco_id": NANA, "grams": 5}])
    assert store.own_pack(bag)["grams"] == 35 and len(store.own_packs_of(NANA)) == 1
    await ok(client, "set_source", areas=[])
    await ok(client, "own_pack_move", pack=bag, place="Keller A")
    assert store.own_pack(bag)["place"] == "Keller A" and grams(store) == {SMASH: 195, NANA: 50}


async def test_counting(shelf) -> None:
    client, store = shelf
    (pack,) = (await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, grams=100))["packs"]
    # it said 100 when it was counted, 20 were smoked before the end: they stay taken
    await ok(client, "take_grams", items=[{"tobacco_id": SMASH, "grams": 20}])
    rows = [{"pack": pack, "was": 100, "grams": 90}, {"tobacco": NANA, "grams": 33}]
    undo = (await ok(client, "own_count", rows=rows))["undo"]
    assert grams(store) == {SMASH: 70, NANA: 33}
    assert store.source().history and sum(b.grams for b in store.source().history) == 20  # the difference is not smoked
    assert (await ok(client, "state"))["own"]["undo"]["how"] == "count"
    await ok(client, "own_undo", undo=undo)
    assert grams(store) == {SMASH: 80, NANA: None}
    await ok(client, "own_count", rows=[{"pack": pack, "was": 80, "grams": 0}, {"tobacco": NANA, "grams": 0}])
    assert grams(store) == {}
    assert await refused(client, "own_count", rows=[{"pack": pack, "was": 80, "grams": 0}])


async def test_off_the_shelf_and_back(shelf) -> None:
    client, store = shelf
    packs = (await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, count=2))["packs"]
    await ok(client, "set_owned", ids=[SMASH], owned=False)
    assert store.own_stock["packs"] == []
    await ok(client, "own_undo", undo=(await ok(client, "state"))["own"]["undo"]["id"])
    assert grams(store)[SMASH] == 400
    undo = (await ok(client, "own_pack_delete", pack=packs[0], thrown=True))["undo"]
    assert (await ok(client, "stats"))["real"]["thrown_g"] == 200
    await ok(client, "own_undo", undo=undo)
    assert grams(store)[SMASH] == 400


async def test_only_one_of_the_two_counts(hass, shelf) -> None:
    client, store = shelf
    await ok(client, "own_pack_save", tobacco_id=SMASH, size=1000, place="Keller")
    await ok(client, "set_source", areas=["own:Keller"])
    larder = Larder9(hass, stock9(), [])
    await async_refresh(hass, store, force=True)
    state = await ok(client, "state")
    assert state["larder"]["status"] == "ok" and not state["larder"]["own"] and grams(store)[SMASH] != 1000
    assert state["own"]["packs"][SMASH][0]["grams"] == 1000  # kept, and the dashboard says so
    for what, data in (
        ("own_pack_save", {"tobacco_id": SMASH, "grams": 5}),
        ("own_count", {"rows": [{"tobacco": SMASH, "grams": 5}]}),
    ):
        assert "Larder" in await refused(client, what, **data)
    await ok(client, "set_source", areas=["cellar"])
    assert store.areas == ["own:Keller", "cellar"] and not larder.taken
    await ok(client, "set_source", use_larder=False)
    assert grams(store) == {SMASH: 1000, NANA: None}
    # Larder is there but does not answer: the own numbers are from another time
    store.use_larder = True
    store.larder = LarderSnapshot(ok=False)
    assert not store.own_active() and grams(store)[SMASH] is None
    store.set_owned([SMASH], False)
    assert store.own_stock["packs"]


async def test_a_container_and_the_backup(hass, shelf) -> None:
    client, store = shelf
    await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, price=20)
    await ok(client, "own_pack_save", tobacco_id=NANA, size=50)
    one, _ = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **MIX)
    done = await ok(client, "take_grams", items=items(), key=KEY, for_box=True)
    await ok(client, "box_book", box_id=one, booking=done["booking"])
    assert not store.mixes[KEY]["diary"] and store.smoked_counts()[KEY] == 0 and SMASH not in store.last_smoked()

    file = backup.export(store, "1.31.0")
    assert backup.preview(store, file)["file"]["packs"] == 2
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert other.own_stock == store.own_stock
    del file["data"]["own_stock"]  # a backup from before
    other.restore(backup.read(file))
    assert other.own_stock == store.own_stock


async def test_import_and_export_with_grams(shelf) -> None:
    client, store = shelf
    await ok(client, "own_pack_save", tobacco_id=SMASH, grams=80)
    out = (await ok(client, "shelf_export"))["tobaccos"]
    assert sorted((t["name"], t.get("stock_g")) for t in out)[-1][1] == 80 or any(t.get("stock_g") == 80 for t in out)
    file = [
        {"brand": "Nordlicht", "name": "Mango", "aromas": ["mango"], "stock_g": "120,5"},
        {"brand": "Nordlicht", "name": "Ohne", "aromas": ["mango"]},
        *({"brand": t["brand"], "name": t["name"], "stock_g": 60} for t in out),
    ]
    plan = await ok(client, "shelf_import", items=file)
    assert [e["key"] for e in plan["put"]] == [NANA] and [e["key"] for e in plan["there"]] == [SMASH]
    await ok(client, "shelf_import", items=file, apply=[NANA, *(e["key"] for e in plan["unknown"])])
    assert grams(store) == {SMASH: 80, NANA: 60, "nordlicht-mango": 120.5, "nordlicht-ohne": None}


async def test_how_long_it_lasts_and_what_it_cost_before(shelf) -> None:
    client, store = shelf
    (pack,) = (await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, price=20))["packs"]
    await ok(client, "own_pack_save", tobacco_id=SMASH, size=200, price=25)
    for days in (20, 5):
        store.own_take([pack], 50)
        store.own_stock["log"][-1]["ts"] = (dt_util.utcnow() - timedelta(days=days)).isoformat()
    store._changes += 1
    state = await ok(client, "state")
    assert next(t for t in state["tobaccos"] if t["id"] == SMASH)["lasts_days"] == 63
    assert [p["price"] for p in state["products"][SMASH]["history"]] == [20, 25]


def test_broken_data_is_left_out() -> None:
    good = {"id": "a", "tobacco": "x", "grams": 5}
    raw = {
        "packs": [
            good,
            good,
            {"id": "b"},
            None,
            {**good, "id": "c", "grams": float("nan")},
            {**good, "id": "d", "size": 2},
        ],
        "log": [
            None,
            {"ts": "x"},
            {"id": "1", "ts": "2026-01-01T00:00:00+00:00", "how": "taken", "parts": [{"delta": 1}]},
        ],
        "prices": [{"tobacco": "x", "day": "2026-01-01", "price": 0}, 5],
    }
    clean = HookahStore._clean_own_stock(raw)
    assert [(p["id"], p["grams"], p["size"]) for p in clean["packs"]] == [("a", 5, None), ("d", 5, 5)]
    assert clean["log"] == [] and clean["prices"] == []
    assert HookahStore._clean_own_stock("x") == {"packs": [], "log": [], "prices": []}
