"""Mix and match."""

from collections import Counter
from dataclasses import replace
import random

import pytest

from custom_components.hookah_mixer.engine import Tobacco, mix_and_match

from .helpers import BY_ID, STOCK


def _ids(mix) -> tuple[str, ...]:
    return tuple(t.id for t in mix.tobaccos)


def test_same_seed_same_mix() -> None:
    a = mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(7))
    b = mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(7))
    assert _ids(a) == _ids(b)


def test_mix_has_the_start_first_and_the_requested_size() -> None:
    for size in (2, 3, 4):
        mix = mix_and_match(BY_ID["t03"], STOCK, size=size, rng=random.Random(size))
        assert mix is not None
        assert mix.tobaccos[0].id == "t03"
        assert len(mix.tobaccos) == size
        assert len({t.id for t in mix.tobaccos}) == size
        assert sum(mix.shares) == pytest.approx(100)
        assert mix.score >= 7.0


def test_not_always_the_same_mix() -> None:
    results = Counter(_ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(seed))) for seed in range(200))
    assert len(results) >= 8
    assert results.most_common(1)[0][1] < 60  # no single mix dominates


def test_recent_mixes_become_rarer() -> None:
    seeds = range(300)
    plain = Counter(_ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(s), max_tries=1)) for s in seeds)
    favourite = plain.most_common(1)[0][0]
    recent = [list(favourite)]
    with_recent = Counter(
        _ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(s), recent=recent, max_tries=1)) for s in seeds
    )
    assert with_recent[favourite] < plain[favourite] * 0.7


def test_exact_repeat_is_redrawn() -> None:
    first = mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(1))
    again = mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(1), recent=[_ids(first)])
    assert _ids(again) != _ids(first)
    assert "recent_repeat" not in again.warnings


def test_repeat_is_flagged_when_there_is_no_choice() -> None:
    pair = [BY_ID["t01"], BY_ID["t02"]]
    first = mix_and_match(pair[0], pair, size=2, rng=random.Random(1))
    again = mix_and_match(pair[0], pair, size=2, rng=random.Random(2), recent=[_ids(first)])
    assert _ids(again) == _ids(first)
    assert "recent_repeat" in again.warnings


def test_at_most_one_cooling_flavour() -> None:
    for seed in range(100):
        mix = mix_and_match(BY_ID["t01"], STOCK, size=4, rng=random.Random(seed))
        assert sum(1 for t in mix.tobaccos if t.is_coolant) <= 1


def test_mixes_are_not_one_sided() -> None:
    for seed in range(100):
        mix = mix_and_match(BY_ID["t03"], STOCK, size=3, rng=random.Random(seed))
        assert "one_sided" not in mix.warnings
        assert "clash" not in mix.warnings


def test_empty_stock_is_not_used() -> None:
    candidates = [replace(t, stock_g=0.0) if t.id == "t02" else t for t in STOCK]
    for seed in range(50):
        mix = mix_and_match(BY_ID["t01"], candidates, rng=random.Random(seed))
        assert "t02" not in _ids(mix)


def test_returns_none_when_nothing_fits() -> None:
    gum = BY_ID["t14"]
    herbs = [Tobacco.from_name("h1", "Basil"), Tobacco.from_name("h2", "Sage")]
    assert mix_and_match(gum, herbs, rng=random.Random(1)) is None
    assert mix_and_match(gum, [], rng=random.Random(1)) is None


def test_fewer_partners_than_size_gives_a_smaller_mix() -> None:
    mix = mix_and_match(BY_ID["t01"], [BY_ID["t01"], BY_ID["t02"]], size=4, rng=random.Random(1))
    assert _ids(mix) == ("t01", "t02")


def test_size_must_be_at_least_two() -> None:
    with pytest.raises(ValueError):
        mix_and_match(BY_ID["t01"], STOCK, size=1)
