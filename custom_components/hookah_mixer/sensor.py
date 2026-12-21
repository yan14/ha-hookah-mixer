"""Sensors: the last mix, the mix of the day and the tobaccos that are almost empty."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MixmakerCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors."""
    coordinator: MixmakerCoordinator = entry.runtime_data
    async_add_entities(
        [
            MixSensor(coordinator, "last_mix"),
            MixSensor(coordinator, "mix_of_the_day"),
            AlmostEmptySensor(coordinator, "almost_empty"),
        ]
    )


class _Base(CoordinatorEntity[MixmakerCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MixmakerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, DOMAIN)}, name="Mixmaker", entry_type=DeviceEntryType.SERVICE
        )

    @property
    def _value(self) -> Any:
        return (self.coordinator.data or {}).get(self._key)


class MixSensor(_Base):
    """A mix: its name or its tobaccos as the state, shares and grams as attributes."""

    _unrecorded_attributes = frozenset({"tobaccos"})

    @property
    def native_value(self) -> str | None:
        """The name of the mix, else the tobaccos."""
        mix = self._value
        if not mix:
            return None
        text = mix["title"] or " + ".join(t["name"] for t in mix["tobaccos"])
        return text if len(text) <= 255 else f"{text[:254]}…"

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Tobaccos with share and grams, and what is known about the mix."""
        return {k: v for k, v in self._value.items() if k != "title"} if self._value else None


class AlmostEmptySensor(_Base):
    """How many tobaccos are almost empty; only with Larder, the own shelf knows no grams."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"tobaccos"})

    @property
    def available(self) -> bool:
        """Only while Larder tells the amounts."""
        return super().available and self._value is not None

    @property
    def native_value(self) -> int | None:
        """The number of tobaccos."""
        return None if self._value is None else len(self._value)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Which ones, and the threshold."""
        if self._value is None:
            return None
        return {"tobaccos": self._value, "below_g": self.coordinator.data["low_g"]}
