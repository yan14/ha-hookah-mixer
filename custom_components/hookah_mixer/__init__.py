"""Hookah Mixer: mix suggestions and gram calculation for hookah tobacco.

The mixing logic lives in the pure-Python ``engine`` package (no Home Assistant
imports), so it can be tested on its own. The dashboard is a sidebar panel
(``frontend/``) that talks to ``api.py`` over the WebSocket; sensors and actions open
the Mixmaker for automations.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import api
from .actions import async_setup_actions
from .const import DOMAIN, PANEL_URL_PATH, STATIC_URL
from .coordinator import MixmakerCoordinator
from .store import HookahStore

_FLAG_STATIC = f"{DOMAIN}_static"
_FLAG_API = f"{DOMAIN}_api"
PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions."""
    async_setup_actions(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load the data, register the commands and add the panel to the sidebar."""
    store = HookahStore(hass)
    await store.async_load(hass)
    hass.data[DOMAIN] = store

    if not hass.data.get(_FLAG_API):
        api.async_register(hass)
        hass.data[_FLAG_API] = True
    if not hass.data.get(_FLAG_STATIC):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), cache_headers=False)]
        )
        hass.data[_FLAG_STATIC] = True

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="hookah-mixer-panel",
        frontend_url_path=PANEL_URL_PATH,
        module_url=f"{STATIC_URL}/hookah-mixer-panel.js",
        sidebar_title="Mixmaker",
        sidebar_icon="mdi:smoke",
        require_admin=True,
        config={"static_url": STATIC_URL},  # where the font is
    )

    # the card for dashboards; the version makes browsers fetch a new one after an update
    card = f"{STATIC_URL}/mixmaker-card.js?v={(await async_get_integration(hass, DOMAIN)).version}"
    frontend.add_extra_js_url(hass, card)
    entry.async_on_unload(lambda: frontend.remove_extra_js_url(hass, card))

    coordinator = MixmakerCoordinator(hass, entry, store)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start(entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the panel and forget the loaded data."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    hass.data.pop(DOMAIN, None)
    return True
