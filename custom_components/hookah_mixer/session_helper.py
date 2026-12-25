"""Lets a ``timer`` helper of the user run along with a session, so automations that listen to it go on working.

One direction only: Mixmaker starts, pauses, cancels and finishes the helper. Which one, and until which step, is set
per kind of session, so a helper for coals stays quiet with an e-HMD.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from math import ceil
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .engine.session import helper_due


class SessionHelper:
    """Knows what the helper does at the moment and changes it only when needed."""

    def __init__(self, hass: HomeAssistant, failed: Callable[[str, str], None]) -> None:
        self.hass, self._failed = hass, failed
        self._on: dict[str, Any] | None = None  # id, due, running
        self._lock = asyncio.Lock()

    def follow(self, helpers: dict[str, dict[str, str]], session: dict[str, Any], says: list[str]) -> None:
        """Do what the session does; ``says``: the steps that were reached just now."""
        conf = helpers.get(session["plan"]["kind"])
        jobs: list[tuple[str, str, float | None]] = []
        if self._on and (conf is None or self._on["id"] != conf["id"]):
            jobs.append(("cancel", self._on["id"], None))
            self._on = None
        if conf is not None:
            jobs += self._jobs(conf, session, says)
        if jobs:
            self.hass.async_create_task(self._async_run(jobs))

    def _jobs(
        self, conf: dict[str, str], session: dict[str, Any], says: list[str]
    ) -> list[tuple[str, str, float | None]]:
        tid, until, state = conf["id"], conf["until"], session["state"]
        jobs: list[tuple[str, str, float | None]] = []
        if says and (until == "every" or until in says):
            jobs.append(("finish", tid, None))  # before it is started again, so that its event is never lost
            self._on = None
        if state == "paused":
            if self._on and self._on["running"]:
                self._on["running"] = False
                jobs.append(("pause", tid, None))
            return jobs
        due = helper_due(session, until)
        if due is None:
            if self._on or state == "ended":
                jobs.append(("cancel", tid, None))
            self._on = None
        elif not self._on or not self._on["running"] or abs(self._on["due"] - due) > 1:
            self._on = {"id": tid, "due": due, "running": True}
            jobs.append(("start", tid, due))
        return jobs

    async def _async_run(self, jobs: list[tuple[str, str, float | None]]) -> None:
        async with self._lock:
            for what, tid, due in jobs:
                state = self.hass.states.get(tid)
                if state is None:
                    self._failed(tid, "missing")
                    continue
                data: dict[str, Any] = {"entity_id": tid}
                if due is not None:
                    data["duration"] = {"seconds": max(1, ceil(due - dt_util.utcnow().timestamp()))}
                elif state.state == "idle":
                    continue
                try:
                    await self.hass.services.async_call("timer", what, data, blocking=True)
                except (HomeAssistantError, vol.Invalid) as err:
                    self._failed(tid, str(err)[:200] or type(err).__name__)
