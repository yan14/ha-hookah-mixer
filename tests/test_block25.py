"""Opinions on tobaccos, and mixes and pairs that are never suggested again."""

from __future__ import annotations

import json
import random

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    Blocked,
    Tobacco,
    mix_and_match,
    mix_from_template,
    substitutes,
    suggest,
)
from custom_components.hookah_mixer.mixing import make_mix, mix_of_the_day, wishes_for
from custom_components.hookah_mixer.store import HookahStore

from .test_api import call, ready  # noqa: F401

NOTES = {"a": ("mango",), "b": ("lemon",), "c": ("mint",), "d": ("raspberry",), "e": ("vanilla",), "f": ("grape",)}
POOL = [Tobacco(id=k, brand="B", name=k, notes=n, stock_g=100) for k, n in NOTES.items()]
BY = {t.id: t for t in POOL}


def ids_of(mix) -> frozenset[str]:
    return frozenset(t.id for t in mix.tobaccos)


def test_a_blocked_mix_or_pair_is_never_drawn() -> None:
    blocked = Blocked(frozenset({frozenset("abc")}), frozenset({frozenset("ad")}))
    seen = set()
    for seed in range(300):
        mix = mix_and_match(BY["a"], POOL, rng=random.Random(seed), blocked=blocked, min_score=1)
        assert mix is not None and not blocked.mix(ids_of(mix))
        seen.add(ids_of(mix))
    assert len(seen) > 2
    for seed in range(300):
        found = mix_from_template("auto", POOL, rng=random.Random(seed), blocked=blocked)
        assert found is None or not blocked.mix(ids_of(found[1]))
    # nothing else is there: rather a smaller mix or none than the blocked one
    assert len(mix_and_match(BY["a"], [BY["b"], BY["c"]], blocked=blocked, min_score=1).tobaccos) == 2
    assert mix_and_match(BY["a"], [BY["d"]], size=2, blocked=blocked, min_score=1) is None
    # the smaller mix is another one
    assert ids_of(mix_and_match(BY["a"], [BY["b"]], size=2, blocked=blocked, min_score=1)) == {"a", "b"}


def test_suggestions_and_stand_ins_leave_them_out() -> None:
    blocked = Blocked(frozenset({frozenset("abc")}), frozenset({frozenset("ad")}))
    assert {s.tobacco.id for s in suggest([BY["a"], BY["b"]], POOL, min_score=0)} == set("cdef")
    assert {s.tobacco.id for s in suggest([BY["a"], BY["b"]], POOL, min_score=0, blocked=blocked)} == set("ef")
    twin = Tobacco(id="d2", brand="B", name="d2", notes=("raspberry",), stock_g=100)
    assert [s.tobacco.id for s in substitutes(twin, [BY["a"]], POOL, min_score=0)][:1] == ["d"]
    assert "d" not in [s.tobacco.id for s in substitutes(twin, [BY["a"]], POOL, min_score=0, blocked=blocked)]


async def shelf(hass, ready) -> tuple[HookahStore, list[str]]:  # noqa: F811
    store = hass.data[DOMAIN]
    ids = [store.save_entry("Nordlicht", f"Probe {k}", list(n), "") for k, n in NOTES.items()]
    store.set_owned([t.id for t in store.tobaccos() if t.available and t.id not in ids], False)
    return store, ids


async def test_what_i_like_comes_first(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)

    async def save(tid: str, **fields) -> dict:
        return await call(client, "opinion_save", tobacco_id=tid, **fields)

    async def order() -> list[str]:
        answer = await call(client, "suggest", selected=[ids[0]], limit=50)
        return [s["id"] for s in answer["result"]["suggestions"]]

    before = await order()
    assert (await save(before[-1], taste=5, tolerate=5))["success"]
    assert (await save(before[0], taste=1, tolerate=1, heat="much", note="  Kopf  schwer "))["success"]
    assert (await order())[-1] == before[0]
    assert store.opinions[before[0]] == {"taste": 1, "tolerate": 1, "heat": "much", "note": "Kopf schwer"}
    # what I do not tolerate is not drawn, unless I pick it myself
    for _ in range(40):
        mix, _used = make_mix(store, min_score=1)
        assert mix is not None and before[0] not in ids_of(mix)
    mix, _used = make_mix(store, start_id=before[0], min_score=1)
    assert mix is None or before[0] in ids_of(mix)
    assert before[0] not in {t.id for t in wishes_for(store).drawable(store.tobaccos())}
    # fields are cleared one by one
    await save(before[0], taste=None, tolerate=None, heat=None)
    assert store.opinions[before[0]] == {"note": "Kopf schwer"}
    await save(before[0], note="")
    assert before[0] not in store.opinions
    for bad in ({"taste": 6}, {"heat": "very"}, {"tolerate": 0}):
        assert not (await save(ids[0], **bad))["success"], bad
    assert not (await save("nope", taste=3))["success"]


