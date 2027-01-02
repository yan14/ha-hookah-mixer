"""Files as older versions wrote them (``scripts/storage_sample.py``): updating must never lose anything."""

import json
from pathlib import Path

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.store import HookahStore

SAMPLES = Path(__file__).parent / "storage"
FIRST, SECOND, THIRD = (f"nordlicht-sorte-{n}" for n in range(3))
KEY = f"{FIRST}|{SECOND}"


def _version(file: Path) -> tuple[int, ...]:
    return tuple(int(x) for x in file.stem.split("."))


FILES = sorted(SAMPLES.glob("*.json"), key=_version)


def _check(store: HookahStore, version: tuple[int, ...]) -> None:
    """Everything the user had in that version is there."""
    assert {t["name"] for t in store.custom.values()} == {f"Sorte {n}" for n in range(4)} | (
        {"Plum Night"} if version >= (1, 44) else set()
    )
    assert store.owned | set(store.visit["added"]) == set(store.custom) and store.custom[FIRST]["notes"] == ["mint"]
    if version < (0, 4):
        return
    mix = store.mixes[KEY]
    assert (mix["rating"], mix["favorite"], mix["shares"], mix["total_g"]) == (5, True, [60.0, 40.0], 20.0)
    assert not mix["suggested"]
    if version >= (0, 8):  # before, a mix nobody touched was only remembered to avoid repeats
        assert f"{SECOND}|{THIRD}" in store.mixes
    if version >= (0, 12):
        assert (mix["name"], mix["note"]) == ("Abend", "gut")
    if version >= (0, 13):
        assert [(h["name"], h["grams"], h["count"], h["default"]) for h in store.heads] == [("Kopf", 15.0, 2, True)]
    if version >= (0, 15):
        assert len(store.events) == 4
    if version >= (0, 16):
        assert store.extras[FIRST] == {"opened": "2026-11-01", "price": 20.0, "pack_g": 200.0}
        (entry,) = mix["diary"]
        assert mix["count"] >= 1
        if version < (0, 17):  # there were no phases yet: it is one free text now
            assert entry["result"] == "Kokos x3 · HMD · 60 min · fein"
        else:
            assert entry["result"] == "fein" and entry["smoke"]["minutes"] == 60
            assert entry["setup"] == {"device": "ehmd", "head": "phunnel", "head_desc": "Ton"}
            assert entry["start"]["steps"] == [{"minutes": 8, "deg": 310}]
    if version >= (0, 22):
        assert [t["name"] for t in store.templates] == ["Vorlage"]
        assert store.low_g == 30 and store.bag == {"bowls": {KEY: 2}, "bowl_g": 15.0}
    if version >= (1, 2):
        assert [(g["name"], g["likes"], g["dislikes"]) for g in store.guests] == [("Gast", ["mint"], ["peach"])]
        assert store.avoid == ["anise"]
        (other,) = [m for m in store.mixes.values() if m["of"]]
        assert (other["name"], other["of"], other["variant"]) == ("Zwei", KEY, 1)
    if version >= (1, 9):
        assert store.eans == {"2000000000015": FIRST}
        assert store.codes == {
            "2000000000022": {"brand": "Nordlicht", "name": "Neu", "pack_g": 25.0, "notes": ["mint"]}
        }
    if version >= (1, 11):
        assert [(p["name"], p["steps"][0]["minutes"]) for p in store.timer["plans"]] == [("Plan", 7)]
        assert store.timer["targets"][0]["id"] == "notify.mobile_app_demo"
        assert store.timer["quiet"] == {"from": "22:00", "to": "08:00"}
    if version >= (1, 12):
        assert store.timer["helpers"] == {"coal": {"id": "timer.demo", "until": "replace"}}
        assert store.timer["times"] == {"ehmd": {"0:hot": [10.0, 11.5]}}
    if version >= (1, 16):
        assert store.habit_data["on"] is False and [60.0, 40.0] in store.habit_data["forgotten"].values()
    if version >= (1, 20, 1):
        assert store.larder_names == {"nordlicht|srtnll": FIRST}
    if version >= (1, 26):
        assert store.ai_entity == "ai_task.demo"
    if version >= (1, 27):
        assert [(b["name"], b["place"], b["tag"]) for b in store.boxes] == [
            ("Pod 1", "Schublade", "tag-1"),
            ("Pod 2", "", ""),
        ]
        content = store.boxes[0]["content"]
        assert (content["key"], content["name"], content["shares"], content["grams"]) == (KEY, "Abend", [60, 40], 20)
        assert store.boxes[1]["content"] is None and store.box_notify is False
    assert len(store.supplies["items"]) == (2 if version >= (1, 36) else 0)
    if version >= (1, 36):
        coal, foil = store.supplies["items"]
        assert (coal["name"], coal["size"], coal["amount"], coal["pack"], coal["price"]) == ("Coal", 27, 60, 64, 7.5)
        assert (foil["kind"], foil["per"], [e["parts"][0]["n"] for e in store.supplies["log"]]) == ("foil", 1, [4])
    asked = [e["guests"] for m in store.mixes.values() for e in m["diary"] if e["guests"]]
    assert asked == ([{"stars": [0, 0, 0, 2, 1], "said": {"sweet": 1}}] if version >= (1, 37) else [])
    assert store.guests_count is (version >= (1, 37))
    blind = [e["guessed"] for m in store.mixes.values() for e in m["diary"] if e["guessed"]]
    assert blind == ([{"rounds": 4, "found": {"mint": 3}}] if version >= (1, 38) else [])
    if version >= (1, 40):
        assert store.levels() == {"mint": 1} and store.tuning["mint"]["ts"]
        assert all(e["shares"] for m in store.mixes.values() for e in m["diary"])
    else:
        assert store.tuning == {} and not any(e["shares"] for m in store.mixes.values() for e in m["diary"])
    if version >= (1, 41):
        (summer,) = store.collections
        assert any(summer["id"] in m["sets"] for m in store.mixes.values())
        assert len(store.bin) == 1 and all(e["mix"]["diary"] for e in store.bin.values())
    else:
        assert store.collections == [] and store.bin == {}
    jars = [b for b in store.held() if b["content"] and b["content"]["bowl"]]
    if version >= (1, 42):
        (jar,) = jars
        assert jar["content"]["grams"] == 40 and jar["content"]["rest"] and jar["last"]["how"] == "bowl"
    else:
        assert not jars
    assert store.limit == (
        {"sessions": 3, "until": "2099-01-01"} if version >= (1, 43) else {"sessions": None, "until": ""}
    )
    if version >= (1, 44):
        assert store.visit["name"] == "Mia" and len(store.visit["ids"]) == 2 and len(store.visit["added"]) == 1
        plum = store.visit["added"][0]
        assert plum in store.brought() and not store.custom[plum].get("owned") and plum not in store.owned
        assert [e["brought"] for m in store.mixes.values() if plum in m["ids"] for e in m["diary"]] == [[plum]]
    hose, bowl = (next(p for p in store.care if p["id"] == i) for i in ("hose", "bowl"))
    assert hose["on"] is False and len(store.care) == (6 if version >= (1, 35) else 5)
    if version >= (1, 35):
        assert (bowl["on"], bowl["sessions"], bowl["counts"], len(bowl["log"])) == (True, 3, "head:vortex", 1)
        assert (store.care[-1]["name"], store.care[-1]["days"]) == ("Mouthpiece", 14)
    assert store.tips == ({"device": "xkah_pro", "offset": -5} if version >= (1, 34) else {"device": "", "offset": 0})
    if version >= (1, 33):
        (item,) = store.menu["items"]
        assert (store.menu["title"], store.menu["card"], item["name"]) == ("Tonight", True, "Fresh one")
    else:
        assert store.menu["items"] == []
    if version >= (1, 32):
        waits, gone = store.ready[:2]
        assert (waits["content"]["key"], waits["content"]["grams"], waits["last"]) == (KEY, 18, None)
        assert gone["content"] is None and gone["last"]["how"] == "smoked"
        (later,) = store.mixes[f"{SECOND}|{THIRD}"]["diary"]
        assert later["ts"] == gone["last"]["entry"] and later["later"] and not later["box"]
        assert (entry["stars"], entry["taste"], entry["later"]) == (4, {"mint": "much"}, False)
    else:
        assert store.ready == []
    if version >= (1, 31):
        packs = [(p["tobacco"], p["grams"], p["size"], p["place"], p["price"]) for p in store.own_stock["packs"]]
        assert packs == [
            (SECOND, 138, 200, "Keller", 19.9),
            (SECOND, 125, 200, "Keller", 19.9),
            (SECOND, 25, 200, "Tasche", 19.9),
        ]
        assert [(e["how"], e["note"], e["parts"][0]["delta"]) for e in store.own_stock["log"]] == [
            ("taken", "Mix: Abend", -12)
        ]
        assert [p["price"] for p in store.own_stock["prices"]] == [19.9]
    else:
        assert store.own_stock == {"packs": [], "log": [], "prices": []}
    if version >= (1, 13):
        assert store.opinions == {FIRST: {"taste": 4, "tolerate": 2, "heat": "much", "note": "Abends"}}
        assert [(b["ids"], b["pair"]) for b in store.blocked] == [
            ([FIRST, SECOND, THIRD], False),
            ([FIRST, THIRD], True),
        ]


