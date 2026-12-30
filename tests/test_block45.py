"""Block B45: mixed and smoked are two steps, the timer guesses no mix, learning from the diary (#134, #135, #128)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Tobacco, best_setup, other_shares, tasted
from custom_components.hookah_mixer.store import HookahStore

from .test_block24 import PLANS, do, forward, later
from .test_block39 import KEY, MIX, ok, two_boxes
from .test_ha import call, ready  # noqa: F401
from .test_larder_716 import Larder716, items, stock

READY = {"shares": MIX["shares"], "grams": 10}


def grams(store: HookahStore) -> float:
    return sum(t.stock_g or 0 for t in store.tobaccos())


async def mixed(client, **more) -> dict:
    return await ok(client, "take_grams", items=items(), key=KEY, ready=READY, **more)


async def test_mixed_deducts_and_smoked_writes(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    done = [await mixed(client), await mixed(client)]  # the same mix twice
    left = grams(store)
    state = await ok(client, "state")
    assert [r["content"]["booked"]["grams"] for r in state["ready"]] == [10, 8]  # there was no more
    mix = store.mixes[KEY]
    assert mix["diary"] == [] and store.smoked_counts()[KEY] == 0 and not any(store.last_smoked().values())
    # smoked: the diary of now, with what was deducted then, and nothing is deducted again
    answer = await ok(client, "box_empty", box_id=done[0]["ready"], smoked=True)
    (entry,) = mix["diary"]
    assert entry["later"] and entry["box"] == "" and entry["booked"]["grams"] == 10 and grams(store) == left
    assert store.smoked_counts()[KEY] == 1 and sum(1 for r in answer["ready"] if r["content"]) == 1
    # taken back, and noted again with a result
    await ok(client, "box_undo", box_id=done[0]["ready"])
    assert mix["diary"] == [] and store.smoked_counts()[KEY] == 0 and mix["count"] == 0
    await ok(client, "box_empty", box_id=done[0]["ready"], smoked=True)
    await ok(client, "diary_add", key=KEY, result="fine", stars=4, taste={"mint": "much"})
    (entry,) = mix["diary"]
    assert entry["later"] and (entry["stars"], entry["taste"], entry["result"]) == (4, {"mint": "much"}, "fine")
    await ok(client, "diary_delete", key=KEY, ts=entry["ts"])
    assert mix["count"] == 0
    # taking the deduction back takes the mix off the list
    await ok(client, "undo_take", booking=done[1]["booking"])
    assert not [r for r in store.ready if r["content"]]


async def test_nothing_taken_is_not_mixed(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    assert not (await call(client, "take_grams", items=items(), key=KEY, ready=READY))["success"]
    # without any grams it is only remembered, and can be taken back
    r = await ok(client, "ready_add", grams=15, key=KEY, **{k: MIX[k] for k in ("ids", "shares")})
    assert store.box(r["box"])["content"]["booked"] is None
    await ok(client, "ready_drop", ready_id=r["box"])
    assert store.ready == []
    assert not (await call(client, "ready_add", grams=15, ids=MIX["ids"], shares=[100]))["success"]


async def test_a_part_into_a_container(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, two = await two_boxes(client)
    rid = (await mixed(client))["ready"]
    await ok(client, "ready_to_box", ready_id=rid, box_id=one, grams=4)
    left, moved = store.box(rid)["content"], store.box(one)["content"]
    assert (left["grams"], left["booked"]["grams"], moved["grams"], moved["booked"]["grams"]) == (6, 6, 4, 4)
    assert store.smoked_counts()[KEY] == 0
    answer = await call(client, "ready_to_box", ready_id=rid, box_id=one, grams=6)
    assert answer["error"]["code"] == "full"
    await ok(client, "ready_to_box", ready_id=rid, box_id=one, grams=6, replace=True)
    assert store.ready == []
    await ok(client, "box_undo", box_id=one)  # both are there again
    assert store.box(one)["content"]["grams"] == 4 and [r["content"]["grams"] for r in store.ready] == [6]
    assert not (await call(client, "ready_to_box", ready_id=store.ready[0]["id"], box_id=rid, grams=1))["success"]
    assert store.box(two)["content"] is None


async def test_backup_and_tidy(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    first = store.add_ready(MIX["ids"], MIX["shares"], 15)
    store.add_ready(MIX["ids"], MIX["shares"], 20)
    data = HookahStore.clean_user_data(store.user_data())
    assert data["ready"] == store.ready and backup.counts(data)["ready"] == 2
    store.empty_box(first["id"], False)
    freezer.tick(timedelta(hours=25))
    assert len(store.ready_json()) == 1
    store.add_ready(MIX["ids"], MIX["shares"], 20)
    assert len(store.ready) == 2 and all(r["content"] for r in store.ready)  # it waits as long as you like
    with pytest.raises(ValueError):
        for _ in range(40):
            store.add_ready(MIX["ids"], MIX["shares"], 20)


async def test_the_timer_takes_what_was_chosen(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    rid = (await mixed(client))["ready"]
    await ok(client, "timer_start", plan=PLANS["ehmd"], setup={"device": "ehmd", "head_desc": "clay"})
    session = store.session
    assert session["mix"] is None and session["setup"]["head_desc"] == "clay"
    assert not (await call(client, "timer_mix", session_id="x", box=rid))["success"]
    assert not (await call(client, "timer_mix", session_id=session["id"], box="gone"))["success"]
    await ok(client, "timer_mix", session_id=session["id"], ids=MIX["ids"], key=KEY)
    await ok(client, "timer_mix", session_id=session["id"])
    assert store.session["mix"] is None
    await forward(hass, freezer, minutes=40)
    await do(hass, "end_session")
    client = await later(hass, hass_ws_client)
    last = store.last_session
    await ok(client, "timer_mix", session_id=last["id"], box=rid)  # chosen only at the end
    await ok(client, "timer_diary", session_id=last["id"], head_desc="clay", stars=5)
    (entry,) = store.mixes[KEY]["diary"]
    assert store.box(rid)["content"] is None and store.mixes[KEY]["count"] == 1
    assert entry["stars"] == 5 and entry["booked"]["grams"] == 10 and entry["smoke"]["steps"]
    assert not (await call(client, "timer_mix", session_id=last["id"]))["success"]  # it is noted


async def test_smoked_while_the_timer_ran(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    """ "Smoked" in the list and the diary of the timer afterwards are one session."""
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    rid = store.add_ready(MIX["ids"], MIX["shares"], 15)["id"]
    await ok(client, "timer_start", plan=PLANS["ehmd"], box=rid)
    await forward(hass, freezer, minutes=30)
    store.empty_box(rid, True)
    await do(hass, "end_session")
    client = await later(hass, hass_ws_client)
    await ok(client, "timer_diary", session_id=store.last_session["id"], result="fine")
    (entry,) = store.mixes[KEY]["diary"]
    assert entry["result"] == "fine" and entry["later"] and store.mixes[KEY]["count"] == 1


def entry(day: int, stars: int = 0, coals: str = "3x 26", **taste: str) -> dict:
    none = {"coals": "", "layout": "", "minutes": None, "steps": []}
    setup = {"device": "hmd", "head": "phunnel", "head_desc": ""}
    return {
        "ts": f"2026-01-{day:02}",
        "setup": setup,
        "start": none,
        "smoke": {**none, "coals": coals, "minutes": 60 + day},
        "stars": stars,
        "taste": taste,
    }


def test_it_says_nothing_with_few_sessions() -> None:
    assert best_setup([])["verdict"] == "few"
    assert best_setup([entry(1, 5), entry(2, 5)])["verdict"] == "few"
    assert best_setup([entry(1, 5), entry(2, 1, "2x 27"), entry(3, 4, "4x 26")])["verdict"] == "few"  # each only once
    assert best_setup([entry(1, 5), entry(2, 5), entry(3, 4)])["verdict"] == "one"
    assert best_setup([entry(1, 4), entry(2, 4), entry(3, 4, "2x 27")])["verdict"] == "even"
    found = best_setup([entry(1, 5), entry(3, 4), entry(2, 2, "2x 27"), entry(4)])
    assert found["verdict"] == "clear" and (found["rated"], found["sessions"]) == (3, 4)
    best = found["setups"][0]
    assert (best["coals"], best["stars"], best["sessions"], best["smoke_min"]) == ("3x 26", 4.5, 3, 63)
    assert best["ts"] == "2026-01-01"


def test_other_shares_are_small_steps() -> None:
    def tobacco(name: str, *notes: str) -> Tobacco:
        return Tobacco(id=name, brand="B", name=name, notes=notes)

    three = [tobacco("a", "mango"), tobacco("b", "lemon"), tobacco("c", "mint")]
    much = tasted([entry(1, mint="much"), entry(2, mint="much", mango="yes")])
    assert much == {"mint": {"yes": 0, "much": 2, "little": 0}, "mango": {"yes": 1, "much": 0, "little": 0}}
    new = other_shares(three, [50, 30, 20], much)
    assert new[2] == 15 and abs(sum(new) - 100) < 0.01 and new[0] > 50 and new[1] > 30
    assert other_shares(three, [50, 30, 20], tasted([entry(1, mango="yes")])) is None
    assert other_shares(three, [50, 30, 20], tasted([entry(1, mint="much"), entry(2, mint="little")])) is None
    all_more = tasted([entry(1, mango="little", lemon="little", mint="little")])
    assert other_shares(three, [34, 33, 33], all_more) is None  # there is no more of everything
    for shares in ([98, 1, 1], [1, 1, 98], [0, 50, 50]):
        for how in ("much", "little"):
            for note in ("mango", "lemon", "mint"):
                got = other_shares(three, shares, tasted([entry(1, **{note: how})]))
                assert got is None or (abs(sum(got) - 100) < 0.11 and min(got) >= 0)


async def test_learn_from_a_mix_and_a_tobacco(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    await ok(client, "mix_save", ids=MIX["ids"], shares=MIX["shares"])
    notes = next(t.notes for t in store.tobaccos() if t.id == MIX["ids"][0])
    await ok(client, "diary_add", key=KEY, stars=3, taste={notes[0]: "much"}, setup={"device": "hmd"})
    before = list(store.mixes[KEY]["shares"])
    found = await ok(client, "learn", key=KEY)
    assert found["verdict"] == "few" and found["taste"][notes[0]]["much"] == 1 and found["now"] == before
    assert store.mixes[KEY]["shares"] == before
    assert (await ok(client, "learn", tobacco_id=MIX["ids"][0]))["setups"][0]["setup"]["device"] == "hmd"
    assert not (await call(client, "learn", key="x"))["success"]
    assert not (await call(client, "learn"))["success"]
    assert not (await call(client, "diary_add", key=KEY, stars=6))["success"]
