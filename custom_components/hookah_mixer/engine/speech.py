"""A mix as a sentence that a voice assistant can read out. Pure Python."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

WORDS = {
    "de": {
        "day": "Heute passt: {mix}.",
        "last": "Zuletzt hattest du: {mix}.",
        "saved": "Der Mix besteht aus {mix}.",
        "none": "Gerade habe ich keinen Mix für dich.",
        "gram": "{n} Gramm {name}",
        "share": "{n} Prozent {name}",
        "total": " Zusammen {n} Gramm.",
        "and": " und ",
    },
    "en": {
        "day": "This suits today: {mix}.",
        "last": "Last time you had: {mix}.",
        "saved": "The mix is {mix}.",
        "none": "I have no mix for you right now.",
        "gram": "{n} grams of {name}",
        "share": "{n} percent {name}",
        "total": " {n} grams altogether.",
        "and": " and ",
    },
}


def _number(value: float, lang: str) -> str:
    text = f"{round(value, 1):g}"
    return text.replace(".", ",") if lang == "de" else text


def list_of(mix: Mapping[str, Any], lang: str) -> str:
    """The tobaccos with their grams (or shares), as they are spoken."""
    words = WORDS[lang]
    parts = []
    for t in mix["tobaccos"]:
        kind, value = ("gram", t["grams"]) if t["grams"] is not None else ("share", t["share"])
        parts.append(words[kind].format(n=_number(value, lang), name=t["name"]) if value is not None else t["name"])
    return words["and"].join([", ".join(parts[:-1]), parts[-1]]) if len(parts) > 1 else "".join(parts)


def say_mix(mix: Mapping[str, Any] | None, kind: str, lang: str) -> str:
    """The whole answer. Neither the name of the mix nor guests are in it, others may be listening."""
    words = WORDS[lang]
    if not mix or not mix["tobaccos"]:
        return words["none"]
    text = words[kind if kind in ("day", "last") else "saved"].format(mix=list_of(mix, lang))
    if mix["total_g"] and all(t["grams"] is not None for t in mix["tobaccos"]):
        text += words["total"].format(n=_number(mix["total_g"], lang))
    return text
