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
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import api
from .actions import async_setup_actions
from .const import DOMAIN, PANEL_URL_PATH, STATIC_URL
from .coordinator import MixmakerCoordinator
from .rest_watch import RestWatch
from .session_timer import SessionTimer
from .store import HookahStore
from .tags import TagWatch
from .visit_watch import VisitWatch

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
    store.clock = SessionTimer(hass, store)
    hass.data[DOMAIN] = store

    if not hass.data.get(_FLAG_API):
        api.async_register(hass)
        hass.data[_FLAG_API] = True
    # the panel is made of several modules: with the version in the address of all of them a browser never mixes
    # old and new ones after an update; the short address stays for what others may have noted
    base = f"{STATIC_URL}/{(await async_get_integration(hass, DOMAIN)).version}"
    if not hass.data.get(_FLAG_STATIC):
        folder = str(Path(__file__).parent / "frontend")
        await hass.http.async_register_static_paths(
            [StaticPathConfig(url, folder, cache_headers=False) for url in (base, STATIC_URL)]
        )
        hass.data[_FLAG_STATIC] = True

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="hookah-mixer-panel",
        frontend_url_path=PANEL_URL_PATH,
        module_url=f"{base}/hookah-mixer-panel.js",
        sidebar_title="Mixmaker",
        sidebar_icon="mdi:smoke",
        require_admin=True,
        config={"static_url": base},  # where the font and the QR libraries are
    )

    card = f"{base}/mixmaker-card.js"  # for dashboards
    frontend.add_extra_js_url(hass, card)
    entry.async_on_unload(lambda: frontend.remove_extra_js_url(hass, card))

    coordinator = MixmakerCoordinator(hass, entry, store)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start(entry)

    entry.async_on_unload(TagWatch(hass, store).async_begin())

    async def started(_hass: HomeAssistant) -> None:
        entry.async_on_unload(store.clock.async_begin())
        entry.async_on_unload(RestWatch(hass, store).async_begin())
        entry.async_on_unload(VisitWatch(hass, store).async_begin())

    entry.async_on_unload(async_at_started(hass, started))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the panel and forget the loaded data."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    hass.data.pop(DOMAIN, None)
    return True
