"""Block B58: a friend brings tobacco along, and mixes come from both shelves (#145). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import json

import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.mixer_data import mixer_data
from custom_components.hookah_mixer.shelf_list import MAX_TOBACCOS, encode_list, read_list
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.util import dt as dt_util

from .test_block39 import fails, ok
from .test_block49 import saved
from .test_ha import ready  # noqa: F401

PLUM = {"brand": "Nebelkind", "name": "Plum Night", "aromas": "Pflaume, Vanille"}
ICE = {"brand": "Nebelkind", "name": "Ice Cap", "aromas": "mint"}


async def visit(hass, hass_ws_client, ready):  # noqa: F811
    store, ids, _ = await saved(hass, ready)
    client = await hass_ws_client(hass)
    answer = await ok(client, "visit_add", items=[PLUM, ICE], name=" Mia ")
    return store, client, ids, answer["visit"]["ids"]


async def test_the_list_holds_names_flavours_and_leaf_only(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids, _ = await saved(hass, ready)
    client = await hass_ws_client(hass)
    store.set_opinion(ids[0], {"taste": 1, "note": "secret"})
    code = (await ok(client, "visit_list", ids=ids[:2]))["code"]
    rows = read_list(f"My tobacco\n{code}\nbye")
    assert all(set(r) == {"brand", "name", "notes", "base"} for r in rows) and len(rows) == 2
    items = (await ok(client, "visit_read", text=code))["items"]
    assert {i["id"] for i in items} == set(ids[:2]) and all(i["owned"] for i in items)
    assert store.visit_json() is None  # only looked at
    brand = next(t.brand for t in store.tobaccos() if t.id == ids[0])
    line = (await ok(client, "visit_read", text=f"{brand.upper()} Something New (mint)"))["items"][0]
    assert (line["brand"], line["name"], line["id"]) == (brand, "Something New", None)
    await fails(client, "visit_list", "not_found", ids=["nope"])


def test_plain_text_and_other_lists_are_read() -> None:
    rows = read_list("- Nebelkind Ice Cap (Minze, Zitrone)\n2. Plum Night\n\n")
    assert [(r["brand"], r["name"]) for r in rows] == [("", "Nebelkind Ice Cap"), ("", "Plum Night")]
    assert set(rows[0]["notes"]) == {"mint", "lemon"} and rows[1]["notes"] == []
    shelf = json.dumps([{"brand": "A", "name": "B", "aromas": ["mint"], "stock_g": 120, "price": 9}])
    assert read_list(shelf) == [{"brand": "A", "name": "B", "notes": ["mint"], "base": ""}]
    assert len(read_list("\n".join(f"Sort {n}" for n in range(500)))) == MAX_TOBACCOS


@pytest.mark.parametrize("text", ["", "\n \n", "mxs1.AAAAAAAAAAAA", "{}", "[1, 2]", "[" * 5000, "mxm1.AAAAAAAAAAAA"])
def test_rubbish_is_refused(text: str) -> None:
    with pytest.raises(ValueError):
        read_list(text)


def test_a_code_cannot_blow_up() -> None:
    """A tiny code that unpacks to a lot is not read to its end."""
    import base64
    import zlib

    bomb = base64.urlsafe_b64encode(zlib.compress(b'{"b":{"' + b"x" * 5_000_000 + b'":[]}}', 9)).decode().rstrip("=")
    with pytest.raises(ValueError):
        read_list(f"mxs1.{bomb}")
    assert encode_list([]).startswith("mxs1.")


async def test_brought_along_is_not_on_the_shelf(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, ids, theirs = await visit(hass, hass_ws_client, ready)
    assert store.visit["name"] == "Mia" and store.brought() == set(theirs)
    assert store.custom[theirs[0]]["notes"] == ["plum", "vanilla"]
    assert not store.owned & set(theirs) and not any(t.available for t in store.tobaccos() if t.id in theirs)
    assert {t.id for t in store.here() if t.available} >= set(theirs)
    assert not any(t.available for t in mixer_data(store).tobaccos if t.id in theirs)  # the mix of the day, sensors
    state = await ok(client, "state")
    mine = {t["id"]: t for t in state["tobaccos"]}
    assert all(mine[i]["brought"] and not mine[i]["owned"] for i in theirs) and "brought" not in mine[ids[0]]
    shop = await ok(client, "shopping")
    assert not {u["id"] for u in shop["useful"]} & set(theirs)
    assert not any("Mia" in json.dumps(s.as_dict(), default=str) for s in hass.states.async_all())


async def test_what_both_have_counts_as_the_own(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, ids, theirs = await visit(hass, hass_ws_client, ready)
    answer = await ok(client, "visit_add", items=[{"id": ids[0]}, {"id": "unknown"}, PLUM])
    assert answer["visit"]["ids"] == [*theirs, ids[0]] and answer["visit"]["name"] == "Mia"
    assert ids[0] not in store.brought()


async def test_a_mix_from_both_shelves(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, ids, theirs = await visit(hass, hass_ws_client, ready)
    for _ in range(12):
        got = await ok(client, "mix_and_match", size=2, both=True)
        found = set(got["mix"]["ids"])
        assert got["both"] is True and found & set(theirs) and found - set(theirs)
    kept = await ok(client, "mix_and_match", size=2, both=True, keep=[theirs[1]])
    assert theirs[1] in kept["mix"]["ids"] and kept["both"]
    fits = await ok(client, "suggest", selected=ids[:1], only_shelf=True, limit=50)
    assert {s["id"] for s in fits["suggestions"]} & set(theirs)
    for mine in ids:  # what is blocked stays out, also when only blocked pairs are left
        store.block(sorted([mine, theirs[1]]), True)
    for _ in range(6):
        assert theirs[1] not in (await ok(client, "mix_and_match", size=2, both=True))["mix"]["ids"]
    store.end_visit()
    alone = await ok(client, "mix_and_match", size=2, both=True)
    assert "both" not in alone and not set(alone["mix"]["ids"]) & set(theirs)


async def test_only_the_own_part_is_taken(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, ids, theirs = await visit(hass, hass_ws_client, ready)
    pack = store.save_own_pack(None, ids[0], 1, grams=100, size=200)
    items = [{"tobacco_id": ids[0], "grams": 12}, {"tobacco_id": theirs[0], "grams": 8}]
    answer = await ok(client, "take_grams", items=items, diary=True, key="|".join(sorted([ids[0], theirs[0]])))
    assert pack and [r["taken"] for r in answer["results"]] == [12, 0] and answer["results"][1]["brought"]
    mix = store.mixes["|".join(sorted([ids[0], theirs[0]]))]
    entry = mix["diary"][-1]
    assert dict(zip(mix["ids"], mix["shares"], strict=True)) == {ids[0]: 60, theirs[0]: 40}
    assert entry["brought"] == [theirs[0]] and entry["booked"]["grams"] == 12 and "Mia" not in json.dumps(mix)
    store.end_visit()
    assert theirs[0] in store.custom and theirs[1] not in store.custom  # the saved mix still has its tobacco
    store.save_mix(mix["ids"], key=mix.get("key"), rating=5)
    assert theirs[0] not in {m["id"] for m in (await ok(client, "shopping"))["missing"]}


async def test_a_container_remembers_it(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _, ids, theirs = await visit(hass, hass_ws_client, ready)
    jar = store.add_ready([ids[0], theirs[0]], [50, 50], 20)
    store.end_visit()
    assert theirs[0] in store.custom
    store.empty_box(jar["id"], True)
    assert store.mixes["|".join(sorted([ids[0], theirs[0]]))]["diary"][-1]["brought"] == [theirs[0]]


async def test_it_ends_by_itself(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    store, client, ids, _ = await visit(hass, hass_ws_client, ready)
    store.end_visit()
    freezer.move_to("2027-01-02T18:00:00+00:00")
    theirs = (await ok(client, "visit_add", items=[PLUM, ICE]))["visit"]["ids"]
    store.save_mix([ids[0], theirs[0]], suggested=True)
    first = dt_util.parse_datetime(store.visit["until"])
    assert timedelta(0) < first - dt_util.utcnow() <= timedelta(days=1)
    later = (dt_util.utcnow() + timedelta(hours=30)).isoformat()
    assert (await ok(client, "visit_set", until=later))["visit"]["until"] == later
    await fails(client, "visit_set", "invalid_format", until="2027-02-02T18:00:00+00:00")
    await fails(client, "visit_set", "invalid_format", until="2027-01-03T18:00:00")
    freezer.move_to("2027-01-04T01:00:00+00:00")
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert store.visit == HookahStore._clean_visit(None) and not set(theirs) & set(store.custom)
    assert not any(theirs[0] in m["ids"] for m in store.mixes.values())  # it was a mere suggestion


async def test_end_undo_and_taking_one_away(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, _, theirs = await visit(hass, hass_ws_client, ready)
    assert (await ok(client, "visit_remove", tobacco_id=theirs[1]))["visit"]["ids"] == theirs[:1]
    await fails(client, "visit_remove", "not_found", tobacco_id=theirs[1])
    ended = await ok(client, "visit_end")
    assert ended["visit"] is None and theirs[0] not in store.custom
    before = ended["before"]
    again = await ok(client, "visit_add", **before)
    assert again["visit"] == {"name": "Mia", "until": before["until"], "ids": theirs[:1]}
    assert (await ok(client, "visit_remove", tobacco_id=theirs[0]))["visit"] is None
    await fails(client, "visit_set", "not_found", name="x")


async def test_it_is_in_the_backup_and_in_no_shared_mix(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, client, ids, theirs = await visit(hass, hass_ws_client, ready)
    file = json.loads(json.dumps(backup.export(store, "1.44.0")))
    assert backup.preview(store, file)["file"]["visit"] == 2
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert other.visit == store.visit and other.brought() == set(theirs)
    shared = await ok(client, "mix_share", ids=[ids[0], theirs[0]], lang="en", name="", note="")
    assert "Mia" not in shared["text"]
