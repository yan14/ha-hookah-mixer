"""Order in the saved mixes: collections of your own, and the bin for deleted mixes.

A mix in the bin is no longer among the mixes. So it counts nowhere: not in suggestions, statistics, care or sensors.
"""

from __future__ import annotations

from datetime import timedelta
import re
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from .common import (
    BIN_DAYS,
    MAX_BIN,
    MAX_COLLECTION_NAME,
    MAX_COLLECTIONS,
    MAX_DIARY,
    MAX_VARIANTS,
    _number,
    entry_key,
    mix_key,
)


class TidyStore:
    """Collections and bin."""

    # ---- collections: the names are here, a mix knows the ones it is in (``sets``) ----
    @staticmethod
    def _clean_sets(raw: Any) -> list[str]:
        """The collections of a mix."""
        found = [str(i) for i in raw if re.fullmatch(r"[0-9a-z]{1,20}", str(i))] if isinstance(raw, list) else []
        return list(dict.fromkeys(found))[:MAX_COLLECTIONS]

    @staticmethod
    def _clean_collections(raw: Any) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for e in raw if isinstance(raw, list) else ():
            cid, name = (str(e.get(k) or "") for k in ("id", "name")) if isinstance(e, dict) else ("", "")
            name = " ".join(name.split())[:MAX_COLLECTION_NAME]
            if not name or not re.fullmatch(r"[0-9a-z]{1,20}", cid):
                continue
            if not any(x["id"] == cid or x["name"].casefold() == name.casefold() for x in out):
                out.append({"id": cid, "name": name})
        return out[:MAX_COLLECTIONS]

    def save_collection(self, name: str, cid: str | None = None, keys: list[str] | None = None) -> dict[str, str]:
        """Make or rename a collection; ``keys`` puts these mixes into it (used to undo deleting one).

        ``ValueError`` when the name is empty or taken, or when there are too many.
        """
        others = [c for c in self.collections if c["id"] != cid]
        new = {"id": cid or uuid.uuid4().hex[:8], "name": name}
        if len(others) >= MAX_COLLECTIONS or len(rows := self._clean_collections([*others, new])) == len(others):
            raise ValueError("This name is empty or taken, or there are too many collections")
        new = rows[-1]
        if len(others) < len(self.collections):  # renamed: it stays where it was
            self.collections = [new if c["id"] == cid else c for c in self.collections]
        else:
            self.collections = rows
        for key in keys or ():
            if (mix := self.any_mix(key)) and new["id"] not in mix["sets"]:
                mix["sets"].append(new["id"])
        self._save(shelf=False)
        return new

    def delete_collection(self, cid: str) -> list[str]:
        """Remove a collection, never its mixes. Which ones were in it, for undo."""
        if not any(c["id"] == cid for c in self.collections):
            raise LookupError(cid)
        self.collections = [c for c in self.collections if c["id"] != cid]
        keys = []
        for key, mix in [*self.mixes.items(), *((k, e["mix"]) for k, e in self.bin.items())]:
            if cid in mix["sets"]:
                mix["sets"].remove(cid)
                keys.append(key)
        self._save(shelf=False)
        return keys

    def sort_in(self, key: str, cids: list[str]) -> None:
        """Say in which collections a mix is."""
        known = {c["id"] for c in self.collections}
        self.mixes[key]["sets"] = [c for c in self._clean_sets(cids) if c in known]
        self.mixes[key]["suggested"] = False
        self._save(shelf=False)

    def _only_known_sets(self) -> None:
        """After loading: a mix is only in collections that exist."""
        known = {c["id"] for c in self.collections}
        for mix in [*self.mixes.values(), *(e["mix"] for e in self.bin.values())]:
            mix["sets"] = [c for c in mix["sets"] if c in known]

    # ---- bin ----
    @classmethod
    def _clean_bin(cls, raw: Any) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for e in raw.values() if isinstance(raw, dict) else ():
            mix = e.get("mix") if isinstance(e, dict) else None
            found = cls._clean_mixes([{**mix, "saved": True}])[0] if isinstance(mix, dict) else []
            if not found:
                continue
            kept = {**found[0], "of": str(mix.get("of") or "")}
            heirs, at, gone = e.get("heirs"), e.get("at"), dt_util.parse_datetime(str(e.get("gone") or ""))
            out[entry_key(kept)] = {
                "mix": kept,
                "gone": (gone if gone and gone.tzinfo else dt_util.utcnow()).isoformat(),
                "at": max(0, int(at)) if _number(at) else 0,
                "heirs": [str(h) for h in heirs] if isinstance(heirs, list) else [],
            }
        return out

    def _empty_old(self) -> None:
        """What is in the bin for 30 days goes, and the oldest when there are very many."""
        cutoff = dt_util.utcnow() - timedelta(days=BIN_DAYS)
        left = [(k, e) for k, e in self.bin.items() if (dt_util.parse_datetime(e["gone"]) or cutoff) > cutoff]
        if len(left) < len(self.bin) or len(left) > MAX_BIN:
            self.bin = dict(sorted(left, key=lambda x: x[1]["gone"])[-MAX_BIN:])

    def any_mix(self, key: str) -> dict[str, Any] | None:
        """A saved mix, or one in the bin."""
        return self.mixes.get(key) or (self.bin[key]["mix"] if key in self.bin else None)

    def _to_bin(self, key: str) -> None:
        """Take a mix out of the list and keep it with all that is written about it."""
        mix, at = self.mixes[key], list(self.mixes).index(key)
        every = [*self.mixes.items(), *((k, e["mix"]) for k, e in self.bin.items())]
        heirs = [k for k, m in every if m["of"] == key]
        self._drop_mix(key)
        if key in self.bin:  # deleted, saved again and deleted again: one entry with both diaries
            mix = self._joined(mix, self.bin[key]["mix"])
        self.bin.pop(key, None)
        self.bin[key] = {"mix": mix, "gone": dt_util.utcnow().isoformat(), "at": at, "heirs": heirs}
        self._empty_old()

    @staticmethod
    def _joined(now: dict[str, Any], old: dict[str, Any]) -> dict[str, Any]:
        """Two entries of the same mix: what ``now`` says counts, ``old`` fills the gaps, the sessions add up."""
        seen = {e["ts"] for e in now["diary"]}
        diary = sorted([*now["diary"], *(e for e in old["diary"] if e["ts"] not in seen)], key=lambda e: e["ts"])
        return {
            **now,
            **{k: now[k] or old[k] for k in ("shares", "total_g", "rating", "favorite", "name", "note")},
            "ids": now["ids"] if now["shares"] or not old["shares"] else old["ids"],
            "diary": diary[-MAX_DIARY:],
            "count": now["count"] + old["count"],
            "mixed_ts": max(now["mixed_ts"], old["mixed_ts"]),
            "sets": list(dict.fromkeys([*now["sets"], *old["sets"]])),
            "suggested": False,
        }

    def _root_of(self, of: str) -> str:
        """The original a variation belongs to now; the one it had may be gone, and a sister took its place."""
        if of in self.mixes:
            return self.mixes[of]["of"] or of
        heir = next((h for h in (self.bin.get(of) or {"heirs": []})["heirs"] if h in self.mixes), "")
        return (self.mixes[heir]["of"] or heir) if heir else ""

    def bring_back(self, key: str) -> str:
        """Take a mix out of the bin, with all that belongs to it. Its key; ``LookupError`` if it is not there."""
        self._empty_old()
        if key not in self.bin:
            raise LookupError(key)
        kept = self.bin.pop(key)
        mix, now = kept["mix"], self.mixes.get(key)
        root = self._root_of(mix["of"]) if mix["of"] else ""
        if now and not now["suggested"] and mix["variant"]:  # its number is taken: it gets another one
            used = {m["variant"] for m in self.mixes.values() if mix_key(m["ids"]) == mix_key(mix["ids"])}
            if free := next((n for n in range(1, MAX_VARIANTS + 1) if n not in used), 0):
                mix, now = {**mix, "variant": free}, None
        if now:
            mix = mix if now["suggested"] else self._joined(now, mix)
            self.mixes[key] = mix
        else:
            rows = list(self.mixes.items())
            rows.insert(kept["at"], (entry_key(mix), mix))
            self.mixes = dict(rows)
        new = entry_key(mix)
        mix["of"] = "" if root == new else root
        family = set(kept["heirs"]) - {new, mix["of"]}
        every = [*self.mixes.items(), *((k, e["mix"]) for k, e in self.bin.items())]
        for k, m in every:  # its variations belong to it again, also those that are still in the bin
            if k != new and (k in family or m["of"] in family):
                m["of"] = mix["of"] or new
        self._save(shelf=False)
        return new

    def empty_bin(self, key: str | None = None) -> None:
        """Delete one mix of the bin, or all of them, for good."""
        if key is not None and key not in self.bin:
            raise LookupError(key)
        self.bin = {} if key is None else {k: e for k, e in self.bin.items() if k != key}
        self._save(shelf=False)

    def in_bin(self, ids: list[str], shares: list[float]) -> bool:
        """This mix was deleted and there is none like it: it is not on the menu for guests either."""
        want = dict(zip(ids, shares, strict=True))

        def like(mix: dict[str, Any]) -> bool:
            had = dict(zip(mix["ids"], mix["shares"], strict=True)) if mix["shares"] else {}
            return had.keys() == want.keys() and all(abs(had[i] - s) < 0.2 for i, s in want.items())

        if not self.bin or any(like(m) for m in self.mixes.values()):
            return False
        return any(like(e["mix"]) for e in self.bin.values())

    def bin_json(self) -> list[dict[str, Any]]:
        """For the dashboard, the last one deleted first."""
        self._empty_old()
        now = dt_util.utcnow()
        out = []
        for key, e in reversed(self.bin.items()):
            mix, gone = e["mix"], dt_util.parse_datetime(e["gone"]) or now
            left = max(1, BIN_DAYS - (now - gone).days)
            out.append(
                {k: mix[k] for k in ("ids", "shares", "name", "rating", "favorite")}
                | {"key": key, "gone": e["gone"], "days": left, "sessions": len(mix["diary"])}
            )
        return out
