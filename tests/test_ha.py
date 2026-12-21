"""Sensors, actions and the write side of the Larder connection (made-up data)."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
import voluptuous as vol

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import parse_stock, stock_features
from homeassistant.core import Context, HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from homeassistant.util import dt as dt_util

LAST = "sensor.mixmaker_last_mix"
DAY = "sensor.mixmaker_mix_of_the_day"
LOW = "sensor.mixmaker_tobaccos_almost_empty"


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


def pack(device, **extra):
    return {
        "device_id": device,
        "compartment": None,
        "best_before": None,
        "opened": False,
        "opened_on": None,
        "packs": 1,
        **extra,
    }


def product(brand, name, grams, *containers, area="cellar"):
    places = [{"area_id": area, "name": area.title(), "packs": 1, "grams": grams, "containers": list(containers)}]
    return {"brand": brand, "product": name, "areas": places}


class FakeLarder:
    """The public actions of Larder with a small stock."""

    def __init__(self, hass, products, *, take_error=None):
        self.products, self.taken, self.opened, self.take_error = products, [], [], take_error
        only, optional = SupportsResponse.ONLY, SupportsResponse.OPTIONAL
        hass.services.async_register("larder", "get_stock", self.get_stock, supports_response=only)
        hass.services.async_register("larder", "take", self.take, supports_response=optional)
        hass.services.async_register("larder", "mark_opened", self.mark_opened, supports_response=optional)
        self.already = False

    async def get_stock(self, call: ServiceCall):
        return {"count": len(self.products), "products": self.products}

    async def take(self, call: ServiceCall):
        if self.take_error:
            raise self.take_error
        self.taken.append(dict(call.data))
        grams = call.data.get("grams", 0)
        return {"product": "x", "grams": min(grams, 10.0), **({"short": round(grams - 10, 1)} if grams > 10 else {})}

    async def mark_opened(self, call: ServiceCall):
        self.opened.append(dict(call.data))
        answer = {"product": call.data["product"], "area": "Cellar", "best_before": "2027-01-10"}
        return {**answer, "already_open": self.already}


def stocked():
    return [
        product(
            "Aino",
            "Smash",
            120.0,
            pack("closed", best_before="2027-01-01", net_grams=200, price=30.0, price_source="own"),
            pack(
                "open",
                best_before="2027-06-01",
                opened=True,
                opened_on="2026-12-01",
                price=20.0,
                price_source="receipt",
                store="Example Shop",
                tare_grams=50,
                net_grams=200,
                gross_grams=250,
                left_grams=90,
                fill_level=45,
            ),
        ),
        product("Nameless", "Black Nana", 8.0, pack("nana", net_grams=25)),
    ]


def test_features_follow_the_answer() -> None:
    old = {"products": [product("A", "x", 1.0)]}
    middle = {"products": [product("A", "x", 1.0, {"device_id": "d"})]}
    assert stock_features(old) == frozenset() and stock_features(middle) == {"open"}
    assert stock_features({"products": stocked()}) == {"open", "grams"}
    assert stock_features(None) == stock_features({"products": "?"}) == frozenset()
    # odd values never break the reading
    odd = {"products": [product("A", "x", 1.0, "?", pack("d", price="?", fill_level=None, opened_on="soon"))]}
    (item,) = parse_stock(odd)
    ((_, only),) = item.containers()
    assert only.price is None and only.opened_on == "" and only.fill is None


async def test_pack_data_comes_from_larder_with_own_fallback(hass, hass_ws_client, ready) -> None:
    FakeLarder(hass, stocked())
    client = await hass_ws_client(hass)
    await call(client, "extra_save", tobacco_id="aino-smash", opened="2026-01-01", price=1, pack_g=1)
    await call(client, "extra_save", tobacco_id="nameless-black-nana", price=5, opened="2026-01-01")
    state = (await call(client, "state"))["result"]
    smash = state["pack_data"]["aino-smash"]
    assert (smash["opened"], smash["price"], smash["pack_g"]) == ("2026-12-01", 20.0, 200.0)  # the opened pack
    assert smash["store"] == "Example Shop" and smash["larder"] == ["opened", "pack_g", "price"]
    nana = state["pack_data"]["nameless-black-nana"]
    assert nana["price"] == 5 and nana["pack_g"] == 25  # own price, Larder's size
    assert nana["opened"] == "" and nana["larder"] == ["opened", "pack_g"]  # Larder: the pack is still closed
    first = state["packs"]["aino-smash"][0]
    assert (first["tare_g"], first["net_g"], first["gross_g"], first["left_g"], first["fill"]) == (50, 200, 250, 90, 45)
    # without Larder the own values are back
    await call(client, "set_source", use_larder=False)
    state = (await call(client, "state"))["result"]
    assert state["pack_data"]["aino-smash"] == {"opened": "2026-01-01", "price": 1.0, "pack_g": 1.0}
    assert state["packs"] == {} and state["larder"]["features"] == []


async def test_grams_are_deducted_from_the_opened_pack(hass, hass_ws_client, ready) -> None:
    larder = FakeLarder(hass, stocked())
    client = await hass_ws_client(hass)
    items = [{"tobacco_id": "aino-smash", "grams": 12.0}, {"tobacco_id": "nameless-black-nana", "grams": 8.0}]
    results = (await call(client, "take_grams", items=items))["result"]["results"]
    assert larder.taken == [
        {"device_id": "open", "grams": 12.0, "outcome": "eaten"},
        {"device_id": "nana", "grams": 8.0, "outcome": "eaten"},
    ]
    assert results[0] == {"id": "aino-smash", "taken": 10.0, "short": 2.0} and results[1]["short"] == 0
    kinds = [e["kind"] for e in (await call(client, "events", tobacco_id="aino-smash"))["result"]["events"]]
    assert "taken" in kinds
    twice = await call(client, "take_grams", items=[items[0], items[0]])
    assert not twice["success"] and len(larder.taken) == 2


async def test_only_the_chosen_place_is_used(hass, hass_ws_client, ready) -> None:
    other = product("Aino", "Smash", 50.0, pack("trip"), area="trip")
    line = stocked()[0]
    line["areas"] += other["areas"]
    larder = FakeLarder(hass, [line])
    client = await hass_ws_client(hass)
    await call(client, "set_source", areas=["trip"])
    await call(client, "take_grams", items=[{"tobacco_id": "aino-smash", "grams": 5}])
    assert larder.taken[0]["device_id"] == "trip"


@pytest.mark.parametrize("error", [HomeAssistantError("no size known"), vol.Invalid("extra keys not allowed")])
async def test_a_refusal_is_reported_per_tobacco(hass, hass_ws_client, ready, error) -> None:
    FakeLarder(hass, stocked(), take_error=error)
    client = await hass_ws_client(hass)
    answer = await call(client, "take_grams", items=[{"tobacco_id": "aino-smash", "grams": 5}])
    (result,) = answer["result"]["results"]
    assert result["taken"] == 0 and result["short"] == 5 and str(error) in result["error"]


async def test_older_larder_cannot_deduct_grams(hass, hass_ws_client, ready) -> None:
    larder = FakeLarder(hass, [product("Aino", "Smash", 50.0)])
    client = await hass_ws_client(hass)
    answer = await call(client, "take_grams", items=[{"tobacco_id": "aino-smash", "grams": 5}])
    assert not answer["success"] and larder.taken == []
    # "opened" then keeps an own date instead
    opened = (await call(client, "opened", tobacco_id="aino-smash"))["result"]
    assert opened["source"] == "own" and larder.opened == []
    state = (await call(client, "state"))["result"]
    assert state["pack_data"]["aino-smash"]["opened"] == dt_util.now().date().isoformat()


async def test_opened_is_noted_in_larder(hass, hass_ws_client, ready) -> None:
    larder = FakeLarder(hass, stocked())
    client = await hass_ws_client(hass)
    done = (await call(client, "opened", tobacco_id="nameless-black-nana"))["result"]
    assert done == {
        "source": "larder",
        "already_open": False,
        "product": "Black Nana",
        "area": "Cellar",
        "best_before": "2027-01-10",
    }
    assert larder.opened == [{"product": "Black Nana", "device_id": ["nana"]}]
    larder.already = True
    assert (await call(client, "opened", tobacco_id="aino-smash"))["result"]["already_open"] is True
    kinds = [e["kind"] for e in (await call(client, "events"))["result"]["events"]]
    assert kinds.count("opened") == 1  # nothing was opened the second time
    assert not (await call(client, "opened", tobacco_id="nope"))["success"]


async def test_used_up_forgets_the_own_opened_date(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    await call(client, "set_owned", ids=["aino-smash"], owned=True)
    await call(client, "opened", tobacco_id="aino-smash")
    await call(client, "extra_save", tobacco_id="aino-smash", price=5)
    await call(client, "used_up", tobacco_id="aino-smash")
    assert (await call(client, "state"))["result"]["extras"]["aino-smash"] == {"price": 5.0}


async def test_sensors_follow_the_store(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    assert hass.states.get(LAST).state == "unknown" and hass.states.get(DAY).state == "unknown"
    assert hass.states.get(LOW).state == "unavailable"  # the own shelf knows no grams
    ids = [t["id"] for t in (await call(client, "state"))["result"]["tobaccos"]]
    await call(client, "set_owned", ids=ids, owned=True)
    await hass.async_block_till_done()
    day = hass.states.get(DAY)
    assert day.state not in ("unknown", "unavailable") and len(day.attributes["tobaccos"]) >= 2
    assert round(sum(t["grams"] for t in day.attributes["tobaccos"]), 1) == 20.0

    await call(client, "mix_save", ids=ids[:2], shares=[60, 40], total_g=10, mixed=True, name="Evening")
    await call(client, "mix_save", ids=ids[2:4], rating=5)  # rated later, but not mixed
    await hass.async_block_till_done()
    last = hass.states.get(LAST)
    assert last.state == "Evening" and [t["grams"] for t in last.attributes["tobaccos"]] == [6.0, 4.0]
    assert hass.states.get(DAY).state == day.state  # the same all day

    gone = day.attributes["tobaccos"][0]["id"]
    await call(client, "set_owned", ids=[gone], owned=False)
    await hass.async_block_till_done()
    assert gone not in [t["id"] for t in hass.states.get(DAY).attributes["tobaccos"]]


async def test_almost_empty_reads_larder_from_time_to_time(hass, hass_ws_client, ready) -> None:
    larder = FakeLarder(hass, stocked())
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=16))
    await hass.async_block_till_done()
    low = hass.states.get(LOW)
    assert low.state == "1" and low.attributes["tobaccos"][0]["name"] == "Nameless Black Nana"
    client = await hass_ws_client(hass)
    await call(client, "set_source", low_g=200)
    await hass.async_block_till_done()
    assert hass.states.get(LOW).state == "2" and hass.states.get(LOW).attributes["below_g"] == 200
    assert not (await call(client, "set_source", low_g=0))["success"]

    # a Larder that is just reloading answers with nothing: no "gone from the stock" entries
    larder.products = []
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=32))
    await hass.async_block_till_done()
    assert "stock_out" not in [e["kind"] for e in (await call(client, "events"))["result"]["events"]]


async def test_actions(hass, hass_ws_client, ready) -> None:
    client = await hass_ws_client(hass)
    tobaccos = (await call(client, "state"))["result"]["tobaccos"]

    async def act(action, /, context=None, **data):
        return await hass.services.async_call(
            DOMAIN, action, data, blocking=True, return_response=True, context=context
        )

    assert await act("generate_mix") == {"mix": None}  # empty shelf
    await call(client, "set_owned", ids=[t["id"] for t in tobaccos], owned=True)
    made = (await act("generate_mix", tobacco="Nameless Black Nana", grams=30, save=True))["mix"]
    assert made["tobaccos"][0]["id"] == "nameless-black-nana" and made["saved"] is True
    assert round(sum(t["grams"] for t in made["tobaccos"]), 1) == 30
    assert len((await call(client, "state"))["result"]["mixes"]) == 1
    assert (await act("generate_mix", template="auto"))["mix"]["template"]

    saved = await act("save_mix", tobaccos=["aino smash", "nameless-black-nana"], shares=[70, 30], grams=10, name="A")
    assert [t["grams"] for t in saved["mix"]["tobaccos"]] == [7.0, 3.0] and saved["mix"]["name"] == "A"
    for bad in (
        {"tobaccos": ["Aino Smash", "No Such Thing"]},
        {"tobaccos": ["Aino Smash", "aino-smash"]},
        {"tobaccos": ["Aino Smash", "Nameless Black Nana"], "shares": [10, 10]},
    ):
        with pytest.raises(ServiceValidationError):
            await act("save_mix", **bad)


async def test_actions_are_for_administrators(hass, hass_read_only_user, ready) -> None:
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "generate_mix",
            {},
            blocking=True,
            return_response=True,
            context=Context(user_id=hass_read_only_user.id),
        )


async def test_unload_removes_the_sensors(hass, ready) -> None:
    assert await hass.config_entries.async_unload(ready.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(LAST).state == "unavailable"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "generate_mix", {}, blocking=True, return_response=True)
