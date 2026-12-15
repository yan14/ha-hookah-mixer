"""Pair and combination scores, step-by-step suggestions."""

from dataclasses import replace
from itertools import combinations

from custom_components.hookah_mixer.engine import Tobacco, mix_score, pair_score, suggest

from .helpers import BY_ID, STOCK


def test_pair_scores_are_symmetric_and_in_range() -> None:
    for a, b in combinations(STOCK, 2):
        ab, ba = pair_score(a, b), pair_score(b, a)
        assert ab.score == ba.score
        assert 0 <= ab.score <= 10
        assert ab.reasons


def test_good_and_bad_pairs() -> None:
    assert pair_score(BY_ID["t01"], BY_ID["t02"]).score >= 9  # grape + mint
    clash = pair_score(BY_ID["t13"], BY_ID["t14"])  # basil + bubblegum
    assert clash.score <= 3
    assert clash.reasons[0].code == "clash"


def test_blend_with_a_clashing_note_is_capped() -> None:
    blend = Tobacco.from_name("b1", "Peach Basil")
    gum = BY_ID["t14"]
    assert pair_score(blend, gum).score <= 3


def test_unknown_notes_are_neutral() -> None:
    mystery = Tobacco(id="x", name="???")
    result = pair_score(mystery, BY_ID["t01"])
    assert result.score == 4.5
    assert result.reasons[0].code == "neutral"


def test_mix_score_warnings() -> None:
    assert "duplicate" in mix_score([BY_ID["t01"], BY_ID["t01"]]).warnings
    two_cool = mix_score([BY_ID["t02"], BY_ID["t12"], BY_ID["t01"]])
    assert "two_coolants" in two_cool.warnings
    one_sided = mix_score([BY_ID["t03"], Tobacco.from_name("t99", "Apricot")])
    assert "one_sided" in one_sided.warnings
    assert (
        "strength_gap" not in mix_score([BY_ID["t01"], BY_ID["t12"]]).warnings
    )  # strength 3 and 7: a gap of 4 is fine
    strong = replace(BY_ID["t12"], strength=9)
    assert "strength_gap" in mix_score([BY_ID["t01"], strong]).warnings
    assert "clash" in mix_score([BY_ID["t13"], BY_ID["t14"]]).warnings
    many = mix_score([BY_ID[i] for i in ("t01", "t02", "t03", "t04", "t05")])
    assert "too_many_flavours" in many.warnings


def test_mix_score_total_is_between_zero_and_ten() -> None:
    for size in (2, 3, 4, 5):
        for combo in list(combinations(STOCK, size))[:300]:
            assert 0 <= mix_score(combo).total <= 10


def test_single_tobacco_has_a_neutral_score() -> None:
    assert mix_score([BY_ID["t01"]]).total == 5.0


def test_suggest_needs_a_selection() -> None:
    assert suggest([], STOCK) == []


def test_suggest_for_one_tobacco() -> None:
    result = suggest([BY_ID["t01"]], STOCK, limit=5)  # grape
    names = [s.tobacco.name for s in result]
    assert "Mint" in names[:3]
    assert BY_ID["t01"].id not in [s.tobacco.id for s in result]
    scores = [s.score for s in result]
    assert scores == sorted(scores, reverse=True)
    assert all(s.reasons for s in result)


def test_suggest_recalculates_for_the_combination() -> None:
    single = suggest([BY_ID["t01"]], STOCK, limit=20)
    combo = suggest([BY_ID["t01"], BY_ID["t02"]], STOCK, limit=20)  # grape + mint
    assert {s.tobacco.id for s in single} != {s.tobacco.id for s in combo}
    assert "t01" not in {s.tobacco.id for s in combo}
    assert "t02" not in {s.tobacco.id for s in combo}
    # a second cooling flavour fits grape alone but not grape + mint
    assert "t12" not in {s.tobacco.id for s in combo}


def test_suggest_skips_empty_stock_by_default() -> None:
    empty = replace(BY_ID["t02"], stock_g=0.0)
    candidates = [empty if t.id == "t02" else t for t in STOCK]
    assert "t02" not in {s.tobacco.id for s in suggest([BY_ID["t01"]], candidates, limit=20)}
    with_all = suggest([BY_ID["t01"]], candidates, limit=20, stock_only=False)
    assert "t02" in {s.tobacco.id for s in with_all}


def test_suggest_unknown_stock_counts_as_available() -> None:
    unknown = replace(BY_ID["t02"], stock_g=None)
    assert unknown.available
    assert replace(unknown, stock_g=0.1).available
    assert not replace(unknown, stock_g=0.0).available


def test_suggest_order_is_deterministic() -> None:
    first = [s.tobacco.id for s in suggest([BY_ID["t03"]], STOCK, limit=20)]
    second = [s.tobacco.id for s in suggest([BY_ID["t03"]], list(reversed(STOCK)), limit=20)]
    assert first == second


def test_allrounder_detection() -> None:
    assert BY_ID["t04"].is_allrounder  # lemon
    assert not BY_ID["t12"].is_allrounder  # pure cooling flavour
    assert not BY_ID["t13"].is_allrounder  # basil
    assert replace(BY_ID["t13"], allrounder=True).is_allrounder
    assert not replace(BY_ID["t04"], allrounder=False).is_allrounder


def test_base_mix_warning() -> None:
    from custom_components.hookah_mixer.engine import Tobacco, mix_score

    light = Tobacco.from_name("a", "Peach", base="virginia")
    dark = Tobacco.from_name("b", "Mint", base="dark")
    other_dark = Tobacco.from_name("c", "Lemon", base="dark")
    assert "base_mix" in mix_score([light, dark]).warnings
    assert "base_mix" not in mix_score([dark, other_dark]).warnings
    assert "base_mix" not in mix_score([light, Tobacco.from_name("d", "Lemon")]).warnings
