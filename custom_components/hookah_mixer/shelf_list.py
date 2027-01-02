"""A list of tobaccos for a friend: brand, name, flavours and leaf, nothing else. And reading such a list again.

What comes in is from somebody else: a code of Mixmaker, an exported shelf, or plain lines of text. Only names,
flavours and the leaf are taken out of it, whatever else is in there.
"""

from __future__ import annotations

import base64
from collections.abc import Iterable
import json
import re
from typing import Any
import zlib

from .engine import Tobacco
from .engine.catalog import BASES, clean_notes
from .engine.taxonomy import normalize_note, notes_from_name
from .share import decode as decode_mix

PREFIX = "mxs1."
MAX_TOBACCOS = 150
MAX_TEXT = 60_000
MAX_RAW = 200_000  # a code may not unpack to more than this
_CODE = re.compile(r"mxs1\.[A-Za-z0-9_-]{8,40000}")
_MIX = re.compile(r"mxm1\.")


def encode_list(tobaccos: Iterable[Tobacco]) -> str:
    """The compact code, sorted by brand."""
    brands: dict[str, list[list[str]]] = {}
    for t in tobaccos:
        brands.setdefault(t.brand, []).append([t.name, " ".join(t.notes), t.base])
    raw = json.dumps({"b": brands}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return PREFIX + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii").rstrip("=")


def _text(value: Any, limit: int) -> str:
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def read_notes(words: Iterable[Any]) -> list[str]:
    """The flavours in a few words, in German or English."""
    notes: list[str] = []
    for word in words:
        text = _text(word, 200)
        single = normalize_note(text) if text else None
        notes.extend(n for n in clean_notes((single,) if single else notes_from_name(text)) if n not in notes)
    return notes


def _row(brand: Any, name: Any, notes: Iterable[Any] = (), base: Any = "") -> dict[str, Any] | None:
    clean = _text(name, 80)
    if not clean:
        return None
    return {
        "brand": _text(brand, 60),
        "name": clean,
        "notes": read_notes(notes)[:8],
        "base": base if base in BASES else "",
    }


def _from_code(code: str) -> list[dict[str, Any] | None]:
    body = code[len(PREFIX) :]
    try:
        unpack = zlib.decompressobj()
        raw = unpack.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)), MAX_RAW)
        data = json.loads(raw.decode("utf-8"))
        rows = [(b, *r) for b, rows in data["b"].items() for r in rows]
        return [_row(brand, name, notes.split(), base) for brand, name, notes, base in rows]
    except (ValueError, TypeError, KeyError, AttributeError, zlib.error, RecursionError) as err:
        raise ValueError("unreadable code") from err


def _from_json(text: str) -> list[dict[str, Any] | None]:
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as err:
        raise ValueError("unreadable file") from err
    rows = data.get("tobaccos") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("no list")
    out = []
    for e in rows[: MAX_TOBACCOS * 2]:
        aromas = e.get("aromas") if isinstance(e, dict) else None
        out.append(
            _row(e.get("brand"), e.get("name"), aromas if isinstance(aromas, list) else (), e.get("base"))
            if isinstance(e, dict)
            else None
        )
    return out


def _from_lines(text: str) -> list[dict[str, Any] | None]:
    """One tobacco per line; flavours may stand in brackets behind it."""
    out = []
    for line in text.splitlines()[: MAX_TOBACCOS * 2]:
        clean = re.sub(r"^\s*(?:[-*•–]|\d{1,3}[.)])\s+", "", line).strip()
        found = re.fullmatch(r"(.{1,120}?)\s*\(([^()]*)\)", clean)
        name, words = found.groups() if found else (clean, "")
        out.append(_row("", name, re.split(r"[,;/]", words) if words else ()) if len(name) <= 120 else None)
    return out


def read_list(text: str) -> list[dict[str, Any]]:
    """The tobaccos in what a friend sent; ``ValueError`` if there are none."""
    if len(text) > MAX_TEXT:
        raise ValueError("too long")
    if found := _CODE.search(text):
        rows = _from_code(found.group(0))
    elif _MIX.search(text):
        rows = [_row(i["brand"], i["name"]) for i in decode_mix(text)["items"]]
    elif text.lstrip()[:1] in ("[", "{"):
        rows = _from_json(text)
    else:
        rows = _from_lines(text)
    out = [r for r in rows if r]
    if not out:
        raise ValueError("nothing found")
    return out[:MAX_TOBACCOS]
