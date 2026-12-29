"""Move part of a pack into a tin of Larder, for the travel bag for example (Larder 7.40).

Nothing is used up: it is less in the pack and more in the tin. Which tins there are, their NFC tags and what a scan
shows is up to Larder; only its public actions are used.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from .engine import LarderItem
from .larder_source import LARDER_DOMAIN, SERVICE, LarderActionError, _call, async_refresh
from .store import HookahStore


def can_move(store: HookahStore) -> bool:
    """Larder can do both: move a part, and name the empty tins."""
    return store.larder_can("transfer") and store.larder_can("empty")


def _name(hass: HomeAssistant, device_id: str) -> str:
    device = dr.async_get(hass).async_get(device_id)
    return str((device.name_by_user or device.name) if device else "") or ""


def _where(area: str, compartment: str) -> str:
    return ", ".join(x for x in (area, compartment) if x)


def _packs(store: HookahStore, tobacco_id: str) -> list[dict[str, Any]]:
    """Every pack and tin of this tobacco with a known amount, the one to take from first."""
    lines: list[LarderItem] = store.lines_of(tobacco_id)
    found = [(area, c) for line in lines for area, c in line.containers() if c.device_id and c.grams]
    found.sort(key=lambda x: (not x[1].opened, x[1].is_tin))
    return [
        {
            "device_id": c.device_id,
            "place": _where(area.name, c.compartment),
            "opened": c.opened,
            "tin": c.is_tin,
            "grams": c.grams,
        }
        for area, c in found
    ]


async def async_choice(hass: HomeAssistant, store: HookahStore, tobacco_id: str) -> dict[str, Any]:
    """From where, and into which tins: those that hold this tobacco already, then the empty ones."""
    packs = _packs(store, tobacco_id)
    for pack in packs:
        pack["name"] = _name(hass, pack["device_id"]) if pack["tin"] else ""
    held = {p["device_id"]: p for p in packs if p["tin"]}
    targets = [{**{k: p[k] for k in ("device_id", "name", "place")}, "holds": p["grams"]} for p in held.values()]
    try:
        answer = await hass.services.async_call(
            LARDER_DOMAIN, SERVICE, {"empty": True}, blocking=True, return_response=True
        )
    except (HomeAssistantError, vol.Invalid) as err:
        raise LarderActionError(str(err)) from err
    empty = answer.get("empty") if isinstance(answer, dict) else None
    for tin in empty if isinstance(empty, list) else ():
        if isinstance(tin, dict) and tin.get("device_id") and tin["device_id"] not in held:
            place = _where(str(tin.get("area") or ""), str(tin.get("compartment") or ""))
            targets.append(
                {"device_id": str(tin["device_id"]), "name": str(tin.get("name") or ""), "place": place, "holds": 0}
            )
    return {"sources": packs, "targets": targets}


async def async_move(
    hass: HomeAssistant, store: HookahStore, tobacco_id: str, source: str, target: str, grams: float, context: Context
) -> dict[str, Any]:
    """Move so many grams. All of it or nothing; ``LarderActionError`` says why Larder refused."""
    if source not in {p["device_id"] for p in _packs(store, tobacco_id)}:
        raise LarderActionError("not in stock in Larder")
    product = next(
        line.product for line in store.lines_of(tobacco_id) if any(c.device_id == source for _, c in line.containers())
    )
    data = {"source": source, "target": target, "amount": grams}
    answer = await _call(hass, store, "transfer", data, context, True)
    answer = answer if isinstance(answer, dict) else {}
    undo_id = str(answer.get("undo_id") or "")
    store.note_moved(tobacco_id, undo_id)
    store.remember_tin(product, tobacco_id)
    await async_refresh(hass, store, force=True)
    into = answer.get("target") if isinstance(answer.get("target"), dict) else {}
    return {
        "grams": float(answer.get("amount") or grams),
        "holds": float(into.get("amount") or 0),
        "undo_id": undo_id if store.larder_can("undo") else "",
    }


async def async_move_back(
    hass: HomeAssistant, store: HookahStore, tobacco_id: str, undo_id: str, context: Context
) -> None:
    """Take it back; refused when one of the two was changed since."""
    if undo_id not in store.moved_ids:
        raise LarderActionError("nothing to undo")
    await _call(hass, store, "undo", {"undo_id": undo_id}, context, True)
    store.note_moved(tobacco_id, undo_id)
    await async_refresh(hass, store, force=True)
