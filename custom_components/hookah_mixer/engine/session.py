"""The timers of a session: plans, and how a running one moves on.

A plan is a list of steps. Every step has the minutes since the step before and what to say then. A coal plan may
start again at ``loop`` (turn, ash, replace, turn ...), an e-HMD plan has temperatures and ends with its last step.

A running session is a plain dictionary, so it can be saved as it is. Times are seconds since 1970. ``advance`` moves
it to the present: the next step counts from the time the last one was due, not from when somebody looked, so the
timers stay exact over a restart.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from math import isfinite
import re
from typing import Any

KINDS = ("coal", "ehmd")
SAYS = ("turn", "ready", "heated", "ash", "replace", "hot", "lower", "done", "own")
MAX_STEPS = 12
MAX_PLANS = 12
MAX_PLAN_NAME = 40
MAX_TEXT = 120
MAX_MINUTES = 240
MAX_HOURS = 12  # a session nobody ended
SMOKE_HOURS = 4  # after the last step
MAX_LOG = 200


def _step(minutes: int, say: str, temp: int | None = None, wait: bool = False) -> dict[str, Any]:
    return {"minutes": minutes, "say": say, "temp": temp, "wait": wait, "text": ""}


# the times of the coal plans are a starting point, everybody's coals are different
BUILTIN: tuple[dict[str, Any], ...] = (
    {
        "id": "coal-natural",
        "name": "",
        "kind": "coal",
        "start_temp": None,
        "head_id": None,
        "loop": 3,
        "steps": [
            _step(5, "turn"),
            _step(4, "ready", wait=True),
            _step(5, "heated"),
            _step(15, "ash"),
            _step(15, "ash"),
            _step(15, "replace", wait=True),
        ],
    },
    {
        "id": "coal-quick",
        "name": "",
        "kind": "coal",
        "start_temp": None,
        "head_id": None,
        "loop": 2,
        "steps": [_step(3, "ready", wait=True), _step(5, "heated"), _step(10, "ash"), _step(15, "replace", wait=True)],
    },
    {
        "id": "ehmd",
        "name": "",
        "kind": "ehmd",
        "start_temp": 310,
        "head_id": None,
        "loop": None,
        "steps": [_step(8, "hot", 310), _step(5, "lower", 285), _step(5, "done", 265)],
    },
)

TEXTS: dict[str, dict[str, str]] = {
    "de": {
        "turn": "Kohlen wenden",
        "ready": "Die Kohlen sind fertig, leg sie auf den Kopf",
        "heated": "Der Kopf ist heiß, du kannst rauchen",
        "ash": "Kohlen drehen und abaschen",
        "replace": "Zeit für neue Kohlen",
        "hot": "Der E-HMD ist aufgeheizt",
        "lower": "Jetzt herunterdrehen",
        "lower_t": "Jetzt auf {t} Grad herunterdrehen",
        "done": "Das Anrauchen ist fertig",
        "done_t": "Das Anrauchen ist fertig, auf {t} Grad herunterdrehen",
        "own": "Der nächste Schritt ist dran",
        "test": "Das ist ein Test von Mixmaker",
        "do_done": "Erledigt",
        "do_more": "5 Minuten mehr",
        "do_end": "Beenden",
    },
    "en": {
        "turn": "Turn the coals",
        "ready": "The coals are ready, put them on the bowl",
        "heated": "The bowl is hot, you can smoke",
        "ash": "Rotate the coals and remove the ash",
        "replace": "Time for new coals",
        "hot": "The e-HMD has heated up",
        "lower": "Turn it down now",
        "lower_t": "Turn it down to {t} degrees now",
        "done": "The heat-up phase is done",
        "done_t": "The heat-up phase is done, turn it down to {t} degrees",
        "own": "The next step is due",
        "test": "This is a test from Mixmaker",
        "do_done": "Done",
        "do_more": "5 more minutes",
        "do_end": "End",
    },
}


def step_text(step: Mapping[str, Any], lang: str) -> str:
    """What to say at a step."""
    if step.get("text"):
        return str(step["text"])
    words, say = TEXTS["de" if lang == "de" else "en"], str(step["say"])
    if step.get("temp") and f"{say}_t" in words:
        return words[f"{say}_t"].replace("{t}", str(step["temp"]))
    return words[say]


def _whole(value: Any, low: int, high: int) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or not isfinite(value):
        return None
    return max(low, min(high, round(value)))


def clean_plan(raw: Any) -> dict[str, Any] | None:
    """A plan as it is saved, or nothing when it has no usable step."""
    if not isinstance(raw, Mapping) or raw.get("kind") not in KINDS or not isinstance(raw.get("steps"), list):
        return None
    pid = str(raw.get("id") or "")
    if not re.fullmatch(r"[0-9a-z-]{1,20}", pid):
        return None
    heat = raw["kind"] == "ehmd"
    steps = []
    for e in raw["steps"][:MAX_STEPS]:
        minutes = _whole(e.get("minutes"), 1, MAX_MINUTES) if isinstance(e, Mapping) else None
        if minutes is None or e.get("say") not in SAYS:
            continue
        steps.append(
            {
                "minutes": minutes,
                "say": e["say"],
                "temp": _whole(e.get("temp"), 50, 600) if heat else None,
                "wait": bool(e.get("wait")) and not heat,
                "text": " ".join(str(e.get("text") or "").split())[:MAX_TEXT],
            }
        )
    if not steps:
        return None
    loop = _whole(raw.get("loop"), 0, MAX_STEPS)
    head = str(raw.get("head_id") or "")
    return {
        "id": pid,
        "name": " ".join(str(raw.get("name") or "").split())[:MAX_PLAN_NAME],
        "kind": raw["kind"],
        "start_temp": _whole(raw.get("start_temp"), 50, 600) if heat else None,
        "head_id": head[:40] or None,
        "loop": loop if loop is not None and loop < len(steps) and not heat else None,
        "steps": steps,
    }


# ---- a running session ----
def new_session(sid: str, plan: Mapping[str, Any], mix: dict[str, Any] | None, now: float) -> dict[str, Any]:
    """All steps of ``plan`` from now on."""
    return {
        "id": sid,
        "plan": deepcopy(dict(plan)),
        "mix": mix,
        "started": now,
        "index": 0,
        "since": now,  # when the running step began
        "due": now + plan["steps"][0]["minutes"] * 60,
        "state": "running",  # running, waiting (for "Done"), paused, smoking (after the last step), ended
        "left": None,  # seconds, while paused
        "paused": 0.0,  # seconds, all pauses together
        "stopped": None,  # when the pause began
        "ended": None,
        "log": [],
    }


def _begin(session: dict[str, Any], start: float) -> None:
    """The step after the present one starts at ``start``."""
    plan = session["plan"]
    index = session["index"] + 1
    if index >= len(plan["steps"]):
        if plan["loop"] is None:
            session.update(state="smoking", due=None, since=start)
            return
        index = plan["loop"]
    session.update(state="running", index=index, since=start, due=start + plan["steps"][index]["minutes"] * 60)


def limit(session: Mapping[str, Any]) -> float | None:
    """When a session that nobody ends is over."""
    if session["state"] == "paused":
        return None
    last = session["started"] + session["paused"] + MAX_HOURS * 3600
    return min(last, session["since"] + SMOKE_HOURS * 3600) if session["state"] == "smoking" else last


def next_time(session: Mapping[str, Any]) -> float | None:
    """When something happens again."""
    end = limit(session) if session["state"] != "ended" else None
    if end is None:
        return None
    return min(end, session["due"]) if session["state"] == "running" else end


def advance(session: dict[str, Any], now: float) -> list[dict[str, Any]]:
    """Everything that was due until ``now``; the steps that were reached, oldest first."""
    reached = []
    while (due := next_time(session)) is not None and due <= now:
        if due == limit(session):
            session.update(state="ended", ended=due, due=None)
            break
        step = session["plan"]["steps"][session["index"]]
        reached.append({**step, "index": session["index"], "at": due})
        _note(session, "step", due)
        if step["wait"]:
            session.update(state="waiting", since=due, due=None)
        else:
            _begin(session, due)
    return reached


def _note(session: dict[str, Any], what: str, at: float) -> None:
    session["log"] = [*session["log"], {"what": what, "index": session["index"], "at": at}][-MAX_LOG:]


def act(session: dict[str, Any], what: str, now: float, minutes: int = 0) -> bool:
    """``done``, ``skip``, ``extend``, ``pause``, ``resume`` or ``end``; ``False`` when it does not fit now."""
    state = session["state"]
    if state == "ended":
        return False
    if what == "end":
        if state == "paused":
            session["paused"] += now - session["stopped"]
        session.update(state="ended", ended=now, due=None, left=None, stopped=None)
        return True
    if what == "resume" and state == "paused":
        pause = now - session["stopped"]
        session["paused"] += pause
        session.update(state="running", since=session["since"] + pause, due=now + session["left"])
        session.update(left=None, stopped=None)
        return True
    if state == "waiting" and what in ("done", "skip"):
        _note(session, "done", now)
        _begin(session, now)
        return True
    if state == "waiting" and what == "extend":  # remind me again
        session.update(state="running", due=now + minutes * 60)
        return True
    if state != "running":
        return False
    if what == "extend":
        session["due"] = max(now, session["due"] + minutes * 60)
        return True
    if what == "skip":
        _note(session, "skip", now)
        _begin(session, now)
        return True
    if what == "pause":
        session.update(state="paused", left=max(0.0, session["due"] - now), due=None, stopped=now)
        return True
    return False


def temperature(session: Mapping[str, Any]) -> int | None:
    """What the e-HMD should be set to now: the temperature of the last step that was reached."""
    plan = session["plan"]
    temp = plan["start_temp"]
    seen = len(plan["steps"]) if session["state"] == "smoking" else session["index"]
    for step in plan["steps"][:seen]:
        temp = step["temp"] or temp
    return temp


def clean_session(raw: Any) -> dict[str, Any] | None:
    """A session from the storage; one that does not fit together is gone."""
    if not isinstance(raw, Mapping) or (plan := clean_plan(raw.get("plan"))) is None:
        return None
    number = lambda v: isinstance(v, int | float) and not isinstance(v, bool) and isfinite(v)  # noqa: E731
    session = {**new_session(str(raw.get("id") or "")[:20], plan, None, 0.0), **{k: raw.get(k) for k in raw}}
    session["plan"] = plan
    mix, state, index = raw.get("mix"), raw.get("state"), raw.get("index")
    session["mix"] = mix if isinstance(mix, dict) and isinstance(mix.get("ids"), list) else None
    session["log"] = [e for e in raw["log"] if isinstance(e, dict)] if isinstance(raw.get("log"), list) else []
    fits = (
        isinstance(index, int)
        and 0 <= index < len(plan["steps"])
        and all(number(session[k]) for k in ("started", "since", "paused"))
        and state in ("running", "waiting", "paused", "smoking", "ended")
        and (state != "running" or number(session["due"]))
        and (state != "paused" or (number(session["left"]) and number(session["stopped"])))
        and (state != "ended" or number(session["ended"]))
    )
    return session if fits else None
