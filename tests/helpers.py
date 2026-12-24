"""Test stock with made-up brands (the logic does not depend on brands), and the files of the dashboard."""

from pathlib import Path

from custom_components.hookah_mixer.engine import Tobacco

STOCK = [
    Tobacco.from_name("t01", "Grape", "Alpha", strength=3),
    Tobacco.from_name("t02", "Mint", "Alpha", strength=3),
    Tobacco.from_name("t03", "Peach", "Bravo", strength=4),
    Tobacco.from_name("t04", "Lemon", "Bravo", strength=4),
    Tobacco.from_name("t05", "Watermelon", "Alpha", strength=3),
    Tobacco.from_name("t06", "Vanilla", "Charlie", strength=5),
    Tobacco.from_name("t07", "Strawberry", "Charlie", strength=4),
    Tobacco.from_name("t08", "Double Apple", "Delta", strength=6),
    Tobacco.from_name("t09", "Cinnamon", "Delta", strength=6),
    Tobacco.from_name("t10", "Blueberry", "Bravo", strength=4),
    Tobacco.from_name("t11", "Coconut Pineapple", "Echo", strength=3),
    Tobacco.from_name("t12", "Ice Peppermint", "Echo", strength=7),
    Tobacco.from_name("t13", "Basil", "Echo", strength=5),
    Tobacco.from_name("t14", "Bubblegum", "Charlie", strength=3),
    Tobacco.from_name("t15", "Cola", "Delta", strength=5),
    Tobacco.from_name("t16", "Cherry", "Alpha", strength=3),
]

BY_ID = {t.id: t for t in STOCK}

FRONTEND = Path(__file__).parent.parent / "custom_components" / "hookah_mixer" / "frontend"


def panel_source() -> str:
    """All files of the dashboard, one after the other."""
    files = [FRONTEND / "hookah-mixer-panel.js", *sorted((FRONTEND / "panel").glob("*.js"))]
    return "\n".join(f.read_text(encoding="utf-8") for f in files)
