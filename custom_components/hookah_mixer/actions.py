"""Actions for automations and scripts: generate a mix, save a mix."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .engine import TEMPLATES, Tobacco, build_mix, clean_wishes
from .engine.larder import norm
from .larder_source import async_refresh
from .mixing import describe, label, make_mix, use_up_reasons, usual_total, wishes_for
from .store import HookahStore
from .store.common import MAX_NAME, MAX_NOTE, mix_key

_GRAMS = vol.All(vol.Coerce(float), vol.Range(min=1, max=500))
_TEXT = vol.All(cv.string, vol.Length(min=1, max=150))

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


async def _ready(hass: HomeAssistant, call: ServiceCall) -> HookahStore:
    """The store with a fresh stock; like the dashboard only for administrators (and automations)."""
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.is_admin:
            raise Unauthorized(context=call.context)
    store = hass.data.get(DOMAIN)
    if store is None:
        raise _error("not_loaded")
    await async_refresh(hass, store)
    return store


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
        mix, used = make_mix(
            store,
            start_id=start,
            size=call.data["size"],
            template=template,
            use_up=call.data["use_up"],
            wishes=wishes_for(store, without, wanted=wanted),
        )
        used = next((t["name"] for t in store.templates if t["id"] == used), used)
        if mix is None:
            return {"mix": None}
        ids, shares = [t.id for t in mix.tobaccos], list(mix.shares)
        grams = call.data.get("grams") or usual_total(store)
        if call.data["save"]:
            store.save_mix(ids, shares=shares, total_g=grams, made=True)
        result: dict[str, Any] = {**(describe(store, ids, shares, grams) or {}), "score": mix.score}
        if call.data["use_up"]:
            reasons = use_up_reasons(store, list(mix.tobaccos))
            result["use_up"] = [
                {"name": label(t), "reason": reasons[t.id][0].kind, "value": reasons[t.id][0].value}
                for t in mix.tobaccos
                if t.id in reasons
            ]
        return {"mix": {**result, "template": used, "saved": call.data["save"]}}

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
            shares = list(build_mix(chosen).shares)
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

    hass.services.async_register(
        DOMAIN, "generate_mix", generate, schema=GENERATE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, "save_mix", save, schema=SAVE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
