"""Actions for automations and scripts: generate a mix, save a mix, and the timers of a session."""

from __future__ import annotations

from functools import partial
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .engine import TEMPLATES, Tobacco, clean_wishes, list_of, say_mix
from .engine.larder import norm
from .larder_source import async_refresh
from .mixer_data import mixer_data
from .mixing import describe, label, make_mix, mix_of_the_day, start_shares, use_up_reasons, usual_total, wishes_for
from .session_notify import language
from .store import HookahStore
from .store.common import MAX_NAME, MAX_NOTE, mix_key

_GRAMS = vol.All(vol.Coerce(float), vol.Range(min=1, max=500))
_TEXT = vol.All(cv.string, vol.Length(min=1, max=150))

_LANGUAGE = {vol.Optional("language", default="auto"): vol.In(("auto", "de", "en"))}
SAY_SCHEMA = vol.Schema({vol.Optional("mix", default="day"): _TEXT, **_LANGUAGE})
GENERATE_SCHEMA = vol.Schema(
    {
        vol.Optional("tobacco"): _TEXT,
        vol.Optional("size", default=3): vol.All(vol.Coerce(int), vol.Range(min=2, max=4)),
        vol.Optional("template"): _TEXT,
        vol.Optional("grams"): _GRAMS,
        vol.Optional("save", default=False): cv.boolean,
        vol.Optional("use_up", default=False): cv.boolean,
        vol.Optional("without"): vol.All(cv.ensure_list, [_TEXT], vol.Length(max=40)),
        vol.Optional("wanted"): vol.All(cv.ensure_list, [_TEXT], vol.Length(max=40)),
        **_LANGUAGE,
    }
)
SAVE_SCHEMA = vol.Schema(
    {
        vol.Required("tobaccos"): vol.All(cv.ensure_list, [_TEXT], vol.Length(min=2, max=6)),
        vol.Optional("shares"): vol.All(cv.ensure_list, [vol.All(vol.Coerce(float), vol.Range(min=0, max=100))]),
        vol.Optional("grams"): _GRAMS,
        vol.Optional("name"): vol.All(cv.string, vol.Length(max=MAX_NAME)),
        vol.Optional("note"): vol.All(cv.string, vol.Length(max=MAX_NOTE)),
        vol.Optional("rating"): vol.All(vol.Coerce(int), vol.Range(min=0, max=5)),
        vol.Optional("favorite"): cv.boolean,
    }
)

START_SCHEMA = vol.Schema({vol.Optional("plan"): _TEXT, vol.Optional("mix"): _TEXT})
EXTEND_SCHEMA = vol.Schema({vol.Optional("minutes", default=5): vol.All(vol.Coerce(int), vol.Range(min=-60, max=60))})
# action -> what the timer does
SESSION_ACTIONS = {
    "pause_session": "pause",
    "resume_session": "resume",
    "skip_step": "skip",
    "confirm_step": "done",
    "extend_step": "extend",
    "end_session": "end",
}


def find_template(store: HookahStore, text: str) -> str:
    """The id of a recipe template: built in (by id), own (by id or name) or ``auto``."""
    if text == "auto" or text in {t.id for t in TEMPLATES}:
        return text
    wanted = " ".join(text.split()).casefold()
    for t in store.templates:
        if t["id"] == text or t["name"].casefold() == wanted:
            return t["id"]
    raise _error("unknown_template", template=text)


def _error(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders or None
    )


def find_tobacco(store: HookahStore, text: str) -> Tobacco:
    """A tobacco by its id, by brand and name, or by the name alone if only one has it."""
    tobaccos = store.tobaccos()
    wanted = norm(text)
    for t in tobaccos:
        if t.id == text or (wanted and norm(t.brand + t.name) == wanted):
            return t
    named = [t for t in tobaccos if wanted and norm(t.name) == wanted]
    if len(named) > 1:
        raise _error("ambiguous_tobacco", tobacco=text)
    if not named:
        raise _error("unknown_tobacco", tobacco=text)
    return named[0]


async def _allowed(hass: HomeAssistant, call: ServiceCall) -> HookahStore:
    """The store; like the dashboard only for administrators (and automations)."""
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.is_admin:
            raise Unauthorized(context=call.context)
    store = hass.data.get(DOMAIN)
    if store is None:
        raise _error("not_loaded")
    return store


def _language(hass: HomeAssistant, call: ServiceCall) -> str:
    return language(hass) if call.data["language"] == "auto" else call.data["language"]


async def _ready(hass: HomeAssistant, call: ServiceCall) -> HookahStore:
    """The store with a fresh stock."""
    store = await _allowed(hass, call)
    await async_refresh(hass, store)
    return store


def find_plan(store: HookahStore, text: str | None) -> dict[str, Any]:
    """A plan by its id or name; without one the plan the page shows first."""
    plans = store.plans()
    if text is None:
        chosen = (store.timer["default"], store.timer["last"])
        return next((p for pid in chosen for p in plans if p["id"] == pid), plans[0])
    wanted = " ".join(text.split()).casefold()
    names = {
        "coal-natural": ("natural coal", "naturkohle"),
        "coal-quick": ("quick-light coal", "schnellzünder"),
        "xkah-auto": ("xkah auto", "xkah classic", "xkah"),
    }
    for p in plans:
        if wanted in (p["id"], p["name"].casefold(), p["id"].replace("-", "_"), *names.get(p["id"], ())):
            return p
    if wanted in ("e-hmd", "e hmd"):
        return next(p for p in plans if p["id"] == "ehmd")
    raise _error("unknown_plan", plan=text)


