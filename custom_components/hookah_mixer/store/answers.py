"""How guests liked a session: only how often each number of stars and each word was said, never by whom.

The counts stay with the diary entry. Your own stars are something else, and nothing mixes the two by itself.
"""

from __future__ import annotations

from typing import Any

from ..engine.learn import SAID, guests_say
from ..engine.taxonomy import NOTES

MAX_ANSWERS = 99  # per session


class AnswerStore:
    """The answers of guests."""

    @staticmethod
    def _clean_answers(raw: Any) -> dict[str, Any] | None:
        """``stars``: how often one to five; ``said``: how often each word. ``None`` without a single answer."""

        def times(value: Any) -> int:
            return value if type(value) is int and 0 < value <= MAX_ANSWERS else 0

        raw = raw if isinstance(raw, dict) else {}
        stars, said = raw.get("stars"), raw.get("said")
        if not isinstance(stars, list) or len(stars) != 5 or not 0 < sum(map(times, stars)) <= MAX_ANSWERS:
            return None
        said = said if isinstance(said, dict) else {}
        return {"stars": [times(n) for n in stars], "said": {w: n for w in SAID if (n := times(said.get(w)))}}

    @staticmethod
    def _clean_guessed(raw: Any) -> dict[str, Any] | None:
        """What guests tasted blind: how many guessed, and how often each flavour was found."""
        raw = raw if isinstance(raw, dict) else {}
        rounds, found = raw.get("rounds"), raw.get("found")
        if type(rounds) is not int or not 0 < rounds <= MAX_ANSWERS:
            return None
        rows = found.items() if isinstance(found, dict) else ()
        return {
            "rounds": rounds,
            "found": {n: c for n, c in rows if n in NOTES and type(c) is int and 0 < c <= rounds},
        }

    def keep_guessed(self, key: str, ts: str, guessed: Any) -> dict[str, Any] | None:
        """Write the result of a blind tasting to its session, or delete it; what was there before."""
        entry = self._session_of(key, ts)
        before: dict[str, Any] | None = entry["guessed"]
        entry["guessed"] = self._clean_guessed(guessed)
        self._save(notify=False, shelf=False)
        return before

    @classmethod
    def _unwritten(cls, entry: dict[str, Any]) -> bool:
        """Neither you nor a guest said anything about this session."""
        return cls._entry_empty(entry) and not entry["guests"] and not entry["guessed"]  # type: ignore[attr-defined, no-any-return]

    def _session_of(self, key: str, ts: str) -> dict[str, Any]:
        """The diary entry; ``LookupError`` when it is gone."""
        found = next((e for e in (self.mixes.get(key) or {}).get("diary", ()) if e["ts"] == ts), None)
        if found is None:
            raise LookupError(ts)
        return found

    def guest_said(self, key: str, ts: str, stars: int, said: list[str]) -> None:
        """One more answer. ``ValueError`` when there are too many."""
        entry = self._session_of(key, ts)
        old = entry["guests"] or {"stars": [0] * 5, "said": {}}
        if sum(old["stars"]) >= MAX_ANSWERS:
            raise ValueError("Too many answers")
        counts = [n + (i == stars - 1) for i, n in enumerate(old["stars"])]
        entry["guests"] = {"stars": counts, "said": {w: old["said"].get(w, 0) + (w in said) for w in SAID}}
        entry["guests"] = self._clean_answers(entry["guests"])
        self._save(notify=False, shelf=False)

    def set_answers(self, key: str, ts: str, answers: Any) -> dict[str, Any] | None:
        """Delete the answers (``None``) or put back what was deleted; what was there before."""
        entry = self._session_of(key, ts)
        before: dict[str, Any] | None = entry["guests"]
        entry["guests"] = self._clean_answers(answers)
        self._save(notify=False, shelf=False)
        return before

    def guests_stars(self, mix: dict[str, Any]) -> float | None:
        """What guests gave this mix on average, over all its sessions; ``None`` with too few answers."""
        stars: float | None = guests_say(e["guests"] for e in mix["diary"])["stars"]
        return stars
