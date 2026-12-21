"""Read the stock from Larder through its public action ``larder.get_stock``.

Nothing of Larder is imported. If Larder is missing or the action fails, the Mixmaker simply
falls back to its own shelf. Reading only, nothing is ever taken out of Larder.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
import time

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .engine import LarderItem, parse_stock

_LOGGER = logging.getLogger(__name__)

LARDER_DOMAIN = "larder"
SERVICE = "get_stock"
CACHE_SECONDS = 20.0


@dataclass
class LarderSnapshot:
    """What Larder answered last."""

    ok: bool = False
    items: list[LarderItem] = field(default_factory=list)
    fetched: float = 0.0


async def async_read_larder(hass: HomeAssistant) -> LarderSnapshot:
    """Ask Larder for its stock; ``ok`` is False if that is not possible."""
    if not hass.services.has_service(LARDER_DOMAIN, SERVICE):
        return LarderSnapshot(fetched=time.monotonic())
    try:
        response = await hass.services.async_call(LARDER_DOMAIN, SERVICE, {}, blocking=True, return_response=True)
    except HomeAssistantError as err:
        _LOGGER.debug("Larder stock not available: %s", err)
        return LarderSnapshot(fetched=time.monotonic())
    return LarderSnapshot(ok=True, items=parse_stock(response), fetched=time.monotonic())


async def async_refresh(hass: HomeAssistant, store, *, force: bool = False) -> None:
    """Update ``store.larder`` (at most every few seconds unless ``force``)."""
    if not store.use_larder:
        store.larder = None
        return
    if not force and store.larder is not None and time.monotonic() - store.larder.fetched < CACHE_SECONDS:
        return
    store.larder = await async_read_larder(hass)
    store.track_stock()