def find_mix(store: HookahStore, text: str) -> dict[str, Any]:
    """A saved mix by its name, ``last`` for the last one or ``day`` for the mix of the day."""
    if text == "day":
        daily = mix_of_the_day(store, dt_util.now().date().isoformat())
        found = {"ids": daily["ids"], "shares": daily["shares"], "key": mix_key(daily["ids"])} if daily else None
    else:
        wanted = " ".join(text.split()).casefold()
        smoked = sorted((m for m in store.mixes.values() if m["mixed_ts"]), key=lambda m: m["mixed_ts"])
        named = [m for m in store.mixes.values() if m["name"] and m["name"].casefold() == wanted]
        entry = (smoked if text == "last" else named)[-1:]
        found = {k: entry[0][k] for k in ("ids", "shares")} if entry else None
        if found:
            found["key"] = next(k for k, m in store.mixes.items() if m is entry[0])
    if found is None:
        raise _error("unknown_mix", mix=text)
    return found


@callback
def async_setup_actions(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def generate(call: ServiceCall) -> ServiceResponse:
        store = await _ready(hass, call)
        start = find_tobacco(store, call.data["tobacco"]).id if "tobacco" in call.data else None
        template = find_template(store, call.data["template"]) if "template" in call.data else None
        without, wanted = call.data.get("without", []), call.data.get("wanted", [])
        for text in (*without, *wanted):
            if not clean_wishes([text]):
                raise _error("unknown_flavour", flavour=text)
        data = mixer_data(store)
        search = partial(
            make_mix,
            data,
            start_id=start,
            size=call.data["size"],
            template=template,
            use_up=call.data["use_up"],
            wishes=wishes_for(data, without, wanted=wanted),
        )
        mix, used = await hass.async_add_executor_job(search)
        used = next((t["name"] for t in store.templates if t["id"] == used), used)
        lang = _language(hass, call)
        if mix is None:
            return {"mix": None, "language": lang}
        ids, shares = [t.id for t in mix.tobaccos], list(mix.shares)
        store.add_recent(ids)
        grams = call.data.get("grams") or usual_total(store)
        if call.data["save"]:
            store.save_mix(ids, shares=shares, total_g=grams, made=True)
        result: dict[str, Any] = {**(describe(store, ids, shares, grams) or {}), "score": mix.score}
        if call.data["use_up"]:
            reasons = use_up_reasons(data, list(mix.tobaccos))
            result["use_up"] = [
                {"name": label(t), "reason": reasons[t.id][0].kind, "value": reasons[t.id][0].value}
                for t in mix.tobaccos
                if t.id in reasons
            ]
        text = list_of(result, lang) if result.get("tobaccos") else ""
        return {"mix": {**result, "template": used, "saved": call.data["save"], "text": text}, "language": lang}

    async def say(call: ServiceCall) -> ServiceResponse:
        store = await _ready(hass, call)
        wanted, lang = call.data["mix"], _language(hass, call)
        try:
            found = find_mix(store, wanted)
        except ServiceValidationError:
            if wanted not in ("day", "last"):
                raise
            found = None  # a spoken answer is better than an error
        saved = store.mixes.get(found["key"]) if found else None
        grams = (saved["total_g"] if saved and wanted != "day" else None) or usual_total(store)
        mix = describe(store, found["ids"], found["shares"], grams) if found else None
        return {"text": say_mix(mix, wanted, lang), "mix": mix, "language": lang}

    async def save(call: ServiceCall) -> ServiceResponse:
        store = await _ready(hass, call)
        chosen = [find_tobacco(store, text) for text in call.data["tobaccos"]]
        ids = [t.id for t in chosen]
        if len(set(ids)) != len(ids):
            raise _error("same_tobacco_twice")
        shares = call.data.get("shares")
        if shares is not None and (len(shares) != len(ids) or abs(sum(shares) - 100) > 0.5):
            raise _error("wrong_shares")
        known = store.mixes.get(mix_key(ids))
        if shares is None and (known is None or not known["shares"]):
            shares = start_shares(store, chosen)
        entry = store.save_mix(
            ids,
            shares=shares,
            total_g=call.data.get("grams") or (None if known else usual_total(store)),
            rating=call.data.get("rating"),
            favorite=call.data.get("favorite"),
            made=True,
            name=call.data.get("name"),
            note=call.data.get("note"),
        )
        return {
            "mix": {**(describe(store, entry["ids"], entry["shares"], entry["total_g"]) or {}), "name": entry["name"]}
        }

    hass.services.async_register(DOMAIN, "say_mix", say, schema=SAY_SCHEMA, supports_response=SupportsResponse.ONLY)
    hass.services.async_register(
        DOMAIN, "generate_mix", generate, schema=GENERATE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, "save_mix", save, schema=SAVE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )

    async def start(call: ServiceCall) -> None:
        store = await _allowed(hass, call)
        plan = find_plan(store, call.data.get("plan"))
        mix = find_mix(store, call.data["mix"]) if "mix" in call.data else None
        try:
            store.clock.start(plan, mix)
        except ValueError as err:
            raise _error("session_running") from err

    async def press(call: ServiceCall) -> None:
        store = await _allowed(hass, call)
        if not store.clock.do(SESSION_ACTIONS[call.service], call.data.get("minutes", 0)):
            raise _error("no_session" if store.session is None else "not_now")

    hass.services.async_register(DOMAIN, "start_session", start, schema=START_SCHEMA)
    for name in SESSION_ACTIONS:
        schema = EXTEND_SCHEMA if name == "extend_step" else vol.Schema({})
        hass.services.async_register(DOMAIN, name, press, schema=schema)
