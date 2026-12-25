"""The timers of a session run here, in Home Assistant, not in the browser."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
import logging
from typing import Any
import uuid

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from .const import SIGNAL_TIMER
from .engine.session import act, advance, new_session, next_time, step_text, temperature
from .session_notify import async_tell, is_quiet, language
from .store import HookahStore

_LOGGER = logging.getLogger(__name__)
EVENT_BUTTON = "mobile_app_notification_action"
BUTTONS = {"DONE": "done", "MORE": "extend", "END": "end"}


class SessionTimer:
    """One session at a time. ``start`` and ``do`` are what the dashboard and a tap on the phone use."""

    def __init__(self, hass: HomeAssistant, store: HookahStore) -> None:
        self.hass, self.store = hass, store
        self.problems: dict[str, str] = {}  # target -> what went wrong the last time
        self._cancel: CALLBACK_TYPE | None = None
        self._live = False  # before Home Assistant has started the phones and speakers are not there yet

    @callback
    def async_begin(self) -> Callable[[], None]:
        """Home Assistant runs: go on with a session that was running before."""
        self._live = True
        stop = self.hass.bus.async_listen(EVENT_BUTTON, self._button)
        self.tick()

        @callback
        def end() -> None:
            self._live = False
            self._forget()
            stop()

        return end

    def _forget(self) -> None:
        if self._cancel is not None:
            self._cancel()
            self._cancel = None

    @callback
    def _plan_next(self) -> None:
        self._forget()
        session = self.store.session
        when = next_time(session) if session else None
        if self._live and when is not None:
            self._cancel = async_track_point_in_utc_time(self.hass, self._due, dt_util.utc_from_timestamp(when))

    @callback
    def _due(self, _now: datetime) -> None:
        self._cancel = None
        self.tick()

    @callback
    def tick(self) -> None:
        """Whatever was due until now. After a restart only the last step is told, not every one that was missed."""
        session = self.store.session
        if session is None:
            return
        reached = advance(session, dt_util.utcnow().timestamp())
        ended = session["state"] == "ended"
        if reached or ended:
            self.store.set_session(session, ended=ended)
            async_dispatcher_send(self.hass, SIGNAL_TIMER)
        if reached and not ended:
            self._tell(reached[-1], session)
        self._plan_next()

    def _tell(self, step: dict[str, Any], session: dict[str, Any]) -> None:
        timer = self.store.timer
        quiet = is_quiet(timer["quiet"])
        targets = [t for t in timer["targets"] if not (quiet and t["speaker"])]
        if not targets:
            self.problems = {}
            return
        text = step_text(step, language(self.hass))
        self.hass.async_create_task(self._async_tell(targets, text, session["id"], session["state"] == "waiting"))

    async def _async_tell(self, targets: list[dict[str, Any]], text: str, sid: str, waiting: bool) -> None:
        self.problems = await async_tell(self.hass, targets, text, sid, waiting)
        for target, why in self.problems.items():
            _LOGGER.warning("The session timer could not reach %s: %s", target, why)
        async_dispatcher_send(self.hass, SIGNAL_TIMER)

    @callback
    def start(self, plan: dict[str, Any], mix: dict[str, Any] | None) -> None:
        """Start a session; ``ValueError`` when one is running."""
        self.tick()
        if self.store.session is not None:
            raise ValueError("A session is running")
        self.problems = {}
        self.store.timer["last"] = plan["id"]
        self.store.set_session(new_session(uuid.uuid4().hex[:8], plan, mix, dt_util.utcnow().timestamp()))
        self._changed()

    @callback
    def do(self, what: str, minutes: int = 0) -> bool:
        """A button; ``False`` when it does not fit any more."""
        self.tick()
        session = self.store.session
        if session is None or not act(session, what, dt_util.utcnow().timestamp(), minutes):
            return False
        self.store.set_session(session, ended=session["state"] == "ended")
        self._changed()
        return True

    @callback
    def _changed(self) -> None:
        self._plan_next()
        async_dispatcher_send(self.hass, SIGNAL_TIMER)

    @callback
    def _button(self, event: Event) -> None:
        """A button of the message on the phone; those of an old session do nothing."""
        parts = str(event.data.get("action") or "").split("_")
        session = self.store.session
        if len(parts) != 3 or parts[0] != "MIXMAKER" or parts[1] not in BUTTONS:
            return
        if session is not None and parts[2] == session["id"]:
            self.do(BUTTONS[parts[1]], 5)

    def as_json(self) -> dict[str, Any]:
        """The running session for the dashboard."""
        now, session = dt_util.utcnow().timestamp(), self.store.session
        return {
            "now": now,
            "session": {**session, "temp": temperature(session)} if session else None,
            "last": self.store.last_session,
            "problems": self.problems,
        }
