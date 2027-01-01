"""Block B55: collections and the bin for deleted mixes (#142). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import json

from freezegun import freeze_time
import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.store import HookahStore
from custom_components.hookah_mixer.store.common import MAX_COLLECTIONS, MAX_DIARY, mix_key
from homeassistant.util import dt as dt_util

from .test_block25 import shelf
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401


async def loved(hass, ready) -> tuple[HookahStore, list[str], str]:  # noqa: F811
    """A shelf with one mix that holds everything a mix can hold."""
    store, ids = await shelf(hass, ready)
    a = ids[:2]
    store.save_mix(a, shares=[60, 40], total_g=18, rating=5, favorite=True, name="Evening", note="less mint")
    key = mix_key(a)
    store.add_diary(key, result="good", stars=4)
    store.save_collection("Summer", keys=[key])
    return store, ids, key


async def test_back_with_everything(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    store.save_mix(ids[1:3], rating=3)
    client = await hass_ws_client(hass)
    was, order = json.dumps(store.mixes[key]), list(store.mixes)
    stars = (await ok(client, "mixes"))["taste"]["rated"]
    await ok(client, "mix_delete", key=key)
    got = await ok(client, "mixes")
    assert key not in {m["key"] for m in got["mixes"]} and got["taste"]["rated"] == stars - 1
    (one,) = got["bin"]
    assert (one["key"], one["name"], one["rating"], one["days"], one["sessions"]) == (key, "Evening", 5, 30, 1)
    assert (await ok(client, "bin_restore", key=key))["key"] == key
    assert json.dumps(store.mixes[key]) == was and list(store.mixes) == order and not store.bin
    assert (await call(client, "bin_restore", key=key))["error"]["code"] == "not_found"


async def test_in_the_bin_it_counts_nowhere(hass, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    store.save_menu("", [{"ids": ids[:2], "shares": [60, 40], "name": "x"}], False)
    assert store.menu_items() and store.ratings() and key in store.smoked_counts()
    store.delete_mix(key)
    assert not store.menu_items() and not store.ratings() and key not in store.smoked_counts()
    assert not store.diary_hints()["coals"] and store.daily.get("ids") is None
    store.bring_back(key)
    assert store.menu_items() and store.ratings()


async def test_a_suggestion_just_goes(hass, ready) -> None:  # noqa: F811
    store, ids, _ = await loved(hass, ready)
    store.save_mix(ids[1:3], suggested=True)
    assert store.delete_mix(mix_key(ids[1:3])) and not store.bin


async def test_variations_find_their_original_again(hass, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    for share in (50, 40, 30):
        store.save_variant(key, ids[:2], [share, 100 - share], None, f"V{share}")
    one, two, three = f"{key}#1", f"{key}#2", f"{key}#3"
    store.delete_mix(two)
    store.delete_mix(key)
    assert store.mixes[one]["of"] == "" and store.mixes[three]["of"] == one
    store.bring_back(two)  # the original is gone: it joins the one that took its place
    assert store.mixes[two]["of"] == one
    store.bring_back(key)
    assert store.mixes[key]["of"] == "" and {store.mixes[k]["of"] for k in (one, two, three)} == {key}
    store.delete_mix(one)
    store.save_variant(key, ids[:2], [10, 90], None, "New")  # takes the free number 1
    assert store.bring_back(one) == f"{key}#4" and store.mixes[one]["name"] == "New"
    assert store.mixes[f"{key}#4"]["name"] == "V50"
    for k in list(store.mixes):
        store.delete_mix(k)
    for k in list(store.bin):
        store.bring_back(k)
    roots = [k for k, m in store.mixes.items() if not m["of"]]
    assert len(roots) == 1 and all(m["of"] in ("", roots[0]) for m in store.mixes.values())
    clean = HookahStore._clean_mixes(json.loads(json.dumps(list(store.mixes.values()))))[0]
    assert [m["of"] for m in clean] == [m["of"] for m in store.mixes.values()]


async def test_saved_again_meanwhile(hass, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    count = store.mixes[key]["count"]
    store.delete_mix(key)
    store.save_mix(ids[:2], shares=[70, 30], rating=2)
    store.add_diary(key, result="again", day=(dt_util.now() - timedelta(days=3)).date())
    store.bring_back(key)
    mix = store.mixes[key]
    assert (mix["shares"], mix["rating"], mix["name"], mix["favorite"]) == ([70, 30], 2, "Evening", True)
    assert {e["result"] for e in mix["diary"]} == {"good", "again"} and mix["count"] == count + 1
    store.delete_mix(key)
    store.save_mix(ids[:2], rating=1)
    store.delete_mix(key)  # twice in the bin is one entry
    assert len(store.bin) == 1 and len(store.bin[key]["mix"]["diary"]) == 2
    store.save_mix(ids[:2], suggested=True)
    store.bring_back(key)
    assert store.mixes[key]["rating"] == 1 and not store.mixes[key]["suggested"]
    many = {**mix, "diary": [{**mix["diary"][0], "ts": f"2026-01-01T00:00:{i:02}+00:00"} for i in range(MAX_DIARY)]}
    assert len(store._joined(mix, many)["diary"]) == MAX_DIARY


async def test_thirty_days(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    store.save_mix(ids[1:3], rating=3)
    now = dt_util.utcnow()
    store.delete_mix(key)
    with freeze_time(now + timedelta(days=20)):
        store.delete_mix(mix_key(ids[1:3]))
        assert [b["days"] for b in store.bin_json()] == [30, 11 if store.bin[key]["gone"] > now.isoformat() else 10]
    with freeze_time(now + timedelta(days=31)):
        assert [b["key"] for b in store.bin_json()] == [mix_key(ids[1:3])]
        with pytest.raises(LookupError):
            store.bring_back(key)
    client = await hass_ws_client(hass)
    assert (await call(client, "bin_empty", key="nope"))["error"]["code"] == "not_found"
    await ok(client, "bin_empty")
    assert not store.bin


async def test_collections(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _ids, key = await loved(hass, ready)
    client = await hass_ws_client(hass)
    (summer,) = (await ok(client, "mixes"))["collections"]
    guests = (await ok(client, "collection_save", name="  For   guests "))["collection"]
    assert guests["name"] == "For guests"
    for bad in ("", "summer", "FOR GUESTS"):
        assert (await call(client, "collection_save", name=bad))["error"]["code"] == "invalid_format"
    await ok(client, "mix_collections", key=key, collections=[summer["id"], guests["id"], "unknown"])
    assert store.mixes[key]["sets"] == [summer["id"], guests["id"]]
    await ok(client, "collection_save", name="Winter", collection=summer["id"])
    assert [c["name"] for c in store.collections] == ["Winter", "For guests"]
    gone = await ok(client, "collection_delete", collection=summer["id"])
    assert gone["keys"] == [key] and key in store.mixes and store.mixes[key]["sets"] == [guests["id"]]
    await ok(client, "collection_save", name="Winter", collection=summer["id"], keys=gone["keys"])
    assert set(store.mixes[key]["sets"]) == {summer["id"], guests["id"]}
    store.delete_mix(key)
    await ok(client, "collection_delete", collection=guests["id"])
    store.bring_back(key)
    assert store.mixes[key]["sets"] == [summer["id"]]
    assert (await call(client, "collection_delete", collection="nope"))["error"]["code"] == "not_found"
    assert (await call(client, "mix_collections", key="nope", collections=[]))["error"]["code"] == "not_found"
    for i in range(MAX_COLLECTIONS - 1):
        store.save_collection(f"C{i}")
    with pytest.raises(ValueError):
        store.save_collection("one more")


async def test_backup_and_bad_data(hass, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    store.delete_mix(key)
    file = json.loads(json.dumps(backup.export(store, "1.41.0")))
    shown = backup.preview(store, file)["file"]
    assert (shown["bin"], shown["collections"]) == (1, 1)
    store.empty_bin()
    store.restore(backup.read(file))
    assert store.bin[key]["mix"]["sets"] == [store.collections[0]["id"]] and store.bin[key]["mix"]["name"] == "Evening"
    old = {k: v for k, v in file["data"].items() if k not in ("bin", "collections")}  # from before 1.41
    store.restore(HookahStore.clean_user_data(old | {"mixes": [{"ids": ids[:2], "rating": 1, "saved": True}]}))
    assert key in store.bin and store.mixes[key]["rating"] == 1 and store.collections
    for bad in (None, [], {"x": 1}, {"x": {"mix": {"ids": ["a"]}}}):
        assert HookahStore._clean_bin(bad) == {}
    for bad in (None, {}, [1, {"id": "a"}, {"name": "x"}, {"id": "A B", "name": "x"}]):
        assert HookahStore._clean_collections(bad) == []


async def test_nothing_of_it_is_shared(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids, key = await loved(hass, ready)
    client = await hass_ws_client(hass)
    got = await ok(client, "mix_share", ids=ids[:2], shares=[60, 40])
    assert "Summer" not in json.dumps(got)
    store.delete_mix(key)
    await hass.async_block_till_done()
    states = json.dumps([[s.state, dict(s.attributes)] for s in hass.states.async_all()], default=str)
    assert "Summer" not in states and "Evening" not in states


@pytest.mark.parametrize(
    ("name", "extra"),
    [
        ("collection_save", {"name": "x"}),
        ("collection_delete", {"collection": "x"}),
        ("mix_collections", {"key": "x", "collections": []}),
        ("bin_restore", {"key": "x"}),
        ("bin_empty", {}),
    ],
)
async def test_only_for_administrators(hass, hass_ws_client, hass_admin_user, ready, name, extra) -> None:  # noqa: F811
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    assert (await call(client, name, **extra))["error"]["code"] == "unauthorized"
