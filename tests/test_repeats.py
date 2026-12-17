"""A flavour that two tobaccos of a mix share counts as a repetition (made-up data)."""

from collections import Counter
import random

from custom_components.hookah_mixer.engine import (
    Tobacco,
    build_mix,
    default_shares,
    mix_and_match,
    mix_score,
    repeated_notes,
)

from .helpers import BY_ID, STOCK

LIME_COCO = Tobacco.from_name("a", "Lime Coconut", "X", strength=4)
PEACH_ICE = Tobacco.from_name("b", "Peach Ice", "X", strength=4)
PEACH_BLUE = Tobacco.from_name("c", "Peach Blueberry", "X", strength=4)
MANGO_ICE = Tobacco.from_name("d", "Mango Ice", "X", strength=4)
VANILLA_PEACH = Tobacco.from_name("e", "Vanilla Peach", "X", strength=4)
VANILLA_PEAR = Tobacco.from_name("f", "Vanilla Pear", "X", strength=4)


def test_repeated_notes_ignore_cooling_and_soft_base_notes() -> None:
    assert repeated_notes([("peach", "ice"), ("peach", "blueberry")]) == ("peach",)
    assert repeated_notes([("peach", "ice"), ("mango", "ice")]) == ()  # ice twice is fine
    assert repeated_notes([("vanilla", "peach"), ("vanilla", "pear")]) == ()
    assert repeated_notes([("peach",), ("mango",)]) == ()
    assert repeated_notes([]) == ()


def test_repeat_costs_points_and_is_reported() -> None:
    twice = mix_score([LIME_COCO, PEACH_ICE, PEACH_BLUE])
    assert twice.repeats == ("peach",) and "repeat" in twice.warnings
    once = mix_score([LIME_COCO, MANGO_ICE, PEACH_BLUE])
    assert once.repeats == () and "repeat" not in once.warnings
    assert build_mix([LIME_COCO, PEACH_ICE, PEACH_BLUE]).repeats == ("peach",)
    assert mix_score([VANILLA_PEACH, VANILLA_PEAR]).repeats == ()


def test_repeat_gets_a_smaller_share() -> None:
    with_repeat = default_shares([LIME_COCO, PEACH_ICE, PEACH_BLUE])
    assert abs(sum(with_repeat) - 100.0) < 0.5
    # the two peach tobaccos together do not take more than the base
    assert with_repeat[1] + with_repeat[2] <= with_repeat[0] * 1.5 + 5


def test_mix_and_match_repeats_flavours_less_often() -> None:
    peach = BY_ID["t03"]
    pool = [*STOCK, Tobacco.from_name("p2", "Peach Mango", "Zulu", strength=4)]
    draws = Counter(
        "p2" in {t.id for t in mix_and_match(peach, pool, rng=random.Random(s), max_tries=1).tobaccos}
        for s in range(300)
    )
    assert draws[True] < 30  # rarely chosen next to another peach