@pytest.mark.parametrize("file", FILES, ids=lambda f: f.stem)
async def test_the_file_of_an_older_version_is_read(hass, hass_storage, file: Path) -> None:
    data = json.loads(file.read_text("utf-8"))
    hass_storage[DOMAIN] = {"version": 1, "minor_version": 1, "key": DOMAIN, "data": data}
    store = HookahStore(hass)
    await store.async_load(hass)
    _check(store, _version(file))
    # written and read again nothing changes any more
    first = json.loads(json.dumps(store.user_data()))
    before = HookahStore.clean_user_data(data)
    before["bag"] = before["bag"] or {"bowls": {}, "bowl_g": None}
    before["codes"] = before["codes"] or {}
    before["timer"] = before["timer"] or HookahStore._clean_timer(None)
    before["opinions"], before["blocked"] = before["opinions"] or {}, before["blocked"] or []
    before["habits"] = before["habits"] or HookahStore._clean_habits(None)
    before["boxes"] = before["boxes"] or []
    before["ready"] = before["ready"] or []
    assert [w["item"] for w in store.wished] == [i["id"] for i in store.menu["items"]]  # not in a backup
    before["menu"] = before["menu"] or HookahStore._clean_menu(None)
    before["care"] = before["care"] or HookahStore._clean_care(None)
    before["limit"] = before["limit"] or {"sessions": None, "until": ""}
    before["collections"], before["bin"] = before["collections"] or [], before["bin"] or {}
    before["tuning"] = before["tuning"] or {}
    before["supplies"] = before["supplies"] or HookahStore._clean_supplies(None)
    before["own_stock"] = before["own_stock"] or HookahStore._clean_own_stock(None)
    before["larder_names"] = before["larder_names"] or {}
    assert json.loads(json.dumps(HookahStore.clean_user_data(first))) == before
    # the same data from a backup
    other = HookahStore(hass)
    other.restore(backup.read({"format": backup.FORMAT, "version": 1, "data": data}))
    assert other.ai_entity == ""  # a backup never switches the AI on
    other.set_ai(store.ai_entity)
    _check(other, _version(file))