async def test_never_again(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    store.save_mix(ids[:3], shares=[50, 30, 20], rating=1)
    day = mix_of_the_day(store, "2026-12-25")
    assert day["ids"]
    answer = await call(client, "block", ids=list(reversed(day["ids"])))
    assert answer["result"]["blocked"][0]["pair"] is False
    again = mix_of_the_day(store, "2026-12-25")
    assert set(again["ids"]) != set(day["ids"])
    assert mix_of_the_day(store, "2026-12-25") == again  # and that one stays for the day
    await call(client, "block", ids=day["ids"])
    assert len(store.blocked) == 1  # the same tobaccos in any order
    pair = again["ids"][:2]
    pair_id = (await call(client, "block", ids=pair, pair=True))["result"]["block_id"]
    for _ in range(40):
        answer = await hass.services.async_call(
            DOMAIN, "generate_mix", {"save": False}, blocking=True, return_response=True
        )
        drawn = {t["id"] for t in answer["tobaccos"]} if "tobaccos" in answer else set()
        assert not set(pair) <= drawn and drawn != set(day["ids"])
    assert len(store.mixes) >= 1  # saved mixes are not touched
    assert (await call(client, "state"))["result"]["blocked"] == store.blocked
    assert (await call(client, "unblock", block_id=pair_id))["success"]
    assert not (await call(client, "unblock", block_id=pair_id))["success"]
    assert not (await call(client, "block", ids=ids[:3], pair=True))["success"]
    assert not (await call(client, "block", ids=[ids[0], "nope"]))["success"]
    assert not (await call(client, "block", ids=[ids[0], ids[0]]))["success"]


async def test_they_never_leave_home_assistant(hass, hass_ws_client, ready) -> None:  # noqa: F811
    """Not in shared mixes or lists, but in the backup."""
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    store.set_opinion(ids[0], {"taste": 1, "tolerate": 1, "heat": "much", "note": "GEHEIM"})
    store.block(ids[:2], True)
    store.save_mix(ids[:2], shares=[60, 40], total_g=20)
    out = [await call(client, "mix_share", ids=ids[:2], shares=[60, 40])]
    out += [await call(client, what) for what in ("shelf_export", "tobaccos_export", "mixes")]
    assert all(o["success"] for o in out)
    text = json.dumps([o["result"] for o in out])
    for word in ("GEHEIM", "tolerate", "opinion", "blocked"):
        assert word not in text, word
    file = json.loads(json.dumps(backup.export(store, "1.13.0")))
    assert "GEHEIM" in json.dumps(file)
    assert backup.preview(store, file)["file"]["opinions"] == 1
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert (other.opinions, other.blocked) == (store.opinions, store.blocked)
    del file["data"]["opinions"], file["data"]["blocked"]  # an older backup leaves them as they are
    other.restore(backup.read(file))
    assert (other.opinions, other.blocked) == (store.opinions, store.blocked)


def test_broken_data_is_dropped() -> None:
    clean = HookahStore.clean_user_data(
        {
            "opinions": {"a": {"taste": 9, "tolerate": True, "heat": "x", "note": 5}, "b": 3, "c": {"taste": 2.5}},
            "blocked": [{"ids": ["a"]}, {"ids": ["a", "b", "c"], "pair": True}, {"ids": ["a", "a"]}, 7, {"ids": "ab"}],
        }
    )
    assert clean["opinions"] == {"a": {"note": "5"}} and clean["blocked"] == []
