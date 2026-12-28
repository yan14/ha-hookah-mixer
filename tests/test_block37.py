"""Block B37: in your own words, optional with AI Task (#119, made-up data and a made-up AI)."""

from __future__ import annotations

import pytest
import voluptuous as vol

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    Said,
    clean_answers,
    clean_line,
    from_words,
    hide_names,
    read_mood,
)
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, selector

from .test_block35 import shelf
from .test_ha import call, ready  # noqa: F401

SENTENCE = "Ich hätte so gern was Fruchtiges für Kim, mit dunklem Tabak, bloß bitte ohne Minze"


class FakeAi:
    """The action of AI Task as Home Assistant has it: answers what the test wants and keeps what it was asked."""

    schema = vol.Schema(
        {
            vol.Required("task_name"): cv.string,
            vol.Required("entity_id"): cv.entity_id,
            vol.Required("instructions"): cv.string,
            vol.Required("structure"): {
                str: {"description": str, "required": bool, "selector": selector.validate_selector}
            },
        }
    )

    def __init__(self) -> None:
        self.answer: object = {}
        self.asked: list = []

    async def run(self, service) -> dict:
        self.asked.append(service.data["instructions"])
        if isinstance(self.answer, Exception):
            raise self.answer
        return {"conversation_id": "1", "data": self.answer}


