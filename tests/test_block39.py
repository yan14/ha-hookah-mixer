"""Block B39: containers for pods with NFC tags (#121), and moving tobacco into a tin of Larder (#122). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import json

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .test_ha import call, pack, product, ready  # noqa: F401
from .test_larder_716 import FEATURES, NANA, SMASH, Larder716, items, kinds, stock

KEY = f"{SMASH}|{NANA}"
MIX = {"ids": [SMASH, NANA], "shares": [50, 50], "grams": 10}


async def ok(client, what, **data):
    answer = await call(client, what, **data)
    assert answer["success"], answer
    return answer["result"]


async def fails(client, what, code, **data) -> None:
    answer = await call(client, what, **data)
    assert not answer["success"] and answer["error"]["code"] == code, answer


async def later(hass, seconds=2) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def two_boxes(client) -> tuple[str, str]:
    first = (await ok(client, "box_save", name="Pod 1", place="Drawer", tag="tag-1"))["box"]
    return first, (await ok(client, "box_save", name="Pod 2"))["box"]


# ---- containers ----
async def test_containers_without_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, two = await two_boxes(client)
    await fails(client, "box_save", "name_taken", name="pod 1")
    await fails(client, "box_save", "tag_taken", name="Pod 3", tag="tag-1")
    await fails(client, "box_save", "no_name", name="  ")
    await fails(client, "box_fill", "not_found", box_id="nothere", **MIX)
    await fails(client, "box_fill", "not_found", box_id=one, **{**MIX, "ids": [SMASH, "unknown"]})
    await fails(client, "box_empty", "empty", box_id=one, smoked=True)
    await ok(client, "box_save", name="Pod 10")
    assert [b["name"] for b in store.boxes_json()] == ["Pod 1", "Pod 2", "Pod 10"]

    await ok(client, "box_fill", box_id=one, **MIX)
    assert store.mixes[KEY]["count"] == 0 and not store.mixes[KEY]["diary"]  # filled is not smoked
    await fails(client, "box_fill", "full", box_id=one, **MIX)
    await ok(client, "box_fill", box_id=one, replace=True, **{**MIX, "grams": 12})
    assert store.box(one)["content"]["grams"] == 12 and store.boxes_json()[0]["last"]["how"] == "replaced"
    await ok(client, "box_undo", box_id=one)
    assert store.box(one)["content"]["grams"] == 10

    result = await ok(client, "box_empty", box_id=one, smoked=True)
    (mix,) = result["mixes"]
    assert mix["count"] == 1 and mix["diary"][0]["box"] == "Pod 1"
    await ok(client, "box_undo", box_id=one)
    assert store.box(one)["content"] and store.mixes[KEY]["count"] == 0 and not store.mixes[KEY]["diary"]
    await ok(client, "box_empty", box_id=one, smoked=False)
    assert store.mixes[KEY]["count"] == 0 and store.box(one)["content"] is None
    await ok(client, "box_delete", box_id=two)
    assert len(store.boxes) == 2


async def test_the_day_in_the_diary_is_the_day_of_smoking(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **MIX)
    filled = store.box(one)["content"]["ts"][:10]
    freezer.tick(timedelta(days=3))
    # the saved mix was changed meanwhile: the container still knows what is really in it
    store.save_mix([SMASH, NANA], shares=[80, 20], total_g=10)
    assert store.box(one)["content"]["shares"] == [50, 50]
    store.empty_box(one, True)
    day = store.mixes[KEY]["diary"][0]["ts"][:10]
    assert day != filled and day == dt_util.utcnow().date().isoformat()
    freezer.tick(timedelta(hours=25))
    with pytest.raises(ValueError, match="nothing"):
        store.undo_box(one)


@pytest.mark.parametrize("saved", [False, True], ids=["new mix", "saved mix"])
@pytest.mark.parametrize("diary", [False, True], ids=["only deducted", "smoked"])
async def test_a_deduction_moves_into_the_container(hass, hass_ws_client, ready, diary, saved) -> None:  # noqa: F811
    """Deducted first, then put into a container: no second deduction, and no session until it is smoked."""
    larder = Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    if saved:
        await ok(client, "mix_save", ids=[SMASH, NANA], name="Evening", mixed=True)
    done = await ok(client, "take_grams", items=items(), diary=diary)
    before = 1 if saved else 0
    await ok(client, "box_fill", box_id=one, booking=done["booking"], **MIX)
    assert store.mixes[KEY]["count"] == before and not store.mixes[KEY]["diary"]
    assert store.box(one)["content"]["booked"]["grams"] == 10 and len(larder.taken) == 2
    await ok(client, "box_empty", box_id=one, smoked=True)
    (entry,) = store.mixes[KEY]["diary"]
    assert (
        entry["booked"]["id"] == done["booking"] and store.mixes[KEY]["count"] == before + 1 and len(larder.taken) == 2
    )
    # smoked again a moment later is a new session, not the old deduction
    assert not [b for b in store.bookings if not b["boxed"]]


async def test_deducted_at_the_container(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **MIX)
    assert not larder.taken and store.box(one)["content"]["booked"] is None
    done = await ok(client, "take_grams", items=items(), key=KEY, for_box=True)
    await ok(client, "box_book", box_id=one, booking=done["booking"])
    assert store.box(one)["content"]["booked"]["id"] == done["booking"] and store.mixes[KEY]["count"] == 0
    # taken back in Larder: the container says so
    await ok(client, "undo_take", booking=done["booking"])
    assert len(larder.undone) == 2 and not (store.box(one)["content"]["booked"] or {}).get("grams")
    assert store.mixes[KEY]["count"] == 0


async def test_one_deduction_in_two_containers(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock())
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, two = await two_boxes(client)
    done = await ok(client, "take_grams", items=items())
    for box in (one, two):
        await ok(client, "box_fill", box_id=box, booking=done["booking"], **{**MIX, "grams": 6})
    assert [store.box(b)["content"]["booked"]["grams"] for b in (one, two)] == [6, 4]  # never more than was deducted
    assert store.mixes[KEY]["count"] == 0
    for n, box in enumerate((one, two), 1):
        await ok(client, "box_empty", box_id=box, smoked=True)
        assert store.mixes[KEY]["count"] == n


async def test_containers_are_in_the_backup(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **MIX)
    await ok(client, "box_notify", on=False)
    file = json.loads(json.dumps(backup.export(store, "1.27.0")))
    assert backup.preview(store, file)["file"]["boxes"] == 2
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert other.boxes == store.boxes and other.box_notify is False
    # one from before: it knows nothing about containers and leaves them alone
    del file["data"]["boxes"]
    other.restore(backup.read(file))
    assert other.boxes == store.boxes


def test_damaged_containers_are_left_out() -> None:
    good = {"id": "a1", "name": "Pod", "tag": "t", "content": {"ids": ["a"], "shares": [100]}}
    raw = [good, {**good}, {**good, "id": "b2", "name": "Two"}, {"id": "../x", "name": "Bad"}, {"id": "c"}, 7]
    boxes = HookahStore._clean_boxes(raw)
    assert [(b["id"], b["tag"], b["content"]) for b in boxes] == [("a1", "t", None), ("b2", "", None)]
    assert HookahStore._clean_boxes({"a": 1}) == []


# ---- NFC tags ----
async def scan(hass, tag, device=None, name=None) -> None:
    hass.bus.async_fire("tag_scanned", {"tag_id": tag, "device_id": device, "name": name})
    await hass.async_block_till_done()


async def test_scanned_tags(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, _two = await two_boxes(client)
    await client.send_json_auto_id({"type": f"{DOMAIN}/box_subscribe"})
    assert (await client.receive_json())["success"]
    await scan(hass, "tag-1")
    assert (await client.receive_json())["event"] == {"tag": "tag-1", "box": one, "name": "", "larder": False}
    assert store.recent_scan() == one
    # a new one
    await scan(hass, "new", name="Balcony")
    await later(hass)
    assert (await client.receive_json())["event"] == {"tag": "new", "box": "", "name": "Balcony", "larder": False}
    # one of Larder's is named as such
    await scan(hass, "tin")
    hass.bus.async_fire("larder_dose_scanned", {"device_id": "x"})
    await later(hass)
    assert (await client.receive_json())["event"]["larder"] is True
    assert store.recent_scan() == one and len(store.boxes) == 2  # nothing is linked by itself


async def test_the_phone_that_scanned_is_told(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    one, _two = await two_boxes(client)
    await ok(client, "mix_save", ids=[SMASH, NANA], name="Evening", shares=[50, 50], total_g=10)
    await ok(client, "box_fill", box_id=one, **MIX)
    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", "p")}, name="My Phone"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_my_phone")
    await scan(hass, "tag-1", phone.id)
    await later(hass)
    (message,) = sent
    assert message.data["title"] == "Pod 1" and "Evening" in message.data["message"]
    assert message.data["data"]["url"] == f"/hookah-mixer?page=boxes&box={one}"
    # it shows the container already
    await scan(hass, "tag-1", phone.id)
    await ok(client, "box_seen")
    await later(hass)
    # other readers, unknown tags and switched off
    await scan(hass, "tag-1", "reader")
    await scan(hass, "other", phone.id)
    await later(hass)
    await ok(client, "box_notify", on=False)
    await scan(hass, "tag-1", phone.id)
    await later(hass)
    assert len(sent) == 1


async def test_no_listening_after_unloading(hass, ready) -> None:  # noqa: F811
    store = hass.data[DOMAIN]
    store.save_box(None, "Pod", "", "tag-1")
    await scan(hass, "tag-1")
    assert await hass.config_entries.async_unload(ready.entry_id)
    assert not store.tags_on
    store.scan = None
    await scan(hass, "tag-1")
    assert store.scan is None


# ---- tins of Larder ----
class LarderTins(Larder716):
    """Moves parts of a pack into a tin; a filled tin is a line without a brand, as in the real one."""

    def __init__(self, hass, products, old=False) -> None:
        super().__init__(hass, products)
        self.old, self.tin, self.moves = old, None, []
        hass.services.async_register("larder", "transfer", self.transfer, supports_response=SupportsResponse.OPTIONAL)

    async def get_stock(self, call):
        answer = await super().get_stock(call)
        if self.old:
            return answer
        empty = [] if self.tin else [{"device_id": "tin", "name": "Travel tin", "area": "Cellar", "compartment": "Bag"}]
        more = {"empty": empty} if call.data.get("empty") else {}
        return {**answer, "features": [*FEATURES, "transfer", "empty_containers"], **more}

    async def transfer(self, call):
        data = dict(call.data)
        area = next(
            a for p in self.products for a in p["areas"] for c in a["containers"] if c["device_id"] == data["source"]
        )
        if data["amount"] > area["grams"]:
            raise HomeAssistantError("only 50 g there")
        self.moves.append(data)
        area["grams"] -= data["amount"]
        area["containers"][0]["grams"] = area["grams"]
        self.tin = (area, data["amount"])
        filled = pack("tin", grams=data["amount"], compartment="Bag", weights_source={"net": "amount"})
        self.products.insert(0, product(None, "Smash", data["amount"], filled))
        self.count += 1
        self.fire("moved", data["source"], undo_id=f"u{self.count}")
        return {"undo_id": f"u{self.count}", "amount": data["amount"], "target": {"amount": data["amount"]}}

    async def undo(self, call):
        answer = await super().undo(call)
        if self.tin:
            area, grams = self.tin
            area["grams"] += grams
            area["containers"][0]["grams"] = area["grams"]
            self.products.pop(0)
            self.tin = None
        return answer


async def owned(client, tid=SMASH):
    return next(t for t in (await ok(client, "state"))["tobaccos"] if t["id"] == tid)["stock_g"]


async def test_part_of_a_pack_goes_into_a_tin(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = LarderTins(hass, stock())
    client = await hass_ws_client(hass)
    choice = await ok(client, "tins", tobacco_id=SMASH)
    assert [(s["device_id"], s["grams"]) for s in choice["sources"]] == [("smash", 50)]
    assert [(t["device_id"], t["name"], t["place"], t["holds"]) for t in choice["targets"]] == [
        ("tin", "Travel tin", "Cellar, Bag", 0)
    ]
    before = await kinds(client, SMASH)
    move = {"tobacco_id": SMASH, "source": "smash", "target": "tin"}
    done = await ok(client, "tin_fill", grams=20, **move)
    assert (done["grams"], done["holds"]) == (20, 20) and larder.moves[0]["amount"] == 20
    assert await owned(client) == 50  # nothing was used
    await later(hass, 5)
    assert await kinds(client, SMASH) == before  # and nothing is new or used up
    # the mix still comes from the pack, not from the travel tin
    await ok(client, "take_grams", items=items())
    assert larder.taken[0]["device_id"] == "smash"
    # Larder says no, in its words
    answer = await call(client, "tin_fill", grams=400, **move)
    assert "only 50 g there" in answer["error"]["message"]
    await fails(client, "tin_fill", "unknown_error", tobacco_id=SMASH, source="nana", target="tin", grams=1)
    await fails(client, "tin_undo", "unknown_error", tobacco_id=SMASH, undo_id="u99")
    await ok(client, "tin_undo", tobacco_id=SMASH, undo_id=done["undo_id"])
    assert await owned(client) == 45


async def test_not_offered_by_an_older_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    LarderTins(hass, stock(), old=True)
    client = await hass_ws_client(hass)
    assert not {"transfer", "empty"} & set((await ok(client, "state"))["larder"]["features"])
    await fails(client, "tins", "not_supported", tobacco_id=SMASH)
    await fails(client, "tin_fill", "not_supported", tobacco_id=SMASH, source="smash", target="tin", grams=5)
