"""Static checks of the dashboard file (there is no browser in the unit tests)."""

from pathlib import Path
import re

PANEL = Path(__file__).parent.parent / "custom_components" / "hookah_mixer" / "frontend" / "hookah-mixer-panel.js"


def _text_keys(language: str) -> set[str]:
    source = PANEL.read_text(encoding="utf-8")
    block = source.split(f"\n  {language}: {{", 1)[1].split("\n  },", 1)[0]
    return set(re.findall(r'([A-Za-z_][A-Za-z0-9_]*):\s*"', block))


def test_german_and_english_texts_have_the_same_keys() -> None:
    de, en = _text_keys("de"), _text_keys("en")
    assert len(de) > 100
    assert de == en, sorted(de ^ en)


def test_panel_has_a_menu_button_for_narrow_screens() -> None:
    source = PANEL.read_text(encoding="utf-8")
    assert "set narrow(" in source  # Home Assistant sets `narrow` on the panel
    assert 'new Event("hass-toggle-menu", { bubbles: true, composed: true })' in source
    assert 'data-a="menu"' in source
    assert "this._narrow" in source  # the button only shows on narrow screens


def test_brand_tiles_have_no_own_scroll_area() -> None:
    source = PANEL.read_text(encoding="utf-8")
    tiles = re.search(r"\.tiles \{[^}]*\}", source)
    assert tiles and "max-height" not in tiles.group(0) and "overflow" not in tiles.group(0)
