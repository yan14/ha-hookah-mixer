"""A tiny ``hass``: data, states and services in memory."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .exceptions import HomeAssistantError

Context = object
Event = Any
CALLBACK_TYPE = Callable[[], None]


def callback(func: Callable[..., Any]) -> Callable[..., Any]:
    return func


@dataclass
class State:
    entity_id: str
    state: str
    attributes: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return str(self.attributes.get("friendly_name") or self.entity_id)


class Services:
    def __init__(self) -> None:
        self._all: dict[tuple[str, str], Callable[[dict[str, Any]], Any]] = {}

    def register(self, domain: str, service: str, func: Callable[[dict[str, Any]], Any]) -> None:
        self._all[domain, service] = func

    def has_service(self, domain: str, service: str) -> bool:
        return (domain, service) in self._all

    def async_services_for_domain(self, domain: str) -> dict[str, Any]:
        return {name: None for area, name in self._all if area == domain}

    async def async_call(self, domain: str, service: str, data: dict[str, Any] | None = None, **_options: Any) -> Any:
        func = self._all.get((domain, service))
        if func is None:
            raise HomeAssistantError(f"Action {domain}.{service} not found")
        return func(dict(data or {}))


class States(dict[str, State]):
    def async_all(self, domain: str) -> list[State]:
        return [s for i, s in self.items() if i.startswith(f"{domain}.")]


class Config:
    language = "en"


class Bus:
    def async_fire(self, *_args: Any) -> None:
        """There are no automations here."""


class HomeAssistant:
    def __init__(self) -> None:
        self.data: dict[str, Any] = {}
        self.states = States()
        self.config = Config()
        self.services = Services()
        self.bus = Bus()

    async def async_add_executor_job(self, func: Callable[..., Any], *args: Any) -> Any:
        return func(*args)
