"""The blueprint for the mix of the day (made-up data)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service

from homeassistant.components import automation
from homeassistant.components.blueprint import models
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util, yaml as yaml_util

FILE = Path(__file__).parent.parent / "blueprints" / "automation" / "hookah_mixer" / "mix_of_the_day.yaml"
SENSOR = "sensor.mixmaker_mix_of_the_day"
MIX = [{"name": "Nordlicht Mango Tango", "grams": 12.5}, {"name": "Hafenrauch Eisbrise", "grams": 7.0}]
WEEK = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


@pytest.fixture
def blueprint():
    """Load the file of the repository instead of one in the configuration."""
    original = models.DomainBlueprints._load_blueprint

    def load(self, path):
        if path != "mix.yaml":
            return original(self, path)
        return models.Blueprint(
            yaml_util.load_yaml(FILE),
            expected_domain="automation",
            path=path,
            schema=automation.config.AUTOMATION_BLUEPRINT_SCHEMA,
        )

    with patch.object(models.DomainBlueprints, "_load_blueprint", load):
        yield


async def run(hass: HomeAssistant, freezer, **inputs) -> list:
    """Set the automation up and go to 6 pm of today."""
    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", "x")}, name="Test Phone"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_test_phone")
    use = {"path": "mix.yaml", "input": {"mix_sensor": SENSOR, "phones": [phone.id], **inputs}}
    assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": use}})
    await hass.async_block_till_done()
    assert hass.states.async_entity_ids("automation")
    at = dt_util.now().replace(hour=18, minute=0, second=0, microsecond=0)
    freezer.move_to(at)
    async_fire_time_changed(hass, at)
    await hass.async_block_till_done()
    return sent


@pytest.fixture(autouse=True)
def morning(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(dt_util.now().replace(hour=9, minute=0))
    hass.states.async_set(SENSOR, "a + b", {"tobaccos": MIX, "friendly_name": "Mixmaker Mix of the day"})


async def test_sends_the_mix(hass: HomeAssistant, freezer, blueprint) -> None:
    more = async_mock_service(hass, "test", "speak")
    actions = [{"action": "test.speak", "data": {"text": "{{ message }}"}}]
    sent = await run(hass, freezer, text="Tonight", more=actions)
    assert len(sent) == 1
    assert sent[0].data["title"] == "Mixmaker Mix of the day"
    assert sent[0].data["message"] == "Tonight\nNordlicht Mango Tango: 12.5 g\nHafenrauch Eisbrise: 7 g"
    assert sent[0].data["data"]["url"] == "/hookah-mixer"
    assert more[0].data["text"] == sent[0].data["message"]


async def test_quiet_without_a_mix(hass: HomeAssistant, freezer, blueprint) -> None:
    hass.states.async_set(SENSOR, "unknown", {})
    assert not await run(hass, freezer)


async def test_quiet_on_other_weekdays(hass: HomeAssistant, freezer, blueprint) -> None:
    assert not await run(hass, freezer, weekdays=[WEEK[(dt_util.now().weekday() + 1) % 7]])
