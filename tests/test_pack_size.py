"""What is left in a pack is not the size of a full one (rings on the shelf, price per gram)."""

from .test_ha import FakeLarder, call, pack, product, ready  # noqa: F401


def weighed(name: str, grams: float, source: str, **extra):
    return pack(name, grams=grams, net_grams=grams, weights_source={"net": source}, **extra)


def counted(now: float, size: float | None = None, source: str = "", **extra):
    """A pack counted in grams as Larder 7.23.1 reports it."""
    full = {"full_net_grams": size, "full_source": {"net": source}} if source else {}
    return pack("x", grams=now, net_grams=now, weights_source={"net": "amount"}, **full, **extra)


async def test_larder_7231(hass, hass_ws_client, ready) -> None:  # noqa: F811
    packs = {
        "Started": (counted(147.5, 200, "start", pack_grams=200), 200),
        "Sized": (counted(20, 75, "package", pack_grams=75), 75),  # Larder knows it, so an unusual size counts
        "Open": (counted(60, opened=True), None),  # no pack_grams: not known
        "Used": (counted(18.8, pack_grams=18.8), None),  # used before the update, nobody marked it as opened
        "Later": (counted(8.8, 18.8, "start", pack_grams=18.8), None),  # the same after the next bowl
    }
    lines = []
    for name, (p, _) in packs.items():
        line = product("Aino", name, p["grams"], p)
        lines.append({**line, **({"pack_grams": p["pack_grams"]} if "pack_grams" in p else {})})
    FakeLarder(hass, lines)
    data = (await call(await hass_ws_client(hass), "state"))["result"]["pack_data"]
    for name, (_, size) in packs.items():
        assert data.get(f"aino-{name.lower()}", {}).get("pack_g") == size, name


async def test_a_rest_is_never_the_pack_size(hass, hass_ws_client, ready) -> None:  # noqa: F811
    rest = product("Aino", "Weighed", 69.6, weighed("w", 69.6, "calculated", pack_grams=69.6, price=30.0))
    rest["pack_grams"] = 69.6  # Larder reports it for the product as well
    FakeLarder(
        hass,
        [
            product("Aino", "Counted", 18.8, weighed("c", 18.8, "amount", price=30.0)),
            rest,
            product("Aino", "Known", 46.8, weighed("k", 46.8, "amount", pack_grams=200)),
            product("Aino", "Tin", 25.1, weighed("t", 25.1, "calculated", pack_grams=25.1)),
            product("Aino", "Open", 60, weighed("o", 180, "entered", pack_grams=180, opened=True, left_grams=60)),
        ],
    )
    client = await hass_ws_client(hass)
    data = (await call(client, "state"))["result"]
    sizes = {k: v.get("pack_g") for k, v in data["pack_data"].items()}
    assert sizes.get("aino-counted") is None and sizes.get("aino-weighed") is None
    assert (sizes["aino-known"], sizes["aino-tin"], sizes["aino-open"]) == (200, 25.1, 180)
    assert data["larder"]["pack_g"] == 200
    # the own size counts where Larder has none, and may be edited
    await call(client, "extra_save", tobacco_id="aino-weighed", pack_g=250)
    await call(client, "set_source", pack_g=100)
    data = (await call(client, "state"))["result"]
    own = data["pack_data"]["aino-weighed"]
    assert own["pack_g"] == 250 and "pack_g" not in own["larder"] and data["larder"]["pack_g"] == 100
    assert not (await call(client, "set_source", pack_g=0))["success"]


async def test_prices_and_why_one_is_missing(hass, hass_ws_client, ready) -> None:  # noqa: F811
    before = product("Aino", "Before", 60, counted(60, opened=True))
    before["price_history"] = [{"price": 18.0, "day": "2026-01-01"}, {"price": 21.0, "day": "2026-06-01"}]
    used = product("Aino", "Used", 18.8, counted(18.8, pack_grams=18.8, price=20.0))
    FakeLarder(hass, [before, used, product("Aino", "Nothing", 50, counted(50, opened=True))])
    client = await hass_ws_client(hass)
    data = (await call(client, "state"))["result"]["pack_data"]
    assert data["aino-before"]["price"] == 21 and "rest_g" not in data["aino-before"]  # paid before
    assert (data["aino-used"]["price"], data["aino-used"]["rest_g"]) == (20, 18.8)  # says why the size is unknown
    assert "aino-nothing" not in data
    await call(client, "extra_save", tobacco_id="aino-used", pack_g=100)
    data = (await call(client, "state"))["result"]["pack_data"]
    assert data["aino-used"]["pack_g"] == 100 and "rest_g" not in data["aino-used"]