def test_there_is_a_sample_of_every_kind_of_data() -> None:
    """New parts of the saved data need a new sample."""
    newest = json.loads(FILES[-1].read_text("utf-8"))
    missing = set(HookahStore.clean_user_data({})) - set(newest) - set(newest["settings"])
    assert not missing, f"add a sample with {missing}, see scripts/storage_sample.py"


async def test_the_travel_bag_is_in_the_backup(hass) -> None:
    """It comes back with its mixes; a backup from before 1.4.3 has none and leaves the present one."""
    store = HookahStore(hass)
    store.save_mix([FIRST, SECOND])
    store.save_mix([SECOND, THIRD])
    store.set_bag({KEY: 2, f"{SECOND}|{THIRD}": 1}, 15)
    file = json.loads(json.dumps(backup.export(store, "1.4.3")))
    assert backup.preview(store, file)["file"]["bag"] == 3
    empty = HookahStore(hass)
    empty.restore(backup.read(file))
    assert empty.bag == {"bowls": {KEY: 2, f"{SECOND}|{THIRD}": 1}, "bowl_g": 15.0}
    # an old file with only one of the two mixes
    del file["data"]["bag"]
    file["data"]["mixes"] = [m for m in file["data"]["mixes"] if m["ids"] == [FIRST, SECOND]]
    assert backup.preview(store, file)["file"]["bag"] is None
    store.restore(backup.read(file))
    assert store.bag == {"bowls": {KEY: 2}, "bowl_g": 15.0}
