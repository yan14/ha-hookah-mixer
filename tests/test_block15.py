"""B15: a suggestion is not a mix you smoked (#71)."""

from datetime import UTC, datetime, timedelta

from custom_components.hookah_mixer.engine import Booking, sessions_of
from custom_components.hookah_mixer.store import HookahStore

from .test_ha import call, ready  # noqa: F401

A, B, C, D = "aino-smash", "example-grape-mint", "ocean-iced-fuzz", "x"


async def _ids(client, n: int = 3) -> list[str]:
    state = (await call(client, "state"))["result"]
    return [t["id"] for t in state["tobaccos"]][:n]


async def _mix(client, ids):
    state = (await call(client, "state"))["result"]
    return next((m for m in state["mixes"] if set(m["ids"]) == set(ids)), None)


async def test_a_suggestion_becomes_a_mix_when_you_keep_it(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    a, b, c = await _ids(client)
    for ids, touch in (([a, b], {"rating": 4}), ([a, c], {"name": "Evening"}), ([b, c], {})):
        await call(client, "mix_save", ids=ids, shares=[60, 40], total_g=20, suggested=True)
        mix = await _mix(client, ids)
        assert (mix["suggested"], mix["count"], mix["mixed_ts"]) == (True, 0, "")
        await call(client, "mix_save", ids=ids, **touch)
        mix = await _mix(client, ids)
        assert (mix["suggested"], mix["count"]) == (False, 0)
        # the same suggestion again does not turn it back
        await call(client, "mix_save", ids=ids, suggested=True)
        assert (await _mix(client, ids))["suggested"] is False
    totals = (await call(client, "stats"))["result"]["totals"]
    assert (totals["mixes"], totals["mixed"]) == (3, 0)


async def test_the_diary_counts_and_the_sensor_ignores_suggestions(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    a, b, c = await _ids(client)
    await call(client, "mix_save", ids=[a, b], suggested=True)
    await call(client, "mix_save", ids=[b, c], mixed=True)
    key = (await _mix(client, [a, b]))["key"]
    await call(client, "diary_add", key=key, result="nice")
    mix = await _mix(client, [a, b])
    assert (mix["suggested"], mix["count"]) == (False, 1) and mix["mixed_ts"]
    await call(client, "diary_delete", key=key, ts=mix["diary"][0]["ts"])
    assert (await _mix(client, [a, b]))["count"] == 0


def test_a_deduction_and_its_diary_are_one_session(hass) -> None:
    store = HookahStore(hass)
    key = store.save_mix([A, B], suggested=True) and "|".join(sorted([A, B]))
    booking = store.add_booking(key, [{"id": A, "grams": 5, "undo_id": "u1"}])
    store.count_booking(key)
    store.add_diary(key, result="good")
    assert store.mixes[key]["count"] == 1
    store.add_diary(key, result="again")  # a second entry is a second session
    assert store.mixes[key]["count"] == 2
    store.drop_undone({i["undo_id"] for i in booking["items"]})
    assert store.mixes[key]["count"] == 1


def test_old_data_without_the_mark() -> None:
    base = {"ts": "2026-12-01T00:00:00+00:00", "saved": True}
    raw = [
        {**base, "ids": [A, B], "count": 1},  # made by mix and match, never touched
        {**base, "ids": [A, C], "count": 3},
        {**base, "ids": [A, D], "count": 1, "rating": 5},
        {**base, "ids": [B, C], "count": 0, "diary": [{"ts": base["ts"], "result": "x"}]},
    ]
    kept, _ = HookahStore._clean_mixes(raw)
    assert [(m["suggested"], m["count"]) for m in kept] == [(True, 0), (False, 3), (False, 1), (False, 1)]
    again, _ = HookahStore._clean_mixes(kept)  # stays like that
    assert [(m["suggested"], m["count"]) for m in again] == [(True, 0), (False, 3), (False, 1), (False, 1)]


def test_full_list_drops_suggestions_first(hass) -> None:
    store = HookahStore(hass)
    store.save_mix(["old", "kept"])
    for i in range(100):
        store.save_mix([f"a{i}", "b"], suggested=True)
    assert len(store.mixes) == 100 and "kept|old" in store.mixes


def test_sessions() -> None:
    at = datetime(2026, 12, 1, 20, tzinfo=UTC)

    def booked(mix, minutes, outcome="eaten"):
        return Booking(
            product="P", brand="", when=at + timedelta(minutes=minutes), outcome=outcome, packs=0, grams=5.0, mix=mix
        )

    found = [booked("E", 0), booked("E", 1), booked("E", 60 * 24), booked("", 5), booked("T", 0, "thrown")]
    assert sessions_of(found) == {"E": 2}
