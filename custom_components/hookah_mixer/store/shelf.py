"""The tobaccos: dataset, own ones, what is on the shelf, and the stock of Larder."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Any

from ..engine import (
    BASES,
    Booking,
    LarderInfo,
    Tobacco,
    clean_notes,
    clean_origin,
    clean_strength,
    entry_to_tobacco,
    in_places,
    lasts_days,
    match_items,
    name_key,
    place_key,
    same_name,
    tobacco_id,
    unmatched_tobacco,
)
from ..engine.larder import LarderItem
from ..larder_source import LarderSnapshot
from .common import MAX_EANS, MAX_LARDER_NAMES
from .own_packs import FEATURES as OWN_FEATURES, PLACE


class ShelfStore:
    """Tobaccos, their stock and their pack data."""

    def larder_active(self) -> bool:
        """True while the shelf comes from Larder (switched on and Larder answered)."""
        return self.use_larder and self.larder is not None and self.larder.ok

    def larder_missing(self) -> str:
        """Why there is no Larder: ``missing`` = not installed, ``unavailable`` = installed, but no answer."""
        return "unavailable" if self.larder is None or self.larder.installed else "missing"

    def larder_can(self, feature: str) -> bool:
        """True when the connected Larder offers ``open`` or ``grams`` (see ``engine.larder.stock_features``)."""
        return self.larder_active() and self.larder is not None and feature in self.larder.features

    def source(self) -> LarderSnapshot | None:
        """Where the grams come from: Larder, else the own packs; ``None`` when tobaccos are only ticked."""
        if self.larder_active():
            return self.larder
        return self.own_snapshot() if self.own_active() else None

    def stock_active(self) -> bool:
        """True while the amounts are known, from Larder or from the own packs."""
        return self.larder_active() or self.own_active()

    def can(self, feature: str) -> bool:
        """Like ``larder_can``, also for the own packs."""
        return self.larder_can(feature) or (feature in OWN_FEATURES and self.own_active())

    def _base_items(self) -> dict[str, Tobacco]:
        """The dataset with own tobaccos and note changes applied (no stock yet)."""
        items: dict[str, Tobacco] = dict(self._catalog)
        for entry_id, entry in self.custom.items():
            items[entry_id] = entry_to_tobacco({**entry, "id": entry_id})
        for entry_id, change in self.overrides.items():
            if entry_id in items:
                base = change.get("base", items[entry_id].base)
                items[entry_id] = replace(
                    items[entry_id],
                    notes=clean_notes(change.get("notes", items[entry_id].notes)),
                    base=base if base in BASES else "",
                    strength_level=clean_strength(change.get("strength", items[entry_id].strength_level)),
                    origin=clean_origin(change.get("origin", items[entry_id].origin)),
                )
        return items

    def larder_areas(self) -> list[dict[str, Any]]:
        """The Larder areas that hold tobacco with their compartments, for the place filter."""
        source = self.source()
        if source is None:
            return []
        seen: dict[str, str] = {}
        parts: dict[str, set[str]] = {}
        for item in source.items:
            for area in item.areas:
                seen.setdefault(area.area_id, area.name)
                parts.setdefault(area.area_id, set()).update(area.compartments)
        return [
            {"area_id": k, "name": v, "compartments": sorted(parts.get(k, ()), key=str.casefold)}
            for k, v in sorted(seen.items(), key=lambda kv: kv[1].casefold())
        ]

    def known_places(self) -> set[str]:
        """The place ids that exist in Larder right now: areas and ``area|compartment``."""
        return {place_key(a["area_id"], c) for a in self.larder_areas() for c in ("", *a["compartments"])}

    def is_estimate(self, tobacco_id_: str) -> bool:
        """True when the stock of a tobacco is an upper bound because a compartment was chosen."""
        return tobacco_id_ in self._estimates

    def tobaccos(self) -> list[Tobacco]:
        """All tobaccos with their stock (worked out once, until something changes).

        Own shelf: tobaccos not ticked have ``stock_g == 0`` so the engine skips them. From Larder:
        the grams in the chosen areas (``None`` = on stock, amount unknown); Larder products we do not
        know yet come as tobaccos without notes.
        """
        return list(self._remember("tobaccos", self._state(), self._read_tobaccos))

    def _read_tobaccos(self) -> list[Tobacco]:
        items = self._base_items()
        self._placeholders = set()
        if not self.larder_active() or self.larder is None:
            return self._read_own(items)
        matched, unmatched = match_items(self.larder.items, list(items.values()), self.eans, self.larder_names)
        lines: dict[str, list] = dict(matched)
        for item in unmatched:
            placeholder = unmatched_tobacco(item)
            items.setdefault(placeholder.id, placeholder)
            lines.setdefault(placeholder.id, []).append(item)
        self._lines = lines
        self._placeholders = {i for i in lines if i not in self._catalog and i not in self.custom}
        selected = self.selected_places()
        self._estimates = set()
        result = []
        for tid, tobacco in items.items():
            packs, grams = 0, None
            for line in lines.get(tid, ()):
                p, g, est = line.amount_ex(selected)
                packs += p
                if est and p:
                    self._estimates.add(tid)
                if g is not None:
                    grams = g if grams is None else round(grams + g, 1)
            if grams is not None:
                stock = grams if grams > 0 else 0.0
            else:
                stock = None if packs > 0 else 0.0
            result.append(replace(tobacco, stock_g=stock))
        return sorted(result, key=lambda t: t.sort_key)

    def _read_own(self, items: dict[str, Tobacco]) -> list[Tobacco]:
        """The own shelf: ticked tobaccos, and the grams of those with packs."""
        grams: dict[str, float] = {}
        if self.own_active():
            self._estimates, self._lines = set(), self.own_lines(items)
            selected = self.selected_places()
            grams = {p["tobacco"]: 0.0 for p in self.own_stock["packs"]} | {
                tid: g for tid, (line,) in self._lines.items() if (g := line.amount(selected)[1]) is not None
            }
        return sorted(
            (replace(t, stock_g=grams.get(t.id) if t.id in self.owned else 0.0) for t in items.values()),
            key=lambda t: t.sort_key,
        )

    def selected_places(self) -> set[str]:
        """The chosen places that exist right now (empty = everything counts)."""
        known = self.known_places()
        return {a for a in self.areas if a in known}

    def places_of(self) -> dict[str, dict[str, dict[str, Any]]]:
        """Per tobacco the places it lies in, whole areas and compartments, and how much is there.

        Only the places that count (see ``selected_places``). ``grams`` is ``None`` when the amount is not known;
        ``estimate``: an older Larder only knows that it lies in the area, not how much in the compartment.
        """
        if not self.stock_active():
            return {}
        self.tobaccos()
        selected = self.selected_places()
        out: dict[str, dict[str, dict[str, Any]]] = {}
        for tid, lines in self._lines.items():
            for line in lines:
                for area in line.areas:
                    for part in dict.fromkeys(("", *area.compartments, *(c.compartment for c in area.containers))):
                        key = place_key(area.area_id, part)
                        if selected and not {area.area_id, key} & selected:
                            continue
                        packs, grams, estimate = line.amount_ex((key,))
                        if not packs and not grams:
                            continue
                        at = out.setdefault(tid, {}).setdefault(key, {"grams": None, "estimate": False})
                        if grams is not None:
                            at["grams"] = round((at["grams"] or 0.0) + grams, 1)
                        at["estimate"] = at["estimate"] or estimate
        return out

    def packs(self) -> dict[str, list[dict[str, Any]]]:
        """The packs per tobacco as Larder lists them (7.13), for the dashboard."""
        if not self.stock_active():
            return {}
        self.tobaccos()
        selected = self.selected_places()
        out: dict[str, list[dict[str, Any]]] = {}
        for tid, lines in self._lines.items():
            found = [x for line in lines for x in line.containers(selected)]
            if found:
                out[tid] = [
                    {
                        "area": area.name,
                        "compartment": c.compartment,
                        "packs": c.packs,
                        "best_before": c.best_before,
                        "opened": c.opened,
                        "opened_on": c.opened_on,
                        "price": c.price,
                        "price_source": c.price_source,
                        "store": c.store,
                        "tare_g": c.tare_g,
                        "net_g": c.net_g,
                        "gross_g": c.gross_g,
                        "left_g": c.left_g,
                        "fill": c.fill,
                        "pack_g": c.size_g,
                        "filled_at": c.filled_at,
                        "use_by": c.use_by,
                        "image": c.image,
                        "tin": c.is_tin,
                    }
                    for area, c in found
                ]
        return out

    def pack_data(self) -> dict[str, dict[str, Any]]:
        """Opened date, price and pack size that count: Larder's values first, else the own ones.

        ``larder`` names the fields that came from Larder, so the dashboard can show them read-only. ``rest_g`` is a
        pack size from Larder that does not count because it is only what is left.
        """
        found = self._remember("pack_data", self._state(), self._read_pack_data)
        return {tid: dict(e) for tid, e in found.items()}

    def _read_pack_data(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {tid: dict(e) for tid, e in self.extras.items()}
        infos = self.infos()
        listed = self.packs()
        if self.own_active():  # what a tobacco cost is still known when its last pack is empty
            listed = {**{tid: [] for tid in infos}, **listed}
        for tid, packs in listed.items():
            found: dict[str, Any] = {}
            days = sorted(p["opened_on"] for p in packs if p["opened_on"])
            if days:
                found["opened"] = days[0]
            elif packs and self.can("grams") and not any(p["opened"] for p in packs):
                found["opened"] = ""  # Larder knows that all packs are closed: an old own date does not count
            priced = next((p for p in packs if p["price"] and not p["tin"]), None)
            history = [p for p in infos[tid].price_history if p.price] if tid in infos else []
            own = out.get(tid, {}).get("price")
            if priced is None and not history and not own:
                # the price of a tin is that of the part in it, and nobody says how much that was: only without any other
                priced = next((p for p in packs if p["price"]), None)
            if priced:
                found["price"] = priced["price"]
            elif history and not own:
                found["price"] = history[-1].price  # the packs have none, but it was bought before
            sized = priced if priced and priced["pack_g"] else next((p for p in packs if p["pack_g"]), None)
            if sized:
                found["pack_g"] = sized["pack_g"]
            elif tid in infos and infos[tid].pack_g and infos[tid].pack_g not in self._only_rests(tid):
                found["pack_g"] = infos[tid].pack_g
            rests = self._only_rests(tid) if "pack_g" not in found and not out.get(tid, {}).get("pack_g") else None
            if found or rests:
                entry = {**out.get(tid, {}), **found, "larder": sorted(found)}
                if rests:
                    entry["rest_g"] = max(rests)
                if priced:
                    entry.update({k: priced[k] for k in ("price_source", "store") if priced[k]})
                out[tid] = entry
        for tid in self.eans_of():
            if not out.get(tid, {}).get("pack_g") and (size := self.listed_size(tid)):
                out[tid] = {**{k: v for k, v in out.get(tid, {}).items() if k != "rest_g"}, "pack_g": size}
        return out

    def _only_rests(self, tobacco_id_: str) -> set[float]:
        """Pack sizes from Larder that are only what is left; it also reports them for the whole product."""
        packs = [c for line in self._lines.get(tobacco_id_, ()) for _, c in line.containers()]
        return {c.pack_g for c in packs if c.pack_g and c.size_g is None}

    def infos(self) -> dict[str, LarderInfo]:
        """What Larder knows per tobacco as a product: minimum stock, prices (7.16)."""
        self.tobaccos()
        out: dict[str, LarderInfo] = {}
        for tid, lines in self._lines.items() if self.stock_active() else ():
            # the same tobacco under two names: the line that says more counts
            out[tid] = max(
                (line.info for line in lines),
                key=lambda i: (i.low, i.min_amount is not None, i.min_packs, len(i.store_prices), len(i.price_history)),
            )
        return out

    def is_low(self, tobacco: Tobacco, info: LarderInfo | None = None) -> bool:
        """Almost empty: below the product's own minimum in Larder, else below the threshold here.

        A minimum in grams says it all. One in packs does not notice that the last pack is nearly
        empty, so the threshold counts as well.
        """
        if not self.stock_active() or not tobacco.available:
            return False
        if info is not None and info.min_amount is not None:
            return info.low
        if info is not None and info.min_packs and info.low:
            return True
        return tobacco.stock_g is not None and tobacco.stock_g < self.low_g

    def bookings_of(self) -> tuple[list[Booking], dict[tuple[str, str], str]]:
        """What was taken out of the chosen places, and which tobacco a product (name, brand) is."""
        source = self.source()
        if source is None or not source.history:
            return [], {}
        state = (self._state(), source.history_fetched, len(source.history))
        return self._remember("bookings", state, self._read_bookings)

    def _read_bookings(self) -> tuple[list[Booking], dict[tuple[str, str], str]]:
        found = in_places(self.source().history, self.selected_places())
        if not self.larder_active():
            by_name = {(t.name, t.brand): t.id for t in self._base_items().values()}
            return found, {k: by_name[k] for b in found if (k := (b.product, b.brand)) in by_name}
        items = {(b.product, b.brand): b.item for b in found}
        matched, _ = match_items(items.values(), self.tobaccos(), self.eans, self.larder_names, past=True)
        return found, {(i.product, i.brand): tid for tid, lines in matched.items() for i in lines}

    def lasts(self, tobaccos: list[Tobacco], now: datetime) -> dict[str, int]:
        """For how many days the stock lasts: from the grams taken out, else what Larder says."""
        bookings, tobacco_of = self.bookings_of()
        by_id: dict[str, list[Booking]] = {}
        for b in bookings:
            if tid := tobacco_of.get((b.product, b.brand)):
                by_id.setdefault(tid, []).append(b)
        packs, infos = self.pack_data(), self.infos()
        out: dict[str, int] = {}
        for t in tobaccos:
            if not t.available:
                continue
            days = lasts_days(by_id.get(t.id, ()), t.stock_g, (packs.get(t.id) or {}).get("pack_g"), now)
            if days is None and t.id in infos:
                days = infos[t.id].lasts_days
            if days is not None:
                out[t.id] = days
        return out

    def remember_tin(self, product: str, tobacco_id_: str) -> None:
        """Larder forgets the brand when it fills a tin: this name without a brand is this tobacco."""
        key = name_key(product, "")
        if self.larder_names.get(key) != tobacco_id_:
            self.larder_names[key] = tobacco_id_
            self._save()

    def lines_of(self, tobacco_id_: str) -> list[LarderItem]:
        """Everything Larder has of a tobacco, wherever it is."""
        self.tobaccos()
        return list(self._lines.get(tobacco_id_, ()))

    def larder_line(self, tobacco_id_: str) -> LarderItem | None:
        """The Larder product (name and brand as Larder knows it) to take a pack from, if any is in stock."""
        selected = self.selected_places()
        found = [line for line in self._lines.get(tobacco_id_, ()) if line.amount(selected)[0] > 0]
        return min(found, key=lambda line: self._line_order(line, selected), default=None)

    @staticmethod
    def _line_order(line: LarderItem, selected: set[str]) -> tuple[bool, bool]:
        """The opened pack first, a tin that was filled from it last: Larder lists tins on their own, without a brand."""
        first = next((c for _, c in line.containers(selected)), None)
        return (first is None or not first.opened, first is not None and first.is_tin)

    def is_placeholder(self, tobacco_id_: str) -> bool:
        """True for a Larder product we have no notes for yet (not saved anywhere)."""
        return tobacco_id_ in self._placeholders

    def set_low(self, grams: float) -> None:
        """From which amount on a tobacco counts as almost empty."""
        self.low_g = round(float(grams), 1)
        self._save(shelf=False)

    def set_pack(self, grams: float) -> None:
        """How much a full pack holds when neither Larder nor the user says it."""
        self.pack_g = round(float(grams), 1)
        self._save(shelf=False)

    def set_source(self, use_larder: bool | None = None, areas: list[str] | None = None) -> None:
        """Choose where the shelf comes from and which Larder areas count."""
        if use_larder is not None:
            self.use_larder = use_larder
        if areas is not None:
            # the chosen places of the other source stay as they are
            own = self.own_active()
            other = [a for a in self.areas if a.startswith(PLACE) != own]
            self.areas = list(dict.fromkeys([*other, *(a for a in areas if a.startswith(PLACE) == own)]))
        self.stock_seen = None  # another source: what is "new" in the stock starts from scratch
        self._save()

    # ---- names in Larder: its history only knows the name a pack had, not the barcode ----
    @staticmethod
    def _clean_names(raw: Any) -> dict[str, str]:
        items = raw.items() if isinstance(raw, dict) else ()
        good = [(str(k)[:200], str(v)) for k, v in items if "|" in str(k) and v and isinstance(v, str)]
        return dict(good[-MAX_LARDER_NAMES:])

    def learn_names(self) -> None:
        """Remember under which name a product was matched, so that its bookings are still found when it is gone."""
        if not self.larder_active():
            return
        self.tobaccos()  # the lines of the present stock
        found = {
            name_key(line.product, line.brand): tid
            for tid, lines in self._lines.items()
            if tid not in self._placeholders
            for line in lines
        }
        if all(self.larder_names.get(k) == v for k, v in found.items()):
            return
        self.larder_names = self._clean_names({**self.larder_names, **found})
        self._changes += 1
        self._save(notify=False)

    def set_larder_name(self, product: str, brand: str, tobacco_id_: str) -> None:
        """Say which tobacco a name in Larder is; an empty id takes it back. ``LookupError`` for an unknown tobacco."""
        if tobacco_id_ and tobacco_id_ not in {t.id for t in self.tobaccos()}:
            raise LookupError("Unknown tobacco")
        key = name_key(product, brand)
        self.larder_names.pop(key, None)
        if tobacco_id_:
            self.larder_names[key] = tobacco_id_
        self._changes += 1
        self._save()

    # ---- barcodes ----
    def learn_eans(self) -> None:
        """Remember the barcodes of clearly matched products, so a renamed one is still found."""
        if not self.larder_active():
            return
        tobaccos = {t.id: t for t in self.tobaccos()}
        found: dict[str, str] = {}
        owners: dict[str, set[str]] = {}  # barcode -> the tobaccos that carry it right now
        for tid, lines in self._lines.items():
            for line in lines:
                for ean in line.eans:
                    owners.setdefault(ean, set()).add(tid)
                    if tid not in self._placeholders and same_name(line, tobaccos[tid]):
                        found.setdefault(ean, tid)
        # on two tobaccos it was entered by mistake, and on another one than remembered it was corrected
        twice = {ean for ean, tids in owners.items() if len(tids) > 1}
        kept = {k: v for k, v in self.eans.items() if k not in twice and v in owners.get(k, {v})}
        kept.update({k: v for k, v in found.items() if k not in twice})
        if kept == self.eans:
            return
        self.eans = kept
        for ean in list(self.eans)[: max(0, len(self.eans) - MAX_EANS)]:
            del self.eans[ean]
        self._save(notify=False)

    def tobacco_of(self, device_id: str, product: str, brand: str) -> str | None:
        """The tobacco behind a pack of a Larder event; ``None`` if it is not one we show."""
        for tid, lines in self._lines.items():
            if device_id and any(c.device_id == device_id for line in lines for a in line.areas for c in a.containers):
                return tid
        item = LarderItem(product, brand, ())
        matched, _ = match_items([item], list(self._base_items().values()), None, self.larder_names, past=True)
        if matched:
            return next(iter(matched))
        placeholder = unmatched_tobacco(item).id
        return placeholder if placeholder in self._placeholders else None

    def _name_of(self, tobacco_id_: str) -> str:
        """Brand and name of a tobacco of the dataset or an own one, else its id."""
        if (own := self.custom.get(tobacco_id_)) is not None:
            return f"{own['brand']} {own['name']}".strip()
        known = self._catalog.get(tobacco_id_)
        return f"{known.brand} {known.name}".strip() if known is not None else tobacco_id_

    def track_stock(self) -> None:
        """With Larder as the source: note tobaccos that newly appear in or disappear from the stock."""
        if not self.larder_active():
            return
        tobaccos = self.tobaccos()
        current = {t.id for t in tobaccos if t.available}
        if self.stock_seen is None:  # first look: nothing is "new" yet
            self.stock_seen = current
            self._save(shelf=False)
            return
        if not current and len(self.stock_seen) > 1:
            return  # everything gone at once: Larder is starting or reloading, not a real change
        labels = {t.id: f"{t.brand} {t.name}".strip() for t in tobaccos}
        came, went = sorted(current - self.stock_seen), sorted(self.stock_seen - current)
        came, went = ([i for i in x if not self._moved_lately(i)] for x in (came, went))
        self.stock_seen = current
        # "put away" already says it
        self.log_event("stock_in", [i for i in came if not self.logged_lately(("put_away",), i, 60)], labels)
        self.log_event("stock_out", went, labels)
        if came or went:
            self._save(shelf=False)

    def is_custom(self, tobacco_id_: str) -> bool:
        """True for tobaccos the user added (not part of the dataset)."""
        return tobacco_id_ in self.custom

    def set_owned(self, ids: list[str], owned: bool, *, reason: str | None = None) -> None:
        """Put tobaccos on the shelf or take them off; ``reason`` names the event (default added / removed)."""
        known = {t.id for t in self.tobaccos()}
        changed: list[str] = []
        for item in dict.fromkeys(ids):
            if item in known and (item in self.owned) != owned:
                (self.owned.add if owned else self.owned.discard)(item)
                changed.append(item)
        if not owned and self.own_active():
            self.drop_own_packs(set(changed))
        self.log_event(reason or ("added" if owned else "removed"), changed)
        self._save()

    def save_entry(
        self,
        brand: str,
        name: str,
        notes: list[str],
        base: str,
        entry_id: str | None = None,
        strength: str = "",
        origin: str = "",
        on_shelf: bool = True,
    ) -> str:
        """Add a tobacco or change the notes, base, strength and origin of one; returns its id.

        ``on_shelf``: a new tobacco also goes on the own shelf (an existing one stays where it is).
        """
        notes_clean = list(clean_notes(notes))
        base = base if base in BASES else ""
        extra = {"strength": clean_strength(strength), "origin": clean_origin(origin)}
        if entry_id and entry_id in self._catalog:
            self.overrides[entry_id] = {"notes": notes_clean, "base": base, **extra}
            self._save()
            return entry_id
        known = entry_id in self.custom
        entry_id = entry_id if known else tobacco_id(brand, name)
        if entry_id in self._catalog:
            entry_id = f"custom-{entry_id}"
        self.custom[entry_id] = {
            "brand": brand.strip(),
            "name": name.strip(),
            "notes": notes_clean,
            "base": base,
            **extra,
        }
        if on_shelf and not known and entry_id not in self.owned:
            self.owned.add(entry_id)
            self.log_event("added", [entry_id])
        self._save()
        return entry_id

    def import_entries(self, entries: list[dict[str, Any]]) -> dict[str, int]:
        """Apply chosen import entries; no tobacco is ever deleted.

        New tobaccos become own tobaccos (not put on the shelf). For known ones the notes
        are replaced by the imported ones (kept when the file has none); leaf base, strength
        and origin are set when given. ``on_stock`` ticks the tobacco on the own shelf (ignored
        while the stock comes from Larder).
        """
        by_name = {tobacco_id(t.brand, t.name): t.id for t in self.tobaccos()}
        added = updated = 0
        stock_on: list[str] = []
        for entry in entries:
            brand, name = str(entry["brand"]).strip(), str(entry["name"]).strip()
            if not name:
                continue
            entry_id = by_name.get(tobacco_id(brand, name)) or tobacco_id(brand, name)
            notes = list(clean_notes(entry.get("notes", ())))
            base = entry.get("base") if entry.get("base") in BASES else ""
            strength, origin = clean_strength(entry.get("strength")), clean_origin(entry.get("origin"))
            self.add_eans(entry_id, entry)
            if entry.get("on_stock") is True:
                stock_on.append(entry_id)
            if entry_id in self._catalog or entry_id in self.custom:
                if entry_id in self.custom:
                    current = self.custom[entry_id]
                    old_notes, old_base = list(current.get("notes", [])), current.get("base", "")
                    old_strength, old_origin = current.get("strength", ""), current.get("origin", "")
                else:
                    current = self.overrides.get(entry_id, {})
                    old_notes = list(current.get("notes", self._catalog[entry_id].notes))
                    old_base = current.get("base", self._catalog[entry_id].base)
                    old_strength = current.get("strength", self._catalog[entry_id].strength_level)
                    old_origin = current.get("origin", self._catalog[entry_id].origin)
                result = {
                    "notes": notes or old_notes,
                    "base": base or old_base,
                    "strength": strength or old_strength,
                    "origin": origin or old_origin,
                }
                if entry_id in self.custom:
                    self.custom[entry_id] = {**self.custom[entry_id], **result}
                else:
                    self.overrides[entry_id] = result
                updated += 1
            else:
                self.custom[entry_id] = {
                    "brand": brand,
                    "name": name,
                    "notes": notes,
                    "base": base,
                    "strength": strength,
                    "origin": origin,
                }
                added += 1
        if stock_on and not self.larder_active():
            self.log_event("added", [i for i in dict.fromkeys(stock_on) if i not in self.owned])
            self.owned.update(stock_on)
        if added or updated or stock_on:
            self._save()
        stocked = len(stock_on) if not self.larder_active() else 0
        return {"added": added, "updated": updated, "stocked": stocked}

    def delete_entry(self, entry_id: str) -> bool:
        """Remove an own tobacco, or undo the changes made to a dataset tobacco."""
        found = False
        if entry_id in self.custom:
            del self.custom[entry_id]
            self.owned.discard(entry_id)
            self.own_stock["packs"] = [p for p in self.own_stock["packs"] if p["tobacco"] != entry_id]
            found = True
        if entry_id in self.overrides:
            del self.overrides[entry_id]
            found = True
        if found:
            self._save()
        return found

    def set_extra(self, tobacco_id_: str, **fields: Any) -> dict[str, Any]:
        """Set opened date, price per pack and pack size of a tobacco; ``None`` or ``""`` clears a field."""
        merged = dict(self.extras.get(tobacco_id_, {}))
        for name, value in fields.items():
            if value in (None, ""):
                merged.pop(name, None)
            else:
                merged[name] = value
        cleaned = self._clean_extras({tobacco_id_: merged}).get(tobacco_id_)
        if cleaned:
            self.extras[tobacco_id_] = cleaned
        else:
            self.extras.pop(tobacco_id_, None)
        self._save()
        return cleaned or {}
