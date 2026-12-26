"""Block B28: ask for the mix by voice and be reminded of packs that are open for long (made-up data)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import say_mix
from homeassistant.components import automation
from homeassistant.components.blueprint import BLUEPRINT_SCHEMA, models
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util, yaml as yaml_util

from .test_api import ready  # noqa: F401
from .test_block25 import shelf

ROOT = Path(__file__).parents[1] / "blueprints"
MIX = {
    "tobaccos": [
        {"name": "Nordlicht Mango", "grams": 12.5, "share": 62.5},
        {"name": "Hafenrauch Eis", "grams": 7.5, "share": 37.5},
    ],
    "total_g": 20.0,
}


@pytest.fixture
def blueprints():
    """Load the files of the repository instead of those in the configuration."""
    schemas = {
        "automation": automation.config.AUTOMATION_BLUEPRINT_SCHEMA,
        "script": BLUEPRINT_SCHEMA,
    }

    def load(self, path):
        data = yaml_util.load_yaml(ROOT / self.domain / "hookah_mixer" / path)
        return models.Blueprint(data, expected_domain=self.domain, path=path, schema=schemas[self.domain])

    with patch.object(models.DomainBlueprints, "_load_blueprint", load):
        yield


async def act(hass, name, **data):
    return await hass.services.async_call(DOMAIN, name, data, blocking=True, return_response=True)


def test_sentences() -> None:
    assert say_mix(MIX, "day", "de") == (
        "Heute passt: 12,5 Gramm Nordlicht Mango und 7,5 Gramm Hafenrauch Eis. Zusammen 20 Gramm."
    )
    assert say_mix(MIX, "last", "en") == (
        "Last time you had: 12.5 grams of Nordlicht Mango and 7.5 grams of Hafenrauch Eis. 20 grams altogether."
    )
    shares = {"tobaccos": [{**t, "grams": None} for t in MIX["tobaccos"]], "total_g": None}
    assert say_mix(shares, "Sommer", "en") == "The mix is 62.5 percent Nordlicht Mango and 37.5 percent Hafenrauch Eis."
    assert say_mix(None, "day", "de") == "Gerade habe ich keinen Mix für dich."


async def test_action_says_the_mix(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    before = dict(store.mixes)
    said = await act(hass, "say_mix", language="de")
    assert said["language"] == "de" and said["text"].startswith("Heute passt: ")
    assert all(t["name"] in said["text"] and t["grams"] for t in said["mix"]["tobaccos"])
    assert store.mixes == before  # nothing is saved
    assert (await act(hass, "say_mix"))["text"].startswith("This suits today: ")
    assert (await act(hass, "say_mix", mix="last"))["mix"] is None
    with pytest.raises(ServiceValidationError):
        await act(hass, "say_mix", mix="no such mix")
    made = await act(hass, "generate_mix", tobacco=ids[0], language="de")
    assert made["language"] == "de" and "Gramm" in made["mix"]["text"]


async def test_action_without_tobaccos(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    store.set_owned(ids, False)
    assert await act(hass, "say_mix", language="en") == {
        "text": "I have no mix for you right now.",
        "mix": None,
        "language": "en",
    }


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("Was rauche ich heute?", "This suits today"),
        ("What do I smoke today?", "This suits today"),
        ("Mix des Tages", "This suits today"),
        ("What shall we smoke tonight?", "This suits today"),
    ],
)
async def test_assist_answers(hass, ready, blueprints, question, answer) -> None:  # noqa: F811
    from homeassistant.components import conversation

    await shelf(hass, ready)
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    use = {"path": "ask_for_the_mix.yaml", "input": {}}
    assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": use}})
    await hass.async_block_till_done()
    said = await conversation.async_converse(hass, question, None, Context(), language="en")
    assert said.response.speech["plain"]["speech"].startswith(answer)


async def test_script_speaks(hass, ready, blueprints) -> None:  # noqa: F811
    await shelf(hass, ready)
    notify = async_mock_service(hass, "notify", "send_message")
    speak = async_mock_service(hass, "tts", "speak")
    use = {
        "path": "say_mix.yaml",
        "input": {
            "language": "de",
            "speakers": ["notify.kitchen_speak"],
            "players": ["media_player.lounge"],
            "tts": "tts.voice",
        },
    }
    assert await async_setup_component(hass, "script", {"script": {"say": {"use_blueprint": use}}})
    await hass.services.async_call("script", "say", blocking=True)
    assert notify[0].data["entity_id"] == ["notify.kitchen_speak"]
    assert notify[0].data["message"].startswith("Heute passt: ")
    assert speak[0].data["message"] == notify[0].data["message"]
    assert speak[0].data["media_player_entity_id"] == ["media_player.lounge"]


def _opened(store, tid, days) -> None:
    day = (dt_util.now().date() - timedelta(days=days)).isoformat()
    store.set_extra(tid, opened=day)


async def test_sensor_and_reminder(hass, ready, blueprints, freezer) -> None:  # noqa: F811
    freezer.move_to(dt_util.now().replace(hour=9, minute=0))
    store, ids = await shelf(hass, ready)
    _opened(store, ids[0], 61)
    _opened(store, ids[1], 70)
    _opened(store, ids[2], 20)
    await hass.async_block_till_done()
    sensor = next(s.entity_id for s in hass.states.async_all("sensor") if "longest_days" in s.attributes)
    state = hass.states.get(sensor)
    assert state.state == "3" and state.attributes["longest_days"] == 70
    assert [(t["id"], t["days"]) for t in state.attributes["tobaccos"]] == [(ids[1], 70), (ids[0], 61), (ids[2], 20)]

    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", "x")}, name="Test Phone"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_test_phone")
    use = {
        "path": "open_for_long.yaml",
        "input": {"open_sensor": sensor, "phones": [phone.id], "language": "de", "days": 60, "pause": 14},
    }
    assert await async_setup_component(hass, "automation", {"automation": {"use_blueprint": use}})
    await hass.async_block_till_done()
    counts = []
    before = dict(store.mixes)
    for _ in range(16):
        at = dt_util.now().replace(hour=17, minute=0, second=0, microsecond=0)
        freezer.move_to(at)
        async_fire_time_changed(hass, at)
        await hass.async_block_till_done(wait_background_tasks=True)
        counts.append(len(sent))
        freezer.move_to(at + timedelta(hours=16))
        async_fire_time_changed(hass, at + timedelta(hours=16))
        await hass.async_block_till_done(wait_background_tasks=True)
    first = sent[0].data
    assert "ist lange offen" in first["title"] and first["message"].startswith("Seit 61 Tagen. Damit geht: ")
    assert first["message"].count("Gramm") >= 2
    # one tobacco on day 61 and 75, the other one on day 75
    assert counts == [1] * 5 + [2] * 9 + [3] * 2
    assert store.mixes == before


async def test_closed_and_gone_tobaccos_do_not_count(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    _opened(store, ids[0], 5)
    _opened(store, ids[1], -3)  # a date in the future
    _opened(store, ids[2], 40)
    store.set_owned([ids[2]], False)
    await hass.async_block_till_done()
    state = next(s for s in hass.states.async_all("sensor") if "longest_days" in s.attributes)
    assert [t["id"] for t in state.attributes["tobaccos"]] == [ids[0]]
