"""What the user set up for the timers of a session: plans, where to say it, quiet hours."""

from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any
import uuid

from ..engine.session import BUILTIN, MAX_PLANS, clean_plan

MAX_TARGETS = 20
TARGET_KINDS = ("entity", "action", "tts")  # a notify entity, a notify action, a media player with a speech engine


def _clean_target(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping) or raw.get("kind") not in TARGET_KINDS:
        return None
    kind, tid, tts = raw["kind"], str(raw.get("id") or ""), str(raw.get("tts") or "")
    if not re.fullmatch(r"media_player\.\w+" if kind == "tts" else r"notify\.\w+", tid):
        return None
    if kind == "tts" and not re.fullmatch(r"tts\.\w+", tts):
        return None
    return {
        "kind": kind,
        "id": tid,
        "tts": tts if kind == "tts" else "",
        "speaker": kind == "tts" or bool(raw.get("speaker")),
    }


def _clean_quiet(raw: Any) -> dict[str, str] | None:
    """From when to when speakers say nothing."""
    if not isinstance(raw, Mapping):
        return None
    times = [str(raw.get(k) or "") for k in ("from", "to")]
    if not all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x) for x in times) or times[0] == times[1]:
        return None
    return {"from": times[0], "to": times[1]}


class TimerStore:
    """Plans and targets; the running session is in ``session``."""

    @staticmethod
    def _clean_timer(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, Mapping) else {}
        plans: dict[str, dict[str, Any]] = {}
        for e in raw.get("plans") if isinstance(raw.get("plans"), list) else []:
            if (plan := clean_plan(e)) is not None:
                plans.setdefault(plan["id"], plan)
        targets: dict[tuple[str, str], dict[str, Any]] = {}
        for e in raw.get("targets") if isinstance(raw.get("targets"), list) else []:
            if (target := _clean_target(e)) is not None:
                targets.setdefault((target["kind"], target["id"]), target)
        return {
            "plans": list(plans.values())[: MAX_PLANS + len(BUILTIN)],
            "default": str(raw.get("default") or "")[:20],
            "last": str(raw.get("last") or "")[:20],
            "targets": list(targets.values())[:MAX_TARGETS],
            "quiet": _clean_quiet(raw.get("quiet")),
        }

    def plans(self) -> list[dict[str, Any]]:
        """The ones that come with Mixmaker, as the user changed them, then the own ones."""
        saved = {p["id"]: p for p in self.timer["plans"]}
        first = [{**saved.pop(b["id"], b), "builtin": True} for b in BUILTIN]
        changed = {p["id"] for p in self.timer["plans"]}
        for plan in first:
            plan["changed"] = plan["id"] in changed
        return [*first, *({**p, "builtin": False, "changed": False} for p in saved.values())]

    def save_plan(self, raw: Mapping[str, Any]) -> dict[str, Any]:
        """Add a plan (without an id) or change one; ``ValueError`` when it is none or there are too many."""
        known = {p["id"] for p in self.plans()}
        pid = str(raw.get("id") or "")
        if pid and pid not in known:
            raise ValueError("Unknown plan")
        builtin = {b["id"] for b in BUILTIN}
        if not pid and len(known - builtin) >= MAX_PLANS:
            raise ValueError("Too many plans")
        plan = clean_plan({**raw, "id": pid or uuid.uuid4().hex[:8]})
        if plan is None or (not plan["name"] and plan["id"] not in builtin):
            raise ValueError("A plan needs a name and a step")
        rest = [p for p in self.timer["plans"] if p["id"] != plan["id"]]
        at = next((i for i, p in enumerate(self.timer["plans"]) if p["id"] == plan["id"]), len(rest))
        self.timer["plans"] = [*rest[:at], plan, *rest[at:]]
        self._save(notify=False, shelf=False)
        return plan

    def delete_plan(self, pid: str) -> bool:
        """An own plan goes, one that comes with Mixmaker is as it was."""
        kept = [p for p in self.timer["plans"] if p["id"] != pid]
        if len(kept) == len(self.timer["plans"]):
            return False
        self.timer["plans"] = kept
        left = {p["id"] for p in self.plans()}
        for key in ("default", "last"):
            if self.timer[key] not in left:
                self.timer[key] = ""
        self._save(notify=False, shelf=False)
        return True

    def set_timer(self, **changes: Any) -> None:
        """``default``, ``last``, ``targets`` or ``quiet``."""
        self.timer = self._clean_timer({**self.timer, **changes})
        self._save(notify=False, shelf=False)

    def set_session(self, session: dict[str, Any] | None, *, ended: bool = False) -> None:
        """Remember the running session, or that it is over."""
        if ended:
            self.last_session, self.session = session, None
        else:
            self.session = session
        self._save(notify=False, shelf=False)
