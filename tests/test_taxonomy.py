"""Taxonomy and pairing tables."""

from itertools import combinations

from custom_components.hookah_mixer.engine import normalize_note, notes_from_name
from custom_components.hookah_mixer.engine.pairing import FAMILY_SCORES, _validate_table, note_pair
from custom_components.hookah_mixer.engine.taxonomy import ALIASES, FAMILIES, NOTES, family_of


def test_aliases_point_to_known_notes() -> None:
    assert all(target in NOTES for target in ALIASES.values())


def test_every_family_pair_has_a_score() -> None:
    assert _validate_table() == []
    assert all(0 <= score <= 10 for score in FAMILY_SCORES.values())
    assert all(len(key) == 2 and all(f in FAMILIES for f in key) for key in FAMILY_SCORES)


def test_normalize_note() -> None:
    assert normalize_note("Peach") == "peach"
    assert normalize_note("Wassermelone") == "watermelon"
    assert normalize_note("Double Apple") == "double_apple"
    assert normalize_note("Grüner Tee") == "green_tea"
    assert normalize_note("Unicorn") is None


def test_notes_from_name() -> None:
    assert notes_from_name("Peach Lemon Mint") == ("peach", "lemon", "mint")
    assert notes_from_name("Doppelapfel Minze") == ("double_apple", "mint")
    assert notes_from_name("Double Apple") == ("double_apple",)
    assert notes_from_name("Special Edition 2026") == ()
    assert notes_from_name("Mint Mint") == ("mint",)
    assert notes_from_name("") == ()


def test_family_of_unknown_is_other() -> None:
    assert family_of("unicorn") == "other"


def test_note_pairs() -> None:
    assert note_pair("grape", "mint")[0] >= 9
    assert note_pair("grape", "mint") == note_pair("mint", "grape")
    assert note_pair("basil", "bubblegum")[1] == "clash"
    assert note_pair("peach", "lemon")[0] == 7
    assert note_pair("peach", "apricot") == (5.0, "same_family")
    assert note_pair("cherry", "cola") == (9.0, "classic")
    assert note_pair("mint", "ice")[0] < 5  # two cooling flavours add little


def test_all_notes_have_a_family_with_scores() -> None:
    for a, b in combinations(NOTES, 2):
        score, code = note_pair(a, b)
        assert 0 <= score <= 10
        assert code
