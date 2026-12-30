"""Share a mix as text with a compact code, and read such a code again.

The code holds only a name, a note, the grams and the tobaccos with their shares (brand and name,
no stock and nothing personal). Reading it is strict: anything unexpected is refused.
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

PREFIX = "mxm1."
MENU_PREFIX = "mxg1."  # a menu for guests; only the page for guests reads it
_CODE = re.compile(r"mxm1\.[A-Za-z0-9_-]{8,3000}")
MAX_TEXT = 6000
MAX_ITEMS = 6

_LABELS = {
    "de": {"total": "Gesamt", "code": "Mixmaker-Code", "mix": "Mix"},
    "en": {"total": "Total", "code": "Mixmaker code", "mix": "Mix"},
}


def _fmt(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def encode(items: list[tuple[str, str, float | None]], name: str, note: str, total_g: float | None) -> str:
    """The compact code for a mix."""
    payload: dict[str, Any] = {"t": [[b, n, s] for b, n, s in items]}
    if name:
        payload["n"] = name
    if note:
        payload["o"] = note
    if total_g:
        payload["g"] = round(float(total_g), 1)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return PREFIX + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def share_text(
    items: list[tuple[str, str, float | None]], name: str, note: str, total_g: float | None, lang: str = "en"
) -> str:
    """A short readable text with the code on the last line."""
    words = _LABELS.get(lang, _LABELS["en"])

    def number(value: float) -> str:
        return _fmt(value).replace(".", ",") if lang == "de" else _fmt(value)

    lines = [name or words["mix"]]
    for brand, tobacco_name, share in items:
        label = f"{brand} {tobacco_name}".strip()
        if share is None:
            lines.append(f"- {label}")
        elif total_g:
            lines.append(f"- {label}: {number(share)} % · {number(round(total_g * share / 100, 1))} g")
        else:
            lines.append(f"- {label}: {number(share)} %")
    if total_g:
        lines.append(f"{words['total']}: {number(total_g)} g")
    if note:
        lines.append(note)
    lines.append(f"{words['code']}: {encode(items, name, note, total_g)}")
    return "\n".join(lines)


def encode_menu(title: str, mixes: list[dict[str, Any]]) -> str:
    """The compact code of a menu: names, flavours and strength, nothing else."""
    strengths = {"light": 1, "medium": 2, "strong": 3}
    rows = [[m["name"], " ".join(m["notes"]), strengths.get(m["strength"], 0)] for m in mixes]
    payload: dict[str, Any] = {"m": rows, **({"n": title} if title else {})}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return MENU_PREFIX + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _text(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        raise ValueError("text expected")
    return " ".join(value.split())[:limit]


def decode(text: str) -> dict[str, Any]:
    """The mix inside a pasted text or file. Raises ``ValueError`` if there is no valid code."""
    if len(text) > MAX_TEXT:
        raise ValueError("too long")
    found = _CODE.search(text)
    if found is None:
        raise ValueError("no code")
    body = found.group(0)[len(PREFIX) :]
    try:
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as err:
        raise ValueError("unreadable code") from err
    if not isinstance(data, dict) or not isinstance(data.get("t"), list) or not 2 <= len(data["t"]) <= MAX_ITEMS:
        raise ValueError("wrong shape")
    items: list[dict[str, Any]] = []
    for row in data["t"]:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("wrong item")
        brand, name = _text(row[0], 60), _text(row[1], 80)
        share = row[2]
        if not name or not (share is None or (isinstance(share, int | float) and 0 <= share <= 100)):
            raise ValueError("wrong item")
        items.append({"brand": brand, "name": name, "share": None if share is None else round(float(share), 1)})
    shares = [i["share"] for i in items]
    if any(s is None for s in shares) and any(s is not None for s in shares):
        raise ValueError("shares incomplete")
    if None not in shares and not sum(shares):
        raise ValueError("no shares")
    total = data.get("g")
    if total is not None and not (isinstance(total, int | float) and 0.5 <= total <= 500):
        raise ValueError("wrong grams")
    return {
        "name": _text(data.get("n", ""), 60),
        "note": _text(data.get("o", ""), 300),
        "total_g": None if total is None else round(float(total), 1),
        "items": items,
    }
