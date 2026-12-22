"""What Larder 7.16 adds: undo, notes, strict, events, barcodes (made-up data)."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import parse_stock, stock_features
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .test_ha import LOW, FakeLarder, call, pack, product, ready  # noqa: F401

FEATURES = [
    "get_stock",
    "get_history",
    "undo",
    "set_weight",
    "mark_opened",
    "take_grams",
    "take_note",
    "take_strict",
    "event_stock_changed",
]
SMASH, NANA = "aino-smash", "nameless-black-nana"


class Larder716(FakeLarder):
    """Books real amounts, fires the event and can undo."""

    def __init__(self, hass, products) -> None:
        super().__init__(hass, products)
        self.hass, self.undone, self.refuse, self.count = hass, [], set(), 0
        hass.services.async_register("larder", "undo", self.undo, supports_response=SupportsResponse.OPTIONAL)

    async def get_stock(self, call: ServiceCall):
        return {**await super().get_stock(call), "api_version": 1, "features": FEATURES}

    def fire(self, reason, device, **extra) -> None:
        self.hass.bus.async_fire(
            "larder_stock_changed",
            {"reason": reason, "device_id": device, "product": "?", "brand": None, "area_id": "cellar", **extra},
        )

    async def take(self, call: ServiceCall):
        data = dict(call.data)
        area = next(
            a for p in self.products for a in p["areas"] for c in a["containers"] if c["device_id"] == data["device_id"]
        )
        got = min(data["grams"], area["grams"])
        if data.get("strict") and got < data["grams"]:
            raise HomeAssistantError(f"only {got} g there")
        self.taken.append(data)
        area["grams"] = round(area["grams"] - got, 1)
        self.count += 1
        undo_id = f"u{self.count}"
        self.fire("take", data["device_id"], undo_id=undo_id, outcome="eaten")
        short = round(data["grams"] - got, 1)
        return {"product": "x", "grams": got, "undo_id": undo_id, **({"short": short} if short else {})}

    async def undo(self, call: ServiceCall):
        undo_id = call.data["undo_id"]
        if undo_id in self.refuse:
            raise HomeAssistantError("the pack was changed since")
        self.undone.append(undo_id)
        self.fire("undo", "smash", undo_id=undo_id)
        return {"undone": True}


def stock(smash=50.0, nana=8.0):
    return [
        product("Aino", "Smash", smash, pack("smash", grams=smash, ean="4000000000017", pack_grams=200)),
        product("Nameless", "Black Nana", nana, pack("nana", grams=nana)),
    ]


def items(smash=5.0, nana=5.0):
    return [{"tobacco_id": SMASH, "grams": smash}, {"tobacco_id": NANA, "grams": nana}]


async def kinds(client, tid):
    return [e["kind"] for e in (await call(client, "events", tobacco_id=tid))["result"]["events"]]


async def settle(hass) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()


def test_features_from_the_list_and_new_pack_values() -> None:
    assert stock_features({"products": [], "features": FEATURES}) == {
        "open",
        "grams",
        "note",
        "strict",
        "undo",
        "events",
        "history",
    }
    values = {"use_by": True, "filled_at": "2026-12-01T10:00:00", "ean": "4 000-1", "pack_grams": 25}
    raw = product(
        "A", "x", 1.0, pack("a", image="javascript:alert(1)"), pack("b", image="https://example.org/a.jpg", **values)
    )
    (item,) = parse_stock({"products": [raw]})
    first, second = (c for _, c in item.containers())
    assert first.image == "" and second.image == "https://example.org/a.jpg"
    assert (second.use_by, second.filled_at, second.ean, second.pack_g) == (True, "2026-12-01", "40001", 25)


def test_grams_of_a_compartment_are_exact() -> None:
    raw = product(
        "A", "x", 60.0, pack("a", compartment="Shelf 1", grams=20), pack("b", compartment="Shelf 2", grams=40, packs=2)
    )
    raw["areas"][0]["compartments"] = ["Shelf 1", "Shelf 2"]
    (item,) = parse_stock({"products": [raw]})
    assert item.amount_ex({"cellar|Shelf 2"}) == (2, 40.0, False)
    assert item.amount_ex({"cellar"})[1] == 60.0
    raw["areas"][0]["containers"] = []  # before 7.13 only the area amount is known
    (item,) = parse_stock({"products": [raw]})
    assert item.amount_ex({"cellar|Shelf 2"}) == (1, 60.0, True)


async def test_deduct_and_undo(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=[SMASH, NANA], name="Evening")
    done = (await call(client, "take_grams", items=items()))["result"]
    assert [t["note"] for t in larder.taken] == ["Mix: Evening"] * 2 and "strict" not in larder.taken[0]
    state = (await call(client, "state"))["result"]
    (booking,) = state["bookings"]
    assert booking["id"] == done["booking"] and booking["key"] == f"{SMASH}|{NANA}"
    assert booking["items"] == [{"id": SMASH, "grams": 5.0}, {"id": NANA, "grams": 5.0}]  # the undo ids stay inside
    assert (await kinds(client, SMASH)).count("taken") == 1  # our own event is not counted twice

    larder.refuse = {"u1"}
    results = (await call(client, "undo_take", booking=booking["id"]))["result"]["results"]
    assert "changed since" in results[0]["error"] and "error" not in results[1] and larder.undone == ["u2"]
    (rest,) = (await call(client, "state"))["result"]["bookings"]
    assert [i["id"] for i in rest["items"]] == [SMASH]  # what Larder refused can be tried again
    larder.refuse = set()
    await call(client, "undo_take", booking=rest["id"])
    assert (await call(client, "state"))["result"]["bookings"] == []
    assert not (await call(client, "undo_take", booking=rest["id"]))["success"]
    assert (await kinds(client, NANA))[0] == "undone"


async def test_strict_is_all_or_nothing(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    answer = (await call(client, "take_grams", items=items(5, 9), strict=True))["result"]
    assert answer["nothing_booked"] is True and answer["booking"] is None and larder.undone == ["u1"]
    assert answer["results"][0] == {"id": SMASH, "taken": 0, "short": 0}
    assert "only 8.0 g" in answer["results"][1]["error"]
    assert (await call(client, "state"))["result"]["bookings"] == [] and "taken" not in await kinds(client, SMASH)
    # when taking back fails too, the answer and the booking say what is still booked
    larder.refuse = {"u2"}
    answer = (await call(client, "take_grams", items=items(5, 9), strict=True))["result"]
    assert answer["nothing_booked"] is False and answer["results"][0]["taken"] == 5 and answer["booking"]


async def test_an_undo_in_larder_removes_the_booking(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "take_grams", items=items()[:1])
    larder.fire("undo", "smash", undo_id="u1")
    await settle(hass)
    assert (await call(client, "state"))["result"]["bookings"] == []


async def test_changes_in_larder_arrive_at_once(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "state")
    await hass.async_block_till_done()
    assert hass.states.get(LOW).state == "1"
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["success"]

    larder.products = stock(smash=12.0)
    larder.fire("take", "smash", outcome="eaten", packs_before=2, packs_after=1)
    larder.fire("take", "smash", outcome="eaten", packs_before=2, packs_after=1)  # one event per pack
    larder.fire("weighed", "nana")
    larder.fire("take", "wine", product="Some Wine")  # something else in the area
    await settle(hass)
    assert (await client.receive_json())["event"] == {"changed": "stock"}
    assert hass.states.get(LOW).state == "2"
    assert await kinds(client, SMASH) == ["used_up"] and await kinds(client, NANA) == []
    all_events = (await call(client, "events"))["result"]["events"]
    assert {e["id"] for e in all_events} == {SMASH}


@pytest.mark.parametrize("setting", [{"use_larder": False}, {"areas": ["trip"]}])
async def test_events_of_other_places_do_not_count(hass, hass_ws_client, ready, setting) -> None:  # noqa: F811
    larder = Larder716(hass, [*stock(), product("Hide", "Bloob", 50.0, pack("trip", grams=50), area="trip")])
    client = await hass_ws_client(hass)
    await call(client, "set_source", **setting)
    larder.fire("opened", "smash")
    await settle(hass)
    assert await kinds(client, SMASH) == []


async def test_a_renamed_product_is_found_by_its_barcode(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["pack_data"][SMASH]["pack_g"] == 200
    larder.products[0].update(product="Peach thing 200 g", brand="")
    larder.fire("changed", "smash")
    await settle(hass)
    tobaccos = {t["id"]: t for t in (await call(client, "state"))["result"]["tobaccos"]}
    assert tobaccos[SMASH]["owned"] and tobaccos[SMASH]["stock_g"] == 50.0
    assert not [t for t in tobaccos.values() if t["from_larder"]]
