"""Corrections of how loud a flavour is, only for this installation. Each one was confirmed by the user."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.util import dt as dt_util

from ..engine import Habit, Tobacco, apply_habits
from ..engine.habits import habit_of
from ..engine.structure import role_shares
from ..engine.taxonomy import NOTES
from ..engine.tuning import MAX_STEPS, Session, corrections, evidence, proposal_json, proposals, report, suggested


class TuningStore:
    """Per flavour the confirmed step and when it was decided; step 0 remembers a "no"."""

    @staticmethod
    def _clean_tuning(raw: Any) -> dict[str, dict[str, Any]]:
        rows = raw.items() if isinstance(raw, dict) else ()
        out = {}
        for note, e in rows:
            level = e.get("level") if isinstance(e, dict) else None
            if note in NOTES and type(level) is int and abs(level) <= MAX_STEPS:
                out[str(note)] = {"level": level, "ts": str(e.get("ts") or "")[:40]}
        return out

    def levels(self) -> dict[str, int]:
        """The corrections that count."""
        return {n: e["level"] for n, e in self.tuning.items() if e["level"]}

    def moves(self) -> dict[str, Habit]:
        """What moves the suggested shares: the confirmed corrections, and what the sliders taught."""
        return self._moves(self.levels())

    def _moves(self, levels: dict[str, int]) -> dict[str, Habit]:
        """Both for the same flavour never add up: if they go the same way, the bigger one counts."""
        habits, out = self.habits(), corrections(levels)
        for note, tuned in out.items():
            habit = habit_of(note, habits)
            if habit and habit.less == tuned.less and abs(habit.change) > abs(tuned.change):
                out[note] = replace(habit, tuned=True)
        return {**habits, **out}

    def _tuned_shares(self, ids: list[str], levels: dict[str, int]) -> list[float]:
        """The shares Mixmaker starts this mix with."""
        by_id = {t.id: t for t in self.tobaccos()}
        chosen = [by_id[i] for i in ids]
        return list(apply_habits(chosen, role_shares(chosen), self._moves(levels))[0])

    def _as_corrected(self, tobaccos: list[Tobacco], shares: list[float]) -> bool:
        """These are the shares of a correction, not what the user made of them."""
        usual = suggested(tobaccos, self.levels())
        return usual != role_shares(tobaccos) and all(abs(a - b) < 0.1 for a, b in zip(shares, usual, strict=True))

    def shares_now(self, entry: dict[str, Any]) -> dict[str, float]:
        """What a session noted now is smoked with, per tobacco; empty if a tobacco is no longer known."""
        if entry["shares"]:
            return dict(zip(entry["ids"], entry["shares"], strict=True))
        known = {t.id for t in self.tobaccos()}
        if any(i not in known for i in entry["ids"]):
            return {}
        return dict(zip(entry["ids"], self._tuned_shares(entry["ids"], self.levels()), strict=True))

    def _tasted_sessions(self) -> list[Session]:
        by_id = {t.id: t for t in self.tobaccos()}
        booked = {b["id"]: {i["id"]: i["grams"] for i in b["items"]} for b in self.bookings}
        out: list[Session] = []
        for key, m in self.mixes.items():
            if any(i not in by_id for i in m["ids"]) or not any(e["taste"] for e in m["diary"]):
                continue
            chosen = [by_id[i] for i in m["ids"]]
            for e in m["diary"]:
                # the shares of the mix may have changed since; before 1.40 only a deduction knows them
                had = e["shares"] or booked.get((e["booked"] or {}).get("id") or "")
                if e["taste"] and had and set(had) == set(m["ids"]):
                    out.append((key, chosen, [had[i] for i in m["ids"]], e["taste"], e["ts"]))
        return out

    def _proposals(self) -> list[dict[str, Any]]:
        """Suggestions, each with the mix it changes most. One that changes none of these mixes is none."""
        levels, out = self.levels(), []
        found = evidence(self._tasted_sessions(), levels, {n: e["ts"] for n, e in self.tuning.items()})
        for note, level in proposals(found, levels).items():
            best: dict[str, Any] = {}
            most = 0.0
            for key in sorted(found[note].speak):
                ids = self.mixes[key]["ids"]
                before, after = self._tuned_shares(ids, levels), self._tuned_shares(ids, {**levels, note: level})
                if (moved := sum(abs(a - b) for a, b in zip(after, before, strict=True))) > most:
                    most, best = moved, {"ids": list(ids), "before": before, "after": after}
            if best:
                out.append(proposal_json(note, level, found[note]) | best)
        return sorted(out, key=lambda x: (-x["agree"], x["note"]))

    def tuning_open(self) -> int:
        """How many suggestions wait."""
        return len(self._proposals())

    def tuning_json(self) -> dict[str, Any]:
        """Suggestions with an example, and the corrections that count."""
        sessions = self._tasted_sessions()
        return {
            "suggest": self._proposals(),
            "active": [{"note": n, "level": e["level"], "ts": e["ts"]} for n, e in self.tuning.items() if e["level"]],
            "sessions": len(sessions),
            "report": report(sessions, self.levels()),
        }

    def _set_tuning(self, new: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Save the corrections. What was before, for undo."""
        known = {t.id for t in self.tobaccos()}
        for key, m in self.mixes.items():
            # a mix that was kept as it was suggested must not teach the correction as a habit later
            if self.levels() and m["shares"] and all(i in known for i in m["ids"]):
                usual = self._tuned_shares(m["ids"], self.levels())
                if all(abs(a - b) < 0.1 for a, b in zip(m["shares"], usual, strict=True)):
                    self.habit_data["forgotten"][key] = list(m["shares"])
        before, self.tuning = self.tuning, new
        self._save()
        return before

    def decide(self, note: str, accept: bool) -> dict[str, dict[str, Any]]:
        """Take a suggestion or not; asked again only after new sessions. What was before, for undo.

        ``LookupError``: nothing is suggested for this flavour.
        """
        found = {x["note"]: x["level"] for x in self._proposals()}
        if note not in found:
            raise LookupError(note)
        level = found[note] if accept else self.levels().get(note, 0)
        return self._set_tuning({**self.tuning, note: {"level": level, "ts": dt_util.utcnow().isoformat()}})

    def take_back(self, note: str | None = None) -> dict[str, dict[str, Any]]:
        """One correction or all of them do not count any more. What was before, for undo."""
        now = dt_util.utcnow().isoformat()
        return self._set_tuning(
            {n: {"level": 0, "ts": now} if e["level"] and note in (None, n) else e for n, e in self.tuning.items()}
        )

    def restore_tuning(self, before: Any) -> None:
        """Undo the last decision."""
        self._set_tuning(self._clean_tuning(before))
