"""Barcodes: which tobacco one belongs to, and the list of codes the user read in.

``eans`` (code -> tobacco id) counts at once: learned from clearly matched products of Larder, confirmed or entered by
the user. ``codes`` (code -> brand, name, pack size, flavours) is only knowledge from a file or from Larder: it makes
no tobacco and moves none, it lets Mixmaker suggest what an unknown pack is. The user confirms once.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from ..engine import (
    LarderItem,
    clean_notes,
    match_items,
    norm_ean,
    normalize_note,
    notes_from_name,
    pack_grams,
    split_eans,
    tobacco_id,
    valid_ean,
)
from .common import MAX_CODES, MAX_EANS


def _known_notes(aromas: Iterable[Any]) -> list[str]:
    out: list[str] = []
    for aroma in aromas:
        single = normalize_note(str(aroma))
        out.extend(n for n in clean_notes((single,) if single else notes_from_name(str(aroma))) if n not in out)
    return out


def _clean_code(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping) or not str(raw.get("name") or "").strip():
        return None
    notes = raw.get("notes")
    return {
        "brand": " ".join(str(raw.get("brand") or "").split())[:60],
        "name": " ".join(str(raw["name"]).split())[:80],
        "pack_g": pack_grams(raw.get("pack_g")),
        "notes": list(clean_notes(notes if isinstance(notes, list) else ())),
    }


class BarcodeStore:
    """What is known about barcodes."""

    @staticmethod
    def _clean_eans(raw: Any) -> dict[str, str]:
        items = raw.items() if isinstance(raw, dict) else ()
        return dict([(code, str(v)) for k, v in items if (code := norm_ean(k))][-MAX_EANS:])

    @staticmethod
    def _clean_codes(raw: Any) -> dict[str, dict[str, Any]]:
        items = raw.items() if isinstance(raw, dict) else ()
        found = [(norm_ean(k), clean) for k, v in items if valid_ean(k) and (clean := _clean_code(v))]
        return dict(found[-MAX_CODES:])

    def eans_of(self) -> dict[str, list[str]]:
        """The codes per tobacco."""
        out: dict[str, list[str]] = {}
        for code, tid in self.eans.items():
            out.setdefault(tid, []).append(code)
        return out

    # ---- the list ----
    def plan_codes(self, items: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        """What a list of ``ean, brand, name, pack_grams, aromas`` would change; the usable rows are in ``rows``.

        A code that stands for two different tobaccos in the list is left out and reported.
        """
        rows: dict[str, dict[str, Any]] = {}
        twice: dict[str, list[str]] = {}
        bad: list[str] = []
        for item in items:
            good, wrong = split_eans(item.get("ean"))
            bad.extend(wrong)
            clean = _clean_code({**item, "pack_g": item.get("pack_grams"), "notes": []})
            if clean is None:
                continue
            clean["notes"] = _known_notes(item.get("aromas") or ())
            title = f"{clean['brand']} {clean['name']}".strip()
            for code in good:
                if code in twice:
                    twice[code].append(title)
                elif (before := rows.get(code)) is None:
                    rows[code] = clean
                elif tobacco_id(before["brand"], before["name"]) != tobacco_id(clean["brand"], clean["name"]):
                    del rows[code]
                    twice[code] = [f"{before['brand']} {before['name']}".strip(), title]
        same = changed = 0
        for code, row in rows.items():
            if (known := self.codes.get(code)) is None:
                continue
            # what the list does not say is no reason to forget it
            row = rows[code] = {
                **row,
                "notes": row["notes"] or known["notes"],
                "pack_g": row["pack_g"] or known["pack_g"],
            }
            if row == known:
                same += 1
            else:
                changed += 1
        return {
            "rows": rows,
            "new": len(rows) - same - changed,
            "changed": changed,
            "same": same,
            "with_notes": sum(1 for r in rows.values() if r["notes"]),
            "bad": bad,
            "twice": [{"ean": code, "names": names} for code, names in twice.items()],
        }

    def add_codes(self, rows: Mapping[str, dict[str, Any]]) -> None:
        """Remember the rows of a plan; when there are too many, the oldest go."""
        merged = {k: v for k, v in self.codes.items() if k not in rows} | dict(rows)
        self.codes = dict(list(merged.items())[-MAX_CODES:])
        self._changes += 1
        self._save()

    def clear_codes(self) -> None:
        """Forget the list; what belongs to a tobacco stays."""
        self.codes = {}
        self._changes += 1
        self._save()

    # ---- one code ----
    def _tobacco_for(self, brand: str, name: str) -> str | None:
        """A tobacco we have under (nearly) this name; no products that only Larder knows."""
        matched, _ = match_items([LarderItem(name, brand, ())], list(self._base_items().values()))
        return next(iter(matched), None)

    def find_code(self, ean: Any) -> dict[str, Any] | None:
        """What is known about a code: ``id`` of our tobacco (if there is one) and ``sure`` when it belongs to it."""
        code = norm_ean(ean)
        listed = self.codes.get(code)
        names = self._base_items()
        if (tid := self.eans.get(code)) in names:
            t = names[tid]
            return {
                "ean": code,
                "id": tid,
                "sure": True,
                "brand": t.brand,
                "name": t.name,
                "notes": list(t.notes),
                "pack_g": (listed or {}).get("pack_g"),
            }
        if listed is None:
            return None
        tid = self._tobacco_for(listed["brand"], listed["name"])
        notes = (list(names[tid].notes) if tid else []) or listed["notes"]
        return {"ean": code, "id": tid, "sure": False, **listed, "notes": notes}

    def unknown_packs(self) -> list[dict[str, Any]]:
        """Products of Larder that are no tobacco of ours yet but have a barcode, with what the list says about it."""
        if not self.larder_active():
            return []
        self.tobaccos()
        return list(self._remember("unknown_packs", self._state(), self._read_unknown_packs))

    def _read_unknown_packs(self) -> list[dict[str, Any]]:
        owners: dict[str, set[str]] = {}
        for tid, lines in self._lines.items():
            for line in lines:
                for code in line.eans:
                    owners.setdefault(code, set()).add(tid)
        names, out = self._base_items(), []
        for tid, lines in self._lines.items():
            bare = tid in names and not names[tid].notes
            if tid not in self._placeholders and not bare:
                continue
            codes = sorted({c for line in lines for c in line.eans if valid_ean(c)})
            if not codes:
                continue
            entry: dict[str, Any] = {"tobacco": tid, "eans": codes, "found": None, "twice": []}
            entry["twice"] = sorted({o for c in codes for o in owners[c] if o != tid})
            if not entry["twice"]:
                found = next((f for c in codes if (f := self.find_code(c)) and not f["sure"]), None)
                # the tobacco is there under its own name as well: nobody renamed it, the code is a mistake
                there = found is not None and found["id"] not in (None, tid) and found["id"] in self._lines
                other = found is not None and found["id"] not in (None, tid)
                if found and not there and (found["id"] in (None, tid) if bare else found["notes"] or other):
                    entry["found"] = found
                elif there:
                    entry["twice"] = [found["id"]]
            if not bare or entry["found"]:
                out.append(entry)
        return out

    def confirm_code(self, ean: Any, on_shelf: bool = False) -> str | None:
        """The user says the list is right: the code belongs to that tobacco, which is created if needed."""
        found = self.find_code(ean)
        if found is None:
            return None
        listed = self.codes.get(found["ean"])
        tid = found["id"]
        if tid is None:
            tid = self.save_entry(found["brand"], found["name"], found["notes"], "", on_shelf=on_shelf)
        elif found["notes"] and not self._base_items()[tid].notes:
            t = self._base_items()[tid]
            tid = self.save_entry(t.brand, t.name, found["notes"], t.base, tid, t.strength_level, t.origin)
        if on_shelf and not self.larder_active():
            self.set_owned([tid], True)
        size = (listed or {}).get("pack_g")
        if size and not (self.pack_data().get(tid) or {}).get("pack_g") and not self.larder_active():
            self.set_extra(tid, pack_g=size)
        self._assign(tid, [found["ean"]], dict(self.eans))
        self._save()
        return tid

    def _assign(self, tid: str, codes: list[str], before: dict[str, str]) -> None:
        """Codes for a tobacco; taken back when Larder has a pack with that code that still is another tobacco."""
        self.eans = {**before, **dict.fromkeys(codes, tid)}
        self._changes += 1
        names = {t.id: f"{t.brand} {t.name}".strip() for t in self.tobaccos()}
        for other, lines in self._lines.items() if self.larder_active() else ():
            if other != tid and any(code in line.eans for line in lines for code in codes):
                self.eans = before
                self._changes += 1
                raise ValueError(f"elsewhere:{names.get(other, other)}")

    def set_eans(self, tid: str, values: Iterable[Any]) -> list[str]:
        """The codes of one tobacco, exactly these.

        ``ValueError``: ``invalid:<code>``, ``taken:<tobacco it belongs to>`` or ``elsewhere:<product in Larder>``.
        """
        names = {t.id: f"{t.brand} {t.name}".strip() for t in self.tobaccos()}
        if tid not in names:
            raise LookupError("Unknown tobacco")
        codes = list(dict.fromkeys(norm_ean(v) for v in values))
        for code in codes:
            owner = self.eans.get(code)
            if owner != tid and not valid_ean(code):
                raise ValueError(f"invalid:{code}")
            if owner not in (None, tid) and owner in names:
                raise ValueError(f"taken:{names[owner]}")
        kept = {k: v for k, v in self.eans.items() if v != tid}
        gone = any(v == tid and k not in codes for k, v in self.eans.items())
        self._assign(tid, codes, kept)
        if gone:  # a pack that is none of this tobacco after all: its name says nothing either
            self.larder_names = {k: v for k, v in self.larder_names.items() if v != tid}
            self._changes += 1
        self._save()
        return codes

    def add_eans(self, tid: str, entry: Mapping[str, Any]) -> None:
        """Codes from an import: those that are free go to the tobacco, with the pack size if the file has it."""
        sizes = entry.get("pack_sizes") or {}
        for code in map(norm_ean, entry.get("eans") or ()):
            if not valid_ean(code) or self.eans.get(code, tid) != tid:
                continue
            self.eans[code] = tid
            clean = _clean_code({**entry, "pack_g": sizes.get(code)})
            if clean and clean["pack_g"]:
                self.codes[code] = {**clean, "notes": clean["notes"] or self.codes.get(code, {}).get("notes", [])}
        self._changes += 1

    def listed_size(self, tid: str) -> float | None:
        """The pack size the list gives for the packs of a tobacco, if it is the same for all of them."""
        codes = {c for c, owner in self.eans.items() if owner == tid}
        lines = self._lines.get(tid, ()) if self.larder_active() else ()
        codes = codes & {c for line in lines for c in line.eans} or codes
        sizes = {self.codes[c]["pack_g"] for c in codes if c in self.codes and self.codes[c]["pack_g"]}
        return sizes.pop() if len(sizes) == 1 else None
