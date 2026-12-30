"""Read the stock from Larder through its public action ``larder.get_stock``.

Nothing of Larder is imported. If Larder is missing or the action fails, the Mixmaker simply
falls back to its own shelf. Reading happens on its own; packs are only opened or taken out (public
actions ``larder.mark_opened``, ``larder.take`` and ``larder.undo``) when the user asks for it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
import time
from typing import Any

import voluptuous as vol

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import SIGNAL_STOCK
from .engine import (
    Booking,
    LarderItem,
    norm_ean,
    pack_grams,
    parse_history,
    parse_stock,
    stock_features,
    valid_ean,
)

_LOGGER = logging.getLogger(__name__)

LARDER_DOMAIN = "larder"
SERVICE = "get_stock"
SERVICE_HISTORY = "get_history"
MAX_HISTORY = 10000  # the most Larder gives at once
HISTORY_SECONDS = 600.0
CACHE_SECONDS = 20.0
OWN_UNDO = "own:"  # bookings of the own packs, see ``store.own_packs``


@dataclass
class LarderSnapshot:
    """What Larder answered last."""

    ok: bool = False
    installed: bool = True
    items: list[LarderItem] = field(default_factory=list)
    fetched: float = 0.0
    features: frozenset[str] = frozenset()  # see engine.larder.stock_features
    history: list[Booking] = field(default_factory=list)  # what was taken out (7.16), newest first
    history_fetched: float = 0.0


async def async_read_larder(hass: HomeAssistant) -> LarderSnapshot:
    """Ask Larder for its stock; ``ok`` is False if that is not possible."""
    if not hass.services.has_service(LARDER_DOMAIN, SERVICE):
        installed = bool(hass.config_entries.async_entries(LARDER_DOMAIN))
        return LarderSnapshot(installed=installed, fetched=time.monotonic())
    try:
        response = await hass.services.async_call(LARDER_DOMAIN, SERVICE, {}, blocking=True, return_response=True)
    except HomeAssistantError as err:
        _LOGGER.debug("Larder stock not available: %s", err)
        return LarderSnapshot(fetched=time.monotonic())
    return LarderSnapshot(
        ok=True, items=parse_stock(response), fetched=time.monotonic(), features=stock_features(response)
    )


async def _async_history(hass: HomeAssistant, now: LarderSnapshot, before: LarderSnapshot | None) -> None:
    """Fill in what was taken out: read again after a change and from time to time."""
    if not now.ok or "history" not in now.features:
        return
    if (
        before is not None
        and before.history_fetched
        and before.items == now.items
        and now.fetched - before.history_fetched < HISTORY_SECONDS
    ):
        now.history, now.history_fetched = before.history, before.history_fetched
        return
    try:
        response = await hass.services.async_call(
            LARDER_DOMAIN, SERVICE_HISTORY, {"limit": MAX_HISTORY}, blocking=True, return_response=True
        )
    except (HomeAssistantError, vol.Invalid) as err:
        _LOGGER.debug("Larder history not available: %s", err)
        now.history = before.history if before is not None else []
        return
    now.history, now.history_fetched = parse_history(response), now.fetched


async def async_refresh(hass: HomeAssistant, store, *, force: bool = False) -> None:
    """Update ``store.larder`` (at most every few seconds unless ``force``)."""
    if not store.use_larder:
        store.larder = None
        return
    if (
        not force
        and store.larder is not None
        and store.larder.ok
        and time.monotonic() - store.larder.fetched < CACHE_SECONDS
    ):
        return
    before = store.larder
    snapshot = await async_read_larder(hass)
    await _async_history(hass, snapshot, before)
    store.larder = snapshot
    store.learn_eans()
    store.learn_names()
    store.track_stock()
    store.notify()
    if before is not None and (before.ok, before.items) != (store.larder.ok, store.larder.items):
        async_dispatcher_send(hass, SIGNAL_STOCK)  # open dashboards reload


class LarderActionError(HomeAssistantError):
    """Larder refused; the text is what Larder said."""


async def _call(
    hass: HomeAssistant, store, service: str, data: dict[str, Any], context: Context | None, answer: bool
) -> Any:
    store.booking += 1  # events that arrive meanwhile are our own doing
    try:
        return await hass.services.async_call(
            LARDER_DOMAIN, service, data, blocking=True, context=context, return_response=answer
        )
    except (HomeAssistantError, vol.Invalid) as err:  # Invalid: an older Larder does not know a field
        raise LarderActionError(str(err)) from err
    finally:
        store.booking -= 1


def _names(line: LarderItem) -> list[str]:
    return [f"{line.brand} {line.product}".strip(), line.product] if line.brand else [line.product]


async def _take(
    hass: HomeAssistant, store, line: LarderItem, amount: dict[str, Any], context: Context | None, answer: bool
) -> Any:
    """Take from the pack Larder told us about (the opened one first); older versions: by name.

    The pack is exact, a name is not: two brands may have a flavour of the same name.
    """
    device = next((c.device_id for _, c in line.containers(store.selected_places()) if c.device_id), None)
    if device:
        return await _call(hass, store, "take", {"device_id": device, **amount, "outcome": "eaten"}, context, answer)
    error: LarderActionError | None = None
    for name in _names(line):
        try:
            return await _call(hass, store, "take", {"product": name, **amount, "outcome": "eaten"}, context, answer)
        except LarderActionError as err:
            error = err
    raise error or LarderActionError("not in stock")


def _own_ids(store, line: LarderItem) -> list[str]:
    """The own packs of this line in the chosen places, the one to use first in front."""
    return [c.device_id for _, c in line.containers(store.selected_places())]


async def async_take_pack(hass: HomeAssistant, store, line: LarderItem, context: Context | None = None) -> None:
    """One pack is used up."""
    if not store.larder_active():
        pack = store.own_pack(_own_ids(store, line)[0])
        store.own_take([pack["id"]], pack["grams"])
        return
    await _take(hass, store, line, {"amount": 1}, context, False)


async def async_take_grams(
    hass: HomeAssistant,
    store,
    line: LarderItem,
    grams: float,
    context: Context | None = None,
    *,
    note: str = "",
    strict: bool = False,
) -> tuple[dict[str, float], str]:
    """Deduct grams (Larder 7.15); returns what was taken and what was short, and the id to undo it (7.16)."""
    if not store.larder_active():
        try:
            return store.own_take(_own_ids(store, line), grams, note, strict)
        except ValueError as err:
            raise LarderActionError(str(err)) from err
    data: dict[str, Any] = {"grams": grams}
    if note and store.larder_can("note"):
        data["note"] = note
    if strict and store.larder_can("strict"):
        data["strict"] = True
    answer = await _take(hass, store, line, data, context, True)
    answer = answer if isinstance(answer, dict) else {}
    done = {"taken": float(answer.get("grams") or 0), "short": float(answer.get("short") or 0)}
    return done, str(answer.get("undo_id") or "")


async def async_undo(hass: HomeAssistant, store, undo_id: str, context: Context | None = None) -> None:
    """Take a booking back (Larder 7.16); refused when the pack was changed since."""
    if undo_id.startswith(OWN_UNDO):
        try:
            store.own_undo(undo_id)
        except LookupError as err:
            raise LarderActionError(str(err)) from err
        return
    await _call(hass, store, "undo", {"undo_id": undo_id}, context, True)


async def async_open_pack(
    hass: HomeAssistant, store, line: LarderItem, context: Context | None = None
) -> dict[str, Any]:
    """Mark the closed pack that runs out first as opened; ``already_open`` if one is open."""
    if not store.larder_active():
        return {"already_open": not store.own_open(_own_ids(store, line))}
    devices = [c.device_id for _, c in line.containers(store.selected_places()) if c.device_id]
    data: dict[str, Any] = {"product": line.product, **({"device_id": devices} if devices else {})}
    answer = await _call(hass, store, "mark_opened", data, context, True)
    return answer if isinstance(answer, dict) else {}


async def async_shopping_list(
    hass: HomeAssistant, store, product: str, brand: str, context: Context | None = None
) -> dict[str, Any]:
    """Put a product on the list Larder chooses for it (Larder 7.17); an open entry is not doubled."""
    data = {"product": product, "leisure": True, **({"brand": brand[:60]} if brand else {})}
    answer = await _call(hass, store, "add_to_shopping_list", data, context, True)
    return answer if isinstance(answer, dict) else {}


async def async_barcodes(hass: HomeAssistant, store, context: Context | None = None) -> list[dict[str, Any]]:
    """The barcode list of Larder (7.31), also with products that are used up."""
    answer = await _call(hass, store, "get_barcodes", {}, context, True)
    rows = answer.get("barcodes") if isinstance(answer, dict) else None
    out = []
    for row in rows if isinstance(rows, list) else ():
        if isinstance(row, dict) and valid_ean(row.get("ean")) and str(row.get("name") or "").strip():
            aromas = row.get("aromas")
            out.append(
                {
                    "ean": norm_ean(row["ean"]),
                    "brand": str(row.get("brand") or "").strip()[:60],
                    "name": str(row["name"]).strip()[:80],
                    "pack_grams": pack_grams(row.get("pack_grams")),
                    "aromas": [str(a).strip()[:80] for a in aromas if a][:30] if isinstance(aromas, list) else [],
                }
            )
    return out


async def async_todo_add(hass: HomeAssistant, entity_id: str, item: str, context: Context | None = None) -> bool:
    """Put a line on a to-do list of Home Assistant; ``False`` when it is open there already."""
    try:
        answer = await hass.services.async_call(
            "todo",
            "get_items",
            {"entity_id": entity_id, "status": "needs_action"},
            blocking=True,
            context=context,
            return_response=True,
        )
        items = ((answer or {}).get(entity_id) or {}).get("items") or []
        if any(str(i.get("summary") or "").strip().casefold() == item.casefold() for i in items):
            return False
        await hass.services.async_call(
            "todo", "add_item", {"entity_id": entity_id, "item": item}, blocking=True, context=context
        )
    except (HomeAssistantError, vol.Invalid) as err:
        raise LarderActionError(str(err)) from err
    return True
