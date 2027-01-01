"""Block B11: unwanted flavours, guests, variations of a mix, card for dashboards (made-up data)."""

from __future__ import annotations

import json
import re

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    Tobacco,
    allowed,
    clean_wishes,
    like_boosts,
    matches,
    substitutes,
    suggest,
)
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .helpers import FRONTEND, panel_source
from .test_block12 import node, take
from .test_ha import call, ready  # noqa: F401


def tob(name: str, *notes: str) -> Tobacco:
    return Tobacco(id=name.lower(), brand="", name=name, notes=notes, base="virginia")


# ---- engine ----
def test_wishes_are_cleaned() -> None:
    assert clean_wishes(["Minze", "mint", "fam:citrus", "fam:nonsense", "nonsense", 3]) == ("mint", "fam:citrus")
    assert clean_wishes("mint") == () and clean_wishes(None) == ()


def test_what_a_wish_means() -> None:
    mix = tob("A", "double_apple", "peppermint", "lemon")
    assert matches(mix, ["apple"]) == ("double_apple",)
    assert matches(mix, ["mint"]) == ("peppermint",)
    assert matches(mix, ["fam:citrus", "fam:fresh_cool"]) == ("peppermint", "lemon")
    assert matches(tob("B", "grapefruit"), ["grape"]) == ()  # another fruit
    assert [t.name for t in allowed([mix, tob("C"), tob("D", "mango")], ["mint"])] == ["C", "D"]


def test_likes_are_a_nudge() -> None:
    mango, lemon = tob("Mango", "mango"), tob("Lemon", "lemon")
    boost = like_boosts([mango, lemon], [("mango",), ("mango", "fam:berry")])
    assert boost["mango"] > 2 and "lemon" not in boost
    start, a, b = tob("Peach", "peach"), tob("Aa", "mango"), tob("Bb", "mango")
    first = suggest([start], [a, b], bonus={"bb": 0.8})
    assert [s.tobacco.id for s in first] == ["bb", "aa"] and first[0].score == first[1].score
    assert [s.tobacco.id for s in substitutes(tob("M", "mango"), [start], [a, b], bonus={"bb": 0.8})] == ["bb", "aa"]


# ---- in Home Assistant ----
@pytest.fixture
async def client(hass, ready, hass_ws_client):  # noqa: F811
    """A shelf with four own tobaccos."""
    ws = await hass_ws_client(hass)
    for name, notes in {"Mango": ["mango"], "Minze": ["mint"], "Zitrone": ["lemon"], "Pfirsich": ["peach"]}.items():
        assert (await call(ws, "save", brand="Nordlicht", name=name, notes=notes))["success"]
    return ws


M, MI, Z, P = (f"nordlicht-{n}" for n in ("mango", "minze", "zitrone", "pfirsich"))


async def test_leaving_out_works_everywhere(hass, client) -> None:
    for wish in (["mint"], ["fam:fresh_cool"]):
        for _ in range(8):
            made = (await call(client, "mix_and_match", size=4, without=wish))["result"]["mix"]
            assert made and MI not in made["ids"]
        out = (await call(client, "suggest", selected=[M], without=wish))["result"]
        assert MI not in [s["id"] for s in out["suggestions"]] and out["suggestions"]
    assert MI in [s["id"] for s in (await call(client, "suggest", selected=[M]))["result"]["suggestions"]]
    # what I choose myself stays
    assert MI in (await call(client, "mix_and_match", start=MI, without=["mint"]))["result"]["mix"]["ids"]
    subs = (await call(client, "substitutes", ids=[M, P], missing=P, without=["fam:citrus", "mint"]))["result"]
    assert not {Z, MI} & {s["id"] for s in subs["substitutes"]}


async def test_standing_exclusion(hass, client) -> None:
    assert (await call(client, "set_avoid", avoid=["Minze", "x"]))["result"] == {"avoid": ["mint"]}
    assert (await call(client, "state"))["result"]["avoid"] == ["mint"]
    for _ in range(8):
        assert MI not in (await call(client, "mix_and_match", size=4))["result"]["mix"]["ids"]
    await hass.async_block_till_done()
    day = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("mix_of_the_day"))
    assert day.attributes["tobaccos"] and MI not in [t["id"] for t in day.attributes["tobaccos"]]
    assert day.attributes["tobaccos"][0]["notes"]


