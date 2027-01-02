"""Saved mixes, their diary, variations and how often they were smoked."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from ..engine import SMOKED, Booking, sessions_of
from .common import (
    MAX_DIARY,
    MAX_DIARY_RESULT,
    MAX_EVENTS,
    MAX_KEPT,
    MAX_MIXES,
    MAX_NAME,
    MAX_NOTE,
    MAX_RECENT,
    MAX_VARIANTS,
    SAME_SESSION_H,
    _new_entry,
    entry_key,
    mix_key,
)

GOES = {"taken", "used_up", "stock_out", "removed", "undone"}  # something was taken: nobody knows what for
BOOKED_WITHIN = timedelta(minutes=10)


class MixStore:
    """Mixes and diary."""

    def set_daily(self, daily: dict[str, Any]) -> None:
        """Remember the mix of the day (quietly: the sensors are just being worked out)."""
        self.daily = daily
        self._save(notify=False, shelf=False)

    def history(self) -> list[dict[str, Any]]:
        """The saved mixes, the most recently touched first."""
        return sorted(self.mixes.values(), key=lambda m: m["ts"], reverse=True)

    def add_recent(self, ids: list[str]) -> None:
        """Remember a generated mix so the next one differs. It is not saved and not shown."""
        key = mix_key(ids)
        self.recent = [r for r in self.recent if mix_key(r) != key]
        self.recent.insert(0, list(ids))
        del self.recent[MAX_RECENT:]
        self._save(shelf=False)

    def save_mix(
        self,
        ids: list[str],
        *,
        shares: list[float] | None = None,
        total_g: float | None = None,
        rating: int | None = None,
        favorite: bool | None = None,
        mixed: bool = False,
        name: str | None = None,
        note: str | None = None,
        key: str | None = None,
        suggested: bool = False,
        made: bool = False,
    ) -> dict[str, Any]:
        """Save a mix (or update it): when it was smoked, rated, marked as a favourite, named or annotated.

        ``suggested`` only remembers what mix and match made; every other call means the user keeps the mix.
        ``made`` shows it as the last mix without counting it as smoked.

        ``key`` names a saved variation with these tobaccos; without it the original is meant.
        """
        known = self.mixes.get(key) if key else None
        key = key if key and known and mix_key(known["ids"]) == mix_key(ids) else mix_key(ids)
        entry = self.mixes.get(key)
        if entry is None:
            entry = self.mixes[key] = {**_new_entry(ids), "suggested": suggested}
        elif suggested and not entry["suggested"]:
            return entry  # mix and match drew a saved mix again: the saved one stays as it is
        elif not suggested:
            entry["suggested"] = False
        if mixed:
            self._smoked(entry)
        if made:
            entry["mixed_ts"] = dt_util.utcnow().isoformat()
        entry["ts"] = dt_util.utcnow().isoformat()
        if shares is not None and len(shares) == len(ids):
            entry["ids"], entry["shares"] = list(ids), [round(float(s), 1) for s in shares]
        if total_g is not None:
            entry["total_g"] = round(float(total_g), 1)
        if rating is not None:
            entry["rating"] = max(0, min(5, int(rating)))
        if favorite is not None:
            entry["favorite"] = bool(favorite)
        if name is not None:
            entry["name"] = " ".join(str(name).split())[:MAX_NAME]
        if note is not None:
            entry["note"] = str(note).strip()[:MAX_NOTE]
        self._prune_mixes()
        self._save(shelf=False)
        return entry

    def count_booking(self, key: str) -> None:
        """A deduction that got no diary entry is a session as well."""
        if (entry := self.mixes.get(key)) is not None:
            self._smoked(entry)
            self._save(shelf=False)

    def smoked_counts(self) -> dict[str, int]:
        """How often each saved mix was smoked: counted here or found in Larder's history, whatever is more."""
        out = {key: m["count"] for key, m in self.mixes.items()}
        if not self.can("history"):
            return out
        tobaccos = {t.id: f"{t.brand} {t.name}".strip() for t in self.tobaccos()}
        keys: dict[str, str] = {}
        for key, m in self.mixes.items():
            keys.setdefault(m["name"] or " + ".join(tobaccos.get(i, i) for i in m["ids"]), key)
        for name, times in sessions_of(self.bookings_of()[0]).items():
            if key := keys.get(name):
                out[key] = max(out[key], times)
        for key, waiting in self.waiting_in_boxes().items():  # Larder counts them, but nobody has smoked them yet
            if key in out and out[key] > self.mixes[key]["count"]:
                out[key] = max(self.mixes[key]["count"], out[key] - waiting)
        return out

    def last_smoked(self) -> dict[str, str]:
        """When each tobacco was smoked last, by the diary and by Larder's history.

        ``""`` means not smoked since it came: that is known, and nothing happened to it since. Whether it was smoked
        before Mixmaker nobody can say. A tobacco without a word about it is left out.
        """
        last: dict[str, datetime] = {}

        def note(tid: str, when: datetime | None) -> None:
            if when is not None and when.tzinfo is not None and (tid not in last or last[tid] < when):
                last[tid] = when

        used: set[str] = set()
        for mix in self.mixes.values():
            if mix["count"] or mix["diary"]:
                used.update(mix["ids"])
            for e in mix["diary"]:
                for tid in mix["ids"]:
                    note(tid, dt_util.parse_datetime(e["ts"]))
        # what was deducted for a container was not smoked then
        boxed = [w for b in self.bookings if b["boxed"] and (w := dt_util.parse_datetime(b["ts"]))]
        boxed += [w for box in self.held() if (w := self._booked_at(box))]
        for b in self.bookings:
            if not b["boxed"]:
                for i in b["items"]:
                    note(i["id"], dt_util.parse_datetime(b["ts"]))
        if self.can("history"):
            bookings, tobacco_of = self.bookings_of()
            for b in bookings:
                tid = tobacco_of.get((b.product, b.brand))
                if tid and b.outcome in SMOKED and not any(abs(b.when - w) < BOOKED_WITHIN for w in boxed):
                    note(tid, b.when)
        out = {tid: dt_util.as_utc(when).isoformat(timespec="seconds") for tid, when in last.items()}
        first: dict[str, str] = {}
        seen: dict[str, set[str]] = {}
        for e in self.events:
            first.setdefault(e["id"], e["kind"])
            seen.setdefault(e["id"], set()).add(e["kind"])
        if len(self.events) < MAX_EVENTS:  # nothing was dropped at the beginning
            for tid, kind in first.items():
                if tid not in out and tid not in used and kind in ("added", "stock_in") and not seen[tid] & GOES:
                    out[tid] = ""
        return out

    def sessions(self) -> list[Booking]:
        """What was deducted and smoked: without what is mixed and still waits."""
        waiting = [(w, box["content"]) for box in self.held() if (w := self._booked_at(box))]
        names = {id(c): c["name"] or self.names_of(c["ids"]) for _, c in waiting}
        return [
            b
            for b in self.bookings_of()[0]
            if not any(abs(b.when - w) < BOOKED_WITHIN and b.mix == names[id(c)] for w, c in waiting)
        ]

    @staticmethod
    def _booked_at(box: dict[str, Any]) -> datetime | None:
        """When the mix in a container was deducted: the id of a deduction is its time."""
        booked = (box["content"] or {}).get("booked") or {}
        try:
            return dt_util.utc_from_timestamp(int(booked.get("id") or "", 16) / 1000)
        except (ValueError, OverflowError, OSError):
            return None

    def diary_hints(self, limit: int = 8) -> dict[str, list[str]]:
        """What was entered before (head descriptions, coal setups, layouts), most used first."""
        counts: dict[str, Counter[str]] = {"head_desc": Counter(), "coals": Counter(), "layout": Counter()}
        for mix in self.mixes.values():
            for e in mix.get("diary", []):
                counts["head_desc"][e["setup"]["head_desc"]] += 1
                for phase in (e["start"], e["smoke"]):
                    counts["coals"][phase["coals"]] += 1
                    counts["layout"][phase["layout"]] += 1
        return {k: [v for v, _ in c.most_common(limit + 1) if v][:limit] for k, c in counts.items()}

    def add_diary(
        self,
        key: str,
        *,
        setup: dict[str, Any] | None = None,
        start: dict[str, Any] | None = None,
        smoke: dict[str, Any] | None = None,
        result: str = "",
        booked: dict[str, Any] | None = None,
        day: date | None = None,
        stars: int = 0,
        taste: dict[str, str] | None = None,
        smoked: bool = False,
        since: float | None = None,
        fresh: int = 0,
    ) -> dict[str, Any] | None:
        """Note how a session with this mix went. Returns ``None`` for an unknown mix or an empty entry.

        ``day`` is an earlier day the session was on; then it is an entry of its own.

        ``booked`` is a deduction in Larder, ``smoked`` says no more than that it was smoked. What is written down
        within a day goes into that entry; a deduction goes into what was written down just before.

        ``fresh`` is how often new coals came during the session.

        ``since`` is the start of a session of the timer: it completes what was written down about it already.
        """
        entry = self.mixes.get(key)
        if entry is None:
            return None
        now = dt_util.utcnow().isoformat()
        past = day is not None and day != dt_util.now().date()
        when = self._diary_ts(entry, day) if past else now
        new = self._clean_diary(
            [
                {"ts": when, "setup": setup, "start": start, "smoke": smoke, "result": result, "booked": booked}
                | {"stars": stars, "taste": taste, "fresh": fresh, "shares": self.shares_now(entry)}
                | {"brought": self.brought_in(entry["ids"])}
            ]
        )[0]
        empty = self._entry_empty(new)
        if empty and new["booked"] is None and not smoked:
            return None
        diary = entry.get("diary", [])
        last = diary[-1] if diary else None
        yesterday = (dt_util.utcnow() - timedelta(days=1)).isoformat()
        if since is not None and last and self._same_session(last, since):
            new = {
                **last,
                "setup": {k: new["setup"][k] or v for k, v in last["setup"].items()},
                "start": new["start"],
                "smoke": new["smoke"],
                "result": " · ".join(x for x in (last["result"], new["result"]) if x)[:MAX_DIARY_RESULT],
                "stars": new["stars"] or last["stars"],
                "taste": new["taste"] or last["taste"],
                "fresh": new["fresh"],
            }
            diary = diary[:-1]
        elif past:
            seen = entry["mixed_ts"]
            self._smoked(entry)
            entry["mixed_ts"] = max(seen, when)
        elif new["booked"] and self.just_noted(key):
            new = {**last, "booked": new["booked"]}  # noted first, by the timer for example: the same session
            diary = diary[:-1]
        elif not empty and last and self._entry_empty(last) and last["ts"] > yesterday:
            new = {
                **new,
                "ts": last["ts"],
                **{k: last[k] for k in ("booked", "box", "later", "guests", "guessed", "shares", "brought")},
            }
            diary = diary[:-1]
        elif new["booked"] or not self._just_booked(key, diary):
            self._smoked(entry)
        entry["suggested"] = False
        entry["diary"] = sorted([*diary, new], key=lambda e: e["ts"])[-MAX_DIARY:]
        entry["ts"] = now
        self._save(shelf=False)
        return entry

    @staticmethod
    def _diary_ts(entry: dict[str, Any], day: date) -> str:
        """A time on that day (noon, as nobody asked for the hour) that no other entry of the mix has."""
        when = datetime.combine(day, time(12), dt_util.get_default_time_zone())
        taken = {e["ts"] for e in entry["diary"]}
        while (ts := dt_util.as_utc(when).isoformat()) in taken:
            when += timedelta(minutes=1)
        return ts

    def edit_diary(
        self,
        key: str,
        ts: str,
        *,
        setup: dict[str, Any] | None = None,
        start: dict[str, Any] | None = None,
        smoke: dict[str, Any] | None = None,
        result: str = "",
        stars: int = 0,
        taste: dict[str, str] | None = None,
        day: date | None = None,
        fresh: int = 0,
    ) -> dict[str, Any] | None:
        """Correct an entry; what was deducted stays. ``None`` if there is no such entry or nothing would be left."""
        entry = self.mixes.get(key)
        old = next((e for e in (entry or {}).get("diary", ()) if e["ts"] == ts), None)
        if entry is None or old is None:
            return None
        moved = day is not None and day != dt_util.as_local(dt_util.parse_datetime(ts) or dt_util.utcnow()).date()
        raw = {"ts": ts, "setup": setup, "start": start, "smoke": smoke, "result": result}
        raw |= {"stars": stars, "taste": taste} | {
            k: old[k] for k in ("booked", "box", "later", "fresh", "guests", "guessed", "shares", "brought")
        }
        raw["fresh"] = fresh or old["fresh"]
        new = self._clean_diary([raw])[0]
        if self._unwritten(new) and new["booked"] is None and not self._entry_empty(old):
            return None
        if moved and day is not None:
            new["ts"] = self._diary_ts(entry, day)
            self.supply_moved(key, ts, new["ts"])
        entry["diary"] = sorted([new if e is old else e for e in entry["diary"]], key=lambda e: e["ts"])
        self._save(shelf=False)
        return entry

    def _same_session(self, last: dict[str, Any], since: float) -> bool:
        """Written down since shortly before the timer started, and not yet how it was smoked."""
        first, end = (dt_util.utc_from_timestamp(since + h * 3600).isoformat() for h in (-1, 12))
        return first < last["ts"] < end and self._phase_empty(last["start"]) and self._phase_empty(last["smoke"])

    def just_noted(self, key: str) -> bool:
        """The last entry is of these hours and no other deduction was for it: what is deducted now was smoked then."""
        diary = (self.mixes.get(key) or {}).get("diary", [])
        last = diary[-1] if diary else None
        lately = (dt_util.utcnow() - timedelta(hours=SAME_SESSION_H)).isoformat()
        if last is None or last["booked"] or last["ts"] < lately:
            return False
        written = {e["booked"]["id"] for e in diary if e["booked"]}
        before = (dt_util.utcnow() - timedelta(days=1)).isoformat()
        others = [b for b in self.bookings if b["key"] == key and not b["boxed"]][
            :-1
        ]  # the last one is the deduction of now
        return not any(b["ts"] > before and b["id"] not in written for b in others)

    def _just_booked(self, key: str, diary: list[dict[str, Any]]) -> bool:
        """Deducted within a day and not written down yet: the entry is about that session, which counted already."""
        last = next((b for b in reversed(self.bookings) if b["key"] == key and not b["boxed"]), None)
        yesterday = (dt_util.utcnow() - timedelta(days=1)).isoformat()
        if last is None or last["ts"] < yesterday:
            return False
        return not any(e["ts"] >= last["ts"] or (e["booked"] and e["booked"]["id"] == last["id"]) for e in diary)

    def delete_diary(self, key: str, ts: str) -> dict[str, Any] | None:
        """Remove one diary entry."""
        entry = self.mixes.get(key)
        if entry is None:
            return None
        gone = [e for e in entry.get("diary", []) if e["ts"] == ts]
        entry["diary"] = [e for e in entry.get("diary", []) if e["ts"] != ts]
        self._smoked(entry, -sum(1 for e in gone if not e["booked"] or e["box"] or e["later"]))
        self._save(shelf=False)
        return entry

    def cost_of(self, items: list[dict[str, Any]]) -> float | None:
        """What the grams of a deduction (``id``, ``grams``) cost; ``None`` when a price is not known."""
        data, costs = self.pack_data(), []
        for item in items:
            price, size = ((data.get(item["id"]) or {}).get(k) for k in ("price", "pack_g"))
            size = size or self.pack_g
            if item["grams"] > 0:
                costs.append(item["grams"] / size * price if price and size else None)
        known = [c for c in costs if c is not None]
        return sum(known) if len(known) == len(costs) else None

    def delete_mix(self, key: str) -> bool:
        """Put a mix into the bin. What was only suggested, and nobody kept, just goes."""
        if key not in self.mixes:
            return False
        if self.mixes[key]["suggested"]:
            self._drop_mix(key)
        else:
            self._to_bin(key)
        self._save(shelf=False)
        return True

    def _drop_mix(self, key: str) -> None:
        """Remove a mix; when it had variations, the oldest one becomes the original."""
        self.mixes.pop(key, None)
        heirs = [m for m in self.mixes.values() if m["of"] == key]
        for heir in heirs:
            heir["of"] = "" if heir is heirs[0] else entry_key(heirs[0])

    def save_variant(
        self, of: str, ids: list[str], shares: list[float], total_g: float | None, name: str
    ) -> dict[str, Any]:
        """Save a variation next to the mix it was made from: other shares, or another tobacco.

        ``LookupError`` for an unknown mix, ``ValueError`` when nothing was changed or there are too many.
        """
        source = self.mixes.get(of)
        if source is None:
            raise LookupError("Unknown mix")
        root = source["of"] or of
        wanted = {i: round(float(s), 1) for i, s in zip(ids, shares, strict=True)}
        used = set()
        for mix in self.mixes.values():
            if mix_key(mix["ids"]) == mix_key(ids):
                used.add(mix["variant"])
                if mix["shares"] and dict(zip(mix["ids"], mix["shares"], strict=True)) == wanted:
                    raise ValueError("There is already a mix with these shares")
        number = next((n for n in range(MAX_VARIANTS + 1) if n not in used), None)
        if number is None:
            raise ValueError("Too many variations")
        now = dt_util.utcnow().isoformat()
        entry = {**_new_entry(ids), "shares": list(wanted.values()), "ts": now, "variant": number, "of": root}
        entry["total_g"] = round(float(total_g), 1) if total_g else source["total_g"]
        entry["name"] = " ".join(name.split())[:MAX_NAME]
        self.mixes[entry_key(entry)] = entry
        self._save(shelf=False)
        return entry

    def _prune_mixes(self) -> None:
        """Keep the list within its limits. The newest suggestion always stays: it is in the mixer right now."""
        oldest = list(reversed(self.history()))
        suggested = [m for m in oldest if m["suggested"]][:-1]
        for entry in suggested[: max(0, len(self.mixes) - MAX_MIXES)]:
            self._drop_mix(entry_key(entry))
        plain = [m for m in oldest if not (m["suggested"] or m["count"] or m["favorite"] or m["rating"])]
        plain = [m for m in plain if not (m["sets"] or m["name"] or m["note"] or m["diary"] or m["variant"] or m["of"])]
        for entry in plain[: max(0, len(self.mixes) - MAX_KEPT)]:
            self._drop_mix(entry_key(entry))

    def ratings(self) -> list[tuple[list[str], int]]:
        """Rated mixes for the taste nudge; a favourite without stars counts as 5."""
        out = []
        for m in self.mixes.values():
            value = m["rating"] or (5 if m["favorite"] else 0)
            if not value and self.guests_count and (stars := self.guests_stars(m)):
                value = int(stars + 0.5)
            if value:
                out.append((list(m["ids"]), value))
        return out
