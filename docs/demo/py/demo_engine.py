"""Runs the real Mixmaker code of the integration inside the browser (Pyodide)."""

from __future__ import annotations

from collections.abc import Callable
import inspect
import json

from demo_data import user_data
from demo_larder import DemoLarder
import voluptuous as vol

from custom_components.hookah_mixer import api
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import tobacco_id
from custom_components.hookah_mixer.session_timer import SessionTimer
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util


class Demo:
    """One visit: the store, a stock and the commands the dashboard sends."""

    def __init__(self, push: Callable[[int, str], None]) -> None:
        self.hass = HomeAssistant()
        self.connection = websocket_api.ActiveConnection(lambda i, event: push(i, json.dumps(event)))

    async def start(self, lang: str, offset: int) -> None:
        dt_util.set_offset(offset)
        now = dt_util.now()
        DemoLarder(self.hass, lang, now)
        Store.first = user_data(lang, now, tobacco_id)
        store = HookahStore(self.hass)
        await store.async_load(self.hass)
        store.clock = SessionTimer(self.hass, store)  # moved on whenever the dashboard asks
        self.hass.data[DOMAIN] = store
        api.async_register(self.hass)

    async def call(self, text: str) -> str:
        """Answer one command (JSON in, JSON out)."""
        msg = json.loads(text)
        handler, schema = websocket_api.COMMANDS.get(msg.get("type"), (None, None))
        if handler is None or schema is None:
            return json.dumps({"ok": False, "code": "unknown_command", "message": "Unknown command."})
        try:
            done = handler(self.hass, self.connection, schema(msg))
            if inspect.isawaitable(done):
                await done
        except vol.Invalid as err:
            return json.dumps({"ok": False, "code": websocket_api.ERR_INVALID_FORMAT, "message": str(err)})
        answer = self.connection.answers.pop(msg["id"], {"ok": True, "result": None})
        return json.dumps(answer, ensure_ascii=False)