async def test_mix_of_the_day_changes_when_it_becomes_unwanted(hass, client) -> None:
    store = hass.data[DOMAIN]
    store.set_daily({"date": "2026-01-01", "ids": [M, MI], "shares": [50, 50], "score": 9})
    from custom_components.hookah_mixer.mixing import mix_of_the_day

    assert mix_of_the_day(store, "2026-01-01")["ids"] == [M, MI]
    store.set_avoid(["mint"])
    assert MI not in mix_of_the_day(store, "2026-01-01")["ids"]


async def test_action_without(hass, client) -> None:
    async def act(**data):
        return await hass.services.async_call(DOMAIN, "generate_mix", data, blocking=True, return_response=True)

    for _ in range(6):
        assert MI not in [t["id"] for t in (await act(size=4, without=["Minze"]))["mix"]["tobaccos"]]
    with pytest.raises(ServiceValidationError):
        await act(without=["Quatsch"])


async def test_guests(hass, client) -> None:
    saved = await call(client, "guest_save", name=" Anna ", likes=["mango", "mint"], dislikes=["mint"])
    anna = saved["result"]["guest"]
    assert anna["name"] == "Anna" and anna["likes"] == ["mango"] and anna["dislikes"] == ["mint"]
    assert not (await call(client, "guest_save", name="anna"))["success"]  # twice
    assert not (await call(client, "guest_save", name="  "))["success"]
    for _ in range(8):
        assert MI not in (await call(client, "mix_and_match", size=4, guests=[anna["id"]]))["result"]["mix"]["ids"]
    order = [
        s["id"]
        for s in (await call(client, "suggest", selected=[P], guests=[anna["id"], "gone"]))["result"]["suggestions"]
    ]
    assert order[0] == M and MI not in order
    # in the backup, but in nothing that is passed on
    backup = (await call(client, "backup_export"))["result"]["backup"]
    assert backup["data"]["guests"] == [anna]
    assert (await call(client, "backup_preview", backup=backup))["result"]["file"]["guests"] == 1
    for command, data in {
        "tobaccos_export": {},
        "shelf_export": {},
        "mix_share": {"ids": [M, P], "shares": [50, 50], "name": "x"},
    }.items():
        assert "Anna" not in json.dumps((await call(client, command, **data))["result"])
    changed = await call(client, "guest_save", guest_id=anna["id"], name="Anna", likes=[], dislikes=[])
    assert changed["result"]["guest"]["dislikes"] == []
    assert (await call(client, "guest_delete", guest_id=anna["id"]))["success"]
    assert not (await call(client, "guest_delete", guest_id=anna["id"]))["success"]
    await call(client, "backup_restore", backup=backup, confirm=True)
    assert (await call(client, "state"))["result"]["guests"] == [anna]


async def mixes(client) -> dict[str, dict]:
    return {m["key"]: m for m in (await call(client, "state"))["result"]["mixes"]}


async def test_variation_with_other_shares(hass, client) -> None:
    first = (await call(client, "mix_save", ids=[M, P], shares=[60, 40], total_g=20, rating=3, name="Abend"))["result"][
        "mix"
    ]
    key = first["key"]
    same = await call(client, "mix_variant", of=key, ids=[P, M], shares=[40, 60])
    assert not same["success"]  # nothing changed
    second = (await call(client, "mix_variant", of=key, ids=[M, P], shares=[50, 50], name="Abend 2"))["result"]["mix"]
    assert second["key"] == f"{key}#1" and second["of"] == key and second["total_g"] == 20 and second["rating"] == 0
    # both live on their own
    await call(client, "mix_save", ids=[M, P], key=second["key"], rating=5, shares=[45, 55])
    await call(client, "diary_add", key=second["key"], result="rund")
    now = await mixes(client)
    assert (now[key]["rating"], now[key]["shares"]) == (3, [60, 40])
    assert (now[second["key"]]["rating"], now[second["key"]]["shares"]) == (5, [45, 55])
    assert not now[key]["diary"] and now[second["key"]]["diary"]
    # a variation of the variation belongs to the original
    third = (await call(client, "mix_variant", of=second["key"], ids=[M, Z], shares=[50, 50]))["result"]["mix"]
    assert third["of"] == key and "#" not in third["key"]
    # it survives a backup, and the next one takes over when the original goes
    backup = (await call(client, "backup_export"))["result"]["backup"]
    await call(client, "backup_restore", backup=backup, confirm=True)
    assert await mixes(client) == now | {third["key"]: {**third, "nr": 2}}
    await call(client, "mix_delete", key=key)
    left = await mixes(client)
    assert left[second["key"]]["of"] == "" and left[third["key"]]["of"] == second["key"]
    assert not (await call(client, "mix_variant", of="nonsense", ids=[M, P], shares=[1, 99]))["success"]


