"""Taste profile and stand-ins for a missing tobacco (made-up data)."""

from dataclasses import replace

from custom_components.hookah_mixer.engine import similarity, substitutes, taste_profile

from .helpers import BY_ID, STOCK

NOTES = {t.id: t.notes for t in STOCK}


def test_profile_without_ratings_is_empty() -> None:
    assert taste_profile([], NOTES) == ([], [])


def test_profile_liked_and_disliked() -> None:
    ratings = [(["t01", "t02"], 5), (["t01", "t03"], 5), (["t03", "t04"], 1), (["t05", "t06"], 3)]
    liked, disliked = taste_profile(ratings, NOTES)
    assert liked[0].note == "grape" and liked[0].mixes == 2  # two good mixes beat one
    liked_notes = [t.note for t in liked]
    assert "mint" in liked_notes and liked_notes.index("grape") < liked_notes.index("mint")
    assert "lemon" in [t.note for t in disliked]
    assert all(t.note not in ("watermelon", "vanilla") for t in liked + disliked)  # three stars: neutral
    # peach is in a good and a bad mix: it cancels out
    peach = [t for t in liked + disliked if t.note == "peach"]
    assert not peach or abs(peach[0].score) < 0.2  # a good and a bad mix cancel out


def test_profile_ignores_unknown_tobaccos_and_limits_the_list() -> None:
    liked, _ = taste_profile([(["gone", "t01"], 5)], NOTES)
    assert [t.note for t in liked] == ["grape"]
    many = [(["t01", "t02", "t03", "t04"], 5), (["t05", "t06", "t07", "t08"], 5)]
    assert len(taste_profile(many, NOTES, top=3)[0]) == 3


def test_similarity() -> None:
    assert similarity(BY_ID["t03"], BY_ID["t03"]) >= 0.9
    assert similarity(BY_ID["t03"], BY_ID["t07"]) > similarity(BY_ID["t03"], BY_ID["t02"])  # fruit is closer to fruit
    assert 0.0 <= similarity(BY_ID["t01"], BY_ID["t12"]) <= 1.0


def test_substitutes_are_similar_and_fit() -> None:
    found = substitutes(BY_ID["t03"], [BY_ID["t02"]], STOCK)
    assert found and len(found) <= 3
    ids = [s.tobacco.id for s in found]
    assert "t03" not in ids and "t02" not in ids
    assert all(s.score >= 5.0 and s.similarity >= 0.15 for s in found)
    assert found[0].reasons


def test_substitutes_skip_what_is_not_on_the_shelf() -> None:
    empty = [replace(t, stock_g=0) for t in STOCK]
    assert substitutes(BY_ID["t03"], [BY_ID["t02"]], empty) == []
    assert substitutes(BY_ID["t03"], [], STOCK) == []
    ranked = [s.tobacco.id for s in substitutes(BY_ID["t03"], [BY_ID["t02"]], STOCK)]
    without_best = [t for t in STOCK if t.id != ranked[0]]
    assert ranked[0] not in [s.tobacco.id for s in substitutes(BY_ID["t03"], [BY_ID["t02"]], without_best)]
