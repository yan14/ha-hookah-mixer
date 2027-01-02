"""Sensors: the last mix, the mix of the day, the tobaccos that are almost empty or open, and the session."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SIGNAL_TIMER
from .coordinator import MAX_LOW, MixmakerCoordinator
from .engine.session import SAYS, step_text, temperature
from .engine.taxonomy import label_of
from .session_notify import language
from .store import HookahStore
from .store.care import part_name
from .store.limit import STATES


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
            OpenSensor(coordinator, "open_tobaccos"),
            MenuSensor(coordinator, "guest_menu"),
            CareSensor(coordinator, "cleaning_due"),
            SessionStepSensor(coordinator.store, "session_step"),
            SessionEndSensor(coordinator.store, "session_end"),
        ]
    )
    entry.async_on_unload(_follow_limit(hass, coordinator, async_add_entities))


def _follow_limit(
    hass: HomeAssistant, coordinator: MixmakerCoordinator, async_add_entities: AddConfigEntryEntitiesCallback
) -> CALLBACK_TYPE:
    """The sensor of the own limit is only there while one is set."""
    store, there = coordinator.store, False

    @callback
    def follow() -> None:
        nonlocal there
        if store.limited == there:
            return
        there = store.limited
        if there:
            async_add_entities([LimitSensor(coordinator, "own_limit")])
        else:
            forget()

    @callback
    def forget() -> None:
        registry = er.async_get(hass)
        if found := registry.async_get_entity_id("sensor", DOMAIN, f"{DOMAIN}_own_limit"):
            registry.async_remove(found)

    if not store.limited:
        forget()
    follow()
    stops = (store.add_listener(follow), coordinator.async_add_listener(follow))  # a break also ends by itself

    @callback
    def stop() -> None:
        for end in stops:
            end()

    return stop


_DEVICE = DeviceInfo(identifiers={(DOMAIN, DOMAIN)}, name="Mixmaker", entry_type=DeviceEntryType.SERVICE)


class _Base(CoordinatorEntity[MixmakerCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MixmakerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = _DEVICE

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
    """How many tobaccos are almost empty; only when the grams are known."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"tobaccos"})

    @property
    def available(self) -> bool:
        """Only while Larder or the own packs tell the amounts."""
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


class OpenSensor(_Base):
    """How many tobaccos are open, the longest open first as an attribute."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"tobaccos"})

    @property
    def native_value(self) -> int | None:
        """The number of tobaccos with a date of opening."""
        return None if self._value is None else len(self._value)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Which ones, for how many days and how much is left."""
        if self._value is None:
            return None
        return {"tobaccos": self._value[:MAX_LOW], "longest_days": self._value[0]["days"] if self._value else None}


class MenuSensor(_Base):
    """How many mixes are on the menu for guests; 0 as long as it is not released for other users."""

    _unrecorded_attributes = frozenset({"title", "mixes"})

    @property
    def native_value(self) -> int | None:
        """The number of mixes."""
        return None if self._value is None else len(self._value["mixes"])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Name, flavours and strength in the language of Home Assistant; nothing else of the mixes."""
        if self._value is None:
            return None
        lang = language(self.hass)
        mixes = [
            {**{k: m[k] for k in ("name", "notes", "strength")}, "flavours": [label_of(n, lang) for n in m["notes"]]}
            for m in self._value["mixes"]
        ]
        return {"title": self._value["title"] if mixes else "", "mixes": mixes}


class CareSensor(_Base):
    """How many parts want to be cleaned; 0 as long as no reminder is switched on."""

    _unrecorded_attributes = frozenset({"parts"})

    @property
    def native_value(self) -> int | None:
        """The number of parts that are due."""
        return None if self._value is None else len(self._value)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Which ones, how much they were used since, and for how many days they are due."""
        if self._value is None:
            return None
        lang = language(self.hass)
        return {
            "parts": [
                {"name": part_name(p, lang), "sessions": p["count"], "days": p["since_days"], "due_days": p["due_days"]}
                for p in self._value
            ]
        }


class LimitSensor(_Base):
    """Whether the own limit is reached or a break is on. No numbers and no names."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    @property
    def native_value(self) -> str:
        """``free``, ``reached`` or ``break``."""
        return self.coordinator.store.limit_state()


class _SessionBase(SensorEntity):
    """Follows the timers of a session."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, store: HookahStore, key: str) -> None:
        self._store = store
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_info = _DEVICE

    async def async_added_to_hass(self) -> None:
        """Write the state whenever the session moved on."""
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_TIMER, self.async_write_ha_state))


class SessionStepSensor(_SessionBase):
    """The step the session is counting towards (or waits at), ``smoking`` after the last one, else ``idle``."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["idle", *SAYS, "smoking"]

    @property
    def native_value(self) -> str:
        """The code of the step; its text in the language of Home Assistant is an attribute."""
        if (x := self._store.session) is None:
            return "idle"
        return "smoking" if x["state"] == "smoking" else x["plan"]["steps"][x["index"]]["say"]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """What else a dashboard or an automation needs."""
        if (x := self._store.session) is None:
            return None
        plan, step = x["plan"], None if x["state"] == "smoking" else x["plan"]["steps"][x["index"]]
        return {
            "text": step_text(step, language(self.hass)) if step else None,
            "state": x["state"],
            "kind": plan["kind"],
            "plan": plan["name"] or plan["id"],
            "step": x["index"] + 1 if step else None,
            "steps": len(plan["steps"]),
            "temperature": temperature(x),
            "next_temperature": step["temp"] if step else None,
            "seconds_left": round(x["left"]) if x["state"] == "paused" else None,
            "started": dt_util.utc_from_timestamp(x["started"]).isoformat(),
        }


class SessionEndSensor(_SessionBase):
    """When the running step ends."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """Nothing while the session is paused, waits or has no more steps."""
        x = self._store.session
        return dt_util.utc_from_timestamp(x["due"]) if x and x["state"] == "running" else None
