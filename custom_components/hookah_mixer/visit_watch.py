"""Ends a visit by itself, so that nobody has to think of it: then the mixer knows only the own shelf again."""

from __future__ import annotations

from datetime import datetime

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from .const import SIGNAL_STOCK
from .store import HookahStore


class VisitWatch:
    """Waits for the end that was set."""

    def __init__(self, hass: HomeAssistant, store: HookahStore) -> None:
        self.hass, self.store = hass, store
        self._cancel: CALLBACK_TYPE | None = None
        self._until = ""

    @callback
    def async_begin(self) -> CALLBACK_TYPE:
        """Watch from now on; returns the function that stops it."""
        stop = self.store.add_listener(self._plan)
        self._plan()

        @callback
        def end() -> None:
            stop()
            self._forget()

        return end

    @callback
    def _forget(self) -> None:
        if self._cancel is not None:
            self._cancel()
        self._cancel, self._until = None, ""

    @callback
    def _plan(self) -> None:
        until = self.store.visit["until"]
        if until == self._until:
            return
        self._forget()
        when = dt_util.parse_datetime(until) if until else None
        if when is None:
            return
        self._until = until
        if when <= dt_util.utcnow():
            self._end()
        else:
            self._cancel = async_track_point_in_utc_time(self.hass, self._end, when)

    @callback
    def _end(self, _now: datetime | None = None) -> None:
        self._forget()
        self.store.end_visit()
        async_dispatcher_send(self.hass, SIGNAL_STOCK)  # an open dashboard shows it at once
