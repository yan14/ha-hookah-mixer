"""Hookah Mixer: mix suggestions and gram calculation for hookah tobacco.

The mixing logic lives in the pure-Python ``engine`` package (no Home Assistant
imports), so it can be tested on its own. Linking to the Larder stock follows in a
later release.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Hookah Mixer from a config entry."""
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return True
