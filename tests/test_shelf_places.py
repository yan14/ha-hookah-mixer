"""Where the tobaccos on the shelf lie (made-up data)."""

from __future__ import annotations

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.larder_source import async_refresh

from .test_ha import FakeLarder, call, pack, product, ready  # noqa: F401


async def test_places_with_their_amount(hass, hass_ws_client, ready) -> None:  # noqa: F811
    shelf, bag = "Shelf 1", "Travel bag"
    peach = product(
        "Nordlicht",
        "Pfirsich",
        220.0,
        pack("d1", compartment=shelf, grams=200.0),
        pack("d2", compartment=bag, grams=20.0),
    )
    peach["areas"][0]["compartments"] = [shelf, bag]
    old = product("Nordlicht", "Mango", 100.0)  # an older Larder: compartments without packs
    old["areas"][0]["compartments"] = [bag]
    FakeLarder(hass, [peach, old, product("Nordlicht", "Traube", None, area="kitchen")])
    store = hass.data[DOMAIN]
    await async_refresh(hass, store, force=True)
    client = await hass_ws_client(hass)

    async def places():
        state = (await call(client, "state"))["result"]
        names = {t["id"]: t["name"] for t in state["tobaccos"]}
        return {
            names[i]: {k: (v["grams"], v["estimate"]) for k, v in found.items()} for i, found in state["places"].items()
        }

    assert await places() == {
        "Pfirsich": {
            "cellar": (220.0, False),
            "cellar|Shelf 1": (200.0, False),
            "cellar|Travel bag": (20.0, False),
        },
        "Mango": {"cellar": (100.0, False), "cellar|Travel bag": (100.0, True)},
        "Traube": {"kitchen": (None, False)},
    }
    store.set_source(None, ["cellar|Travel bag"])  # what does not count is not on the shelf either
    only = {"Pfirsich": {"cellar|Travel bag": (20.0, False)}, "Mango": {"cellar|Travel bag": (100.0, True)}}
    assert await places() == only
    store.set_source(False, None)
    assert await places() == {}
