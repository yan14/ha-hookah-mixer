"""Config flow for Hookah Mixer."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN


class HookahMixerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single-step flow: nothing to configure yet, one entry only."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create the entry after a confirmation."""
        if user_input is not None:
            return self.async_create_entry(title="Hookah Mixer", data={})
        return self.async_show_form(step_id="user")
