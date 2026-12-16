"""Recipe templates."""

from dataclasses import replace
import random

import pytest

from custom_components.hookah_mixer.engine import (
    TEMPLATES,
    Tobacco,
    assign_roles,
    fill_template,
    mix_from_template,
)
from custom_components.hookah_mixer.engine.templates import BY_ID, FRUIT

from .helpers import BY_ID as STOCK_BY_ID, STOCK


def _ids(mix) -> tuple[str, ...]:
    return tuple(t.id for t in mix.tobaccos)


def test_templates_are_well_formed() -> None:
    assert {t.id for t in TEMPLATES} == {"sour", "dessert", "long_drink", "berry_bowl"}
    for template in TEMPLATES:
        assert template.slots[0].role == "base" and not template.slots[0].optional
        assert template.direction in {"sweet", "tart", "fresh", "rich"}
        assert sum(1 for s in template.slots if not s.optional) >= 2


def test_sour_is_fruit_base_citrus_and_cooling_finish() -> None:
    for seed in range(40):
        mix = fill_template(BY_ID["sour"], STOCK, rng=random.Random(seed))
        assert mix is not None and len(mix.tobaccos) == 3  # the test stock has a cooling flavour
        base, partner, finish = mix.tobaccos
        assert base.families & (FRUIT - {"citrus"}) and not base.is_coolant
        assert "citrus" in partner.families
        assert finish.is_coolant
        assert sum(mix.shares) == pytest.approx(100)
        assert assign_roles(mix.tobaccos)[2] == "fresh"
        assert mix.shares[2] <= 10  # a cooling finish stays small


def test_long_drink_has_tropical_base() -> None:
    for seed in range(30):
        mix = fill_template(BY_ID["long_drink"], STOCK, rng=random.Random(seed))
        assert mix is not None
        assert _ids(mix)[0] == "t11"  # the only tropical tobacco in the test stock
        assert mix.tobaccos[-1].is_coolant


def test_dessert_has_creamy_base_and_optional_spice_accent() -> None:
    seen_accent = False
    for seed in range(40):
        mix = fill_template(BY_ID["dessert"], STOCK, rng=random.Random(seed))
        assert mix is not None
        assert _ids(mix)[0] == "t06"  # vanilla is the only creamy tobacco
        assert 2 <= len(mix.tobaccos) <= 3
        seen_accent = seen_accent or "t09" in _ids(mix)
    assert seen_accent


def test_optional_slot_stays_empty_when_nothing_fits() -> None:
    shelf = [t for t in STOCK if t.id != "t09"]
    mix = fill_template(BY_ID["dessert"], shelf, rng=random.Random(1))
    assert mix is not None and len(mix.tobaccos) == 2


def test_cooling_finish_is_optional() -> None:
    no_cooling = [t for t in STOCK if not t.is_coolant]
    mix = fill_template(BY_ID["sour"], no_cooling, rng=random.Random(1))
    assert mix is not None and len(mix.tobaccos) == 2


def test_none_when_a_required_slot_has_no_candidate() -> None:
    no_citrus = [t for t in STOCK if "citrus" not in t.families]
    assert fill_template(BY_ID["sour"], no_citrus, rng=random.Random(1)) is None
    assert fill_template(BY_ID["sour"], [], rng=random.Random(1)) is None


def test_start_tobacco_goes_into_its_slot() -> None:
    mix = fill_template(BY_ID["sour"], STOCK, start=STOCK_BY_ID["t04"], rng=random.Random(3))  # lemon = citrus slot
    assert mix is not None and "t04" in _ids(mix)
    assert mix.tobaccos[1].id == "t04"
    assert mix.tobaccos[0].id != "t04"


def test_start_that_fits_no_slot_gives_none() -> None:
    assert fill_template(BY_ID["sour"], STOCK, start=STOCK_BY_ID["t13"], rng=random.Random(1)) is None  # basil


def test_empty_stock_is_not_used() -> None:
    shelf = [replace(t, stock_g=0.0) if t.id == "t04" else t for t in STOCK]
    for seed in range(20):
        mix = fill_template(BY_ID["sour"], shelf, rng=random.Random(seed))
        assert mix is None or "t04" not in _ids(mix)


def test_same_seed_same_mix_and_variety() -> None:
    a = fill_template(BY_ID["berry_bowl"], STOCK, rng=random.Random(5))
    b = fill_template(BY_ID["berry_bowl"], STOCK, rng=random.Random(5))
    assert _ids(a) == _ids(b)
    results = {_ids(fill_template(BY_ID["sour"], STOCK, rng=random.Random(s), max_tries=1)) for s in range(60)}
    assert len(results) >= 4


def test_recent_repeat_is_redrawn_or_flagged() -> None:
    first = fill_template(BY_ID["sour"], STOCK, rng=random.Random(2))
    again = fill_template(BY_ID["sour"], STOCK, rng=random.Random(2), recent=[_ids(first)])
    assert _ids(again) != _ids(first)
    tiny = [STOCK_BY_ID["t01"], STOCK_BY_ID["t04"], STOCK_BY_ID["t02"]]
    one = fill_template(BY_ID["sour"], tiny, rng=random.Random(1))
    flagged = fill_template(BY_ID["sour"], tiny, rng=random.Random(2), recent=[_ids(one)])
    assert "recent_repeat" in flagged.warnings


def test_direction_pulls_the_draw() -> None:
    # a tart partner is drawn more often than a sweet one when the direction is "tart"
    sweet_lime = Tobacco("x1", "Candy Lime", "Test", notes=("lime", "candy"))
    tart = Tobacco.from_name("x2", "Grapefruit", "Test")
    pool = [STOCK_BY_ID["t01"], STOCK_BY_ID["t02"], sweet_lime, tart]
    counts = {"x1": 0, "x2": 0}
    for seed in range(300):
        mix = fill_template(BY_ID["sour"], pool, rng=random.Random(seed), max_tries=1)
        if mix:
            counts[mix.tobaccos[1].id] += 1
    assert counts["x2"] > counts["x1"]


def test_auto_picks_some_template_and_names_it() -> None:
    used = set()
    for seed in range(40):
        made = mix_from_template("auto", STOCK, rng=random.Random(seed))
        assert made is not None
        template_id, mix = made
        assert template_id in BY_ID and len(mix.tobaccos) >= 2
        used.add(template_id)
    assert len(used) >= 3


def test_auto_with_start_only_uses_templates_it_fits() -> None:
    for seed in range(30):
        made = mix_from_template("auto", STOCK, start=STOCK_BY_ID["t06"], rng=random.Random(seed))
        assert made is not None and made[0] == "dessert"


def test_auto_gives_none_for_an_empty_shelf_and_unknown_id_raises() -> None:
    assert mix_from_template("auto", [], rng=random.Random(1)) is None
    with pytest.raises(KeyError):
        mix_from_template("nope", STOCK)
