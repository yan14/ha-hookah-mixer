"""Reading saved data: every version of the storage file and every backup goes through here."""

from __future__ import annotations

from datetime import timedelta
import re
from typing import Any
import uuid

from homeassistant.util import dt as dt_util

from ..engine import (
    BASES,
    TASTES,
    clean_notes,
    clean_origin,
    clean_strength,
    clean_wishes,
    parse_template,
    template_json,
)
from .common import (
    BOOKING_DAYS,
    DEFAULT_LOW_G,
    DEFAULT_PACK_G,
    DIARY_DEVICES,
    DIARY_HEADS,
    EVENT_KINDS,
    MAX_BOOKINGS,
    MAX_BOX_NAME,
    MAX_DIARY,
    MAX_DIARY_DESC,
    MAX_DIARY_RESULT,
    MAX_DIARY_TEXT,
    MAX_EVENTS,
    MAX_EVENTS_PER_TOBACCO,
    MAX_GUEST_NAME,
    MAX_GUESTS,
    MAX_HEAD_COUNT,
    MAX_HEAD_NAME,
    MAX_HEADS,
    MAX_NAME,
    MAX_NOTE,
    MAX_STEPS,
    MAX_TASTES,
    MAX_TEMPLATE_NAME,
    MAX_TEMPLATES,
    MAX_VARIANTS,
    MIXER_VIEWS,
    TIP_DEVICES,
    _number,
    entry_key,
)


