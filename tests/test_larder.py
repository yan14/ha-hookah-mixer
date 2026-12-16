"""Reading the stock from Larder: format, matching, grams and areas (made-up data)."""

from custom_components.hookah_mixer.engine import Tobacco, match_items, parse_stock

ANSWER = {
    "count": 3,
    "products": [
        {
            "product": "Berry Blast",
            "brand": "Acme",
            "packs": 3,
            "grams": 220.0,
            "ml": None,
            "areas": [
                {
                    "area_id": "cellar",
                    "name": "Keller",
                    "packs": 2,
                    "grams": 200.0,
                    "compartments": [],
                    "device_ids": [],
                },
                {"area_id": "trip", "name": "Urlaub", "packs": 1, "grams": 20.0, "compartments": [], "device_ids": []},
            ],
        },
        {
            "product": "SUNNY",
            "brand": None,
            "packs": 1,
            "grams": None,
            "areas": [{"area_id": "cellar", "name": "Keller", "packs": 1, "grams": None}],
        },
        {
            "product": "Mystery Mix",
            "brand": "Zeta",
            "packs": 1,
            "grams": 25.0,
            "areas": [{"area_id": "trip", "name": "Urlaub", "packs": 1, "grams": 25.0}],
        },
        {"brand": "Broken"},
        "junk",
    ],
}
TOBACCOS = [
    Tobacco(id="acme-berry-blast", name="Berry Blast", brand="Acme"),
    Tobacco(id="acme-sunny", name="Sunny", brand="Acme"),
    Tobacco(id="ocean-hookah-kaif", name="Kaif", brand="Ocean Hookah"),
]


def test_parse_skips_broken_lines() -> None:
    items = parse_stock(ANSWER)
    assert [i.product for i in items] == ["Berry Blast", "SUNNY", "Mystery Mix"]
    assert parse_stock(None) == [] and parse_stock({"products": "x"}) == []


def test_amount_per_area() -> None:
    blast = parse_stock(ANSWER)[0]
    assert blast.amount() == (3, 220.0)
    assert blast.amount({"cellar"}) == (2, 200.0)
    assert blast.amount({"trip"}) == (1, 20.0)
    assert blast.amount({"nowhere"}) == (0, None)
    assert parse_stock(ANSWER)[1].amount() == (1, None)  # size unknown


def test_matching_is_tolerant() -> None:
    items = parse_stock(ANSWER) + parse_stock(
        {
            "products": [
                {"product": "Kaif", "brand": "Ocean", "areas": []},
                {"product": "Acme Berry Blast", "brand": None, "areas": []},
                {"product": "Berry Blasst", "brand": "Acme", "areas": []},
                {"product": "Kàif", "brand": "Other", "areas": []},
            ]
        }
    )
    matched, unmatched = match_items(items, TOBACCOS)
    assert len(matched["acme-berry-blast"]) == 3  # exact, brand in the product text, small typo
    assert len(matched["acme-sunny"]) == 1  # case and missing brand
    assert len(matched["ocean-hookah-kaif"]) == 1  # shorter brand form
    assert sorted(i.product for i in unmatched) == ["Kàif", "Mystery Mix"]


def test_compartments_are_places() -> None:
    from custom_components.hookah_mixer.engine import place_key

    line = parse_stock(
        {
            "products": [
                {
                    "product": "Berry Blast",
                    "brand": "Acme",
                    "areas": [
                        {
                            "area_id": "cellar",
                            "name": "Keller",
                            "packs": 2,
                            "grams": 200.0,
                            "compartments": ["Regal 1", "Regal 2", " "],
                        },
                        {"area_id": "trip", "name": "Urlaub", "packs": 1, "grams": 20.0, "compartments": "Tasche"},
                    ],
                }
            ]
        }
    )[0]
    assert line.areas[0].compartments == ("Regal 1", "Regal 2")
    assert line.areas[1].compartments == ()  # not a list: ignored
    assert place_key("cellar", "Regal 1") == "cellar|Regal 1" and place_key("cellar") == "cellar"
    # a whole area is exact, a compartment gives an upper bound
    assert line.amount_ex({"cellar"}) == (2, 200.0, False)
    assert line.amount_ex({"cellar|Regal 1"}) == (2, 200.0, True)
    assert line.amount_ex({"cellar|Regal 3"}) == (0, None, False)
    assert line.amount_ex({"cellar|Regal 1", "cellar|Regal 2"}) == (2, 200.0, True)  # counted once
    assert line.amount_ex({"trip", "cellar|Regal 2"}) == (3, 220.0, True)
