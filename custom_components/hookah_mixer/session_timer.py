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

from .const import EVENT_SESSION, SIGNAL_TIMER
from .engine.session import act, advance, diary_of, new_session, next_time, step_text, temperature
from .session_helper import SessionHelper
from .session_notify import async_tell, is_quiet, language
from .store import HookahStore

_LOGGER = logging.getLogger(__name__)
EVENT_BUTTON = "mobile_app_notification_action"
# what the event says about a button
TOLD = {"done": "step_done", "skip": "skipped", "extend": "extended", "pause": "paused", "resume": "resumed"}
BUTTONS = {"DONE": "done", "MORE": "extend", "END": "end"}


class SessionTimer:
    """One session at a time. ``start`` and ``do`` are what the dashboard and a tap on the phone use."""

    def __init__(self, hass: HomeAssistant, store: HookahStore) -> None:
        self.hass, self.store = hass, store
        self.problems: dict[str, str] = {}  # target -> what went wrong the last time
        self.helper = SessionHelper(hass, self._helper_failed)
        self._cancel: CALLBACK_TYPE | None = None
        self._live = False  # before Home Assistant has started the phones and speakers are not there yet

    @callback
    def async_begin(self) -> Callable[[], None]:
        """Home Assistant runs: go on with a session that was running before."""
        self._live = True
        stop = self.hass.bus.async_listen(EVENT_BUTTON, self._button)
        self.tick()
        if self.store.session is not None:
            self._follow([])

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
    def set_helpers(self, helpers: dict[str, Any]) -> None:
        """Other helpers run along, also with a session that is running already."""
        self.store.set_timer(helpers=helpers)
        self._follow([])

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
            self._fire("step_due", reached[-1])
            self._fire_next()
        if ended:
            self._fire("session_ended", session=session)
        if reached or ended:
            self._follow([r["say"] for r in reached], session)
        self._plan_next()

    def _follow(self, says: list[str], session: dict[str, Any] | None = None) -> None:
        if self._live and (session := session or self.store.session) is not None:
            self.helper.follow(self.store.timer["helpers"], session, says)

    def _helper_failed(self, entity_id: str, why: str) -> None:
        _LOGGER.warning("The timer helper %s did not follow the session: %s", entity_id, why)
        self.problems = {**self.problems, entity_id: why}
        async_dispatcher_send(self.hass, SIGNAL_TIMER)

    def _fire(self, what: str, step: dict[str, Any] | None = None, session: dict[str, Any] | None = None) -> None:
        """Tell automations. Neither the mix nor guests are in it."""
        session = session or self.store.session
        if session is None:
            return
        plan = session["plan"]
        data = {"type": what, "kind": plan["kind"], "plan": plan["name"] or plan["id"], "state": session["state"]}
        if step is None and session["state"] in ("running", "waiting", "paused"):
            step = plan["steps"][session["index"]] | {"index": session["index"]}
        data["step"] = step["say"] if step else None
        data["number"] = step["index"] + 1 if step else None
        data["text"] = step_text(step, language(self.hass)) if step else None
        data["temperature"] = temperature(session)
        self.hass.bus.async_fire(EVENT_SESSION, data)

    def _fire_next(self) -> None:
        if (session := self.store.session) is not None and session["state"] in ("running", "smoking"):
            self._fire("step_started" if session["state"] == "running" else "smoking")

    def _tell(self, step: dict[str, Any], session: dict[str, Any]) -> None:
        timer = self.store.timer
        quiet = is_quiet(timer["quiet"])
        targets = [t for t in timer["targets"] if not (quiet and t["speaker"])]
        if not targets:
            self.problems = {}
            return
        text = step_text(step, language(self.hass))
        self.hass.async_create_task(
            self._async_tell(targets, text, session["id"], step["say"] if session["state"] == "waiting" else "")
        )

    async def _async_tell(self, targets: list[dict[str, Any]], text: str, sid: str, waiting: str) -> None:
        self.problems = await async_tell(self.hass, targets, text, sid, waiting)
        for target, why in self.problems.items():
            _LOGGER.warning("The session timer could not reach %s: %s", target, why)
        async_dispatcher_send(self.hass, SIGNAL_TIMER)

    @callback
    def start(self, plan: dict[str, Any], mix: dict[str, Any] | None, setup: dict[str, Any] | None = None) -> None:
        """Start a session; ``ValueError`` when one is running."""
        self.tick()
        if self.store.session is not None:
            raise ValueError("A session is running")
        self.problems = {}
        self.store.timer["last"] = plan["id"]
        session = new_session(uuid.uuid4().hex[:8], plan, mix, dt_util.utcnow().timestamp())
        self.store.set_session({**session, "setup": setup} if setup else session)
        self._changed()
        self._fire("session_started")
        self._fire_next()
        self._follow([])

    @callback
    def do(self, what: str, minutes: int = 0) -> bool:
        """A button; ``False`` when it does not fit any more."""
        self.tick()
        session = self.store.session
        step = session["plan"]["steps"][session["index"]] | {"index": session["index"]} if session else None
        if session is None or not act(session, what, dt_util.utcnow().timestamp(), minutes):
            return False
        self.store.set_session(session, ended=session["state"] == "ended")
        self._changed()
        if what == "end":
            self._fire("session_ended", session=session)
        else:
            self._fire(TOLD[what], step)
            if what in ("done", "skip"):
                self._fire_next()
        self._follow([], session)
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

    def _last(self) -> dict[str, Any] | None:
        """The session before, and what it would be in the diary."""
        last = self.store.last_session
        return {**last, "diary": diary_of(last)} if last else None

    def as_json(self) -> dict[str, Any]:
        """The running session for the dashboard."""
        now, session = dt_util.utcnow().timestamp(), self.store.session
        return {
            "now": now,
            "session": {**session, "temp": temperature(session)} if session else None,
            "last": self._last(),
            "problems": self.problems,
        }