class SavedData:
    """Only the shape is checked and repaired; unusable parts are left out."""

    # ---- everything the user entered: saved, exported and restored in the same shape ----
    @classmethod
    def _clean_mixes(cls, raw: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The saved mixes, and the generated ones that versions before 0.8.0 stored as well."""
        mixes: dict[str, dict[str, Any]] = {}
        legacy: list[dict[str, Any]] = []
        for entry in raw if isinstance(raw, list) else []:
            if not (isinstance(entry, dict) and isinstance(entry.get("ids"), list) and len(entry["ids"]) >= 2):
                continue
            ids = [str(i) for i in entry["ids"]]
            shares = entry.get("shares")
            if not (isinstance(shares, list) and len(shares) == len(ids) and all(_number(x) for x in shares)):
                shares = None
            total = entry.get("total_g")
            rating, count, variant = entry.get("rating"), entry.get("count"), entry.get("variant")
            kept = {
                "ids": ids,
                "shares": shares,
                "total_g": total if _number(total) and 0 < total <= 1000 else None,
                "rating": max(0, min(5, int(rating))) if _number(rating) else 0,
                "favorite": bool(entry.get("favorite")),
                "ts": str(entry.get("ts") or ""),
                "mixed_ts": str(entry.get("mixed_ts") or (entry.get("ts") if entry.get("count") else "") or ""),
                "count": max(0, int(count)) if _number(count) else 0,
                "name": " ".join(str(entry.get("name") or "").split())[:MAX_NAME],
                "note": str(entry.get("note") or "").strip()[:MAX_NOTE],
                "diary": cls._clean_diary(entry.get("diary")),
                "variant": int(variant) if _number(variant) and 0 < variant <= MAX_VARIANTS else 0,
                "of": str(entry.get("of") or ""),
                "sets": cls._clean_sets(entry.get("sets")),  # new in 1.41
            }
            untouched = not any(kept[f] for f in ("rating", "favorite", "name", "note", "diary", "of", "sets"))
            if "suggested" in entry:
                kept["suggested"] = bool(entry["suggested"]) and untouched and not kept["count"]
            else:
                # before 1.4.0 every suggestion counted as mixed once, and a diary entry did not count
                kept["suggested"] = untouched and kept["count"] <= 1
                kept["count"] = 0 if kept["suggested"] else max(kept["count"], len(kept["diary"]))
            if kept["suggested"]:
                kept["mixed_ts"] = ""
            # since 0.8.0 only mixes the user kept are saved; earlier versions also stored generated ones
            if any(kept[f] for f in ("rating", "favorite", "name", "note", "diary")) or entry.get("saved"):
                mixes[entry_key(kept)] = {**kept, "saved": True}
            else:
                legacy.append(kept)
        for key, mix in mixes.items():  # a variation belongs to an original, never to another variation
            root = mixes.get(mix["of"])
            if mix["of"] == key or root is None or root["of"]:
                mix["of"] = ""
        return list(mixes.values()), legacy

    @staticmethod
    def _clean_guests(raw: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            gid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_GUEST_NAME]
            if not re.fullmatch(r"[0-9a-z]{1,20}", gid) or not name or any(x["id"] == gid for x in out):
                continue
            dislikes = clean_wishes(e.get("dislikes"))
            likes = [w for w in clean_wishes(e.get("likes")) if w not in dislikes]
            out.append({"id": gid, "name": name, "likes": likes, "dislikes": list(dislikes)})
        return out[:MAX_GUESTS]

    @staticmethod
    def _clean_custom(raw: Any) -> dict[str, dict[str, Any]]:
        """Own tobaccos: a name is needed, everything else may be empty."""
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict) or not tid or not str(e.get("name") or "").strip():
                continue
            out[str(tid)] = {
                "brand": str(e.get("brand") or "").strip(),
                "name": str(e["name"]).strip(),
                "notes": list(clean_notes(e["notes"] if isinstance(e.get("notes"), list) else ())),
                "base": e.get("base") if e.get("base") in BASES else "",
                "strength": clean_strength(e.get("strength")),
                "origin": clean_origin(e.get("origin")),
            }
        return out

    @staticmethod
    def _clean_overrides(raw: Any) -> dict[str, dict[str, Any]]:
        """Changes to tobaccos of the dataset; a field that is not there keeps the value of the dataset."""
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict):
                continue
            clean: dict[str, Any] = {}
            if isinstance(e.get("notes"), list):
                clean["notes"] = list(clean_notes(e["notes"]))
            if "base" in e:
                clean["base"] = e["base"] if e["base"] in BASES else ""
            if "strength" in e:
                clean["strength"] = clean_strength(e["strength"])
            if "origin" in e:
                clean["origin"] = clean_origin(e["origin"])
            if clean:
                out[str(tid)] = clean
        return out

    @classmethod
    def clean_user_data(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Read user data (from the storage or a backup file); whatever is unusable is dropped."""
        owned = data.get("owned")
        settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
        areas, low, pack = settings.get("areas"), settings.get("low_g"), settings.get("pack_g")
        todo, view = str(settings.get("todo_list") or ""), settings.get("mixer_view")
        return {
            "owned": sorted({str(i) for i in owned}) if isinstance(owned, list) else [],
            "custom": cls._clean_custom(data.get("custom")),
            "overrides": cls._clean_overrides(data.get("overrides")),
            "mixes": cls._clean_mixes(data.get("mixes"))[0],
            "heads": cls._clean_heads(data.get("heads")),
            "templates": cls._clean_templates(data.get("templates")),
            "guests": cls._clean_guests(data.get("guests")),
            "events": cls._clean_events(data.get("events")),
            "extras": cls._clean_extras(data.get("extras")),
            "eans": cls._clean_eans(data.get("eans")),
            "larder_names": cls._clean_names(data["larder_names"])
            if "larder_names" in data
            else None,  # nor before 1.20.1
            "codes": cls._clean_codes(data["codes"]) if "codes" in data else None,  # not in backups before 1.9
            "bag": cls._clean_bag(data["bag"]) if "bag" in data else None,  # backups before 1.4.3 have none
            "timer": cls._clean_timer(data["timer"]) if "timer" in data else None,  # not in backups before 1.11
            "opinions": cls._clean_opinions(data["opinions"]) if "opinions" in data else None,  # nor before 1.13
            "habits": cls._clean_habits(data["habits"]) if "habits" in data else None,  # nor before 1.16
            "blocked": cls._clean_blocked(data["blocked"]) if "blocked" in data else None,
            "boxes": cls._clean_boxes(data["boxes"]) if "boxes" in data else None,  # nor before 1.27
            "ready": cls._clean_boxes(data["ready"], names=False) if "ready" in data else None,  # nor before 1.32
            "menu": cls._clean_menu(data["menu"]) if "menu" in data else None,  # nor before 1.33
            "collections": cls._clean_collections(data["collections"]) if "collections" in data else None,
            "bin": cls._clean_bin(data["bin"]) if "bin" in data else None,  # both are new in 1.41
            "tuning": cls._clean_tuning(data["tuning"]) if "tuning" in data else None,  # nor before 1.40
            "visit": cls._clean_visit(data.get("visit")),
            "limit": cls._clean_limit(data["limit"]) if "limit" in data else None,  # nor before 1.43
            "care": cls._clean_care(data["care"]) if "care" in data else None,  # nor before 1.35
            "supplies": cls._clean_supplies(data["supplies"]) if "supplies" in data else None,  # nor before 1.36
            "own_stock": cls._clean_own_stock(data["own_stock"]) if "own_stock" in data else None,  # nor before 1.31
            "settings": {
                "use_larder": bool(settings.get("use_larder", True)),
                "areas": [str(a) for a in areas] if isinstance(areas, list) else [],
                "tips": cls._clean_tips(settings.get("tips")),
                "guests_count": settings.get("guests_count") is True,
                "low_g": float(low) if _number(low) and 0 < low <= 1000 else DEFAULT_LOW_G,
                "pack_g": float(pack) if _number(pack) and 1 <= pack <= 5000 else DEFAULT_PACK_G,
                "ai_entity": ai if (ai := str(settings.get("ai_entity") or "")).startswith("ai_task.") else "",
                "box_notify": settings.get("box_notify") is not False,
                "todo_list": todo if todo.startswith("todo.") else "",
                "mixer_view": view if view in MIXER_VIEWS else MIXER_VIEWS[0],
                "avoid": list(clean_wishes(settings.get("avoid"))),
            },
        }

    # ---- travel bag and shopping list ----
    @staticmethod
    def _clean_bag(raw: Any) -> dict[str, Any]:
        raw = raw if isinstance(raw, dict) else {}
        bowls, grams = raw.get("bowls"), raw.get("bowl_g")
        kept = (
            {str(k): min(99, int(n)) for k, n in bowls.items() if _number(n) and n >= 1}
            if isinstance(bowls, dict)
            else {}
        )
        return {"bowls": kept, "bowl_g": round(float(grams), 1) if _number(grams) and 1 <= grams <= 500 else None}

    # ---- own recipe templates ----
    @staticmethod
    def _clean_templates(raw: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict):
                continue
            tid, name = str(e.get("id") or ""), " ".join(str(e.get("name") or "").split())[:MAX_TEMPLATE_NAME]
            if not re.fullmatch(r"own-[0-9a-z]{1,20}", tid) or not name or any(x["id"] == tid for x in out):
                continue
            parsed = parse_template(tid, e.get("direction"), e.get("slots"))
            if parsed is not None:
                out.append({**template_json(parsed), "name": name})
        return out[:MAX_TEMPLATES]

    # ---- deductions in Larder that can be taken back ----
    @staticmethod
    def _clean_bookings(raw: Any) -> list[dict[str, Any]]:
        """Read the saved deductions; old and unusable ones go."""
        cutoff = (dt_util.utcnow() - timedelta(days=BOOKING_DAYS)).isoformat()
        out: list[dict[str, Any]] = []
        for b in raw if isinstance(raw, list) else []:
            if not isinstance(b, dict) or str(b.get("ts") or "") < cutoff or not isinstance(b.get("items"), list):
                continue
            items = [
                {"id": str(i["id"]), "grams": float(i.get("grams") or 0), "undo_id": str(i["undo_id"])}
                for i in b["items"]
                if isinstance(i, dict) and i.get("id") and i.get("undo_id")
            ]
            if items and b.get("id"):
                out.append(
                    {
                        "id": str(b["id"]),
                        "ts": str(b["ts"]),
                        "key": str(b.get("key") or ""),
                        "items": items,
                        "fresh": bool(b.get("fresh")),
                        "boxed": bool(b.get("boxed")),  # it went into a container and counts when that is smoked
                    }
                )
        return out[-MAX_BOOKINGS:]

    @staticmethod
    def _clean_events(raw: Any) -> list[dict[str, str]]:
        """Read the saved log; drop what is unusable and keep it within its limits."""
        events: list[dict[str, str]] = []
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, dict) or item.get("kind") not in EVENT_KINDS or not item.get("id"):
                continue
            events.append(
                {
                    "ts": str(item.get("ts") or ""),
                    "kind": str(item["kind"]),
                    "id": str(item["id"]),
                    "label": str(item.get("label") or item["id"])[:80],
                }
            )
        return SavedData._trim_events(events)

    @staticmethod
    def _trim_events(events: list[dict[str, str]]) -> list[dict[str, str]]:
        """Keep the newest events: at most a few per tobacco and a total cap."""
        kept: dict[str, int] = {}
        result: list[dict[str, str]] = []
        for event in reversed(events):
            kept[event["id"]] = kept.get(event["id"], 0) + 1
            if kept[event["id"]] <= MAX_EVENTS_PER_TOBACCO:
                result.append(event)
        return list(reversed(result[:MAX_EVENTS]))

    @staticmethod
    def _smoked(entry: dict[str, Any], times: int = 1) -> None:
        """Count a session with this mix (or take one back)."""
        entry["count"] = max(0, entry["count"] + times)
        if times > 0:
            entry["mixed_ts"], entry["suggested"] = dt_util.utcnow().isoformat(), False

    @staticmethod
    def _clean_tips(raw: Any) -> dict[str, Any]:
        """What you heat with, for the tips at a mix, and degrees you always want more or less."""
        raw = raw if isinstance(raw, dict) else {}
        device, offset = raw.get("device"), raw.get("offset")
        ok = device in TIP_DEVICES and type(offset) is int and -40 <= offset <= 40
        return {"device": device if device in TIP_DEVICES else "", "offset": offset if ok else 0}

    @staticmethod
    def _clean_heads(raw: Any) -> list[dict[str, Any]]:
        """Read the saved head profiles; drop what is unusable and keep exactly one default."""
        heads: list[dict[str, Any]] = []
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, dict):
                continue
            try:
                grams = round(float(item.get("grams")), 1)
                count = int(item.get("count") or 1)
            except (TypeError, ValueError, OverflowError):
                continue
            name = " ".join(str(item.get("name") or "").split())[:MAX_HEAD_NAME]
            if not name or not 0 < grams <= 200:
                continue
            heads.append(
                {
                    "id": str(item.get("id") or uuid.uuid4().hex[:8]),
                    "name": name,
                    "grams": grams,
                    "count": max(1, min(MAX_HEAD_COUNT, count)),
                    "default": bool(item.get("default")),
                }
            )
        heads = heads[:MAX_HEADS]
        if heads and not any(h["default"] for h in heads):
            heads[0]["default"] = True
        seen = False
        for h in heads:  # more than one default: the first one wins
            if h["default"] and seen:
                h["default"] = False
            seen = seen or h["default"]
        return heads

    @staticmethod
    def _clean_phase(raw: Any) -> dict[str, Any]:
        """One phase of a session (heat-up or smoking): coals and layout, or the temperature steps of an e-HMD."""
        raw = raw if isinstance(raw, dict) else {}
        steps: list[dict[str, int | None]] = []
        for step in raw.get("steps") if isinstance(raw.get("steps"), list) else []:
            if not isinstance(step, dict):
                continue
            minutes, deg = step.get("minutes"), step.get("deg")
            if _number(minutes) or _number(deg):
                steps.append(
                    {
                        "minutes": max(0, min(600, int(minutes))) if _number(minutes) else None,
                        "deg": max(50, min(500, int(deg))) if _number(deg) else None,
                    }
                )
        minutes = raw.get("minutes")
        phase: dict[str, Any] = {
            "coals": " ".join(str(raw.get("coals") or "").split())[:MAX_DIARY_TEXT],
            "layout": " ".join(str(raw.get("layout") or "").split())[:MAX_DIARY_TEXT],
            "minutes": max(0, min(600, int(minutes))) if _number(minutes) else None,
            "steps": steps[:MAX_STEPS],
        }
        return phase

    @staticmethod
    def _phase_empty(phase: dict[str, Any]) -> bool:
        return not (phase["coals"] or phase["layout"] or phase["minutes"] is not None or phase["steps"])

    @staticmethod
    def _clean_booked(raw: Any) -> dict[str, Any] | None:
        """What was deducted for a session: grams, cost, the booking and whether it was taken back."""
        if not isinstance(raw, dict) or not _number(raw.get("grams")) or not 0 < raw["grams"] <= 5000:
            return None
        cost = raw.get("cost")
        return {
            "id": str(raw.get("id") or "")[:40],
            "grams": round(float(raw["grams"]), 1),
            "cost": round(float(cost), 2) if _number(cost) and cost >= 0 else None,
            "undone": raw["undone"] if raw.get("undone") in ("part", "all") else "",
        }

    @classmethod
    def _entry_empty(cls, entry: dict[str, Any]) -> bool:
        """Nothing written down (a deduction alone is no description)."""
        setup = entry["setup"]
        return not (
            entry["result"]
            or entry["stars"]
            or entry["taste"]
            or setup["device"]
            or setup["head"]
            or setup["head_desc"]
            or not cls._phase_empty(entry["start"])
            or not cls._phase_empty(entry["smoke"])
        )

    @staticmethod
    def _clean_taste(raw: Any) -> dict[str, str]:
        """Which flavours came through (``yes``), or were too ``much`` or too ``little``."""
        found = raw.items() if isinstance(raw, dict) else ()
        return {str(n)[:40]: how for n, how in list(found)[:MAX_TASTES] if n and how in TASTES}

    @classmethod
    def _clean_diary(cls, raw: Any) -> list[dict[str, Any]]:
        """Diary entries of a mix, oldest first: setup, heat-up, smoking and a short result.

        Entries of 0.16 (coal, coals, heat, minutes, result) become one free text in ``result``.
        """
        out: list[dict[str, Any]] = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict) or not e.get("ts"):
                continue
            setup = e.get("setup") if isinstance(e.get("setup"), dict) else {}
            result = str(e.get("result") or "").strip()
            if "coal" in e or "heat" in e:  # the old shape
                old = [
                    f"{e.get('coal')}" + (f" x{e['coals']}" if e.get("coals") else "") if e.get("coal") else "",
                    str(e.get("heat") or ""),
                    f"{e['minutes']} min" if isinstance(e.get("minutes"), int | float) else "",
                    result,
                ]
                result = " · ".join(x for x in old if x)
            device, head = str(setup.get("device") or ""), str(setup.get("head") or "")
            out.append(
                {
                    "ts": str(e["ts"]),
                    "setup": {
                        "device": device if device in DIARY_DEVICES else "",
                        "head": head if head in DIARY_HEADS else "",
                        "head_desc": " ".join(str(setup.get("head_desc") or "").split())[:MAX_DIARY_DESC],
                    },
                    "start": cls._clean_phase(e.get("start")),
                    "smoke": cls._clean_phase(e.get("smoke")),
                    "result": result[:MAX_DIARY_RESULT],
                    "booked": cls._clean_booked(e.get("booked")),
                    "box": " ".join(str(e.get("box") or "").split())[:MAX_BOX_NAME],  # smoked from this container
                    "later": e.get("later") is True,  # mixed before, so a deduction was no session yet
                    "fresh": e["fresh"] if type(e.get("fresh")) is int and 0 < e["fresh"] <= 20 else 0,  # new coals
                    "stars": e["stars"] if type(e.get("stars")) is int and 1 <= e["stars"] <= 5 else 0,
                    "taste": cls._clean_taste(e.get("taste")),
                    "guests": cls._clean_answers(e.get("guests")),
                    "guessed": cls._clean_guessed(e.get("guessed")),
                    "shares": {  # what it was smoked with; not known before 1.40
                        str(i): round(float(v), 1)
                        for i, v in (e["shares"].items() if isinstance(e.get("shares"), dict) else ())
                        if _number(v) and 0 <= v <= 100
                    },
                    # what a friend brought along for it; new in 1.44
                    "brought": [str(i) for i in e["brought"]][:6] if isinstance(e.get("brought"), list) else [],
                }
            )
        return out[-MAX_DIARY:]

    @staticmethod
    def _clean_extras(raw: Any) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for tid, e in raw.items() if isinstance(raw, dict) else []:
            if not isinstance(e, dict):
                continue
            clean: dict[str, Any] = {}
            opened = str(e.get("opened") or "")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", opened):
                clean["opened"] = opened
            for field, top in (("price", 10000.0), ("pack_g", 5000.0)):
                value = e.get(field)
                if _number(value) and 0 < value <= top:
                    clean[field] = round(float(value), 2)
            if clean:
                out[str(tid)] = clean
        return out
