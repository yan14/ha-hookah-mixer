"""What the demo starts with. Every brand, tobacco, shop and price is made up."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

# brand, name, flavours, leaf, strength, stock: (pack size, grams left, days open or None, price, compartment) or None
KINDS: list[tuple[str, str, list[str], str, str, tuple[int, float, int | None, float, str] | None]] = [
    ("Nordlicht", "Mango Tango", ["mango", "passion_fruit"], "virginia", "light", (200, 142, 8, 17.9, "1")),
    ("Nordlicht", "Beerentraum", ["raspberry", "blueberry"], "virginia", "medium", (200, 88, 29, 17.9, "1")),
    ("Nordlicht", "Apfelgarten", ["double_apple", "anise"], "dark", "medium", (50, 12, 20, 5.5, "2")),
    ("Nordlicht", "Rosengarten", ["rose", "lychee"], "virginia", "light", (50, 27, 71, 5.5, "2")),
    ("Nordlicht", "Polarminze", ["mint", "menthol"], "virginia", "medium", None),
    ("Nordlicht", "Kirschgarten", ["cherry"], "virginia", "light", None),
    ("Nordlicht", "Blutmond", ["blood_orange", "pomegranate"], "dark", "strong", None),
    ("Kiezblatt", "Zitronenfalter", ["lemon", "lime"], "virginia", "light", (50, 31, 15, 5.5, "1")),
    ("Kiezblatt", "Traubenzauber", ["grape"], "dark", "strong", (25, 14, 12, 3.2, "2")),
    ("Kiezblatt", "Vanillekipferl", ["vanilla", "cookie"], "virginia", "light", (100, 64, 40, 9.9, "2")),
    ("Kiezblatt", "Späti Deluxe", ["energy", "lime"], "virginia", "medium", None),
    ("Kiezblatt", "Currywurst Forever", ["cinnamon", "caramel"], "dark", "strong", None),
    ("Kiezblatt", "Melonenparty", ["watermelon", "melon"], "virginia", "light", None),
    ("Hafenrauch", "Eisbrise", ["mint", "ice"], "virginia", "medium", (200, 166, 22, 19.9, "1")),
    ("Hafenrauch", "Pfirsich Royal", ["peach", "ice_tea"], "virginia", "light", (200, 200, None, 19.9, "1")),
    ("Hafenrauch", "Kolakiste", ["cola", "lemon"], "virginia", "light", (200, 200, None, 19.9, "2")),
    ("Hafenrauch", "Kokosdampfer", ["coconut", "pineapple"], "virginia", "light", None),
    ("Hafenrauch", "Lotsenkaffee", ["coffee", "caramel"], "dark", "strong", None),
    ("Sternwarte", "Erdbeermond", ["strawberry", "cream"], "virginia", "light", (25, 25, None, 3.5, "2")),
    ("Sternwarte", "Kiwikomet", ["kiwi", "banana"], "virginia", "light", None),
    ("Sternwarte", "Lavendelnebel", ["lavender", "blueberry"], "virginia", "medium", None),
    ("Sternwarte", "Gurkengalaxie", ["cucumber", "lime"], "virginia", "light", None),
    ("Sternwarte", "Nussplanet", ["hazelnut", "chocolate"], "dark", "medium", None),
    ("Sternwarte", "Grüner Riese", ["green_tea", "white_grape"], "virginia", "light", None),
]
WORDS = {
    "de": {
        "evening": "Sommerabend", "cinema": "Winterkino", "breakfast": "Frühstück", "roses": "Rosenbeet",
        "note": "Nächstes Mal etwas weniger Minze", "shelf": "Regal", "cellar": "Keller", "shop": "Musterladen",
        "shop2": "Kiosk am Eck", "list": "Einkaufsliste", "bowl": "Mein Kopf", "good": "Rund und kühl, sehr lange Runde",
        "short": "Nicht genug da", "tin": "Reisedose", "bag": "Reisetasche", "pod": "Pod-Dose", "drawer": "Schublade",
        "other": "In der Dose ist etwas anderes", "variant": "Sommerabend, Variante 2",
        "coal": "Naturkohle 27 mm", "tips": "Mundstücke",
    },
    "en": {
        "evening": "Summer evening", "cinema": "Winter cinema", "breakfast": "Breakfast", "roses": "Bed of roses",
        "note": "A little less mint next time", "shelf": "Shelf", "cellar": "Cellar", "shop": "Sample Store",
        "shop2": "Corner Kiosk", "list": "Shopping list", "bowl": "My bowl", "good": "Smooth and cool, a long session",
        "short": "Not enough left", "tin": "Travel tin", "bag": "Travel bag", "pod": "Pod tin", "drawer": "Drawer",
        "other": "There is something else in the tin", "variant": "Summer evening, variation 2",
        "coal": "Natural coal 27 mm", "tips": "Mouthpieces",
    },
}  # fmt: skip
MIXES = [
    ("evening", ["Mango Tango", "Zitronenfalter", "Eisbrise"], [60, 30, 10], 5, True, 6),
    ("cinema", ["Traubenzauber", "Eisbrise"], [70, 30], 4, False, 5),
    ("breakfast", ["Apfelgarten", "Vanillekipferl"], [65, 35], 4, True, 4),
    ("roses", ["Beerentraum", "Rosengarten", "Eisbrise"], [50, 40, 10], 3, False, 1),
]
SESSIONS = {"evening": (47, 24, 9), "cinema": (24, 4), "breakfast": (38,), "roses": (17,)}  # days ago, the oldest first
SESSION = {"setup": {"device": "hmd", "head": "phunnel"}, "smoke": {"coals": "2x 27", "minutes": 70}}
RATED = {  # sessions with another set-up, stars and flavours, by days ago
    47: {
        "setup": {"device": "foil", "head": "vortex"},
        "smoke": {"coals": "3x 26", "minutes": 50},
        "stars": 3,
        "taste": {"mint": "much"},
    },
    24: {"start": {"minutes": 7}, "stars": 5, "taste": {"mango": "yes", "mint": "much"}},
    17: {"taste": {"mint": "much", "rose": "yes"}},
    9: {"start": {"minutes": 8}, "stars": 5, "taste": {"mint": "much"}},
}
HAD = {"evening": [65, 30, 5], "roses": [70, 25, 5]}  # the shares of these sessions, the mixes were changed since
PAST = (1, 4, 8, 15, 19, 27, 33, 41, 52, 60, 75, 88, 101, 120, 133, 150)


def catalog() -> list[dict[str, Any]]:
    """The dataset of the demo, in the shape of ``data/flavors.json``."""
    return [
        {"brand": brand, "name": name, "notes": notes, "base": base, "strength": strength}
        for brand, name, notes, base, strength, _ in KINDS
    ]


# a pack in Larder whose name says little, and the list of barcodes that knows it (the range shops use for themselves)
MYSTERY = {"ean": "2000000001012", "brand": "", "product": "NL MM 200 g", "grams": 163}
CODES = {
    "2000000001012": {"brand": "Nordlicht", "name": "Mitternachtsminze", "pack_g": 200, "notes": ["mint", "blueberry"]},
    "2000000001029": {"brand": "Kiezblatt", "name": "Zitronenfalter", "pack_g": 50, "notes": ["lemon", "lime"]},
    "2000000001036": {"brand": "Kiezblatt", "name": "Sonnendeck", "pack_g": 25, "notes": ["pineapple", "coconut"]},
}


def own_stock(lang: str, now: datetime, ids: dict[str, str]) -> dict[str, Any]:
    """Own packs: they count as soon as the demo is told not to read the stock from Larder."""
    day = (now - timedelta(days=60)).date().isoformat()
    packs = []
    for i, (_, name, *_, stock) in enumerate(k for k in KINDS if k[-1]):
        size, left, days, price, place = stock
        packs.append(
            {
                "id": f"own{i}",
                "tobacco": ids[name],
                "grams": left,
                "size": size,
                "opened": (now - timedelta(days=days)).date().isoformat() if days is not None else "",
                "price": price,
                "place": f"{WORDS[lang]['shelf']} {place}",
                "tare": 35,
                "added": day,
            }
        )
    log = [
        {
            "id": f"log{n}",
            "ts": (now - timedelta(days=n)).isoformat(),
            "how": "taken",
            "note": f"Mix: {WORDS[lang][key]}",
            "parts": [
                {"pack": p, "delta": -round(20 * share / 100, 1)}
                for name, share in zip(names, shares, strict=True)
                for p in packs
                if p["tobacco"] == ids[name]
            ],
        }
        for n, (key, names, shares, *_) in zip((41, 26, 12), MIXES, strict=False)
    ]
    prices = [
        {"tobacco": p["tobacco"], "day": day, "price": p["price"], "size": p["size"]} for p in packs if p["price"]
    ]
    return {"packs": packs, "log": log, "prices": prices}


# what guests said about one session: stars and words, never who
GUESTS = {"stars": [0, 0, 1, 2, 1], "said": {"fresh": 2}}


def user_data(lang: str, now: datetime, tobacco_id: Any) -> dict[str, Any]:
    """Saved mixes with ratings, a note, diary entries and a bowl."""
    words = WORDS[lang]
    ids = {name: tobacco_id(brand, name) for brand, name, *_ in KINDS}
    mixes = []
    for i, (key, names, shares, rating, favorite, count) in enumerate(MIXES):
        ts = (now - timedelta(days=PAST[i], hours=3)).isoformat()
        mixes.append(
            {
                "ids": [ids[n] for n in names],
                "shares": shares,
                "total_g": 20,
                "rating": rating,
                "favorite": favorite,
                "ts": ts,
                "mixed_ts": ts,
                "count": count,
                "saved": True,
                "name": words[key],
                "note": words["note"] if key == "roses" else "",
                "diary": [
                    *(
                        {
                            "ts": (now - timedelta(days=d, hours=2)).isoformat(),
                            **SESSION,
                            **(RATED.get(d, {}) if key in ("evening", "roses") else {}),
                            "shares": dict(zip([ids[n] for n in names], HAD.get(key, shares), strict=True)),
                            **({"guests": GUESTS} if key == "evening" and d == min(SESSIONS["evening"]) else {}),
                        }
                        for d in SESSIONS.get(key, ())
                    ),
                    *([{"ts": ts, "result": words["good"]}] if key == "evening" else []),
                ],
            }
        )
    pod = mixes[1]
    booked = {"id": "", "grams": 20, "cost": None}
    content = {
        **{k: pod[k] for k in ("ids", "shares", "name")},
        "key": "|".join(sorted(pod["ids"])),
        "grams": 20,
        "ts": (now - timedelta(days=2, hours=1)).isoformat(),
        "booked": booked,
    }
    boxes = [
        {"id": "pod1", "name": f"{words['pod']} 1", "place": words["drawer"], "content": content},
        {"id": "pod2", "name": f"{words['pod']} 2", "place": words["drawer"]},
    ]
    # mixed for tonight, not smoked yet
    other = mixes[0]
    waits = {**{k: other[k] for k in ("ids", "shares", "name")}, "key": "|".join(sorted(other["ids"])), "grams": 15}
    ready = [
        {
            "id": "r1",
            "content": {**waits, "ts": (now - timedelta(minutes=50)).astimezone(UTC).isoformat(), "booked": booked},
        }
    ]
    first = mixes[0]
    mixes.append(
        {
            **first,
            "shares": [50, 35, 15],
            "rating": 4,
            "favorite": False,
            "count": 2,
            "name": words["variant"],
            "diary": [],
            "variant": 1,
            "of": "|".join(sorted(first["ids"])),
        }
    )
    return {
        "guests": [
            {"id": "anna", "name": "Anna", "likes": ["mango", "fam:berry"], "dislikes": ["fam:fresh_cool"]},
            {"id": "ben", "name": "Ben", "likes": ["lemon", "cola"], "dislikes": ["fam:floral"]},
        ],
        "owned": [ids[name] for _, name, *_, stock in KINDS if stock],
        "mixes": mixes,
        "boxes": boxes,
        "ready": ready,
        "menu": {
            "items": [
                {"id": f"menu{i}", "ids": m["ids"], "shares": m["shares"], "name": m["name"]}
                for i, m in enumerate(mixes[:3])
            ]
        },
        "supplies": {
            "items": [
                {"id": "coal", "name": words["coal"], "kind": "coal", "size": 27, "amount": 14, "pack": 64}
                | {"price": 7.9, "low": 20, "added": (now - timedelta(days=5)).isoformat()},
                {"id": "tips", "name": words["tips"], "kind": "mouthpiece", "amount": 80, "pack": 100, "per": 2}
                | {"added": (now - timedelta(days=5)).isoformat()},
            ],
        },
        "care": [
            {"id": "bowl", "on": True, "sessions": 2, "log": [(now - timedelta(days=12)).isoformat()]},
            {"id": "hose", "on": True, "sessions": 8, "days": 30, "log": [(now - timedelta(days=9)).isoformat()]},
        ],
        "own_stock": own_stock(lang, now, ids),
        "codes": CODES,
        "opinions": {
            ids["Mango Tango"]: {"taste": 5, "tolerate": 5, "heat": "little"},
            ids["Traubenzauber"]: {"taste": 4, "tolerate": 3, "heat": "much"},
            ids["Rosengarten"]: {"taste": 2, "tolerate": 4},
        },
        "heads": [{"id": "demo", "name": words["bowl"], "grams": 20, "count": 1, "default": True}],
    }
