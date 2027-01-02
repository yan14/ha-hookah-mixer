"""Tells when a mix has rested as long as the user wanted it to. How long is good for a mix nobody here says."""

from __future__ import annotations

from datetime import datetime

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from .session_notify import async_tell, language
from .store import HookahStore

TEXTS = {
    "de": {
        "one": "{x} hat so lange geruht, wie du wolltest.",
        "in": "{x} in „{b}“ hat so lange geruht, wie du wolltest.",
    },
    "en": {"one": "{x} has rested as long as you wanted.", "in": "{x} in “{b}” has rested as long as you wanted."},
}


class RestWatch:
    """Waits for the next one that is done; after a restart it tells what was missed, once."""

    def __init__(self, hass: HomeAssistant, store: HookahStore) -> None:
        self.hass, self.store = hass, store
        self._cancel: CALLBACK_TYPE | None = None
        self._next = ""

    @callback
    def async_begin(self) -> CALLBACK_TYPE:
        """Watch from now on; returns the function that stops it."""
        stop = self.store.add_listener(self._plan)
        self._due()

        @callback
        def end() -> None:
            stop()
            self._forget()

        return end

    @callback
    def _forget(self) -> None:
        if self._cancel is not None:
            self._cancel()
        self._cancel, self._next = None, ""

    @callback
    def _plan(self) -> None:
        """Something changed: is the next one still the next one?"""
        rest = self.store.next_rest()
        if rest == self._next:
            return
        self._forget()
        when = dt_util.parse_datetime(rest) if rest else None
        if when is not None:
            self._next = rest
            self._cancel = async_track_point_in_utc_time(self.hass, self._due, when)

    @callback
    def _due(self, _now: datetime | None = None) -> None:
        self._forget()
        targets = [t for t in self.store.timer["targets"] if not t["speaker"]]  # nobody wants to be woken by it
        quiet = self.store.limit_state() == "break"  # the batch still shows it
        words = TEXTS[language(self.hass)]
        for box in self.store.rested():
            content = box["content"]
            if content["tell"] and targets and not quiet:
                name = content["name"] or self.store.names_of(content["ids"])
                text = words["in" if box["name"] else "one"].format(x=name, b=box["name"])
                page = f"/hookah-mixer?page=boxes&box={box['id']}"
                self.hass.async_create_task(
                    async_tell(self.hass, targets, text, page=page, tag=f"mixmaker_rest_{box['id']}")
                )
        self._plan()
