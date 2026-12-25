"""Barcodes of tobacco packs (EAN-13, UPC, EAN-8).

They are text, never numbers: leading zeros count. A 12-digit UPC is the same code as its 13 digits with a leading 0.
"""

from __future__ import annotations

from collections.abc import Iterable
import re
from typing import Any


def norm_ean(value: Any) -> str:
    """The digits of a code in the form in which two codes are compared; ``""`` if there are none."""
    digits = "".join(c for c in str(value if value is not None else "") if c in "0123456789")[:20]
    if len(digits) == 12:
        return f"0{digits}"
    return digits[1:] if len(digits) == 14 and digits[0] == "0" else digits


def valid_ean(value: Any) -> bool:
    """True for 8, 12, 13 or 14 digits with a correct check digit."""
    code = norm_ean(value)
    if not re.fullmatch(r"[0-9]{8}|[0-9]{13,14}", code):
        return False
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(code[:-1])))
    return (10 - total % 10) % 10 == int(code[-1])


def split_eans(value: Any) -> tuple[list[str], list[str]]:
    """The codes in a cell or list: (usable ones, the others as they were written)."""
    parts: Iterable[Any] = value if isinstance(value, list | tuple) else re.split(r"[,;|/\n]+", str(value or ""))
    good: list[str] = []
    bad: list[str] = []
    for part in parts:
        text = re.sub(r"[\s-]+", "", str(part if part is not None else ""))
        if not text:
            continue
        if text.isascii() and text.isdigit() and valid_ean(text):
            if (code := norm_ean(text)) not in good:
                good.append(code)
        else:
            bad.append(text[:20])
    return good, bad


def pack_grams(value: Any) -> float | None:
    """The size of a full pack in grams, ``None`` if it is none."""
    try:
        grams = round(float(str(value).strip().replace(",", ".")), 1)
    except ValueError:
        return None
    return grams if 0 < grams <= 5000 else None
