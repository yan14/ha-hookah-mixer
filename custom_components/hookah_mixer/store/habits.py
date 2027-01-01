"""What was learned from the shares of the kept mixes. Only a switch and what was forgotten are saved."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..engine import Habit, learn_habits
from .common import MAX_KEPT, _number, mix_key


class HabitStore:
    """The habit of moving a flavour up or down."""

    @staticmethod
    def _clean_habits(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, Mapping) else {}
        forgotten = raw.get("forgotten")
        return {
            "on": raw.get("on") is not False,
            "forgotten": {
                str(key): [float(s) for s in shares]
                for key, shares in list(forgotten.items() if isinstance(forgotten, Mapping) else ())[:MAX_KEPT]
                if isinstance(shares, list) and shares and all(_number(s) for s in shares)
            },
        }

    def _lessons(self) -> dict[str, dict[str, Any]]:
        """Kept mixes with own shares that were not badly rated; of several variations the newest."""
        out: dict[str, dict[str, Any]] = {}
        for key, m in self.mixes.items():
            if m["suggested"] or not m["shares"] or 0 < m["rating"] < 3:
                continue
            if self.habit_data["forgotten"].get(key) == m["shares"]:
                continue
            tobaccos = mix_key(m["ids"])
            if tobaccos not in out or m["ts"] > out[tobaccos]["ts"]:
                out[tobaccos] = m
        return out

    def learned(self) -> dict[str, Habit]:
        """What was learned, also while it is switched off."""
        lessons = self._lessons()
        state = (self._state(), tuple((k, m["ts"], tuple(m["shares"])) for k, m in lessons.items()))
        state += (str(self.tuning),)

        def work() -> dict[str, Habit]:
            by_id = {t.id: t for t in self.tobaccos()}
            return learn_habits(
                ([by_id[i] for i in m["ids"]], m["shares"])
                for m in lessons.values()
                if all(i in by_id for i in m["ids"])
                and not self._as_corrected([by_id[i] for i in m["ids"]], m["shares"])
            )

        return self._remember("habits", state, work)

    def habits(self) -> dict[str, Habit]:
        """What counts for new mixes."""
        return self.learned() if self.habit_data["on"] else {}

    def set_habits(self, on: bool | None = None, forget: bool = False) -> None:
        """Switch it on or off; ``forget`` starts again with what is kept or changed from now on."""
        if on is not None:
            self.habit_data["on"] = on
        if forget:
            self.habit_data["forgotten"] = {k: list(m["shares"]) for k, m in self.mixes.items() if m["shares"]}
        self._save(shelf=False)
