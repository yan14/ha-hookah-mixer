"""Optional: AI Task of Home Assistant reads a whole sentence, describes a mix or finds a name for it.

Off until the user picks an entity. Nothing about guests, notes or tolerability is ever sent.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .engine import Said, Tobacco, answers_task, clean_answers, clean_line, from_words, hide_names, mix_task, read_mood
from .store import HookahStore

_LOGGER = logging.getLogger(__name__)

AI_DOMAIN = "ai_task"
SERVICE = "generate_data"
CAN_GENERATE = 1  # AITaskEntityFeature.GENERATE_DATA
TIMEOUT = 90  # a local model may take a while
LIMITS = {"text": 300, "name": 60}


class AiError(Exception):
    """The AI did not answer, or not with anything that can be used."""


def ai_entities(hass: HomeAssistant) -> list[dict[str, str]]:
    """The AI Task entities that can be asked."""
    if not hass.services.has_service(AI_DOMAIN, SERVICE):
        return []
    found = [
        {"id": s.entity_id, "name": s.name}
        for s in hass.states.async_all(AI_DOMAIN)
        if s.state != "unavailable" and int(s.attributes.get("supported_features") or 0) & CAN_GENERATE
    ]
    return sorted(found, key=lambda x: (x["name"].casefold(), x["id"]))


def ai_state(hass: HomeAssistant, store: HookahStore) -> dict[str, Any]:
    """For the panel: what there is, and which one was switched on."""
    entities = ai_entities(hass)
    return {"entities": entities, "on": store.ai_entity if any(e["id"] == store.ai_entity for e in entities) else ""}


async def _ask(
    hass: HomeAssistant, store: HookahStore, task: tuple[str, dict[str, Any]], context: Context | None
) -> Any:
    if not (entity := ai_state(hass, store)["on"]):
        raise AiError("off")
    instructions, form = task
    try:
        async with asyncio.timeout(TIMEOUT):
            answer = await hass.services.async_call(
                AI_DOMAIN,
                SERVICE,
                {"task_name": "Mixmaker", "entity_id": entity, "instructions": instructions, "structure": form},
                blocking=True,
                context=context,
                return_response=True,
            )
    except (HomeAssistantError, vol.Invalid, TimeoutError) as err:
        # the text itself is not logged
        _LOGGER.warning("%s did not answer: %s", entity, type(err).__name__)
        raise AiError("failed") from err
    return (answer or {}).get("data")


def _names(store: HookahStore) -> dict[str, str]:
    return {g["id"]: g["name"] for g in store.guests}


async def read_text(
    hass: HomeAssistant, store: HookahStore, text: str, context: Context | None = None
) -> tuple[Said, list[str], bool]:
    """The answers in a text, the guests named in it, and whether the AI was needed.

    What the word lists understand completely is not sent at all.
    """
    if not ai_state(hass, store)["on"]:
        raise AiError("off")
    hidden, guests = hide_names(text, _names(store))
    words, unknown = read_mood(text)
    if words and not unknown and (said := from_words(words)).any and not said.left:
        return said, guests, False
    return clean_answers(await _ask(hass, store, answers_task(hidden), context)), guests, True


async def write_text(
    hass: HomeAssistant,
    store: HookahStore,
    kind: str,
    tobaccos: Sequence[Tobacco],
    shares: Sequence[float],
    language: str,
    context: Context | None = None,
) -> str:
    """A short description of a mix (``text``) or an idea for its name (``name``)."""
    instructions, form = mix_task(kind, tobaccos, shares, language)
    hidden, _guests = hide_names(instructions, _names(store))
    if text := clean_line(await _ask(hass, store, (hidden, form), context), LIMITS[kind]):
        return text
    raise AiError("empty")
