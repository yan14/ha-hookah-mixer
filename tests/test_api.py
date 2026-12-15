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
        {"brand": "Zeta", "name": "Cloud", "aromas": ["Traube", "Kaktus"], "base": "dark"},
        {"brand": "Zeta", "name": "Storm", "aromas": ["Pfirsich"], "base": ""},
    ]
    preview = (await call(client, "import_preview", items=items))["result"]
    assert preview["counts"]["new"] == 2
    by_key = {p["key"]: p for p in preview["items"]}
    assert by_key["zeta-cloud"]["unknown"] == ["Kaktus"]

    # a preview changes nothing
    state = (await call(client, "state"))["result"]
    assert not any(t["id"].startswith("zeta-") for t in state["tobaccos"])

    chosen = [{"brand": "Zeta", "name": "Cloud", "notes": by_key["zeta-cloud"]["notes"], "base": "dark"}]
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 1, "updated": 0}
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
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 0, "updated": 1}
    state = (await call(client, "state"))["result"]
    nana = next(t for t in state["tobaccos"] if t["id"] == "nameless-black-nana")
    # notes are added, none removed
    assert set(nana["notes"]) >= {"mint", "grape", "honey"} and nana["base"] == "dark"


async def test_import_matches_renamed_brand_and_keeps_id(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    chosen = [{"brand": "Kismet Noir", "name": "Black Violett", "notes": ["rose"], "base": ""}]
    assert (await call(client, "import_apply", items=chosen))["result"] == {"added": 0, "updated": 1}
    state = (await call(client, "state"))["result"]
    violet = next(t for t in state["tobaccos"] if t["id"] == "kismet-black-violet")
    assert {"violet", "candy", "rose"} <= set(violet["notes"]) and violet["base"] == "honey"
    assert not any(t["id"] == "kismet-noir-black-violett" for t in state["tobaccos"])
