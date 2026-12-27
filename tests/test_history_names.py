"""Bookings of Larder's history are found although it only knows the name a pack had (made-up data)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Tobacco, match_items
from custom_components.hookah_mixer.engine.larder import LarderItem
from custom_components.hookah_mixer.larder_source import async_refresh
from homeassistant.util import dt as dt_util

from .test_api import call as ws
from .test_block9 import Larder9, entry, stock9
from .test_ha import pack, product, ready  # noqa: F401


def item(product_: str, brand: str = "Nordlicht") -> LarderItem:
    return LarderItem(product_, brand, ())


def tob(name: str, brand: str = "Nordlicht", tid: str = "") -> Tobacco:
    return Tobacco(id=tid or name, name=name, brand=brand)


def test_the_name_from_the_id() -> None:
    shelf = [tob("Wassermelone", tid="nordlicht-wtrmln-xl"), tob("Pfirsich")]
    assert list(match_items([item("WTRMLN XL")], shelf)[0]) == ["nordlicht-wtrmln-xl"]


@pytest.mark.parametrize("name", ["PLM Kola", "Plumm Cola", "Plm Cola"])
def test_the_same_sound(name) -> None:
    shelf = [tob("Plum Cola"), tob("Grape Kiwi"), tob("Plum Cola", "Kiezblatt", "other")]
    assert list(match_items([item(name)], shelf)[0]) == ["Plum Cola"]


def test_nearly_the_same_sound_is_not_enough() -> None:
    assert match_items([item("Black Nine")], [tob("Black Nana Special"), tob("Blue Nana")])[0] == {}
    assert match_items([item("PLM Kola", "")], [tob("Plum Cola")])[0] == {}  # no brand
    twice = [tob("Plum Cola"), tob("Palma Cola", tid="b")]
    assert match_items([item("PLM KL")], twice)[0] == {}


def test_remembered_names() -> None:
    shelf, names = [tob("Mango"), tob("Kirsche")], {"nordlicht|sorte7": "Mango", "nordlicht|weg": "gone"}
    assert list(match_items([item("Sorte 7"), item("weg")], shelf, None, names)[0]) == ["Mango"]
    # in the stock a tobacco that is there under its own name is not there under another one as well
    both = [item("Mango"), item("Sorte 7")]
    assert len(match_items(both, shelf, None, names)[0]["Mango"]) == 1
    assert len(match_items(both, shelf, None, names, past=True)[0]["Mango"]) == 2


async def test_history_of_a_pack_that_is_gone(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    now = dt_util.utcnow()
    code = "4260000000011"
    mango = store.save_entry("Nordlicht", "Mango", ["mango"], "")
    store.set_eans(mango, [code])
    # in Larder the pack has a name of its own; the barcode says what it is
    renamed = product("Nordlicht", "Meine Sommersorte", 50.0, pack("m", grams=50, ean=code))
    larder = Larder9(hass, [*stock9(), renamed], [])
    client = await hass_ws_client(hass)
    await async_refresh(hass, store, force=True)
    assert store.larder_names["nordlicht|meinesommersorte"] == mango
    # the pack is empty now, the history only has its name
    larder.products = stock9()
    larder.entries = [
        entry("Meine Sommersorte", 12, now - timedelta(minutes=5), brand="Nordlicht"),
        entry("Ganz was anderes", 8, now - timedelta(minutes=5), brand="Nordlicht"),
    ]
    await async_refresh(hass, store, force=True)
    rows = (await ws(client, "year"))["result"]["tobaccos"]
    assert [(r["id"], r["grams"]) for r in rows] == [(mango, 12.0), ("", 8.0)]
    assert (rows[1]["product"], rows[1]["brand"]) == ("Ganz was anderes", "Nordlicht")

    # say which one the other is, and take it back
    name = {"product": "Ganz was anderes", "brand": "Nordlicht"}
    assert (await ws(client, "larder_name_set", **name, tobacco_id="nothing"))["success"] is False
    assert (await ws(client, "larder_name_set", **name, tobacco_id=mango))["success"]
    rows = (await ws(client, "year"))["result"]["tobaccos"]
    assert [(r["id"], r["grams"]) for r in rows] == [(mango, 20.0)]
    assert (await ws(client, "larder_name_set", **name, tobacco_id=""))["success"]
    assert len((await ws(client, "year"))["result"]["tobaccos"]) == 2
    # the barcode was wrong: then the name does not count either
    store.set_eans(mango, [])
    assert mango not in store.larder_names.values()
