"""Block B21: shares that stay, the best compromise, taste of the set shares, diary days, undoing cleanly."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.hookah_mixer.engine import hold_shares
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.util import dt as dt_util

from .test_block11 import M, P, call, client, ready, tob  # noqa: F401

KEY = "|".join(sorted([M, P]))


@pytest.mark.parametrize(
    ("notes", "shares", "held", "want"),
    [
        (["mango", "peach", "mint"], [60, 30, 10], {"0": 24.5}, [24.5, 65.5, 10.0]),
        (["mango", "mint"], [90, 10], {"0": 45}, [90.0, 10.0]),  # nobody wants 55 % mint
        (["mango", "peach"], [60, 40], {"0": 100}, [95.0, 5.0]),
        (["mango", "peach"], [60, 40], {}, [60, 40]),
        (["mango", "peach"], [60, 40], {"0": 70, "1": 30}, [60, 40]),
    ],
)
def test_held_shares(notes, shares, held, want) -> None:
    items = [tob(str(i), note) for i, note in enumerate(notes)]
    got = hold_shares(items, shares, held)
    assert list(got) == pytest.approx(want) and sum(got) == pytest.approx(100)


async def test_a_held_tobacco_keeps_its_share(client) -> None:  # noqa: F811
    for _ in range(6):
        mix = (await call(client, "mix_and_match", size=3, keep=[P], held={P: 33.3}))["result"]["mix"]
        assert mix["shares"][mix["ids"].index(P)] == pytest.approx(33.3)


async def test_the_best_compromise_says_so(client) -> None:  # noqa: F811
    for name, note in (("Rose", "rose"), ("Tea", "earl_grey"), ("Cola", "cola"), ("Nut", "peanut")):
        await call(client, "save", brand="T", name=name, on_shelf=True, notes=[note], base="", strength="", origin="")
    ok = (await call(client, "mix_and_match", size=2))["result"]
    assert ok["mix"] and "weak" not in ok
    none = (await call(client, "mix_and_match", size=2, without=["fam:fruit", "fam:fresh_cool"]))["result"]
    assert none.get("weak") is not None or none["mix"]
    empty = (
        await call(
            client,
            "mix_and_match",
            size=2,
            without=[f"fam:{f}" for f in ("fruit", "fresh_cool")] + ["rose", "earl_grey", "cola", "peanut"],
        )
    )["result"]
    assert (empty["mix"], empty["weak"], empty["left"]) == (None, False, 0)


async def test_taste_follows_the_set_shares(client) -> None:  # noqa: F811
    for name, note in (("Vanilla", "vanilla"), ("Lemon", "lemon")):
        await call(client, "save", brand="T", name=name, on_shelf=True, notes=[note], base="", strength="", origin="")
    ids = {t["name"]: t["id"] for t in (await call(client, "state"))["result"]["tobaccos"]}
    pair = [ids["Vanilla"], ids["Lemon"]]
    sweet = (await call(client, "grams", ids=pair, total_g=20, shares=[97, 3]))["result"]
    sharp = (await call(client, "grams", ids=pair, total_g=20, shares=[3, 97]))["result"]
    assert (sweet["taste"], sharp["taste"]) == ("too_sweet", "too_sharp")


async def test_diary_day_and_correction(client) -> None:  # noqa: F811
    await call(client, "mix_save", ids=[M, P], name="Mine")
    today = dt_util.now().date()
    past, later = (today - timedelta(days=3)).isoformat(), (today + timedelta(days=1)).isoformat()
    await call(client, "diary_add", key=KEY, result="today")
    for text in ("first", "second"):
        mix = (await call(client, "diary_add", key=KEY, result=text, day=past))["result"]["mix"]
    assert [e["result"] for e in mix["diary"]] == ["first", "second", "today"] and mix["count"] == 3
    assert mix["mixed_ts"][:10] >= mix["diary"][-1]["ts"][:10]
    assert not (await call(client, "diary_add", key=KEY, result="x", day=later))["success"]
    assert not (await call(client, "diary_add", key=KEY, result="x", day="2026-02-31"))["success"]
    ts = mix["diary"][0]["ts"]
    mix = (await call(client, "diary_edit", key=KEY, ts=ts, result="changed", day=past))["result"]["mix"]
    assert (mix["diary"][0]["ts"], mix["diary"][0]["result"], mix["count"]) == (ts, "changed", 3)
    mix = (await call(client, "diary_edit", key=KEY, ts=ts, result="moved", day=today.isoformat()))["result"]["mix"]
    assert sorted(e["result"] for e in mix["diary"]) == ["moved", "second", "today"]
    assert not (await call(client, "diary_edit", key=KEY, ts="nope", result="x"))["success"]
    assert not (await call(client, "diary_edit", key=KEY, ts=mix["diary"][0]["ts"]))["success"]


async def test_undo_makes_an_automatic_mix_a_suggestion_again(hass) -> None:
    store = HookahStore(hass)
    await store.async_load(hass)

    def session(fresh: bool, **more) -> dict:
        store.save_mix([M, P], shares=[60, 40], total_g=20, **more)
        booking = store.add_booking(KEY, [{"id": M, "grams": 12, "undo_id": "u1"}], fresh=fresh)
        store.add_diary(KEY, booked={"id": booking["id"], "grams": 12, "cost": None})
        store.drop_undone({"u1"})
        return store.mixes[KEY]

    mix = session(True)
    assert (mix["suggested"], mix["count"], mix["diary"]) == (True, 0, [])
    mix = session(True, name="Mine")
    assert not mix["suggested"] and mix["diary"][0]["booked"]["undone"] == "all"
    store.delete_mix(KEY)
    assert not session(False)["suggested"]
