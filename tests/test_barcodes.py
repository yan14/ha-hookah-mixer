"""A barcode entered twice by mistake must not move a tobacco to another one, neither now nor later."""

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.larder_source import async_refresh

from .test_ha import FakeLarder, call, pack, product, ready  # noqa: F401

FUZZ, SMASH = "ocean-iced-fuzz", "aino-smash"


def lines(smash_ean: str, fuzz_ean: str, *, smash: bool = True):
    fuzz = product(None, "Ocean iced fuzz", 69.0, pack("f", grams=69.0, ean=fuzz_ean))
    return [*([product("Aino", "Smash", 120.0, pack("s", grams=120.0, ean=smash_ean))] if smash else []), fuzz]


async def test_the_same_barcode_twice(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = FakeLarder(hass, lines("111", ""))
    client = await hass_ws_client(hass)
    store = hass.data[DOMAIN]

    async def grams(new):
        larder.products = new
        await async_refresh(hass, store, force=True)
        state = (await call(client, "state"))["result"]
        return {t["id"]: t["stock_g"] for t in state["tobaccos"] if t["owned"]}

    assert await grams(lines("111", "")) == {SMASH: 120, FUZZ: 69}
    assert store.eans == {"111": SMASH}
    # the barcode by mistake on both, then corrected at one of them
    assert await grams(lines("111", "111")) == {SMASH: 120, FUZZ: 69}
    assert store.eans == {}
    store.eans = {"111": SMASH}  # remembered by an older version
    assert await grams(lines("222", "111")) == {SMASH: 120, FUZZ: 69}
    assert store.eans == {"222": SMASH}
    assert await grams(lines("222", "111", smash=False)) == {FUZZ: 69}


async def test_a_renamed_product_is_still_found(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = FakeLarder(hass, [product("Aino", "Smash", 120.0, pack("s", grams=120.0, ean="111"))])
    client = await hass_ws_client(hass)
    await call(client, "state")
    larder.products = [product("Aino", "Something else", 90.0, pack("s", grams=90.0, ean="111"))]
    await async_refresh(hass, hass.data[DOMAIN], force=True)
    state = (await call(client, "state"))["result"]
    assert {t["id"]: t["stock_g"] for t in state["tobaccos"] if t["owned"]} == {SMASH: 90}
