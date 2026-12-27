"""Static checks of the dashboard files (``scripts/browser_test.py`` uses them in a browser)."""

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from .helpers import FRONTEND, panel_source


def _node(script: str):
    """Run a script that may import the modules of the dashboard; what it prints as JSON."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    out = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _module(name: str) -> str:
    return (FRONTEND / "panel" / f"{name}.js").as_uri()


def _text_keys(language: str) -> set[str]:
    source = panel_source()
    block = source.split(f"\n  {language}: {{", 1)[1].split("\n  },", 1)[0]
    return set(re.findall(r'([A-Za-z_][A-Za-z0-9_]*):\s*"', block))


def test_german_and_english_texts_have_the_same_keys() -> None:
    de, en = _text_keys("de"), _text_keys("en")
    assert len(de) > 100
    assert de == en, sorted(de ^ en)


def test_panel_has_a_menu_button_for_narrow_screens() -> None:
    source = panel_source()
    assert "set narrow(" in source  # Home Assistant sets `narrow` on the panel
    assert 'new Event("hass-toggle-menu", { bubbles: true, composed: true })' in source
    assert 'data-a="menu"' in source
    assert "this._narrow" in source  # the button only shows on narrow screens


def test_brand_tiles_have_no_own_scroll_area() -> None:
    source = panel_source()
    tiles = re.search(r"\.tiles \{[^}]*\}", source)
    assert tiles and "max-height" not in tiles.group(0) and "overflow" not in tiles.group(0)


def test_brand_tiles_have_no_all_tile_and_fit_the_screen() -> None:
    source = panel_source()
    assert "pkAllBrands" not in source  # the "All brands" tile did nothing without a filter
    assert "_fitTiles()" in source and "PHONE_BRAND_TILES = 12" in source


def test_search_and_filters_stay_with_a_selection() -> None:
    source = panel_source()
    assert 'this._picker("mix", s.sugg.map(' in source  # suggestions use the picker too
    assert "limit: 50" in source


def test_changing_a_share_rebalances_the_others_to_100() -> None:
    script = (
        f'import {{ rebalanceShares }} from "{_module("numbers")}";'
        + "const cases=[[[50,30,20],0,40],[[50,30,20],1,0],[[50,30,20],2,100],[[34,33,33],0,10],[[60,40],0,25],[[0,0,100],2,10],[[50,30,20],0,100]];"
        + "console.log(JSON.stringify(cases.map(c=>rebalanceShares(c[0],c[1],c[2]))));"
    )
    out = _node(script)
    for result in out:
        assert abs(sum(result) - 100) < 1e-9, result
        assert all(x >= 0 for x in result)
    assert out[0] == [40, 36, 24]  # the 10 points go to the others in proportion 30:20
    assert out[1] == [71.4, 0, 28.6]
    assert out[4] == [25, 75]


def test_mixer_filters_have_no_second_shelf_checkbox() -> None:
    source = panel_source()
    assert 'data-k="shelfOnly"' not in source  # the checkbox on top of the mixer and the shelf buttons do this
    assert "f.shelfOnly" not in source  # an old stored value cannot hide tobaccos


def test_font_comes_with_the_integration() -> None:
    folder, source = FRONTEND, panel_source()
    for name in ("outfit-latin.woff2", "outfit-latin-ext.woff2"):
        assert (folder / name).read_bytes()[:4] == b"wOF2"
        assert name in source
    assert "SIL Open Font License" in (folder / "outfit-LICENSE.txt").read_text(encoding="utf-8")
    assert "fonts.googleapis" not in source and "@import" not in source  # nothing is loaded from elsewhere


def test_design_works_with_keyboard_and_reduced_motion() -> None:
    source = panel_source()
    assert 'type="range"' in source  # real sliders, not drawn ones
    assert ":focus-visible" in source and "prefers-reduced-motion" in source
    assert ":host(.dark)" in source and "darkMode" in source


def test_every_flavour_has_a_colour() -> None:
    from custom_components.hookah_mixer.engine.taxonomy import NOTES, family_of

    source = panel_source()
    block = source[source.index("const FAMILY_COLOR") : source.index("const NO_COLOR")]
    colours = dict(re.findall(r'(\w+): "(#[0-9A-F]{6})"', block))
    assert not [n for n in NOTES if n not in colours and family_of(n) not in colours]


def _run_parsers(script: str):
    return _node(f'import {{ parseImport }} from "{_module("import-files")}";{script}')


def test_import_reads_csv_with_semicolon_quotes_and_aliases() -> None:
    csv = (
        "\ufeffMarke;Sorte;Aromen;Tabakblatt;Stärke;Herkunft;Bestand\n"
        'Zeta;Cloud;"Minze, Traube";Dark Blend;mittel;Türkei;ja\n'
        'Zeta;"Rain; Drop";Pfirsich|Eis;;;;nein\n'
    )
    got = _run_parsers(f"console.log(JSON.stringify(parseImport({csv!r}, 'a.csv')));")
    assert got[0] == {
        "brand": "Zeta",
        "name": "Cloud",
        "aromas": ["Minze", "Traube"],
        "base": "dark",
        "strength": "mittel",
        "origin": "Türkei",
        "on_stock": "ja",
    }
    assert got[1]["name"] == "Rain; Drop" and got[1]["aromas"] == ["Pfirsich", "Eis"] and got[1]["on_stock"] == "nein"


def test_import_reads_csv_with_comma_and_json() -> None:
    got = _run_parsers(
        "console.log(JSON.stringify(parseImport('brand,name,aromas,on_stock\\nA,B,\"x, y\",1\\n', 'b.csv')));"
    )
    assert got == [
        {"brand": "A", "name": "B", "aromas": ["x", "y"], "base": "", "strength": "", "origin": "", "on_stock": "1"}
    ]
    js = _run_parsers(
        'console.log(JSON.stringify(parseImport(\'{"tobaccos":[{"brand":"A","name":"B","notes":["mint"],"on_stock":true,"strength":"strong"}]}\', "c.json")));'
    )
    assert js[0]["aromas"] == ["mint"] and js[0]["on_stock"] is True and js[0]["strength"] == "strong"


def test_documented_example_files_are_readable() -> None:
    docs = Path(__file__).parent.parent / "docs" / "examples"
    csv = _run_parsers(f"console.log(JSON.stringify(parseImport({(docs / 'tobaccos.csv').read_text()!r}, 'x.csv')));")
    js = _run_parsers(f"console.log(JSON.stringify(parseImport({(docs / 'tobaccos.json').read_text()!r}, 'x.json')));")
    assert [x["name"] for x in csv] == [x["name"] for x in js] == ["Peach Ice", "Dark Berry"]
    assert csv[0]["aromas"] == ["Peach", "Ice"] and csv[1]["aromas"] == ["Blackberry", "Mint"]
    assert csv[1]["base"] == "dark" and csv[1]["strength"] == "strong" and csv[1]["on_stock"] == "no"
    assert "<tobacco" in (docs / "tobaccos.xml").read_text()


def test_mix_name_and_note_in_the_panel() -> None:
    source = panel_source()
    assert 'id="mname"' in source and 'id="mnote"' in source and 'id="mq"' in source
    assert source.count("mxTitle:") == 2 and source.count("mxNote:") == 2 and source.count("mxSearch:") == 2


def test_round_and_session_grams() -> None:
    script = (
        f'import {{ roundGrams, sessionGrams }} from "{_module("numbers")}";'
        + "const pod={grams:12};const bowl={grams:18.5};"
        + "console.log(JSON.stringify([roundGrams(pod,2),roundGrams(pod,1),roundGrams(bowl,3),roundGrams(null,2),roundGrams(pod,0),"
        + "roundGrams(pod,99),sessionGrams([{g:24},{g:12}]),sessionGrams([{g:300},{g:300}]),sessionGrams([{g:0}]),sessionGrams([{g:'x'},{g:18.5}])]));"
    )
    out = _node(script)
    assert out == [24, 12, 55.5, 0, 12, 120, 36, 500, 1, 18.5]


def test_head_profiles_are_in_the_panel() -> None:
    source = panel_source()
    for needle in ('"head_save"', '"head_delete"', 'data-a="addRound"', "headsToggle", "sessionGrams(s.rounds)"):
        assert needle in source
    assert 'id="total"' not in source  # replaced by the round rows


def test_more_menu_taste_and_substitutes_are_in_the_panel() -> None:
    source = panel_source()
    for needle in (
        'data-a="more"',
        'data-a="moreItem" data-v="${id}"',
        'row("profiles"',
        'row("stats"',
        "_renderProfiles()",
        "_headsEditor(true)",
        "_tasteCard()",
        '"substitutes"',
        'data-a="subSwap"',
    ):
        assert needle in source
    # the bar keeps one entry per screen plus the menu
    assert source.count('data-a="tab" data-v="') == 1  # built by one helper


def test_statistics_sharing_and_hearts_are_in_the_panel() -> None:
    source = panel_source()
    for needle in (
        '"stats"',
        '"events"',
        '"mix_share"',
        '"mix_decode"',
        '"mix_import"',
        "_renderStats()",
        "_shareCard()",
        "_importCard()",
        'data-a="shareMix"',
        "mdi:heart-outline",
    ):
        assert needle in source
    # iOS draws the text heart as a red emoji whatever the colour; only icons are used now
    assert "♥" not in source


def test_diary_pack_data_and_tobacco_filter_are_in_the_panel() -> None:
    source = panel_source()
    for needle in (
        '"extra_save"',
        '"diary_add"',
        '"diary_delete"',
        'data-a="tobMixes"',
        'data-a="tobFilterDel"',
        'id="mixtob"',
        "_diaryHtml(m)",
        "_extraHtml()",
        "_mixCost(",
        "_dryWarn(",
        "FRESH_DAYS",
    ):
        assert needle in source


def test_more_page_discard_and_new_diary_are_in_the_panel() -> None:
    source = panel_source()
    for needle in (
        "_renderMore()",
        'class="mrow"',
        'data-a="discard"',
        "_discard()",
        "_pristine(",
        "_phaseForm(",
        "_phasePayload(",
        "diary_hints",
        'data-a="stepAdd"',
        'dl("dl-coals"',
        "dev_ehmd",
    ):
        assert needle in source
    assert "moreOpen" not in source  # the pop-up menu is gone


def test_larder_actions_ask_first() -> None:
    source = panel_source()
    for needle in ('data-a="takeGrams"', 'data-a="opened"', '"take_grams"', "_packsHtml(", "_packLine(", 'id="lowg"'):
        assert needle in source
    # nothing is written to Larder without a question
    for method, command in (("_takeGrams", "take_grams"), ("_opened", "opened"), ("_usedUp", "used_up")):
        body = source.split(f"  async {method}(", 1)[1]
        assert body.index("window.confirm") < body.index(f'this._ws("{command}"')


def test_undo_and_live_updates_are_in_the_panel() -> None:
    source = panel_source()
    for needle in ('"undo_take"', 'data-a="discardUndo"', 'id="tkstrict"', "hookah_mixer/subscribe", "_busyEditing()"):
        assert needle in source
    undo = source.split("  async _undoTake(", 1)[1]
    assert undo.index("window.confirm") < undo.index("this._undoBooking(")


def test_block7_pages_are_there_and_restoring_asks_first() -> None:
    source = panel_source()
    for needle in (
        'row("shopping", t.moreShopping)',
        'row("templates", t.moreTemplates)',
        'row("backup", t.moreBackup)',
        'data-a="tplFromMix"',
        'this._ws("backup_preview"',
        'accept=".json,application/json"',
    ):
        assert needle in source, needle
    restore = source[source.index("async _bkRestore()") : source.index("  _renderBackup()")]
    assert restore.index("window.confirm") < restore.index('"backup_restore"')


def test_block10_parts_are_there_and_ask_first() -> None:
    source = panel_source()
    for needle in ('row("bag", t.moreBag)', 'id="useup"', 'data-a="smoke"', 'id="todolist"', 'data-a="slAdd"'):
        assert needle in source, needle
    add = source[source.index("async _shopAdd(id)") : source.index("async _loadBag()")]
    assert add.index("window.confirm") < add.index('"shopping_add"')


def test_every_part_is_used_and_no_method_is_there_twice() -> None:
    """The pages are parts of one panel: a second method with the same name would silently replace the first."""
    main = (FRONTEND / "hookah-mixer-panel.js").read_text(encoding="utf-8")
    chain = re.search(r"const PARTS = \[([^\]]*)\]", main).group(1).split(", ")
    seen: dict[str, str] = {}
    parts = []
    for file in [FRONTEND / "hookah-mixer-panel.js", *sorted((FRONTEND / "panel").glob("*.js"))]:
        source = file.read_text(encoding="utf-8")
        assert source.startswith("// "), f"{file.name} does not say what it is for"
        parts += re.findall(r"export const (\w+Part) = \(Base\)", source)
        for kind, name in re.findall(r"(?m)^  (?:async )?(get |set |)([_a-zA-Z]+)\(.*\) \{", source):
            assert f"{kind}{name}" not in seen, f"{name} in {file.name} and {seen[f'{kind}{name}']}"
            seen[f"{kind}{name}"] = file.name
    assert sorted(parts) == sorted(chain)
    called = set(re.findall(r"this\.(_[a-zA-Z]+)\(", panel_source()))
    assert not {x for x in called if x not in seen and f"get {x}" not in seen} - {"_scanStop"}
