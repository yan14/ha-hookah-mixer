"""A stand-in for Home Assistant Larder with a small made-up stock, so the demo shows both."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from demo_data import CODES, KINDS, MIXES, MYSTERY, PAST, WORDS

from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError

FEATURES = ["get_stock", "get_history", "undo", "mark_opened", "take_grams", "take_note", "take_strict", "get_barcodes"]
FEATURES += ["transfer", "empty_containers"]
AREA = "cellar"


class DemoLarder:
    """The public actions of Larder that Mixmaker uses."""

    def __init__(self, hass: HomeAssistant, lang: str, now: datetime) -> None:
        self.words, self.now = WORDS[lang], now
        self.packs: list[dict[str, Any]] = []
        self.booked: dict[str, tuple[dict[str, Any], float, dict[str, Any]]] = {}
        self.bookings = 0
        self.todo: list[str] = []
        for i, (brand, name, *_, stock) in enumerate(KINDS):
            if stock is None:
                continue
            size, left, days, price, place = stock
            self.packs.append(
                {
                    "brand": brand,
                    "product": name,
                    "price": price,
                    "data": {
                        "device_id": f"pack{i}",
                        "compartment": f"{self.words['shelf']} {place}",
                        "packs": 1,
                        "net_grams": size,
                        "pack_grams": size,
                        "left_grams": float(left),
                        "opened": days is not None,
                        "opened_on": (now - timedelta(days=days)).date().isoformat() if days is not None else None,
                        "best_before": (now + timedelta(days=150 + 40 * i)).date().isoformat(),
                        "price": price,
                        "price_source": "receipt",
                        "store": self.words["shop"],
                    },
                }
            )
        self.packs.append(
            {
                "brand": MYSTERY["brand"],
                "product": MYSTERY["product"],
                "price": None,
                "data": {
                    "device_id": "mystery",
                    "compartment": f"{self.words['shelf']} 2",
                    "packs": 1,
                    "ean": MYSTERY["ean"],
                    "left_grams": float(MYSTERY["grams"]),
                    "opened": False,
                    "opened_on": None,
                },
            }
        )
        self.packs.append(  # an empty tin for the travel bag
            {
                "brand": None,
                "product": "",
                "price": None,
                "tin": True,
                "data": {
                    "device_id": "tin",
                    "compartment": self.words["bag"],
                    "packs": 1,
                    "left_grams": 0.0,
                    "opened": False,
                    "opened_on": None,
                    "weights_source": {"net": "amount"},
                },
            }
        )
        self.history = self._past()
        for service in ("get_stock", "get_history", "take", "undo", "mark_opened", "get_barcodes", "transfer"):
            hass.services.register("larder", service, getattr(self, service))
        hass.services.register("todo", "get_items", self.todo_items)
        hass.services.register("todo", "add_item", self.todo_add)
        hass.states["todo.demo"] = State(
            "todo.demo", "0", {"friendly_name": self.words["list"], "supported_features": 15}
        )

    def _entry(self, days: float, pack: dict[str, Any], grams: float, note: str | None) -> dict[str, Any]:
        return {
            "ts": (self.now - timedelta(days=days)).isoformat(),
            "product": pack["product"],
            "brand": pack["brand"],
            "outcome": "eaten",
            "packs": 0,
            "grams": grams,
            "note": note,
            "area_id": AREA,
        }

    def _past(self) -> list[dict[str, Any]]:
        by_name, out = {p["product"]: p for p in self.packs}, []
        for i, days in enumerate(PAST):
            key, names, shares, *_ = MIXES[i % len(MIXES)]
            for name, share in zip(names, shares, strict=True):
                out.append(self._entry(days, by_name[name], round(0.2 * share, 1), f"Mix: {self.words[key]}"))
        return out

    def get_stock(self, wanted: dict[str, Any]) -> dict[str, Any]:
        products = []
        for i, pack in enumerate(self.packs):
            data = pack["data"]
            left = data["left_grams"]
            if left <= 0:
                continue
            containers = [
                {
                    **data,
                    "fill_level": round(100 * left / data["net_grams"]) if "net_grams" in data else None,
                    "grams": left,
                }
            ]
            area = {"area_id": AREA, "name": self.words["cellar"], "packs": 1, "grams": left}
            line = {"product": pack["product"], "brand": pack["brand"], "packs": 1, "grams": left}
            line["areas"] = [{**area, "compartments": [data["compartment"]], "containers": containers}]
            products.append(line)
            if not pack["price"]:
                continue
            old, day = round(pack["price"] * (0.9 if i % 2 else 1.1), 2), self.now.date()
            line["store_prices"] = [
                {"store": self.words["shop"], "price": pack["price"], "day": (day - timedelta(days=30)).isoformat()},
                {"store": self.words["shop2"], "price": old, "day": (day - timedelta(days=140)).isoformat()},
            ]
            line["price_history"] = [{**p} for p in reversed(line["store_prices"])]
        tins = [p["data"] for p in self.packs if p.get("tin") and p["data"]["left_grams"] <= 0]
        empty = [
            {
                "device_id": d["device_id"],
                "name": self.words["tin"],
                "area_id": AREA,
                "area": self.words["cellar"],
                "compartment": d["compartment"],
            }
            for d in tins
        ]
        more = {"empty": empty} if wanted.get("empty") else {}
        return {"api_version": 1, "features": FEATURES, "count": len(products), "products": products, **more}

    def get_history(self, _data: dict[str, Any]) -> dict[str, Any]:
        return {"api_version": 1, "features": FEATURES, "entries": self.history}

    def get_barcodes(self, _data: dict[str, Any]) -> dict[str, Any]:
        rows = [
            {"ean": ean, "brand": c["brand"], "name": c["name"], "pack_grams": c["pack_g"], "aromas": c["notes"]}
            for ean, c in CODES.items()
        ]
        return {"api_version": 1, "features": FEATURES, "count": len(rows), "barcodes": rows}

    def _undo_id(self) -> str:
        self.bookings += 1
        return f"undo{self.bookings}"

    def _pack(self, data: dict[str, Any]) -> dict[str, Any]:
        wanted = data.get("device_id")
        wanted = wanted if isinstance(wanted, list) else [wanted]
        found = next((p for p in self.packs if p["data"]["device_id"] in wanted), None)
        if found is None:
            raise HomeAssistantError("not in stock")
        return found

    def take(self, data: dict[str, Any]) -> dict[str, Any]:
        pack = self._pack(data)
        left = pack["data"]["left_grams"]
        want = float(data.get("grams") or left)
        if data.get("strict") and want > left:
            raise HomeAssistantError(f"{self.words['short']}: {left:g} g / {want:g} g")
        got = round(min(want, left), 1)
        pack["data"]["left_grams"] = round(left - got, 1)
        entry = self._entry(0, pack, got, data.get("note"))
        self.history = [entry, *self.history]
        undo_id = self._undo_id()
        self.booked[undo_id] = (pack, got, entry)
        short = {"short": round(want - got, 1)} if want > got else {}
        return {"product": pack["product"], "grams": got, "undo_id": undo_id, **short}

    def transfer(self, data: dict[str, Any]) -> dict[str, Any]:
        source, target = self._pack({"device_id": data["source"]}), self._pack({"device_id": data["target"]})
        left, held, grams = source["data"]["left_grams"], target["data"]["left_grams"], float(data["amount"])
        if grams > left:
            raise HomeAssistantError(f"{self.words['short']}: {left:g} g / {grams:g} g")
        if held and target["product"] != source["product"]:
            raise HomeAssistantError(self.words["other"])
        source["data"]["left_grams"] = round(left - grams, 1)
        target["data"]["left_grams"] = round(held + grams, 1)
        target["product"] = source["product"]
        undo_id = self._undo_id()
        self.booked[undo_id] = (source, grams, {"to": target})
        amount = target["data"]["left_grams"]
        return {"amount": grams, "target": {"amount": amount, "new": not held}, "undo_id": undo_id}

    def undo(self, data: dict[str, Any]) -> dict[str, Any]:
        pack, got, entry = self.booked.pop(data["undo_id"])
        if tin := entry.get("to"):
            tin["data"]["left_grams"] = round(tin["data"]["left_grams"] - got, 1)
        pack["data"]["left_grams"] = round(pack["data"]["left_grams"] + got, 1)
        self.history = [e for e in self.history if e is not entry]
        return {"undone": True}

    def mark_opened(self, data: dict[str, Any]) -> dict[str, Any]:
        pack = self._pack(data)
        already = pack["data"]["opened"]
        if not already:
            pack["data"].update(opened=True, opened_on=self.now.date().isoformat())
        return {"product": pack["product"], "already_open": already}

    def todo_items(self, data: dict[str, Any]) -> dict[str, Any]:
        return {data["entity_id"]: {"items": [{"summary": x} for x in self.todo]}}

    def todo_add(self, data: dict[str, Any]) -> None:
        self.todo.append(data["item"])
