"""Persistent user data: what is on the shelf, own tobaccos, notes changes, recent mixes."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..engine import Tobacco, load_catalog
from ..engine.larder import LarderItem
from ..engine.session import clean_session
from ..larder_source import LarderSnapshot
from .answers import AnswerStore
from .barcodes import BarcodeStore
from .boxes import BoxStore
from .care import CareStore
from .common import DEFAULT_LOW_G, DEFAULT_PACK_G, MAX_RECENT, MIXER_VIEWS, STORAGE_KEY, STORAGE_VERSION, entry_key
from .events import EventStore
from .habits import HabitStore
from .limit import LimitStore
from .menu import MenuStore
from .mixes import MixStore
from .opinions import OpinionStore
from .own_packs import OwnPackStore
from .profiles import ProfileStore
from .saved import SavedData
from .shelf import ShelfStore
from .supplies import SupplyStore
from .tidy import TidyStore
from .timer import TimerStore
from .tuning import TuningStore
from .visit import VisitStore

if TYPE_CHECKING:
    from ..session_timer import SessionTimer


class HookahStore(
    SavedData,
    BoxStore,
    CareStore,
    AnswerStore,
    SupplyStore,
    TuningStore,
    TidyStore,
    LimitStore,
    VisitStore,
    BarcodeStore,
    MenuStore,
    OwnPackStore,
    ShelfStore,
    EventStore,
    MixStore,
    ProfileStore,
    OpinionStore,
    HabitStore,
    TimerStore,
):
    """The built-in dataset plus everything the user changed, saved in ``.storage``."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._catalog: dict[str, Tobacco] = {}
        self.owned: set[str] = set()
        self.custom: dict[str, dict[str, Any]] = {}
        self.overrides: dict[str, dict[str, Any]] = {}
        self.mixes: dict[str, dict[str, Any]] = {}  # key (sorted ids) -> saved or suggested mix
        self.heads: list[dict[str, Any]] = []  # bowl / pod profiles: id, name, grams per piece, count, default
        self.avoid: list[str] = []  # flavours that must never be in a mix (see ``engine.wishes``)
        self.guests: list[dict[str, Any]] = []  # id, name, likes, dislikes; the names never leave Home Assistant
        self.templates: list[dict[str, Any]] = []  # own recipe templates: id, name, direction, slots
        self.extras: dict[str, dict[str, Any]] = {}  # per tobacco: opened (date), price, pack_g
        self.events: list[dict[str, str]] = []  # event log, oldest first: ts, kind, id, label
        self.stock_seen: set[str] | None = None  # tobaccos that were in Larder's stock at the last look
        self.recent: list[list[str]] = []  # generated mixes, newest first; only to avoid repeats, never shown
        self.use_larder = True  # read the stock from Larder when it is there
        self.areas: list[str] = []  # Larder areas to use; empty = all
        self.low_g = DEFAULT_LOW_G
        self.tips: dict[str, Any] = self._clean_tips(None)
        self.pack_g = DEFAULT_PACK_G
        self.mixer_view = MIXER_VIEWS[0]  # how the panel draws a mix
        self.ai_entity = ""  # AI Task entity the user switched on; empty: no AI
        self.todo_list = ""  # to-do list for the shopping, when Larder cannot do it
        self.bag: dict[str, Any] = {"bowls": {}, "bowl_g": None}  # travel bag: bowls per mix key
        self.daily: dict[str, Any] = {}  # mix of the day: date, ids, shares
        self.eans: dict[str, str] = {}  # barcode -> tobacco id, learned from Larder or entered
        self.larder_names: dict[str, str] = {}  # name in Larder -> tobacco id, learned or chosen; see ``name_key``
        self.codes: dict[str, dict[str, Any]] = {}  # barcode -> brand, name, pack_g, notes from a list
        self.opinions: dict[str, dict[str, Any]] = {}  # per tobacco: taste, tolerate, heat, note
        self.blocked: list[dict[str, Any]] = []  # mixes and pairs that are not suggested again
        self.boxes: list[dict[str, Any]] = []  # containers for finished pods, see ``boxes``
        self.ready: list[dict[str, Any]] = []  # mixed, not smoked yet, and in no container
        self.menu: dict[str, Any] = self._clean_menu(None)  # for guests, see ``menu``
        self.wished: list[dict[str, str]] = []  # what guests tapped on it, the oldest first
        self.guests_count = False  # whether suggestions follow the stars of guests where you gave none
        self.care: list[dict[str, Any]] = self._clean_care(None)  # what wants to be cleaned, see ``care``
        self.tuning: dict[str, dict[str, Any]] = {}  # confirmed corrections per flavour, see ``tuning``
        self.limit: dict[str, Any] = self._clean_limit(None)  # sessions per week, a break; see ``limit``
        self.visit: dict[str, Any] = self._clean_visit(None)  # the tobacco of a friend, see ``visit``
        self.collections: list[dict[str, str]] = []  # of saved mixes: id, name; see ``tidy``
        self.bin: dict[str, dict[str, Any]] = {}  # deleted mixes, the oldest first
        self.supplies: dict[str, Any] = self._clean_supplies(None)  # coals, foil, mouthpieces, see ``supplies``
        self.own_stock: dict[str, Any] = self._clean_own_stock(None)  # packs with grams, without Larder
        self.box_notify = True  # tell the phone that scanned the tag of a container what is in it
        self.tags_on = False  # the NFC tags of Home Assistant are listened to
        self.scan: dict[str, Any] | None = None  # the last tag of a container: box, at, seen
        self.moved_ids: set[str] = set()  # moved between pack and tin in Larder: neither smoked nor new
        self.moved_at: dict[str, float] = {}  # tobacco id -> when that was
        self.habit_data: dict[str, Any] = self._clean_habits(None)  # see ``habits``
        self.timer: dict[str, Any] = self._clean_timer(None)  # plans of a session, where to say what is due
        self.session: dict[str, Any] | None = None  # the one that is running (see ``engine.session``)
        self.last_session: dict[str, Any] | None = None
        self.clock: SessionTimer  # set right after loading
        self.bookings: list[dict[str, Any]] = []  # deductions in Larder that can be undone, oldest first
        self.booking = 0  # own calls to Larder that are running right now
        self._larder: LarderSnapshot | None = None  # last answer, not saved
        self._changes = 0  # goes up with every change; what was worked out before is then out of date
        self._cached: dict[str, tuple[Any, Any]] = {}  # name -> (state it was worked out for, result)
        self.busy = asyncio.Lock()  # deductions in Larder one after the other
        self._listeners: list[Callable[[], None]] = []
        self._placeholders: set[str] = set()
        self._estimates: set[str] = set()  # stock is an upper bound (place = compartment)
        self._lines: dict[str, list[LarderItem]] = {}  # Larder lines per tobacco id, for "used up"

    @property
    def larder(self) -> LarderSnapshot | None:
        """The last answer of Larder."""
        return self._larder

    @larder.setter
    def larder(self, snapshot: LarderSnapshot | None) -> None:
        old, self._larder = self._larder, snapshot
        same = old is not None and snapshot is not None
        if not (same and (old.ok, old.features, old.items) == (snapshot.ok, snapshot.features, snapshot.items)):
            self._changes += 1

    def _state(self) -> tuple[Any, ...]:
        """What the tobaccos and their stock depend on, cheap enough to compare on every call."""
        return (
            self._changes,
            self.use_larder,
            tuple(self.areas),
            len(self.owned),
            len(self.custom),
            len(self.overrides),
            len(self.eans),
            len(self.larder_names),
        )

    def _remember(self, name: str, state: Any, work: Callable[[], Any]) -> Any:
        """The result of ``work``, worked out once per state."""
        found = self._cached.get(name)
        if found is None or found[0] != state:
            found = self._cached[name] = (state, work())
        return found[1]

    async def async_load(self, hass: HomeAssistant) -> None:
        """Read the dataset (off the event loop) and the saved user data."""
        catalog = await hass.async_add_executor_job(load_catalog)
        self._catalog = {t.id: t for t in catalog}
        data = await self._store.async_load() or {}
        self.recent = [list(ids) for ids in data.get("recent", []) if len(ids) >= 2][:MAX_RECENT]
        mixes, legacy = self._clean_mixes(data.get("mixes"))
        for kept in sorted(legacy, key=lambda m: m["ts"]):
            self.recent.insert(0, kept["ids"])
        del self.recent[MAX_RECENT:]
        self._set_user_data({**self.clean_user_data({**data, "mixes": []}), "mixes": mixes})
        self.bookings = self._clean_bookings(data.get("bookings"))
        self.wished = self._clean_wished(data.get("wished"))
        for b in self.bookings:  # what was deducted was no mere suggestion
            if (mix := self.mixes.get(b["key"])) and mix["suggested"]:
                mix.update(suggested=False, count=1, mixed_ts=b["ts"])
        seen = data.get("stock_seen")
        self.stock_seen = {str(i) for i in seen} if isinstance(seen, list) else None
        self.session, self.last_session = clean_session(data.get("session")), clean_session(data.get("last_session"))
        daily = data.get("daily")
        self.daily = daily if isinstance(daily, dict) and isinstance(daily.get("ids"), list) else {}

    def _set_user_data(self, data: dict[str, Any]) -> None:
        """Take over cleaned user data."""
        self._changes += 1
        self.owned = set(data["owned"])
        self.custom, self.overrides = data["custom"], data["overrides"]
        self.mixes = {entry_key(m): m for m in data["mixes"]}
        # a backup without a travel bag leaves the present one; only mixes that exist can be in it
        bag = data["bag"] or self.bag
        self.bag = {**bag, "bowls": {k: n for k, n in bag["bowls"].items() if k in self.mixes}}
        self.guests, self.avoid = data["guests"], data["settings"]["avoid"]
        self.heads, self.templates = data["heads"], data["templates"]
        self.events, self.extras, self.eans = data["events"], data["extras"], data["eans"]
        if data["codes"] is not None:  # an older backup knows no list: the present one stays
            self.codes = data["codes"]
        if data["timer"] is not None:  # the same for the timers, before 1.11
            self.timer = data["timer"]
        if data["opinions"] is not None:  # both are new in 1.13
            self.opinions = data["opinions"]
        if data["blocked"] is not None:
            self.blocked = data["blocked"]
        if data["habits"] is not None:  # new in 1.16
            self.habit_data = data["habits"]
        if data["boxes"] is not None:  # new in 1.27
            self.boxes = data["boxes"]
        if data["ready"] is not None:  # new in 1.32
            self.ready = data["ready"]
        if data["menu"] is not None:  # new in 1.33
            self.menu = data["menu"]
        if data["collections"] is not None:  # both are new in 1.41
            self.collections = data["collections"]
        if data["bin"] is not None:
            self.bin = data["bin"]
        self._only_known_sets()
        if data["tuning"] is not None:  # new in 1.40
            self.tuning = data["tuning"]
        # new in 1.44; without it nobody is here, as the kinds that came along are in the same data
        self.visit = data["visit"]
        if data["limit"] is not None:  # new in 1.43
            self.limit = data["limit"]
        if data["care"] is not None:  # new in 1.35
            self.care = data["care"]
        if data["supplies"] is not None:  # new in 1.36
            self.supplies = data["supplies"]
        if data["own_stock"] is not None:  # new in 1.31
            self.own_stock = data["own_stock"]
        if data["larder_names"] is not None:  # new in 1.20.1
            self.larder_names = data["larder_names"]
        self.use_larder = data["settings"]["use_larder"]
        self.areas = data["settings"]["areas"]
        self.low_g = data["settings"]["low_g"]
        self.tips = data["settings"]["tips"]
        self.guests_count = data["settings"]["guests_count"]
        self.pack_g = data["settings"]["pack_g"]
        self.todo_list = data["settings"]["todo_list"]
        self.box_notify = data["settings"]["box_notify"]
        self.ai_entity = data["settings"]["ai_entity"]
        self.mixer_view = data["settings"]["mixer_view"]

    def user_data(self) -> dict[str, Any]:
        """Everything the user entered, as plain data."""
        return {
            "owned": sorted(self.owned),
            "custom": self.custom,
            "overrides": self.overrides,
            "mixes": list(self.mixes.values()),
            "heads": self.heads,
            "templates": self.templates,
            "guests": self.guests,
            "events": self.events,
            "extras": self.extras,
            "eans": self.eans,
            "larder_names": self.larder_names,
            "codes": self.codes,
            "bag": self.bag,
            "timer": self.timer,
            "opinions": self.opinions,
            "habits": self.habit_data,
            "blocked": self.blocked,
            "boxes": self.boxes,
            "ready": self.ready,
            "menu": self.menu,
            "care": self.care,
            "limit": self.limit,
            "visit": self.visit,
            "tuning": self.tuning,
            "collections": self.collections,
            "bin": self.bin,
            "supplies": self.supplies,
            "own_stock": self.own_stock,
            "settings": {
                "use_larder": self.use_larder,
                "areas": self.areas,
                "low_g": self.low_g,
                "tips": self.tips,
                "guests_count": self.guests_count,
                "pack_g": self.pack_g,
                "todo_list": self.todo_list,
                "box_notify": self.box_notify,
                "ai_entity": self.ai_entity,
                "mixer_view": self.mixer_view,
                "avoid": self.avoid,
            },
        }

    def restore(self, data: dict[str, Any]) -> None:
        """Replace everything the user entered by the (cleaned) data of a backup."""
        ai = self.ai_entity  # a backup never switches the AI on or off
        self._set_user_data(data)
        self.ai_entity = ai
        self._prune_mixes()
        self.recent, self.daily = [], {}
        self._save()

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` whenever something changed; returns the function that removes it."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def notify(self) -> None:
        """Tell the listeners (the sensors) that something changed."""
        for listener in list(self._listeners):
            listener()

    def _save(self, *, notify: bool = True, shelf: bool = True) -> None:
        """Save soon. ``shelf=False``: nothing changed that the tobaccos, their stock or their pack data depend on."""
        if shelf:
            self._changes += 1
        if notify:
            self.notify()
        self._store.async_delay_save(
            lambda: {
                **self.user_data(),
                "recent": self.recent,
                "bookings": self.bookings,
                "wished": self.wished,
                "stock_seen": sorted(self.stock_seen) if self.stock_seen is not None else None,
                "daily": self.daily,
                "session": self.session,
                "last_session": self.last_session,
            },
            1,
        )
