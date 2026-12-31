"""Keeps the sensors up to date: after every change and at midnight.

The Larder stock is read when Larder reports a change (event ``larder_stock_changed``, 7.16) and every
15 minutes, which is all there is with older versions.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .larder_source import async_refresh
from .mixing import describe, label, mix_of_the_day, open_days, usual_total
from .store import HookahStore

_LOGGER = logging.getLogger(__name__)
INTERVAL = timedelta(minutes=15)
MAX_LOW = 30
EVENT_CHANGED = "larder_stock_changed"
SETTLE = 1.0  # seconds: one event per pack, read the stock once


def snapshot(store: HookahStore) -> dict[str, Any]:
    """What the sensors show, from the data at hand (Larder is not asked)."""
    last = max((m for m in store.mixes.values() if m.get("mixed_ts")), key=lambda m: m["mixed_ts"], default=None)
    last_mix = describe(store, last["ids"], last["shares"], last["total_g"]) if last else None
    if last and last_mix:
        last_mix.update(title=last["name"], rating=last["rating"], favorite=last["favorite"], mixed_at=last["mixed_ts"])
    daily = mix_of_the_day(store, dt_util.now().date().isoformat())
    day_mix = describe(store, daily["ids"], daily["shares"], usual_total(store)) if daily else None
    if day_mix:
        day_mix.update(title="", score=daily["score"], date=daily["date"])
    low = None
    if store.stock_active():
        tobaccos = sorted(store.tobaccos(), key=lambda t: t.stock_g or 0)
        infos, lasts = store.infos(), store.lasts(tobaccos, dt_util.utcnow())
        low = [
            {"id": t.id, "name": label(t), "grams": t.stock_g, "lasts_days": lasts.get(t.id)}
            for t in tobaccos
            if store.is_low(t, infos.get(t.id))
        ][:MAX_LOW]
    names = {t.id: t for t in store.tobaccos()}
    opened = [
        {"id": tid, "name": label(names[tid]), "days": days, "grams": names[tid].stock_g}
        for tid, days in open_days(store).items()
        if days > 0
    ]
    return {
        "open_tobaccos": opened,
        "last_mix": last_mix,
        "mix_of_the_day": day_mix,
        "almost_empty": low,
        "low_g": store.low_g,
        "cleaning_due": [p for p in store.care_json() if p["due"]],
        "guest_menu": {"title": store.menu["title"], "mixes": store.public_menu() if store.menu["card"] else []},
    }


class MixmakerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Reads the stock from time to time and follows every change in the store."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, store: HookahStore) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name="Mixmaker", update_interval=INTERVAL)
        self.store = store
        self._pending = False
        self._started = False
        self._reread = Debouncer(hass, _LOGGER, cooldown=SETTLE, immediate=False, function=self._async_reread)

    async def _async_reread(self) -> None:
        if self._started:
            await self.async_refresh()

    async def _async_update_data(self) -> dict[str, Any]:
        await async_refresh(self.hass, self.store, force=True)
        return snapshot(self.store)

    @callback
    def async_start(self, entry: ConfigEntry) -> None:
        """Begin once Home Assistant runs, so Larder had the time to load its stock."""

        async def started(_hass: HomeAssistant) -> None:
            self._started = True
            await self.async_refresh()

        entry.async_on_unload(self.store.add_listener(self._changed))
        entry.async_on_unload(async_at_started(self.hass, started))
        entry.async_on_unload(async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=5))
        entry.async_on_unload(self.hass.bus.async_listen(EVENT_CHANGED, self._larder_changed))
        entry.async_on_unload(self._stop)

    @callback
    def _stop(self) -> None:
        self._started = False
        self._reread.async_shutdown()

    @callback
    def _larder_changed(self, event: Event) -> None:
        if not self._started or not self.store.use_larder:
            return
        self.store.larder_event(event.data)
        self._reread.async_schedule_call()

    @callback
    def _midnight(self, _now: datetime) -> None:
        self._changed()

    @callback
    def _changed(self) -> None:
        """Several changes in a row become one update."""
        if self._pending or not self._started:
            return
        self._pending = True
        self.hass.loop.call_soon(self._publish)

    @callback
    def _publish(self) -> None:
        self._pending = False
        if self._started:
            self.async_set_updated_data(snapshot(self.store))
