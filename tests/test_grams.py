"""Default shares and the gram calculator."""

from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
import random

import pytest

from custom_components.hookah_mixer.engine import build_mix, default_shares, split_grams, stock_shortages

from .helpers import BY_ID


def _tenths(values) -> int:
    return round(sum(values) * 10)


def test_split_example() -> None:
    assert split_grams(20, (50, 30, 20)) == (10.0, 6.0, 4.0)
    assert split_grams(18, (50, 30, 20)) == (9.0, 5.4, 3.6)


def test_split_sum_is_exact_and_one_decimal() -> None:
    rng = random.Random(3)
    for _ in range(2000):
        n = rng.randint(1, 5)
        shares = [rng.randint(1, 60) for _ in range(n)]
        total = round(rng.uniform(2, 60), rng.randint(0, 3))
        grams = split_grams(total, shares)
        expected = int((Decimal(str(total)) * 10).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        assert _tenths(grams) == expected
        assert all(round(g, 1) == g for g in grams)
        assert all(g >= 0.1 for g in grams)


def test_split_rounding_goes_to_the_biggest_fraction() -> None:
    assert split_grams(10, (1, 1, 1)) == (3.4, 3.3, 3.3)


def test_split_keeps_every_flavour_at_least_a_tenth() -> None:
    grams = split_grams(1.0, (90, 5, 5))
    assert min(grams) >= 0.1
    assert _tenths(grams) == 10


def test_split_ignores_zero_shares() -> None:
    assert split_grams(10, (100, 0)) == (10.0, 0.0)


@pytest.mark.parametrize(
    ("total", "shares"),
    [(0, (50, 50)), (-5, (50, 50)), (10, ()), (10, (0, 0)), (10, (-1, 5)), (0.1, (50, 50))],
)
def test_split_rejects_bad_input(total, shares) -> None:
    with pytest.raises(ValueError):
        split_grams(total, shares)


def test_default_shares_sum_to_100() -> None:
    ids = ["t01", "t03", "t04", "t05", "t06", "t07"]
    for n in range(1, 7):
        assert sum(default_shares([BY_ID[i] for i in ids[:n]])) == pytest.approx(100)
    assert default_shares([]) == ()


def test_first_non_cooling_tobacco_is_the_base() -> None:
    shares = default_shares([BY_ID["t01"], BY_ID["t03"], BY_ID["t04"]])
    assert shares[0] == max(shares)
    assert sum(shares) == 100


def test_shares_depend_on_the_flavours_not_only_on_the_count() -> None:
    plain = default_shares([BY_ID["t03"], BY_ID["t10"], BY_ID["t07"]])  # peach, blueberry, strawberry
    spicy = default_shares([BY_ID["t03"], BY_ID["t10"], BY_ID["t09"]])  # peach, blueberry, cinnamon
    assert plain != spicy
    assert spicy[2] < plain[2]  # a loud flavour gets less
    assert spicy[2] <= 15


def test_cooling_flavour_is_capped_and_the_base_keeps_the_surplus() -> None:
    shares = default_shares([BY_ID["t02"], BY_ID["t01"], BY_ID["t03"]])  # mint given first on purpose
    assert shares[0] <= 10.0
    assert shares[1] == max(shares)  # grape leads: mint is only the finish
    assert sum(shares) == 100


def test_shares_are_steps_of_five() -> None:
    for ids in (["t01", "t03"], ["t03", "t10", "t09"], ["t06", "t07", "t11", "t12"]):
        assert all(s % 5 == 0 for s in default_shares([BY_ID[i] for i in ids]))


def test_dark_leaf_is_turned_down_next_to_a_light_one() -> None:
    from dataclasses import replace

    light, partner = replace(BY_ID["t03"], base="virginia"), BY_ID["t04"]
    same = default_shares([light, replace(partner, base="virginia")])
    mixed = default_shares([light, replace(partner, base="dark")])
    assert mixed[1] <= same[1]
    assert sum(mixed) == 100


def test_build_mix_attaches_shares() -> None:
    mix = build_mix([BY_ID["t01"], BY_ID["t02"]])
    assert mix.shares == (90.0, 10.0)
    assert mix.score >= 9


def test_stock_shortages() -> None:
    low = replace(BY_ID["t01"], stock_g=4.0)
    plenty = replace(BY_ID["t03"], stock_g=100.0)
    unknown = BY_ID["t04"]
    short = stock_shortages([low, plenty, unknown], (10.0, 6.0, 4.0))
    assert short == [(low, 6.0)]
    assert stock_shortages([plenty], (6.0,)) == []
