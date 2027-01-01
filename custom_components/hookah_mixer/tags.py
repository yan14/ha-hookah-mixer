"""NFC tags of Home Assistant on the containers for finished pods.

Only tags the user linked to a container are used. All others stay what they are, above all those of Larder: when Larder
says at the same moment that it knows a tag, that tag cannot be linked here.
"""

from __future__ import annotations

from datetime import datetime
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later
from homeassistant.util import slugify

from .const import PANEL_URL_PATH, SIGNAL_TAG
from .session_notify import language
from .store import HookahStore

EVENT_SCANNED = "tag_scanned"
LARDER_EVENTS = ("larder_dose_scanned", "larder_compartment_scanned", "larder_shortcut_scanned")
WAIT_OTHERS = 0.7  # seconds: until then Larder has said that the tag is one of its own
WAIT_SEEN = 1.2  # seconds: a phone that shows Mixmaker right now needs no message
TEXTS = {
    "de": {
        "filled": "Gefüllt am {d}. Antippen für mehr.",
        "left": "Noch {n} Köpfe.",
        "left1": "Noch 1 Kopf.",
        "empty": "Leer. Antippen für mehr.",
    },
    "en": {
        "filled": "Filled on {d}. Tap for more.",
        "left": "{n} bowls left.",
        "left1": "1 bowl left.",
        "empty": "Empty. Tap for more.",
    },
}


class TagWatch:
    """Tells the dashboard, and the phone that scanned."""

    def __init__(self, hass: HomeAssistant, store: HookahStore) -> None:
        self.hass, self.store = hass, store
        self._larder_at = -60.0
        self._timers: set[CALLBACK_TYPE] = set()

    @callback
    def async_begin(self) -> CALLBACK_TYPE:
        """Listen from now on; returns the function that stops it."""
        listen = self.hass.bus.async_listen
        stops = [listen(EVENT_SCANNED, self._scanned), *(listen(name, self._larder) for name in LARDER_EVENTS)]
        self.store.tags_on = True

        @callback
        def stop() -> None:
            self.store.tags_on = False
            for cancel in (*stops, *self._timers):
                cancel()
            self._timers.clear()

        return stop

    @callback
    def _later(self, seconds: float, act: Any) -> None:
        @callback
        def now(_now: datetime) -> None:
            self._timers.discard(cancel)
            act()

        cancel = async_call_later(self.hass, seconds, now)
        self._timers.add(cancel)

    @callback
    def _larder(self, _event: Event) -> None:
        self._larder_at = time.monotonic()

    @callback
    def _scanned(self, event: Event) -> None:
        tag = str(event.data.get("tag_id") or "")
        if not tag:
            return
        at, name = time.monotonic(), str(event.data.get("name") or "")
        box = self.store.box_by_tag(tag)
        if box is not None:
            self.store.scan = {"box": box["id"], "at": at, "seen": False}
            async_dispatcher_send(self.hass, SIGNAL_TAG, {"tag": tag, "box": box["id"], "name": name, "larder": False})
            scanner = event.data.get("device_id")
            self._later(WAIT_SEEN, lambda: self._tell(box["id"], at, scanner))
            return

        @callback
        def unknown() -> None:
            larder = self._larder_at >= at - WAIT_OTHERS
            async_dispatcher_send(self.hass, SIGNAL_TAG, {"tag": tag, "box": "", "name": name, "larder": larder})

        self._later(WAIT_OTHERS, unknown)

    @callback
    def _tell(self, box_id: str, at: float, scanner: str | None) -> None:
        scan = self.store.scan
        service = self._phone(scanner)
        if not self.store.box_notify or service is None or (scan and scan["at"] == at and scan["seen"]):
            return
        self.hass.async_create_task(self._async_tell(box_id, service))

    def _phone(self, device_id: str | None) -> str | None:
        """The notify action of the Home Assistant app on the device that scanned."""
        device = dr.async_get(self.hass).async_get(device_id) if device_id else None
        for name in (device.name, device.name_by_user) if device else ():
            if name and self.hass.services.has_service("notify", f"mobile_app_{slugify(name)}"):
                return f"mobile_app_{slugify(name)}"
        return None

    def _left(self, words: dict[str, str], content: dict[str, Any]) -> str:
        """How many bowls a batch is still good for."""
        n = round(content["grams"] / content["bowl"], 1) if content["bowl"] else 0
        if not n:
            return ""
        count = f"{n:g}".replace(".", "," if language(self.hass) == "de" else ".")
        return f"{words['left1'] if n == 1 else words['left'].format(n=count)} "

    async def _async_tell(self, box_id: str, service: str) -> None:
        try:
            box = self.store.box(box_id)
        except LookupError:
            return
        words, content = TEXTS[language(self.hass)], box["content"]
        text = words["empty"]
        if content:
            day = self.store.local_day(content["ts"])
            text = f"{content['name'] or self.store.names_of(content['ids'])}. {self._left(words, content)}{words['filled'].format(d=day)}"
        url = f"/{PANEL_URL_PATH}?page=boxes&box={box_id}"
        extra = {"tag": f"mixmaker_box_{box_id}", "url": url, "clickAction": url, "ttl": 0, "priority": "high"}
        try:
            await self.hass.services.async_call(
                "notify", service, {"title": box["name"], "message": text, "data": extra}, blocking=True
            )
        except HomeAssistantError:
            return  # the dashboard shows it as well
