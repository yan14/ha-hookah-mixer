"""Block B7: flavour notes, own templates, what to buy, backup and restore."""

from __future__ import annotations

import json
import random

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    TEMPLATES,
    Tobacco,
    family_of,
    label_of,
    missing_in_mixes,
    mix_from_template,
    most_useful,
    normalize_note,
    notes_from_name,
    pair_score,
    parse_template,
    plan_import,
    template_from_mix,
    template_json,
)
from custom_components.hookah_mixer.engine.taxonomy import ALIASES, NOTES
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from .helpers import BY_ID, STOCK
from .test_api import call

SLOTS = [
    {"role": "base", "families": ["tropical", "stone_fruit"], "optional": False},
    {"role": "partner", "families": ["citrus"], "optional": False},
    {"role": "fresh", "families": [], "optional": True},
]


@pytest.fixture
async def ready(hass: HomeAssistant, hass_admin_user):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


# ---- flavour notes ----
@pytest.mark.parametrize(
    ("text", "note"),
    [
        ("Exotische Früchte", "fruit_mix"),
        ("Fruchtmix", "fruit_mix"),
        ("Stachelbeere", "gooseberry"),
        ("Feige", "fig"),
        ("Matcha", "green_tea"),
        ("Hibiskus", "hibiscus"),
        ("Kräuter", "herbs"),
        ("Lakritz", "liquorice"),
        ("Vanilleeis", "ice_cream"),
        ("Eis", "ice"),
    ],
)
def test_german_words_become_notes(text: str, note: str) -> None:
    assert normalize_note(text) == note


def test_every_alias_leads_to_a_note_and_new_notes_have_german_names() -> None:
    assert not [a for a, note in ALIASES.items() if note not in NOTES]
    assert label_of("gooseberry", "de") == "Stachelbeere"
    assert family_of("yuzu") == "citrus"


def test_new_words_do_not_break_longer_names() -> None:
    assert "coconut" in notes_from_name("Coconut Dream") and "nut" not in notes_from_name("Coconut Dream")
    assert "nut" not in notes_from_name("Nutella")


def test_import_knows_the_new_words() -> None:
    plan = plan_import([{"brand": "Test", "name": "One", "aromas": ["Yuzu", "Jackfrucht", "Gibtsnicht"]}], {})
    assert plan[0]["notes"] == ["yuzu", "jackfruit"] and plan[0]["unknown"] == ["Gibtsnicht"]


# ---- own templates: engine ----
def test_own_template_is_checked() -> None:
    good = parse_template("own-1", "tart", SLOTS)
    assert good is not None and template_json(good)["slots"][2]["families"] == ["fresh_cool"]
    base, partner, fresh = SLOTS
    assert parse_template("own-1", "loud", SLOTS) is None
    assert parse_template("own-1", "tart", [base]) is None
    assert parse_template("own-1", "tart", [partner, base]) is None  # the base comes first
    assert parse_template("own-1", "tart", [base, {**partner, "families": ["nope"]}]) is None
    assert parse_template("own-1", "tart", [base, partner, fresh, fresh]) is None  # one cooling finish is enough
    assert parse_template("own-1", "tart", [base, "partner"]) is None


def test_own_template_fills_from_the_shelf_and_joins_auto() -> None:
    own = parse_template("own-1", "tart", SLOTS)
    made = mix_from_template("own-1", STOCK, rng=random.Random(1), own=[own])
    assert made is not None and made[0] == "own-1"
    assert made[1].tobaccos[0].families & {"tropical", "stone_fruit"}
    used = {mix_from_template("auto", STOCK, rng=random.Random(i), own=[own])[0] for i in range(60)}
    assert "own-1" in used and used - {"own-1"}


def test_template_from_a_mix_can_be_used_again() -> None:
    draft = template_from_mix([BY_ID["t03"], BY_ID["t04"], BY_ID["t02"]])
    assert [s["role"] for s in draft["slots"]] == ["base", "partner", "fresh"]
    assert parse_template("own-1", draft["direction"], draft["slots"]) is not None
    assert template_from_mix([BY_ID["t03"], Tobacco("x", "?", "Test")]) is None
    assert template_from_mix([BY_ID["t02"], BY_ID["t12"]]) is None  # only cooling


# ---- what to buy: engine ----
def _with_stock(ids: set[str]) -> dict[str, Tobacco]:
    return {t.id: Tobacco(t.id, t.name, t.brand, notes=t.notes, stock_g=None if t.id in ids else 0) for t in STOCK}