async def test_variation_from_an_odd_backup(hass, client) -> None:
    store = hass.data[DOMAIN]
    raw = [
        {"ids": [M, P], "saved": True, "of": "gone", "variant": "x"},
        {"ids": [M, Z], "saved": True, "of": f"{M}|{Z}"},
        {"ids": [P, Z], "saved": True, "of": f"{M}|{P}", "variant": 99},
    ]
    clean = store.clean_user_data({"mixes": raw})["mixes"]
    assert [(m["variant"], m["of"]) for m in clean] == [(0, ""), (0, ""), (0, f"{M}|{P}")]


# ---- card ----
async def _version(hass) -> str:
    from homeassistant.loader import async_get_integration

    return f"/{(await async_get_integration(hass, DOMAIN)).version}/"


async def test_every_file_of_the_page_has_the_version_in_its_address(hass, ready, hass_client_no_auth) -> None:  # noqa: F811
    """A browser that knows the files of the last version must never mix them with new ones."""
    client = await hass_client_no_auth()
    config = hass.data["frontend_panels"]["hookah-mixer"].config
    module, base = config["_panel_custom"]["module_url"], config["static_url"]
    assert module.startswith(f"{base}/") and f"{base}/".endswith(await _version(hass))
    files = ["hookah-mixer-panel.js", *(f"panel/{f.name}" for f in (FRONTEND / "panel").iterdir()), "qr/jsQR.js"]
    for name in files:
        answer = await client.get(f"{base}/{name}")
        assert answer.status == 200 and "javascript" in answer.headers["Content-Type"], name
    assert (await client.get("/hookah_mixer_static/mixmaker-card.js")).status == 200  # noted by hand somewhere
    # every import is relative, so the version of the first file counts for all
    source = panel_source()
    assert set(re.findall(r'from "([^"]+)"', source)) <= {f"./{f}" for f in files} | {f"./{f[6:]}" for f in files}


async def test_card_is_loaded_with_the_integration(hass, ready) -> None:  # noqa: F811
    urls = {u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if "mixmaker-card.js" in u}
    assert len(urls) == 1 and await _version(hass) in next(iter(urls))
    names = {e.translation_key for e in er.async_get(hass).entities.values() if e.platform == DOMAIN}
    source = (FRONTEND / "mixmaker-card.js").read_text(encoding="utf-8")
    assert {"mix_of_the_day", "last_mix"} <= names and all(n in source for n in ("mix_of_the_day", "last_mix"))
    assert "innerHTML" not in source and not re.findall(r"https?://(?!github\.com/yan14|www\.w3\.org)", source)
    assert await hass.config_entries.async_unload(ready.entry_id)
    assert not {u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if "mixmaker-card.js" in u}


def test_card_has_the_colours_of_the_page() -> None:
    from custom_components.hookah_mixer.engine.taxonomy import NOTES, family_of

    page = take("FAMILY_COLOR, NOTE_COLOR", "drawing")
    family, note = node(page + "console.log(JSON.stringify([FAMILY_COLOR, NOTE_COLOR]));")
    source = (FRONTEND / "mixmaker-card.js").read_text(encoding="utf-8")
    part = source[source.index("const COLORS") : source.index("const PANEL")]
    got, cooling = node(part + "console.log(JSON.stringify([COLOR_OF, COOLING]));")
    assert got == {n: note.get(n) or family[family_of(n)] for n in NOTES}
    assert cooling == [n for n in NOTES if family_of(n) == "fresh_cool"]
