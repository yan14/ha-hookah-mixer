"""WebSocket commands, with the real dataset and a temporary storage."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hookah_mixer.const import DOMAIN
from homeassistant.core import HomeAssistant


@pytest.fixture
async def ready(hass: HomeAssistant, hass_admin_user):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def call(client, type_, **kwargs):
    await client.send_json_auto_id({"type": f"{DOMAIN}/{type_}", **kwargs})
    return await client.receive_json()


async def test_state_and_shelf(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert len(state["tobaccos"]) >= 20
    assert not any(t["owned"] for t in state["tobaccos"])
    assert any(n["key"] == "violet" and n["de"] == "Veilchen" for n in state["notes"])

    ids = [t["id"] for t in state["tobaccos"]]
    assert (await call(client, "set_owned", ids=ids, owned=True))["success"]
    state = (await call(client, "state"))["result"]
    assert all(t["owned"] for t in state["tobaccos"])


async def test_suggest_mix_and_grams(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    ids = [t["id"] for t in state["tobaccos"]]
    await call(client, "set_owned", ids=ids, owned=True)

    grape = "nameless-black-nana"
    result = (await call(client, "suggest", selected=[grape]))["result"]
    assert result["suggestions"] and result["mix"] is None
    assert grape not in [s["id"] for s in result["suggestions"]]

    second = result["suggestions"][0]["id"]
    result = (await call(client, "suggest", selected=[grape, second]))["result"]
    assert result["mix"]["score"] > 0 and len(result["mix"]["pairs"]) == 1
    assert result["mix"]["roles"] == ["base", "partner"]

    match = (await call(client, "mix_and_match", start=grape, size=3))["result"]["mix"]
    assert match["ids"][0] == grape and 2 <= len(match["ids"]) <= 3

    grams = (await call(client, "grams", ids=match["ids"], total_g=20))["result"]["grams"]
    assert round(sum(grams), 1) == 20.0
    assert all(round(g, 1) == g for g in grams)


async def test_unknown_ids_are_rejected(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    reply = await call(client, "suggest", selected=["does-not-exist"])
    assert reply["success"] is False
    reply = await call(client, "grams", ids=["a", "b"], total_g=20)
    assert reply["success"] is False


async def test_custom_tobacco_and_override(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    reply = await call(
        client, "save", brand="Test", name="Mango Mint", notes=["Mango", "minze", "nonsense"], base="virginia"
    )
    new_id = reply["result"]["id"]
    state = (await call(client, "state"))["result"]
    mine = next(t for t in state["tobaccos"] if t["id"] == new_id)
    assert mine["notes"] == ["mango", "mint"] and mine["custom"] and mine["owned"]

    await call(client, "save", tobacco_id="aino-smash", brand="Aino", name="Smash", notes=["peach"], base="dark")
    state = (await call(client, "state"))["result"]
    smash = next(t for t in state["tobaccos"] if t["id"] == "aino-smash")
    assert smash["notes"] == ["peach"] and smash["base"] == "dark"

    assert (await call(client, "delete", tobacco_id="aino-smash"))["success"]
    assert (await call(client, "delete", tobacco_id=new_id))["success"]
    assert (await call(client, "delete", tobacco_id=new_id))["success"] is False
    state = (await call(client, "state"))["result"]
    smash = next(t for t in state["tobaccos"] if t["id"] == "aino-smash")
    assert smash["notes"] == ["peach", "blueberry"]


async def test_non_admin_is_refused(hass, hass_ws_client, hass_read_only_access_token, ready) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    reply = await call(client, "state")
    assert reply["success"] is False


async def test_import_preview_and_apply(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    items = [
        {"brand": "Nameless", "name": "Black Nana", "aromas": ["Minze", "Traube"], "base": "virginia"},
        {"brand": "Zeta", "name": "Cloud", "aromas": ["Traube", "Quatschwort"], "base": "dark"},
        {"brand": "Zeta", "name": "Storm", "aromas": ["Pfirsich"], "base": ""},
    ]
    preview = (await call(client, "import_preview", items=items))["result"]
    assert preview["counts"]["new"] == 2
    by_key = {p["key"]: p for p in preview["items"]}
    assert by_key["zeta-cloud"]["unknown"] == ["Quatschwort"]

    # a preview changes nothing
    state = (await call(client, "state"))["result"]
    assert not any(t["id"].startswith("zeta-") for t in state["tobaccos"])

    chosen = [{"brand": "Zeta", "name": "Cloud", "notes": by_key["zeta-cloud"]["notes"], "base": "dark"}]
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 1, "updated": 0, "stocked": 0}
    state = (await call(client, "state"))["result"]
    cloud = next(t for t in state["tobaccos"] if t["id"] == "zeta-cloud")
    assert cloud["custom"] and not cloud["owned"] and cloud["notes"] == ["grape"] and cloud["base"] == "dark"
    assert not any(t["id"] == "zeta-storm" for t in state["tobaccos"])

    # second preview: Cloud is now the same, Storm still new
    again = (await call(client, "import_preview", items=items))["result"]["counts"]
    assert again["new"] == 1 and again["same"] >= 1


async def test_import_updates_dataset_tobacco(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    chosen = [{"brand": "Nameless", "name": "Black Nana", "notes": ["mint", "grape", "honey"], "base": "dark"}]
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 0, "updated": 1, "stocked": 0}
    state = (await call(client, "state"))["result"]
    nana = next(t for t in state["tobaccos"] if t["id"] == "nameless-black-nana")
    assert set(nana["notes"]) == {"mint", "grape", "honey"} and nana["base"] == "dark"


async def test_import_matches_renamed_brand_and_keeps_id(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    chosen = [{"brand": "Kismet Noir", "name": "Black Violett", "notes": ["rose"], "base": ""}]
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 0, "updated": 1, "stocked": 0}
    state = (await call(client, "state"))["result"]
    violet = next(t for t in state["tobaccos"] if t["id"] == "kismet-black-violet")
    assert set(violet["notes"]) == {"rose"} and violet["base"] == "honey"
    assert not any(t["id"] == "kismet-noir-black-violett" for t in state["tobaccos"])


def _mock_larder(hass: HomeAssistant, products: list | None = None, fail: bool = False) -> list:
    """Register a fake ``larder.get_stock``; returns the list of calls."""
    from homeassistant.core import ServiceCall, SupportsResponse
    from homeassistant.exceptions import HomeAssistantError

    calls: list = []

    async def handler(call: ServiceCall):
        calls.append(call.data)
        if fail:
            raise HomeAssistantError("boom")
        return {"count": len(products or []), "products": products or []}

    hass.services.async_register("larder", "get_stock", handler, supports_response=SupportsResponse.ONLY)
    return calls


def _line(brand, product, **areas):
    return {
        "brand": brand,
        "product": product,
        "areas": [{"area_id": key, "name": key.title(), "packs": 1, "grams": grams} for key, grams in areas.items()],
    }


async def test_larder_missing_falls_back_to_own_shelf(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["larder"]["status"] == "missing" and not any(t["owned"] for t in state["tobaccos"])
    ids = [t["id"] for t in state["tobaccos"]][:2]
    await call(client, "set_owned", ids=ids, owned=True)
    state = (await call(client, "state"))["result"]
    assert sorted(t["id"] for t in state["tobaccos"] if t["owned"]) == sorted(ids)


async def test_larder_failing_service_falls_back(hass, hass_ws_client, ready) -> None:
    _mock_larder(hass, fail=True)
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["larder"]["status"] == "unavailable"


async def test_shelf_comes_from_larder_with_areas(hass, hass_ws_client, ready) -> None:
    _mock_larder(
        hass,
        [
            _line("Nameless", "Black Nana", cellar=200.0, trip=20.0),
            _line("Aino", "Smash", cellar=50.0),
            _line("Zeta", "Mystery Mix", trip=25.0),
        ],
    )
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert state["larder"]["status"] == "ok"
    assert [a["area_id"] for a in state["larder"]["areas"]] == ["cellar", "trip"]
    assert {i for i, t in by_id.items() if t["owned"]} == {"nameless-black-nana", "aino-smash", "zeta-mystery-mix"}
    assert by_id["nameless-black-nana"]["stock_g"] == 220.0
    mystery = by_id["zeta-mystery-mix"]
    assert mystery["from_larder"] and mystery["notes"] == [] and state["larder"]["new"] == 1

    # only the holiday area: Smash is gone, Black Nana has 20 g
    assert (await call(client, "set_source", areas=["trip"]))["success"]
    state = (await call(client, "state"))["result"]
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert state["larder"]["selected"] == ["trip"]
    assert by_id["nameless-black-nana"]["stock_g"] == 20.0 and not by_id["aino-smash"]["owned"]

    # 20 g are not enough for a 30 g head: the grams answer says what is missing
    answer = (
        await call(client, "grams", ids=["nameless-black-nana", "zeta-mystery-mix"], total_g=60.0, shares=[50, 50])
    )["result"]
    assert answer["grams"] == [30.0, 30.0]
    assert answer["short"] == [
        {"id": "nameless-black-nana", "missing_g": 10.0},  # 20 g in the holiday area
        {"id": "zeta-mystery-mix", "missing_g": 5.0},  # 25 g
    ]

    # switching Larder off brings the own shelf back
    assert (await call(client, "set_source", use_larder=False))["success"]
    state = (await call(client, "state"))["result"]
    assert state["larder"]["status"] == "off" and not any(t["owned"] for t in state["tobaccos"])


async def test_unknown_grams_count_as_available_and_are_listed(hass, hass_ws_client, ready) -> None:
    _mock_larder(
        hass,
        [
            {
                "brand": "Aino",
                "product": "Smash",
                "areas": [{"area_id": "cellar", "name": "Keller", "packs": 2, "grams": None}],
            }
        ],
    )
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    smash = next(t for t in state["tobaccos"] if t["id"] == "aino-smash")
    assert smash["owned"] and smash["stock_g"] is None
    assert state["larder"]["no_grams"] == ["aino-smash"]


async def test_saving_notes_for_a_larder_product_keeps_it_matched(hass, hass_ws_client, ready) -> None:
    _mock_larder(hass, [_line("Zeta", "Mystery Mix", trip=25.0)])
    client = await hass_ws_client(hass)
    await call(client, "state")
    saved = (await call(client, "save", brand="Zeta", name="Mystery Mix", notes=["peach"], base=""))["result"]
    state = (await call(client, "state"))["result"]
    item = next(t for t in state["tobaccos"] if t["id"] == saved["id"])
    assert item["notes"] == ["peach"] and item["custom"] and item["owned"] and not item["from_larder"]
    assert state["larder"]["new"] == 0


async def test_compartment_as_place(hass, hass_ws_client, ready) -> None:
    line = _line("Nameless", "Black Nana", cellar=200.0, trip=20.0)
    line["areas"][0]["compartments"] = ["Regal 1"]
    line["areas"][1]["compartments"] = ["Reisetasche"]
    _mock_larder(hass, [line, _line("Aino", "Smash", cellar=50.0)])
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    areas = {a["area_id"]: a["compartments"] for a in state["larder"]["areas"]}
    assert areas == {"cellar": ["Regal 1"], "trip": ["Reisetasche"]}

    assert (await call(client, "set_source", areas=["trip|Reisetasche"]))["success"]
    state = (await call(client, "state"))["result"]
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert state["larder"]["selected"] == ["trip|Reisetasche"]
    assert by_id["nameless-black-nana"]["stock_g"] == 20.0 and by_id["nameless-black-nana"]["stock_estimate"]
    assert not by_id["aino-smash"]["owned"]

    # a place that does not exist (any more) is dropped from the answer
    await call(client, "set_source", areas=["trip|Gone", "cellar"])
    state = (await call(client, "state"))["result"]
    assert state["larder"]["selected"] == ["cellar"]
    assert not {t["id"]: t for t in state["tobaccos"]}["nameless-black-nana"]["stock_estimate"]


async def test_mix_history_rating_and_favourite(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    ids = [t["id"] for t in state["tobaccos"]][:3]
    await call(client, "set_owned", ids=ids, owned=True)
    assert state["mixes"] == []

    saved = (await call(client, "mix_save", ids=ids[:2], shares=[60, 40], total_g=25, rating=4))["result"]["mix"]
    assert (
        saved["rating"] == 4 and saved["shares"] == [60.0, 40.0] and saved["total_g"] == 25.0 and not saved["favorite"]
    )
    # the same tobaccos in another order are the same mix
    again = (await call(client, "mix_save", ids=list(reversed(ids[:2])), favorite=True))["result"]["mix"]
    assert again["key"] == saved["key"] and again["favorite"] and again["rating"] == 4
    assert len((await call(client, "state"))["result"]["mixes"]) == 1

    # a generated mix is not saved: it only avoids repeats; the "mixed" button saves it
    made = (await call(client, "mix_and_match", start=ids[0], size=3))["result"]["mix"]
    state = (await call(client, "state"))["result"]
    assert len(state["mixes"]) == 1
    kept = (await call(client, "mix_save", ids=made["ids"], mixed=True))["result"]["mix"]
    assert kept["count"] == 1 and kept["rating"] == 0 and not kept["favorite"]
    again = (await call(client, "mix_save", ids=made["ids"], mixed=True))["result"]["mix"]
    assert again["count"] == 2
    assert len((await call(client, "state"))["result"]["mixes"]) == 2

    assert not (await call(client, "mix_save", ids=[ids[0], "nope"], rating=3))["success"]
    assert not (await call(client, "mix_save", ids=[ids[0], ids[0]], rating=3))["success"]
    assert (await call(client, "mix_delete", key=saved["key"]))["success"]
    assert not (await call(client, "mix_delete", key=saved["key"]))["success"]


async def test_recipe_templates(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert {t["id"] for t in state["templates"]} == {"sour", "dessert", "long_drink", "berry_bowl"}
    assert state["templates"][0]["slots"][0]["role"] == "base"
    await call(client, "set_owned", ids=[t["id"] for t in state["tobaccos"]], owned=True)

    made = (await call(client, "mix_and_match", template="sour"))["result"]
    assert made["template"] == "sour" and len(made["mix"]["ids"]) in (2, 3)

    auto = (await call(client, "mix_and_match", template="auto"))["result"]
    assert auto["template"] in {t["id"] for t in state["templates"]}

    plain = (await call(client, "mix_and_match", size=2))["result"]
    assert plain["mix"] and "template" not in plain

    assert (await call(client, "mix_and_match", template="nope"))["success"] is False
    assert (await call(client, "mix_and_match", template="sour", start="does-not-exist"))["success"] is False


async def test_recipe_template_without_shelf(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    result = (await call(client, "mix_and_match", template="auto"))["result"]
    assert result == {"mix": None, "template": None, "weak": False, "left": 0}


async def test_suggest_reports_repeated_flavours(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    for name, notes in (("Peach Ice", ["peach", "ice"]), ("Peach Blueberry", ["peach", "blueberry"])):
        assert (await call(client, "save", brand="Test", name=name, notes=notes, base="virginia"))["success"]
    state = (await call(client, "state"))["result"]
    ids = [t["id"] for t in state["tobaccos"] if t["brand"] == "Test"]
    await call(client, "set_owned", ids=ids, owned=True)
    result = (await call(client, "suggest", selected=ids, limit=3, only_shelf=True))["result"]
    assert result["mix"]["repeats"] == ["peach"] and "repeat" in result["mix"]["warnings"]


async def test_old_history_is_split_into_saved_and_recent(hass, hass_admin_user, hass_storage) -> None:
    hass_storage["hookah_mixer"] = {
        "version": 1,
        "minor_version": 1,
        "key": "hookah_mixer",
        "data": {
            "mixes": [
                {"ids": ["a", "b"], "rating": 4, "favorite": False, "ts": "2026-12-01T10:00:00", "count": 3},
                {"ids": ["c", "d"], "rating": 0, "favorite": False, "ts": "2026-12-02T10:00:00", "count": 1},
                {"ids": ["e", "f"], "rating": 0, "favorite": True, "ts": "2026-12-03T10:00:00", "count": 1},
            ],
        },
    }
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    store = hass.data[DOMAIN]
    assert {tuple(m["ids"]) for m in store.history()} == {("a", "b"), ("e", "f")}
    assert store.recent == [["c", "d"]]


async def test_strength_and_origin_are_saved_and_shown(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["strengths"] == ["light", "medium", "strong"]
    assert all(t["strength"] == "" and t["origin"] == "" for t in state["tobaccos"])
    one = state["tobaccos"][0]["id"]
    await call(
        client, "save", tobacco_id=one, brand="x", name="y", notes=["mint"], strength="stark", origin=" Germany "
    )
    mine = await call(client, "save", brand="Zeta", name="Cloud", notes=["mint"], strength="light", origin="Turkey")
    state = (await call(client, "state"))["result"]
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert (by_id[one]["strength"], by_id[one]["origin"]) == ("strong", "Germany")
    assert (by_id[mine["result"]["id"]]["strength"], by_id[mine["result"]["id"]]["origin"]) == ("light", "Turkey")


async def test_import_with_strength_origin_and_on_stock(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    items = [
        {
            "brand": "Zeta",
            "name": "Cloud",
            "aromas": ["Minze"],
            "strength": "mittel",
            "origin": "Turkey",
            "on_stock": "ja",
        },
        {"brand": "Zeta", "name": "Rain", "aromas": ["Mint"], "on_stock": "nein"},
    ]
    plan = (await call(client, "import_preview", items=items))["result"]["items"]
    cloud, rain = plan
    assert (cloud["strength"], cloud["origin"], cloud["on_stock"]) == ("medium", "Turkey", True)
    assert rain["on_stock"] is False and not cloud["on_stock_ignored"]
    chosen = [{k: cloud[k] for k in ("brand", "name", "notes", "base", "strength", "origin", "on_stock")}]
    result = (await call(client, "import_apply", items=chosen))["result"]
    assert result == {"added": 1, "updated": 0, "stocked": 1}
    state = (await call(client, "state"))["result"]
    mine = next(t for t in state["tobaccos"] if t["name"] == "Cloud")
    assert mine["owned"] and (mine["strength"], mine["origin"]) == ("medium", "Turkey")
    # a second preview: same data, already on the shelf -> nothing to do
    again = (await call(client, "import_preview", items=items[:1]))["result"]["items"][0]
    assert again["status"] == "same"


async def test_import_ignores_on_stock_while_larder_is_the_source(hass, hass_ws_client, ready) -> None:
    _mock_larder(hass, [_line("Aino", "Smash", cellar=50.0)])
    client = await hass_ws_client(hass)
    items = [{"brand": "Aino", "name": "Smash", "on_stock": True}, {"brand": "Aino", "name": "Zzz", "on_stock": True}]
    plan = (await call(client, "import_preview", items=items))["result"]["items"]
    assert all(p["on_stock"] is None and p["on_stock_ignored"] for p in plan)
    await call(client, "state")
    chosen = [{k: plan[1][k] for k in ("brand", "name", "notes")} | {"on_stock": True}]
    assert (await call(client, "import_apply", items=chosen))["result"]["stocked"] == 0


async def test_used_up_takes_one_pack_from_larder(hass, hass_ws_client, ready) -> None:
    from homeassistant.core import ServiceCall

    _mock_larder(hass, [_line("Aino", "Smash", cellar=50.0)])
    taken: list = []

    async def take(call: ServiceCall) -> None:
        taken.append(dict(call.data))

    hass.services.async_register("larder", "take", take)
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    smash = next(t for t in state["tobaccos"] if t["owned"])
    result = (await call(client, "used_up", tobacco_id=smash["id"]))["result"]
    assert result["source"] == "larder"
    assert taken == [{"product": "Aino Smash", "amount": 1, "outcome": "eaten"}]
    bad = await call(client, "used_up", tobacco_id="nope")
    assert not bad["success"]


async def test_used_up_without_larder_unticks_the_shelf(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    one = state["tobaccos"][0]["id"]
    await call(client, "set_owned", ids=[one], owned=True)
    assert (await call(client, "used_up", tobacco_id=one))["result"] == {"source": "own"}
    state = (await call(client, "state"))["result"]
    assert not next(t for t in state["tobaccos"] if t["id"] == one)["owned"]


async def test_used_up_reports_a_failing_larder(hass, hass_ws_client, ready) -> None:
    from homeassistant.core import ServiceCall
    from homeassistant.exceptions import HomeAssistantError

    _mock_larder(hass, [_line("Aino", "Smash", cellar=50.0)])
    seen: list = []

    async def take(call: ServiceCall) -> None:
        seen.append(call.data["product"])
        raise HomeAssistantError("no such product")

    hass.services.async_register("larder", "take", take)
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    smash = next(t for t in state["tobaccos"] if t["owned"])
    answer = await call(client, "used_up", tobacco_id=smash["id"])
    assert not answer["success"] and seen == ["Aino Smash", "Smash"]  # tried brand+name, then the name alone


async def test_mix_name_and_note(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    ids = [t["id"] for t in state["tobaccos"]][:2]
    await call(client, "set_owned", ids=ids, owned=True)
    assert (await call(client, "state"))["result"]["mixes"] == []
    saved = await call(client, "mix_save", ids=ids, name="  Summer   evening ", note=" less mint next time ")
    assert (
        saved["result"]["mix"]["name"] == "Summer evening" and saved["result"]["mix"]["note"] == "less mint next time"
    )
    mixes = (await call(client, "state"))["result"]["mixes"]
    assert len(mixes) == 1 and mixes[0]["name"] == "Summer evening"  # naming keeps the mix
    # rating later does not touch name and note; an empty text clears it
    await call(client, "mix_save", ids=list(reversed(ids)), rating=4)
    again = (await call(client, "state"))["result"]["mixes"][0]
    assert (again["name"], again["note"], again["rating"]) == ("Summer evening", "less mint next time", 4)
    await call(client, "mix_save", ids=ids, note="")
    assert (await call(client, "state"))["result"]["mixes"][0]["note"] == ""
    too_long = await call(client, "mix_save", ids=ids, name="x" * 61)
    assert not too_long["success"]


async def test_head_profiles(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    assert (await call(client, "state"))["result"]["heads"] == []

    first = (await call(client, "head_save", name="  Example   pod ", grams=12, count=2))["result"]["head"]
    assert first["name"] == "Example pod" and first["grams"] == 12 and first["count"] == 2
    assert first["default"] is True  # the first profile becomes the default

    bowl = (await call(client, "head_save", name="Bowl", grams=18.46, default=True))["result"]
    assert bowl["head"]["grams"] == 18.5 and bowl["head"]["count"] == 1
    defaults = [h["id"] for h in bowl["heads"] if h["default"]]
    assert defaults == [bowl["head"]["id"]]

    changed = (await call(client, "head_save", head_id=first["id"], name="Example pod", grams=11.5, count=3))["result"]
    assert len(changed["heads"]) == 2 and changed["head"]["grams"] == 11.5

    # the profiles are part of the state
    state = (await call(client, "state"))["result"]
    assert [h["name"] for h in state["heads"]] == ["Example pod", "Bowl"]

    left = (await call(client, "head_delete", head_id=bowl["head"]["id"]))["result"]["heads"]
    assert [h["default"] for h in left] == [True]  # a default is always kept
    assert (await call(client, "head_delete", head_id="nope"))["success"] is False


async def test_head_profile_limits(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    assert (await call(client, "head_save", name="X", grams=0))["success"] is False
    assert (await call(client, "head_save", name="X", grams=500))["success"] is False
    assert (await call(client, "head_save", name="X", grams=10, count=11))["success"] is False
    assert (await call(client, "head_save", name="   ", grams=10))["success"] is False
    for i in range(12):
        assert (await call(client, "head_save", name=f"Head {i}", grams=10))["success"]
    assert (await call(client, "head_save", name="One too many", grams=10))["success"] is False


async def test_taste_and_substitutes(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["taste"] == {"rated": 0, "liked": [], "disliked": []}
    ids = [t["id"] for t in state["tobaccos"]][:12]
    assert (await call(client, "set_owned", ids=ids, owned=True))["success"]

    saved = await call(client, "mix_save", ids=ids[:2], rating=5)
    taste = saved["result"]["taste"]
    assert taste["rated"] == 1 and taste["liked"]
    assert all(set(n) == {"note", "score", "mixes"} for n in taste["liked"])
    assert (await call(client, "state"))["result"]["taste"]["rated"] == 1

    found = (await call(client, "substitutes", ids=ids[:2], missing=ids[0]))["result"]
    assert found["missing"] == ids[0]
    for sub in found["substitutes"]:
        assert sub["id"] not in ids[:2] and 0 < sub["similarity"] <= 1 and sub["score"] >= 5
    assert len(found["substitutes"]) <= 3

    # the missing tobacco must be part of the mix; unknown ids are refused
    assert (await call(client, "substitutes", ids=ids[:2], missing=ids[3]))["success"] is False
    assert (await call(client, "substitutes", ids=[ids[0], "nope"], missing=ids[0]))["success"] is False

    gone = await call(client, "mix_delete", key="|".join(sorted(ids[:2])))
    assert gone["result"]["taste"]["rated"] == 0


async def test_event_log_and_stats(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    ids = [t["id"] for t in (await call(client, "state"))["result"]["tobaccos"]][:3]
    await call(client, "set_owned", ids=ids, owned=True)
    await call(client, "set_owned", ids=ids[:1], owned=True)  # no change, no event
    await call(client, "set_owned", ids=ids[:1], owned=False)
    events = (await call(client, "events"))["result"]["events"]
    assert [e["kind"] for e in events] == ["removed", "added", "added", "added"]  # newest first
    assert events[0]["id"] == ids[0] and events[0]["label"] and events[0]["ts"].startswith("20")
    own = (await call(client, "events", tobacco_id=ids[0]))["result"]["events"]
    assert [e["kind"] for e in own] == ["removed", "added"]

    # "used up" without Larder takes it off the shelf and is logged as used up (not as removed)
    assert (await call(client, "used_up", tobacco_id=ids[1]))["result"]["source"] == "own"
    assert (await call(client, "events", tobacco_id=ids[1]))["result"]["events"][0]["kind"] == "used_up"

    await call(client, "mix_save", ids=ids[:2], mixed=True, rating=5, name="One")
    stats = (await call(client, "stats", range="all"))["result"]
    assert stats["totals"]["mixed"] == 1 and stats["most_mixed"][0]["count"] == 1
    assert stats["used_up"][0]["id"] == ids[1] and stats["best_rated"][0]["name"] == "One"
    assert (await call(client, "stats", range="30d"))["result"]["range"] == "30d"
    assert (await call(client, "stats", range="decade"))["success"] is False


async def test_stock_changes_in_larder_are_logged(hass, hass_ws_client, ready) -> None:
    products = [_line("Aino", "Smash", cellar=50.0)]
    _mock_larder(hass, products)
    client = await hass_ws_client(hass)
    await call(client, "state")  # first look: the baseline, no events
    assert (await call(client, "events"))["result"]["events"] == []
    products.append(_line("Stral", "Grape Kiwi", cellar=30.0))
    products.pop(0)
    from custom_components.hookah_mixer.larder_source import async_refresh

    store = hass.data[DOMAIN]
    await async_refresh(hass, store, force=True)
    kinds = sorted(e["kind"] for e in (await call(client, "events"))["result"]["events"])
    assert kinds == ["stock_in", "stock_out"]


async def test_share_and_import_a_mix(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    ids = [t["id"] for t in (await call(client, "state"))["result"]["tobaccos"]][:2]
    shared = (await call(client, "mix_share", ids=ids, shares=[70, 30], total_g=20, name="Shared", lang="de"))["result"]
    assert "Gesamt: 20 g" in shared["text"] and shared["code"].startswith("mxm1.")
    assert (await call(client, "mix_share", ids=[ids[0], "nope"]))["success"] is False

    preview = (await call(client, "mix_decode", text=shared["text"]))["result"]
    assert preview["unknown"] == 0 and preview["name"] == "Shared" and [i["id"] for i in preview["items"]] == ids
    assert (await call(client, "mix_decode", text="nothing"))["success"] is False

    saved = (await call(client, "mix_import", text=shared["text"]))["result"]
    assert saved["mix"]["ids"] == ids and saved["mix"]["shares"] == [70, 30] and saved["mix"]["name"] == "Shared"
    assert any(m["name"] == "Shared" for m in (await call(client, "state"))["result"]["mixes"])

    from custom_components.hookah_mixer.share import encode

    foreign = encode([("Nobody", "Unknown One", 50.0), ("Nobody", "Unknown Two", 50.0)], "Foreign", "", None)
    assert (await call(client, "mix_decode", text=foreign))["result"]["unknown"] == 2
    assert (await call(client, "mix_import", text=foreign))["success"] is False  # unknown tobaccos need a yes
    before = len((await call(client, "state"))["result"]["tobaccos"])
    done = (await call(client, "mix_import", text=foreign, add_unknown=True))["result"]
    assert done["added"] == 2
    after = (await call(client, "state"))["result"]
    assert len(after["tobaccos"]) == before + 2
    assert not any(t["owned"] for t in after["tobaccos"] if t["name"].startswith("Unknown"))  # not put on the shelf


async def test_diary_and_extras(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    ids = [t["id"] for t in (await call(client, "state"))["result"]["tobaccos"]][:2]
    key = "|".join(sorted(ids))
    assert (await call(client, "diary_add", key=key, coal="Coconut"))["success"] is False  # mix not saved yet
    await call(client, "mix_save", ids=ids, mixed=True)
    assert (await call(client, "diary_add", key=key))["success"] is False  # empty entry
    assert (await call(client, "diary_add", key=key, setup={"device": "laser"}))["success"] is False  # unknown device
    assert (await call(client, "diary_add", key=key, start={"minutes": 9999}))["success"] is False  # out of range
    hmd = {"device": "hmd", "head": "phunnel", "head_desc": "Large phunnel, 6 holes"}
    first_entry = await call(
        client,
        "diary_add",
        key=key,
        setup=hmd,
        start={"coals": "2x 27, 1x 26", "layout": "Mickey Mouse", "minutes": 5},
        smoke={"coals": "2x 27", "layout": "side by side", "minutes": 90},
        result="Good",
    )
    added = first_entry["result"]["mix"]
    assert added["diary"][0]["setup"] == hmd and added["diary"][0]["ts"]
    assert added["diary"][0]["start"]["coals"] == "2x 27, 1x 26" and added["diary"][0]["smoke"]["minutes"] == 90
    assert first_entry["result"]["hints"]["head_desc"] == ["Large phunnel, 6 holes"]
    assert (await call(client, "state"))["result"]["diary_hints"]["layout"]  # used for suggestions
    mixes = (await call(client, "state"))["result"]["mixes"]
    assert mixes[0]["diary"][0]["start"]["layout"] == "Mickey Mouse"

    # an e-HMD measures the phases in degrees: steps of minutes and degrees
    ehmd = await call(
        client,
        "diary_add",
        key=key,
        setup={"device": "ehmd", "head": "xkah", "head_desc": "Xkah pro"},
        start={"steps": [{"minutes": 5, "deg": 310}, {"minutes": 5, "deg": 285}]},
        smoke={"steps": [{"minutes": 60, "deg": 270}]},
    )
    entry = ehmd["result"]["mix"]["diary"][-1]
    assert entry["start"]["steps"] == [{"minutes": 5, "deg": 310}, {"minutes": 5, "deg": 285}]
    assert entry["smoke"]["steps"] == [{"minutes": 60, "deg": 270}] and entry["start"]["coals"] == ""
    assert (await call(client, "diary_add", key=key, smoke={"steps": [{"deg": 900}]}))["success"] is False

    gone = (await call(client, "diary_delete", key=key, ts=added["diary"][0]["ts"]))["result"]["mix"]
    assert [e["setup"]["device"] for e in gone["diary"]] == ["ehmd"]
    assert (await call(client, "diary_delete", key="nope", ts="x"))["success"] is False

    first = ids[0]
    saved = (await call(client, "extra_save", tobacco_id=first, opened="2026-12-01", price=14.5, pack_g=200))["result"]
    assert saved["extra"] == {"opened": "2026-12-01", "price": 14.5, "pack_g": 200.0}
    assert (await call(client, "state"))["result"]["extras"][first]["price"] == 14.5
    part = (await call(client, "extra_save", tobacco_id=first, price=""))["result"]["extra"]  # clears one field only
    assert part == {"opened": "2026-12-01", "pack_g": 200.0}
    assert (await call(client, "extra_save", tobacco_id=first, opened="yesterday"))["success"] is False
    assert (await call(client, "extra_save", tobacco_id=first, pack_g=0))["success"] is False
    assert (await call(client, "extra_save", tobacco_id="nope", price=1))["success"] is False
    await call(client, "extra_save", tobacco_id=first, opened="", pack_g="")
    assert first not in (await call(client, "state"))["result"]["extras"]


def test_old_diary_entries_become_free_text() -> None:
    from custom_components.hookah_mixer.store import HookahStore

    old = [
        {
            "ts": "2026-12-20T20:00:00+00:00",
            "coal": "Coconut",
            "coals": 3,
            "heat": "Foil",
            "minutes": 75,
            "result": "Fine",
        }
    ]
    (entry,) = HookahStore._clean_diary(old)
    assert entry["result"] == "Coconut x3 · Foil · 75 min · Fine"
    assert entry["setup"] == {"device": "", "head": "", "head_desc": ""} and entry["smoke"]["steps"] == []
