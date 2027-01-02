"""Findings of the code review (block B16)."""

import asyncio
from unittest.mock import patch

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import parse_stock
from custom_components.hookah_mixer.larder_source import LarderSnapshot
from custom_components.hookah_mixer.mixing import make_mix
from custom_components.hookah_mixer.share import PREFIX, decode, encode
from custom_components.hookah_mixer.store import HookahStore
from custom_components.hookah_mixer.store.common import MAX_MIXES


@pytest.fixture
def store(hass):
    """An empty store with made-up tobaccos."""
    made = HookahStore(hass)
    for i in range(20):
        made.custom[f"nordlicht-{i}"] = {"brand": "Nordlicht", "name": f"Sorte {i}", "notes": ["mint"]}
    return made


def _stock(grams: float) -> LarderSnapshot:
    area = {"area_id": "a", "name": "A", "packs": 1, "grams": grams, "containers": [{"device_id": "1", "grams": grams}]}
    return LarderSnapshot(
        ok=True, items=parse_stock({"products": [{"product": "Sorte 1", "brand": "Nordlicht", "areas": [area]}]})
    )


async def test_kept_mixes_are_never_dropped(hass, store) -> None:
    """Only suggestions make room; what was saved on purpose stays, and so does the newest suggestion."""
    pairs = [(a, b) for a in range(20) for b in range(a)][: MAX_MIXES + 10]
    for a, b in pairs:
        store.save_mix([f"nordlicht-{a}", f"nordlicht-{b}"])
    assert len(store.mixes) == MAX_MIXES + 10
    for k in range(3):
        store.save_mix([f"nordlicht-{k}", f"nordlicht-{k + 1}", f"nordlicht-{k + 2}"], suggested=True)
    left = [m for m in store.mixes.values() if m["suggested"]]
    assert [m["ids"][0] for m in left] == ["nordlicht-2"]
    assert len(store.mixes) == MAX_MIXES + 11


async def test_the_list_is_worked_out_once_and_after_every_change(hass, store) -> None:
    with patch.object(HookahStore, "_read_tobaccos", autospec=True, side_effect=HookahStore._read_tobaccos) as read:
        assert store.tobaccos() == store.tobaccos()
        store.save_mix(["nordlicht-1", "nordlicht-2"], rating=5)
        store.tobaccos()
        assert read.call_count == 1
        store.set_owned(["nordlicht-1"], True)
        assert next(t for t in store.tobaccos() if t.id == "nordlicht-1").available
        store.larder = _stock(50)
        assert next(t for t in store.tobaccos() if t.id == "nordlicht-1").stock_g == 50
        calls = read.call_count
        store.larder = _stock(50)  # Larder says the same again
        store.tobaccos()
        assert read.call_count == calls
        store.larder = _stock(30)
        assert next(t for t in store.tobaccos() if t.id == "nordlicht-1").stock_g == 30
    store.set_extra("nordlicht-1", price=20)
    assert store.pack_data()["nordlicht-1"]["price"] == 20
    store.pack_data()["nordlicht-1"]["price"] = 99  # a copy: nobody can spoil what is remembered
    assert store.pack_data()["nordlicht-1"]["price"] == 20
    store.save_entry("Nordlicht", "Sorte 1", ["peach"], "", "nordlicht-1")
    assert next(t for t in store.tobaccos() if t.id == "nordlicht-1").notes == ("peach",)


def test_numbers_that_are_none_do_not_break_reading() -> None:
    nan, inf = float("nan"), float("inf")
    data = {
        "heads": [{"name": "Kopf", "grams": 15, "count": inf}],
        "mixes": [
            {
                "ids": ["a", "b"],
                "saved": True,
                "diary": [{"ts": "2026-12-01", "start": {"minutes": nan, "steps": [{"minutes": nan, "deg": 300}]}}],
            }
        ],
        "extras": {"a": {"price": nan, "pack_g": inf}},
    }
    read = backup.read({"format": backup.FORMAT, "version": 1, "data": data})
    assert read["mixes"][0]["diary"][0]["start"]["steps"] == [{"minutes": None, "deg": 300}]
    assert read["heads"] == [] and read["extras"] == {}
    area = {"area_id": "a", "packs": nan, "grams": inf, "containers": [{"packs": nan, "fill_level": inf}]}
    item = parse_stock({"products": [{"product": "X", "min": inf, "areas": [area]}]})[0]
    assert item.areas[0].packs == 0 and item.areas[0].grams is None