def test_missing_in_mixes_wants_exactly_one_missing_and_a_good_mix() -> None:
    items = _with_stock({"t01", "t02", "t03"})
    mixes = [
        {"ids": ["t01", "t04"], "rating": 5, "favorite": False},
        {"ids": ["t02", "t03", "t04"], "rating": 0, "favorite": True},
        {"ids": ["t01", "t05"], "rating": 4, "favorite": False},
        {"ids": ["t01", "t06"], "rating": 3, "favorite": False},  # not good enough
        {"ids": ["t07", "t08"], "rating": 5, "favorite": False},  # two are missing
        {"ids": ["t01", "gone"], "rating": 5, "favorite": False},  # no longer known
        {"ids": ["t01", "t02"], "rating": 5, "favorite": False},  # all there
    ]
    found = missing_in_mixes(mixes, items)
    assert [(i, len(m)) for i, m in found] == [("t04", 2), ("t05", 1)]


def test_most_useful_is_new_and_goes_with_many() -> None:
    items = _with_stock({"t01", "t03", "t07", "t10", "t16"})  # fruit only
    shelf = [t for t in items.values() if t.available]
    twin = Tobacco("twin", "Grape Again", "Zulu", notes=("grape",), stock_g=0)
    found = most_useful(shelf, [*(t for t in items.values() if not t.available), twin])
    assert found and "twin" not in {u.tobacco.id for u in found}
    for useful in found:
        assert not useful.tobacco.available
        assert all(pair_score(useful.tobacco, items[i]).score >= 8 for i in useful.partners)
        assert useful.partners
    assert [u.value for u in found] == sorted((u.value for u in found), reverse=True)
    assert most_useful(shelf[:2], [twin]) == []


def test_a_cooling_finish_does_not_make_a_tobacco_useful() -> None:
    shelf = [Tobacco(f"s{i}", n, "Test", notes=(n,)) for i, n in enumerate(("coffee", "chocolate", "caramel"))]
    icy = Tobacco("icy", "Icy Melon", "Test", notes=("melon", "ice"), stock_g=0)
    plain = Tobacco("plain", "Vanilla", "Test", notes=("vanilla",), stock_g=0)
    found = [u.tobacco.id for u in most_useful(shelf, [icy, plain])]
    assert found == ["plain"]


# ---- dashboard commands ----
async def test_templates_can_be_saved_used_and_deleted(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    saved = (await call(client, "template_save", name=" My  Tart ", direction="tart", slots=SLOTS))["result"]
    tid = saved["template"]["id"]
    assert tid.startswith("own-") and saved["template"]["name"] == "My Tart"
    assert len(saved["templates"]) == len(TEMPLATES) + 1 and saved["templates"][-1]["own"]
    assert not (await call(client, "template_save", name="my tart", direction="tart", slots=SLOTS))["success"]
    assert not (await call(client, "template_save", name="Bad", direction="tart", slots=[SLOTS[1], SLOTS[0]]))[
        "success"
    ]
    assert not (await call(client, "template_save", template_id="sour", name="X", direction="tart", slots=SLOTS))[
        "success"
    ]
    changed = await call(client, "template_save", template_id=tid, name="My Rich", direction="rich", slots=SLOTS[:2])
    assert changed["result"]["template"]["direction"] == "rich"

    state = (await call(client, "state"))["result"]
    await call(client, "set_owned", ids=[t["id"] for t in state["tobaccos"]], owned=True)
    made = (await call(client, "mix_and_match", template=tid))["result"]
    assert made["template"] == tid and len(made["mix"]["ids"]) == 2
    draft = (await call(client, "template_draft", ids=made["mix"]["ids"]))["result"]["draft"]
    assert draft["slots"][0]["role"] == "base"

    result = await hass.services.async_call(
        DOMAIN, "generate_mix", {"template": "my rich"}, blocking=True, return_response=True
    )
    assert result["mix"]["template"] == "My Rich"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "generate_mix", {"template": "nope"}, blocking=True, return_response=True
        )

    assert (await call(client, "template_delete", template_id=tid))["success"]
    assert not (await call(client, "template_delete", template_id="sour"))["success"]
    assert not (await call(client, "mix_and_match", template=tid))["success"]


