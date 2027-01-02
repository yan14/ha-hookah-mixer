"""Block B57: the user's own limit, sessions per week or a break (#144). Made-up data."""

from __future__ import annotations

from datetime import date, timedelta
import json

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .test_block28 import blueprints  # noqa: F401
from .test_block39 import ok
from .test_block49 import saved, smoke
from .test_ha import call, ready  # noqa: F401

THURSDAY = "2027-01-14T18:00:00+00:00"


def sensor(hass):
    found = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{DOMAIN}_own_limit")
    return hass.states.get(found) if found else None


async def test_off_until_it_is_set(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    client = await hass_ws_client(hass)
    smoke(store, key)
    await hass.async_block_till_done()
    want = {"sessions": None, "until": "", "count": 0, "state": "free"}
    assert (await ok(client, "mixes"))["limit"] == want and not store.limited and sensor(hass) is None


async def test_counts_the_week_from_monday(hass, ready, freezer) -> None:  # noqa: F811
    freezer.move_to(THURSDAY)
    store, ids, key = await saved(hass, ready)
    store.set_limit(2, None)
    smoke(store, key, day=date(2027, 1, 10))  # Sunday before
    smoke(store, key, day=date(2027, 1, 11))  # Monday
    assert (store.limit_json()["count"], store.limit_state()) == (1, "free")
    waiting = store.add_ready(ids[:2], [50, 50], 20, key)
    assert store.limit_json()["count"] == 1  # only mixed
    store.empty_box(waiting["id"], True)
    assert (store.limit_json()["count"], store.limit_state()) == (2, "reached")
    smoke(store, key)  # nothing is locked
    assert store.limit_json()["count"] == 3
    freezer.move_to("2027-01-18T12:00:00+00:00")
    assert (store.limit_json()["count"], store.limit_state()) == (0, "free")


async def test_a_break_ends_by_itself(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    freezer.move_to(THURSDAY)
    store, _, _ = await saved(hass, ready)
    await hass.async_block_till_done()
    got = await ok(client, "limit_save", sessions=None, until="2027-01-15")
    assert got["limit"]["state"] == "break" and got["limit"]["until"] == "2027-01-15"
    await hass.async_block_till_done()
    assert sensor(hass).state == "break"
    assert set(sensor(hass).attributes) <= {"options", "device_class", "friendly_name", "icon"}
    freezer.move_to("2027-01-15T20:00:00+00:00")
    assert store.limit_state() == "break"  # the day itself belongs to it
    freezer.move_to("2027-01-16T20:00:00+00:00")
    assert store.limit_state() == "free" and not store.limited and store.limit_json()["until"] == ""
    for entry in hass.config_entries.async_entries(DOMAIN):
        await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert sensor(hass) is None
    assert (await call(client, "limit_save", sessions=None, until="2027-01-15"))["error"]["code"] == "invalid_format"
    assert not (await call(client, "limit_save", sessions=None, until="2027-02-31"))["success"]
    for bad in (0, 51, 2.5):
        assert not (await call(client, "limit_save", sessions=bad, until=None))["success"]


async def test_the_sensor_comes_and_goes(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _, key = await saved(hass, ready)
    client = await hass_ws_client(hass)
    for _ in range(2):
        await ok(client, "limit_save", sessions=1, until=None)
        await hass.async_block_till_done()
        assert sensor(hass).state == ("reached" if store.limit_json()["count"] else "free")
        smoke(store, key)
        await hass.async_block_till_done()
        assert sensor(hass).state == "reached"
        await ok(client, "limit_save", sessions=None, until=None)
        await hass.async_block_till_done()
        assert sensor(hass) is None


async def test_no_invitation_during_a_break(hass, ready, blueprints, freezer) -> None:  # noqa: F811
    freezer.move_to(THURSDAY)
    store, _, _ = await saved(hass, ready)
    phone = MockConfigEntry(domain="mobile_app", title="Phone")
    phone.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone.entry_id, identifiers={("mobile_app", "x")}, name="Phone"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    tobaccos = [{"name": "A", "grams": 10}, {"name": "B", "grams": 10}]
    hass.states.async_set("sensor.day", "A + B", {"tobaccos": tobaccos})
    await hass.config.async_set_time_zone("UTC")

    def use(**more):
        given = {"mix_sensor": "sensor.day", "phones": [device.id], "at": "19:00:00", **more}
        return {"use_blueprint": {"path": "mix_of_the_day.yaml", "input": given}}

    both = [use(), use(limit_sensor="sensor.own")]
    assert await async_setup_component(hass, "automation", {"automation": both})
    await hass.async_block_till_done()
    for day, state, count in ((14, "break", 1), (15, "reached", 1), (16, "free", 2), (17, None, 2)):
        if state:
            hass.states.async_set("sensor.own", state)
        else:
            hass.states.async_remove("sensor.own")  # switched off: as without it
        sent.clear()
        when = dt_util.parse_datetime(f"2027-01-{day}T19:00:00+00:00")
        freezer.move_to(when)
        async_fire_time_changed(hass, when)
        await hass.async_block_till_done()
        assert len(sent) == count, state
    # what has rested is not told either, the batch itself says so
    store.set_timer(targets=[{"kind": "action", "id": "notify.mobile_app_phone"}])
    sent.clear()
    store.set_limit(None, dt_util.now().date() + timedelta(days=3))
    ids = [t.id for t in store.tobaccos()][:2]
    jar = store.add_ready(ids, [50, 50], 40, batch={"bowl": 20, "rest_h": 1, "tell": True})
    later = dt_util.utcnow() + timedelta(hours=2)
    freezer.move_to(later)
    async_fire_time_changed(hass, later)
    await hass.async_block_till_done()
    assert jar["content"]["rested"] and not sent


async def test_backup_and_bad_data(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _, _ = await saved(hass, ready)
    store.set_limit(4, date(2099, 1, 1))
    file = json.loads(json.dumps(backup.export(store, "1.43.0")))
    assert backup.preview(store, file)["file"]["limit"] == 1
    store.set_limit(None, None)
    store.restore(backup.read(file))
    assert store.limit == {"sessions": 4, "until": "2099-01-01"}
    for bad in (None, [], {"sessions": 0}, {"sessions": "3", "until": "soon"}, {"sessions": True}, {"until": 5}):
        assert HookahStore._clean_limit(bad) == {"sessions": None, "until": ""}


async def test_guests_and_shares_know_nothing(hass, hass_ws_client, hass_admin_user, ready) -> None:  # noqa: F811
    store, ids, _ = await saved(hass, ready)
    store.set_limit(4, date(2099, 1, 1))
    client = await hass_ws_client(hass)
    assert "2099" not in json.dumps(await ok(client, "mix_share", ids=ids[:2], shares=[60, 40]))
    assert "2099" not in json.dumps(store.public_menu())
    await hass.async_block_till_done()
    assert "2099" not in json.dumps([[s.state, dict(s.attributes)] for s in hass.states.async_all()], default=str)
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    assert (await call(client, "limit_save", sessions=1, until=None))["error"]["code"] == "unauthorized"