def test_a_shared_mix_needs_shares_that_count() -> None:
    assert decode(encode([("A", "x", 60), ("B", "y", 40)], "", "", 20))["total_g"] == 20
    code = encode([("A", "x", 0), ("B", "y", 0)], "", "", 20)
    assert code.startswith(PREFIX)
    with pytest.raises(ValueError):
        decode(code)


async def test_only_the_mixes_without_asking_larder(hass, hass_ws_client, store) -> None:
    from custom_components.hookah_mixer import api
    from custom_components.hookah_mixer.session_timer import SessionTimer

    store.clock = SessionTimer(hass, store)
    hass.data[DOMAIN] = store
    api.async_register(hass)
    client = await hass_ws_client(hass)
    store.save_mix(["nordlicht-1", "nordlicht-2"], rating=5, name="Abend")
    with patch("custom_components.hookah_mixer.api.async_refresh") as refresh:
        await client.send_json_auto_id({"type": f"{DOMAIN}/mixes"})
        answer = (await client.receive_json())["result"]
        assert not refresh.called
    assert set(answer) == {
        "mixes",
        "taste",
        "diary_hints",
        "bookings",
        "smoked",
        "care",
        "supplies",
        "tuning_open",
        "collections",
        "bin",
        "limit",
    }
    await client.send_json_auto_id({"type": f"{DOMAIN}/state"})
    full = (await client.receive_json())["result"]
    assert {k: full[k] for k in answer} == answer
    # a dashboard that is still open after the integration was removed gets a plain answer
    del hass.data[DOMAIN]
    await client.send_json_auto_id({"type": f"{DOMAIN}/mixes"})
    gone = await client.receive_json()
    assert not gone["success"] and "not loaded" in gone["error"]["message"]


async def test_two_undos_at_once_take_back_only_once(hass, hass_ws_client, store) -> None:
    from custom_components.hookah_mixer import api

    hass.data[DOMAIN] = store
    api.async_register(hass)
    store.larder = LarderSnapshot(ok=True, features=frozenset({"undo", "grams"}))
    booking = store.add_booking("a|b", [{"id": "a", "grams": 5.0, "undo_id": "u1"}])
    calls: list[str] = []

    async def undo(_hass, _store, undo_id, _context=None) -> None:
        calls.append(undo_id)
        await asyncio.sleep(0.01)

    client = await hass_ws_client(hass)
    with (
        patch("custom_components.hookah_mixer.api.bookings.async_refresh"),
        patch("custom_components.hookah_mixer.api.bookings.async_undo", undo),
    ):
        for _ in range(2):
            await client.send_json_auto_id({"type": f"{DOMAIN}/undo_take", "booking": booking["id"]})
        answers = [await client.receive_json() for _ in range(2)]
    assert calls == ["u1"]
    assert sorted(a["success"] for a in answers) == [False, True]


async def test_a_random_start_that_fits_nothing_is_not_the_end(hass) -> None:
    """Tobaccos without flavours go with nothing; Mixmaker must not give up when it draws one of them."""
    made = HookahStore(hass)
    for i in range(30):
        made.custom[f"leer-{i}"] = {"brand": "Leer", "name": str(i), "notes": []}
    made.custom["a"] = {"brand": "Nordlicht", "name": "Pfirsich", "notes": ["peach"]}
    made.custom["b"] = {"brand": "Nordlicht", "name": "Minze", "notes": ["mint"]}
    made.owned = set(made.custom)
    for _ in range(20):
        mix, _used = make_mix(made, size=2)
        assert mix is not None and {t.id for t in mix.tobaccos} == {"a", "b"}
    assert make_mix(made, start_id="leer-1")[0] is None  # chosen by hand it stays the start
