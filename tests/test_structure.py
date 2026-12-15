"""Mixology: roles, aroma strength and taste balance."""

from custom_components.hookah_mixer.engine import Tobacco, mix_score
from custom_components.hookah_mixer.engine.structure import (
    ACCENT,
    BASE,
    FRESH,
    PARTNER,
    assign_roles,
    balance,
    potency_of,
)

from .helpers import BY_ID


def test_roles() -> None:
    roles = assign_roles([BY_ID["t03"], BY_ID["t10"], BY_ID["t09"], BY_ID["t02"]])  # peach, blueberry, cinnamon, mint
    assert roles == (BASE, PARTNER, ACCENT, FRESH)


def test_a_cooling_finish_does_not_make_a_fruit_an_accent() -> None:
    lychee_ice = Tobacco.from_name("x", "Lychee Ice")
    assert potency_of(lychee_ice) < 1.4
    assert assign_roles([BY_ID["t03"], lychee_ice]) == (BASE, PARTNER)


def test_loud_flavours_have_higher_potency() -> None:
    assert potency_of(BY_ID["t09"]) > potency_of(BY_ID["t03"])  # cinnamon vs peach
    assert potency_of(BY_ID["t02"]) > potency_of(BY_ID["t03"])  # mint vs peach


def test_all_sweet_mix_is_flagged() -> None:
    sweet = [Tobacco.from_name("a", "Bubblegum"), Tobacco.from_name("b", "Vanilla"), Tobacco.from_name("c", "Caramel")]
    value, issue = balance(sweet)
    assert issue == "too_sweet" and value < 0.7
    assert "too_sweet" in mix_score(sweet).warnings


def test_sweet_with_tart_is_balanced() -> None:
    mix = [BY_ID["t03"], BY_ID["t04"]]  # peach + lemon
    value, issue = balance(mix)
    assert issue is None and value == 1.0
    assert not {"too_sweet", "too_sharp"} & set(mix_score(mix).warnings)


def test_all_sour_mix_is_flagged() -> None:
    sharp = [Tobacco.from_name("a", "Lemon"), Tobacco.from_name("b", "Grapefruit"), Tobacco.from_name("c", "Lime")]
    assert balance(sharp)[1] == "too_sharp"


def test_balance_moves_the_score() -> None:
    good = mix_score([BY_ID["t03"], BY_ID["t04"]]).total
    cloying = mix_score([Tobacco.from_name("a", "Bubblegum"), Tobacco.from_name("b", "Vanilla")]).total
    assert good > cloying
