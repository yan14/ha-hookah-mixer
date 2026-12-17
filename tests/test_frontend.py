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


def test_brand_tiles_have_no_all_tile_and_fit_the_screen() -> None:
    source = PANEL.read_text(encoding="utf-8")
    assert "pkAllBrands" not in source  # the "All brands" tile did nothing without a filter
    assert "_fitTiles()" in source and "PHONE_BRAND_TILES = 12" in source


def test_search_and_filters_stay_with_a_selection() -> None:
    source = PANEL.read_text(encoding="utf-8")
    assert 'this._picker("mix", s.sugg.map(' in source  # suggestions use the picker too
    assert "limit: 50" in source


def test_changing_a_share_rebalances_the_others_to_100() -> None:
    import json
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = PANEL.read_text(encoding="utf-8")
    func = source[source.index("function rebalanceShares") : source.index("const PHONE_BRAND_TILES")]
    script = (
        func
        + "const cases=[[[50,30,20],0,40],[[50,30,20],1,0],[[50,30,20],2,100],[[34,33,33],0,10],[[60,40],0,25],[[0,0,100],2,10],[[50,30,20],0,100]];"
        + "console.log(JSON.stringify(cases.map(c=>rebalanceShares(c[0],c[1],c[2]))));"
    )
    out = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
    for result in out:
        assert abs(sum(result) - 100) < 1e-9, result
        assert all(x >= 0 for x in result)
    assert out[0] == [40, 36, 24]  # the 10 points go to the others in proportion 30:20
    assert out[1] == [71.4, 0, 28.6]
    assert out[4] == [25, 75]


def test_mixer_filters_have_no_second_shelf_checkbox() -> None:
    source = PANEL.read_text(encoding="utf-8")
    assert 'ctx === "mix" ? "" : `<label' in source  # the top checkbox is the only one in the mixer
    assert 'f.shelfOnly && ctx !== "mix"' in source  # an old stored value cannot hide tobaccos
