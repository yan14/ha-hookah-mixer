"""The timers of a session: plans, and how a running one moves on.

A plan is a list of steps. Every step has the minutes since the step before and what to say then. A coal plan may
start again at ``loop`` (turn, ash, replace, turn ...), an e-HMD plan has temperatures and ends with its last step.
Where the device does the heating itself, a round ends with ``over`` and the plan waits for the next one.

A running session is a plain dictionary, so it can be saved as it is. Times are seconds since 1970. ``advance`` moves
it to the present: the next step counts from the time the last one was due, not from when somebody looked, so the
timers stay exact over a restart.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from copy import deepcopy
from math import isfinite
import re
from typing import Any

KINDS = ("coal", "ehmd")
SAYS = ("turn", "ready", "heated", "ash", "replace", "hot", "lower", "done", "last", "over", "own")
MAX_STEPS = 12
MAX_PLANS = 12
MAX_PLAN_NAME = 40
MAX_TEXT = 120
MAX_COALS = 60
MAX_MINUTES = 240
MAX_HOURS = 12  # a session nobody ended
SMOKE_HOURS = 4  # after the last step
ROUND_HOURS = 1  # a device that has switched itself off waits for the next round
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
        "coals": "",
        "layout": "",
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
        "coals": "",
        "layout": "",
        "loop": 2,
        "steps": [_step(3, "ready", wait=True), _step(5, "heated"), _step(10, "ash"), _step(15, "replace", wait=True)],
    },
    {
        "id": "ehmd",
        "name": "",
        "kind": "ehmd",
        "start_temp": 310,
        "head_id": None,
        "coals": "",
        "layout": "",
        "loop": None,
        "steps": [_step(8, "hot", 310), _step(5, "lower", 285), _step(5, "done", 265)],
    },
    {  # Auto of the Xkah Lite and Classic of the Xkah Pro: 8 minutes of preheat, 50 of smoking, a beep 3 before the end
        "id": "xkah-auto",
        "name": "",
        "kind": "ehmd",
        "start_temp": None,
        "head_id": None,
        "coals": "",
        "layout": "",
        "loop": 0,
        "steps": [_step(8, "hot"), _step(47, "last"), _step(3, "over", wait=True)],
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
        "last": "Die Runde ist gleich vorbei",
        "over": "Die Runde ist vorbei, neu starten oder einen neuen Pod einlegen",
        "own": "Der nächste Schritt ist dran",
        "test": "Das ist ein Test von Mixmaker",
        "do_done": "Erledigt",
        "do_next": "Nächste Runde",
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
        "last": "The round is almost over",
        "over": "The round is over, start again or put in a new pod",
        "own": "The next step is due",
        "test": "This is a test from Mixmaker",
        "do_done": "Done",
        "do_next": "Next round",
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
                "wait": bool(e.get("wait")),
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
        **{k: "" if heat else " ".join(str(raw.get(k) or "").split())[:MAX_COALS] for k in ("coals", "layout")},
        "loop": loop if loop is not None and loop < len(steps) else None,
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
        "since": now,  # when the present state began
        "began": now,  # when the running step began; stays while it is put off
        "due": now + plan["steps"][0]["minutes"] * 60,
        "state": "running",  # running, waiting (for "Done"), paused, smoking (after the last step), ended
        "left": None,  # seconds, while paused
        "paused": 0.0,  # seconds, all pauses together
        "stopped": None,  # when the pause began
        "ended": None,
        "log": [],
        "spent": [],  # how long each step really took: index, began, minutes
    }


def _begin(session: dict[str, Any], start: float) -> None:
    """The step after the present one starts at ``start``."""
    plan = session["plan"]
    index = session["index"] + 1
    if index >= len(plan["steps"]):
        if plan["loop"] is None:
            session.update(state="smoking", due=None, since=start, began=start)
            return
        index = plan["loop"]
    session.update(
        state="running", index=index, since=start, began=start, due=start + plan["steps"][index]["minutes"] * 60
    )


def round_over(session: Mapping[str, Any]) -> bool:
    """The device has ended its programme and waits for another round."""
    return session["state"] == "waiting" and session["plan"]["steps"][session["index"]]["say"] == "over"


def limit(session: Mapping[str, Any]) -> float | None:
    """When a session that nobody ends is over."""
    if session["state"] == "paused":
        return None
    last = session["started"] + session["paused"] + MAX_HOURS * 3600
    if round_over(session):
        return min(last, session["since"] + ROUND_HOURS * 3600)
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
        _spent(session, due)
        if step["wait"]:
            session.update(state="waiting", since=due, due=None)
        else:
            _begin(session, due)
    return reached


def _note(session: dict[str, Any], what: str, at: float) -> None:
    session["log"] = [*session["log"], {"what": what, "index": session["index"], "at": at}][-MAX_LOG:]


def _spent(session: dict[str, Any], at: float) -> None:
    """The running step took until ``at``; one that was put off counts once, with all of its time."""
    entry = {"index": session["index"], "began": session["began"], "minutes": round((at - session["began"]) / 60, 1)}
    rest = [e for e in session["spent"] if e["began"] != entry["began"]]
    session["spent"] = [*rest, entry][-MAX_LOG:]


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
        _note(session, "resume", now)
        session["began"] += pause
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
        _spent(session, now)
        _begin(session, now)
        return True
    if what == "pause":
        _note(session, "pause", now)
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


def helper_due(session: Mapping[str, Any], until: str) -> float | None:
    """When the next step ``until`` is due (``every``: the running one); unknown behind a step that waits."""
    if session["state"] != "running":
        return None
    plan, index, at = session["plan"], session["index"], session["due"]
    for _ in range(2 * MAX_STEPS):
        step = plan["steps"][index]
        if until in ("every", step["say"]):
            return at
        index += 1
        if index >= len(plan["steps"]):
            index = plan["loop"]
        if step["wait"] or index is None:
            return None
        at += plan["steps"][index]["minutes"] * 60
    return None


def _rounds(session: Mapping[str, Any], minutes: Callable[[float, float], float]) -> dict[str, Any]:
    """The first preheat, and the smoking of all rounds; the time between two rounds is neither."""
    steps, begin, heating = session["plan"]["steps"], session["started"], True
    start, smoke = None, 0.0
    for e in session["log"]:
        say = steps[e["index"]]["say"]
        if e["what"] in ("step", "skip") and say == "hot":
            start = minutes(begin, e["at"]) if start is None else start
            begin, heating = e["at"], False
        elif say == "over" and begin is not None and e["what"] in ("step", "skip"):
            smoke += 0.0 if heating else minutes(begin, e["at"])
            begin, heating = (None, True) if e["what"] == "step" else (e["at"], True)
        elif say == "over" and e["what"] == "done":
            begin = e["at"]
    if begin is not None:
        rest = minutes(begin, session["ended"])
        if not heating:
            smoke += rest
        elif start is None:
            start = rest
    return {
        k: {"steps": [{"minutes": round(m), "deg": None}] if round(m or 0) >= 1 else []}
        for k, m in (("start", start), ("smoke", smoke))
    }


def diary_of(session: Mapping[str, Any]) -> dict[str, Any]:
    """An ended session in the words of the diary: heat-up and smoking with their real times, without pauses."""
    plan, end = session["plan"], session["ended"]
    steps = plan["steps"]
    pauses: list[tuple[float, float]] = []
    begin = None
    done: list[tuple[int, float]] = []
    for e in session["log"]:
        if e["what"] == "pause":
            begin = e["at"]
        elif e["what"] == "resume" and begin is not None:
            pauses.append((begin, e["at"]))
            begin = None
        elif e["what"] in ("done", "skip") or (e["what"] == "step" and not steps[e["index"]]["wait"]):
            done.append((e["index"], e["at"]))
    if begin is not None:
        pauses.append((begin, end))

    def minutes(a: float, b: float) -> float:
        return (b - a - sum(max(0.0, min(b, y) - max(a, x)) for x, y in pauses)) / 60

    if any(s["say"] == "over" for s in steps):
        return {"device": "ehmd", **_rounds(session, minutes)}
    if plan["kind"] == "ehmd":
        phases: dict[str, list[list[Any]]] = {"start": [], "smoke": []}
        last = next((i for i, s in enumerate(steps) if s["say"] == "done"), len(steps) - 1)
        now, temp, phase = session["started"], plan["start_temp"], "start"
        for index, at in [*done, (-1, end)]:
            took, part = minutes(now, at), phases[phase]
            if part and part[-1][1] == temp:
                part[-1][0] += took
            else:
                part.append([took, temp])
            if index >= 0:
                now, temp = at, steps[index]["temp"] or temp
                phase = "smoke" if index >= last else phase
        return {
            "device": "ehmd",
            **{
                k: {"steps": [{"minutes": round(m), "deg": t} for m, t in part if round(m) >= 1]}
                for k, part in phases.items()
            },
        }
    ready = next((at for i, at in done if steps[i]["say"] == "ready"), session["started"])
    hot = next((at for i, at in done if steps[i]["say"] == "heated" and at >= ready), None)
    coals = {k: plan[k] for k in ("coals", "layout") if plan[k]}
    start = {**coals, "minutes": round(minutes(ready, hot))} if hot is not None else {}
    fresh = sum(1 for e in session["log"] if e["what"] == "done" and steps[e["index"]]["say"] == "replace")
    found = {"device": "", "start": start, "smoke": {**coals, "minutes": round(minutes(hot or ready, end))}}
    return {**found, "fresh": fresh} if fresh else found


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
    if not number(session["began"]) or "began" not in raw:  # before 1.12
        session["began"] = session["since"]
    session["spent"] = [
        e
        for e in (raw["spent"] if isinstance(raw.get("spent"), list) else [])
        if isinstance(e, dict) and isinstance(e.get("index"), int) and number(e.get("minutes")) and "began" in e
    ]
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