async def test_shopping_command(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    fruit = [t["id"] for t in state["tobaccos"] if t["notes"]][:6]
    await call(client, "set_owned", ids=fruit[:5], owned=True)
    await call(client, "mix_save", ids=[fruit[0], fruit[5]], rating=5, name="Lost")
    result = (await call(client, "shopping"))["result"]
    assert result["shelf"] == 5
    assert result["missing"][0]["id"] == fruit[5] and result["missing"][0]["mixes"][0]["name"] == "Lost"
    assert result["useful"] and not {u["id"] for u in result["useful"]} & set(fruit[:5])


async def _fill(client) -> dict:
    state = (await call(client, "state"))["result"]
    ids = [t["id"] for t in state["tobaccos"]][:4]
    await call(client, "set_owned", ids=ids, owned=True)
    assert (await call(client, "save", brand="Own", name="Fig Test", notes=["fig"], base="dark"))["success"]
    assert (await call(client, "save", tobacco_id=ids[3], brand="x", name="y", notes=["yuzu"], base=""))["success"]
    await call(client, "mix_save", ids=ids[:2], rating=4, name="Keep", shares=[60, 40], total_g=20)
    await call(client, "head_save", name="Phunnel", grams=15, default=True)
    await call(client, "template_save", name="Mine", direction="tart", slots=SLOTS)
    return (await call(client, "backup_export"))["result"]["backup"]


async def test_backup_round_trip(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    saved = json.loads(json.dumps(await _fill(client)))
    assert saved["format"] == "mixmaker-backup" and saved["app_version"]
    mix = saved["data"]["mixes"][0]
    assert all(saved["data"][k] for k in ("owned", "custom", "overrides", "heads", "templates", "events"))

    # lose and change things
    await call(client, "mix_delete", key="|".join(sorted(mix["ids"])))
    await call(client, "set_owned", ids=saved["data"]["owned"], owned=False)
    preview = (await call(client, "backup_preview", backup=saved))["result"]
    assert preview["file"]["mixes"] == 1 and preview["now"]["mixes"] == 0
    assert preview["file"]["shelf"] == len(saved["data"]["owned"]) and preview["now"]["shelf"] == 0
    assert (await call(client, "backup_export"))["result"]["backup"]["data"]["mixes"] == []  # only looked at

    assert not (await call(client, "backup_restore", backup=saved))["success"]  # not without the confirmation
    assert not (await call(client, "backup_restore", backup=saved, confirm=False))["success"]
    assert (await call(client, "backup_restore", backup=saved, confirm=True))["success"]
    again = (await call(client, "backup_export"))["result"]["backup"]
    assert again["data"] == saved["data"]


async def test_backup_survives_the_storage(hass, hass_ws_client, ready, hass_storage) -> None:
    client = await hass_ws_client(hass)
    saved = await _fill(client)
    store = hass.data[DOMAIN]
    hass_storage["hookah_mixer"] = {"version": 1, "key": "hookah_mixer", "data": json.loads(json.dumps(saved["data"]))}
    fresh = type(store)(hass)
    await fresh.async_load(hass)
    assert fresh.user_data() == saved["data"]


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"format": "other", "version": 1, "data": {}},
        {"format": "mixmaker-backup", "version": 2, "data": {}},
        {"format": "mixmaker-backup", "version": True, "data": {}},
        {"format": "mixmaker-backup", "version": 1, "data": []},
    ],
)
async def test_foreign_files_change_nothing(hass, hass_ws_client, ready, bad) -> None:
    client = await hass_ws_client(hass)
    before = await _fill(client)
    assert not (await call(client, "backup_preview", backup=bad))["success"]
    assert not (await call(client, "backup_restore", backup=bad, confirm=True))["success"]
    assert (await call(client, "backup_export"))["result"]["backup"]["data"] == before["data"]


async def test_damaged_parts_are_dropped(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    data = {
        "owned": "all",
        "custom": {"a": {"name": ""}, "b": {"name": "Ok", "notes": "fig", "base": 5}, "c": 1},
        "overrides": {"x": [], "y": {"notes": ["fig", "nope"]}},
        "mixes": [
            {"ids": ["a"]},
            {"ids": ["b", "y"], "rating": "five", "favorite": True, "shares": ["x", 1], "total_g": "9", "count": None},
        ],
        "heads": [{"name": "x"}],
        "templates": [{"id": "sour", "name": "Fake"}, {"id": "own-1", "name": "No slots"}],
        "events": {},
        "extras": [],
        "eans": [],
        "settings": {"areas": 3, "low_g": "a lot"},
    }
    backup = {"format": "mixmaker-backup", "version": 1, "data": data}
    assert (await call(client, "backup_restore", backup=backup, confirm=True))["success"]
    kept = (await call(client, "backup_export"))["result"]["backup"]["data"]
    assert list(kept["custom"]) == ["b"] and kept["custom"]["b"]["notes"] == []
    assert kept["overrides"] == {"y": {"notes": ["fig"]}}
    assert len(kept["mixes"]) == 1 and kept["mixes"][0]["shares"] is None and kept["mixes"][0]["rating"] == 0
    assert not kept["templates"] and not kept["heads"] and kept["settings"]["low_g"] == 20
    assert (await call(client, "state"))["success"]