@pytest.fixture
async def ai(hass, ready) -> FakeAi:  # noqa: F811
    fake = FakeAi()
    hass.services.async_register(
        "ai_task", "generate_data", fake.run, schema=FakeAi.schema, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set("ai_task.house", "unknown", {"friendly_name": "House model", "supported_features": 3})
    hass.states.async_set("ai_task.pictures", "unknown", {"supported_features": 4})  # cannot write
    hass.states.async_set("ai_task.gone", "unavailable", {"supported_features": 1})
    return fake


def test_names_are_hidden() -> None:
    names = {"a": "Kim", "b": "Anna Lena", "c": "Anna", "d": " "}
    text, found = hide_names("kim und Anna  Lena mögen Annas Mix, Kims auch, aber Kimchi nicht", names)
    assert "Kimchi" in text and set(found) == {"a", "b", "c"}
    assert not any(n in text.replace("Kimchi", "").casefold() for n in ("kim", "anna", "lena"))
    assert hide_names("nothing here", names) == ("nothing here", [])


def test_what_the_word_lists_know_becomes_answers() -> None:
    def said(text: str) -> Said:
        words, unknown = read_mood(text)
        assert not unknown, text
        return from_words(words)

    one = said("frisch und fruchtig mit Mango, ohne Nuss, leicht")
    assert (one.ice, one.directions, one.wanted, one.strength) == ("touch", ("fruity",), ("mango",), "light")
    assert one.unwanted and one.any
    assert said("eiskalt mit Mango").ice == "cold" and said("nicht frisch").ice == "none"
    assert said("nicht süß").left and not said("nicht süß").any  # there is no question for this


def test_the_answer_of_an_ai_is_not_trusted() -> None:
    good = clean_answers(
        {
            "leaf": ["dark", "virginia", "honey"],
            "first_leaf_percent": 62.4,
            "strength": "Strong",
            "cooling": "none",
            "directions": ["fruity", "berry", "sweet", "candy"],
            "wanted_flavours": "Raspberry, grape, unicorn, fam:citrus",
            "unwanted_flavours": ["mint", "grape", 7],
        }
    )
    assert good.leaf == {"dark": 60.0, "virginia": 40.0} and good.strength == "strong" and good.ice == "none"
    assert good.directions == ("fruity", "berry", "sweet")
    assert good.wanted == ("raspberry",) and set(good.unwanted) == {"mint", "grape"}
    nonsense = {
        "leaf": "moon",
        "first_leaf_percent": float("nan"),
        "strength": "any",
        "cooling": ["cold"],
        "directions": {"a": 1},
        "wanted_flavours": "<script>, drop table",
        "ids": ["x"],
    }
    for bad in (nonsense, None, "text", ["dark"], 5, {}):
        assert not clean_answers(bad).any, bad
    half = clean_answers({"leaf": ["dark", "virginia"], "first_leaf_percent": True})
    assert half.leaf == {"dark": 50.0, "virginia": 50.0}

    assert clean_line({"answer": " „**Roter\nMond**“ "}, 60) == "Roter Mond"
    assert clean_line("<b>x</b>\u202e", 60) == "bx/b" and clean_line(7, 60) == clean_line(None, 60) == ""
    long = clean_line("Wort " * 100, 60)
    assert len(long) <= 60 and long.endswith("Wort…")


async def test_off_until_it_is_switched_on(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    assert (await call(client, "state"))["result"]["ai"] == {"entities": [], "on": ""}
    assert not (await call(client, "set_ai", entity_id="ai_task.house"))["success"]
    assert (await call(client, "say", text=SENTENCE))["result"] == {"answers": None, "error": "off"}


async def test_a_sentence_becomes_answers(hass, hass_ws_client, ai) -> None:
    store, _ids = await shelf(hass)
    store.save_guest(None, "Kim", ["cherry"], ["mango"])
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]["ai"]
    assert state == {"entities": [{"id": "ai_task.house", "name": "House model"}], "on": ""}
    assert (await call(client, "say", text=SENTENCE))["result"]["error"] == "off" and not ai.asked
    assert (await call(client, "set_ai", entity_id="ai_task.house"))["result"]["on"] == "ai_task.house"

    ai.answer = {"leaf": ["dark"], "directions": ["fruity"], "unwanted_flavours": "mint", "strength": "any"}
    result = (await call(client, "say", text=SENTENCE))["result"]
    assert result["answers"] == {
        "leaf": {"dark": 100.0},
        "strength": "",
        "ice": "",
        "directions": ["fruity"],
        "wanted": [],
        "unwanted": ["mint"],
    }
    assert result["guests"] == [store.guests[0]["id"]] and result["ai"] is True
    sent = ai.asked[-1]
    assert "Person 1" in sent and "Kim" not in sent and "Minze" in sent
    assert "Nordlicht" not in sent and "Pfirsich" not in sent  # nothing about the shelf

    # what Mixmaker understands by itself is not sent
    asked = len(ai.asked)
    own = (await call(client, "say", text="fruchtig mit Mango ohne Minze"))["result"]
    assert own["ai"] is False and own["answers"]["wanted"] == ["mango"] and len(ai.asked) == asked

    for broken in (HomeAssistantError("secret text"), None, {"strength": "any"}):
        ai.answer = broken
        result = (await call(client, "say", text=SENTENCE))["result"]
        assert result["answers"] is None
    assert not store.mixes
    assert (await call(client, "set_ai", entity_id=""))["result"]["on"] == ""


async def test_describe_and_name(hass, hass_ws_client, ai, caplog) -> None:
    store, ids = await shelf(hass)
    two = [ids["Mango hell"], ids["Himbeere dunkel"]]
    store.set_opinion(two[0], {"taste": 2, "tolerate": 2, "note": "Kopfweh"})
    store.save_mix(two, name="Geheim", note="Privates", rating=3)
    store.set_ai("ai_task.house")
    client = await hass_ws_client(hass)
    ai.answer = {"answer": "Fruchtig und\nrund."}
    msg = {"ids": two, "shares": [60, 40], "language": "de"}
    assert (await call(client, "ai_mix", kind="text", **msg))["result"] == {"text": "Fruchtig und rund."}
    sent = ai.asked[-1]
    assert "60 % Nordlicht Mango hell (mango)" in sent and "German" in sent
    assert not any(x in sent for x in ("Kopfweh", "Geheim", "Privates", "Traube"))
    ai.answer = {"answer": '"Roter Mond"'}
    assert (await call(client, "ai_mix", kind="name", **msg))["result"]["text"] == "Roter Mond"
    assert store.mixes["|".join(sorted(two))]["name"] == "Geheim"  # an idea is only shown
    ai.answer = HomeAssistantError("the text itself")
    assert (await call(client, "ai_mix", kind="name", **msg))["result"] == {"text": "", "error": "failed"}
    assert "the text itself" not in "".join(r.message for r in caplog.records if DOMAIN in r.name)
    assert not (await call(client, "ai_mix", kind="name", ids=two, shares=[100]))["success"]
    assert not (await call(client, "ai_mix", kind="poem", **msg))["success"]


async def test_a_backup_does_not_switch_it_on(hass, ai) -> None:
    store, _ids = await shelf(hass)
    store.set_ai("ai_task.house")
    data = store.user_data()
    store.set_ai("")
    store.restore(store.clean_user_data(data))
    assert store.ai_entity == ""
