"""What the user says about a tobacco, and what must not be suggested again.

Both stay in Home Assistant: they are in the backup, but never in a shared mix, a QR code or an exported list.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.util import dt as dt_util

from ..engine import HEATS, Blocked
from .common import MAX_BLOCKED, MAX_NOTE, mix_key


def _block_id(ids: list[str], pair: bool) -> str:
    return f"{'pair' if pair else 'mix'}:{mix_key(ids)}"


class OpinionStore:
    """Opinions on tobaccos, blocked mixes and pairs."""

    @staticmethod
    def _clean_opinions(raw: Any) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, Mapping) else ():
            if not isinstance(e, Mapping):
                continue
            clean: dict[str, Any] = {k: e[k] for k in ("taste", "tolerate") if type(e.get(k)) is int and 1 <= e[k] <= 5}
            if e.get("heat") in HEATS:
                clean["heat"] = e["heat"]
            if note := " ".join(str(e.get("note") or "").split())[:MAX_NOTE]:
                clean["note"] = note
            if clean:
                out[str(tid)] = clean
        return out

    @staticmethod
    def _clean_blocked(raw: Any) -> list[dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for e in raw if isinstance(raw, list) else ():
            ids = e.get("ids") if isinstance(e, Mapping) else None
            if not isinstance(ids, list):
                continue
            ids, pair = list(dict.fromkeys(str(i) for i in ids)), bool(e.get("pair"))
            if len(ids) == 2 or (not pair and 2 < len(ids) <= 10):
                bid = _block_id(ids, pair)
                out[bid] = {"id": bid, "ids": ids, "pair": pair, "ts": str(e.get("ts") or "")[:40]}
        return list(out.values())[-MAX_BLOCKED:]

    def set_opinion(self, tid: str, fields: Mapping[str, Any]) -> dict[str, Any]:
        """Change some fields; ``None`` or ``""`` clears one."""
        merged = {**self.opinions.get(tid, {}), **fields}
        clean = self._clean_opinions({tid: merged}).get(tid, {})
        self.opinions = {k: v for k, v in self.opinions.items() if k != tid} | ({tid: clean} if clean else {})
        self._save()
        return clean

    def block(self, ids: list[str], pair: bool) -> str:
        """Never suggest exactly these tobaccos again, or (``pair``) never these two together."""
        entry = {"ids": ids, "pair": pair, "ts": dt_util.utcnow().isoformat()}
        bid = _block_id(ids, pair)
        if not any(b["id"] == bid for b in self.blocked):
            self.blocked = self._clean_blocked([*self.blocked, entry])
            self._save()
        return bid

    def unblock(self, bid: str) -> bool:
        """May be suggested again."""
        kept = [b for b in self.blocked if b["id"] != bid]
        if len(kept) == len(self.blocked):
            return False
        self.blocked = kept
        self._save()
        return True

    def blocked_rules(self) -> Blocked:
        """For the engine."""
        return Blocked(
            frozenset(frozenset(b["ids"]) for b in self.blocked if not b["pair"]),
            frozenset(frozenset(b["ids"]) for b in self.blocked if b["pair"]),
        )
