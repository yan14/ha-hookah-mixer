"""Says what is due: on phones, on speakers and wherever Home Assistant has a notify entity or action.

A target that is missing or fails never stops the timers; the dashboard shows what went wrong.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .engine.session import TEXTS

PHONE = "notify.mobile_app_"
TIMEOUT = 20
PAGE = "/hookah-mixer?page=timer"
TAG = "mixmaker_timer"
_NO_TARGET = ("send_message", "notify")  # the action for the entities; "notify" is just the first of the others
_SPEAKERS = ("alexa", "echo", "sonos", "google", "speak", "sprechen", "announce", "durchsage")


def language(hass: HomeAssistant) -> str:
    """German or English."""
    return "de" if str(hass.config.language or "").startswith("de") else "en"


def choices(hass: HomeAssistant) -> dict[str, list[dict[str, Any]]]:
    """Everything that could be told, for the settings."""

    def entities(domain: str) -> list[dict[str, Any]]:
        found = [{"id": s.entity_id, "name": s.name} for s in hass.states.async_all(domain)]
        return sorted(found, key=lambda e: e["name"].casefold())

    actions = sorted(hass.services.async_services_for_domain("notify"))
    return {
        "entity": [{**e, "speaker": _speaks(e["id"], e["name"])} for e in entities("notify")],
        "action": [
            {"id": f"notify.{a}", "name": a.replace("_", " "), "speaker": _speaks(a, "")}
            for a in actions
            if a not in _NO_TARGET
        ],
        "player": entities("media_player"),
        "tts": entities("tts"),
        "timer": entities("timer"),
    }


def _speaks(entity_id: str, name: str) -> bool:
    """A first guess, the user can change it."""
    text = f"{entity_id} {name}".casefold()
    return not entity_id.startswith("mobile_app_") and any(word in text for word in _SPEAKERS)


def is_quiet(quiet: Mapping[str, str] | None) -> bool:
    """Are these the hours in which speakers say nothing?"""
    if not quiet:
        return False
    now = dt_util.now().strftime("%H:%M")
    if quiet["from"] < quiet["to"]:
        return quiet["from"] <= now < quiet["to"]
    return now >= quiet["from"] or now < quiet["to"]


def _buttons(lang: str, sid: str, waiting: str) -> list[dict[str, str]]:
    words = TEXTS[lang]
    found = [("DONE", words["do_next" if waiting == "over" else "do_done"])] if waiting else []
    found += [("MORE", words["do_more"]), ("END", words["do_end"])]
    return [{"action": f"MIXMAKER_{what}_{sid}", "title": title} for what, title in found]


async def _send(
    hass: HomeAssistant, target: Mapping[str, Any], text: str, sid: str, waiting: str, page: str, tag: str
) -> None:
    kind, tid = target["kind"], target["id"]
    if kind == "action":
        name = tid.removeprefix("notify.")
        data: dict[str, Any] = {"message": text, "title": "Mixmaker"}
        if tid.startswith(PHONE):
            data["data"] = {
                "tag": tag,
                "ttl": 0,
                "priority": "high",
                "url": page,  # a tap opens the timer: iPhone, Android
                "clickAction": page,
                **({"push": {"interruption-level": "time-sensitive"}} if tag == TAG else {}),
                **({"actions": _buttons(language(hass), sid, waiting)} if sid else {}),
            }
        if not hass.services.has_service("notify", name):
            raise HomeAssistantError("missing")
        await hass.services.async_call("notify", name, data, blocking=True)
        return
    for entity in (tid, target["tts"]) if kind == "tts" else (tid,):
        state = hass.states.get(entity)
        if state is None or state.state == "unavailable":
            raise HomeAssistantError("missing" if state is None else "unavailable")
    if kind == "entity":
        data = {"entity_id": tid, "message": text}
        await hass.services.async_call("notify", "send_message", data, blocking=True)
    else:
        data = {"entity_id": target["tts"], "media_player_entity_id": tid, "message": text}
        await hass.services.async_call("tts", "speak", data, blocking=True)


async def async_tell(
    hass: HomeAssistant,
    targets: list[dict[str, Any]],
    text: str,
    sid: str = "",
    waiting: str = "",
    *,
    page: str = PAGE,
    tag: str = TAG,
) -> dict[str, str]:
    """Tell all targets at the same time; what went wrong per target.

    ``waiting``: the step that waits for "Done", if one does. ``page`` opens with a tap, ``tag`` replaces an older message.
    """

    async def one(target: dict[str, Any]) -> str:
        try:
            async with asyncio.timeout(TIMEOUT):
                await _send(hass, target, text, sid, waiting, page, tag)
        except TimeoutError:
            return "timeout"
        except (HomeAssistantError, vol.Invalid) as err:
            return str(err)[:200] or type(err).__name__
        except Exception as err:  # noqa: BLE001  # any integration can be behind a target
            return f"{type(err).__name__}: {err}"[:200]
        return ""

    answers = await asyncio.gather(*(one(t) for t in targets))
    return {t["id"]: answer for t, answer in zip(targets, answers, strict=True) if answer}
