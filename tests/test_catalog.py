"""Dataset checks: every note is known, ids are unique, nothing is empty."""

from custom_components.hookah_mixer.engine import BASES, NOTES, load_catalog, tobacco_id


def test_dataset_is_clean() -> None:
    catalog = load_catalog()
    assert len(catalog) >= 20
    assert len({t.id for t in catalog}) == len(catalog)
    for tobacco in catalog:
        assert tobacco.name and tobacco.brand
        assert tobacco.notes, tobacco.id
        assert all(n in NOTES for n in tobacco.notes), tobacco.id
        assert tobacco.base in BASES, tobacco.id


def test_dataset_notes_are_not_dropped() -> None:
    """A typo in the JSON would silently drop a note; compare with the raw file."""
    import json

    from custom_components.hookah_mixer.engine.catalog import DATA_FILE

    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    for entry, tobacco in zip(raw, load_catalog(), strict=True):
        assert len(tobacco.notes) == len(entry["notes"]), entry["name"]


def test_tobacco_id() -> None:
    assert tobacco_id("Al Massiva", "Bruderherz") == "al-massiva-bruderherz"
    assert tobacco_id("Stral", "Grüner Apfel") == "stral-gruener-apfel"
